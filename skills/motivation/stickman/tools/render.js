// Run from a video folder holding story.js:
//   node render.js stills 1.5,6,12     -> stills/s_<t>.jpg
//   node render.js events              -> build/events.json (sound cues + length)
//   node render.js video build/silent.mp4
const { chromium } = require('playwright');
const { spawn } = require('child_process');
const fs = require('fs'), path = require('path');
const WEB = path.resolve(__dirname, '..', 'web').split(path.sep).join('/');
const url = p => 'file:///' + p.split('\\').join('/').replace(/^\/+/, '');
(async () => {
  const mode = process.argv[2];
  fs.mkdirSync('build', { recursive: true });
  const story = path.resolve('story.js');
  let html = fs.readFileSync(path.join(WEB, 'index.html'), 'utf8')
    .replace('../story.js', url(story) + '?' + Date.now()).replace('engine.js', url(WEB + '/engine.js'))
    .replace(/url\(fonts\//g, 'url(' + url(WEB + '/fonts/'));
  fs.writeFileSync('build/page.html', html);
  // the installed Chrome or Edge is used, so no browser download is needed
  const exe = [process.env.CHROME, 'C:/Program Files/Google/Chrome/Application/chrome.exe', 'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe']
    .find(p => p && fs.existsSync(p));
  const browser = await chromium.launch({ ...(exe ? { executablePath: exe } : {}), args: ['--allow-file-access-from-files'] });
  const page = await browser.newPage({ viewport: { width: 1080, height: 1920 } });
  let failed = false;
  page.on('console', m => console.log('[page]', m.text()));
  page.on('pageerror', e => { console.log('[error]', e.message); failed = true; });
  await page.goto(url(path.resolve('build/page.html')));
  await page.evaluate(async () => { await document.fonts.load('800 40px "Inter Tight"'); await document.fonts.load('800 40px "Noto Sans Sinhala"', 'සිං'); });
  if (failed) { await browser.close(); process.exit(1); }
  const total = await page.evaluate(() => window.TOTAL_FRAMES);
  if (mode === 'events') {
    const ev = await page.evaluate(() => ({ duration: window.TOTAL, events: window.EVENTS, music: (window.STORY.music || {}), voice: window.STORY.voice || null }));
    fs.writeFileSync('build/events.json', JSON.stringify(ev, null, 1)); console.log('length', ev.duration.toFixed(1), 's,', ev.events.length, 'sound cues');
  } else if (mode === 'thumb') {
    const d = await page.evaluate(() => { window.NO_TEXT = true; renderFrame(Math.round(window.THUMB_T * 30)); return grab(.95); });
    fs.writeFileSync('build/thumb.jpg', Buffer.from(d.split(',')[1], 'base64')); console.log('thumbnail picture: build/thumb.jpg');
  } else if (mode === 'stills') {
    fs.mkdirSync('stills', { recursive: true });
    for (const t of process.argv[3].split(',').map(Number)) {
      const d = await page.evaluate(f => { renderFrame(f); return grab(.9); }, Math.round(t * 30));
      fs.writeFileSync(`stills/s_${t.toFixed(2)}.jpg`, Buffer.from(d.split(',')[1], 'base64'));
    }
    console.log('stills written');
  } else {
    const out = process.argv[3] || 'build/silent.mp4';
    const ff = spawn('ffmpeg', ['-y', '-v', 'error', '-f', 'image2pipe', '-framerate', '30', '-c:v', 'mjpeg', '-i', '-', '-c:v', 'libx264', '-preset', 'medium', '-crf', '17', '-pix_fmt', 'yuv420p', out], { stdio: ['pipe', 'inherit', 'inherit'] });
    const t0 = Date.now();
    for (let f = 0; f < total; f++) {
      const d = await page.evaluate(f => { renderFrame(f); return grab(.93); }, f);
      if (!ff.stdin.write(Buffer.from(d.split(',')[1], 'base64'))) await new Promise(r => ff.stdin.once('drain', r));
      if (f % 150 === 0) console.log(`frame ${f}/${total}  ${((Date.now() - t0) / 1000).toFixed(0)} s`);
    }
    ff.stdin.end(); const code = await new Promise(r => ff.on('close', r));
    if (code !== 0) process.exit(1);
  }
  await browser.close();
})();
