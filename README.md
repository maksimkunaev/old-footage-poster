# old-footage-poster

Post all your unposted golden content to social media.

## The idea
New videos feel scary to post: they all seem bad. Last year's videos look great, though. It's almost like someone else shot them, so posting them is easy.

This kit takes every video from your phone for one year. An agent (Claude Code) sets aside the private ones and writes on-screen text and a caption for each of the rest. A script compresses them for TikTok and uploads them to your own password-protected server. Then, from your phone: open the site → download a video → copy the text → post it → tap "Posted" → add a stats screenshot and a note. Later you compare views against the agent's scores.

Privacy: originals never leave your computer. Only compressed copies with no GPS go to your server, and only the videos you kept after step 2. In steps 2–3 the agent looks at contact sheets (6 small frames per video), so those frames, private ones included, are sent to the AI model, like anything you show Claude.

## What you need
- macOS or Linux, `python3` (3.9+), `ffmpeg` (`brew install ffmpeg`).
- [Claude Code](https://claude.com/claude-code) for steps 2 and 3.
- An Ubuntu/Debian server (any $4–6/month VPS) with ssh key login as `root` or as a user with passwordless `sudo` (e.g. `ubuntu`). Ports 80 and 443 open (in the provider's firewall too).
- A domain or subdomain whose A record points to the server IP (needed for HTTPS).
- On Linux, iPhone HDR videos may look pale: `build.py` corrects HDR well only on macOS.
- Once: `cp kit.env.example kit.env` and fill it in.

## Steps: in → out

| # | Component | Who | In | Out |
|---|---|---|---|---|
| 1 | `collect.py` | script | phone export folder | `SRC_DIR`: videos from `YEAR` (or all with `YEAR=any`), no duplicates |
| 2 | `contact_sheets.py` + `prompts/2-sort-private.md` | Claude Code, you decide | `SRC_DIR` | `sheets/*.jpg`; private videos in `SRC_DIR/_not_for_posting/<reason>/` |
| 3 | `prompts/3-catalog.md` | Claude Code, you edit | `SRC_DIR`, `sheets/` | `catalog.json`: on-screen text, caption, hashtags, score, auto edits |
| 4 | `build.py` | script | `catalog.json`, `SRC_DIR` | `out/media` (up to 1080p, H.264, no GPS, trim/rotation from `edit`; brightness/colour too if `COLOR=on`), `out/thumb`, `out/mute`, `out/items.json` |
| 5 | `set_password.py` | you | password (you type it) | `out/auth.json` (hash only) |
| 6 | `deploy.sh` | script | `out/`, `serve.py`, `index.html`, `kit.env` | site at `https://DOMAIN` |
| 7 | posting | you, on your phone | the site | video on TikTok; mark, screenshot and note on the server |
| 8 | `sync.py` | script | server | `catalog.json` with `posted`/`note`/`shots`; original moved to `SRC_DIR/_posted/` |

### 1. Get the videos off your phone
- **iPhone + Mac.** Connect by cable → open Image Capture → pick the phone → select the videos → "Download" to a folder such as `~/phone-export`. Or: Photos → Videos album → select → File → Export → "Export Unmodified Original". If your videos are in iCloud, turn on "Download Originals to this Mac" first.
- **Android.** Connect by cable → "File transfer" mode → copy `DCIM/Camera` (on a Mac use [OpenMTP](https://openmtp.ganeshrvel.com)). Or: Google Takeout → Google Photos.
- Then: `python3 collect.py ~/phone-export`. It keeps only videos shot in `YEAR` (by capture date), skips duplicates and copies them to `SRC_DIR`. Don't want to export the whole gallery? Select just the videos you like on the phone, export only those and set `YEAR=any`. The export folder is left untouched.

### 2. Set aside the private videos
Run `claude` in this folder → paste `prompts/2-sort-private.md`. The agent builds contact sheets (6 frames per video), looks at them and moves private videos into `_not_for_posting/`. It asks you about unclear cases and deletes nothing.

### 3. Catalog
Paste `prompts/3-catalog.md`. The agent writes `catalog.json` (format: `catalog.example.json`). Edit the texts yourself: the agent's are often bland.

### 4–6. Build and deploy
```bash
python3 build.py
python3 set_password.py
./deploy.sh
```
On the first run `deploy.sh` installs nginx and certbot (HTTPS from Let's Encrypt), creates the `posts` service and the site. Running it again updates videos and texts and keeps the marks on the server. New videos → add them to `catalog.json` → `build.py` → `deploy.sh`.

### 7. Post
Open `https://DOMAIN` on your phone and log in (the login lasts 180 days). Tabs: "To post", "Done", "Skipped". Each card has the video, "On-screen text", "Caption" and "Tags", each with a ⧉ copy button. Below: "Download", "Download muted" (if the video has `speech` set), "Posted", "Skip". Posted videos get "Add screenshot" and "Note" (views, what you noticed). Variants of one moment (`group`) show as a strip; you can post several.

### 8. Pull the marks back
`python3 sync.py` copies marks, notes and screenshots from the server into `catalog.json` and moves posted originals to `_posted/`. After 10 posts, compare `score` with real views.

## Files
| File | What it is |
|---|---|
| `kit.env.example` | settings: `SRC_DIR`, `YEAR`, `HOST`, `DOMAIN`, `PORT` |
| `common.py` | reads `kit.env`, runs commands |
| `collect.py`, `contact_sheets.py`, `build.py`, `set_password.py`, `sync.py` | steps 1, 2, 4, 5, 8 |
| `deploy.sh` | step 6 |
| `serve.py` | site server: plain Python, no dependencies, listens on `127.0.0.1:PORT`, nginx serves the files; password (PBKDF2 + cookie), marks in `/opt/posts/state/` |
| `index.html` | the phone page |
| `catalog.example.json` | sample catalog |
| `prompts/` | Claude Code prompts for steps 2 and 3 |
| `CLAUDE.md` | instructions for the agent |

## Security
- Never share `kit.env`, `out/`, `catalog.json`, `sheets/` or `shots/` (they are in `.gitignore`).
- Videos and thumbnails are not served without login (401). After 10 wrong passwords, login is locked for 15 minutes.
- The site is hidden from search engines (`noindex`).
- The server process runs as a separate `posts` user and can write only to `/opt/posts/state`.
