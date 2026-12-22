"""Reel Bench: channels, "Make a week" and the upload agent.

A channel is one YouTube channel + Facebook Page that post one video type. "Make a week" plans N videos a day
(ideas + SEO for a US/Europe audience, posting times in US Eastern), then makes each video with a Claude Code
session in the background, one after another. When the week is ready (and approved, if review is on) Reel Bench
opens the upload agent: a Claude Code window with Claude in Chrome that schedules every post in YouTube Studio and
facebook.com (the creator's Page or professional profile), using the user's own signed-in Chrome. No platform APIs are used.

Files
  channels.json                          the channels (the agent fills in exact channel / Page names here)
  <outdir>/Weeks/<channel>/<monday>/     one week: sheet.json (the upload sheet) and one folder per post
"""
import datetime as dt
import hashlib
import json
import random
import re
import shutil
import subprocess
import tempfile
import threading
import time
import uuid
from pathlib import Path
from zoneinfo import ZoneInfo

APP = Path(__file__).resolve().parent
CHANNELS = APP / 'channels.json'
ET = ZoneInfo('America/New_York')
LK = ZoneInfo('Asia/Colombo')
NO_WINDOW = 0x08000000
NEW_CONSOLE = 0x00000010
UPLOAD_MAX = 9_500_000          # Claude in Chrome uploads at most 10 MB per file

# ---------- video types a channel can post (all vertical shorts / reels) ----------
# id: (title, slash command, how to ask for one vertical short, narrated?)
TYPES = {
    'motivation-stickman': ('Stickman motivation', 'motivation',
                            'A stickman parable short (the stickman section of the skill), 9:16, 20 to 40 seconds, music and on-screen words, no narration.', False),
    'motivation-short': ('Motivation short', 'motivation',
                         'A short motivation reel, 9:16 (--size shorts), 30 to 45 seconds, deep narrated voice am_onyx, big word-by-word text with gold keywords.', True),
    'story-short': ('Short story reel', 'short-story',
                    'A short story reel, vertical 9:16 (1080x1920), 45 to 60 seconds, painted storybook style, narrator and character voices made on this computer.', True),
    'doc-short': ('Documentary short', 'documentary',
                  'A documentary short, vertical 9:16 for Shorts and Reels, 45 to 60 seconds, calm narrator bm_george, public-domain pictures only, sources listed in the publish file.', True),
    'stick-figure': ('Stick-figure explainer', 'stick-figure', 'A stick-figure explainer reel, 9:16, 30 to 45 seconds.', True),
    'zach-d-films': ('3D cartoon explainer', 'zach-d-films', 'A 3D cartoon "what if" explainer short, 9:16, 30 to 45 seconds.', True),
    'funny-stick': ('Funny: stickman comedy skit', 'stick-figure',
                    'A stick-figure COMEDY SKIT (not an explainer), 9:16, 20 to 40 seconds: a relatable or absurd situation shown in the first second, '
                    'a fail that escalates in threes, a silent beat, a punchline in the last 2-3 s, ideally a loop ending. Cartoon sound effects, playful composed music, voice am_adam.', True),
    'funny-3d': ('Funny: 3D "what if" chaos', 'zach-d-films',
                 'A FUNNY absurd "what if" 3D cartoon short, 9:16, 25 to 40 seconds: the silly question played straight, slow-motion slapstick, '
                 'an escalating chain reaction and a twist ending. Nobody really hurt.', True),
    'funny-pov': ('Funny: relatable POV skit', 'short-story',
                  'A relatable "POV:" / "me when…" COMEDY SKIT reel, vertical 9:16 (1080x1920), 20 to 40 seconds, painted cartoon characters with funny voices made on this computer, '
                  'POV line on screen in the first second, snappy lines, a silent reaction shot, a punchline. No narrator.', True),
    'funny-animals': ('Funny: talking animal comedy', 'short-story',
                      'A TALKING ANIMAL COMEDY reel, vertical 9:16 (1080x1920), 20 to 40 seconds: animals with big human opinions (dramatic cat, clueless dog, sarcastic crow), '
                      'snappy dialogue, comic timing and a punchline that makes people rewatch. No narrator, funny voices made on this computer.', True),
    'explainroo': ('Narrated explainer short', 'explainroo',
                   'A narrated explainer SHORT, vertical 9:16 for YouTube Shorts and Reels, 40 to 60 seconds, no watermark ("watermark": false, --no-watermark).', True),
    'style-sampling': ('Series episode short', 'style-sampling', 'A vertical 9:16 short episode, 40 to 60 seconds.', True),
    'hyperframes': ('Motion-graphics short', 'hyperframes', 'A vertical 9:16 motion-graphics short, 30 to 50 seconds, with music.', False),
    'manim-composer': ('Maths and science short', 'manim-composer',
                       'A vertical 9:16 3Blue1Brown-style short, 40 to 60 seconds: plan it, then animate it with ManimCE and render it.', True),
    'kinetic-editorial-reel': ('Kinetic caption reel', 'kinetic-editorial-reel', 'A 9:16 kinetic editorial reel, 30 to 45 seconds. Choose the edit speed and assets yourself.', True),
    'graph': ('Line graph', 'graph', 'One 9:16 line-graph reel about a real, sourced number that surprises people.', False),
    'map-route': ('Map route', 'map-route', 'One map-route reel.', False),
    'breakdown': ('Exploded view', 'breakdown', 'One exploded-view reel.', False),
    'minimalistic-graphics': ('Rising steps', 'minimalistic-graphics', 'One rising-steps reel with a quiet two-line message.', False),
    'dan-koe': ('Branching line', 'dan-koe', 'One branching-line reel with a quiet two-line message.', False),
    'kurzgesagt': ('Flat space', 'kurzgesagt', 'One flat-vector space reel.', False),
    'low-poly': ('Low-poly', 'low-poly', 'One low-poly reel.', False),
    'minecraft': ('Block build', 'minecraft', 'One block-build reel.', False),
}

