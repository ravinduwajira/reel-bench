// Draws the YouTube thumbnail natively at 1920x1080 from web/thumb.html (never a crop or blur of a video frame).
// Run from a reel folder:  node <engine>/tools/thumb.js [out.jpg]
// Writes <folder name>.thumb.jpg (or out.jpg) and thumb_phone.png, the same picture at 320x180 to check at phone size.
const { chromium } = require('playwright');
const { execFileSync } = require('child_process');
const path = require('path');
(async () => {
  const out = process.argv[2] || `${path.basename(process.cwd())}.thumb.jpg`;
  const b = await chromium.launch({ ...(process.env.CHROME ? { executablePath: process.env.CHROME } : {}), args: ['--allow-file-access-from-files'] });
  const p = await b.newPage({ viewport: { width: 1920, height: 1080 } });
  let failed = false;
  p.on('pageerror', e => { failed = true; console.log('[err]', e.message); });
  await p.goto('file://' + process.cwd() + '/web/thumb.html');
  await p.evaluate(() => window.THUMB_READY);
  await p.screenshot({ path: out, type: 'jpeg', quality: 93 });
  await b.close();
  execFileSync('ffmpeg', ['-v', 'error', '-y', '-i', out, '-vf', 'scale=320:180', 'thumb_phone.png']);
  console.log(failed ? 'thumbnail drawn WITH PAGE ERRORS:' : 'thumbnail:', out, '+ thumb_phone.png');
})();
