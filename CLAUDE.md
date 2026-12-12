# Instructions for the agent

The user wants to post last year's phone videos to TikTok. Walk them through the steps in `README.md` one at a time and show the result after each.

First, ask these in one list and adapt the steps to the answers:
- Phone: iPhone or Android? Computer: macOS, Linux or Windows (Windows → use WSL)?
- Where are the videos: on the phone, iCloud, Google Photos, Dropbox/Drive, an external disk? Pick the matching export from README step 1; for cloud, ask the user to download the folder themselves (they log in, not you).
- Which year, and roughly how many videos and GB? Is there enough free disk space for a copy?
- Where will they post (TikTok, Instagram Reels, Shorts) and in which language should the texts be? Change the language rule in `prompts/3-catalog.md` if not English.
- Server: do they have one (provider, Ubuntu/Debian?, ssh user root or sudo)? A domain they can point at it? No server → say what it costs (a $4–6/month VPS + a subdomain) and let them decide; don't sign up or pay for them.

1. No `kit.env` → ask for `SRC_DIR`, `YEAR`, `HOST`, `DOMAIN` and write it following `kit.env.example`. Check `python3 --version` (3.9+ needed) and `ffmpeg -version`.
2. Explain how to export videos from their phone (README, step 1) → `python3 collect.py <folder>`.
3. Step 2: follow `prompts/2-sort-private.md`. Step 3: follow `prompts/3-catalog.md`.
4. `python3 build.py`. The user types the password themselves: `python3 set_password.py` in their own terminal. Then `./deploy.sh`.
5. After posting → `python3 sync.py`.

Rules:
- Never delete videos, only `mv`. Never send originals anywhere: only copies from `out/` go to the server.
- The user decides every unclear "private or not" case.
- Never commit `kit.env`, `catalog.json`, `out/`, `sheets/`, `shots/` (they are in `.gitignore`).
