#!/usr/bin/env python3
"""Public-domain photos and footage for documentaries, with a licence record for every file.

  python media.py find "apollo 11 launch" [--kind photo|footage] [--n 4] [--min 1600] [--to assets/] [--source commons|nasa|openverse]
  python media.py credits [assets folder or files...]     source lines for the video description
  python media.py list [word]

Sources (no account needed): NASA Image and Video Library (US government work, public domain), Wikimedia Commons
(only files marked Public domain or CC0), Openverse (only CC0 / Public Domain Mark: museums, Flickr Commons, etc.).
Anything under CC BY, BY-SA, NC, ND or "fair use" is refused. Files land in
~/claude-video-skills/library/{photos,footage}/ and are logged in library/licenses.json; --to also copies them into a
project's assets folder. Footage is converted to H.264 MP4 (1080p at most, no sound).
"""
import json, os, re, shutil, subprocess, sys, time, urllib.parse, urllib.request
from pathlib import Path

LIB = Path.home() / 'claude-video-skills' / 'library'
LEDGER = LIB / 'licenses.json'
UA = {'User-Agent': 'video-tools/1.0 (personal documentary maker)'}
FF = Path(os.environ.get('LOCALAPPDATA', '')) / 'Microsoft/WinGet/Packages/Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe/ffmpeg-9.1-full_build/bin'
if FF.exists(): os.environ['PATH'] = str(FF) + os.pathsep + os.environ.get('PATH', '')
sys.stdout.reconfigure(encoding='utf-8', errors='replace')


def get_json(url, tries=3):
    for i in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=40) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code == 429: time.sleep(10 * (i + 1)); continue
            if e.code == 404: return None
            time.sleep(2)
        except Exception:
            time.sleep(2)
    return None


def ledger():
    return json.loads(LEDGER.read_text(encoding='utf-8')) if LEDGER.exists() else {}


def slug(s):
    return re.sub(r'[^a-z0-9]+', '-', s.lower()).strip('-')[:40] or 'item'


def strip_html(s):
    return re.sub(r'<[^>]+>', '', s or '').strip()


# ------------------------------------------------------------------------------------------------ sources

def nasa(q, kind, n):
    mt = 'video' if kind == 'footage' else 'image'
    d = get_json('https://images-api.nasa.gov/search?' + urllib.parse.urlencode({'q': q, 'media_type': mt}))
    out = []
    for it in (d or {}).get('collection', {}).get('items', [])[:n * 3]:
        m = it['data'][0]
        assets = get_json(f"https://images-api.nasa.gov/asset/{urllib.parse.quote(m['nasa_id'])}")
        urls = [a['href'] for a in (assets or {}).get('collection', {}).get('items', [])]
        pick = None
        prefs = ['~medium.mp4', '~large.mp4', '~small.mp4'] if kind == 'footage' else ['~orig.jpg', '~large.jpg', '~orig.png']
        for p in prefs:
            pick = next((u for u in urls if u.lower().endswith(p)), None)
            if pick: break
        if not pick: continue
        out.append({'id': 'nasa:' + m['nasa_id'], 'title': m.get('title', m['nasa_id']), 'creator': m.get('photographer') or m.get('center') or 'NASA',
                    'license': 'public domain (NASA, US government work)', 'page': f"https://images.nasa.gov/details/{urllib.parse.quote(m['nasa_id'])}",
                    'url': pick.replace(' ', '%20'), 'date': (m.get('date_created') or '')[:10], 'source': 'NASA', 'w': None})
        if len(out) >= n * 2: break
    return out


def commons(q, kind, n, minw):
    ft = 'filetype:video' if kind == 'footage' else 'filetype:bitmap'
    params = {'action': 'query', 'format': 'json', 'generator': 'search', 'gsrnamespace': 6, 'gsrsearch': f'{q} {ft}',
              'gsrlimit': 30, 'prop': 'imageinfo', 'iiprop': 'url|size|extmetadata|mime',
              'iiextmetadatafilter': 'LicenseShortName|Artist|DateTimeOriginal|ImageDescription'}
    if kind != 'footage': params['iiurlwidth'] = 2560
    d = get_json('https://commons.wikimedia.org/w/api.php?' + urllib.parse.urlencode(params))
    out = []
    pages = sorted((d or {}).get('query', {}).get('pages', {}).values(), key=lambda p: p.get('index', 0))
    for p in pages:
        i = (p.get('imageinfo') or [{}])[0]; md = i.get('extmetadata', {})
        lic = strip_html(md.get('LicenseShortName', {}).get('value', ''))
        if not re.match(r'(?i)^(public domain|pd\b|pd-|cc0|cc-zero)', lic): continue
        if kind != 'footage' and (i.get('width') or 0) < minw: continue
        url = i.get('url') if kind == 'footage' else (i.get('thumburl') or i.get('url'))
        out.append({'id': 'commons:' + p['title'], 'title': p['title'].replace('File:', ''), 'creator': strip_html(md.get('Artist', {}).get('value', ''))[:120] or 'unknown',
                    'license': lic, 'page': i.get('descriptionurl'), 'url': url, 'source': 'Wikimedia Commons',
                    'date': strip_html(md.get('DateTimeOriginal', {}).get('value', ''))[:20], 'w': i.get('width')})
    return out


