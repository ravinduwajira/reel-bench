---
name: short-story
description: Makes animated short films and short stories as MP4 - a hand-painted storybook cartoon with characters (people and animals) who walk, talk and act in painted places, a camera that frames and moves like a film, voiced dialogue and narration, a music score, sound effects and captions. Short (9:16 for Reels, Shorts or TikTok, 30 to 90 s) or long (16:9 for YouTube, 2 to 15 minutes, in scenes). Free and local - voices from Kokoro on this computer, everything else drawn by code (cinecode engine), no watermark, no API key. Use when the user asks for a short film, short story, animated story, fable, bedtime story, kids' story, cartoon, moral story or "turn this story into a video".
---

# Short story films (cinecode + free local voices)

This skill makes a finished animated film with the **cinecode** engine and replaces its only paid part (Gemini voices) with
**Kokoro voices made on this computer**. The whole method for writing, staging and reviewing a film is cinecode's own skill;
this file says what to do differently here. **Read both before starting.**

## Paths (Windows, Git Bash)

```bash
CINECODE="$HOME/claude-video-skills/stories/cinecode"
CC="node $CINECODE/bin/cinecode.mjs"                              # the cinecode CLI (use this, `cinecode` may not be on PATH)
KV="node $HOME/claude-video-skills/short-story/tools/kokoro-voice.mjs"   # free voices
export PATH="$PATH:$LOCALAPPDATA/Microsoft/WinGet/Packages/Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe/ffmpeg-9.1-full_build/bin"
```

The method: `$CINECODE/.claude/skills/cinecode/SKILL.md` (and its `references/`). Read it now and follow it, with the
changes below. Where it says `cinecode <cmd>`, run `$CC <cmd>`; where it says `CINECODE/` or `${CLAUDE_SKILL_DIR}/../../..`,
use `$CINECODE/`; `${CLAUDE_SKILL_DIR}` there means `$CINECODE/.claude/skills/cinecode`.

## Ask first (one short message, unless the request already says)

1. The story: an idea, a fable, a moral, or the user's own written story (keep their words if they wrote it).
2. **Short or long.** Short = vertical 9:16, 30-90 s, one or two places, 2-3 characters, one clear turn.
   Long = 16:9, 2-15 minutes, several scenes, a beginning, middle and end.
3. Who it is for (kids, everyone) and the language of the voices (Kokoro speaks English best; American and British voices).
4. Anything they want to keep: names, a moral, a last line, their own voice recording or music.

