// doc-kit.js: documentary building blocks for explainroo scenes (16:9 YouTube, also works 9:16).
// Copy next to scenes.js (the skill does this) and import:
//   import { photo, archive, lower, dateStamp, quote, chapter, worldMap, timeline, stat, letterbox, source, PAPER, AMBER } from './doc-kit.js';
// world.js (Natural Earth, public domain) must sit next to it for worldMap.
import WORLD from './world.js';

export const PAPER = '#EDE6D6';  // warm off-white text
export const AMBER = '#D9A441';  // the one accent: dates, places, numbers that matter
export const DIM = 'rgba(237,230,214,0.62)';
export const RED = '#C0503A';    // routes, danger, the enemy line

// height of the cinema bars that letterbox() draws (0 in a tall frame)
export const BAR = s => (s.portrait ? 0 : (s.H - s.W / 2.39) / 2);

const ease = p => (p < 0 ? 0 : p > 1 ? 1 : p * p * (3 - 2 * p));

// ------------------------------------------------------------------------------ pictures

// A still photo that fills the frame and moves slowly: the "Ken Burns" move.
// move: 'in' | 'out' | 'left' | 'right' | 'up' | 'down' | [x0, y0, z0, x1, y1, z1] (x, y from -1 to 1 of the spare room, z = zoom)
// grade: 'archive' (desaturated, warm, grain-free vignette) | 'clean' | 'mono'
export function photo(s, src, { move = 'in', at = 0, out, grade = 'clean', from = 0, dur, ratio = 1.5, id } = {}) {
  const M = {
    in: [0, 0, 1.02, 0, -0.1, 1.16], out: [0, -0.1, 1.18, 0, 0, 1.03],
    left: [0.6, 0, 1.12, -0.6, 0, 1.12], right: [-0.6, 0, 1.12, 0.6, 0, 1.12],
    up: [0, 0.6, 1.12, 0, -0.6, 1.12], down: [0, -0.6, 1.12, 0, 0.6, 1.12],
  };
  const [x0, y0, z0, x1, y1, z1] = Array.isArray(move) ? move : M[move] || M.in;
  s.camera([]);  // the photo makes its own move; explainroo's automatic camera stays out
  const t0 = s.time(at), t1 = out === undefined ? s.dur : s.time(out);
  const p = ease((s.t - t0 - from) / Math.max(0.1, (dur ?? (t1 - t0))));
  const z = z0 + (z1 - z0) * p;
  // cover the frame for a picture of the given width/height ratio (pass the real one for odd shapes)
  let w = s.W, h = s.W / ratio; if (h < s.H) { h = s.H; w = h * ratio; }
  w *= z; h *= z;
  const x = s.W / 2 + ((x0 + (x1 - x0) * p) * (w - s.W)) / 2;
  const y = s.H / 2 + ((y0 + (y1 - y0) * p) * (h - s.H)) / 2;
  s.image(src, { x, y, w, h, fit: 'cover', frame: 'none', shadow: false, radius: 0, enter: s.time(at) <= 0 ? 'none' : 'fade', dur: 0.8, at, out, id, camera: false, overlap: true });
  grading(s, grade, { at, out });
}

// Real footage that fills the frame (from media.py --kind footage), with the same grades.
export function footage(s, src, { at = 0, out, grade = 'clean', from = 0, speed = 'fit', loop = false } = {}) {
  s.camera([]);
  s.clip(src, { full: true, at, out, from, speed, loop });
  grading(s, grade, { at, out });
}

