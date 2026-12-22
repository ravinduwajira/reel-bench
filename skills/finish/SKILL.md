---
name: finish
description: The last step for every video made on this computer, and the copyright-free audio library. Finishes a rendered MP4 for YouTube, Shorts, Reels or TikTok (voice clean-up, -14 LUFS loudness, film look, music that ducks under the voice, optional 2x for YouTube), checks it (hook, dead air, black frames, app-UI safe zones, length, shape), makes a thumbnail and writes the title, description and tags. Also finds CC0 sound effects and ambience and composes original music. Use after any video skill renders, or when the user asks to finish, polish, master, add music or sound effects to, make a thumbnail for, or check a video.
---

# /finish - publish-ready videos and copyright-free sound

Every video skill on this computer ends here. Run it after the final render, before telling the user the video is done.

```bash
PY=/c/Python313/python.exe            # Git Bash; from PowerShell use: python
T="$HOME/claude-video-skills/finish/tools"
```

## 1. Sound: only copyright-free, so the user can monetise

The user monetises. **Never put music, a sound or a voice in a video unless it is one of these:**
1. original music composed by code: `"$PY" "$T/audio.py" music --mood <mood> --dur <s> --out music.wav`
   (moods: wonder, pastoral, tender, playful, tension, chase, sad, triumph, night, mystery; `--seed N` for another
   take, `--intensity 0.3-0.9`). Nobody else owns it. This is the default for all music.
2. a file in the library `~/claude-video-skills/library/` (sfx, ambience), every one CC0 or public domain, with its
   licence and source page recorded in `licenses.json`. `"$PY" "$T/audio.py" list [word]` shows what is there.
3. a new sound fetched on demand: `"$PY" "$T/audio.py" find "<what>" [--kind sfx|ambience] [--n 3]`. It only takes CC0 or
   public-domain files from Openverse and records each licence. If nothing suitable comes back, try other words
   (e.g. "swoosh" for "whoosh"), or skip the sound; never take a file from anywhere else.
4. the user's own file, only when they give it and say they have the rights.
5. voices made on this computer (Kokoro, explainroo) or the user's own recording.

Never download from YouTube, Pixabay, Spotify, TikTok or any site by hand, never use "royalty-free" or CC BY / NC / ND
files, and never use a famous song, even a few seconds. Name the sources used in the final report.

**Using sound well:** a whoosh or swoosh on cuts and big text hits (low, about -18 dB), an impact on the key word of
a hook, a soft ambience bed under story scenes (birds for morning, crickets for night, rain for sad), a sting
(`audio.py music --sting magic|surprise|sad|triumph|swell|stab|plunk`) on a reveal. Fewer, well-placed sounds beat
many. Music sits well under the voice: the finishing step ducks it automatically.

## 2. Finish the video

```bash
"$PY" "$T/finish.py" <video.mp4> --for <reels|shorts|tiktok|youtube> [--music <file|mood>] [--thumb "2-5 WORDS"] [--thumb-style clean] [--upscale]
```

- Replaces the video with the finished one (original kept in `_raw/`), and writes `<name>.thumb.jpg`,
  `<name>.check.jpg` and `<name>.report.txt` next to it.
- Sound: voice high-pass, de-ess and gentle compression, loudness -14 LUFS, peaks under -1.5 dBTP (what YouTube,
  Instagram and TikTok expect). `--music` adds a bed that ducks under speech: a mood composes it, a file uses it.
  Skip `--music` when the video already has its music (cinecode and explainroo videos do).
- Picture: `--look film` (default: light grade and soft vignette), `clean` for text-led or UI videos, `none`.
  `--grain 3` only if the user wants grain.
- `--upscale` for YouTube uploads of finished 1080p videos (YouTube streams 4K uploads at higher quality). It is slow:
  only for long-form YouTube when there is time.
- `--thumb-style clean` (blurred background, headline centred) for text-led videos such as /motivation;
  the default `title` style for videos with characters or scenes. `--thumb-at <s>` picks a moment by hand.
- Re-check an already finished file: `--check-only`.

## 3. Check before you deliver (always)

Read `<name>.report.txt` and LOOK at `<name>.check.jpg` and `<name>.thumb.jpg` with the Read tool. Fix and re-render
when:
- **hook**: the first 2 seconds are a title card, a black frame or nearly still. Shorts must open on the picture and
  the problem/claim, with movement or a sound in the first second. Long videos open on the strongest moment (a cold
  open), the title can come after.
- **safe zones** (red in the check sheet): captions, faces or key words under the app's buttons on vertical videos.
- **dead air**: silent stretches over 1.5 s that are not a deliberate pause.
- **loudness** far from -14 LUFS, black frames in the middle, wrong shape or too long for the platform.
- **thumbnail**: the picture is clear at phone size, one face or one subject, 2 to 5 words of text, nothing important
  hidden by the text. If the auto-picked frame is weak, pass `--thumb-at`. For 16:9 YouTube, a thumbnail with a
  bright centre strip and blurred or dimmed sides reads as a 9:16 crop, so never ship one. Draw a full-bleed
  16:9 picture instead. A /stick-figure video uses that skill's drawn thumbnail (`engine/tools/thumb.js`).

## 4. Title, description and tags

Write `<name>.publish.md` next to the video:
```
# Title (under 60 characters; the promise or question of the video, no clickbait it doesn't keep)
## Description
2-3 sentences on what the viewer gets. For long videos, chapters with times (00:00 Intro ...).
Sounds and music: original music made for this video; sound effects CC0 (public domain).
## Tags / hashtags
5-10 specific tags; for Shorts/Reels/TikTok 3-5 hashtags.
```
Keep it honest: no invented facts, no fake quotes, no "true story" for fiction.

## 5. Shorts that loop

For Shorts, Reels and TikTok, end on a frame or line that flows back into the first one (the last words lead into
the first, or the last shot matches the first), so a replay feels seamless. Keep shorts 20 to 45 s unless the story
needs more.

## Report to the user

The video path, length, platform, loudness, any warnings left (and why), the thumbnail path, the publish text path,
and the audio sources (original music / CC0 library files).

## Sinhala and other complex scripts

Thumbnail text in Sinhala is drawn with Noto Sans Sinhala through ffmpeg (Pillow can't join Sinhala letters). When the
video has burned-in captions, pass `--thumb-image <clean photo>` so the thumbnail has no caption in it.
