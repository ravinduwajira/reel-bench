"""Reel Bench: a small local app around claude-animation-skills.

Serves web/index.html on 127.0.0.1, renders the quick styles by running each skill's build.py,
and opens Claude Code in a new console for the two explainer styles.
"""
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import time
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

sys.path.insert(0, str(Path(__file__).resolve().parent))
import weeks  # noqa: E402

APP = Path(__file__).resolve().parent
HOME = Path.home()
REPO = HOME / 'claude-animation-skills'
SKILLS = REPO / 'skills'
FONTS = REPO / 'kit' / 'fonts'
SETTINGS = APP / 'settings.json'

QUICK = [
    ('graph', 'Line graph'),
    ('map-route', 'Map route'),
    ('breakdown', 'Exploded view'),
    ('minimalistic-graphics', 'Rising steps'),
    ('dan-koe', 'Branching line'),
    ('kurzgesagt', 'Flat space'),
    ('low-poly', 'Low-poly'),
    ('minecraft', 'Block build'),
]
ENGINES = [
    ('stick-figure', 'Stick-figure explainer'),
    ('zach-d-films', '3D cartoon explainer'),
]

LONG = [
    ('explainroo', 'Narrated explainer',
     'A full explainer with a free voice made on this computer, animated diagrams that appear on the words, '
     'music and sound effects. Good for how-tos, walkthroughs and YouTube videos several minutes long.'),
    ('style-sampling', 'Series episode',
     'An episode in a proven YouTube style: collage explainer, finance explainer, animated science, '
     '3D brand explainer or 3D true crime, on your topic.'),
    ('hyperframes', 'Motion-graphics video',
     'Any video made from HTML animation: launch films, documentaries, data stories, music videos, '
     'with about 450 ready-made titles, transitions, charts and 3D blocks.'),
    ('manim-composer', 'Maths and science',
     'A 3Blue1Brown-style video: equations, graphs and diagrams that move. Claude plans it scene by scene, '
     'then animates it with Manim.'),
    ('remotion-create', 'Remotion video',
     'A video built in React with Remotion, laid out as a timeline of scenes. Suits long, structured videos '
     'you may want to edit later in Remotion Studio.'),
]

STICK = [
    ('stick-long', 'Stick-figure explainer, long',
     'A 3 to 15 minute 16:9 YouTube explainer in the same cartoon style, told in chapters with a host stick figure, '
     'a cold open, captions, a composed underscore, a chapter list for the description and a drawn 16:9 thumbnail.'),
]

MOTIVATION = [
    ('motivation-short', 'Motivation short',
     'A 15 to 60 second motivational reel: a deep voice, big words that appear as they are spoken with '
     'gold keywords, and a dark cinematic background with a warm light and drifting dust.'),
    ('motivation-long', 'Motivation long',
     'A motivational YouTube video of 3 to 20 minutes in chapters, in the same cinematic style, '
     'with a chapter card for each part and a recap at the end.'),
    ('motivation-stickman', 'Stickman motivation',
     'A 15 to 45 second short with glowing stick figures: you, labelled DISCIPLINE or YOU, climb or run past '
     'labelled enemies like DOUBT, FEAR and LAZINESS to a door of light, or figures compared over 100 days with '
     'counters. Music and on-screen words, no narration needed.'),
]

STORY = [
    ('story-short', 'Short story reel',
     'A 30 to 90 second animated story for Reels, Shorts or TikTok: hand-painted storybook characters who walk, '
     'talk and act, a moving camera, voices made on this computer, music and captions.'),
    ('story-long', 'Short film',
     'An animated short film of 2 to 15 minutes for YouTube, told in scenes, in the same painted storybook style, '
     'with a narrator, character voices, a score and sound effects.'),
]

DOC = [
    ('doc-long', 'Documentary',
     'A researched documentary of 5 to 25 minutes for YouTube: a calm narrator, real public-domain archive photos and '
     'footage with slow camera moves, maps, timelines, name titles and a composed score. Sources listed.'),
    ('doc-short', 'Documentary short',
     'A 45 to 60 second vertical documentary teaser for Shorts and Reels: the most dramatic moment, a map and the payoff.'),
]

