// Stickman parable engine: glowing stick figures on a dark stage, the hero labelled as a virtue, obstacles labelled
// as the things that stop people (DOUBT, FEAR, LAZINESS...), a goal of light at the end. Everything is a pure
// function of t, so any frame can be rendered alone. The video is described by STORY in story.js.
'use strict';
const W = 1080, H = 1920, FPS = 30;
const cv = document.getElementById('c'), ctx = cv.getContext('2d');
const S = window.STORY;
const ACC = S.accent || '#ff9a2e';
const FONT = '"Inter Tight", "Noto Sans Sinhala", sans-serif';
const BAD = S.enemyColor || '#9b6bff';

// ---------- small helpers ----------
const clamp = (v, a = 0, b = 1) => Math.max(a, Math.min(b, v));
const lerp = (a, b, k) => a + (b - a) * k;
const ease = k => (k = clamp(k), k < .5 ? 2 * k * k : 1 - Math.pow(-2 * k + 2, 2) / 2);
const eout = k => 1 - Math.pow(1 - clamp(k), 3);
const seg = (u, a, b) => clamp((u - a) / (b - a));
function rnd(i) { const x = Math.sin(i * 127.1 + 311.7) * 43758.5453; return x - Math.floor(x); }
function upper(s) { return /[඀-෿]/.test(s) ? s : s.toUpperCase(); }

