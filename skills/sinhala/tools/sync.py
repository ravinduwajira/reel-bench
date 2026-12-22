#!/usr/bin/env python3
"""Time a video to the user's own voiceover (any language, made for Sinhala).

  python sync.py <voiceover file | folder of <scene>.wav/.mp3/.m4a> <script.md> [--out DIR] [--report]

script.md is the explainroo script: "## <scene-id>" blocks with the narration as it was read. The tool finds the
pauses in the recording and matches them to the sentences of the script (longer sentences take longer; readers
pause between sentences), then spreads the words of each sentence over its speech.

Writes into DIR (default: the folder of script.md):
  assets/narration/<scene>.wav   one cut per scene, for "voice": {"provider": "recording", "src": "assets/narration/"}
  timing.js                      export default {scenes: {<id>: {dur, sentences: [{text, start, end, words: [...]}]}}}
                                 times in seconds from the start of that scene's cut (s.voice.start in explainroo)
  timing.json                    the same, plus absolute times in the original recording
  captions.srt                   Sinhala subtitles for YouTube (2 to 5 words at a time)
  sync-report.txt                every sentence with its time, to listen and check

No speech recognition, so it never needs a model and works for every language. It assumes the script is what was
read, in order. If a sentence was skipped or changed, fix script.md and run it again.
"""
import json, os, re, subprocess, sys, wave
from pathlib import Path
import numpy as np

FF = Path(os.environ.get('LOCALAPPDATA', '')) / 'Microsoft/WinGet/Packages/Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe/ffmpeg-9.1-full_build/bin'
if FF.exists(): os.environ['PATH'] = str(FF) + os.pathsep + os.environ.get('PATH', '')
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
SR = 16000
HOP = 0.01
AUDIO = ('.wav', '.mp3', '.m4a', '.aac', '.ogg', '.opus', '.flac', '.webm', '.mp4', '.mov')


# ------------------------------------------------------------------------------------------------ text

def clean(t):
    t = re.sub(r'\{([^|{}]*)\|[^{}]*\}', r'\1', t)          # {shown|spoken} -> shown
    t = re.sub(r'\[(#[^\]]*|pause[^\]]*)\]', ' ', t)          # [#marker] [pause 0.5]
    return re.sub(r'\s+', ' ', t).strip()


def parse_script(p):
    txt = Path(p).read_text(encoding='utf-8')
    scenes = []
    for m in re.finditer(r'^##\s+([\w-]+)[^\n]*\n(.*?)(?=^##\s|\Z)', txt, re.S | re.M):
        body = '\n'.join(l for l in m.group(2).splitlines() if not l.lstrip().startswith('>'))
        body = clean(body)
        if body: scenes.append((m.group(1), body))
    return scenes


def sentences(text):
    parts = re.split(r'(?<=[.?!।॥:;])\s+', text)
    out = []
    for s in parts:
        s = s.strip()
        if not s: continue
        # very long sentences split at commas, so a pause after a comma can be used
        if weight(s) > 60 and ',' in s:
            bits = [b.strip() for b in re.split(r'(?<=,)\s+', s) if b.strip()]
            out += bits
        else:
            out.append(s)
    return out


def weight(s):
    """Rough spoken length in syllables: Sinhala consonants and vowels, Latin vowels, digits."""
    w = 0.0
    for ch in s:
        o = ord(ch)
        if 0x0D9A <= o <= 0x0DC6 or 0x0D85 <= o <= 0x0D96: w += 1           # consonant or independent vowel
        elif ch in 'aeiouyAEIOUY': w += 1
        elif ch.isdigit(): w += 1.6
        elif ch in ',;:': w += 1.2                                           # short breath
    return max(w, 1.0)


# ------------------------------------------------------------------------------------------------ audio

def load(path):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', str(path), '-ac', '1', '-ar', str(SR), '-f', 's16le', '-'],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.int16).astype(np.float32) / 32768


def speech_mask(x):
    n = int(SR * HOP)
    frames = len(x) // n
    e = np.sqrt(np.mean(x[:frames * n].reshape(frames, n) ** 2, axis=1) + 1e-12)
    db = 20 * np.log10(e)
    floor, loud = np.percentile(db, 10), np.percentile(db, 95)
    thr = floor + max(6, (loud - floor) * 0.28)
    m = db > thr
    # fill tiny gaps (stops inside words) and drop clicks
    m = close(m, 6); m = open_(m, 4)
    return m, db


def close(m, k):
    m = m.copy(); i = 0
    while i < len(m):
        if not m[i]:
            j = i
            while j < len(m) and not m[j]: j += 1
            if 0 < i and j < len(m) and j - i <= k: m[i:j] = True
            i = j
        else: i += 1
    return m