# Funny shorts: the cartoon formats that go viral for comedy, each made by a style that is already installed.
FUNNY = [
    ('funny-stick', 'Stickman comedy skit', 'stick-figure',
     'A 15 to 45 second stick-figure skit: a normal situation, a fail that gets worse and worse, and a punchline, with '
     'big cartoon faces, boings, smacks and whooshes. The simple stickman look reads instantly on a phone.'),
    ('funny-3d', '3D "what if" chaos', 'zach-d-films',
     'An absurd "what if" with 3D cartoon people: a silly question, slow-motion slapstick, a chain reaction that '
     'escalates and a twist at the end. The format that turns science questions into comedy.'),
    ('funny-pov', 'Relatable POV skit', 'short-story',
     'A "POV:" or "me when…" skit acted by cartoon characters: an everyday moment everyone knows (school, work, '
     'family, money), quick lines, a silent reaction beat and a punchline people tag their friends in.'),
    ('funny-animals', 'Talking animal comedy', 'short-story',
     'Animals with big opinions: a dramatic cat, a clueless dog, a sarcastic crow. Short dialogue, perfect comic '
     'timing and an ending that makes people watch it again.'),
]

NO_WINDOW = 0x08000000
NEW_CONSOLE = 0x00000010


# ---------- settings ----------

def load_settings():
    try:
        s = json.loads(SETTINGS.read_text(encoding='utf-8'))
    except Exception:
        s = {}
    s.setdefault('outdir', str(HOME / 'Videos' / 'Reel Bench'))
    return s


def save_settings(s):
    SETTINGS.write_text(json.dumps(s, indent=2, ensure_ascii=False), encoding='utf-8')


def outdir():
    d = Path(load_settings()['outdir'])
    d.mkdir(parents=True, exist_ok=True)
    return d


# ---------- reading the skills ----------

def _description(text):
    m = re.search(r'^description:\s*(.+)$', text, re.M)
    d = m.group(1).strip() if m else ''
    d = re.split(r'\s+Use when\b', d)[0].strip()
    d = re.sub(r'^Makes\s+', '', d)
    return d[:1].upper() + d[1:]


def _clean(s):
    return re.sub(r'[*`]', '', s).strip()


def read_skill(name, title, kind):
    text = (SKILLS / name / 'SKILL.md').read_text(encoding='utf-8')
    info = {'id': name, 'title': title, 'kind': kind, 'description': _description(text)}
    if kind != 'quick':
        return info
    sec = re.search(r'^## Spec\s*$(.*?)(?=^## )', text, re.M | re.S)
    sec = sec.group(1) if sec else ''
    block = re.search(r'```json\s*(.*?)```', sec, re.S)
    info['example'] = json.loads(block.group(1)) if block else {}
    help_ = {}
    for line in sec.splitlines():
        m = re.match(r'-\s+((?:\*\*`[^`]+`\*\*[\s/,]*)+)(?:\([^)]*\))?\s*:\s*(.+)', line.strip())
        if not m:
            continue
        names = re.findall(r'`([^`]+)`', m.group(1))
        for n in names:
            help_[n] = _clean(m.group(2))
    info['help'] = help_
    return info


def all_styles():
    out = [read_skill(n, t, 'quick') for n, t in QUICK if (SKILLS / n / 'build.py').exists()]
    out += [read_skill(n, t, 'engine') for n, t in ENGINES if (SKILLS / n / 'SKILL.md').exists()]
    user_skills = HOME / '.claude' / 'skills'
    out += [{'id': n, 'title': t, 'kind': 'long', 'description': d}
            for n, t, d in LONG if (user_skills / n / 'SKILL.md').exists()]
    if (user_skills / 'stick-figure' / 'SKILL.md').exists():
        out += [{'id': n, 'title': t, 'kind': 'stick', 'description': d, 'skill': 'stick-figure'}
                for n, t, d in STICK]
    if (user_skills / 'short-story' / 'SKILL.md').exists():
        out += [{'id': n, 'title': t, 'kind': 'story', 'description': d, 'skill': 'short-story'}
                for n, t, d in STORY]
    if (user_skills / 'documentary' / 'SKILL.md').exists():
        out += [{'id': n, 'title': t, 'kind': 'doc', 'description': d, 'skill': 'documentary'}
                for n, t, d in DOC]
    if (user_skills / 'motivation' / 'SKILL.md').exists():
        out += [{'id': n, 'title': t, 'kind': 'motivation', 'description': d, 'skill': 'motivation'}
                for n, t, d in MOTIVATION]
    out += [{'id': n, 'title': t, 'kind': 'funny', 'description': d, 'skill': sk}
            for n, t, sk, d in FUNNY if (user_skills / sk / 'SKILL.md').exists()]
    return out


