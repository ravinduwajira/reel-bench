#!/usr/bin/env python3
"""Copyright-free audio for videos: sound effects and ambience from Openverse (CC0 and public domain ONLY),
original music made by code (compose.mjs), all kept in one library with a licence record for every file.

  python audio.py pack                       download the starter pack (about 70 sounds), once
  python audio.py find "door creak" [--kind sfx|ambience] [--n 3] [--max 8]
                                             search Openverse and download the best CC0/PD matches
  python audio.py list [word]                what is in the library (file, length, licence)
  python audio.py music --mood triumph --dur 45 [--seed 2] [--intensity 0.6] [--out file.wav]
                                             original music made by code (moods: wonder pastoral tender
                                             playful tension chase sad triumph night mystery)
  python audio.py credits <file...>          the licence lines for files used in a video

Library: ~/claude-video-skills/library/{sfx,ambience,music}/ and licenses.json (proof of licence for each file).
Only CC0 1.0 and the Public Domain Mark are accepted: they need no credit and are safe to monetise. CC BY, BY-SA, NC
and ND are refused, even with credit, so nothing in the library can block monetisation.
"""
import json, os, re, subprocess, sys, time, urllib.parse, urllib.request
from pathlib import Path

LIB = Path.home() / 'claude-video-skills' / 'library'
LEDGER = LIB / 'licenses.json'
API = 'https://api.openverse.org/v1/audio/'
UA = {'User-Agent': 'video-tools/1.0'}
OK = {'cc0', 'pdm'}
HERE = Path(__file__).resolve().parent

PACK = {
    'sfx': ['whoosh', 'swoosh', 'impact hit', 'cinematic boom', 'riser', 'pop', 'click', 'page turn', 'footsteps grass',
            'footsteps wood', 'door creak', 'door knock', 'camera shutter', 'magic chime', 'bell ding', 'heartbeat',
            'typing keyboard', 'paper rustle', 'water splash', 'thunder', 'glass break', 'cash register', 'notification',
            'applause', 'laugh', 'gasp', 'swish sword', 'punch', 'jump', 'coin'],
    'ambience': ['birds morning', 'forest ambience', 'wind', 'rain', 'city street', 'crowd chatter', 'ocean waves',
                 'night crickets', 'fire crackling', 'cafe ambience', 'river stream', 'village'],
}


def ledger():
    return json.loads(LEDGER.read_text(encoding='utf-8')) if LEDGER.exists() else {}


def save_ledger(d):
    LIB.mkdir(parents=True, exist_ok=True)
    LEDGER.write_text(json.dumps(d, indent=1, ensure_ascii=False), encoding='utf-8')


def search(q, kind, n_pages=1):
    params = {'q': q, 'license': 'cc0,pdm', 'page_size': 20, 'mature': 'false'}
    params['length'] = 'shortest' if kind == 'sfx' else 'short'
    url = API + '?' + urllib.parse.urlencode(params)
    for attempt in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30) as r:
                return json.load(r).get('results', [])
        except urllib.error.HTTPError as e:
            if e.code == 429: time.sleep(15 * (attempt + 1)); continue
            raise
        except Exception:
            time.sleep(3)
    return []


def slug(s):
    return re.sub(r'[^a-z0-9]+', '-', s.lower()).strip('-')[:40] or 'sound'


def good(r, kind, maxlen):
    if r.get('license') not in OK: return False          # belt and braces: never anything but CC0 / PD
    d = (r.get('duration') or 0) / 1000
    if kind == 'sfx' and not (0.15 <= d <= maxlen): return False
    if kind == 'ambience' and d < 10: return False
    return bool(r.get('url'))