// Colour grade and vignette over a picture. 'archive' adds a warm sepia wash and a soft flicker.
export function grading(s, grade = 'clean', { at = 0, out } = {}) {
  if (grade === 'none') return;
  s.draw({ at, out, enter: 'none', overlap: true }, ctx => {
    const W = s.W, H = s.H;
    if (grade === 'archive' || grade === 'mono') {
      ctx.globalCompositeOperation = 'saturation'; ctx.fillStyle = grade === 'mono' ? '#000' : 'rgba(0,0,0,0.75)'; ctx.fillRect(0, 0, W, H);
      ctx.globalCompositeOperation = 'soft-light'; ctx.fillStyle = grade === 'mono' ? 'rgba(120,120,120,0.3)' : 'rgba(176,124,60,0.55)'; ctx.fillRect(0, 0, W, H);
      ctx.globalCompositeOperation = 'source-over';
      const f = 0.04 + 0.03 * Math.sin(s.T * 23.7) * Math.sin(s.T * 7.1);
      ctx.fillStyle = `rgba(0,0,0,${f})`; ctx.fillRect(0, 0, W, H);
    }
    const v = ctx.createRadialGradient(W / 2, H / 2, Math.min(W, H) * 0.35, W / 2, H / 2, Math.hypot(W, H) * 0.55);
    v.addColorStop(0, 'rgba(0,0,0,0)'); v.addColorStop(1, grade === 'clean' ? 'rgba(0,0,0,0.45)' : 'rgba(0,0,0,0.7)');
    ctx.fillStyle = v; ctx.fillRect(0, 0, W, H);
  });
}

// Thin black bars top and bottom for a widescreen 2.39:1 feel (16:9 only). Call last in the scene.
export function letterbox(s, { at = 0, out } = {}) {
  if (s.portrait) return;
  const bar = (s.H - s.W / 2.39) / 2;
  s.draw({ at, out, enter: 'none', overlap: true }, ctx => { ctx.fillStyle = '#000'; ctx.fillRect(0, 0, s.W, bar); ctx.fillRect(0, s.H - bar, s.W, bar); });
}

// A dark textured backdrop for maps, quotes, stats and chapter cards.
export function backdrop(s, { at = 0, out, tone = '#0d0f12', glow = 'rgba(217,164,65,0.10)' } = {}) {
  s.camera([]);
  s.draw({ at, out, enter: 'none', overlap: true }, ctx => {
    const W = s.W, H = s.H;
    ctx.fillStyle = tone; ctx.fillRect(0, 0, W, H);
    const g = ctx.createRadialGradient(W * 0.5, H * 0.45, 0, W * 0.5, H * 0.45, Math.max(W, H) * 0.7);
    g.addColorStop(0, glow); g.addColorStop(1, 'rgba(0,0,0,0)'); ctx.fillStyle = g; ctx.fillRect(0, 0, W, H);
    for (let i = 0; i < 90; i++) { ctx.fillStyle = `rgba(255,255,255,${0.015 + s.rand(i) * 0.03})`; ctx.fillRect(s.rand(i + 3) * W, s.rand(i + 9) * H, 2, 2); }
  });
}

// ------------------------------------------------------------------------------ words

// Lower third: a name and a role, bottom left, with a thin amber rule. Leaves after `hold` seconds.
export function lower(s, name, role, { at = 0, hold = 5 } = {}) {
  const t = s.time(at), L = s.safe.left + (s.portrait ? 0 : 10), y = s.portrait ? s.safe.bottom - s.safe.h * 0.28 : s.safe.bottom - 70;
  const k = s.portrait ? 1.15 : 1;
  s.draw({ at: t, out: t + hold, enter: 'none' }, ctx => {
    const p = ease((s.t - t) / 0.6);
    ctx.fillStyle = AMBER; ctx.fillRect(L, y - 62 * k, 6, 108 * k * p);
  });
  s.text(name, { x: L + 26, y: y - 30 * k, align: 'left', size: 54 * k, font: 'display', color: PAPER, at: t + 0.15, out: t + hold, enter: 'slide-right' });
  if (role) s.text(role, { x: L + 28, y: y + 22 * k, align: 'left', size: 30 * k, font: 'body', color: DIM, at: t + 0.35, out: t + hold, enter: 'fade' });
}

// Place and date stamp, top left, typed like a field note: "GIZA, EGYPT  ·  2560 BC".
export function dateStamp(s, text, { at = 0, hold = 4.5 } = {}) {
  const t = s.time(at);
  s.text(text, { x: s.safe.left, y: Math.max(s.safe.top + 24, BAR(s) + 48), align: 'left', size: s.portrait ? 40 : 36, font: 'mono', color: AMBER, at: t, out: t + hold, enter: 'type', cps: 28 });
}