// text with #accent words: "HOW FAR #WILL #YOU #GO?"
function richText(str, x, y, size, { align = 'center', alpha = 1, pop = 1, color = '#fff', maxW = 940 } = {}) {
  const words = upper(str).split(/\s+/).filter(Boolean);
  ctx.save(); ctx.globalAlpha = alpha; ctx.font = `800 ${size}px ${FONT}`; ctx.textBaseline = 'middle';
  const sp = size * .28, lines = [[]]; let lw = 0;
  for (const w of words) {
    const clean = w.replace(/^#/, ''), ww = ctx.measureText(clean).width;
    if (lw + ww > maxW && lines[lines.length - 1].length) { lines.push([]); lw = 0; }
    lines[lines.length - 1].push({ t: clean, acc: w[0] === '#', w: ww }); lw += ww + sp;
  }
  let n = 0; const total = words.length;
  lines.forEach((ln, li) => {
    const lwid = ln.reduce((a, w) => a + w.w, 0) + sp * (ln.length - 1);
    let cx = align === 'center' ? x - lwid / 2 : x;
    const ly = y + (li - (lines.length - 1) / 2) * size * 1.12;
    for (const w of ln) {
      const k = clamp(pop * total - n); n++;
      if (k > 0) {
        ctx.save(); ctx.globalAlpha = alpha * k;
        const s = .7 + .3 * eout(k) + .08 * Math.sin(k * Math.PI);
        ctx.translate(cx + w.w / 2, ly); ctx.scale(s, s);
        ctx.shadowColor = w.acc ? ACC : 'rgba(255,255,255,.55)'; ctx.shadowBlur = w.acc ? 28 : 10;
        ctx.lineWidth = size * .12; ctx.strokeStyle = 'rgba(0,0,0,.85)'; ctx.lineJoin = 'round';
        ctx.strokeText(w.t, -w.w / 2, 0);
        ctx.fillStyle = w.acc ? ACC : color; ctx.fillText(w.t, -w.w / 2, 0);
        ctx.restore();
      }
      cx += w.w + sp;
    }
  });
  ctx.restore();
}
function label(txt, x, y, color, size = 30, alpha = 1) {
  if (!txt) return;
  ctx.save(); ctx.globalAlpha = alpha; ctx.font = `800 ${size}px ${FONT}`; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
  const hw = ctx.measureText(upper(txt)).width / 2; x = clamp(x, 90 + hw, 900 - hw);   // stay inside the app's safe area
  ctx.shadowColor = color; ctx.shadowBlur = 16; ctx.fillStyle = color === '#ffffff' ? '#fff' : color;
  ctx.fillText(upper(txt), x, y); ctx.restore();
}

// ---------- the stick rig ----------
// angles are world angles measured from straight down, positive = towards where the figure faces
const SC = 1.8;
const R = { torso: 72, head: 23, thigh: 44, shin: 44, upper: 36, fore: 34 };
const P0 = { lean: 0, hL: 0, kL: 0, hR: 0, kR: 0, sL: .15, eL: .2, sR: -.15, eR: .2, head: 0 };
function pose(kind, p, amt = 1) {
  const s = Math.sin(p), c = Math.cos(p);
  switch (kind) {
    case 'walk': return { lean: .06, hL: .45 * s, kL: .7 * Math.max(0, -c), hR: -.45 * s, kR: .7 * Math.max(0, c), sL: -.4 * s, eL: .35, sR: .4 * s, eR: .35, head: 0 };
    case 'climb': return { lean: .18, hL: .25 + .55 * s, kL: .9 * Math.max(0, -c) + .2, hR: .25 - .55 * s, kR: .9 * Math.max(0, c) + .2, sL: -.5 * s, eL: .5, sR: .5 * s, eR: .5, head: .05 };
    case 'run': return { lean: .32, hL: .9 * s, kL: 1.4 * Math.max(0, -c) + .2, hR: -.9 * s, kR: 1.4 * Math.max(0, c) + .2, sL: -.9 * s, eL: 1.5, sR: .9 * s, eR: 1.5, head: .1 };
    case 'bent': return { lean: .95, hL: .3 + .3 * s, kL: .6 + .3 * Math.max(0, -c), hR: .3 - .3 * s, kR: .6 + .3 * Math.max(0, c), sL: 2.5, eL: .5, sR: 2.7, eR: .5, head: .2 };
    case 'push': return { lean: .75, hL: .45 + .08 * s, kL: .5, hR: -.55 - .08 * s, kR: .15, sL: 1.55 + .05 * s, eL: .35, sR: 1.45 - .05 * s, eR: .35, head: .15 };
    case 'stagger': return { lean: -.3, hL: .3, kL: .3, hR: -.2, kR: .2, sL: -1.4, eL: .4, sR: -.9, eR: .6, head: -.35 };
    case 'cheer': return { lean: -.05, hL: .12, kL: 0, hR: -.12, kR: 0, sL: 2.75 + .1 * s, eL: .15, sR: 2.95 - .1 * s, eR: .15, head: -.25 };
    case 'crawl': return { lean: 1.38, hL: -1.15 + .2 * s, kL: -.3, hR: -1.3 - .2 * s, kR: -.15, sL: 1.65 + .45 * s, eL: -.6, sR: 1.65 - .45 * s, eR: -.6, head: -.5 };
    case 'lie': return { lean: 1.55, hL: -1.5, kL: 0, hR: -1.45, kR: -.1, sL: 1.7, eL: -.1, sR: 1.5, eR: -.2, head: -.2 };
    case 'sit': return { lean: -.12, hL: 1.45, kL: 1.7, hR: 1.35, kR: 1.6, sL: .9, eL: .7, sR: .8, eR: .8, head: .55 };
    case 'hang': { const k = amt; return { lean: 0, hL: .1 + .05 * s, kL: .3 * k, hR: -.05 - .05 * s, kR: .4 * k, sL: 3.0 - .9 * k, eL: 1.9 * k, sR: 3.28 + .9 * k, eR: -1.9 * k, head: -.15 * k }; }
    case 'lift': return { lean: -.05, hL: .15, kL: .1, hR: -.15, kR: .1, sL: 2.9, eL: .25 - .2 * s, sR: 3.0, eR: .2 - .2 * s, head: -.3 };
    default: return { ...P0, sL: .15 + .03 * s, sR: -.15 - .03 * s };
  }
}
function mix(a, b, k) { const o = {}; for (const key in a) o[key] = lerp(a[key], b[key] ?? a[key], k); return o; }
const ang = (a, f) => [Math.sin(a) * f, Math.cos(a)];

// hip at (x, y); f = 1 faces right, -1 left. Returns head position.
function stick(x, y, P, { color = '#ffffff', f = 1, sc = SC, alpha = 1, fill, glow = 26, eyes = true } = {}) {
  const k = sc, pt = (ox, oy, a, len) => { const [dx, dy] = ang(a, f); return [ox + dx * len * k, oy + dy * len * k]; };
  const neck = [x + Math.sin(P.lean) * f * R.torso * k, y - Math.cos(P.lean) * R.torso * k];
  const head = [neck[0] + Math.sin(P.lean + P.head) * f * R.head * 1.15 * k, neck[1] - Math.cos(P.lean + P.head) * R.head * 1.15 * k];
  const sh = [lerp(x, neck[0], .9), lerp(y, neck[1], .9)];
  ctx.save(); ctx.globalAlpha = alpha; ctx.lineCap = ctx.lineJoin = 'round';
  ctx.strokeStyle = color; ctx.shadowColor = color; ctx.shadowBlur = glow; ctx.lineWidth = 10 * k;
  const limb = (o, a1, l1, a2, l2) => { const m = pt(o[0], o[1], a1, l1), e = pt(m[0], m[1], a2, l2); ctx.beginPath(); ctx.moveTo(o[0], o[1]); ctx.lineTo(m[0], m[1]); ctx.lineTo(e[0], e[1]); ctx.stroke(); return e; };
  // far limbs dimmer
  ctx.globalAlpha = alpha * .8; limb([x, y], P.hR, R.thigh, P.hR - P.kR, R.shin); limb(sh, P.sR, R.upper, P.sR + P.eR, R.fore);
  ctx.globalAlpha = alpha;
  ctx.beginPath(); ctx.moveTo(x, y); ctx.lineTo(neck[0], neck[1]); ctx.stroke();
  const foot = limb([x, y], P.hL, R.thigh, P.hL - P.kL, R.shin);
  const hand = limb(sh, P.sL, R.upper, P.sL + P.eL, R.fore);
  ctx.beginPath(); ctx.arc(head[0], head[1], R.head * k, 0, 7);
  ctx.fillStyle = fill || color; ctx.fill(); ctx.lineWidth = 5 * k; ctx.stroke();
  if (eyes) {
    ctx.shadowBlur = 0; ctx.fillStyle = fill && fill !== color ? color : '#111';
    const ex = head[0] + f * 7 * k, ey = head[1] - 3 * k;
    ctx.beginPath(); ctx.arc(ex - 4 * k, ey, 2.6 * k, 0, 7); ctx.arc(ex + 6 * k, ey, 2.6 * k, 0, 7); ctx.fill();
  }
  ctx.restore();
  return { head, hand, foot, neck };
}

// ---------- props ----------
function glowRect(x, y, w, h, color, blur = 30, r = 10) {
  ctx.save(); ctx.shadowColor = color; ctx.shadowBlur = blur; ctx.fillStyle = color;
  ctx.beginPath(); ctx.roundRect(x, y, w, h, r); ctx.fill(); ctx.restore();
}
function item(kind, x, y, a = 1) {
  ctx.save(); ctx.globalAlpha = a; ctx.translate(x, y);
  if (kind === 'phone') { glowRect(-26, -46, 52, 92, '#2a2f45', 0, 9); glowRect(-21, -39, 42, 76, '#56a8ff', 40, 5); }
  else if (kind === 'burger') { glowRect(-38, -30, 76, 26, '#e0a246', 24, 14); glowRect(-40, -6, 80, 10, '#5a3417', 10, 4); glowRect(-38, 6, 76, 8, '#7cc44c', 10, 4); glowRect(-36, 14, 72, 16, '#e0a246', 20, 8); }
  else if (kind === 'bed') { glowRect(-70, -10, 140, 34, '#8f8fb8', 24, 8); glowRect(-70, -34, 40, 26, '#d8d8ee', 18, 8); }
  else if (kind === 'bottle') { glowRect(-14, -44, 28, 80, '#5bd18a', 30, 8); glowRect(-7, -60, 14, 18, '#5bd18a', 10, 3); }
  else if (kind === 'money') { glowRect(-44, -24, 88, 48, '#3fbf6a', 30, 6); ctx.fillStyle = '#d9ffe5'; ctx.font = `800 30px ${FONT}`; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.fillText('$', 0, 2); }
  else { ctx.save(); ctx.shadowColor = '#ffd36b'; ctx.shadowBlur = 40; ctx.fillStyle = '#ffd36b'; ctx.beginPath(); ctx.arc(0, 0, 22, 0, 7); ctx.fill(); ctx.restore(); }
  ctx.restore();
}
function arrow(x, y, a, txt, color) {
  ctx.save(); ctx.translate(x, y); ctx.rotate(a);
  ctx.strokeStyle = '#ddd'; ctx.shadowColor = color; ctx.shadowBlur = 14; ctx.lineWidth = 5; ctx.lineCap = 'round';
  ctx.beginPath(); ctx.moveTo(-110, 0); ctx.lineTo(0, 0); ctx.stroke();
  ctx.fillStyle = color; ctx.beginPath(); ctx.moveTo(14, 0); ctx.lineTo(-10, -11); ctx.lineTo(-10, 11); ctx.fill();
  ctx.beginPath(); ctx.moveTo(-110, 0); ctx.lineTo(-128, -10); ctx.moveTo(-110, 0); ctx.lineTo(-128, 10); ctx.stroke();
  ctx.restore();
  if (txt) label(txt, x, y - 34, color, 30);
}
function smoke(x, y, k, color, seed = 1) {
  for (let i = 0; i < 26; i++) {
    const a = rnd(i + seed) * 6.28, d = eout(k) * (60 + 140 * rnd(i * 3 + seed)), r = 8 + 18 * rnd(i * 7 + seed);
    ctx.save(); ctx.globalAlpha = (1 - k) * .7; ctx.fillStyle = color; ctx.shadowColor = color; ctx.shadowBlur = 20;
    ctx.beginPath(); ctx.arc(x + Math.cos(a) * d, y + Math.sin(a) * d - k * 60, r * (1 - k * .5), 0, 7); ctx.fill(); ctx.restore();
  }
}

// ---------- the journey: one continuous world, the camera follows the hero ----------
const STAIRS = (S.world || 'stairs') === 'stairs';
const STEP_W = 96, STEP_H = 48, SLOPE = STAIRS ? STEP_H / STEP_W : 0, BASE = 0;
const groundAt = x => BASE - (STAIRS ? Math.max(0, Math.floor(x / STEP_W)) * STEP_H : 0);
const rampAt = x => BASE - SLOPE * Math.max(0, x);
const HIP = (R.thigh + R.shin) * SC * .93;

const BEAT_SPEED = { walk: 1, climb: 1, run: 2.2, tempt: .55, grab: .35, throw: .7, weight: .45, block: 0, words: .8, fall: 0, rise: 0, crawl: .3, goal: 1, pause: 0, quit: 0 };
const BASE_SPEED = STAIRS ? 150 : 210;
const beats = []; let T = 0;
for (const b of (S.beats || [])) { beats.push({ ...b, t0: T, t1: T + b.dur }); T += b.dur; }
const TOTAL = (S.mode === 'compare' || S.mode === 'brick' || S.mode === 'pebble') ? (S.dur || 15) : T + (S.endHold ?? 1.5);

// hero state per time: down after a fall until a 'rise'
function beatAt(t) { for (const b of beats) if (t < b.t1) return b; return beats[beats.length - 1]; }
function downAt(t) {
  let down = false;
  for (const b of beats) { if (b.t0 > t) break; if (b.do === 'fall' && t >= b.t0 + b.dur * .3) down = true; if (b.do === 'rise' && t >= b.t0 + b.dur * .6) down = false; }
  return down;
}
function speedAt(t) {
  const b = beatAt(t); if (!b || t > T) return 0;
  const u = (t - b.t0) / b.dur;
  let s = BEAT_SPEED[b.do] ?? 1;
  if (downAt(t)) s = b.do === 'goal' ? .35 : (b.do === 'fall' ? (u > .55 ? .3 : 0) : .3);
  if (b.do === 'tempt') s = u < .3 ? .6 : u < .62 ? 0 : 1;
  if (b.do === 'grab') s = u < .72 ? .18 : 1.1;
  if (b.do === 'weight') s = u < .15 ? 1 : u < .78 ? .35 : 1;
  if (b.do === 'block') s = u < .2 ? .8 : u < .72 ? 0 : 1.1;
  if (b.do === 'goal') s *= u < .62 ? 1 : 0;
  if (b.do === 'throw') s = .75;
  return s * BASE_SPEED;
}
// integrate the hero's x once
const XS = new Float32Array(Math.ceil(TOTAL * FPS) + 2);
for (let i = 1; i < XS.length; i++) XS[i] = XS[i - 1] + speedAt((i - 1) / FPS) / FPS;
const heroX = t => { const f = t * FPS, i = Math.floor(f); return lerp(XS[Math.min(i, XS.length - 1)], XS[Math.min(i + 1, XS.length - 1)], f - i); };
const GOAL_X = beats.length ? heroX(beats[beats.length - 1].t0 + beats[beats.length - 1].dur * .62) + 150 : 0;

function heroPose(t) {
  const b = beatAt(t), u = b ? (t - b.t0) / b.dur : 0, x = heroX(t);
  const walkK = STAIRS ? 'climb' : (b && b.do === 'run' ? 'run' : 'walk');
  const ph = x / (STAIRS ? 34 : 40);
  let P = pose(walkK, ph), f = 1, flash = 0, sink = 0;
  if (downAt(t)) {
    P = pose('crawl', x / 14); sink = 70;
    if (b.do === 'fall') { const k = seg(u, .3, .45); P = mix(pose('stagger', 0), pose('lie', 0), k); sink = 70 * k; if (u > .55) P = mix(pose('lie', 0), pose('crawl', x / 14), seg(u, .55, .7)); }
    if (b.do === 'goal' && u > .62) { P = mix(pose('crawl', x / 14), pose('lie', 0), seg(u, .62, .7)); }
    return { P, f, flash: b.do === 'fall' ? Math.max(0, 1 - Math.abs(u - .3) * 8) : 0, sink };
  }
  switch (b && b.do) {
    case 'tempt': if (u > .3 && u < .62) { P = mix(P, pose('stand', t * 3), seg(u, .3, .36)); P.head = u < .48 ? .5 : -.3; } break;
    case 'grab': if (u < .72) { P = mix(pose('push', t * 9), pose(walkK, ph), .4); P.hR = -.9 + .15 * Math.sin(t * 20); P.kR = .1; } else if (u < .8) { P.hR = -1.2; } break;
    case 'throw': { for (const h of throwHits(b)) { const d = t - h; if (d > 0 && d < .45) { P = mix(P, pose('stagger', 0), Math.sin(d / .45 * Math.PI)); flash = Math.max(flash, 1 - d / .3); } } break; }
    case 'weight': if (u > .15 && u < .82) { P = pose('bent', x / 22); sink = 26 * seg(u, .15, .2); } else if (u >= .82 && u < .9) P = pose('lift', 0); break;
    case 'block': if (u > .2 && u < .72) P = pose('push', t * 8); break;
    case 'fall': P = mix(P, pose('stagger', 0), seg(u, 0, .3)); break;
    case 'rise': { const k = seg(u, .1, .6); P = mix(pose('lie', 0), pose('stand', t), k); sink = 70 * (1 - k); break; }
    case 'goal': if (u > .62) P = mix(P, pose('cheer', t * 4), seg(u, .62, .72)); break;
    case 'pause': case 'quit': P = pose('stand', t * 3); break;
  }
  return { P, f, flash, sink };
}
function throwHits(b) { const n = (b.words || ['DOUBT']).length; return Array.from({ length: n }, (_, i) => b.t0 + b.dur * (.22 + .6 * i / Math.max(1, n - 1 || 1)) + .55); }

function drawBackdrop(cam) {
  const g = ctx.createLinearGradient(0, 0, 0, H); g.addColorStop(0, '#07070c'); g.addColorStop(1, STAIRS ? '#15141c' : '#120c0a');
  ctx.fillStyle = g; ctx.fillRect(0, 0, W, H);
  if (STAIRS) {
    // tall dark hall with light shafts, parallax
    for (let i = -2; i < 12; i++) {
      const px = ((i * 170 - cam.x * .25) % 1700 + 1700) % 1700 - 300, w = 50 + 60 * rnd(i + 9);
      const lg = ctx.createLinearGradient(px, 0, px + w, 0); lg.addColorStop(0, 'rgba(255,255,255,0)'); lg.addColorStop(.5, `rgba(200,200,230,${.035 + .05 * rnd(i)})`); lg.addColorStop(1, 'rgba(255,255,255,0)');
      ctx.fillStyle = lg; ctx.fillRect(px, 0, w, H);
    }
  } else {
    const hz = H * .63 - (cam.y - 0) * .1;
    const hg = ctx.createRadialGradient(W * .7, hz, 10, W * .7, hz, 900); hg.addColorStop(0, 'rgba(255,140,60,.28)'); hg.addColorStop(1, 'rgba(255,140,60,0)');
    ctx.fillStyle = hg; ctx.fillRect(0, 0, W, H);
  }
  // dust
  for (let i = 0; i < 60; i++) {
    const x = ((rnd(i) * 1600 - cam.x * (.3 + .4 * rnd(i + 3))) % 1300 + 1300) % 1300 - 110, y = (rnd(i + 7) * H + Date.now() * 0) % H;
    ctx.fillStyle = `rgba(255,240,220,${.05 + .12 * rnd(i + 1)})`; ctx.beginPath(); ctx.arc(x, (y - (cam.t * 12 * (1 + rnd(i))) % H + H) % H, 1 + 2 * rnd(i + 2), 0, 7); ctx.fill();
  }
}
function drawGround(cam, toS) {
  if (STAIRS) {
    const i0 = Math.floor((cam.x - W) / STEP_W), i1 = Math.ceil((cam.x + W) / STEP_W);
    for (let i = i1; i >= Math.max(-6, i0); i--) {
      const x = i * STEP_W, gy = BASE - Math.max(0, i) * STEP_H, [sx, sy] = toS(x, gy);
      const fg = ctx.createLinearGradient(0, sy, 0, sy + STEP_H); fg.addColorStop(0, '#5d5c66'); fg.addColorStop(1, '#2b2a31');
      ctx.fillStyle = '#3a3942'; ctx.fillRect(sx, sy, STEP_W + 1, H);                 // riser + body
      ctx.fillStyle = fg; ctx.fillRect(sx, sy, STEP_W + 1, STEP_H);
      ctx.fillStyle = 'rgba(230,230,245,.55)'; ctx.fillRect(sx, sy, STEP_W + 1, 3);       // lit edge
      ctx.fillStyle = 'rgba(0,0,0,.35)'; ctx.fillRect(sx, sy + STEP_H - 3, STEP_W + 1, 3);
    }
    // fog at the bottom so the stairs fall into darkness
    const fg = ctx.createLinearGradient(0, H * .72, 0, H); fg.addColorStop(0, 'rgba(7,7,12,0)'); fg.addColorStop(1, 'rgba(7,7,12,.95)');
    ctx.fillStyle = fg; ctx.fillRect(0, 0, W, H);
  } else {
    const [, gy] = toS(0, BASE);
    ctx.fillStyle = '#0d0b0b'; ctx.fillRect(0, gy, W, H - gy);
    ctx.save(); ctx.shadowColor = '#ff9a5a'; ctx.shadowBlur = 18; ctx.strokeStyle = 'rgba(255,170,110,.55)'; ctx.lineWidth = 3;
    ctx.beginPath(); ctx.moveTo(0, gy); ctx.lineTo(W, gy); ctx.stroke(); ctx.restore();
    for (let i = 0; i < 20; i++) { const x = ((i * 140 - cam.x) % 2800 + 2800) % 2800 - 200; ctx.fillStyle = 'rgba(255,255,255,.05)'; ctx.fillRect(x, gy + 26, 60, 4); }
  }
}
function drawGoal(t, toS) {
  if (!beats.length) return;
  const gb = beats[beats.length - 1]; if (gb.do !== 'goal') return;
  const k = seg(t, gb.t0, gb.t0 + .8); if (k <= 0) return;
  const lit = seg(t, gb.t0 + gb.dur * .6, gb.t0 + gb.dur * .7);
  const [gx, gy] = toS(GOAL_X, groundAt(GOAL_X));
  const kind = (S.goal && S.goal.kind) || (STAIRS ? 'door' : 'sign'), txt = (S.goal && S.goal.label) || 'SUCCESS';
  ctx.save(); ctx.globalAlpha = k;
  if (kind === 'door') {
    const dw = 170, dh = 300;
    const lg = ctx.createRadialGradient(gx + dw / 2, gy - dh / 2, 10, gx + dw / 2, gy - dh / 2, 500 + 700 * lit);
    lg.addColorStop(0, `rgba(200,150,255,${.45 + .4 * lit})`); lg.addColorStop(1, 'rgba(120,60,255,0)');
    ctx.fillStyle = lg; ctx.fillRect(0, 0, W, H);
    ctx.fillStyle = '#4a2d18'; ctx.fillRect(gx - 14, gy - dh - 14, dw + 28, dh + 14);
    const dg = ctx.createLinearGradient(gx, gy - dh, gx + dw, gy); dg.addColorStop(0, '#f2e6ff'); dg.addColorStop(1, '#a66bff');
    ctx.shadowColor = '#c08bff'; ctx.shadowBlur = 60; ctx.fillStyle = dg; ctx.fillRect(gx, gy - dh, dw, dh);
    label(txt, gx + dw / 2, gy - dh - 50, '#e6d2ff', 40);
  } else {
    const pw = 360, ph = 330;
    ctx.strokeStyle = '#3b2a1a'; ctx.lineWidth = 12; ctx.beginPath(); ctx.moveTo(gx, gy); ctx.lineTo(gx, gy - ph); ctx.moveTo(gx + pw, gy); ctx.lineTo(gx + pw, gy - ph); ctx.stroke();
    ctx.shadowColor = ACC; ctx.shadowBlur = 30 + 50 * lit; ctx.strokeStyle = ACC; ctx.lineWidth = 6;
    ctx.beginPath(); ctx.roundRect(gx - 40, gy - ph - 90, pw + 80, 110, 18); ctx.stroke();
    ctx.fillStyle = `rgba(0,0,0,.6)`; ctx.fill();
    ctx.globalAlpha = k; label(txt, gx + pw / 2, gy - ph - 35, '#ffe2b8', 64);
    ctx.globalAlpha = k * (.4 + .6 * lit); ctx.strokeStyle = ACC; ctx.lineWidth = 4; ctx.beginPath(); ctx.moveTo(gx, gy - 120); ctx.lineTo(gx + pw, gy - 120); ctx.stroke();
  }
  ctx.restore();
  if (lit > 0) { ctx.save(); ctx.globalAlpha = lit * .3 * (1 - seg(t, gb.t0 + gb.dur * .7, gb.t0 + gb.dur * .7 + .6)); ctx.fillStyle = '#fff'; ctx.fillRect(0, 0, W, H); ctx.restore(); }
}

function drawEnemy(b, t, hero, toS) {
  const u = (t - b.t0) / b.dur, col = b.color || BAD, name = b.enemy;
  const out = b.do === 'throw' || b.do === 'words' ? 1.2 : 1;
  const fadeIn = seg(u, 0, .12), gone = b.do === 'block' ? seg(u, .7, .78) : b.do === 'grab' ? seg(u, .72, .9) : seg(u, .85 * out, 1);
  if (u < 0 || u > 1.2) return;
  const hx = hero.x;
  if (b.do === 'tempt') {
    const ex = b._ex ?? (b._ex = heroX(b.t0 + b.dur * .3) + 170), [sx, sy] = toS(ex, groundAt(ex) - HIP);
    const a = fadeIn * (1 - gone), P = mix(pose('stand', t * 2), { ...pose('stand', 0), sL: 1.5, eL: .1 }, 1);
    const h = stick(sx, sy, P, { color: col, f: -1, fill: '#1a1424', alpha: a });
    item(b.item || 'phone', h.hand[0] - 10, h.hand[1] - 20, a);
    label(name, h.head[0], h.head[1] - 70, col, 36, a);
    if (gone > 0) smoke(sx, sy - 60, gone, col, 3);
  } else if (b.do === 'grab') {
    const k = seg(u, 0, .12), a = 1 - gone;
    const ex = hero.wx - 120, gy = groundAt(ex);
    const rise = 1 - eout(k);
    const [sx, sy] = toS(ex, gy - HIP * .7 + rise * 200);
    const P = { lean: .9 + .1 * Math.sin(t * 7), hL: -1, kL: -.4, hR: -1.2, kR: -.2, sL: 1.6, eL: -.2, sR: 1.4, eR: .1, head: -.4 };
    const h = stick(sx, sy, P, { color: col, f: 1, fill: '#1a1424', alpha: a * k });
    if (u < .72) { ctx.save(); ctx.globalAlpha = a; ctx.strokeStyle = col; ctx.shadowColor = col; ctx.shadowBlur = 20; ctx.lineWidth = 12; ctx.lineCap = 'round'; ctx.beginPath(); ctx.moveTo(h.hand[0], h.hand[1]); ctx.lineTo(hero.foot[0], hero.foot[1]); ctx.stroke(); ctx.restore(); }
    label(name, h.head[0], h.head[1] - 70, col, 36, a * k);
    if (gone > 0) smoke(sx, sy, gone, col, 5);
  } else if (b.do === 'throw') {
    const hits = throwHits(b), words = b.words || ['DOUBT'];
    const ex = hx - 250, [sx, sy] = toS(ex, (STAIRS ? rampAt(ex) : BASE) - HIP);
    const a = fadeIn * (1 - seg(u, .92, 1));
    const eh = stick(sx, sy, { ...pose('stand', 0), sL: 2.6 + Math.sin(t * 6) * .5, eL: .3 }, { color: col, f: 1, fill: '#1a1424', alpha: a });
    label(name, eh.head[0], eh.head[1] - 70, col, 36, a);
    hits.forEach((h, i) => {
      const k = seg(t, h - .55, h);
      if (k <= 0 || k >= 1) return;
      const tx = hero.neck[0] - 20, ty = hero.neck[1] + 40, ox = eh.hand[0], oy = eh.hand[1];
      const x = lerp(ox, tx, k), y = lerp(oy, ty, k) - Math.sin(k * Math.PI) * 160;
      arrow(x, y, Math.atan2(ty - oy, tx - ox) + (k - .5) * 1.1, words[i], col);
    });
  } else if (b.do === 'words') {
    (b.words || []).forEach((w, i) => {
      const k = seg(u, .08 + .12 * i, .2 + .12 * i), a = k * (1 - seg(u, .85, 1));
      const wx = clamp(hero.head[0] + (i % 2 ? 150 : -150), 300, 780), wy = hero.head[1] - 130 - i * 78;
      richText(w, wx, wy, 46, { alpha: a, color: i % 2 ? '#ff5a5a' : '#fff', maxW: 560 });
    });
    for (let i = 0; i < 5; i++) {
      const cx = hx - 230 - i * 75, [sx, sy] = toS(cx, (STAIRS ? rampAt(cx) : BASE) - HIP * .75);
      stick(sx, sy, { ...pose('stand', t * 3 + i), sL: i % 2 ? 2.6 + .3 * Math.sin(t * 8 + i) : .2 }, { color: '#888', f: 1, fill: '#222', alpha: .6 * seg(u, 0, .15) * (1 - seg(u, .85, 1)), sc: SC * .75, glow: 6 });
    }
  } else if (b.do === 'weight') {
    const k = seg(u, .02, .17), off = seg(u, .8, .95);
    const bx = hero.neck[0] + off * 260, by = lerp(hero.neck[1] - 700, hero.neck[1] - 80, eout(k)) - off * 90 + off * off * 600;
    if (u > 1) return;
    ctx.save(); ctx.translate(bx, by); ctx.rotate(off * 1.2);
    glowRect(-150, -80, 300, 140, '#2b2433', 0, 8);
    ctx.strokeStyle = col; ctx.shadowColor = col; ctx.shadowBlur = 24; ctx.lineWidth = 4; ctx.strokeRect(-150, -80, 300, 140);
    ctx.restore(); label(name, bx, by - 40, col, 40, 1 - seg(u, .9, .95));
  } else if (b.do === 'block') {
    const ex = b._ex ?? (b._ex = heroX(b.t0 + b.dur * .2) + 150), [sx, sy] = toS(ex, groundAt(ex) - HIP);
    const a = fadeIn * (1 - gone);
    const P = mix(pose('stand', t), { ...pose('push', t * 8), lean: -.5 }, seg(u, .2, .25));
    const h = stick(sx, sy, P, { color: col, f: -1, fill: '#1a1424', alpha: a, sc: SC * 1.3 });
    label(name, h.head[0], h.head[1] - 75, col, 38, a);
    if (gone > 0) smoke(sx, sy - 80, seg(u, .7, 1), col, 7);
  } else if (b.do === 'fall' && name) {
    // something huge strikes: a dark blade of light from above
    const k = seg(u, .12, .3), a = 1 - seg(u, .5, .75);
    const [sx] = toS(hx + 40, 0);
    ctx.save(); ctx.globalAlpha = a; ctx.translate(sx + 30, lerp(-400, hero.head[1] - 40, eout(k)));
    ctx.fillStyle = '#1b1820'; ctx.strokeStyle = col; ctx.shadowColor = col; ctx.shadowBlur = 30; ctx.lineWidth = 5;
    ctx.beginPath(); ctx.moveTo(-60, -900); ctx.lineTo(60, -900); ctx.lineTo(60, -40); ctx.lineTo(0, 40); ctx.lineTo(-60, -40); ctx.closePath(); ctx.fill(); ctx.stroke();
    ctx.restore();
    label(name, sx + 30, lerp(-400, hero.head[1] - 40, eout(k)) - 300, col, 46, a);
  }
}

function frameJourney(t) {
  const x = heroX(t), hp = heroPose(t);
  const lead = STAIRS ? 0 : 0;
  const camX = x + 60 + lead, camY = rampAt(x) - 0;
  const cam = { x: camX, y: camY, t };
  const shakeB = beats.find(b => (b.do === 'fall' && Math.abs(t - (b.t0 + b.dur * .3)) < .35) || (b.do === 'weight' && Math.abs(t - (b.t0 + b.dur * .17)) < .25));
  const shake = shakeB ? Math.sin(t * 90) * 14 : 0;
  const zoom = 1 + .04 * Math.sin(t * .4);
  const toS = (wx, wy) => [W * .42 + (wx - camX) * zoom + shake, H * .66 + (wy - camY) * zoom + shake * .6];
  drawBackdrop(cam);
  drawGround(cam, toS);
  drawGoal(t, toS);
  const hipW = (STAIRS ? rampAt(x) : BASE) - HIP + hp.sink;
  const [hx, hy] = toS(x, hipW);
  // enemies behind
  const b = beatAt(t);
  const heroInfo = { x, wx: x, head: [hx, hy - 160], neck: [hx, hy - 100], foot: [hx - 40, hy + 120] };
  // draw hero first to get limb positions, then enemies, then hero again on top for grabs
  ctx.save(); ctx.globalAlpha = 0; const hpos = stick(hx, hy, hp.P, { f: 1 }); ctx.restore();
  Object.assign(heroInfo, hpos);
  for (const e of beats) if (e.enemy || e.do === 'words') { if (t >= e.t0 && t <= e.t1 + .5) drawEnemy(e, t, heroInfo, toS); }
  const red = hp.flash > 0;
  stick(hx, hy, hp.P, { f: 1, color: red ? '#ff6b6b' : (S.hero && S.hero.color) || '#ffffff', fill: '#ffffff' });
  // trail of red light when crawling (no gore, just a glow)
  if (downAt(t)) { ctx.save(); const tg = ctx.createLinearGradient(hx - 400, 0, hx, 0); tg.addColorStop(0, 'rgba(255,40,60,0)'); tg.addColorStop(1, 'rgba(255,40,60,.45)'); ctx.fillStyle = tg; ctx.fillRect(hx - 400, hy + 50, 380, 10); ctx.restore(); }
  const carrying = b && b.do === 'weight' && t > b.t0 + b.dur * .12 && t < b.t0 + b.dur * .85;
  if (!carrying) label((S.hero && S.hero.label) || 'YOU', hpos.head[0], hpos.head[1] - 70, (S.hero && S.hero.labelColor) || ACC, 40);
}

// ---------- compare mode: lanes of figures doing the same task over days, with counters ----------
function frameCompare(t) {
  const L = S.lanes, n = L.length, dur = TOTAL, days = S.days || 100;
  const g = ctx.createLinearGradient(0, 0, 0, H); g.addColorStop(0, '#0a0a12'); g.addColorStop(1, '#1a1a2a');
  ctx.fillStyle = g; ctx.fillRect(0, 0, W, H);
  const prog = k => Math.pow(clamp(k), 1.6);                           // days speed up
  const run = clamp((t - .6) / (dur - 2.2)), day = Math.max(1, Math.round(1 + (days - 1) * prog(run)));
  const xs = L.map((_, i) => W * (n === 2 ? [.3, .7][i] : (.2 + .3 * i)));
  const floorY = H * .74, task = S.task || 'stack';
  // goal line
  const goalY = H * .36;
  const winner = L.reduce((a, l, i) => (l.rate > L[a].rate ? i : a), 0);
  ctx.fillStyle = '#20202e'; ctx.fillRect(0, floorY, W, H - floorY);
  ctx.save(); ctx.strokeStyle = 'rgba(255,255,255,.25)'; ctx.lineWidth = 2; ctx.beginPath(); ctx.moveTo(0, floorY); ctx.lineTo(W, floorY); ctx.stroke(); ctx.restore();
  for (let i = 0; i < n; i++) {
    const l = L[i], col = l.color || ['#ffd23d', '#ffffff', '#ff4b3a'][i % 3], x = xs[i];
    const qd = l.quit ? l.quit.day : Infinity, eff = Math.min(day, qd), quitK = l.quit ? seg(day, qd, qd + days * .04) : 0;
    const value = Math.round(eff * l.rate);
    if (task === 'pullup') {
      const barY = H * .47;
      ctx.save(); ctx.strokeStyle = '#8a8a9a'; ctx.lineWidth = 9; ctx.beginPath(); ctx.moveTo(x - 95, barY); ctx.lineTo(x + 95, barY); ctx.stroke();
      ctx.lineWidth = 7; ctx.beginPath(); ctx.moveTo(x - 95, barY); ctx.lineTo(x - 95, floorY); ctx.moveTo(x + 95, barY); ctx.lineTo(x + 95, floorY); ctx.stroke(); ctx.restore();
      if (quitK > 0) {
        const P = pose('sit', t * 2);
        stick(x - 20, floorY - 52, P, { color: col, f: 1, alpha: 1, fill: col });
        if (l.quit.say) bubble(x, floorY - 330, l.quit.say, quitK);
      } else {
        const sp = (1 + 3 * l.rate / Math.max(...L.map(z => z.rate))) * (S.reps || 2.2), k = .5 - .5 * Math.cos(t * sp);
        const hipY = barY + 240 - k * 115;
        stick(x, hipY, pose('hang', 0, k), { color: col, f: 1, fill: col, glow: l.rate === L[winner].rate ? 40 : 22 });
        if (l.fire) { ctx.save(); ctx.globalAlpha = .25 + .15 * Math.sin(t * 9); ctx.fillStyle = col; ctx.shadowColor = col; ctx.shadowBlur = 80; ctx.beginPath(); ctx.ellipse(x, hipY - 60, 90, 190, 0, 0, 7); ctx.fill(); ctx.restore(); }
      }
    } else {
      const maxV = Math.max(...L.map(z => z.rate)) * days, bh = 46, maxBlocks = Math.floor((floorY - goalY) / bh);
      const blocks = Math.min(maxBlocks, Math.floor(maxBlocks * value / maxV + (value > 0 ? 1 : 0)));
      for (let j = 0; j < blocks; j++) {
        const jit = (l.wobble ? Math.sin(t * 3 + j) * 6 * (j / maxBlocks) : 0) + (rnd(j + i * 50) - .5) * 10;
        glowRect(x - 55 + jit, floorY - (j + 1) * bh, 110, bh - 5, col, 14, 7);
        ctx.fillStyle = 'rgba(0,0,0,.25)'; ctx.fillRect(x - 55 + jit, floorY - (j + 1) * bh + bh - 12, 110, 7);
      }
      const fx = x + 120 * (i === n - 1 ? 1 : -1), facing = i === n - 1 ? -1 : 1;
      if (quitK > 0) { stick(fx, floorY - 52, pose('sit', t), { color: col, f: facing, fill: col }); if (l.quit.say) bubble(fx, floorY - 330, l.quit.say, quitK); }
      else stick(fx, floorY - HIP, pose('lift', t * 6), { color: col, f: facing, fill: col });
    }
    // labels + counter
    label(l.label, x, 500, col, 30);
    const cv = l.quit && day > qd ? Math.round(qd * l.rate) : value;
    richText(cv.toLocaleString('en-US'), x, 560, 60, { color: col === '#ffffff' ? '#fff' : col, maxW: 400 });
    label(l.name || '', x, floorY + 90, col, 30);
  }
  if (task === 'stack') {
    const done = seg(t, dur - 2.4, dur - 1.6);
    ctx.save(); ctx.globalAlpha = .4 + .6 * done; label((S.goal && S.goal.label) || 'SUCCESS', W / 2, goalY - 40, done > 0 ? '#9bd1ff' : '#5f78a0', 80); ctx.restore();
  }
  richText(`DAY ${day}`, W / 2, 410, 72, {});
}
function bubble(x, y, txt, a) {
  ctx.save(); ctx.globalAlpha = a; ctx.font = `800 34px ${FONT}`;
  const lines = upper(txt).split(/\s*\|\s*|(?<=\.)\s+/); const w = Math.max(...lines.map(s => ctx.measureText(s).width)) + 50, h = lines.length * 42 + 34;
  ctx.fillStyle = '#f2f2f2'; ctx.strokeStyle = '#111'; ctx.lineWidth = 4;
  ctx.beginPath(); ctx.roundRect(x - w / 2, y - h / 2, w, h, 12); ctx.fill(); ctx.stroke();
  ctx.beginPath(); ctx.moveTo(x - 10, y + h / 2); ctx.lineTo(x + 5, y + h / 2 + 30); ctx.lineTo(x + 25, y + h / 2); ctx.fill();
  ctx.fillStyle = '#111'; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
  lines.forEach((s, i) => ctx.fillText(s, x, y + (i - (lines.length - 1) / 2) * 42));
  ctx.restore();
}


// ---------- brick mode: the waiting figure, the one who never arrives, the plain figure with a brick, a house ----------
const BR = S.mode === 'brick' ? (() => {
  const o = { gy: 1250, pile: 130, drop: 400, bw: 110, bh: 46, cols: 3, rows: 5, wx0: 470, sitX: 300, standAt: S.standAt || 11.3 };
  const cyc = []; let s = o.standAt + .8, from = o.sitX;
  [2.2, 1.8, 1.5, 1.2, 1.0, .9].forEach(L => { cyc.push({ s, L, n: 1, from }); s += L; from = o.drop; });
  for (let i = 0; i < 4; i++) { cyc.push({ s, L: .8, n: 2, from }); s += .8; from = o.drop; }
  const pl = [S.discPlace || 10.0];
  for (const c of cyc) for (let j = 0; j < c.n; j++) pl.push(c.s + c.L * .9 + j * .07);
  return Object.assign(o, { cyc, pl, end: s });
})() : null;
function brickAt(x, y, w, h, a = 1) {
  ctx.save(); ctx.globalAlpha = a; glowRect(x - w / 2, y - h / 2, w - 4, h - 4, '#d2693a', 10, 5);
  ctx.fillStyle = 'rgba(255,255,255,.18)'; ctx.fillRect(x - w / 2 + 4, y - h / 2 + 3, w - 12, 5);
  ctx.fillStyle = 'rgba(0,0,0,.25)'; ctx.fillRect(x - w / 2 + 3, y + h / 2 - 12, w - 10, 6); ctx.restore();
}
const slot = k => ({ x: BR.wx0 + (k % BR.cols + .5) * BR.bw, y: BR.gy - (Math.floor(k / BR.cols) + .5) * BR.bh });
function frameBrick(t) {
  const cam = { x: 0, y: 0, t }, toS = (wx, wy) => [wx, BR.gy + wy];
  drawBackdrop(cam); drawGround(cam, toS);
  const gy = BR.gy, carry = (P, two) => { P.sL = 1.3; P.eL = .15; P.sR = 1.2; P.eR = .15; return P; };
  // "motivation": a glowing figure that flickers in the distance and never comes
  [[2.4, 4.3, 1], [5.2, 6.4, .55]].forEach(([a, b, mx]) => {
    if (t < a || t > b + .8) return;
    const al = mx * seg(t, a, a + .5) * (1 - seg(t, b, b + .6)) * (.7 + .3 * Math.sin(t * 23)) * (t > b - .5 ? (.5 + .5 * Math.sin(t * 40)) : 1);
    if (al <= 0) return;
    const mp = { ...pose('stand', t * 2), sL: .5 + .2 * Math.sin(t * 2), sR: -.4 };
    const h = stick(790, gy - HIP * .9, mp, { color: '#ffd23d', fill: '#fff3b0', f: -1, alpha: al, glow: 70, sc: SC * .9 });
    label('MOTIVATION', 770, h.head[1] - 60, '#ffd23d', 34, al);
    if (t > b) smoke(790, gy - 200, seg(t, b, b + .8), '#ffd23d', 11);
  });
  // pile and wall
  if (t > BR.standAt - .5) { const k = eout(seg(t, BR.standAt - .5, BR.standAt)); [[0, 0], [1, 0], [2, 0], [.5, 1], [1.5, 1], [1, 2]].forEach(([c, r]) => brickAt(BR.pile - 55 + c * BR.bw * .98 + 0, gy - (r + .5) * BR.bh, BR.bw, BR.bh, k)); }
  BR.pl.forEach((pt, k) => {
    const sl = slot(k), f = seg(t, pt - .25, pt);
    if (f <= 0) return;
    if (f < 1) { const y0 = gy - 230; brickAt(lerp(BR.drop + 40, sl.x, eout(f)), lerp(y0, sl.y, f * f) - Math.sin(f * Math.PI) * 90, BR.bw, BR.bh); }
    else { const pop = 1 + .12 * Math.max(0, 1 - (t - pt) * 6); brickAt(sl.x, sl.y, BR.bw * pop, BR.bh * pop); }
  });
  const rf = seg(t, BR.end, BR.end + 1), lit = seg(t, BR.end + 1, BR.end + 1.4);
  const wallTop = gy - BR.rows * BR.bh, wl = BR.wx0, wr = BR.wx0 + BR.cols * BR.bw;
  if (rf > 0) {
    ctx.save(); const ap = [(wl + wr) / 2, wallTop - 150];
    ctx.translate(ap[0], wallTop); ctx.scale(1, eout(rf)); ctx.translate(-ap[0], -wallTop);
    ctx.beginPath(); ctx.moveTo(wl - 30, wallTop); ctx.lineTo(ap[0], ap[1]); ctx.lineTo(wr + 30, wallTop); ctx.closePath();
    ctx.fillStyle = '#3a2433'; ctx.shadowColor = ACC; ctx.shadowBlur = 24; ctx.fill(); ctx.strokeStyle = ACC; ctx.lineWidth = 6; ctx.lineJoin = 'round'; ctx.stroke(); ctx.restore();
  }
  if (lit > 0) {
    ctx.save(); const g = ctx.createRadialGradient((wl + wr) / 2, gy - 150, 20, (wl + wr) / 2, gy - 150, 520);
    g.addColorStop(0, `rgba(255,190,90,${.5 * lit})`); g.addColorStop(1, 'rgba(255,160,60,0)'); ctx.fillStyle = g; ctx.fillRect(0, 0, W, H);
    ctx.globalAlpha = lit; glowRect(wl + BR.bw * .95, gy - 140, 70, 140, '#ffd98a', 50, 6); glowRect(wl + BR.bw * 2.05, gy - 150, 56, 56, '#ffd98a', 40, 4); ctx.restore();
  }
  // the waiting figure, then the one who builds
  const sT = BR.standAt;
  let hx = BR.sitX, hy = gy - 52, P = pose('sit', t * 2), f = 1, held = 0, lab = true;
  if (t < 2.4) P.head = .55; else if (t < 4.3) P.head = lerp(.55, -.3, seg(t, 2.4, 3)) ; else if (t < 5.2) P.head = lerp(-.3, .6, seg(t, 4.3, 4.9)); else if (t < 6.4) P.head = lerp(.6, -.3, seg(t, 5.2, 5.6)); else P.head = lerp(-.3, .7, seg(t, 6.4, 7.2));
  if (t >= sT) {
    const k = ease(seg(t, sT, sT + .7)); P = mix(P, pose('stand', t * 3), k); hy = lerp(gy - 52, gy - HIP, k); P.head = lerp(.7, 0, k);
    let tc = BR.cyc.find(c => t >= c.s && t < c.s + c.L), done = BR.cyc[BR.cyc.length - 1];
    if (!tc && t >= BR.end) { hx = BR.drop; P = mix(pose('stand', t * 3), pose('cheer', t * 4), seg(t, BR.end + 1.2, BR.end + 1.7)); f = 1; }
    else if (tc) {
      const u = (t - tc.s) / tc.L;
      if (u < .4) { hx = lerp(tc.from, BR.pile, ease(u / .4)); f = -1; P = pose('walk', hx / 38); }
      else if (u < .5) { hx = BR.pile; f = -1; P = mix(pose('walk', 0), pose('bent', 0), Math.sin(seg(u, .4, .5) * Math.PI)); }
      else if (u < .9) { hx = lerp(BR.pile, BR.drop, ease((u - .5) / .4)); P = carry(pose('walk', hx / 38)); held = tc.n; }
      else { hx = BR.drop; P = pose('lift', t * 6); }
    } else { hx = tc ? hx : (t < BR.cyc[0].s ? BR.sitX : BR.drop); P = pose('stand', t * 3); }
  }
  const hh = stick(hx, hy, P, { f, color: '#fff', fill: '#fff' });
  if (held) for (let i = 0; i < held; i++) brickAt(hh.hand[0] + 6 * f, hh.hand[1] - 20 - i * 30, BR.bw * .6, BR.bh * .6);
  if (lab) label((S.hero && S.hero.label) || 'YOU', hh.head[0], hh.head[1] - 70 - (t > BR.end + 1.2 ? 90 : 0), (S.hero && S.hero.labelColor) || ACC, 40);
  // discipline: plain, no glow, carries one small brick
  const d0 = S.discFrom || 6.2, dx = t < d0 ? -170 : t < d0 + 3.4 ? lerp(-170, BR.drop, (t - d0) / 3.4) : t < d0 + 4.1 ? BR.drop : lerp(BR.drop, 1300, (t - d0 - 4.1) / 3.0);
  if (t >= d0 - .2 && dx < 1280) {
    const place = t >= d0 + 3.4 && t < d0 + 4.1, carrying = t < d0 + 3.55;
    let dp = pose('walk', dx / 40); if (carrying && !place) dp = carry(dp); if (place) dp = pose('lift', t * 6);
    const dh = stick(dx, gy - HIP, dp, { f: 1, color: '#d9d9e0', fill: '#cfcfd6', glow: 5 });
    if (carrying) brickAt(dh.hand[0] + 6, dh.hand[1] - 20, BR.bw * .6, BR.bh * .6);
    label('DISCIPLINE', dh.head[0], dh.head[1] - 70, '#e4e4ec', 36);
  }
  // days pass
  const day = Math.max(1, Math.round(1 + 99 * clamp((t - .8) / (BR.end + 1 - .8))));
  richText('DAY ' + day, W / 2, 700, 56, { alpha: .75 * (1 - seg(t, TOTAL - 1.5, TOTAL - .8)) });
}


// ---------- pebble mode: a tiny daily pebble compounds into a mountain; the one who waits for a big break stays below ----------
const PB = { gy: 1320, cx: 690, hmax: 480, G: Math.pow(1.01, 365), hx0: 480, wx: 150 };
const pbDay = t => t < 1 ? 1 : t < 7 ? 1 + (t - 1) : t < 13 ? lerp(7, 100, ease((t - 7) / 6)) : t < 15.5 ? 100 : t < 24 ? lerp(100, 365, Math.pow(seg(t, 15.5, 24), 1.3)) : 365;
const pbH = d => { const fr = (Math.pow(1.01, d) - 1) / (PB.G - 1); return 8 + 37 * clamp((d - 1) / 6) + (PB.hmax - 45) * Math.pow(fr, .75); };
const pbW = h => 120 + h * .62;
const pbSurf = (x, h) => { const w = pbW(h), u = Math.abs(x - PB.cx) / w; return PB.gy - (u >= 1 ? 0 : h * (1 - Math.pow(u, 1.6))); };
const PB_DROPS = (() => { const a = []; for (let i = 0; i < 6; i++) a.push(1.75 + i); for (let t = 7.2; t < 11.4; t += .5) a.push(t); for (let t = 14.6; t < 23.8; t += .45) a.push(t); return a; })();
const pbHeroX = t => t < 11.5 ? PB.hx0 : lerp(PB.hx0, PB.cx - 25, ease((t - 11.5) / 3));
function framePebble(t) {
  const g = ctx.createLinearGradient(0, 0, 0, H); g.addColorStop(0, '#0a0a14'); g.addColorStop(1, '#1b1a2c'); ctx.fillStyle = g; ctx.fillRect(0, 0, W, H);
  for (let i = 0; i < 40; i++) { ctx.fillStyle = `rgba(255,255,255,${.25 + .3 * Math.sin(t * 2 + i)})`; ctx.fillRect(rnd(i) * W, rnd(i + 9) * H * .5, 3, 3); }
  const d = pbDay(t), h = pbH(d), gy = PB.gy, win = seg(t, 23.5, 25.5);
  if (win > 0) { const gg = ctx.createRadialGradient(PB.cx, gy - h, 20, PB.cx, gy - h, 700); gg.addColorStop(0, `rgba(255,176,46,${.38 * win})`); gg.addColorStop(1, 'rgba(255,176,46,0)'); ctx.fillStyle = gg; ctx.fillRect(0, 0, W, H); }
  ctx.fillStyle = '#20202e'; ctx.fillRect(0, gy, W, H - gy);
  ctx.strokeStyle = 'rgba(255,255,255,.25)'; ctx.lineWidth = 2; ctx.beginPath(); ctx.moveTo(0, gy); ctx.lineTo(W, gy); ctx.stroke();
  // the mound
  const w = pbW(h);
  ctx.save(); ctx.beginPath(); ctx.moveTo(PB.cx - w, gy);
  for (let x = PB.cx - w; x <= PB.cx + w; x += 6) ctx.lineTo(x, pbSurf(x, h)); ctx.lineTo(PB.cx + w, gy); ctx.closePath();
  ctx.fillStyle = '#3b3652'; ctx.shadowColor = ACC; ctx.shadowBlur = 22; ctx.fill(); ctx.strokeStyle = ACC; ctx.lineWidth = 5; ctx.lineJoin = 'round'; ctx.stroke(); ctx.shadowBlur = 0; ctx.clip();
  const nP = Math.round(18 + w * .5);
  for (let i = 0; i < nP; i++) { const x = PB.cx - w + rnd(i * 3) * 2 * w, top = pbSurf(x, h), y = top + 10 + rnd(i * 5 + 1) * (gy - top - 12), r = 5 + rnd(i * 7) * (7 + h * .02); ctx.fillStyle = `rgba(${150 + rnd(i) * 70 | 0},${140 + rnd(i * 2) * 50 | 0},${170 + rnd(i * 4) * 60 | 0},.55)`; ctx.beginPath(); ctx.ellipse(x, y, r * 1.2, r, 0, 0, 7); ctx.fill(); }
  ctx.restore();
  // the one who waits
  const wy = gy - 52, wp = pose('sit', t * 2); wp.head = lerp(.55, -.5, seg(t, 21, 23));
  const wh = stick(PB.wx, wy, wp, { f: 1, color: '#9aa4c8', fill: '#9aa4c8', glow: 8 });
  const phoneA = 1 - seg(t, 22, 23); if (phoneA > 0) { ctx.save(); ctx.globalAlpha = phoneA; ctx.translate(wh.hand[0] + 10, wh.hand[1] - 8); ctx.scale(.7, .7); item('phone', 0, 0); ctx.restore(); ctx.save(); ctx.globalAlpha = phoneA * .5; ctx.fillStyle = '#9ecbff'; for (let i = 0; i < 3; i++) ctx.fillRect(wh.hand[0] + 4, wh.hand[1] - 70 - ((t * 120 + i * 40) % 120), 18, 4); ctx.restore(); }
  label((S.rival && S.rival.label) || 'BIG BREAK', wh.head[0] + 20, wh.head[1] - 60, '#aab4d8', 34);
  [[1.4, 4.4, "I'm waiting | for my big break"], [8, 11, 'Any day | now...'], [17, 21, 'Still | waiting...']].forEach(([a, b, txt]) => { const k = seg(t, a, a + .3) * (1 - seg(t, b - .3, b)); if (k > 0) bubble(250, gy - 450, txt, k); });
  // the one who adds a pebble a day
  const hx = pbHeroX(t), f = 1, climbing = t > 11.5 && t < 14.5, sy = pbSurf(hx, h);
  let P, hy = sy - HIP;
  if (t >= 24.5) P = pose('cheer', t * 4);
  else if (climbing) P = pose('climb', t * 7);
  else if (t < 7) { const u = (t - 1) % 1; P = u < .4 ? mix(pose('stand', 0), pose('bent', 0), Math.sin(seg(u, 0, .4) * Math.PI / 2) ) : pose('lift', t * 6); }
  else { const q = .5 + .5 * Math.sin(t * 14); P = mix(pose('bent', 0), pose('lift', t * 6), q); }
  if (t < 1) P = pose('stand', t * 3);
  const hh = stick(hx, hy, P, { f, color: '#fff', fill: '#fff', glow: 34 });
  PB_DROPS.forEach(pt => {
    const q = seg(t, pt - .32, pt); if (q <= 0 || q >= 1) return;
    const x0 = hx + 18, y0 = hy - 175, x1 = PB.cx + (rnd(pt * 9) - .5) * 40, y1 = pbSurf(x1, h) - 6;
    const x = lerp(x0, x1, q), y = lerp(y0, y1, q * q) - Math.sin(q * Math.PI) * 70;
    ctx.save(); ctx.fillStyle = '#e8e2ff'; ctx.shadowColor = '#fff'; ctx.shadowBlur = 16; ctx.beginPath(); ctx.ellipse(x, y, 12, 9, 0, 0, 7); ctx.fill(); ctx.restore();
  });
  if (t < 1.7 + .01 && t > 1) { /* first pebble in his hand is drawn by the toss above */ }
  label((S.hero && S.hero.label) || '1% A DAY', hh.head[0], hh.head[1] - 100, ACC, 40);
  richText('DAY ' + Math.round(d), 300, 480, 72, {});
  richText('×' + Math.pow(1.01, Math.round(d)).toFixed(1), 300, 575, 60, { color: ACC });
}
function pebbleEvents(add) {
  for (let i = 0; i < 6; i++) add(PB_DROPS[i], 'pop', .3);
  add(1.4, 'swoosh', .25); add(8, 'swoosh', .25); add(17, 'swoosh', .25);
  add(13, 'magic-chime', .4); add(14.8, 'riser', .5); add(24, 'cinematic-boom', .8);
  add(TOTAL - (S.endLen || 1.3), 'whoosh', .45);
  return [];
}

// ---------- text layer, finishing look ----------
function frameText(t) {
  if (S.hook) richText(S.hook, W / 2, S.mode === 'compare' ? 290 : 330, S.mode === 'compare' ? 50 : (S.hookSize || 66), { alpha: S.mode === 'compare' ? 1 : 1 - seg(t, TOTAL - (S.endLen || 1.3) - .2, TOTAL - (S.endLen || 1.3) + .5) * (S.endLine ? 1 : 0) });
  for (const m of (S.says || [])) if (t >= m.at && t < m.at + m.dur) richText(m.text, W / 2, 520, 62, { pop: seg(t, m.at, m.at + .8), alpha: 1 - seg(t, m.at + m.dur - .25, m.at + m.dur) });
  for (const b of beats) if (b.say && t >= b.t0 && t < b.t1 + .2) {
    const k = seg(t, b.t0 + .15, b.t0 + .15 + Math.min(1.2, b.dur * .35)), a = 1 - seg(t, b.t1 - .25, b.t1 + .1);
    richText(b.say, W / 2, 520, 62, { pop: k, alpha: a });
  }
  if (S.mode === 'compare' && S.lines) for (const l of S.lines) if (t >= l.at && t < l.at + (l.dur || 2.5)) richText(l.text, W / 2, 680, 54, { pop: seg(t, l.at, l.at + .6), alpha: 1 - seg(t, l.at + (l.dur || 2.5) - .2, l.at + (l.dur || 2.5)) });
  if (S.endLine) { const k = seg(t, TOTAL - (S.endLen || 1.3), TOTAL - (S.endLen || 1.3) + .7); if (k > 0) { ctx.save(); ctx.globalAlpha = k * .6; ctx.fillStyle = '#000'; ctx.fillRect(0, 0, W, H); ctx.restore(); richText(S.endLine, W / 2, H * .42, 80, { pop: k }); } }
}
function finishLook(t) {
  const v = ctx.createRadialGradient(W / 2, H * .5, H * .25, W / 2, H * .5, H * .75); v.addColorStop(0, 'rgba(0,0,0,0)'); v.addColorStop(1, 'rgba(0,0,0,.6)');
  ctx.fillStyle = v; ctx.fillRect(0, 0, W, H);
  const fi = 1 - seg(t, 0, .15); if (fi > 0) { ctx.fillStyle = `rgba(0,0,0,${fi * .6})`; ctx.fillRect(0, 0, W, H); }
}

function renderAt(t) {
  ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.clearRect(0, 0, W, H);
  if (S.mode === 'compare') frameCompare(t); else if (S.mode === 'brick') frameBrick(t); else if (S.mode === 'pebble') framePebble(t); else frameJourney(t);
  if (!window.NO_TEXT) frameText(t); finishLook(t);
}

// ---------- sound cues (seconds) for build.py ----------
function events() {
  const ev = [], add = (at, sfx, gain = .6) => ev.push({ at: +at.toFixed(3), sfx, gain });
  if (S.mode === 'compare') {
    for (const l of S.lanes) if (l.quit) add(.6 + (TOTAL - 2.2) * Math.pow((l.quit.day - 1) / ((S.days || 100) - 1), 1 / 1.6), 'pop', .5);
    add(TOTAL - 2.3, 'riser', .45); add(TOTAL - 1.6, 'cinematic-boom', .7);
    for (let i = 0; i < (S.lines || []).length; i++) add(S.lines[i].at, 'whoosh', .35);
    return ev;
  }
  if (S.mode === 'pebble') { pebbleEvents(add); return ev; }
  if (S.mode === 'brick') {
    for (const m of S.says || []) add(m.at + .05, 'swoosh', .25);
    for (const a of [2.4, 5.2]) add(a, 'magic-chime', .3);
    add((S.discFrom || 6.2) + 1.2, 'whoosh', .4); add(BR.standAt, 'impact-hit', .5);
    BR.pl.forEach((p, i) => add(p, i < 7 ? 'impact-hit' : 'pop', i < 7 ? .35 : .3));
    add(BR.end - .6, 'riser', .5); add(BR.end + 1, 'cinematic-boom', .8);
    return ev;
  }
  for (const b of beats) {
    const at = u => b.t0 + b.dur * u;
    if (b.say) add(at(0) + .1, 'swoosh', .3);
    if (b.do === 'tempt') { add(at(.05), 'magic-chime', .35); add(at(.85), 'whoosh', .45); }
    if (b.do === 'grab') { add(at(.1), 'punch', .5); add(at(.72), 'whoosh', .5); }
    if (b.do === 'throw') throwHits(b).forEach(h => { add(h - .55, 'swish-sword', .4); add(h, 'impact-hit', .5); });
    if (b.do === 'words') (b.words || []).forEach((_, i) => add(at(.08 + .12 * i), 'pop', .3));
    if (b.do === 'weight') { add(at(.17), 'impact-hit', .7); add(at(.82), 'whoosh', .5); }
    if (b.do === 'block') { add(at(.2), 'punch', .5); add(at(.7), 'glass-break', .35); add(at(.7), 'cinematic-boom', .4); }
    if (b.do === 'fall') { add(at(.28), 'impact-hit', .8); add(at(.3), 'cinematic-boom', .6); add(at(.55), 'heartbeat', .5); }
    if (b.do === 'rise') add(at(.4), 'riser', .4);
    if (b.do === 'goal') { add(at(.35), 'riser', .5); add(at(.62), 'cinematic-boom', .8); }
  }
  return ev;
}

window.TOTAL = TOTAL; window.TOTAL_FRAMES = Math.round(TOTAL * FPS);
window.renderFrame = f => renderAt(f / FPS);
window.grab = q => cv.toDataURL('image/jpeg', q);
window.EVENTS = events();
// the best picture for a thumbnail: the goal lighting up, or the end of the comparison
window.THUMB_T = S.thumbAt ?? (S.mode === 'compare' ? TOTAL - 1.8 : S.mode === 'brick' ? 3.4 : S.mode === 'pebble' ? 26 : (beats.length ? beats[beats.length - 1].t0 + beats[beats.length - 1].dur * .66 : 1));
renderAt(1.2);
