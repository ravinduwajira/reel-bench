---
name: motivation
description: Makes motivational and self-improvement videos with a deep narrated voice, big word-by-word quote text with gold keywords, and a dark cinematic background with a warm light and drifting dust. Short (9:16 Reels, Shorts, TikTok, 15 to 60 s) or long (16:9 YouTube, 3 to 20+ minutes, in chapters). Free and local through explainroo, with no watermark. Also the STICKMAN PARABLE style: glowing stick figures labelled as virtues (DISCIPLINE, YOU) fighting labelled obstacles (DOUBT, FEAR, LAZINESS, PRESSURE) on a dark staircase or road to a door of light or a SUCCESS sign, or figures compared over 100 days with counters; music-driven, no narration needed. Use when the user asks for a motivation, motivational, inspirational, discipline, mindset, stoic, hustle, self-improvement or "quote" video, reel or YouTube video, short or long.
---

# /motivation

A motivational video in one recognisable style: near-black frame, a slow breathing warm light,
rising dust, and the narration's own words appearing one by one in big centred type, with one
gold keyword per line. A deep voice, slow pace, quiet music. Nothing else on screen.

It runs on **explainroo** (free, local voice and word timing, already set up on this computer).
Read the `/explainroo` skill first for the commands; this skill says what to build.

## Ask once, then build

If the message doesn't say, ask in ONE message (use AskUserQuestion):
1. **Topic or script**: a theme (discipline, failure, comeback, stoic calm), or their own script.
2. **Short or long**: short = 9:16, 15 to 60 s. Long = 16:9 YouTube, how many minutes.
3. **Voice**: deep American male `am_onyx` (default), British male `bm_george`, calm male
   `am_michael`, female `af_heart` or `bf_emma`, or their own recording (a file path).
4. **Music**: original music composed for the video (default; copyright-free, safe to monetise), or their own
   licensed track (file path). Never any other music.

Decide everything else yourself.

## Rules for the writing

- Spoken to one person ("you"), present tense, short sentences of 4 to 12 words.
- One idea per scene. Each scene builds to one line that hits.
- No invented quotes. A quote with a name on it must be real and correctly attributed
  (Marcus Aurelius, Seneca, Epictetus and so on); if unsure, write it as your own line instead.
- No fake statistics, no medical or financial promises.
- Short: hook in the first second (a sharp claim or question, `{lead=0}`), one turn halfway,
  a payoff line at the end. 3 to 6 scenes, 20 to 45 s. End on a line that leads back into the first one, so a
  replay loops (e.g. last line "...and tomorrow, motivation fades again." into the first "Motivation fades by morning.").
- Long: open cold with the strongest line, then 4 to 8 chapters of 1 to 3 minutes each,
  each with a chapter card, a story or example, and a closing line; end with a short recap
  and one call to action. Plan `PLAN.md` (chapters, minutes, key lines) and show it to the user
  before writing the full script.
- Mark the hit words with `[#marker]` in `script.md` so the text can swap on them.

## Build

1. Create the project:
   - Short: `npx --yes explainroo init videos/<name> --format vertical-short --size reels --theme midnight --title "..."`
     (`--size shorts` or `tiktok` for those apps).
   - Long: `npx --yes explainroo init videos/<name> --size 16:9 --theme midnight --title "..."`
2. Edit `video.json`:
   ```json
   "voice": "am_onyx", "pace": 1.0, "watermark": false, "captions": false,
   "music": { "src": "assets/music.wav", "volume": 0.4, "loop": true }, "brand": { "accent": "#E8B04B" }
   ```
   Long videos: `"pace": 0.95`. Make `assets/music.wav` first (copyright-free, made by code):
   `/c/Python313/python.exe ~/claude-video-skills/finish/tools/audio.py music --mood <mood> --dur <video length + 5> --out videos/<name>/assets/music.wav`
   Moods for motivation: `triumph` (rise, payoff), `tension` (struggle), `night` (quiet discipline), `sad` (loss,
   comeback), `wonder` (hope). The user's own licensed track replaces it.
   Captions stay off: the big on-screen words ARE the captions.
3. Copy `motivation-kit.js` from this skill's folder into the project, next to `scenes.js`.
4. Write `script.md`, then `npx --yes explainroo voice videos/<name>`.
5. Write `scenes.js` with the kit (examples below). Every scene starts with `cinema(s, ...)`.
6. `npx --yes explainroo check videos/<name> --no-watermark`: fix every ERROR (usually two
   blocks overlapping: use `swap`/`line`, which leave a 0.35 s gap). For shorts, the
   "picture doesn't change for 2 s" hints are fine when words are still appearing.
7. `npx --yes explainroo sheet videos/<name> --no-watermark` and LOOK at it: text centred,
   nothing cut off, one gold keyword per block, at most 5 lines per block.
