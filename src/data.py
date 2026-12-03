"""Synthetic SCADA provider. No actual Kelmarsh data or database access."""
import numpy as np
import pandas as pd

RATED_MW = 2.05
TURBINES = list(range(1, 7))


def sample_data(year):
    rng = np.random.default_rng(year)
    t = pd.date_range(f'{year}-01-01', f'{year+1}-01-01', freq='10min', inclusive='left', tz='UTC')
    n = len(t)
    seasonal = 7 + 1.5*np.cos(2*np.pi*(t.dayofyear.to_numpy()-15)/365.25)
    common = np.maximum(0, seasonal + rng.normal(0, 2.1, n) + np.sin(np.arange(n)*.014))
    direction = (235 + rng.normal(0, 35, n) + 35*np.sin(np.arange(n)*.007)) % 360
    frames = []
    for i in TURBINES:
        v = np.maximum(0, common + (3.5-i)*.12 + rng.normal(0,.35,n))
        p = RATED_MW*np.clip((v**3-27)/(12**3-27),0,1)
        p[v>=25] = 0
        rpm = np.where((v>=3)&(v<25),np.clip(3+(v-3)*15/9,0,18),0)
        status = np.full(n,'Generating',dtype=object)
        status[(v<3)|(v>=25)] = 'Standby'
        for start in rng.integers(0,n-36,40):
            end = min(n,start+int(rng.integers(3,36)))
            s = rng.choice(['Fault','Curtailed','No data','Maintenance'])
            status[start:end] = s
            if s == 'Curtailed': p[start:end] *= .45; rpm[start:end] *= .75
            else: p[start:end] = 0; rpm[start:end] = 0
        missing = status=='No data'
        p[missing]=np.nan; rpm[missing]=np.nan; v[missing]=np.nan
        d = direction.copy(); d[missing]=np.nan
        frames.append(pd.DataFrame({'timestamp':t,'turbine':i,'wind_ms':v,'direction_deg':d,'rpm':rpm,'power_mw':p,'status':status,'energy_mwh':p/6}))
    return pd.concat(frames,ignore_index=True)


def fleet_summary(df):
    g=df.groupby('turbine')
    out=g.agg(energy_mwh=('energy_mwh',lambda s:s.sum(min_count=1)),mean_wind=('wind_ms','mean'),records=('power_mw','size'),valid=('power_mw','count'))
    out['cf_pct']=100*out.energy_mwh/(out.records*RATED_MW/6)
    available=df.status.isin(['Generating','Standby','Curtailed']).groupby(df.turbine).sum()
    out['availability_pct']=100*available/out.valid.replace(0,np.nan)
    return out