def open_(m, k):
    m = m.copy(); i = 0
    while i < len(m):
        if m[i]:
            j = i
            while j < len(m) and m[j]: j += 1
            if j - i < k: m[i:j] = False
            i = j
        else: i += 1
    return m


def pauses(m, min_len=0.12):
    """List of (start, end) silent gaps between speech, in seconds."""
    out, i, first = [], 0, None
    idx = np.flatnonzero(m)
    if not len(idx): return [], 0, 0
    s0, s1 = idx[0], idx[-1] + 1
    i = s0
    while i < s1:
        if not m[i]:
            j = i
            while j < s1 and not m[j]: j += 1
            if (j - i) * HOP >= min_len: out.append((i * HOP, j * HOP))
            i = j
        else: i += 1
    return out, s0 * HOP, s1 * HOP


# ------------------------------------------------------------------------------------------------ alignment

def align(units, gaps, t0, t1):
    """Pick len(units)-1 of the pauses as boundaries so each unit's share of time matches its share of syllables.
    Longer pauses are preferred. Returns [(start, end)] per unit (speech only, pauses trimmed)."""
    n = len(units)
    if n == 1: return [(t0, t1)]
    W = np.array([weight(u) for u in units]); cw = np.concatenate([[0], np.cumsum(W)]) / W.sum()
    if len(gaps) < n - 1:
        # not enough pauses: spread by weight
        T = t1 - t0
        return [(t0 + cw[i] * T, t0 + cw[i + 1] * T) for i in range(n)]
    mids = np.array([(a + b) / 2 for a, b in gaps]); lens = np.array([b - a for a, b in gaps])
    frac = (mids - t0) / (t1 - t0)
    K = len(gaps); INF = 1e18
    # cost[i][k]: best cost with boundary i (after unit i) at gap k
    cost = np.full((n - 1, K), INF); back = np.zeros((n - 1, K), int)
    lbonus = 0.012 * np.log1p(lens / 0.15)
    for k in range(K):
        cost[0, k] = (frac[k] - cw[1]) ** 2 * 40 - lbonus[k] + abs(frac[k] - cw[1]) * 0.6
    for i in range(1, n - 1):
        best = np.minimum.accumulate(cost[i - 1])               # best over k' <= k
        arg = np.zeros(K, int); a = 0
        for k in range(K):
            if cost[i - 1, k] <= cost[i - 1, a]: a = k
            arg[k] = a
        for k in range(1, K):
            prev = best[k - 1]
            if prev >= INF: continue
            cost[i, k] = prev + (frac[k] - cw[i + 1]) ** 2 * 40 - lbonus[k] + abs(frac[k] - cw[i + 1]) * 0.6
            back[i, k] = arg[k - 1]
    k = int(np.argmin(cost[n - 2])); ks = [k]
    for i in range(n - 2, 0, -1):
        k = back[i, k]; ks.append(k)
    ks = ks[::-1]
    out, start = [], t0
    for k in ks:
        out.append((start, gaps[k][0])); start = gaps[k][1]
    out.append((start, t1))
    return out


def words_in(sentence, a, b, gaps):
    ws = sentence.split()
    W = np.array([weight(w) + 0.6 for w in ws]); c = np.concatenate([[0], np.cumsum(W)]) / W.sum()
    inner = [g for g in gaps if a < g[0] and g[1] < b]
    # speaking time without the small pauses inside the sentence
    span = (b - a) - sum(g[1] - g[0] for g in inner)
    def at(f):          # fraction of speech -> time, skipping inner pauses
        t, left = a, f * span
        for g0, g1 in inner:
            if t + left <= g0: break
            left -= g0 - t; t = g1
        return t + left
    out = []
    for i, w in enumerate(ws):
        out.append({'w': w, 'start': round(at(c[i]), 3), 'end': round(at(c[i + 1]), 3)})
    # snap word starts to a nearby inner pause end
    for g0, g1 in inner:
        j = min(range(len(out)), key=lambda i: abs(out[i]['start'] - g1))
        if abs(out[j]['start'] - g1) < 0.35 and j > 0:
            out[j]['start'] = round(g1, 3); out[j - 1]['end'] = round(g0, 3)
    return out


# ------------------------------------------------------------------------------------------------ output

def write_wav(path, x):
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((np.clip(x, -1, 1) * 32767).astype(np.int16).tobytes())


def srt_time(t):
    ms = int(round(t * 1000)); h, ms = divmod(ms, 3600000); m, ms = divmod(ms, 60000); s, ms = divmod(ms, 1000)
    return f'{h:02}:{m:02}:{s:02},{ms:03}'


