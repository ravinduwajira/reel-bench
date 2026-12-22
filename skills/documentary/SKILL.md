---
name: documentary
description: Makes advanced documentary-style videos for YouTube - history, science, space, true stories, places, people, events, "the story of X", "how X happened", video essays. A researched, fact-checked script with sources, a calm narrator voice, real archive photos and footage (public domain only - NASA, Library of Congress, Wikimedia Commons PD/CC0, museums) with slow Ken Burns moves and an archive film look, animated world maps with routes and pins, timelines, date stamps, lower-third name titles, quote cards, big numbers, chapter cards, a composed score and CC0 ambience. Long 16:9 (5 to 25 min, in chapters) or short 9:16 teasers. Free and local through explainroo, no watermark, copyright-free for monetisation. Use when the user asks for a documentary, doc, history video, "explain what happened", a biography video or a video essay.
---

# Documentary videos

Runs on **explainroo** (local narrator voice and word timing). Read the `/explainroo` skill for its commands; this skill
says what to build. Everything here is free and copyright-free, because the user monetises.

Files (all under `~/claude-video-skills/`):

| File | What it is |
|---|---|
| `documentary/doc-kit.js` | the scene building blocks (photo, footage, maps, timeline, titles) |
| `documentary/data/world.js` | world map, 242 countries (Natural Earth, public domain) |
| `documentary/doc-look.json` | the look: near-black, warm paper white, one amber accent, Instrument Serif + Inter |
| `documentary/tools/media.py` | finds and downloads public-domain photos and footage, logs every licence |
| `finish/tools/audio.py` | composed music, CC0 sound effects and ambience |
| `finish/tools/finish.py` | the finishing pass, check, thumbnail (always last) |

Python is `C:/Python313/python.exe`.

## 1. Ask (one message, with defaults)

- Topic and angle: what is the question the film answers? ("Why did the Titanic sink?" beats "The Titanic".)
- Length: long YouTube film (default 8 to 12 min) or a 45 to 60 s vertical teaser, or both.
- Narrator: `bm_george` (British, calm, default), `bm_lewis` (deep British), `am_michael` (American, warm),
  `am_onyx` (deep American), `af_heart` / `bf_emma` (female).
- Tone: classic history doc (default), true crime (cold, tense), science wonder, nature, video essay.

## 2. Research and script (the part that makes it "advanced")

- Research with WebSearch / WebFetch. Every fact, date, number and quote in the script must come from a source you
  read. Prefer encyclopaedias, museums, government archives, peer-reviewed or major news sources. Two sources for any
  surprising claim. If sources disagree, say so in the script ("estimates range from...").
- Write `research.md` in the project: each claim with its source URL. Quotes are copied word for word with who said
  it, when. Never invent a quote, a statistic or a scene detail. Mark guesses as guesses.
- Structure (long film):
  1. **Cold open, 20 to 45 s**: the most dramatic moment, told in the present tense, no title card, no greeting.
     End it on a question.
  2. **Title**: a chapter card with the film's title (3 s).
  3. **Acts as chapters**, 1.5 to 4 min each: context, the turn, the crisis, the outcome. Each chapter opens with a
     chapter card and ends on a hook into the next ("But nobody had told the captain.").
  4. **Ending**: what it meant, what is still unknown, one closing image. No "like and subscribe" in the narration.
- Narration: 140 to 155 words a minute, short sentences, concrete nouns, numbers said the way people say them
  ("nineteen sixty nine"). Show, don't summarise: a person, a place, a time. One idea per sentence.
- Use `{text|spoken}` for anything the voice must say differently (`{39A|thirty nine A}`).
- Show the user the outline and the cold open before voicing a long film.

## 3. Pictures: public domain only

```bash
python ~/claude-video-skills/documentary/tools/media.py find "Titanic Southampton 1912" --n 4 --to videos/<name>/assets
python .../media.py find "Saturn V launch" --kind footage --n 2 --source nasa --to videos/<name>/assets
python .../media.py credits videos/<name>/assets          # source lines for the description
```

- Sources: NASA (space, Earth, aviation), Wikimedia Commons files marked **Public domain or CC0 only**, Openverse
  CC0 / PD (Library of Congress, Smithsonian, museums, Flickr Commons). It prints each photo's size and **ratio**;
  pass that ratio to `photo()`.
- Search with dates and places ("1912", "19th century photograph", "Library of Congress") for real archive images.
  Download more than you need, make a contact sheet with PIL, LOOK at them, keep the right ones.
- Every file is logged in `library/licenses.json` with its page. Never use a CC BY / BY-SA / NC / ND image, a news
  photo, a film still, a screenshot from another video or anything "fair use". If no public-domain picture exists
  for a moment, use a map, a timeline, a quote card, a stat, or a drawn scene instead.
- Never show a photo of a real person and say something about them that the photo does not show.
- Optional AI illustration (paid): `explainroo image` exists, but only when the user asks; label it "Illustration"
  with `source()` and never pass it off as a real photo.

## 4. Build

```bash
npx --yes explainroo init videos/<name> --size 16:9 --theme midnight --title "..."     # short: --size shorts
cp ~/claude-video-skills/documentary/doc-kit.js ~/claude-video-skills/documentary/data/world.js videos/<name>/
cp ~/claude-video-skills/documentary/doc-look.json videos/<name>/look.json
```

