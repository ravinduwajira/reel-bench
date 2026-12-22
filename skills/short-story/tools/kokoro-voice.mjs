#!/usr/bin/env node
// Free, local voices for a cinecode film: fills films/<slug>/voices/ with Kokoro takes in cinecode's own cache format,
// so `cinecode render` finds every line cached and never needs GEMINI_API_KEY.
//
//   node kokoro-voice.mjs <film dir> [--force] [--list]
//   node kokoro-voice.mjs <film dir> --from-recording <voiceover file | folder>   (the user's own voice, any language)
//     One file: every line read in film order, with a short pause between lines; sync.py cuts it.
//     A folder: one file per line, named so they sort in film order (01.m4a, 02.m4a, ...).
//
// Each line's Gemini voice name (film.json voices) is mapped to a Kokoro voice of the same character. Override per
// speaker in <film>/kokoro.json: { "voices": { "<who>": "bm_george" }, "speed": 1.0, "speeds": { "<who>": 0.9 } }.
import { existsSync, readFileSync, writeFileSync, mkdirSync, rmSync, statSync, readdirSync } from 'node:fs';
import { join } from 'node:path';
import { homedir, tmpdir } from 'node:os';
import { pathToFileURL, fileURLToPath } from 'node:url';
import { spawnSync } from 'node:child_process';

const CC = process.env.CINECODE_DIR || join(homedir(), 'claude-video-skills', 'stories', 'cinecode');
const PY = process.env.KOKORO_PY || join(homedir(), '.claude', 'kit', '.venv', process.platform === 'win32' ? 'Scripts/python.exe' : 'bin/python');
const HERE = fileURLToPath(new URL('.', import.meta.url));
const imp = rel => import(pathToFileURL(join(CC, rel)).href);

// Gemini prebuilt voice → the closest Kokoro voice (gender and character).
const MAP = {
  Zephyr: 'af_sky', Puck: 'am_puck', Charon: 'am_onyx', Kore: 'af_kore', Fenrir: 'am_fenrir', Leda: 'af_bella',
  Orus: 'am_eric', Aoede: 'af_aoede', Callirrhoe: 'af_sarah', Autonoe: 'af_nova', Enceladus: 'am_echo',
  Iapetus: 'am_adam', Umbriel: 'am_liam', Algieba: 'bm_lewis', Despina: 'bf_isabella', Erinome: 'bf_alice',
  Algenib: 'bm_daniel', Rasalgethi: 'bm_fable', Laomedeia: 'af_jessica', Achernar: 'af_river', Alnilam: 'am_michael',
  Schedar: 'am_eric', Gacrux: 'bf_emma', Pulcherrima: 'af_alloy', Achird: 'am_liam', Zubenelgenubi: 'am_puck',
  Vindemiatrix: 'bf_lily', Sadachbia: 'am_fenrir', Sadaltager: 'bm_george', Sulafat: 'af_heart',
};

const args = process.argv.slice(2), force = args.includes('--force'), listOnly = args.includes('--list');
const recIdx = args.indexOf('--from-recording'), rec = recIdx >= 0 ? args[recIdx + 1] : null;
const target = args.find((a, i) => !a.startsWith('--') && i !== recIdx + 1);
if (!target) { console.error('usage: node kokoro-voice.mjs <film dir> [--force] [--list]'); process.exit(2); }

const { resolveFilmDir, filmPaths } = await imp('engine/render/film-source.mjs');
const { loadFilm } = await imp('engine/film/load.mjs');
const { compile } = await imp('engine/film/compile.mjs');
const V = await imp('engine/audio/voice.mjs');

const dir = resolveFilmDir(target), paths = filmPaths(dir), film = await loadFilm(dir), plan = await compile(film, {});
const cfgPath = join(dir, 'kokoro.json'), cfg = existsSync(cfgPath) ? JSON.parse(readFileSync(cfgPath, 'utf8')) : {};
const canon = n => V.VOICES.find(v => v.name.toLowerCase() === String(n).toLowerCase())?.name;

const seen = new Set(), todo = [], metas = [];
for (const line of plan.lines ?? []) {
  const r = V.resolveLine(film, line);
  const who = r.who ?? 'narrator', voice = canon(r.voice), text = String(V.spokenText(r) ?? '').replace(/\s+/g, ' ').trim();
  const tone = V.joinTones(r.tone), id = r.id ?? V.lineId(who, voice, text, tone);
  if (seen.has(id)) continue; seen.add(id);
  const kv = rec ? 'recording' : cfg.voices?.[who] ?? MAP[voice] ?? 'am_michael', speed = cfg.speeds?.[who] ?? cfg.speed ?? 1.0;
  const safe = String(id).replace(/[^\w.-]/g, '_'), wav = join(paths.voices, `${safe}.wav`), json = join(paths.voices, `${safe}.json`);
  let ok = false;
  if (!force && existsSync(wav) && existsSync(json)) {
    try { const m = JSON.parse(readFileSync(json, 'utf8')); ok = m.text === text && m.voice === voice && (m.tone ?? '') === (tone ?? '') && m.kokoro === kv; } catch {}
  }
  if (listOnly) { console.log(`${ok ? 'cached' : 'todo  '} ${who.padEnd(12)} ${kv.padEnd(12)} ${text.slice(0, 70)}`); continue; }
  if (ok) continue;
  const nonverbal = !!r.nonverbal;
  todo.push({ text: nonverbal ? '' : text, voice: kv, speed, out: wav, silence: nonverbal, who });
  metas.push({ json, meta: { id, who, text, voice, tone, kokoro: kv, speed, prompt: null, model: rec ? 'own-recording' : `kokoro-v1.0:${kv}`, qaModel: null,
    sampleRate: 24000, fps: plan.fps, envVersion: 0, env: null, qa: { wer: 0, transcript: text, local: true, pass: true, take: 1, takes: [] } } });
}
if (listOnly) process.exit(0);
if (!todo.length) { console.log(`all ${seen.size} lines already voiced in ${paths.voices}`); process.exit(0); }

