---
name: sinhala
description: Makes complete videos in Sinhala (සිංහල) - script, on-screen text, captions, thumbnail, title and description, all in natural Sinhala with Sri Lankan context - timed to the user's OWN voiceover recording. Works with the documentary, motivation, explainroo and short-story skills. Use when the user asks for a Sinhala video, සිංහල වීඩියෝ, a video "in Sinhala", or gives a Sinhala script or a Sinhala voiceover.
---

# Sinhala videos (සිංහල)

The user records the narration in their own voice. No AI voice is used for Sinhala: the free Sinhala AI voices are
licensed for non-commercial use only, and the user monetises. Never voice a Sinhala video with an AI voice, and
never publish anything made with a test voice.

The flow:
1. **Script**: Claude writes it in Sinhala (or the user gives one). Run `tools/check.py <script> --fix`, fix what it
   reports, then show it to the user.
2. **The user records it** and gives the file (one file for the whole script, or one file per scene).
3. **listen.py** (Sinhala speech recognition) compares the recording with the script: skipped sentences, repeated
   takes, added words. Fix the script or the recording first (run it in the background: about 4 to 5 s per second of
   audio on this computer).
4. **sync.py** finds when each sentence and word is spoken and cuts the recording per scene.
5. Pictures, maps, titles and captions follow the voice. Render, `/finish`, publish file in Sinhala.

Files (`~/claude-video-skills/sinhala/`):

| File | What it is |
|---|---|
| `tools/setup.py` | makes an explainroo project Sinhala: fonts, `si-kit.js`, recording voice; `--doc` adds the documentary kit |
| `tools/check.py` | checks a Sinhala script before recording (script.md, Doc Bench script.json or text): broken letters (split vowel signs, missing joiner in ශ්‍රී/ක්‍රි/ව්‍ය; `--fix` repairs them), English letters and digits in the narration, sentences over 16 words, doubled words, and spelling when `sinlib` (MIT) is installed |
| `tools/listen.py` | listens to the recording with a Sinhala Whisper model (SinhaSpeech/whisper-small-sinhala-run12-best, Apache 2.0, run by faster-whisper in 8 bits; cached in `~/.cache/sinhala-whisper`) and reports MISSING / CHECK / EXTRA with times: `listen-report.txt`, `transcript.txt`, `listen.json`. Numbers are left out of the comparison (it hears digits). It mishears about 1 word in 7, so listen to a place before cutting |
| `tools/sync.py` | times the voiceover to the script: `assets/narration/<scene>.wav`, `timing.js`, `captions.srt`, `sync-report.txt` |
| `si-kit.js` | `cue()`, `cueEnd()`, `sentenceAt()` (instead of explainroo word cues) and `captions()` (Sinhala captions) |
| `fonts/` | Noto Sans Sinhala and Noto Serif Sinhala, Regular and Bold (SIL OFL, free for commercial use) |
| `look-doc-si.json` | the documentary look with Sinhala fonts |

Python: `C:/Python313/python.exe`. Set `PYTHONIOENCODING=utf-8` when a command prints Sinhala.

## 1. Writing Sinhala

- Write **spoken Sinhala** (කතා කරන සිංහල) for narration: natural, warm, the way a good Sri Lankan YouTuber or
  radio narrator speaks. Formal written Sinhala (ලිඛිත) only for documentaries in a serious tone, and even then keep
  sentences short. Never translate English word for word; think the sentence in Sinhala.
- Short sentences, one idea each, 8 to 16 words. End sentences with a full stop so the recording has clear pauses.
- **Complete, never clipped.** Each line is heard on its own after a pause, so it must say who does what: keep the
  subject (ඔවුන්, එයා, the name) and a verb. Carry everything the English line says (each action, fact and link like
  "then", "back at the hotel", "in return"); freer is fine, thinner is not. Short is not the goal: if a video runs
  long, cut whole lines, never words out of a line.
  Bad: `හෝටලේ සාදයක්. රූම් සර්විස් එකට ලොකු ටිප්ස්.` / `කට වහගන්නෙත් නෑ.` (who?).
  Good: `ආපහු හෝටලේට ගිය කොල්ලෝ තුන්දෙනා ලොකු සාදයක් දානවා.` / `ඒ විතරක් නෙවෙයි, ඔවුන් කට වහගෙන ඉන්නෙත් නෑ.`
