"""Step 2 (for the agent). Each video in SRC_DIR → sheets/<name>.jpg: 6 frames in a 3×2 grid, plus duration.
The agent looks at images instead of videos: cheaper and faster. In: SRC_DIR. Out: sheets/*.jpg + sheets/index.json."""
import json
from pathlib import Path

from common import HERE, env, run
from collect import EXT

if __name__ == "__main__":
    src = Path(env()["SRC_DIR"]).expanduser()
    out = HERE / "sheets"
    out.mkdir(exist_ok=True)
    index = []
    for p in sorted(src.iterdir()):
        if p.suffix.lower() not in EXT:
            continue
        sec = float(run("ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", p) or 0)
        sheet = out / (p.stem + ".jpg")
        if not sheet.exists() and sec > 0:
            step = max(sec / 6, 0.05)
            run("ffmpeg", "-nostdin", "-v", "error", "-y", "-i", p, "-vf",
                f"fps=1/{step:.3f},scale=320:-2,tile=3x2", "-frames:v", "1", "-q:v", "4", sheet)
        index.append({"file": p.name, "sheet": sheet.name, "sec": round(sec, 1)})
        print(p.name, round(sec, 1), "s")
    (out / "index.json").write_text(json.dumps(index, ensure_ascii=False, indent=1))
    print(len(index), "contact sheets →", out)