# posting times, US Eastern (hour, minute). Weekend mornings start earlier.
SLOTS = {1: [(12, 0)], 2: [(12, 0), (19, 0)], 3: [(10, 0), (13, 0), (19, 0)]}
WEEKEND = {1: [(10, 0)], 2: [(10, 0), (19, 0)], 3: [(10, 0), (14, 0), (19, 0)]}


# ---------- log: what the background engine did, for when something goes wrong ----------

def log(msg):
    try:
        f = APP / 'app.log'
        if f.exists() and f.stat().st_size > 2_000_000:
            f.replace(APP / 'app.old.log')
        with open(f, 'a', encoding='utf-8') as fh:
            fh.write(time.strftime('%Y-%m-%d %H:%M:%S ') + str(msg) + '\n')
    except Exception:
        pass


# ---------- channels ----------

def load_channels():
    try:
        return json.loads(CHANNELS.read_text(encoding='utf-8'))
    except Exception:
        return []


def save_channels(chs):
    CHANNELS.write_text(json.dumps(chs, indent=2, ensure_ascii=False), encoding='utf-8')


def channel(cid):
    return next((c for c in load_channels() if c['id'] == cid), None)


def save_channel(data):
    chs = load_channels()
    c = next((x for x in chs if x['id'] == data.get('id')), None)
    if not c:
        c = {'id': uuid.uuid4().hex[:8], 'history': [], 'created': time.time()}
        chs.append(c)
    for k in ('name', 'type', 'niche', 'lang', 'yt_name', 'fb_name', 'per_day', 'review', 'translate', 'youtube', 'facebook'):
        if k in data:
            c[k] = data[k]
    if c.get('type') not in TYPES:
        raise ValueError('Choose a video type.')
    if not str(c.get('name', '')).strip():
        raise ValueError('Give the channel a name.')
    c.setdefault('per_day', 2); c.setdefault('review', True); c.setdefault('translate', True)
    c.setdefault('youtube', True); c.setdefault('facebook', True); c.setdefault('lang', 'en')
    save_channels(chs)
    return c


def delete_channel(cid):
    save_channels([c for c in load_channels() if c['id'] != cid])


def slug(s):
    return re.sub(r'[^A-Za-z0-9]+', '-', str(s).lower()).strip('-')[:40] or 'channel'


# ---------- times ----------

def next_monday(today=None):
    d = today or dt.date.today()
    return d + dt.timedelta(days=(7 - d.weekday()) % 7 or 7)