def openverse(q, n, minw):
    d = get_json('https://api.openverse.org/v1/images/?' + urllib.parse.urlencode({'q': q, 'license': 'cc0,pdm', 'page_size': 20}))
    out = []
    for r in (d or {}).get('results', []):
        if r.get('license') not in ('cc0', 'pdm') or (r.get('width') or 0) < min(minw, 1000): continue
        out.append({'id': 'openverse:' + r['id'], 'title': r.get('title') or 'untitled', 'creator': r.get('creator') or 'unknown',
                    'license': 'CC0' if r['license'] == 'cc0' else 'Public Domain Mark', 'page': r.get('foreign_landing_url'),
                    'url': r['url'], 'source': r.get('source', 'openverse'), 'date': '', 'w': r.get('width')})
    return out


# ------------------------------------------------------------------------------------------------ download

def download(item, kind):
    ext = '.mp4' if kind == 'footage' else (Path(urllib.parse.urlparse(item['url']).path).suffix.lower() or '.jpg')
    if ext not in ('.jpg', '.jpeg', '.png', '.webp', '.tif', '.tiff', '.mp4', '.webm', '.ogv', '.mov'): ext = '.jpg'
    folder = LIB / ('footage' if kind == 'footage' else 'photos') / slug(item['_q'])
    folder.mkdir(parents=True, exist_ok=True)
    base = folder / f"{slug(item['title'])}-{abs(hash(item['id'])) % 10**6:06d}"
    raw = base.with_suffix(ext if kind != 'footage' else Path(urllib.parse.urlparse(item['url']).path).suffix.lower() or '.mp4')
    with urllib.request.urlopen(urllib.request.Request(item['url'], headers=UA), timeout=180) as r:
        size = int(r.headers.get('Content-Length') or 0)
        if size > 250 * 2**20: raise ValueError(f'too big ({size >> 20} MB)')
        raw.write_bytes(r.read())
    final = raw
    if kind == 'footage':
        final = base.with_name(base.name + '-1080.mp4')
        subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', str(raw), '-an', '-t', '120', '-vf', "scale='min(1920,iw)':-2,format=yuv420p",
                        '-c:v', 'libx264', '-crf', '19', '-preset', 'faster', '-movflags', '+faststart', str(final)], check=True)
        if raw != final: raw.unlink(missing_ok=True)
    else:
        # one size for every photo: at most 3200 px on the long side, JPEG (keeps renders fast on this PC)
        from PIL import Image
        Image.MAX_IMAGE_PIXELS = None
        im = Image.open(raw); im.thumbnail((3200, 3200)); jp = base.with_suffix('.jpg')
        im.convert('RGB').save(jp, quality=92)
        if jp != raw: raw.unlink(missing_ok=True)
        final = jp
        print(f'    {im.size[0]}x{im.size[1]}  ratio {im.size[0] / im.size[1]:.3f}')
    return final


def find(q, kind='photo', n=4, minw=1600, to=None, only=None):
    L = ledger(); have = {v.get('id') for v in L.values()}
    fns = {'commons': lambda: commons(q, kind, n, minw), 'nasa': lambda: nasa(q, kind, n)}
    if kind != 'footage': fns['openverse'] = lambda: openverse(q, n, minw)
    lists = []
    for name, fn in fns.items():
        if only and name != only: continue
        try: lists.append(fn())
        except Exception as e: print('  source error:', name, e)
    cands = [x for group in zip(*[l + [None] * (max(map(len, lists or [[]])) - len(l)) for l in lists]) for x in group if x] if lists else []
    got = []
    for c in cands:
        if len(got) >= n: break
        if c['id'] in have: continue
        c['_q'] = q
        try:
            f = download(c, kind)
        except Exception as e:
            print('  skip', c['title'][:50], e); continue
        rel = f.relative_to(LIB).as_posix()
        L[rel] = {k: v for k, v in c.items() if k not in ('_q', 'w')} | {'kind': kind, 'query': q, 'downloaded': time.strftime('%Y-%m-%d')}
        LEDGER.write_text(json.dumps(L, indent=1, ensure_ascii=False), encoding='utf-8')
        got.append(f); have.add(c['id'])
        if to:
            Path(to).mkdir(parents=True, exist_ok=True); shutil.copy2(f, Path(to) / f.name)
        print(f"  {c['source']:18} {c['license'][:28]:28} {f.name}")
    print(f'{q}: {len(got)} {kind}' + (f' (copied to {to})' if to else ''))
    return got


def credits(args):
    L = ledger(); by_name = {Path(k).name: v for k, v in L.items()}
    files = []
    for a in args or ['assets']:
        p = Path(a)
        files += [x for x in p.rglob('*') if x.is_file()] if p.is_dir() else [p]
    seen = set()
    for f in files:
        v = by_name.get(f.name)
        if v and v['page'] not in seen:
            seen.add(v['page'])
            print(f"- {v['title']} - {v.get('creator') or 'unknown'} ({v['source']}, {v['license']}) {v['page']}")


def main():
    a = sys.argv[1:]
    if not a or a[0] in ('-h', '--help'): print(__doc__); return
    opt = lambda k, d=None: a[a.index(k) + 1] if k in a else d
    if a[0] == 'find':
        find(a[1], opt('--kind', 'photo'), int(opt('--n', 4)), int(opt('--min', 1600)), opt('--to'), opt('--source'))
    elif a[0] == 'credits': credits(a[1:])
    elif a[0] == 'list':
        for k, v in sorted(ledger().items()):
            if v.get('kind') in ('photo', 'footage') and (len(a) < 2 or a[1].lower() in (k + v['title']).lower()):
                print(f"{v['kind']:7} {v['license'][:26]:26} {k}")
    else: print(__doc__)


if __name__ == '__main__':
    main()
