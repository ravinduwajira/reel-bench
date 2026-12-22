#!/usr/bin/env python3
"""Listen to the user's Sinhala voiceover and compare it with the script, before syncing and building.

  python listen.py <recording | folder of <scene>.wav/.m4a/...> <script.md | script.json> [--out DIR]

Speech recognition: SinhaSpeech/whisper-small-sinhala-run12-best (Apache 2.0, Whisper-small fine-tuned for Sinhala,
about 15% word errors on its own test set), run by faster-whisper (MIT) in 8 bits on the CPU. The first run downloads
the model (about 1 GB) and converts it into ~/.cache/sinhala-whisper (240 MB). On this computer (AMD A10, 4 cores)
it takes about 4 to 5 s per second of audio: a 10-minute recording takes about 45 minutes, so run it in the
background. It prints each piece as it hears it.
Needs: pip install faster-whisper (and torch + transformers only for the first conversion).

It finds:
  MISSING  a script sentence that was not read (or read very differently): record it again or change the script
  CHECK    a sentence that was read with some changes: look at what was heard
  EXTRA    speech that is not in the script: a repeated sentence after a mistake, or words added while reading.
           Cut it from the recording, or add it to the script, before sync.py

Writes into DIR (default: the script's folder):
  transcript.txt     what the model heard, with times
  listen.json        every script sentence: heard text, match score, start and end in the recording
  listen-report.txt  the report above, also printed

The model makes mistakes of its own (about 1 word in 7), so a sentence is only MISSING when most of it is not heard;
a few wrong words are normal. Always listen to the place before cutting anything.
"""
import json, os, re, subprocess, sys, time
from difflib import SequenceMatcher
from pathlib import Path

import numpy as np

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import check  # noqa: E402  (same folder: script reading and sentence splitting)

MODEL = 'SinhaSpeech/whisper-small-sinhala-run12-best'
SR = 16000
AUDIO = ('.wav', '.mp3', '.m4a', '.aac', '.ogg', '.opus', '.flac', '.webm', '.mp4', '.mov')
FF = Path(os.environ.get('LOCALAPPDATA', '')) / 'Microsoft/WinGet/Packages/Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe/ffmpeg-9.1-full_build/bin'
if FF.exists():
    os.environ['PATH'] = str(FF) + os.pathsep + os.environ.get('PATH', '')


def load_audio(p):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', str(p), '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).copy()


VERBOSE = True                 # print each piece as it is heard (off in --beats mode)
FAST = Path.home() / '.cache' / 'sinhala-whisper' / 'run12-ct2-int8'   # the model in faster-whisper's 8-bit form
_asr = None


def asr():
    """faster-whisper (MIT) with the model converted to 8 bits: about 4x faster than PyTorch on this computer"""
    global _asr
    if _asr is None:
        import warnings; warnings.filterwarnings('ignore')
        if not (FAST / 'model.bin').exists():
            print(f'first run: downloading {MODEL} (about 1 GB) and converting it (240 MB)…', flush=True)
            import ctranslate2.converters as cv
            FAST.parent.mkdir(parents=True, exist_ok=True)
            cv.TransformersConverter(MODEL, copy_files=[
                'tokenizer_config.json', 'preprocessor_config.json', 'vocab.json', 'merges.txt',
                'added_tokens.json', 'special_tokens_map.json', 'normalizer.json']).convert(str(FAST), quantization='int8', force=True)
        from faster_whisper import WhisperModel
        _asr = WhisperModel(str(FAST), device='cpu', compute_type='int8', cpu_threads=os.cpu_count() or 4)
    return _asr