- **Double check before giving the script to the user:** read every Sinhala line next to its English, one by one,
  and fix any fragment, missing subject or verb, or dropped fact.
- **Sri Lankan context first**: local names, places (towns, provinces, rivers, tanks/වැව්), history (Anuradhapura,
  Polonnaruwa, Kandy kingdoms, colonial era, independence 1948), festivals (Avurudu, Vesak, Poson, Deepavali, Christmas,
  Ramazan), food, cricket, school life, village life, buses and trains, family, sayings (පිරුළු). Examples and numbers
  in rupees (රුපියල්) and kilometres. Respect all of Sri Lanka's communities and religions; no stereotypes.
- Numbers: write them as they are spoken in the narration (`එක්දහස් නවසිය හතළිස් අට`) so the reader says them right;
  on screen use digits (`1948`). Dates like `ක්‍රි.ව. 477` / `ක්‍රි.පූ. 250` on screen.
- English words people really use (phone, bus, school, cricket) can stay in Sinhala script as people say them
  (ෆෝන් එක, බස් එක). Do not mix Latin letters into the narration.
- Facts follow the documentary skill's rules: researched, sourced in `research.md`, no invented quotes. Sinhala sources
  (Wikipedia සිංහල, Department of Archaeology, newspapers) plus English ones.
- **Documentary narration (Fern / LEMMiNO style in Sinhala):** calm, close, curious; the narrator talks to one
  person. Use spoken forms, not book forms: `වුණා` not `විය`, `කියලා` not `යනුවෙන්`, `ඒත්` not `නමුත්` (in
  narration), `හිතන්න` not `සිතන්න`, `තිබුණා` not `පැවතුණි`. Keep `ය/යි/ති` endings out of narration except in
  quotes. Questions pull the viewer on: `ඒත් ඇයි?`, `හරියටම මොකද වුණේ?`. One cliffhanger line at the end of each
  part. Proper names the way Sri Lankans say them (`ඇමරිකාව`, `ජපානය`, `නාසා ආයතනය`); a foreign name the first time
  with a short "who" (`ඇමරිකානු විද්‍යාඥයෙක් වුණු මාරි තාප්`).
- Technical words: use the word Sri Lankans actually say, in Sinhala script (`හැකර්`, `සර්වර් එක`, `පාස්වර්ඩ්`,
  `වයිරස් එක`), and explain it once in plain Sinhala the first time. Avoid coined "pure Sinhala" terms nobody says.
- Unicode: write Sinhala with the zero-width joiner where it belongs (ක්‍රි, ශ්‍රී, ක්‍ය) - normal Sinhala keyboard output.

## 2. The recording (tell the user this, in Sinhala or English as they prefer)

Give the user `script.md` as a clean reading script (`reading-script.txt`: scene by scene, sentences on their own lines).
Recording tips to send them:
- A quiet room with soft things around (curtains, a bed); phone 15 to 20 cm from the mouth, a little to the side.
- Read in order. Leave a short pause (half a second) after every sentence, and a longer one (1 to 2 s) between scenes.
- If you make a mistake, pause, and read the **whole sentence** again. Then tell Claude which sentence was repeated,
  or cut it out; the timing needs the recording to match the script.
- One file (`.m4a`, `.mp3` or `.wav`) for everything, or one file per scene named `<scene-id>.m4a`.
- If the user changed words while reading, update `script.md` to what was actually said before syncing.

## 3. Build (explainroo: documentary, motivation, explainer)

```bash
npx --yes explainroo init videos/<name> --size 16:9 --theme midnight --title "<සිංහල මාතෘකාව>"   # shorts: --size shorts
python ~/claude-video-skills/sinhala/tools/setup.py videos/<name> [--doc]
# write script.md in Sinhala (## scene blocks, same rules as each skill), give it to the user, wait for the recording
python ~/.claude/skills/sinhala/tools/listen.py <their voiceover file or folder> videos/<name>/script.md   # background
#   MISSING/EXTRA in listen-report.txt: tell the user the times, fix script.md or cut the recording, then:
python ~/claude-video-skills/sinhala/tools/setup.py videos/<name> --sync <their voiceover file or folder>
```

