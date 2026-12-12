"""Step 5. Site password → out/auth.json (PBKDF2 hash + cookie signing key only).
In: python3 set_password.py, you type the password yourself. Out: out/auth.json. The password itself is never stored."""
import getpass, hashlib, json, os, secrets

from common import OUT

if __name__ == "__main__":
    pw = getpass.getpass("Site password: ").strip()
    if len(pw) < 8 or pw != getpass.getpass("Again: ").strip():
        raise SystemExit("passwords differ or are shorter than 8 characters")
    salt = secrets.token_bytes(16)
    h = hashlib.pbkdf2_hmac("sha256", pw.encode(), salt, 600_000).hex()  # works on any python3, incl. macOS built-in
    OUT.mkdir(exist_ok=True)
    f = OUT / "auth.json"
    f.write_text(json.dumps({"salt": salt.hex(), "hash": h, "key": secrets.token_hex(32)}))
    os.chmod(f, 0o600)
    print("done →", f)