def week_slots(start, per_day, days=7, seed=''):
    """posting times for a week: US Eastern, plus UTC and Sri Lanka time. A few minutes of jitter in 5-minute steps."""
    per_day = max(1, min(3, int(per_day)))
    out = []
    for i in range(days):
        day = start + dt.timedelta(days=i)
        table = WEEKEND if day.weekday() >= 5 else SLOTS
        for n, (h, m) in enumerate(table[per_day]):
            j = int(hashlib.md5(f'{seed}{day}{n}'.encode()).hexdigest(), 16) % 3 * 5   # 0, 5 or 10 minutes
            t = dt.datetime(day.year, day.month, day.day, h, m, tzinfo=ET) + dt.timedelta(minutes=j)
            out.append({'et': t.strftime('%Y-%m-%d %H:%M'), 'et_label': t.strftime('%a %b %d, %I:%M %p ET').replace(' 0', ' '),
                        'utc': t.astimezone(dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'),
                        'lk': t.astimezone(LK).strftime('%Y-%m-%d %H:%M'),
                        'lk_label': t.astimezone(LK).strftime('%a %b %d, %I:%M %p').replace(' 0', ' ') + ' Sri Lanka'})
    return out


# ---------- planning: ideas + SEO in one Claude request ----------

def claude_json(exe, prompt, model='sonnet', timeout=600):
    with tempfile.TemporaryDirectory() as tmp:
        r = subprocess.run([exe, '-p', prompt, '--model', model, '--output-format', 'json'], cwd=tmp,
                           capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=timeout,
                           creationflags=NO_WINDOW)
    out = json.loads(r.stdout) if r.stdout.strip().startswith('{') else {}
    text = out.get('result', '') if isinstance(out, dict) else ''
    if 'not logged in' in (text + r.stdout + r.stderr).lower():
        raise PermissionError('Claude Code is not signed in on this PC. Open a terminal, run "claude" and type /login.')
    m = re.search(r'[\[{].*[\]}]', text, re.S)
    if not m:
        raise ValueError('Claude did not send back a plan. ' + (text or r.stderr)[:300])
    return json.loads(m.group(0))


def plan_prompt(ch, n):
    title, _, ask, _ = TYPES[ch['type']]
    si = ch.get('lang') == 'si'
    avoid = '\n'.join('- ' + h for h in ch.get('history', [])[-60:]) or '- (nothing posted yet)'
    return f"""You plan a week of vertical short videos (YouTube Shorts and Facebook Reels) for one channel.
Channel: "{ch['name']}". Video type: {title} ({ask}). Topic of the channel: {ch.get('niche') or 'choose what fits the type'}.
Audience: {'Sri Lankan viewers; write the brief, titles, captions and hashtags in natural Sinhala, except tags which mix Sinhala and English' if si else 'the USA first, then the UK and Europe. American English.'}

Make {n} DIFFERENT videos. Vary the hook type (question, bold claim, "POV", number, mistake, story), the angle and the
emotion across the week, so no two feel like the same template (YouTube and Meta demote repetitive mass-produced content).
Every idea must be original: no film/TV/game franchises, no real brands as the subject, no living private people,
nothing a fact-checker would flag. Do not repeat or closely copy these earlier videos:
{avoid}

For each video give a JSON object with:
- "brief": everything the video maker needs, 2-4 sentences: the hook line shown in the first second, the content beat by beat, the ending line.
- "title": the YouTube title, at most 70 characters, hook first, the main search keyword in the first 40 characters, no clickbait lies, no ALL CAPS words except one for emphasis at most. Do not put hashtags in it.
- "description": 2-3 short lines that make the viewer want to watch to the end, then a line with a question to get comments, then the hashtags.
- "tags": 10-15 YouTube tags, the most searched first, mixing broad and specific phrases{', English and Sinhala' if si else ''}.
- "hashtags": 3-5 hashtags, the first one #shorts.
- "fb_caption": the Facebook Reel caption: one line hook, one line question for comments, then 3-5 hashtags. Under 220 characters.
- "thumb_text": 2-5 punchy words for the thumbnail / cover.
{'- "translations": {"de": title, "fr": title, "es": title, "pt": title} - natural titles for Germany, France, Spain/Latin America, Brazil/Portugal, same length rules.' if ch.get('translate', True) and not si else ''}

Reply with ONLY a JSON array of {n} objects."""


def plan_items(exe, ch, n, model='sonnet', avoid=()):
    c = dict(ch); c['history'] = list(ch.get('history', [])) + list(avoid)
    items = claude_json(exe, plan_prompt(c, n), model=model)
    if isinstance(items, dict):
        items = items.get('videos') or items.get('items') or list(items.values())[0]
    if isinstance(items, dict):
        items = [items]
    if len(items) < n:
        raise ValueError(f'Claude planned {len(items)} videos, {n} were needed. Try again.')
    return items[:n]


def idea_fields(ch, it):
    tags = [str(t).strip() for t in it.get('tags', []) if str(t).strip()]
    while len(', '.join(tags)) > 480:      # YouTube's 500-character tag limit
        tags.pop()
    return {'brief': it.get('brief', ''), 'title': str(it.get('title', ''))[:100],
            'description': it.get('description', ''), 'tags': tags, 'hashtags': it.get('hashtags', []),
            'fb_caption': it.get('fb_caption', ''), 'thumb_text': it.get('thumb_text', ''),
            'translations': it.get('translations', {}) if ch.get('translate', True) else {}}


def plan_week(exe, ch, start, per_day, model='sonnet'):
    slots = week_slots(start, per_day, seed=ch['id'])
    items = plan_items(exe, ch, len(slots), model)
    return [{'id': f'p{i:02d}', **sl, **idea_fields(ch, it), 'status': 'idea', 'file': None, 'upload_file': None,
             'thumb': None, 'yt': {'status': 'todo' if ch.get('youtube', True) else 'off'},
             'fb': {'status': 'todo' if ch.get('facebook', True) else 'off'}}
            for i, (sl, it) in enumerate(zip(slots, items), 1)]


# ---------- weeks on disk ----------

def weeks_root(outdir):
    return Path(outdir) / 'Weeks'


def week_dir(outdir, ch, start):
    return weeks_root(outdir) / slug(ch['name']) / str(start)


SHEET_LOCK = threading.RLock()     # reads and writes take turns: Windows can't replace a file while it is being read


def _retry(fn, tries=40):
    """Windows, antivirus or the upload agent can hold a file for a moment: try again for up to 4 seconds"""
    for i in range(tries):
        try:
            return fn()
        except (PermissionError, json.JSONDecodeError):
            if i == tries - 1:
                raise
            time.sleep(0.1)


def read_sheet(path):
    with SHEET_LOCK:
        return _retry(lambda: json.loads(Path(path).read_text(encoding='utf-8')))


def write_sheet(path, sheet):
    p = Path(path)
    tmp = p.with_suffix('.tmp')
    with SHEET_LOCK:
        _retry(lambda: tmp.write_text(json.dumps(sheet, indent=2, ensure_ascii=False), encoding='utf-8'))
        _retry(lambda: tmp.replace(p))


def update_post(sheet_path, pid, **kw):
    with SHEET_LOCK:
        s = read_sheet(sheet_path)
        for p in s['posts']:
            if p['id'] == pid:
                p.update(kw)
        write_sheet(sheet_path, s)
        return s


def list_weeks(outdir, cid=None):
    out = []
    for f in sorted(weeks_root(outdir).glob('*/*/sheet.json'), reverse=True):
        try:
            s = read_sheet(f)
        except Exception:
            continue
        if cid and s['channel']['id'] != cid:
            continue
        s['path'] = str(f)
        s['rel'] = str(f.parent.relative_to(Path(outdir))).replace('\\', '/')
        out.append(s)
    return out


def create_week(exe, outdir, cid, start, per_day, model='sonnet'):
    """starts planning in the background; the week shows as 'planning', then 'ideas' (waiting for approval)"""
    ch = channel(cid)
    if not ch:
        raise ValueError('No such channel.')
    if not exe:
        raise PermissionError('Claude Code is not installed.')
    start = dt.date.fromisoformat(start) if isinstance(start, str) and start else next_monday()
    d = week_dir(outdir, ch, start)
    if (d / 'sheet.json').exists():
        raise ValueError(f'There is already a week starting {start} for this channel. Open it below, or pick another date.')
    d.mkdir(parents=True, exist_ok=True)
    sheet = {'channel': {k: ch.get(k) for k in ('id', 'name', 'type', 'niche', 'lang', 'yt_name', 'fb_name', 'youtube', 'facebook')},
             'start': str(start), 'per_day': per_day, 'created': time.time(), 'review': bool(ch.get('review', True)),
             'state': 'planning', 'paused': False, 'approved': False, 'agent_started': None, 'model': model, 'posts': []}
    path = d / 'sheet.json'
    write_sheet(path, sheet)

    def run():
        try:
            posts = plan_week(exe, ch, start, per_day, model)
            upd = {'state': 'ideas', 'posts': posts, 'planned': time.time()}
        except Exception as e:  # noqa: BLE001
            upd = {'state': 'plan_failed', 'error': str(e)}
        with SHEET_LOCK:
            if not path.exists():          # deleted while planning
                return
            s = read_sheet(path); s.update(upd); write_sheet(path, s)

    threading.Thread(target=run, daemon=True).start()
    return sheet


def week_update(sheet_path, **kw):
    with SHEET_LOCK:
        s = read_sheet(sheet_path); s.update(kw); write_sheet(sheet_path, s)
        return s


def approve_ideas(sheet_path):
    with SHEET_LOCK:
        s = read_sheet(sheet_path)
        if s.get('state') != 'ideas':
            raise ValueError('These ideas are already approved.')
        for p in s['posts']:
            if p['status'] == 'idea':
                p['status'] = 'queued'
        s['state'] = 'making'; s['paused'] = False; s['ideas_approved'] = time.time()
        write_sheet(sheet_path, s)
    cid = s['channel']['id']
    chs = load_channels()
    for c in chs:
        if c['id'] == cid:
            c['history'] = (c.get('history', []) + [p['title'] for p in s['posts'] if p['status'] != 'skipped'])[-150:]
    save_channels(chs)
    QUEUE.kick()
    return s


def replan(exe, sheet_path, pid=None):
    """a new idea for one post, or the whole week again"""
    s = read_sheet(sheet_path)
    ch = channel(s['channel']['id']) or s['channel']
    if pid:
        others = [p['title'] for p in s['posts'] if p['id'] != pid]
        old = next(p for p in s['posts'] if p['id'] == pid)
        it = plan_items(exe, ch, 1, s.get('model', 'sonnet'), avoid=others + [old['title']])[0]
        return update_post(sheet_path, pid, **idea_fields(ch, it), status='idea')
    week_update(sheet_path, state='planning', posts=[], error=None)
    try:
        posts = plan_week(exe, ch, dt.date.fromisoformat(s['start']), s['per_day'], s.get('model', 'sonnet'))
        return week_update(sheet_path, state='ideas', posts=posts)
    except Exception as e:  # noqa: BLE001
        return week_update(sheet_path, state='plan_failed', error=str(e))


def pause_week(sheet_path, paused=True):
    s = week_update(sheet_path, paused=paused)
    if paused and QUEUE.current and Path(QUEUE.current[0]) == Path(sheet_path):
        QUEUE.stop_post(*QUEUE.current)
    if not paused:
        QUEUE.kick()
    return s


def delete_week(sheet_path):
    sheet_path = Path(sheet_path)
    week_update(sheet_path, state='deleting')      # the queue skips it from now on
    if QUEUE.current and Path(QUEUE.current[0]) == sheet_path:
        QUEUE.stop_post(*QUEUE.current)
        for _ in range(20):
            if QUEUE.proc is None:
                break
            time.sleep(0.25)
    for _ in range(10):                              # files can stay locked for a moment after a kill
        with SHEET_LOCK:
            shutil.rmtree(sheet_path.parent, ignore_errors=True)
        if not sheet_path.parent.exists():
            break
        time.sleep(0.5)
    try:
        sheet_path.parent.parent.rmdir()     # the channel folder, if now empty
    except OSError:
        pass


# ---------- making the videos: one Claude Code session per post, one at a time ----------

TOOLS = 'Bash Read Write Edit Glob Grep Skill WebSearch WebFetch TodoWrite'


def make_prompt(sheet, post, folder):
    ch = sheet['channel']
    title, skill, ask, narrated = TYPES[ch['type']]
    si = ch.get('lang') == 'si'
    lang = (' Language: all on-screen text in natural Sinhala for Sri Lankan viewers (the /sinhala rules for text). '
            'NO narration and no AI voice (Sinhala voices must be the owner\'s own): music, sound effects and on-screen words only.'
            if si else ' Language: American English.')
    return (f'/{skill} {ask}{lang}\n\nBrief: {post["brief"]}\nThumbnail text: {post["thumb_text"]}\n\n'
            'You are running unattended as part of a weekly batch: nobody will answer questions, so do not ask and do not '
            'wait for approval of plans or scripts. Make every choice yourself, sensibly, and keep going until the video is done. '
            'Work in this folder. Copyright-free only: composed music and CC0 sounds. No watermark, logo, credit or URL in the picture. '
            'Keep key text out of the app button zones (top 12%, bottom 25%, right 16%). Open on the hook in the first second.\n'
            f'Finish it with /finish for shorts with the thumbnail text above. When everything is done, copy the finished video to '
            f'exactly "{folder / "video.mp4"}" and the thumbnail to exactly "{folder / "thumb.jpg"}". '
            'If something cannot be done, write the reason to "failed.txt" in this folder and stop.')


def upload_copy(src, dst, env=None):
    """a copy under the 10 MB browser-upload limit (same picture, re-encoded only if needed)"""
    src, dst = Path(src), Path(dst)
    if src.stat().st_size <= UPLOAD_MAX:
        shutil.copyfile(src, dst)
        return dst
    ffmpeg = shutil.which('ffmpeg', path=(env or {}).get('PATH')) or 'ffmpeg'
    ffprobe = shutil.which('ffprobe', path=(env or {}).get('PATH')) or 'ffprobe'
    pr = subprocess.run([ffprobe, '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', str(src)],
                        capture_output=True, text=True, creationflags=NO_WINDOW)
    dur = float(pr.stdout.strip() or 60)
    kbps = int(UPLOAD_MAX * 8 / dur / 1000 * 0.94) - 128
    with tempfile.TemporaryDirectory() as tmp:
        log = str(Path(tmp) / 'pass')
        base = [ffmpeg, '-y', '-i', str(src), '-c:v', 'libx264', '-preset', 'slow', '-b:v', f'{kbps}k',
                '-maxrate', f'{int(kbps * 1.5)}k', '-bufsize', f'{kbps * 2}k', '-pix_fmt', 'yuv420p', '-passlogfile', log]
        subprocess.run(base + ['-pass', '1', '-an', '-f', 'mp4', 'NUL'], capture_output=True, creationflags=NO_WINDOW)
        subprocess.run(base + ['-pass', '2', '-c:a', 'aac', '-b:a', '128k', '-movflags', '+faststart', str(dst)],
                       capture_output=True, creationflags=NO_WINDOW)
    return dst


NET_WORDS = ('enotfound', "can't reach the api", 'cannot reach the api', 'econnreset', 'econnrefused', 'etimedout',
             'network', 'getaddrinfo', 'socket hang up', 'fetch failed', 'connection error', 'eai_again')


def is_network_error(text):
    t = (text or '').lower()
    return any(w in t for w in NET_WORDS)


def online(host='api.anthropic.com', port=443, timeout=5):
    import socket
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True
    except OSError:
        return False


LIMIT_WORDS = ('hit your', 'usage limit', 'limit reached', 'limit · resets', 'rate limit', 'out of extra usage',
               'weekly limit', 'session limit')
MONTHS = {m: i for i, m in enumerate(('jan', 'feb', 'mar', 'apr', 'may', 'jun', 'jul', 'aug', 'sep', 'oct', 'nov', 'dec'), 1)}


def is_limit_error(text):
    t = (text or '').lower()
    return 'limit' in t and any(w in t for w in LIMIT_WORDS)


def limit_reset(text, now=None):
    """When Claude says the usage limit resets ('resets 2:10am (Asia/Colombo)', 'resets Dec 18, 3pm'), as a time stamp.
    None when no time can be read."""
    m = re.search(r'resets\s+(?:([A-Za-z]{3})[a-z]*\s+(\d{1,2}),?\s+(?:at\s+)?)?(\d{1,2})(?::(\d{2}))?\s*([ap]m)'
                  r'(?:\s*\(([^)]+)\))?', text or '', re.I)
    if not m:
        return None
    mon, day, hh, mm, ampm, tz = m.groups()
    try:
        zone = ZoneInfo(tz.strip()) if tz else None
    except Exception:  # noqa: BLE001
        zone = None
    now_dt = dt.datetime.fromtimestamp(now or time.time(), zone) if zone else dt.datetime.fromtimestamp(now or time.time())
    h = int(hh) % 12 + (12 if ampm.lower() == 'pm' else 0)
    at = now_dt.replace(hour=h, minute=int(mm or 0), second=0, microsecond=0)
    if mon and mon.lower() in MONTHS:
        at = at.replace(month=MONTHS[mon.lower()], day=int(day))
        if at < now_dt - dt.timedelta(days=1):
            at = at.replace(year=at.year + 1)
    elif at <= now_dt:
        at += dt.timedelta(days=1)
        if (at - now_dt).total_seconds() > 6 * 3600:    # the reset time has just passed: try again soon
            return None
    return at.timestamp()


def limit_wait_until(outdir):
    """the latest time a queued video is waiting for (a Claude usage limit), or 0"""
    t = 0
    for s in list_weeks(outdir):
        for p in s['posts']:
            if p.get('status') == 'queued' and p.get('limit_until'):
                t = max(t, p['limit_until'])
    return t


def wait_online(step=30):
    """Block until the internet is back (checks every 30 s). Then wait a little more so it settles."""
    if online():
        return
    log('offline: waiting for the internet')
    while not online():
        time.sleep(step)
    log('back online')
    time.sleep(10)


class Queue:
    def __init__(self):
        self.lock = threading.Lock()
        self.thread = None
        self.current = None        # (sheet path, post id)
        self.proc = None
        self.outdir = None
        self.exe = None
        self.env = None
        self.on_ready = None       # called with the sheet path when a week has no posts left to make

    def busy(self):
        return bool(self.thread and self.thread.is_alive())

    def kick(self):
        with self.lock:
            if self.busy() or not self.outdir:
                return
            self.thread = threading.Thread(target=self.run, daemon=True)
            self.thread.start()

    def next_post(self):
        until = limit_wait_until(self.outdir)
        if until > time.time():
            self.current = None
            log(f'Claude usage limit: waiting until {dt.datetime.fromtimestamp(until):%Y-%m-%d %H:%M}')
            while time.time() < until:
                time.sleep(min(30, max(1, until - time.time())))
                until = limit_wait_until(self.outdir) or until    # a redo or a delete may change it
            log('usage limit wait over: carrying on')
        if not online():
            wait_online()
        for s in sorted(list_weeks(self.outdir), key=lambda s: (s['start'], s['created'])):
            if s.get('paused') or s.get('state', 'making') != 'making':
                continue
            for p in s['posts']:
                if p['status'] == 'queued':
                    return s['path'], p['id']
        return None

    def run(self):
        import traceback
        while True:
            nxt = None
            try:
                nxt = self.next_post()
                if not nxt:
                    self.current = None
                    return
                log(f'making {nxt[1]} of {nxt[0]}')
                self.make(*nxt)
            except Exception:  # noqa: BLE001
                log('queue error: ' + traceback.format_exc())
                self.current = None
                if nxt:
                    try:
                        update_post(nxt[0], nxt[1], status='failed', error='Reel Bench hit an error before this video started (details in ReelBench\\app.log). Press Make again.')
                    except Exception:
                        pass

    def make(self, sheet_path, pid):
        self.current = (sheet_path, pid)
        sheet = update_post(sheet_path, pid, status='making', started=time.time(), waiting=None, limit_until=None)
        post = next(p for p in sheet['posts'] if p['id'] == pid)
        folder = Path(sheet_path).parent / pid
        folder.mkdir(exist_ok=True)
        for f in ('video.mp4', 'thumb.jpg', 'failed.txt'):
            (folder / f).unlink(missing_ok=True)
        model = sheet.get('model') or 'sonnet'
        cmd = [self.exe, '-p', make_prompt(sheet, post, folder), '--model', model, '--output-format', 'stream-json',
               '--verbose', '--permission-mode', 'acceptEdits', '--allowedTools', *TOOLS.split()]
        ok = False
        try:
            with open(folder / 'log.jsonl', 'w', encoding='utf-8') as logf:
                self.proc = subprocess.Popen(cmd, cwd=str(folder), env=self.env, stdout=logf, stderr=subprocess.STDOUT,
                                             stdin=subprocess.DEVNULL, creationflags=NO_WINDOW)
                try:
                    self.proc.wait(timeout=3 * 3600)
                except subprocess.TimeoutExpired:
                    self.proc.kill()
            ok = (folder / 'video.mp4').exists()
        except Exception as e:  # noqa: BLE001
            (folder / 'failed.txt').write_text(f'Could not start Claude Code: {e}', encoding='utf-8')
        self.proc = None
        try:
            final_text(folder)
        except OSError:
            pass
        if not Path(sheet_path).exists():           # the week was deleted
            return
        sh = read_sheet(sheet_path)
        cur = next((p for p in sh['posts'] if p['id'] == pid), {})
        if cur.get('status') != 'making':          # left out or redone while it was running
            return
        if sh.get('paused') and not ok:             # paused: start this one again on resume
            update_post(sheet_path, pid, status='queued')
            return
        if ok:
            up = upload_copy(folder / 'video.mp4', folder / 'upload.mp4', self.env)
            update_post(sheet_path, pid, status='ready', file=str(folder / 'video.mp4'), upload_file=str(up),
                        thumb=str(folder / 'thumb.jpg') if (folder / 'thumb.jpg').exists() else None,
                        finished=time.time())
        else:
            why = (folder / 'failed.txt').read_text(encoding='utf-8', errors='replace')[:400] if (folder / 'failed.txt').exists() else ''
            if not why:
                tail = (folder / 'log.txt').read_text(encoding='utf-8', errors='replace')[-400:] if (folder / 'log.txt').exists() else ''
                why = 'No video was made. ' + tail.strip()
            if is_limit_error(why) and cur.get('limit_hits', 0) < 8:
                # Claude's usage limit: not this video's fault. Put it back in line and wait for the reset.
                until = (limit_reset(why) or time.time() + 1800) + 120
                at = dt.datetime.fromtimestamp(until).strftime('%I:%M %p').lstrip('0')
                log(f'{pid}: Claude usage limit, waiting until {at}')
                update_post(sheet_path, pid, status='queued', error=None, limit_until=until,
                            limit_hits=cur.get('limit_hits', 0) + 1, waiting=f'Claude usage limit: carries on at {at}')
                return
            tries = cur.get('net_retries', 0)
            if (is_network_error(why) or not online()) and tries < 3:
                update_post(sheet_path, pid, net_retries=tries + 1)
                # the internet dropped: put it back in line and wait for the connection instead of failing
                log(f'{pid}: network down, waiting to retry')
                update_post(sheet_path, pid, status='queued', error=None, waiting='Waiting for the internet to come back')
                wait_online()
                update_post(sheet_path, pid, waiting=None)
                return
            update_post(sheet_path, pid, status='failed', error=why, finished=time.time())
        s = read_sheet(sheet_path)
        if not any(p['status'] in ('queued', 'making') for p in s['posts']) and self.on_ready:
            self.on_ready(sheet_path)

    def stop_post(self, sheet_path, pid):
        if self.current and Path(self.current[0]) == Path(sheet_path) and self.current[1] == pid and self.proc:
            subprocess.run(['taskkill', '/T', '/F', '/PID', str(self.proc.pid)], capture_output=True, creationflags=NO_WINDOW)


# ---------- progress: what the Claude session making a video is doing ----------

def _short(x, n=110):
    x = re.sub(r'\s+', ' ', str(x)).strip()
    return x if len(x) <= n else x[:n - 1] + '…'


def _step(block):
    name, inp = block.get('name', ''), block.get('input') or {}
    if name == 'Bash':
        return _short(inp.get('description') or 'Running a command')
    if name == 'Skill':
        return 'Using /' + str(inp.get('skill', inp.get('command', 'a skill')))
    if name in ('Write', 'Edit'):
        return ('Writing ' if name == 'Write' else 'Editing ') + Path(str(inp.get('file_path', ''))).name
    if name == 'Read':
        return 'Looking at ' + Path(str(inp.get('file_path', ''))).name
    if name in ('Glob', 'Grep'):
        return 'Searching files'
    if name in ('WebSearch', 'WebFetch'):
        return 'Researching: ' + _short(inp.get('query') or inp.get('url', ''), 80)
    if name == 'TodoWrite':
        todo = next((t for t in inp.get('todos', []) if t.get('status') == 'in_progress'), None)
        return 'Step: ' + _short(todo.get('activeForm') or todo.get('content')) if todo else 'Planning the steps'
    return name


def progress(folder):
    """the latest step, the number of steps so far and the current plan step, read from the session's stream"""
    f = Path(folder) / 'log.jsonl'
    if not f.exists():
        return {'step': 'Starting Claude…', 'steps': 0}
    with open(f, 'rb') as fh:
        fh.seek(0, 2); size = fh.tell(); fh.seek(max(0, size - 200_000))
        lines = fh.read().decode('utf-8', 'replace').splitlines()
    steps, last, stage = 0, None, None
    for ln in lines:
        try:
            ev = json.loads(ln)
        except Exception:
            continue
        if ev.get('type') != 'assistant':
            continue
        for blk in (ev.get('message') or {}).get('content', []):
            if blk.get('type') == 'tool_use':
                steps += 1
                last = _step(blk)
                if blk.get('name') == 'TodoWrite':
                    stage = last
            elif blk.get('type') == 'text' and blk.get('text', '').strip():
                last = _short(blk['text'])
    return {'step': last or 'Starting Claude…', 'steps': steps, 'stage': stage}


def final_text(folder):
    """keep Claude's closing report as log.txt (used for failure reasons)"""
    f = Path(folder) / 'log.jsonl'
    if not f.exists():
        return
    text = ''
    for ln in f.read_text(encoding='utf-8', errors='replace').splitlines():
        try:
            ev = json.loads(ln)
        except Exception:
            continue
        if ev.get('type') == 'result':
            text = ev.get('result') or ev.get('subtype', '')
    (Path(folder) / 'log.txt').write_text(text, encoding='utf-8')


QUEUE = Queue()


def resume(outdir):
    """posts that were being made when the app closed go back in the queue"""
    for s in list_weeks(outdir):
        if s.get('state') == 'planning':
            week_update(s['path'], state='plan_failed', error='Reel Bench was closed while the week was being planned.')
        for p in s['posts']:
            if p['status'] == 'making':
                update_post(s['path'], p['id'], status='queued')
    QUEUE.kick()


def redo_failed(sheet_path):
    """put every failed video of a week back in line"""
    n = 0
    for p in read_sheet(sheet_path)['posts']:
        if p['status'] == 'failed':
            update_post(sheet_path, p['id'], status='queued', error=None, net_retries=0, limit_hits=0)
            n += 1
    QUEUE.kick()
    return {'redone': n, 'sheet': read_sheet(sheet_path)}


def set_post(sheet_path, pid, action, fields=None):
    if action == 'redo':
        QUEUE.stop_post(sheet_path, pid)
        update_post(sheet_path, pid, status='queued', error=None, net_retries=0, limit_hits=0, limit_until=None, waiting=None)
        QUEUE.kick()
    elif action == 'skip':
        QUEUE.stop_post(sheet_path, pid)
        update_post(sheet_path, pid, status='skipped')
    elif action == 'restore':
        st = read_sheet(sheet_path)
        update_post(sheet_path, pid, status='idea' if st.get('state') == 'ideas' else 'queued')
        QUEUE.kick()
    elif action == 'edit':
        allowed = {k: v for k, v in (fields or {}).items() if k in ('title', 'description', 'fb_caption', 'tags', 'brief', 'thumb_text')}
        update_post(sheet_path, pid, **allowed)
    return read_sheet(sheet_path)


# ---------- the upload agent ----------

def start_agent(exe, sheet_path, env, model=None):
    s = read_sheet(sheet_path)
    ready = [p for p in s['posts'] if p['status'] == 'ready' and ('todo' in (p['yt']['status'], p['fb']['status']))]
    if not ready:
        raise ValueError('Nothing is ready to upload in this week.')
    with SHEET_LOCK:
        s['approved'] = True
        s['agent_started'] = time.time()
        write_sheet(sheet_path, s)
    cmd = [exe, '--chrome']
    if model:
        cmd += ['--model', model]
    cmd += [f'/upload {sheet_path}']
    subprocess.Popen(cmd, cwd=str(Path(sheet_path).parent), env=env, creationflags=NEW_CONSOLE)
    return len(ready)
