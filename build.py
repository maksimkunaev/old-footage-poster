"""Step 4. catalog.json + SRC_DIR → out/items.json, out/media (up to 1080p, H.264, SDR, no GPS, `edit` applied), out/thumb, out/mute.
Only reads the originals. Changed `edit` → that video is rebuilt. In: catalog.json. Out: the out/ folder for deploy.sh."""
import json, shutil, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from common import CATALOG, OUT, env, run

CFG = env()
SRC = Path(CFG["SRC_DIR"]).expanduser()
COLOR = CFG.get("COLOR", "off").lower() == "on"  # colour keys in `edit` are ignored unless COLOR=on
MAC = shutil.which("avconvert") is not None  # macOS only: converts iPhone HDR to normal colour correctly
BUILT = OUT / "built.json"  # {name: edit used} → rebuild when edit changes


def edit_args(e):
    """catalog `edit` → ffmpeg args. Always: start, end (seconds), rotate (90/180/270).
    Only with COLOR=on: bright (-0.3..0.3), sat (0.5..2), warm (0..0.2), contrast (true/false)."""
    pre, vf = [], []
    if e.get("start"):
        pre += ["-ss", str(e["start"])]
    if e.get("end"):
        pre += ["-to", str(e["end"])]
    if COLOR and e.get("contrast"):
        vf.append("curves=preset=increase_contrast")
    if COLOR and (e.get("bright") or e.get("sat")):  # brightness via gamma: lifting blacks washes colours out
        vf.append(f"eq=gamma={1 + 2 * float(e.get('bright', 0)):.3f}:saturation={float(e.get('sat', 1))}")
    if COLOR and e.get("warm"):  # red up, blue down in mids and highlights; no green, it greys out skin
        w = float(e["warm"])
        vf.append(f"colorbalance=rm={0.75 * w:.3f}:bm={-0.75 * w:.3f}:rh={w / 2:.3f}:bh={-w / 2:.3f}")
    vf += {90: ["transpose=1"], 180: ["hflip", "vflip"], 270: ["transpose=2"]}.get(int(e.get("rotate", 0)), [])
    return pre, vf


def shrink(src, dst, edit):
    """Copy at up to 1080p H.264 with no metadata (GPS, phone model), with `edit` applied."""
    v = json.loads(run("ffprobe", "-v", "error", "-select_streams", "v:0", "-show_streams", "-of", "json", src))["streams"][0]
    hdr = v.get("color_transfer") in ("arib-std-b67", "smpte2084")
    ready = v["codec_name"] == "h264" and not hdr and min(v["width"], v["height"]) <= 1080
    with tempfile.TemporaryDirectory() as t:
        mid = src
        if not ready and MAC:
            mid = Path(t) / "m.mp4"
            run("avconvert", "--preset", "Preset1920x1080", "-s", src, "-o", mid)
        elif not ready:
            mid = Path(t) / "m.mp4"
            run("ffmpeg", "-nostdin", "-v", "error", "-y", "-i", src, "-vf",
                "scale='if(gt(iw,ih),-2,min(1080,iw))':'if(gt(iw,ih),min(1080,ih),-2)',format=yuv420p",
                "-c:v", "libx264", "-crf", "18", "-preset", "slow", "-c:a", "aac", "-b:a", "192k", mid)
        part = Path(t) / "p.mp4"
        pre, vf = edit_args(edit)
        codec = ["-c", "copy"] if not pre and not vf else (
            (["-vf", ",".join(vf + ["format=yuv420p"])] if vf else []) + ["-c:v", "libx264", "-crf", "18", "-preset", "slow", "-c:a", "aac", "-b:a", "192k"])
        run("ffmpeg", "-nostdin", "-v", "error", "-y", *pre, "-i", mid, "-map", "0:v:0", "-map", "0:a:0?", *codec,
            "-map_metadata", "-1", "-movflags", "+faststart", part)
        shutil.move(part, dst)


def make(it, built):
    src = SRC / it["file"]
    if not src.exists():
        src = SRC / "_posted" / it["file"]
    dst, th, mute = OUT / "media" / it["name"], OUT / "thumb" / (it["name"] + ".jpg"), OUT / "mute" / it["name"]
    key = json.dumps([it["edit"], COLOR], sort_keys=True)
    if built.get(it["name"], "{}") != key:  # edit changed → rebuild video, thumbnail and muted copy
        for f in (dst, th, mute):
            f.unlink(missing_ok=True)
    if not dst.exists():
        shrink(src, dst, it["edit"])
    built[it["name"]] = key
    it["sec"] = round(float(run("ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", dst)))
    it["mb"] = round(dst.stat().st_size / 1e6, 1)
    if not th.exists():
        run("ffmpeg", "-nostdin", "-v", "error", "-y", "-ss", min(1, it["sec"] / 3), "-i", dst, "-frames:v", "1", "-vf", "scale=360:-2", th)
    if it["speech"]:  # private talk or someone else's audio → extra muted copy
        if not mute.exists():
            run("ffmpeg", "-nostdin", "-v", "error", "-y", "-i", dst, "-map", "0:v:0", "-c", "copy", "-movflags", "+faststart", mute)
    return it


if __name__ == "__main__":
    for d in ("media", "thumb", "mute"):
        (OUT / d).mkdir(parents=True, exist_ok=True)
    items = []
    for k, e in enumerate(json.loads(CATALOG.read_text()), 1):
        name = Path(e["file"]).stem + ".mp4"
        items.append({"n": e.get("n", k), "date": e.get("date", ""), "file": e["file"], "name": name,
                      "what": e.get("what", ""), "title": e.get("title", ""), "caption": e.get("caption", ""),
                      "score": int(e.get("score", 0)), "fix": e.get("fix", "as is"), "speech": e.get("speech", ""),
                      "tags": e.get("tags", ""), "edit": e.get("edit") or {},
                      "group": Path(e["group"]).stem + ".mp4" if e.get("group") else name,
                      "posted0": e.get("posted") or 0})
    assert len({i["name"] for i in items}) == len(items), "catalog.json has two files with the same name"
    bad, built = [], json.loads(BUILT.read_text()) if BUILT.exists() else {}

    def safe(i):
        try:
            return make(i, built)
        except Exception as e:
            bad.append((i["file"], str(e)))

    with ThreadPoolExecutor(3) as pool:
        done = [x for x in pool.map(safe, items) if x]
    BUILT.write_text(json.dumps(built, indent=1))
    (OUT / "items.json").write_text(json.dumps(done, ensure_ascii=False, indent=1))
    print(len(items), "in catalog,", len(done), "built,", round(sum(i["mb"] for i in done)), "MB, errors:", bad)
    sys.exit(bool(bad))
