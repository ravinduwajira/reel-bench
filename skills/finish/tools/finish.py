#!/usr/bin/env python3
"""Finish a rendered video for publishing: clean, platform-loud sound, a film look, optional music under the voice,
optional 2x for YouTube, then a quality check, a check sheet with the platform's UI zones and a thumbnail.

  python finish.py <video.mp4> --for reels|shorts|tiktok|youtube [options]

  --look film|clean|none     film: light grade + soft vignette (default); clean: grade + light sharpening
  --grain N                  add film grain, 1-12 (default 0: platforms smooth it away and it makes files ~10x bigger)
  --music FILE|MOOD          add music under the voice: a file, or a mood to compose (wonder pastoral tender playful
                             tension chase sad triumph night mystery). Ducks under speech automatically.
  --music-db N               music level before ducking (default -20)
  --ambience FILE            a room tone / ambience bed, very low (-30 dB), looped
  --no-voice-clean           skip the voice clean-up (high-pass, de-ess, gentle compression)
  --upscale                  2x size (1080p -> 2160p) so YouTube streams it at higher quality; slow to encode
  --thumb "TEXT"             thumbnail headline (2-5 words); without it the thumbnail has no text
  --thumb-style title|clean  title (default): the frame with the headline over it; clean: a blurred, darkened frame
                             behind a big centred headline (use for text-led videos such as motivation)
  --thumb-at SECONDS         use this moment for the thumbnail instead of the auto-picked best frame
  --thumb-image FILE         make the thumbnail from this picture (e.g. a clean photo with no burned-in captions)
  --keep-raw / --replace     replace (default): the result takes the input's name and the original moves to _raw/
  --out PATH                 write here instead (no replacing)
  --check-only               only run the quality check and the check sheet

Writes next to the video: <name>.mp4 (finished), <name>.thumb.jpg, <name>.check.jpg, <name>.report.txt.
"""
import json, math, os, re, shutil, subprocess, sys, tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
FONT = Path.home() / '.claude' / 'kit' / 'fonts' / 'inter-tight-latin-800-normal.woff2'
SI_FONT = Path(os.environ.get('FINISH_SI_FONT') or Path.home() / 'claude-video-skills' / 'sinhala' / 'fonts' / 'NotoSansSinhala-Bold.ttf')
SINHALA = lambda s: any('඀' <= ch <= '෿' for ch in s)
FF_DIR = Path(os.environ.get('LOCALAPPDATA', '')) / 'Microsoft/WinGet/Packages/Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe/ffmpeg-9.1-full_build/bin'
if FF_DIR.exists() and str(FF_DIR) not in os.environ.get('PATH', ''):
    os.environ['PATH'] = str(FF_DIR) + os.pathsep + os.environ['PATH']

# safe zones as fractions of the frame the platform covers with its buttons and captions: top, bottom, right
PLATFORMS = {
    'reels':   {'vertical': True,  'lufs': -14, 'safe': (0.14, 0.24, 0.16), 'max': 180, 'name': 'Instagram Reels'},
    'shorts':  {'vertical': True,  'lufs': -14, 'safe': (0.12, 0.22, 0.16), 'max': 180, 'name': 'YouTube Shorts'},
    'tiktok':  {'vertical': True,  'lufs': -14, 'safe': (0.12, 0.26, 0.17), 'max': 600, 'name': 'TikTok'},
    'youtube': {'vertical': False, 'lufs': -14, 'safe': (0.0, 0.0, 0.0),    'max': None, 'name': 'YouTube'},
}
MOODS = 'wonder pastoral tender playful tension chase sad triumph night mystery'.split()


def run(cmd, **kw):
    r = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8', errors='replace', **kw)
    if r.returncode != 0:
        sys.exit(f'failed: {" ".join(map(str, cmd))[:300]}\n{r.stderr[-1500:]}')
    return r


def probe(p):
    j = json.loads(run(['ffprobe', '-v', 'error', '-show_streams', '-show_format', '-of', 'json', str(p)]).stdout)
    v = next(s for s in j['streams'] if s['codec_type'] == 'video')
    a = next((s for s in j['streams'] if s['codec_type'] == 'audio'), None)
    num, den = (v.get('avg_frame_rate') or '30/1').split('/')
    return {'w': int(v['width']), 'h': int(v['height']), 'fps': float(num) / float(den or 1),
            'dur': float(j['format']['duration']), 'audio': a is not None}


