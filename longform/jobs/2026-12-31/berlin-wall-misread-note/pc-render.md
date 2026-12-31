# PC render brief: The Long Fuse, Episode 1 test (Berlin Wall)

User's go-ahead (Dec 31, 2026, 2:43 PM CT): "Let's do a test video with #1" (#1 = The Long Fuse, graphic-novel look).
Post, upload, schedule, or create nothing on YouTube or Buffer. Don't install anything new without the user's yes; use what's on the PC.
Run it after the CareerSaathi jobs, never alongside them (voice.py unloads ComfyUI models).

## Inputs (this folder)
- `script.json`: 76 narrator lines, free timing (`gap` seconds after each line). Same narrator voice every episode.
- `storyboard.json`: 58 shots, each with `type`, `line` (the script line it starts on), keyframe_prompt, motion, on_screen, sfx.
- `script.md`, `factcheck.json`: for reference. Don't change any wording or number; the fact check passed on this exact text.

## Output
- 16:9, 1920x1080 (render at 1280x720 or 1472x832 and upscale), 24 or 30 fps, about 10:45 long, -14 LUFS.
- `final.mp4` and `thumb.png` (1280x720): a hand holding a typed note with SOFORT circled in amber, a crack up the Wall behind it. Title text "THE NOTE THAT OPENED THE WALL" or none.
- `qa.json` with the checks below, and a frame sheet of 12 frames.

## Look (every keyframe)
Hand-inked graphic novel, muted watercolor wash, slate grey + night blue + one amber accent, paper grain, stylized, never photo-real.
The style suffix is already on every prompt. If the anime model can't hold this look, say so with 4 sample stills before rendering the rest.
Real people (Schabowski, Honecker, Genscher, Jäger) are drawn as generic stylized figures, not likenesses.

## By shot type
- `still-parallax` (25): one keyframe, then slow push-in or lateral drift in FFmpeg, held for the line's length. No Wan.
- `wan-clip` (14): keyframe + Wan 2.2 I2V, 4-5 s, first 68 frames only; hold the last frame or slow-push it if the line runs longer.
- `map-anim` (10) and `text-card` (9): draw in code (maps as flat paper-texture shapes with an amber fuse line; typed text on torn paper strips). Use `on_screen` text exactly as written.
- Timing: each shot starts with its `line` and lasts until the next shot's line. Re-time to the real voice.

## Sound
Narrator voice (the one the user picked for CareerSaathi narration). Quiet original-feel bed (soft piano/strings or what's on the PC); duck under voice; quiet for shot 11 (140 candles).

## Checks before calling it done
- Every word of the script is spoken (whisper check) and no line was cut.
- No gore, no blood, no readable flags or real logos, no garbled text in pictures.
- Faces and hands clean in the 14 clips; no hallucinated images in clip tails.
- On-screen numbers match the script exactly (Aug 13 1961, 140, ~700, ~15,000, ~17,000, 70,000+, 200,000+, 6 pm, 7:30, 35, 9:20, 11:30, ~20,000, Oct 3 1990).
- Loudness -14 LUFS ±1, peak under -1 dBFS.

## Report back
Send the user the video and thumbnail, total render time, and any shots that failed or were simplified.
