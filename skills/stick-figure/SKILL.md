---
name: stick-figure
description: Makes a code-animated stick-figure explainer from a question or topic, either a reel (9:16, 30 to 45 s) or a long YouTube video (16:9, 3 to 15 minutes, in chapters). A bright cartoon world with thick outlines, stick people with big white heads and faces, constant camera motion, whip transitions, 1 to 2 word captions, a playful underscore and cartoon sound effects, all generated in code and timed to the voiceover word by word. Use when the user runs /stick-figure or asks for a stick-figure, stickman or cartoon "what if" explainer.
---

# /stick-figure

```
┌──────────────────────┐
│   ☀      ☁           │  bright sky, sea, props drawn in code
│      ◯   ◯           │  stick people with big white heads, expressive faces
│     /|\ /|\          │
│     / \ / \  🛢       │
│     eye patch        │  1-2 word captions, lowercase, ~70% down
└──────────────────────┘
```

A worked example comes with it: `engine/template` is a finished 37 s reel, "What if pirate eye patches had nothing to do with missing eyes?"

## First use
This skill's folder is the "Base directory" Claude Code shows when it loads it.
```bash
SKILL_DIR="<base directory of this skill>"
ENGINE="$SKILL_DIR/engine"
KIT=$(python3 -c 'import os,sys;print(os.path.realpath(os.path.join(sys.argv[1],"..","..","kit")))' "$SKILL_DIR")
[ -x "$KIT/.venv/bin/python" ] && [ -d "$KIT/models" ] || bash "$KIT/setup.sh" --voice   # ~1 GB of voice models, once
PY="$KIT/.venv/bin/python"; export NODE_PATH="$KIT/node_modules"
```
Needs ffmpeg, Node and Python 3.9+. To see the example: `cp -r "$ENGINE/template" ~/reels/pirate && bash "$ENGINE/make.sh" ~/reels/pirate`.

## How it fits together
A reel is one folder:
- `script.json`: the voiceover, one sentence per entry.
- `captions.json`: optional text swaps for captions (`{"twenty five": "25"}`).
- `web/shots.js`: the shot list. Each shot is `SHOTS.push({start, end, tr, draw(ctx, lt, t)})` in seconds of the voiceover; `lt` is time inside the shot, `tr` is the transition out (`'whip'` or `'cut'`).
- `web/lib.js` (easing, keyframes `kf`, shapes, text), `web/chars.js` (the stick rig `drawStick`, hats, faces, arm IK, the eye patch), `web/env.js` (sky, clouds, sea, ships, deck, barrels, cannon, lantern, below deck), `web/main.js` (whip blur, vignette, grain, captions). Add new props to `env.js` or a new `env2.js` (list it in `web/index.html`).
- `audio.py`: music and SFX, all synthesised in code and placed in voiceover seconds.

`make.sh` makes the voice, aligns every word (`audio/words_new.json`), mixes the sound, renders the shots in parallel and writes `<folder>/<folder name>.mp4`.

**Timing:** `audio/words_ref.json` is the voice the shots were timed against. When the voice changes but the words don't, `make.sh` warps the shots onto the new take, so a new recording needs no edits. If the script changes, delete `audio/words_ref.json` (the next take becomes the reference) and re-time `shots.js`.

