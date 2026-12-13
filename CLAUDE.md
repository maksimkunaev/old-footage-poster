# Instructions for the agent

The user wants to post last year's phone videos to TikTok (or Reels/Shorts) without importing their whole gallery anywhere. You run this kit for them, step by step, as described in `README.md`. Show the result after each step.

## 0. If you got only this file or a link to it
Clone the repo and work inside it: `git clone https://github.com/maksimkunaev/old-footage-poster && cd old-footage-poster`. Then read `README.md`.

## 1. Find out yourself, don't ask
Check these with commands and only report what is missing or wrong:
- OS and shell (`uname -a`); on Windows, use WSL.
- `python3 --version` (3.9+), `ffmpeg -version`, `ffprobe`, `rsync`, `ssh`. Missing → install them (`brew install ffmpeg`, `apt install ffmpeg`) and tell the user what you installed.
- Free disk space (`df -h ~`) against the size of the videos once you know where they are.
- Server access: `~/.ssh/config`, `ssh -o BatchMode=yes <host> 'whoami; cat /etc/os-release | head -2'`. Root or passwordless sudo, Ubuntu/Debian — check, don't ask.
- DNS: `dig +short <domain>` must return the server IP before `deploy.sh`.
- Server already in use: `ss -ltnp | grep -E ':(80|443) '`. Something other than nginx on 80/443 (Apache, Caddy, Docker) → stop and tell the user; `deploy.sh` installs nginx and would clash.
- Video dates, duration, GPS, HDR: `ffprobe`. Contents: contact sheets (step 2).
- Anything already done: `kit.env`, `catalog.json`, `out/`, `sheets/` exist → continue from there, don't start over.

## 2. Ask only what you can't know, in one message
- Where are the videos: still on the phone (iPhone or Android?), iCloud, Google Photos, Dropbox/Drive, a disk? If they are in a cloud, the user downloads them (they log in, not you); give them the exact clicks from README step 1.
- Whole year, or only videos they pick on the phone? Picked → they export just those and you set `YEAR=any`. Otherwise which year (default: last year).
- Language of on-screen texts and captions (default: English; otherwise change the rule in `prompts/3-catalog.md`).
- Server and domain to use, only if you didn't find them. No server → say the cost (a $4–6/month VPS + a subdomain) and let them decide; never sign up or pay for them.

Fill `kit.env` from `kit.env.example` with the answers yourself.

## 3. Steps
1. Export: the user copies videos to a folder (README step 1) → `python3 collect.py <folder>`.
2. Private videos: follow `prompts/2-sort-private.md`.
3. Catalog: follow `prompts/3-catalog.md`; show the top 10 and let the user edit texts.
4. `python3 build.py`.
5. Password: the user runs `python3 set_password.py` in their own terminal and types it; you never see or store it.
6. `./deploy.sh`, then open `https://DOMAIN` and check you get the login page.
7. The user posts from their phone (README step 7). Afterwards: `python3 sync.py`.

If a step fails, read the error, fix it, rerun; ask the user only if it needs their login, password, payment or a decision.

## Rules
- Never delete videos, only `mv`. Never send originals anywhere: only copies from `out/` go to the server.
- The user decides every unclear "private or not" case.
- Never commit `kit.env`, `catalog.json`, `out/`, `sheets/`, `shots/` (they are in `.gitignore`).