mkdirSync(paths.voices, { recursive: true });
const voiced = todo.filter(j => !j.silence);
for (const j of todo.filter(j => j.silence)) writeSilence(j.out, 0.45);
if (rec && voiced.length) fromRecording(rec, voiced);
else if (voiced.length) {
  const jobs = join(tmpdir(), `kokoro-jobs-${process.pid}.json`);
  writeFileSync(jobs, JSON.stringify(voiced));
  const r = spawnSync(PY, [join(HERE, 'kokoro_lines.py'), jobs], { stdio: 'inherit' });
  rmSync(jobs, { force: true });
  if (r.status !== 0) { console.error('kokoro failed'); process.exit(1); }
}
for (const { json, meta } of metas) {
  const dur = wavDur(meta.json ?? json.replace(/\.json$/, '.wav'));
  writeFileSync(json, JSON.stringify({ ...meta, dur }, null, 1) + '\n');
}
console.log(`voiced ${todo.length} of ${seen.size} lines ${rec ? 'from your recording' : 'with Kokoro'} → ${paths.voices}`);

// The user's own voiceover: cut it into the film's lines (sync.py finds the pauses), 24 kHz mono for cinecode.
function fromRecording(src, lines) {
  const SY = join(homedir(), 'claude-video-skills', 'sinhala', 'tools', 'sync.py');
  const work = join(tmpdir(), `rec-${process.pid}`); mkdirSync(join(work, 'assets', 'narration'), { recursive: true });
  const ids = lines.map((_, i) => `L${String(i + 1).padStart(3, '0')}`);
  let cuts;
  if (statSync(src).isDirectory()) {
    const files = readdirSync(src).filter(f => /\.(wav|mp3|m4a|aac|ogg|opus|flac|webm|mp4)$/i.test(f)).sort((a, b) => a.localeCompare(b, undefined, { numeric: true }));
    if (files.length !== lines.length) { console.error(`${files.length} files in ${src}, but the film has ${lines.length} spoken lines (in order):`); lines.forEach((l, i) => console.error(`  ${i + 1}. ${l.who}: ${l.text}`)); process.exit(1); }
    cuts = files.map(f => join(src, f));
  } else {
    writeFileSync(join(work, 'script.md'), lines.map((l, i) => `## ${ids[i]}\n${l.text}\n`).join('\n'));
    const r = spawnSync(process.env.PYTHON || 'C:/Python313/python.exe', [SY, src, join(work, 'script.md'), '--out', work], { stdio: 'inherit' });
    if (r.status !== 0) { console.error('sync.py failed'); process.exit(1); }
    cuts = ids.map(id => join(work, 'assets', 'narration', `${id}.wav`));
  }
  lines.forEach((l, i) => {
    const r = spawnSync('ffmpeg', ['-y', '-v', 'error', '-i', cuts[i], '-af', 'silenceremove=start_periods=1:start_threshold=-45dB,areverse,silenceremove=start_periods=1:start_threshold=-45dB,areverse,apad=pad_dur=0.08',
      '-ac', '1', '-ar', '24000', '-c:a', 'pcm_s16le', l.out], { stdio: 'inherit' });
    if (r.status !== 0) { console.error('ffmpeg failed on line', i + 1); process.exit(1); }
  });
  rmSync(work, { recursive: true, force: true });
}

function writeSilence(path, sec, sr = 24000) {
  const n = Math.round(sec * sr), b = Buffer.alloc(44 + n * 2);
  b.write('RIFF', 0); b.writeUInt32LE(36 + n * 2, 4); b.write('WAVEfmt ', 8); b.writeUInt32LE(16, 16); b.writeUInt16LE(1, 20);
  b.writeUInt16LE(1, 22); b.writeUInt32LE(sr, 24); b.writeUInt32LE(sr * 2, 28); b.writeUInt16LE(2, 32); b.writeUInt16LE(16, 34);
  b.write('data', 36); b.writeUInt32LE(n * 2, 40); writeFileSync(path, b);
}
function wavDur(path) {
  const b = readFileSync(path); let o = 12, sr = 24000, bytes = 0, ba = 2;
  while (o + 8 <= b.length) { const id = b.toString('ascii', o, o + 4), sz = b.readUInt32LE(o + 4);
    if (id === 'fmt ') { sr = b.readUInt32LE(o + 12); ba = b.readUInt16LE(o + 20); } if (id === 'data') { bytes = sz; break; } o += 8 + sz + (sz & 1); }
  return Math.round(bytes / ba / sr * 10000) / 10000;
}
