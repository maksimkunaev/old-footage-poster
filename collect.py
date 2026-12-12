"""Step 1. Phone export folder → SRC_DIR: only videos from YEAR (or all of them if YEAR=any), no duplicates.
In: python3 collect.py <export-folder>. Out: copies in SRC_DIR; the export folder is left untouched."""
import hashlib, json, shutil, sys
from datetime import datetime
from pathlib import Path

from common import env, run

EXT = {".mp4", ".mov", ".m4v", ".3gp", ".webm", ".mkv"}


def year_of(p):
    try:
        tags = json.loads(run("ffprobe", "-v", "error", "-show_entries", "format_tags=creation_time", "-of", "json", p))
        t = tags.get("format", {}).get("tags", {}).get("creation_time", "")
        if t[:4].isdigit():
            return int(t[:4])
    except RuntimeError:
        pass
    return datetime.fromtimestamp(p.stat().st_mtime).year


def fingerprint(p):
    h = hashlib.sha1(str(p.stat().st_size).encode())
    with open(p, "rb") as f:
        h.update(f.read(1 << 20))
    return h.hexdigest()


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("python3 collect.py <phone-export-folder>")
    cfg = env()
    src, dst = Path(sys.argv[1]).expanduser(), Path(cfg["SRC_DIR"]).expanduser()
    year = None if cfg["YEAR"].lower() == "any" else int(cfg["YEAR"])
    dst.mkdir(parents=True, exist_ok=True)
    seen = {fingerprint(p) for p in dst.rglob("*") if p.suffix.lower() in EXT}
    copied = skipped_year = dupes = 0
    for p in sorted(src.rglob("*")):
        if p.suffix.lower() not in EXT or p.name.startswith("."):
            continue
        if year and year_of(p) != year:
            skipped_year += 1
            continue
        fp = fingerprint(p)
        if fp in seen:
            dupes += 1
            continue
        seen.add(fp)
        target = dst / p.name
        k = 1
        while target.exists():
            target = dst / f"{p.stem}_{k}{p.suffix}"
            k += 1
        shutil.copy2(p, target)
        copied += 1
    print(f"copied {copied}, other year {skipped_year}, duplicates {dupes} → {dst}")