def pieces(audio, min_len=1.5, max_len=25.0, gap=0.3):
    """cut the recording at its pauses (this fine-tune no longer predicts Whisper's timestamps, so the times come
    from here): [(start, end)] in seconds, each piece at most max_len"""
    hop = int(0.02 * SR)
    n = len(audio) // hop
    if n == 0:
        return []
    fr = audio[:n * hop].reshape(n, hop)
    db = 10 * np.log10(np.mean(fr ** 2, axis=1) + 1e-10)
    loud = np.percentile(db, 95)
    quiet = db < max(loud - 30, np.percentile(db, 10) + 6)
    # silent runs of at least `gap` seconds: cut in their middle
    cuts, i = [], 0
    while i < n:
        if quiet[i]:
            j = i
            while j < n and quiet[j]: j += 1
            if (j - i) * 0.02 >= gap: cuts.append((i + j) // 2)
            i = j
        else:
            i += 1
    edges = [0] + cuts + [n]
    out, a = [], 0
    for e in edges[1:]:
        if (e - a) * 0.02 < min_len and e != n:
            continue                                   # too short: join it to the next piece
        while (e - a) * 0.02 > max_len:                 # too long: cut at the quietest frame in the last few seconds
            lo, hi = a + int((max_len - 5) / 0.02), a + int(max_len / 0.02)
            c = lo + int(np.argmin(db[lo:hi]))
            out.append((a, c)); a = c
        out.append((a, e)); a = e
    segs = [(s * 0.02, e * 0.02) for s, e in out if e > s]
    # trim the silence at both ends of every piece, for better times
    res = []
    for s, e in segs:
        fs, fe = int(s / 0.02), int(e / 0.02)
        idx = np.where(~quiet[fs:fe])[0]
        if len(idx) == 0:
            continue                                   # all silence
        res.append(((fs + idx[0]) * 0.02, min(len(audio) / SR, (fs + idx[-1] + 1) * 0.02)))
    return res


def transcribe(audio):
    """[(start, end, text)]: one entry per piece of speech between pauses"""
    spans, out = pieces(audio), []
    for k, (s, e) in enumerate(spans):
        clip = audio[int(max(0, s - 0.15) * SR):int((e + 0.15) * SR)]
        segs, _ = asr().transcribe(clip, language='si', beam_size=1, without_timestamps=True,
                                   condition_on_previous_text=False, vad_filter=False)
        t = ' '.join(x.text.strip() for x in segs).strip()
        if VERBOSE: print(f'  {ts(s)}  {t}', flush=True)
        if t: out.append((s, e, t))
    return out


# ------------------------------------------------------------------ comparing

NUM = ('එක්', 'එක', 'දෙ', 'තුන්', 'තුන', 'හතර', 'හාර', 'පස්', 'පහ', 'හය', 'හ', 'හත්', 'හත', 'අට', 'නව', 'දහ',
       'දස', 'එකොළ', 'දොළ', 'විස්ස', 'විසි', 'තිස්', 'හතළිස්', 'පනස්', 'හැට', 'හැත්තෑ', 'අසූ', 'අනූ', 'සිය', 'දහස්',
       'ලක්ෂ', 'ලක්ශ', 'කෝටි', 'මිලියන', 'බිලියන')
NUMW = re.compile('^(' + '|'.join(sorted(NUM, key=len, reverse=True)) + ')')


def drop_numbers(t):
    """the model writes numbers as digits (1859) while the script spells them out (එක්දහස් අටසිය පනස් නවය):
    leave both out of the comparison: digits, and runs of two or more number words"""
    t = re.sub(r'\d[\d,.]*', ' ', t)
    w = t.split()
    keep, i = [], 0
    while i < len(w):
        j = i
        while j < len(w) and NUMW.match(w[j]) and len(w[j]) <= 12: j += 1
        if j - i >= 2:
            i = j; continue
        keep.append(w[i]); i += 1
    return ' '.join(keep)


def norm(t):
    """letters only: no numbers, spaces, punctuation or joiners, so small spelling differences still match"""
    t, _ = check.repair(t)
    return re.sub(r'[^඀-෿\w]|[‍_\d]', '', drop_numbers(t))


def compare(sents, segs):
    """match script sentences to the transcript letter by letter"""
    # the transcript as one string, with a time for every letter
    H, Ht = [], []
    for a, b, t in segs:
        n = norm(t)
        for i, ch in enumerate(n):
            H.append(ch); Ht.append(a + (b - a) * (i + 0.5) / max(1, len(n)))
    H = ''.join(H)
    S, owner = [], []
    for k, s in enumerate(sents):
        n = norm(s)
        S.append(n); owner += [k] * len(n)
    S = ''.join(S)
    sm = SequenceMatcher(None, S, H, autojunk=False)
    hit = [[] for _ in sents]                 # transcript positions matched per sentence
    used = np.zeros(len(H), bool)
    for blk in sm.get_matching_blocks():
        for j in range(blk.size):
            hit[owner[blk.a + j]].append(blk.b + j)
            used[blk.b + j] = True
    rows = []
    for k, s in enumerate(sents):
        n = len(norm(s)) or 1
        h = hit[k]
        score = len(h) / n
        row = {'i': k, 'text': s, 'score': round(score, 2)}
        if h:
            row['start'] = round(Ht[min(h)], 2); row['end'] = round(Ht[max(h)], 2)
            row['heard'] = heard_text(segs, row['start'], row['end'])
        rows.append(row)
    # unmatched runs in the transcript: repeats or added words
    extra, i = [], 0
    while i < len(H):
        if used[i]:
            i += 1; continue
        j = i
        while j < len(H) and not used[j]: j += 1
        if j - i >= 12:                       # about 3 words or more
            extra.append({'start': round(Ht[i], 2), 'end': round(Ht[j - 1], 2),
                          'heard': heard_text(segs, Ht[i], Ht[j - 1])})
        i = j
    return rows, extra


def heard_text(segs, a, b):
    return ' '.join(t for s, e, t in segs if e >= a - 0.05 and s <= b + 0.05)


def ts(x):
    m, s = divmod(max(0.0, x), 60)
    return f'{int(m)}:{s:04.1f}'


# ------------------------------------------------------------------ Doc Bench: check each beat's markers

def check_beats(audio_path, timing_path, script_path, out_path, field='si'):
    """For every beat in timing.json, listen to the part between its markers and compare it with that beat's line.
    Prints 'PROGRESS i/n' lines for Doc Bench. Writes {beats: [{id, start, end, score, verdict, heard}], ...}.
    verdict: ok (>= 0.55), check (0.35 to 0.55), wrong (< 0.35: the markers cover another part, or it wasn't read)"""
    timing = json.loads(Path(timing_path).read_text(encoding='utf-8-sig'))
    text = {b['id']: b.get(field, '') for b in json.loads(Path(script_path).read_text(encoding='utf-8-sig'))['beats']}
    audio = load_audio(audio_path)
    beats, t0 = timing['beats'], time.time()
    total = sum(b['end'] - b['start'] for b in beats) or 1
    done, rows = 0.0, []
    print(f'PROGRESS 0/{len(beats)} loading the Sinhala speech model', flush=True)
    asr()
    for i, b in enumerate(beats):
        line = check.spoken(text.get(b['id'], ''))
        clip = audio[int(b['start'] * SR):int(b['end'] * SR)]
        segs = [(s + b['start'], e + b['start'], t) for s, e, t in transcribe(clip)] if len(clip) > SR * 0.3 else []
        row = {'id': b['id'], 'start': b['start'], 'end': b['end'], 'heard': ' '.join(t for _, _, t in segs)}
        if norm(line):
            r, _ = compare([line], segs)
            row['score'] = r[0]['score']
            row['verdict'] = 'ok' if row['score'] >= 0.55 else ('check' if row['score'] >= 0.35 else 'wrong')
        else:
            row['score'], row['verdict'] = None, 'ok'
        rows.append(row)
        done += b['end'] - b['start']
        left = (time.time() - t0) / done * (total - done)
        print(f'PROGRESS {i + 1}/{len(beats)} {b["id"]}: {row["verdict"]} · about {left / 60:.0f} min left', flush=True)
    n = {v: sum(r['verdict'] == v for r in rows) for v in ('ok', 'check', 'wrong')}
    Path(out_path).write_text(json.dumps({'beats': rows, 'counts': n, 'model': MODEL, 'seconds': round(time.time() - t0)},
                                         ensure_ascii=False, indent=1), encoding='utf-8')
    print(f'{n["ok"]} beats heard as written, {n["check"]} to check, {n["wrong"]} probably wrong '
          f'({(time.time() - t0) / 60:.0f} min).', flush=True)


# ------------------------------------------------------------------ main

def main(a):
    if len(a) < 2 or a[0] in ('-h', '--help'):
        print(__doc__); return 0
    if a[0] == '--beats':          # listen.py --beats <audio> <timing.json> <script.json> <out.json>
        global VERBOSE
        VERBOSE = False
        check_beats(*a[1:5]); return 0
    rec, script = Path(a[0]), Path(a[1])
    out = Path(a[a.index('--out') + 1]) if '--out' in a else script.parent
    out.mkdir(parents=True, exist_ok=True)
    blocks = [(lab, check.sentences(check.spoken(t))) for lab, t in check.blocks(script)]
    blocks = [(lab, ss) for lab, ss in blocks if ss]

    # one recording for everything, or one per scene (<scene>.m4a ...)
    if rec.is_dir():
        files = {f.stem: f for f in rec.iterdir() if f.suffix.lower() in AUDIO}
        jobs = [(lab, ss, files.get(lab) or files.get(lab.split()[0])) for lab, ss in blocks]
        missing = [lab for lab, ss, f in jobs if f is None]
        if missing: print('no recording for:', ', '.join(missing))
        jobs = [j for j in jobs if j[2]]
    else:
        jobs = [('all', [(lab, s) for lab, ss in blocks for s in ss], rec)]

    t0 = time.time()
    report, result, tx = [], {}, []
    counts = {'MISSING': 0, 'CHECK': 0, 'EXTRA': 0}
    for lab, ss, f in jobs:
        audio = load_audio(f)
        print(f'listening to {f.name} ({ts(len(audio) / SR)})…', flush=True)
        segs = transcribe(audio)
        tx.append(f'# {f.name}')
        tx += [f'{ts(s)}-{ts(e)}  {t}' for s, e, t in segs]
        labels = [x[0] for x in ss] if lab == 'all' else [lab] * len(ss)
        texts = [x[1] for x in ss] if lab == 'all' else ss
        rows, extra = compare(texts, segs)
        for r, l in zip(rows, labels):
            r['scene'] = l; r['file'] = f.name
            where = f' at {ts(r["start"])}' if 'start' in r else ''
            if r['score'] < 0.35:
                counts['MISSING'] += 1
                report.append(f'MISSING {l}{where}: "{r["text"][:70]}"  heard: "{r.get("heard", "")[:70]}"')
            elif r['score'] < 0.55:
                counts['CHECK'] += 1
                report.append(f'CHECK   {l}{where}: "{r["text"][:70]}"  heard: "{r.get("heard", "")[:70]}"')
        for x in extra:
            counts['EXTRA'] += 1
            report.append(f'EXTRA   {f.name} {ts(x["start"])}-{ts(x["end"])}: "{x["heard"][:90]}"')
        result[f.name] = {'sentences': rows, 'extra': extra}

    n = sum(len(v['sentences']) for v in result.values())
    ok = n - counts['MISSING'] - counts['CHECK']
    summary = (f'{n} sentences: {ok} read as written, {counts["CHECK"]} to check, {counts["MISSING"]} missing; '
               f'{counts["EXTRA"]} extra bits of speech. ({time.time() - t0:.0f} s)')
    (out / 'transcript.txt').write_text('\n'.join(tx) + '\n', encoding='utf-8')
    (out / 'listen.json').write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding='utf-8')
    (out / 'listen-report.txt').write_text('\n'.join(report + ['', summary]) + '\n', encoding='utf-8')
    print('\n'.join(report + ['', summary]))
    print(f'wrote {out / "listen-report.txt"}, transcript.txt, listen.json')
    return 1 if counts['MISSING'] or counts['EXTRA'] else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