8. `npx --yes explainroo render videos/<name> --no-watermark`. Long videos take a while
   (roughly 20 times their length on this computer): say so, and for 10 minutes or more offer
   `--draft` first. Copy the finished MP4 to the folder the user is working in.
9. **Finish** with `/finish` (read it): `finish.py <mp4> --for <reels|shorts|tiktok|youtube> --look clean
   --thumb "<2-5 word hook>" --thumb-style clean`. No `--music` (the video has it). Look at the check sheet and
   thumbnail, then write `<name>.publish.md`.

**Sound hits:** a low whoosh on each big swap and an impact on the payoff word make text videos feel alive. Use
explainroo's generated sounds (`s.sfx(name, '#cue', { gain })`, made on this computer, copyright-free), or a CC0
library file copied into `assets/` and played with `s.sound('assets/hit.mp3', { at: '#cue', volume: 0.5 })`
(`audio.py list whoosh`, `audio.py list impact`, or `audio.py find "<sound>"`). One or two per scene at most.
explainroo's built-in music styles are generated on this computer too, so `"music": { "style": "calm" }` is also
copyright-free; the composed track just gives more choice of mood.

Never leave a watermark: `"watermark": false` plus `--no-watermark` on every command.

## The kit

```js
import { cinema, big, swap, line, chapter } from './motivation-kit.js';
```
- `cinema(s, { light, strength, dust, camera })`: the background. `light` is `gold` (default),
  `ember` (struggle), `dawn` (payoff), `steel` (cold truth, night), `blood` (anger, sacrifice).
  Change the light between scenes to follow the mood.
- `big(s, 'Line one\n*keyword*\nline three.', { at, out, size })`: centred words that appear as
  spoken. One `*keyword*` per block.
- `swap(s, '#cue', 'first block', 'second block', optsB)`: first block from the scene start,
  second on the cue.
- `line(s, [[0, 'block 1'], ['#a', 'block 2'], ['#b', 'block 3', { size: 150 }]])`: several blocks.
- `chapter(s, 'Chapter 2', 'The quiet work', { at: 0, out: 3 })`: a chapter card (long videos).
- `s.short.flash('#cue', { color: '#E8B04B', alpha: 0.2 })` on the biggest hit (shorts only).

Sizes: shorts 104 to 150 (3 to 5 short lines), long 80 to 104 (1 to 3 lines). Break lines by
meaning, 1 to 3 words each in shorts.

## Short example

`script.md`:
```
# Discipline

## hook {lead=0}
Motivation [#gone]fades by morning. [#disc]Discipline shows up anyway.

## truth
Nobody feels like starting. [#start]The ones who win [#move]start before they feel ready.

## payoff {hold=1.2}
So do the [#hard]hard thing first. [#today]Today, not someday.
```
`scenes.js`:
```js
import { cinema, swap } from './motivation-kit.js';
export default {
  hook(s) {
    cinema(s);
    swap(s, '#disc', 'Motivation\n*fades*\nby morning.', '*Discipline*\nshows up\nanyway.');
    s.short.flash('#disc', { color: '#E8B04B', alpha: 0.22 });
  },
  truth(s) {
    cinema(s, { light: 'ember' });
    swap(s, '#start', 'Nobody\n*feels*\nlike starting.', 'The ones\nwho win\n*start*\nbefore they\nfeel ready.', { size: 108 });
  },
  payoff(s) {
    cinema(s, { light: 'dawn', strength: 0.65 });
    swap(s, '#today', 'Do the\n*hard thing*\nfirst.', '*Today.*\nNot\nsomeday.', { size: 150 });
    s.short.flash('#today', { color: '#E8B04B', alpha: 0.2 });
  },
};
```

## Long example (one chapter)

`script.md`:
```
## ch2-card {hold=0.5}
[pause 0.4] Chapter two. [#title]The quiet work.

## ch2-story
Every champion you admire [#hours]spent thousands of hours where nobody was watching.
[#dark]Early mornings. Empty rooms. [#doubt]Nobody clapping.
[#truth]That is the part they never film. And that is the part that made them.
```
`scenes.js`:
```js
'ch2-card'(s) { cinema(s, { light: 'steel' }); chapter(s, 'Chapter 2', 'The quiet work', { at: 0 }); },
'ch2-story'(s) {
  cinema(s, { light: 'steel', camera: [{ at: 0, zoom: 1 }, { at: '#truth', zoom: 1.06, dur: 6 }] });
  line(s, [
    [0, 'Thousands of *hours*\nwhere nobody was watching.'],
    ['#dark', 'Early mornings.\n*Empty* rooms.'],
    ['#doubt', 'Nobody *clapping.*'],
    ['#truth', 'The part they never film\nis the part that *made them.*'],
  ]);
},
```
Scene ids with dashes need quotes in `scenes.js`. In long videos, keep each scene under about
40 seconds so a fix re-renders little; a 10-minute video is 20 to 40 scenes.


