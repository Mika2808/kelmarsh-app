"""CPU zero-shot Chronos-2 evaluation at fixed historical origins."""
import argparse
import json
import os
import time
from pathlib import Path

import numpy as np
import pandas as pd

from kelmarsh.forecast_data import TARGETS

MODEL_ID = "amazon/chronos-2"
MODEL_REVISION = "915ec4364a8c2ad819c5cbfaf17fb092943969b0"
KEYS = ["item_id", "timestamp"]
QUANTILES = ["0.1", "0.5", "0.9"]


def split(frame, origin, horizon, target):
    """Split at UTC hour start; never include held-out observations in model input."""
    origin = pd.Timestamp(origin)
    if origin.tzinfo is not None or origin != origin.floor("h"):
        raise ValueError("Use a UTC-naive, hour-aligned origin")
    stop = origin + pd.Timedelta(hours=horizon)
    history = frame.loc[frame.timestamp < origin].copy()
    actual = frame.loc[(frame.timestamp >= origin) & (frame.timestamp < stop), KEYS + [target]]
    actual = actual.rename(columns={target: "actual"}).set_index(KEYS).sort_index()
    expected = pd.MultiIndex.from_product(
        [sorted(frame.item_id.unique()), pd.date_range(origin, periods=horizon, freq="h")], names=KEYS
    )
    if not actual.index.equals(expected):
        raise ValueError("Holdout must be fully represented on the hourly grid")
    if history.empty or history.groupby("item_id").timestamp.max().ne(origin - pd.Timedelta(hours=1)).any():
        raise ValueError("History must end one hour before the origin for each turbine")
    if history.groupby("item_id")[target].count().min() < 24:
        raise ValueError("Insufficient observed history")
    return history, actual


def baselines(history, actual, target):
    """Calendar climatology and weekly seasonal naive using only pre-origin values."""
    h = history.assign(month=history.timestamp.dt.month, hour=history.timestamp.dt.hour)
    monthly = h.groupby(["item_id", "month", "hour"])[target].mean()
    fallback = h.groupby("item_id")[target].mean()
    result = actual.reset_index()
    key = pd.MultiIndex.from_arrays([result.item_id, result.timestamp.dt.month, result.timestamp.dt.hour])
    result["climatology"] = monthly.reindex(key).to_numpy()
    result["climatology"] = result.climatology.fillna(result.item_id.map(fallback))
    origin = result.timestamp.min()
    offset = (result.timestamp - origin) % pd.Timedelta(days=7)
    lookup = pd.MultiIndex.from_arrays([result.item_id, origin - pd.Timedelta(days=7) + offset])
    result["weekly_naive"] = history.set_index(KEYS)[target].reindex(lookup).to_numpy()
    result["weekly_naive"] = result.weekly_naive.fillna(result.climatology)
    return result.set_index(KEYS)


def scores(frame, name):
    """Point errors and interval coverage, only for genuine finite observations."""
    valid = np.isfinite(frame.actual) & np.isfinite(frame[name])
    error = frame.loc[valid, name] - frame.loc[valid, "actual"]
    report = {"observed_hours": int(valid.sum()), "total_hours": len(frame),
              "mae": float(error.abs().mean()) if len(error) else None,
              "rmse": float(np.sqrt((error**2).mean())) if len(error) else None,
              "bias": float(error.mean()) if len(error) else None}
    if name == "chronos_mean":
        q = frame.loc[valid]
        report["p10_p90_coverage"] = float(
            ((q.actual >= q["0.1"]) & (q.actual <= q["0.9"])).mean()
        ) if len(q) else None
    return report