# ---------- environment ----------

def render_env():
    env = dict(os.environ)
    extra = []
    links = HOME / 'AppData' / 'Local' / 'Microsoft' / 'WinGet' / 'Packages'
    if not shutil.which('ffmpeg', path=env.get('PATH')) and links.exists():
        for exe in links.glob('Gyan.FFmpeg*/*/bin/ffmpeg.exe'):
            extra.append(str(exe.parent))
            break
    for p in (r'C:\Program Files\nodejs', str(HOME / '.local' / 'bin')):
        if Path(p).exists():
            extra.append(p)
    env['PATH'] = env.get('PATH', '') + ''.join(';' + e for e in extra)
    if not env.get('CHROME'):   # code-drawn styles render in Chromium: point them at the installed one
        found = sorted((HOME / 'AppData' / 'Local' / 'ms-playwright').glob('chromium-*/chrome-win*/chrome.exe'))
        if found:
            env['CHROME'] = str(found[-1])
    env['PYTHONUTF8'] = '1'
    env['PYTHONIOENCODING'] = 'utf-8'
    return env


def python_exe():
    exe = Path(sys.executable)
    p = exe.with_name('python.exe')
    return str(p if p.exists() else exe)


# ---------- render jobs ----------

JOBS = {}
JOBS_LOCK = threading.Lock()


def slugify(s):
    s = re.sub(r'[^A-Za-z0-9]+', '-', s.strip().lower()).strip('-')
    return s[:48] or 'reel'


FINISH = HOME / 'claude-video-skills' / 'finish' / 'tools' / 'finish.py'


def start_render(skill, spec, name, snap=None, finish=None):
    if skill not in dict(QUICK):
        raise ValueError('unknown style')
    d = outdir()
    stem = f'{slugify(name)}.{skill}'
    spec_path = d / f'{stem}.json'
    spec_path.write_text(json.dumps(spec, indent=2, ensure_ascii=False), encoding='utf-8')
    cmd = [python_exe(), str(SKILLS / skill / 'build.py'), str(spec_path)]
    if snap is not None:
        cmd += ['--snap', f'{float(snap):g}']
    job = {'id': uuid.uuid4().hex[:10], 'skill': skill, 'stem': stem, 'snap': snap,
           'state': 'running', 'log': [], 'started': time.time(), 'video': None, 'sheet': None, 'frame': None}
    with JOBS_LOCK:
        JOBS[job['id']] = job

    def run():
        try:
            p = subprocess.Popen(cmd, cwd=str(d), env=render_env(), stdout=subprocess.PIPE,
                                 stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL,
                                 text=True, encoding='utf-8', errors='replace', creationflags=NO_WINDOW)
            for line in p.stdout:
                line = line.rstrip()
                if line:
                    job['log'].append(line)
                    del job['log'][:-200]
            code = p.wait()
            fin = finish or {}
            if code == 0 and snap is None and fin.get('for') in ('reels', 'shorts', 'tiktok', 'youtube')                     and FINISH.exists() and (d / f'{stem}.mp4').exists():
                job['state'] = 'finishing'
                job['log'].append('Finishing: sound, look, check and thumbnail…')
                fcmd = [python_exe(), str(FINISH), str(d / f'{stem}.mp4'), '--for', fin['for']]
                if fin.get('music'):
                    fcmd += ['--music', str(fin['music'])]
                if fin.get('thumb'):
                    fcmd += ['--thumb', str(fin['thumb'])[:60]]
                f = subprocess.Popen(fcmd, cwd=str(d), env=render_env(), stdout=subprocess.PIPE,
                                     stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL,
                                     text=True, encoding='utf-8', errors='replace', creationflags=NO_WINDOW)
                for line in f.stdout:
                    if line.strip():
                        job['log'].append(line.rstrip())
                        del job['log'][:-200]
                if f.wait() != 0:
                    job['log'].append('Finishing failed; the unfinished video is kept.')
        except Exception as e:  # noqa: BLE001
            job['log'].append(f'Could not start the render: {e}')
            code = 1
        if snap is not None:
            frames = sorted((d / f'{stem}.snaps').glob('frame-*.png'))
            if code == 0 and frames:
                job['frame'] = f'{stem}.snaps/{frames[-1].name}'
        else:
            if code == 0 and (d / f'{stem}.mp4').exists():
                job['video'] = f'{stem}.mp4'
                if (d / f'{stem}.sheet.jpg').exists():
                    job['sheet'] = f'{stem}.sheet.jpg'
                if (d / f'{stem}.thumb.jpg').exists():
                    job['thumb'] = f'{stem}.thumb.jpg'
                if (d / f'{stem}.check.jpg').exists():
                    job['sheet'] = f'{stem}.check.jpg'
                if (d / f'{stem}.report.txt').exists():
                    job['report'] = (d / f'{stem}.report.txt').read_text(encoding='utf-8', errors='replace')
        job['state'] = 'done' if code == 0 else 'failed'
        job['seconds'] = round(time.time() - job['started'])

    threading.Thread(target=run, daemon=True).start()
    return job