def loud_measure(src, extra=''):
    af = (extra + ',' if extra else '') + 'loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json'
    r = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', str(src), '-vn', '-af', af, '-f', 'null', '-'],
                       capture_output=True, text=True, encoding='utf-8', errors='replace')
    m = re.search(r'\{[^{}]*"input_i"[^{}]*\}', r.stderr, re.S)
    return json.loads(m.group(0)) if m else None


def opt(args, k, d=None):
    return args[args.index(k) + 1] if k in args and args.index(k) + 1 < len(args) else d


# ------------------------------------------------------------------------------------------------ sound

def build_audio(src, info, args, tmp):
    """Processed audio (before loudness) as a WAV in tmp; None when the video has no sound and nothing is added."""
    dur = info['dur']
    music = opt(args, '--music'); amb = opt(args, '--ambience')
    if music and music in MOODS:
        mf = tmp / 'music.wav'
        run(['node', str(HERE / 'compose.mjs'), '--mood', music, '--dur', f'{dur + 1:.2f}', '--seed', '7', '--out', str(mf)])
        music = str(mf)
    if not info['audio'] and not music and not amb:
        return None
    inputs, chains, mixes = ['-i', str(src)], [], []
    n = 1
    if info['audio']:
        clean = '' if '--no-voice-clean' in args else 'highpass=f=70,deesser=i=0.35,acompressor=threshold=0.1:ratio=2.5:attack=8:release=150:makeup=1.6,'
        chains.append(f'[0:a]{clean}aresample=48000,asplit=2[v][key]')
        mixes.append('[v]')
    if music:
        inputs += ['-stream_loop', '-1', '-i', music]
        mdb = float(opt(args, '--music-db', -20))
        chains.append(f'[{n}:a]aresample=48000,atrim=0:{dur:.3f},afade=t=in:d=1.2,afade=t=out:st={max(0, dur - 2.5):.3f}:d=2.5,volume={mdb}dB[m0]')
        if info['audio']:
            chains.append('[m0][key]sidechaincompress=threshold=0.025:ratio=6:attack=25:release=450:makeup=1[m]')
        else:
            chains.append('[m0]anull[m]')
        mixes.append('[m]'); n += 1
    elif info['audio']:
        chains.append('[key]anullsink')
    if amb:
        inputs += ['-stream_loop', '-1', '-i', amb]
        chains.append(f'[{n}:a]aresample=48000,atrim=0:{dur:.3f},afade=t=in:d=2,afade=t=out:st={max(0, dur - 2):.3f}:d=2,volume=-30dB[amb]')
        mixes.append('[amb]'); n += 1
    if len(mixes) > 1:
        chains.append(f'{"".join(mixes)}amix=inputs={len(mixes)}:duration=first:normalize=0[out]')
    else:
        chains.append(f'{mixes[0]}anull[out]')
    out = tmp / 'audio.wav'
    run(['ffmpeg', '-y', '-hide_banner', *inputs, '-filter_complex', ';'.join(chains), '-map', '[out]',
         '-t', f'{dur:.3f}', '-ac', '2', '-ar', '48000', str(out)])
    return out


# ------------------------------------------------------------------------------------------------ picture

def video_filter(info, args):
    look, grain = opt(args, '--look', 'film'), float(opt(args, '--grain', 0))
    f = []
    if look == 'film':
        f += ['eq=contrast=1.05:saturation=1.08:gamma=0.985', 'vignette=angle=0.42']
    elif look == 'clean':
        f += ['eq=contrast=1.03:saturation=1.05', 'unsharp=5:5:0.35']
    if '--upscale' in args:
        f.append('scale=iw*2:ih*2:flags=lanczos')
    if grain > 0:
        f.append(f'noise=alls={grain:.0f}:allf=t')
    f.append('format=yuv420p')
    return ','.join(f)


# ------------------------------------------------------------------------------------------------ checks

