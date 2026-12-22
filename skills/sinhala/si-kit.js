// si-kit.js: make an explainroo video follow the user's own voiceover (Sinhala or any language explainroo can't hear).
// sync.py writes timing.js next to scenes.js. Then in scenes.js:
//   import { cue, cueEnd, sentenceAt, captions, SI_SANS, SI_SERIF } from './si-kit.js';
//   cold(s) {
//     photo(s, 'assets/x.jpg', { ... });
//     dateStamp(s, 'සීගිරිය · ක්‍රි.ව. 477', { at: cue(s, 'cold', 'කාශ්‍යප') });
//     captions(s, 'cold');                // Sinhala captions synced to the voice (shorts: { style: 'bold' })
//   }
// cue() replaces explainroo's word cues ('word', '#marker'), which only work for voices it can hear.
import TIMING from './timing.js';

export const SI_SANS = '"Noto Sans Sinhala", "Inter", sans-serif';
export const SI_SERIF = '"Noto Serif Sinhala", "Instrument Serif", serif';

const norm = w => String(w).replace(/[.,?!।:;"'“”‘’()\[\]]/g, '').trim();

function scene(id) {
  const sc = TIMING.scenes[id];
  if (!sc) throw new Error(`timing.js has no scene "${id}" - run sync.py again after changing script.md`);
  return sc;
}

// Time (scene seconds) when `word` is spoken for the n-th time in scene `id`. A word can be a phrase or the start of a word.
export function cue(s, id, word, n = 1) {
  const want = norm(word).split(/\s+/);
  const words = scene(id).sentences.flatMap(x => x.words);
  let seen = 0;
  for (let i = 0; i < words.length; i++) {
    const ok = want.every((w, j) => words[i + j] && norm(words[i + j].w).startsWith(w));
    if (ok && ++seen === n) return (s.voice ? s.voice.start : 0) + words[i].start;
  }
  const near = words.map(w => norm(w.w)).join(' ');
  throw new Error(`cue: "${word}" is not spoken in scene "${id}". Its words: ${near}`);
}

export function cueEnd(s, id, word, n = 1) {
  const t = cue(s, id, word, n) - (s.voice ? s.voice.start : 0);
  const words = scene(id).sentences.flatMap(x => x.words);
  const w = words.find(w => Math.abs(w.start - t) < 1e-6);
  return (s.voice ? s.voice.start : 0) + (w ? w.end : t);
}

// The start time of sentence i (0-based) of the scene, for cutting pictures on sentences.
export function sentenceAt(s, id, i) {
  const x = scene(id).sentences[i];
  if (!x) throw new Error(`scene "${id}" has ${scene(id).sentences.length} sentences, not ${i + 1}`);
  return (s.voice ? s.voice.start : 0) + x.start;
}

// Captions synced to the voice. style 'subtitle' (long videos: one line low in the frame, on a soft band)
// or 'bold' (shorts: 2 to 3 big words in the safe area, the current word in the accent colour).
export function captions(s, id, { style = 'subtitle', most, color = '#ffffff', accent = '#F2C14E', y } = {}) {
  const v0 = s.voice ? s.voice.start : 0;
  const words = scene(id).sentences.flatMap(x => x.words);
  const max = most ?? (style === 'bold' ? 3 : 6);
  const groups = []; let cur = [];
  for (const w of words) {
    cur.push(w);
    if (cur.length >= max || /[,.?!।]$/.test(w.w)) { groups.push(cur); cur = []; }
  }
  if (cur.length) groups.push(cur);
  s.draw({ at: 0, enter: 'none', overlap: true }, ctx => {
    const t = s.t - v0;
    const g = groups.find((g, i) => t >= g[0].start - 0.05 && t < (groups[i + 1] ? groups[i + 1][0].start - 0.05 : g[g.length - 1].end + 0.6));
    if (!g) return;
    const W = s.W, H = s.H, bold = style === 'bold';
    const size = bold ? (s.portrait ? 92 : 80) : (s.portrait ? 54 : 46);
    ctx.font = `${bold ? 800 : 600} ${size}px ${SI_SANS}`;
    ctx.textAlign = 'left'; ctx.textBaseline = 'middle';
    const parts = g.map(w => w.w), space = ctx.measureText(' ').width;
    const widths = parts.map(p => ctx.measureText(p).width);
    const total = widths.reduce((a, b) => a + b, 0) + space * (parts.length - 1);
    // 16:9 subtitles sit in the bottom cinema bar (doc-kit letterbox), with no band; elsewhere on a soft band
    const bar = s.portrait ? 0 : (H - W / 2.39) / 2;
    const cy = y ?? (bold ? s.safe.y + s.safe.h * 0.72 : (s.portrait ? H * 0.70 : H - bar / 2));
    if (!bold && (s.portrait || y !== undefined)) {
      ctx.fillStyle = 'rgba(0,0,0,0.55)';
      const pad = size * 0.45;
      ctx.beginPath(); ctx.roundRect(W / 2 - total / 2 - pad, cy - size * 0.85, total + pad * 2, size * 1.7, 12); ctx.fill();
    }
    let x = W / 2 - total / 2;
    parts.forEach((p, i) => {
      const w = g[i], now = t >= w.start && t < w.end + 0.15;
      if (bold) { ctx.lineWidth = size * 0.16; ctx.strokeStyle = 'rgba(0,0,0,0.9)'; ctx.lineJoin = 'round'; ctx.strokeText(p, x, cy); }
      ctx.fillStyle = bold && now ? accent : color;
      ctx.fillText(p, x, cy);
      x += widths[i] + space;
    });
  });
}