Then show the logline, cast (character, rig, voice) and scene list in a few lines and wait for a go-ahead
(cinecode's checkpoint). If the user said "just make it", skip the wait and list your choices at the end.

## What is different here

1. **Work in the current folder.** `$CC new <slug> --title="…"` creates `films/<slug>/` there.
2. **Shape.** In `film.json`:
   - short: `"format": { "width": 1080, "height": 1920, "fps": 24, "captions": "dialogue" }`. Frame people `full` or
     `medium`, rarely `wide` (small in a tall frame). **No opening card** (no `titles.open`) and no end card: the
     first shot starts on a character doing something, with `"fadeIn": 0`, and the problem is clear within 3 s.
     Captions in vertical films sit above the app's button zone automatically (engine patched on this computer).
   - long: `"format": { "width": 1920, "height": 1080, "fps": 24, "captions": "dialogue" }` (the default).
3. **Voices - free, never Gemini.** Still give every speaker a Gemini voice name in `film.json` `voices` (the engine
   needs one, and it picks the Kokoro voice): Sulafat → af_heart (warm female storyteller), Charon → am_onyx (deep male
   narrator), Sadaltager → bm_george (wise British male), Gacrux → bf_emma (grandmotherly), Puck → am_puck (playful boy),
   Leda → af_bella (young girl), Algenib → bm_daniel (gruff), Fenrir → am_fenrir (excitable), Zephyr → af_sky (light
   young woman), Achird → am_liam (kind young man). The full map is at the top of `tools/kokoro-voice.mjs`.
   To pick a Kokoro voice yourself, write `films/<slug>/kokoro.json`:
   `{ "voices": { "narrator": "bm_george", "pip": "af_bella" }, "speed": 1.0, "speeds": { "tortoise": 0.85 } }`.
   Kokoro voices: af_heart af_bella af_nicole af_sarah af_sky af_nova af_river af_jessica af_kore af_aoede af_alloy
   am_michael am_onyx am_adam am_eric am_liam am_puck am_fenrir am_echo am_santa bf_emma bf_isabella bf_alice bf_lily
   bm_george bm_lewis bm_daniel bm_fable. Children: af_bella, af_nicole or am_puck at speed 1.05.
   - Make the voices with **`$KV films/<slug>`**, never `cinecode voice`. `$KV films/<slug> --list` shows what is
     cached. Run `$KV` again after **any** change to a line's words, speaker, voice or tone, before `sheet`, `animatic`
     or `render`: a line with no cached voice makes render ask for GEMINI_API_KEY and stop.
   - Tone words in `film.json` do nothing for Kokoro; carry emotion in the words and punctuation ("Wait... wait!").
     Kokoro's read is flat-ish, so keep lines short and give the narrator the long sentences.
   - Listen for mispronounced names: if Kokoro says a name wrong, add `"speak": "<respelling>"` to that line.
   - Give every character a clearly different voice (male/female, American/British, speed 0.9-1.1). Narrator lines
     carry the long sentences; characters speak in 3 to 10 words. Write emotion into the words: "No. No, no, no!" and
     "...okay." act better than a tone note.
   - More expressive voices: if the user has a free Gemini key (`GEMINI_API_KEY` set), offer `cinecode voice` instead
     of `$KV` for that film (Gemini follows the tone words). Never ask for the key in chat.
   - The user's own recording: convert it with ffmpeg to a 24 kHz mono 16-bit WAV and copy it over the line's cached
     `.wav` in `films/<slug>/voices/` (the `.json` next to it keeps the text), then delete `"env"` from that json.
4. **No watermark, ever.** No channel name, credit, logo or URL anywhere in the picture. The title card and "The End"
   are fine. The user's standing rule.
5. **Music and sound** are made by cinecode's own code: score, stings, sound effects and each place's ambience.
   All of it is copyright-free (made by code, nothing downloaded). Use the score's moods and stings for the turns of
   the story and give key actions a sound beat. If the user gives their own licensed music file, pass it to the
   finishing step as `--music <file>`. Never any other music or sound (see `/finish`).
6. **Rendering is slow:** about 13 times the film's length on this PC (a 32 s film took 7.5 min). Use `$CC sheet` and
   `$CC animatic` while working, `$CC render films/<slug> --from=… --to=…` to check one scene, and only then the full
   render. For a long film, tell the user the expected time before the full render (10 min of film ≈ 2+ hours) and run
   it in the background.
7. **Finish and deliver:** copy `films/<slug>/out/<slug>.mp4` to the current folder as `<slug>.mp4`, then run `/finish`
   (read it): `finish.py <slug>.mp4 --for <reels|shorts|tiktok|youtube> --thumb "<2-5 word hook>"` (look `film`, no
   `--music`). Look at the check sheet and thumbnail, fix what the report flags, write `<slug>.publish.md`, and give
   the path, length and size.
8. **A series.** When the user wants several films with the same characters, keep `series.md` in the working folder:
   each recurring character's rig, params (colours, clothes, hair, scale), voice and Kokoro voice, personality and
   catch-phrase, and the places used. Reuse it exactly in every film so the characters look and sound the same.
   Shared new characters and places go in `cinecode/rigs` and `cinecode/kits` in the working folder (see
   cinecode's step 6), so every film can use them.
9. **New places and characters.** When the story needs a place cinecode lacks (a village street, a temple, a
   beach, a paddy field, a market, a classroom, a city), build it with `/cinecode:build-kit`; a missing character or
   prop with `/cinecode:build-rig`; weather or light with `/cinecode:build-effect`. Each ends in its verify gate.

## Writing the story (short and long)

- One want, one obstacle, one turn, one final image that answers the first one. Show, then let a character say less.
- Short: the problem lands in the first 3 seconds, the turn at about two thirds, a last line under 8 words.
- Long: three acts as scenes; each scene ends on a change. A narrator links scenes in one or two sentences. Repeat a
  line or image from the start at the end with a new meaning.
- A moral, if the user wants one, is shown by the ending; the narrator may say it once, in the last shot.
- Never copy a known film, show or book's characters or plot; retelling an old public-domain fable (Aesop, folk tales)
  is fine, in your own words.
- No invented "true story" claims and no real people.

## Other story skills installed

- `/cinecode` - the same engine with Google Gemini voices (more expressive; needs GEMINI_API_KEY, free tier at
  aistudio.google.com). Use it only if the user asks for Gemini voices.
- `/cartoon-3d-short` - 3D cartoon story shorts in Remotion (a bigger setup; voices: see its notes).
- `/video-storytelling` - stories as AI-generated pictures with narration (needs an image API key).
- `/flipbook` - paper, collage, riso and pixel-look animated films without voices (runs through WSL with `flipbook-wsl`).
- `/kinetic-editorial-reel`, `/motivation`, `/explainroo` - text-led reels, not character films.

## Sinhala (සිංහල) videos

When the user wants the video in Sinhala, read the `/sinhala` skill first and follow it: the script, on-screen text,
captions, thumbnail and publish file are in natural Sinhala with Sri Lankan context, and the narration is the user's
OWN recording (no AI voice for Sinhala). Timing comes from `sinhala/tools/sync.py`, not from explainroo word cues.