def fetch(q, kind='sfx', n=3, maxlen=8.0, quiet=False):
    L = ledger(); have = {v['id'] for v in L.values()}
    got = []
    for r in search(q, kind):
        if len(got) >= n: break
        if not good(r, kind, maxlen) or r['id'] in have: continue
        ext = (r.get('filetype') or Path(urllib.parse.urlparse(r['url']).path).suffix.lstrip('.') or 'mp3').lower()
        dest = LIB / kind / slug(q) / f"{slug(r['title'])}-{r['id'][:6]}.{ext}"
        dest.parent.mkdir(parents=True, exist_ok=True)
        try:
            with urllib.request.urlopen(urllib.request.Request(r['url'], headers=UA), timeout=60) as resp:
                dest.write_bytes(resp.read())
        except Exception as e:
            if not quiet: print('  skip', r['title'], e)
            continue
        rel = dest.relative_to(LIB).as_posix()
        L[rel] = {'id': r['id'], 'title': r['title'], 'creator': r.get('creator'), 'license': r['license'],
                  'license_version': r.get('license_version'), 'license_url': r.get('license_url'),
                  'source': r.get('source'), 'page': r.get('foreign_landing_url'), 'url': r['url'],
                  'duration': round((r.get('duration') or 0) / 1000, 2), 'query': q, 'kind': kind,
                  'downloaded': time.strftime('%Y-%m-%d')}
        got.append(dest)
        save_ledger(L)
        time.sleep(0.4)
    if not quiet: print(f'{q}: {len(got)} new ({kind})' + ''.join(f'\n  {g}' for g in got))
    return got


def cmd_pack():
    total = 0
    for kind, qs in PACK.items():
        for q in qs:
            if (LIB / kind / slug(q)).exists() and any((LIB / kind / slug(q)).iterdir()):
                continue
            got = fetch(q, kind, n=3 if kind == 'sfx' else 2, quiet=True)
            total += len(got); print(f'{kind:8} {q:18} {len(got)}', flush=True)
            time.sleep(3.2)   # Openverse allows about 20 searches a minute without an account
    print(f'pack: {total} new files in {LIB}')


def cmd_list(word=None):
    L = ledger()
    for rel, v in sorted(L.items()):
        if word and word.lower() not in (rel + v['title']).lower(): continue
        print(f"{v['duration']:6.1f}s  {v['license']:4}  {rel}")
    print(f'{len(L)} files, all CC0 or public domain')


def cmd_credits(files):
    L = ledger()
    for f in files:
        p = Path(f).resolve()
        try: rel = p.relative_to(LIB).as_posix()
        except ValueError: rel = None
        v = L.get(rel) if rel else None
        if v: print(f"{v['title']} by {v.get('creator') or 'unknown'} ({v['license'].upper()} {v.get('license_version') or ''}) {v['page']}")
        elif 'music' in str(p).lower() or p.suffix == '.wav': print(f'{p.name}: original music made for this video (no licence needed)')
        else: print(f'{p.name}: not from the library; check its licence')


def main():
    a = sys.argv[1:]
    if not a or a[0] in ('-h', '--help'): print(__doc__); return
    c, rest = a[0], a[1:]
    opt = lambda k, d=None: rest[rest.index(k) + 1] if k in rest else d
    if c == 'pack': cmd_pack()
    elif c == 'find':
        q = next(x for x in rest if not x.startswith('--') and (rest.index(x) == 0 or not rest[rest.index(x) - 1].startswith('--')))
        fetch(q, opt('--kind', 'sfx'), int(opt('--n', 3)), float(opt('--max', 8)))
    elif c == 'list': cmd_list(rest[0] if rest else None)
    elif c == 'credits': cmd_credits(rest)
    elif c == 'music':
        out = opt('--out') or str(LIB / 'music' / f"{opt('--mood', 'pastoral')}-{opt('--dur', '30')}s-seed{opt('--seed', '1')}.wav")
        Path(out).parent.mkdir(parents=True, exist_ok=True)
        args = ['node', str(HERE / 'compose.mjs'), '--out', out]
        for k in ('--mood', '--dur', '--seed', '--intensity', '--key', '--tempo', '--sting'):
            if k in rest: args += [k, opt(k)]
        sys.exit(subprocess.call(args))
    else: print(__doc__); sys.exit(2)


if __name__ == '__main__':
    main()