## Steps
1. **Script.** About 110 to 120 words for 38 to 40 seconds, one idea per sentence: a "what if" hook, the common belief, a turn on "But", examples that build, one shot that shows the mechanism, and a payoff that answers the hook. Show it to the user before animating.
2. **Facts.** Check every claim with sources. Hedge theories ("scientists think").
3. **Folder.** `cp -r "$ENGINE/template" <reel>`, then empty its `audio/` and replace `script.json` (and `captions.json`).
4. **Voice.** In the folder: `"$PY" "$ENGINE/tools/tts_kokoro.py"` (free) or the user's own recording, or ElevenLabs with `ELEVENLABS_API_KEY` (`"$PY" "$ENGINE/tools/tts_elevenlabs.py" audio/vo_el.mp3`). Put the take at `audio/vo.wav`, then `"$PY" "$ENGINE/tools/align.py" audio/vo.wav` and read the word times in `audio/words_new.json`.
5. **Shots.** Rewrite `web/shots.js`: about 10 to 12 setups, most 2 to 4 s, the explainer shot longer. A new idea gets a new setup. Start the hook in action on frame 1. Keep faces and key props out of the caption band (y about 1250 to 1420) and inside Instagram's safe area (x 100 to 980, y 220 to 1500).
6. **Stills.** From the folder: `node "$ENGINE/tools/render.js" stills 1.5,4.2,9.0` writes `stills/`. Look at the busiest moments and fix them before a full render.
7. **Sound.** Edit the cues in `audio.py` against the word times.
8. **Build.** `bash "$ENGINE/make.sh" <reel>` (keeps `audio/vo.wav`; pass `kokoro`, `elevenlabs` or a file to replace it). `WORKERS=8` on a machine with more cores. `AUDIO_ONLY=1` remixes the sound without re-rendering.
9. **Hand over** `<reel>/<name>.mp4`.

## Style
- Captions: Poppins Bold, white with a dark outline, 1 to 2 words, lowercase, no punctuation (`capText()` in `main.js` does it; digits and `%` stay). No em dashes anywhere on screen.
- Bright saturated palette, ink outlines (`#221c22`), soft contact shadows, slow push-ins with handheld drift, whip transitions with motion blur. An impact is a burst, a shake and a flash.
- SFX sit under the voice (gain about 0.38). The music is a quiet plucked underscore, ducked under the voice, never a loud loop at the start.

## Long videos (16:9, YouTube)
Use this when the user asks for a long, landscape or YouTube stick-figure explainer. It's the same engine, world and
style at 1920x1080, with a script in chapters. Everything above still applies, except as described here.

**Setup**
- Copy the template as usual, then write `web/format.js`: `window.FMT = { w: 1920, h: 1080 };`. `W`, `H` and `WIDE`
  follow it. The whip, vignette and captions adapt; captions sit low in the frame, up to 3 words.
- Keep the top of `web/shots.js` (the cast and helpers, up to and including `const SHOTS = [];`) and delete the pirate
  shots. Write one file per chapter, `web/shots/01.js`, `web/shots/02.js` and so on, each with `SHOTS.push(...)`
  calls in time order. List them in `web/index.html` after `shots.js` and before `main.js`. `make.sh` counts the shots
  across all of them.
- Build reusable setups as functions in `web/scenes.js` (listed before the chapter files), for example
  `hostTalk(ctx, lt, t, pose)`, `whiteboard(ctx, lt, t, items)` or `mapScene(...)`. A long video needs about 100 to 150
  shots, so reuse setups with new props, angles and gags rather than writing every shot from scratch.

**Framing in 16:9**
- `applyCam` puts the world point `(cam.x, cam.y)` at the centre of the frame. At `z = 1` the frame shows `cam.x ±
  960` by `cam.y ± 540` in world units. Wide shots use `{ x: 540, y: 960, z: 1 }`; push in with `z` 1.1 to 1.6.
- Stage across the width, with two or three characters side by side, props on both sides and a host on a third.
  Use the whole frame rather than a tall column in the middle.
- The caption band is the bottom 200 px of the screen. Keep faces and key props above it.
- **Never use `ctx.filter` (blur)** in a long video. Each blurred frame takes 5 to 7 seconds to render, against about
  0.2 s for a normal one. For depth, use haze (draw a translucent sky colour over the background) or `darkness()`.

**Script** (show it to the user before animating)
- About 145 words a minute, so 5 minutes is about 720 words and 10 minutes about 1450.
- **Cold open:** frame 1 is the strongest moment or the question, in action. No title card and no "welcome back"
  in the first 10 seconds. Then promise what the video answers.