When `voice` warns that a word was heard wrong (short words like "gyms" can come out garbled), reword that sentence, voice again, and listen.


## Sinhala (සිංහල) videos

When the user wants the video in Sinhala, read the `/sinhala` skill first and follow it: the script, on-screen text,
captions, thumbnail and publish file are in natural Sinhala with Sri Lankan context, and the narration is the user's
OWN recording (no AI voice for Sinhala). Timing comes from `sinhala/tools/sync.py`, not from explainroo word cues.


## Stickman parable style (the glowing stick figure shorts)

Use this when the user asks for "stickman", "stick figure motivation", "discipline vs motivation", "how far will you
go" style shorts, or links videos like that. A 9:16 short, 13 to 45 s, music-driven (no narration needed), built from
a symbol everyone gets at once: the hero is a glowing white stick figure labelled as a virtue, every obstacle is a
labelled figure or object, and the goal glows at the end. It runs on its own small engine (no explainroo).

**Why these go viral, keep all of it:** the claim is on screen from frame 1 (a hook line at the top that stays the
whole video: "HOW FAR WILL YOU GO?", "POV: ..."); viewers see THEMSELVES in the hero ("YOU", "DISCIPLINE"); each
obstacle is one everyday enemy named in one word; there is a low point (knocked down, crawling); the ending lands in
one line and loops; it reads without sound. 3 to 6 obstacles, never more.

Three formats (templates in `stickman/templates/`):
- `climb.js`: an endless dark staircase with light shafts; enemies tempt, grab, throw, block; a door of light at the top.
- `race.js`: a dark road to a neon SUCCESS sign; pressure lands on the hero's back, critics shout, life knocks them
  down and they crawl over the line.
- `compare.js`: 2 or 3 figures labelled as approaches (MOTIVATION / DISCIPLINE / OBSESSION, PERFECTIONISM /
  CONSISTENCY) do the same task (`task: 'pullup'` or `'stack'`) over 100 days with a day counter and score counters;
  one quits with an excuse bubble ("I'll start | Monday." — `|` breaks the line).

Journey beats (`beats: [{ do, dur, enemy, say, ... }]`, run in order; `say` is a line under the hook, `#word` = orange):
`walk` / `climb` / `run` (move on), `tempt` (enemy offers `item`: phone, burger, bed, bottle, money; hero looks, turns
away), `grab` (enemy rises from below and holds the hero's leg; they break free), `throw` (enemy behind throws arrows
labelled with `words`), `words` (a crowd shouts `words` around the hero), `weight` (a block labelled `enemy` drops on the
hero's back; they carry it, then throw it off), `block` (a big enemy stands in the way; the hero pushes until it
shatters), `fall` (`enemy` such as LIFE strikes from above; the hero goes down and crawls from then on), `rise` (gets
up), `pause`, and last always `goal`. 3.5 to 5 s per obstacle beat. Story keys: `world` ('stairs' | 'road'), `hook`,
`hero: { label }`, `accent`, `enemyColor`, `goal: { kind: 'door' | 'sign', label }`, `endLine` (the last-second line
that loops back to the hook), `music: { mood, seed, intensity }` (tension for struggle, triumph for the payoff, sad for
a comeback).

Build (Python `C:/Python313/python.exe`, `ST=~/claude-video-skills/motivation/stickman`):
1. Plan in one message: the hook, the hero label, 3 to 6 obstacles with their one-word names, the low point, the
   ending line. Show it to the user.
2. `mkdir videos/<name>` and copy a template to `videos/<name>/story.js`; edit it.
3. `python $ST/tools/build.py videos/<name> --stills 1,5,10,15,20` and LOOK at the stills: labels readable, nothing
   in the bottom 25% or right 16%, no label on top of another.
4. `python $ST/tools/build.py videos/<name>` renders (about 8 s of work per second of video), composes the music,
   places CC0 sound effects on every hit and writes `videos/<name>/<name>.mp4` plus `build/thumb.jpg` (a clean frame).
   `--voice take.wav` adds the user's own voiceover; `--music file` uses their own licensed track.
5. `/finish`: `finish.py <name>.mp4 --for shorts --thumb "2-5 WORDS" --thumb-image build/thumb.jpg` (no `--music`).
   Look at the check sheet and thumbnail; write `<name>.publish.md`.

Sinhala: write `hook`, labels, `say`, `words`, `endLine` and the goal label in natural Sinhala (Noto Sans Sinhala is
built in and shapes correctly). No narration is needed, so no voice issue; if the user adds a voiceover it is their
own recording (`--voice`).