def frames_at(src, times, width, tmp, tag):
    out = []
    for i, t in enumerate(times):
        p = tmp / f'{tag}{i:03d}.png'
        subprocess.run(['ffmpeg', '-y', '-v', 'error', '-ss', f'{t:.3f}', '-i', str(src), '-frames:v', '1',
                        '-vf', f'scale={width}:-2', str(p)], capture_output=True)
        if p.exists(): out.append((t, p))
    return out


def check(src, plat, tmp):
    from PIL import Image, ImageDraw, ImageStat, ImageChops
    info, P = probe(src), PLATFORMS[plat]
    notes, warn = [], []
    notes.append(f"{info['w']}x{info['h']} @ {info['fps']:.2f} fps, {info['dur']:.1f} s, {'sound' if info['audio'] else 'NO SOUND'}")
    vertical = info['h'] > info['w']
    if P['vertical'] != vertical:
        warn.append(f"shape: {P['name']} wants {'9:16 vertical' if P['vertical'] else '16:9'} but this is {info['w']}x{info['h']}")
    if P['max'] and info['dur'] > P['max']:
        warn.append(f"length: {info['dur']:.0f} s is over {P['max']} s for {P['name']}")
    if info['audio']:
        m = loud_measure(src)
        if m:
            notes.append(f"loudness {float(m['input_i']):.1f} LUFS, peak {float(m['input_tp']):.1f} dBTP (target -14 / -1.5)")
            if abs(float(m['input_i']) + 14) > 1.5: warn.append(f"loudness {float(m['input_i']):.1f} LUFS, not near -14")
        r = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', str(src), '-vn', '-af', 'silencedetect=noise=-45dB:d=1.5', '-f', 'null', '-'],
                           capture_output=True, text=True, encoding='utf-8', errors='replace')
        gaps = [(float(a), float(b)) for a, b in re.findall(r'silence_end: ([\d.]+) \| silence_duration: ([\d.]+)', r.stderr)]
        gaps = [(e - d, d) for e, d in gaps if e < info['dur'] - 0.5]
        if gaps: warn.append('silent stretches (dead air): ' + ', '.join(f'{s:.1f}s for {d:.1f}s' for s, d in gaps[:6]))
    else:
        warn.append('no sound at all')
    r = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', str(src), '-an', '-vf', 'blackdetect=d=0.6:pix_th=0.08', '-f', 'null', '-'],
                       capture_output=True, text=True, encoding='utf-8', errors='replace')
    blacks = [(float(a), float(b)) for a, b in re.findall(r'black_start:([\d.]+) black_end:([\d.]+)', r.stderr)]
    blacks = [b for b in blacks if b[0] > 0.3 and b[1] < info['dur'] - 0.3]
    if blacks: warn.append('black frames in the middle: ' + ', '.join(f'{a:.1f}-{b:.1f}s' for a, b in blacks[:5]))
    # the hook: is anything moving in the first 2 seconds, and is the first frame more than a flat colour?
    hook = frames_at(src, [0.05, 0.6, 1.2, 1.9], 270, tmp, 'hook')
    if len(hook) >= 2:
        ims = [Image.open(p).convert('L') for _, p in hook]
        diffs = [ImageStat.Stat(ImageChops.difference(a, b)).mean[0] for a, b in zip(ims, ims[1:])]
        if max(diffs) < 1.5: warn.append('hook: almost nothing moves in the first 2 seconds')
        if ImageStat.Stat(ims[0]).stddev[0] < 6: warn.append('hook: the first frame is a flat colour (a black or title frame); start on the picture')
        notes.append('motion in first 2 s: ' + ' '.join(f'{d:.1f}' for d in diffs))
    # the check sheet: frames with the platform's UI zones shaded, to see captions and faces that would be covered
    n = 8
    times = [min(info['dur'] - 0.1, 0.6)] + [info['dur'] * (i + 0.5) / (n - 1) for i in range(n - 1)]
    fr = frames_at(src, times, 300 if vertical else 480, tmp, 'chk')
    if fr:
        w0, h0 = Image.open(fr[0][1]).size
        cols = 4; rows = math.ceil(len(fr) / cols); pad = 8
        sheet = Image.new('RGB', (cols * (w0 + pad) + pad, rows * (h0 + pad + 18) + pad), (24, 28, 26))
        top, bot, right = P['safe']
        for i, (t, p) in enumerate(fr):
            im = Image.open(p).convert('RGBA')
            if any(P['safe']):
                ov = Image.new('RGBA', im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
                W, H = im.size
                d.rectangle([0, 0, W, int(H * top)], fill=(255, 40, 40, 70))
                d.rectangle([0, int(H * (1 - bot)), W, H], fill=(255, 40, 40, 70))
                d.rectangle([int(W * (1 - right)), 0, W, H], fill=(255, 40, 40, 70))
                d.rectangle([0, int(H * top), int(W * (1 - right)), int(H * (1 - bot))], outline=(255, 60, 60, 255), width=2)
                im = Image.alpha_composite(im, ov)
            x, y = pad + (i % cols) * (w0 + pad), pad + (i // cols) * (h0 + pad + 18)
            sheet.paste(im.convert('RGB'), (x, y))
            ImageDraw.Draw(sheet).text((x, y + h0 + 3), f'{t:.1f}s', fill=(220, 220, 210))
        out = src.with_suffix('.check.jpg'); sheet.save(out, quality=88)
        notes.append(f'check sheet: {out}' + (' (red = covered by the app UI)' if any(P['safe']) else ''))
    return notes, warn


# ------------------------------------------------------------------------------------------------ thumbnail

def thumbnail(src, plat, text, at, tmp, style='title', image=None):
    from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageStat
    info = probe(src)
    if image: at = 0.0
    elif at is None:
        ts = [info['dur'] * (0.08 + 0.84 * i / 23) for i in range(24)]
        best, bs = None, -1
        for t, p in frames_at(src, ts, 320, tmp, 'th'):
            im = Image.open(p).convert('RGB'); g = im.convert('L')
            sharp = ImageStat.Stat(g.filter(ImageFilter.FIND_EDGES)).mean[0]
            r, gg, b = [ImageStat.Stat(c) for c in im.split()]
            rg = abs(r.mean[0] - gg.mean[0]); yb = abs((r.mean[0] + gg.mean[0]) / 2 - b.mean[0])
            colour = math.hypot(rg, yb) + 0.3 * (r.stddev[0] + gg.stddev[0] + b.stddev[0]) / 3
            light = ImageStat.Stat(g).mean[0] / 255
            score = sharp * 1.0 + colour * 0.6 - abs(light - 0.55) * 60
            if score > bs: best, bs = t, score
        at = best if best is not None else info['dur'] / 2
    big = tmp / 'thumb_src.png'
    if image: Image.open(image).convert('RGB').save(big)
    else: run(['ffmpeg', '-y', '-v', 'error', '-ss', f'{at:.3f}', '-i', str(src), '-frames:v', '1', str(big)])
    im = Image.open(big).convert('RGB')
    W, H = (1080, 1920) if PLATFORMS[plat]['vertical'] else (1280, 720)
    # cover-fit; a different shape gets a blurred fill behind the frame
    s = max(W / im.width, H / im.height)
    if abs(im.width / im.height - W / H) > 0.5:   # close shapes are cropped to fill; very different ones get a blurred fill
        bg = im.resize((int(im.width * s), int(im.height * s))).filter(ImageFilter.GaussianBlur(30))
        bg = bg.crop(((bg.width - W) // 2, (bg.height - H) // 2, (bg.width - W) // 2 + W, (bg.height - H) // 2 + H))
        f = min(W / im.width, H / im.height); fg = im.resize((int(im.width * f), int(im.height * f)), Image.LANCZOS)
        bg.paste(fg, ((W - fg.width) // 2, (H - fg.height) // 2)); im = bg
    else:
        im = im.resize((int(im.width * s), int(im.height * s)), Image.LANCZOS)
        im = im.crop(((im.width - W) // 2, (im.height - H) // 2, (im.width - W) // 2 + W, (im.height - H) // 2 + H))
    from PIL import ImageEnhance
    im = ImageEnhance.Contrast(ImageEnhance.Color(im).enhance(1.15)).enhance(1.08)
    clean = style == 'clean' and bool(text)
    if clean:
        im = ImageEnhance.Brightness(im.filter(ImageFilter.GaussianBlur(max(W, H) // 40))).enhance(0.6)
    if text:
        vertical = H > W
        words = text.upper().split()
        size = int(W * (0.13 if vertical else 0.105))
        si = SINHALA(text) and SI_FONT.exists()   # Sinhala: Noto Sans Sinhala, drawn by ffmpeg (Pillow can't join Sinhala letters)
        FF_ = SI_FONT if si else FONT
        if si: size = int(size * 0.8)
        font = ImageFont.truetype(str(FF_), size)
        maxw = W * (0.78 if si else 0.86)
        while True:
            lines, cur = [], ''
            for w_ in words:
                t2 = (cur + ' ' + w_).strip()
                if font.getlength(t2) <= maxw or not cur: cur = t2
                else: lines.append(cur); cur = w_
            lines.append(cur)
            if len(lines) <= 3 or size < 40: break
            size = int(size * 0.88); font = ImageFont.truetype(str(FF_), size)
        lh = int(size * (1.35 if si else 1.02)); block = lh * len(lines)
        # put the words where the picture is calmest; if it is busy everywhere, blur it (clean style)
        edges = im.convert('L').filter(ImageFilter.FIND_EDGES)
        def busy(y):
            box = (0, max(0, y - size // 3), W, min(H, y + block + size // 3))
            return ImageStat.Stat(edges.crop(box)).mean[0]
        spots = {'middle': (H - block) // 2}
        if vertical: spots.update(top=int(H * 0.12), bottom=H - block - int(H * 0.2))
        else: spots.update(top=int(H * 0.07), bottom=H - block - int(H * 0.08))
        if clean:
            y0 = spots['middle']
        else:
            where = min(spots, key=lambda k: busy(spots[k]) + (2 if k == 'middle' else 0))
            if busy(spots[where]) > 14:
                clean = True
                im = ImageEnhance.Brightness(im.filter(ImageFilter.GaussianBlur(max(W, H) // 40))).enhance(0.6)
                where = 'middle'
            y0 = spots[where]
        # a soft dark band behind the words so they read on any picture
        if not clean:
            c0, c1 = y0 - size, y0 + block + size // 2
            grad = Image.new('L', (1, H), 0)
            for y in range(H):
                dd = 0 if c0 <= y <= c1 else min(abs(y - c0), abs(y - c1))
                grad.putpixel((0, y), int(150 * max(0, 1 - dd / (size * 1.5))))
            im = Image.composite(Image.new('RGB', (W, H), (0, 0, 0)), im, grad.resize((W, H)))
        if si:
            im = draw_shaped(im, lines, SI_FONT, size, lh, y0)
            lines = []
        d = ImageDraw.Draw(im)
        for i, ln in enumerate(lines):
            lw = font.getlength(ln)
            x = (W - lw) / 2
            col = (255, 214, 10) if i == len(lines) - 1 and len(lines) > 1 else (255, 255, 255)
            d.text((x + 4, y0 + i * lh + 6), ln, font=font, fill=(0, 0, 0))
            d.text((x, y0 + i * lh), ln, font=font, fill=col, stroke_width=max(3, size // 14), stroke_fill=(0, 0, 0))
    out = src.with_suffix('.thumb.jpg'); im.save(out, quality=92)
    return out, at


def draw_shaped(im, lines, fontfile, size, lh, y0):
    """Draw lines with ffmpeg drawtext (HarfBuzz shaping, for Sinhala and other complex scripts)."""
    import tempfile
    from PIL import Image
    W, H = im.size
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp) / 'in.png'; im.save(base)
        esc = lambda p: str(p).replace('\\', '/').replace(':', '\\:')   # ffmpeg filter path escaping
        ff = esc(fontfile)
        filters = []
        for i, ln in enumerate(lines):
            tf = Path(tmp) / f'l{i}.txt'; tf.write_text(ln, encoding='utf-8')
            col = '0xFFD60A' if i == len(lines) - 1 and len(lines) > 1 else 'white'
            tfp = esc(tf)
            y = y0 + i * lh
            filters.append(f"drawtext=fontfile='{ff}':textfile='{tfp}':fontsize={size}:fontcolor=black@0.85:x=(w-text_w)/2+5:y={y + 7}")
            filters.append(f"drawtext=fontfile='{ff}':textfile='{tfp}':fontsize={size}:fontcolor={col}:borderw={max(3, size // 14)}:bordercolor=black:x=(w-text_w)/2:y={y}")
        out = Path(tmp) / 'out.png'
        subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', str(base), '-vf', ','.join(filters), str(out)], check=True)
        return Image.open(out).convert('RGB').copy()


# ------------------------------------------------------------------------------------------------ main

def main():
    a = sys.argv[1:]
    if not a or a[0] in ('-h', '--help'): print(__doc__); return
    src = Path(a[0]).resolve()
    if not src.exists(): sys.exit(f'no such file: {src}')
    plat = opt(a, '--for')
    if plat not in PLATFORMS:
        info0 = probe(src); plat = 'shorts' if info0['h'] > info0['w'] else 'youtube'
    tmp = Path(tempfile.mkdtemp(prefix='finish-'))
    try:
        if '--check-only' in a:
            notes, warn = check(src, plat, tmp)
        else:
            info = probe(src)
            if opt(a, '--out'):
                dst = Path(opt(a, '--out')).resolve()
            else:
                dst = src
            work = tmp / 'in.mp4'; shutil.copy2(src, work)
            audio = build_audio(work, info, a, tmp)
            vf = video_filter(info, a)
            cmd = ['ffmpeg', '-y', '-hide_banner', '-i', str(work)]
            if audio:
                m = loud_measure(audio)
                ln = ('loudnorm=I=-14:TP=-1.5:LRA=11:linear=true:' +
                      f"measured_I={m['input_i']}:measured_TP={m['input_tp']}:measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}") if m else 'loudnorm=I=-14:TP=-1.5:LRA=11'
                cmd += ['-i', str(audio), '-map', '0:v:0', '-map', '1:a:0', '-af', ln + ',aresample=48000',
                        '-c:a', 'aac', '-b:a', '192k', '-ar', '48000']
            else:
                cmd += ['-map', '0:v:0', '-an']
            up = '--upscale' in a
            cmd += ['-vf', vf, '-c:v', 'libx264', '-crf', '18', '-preset', 'veryfast' if up else 'faster', '-profile:v', 'high',
                    '-pix_fmt', 'yuv420p', '-movflags', '+faststart', '-map_metadata', '-1', str(tmp / 'out.mp4')]
            print(f'finishing for {PLATFORMS[plat]["name"]}: look={opt(a, "--look", "film")}' + (', music' if opt(a, '--music') else '')
                  + (', 2x' if up else '') + ' ...', flush=True)
            run(cmd)
            if dst == src and '--keep-raw' not in a:
                raw = src.parent / '_raw'; raw.mkdir(exist_ok=True)
                shutil.move(str(src), str(raw / src.name))
            elif dst == src:
                dst = src.with_name(src.stem + '-final.mp4')
            shutil.move(str(tmp / 'out.mp4'), str(dst))
            src = dst
            notes, warn = check(src, plat, tmp)
            notes.insert(0, f'finished: {src}')
        th, at = thumbnail(src, plat, opt(a, '--thumb'), float(opt(a, '--thumb-at')) if opt(a, '--thumb-at') else None, tmp,
                           opt(a, '--thumb-style', 'title'), opt(a, '--thumb-image'))
        notes.append(f'thumbnail: {th} (' + (f'from {opt(a, "--thumb-image")}' if opt(a, '--thumb-image') else f'frame at {at:.1f}s') + ')')
        rep = src.with_suffix('.report.txt')
        text = '\n'.join(notes) + '\n\n' + ('WARNINGS\n' + '\n'.join('- ' + w for w in warn) if warn else 'No warnings.') + '\n'
        rep.write_text(text, encoding='utf-8')
        print(text + f'report: {rep}')
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == '__main__':
    main()
