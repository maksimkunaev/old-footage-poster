"""Step 8. Server → computer: "Posted" marks, notes and screenshots go into catalog.json.
Posted originals move to SRC_DIR/_posted/, screenshots to shots/.
In: server HOST (from kit.env). Out: updated catalog.json, shots/*.jpg."""
import json, subprocess
from pathlib import Path

from common import CATALOG, HERE, env

cfg = env()
HOST, SRC, SHOTS = cfg["HOST"], Path(cfg["SRC_DIR"]).expanduser(), HERE / "shots"


def pull(name):
    r = subprocess.run(["ssh", "-o", "BatchMode=yes", HOST, f"cat /opt/posts/state/{name} 2>/dev/null || echo {{}}"],
                       stdout=subprocess.PIPE, check=True)
    return json.loads(r.stdout.decode())


if __name__ == "__main__":
    SHOTS.mkdir(exist_ok=True)
    subprocess.run(["rsync", "-a", f"{HOST}:/opt/posts/state/shots/", f"{SHOTS}/"], check=True)
    posted, meta = pull("posted.json"), pull("meta.json")
    cat = json.loads(CATALOG.read_text())
    (SRC / "_posted").mkdir(exist_ok=True)
    for e in cat:
        name = Path(e["file"]).stem + ".mp4"
        group = Path(e["group"]).stem + ".mp4" if e.get("group") else name
        t = posted.get(name)
        if t and not e.get("posted"):
            e["posted"] = t
            src = SRC / e["file"]
            if src.exists():
                src.rename(SRC / "_posted" / e["file"])
            print("posted:", e["file"])
        elif not t and e.get("posted"):
            print("unmarked on the site, still marked in catalog:", e["file"])
        m = meta.get(group)  # one note and one set of screenshots per variant group
        if m and t:
            e["note"], e["shots"] = m["note"], [f"shots/{x}" for x in m["shots"]]
    CATALOG.write_text(json.dumps(cat, ensure_ascii=False, indent=1))
    print("posted total:", sum(1 for e in cat if e.get("posted")), "of", len(cat))