`video.json`: `"theme": "look.json"`, `"voice": "bm_george"`, `"captions": false` for long (YouTube makes its own
captions; upload the `.srt` explainroo writes), `"captions": "bold"` for shorts, `"transition": "fade"`, and the
music line from step 5.

Scenes (`import { ... } from './doc-kit.js'`):

| Call | Use |
|---|---|
| `photo(s, src, { ratio, move, grade, at, out })` | full-frame photo with a slow move. `move`: in, out, left, right, up, down or `[x0,y0,z0,x1,y1,z1]`. `grade`: `archive` (old photos: sepia, soft flicker), `mono`, `clean`, `none` |
| `footage(s, src, { grade, from, speed })` | full-frame real footage |
| `dateStamp(s, 'GIZA, EGYPT  ·  2560 BC', { at })` | typed place and date, top left, at the start of a new place or time |
| `lower(s, 'Name', 'Role', { at, hold })` | name title when a person first appears |
| `source(s, 'Photo: NASA')` | small source line, on every photo (good practice, not a watermark) |
| `worldMap(s, { view, to, light, pins, routes })` | dark map; `view/to: {lon, lat, zoom}` flies the camera; `light: ['EGY']` ISO-3 codes; `pins: [{lon,lat,label,at}]`; `routes: [{path:[[lon,lat],...], at, dur, dashed}]` |
| `timeline(s, [{ year, label, at }])` | dates slide by as they are spoken |
| `stat(s, 650, 'million watched', { suffix: 'M', at })` | one big number that counts up |
| `quote(s, 'text', 'Who, year')` | a real, sourced quote |
| `chapter(s, 1, 'The Race', { sub })` | chapter card |
| `letterbox(s)` | cinema bars, last call in a photo scene (16:9) |

Pacing rules:
- A new picture or a new move every 4 to 8 seconds in a long film (2 to 3 s in a short). Split long narration into
  several scenes, one photo each; alternate move directions; never the same photo twice in a row.
- Mix: photo, photo, map or timeline, photo, quote or stat. A map every time the place changes, a timeline every time
  the time jumps.
- `archive` grade only on old photos; colour footage and modern photos get `clean`.
- Text on screen is short (a name, a date, a number). The narration is never written on screen in a long film.

## 5. Sound (copyright-free only)

- Score: `python ~/claude-video-skills/finish/tools/audio.py music --mood <mood> --dur <seconds> --out
  videos/<name>/assets/music.wav`, then `"music": { "src": "assets/music.wav", "volume": 0.3, "loop": true }`.
  Moods: `mystery`/`night` (true crime, cold open), `tension`, `wonder` (space, science), `sad` (tragedy),
  `triumph` (the payoff), `pastoral`. For a long film, compose one cue per chapter and give each chapter's first
  scene its own music via a separate render, or keep one calm cue under everything.
- Ambience and effects: `audio.py find "ocean waves" --kind ambience` / `audio.py find "rocket launch"` (CC0 only),
  placed with `s.sound('assets/x.mp3', { at, volume: 0.25 })`. A quiet room tone or wind under maps and timelines
  makes it feel like a real documentary.

## 6. Check, render, finish

```bash
npx --yes explainroo voice videos/<name>
npx --yes explainroo check videos/<name> --no-watermark        # fix every ERROR
npx --yes explainroo sheet videos/<name> --no-watermark        # LOOK: photo framing, text clear of faces, map readable
npx --yes explainroo render videos/<name> --no-watermark
python ~/claude-video-skills/finish/tools/finish.py videos/<name>/out/<file>.mp4 --for youtube --look film \
  --thumb "2 to 5 WORDS" --ambience <file>      # --for shorts for the teaser
```

A long film renders slowly on this PC (budget roughly 1 to 3 minutes of render per minute of film). Render a
30 s test of the first scenes first (`render --from 0 --to 30 --draft`) and look at it before the full render.

## 7. Publish file

Write `<video>.publish.md` next to the video: title (curiosity + specific, under 60 characters), description with
chapters (00:00 timestamps from the chapter scenes), **Sources** (the research.md links), **Images** (the output of
`media.py credits`), **Sound** (`audio.py credits`), and tags. Add "Archive photos: public domain" to the
description. Keep `research.md` and `library/licenses.json`: they are the proof if a claim is ever disputed.

## Short teaser (9:16)

Cut the strongest 45 to 60 s: the cold open, one map, the payoff, and an ending line that points to the full film.
`--size shorts`, `"captions": "bold"`, first scene `{lead=0}` with the photo on the first frame. `photo()`,
`worldMap()` and `stat()` work in a tall frame; keep text out of the bottom 25%.

## Sinhala (සිංහල) videos

When the user wants the video in Sinhala, read the `/sinhala` skill first and follow it: the script, on-screen text,
captions, thumbnail and publish file are in natural Sinhala with Sri Lankan context, and the narration is the user's
OWN recording (no AI voice for Sinhala). Timing comes from `sinhala/tools/sync.py`, not from explainroo word cues.
