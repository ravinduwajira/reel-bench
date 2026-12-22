// motivation-kit.js: shared drawing helpers for /motivation videos (explainroo scenes.js).
// Copy this file into the project folder next to scenes.js and import from it:
//   import { cinema, big, swap, line, chapter, GOLD, INK } from './motivation-kit.js';

export const GOLD = '#E8B04B';  // keyword colour
export const INK = '#F5F1E8';   // warm white text

// Palettes for the light in the background. Pick one per scene or per chapter.
export const LIGHT = {
  gold:   { glow: '#c8891f', dust: '#f3d28a' },   // default: warm, hopeful
  ember:  { glow: '#b5651d', dust: '#f0b27a' },   // struggle, grit, pain
  dawn:   { glow: '#e0a030', dust: '#ffe2a0' },   // payoff, new start
  steel:  { glow: '#3d6f9e', dust: '#b9d4ee' },   // cold truth, discipline, night
  blood:  { glow: '#8e2a20', dust: '#f2a08f' },   // anger, war, sacrifice
};

// Full-frame cinematic background: near-black, a slow breathing light, rising dust, vignette.
// Call it first in every scene. Keeps the camera still unless `camera` is given.
export function cinema(s, { light = 'gold', strength = 0.55, dust = 70, camera = [] } = {}) {
  const L = typeof light === 'string' ? LIGHT[light] || LIGHT.gold : light;
  s.camera(camera);
  s.draw({ at: 0 }, (ctx) => {
    const w = s.W, h = s.H;
    ctx.fillStyle = '#05070a'; ctx.fillRect(0, 0, w, h);
    const pulse = 0.85 + 0.15 * Math.sin(s.T * 0.9);
    const cx = w * 0.5 + Math.sin(s.T * 0.21) * w * 0.06;
    const cy = s.portrait ? h * 0.46 : h * 0.5;
    const r = Math.max(w, h) * (s.portrait ? 0.62 : 0.55);
    const g = ctx.createRadialGradient(cx, cy, 0, cx, cy, r);
    g.addColorStop(0, L.glow); g.addColorStop(0.45, 'rgba(60,35,8,0.35)'); g.addColorStop(1, 'rgba(0,0,0,0)');
    ctx.globalAlpha = strength * pulse; ctx.fillStyle = g; ctx.fillRect(0, 0, w, h);
    for (let i = 0; i < dust; i++) {
      const sp = 14 + s.rand(i) * 30;
      const x = (s.rand(i + 500) * w + Math.sin(s.T * 0.3 + i) * 30 + w) % w;
      const y = h - ((s.rand(i + 900) * h + s.T * sp) % h);
      ctx.globalAlpha = 0.12 + s.rand(i + 77) * 0.35;
      ctx.fillStyle = L.dust;
      ctx.beginPath(); ctx.arc(x, y, 1.2 + s.rand(i + 31) * 2.6, 0, Math.PI * 2); ctx.fill();
    }
    const v = ctx.createRadialGradient(w / 2, h / 2, Math.min(w, h) * 0.3, w / 2, h / 2, Math.max(w, h) * 0.75);
    v.addColorStop(0, 'rgba(0,0,0,0)'); v.addColorStop(1, 'rgba(0,0,0,0.85)');
    ctx.globalAlpha = 1; ctx.fillStyle = v; ctx.fillRect(0, 0, w, h);
  });
}

// A big centred block of words that appear as they are spoken. `\n` breaks lines,
// *stars* make the keyword gold. Default size suits a 9:16 short.
export function big(s, text, o = {}) {
  const size = o.size || (s.portrait ? 128 : 96);
  return s.text(text, {
    x: s.cx, y: s.safe.y + s.safe.h * 0.5, valign: 'middle', size, lineHeight: 1.08,
    bold: true, font: 'display', color: INK, mark: GOLD,
    maxWidth: s.safe.w * (s.portrait ? 0.94 : 0.8), enter: 'sync', ...o,
  });
}

// Show block `a` from the start of the scene, then swap it for `b` on a cue, with no overlap.
export function swap(s, cue, a, b, ob = {}, oa = {}) {
  const t = s.time(cue);
  big(s, a, { at: 0, out: t - 0.35, ...oa });
  return big(s, b, { at: t, ...ob });
}

// A sequence of blocks on cues: steps = [[cue|0, 'text', {opts}], ...]. Each leaves before the next.
export function line(s, steps) {
  steps.forEach(([cue, text, o = {}], i) => {
    const at = cue === 0 ? 0 : s.time(cue);
    const next = steps[i + 1];
    const out = next ? s.time(next[0]) - 0.35 : undefined;
    big(s, text, { at, ...(out !== undefined ? { out } : {}), ...o });
  });
}

// A chapter card for long videos: a small gold label above a big title.
export function chapter(s, label, title, { at = 0, out } = {}) {
  const mid = s.safe.y + s.safe.h * 0.5;
  s.text(label, { x: s.cx, y: mid - (s.portrait ? 120 : 95), size: s.portrait ? 40 : 34, color: GOLD,
    bold: true, font: 'body', at, out, enter: 'fade' });
  s.text(title, { x: s.cx, y: mid + 10, valign: 'middle', size: s.portrait ? 120 : 104, bold: true, font: 'display',
    color: INK, maxWidth: s.safe.w * 0.85, at: at + 0.2, out, enter: 'rise' });
  s.short && s.short.flash && s.short.flash(at, { color: GOLD, alpha: 0.15 });
}
