# Claude Code prompt: step 3, catalog with texts

Paste into Claude Code after step 2.

---

Create `catalog.json` following `catalog.example.json`: one entry per video left in `SRC_DIR` (ignore the `_not_for_posting` and `_posted` folders). Work from the contact sheets in `sheets/`.

Fields:
- `n` — running number, sorted by capture date;
- `date` — capture date `YYYY-MM-DD` (`ffprobe creation_time`, otherwise the file date);
- `file` — file name in `SRC_DIR`, unchanged;
- `what` — what's in frame, 3–6 words, for me;
- `title` — **on-screen text**. English, lowercase, up to 7 words. A thought or a joke about the shot, not a description. Examples: "the city forgot to wake up" (empty street at night), "pov: the dog decides the route" (walking a dog), "this cloud had plans" (big cloud over a field);
- `caption` — **caption under the video**. Up to 8 words, no hashtags. Write the place as a memory: "Somewhere in Lisbon, a year ago". Take the place from the video's GPS tag (`ffprobe -show_entries format_tags` → `location` or `com.apple.quicktime.location.ISO6709`); if there is none, don't guess the country. No filler like "Quick look around";
- `score` — 3 to 15: hook (will the first second stop a scroll) + watch-through (length, motion) + response (would people share it), each 1–5. It's a guess, not TikTok data;
- `fix` — what to fix before posting ("trim first 2 s", "brighten"), otherwise "as is";
- `group` — if this is a variant of the same moment, the `file` of the main variant; otherwise "";
- `speech` — if you can hear private talk or someone else's music, say what's wrong. The site will then offer a muted download.

Check the JSON is valid: `python3 -m json.tool catalog.json > /dev/null`. Show me the 10 highest-scored entries. I edit the texts.