def run(frame, origins, target, horizon, context, output, threads, model_path, revision):
    os.environ["CUDA_VISIBLE_DEVICES"] = ""
    import torch
    from autogluon.timeseries import TimeSeriesDataFrame, TimeSeriesPredictor

    torch.set_num_threads(threads)
    output.mkdir(parents=True, exist_ok=True)
    records, forecasts = [], []
    predictor = None
    other = next(x for x in TARGETS if x != target)
    for origin in sorted(set(origins)):
        history, actual = split(frame, origin, horizon, target)
        start = time.monotonic()
        # Other physical signal is a past-only covariate; no future weather is provided.
        recent = history.groupby("item_id", sort=False).tail(context)[KEYS + [target, other]]
        data = TimeSeriesDataFrame.from_data_frame(recent, id_column="item_id", timestamp_column="timestamp")
        if predictor is None:
            predictor = TimeSeriesPredictor(
                path=str(output / "predictor"), target=target, freq="h",
                prediction_length=horizon, quantile_levels=[0.1, 0.5, 0.9], eval_metric="MAE",
            )
            params = {"model_path": model_path, "device": "cpu", "fine_tune": False,
                      "context_length": context, "cross_learning": True, "batch_size": 32}
            if revision:
                params["revision"] = revision
            predictor.fit(data, hyperparameters={"Chronos2": params},
                          enable_ensemble=False, skip_model_selection=True)
        predictions = predictor.predict(data).rename(columns={"mean": "chronos_mean"})
        if not predictions.index.sort_values().equals(actual.index):
            raise RuntimeError("Model forecast does not align with holdout grid")
        result = baselines(history, actual, target).join(predictions[["chronos_mean", *QUANTILES]])
        if not np.isfinite(result[["chronos_mean", *QUANTILES]].to_numpy()).all():
            raise RuntimeError("Chronos returned non-finite forecasts")
        result["origin"] = pd.Timestamp(origin)
        result["target"] = target
        forecasts.append(result.reset_index())
        elapsed = time.monotonic() - start
        for scope, part in [("all", result), *result.groupby(level="item_id")]:
            for model in ["chronos_mean", "climatology", "weekly_naive"]:
                records.append({"origin": origin, "target": target, "scope": scope, "model": model,
                                "run_seconds": elapsed, **scores(part, model)})
        print(f"{target}: {origin}, {elapsed:.1f} seconds", flush=True)
    pd.concat(forecasts, ignore_index=True).to_parquet(output / "forecasts.parquet", index=False)
    pd.DataFrame(records).to_csv(output / "metrics.csv", index=False)
    metadata = {"model": model_path, "revision": revision, "device": "cpu", "fine_tune": False,
                "horizon_hours": horizon, "context_hours": context, "threads": threads,
                "target": target, "past_covariate": other, "origins": sorted(set(origins))}
    (output / "run.json").write_text(json.dumps(metadata, indent=2) + "\n")
    print(pd.DataFrame(records).query("scope == 'all'").to_string(index=False))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=Path("data/forecasting/hourly.parquet"))
    parser.add_argument("--output", type=Path, default=Path("data/forecasting/validation"))
    parser.add_argument("--target", choices=TARGETS, default="wind_ms")
    parser.add_argument("--origin", action="append", default=None, help="UTC holdout start; repeat to backtest")
    parser.add_argument("--horizon", type=int, default=48)
    parser.add_argument("--context", type=int, default=2048)
    parser.add_argument("--threads", type=int, default=4)
    parser.add_argument("--model-path", default=MODEL_ID)
    parser.add_argument("--revision", default=None)
    args = parser.parse_args()
    if not 1 <= args.horizon <= 1024 or not 24 <= args.context <= 8192 or args.threads < 1:
        parser.error("Use horizon 1..1024, context 24..8192, threads >=1")
    frame = pd.read_parquet(args.input)
    frame["timestamp"] = pd.to_datetime(frame.timestamp)
    frame = frame.sort_values(KEYS)
    if frame.duplicated(KEYS).any() or frame.timestamp.dt.tz is not None:
        raise ValueError("Expected unique UTC-naive hourly observations")
    run(frame, args.origin or ["2024-01-01", "2024-04-01", "2024-07-01", "2024-10-01"],
        args.target, args.horizon, args.context, args.output / args.target, args.threads,
        args.model_path, args.revision or (MODEL_REVISION if args.model_path == MODEL_ID else None))


if __name__ == "__main__":
    main()