def busy():
    return any(j['state'] in ('running', 'finishing') for j in JOBS.values()) or weeks.QUEUE.busy()


def recent():
    d = outdir()
    items = []
    for mp4 in sorted(d.glob('*.mp4'), key=lambda p: p.stat().st_mtime, reverse=True)[:24]:
        parts = mp4.stem.rsplit('.', 1)
        skill = parts[1] if len(parts) == 2 else ''
        spec = None
        js = mp4.with_suffix('.json')
        if js.exists():
            try:
                spec = json.loads(js.read_text(encoding='utf-8'))
            except Exception:
                spec = None
        sheet = mp4.with_suffix('.check.jpg')
        if not sheet.exists():
            sheet = mp4.with_suffix('.sheet.jpg')
        thumb = mp4.with_suffix('.thumb.jpg')
        items.append({'video': mp4.name, 'name': parts[0], 'skill': skill, 'spec': spec,
                      'sheet': sheet.name if sheet.exists() else None,
                      'thumb': thumb.name if thumb.exists() else None, 'mtime': mp4.stat().st_mtime})
    return items


# ---------- Claude ----------

def claude_exe():
    for c in (shutil.which('claude'), HOME / '.local' / 'bin' / 'claude.exe'):
        if c and Path(c).exists():
            return str(c)
    return None


def start_claude(skill, prompt, voiceover=''):
    exe = claude_exe()
    if not exe:
        raise RuntimeError('Claude Code is not installed. Install it, then try again.')
    if skill not in dict(QUICK) | dict(ENGINES) | {n: t for n, t, _ in LONG} | {'motivation': 1, 'short-story': 1, 'documentary': 1, 'stick-figure': 1}:
        raise ValueError('unknown style')
    text = f'/{skill} {prompt.strip()}'
    if voiceover.strip():
        text += f' (my voiceover is {voiceover.strip()})'
    text += (' When it is rendered, finish it with /finish (copyright-free sound only: composed music, CC0 sounds),'
             ' then save the video, its thumbnail and the publish text in this folder.')
    subprocess.Popen([exe, text], cwd=str(outdir()), env=render_env(), creationflags=NEW_CONSOLE)


# ---------- native pickers ----------

PICK_LOCK = threading.Lock()


def pick(kind):
    with PICK_LOCK:
        import tkinter
        from tkinter import filedialog
        root = tkinter.Tk()
        root.withdraw()
        root.attributes('-topmost', True)
        try:
            if kind == 'folder':
                r = filedialog.askdirectory(initialdir=load_settings()['outdir'], title='Where should videos be saved?')
            else:
                r = filedialog.askopenfilename(title='Choose a voiceover',
                                               filetypes=[('Audio', '*.m4a *.mp3 *.wav *.aac *.ogg'), ('All files', '*.*')])
        finally:
            root.destroy()
        return str(Path(r)) if r else ''