// A source line in the corner, small and quiet: "Photo: NASA" / "Library of Congress".
export function source(s, text, { at = 0, out } = {}) {
  // in the top cinema bar on 16:9 (it stays clear of subtitles), low right on a tall frame
  s.text(text, { x: s.safe.right, y: s.portrait ? s.safe.bottom - 8 : BAR(s) / 2, align: 'right', size: 26, font: 'body', color: 'rgba(237,230,214,0.55)', at, out, enter: 'fade' });
}

// A quote on a dark backdrop: big serif words as they are spoken, then the speaker.
export function quote(s, text, who, { at = 0, whoAt } = {}) {
  backdrop(s, { at: 0 });
  s.text('“', { x: s.cx, y: s.safe.y + s.safe.h * 0.2, size: 220, font: 'display', color: AMBER, at, enter: 'fade' });
  const q = s.text(text, { x: s.cx, y: s.safe.y + s.safe.h * 0.48, valign: 'middle', size: s.portrait ? 76 : 64, lineHeight: 1.22,
    font: 'display', color: PAPER, maxWidth: s.safe.w * (s.portrait ? 0.9 : 0.72), at, enter: 'sync', mark: AMBER });
  if (who) s.text('— ' + who, { x: s.cx, y: q.bottom + 70, size: 34, font: 'body', color: DIM, at: whoAt ?? (s.voice ? s.voice.end - 0.4 : 2), enter: 'fade' });
}

// Chapter card: a small number, a big serif title, a thin rule. Use between acts of a long film.
export function chapter(s, n, title, { at = 0, sub } = {}) {
  backdrop(s, { at: 0 });
  const mid = s.safe.y + s.safe.h * 0.5;
  s.text(typeof n === 'number' ? `Part ${n}` : n, { x: s.cx, y: mid - 120, size: 34, font: 'body', color: AMBER, at, enter: 'fade' });
  s.text(title, { x: s.cx, y: mid, valign: 'middle', size: s.portrait ? 110 : 120, font: 'display', color: PAPER, maxWidth: s.safe.w * 0.85, at: at + 0.3, enter: 'rise', dur: 1.2 });
  s.draw({ at: at + 0.6, enter: 'none' }, ctx => { const p = ease((s.t - at - 0.6) / 1.2), w = 260 * p; ctx.fillStyle = AMBER; ctx.fillRect(s.cx - w / 2, mid + 96, w, 3); });
  if (sub) s.text(sub, { x: s.cx, y: mid + 150, size: 34, font: 'body', color: DIM, at: at + 1, enter: 'fade' });
}

// One big number that matters, counting up, with a line under it.
export function stat(s, value, label, { at = 0, prefix = '', suffix = '', from = 0, decimals = 0, onBackdrop = true } = {}) {
  if (onBackdrop) backdrop(s, { at: 0 });
  const t = s.time(at), mid = s.safe.y + s.safe.h * 0.46;
  s.draw({ at: t, enter: 'none' }, ctx => {
    const p = ease((s.t - t) / 2.2), v = from + (value - from) * p;
    const txt = prefix + v.toLocaleString('en-US', { minimumFractionDigits: decimals, maximumFractionDigits: decimals }) + suffix;
    ctx.font = `400 ${s.portrait ? 240 : 280}px "Instrument Serif", "Noto Serif Sinhala", serif`; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
    ctx.fillStyle = AMBER; ctx.fillText(txt, s.cx, mid);
  }, );
  s.text(label, { x: s.cx, y: mid + (s.portrait ? 190 : 180), size: s.portrait ? 64 : 60, font: 'body', color: PAPER, maxWidth: s.safe.w * 0.8, at: t + 0.6, enter: 'fade' });
}

// ------------------------------------------------------------------------------ maps