def chunks(words, most=4):
    """Caption chunks of 2 to `most` words, broken after punctuation."""
    out, cur = [], []
    for w in words:
        cur.append(w)
        if len(cur) >= most or re.search(r'[,.?!।]$', w['w']):
            out.append(cur); cur = []
    if cur:
        if out and len(cur) == 1 and len(out[-1]) < most + 1: out[-1] += cur
        else: out.append(cur)
    return out


def main():
    a = sys.argv[1:]
    if len(a) < 2 or a[0] in ('-h', '--help'): print(__doc__); return
    src, script = Path(a[0]), Path(a[1])
    outdir = Path(a[a.index('--out') + 1]) if '--out' in a else script.parent
    scenes = parse_script(script)
    if not scenes: sys.exit('no "## scene" blocks with narration in ' + str(script))
    PAD = 0.15
    result, report, srt = {}, [], []
    if src.is_dir():
        files = {p.stem: p for p in src.iterdir() if p.suffix.lower() in AUDIO}
        missing = [sid for sid, _ in scenes if sid not in files]
        if missing: sys.exit('no recording for scene(s): ' + ', '.join(missing) + f' (name them <scene>.wav/.mp3/.m4a in {src})')
        jobs = [(sid, body, load(files[sid])) for sid, body in scenes]
        offset = 0.0
        for sid, body, x in jobs:
            m, _ = speech_mask(x); gaps, t0, t1 = pauses(m)
            units = sentences(body)
            spans = align(units, gaps, t0, t1)
            cut0, cut1 = max(0, t0 - PAD), min(len(x) / SR, t1 + PAD)
            result[sid] = build(sid, units, spans, gaps, cut0, cut1, offset)
            write_wav(outdir / 'assets/narration' / f'{sid}.wav', x[int(cut0 * SR):int(cut1 * SR)])
            offset += cut1 - cut0
    else:
        x = load(src)
        m, _ = speech_mask(x); gaps, t0, t1 = pauses(m)
        units, owner = [], []
        for sid, body in scenes:
            for u in sentences(body): units.append(u); owner.append(sid)
        spans = align(units, gaps, t0, t1)
        for sid, _ in scenes:
            idx = [i for i, o in enumerate(owner) if o == sid]
            s0, s1 = spans[idx[0]][0], spans[idx[-1]][1]
            cut0, cut1 = max(0, s0 - PAD), min(len(x) / SR, s1 + PAD)
            result[sid] = build(sid, [units[i] for i in idx], [spans[i] for i in idx], gaps, cut0, cut1, cut0)
            write_wav(outdir / 'assets/narration' / f'{sid}.wav', x[int(cut0 * SR):int(cut1 * SR)])
    # report and subtitles (subtitle times follow the original recording; with explainroo, use its own .srt timing
    # only if it writes one from the script - here the voice is continuous so absolute times match the voice track)
    n = 0
    for sid, sc in result.items():
        report.append(f'## {sid}  ({sc["dur"]:.1f} s)')
        for s in sc['sentences']:
            report.append(f'  {s["start"]:6.2f} - {s["end"]:6.2f}  {s["text"]}')
            for ch in chunks(s['words']):
                n += 1
                srt.append(f'{n}\n{srt_time(sc["abs"] + ch[0]["start"])} --> {srt_time(sc["abs"] + ch[-1]["end"])}\n{" ".join(w["w"] for w in ch)}\n')
    data = {'scenes': result}
    (outdir / 'timing.json').write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding='utf-8')
    (outdir / 'timing.js').write_text('export default ' + json.dumps(data, ensure_ascii=False) + ';\n', encoding='utf-8')
    (outdir / 'captions.srt').write_text('\n'.join(srt), encoding='utf-8')
    (outdir / 'sync-report.txt').write_text('\n'.join(report) + '\n', encoding='utf-8')
    total = sum(sc['dur'] for sc in result.values())
    print(f'{len(result)} scenes, {sum(len(sc["sentences"]) for sc in result.values())} sentences, {total:.1f} s of voice')
    if '--report' in a: print('\n'.join(report))
    print('wrote assets/narration/, timing.js, timing.json, captions.srt, sync-report.txt')


def build(sid, units, spans, gaps, cut0, cut1, absstart):
    sents = []
    for u, (s, e) in zip(units, spans):
        ws = words_in(u, s, e, gaps)
        sents.append({'text': u, 'start': round(s - cut0, 3), 'end': round(e - cut0, 3),
                      'words': [{'w': w['w'], 'start': round(w['start'] - cut0, 3), 'end': round(w['end'] - cut0, 3)} for w in ws]})
    return {'dur': round(cut1 - cut0, 3), 'abs': round(absstart, 3), 'sentences': sents}


if __name__ == '__main__':
    main()