# ---------- HTTP ----------

LAST_PING = [time.time()]
PINGED = [False]
TYPES = {'.html': 'text/html; charset=utf-8', '.woff2': 'font/woff2', '.mp4': 'video/mp4', '.jpg': 'image/jpeg',
         '.png': 'image/png', '.svg': 'image/svg+xml', '.ico': 'image/x-icon', '.js': 'text/javascript'}


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _json(self, obj, code=200):
        body = json.dumps(obj).encode('utf-8')
        self.send_response(code)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Cache-Control', 'no-store')
        self.end_headers()
        self.wfile.write(body)

    def _file(self, path):
        path = Path(path)
        if not path.is_file():
            return self._json({'error': 'not found'}, 404)
        size = path.stat().st_size
        start, end = 0, size - 1
        rng = self.headers.get('Range')
        code = 200
        if rng:
            m = re.match(r'bytes=(\d*)-(\d*)', rng)
            if m:
                if m.group(1):
                    start = int(m.group(1))
                    if m.group(2):
                        end = min(int(m.group(2)), size - 1)
                else:
                    start = max(0, size - int(m.group(2) or 0))
                code = 206
        self.send_response(code)
        self.send_header('Content-Type', TYPES.get(path.suffix.lower(), 'application/octet-stream'))
        self.send_header('Accept-Ranges', 'bytes')
        self.send_header('Content-Length', str(end - start + 1))
        self.send_header('Cache-Control', 'no-store')
        if code == 206:
            self.send_header('Content-Range', f'bytes {start}-{end}/{size}')
        self.end_headers()
        with open(path, 'rb') as f:
            f.seek(start)
            left = end - start + 1
            try:
                while left > 0:
                    chunk = f.read(min(65536, left))
                    if not chunk:
                        break
                    self.wfile.write(chunk)
                    left -= len(chunk)
            except (ConnectionError, OSError):
                pass

    def _body(self):
        n = int(self.headers.get('Content-Length') or 0)
        return json.loads(self.rfile.read(n) or b'{}') if n else {}

    def do_GET(self):
        u = urlparse(self.path)
        q = parse_qs(u.query)
        p = u.path
        if p in ('/', '/index.html'):
            return self._file(APP / 'web' / 'index.html')
        if p == '/icon.png':
            return self._file(APP / 'icon.png')
        if p.startswith('/fonts/'):
            f = (FONTS / Path(p).name)
            return self._file(f)
        if p == '/api/styles':
            return self._json({'styles': all_styles(), 'outdir': load_settings()['outdir'],
                               'claude': bool(claude_exe())})
        if p == '/api/channels':
            return self._json({'channels': weeks.load_channels(),
                               'types': [{'id': k, 'title': v[0], 'narrated': v[3]} for k, v in weeks.TYPES.items()],
                               'weeks': weeks.list_weeks(outdir()), 'next_monday': str(weeks.next_monday()),
                               'making': making_now()})
        if p == '/api/recent':
            return self._json({'items': recent()})
        if p.startswith('/api/job/'):
            j = JOBS.get(p.rsplit('/', 1)[1])
            return self._json(j if j else {'error': 'no such job'}, 200 if j else 404)
        if p == '/api/ping':
            LAST_PING[0] = time.time()
            PINGED[0] = True
            return self._json({'ok': True})
        if p == '/file':
            d = outdir().resolve()
            f = (d / q.get('name', [''])[0]).resolve()
            if d not in f.parents:
                return self._json({'error': 'outside the output folder'}, 403)
            return self._file(f)
        self._json({'error': 'not found'}, 404)

    def do_POST(self):
        p = urlparse(self.path).path
        try:
            b = self._body()
            if p == '/api/render':
                j = start_render(b['skill'], b['spec'], b.get('name') or b['skill'], b.get('snap'), b.get('finish'))
                return self._json(j)
            if p == '/api/claude':
                start_claude(b['skill'], b.get('prompt', ''), b.get('voiceover', ''))
                return self._json({'ok': True})
            if p == '/api/outdir':
                path = b.get('path') or pick('folder')
                if path:
                    s = load_settings()
                    s['outdir'] = path
                    save_settings(s)
                return self._json({'outdir': load_settings()['outdir']})
            if p == '/api/idea':
                import sys as _s; _s.path.insert(0, str(Path(__file__).resolve().parent)); import ideas
                s = load_settings(); recent = s.get('ideas', [])
                idea = ideas.generate(claude_exe(), b.get('kind', 'long'), b.get('lang', 'en'), b.get('style', ''), recent, b.get('length', ''))
                s['ideas'] = (recent + [idea['topic']])[-30:]; save_settings(s)
                return self._json(idea)
            if p == '/api/channel':
                return self._json(weeks.save_channel(b))
            if p == '/api/channel/delete':
                weeks.delete_channel(b['id'])
                return self._json({'ok': True})
            if p == '/api/week':
                setup_queue()
                return self._json(weeks.create_week(claude_exe(), outdir(), b['channel'], b.get('start'),
                                                    int(b.get('per_day', 2)), b.get('model') or 'sonnet'))
            if p == '/api/post':
                return self._json(weeks.set_post(week_sheet(b['sheet']), b['post'], b['action'], b.get('fields')))
            if p == '/api/week/approve':
                setup_queue()
                return self._json(weeks.approve_ideas(week_sheet(b['sheet'])))
            if p == '/api/week/replan':
                return self._json(weeks.replan(claude_exe(), week_sheet(b['sheet']), b.get('post')))
            if p == '/api/week/redo-failed':
                setup_queue()
                return self._json(weeks.redo_failed(week_sheet(b['sheet'])))
            if p == '/api/week/pause':
                setup_queue()
                return self._json(weeks.pause_week(week_sheet(b['sheet']), bool(b.get('paused', True))))
            if p == '/api/week/delete':
                weeks.delete_week(week_sheet(b['sheet']))
                return self._json({'ok': True})
            if p == '/api/week/upload':
                n = weeks.start_agent(claude_exe(), week_sheet(b['sheet']), render_env())
                return self._json({'posts': n})
            if p == '/api/pick-voiceover':
                return self._json({'path': pick('file')})
            if p == '/api/open-folder':
                os.startfile(str(outdir()))
                return self._json({'ok': True})
            if p == '/api/reveal':
                f = (outdir() / b.get('name', '')).resolve()
                subprocess.Popen(['explorer', '/select,', str(f)])
                return self._json({'ok': True})
        except Exception as e:  # noqa: BLE001
            return self._json({'error': str(e)}, 400)
        self._json({'error': 'not found'}, 404)


