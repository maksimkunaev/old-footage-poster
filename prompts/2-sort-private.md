# Claude Code prompt: step 2, set aside private videos

Open Claude Code in the kit folder and paste the text below.

---

I want to post my phone videos from last year to TikTok. The originals are in `SRC_DIR` from `kit.env`. Help me set aside the ones that must not be posted.

1. Run `python3 contact_sheets.py`. It makes `sheets/<name>.jpg` for every video: 6 frames in one image. Look at these images, not the whole videos.
2. Go through every sheet. If the image doesn't tell you what can be heard, transcribe the audio (`ffmpeg` → whisper, if installed) or ask me.
3. Move what must not be posted into `SRC_DIR/_not_for_posting/<reason>/` (use `mv`, delete nothing):
   - `private` — nudes, documents, screens with chats or passwords, home address, medical;
   - `friends_not_me` — other people in close-up and I'm not in it (no consent to post);
   - `family` — family and kids;
   - `saved_from_tiktok` — other people's videos saved from TikTok or Instagram (watermark visible);
   - `saved_from_screen` — screen recordings of other people's content;
   - `duplicates_and_raw` — duplicates and raw versions of an edited video;
   - `ai_generated` — generated videos, if I don't want to post them.
4. Don't move unclear cases yourself: give me a list "file → what's in it → why unsure" and wait for my answer.
5. At the end show a "Skipped: file → reason → what's in frame" table and count how many are left in `SRC_DIR`.

I make the decisions about my videos. When in doubt, ask.
