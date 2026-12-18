import hashlib
from pathlib import Path

import requests


def download(url, dest, md5=None, chunk=1 << 20):
    """Download a file once. If md5 is given, check it."""
    dest = Path(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    if not dest.exists():
        tmp = dest.with_suffix(dest.suffix + ".part")
        # Zenodo refuses the default python-requests name, so send our own
        with requests.get(url, stream=True, timeout=60, headers={"User-Agent": "cabh/0.1"}) as r:
            r.raise_for_status()
            with open(tmp, "wb") as f:
                for block in r.iter_content(chunk):
                    f.write(block)
        tmp.rename(dest)
    if md5:
        h = hashlib.md5()
        with open(dest, "rb") as f:
            for block in iter(lambda: f.read(chunk), b""):
                h.update(block)
        if h.hexdigest() != md5:
            raise ValueError(f"{dest.name}: md5 does not match, delete it and try again")
    return dest