// A dark world map that flies to a region, lights countries, drops pins and draws routes.
//   view: { lon, lat, zoom } at the start, and `to: {lon, lat, zoom, at, dur}` for one camera flight
//   light: ['EGY', 'ITA'] (ISO 3-letter codes) light up in amber, one by one from `lightAt`
//   pins: [{ lon, lat, label, at }]          routes: [{ path: [[lon,lat], ...], at, dur, color, dashed }]
export function worldMap(s, { view = { lon: 10, lat: 25, zoom: 1 }, to, light = [], lightAt = 0.6, pins = [], routes = [], at = 0, out } = {}) {
  backdrop(s, { at: 0, out, tone: '#0b1218', glow: 'rgba(80,130,170,0.12)' });
  const W = s.W, H = s.H;
  const viewAt = () => {
    if (!to) return view;
    const p = ease((s.t - s.time(to.at ?? 0)) / (to.dur ?? 3));
    return { lon: view.lon + (to.lon - view.lon) * p, lat: view.lat + (to.lat - view.lat) * p, zoom: view.zoom * Math.pow(to.zoom / view.zoom, p) };
  };
  // equirectangular with a latitude stretch (looks close to Robinson for most regions)
  const proj = (v) => {
    const k = (W / 360) * v.zoom * 1.05;
    return ([lon, lat]) => [W / 2 + (lon - v.lon) * k, H / 2 - (merc(lat) - merc(v.lat)) * k];
  };
  const lit = new Map(light.map((c, i) => [c, s.time(lightAt) + i * 0.35]));
  s.draw({ at, out, enter: 'fade', dur: 0.8 }, ctx => {
    const v = viewAt(), P = proj(v);
    // graticule
    ctx.strokeStyle = 'rgba(160,190,210,0.08)'; ctx.lineWidth = 1;
    for (let lon = -180; lon <= 180; lon += 15) { ctx.beginPath(); for (let lat = -80; lat <= 80; lat += 5) { const [x, y] = P([lon, lat]); lat === -80 ? ctx.moveTo(x, y) : ctx.lineTo(x, y); } ctx.stroke(); }
    for (let lat = -75; lat <= 75; lat += 15) { ctx.beginPath(); const [a, y] = P([-180, lat]), [b] = P([180, lat]); ctx.moveTo(a, y); ctx.lineTo(b, y); ctx.stroke(); }
    for (const c of WORLD) {
      const t = lit.get(c.a3), on = t === undefined ? 0 : ease((s.t - t) / 0.7);
      ctx.beginPath();
      for (const poly of c.p) for (const ring of poly) {
        ring.forEach((pt, i) => { const [x, y] = P(pt); i ? ctx.lineTo(x, y) : ctx.moveTo(x, y); }); ctx.closePath();
      }
      ctx.fillStyle = on > 0 ? mix('#26323b', AMBER, on * 0.85) : '#26323b'; ctx.fill('evenodd');
      ctx.strokeStyle = on > 0 ? `rgba(255,220,150,${0.3 + on * 0.5})` : 'rgba(150,175,190,0.28)'; ctx.lineWidth = on > 0 ? 1.6 : 0.8; ctx.stroke();
    }
    for (const r of routes) {
      const t0 = s.time(r.at ?? 0), p = ease((s.t - t0) / (r.dur ?? 2.5)); if (p <= 0) continue;
      const pts = densify(r.path).map(P), n = Math.max(2, Math.ceil(pts.length * p));
      ctx.strokeStyle = r.color || RED; ctx.lineWidth = 5; ctx.lineCap = 'round'; ctx.lineJoin = 'round';
      ctx.setLineDash(r.dashed ? [14, 12] : []);
      ctx.beginPath(); pts.slice(0, n).forEach(([x, y], i) => (i ? ctx.lineTo(x, y) : ctx.moveTo(x, y))); ctx.stroke(); ctx.setLineDash([]);
      const [hx, hy] = pts[n - 1]; ctx.fillStyle = r.color || RED; ctx.beginPath(); ctx.arc(hx, hy, 9, 0, 7); ctx.fill();
    }
    for (const pin of pins) {
      const t0 = s.time(pin.at ?? 0), p = ease((s.t - t0) / 0.5); if (p <= 0) continue;
      const [x, y] = P([pin.lon, pin.lat]);
      const pulse = ((s.t - t0) % 2) / 2;
      ctx.strokeStyle = `rgba(217,164,65,${0.6 * (1 - pulse)})`; ctx.lineWidth = 2; ctx.beginPath(); ctx.arc(x, y, 10 + pulse * 34, 0, 7); ctx.stroke();
      ctx.fillStyle = AMBER; ctx.beginPath(); ctx.arc(x, y, 9 * p, 0, 7); ctx.fill();
      if (pin.label) {
        ctx.globalAlpha = p; ctx.font = `500 ${s.portrait ? 54 : 50}px "Inter", "Noto Sans Sinhala", sans-serif`; ctx.textBaseline = 'middle';
        const right = pin.side !== 'left'; ctx.textAlign = right ? 'left' : 'right';
        ctx.lineWidth = 6; ctx.strokeStyle = 'rgba(8,12,16,0.85)'; ctx.strokeText(pin.label, x + (right ? 22 : -22), y);
        ctx.fillStyle = PAPER; ctx.fillText(pin.label, x + (right ? 22 : -22), y); ctx.globalAlpha = 1;
      }
    }
  });
}

