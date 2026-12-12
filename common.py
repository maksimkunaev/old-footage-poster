"""Shared helpers: read kit.env, run commands."""
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
CATALOG = HERE / "catalog.json"
OUT = HERE / "out"


def env():
    f = HERE / "kit.env"
    if not f.exists():
        raise SystemExit("no kit.env: copy kit.env.example to kit.env and fill it in")
    d = {}
    for line in f.read_text().splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, _, v = line.partition("=")
            d[k.strip()] = v.strip()
    return d


def run(*a):
    r = subprocess.run([str(x) for x in a], capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError(f"{a[0]}: {r.stderr[-300:]}")
    return r.stdout
