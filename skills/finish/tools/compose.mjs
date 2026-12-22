#!/usr/bin/env node
// Original music made by code (cinecode's composer): no samples, no recordings, nobody else owns it.
//   node compose.mjs --mood <mood> --dur <seconds> [--intensity 0..1] [--seed N] [--key D] [--tempo 80] --out music.wav
// Moods: wonder pastoral tender playful tension chase sad triumph night mystery
//   --sting <name> --out sting.wav   a short musical hit: surprise sad triumph magic plunk stab swell
import { writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { homedir } from 'node:os';
import { pathToFileURL } from 'node:url';

const CC = process.env.CINECODE_DIR || join(homedir(), 'claude-video-skills', 'stories', 'cinecode');
const m = await import(pathToFileURL(join(CC, 'engine/audio/music.mjs')).href);
const { encodeWav } = await import(pathToFileURL(join(CC, 'engine/audio/wav.mjs')).href);

const a = {}; const argv = process.argv.slice(2);
for (let i = 0; i < argv.length; i++) if (argv[i].startsWith('--')) a[argv[i].slice(2)] = argv[i + 1]?.startsWith('--') || argv[i + 1] === undefined ? true : argv[++i];
if (!a.out || (!a.sting && !a.dur)) {
  console.error(`usage: compose.mjs --mood <${m.MOOD_NAMES.join('|')}> --dur <s> --out <file.wav>\n       compose.mjs --sting <${m.STING_NAMES.join('|')}> --out <file.wav>`);
  process.exit(2);
}
let L, R, info;
if (a.sting) {
  if (!m.STING_NAMES.includes(a.sting)) { console.error(`unknown sting; one of ${m.STING_NAMES.join(' ')}`); process.exit(2); }
  const s = m.makeSting(a.sting, { key: a.key ?? 'C', seed: +(a.seed ?? 1) });
  L = s.L ?? s[0] ?? s; R = s.R ?? s[1] ?? L; info = { sting: a.sting };
} else {
  const mood = a.mood ?? 'pastoral';
  if (!m.MOOD_NAMES.includes(mood)) { console.error(`unknown mood; one of ${m.MOOD_NAMES.join(' ')}`); process.exit(2); }
  const c = m.composeCue({ dur: +a.dur, mood, intensity: a.intensity ? +a.intensity : 0.5, seed: +(a.seed ?? 1),
    key: a.key, tempo: a.tempo ? +a.tempo : undefined });
  L = c.L; R = c.R; info = c.info;
}
// fade the last 1.5 s so a cue never stops dead
const sr = 48000, f = Math.min(L.length, Math.round(1.5 * sr));
for (let i = 0; i < f; i++) { const g = 1 - i / f, j = L.length - f + i; L[j] *= g; if (R !== L) R[j] *= g; }
writeFileSync(a.out, encodeWav([L, R], sr, 16));
console.log(`${a.out}  ${(L.length / sr).toFixed(1)} s  ${JSON.stringify(info)}`);