const merc = lat => (180 / Math.PI) * Math.log(Math.tan(Math.PI / 4 + (Math.max(-80, Math.min(80, lat)) * Math.PI) / 360)) * 0.82 + lat * 0.18;
function densify(path, step = 1.5) {
  const out = [];
  for (let i = 0; i < path.length - 1; i++) {
    const [a, b] = [path[i], path[i + 1]], n = Math.max(1, Math.ceil(Math.hypot(b[0] - a[0], b[1] - a[1]) / step));
    for (let j = 0; j < n; j++) out.push([a[0] + ((b[0] - a[0]) * j) / n, a[1] + ((b[1] - a[1]) * j) / n]);
  }
  out.push(path[path.length - 1]); return out;
}
function mix(a, b, t) {
  const h = c => [1, 3, 5].map(i => parseInt(c.slice(i, i + 2), 16)), A = h(a), B = h(b);
  return `rgb(${A.map((v, i) => Math.round(v + (B[i] - v) * t)).join(',')})`;
}

// ------------------------------------------------------------------------------ timeline

// A horizontal timeline that slides along as dates are spoken.
//   events: [{ year: 1903, label: 'First flight', at: 'flight' }, ...]  (year can be text like '1500 BC')
export function timeline(s, events, { at = 0 } = {}) {
  backdrop(s, { at: 0 });
  const W = s.W, y = s.safe.y + s.safe.h * 0.55, gap = s.portrait ? W * 0.55 : W * 0.32;
  const times = events.map(e => s.time(e.at ?? 0));
  s.draw({ at, enter: 'none' }, ctx => {
    // which event is current, and slide so it sits at the centre
    let k = 0; times.forEach((t, i) => { if (s.t >= t) k = i; });
    const prev = Math.max(0, k - 1), p = k === 0 ? 1 : ease((s.t - times[k]) / 0.9);
    const shift = -(prev + (k - prev) * p) * gap;
    ctx.strokeStyle = 'rgba(237,230,214,0.25)'; ctx.lineWidth = 2; ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(W, y); ctx.stroke();
    events.forEach((e, i) => {
      const x = W / 2 + i * gap + shift, shown = ease((s.t - times[i]) / 0.6);
      if (x < -gap || x > W + gap) return;
      const cur = i === k;
      ctx.fillStyle = shown > 0 ? AMBER : 'rgba(237,230,214,0.35)'; ctx.beginPath(); ctx.arc(x, y, cur ? 12 : 7, 0, 7); ctx.fill();
      ctx.globalAlpha = 0.25 + 0.75 * shown; ctx.textAlign = 'center';
      ctx.font = `400 ${cur ? (s.portrait ? 170 : 180) : 90}px "Instrument Serif", "Noto Serif Sinhala", serif`; ctx.fillStyle = cur ? AMBER : PAPER; ctx.textBaseline = 'alphabetic';
      ctx.fillText(String(e.year), x, y - 40);
      if (shown > 0) { ctx.globalAlpha = shown * (cur ? 1 : 0.55); ctx.font = `400 ${s.portrait ? 52 : 52}px "Inter", "Noto Sans Sinhala", sans-serif`; ctx.fillStyle = PAPER; ctx.textBaseline = 'top'; wrap(ctx, e.label, x, y + 44, s.portrait ? gap * 0.8 : gap * 0.85, 64); }
      ctx.globalAlpha = 1;
    });
  });
}
function wrap(ctx, text, x, y, maxW, lh) {
  let line = '', yy = y;
  for (const w of String(text).split(' ')) { const t = line ? line + ' ' + w : w; if (ctx.measureText(t).width > maxW && line) { ctx.fillText(line, x, yy); line = w; yy += lh; } else line = t; }
  if (line) ctx.fillText(line, x, yy);
}