- **Three to six chapters**, each opening on a mini-hook or question. A chapter card of 2 s or less is allowed
  between chapters, but never at the start.
- **Keep it moving:** something new every 20 to 40 seconds, such as a new setup, a gag, a diagram or a
  counter. Give the viewer a recurring host stick figure to follow.
- **Payoff:** answer the opening question, recap in one or two lines, and end on a closing line rather than a
  subscribe card.
- Check facts as for reels, and list the sources in `sources.md` in the reel folder.

**Voice and timing**
- Kokoro speaks slower in long videos: `"$PY" "$ENGINE/tools/tts_kokoro.py" am_michael 1.0`. Or use the
  user's own recording.
- `align.py` decodes long takes in pieces of about 40 seconds. It takes about one minute per minute of audio.
- Write `chapters.txt` from the word times (`0:00 Intro`, `1:12 ...`) for the YouTube description.

**Sound:** in `audio.py`, run a quiet underscore for the whole length, changing its feel by chapter. Use fewer SFX
than in a reel: hits, whooshes on whips and pops on reveals, not one on every cut.

**Check and build**
- Render stills from every chapter (`render.js stills` with 3 or 4 times per chapter) and look at them before the
  full render.
- Build with `bash "$ENGINE/make.sh" <folder>`. Rendering runs at about 2 to 3 frames a second with 4 workers on this
  PC (measured at 1920x1080), so a 5-minute video takes about an hour and 10 minutes about 2 hours. Run it in
  the background, and render one chapter first (`render.js segments` with that chapter's shot numbers) to check it.
- If Playwright says its browser is missing, set `CHROME` to an installed Chromium, for example
  `~/AppData/Local/ms-playwright/chromium-*/chrome-win64/chrome.exe`.
- Then run `/finish` for 16:9 YouTube: the title, and a description including the chapter list. Its frame-grab
  thumbnail is only a placeholder; replace it with a drawn one (next section).

**Thumbnail (long videos): draw it, never grab it**
A frame from the video makes a weak YouTube thumbnail. A bright centre strip with blurred or dimmed sides reads
as a 9:16 crop, and the subject is small. Draw the thumbnail with the engine at 1920x1080, in the style of current
viral stickman explainer channels:
- **Full bleed and bright:** a saturated sunburst or plain colour across the whole frame. No pillarbox, no blur and
  no video captions.
- **One host, big, with one emotion:** the recurring host on the left third, head about 40% of the frame height,
  with a strong face (`scared`, `shock` or `smug`). Use the same host on every thumbnail so viewers recognise the
  channel.
- **One hero prop** in the middle, showing the problem or the before and after. The receipt for this example was
  crisp at the top and fading to blank at the bottom.
- **2 to 4 words**, in white with a thick ink outline, plus one red tag box. Use one arrow at most. The words should
  add a curiosity gap rather than repeat the title.
- **Keep clear:** nothing important in the bottom-right corner (YouTube's duration stamp, about 300x120 px). Keep
  text off the edges by about 40 px.

How:
1. Copy `web/thumb.html` and `web/thumb.js` from the template. In `thumb.html`, add `scenes.js` before
   `thumb.js` so the video's own cast and props are available. Do not list the chapter files or `main.js`.
2. Rewrite `drawThumb()` in `thumb.js`. `sunburst()`, `tag()` and `arrow()` are ready to use.
3. From the folder, run `node "$ENGINE/tools/thumb.js"`. It writes `<folder>.thumb.jpg` and `thumb_phone.png`, the
   same picture at 320x180.
4. LOOK at both images. If the text can't be read or the face is unclear on the phone-size image, fix it and draw
   it again.
5. Run it after `/finish`, because a `/finish` re-check rewrites the thumbnail. Save the result next to the
   video.