def week_sheet(path):
    f = Path(path).resolve()
    if f.name != 'sheet.json' or weeks.weeks_root(outdir()).resolve() not in f.parents:
        raise ValueError('not a week in the output folder')
    return f


def making_now():
    cur = weeks.QUEUE.current
    if not cur:
        return None
    sheet, pid = cur
    try:
        post = next(p for p in weeks.read_sheet(sheet)['posts'] if p['id'] == pid)
    except Exception:
        return None
    return {'sheet': str(sheet), 'post': pid, 'started': post.get('started'), **weeks.progress(Path(sheet).parent / pid)}


def auto_upload(sheet_path):
    """a week with review switched off goes straight to the upload agent once it is made"""
    s = weeks.read_sheet(sheet_path)
    if not s.get('review') and not s.get('agent_started') and claude_exe():
        try:
            weeks.start_agent(claude_exe(), sheet_path, render_env())
        except ValueError:
            pass


def setup_queue():
    q = weeks.QUEUE
    q.outdir, q.exe, q.env, q.on_ready = outdir(), claude_exe(), render_env(), auto_upload


def serve(port=0):
    weeks.log('Reel Bench started')
    setup_queue()
    if claude_exe():
        weeks.resume(outdir())
    srv = ThreadingHTTPServer(('127.0.0.1', port), Handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv


def watchdog(srv, grace=25):
    """quit once the window has been closed for a while and nothing is rendering"""
    born = time.time()
    while True:
        time.sleep(3)
        if not PINGED[0] and time.time() - born > 180 and not busy():
            srv.shutdown()
            return
        if PINGED[0] and time.time() - LAST_PING[0] > grace and not busy():
            weeks.log('window closed and nothing running: stopping')
            srv.shutdown()
            return
