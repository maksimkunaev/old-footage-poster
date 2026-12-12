"""Posting page. Listens on 127.0.0.1; nginx serves the files via X-Accel-Redirect."""
import hashlib, hmac, json, os, re, secrets, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, quote, unquote, urlparse

ROOT = Path(os.environ.get("POSTS_ROOT", "/opt/posts"))
STATE = ROOT / "state" / "posted.json"
PASSED = ROOT / "state" / "passed.json"
META, SHOTS = ROOT / "state" / "meta.json", ROOT / "state" / "shots"  # {video: {note, shots: [file]}}
SHOTS.mkdir(parents=True, exist_ok=True)
MAX_SHOT, MAX_SHOTS, MAX_NOTE = 5_000_000, 10, 5000
AUTH = json.loads((ROOT / "auth.json").read_text())
ITEMS = json.loads((ROOT / "items.json").read_text())
NAMES = {i["name"] for i in ITEMS}
MUTE = {i["name"] for i in ITEMS if i.get("speech")}
DIRS = {"t": "thumb", "q": "mute"}
PAGE = (ROOT / "index.html").read_bytes()
LOCK, FAILS, DAYS = threading.Lock(), {}, 180


def sign(exp):
    return f"{exp}.{hmac.new(AUTH['key'].encode(), str(exp).encode(), 'sha256').hexdigest()}"


def read(p):
    return json.loads(p.read_text()) if p.exists() else {}


def save(p, d):
    tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps(d, ensure_ascii=False, indent=1))
    tmp.replace(p)


class H(BaseHTTPRequestHandler):
    server_version, sys_version = "posts", ""

    def log_message(self, *a):
        pass

    def out(self, code, body=b"", ctype="application/json", **head):
        if not isinstance(body, bytes):
            body = json.dumps(body, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        for k, v in head.items():
            self.send_header(k.replace("_", "-"), v)
        self.end_headers()
        self.wfile.write(body)

    def ok(self):
        for c in self.headers.get("Cookie", "").split(";"):
            k, _, v = c.strip().partition("=")
            exp = v.partition(".")[0]
            if k == "s" and exp.isdigit() and int(exp) > time.time() and hmac.compare_digest(v, sign(int(exp))):
                return True
        return False

    def body(self):
        n = int(self.headers.get("Content-Length") or 0)
        try:
            d = json.loads(self.rfile.read(n)) if 0 < n < 40000 else {}
        except ValueError:
            d = {}
        return d if isinstance(d, dict) else {}

    def do_GET(self):
        u = urlparse(self.path)
        if u.path == "/":
            return self.out(200, PAGE, "text/html; charset=utf-8")
        if not self.ok():
            return self.out(401, {"error": "login"})
        if u.path == "/api/items":
            p, m, x = read(STATE), read(META), read(PASSED)
            return self.out(200, [{**i, "posted": p.get(i["name"]) or i.get("posted0") or None, "passed": x.get(i["name"]), "note": "", "shots": [], **m.get(i["name"], {})} for i in ITEMS])
        kind, _, name = u.path.lstrip("/").partition("/")
        name = unquote(name)
        if kind == "s" and re.fullmatch(r"[0-9a-f]{24}\.jpg", name) and (SHOTS / name).exists():
            return self.out(200, (SHOTS / name).read_bytes(), "image/jpeg")
        base = name[:-4] if kind == "t" and name.endswith(".jpg") else name
        if kind in ("v", "d", "t") and base in NAMES or kind == "q" and base in MUTE:
            head = {"X_Accel_Redirect": f"/_files/{DIRS.get(kind, 'media')}/{quote(name)}"}
            if kind in "dq":
                head["Content_Disposition"] = f"attachment; filename*=UTF-8''{quote(name)}"
            return self.out(200, b"", "image/jpeg" if kind == "t" else "video/mp4", **head)
        self.out(404, {"error": "not found"})

    def shot(self, name):
        n = int(self.headers.get("Content-Length") or 0)
        if not 0 < n <= MAX_SHOT:
            return self.out(413, {"error": "screenshot is over 5 MB"})
        b = self.rfile.read(n)
        if len(b) != n or b[:3] != b"\xff\xd8\xff":
            return self.out(400, {"error": "not an image"})
        with LOCK:
            m = read(META)
            e = m.setdefault(name, {"note": "", "shots": []})
            if len(e["shots"]) >= MAX_SHOTS:
                return self.out(400, {"error": f"already {MAX_SHOTS} screenshots"})
            f = secrets.token_hex(12) + ".jpg"
            (SHOTS / f).write_bytes(b)
            e["shots"].append(f)
            save(META, m)
        self.out(200, {"shots": e["shots"]})

    def do_POST(self):
        u = urlparse(self.path)
        if u.path == "/api/shot":
            name = parse_qs(u.query).get("name", [""])[0]
            if not self.ok():
                return self.out(401, {"error": "login"})
            return self.shot(name) if name in NAMES else self.out(404, {"error": "not found"})
        d = self.body()
        if self.path == "/api/login":
            ip = self.headers.get("X-Real-IP", "?")
            with LOCK:
                FAILS[ip] = [t for t in FAILS.get(ip, []) if t > time.time() - 900]
                if len(FAILS[ip]) >= 10:
                    return self.out(429, {"error": "too many attempts, wait 15 minutes"})
            h = hashlib.pbkdf2_hmac("sha256", str(d.get("password", "")).strip().encode(), bytes.fromhex(AUTH["salt"]), 600_000).hex()
            if not hmac.compare_digest(h, AUTH["hash"]):
                with LOCK:
                    FAILS[ip].append(time.time())
                return self.out(403, {"error": "wrong password"})
            s = sign(int(time.time()) + DAYS * 86400)
            return self.out(200, {"ok": 1}, Set_Cookie=f"s={s}; Max-Age={DAYS * 86400}; Path=/; HttpOnly; Secure; SameSite=Strict")
        if not self.ok():
            return self.out(401, {"error": "login"})
        if self.path in ("/api/posted", "/api/passed") and d.get("name") in NAMES:
            with LOCK:
                f = STATE if self.path == "/api/posted" else PASSED
                p = read(f)
                if d.get("on"):
                    p.setdefault(d["name"], int(time.time()))
                else:
                    p.pop(d["name"], None)
                save(f, p)
            return self.out(200, {f.stem: p.get(d["name"])})
        if self.path in ("/api/note", "/api/shot/delete") and d.get("name") in NAMES:
            with LOCK:
                m = read(META)
                e = m.setdefault(d["name"], {"note": "", "shots": []})
                if self.path == "/api/note":
                    if not isinstance(d.get("note"), str) or len(d["note"]) > MAX_NOTE:
                        return self.out(400, {"error": "note is too long"})
                    e["note"] = d["note"]
                elif d.get("shot") in e["shots"]:
                    e["shots"].remove(d["shot"])
                    (SHOTS / d["shot"]).unlink(missing_ok=True)
                save(META, m)
            return self.out(200, e)
        self.out(404, {"error": "not found"})


if __name__ == "__main__":
    ThreadingHTTPServer(("127.0.0.1", int(os.environ.get("PORT", 8790))), H).serve_forever()
