"""Download the pinned database release when no local copy is available."""
import hashlib
import os
from pathlib import Path
import tempfile
from threading import Lock
from urllib.request import Request

ASSET = "https://api.github.com/repos/Forenzo/kelmarsh-app/releases/assets/837298349"
SHA256 = "eb8045e52899e4abdc779d45c71e4b9e4d0430c12ef645474508d9f4a7e974fa"
SIZE = 336867328
_lock = Lock()


def ensure_database(path: Path) -> Path:
    with _lock:
        if path.is_file():
            with path.open("rb") as f:
                if not f.read(40).startswith(b"version https://git-lfs"):
                    return path
        token = os.environ.get("KELMARSH_GITHUB_TOKEN")
        if not token:
            raise RuntimeError("Set KELMARSH_GITHUB_TOKEN in Streamlit Secrets or provide a local database via KELMARSH_DB.")
        path.parent.mkdir(parents=True, exist_ok=True)
        request = Request(ASSET, headers={
            "Authorization": "Bearer " + token,
            "Accept": "application/octet-stream",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "kelmarsh-app",
        })
        # Do not forward the GitHub credential to the signed asset storage URL.
        from urllib.request import HTTPRedirectHandler, build_opener

        class SafeRedirect(HTTPRedirectHandler):
            def redirect_request(self, req, fp, code, msg, headers, newurl):
                redirected = super().redirect_request(req, fp, code, msg, headers, newurl)
                if redirected is not None:
                    redirected.remove_header("Authorization")
                return redirected

        temporary = None
        try:
            digest = hashlib.sha256()
            count = 0
            with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as out:
                temporary = Path(out.name)
                with build_opener(SafeRedirect()).open(request, timeout=60) as response:
                    while chunk := response.read(1024 * 1024):
                        count += len(chunk)
                        if count > SIZE:
                            raise RuntimeError("Database download exceeds expected size.")
                        digest.update(chunk)
                        out.write(chunk)
            if count != SIZE or digest.hexdigest() != SHA256:
                raise RuntimeError("Database download failed size or SHA-256 verification.")
            os.replace(temporary, path)
            return path
        except Exception as exc:
            raise RuntimeError("Could not retrieve verified database release (" + type(exc).__name__ + "). Check the read-only GitHub token and server connectivity.") from None
        finally:
            if temporary is not None:
                temporary.unlink(missing_ok=True)
