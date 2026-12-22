// YouTube thumbnail, drawn at 1920x1080 whatever the video's format. Rendered by tools/thumb.js.
// Recipe (see SKILL.md, "Thumbnail"): full-bleed bright background, the host BIG on one third with ONE strong
// emotion, ONE hero prop showing the before/after or the problem, 2 to 4 words on the other third
// (one white line + one red tag), one arrow at most. Keep the bottom-right 300x120 empty (duration stamp).
const TW = 1920, TH = 1080;
const cv = document.getElementById('c'); cv.width = TW; cv.height = TH;
const ctx = cv.getContext('2d');
function sunburst(cx, cy, c0, c1, c2) {
  const g = ctx.createRadialGradient(cx, cy, 60, cx, cy, 1300);
  g.addColorStop(0, c0); g.addColorStop(.45, c1); g.addColorStop(1, c2); ctx.fillStyle = g; ctx.fillRect(0, 0, TW, TH);
  ctx.save(); ctx.translate(cx, cy);
  for (let i = 0; i < 24; i++) { ctx.rotate(TAU / 24); if (i % 2) continue; ctx.beginPath(); ctx.moveTo(0, 0); ctx.lineTo(1700, -230); ctx.lineTo(1700, 230); ctx.closePath(); ctx.fillStyle = 'rgba(255,255,255,.13)'; ctx.fill(); }
  ctx.restore();
}
function tag(str, x, y, w, size, col = '#e33a2f', rot = .03) {   // white words on a red box
  ctx.save(); ctx.translate(x, y); ctx.rotate(rot); rrect(ctx, -w / 2, -size * .72, w, size * 1.45, 28); fillStroke(ctx, col, 14);
  text(ctx, str, 0, size * .05, size, '#ffffff', INK, size * .16); ctx.restore();
}
function arrow(x0, y0, cx, cy, x1, y1) {   // curved red arrow with an ink outline, head at (x1,y1)
  const a = Math.atan2(y1 - cy, x1 - cx), hl = 70;
  const draw = (lw, col) => { ctx.beginPath(); ctx.moveTo(x0, y0); ctx.quadraticCurveTo(cx, cy, x1, y1); ctx.lineWidth = lw; ctx.strokeStyle = col; ctx.stroke();
    ctx.beginPath(); ctx.moveTo(x1 - hl * Math.cos(a - .55), y1 - hl * Math.sin(a - .55)); ctx.lineTo(x1, y1); ctx.lineTo(x1 - hl * Math.cos(a + .55), y1 - hl * Math.sin(a + .55)); ctx.stroke(); };
  ctx.save(); ctx.lineCap = 'round'; ctx.lineJoin = 'round'; draw(34, INK); draw(18, '#e33a2f'); ctx.restore();
}
function drawThumb() {
  // example for the pirate template: "eye patches were not for missing eyes"
  sunburst(860, 470, '#e8fbff', '#7fd3ff', '#2f8fd6');
  drawLantern(ctx, 880, 540, 2.8, 1, .5);                       // hero prop: the dark below deck
  drawStick(ctx, C(PATCH, { x: 330, y: 1500, s: 1360, shadow: false, arms: POSE.handsUp ? POSE.handsUp.arms : undefined,
    face: { eyes: 'wide', mouth: 'o', browUp: 1 }, patch: { pos: 1, lift: .8 } }));
  ctx.save(); ctx.translate(1490, 345); ctx.rotate(-.04); text(ctx, 'NOT BLIND?', 0, 0, 124, '#ffffff', INK, 30); ctx.restore();
  tag('NIGHT EYE', 1490, 600, 640, 112);
  arrow(1300, 720, 1200, 830, 1050, 700);
}
window.THUMB_READY = (async () => { await document.fonts.load('700 40px Poppins'); drawThumb(); return true; })();