Read `sync-report.txt`: every sentence with its start and end. If one looks wrong (a sentence that takes 0.3 s, or 3x
its length), the recording differs from the script there: ask the user or fix script.md and sync again. Listen to
`assets/narration/<scene>.wav` for any scene that looks wrong.

Then `npx --yes explainroo voice videos/<name>`. It cuts nothing more (the recording is already per scene) and says
"0% confirmed" because its speech check doesn't know Sinhala: **that warning is expected and harmless.** Scene
lengths come from the recording.

In `scenes.js`:
```js
import { photo, dateStamp, worldMap, letterbox, source } from './doc-kit.js';     // documentary
import { cue, sentenceAt, captions } from './si-kit.js';
export default {
  cold(s) {
    photo(s, 'assets/x.jpg', { ratio: 1.33, move: 'in' });
    letterbox(s);                                   // right after the photo; text after it
    dateStamp(s, 'සීගිරිය  ·  ක්‍රි.ව. 477', { at: cue(s, 'cold', 'කාශ්‍යප') });
    captions(s, 'cold');                            // 16:9: subtitles in the bottom bar. Shorts: captions(s, id, { style: 'bold' })
  },
};
```
- **Never use explainroo word cues (`at: 'word'`, `'#marker'`) in a Sinhala video**: they need its speech check. Use
  `cue(s, '<scene>', '<Sinhala word or phrase>')`, `sentenceAt(s, '<scene>', i)`, or numbers.
- `captions()` is the only caption source (`"captions": false` in video.json, set by setup.py). Long YouTube videos
  can skip burned-in captions and upload `captions.srt` to YouTube instead (Sinhala subtitles); shorts always
  burn them in with `style: 'bold'`.
- On-screen text (titles, labels, timeline, map pins) is written in Sinhala; it falls back to the Noto Sinhala fonts.
  Keep it short. Look at stills: Sinhala vowel signs go above and below the line, so leave a little more line height.
- Motivation: `motivation-kit.js` works as is (Sinhala text falls back to Noto Sans Sinhala). Use `cue()` times
  instead of word cues in `swap()`/`line()`.

## 4. Short story (cinecode)

The user voices the lines (narrator and characters, or friends and family for the characters).
1. Write `film.json` with the lines in Sinhala (captions are Sinhala automatically; cinecode has the Sinhala fonts).
2. `node ~/claude-video-skills/short-story/tools/kokoro-voice.mjs films/<slug> --list --from-recording x` prints the
   lines **in film order**: give that list to the user as their reading script (who says what).
3. They record it in one file in that order (pause between lines), or one file per line named `01.m4a`, `02.m4a`...
4. `PYTHON=C:/Python313/python.exe node .../kokoro-voice.mjs films/<slug> --from-recording <file or folder>` cuts it
   into cinecode's voice cache; then `cinecode render` as usual (never with GEMINI_API_KEY for Sinhala).

## 5. Finish and publish (in Sinhala)

- `finish.py <video> --for youtube|shorts --thumb "<2 to 5 Sinhala words>" --thumb-image assets/<clean photo>.jpg`
  (Sinhala thumbnail text is drawn with Noto Sans Sinhala; `--thumb-image` avoids burned-in captions in the
  thumbnail). Music: composed (`audio.py music`), as always; sound effects CC0 only.
- `<video>.publish.md` in Sinhala: title (Sinhala, with one English keyword in brackets if it helps search, e.g.
  `සීගිරියේ රහස | Sigiriya History`), description in Sinhala with chapters, sources, image credits
  (`media.py credits`), music note, and tags in Sinhala and English (සීගිරිය, sigiriya, sri lanka history, ...).
- Upload `captions.srt` as Sinhala (si) subtitles on YouTube.

## Testing without the user's voice

Only for checking the pipeline on this computer: `edge-tts` (Python 3.13) has Microsoft's online Sinhala voices
`si-LK-SameeraNeural` / `si-LK-ThiliniNeural`. Name such files `*-NOT-FOR-PUBLISHING.mp3`, never deliver or
finish a video with them, and say so to the user.
