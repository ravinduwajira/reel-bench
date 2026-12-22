#!/usr/bin/env python3
"""Build a stickman parable video from a folder holding story.js.

  python build.py <folder>                 picture + composed music + CC0 sound effects -> <folder>/<name>.mp4
  python build.py <folder> --stills 2,8,14 just stills (stills/), to check frames before a full render
  python build.py <folder> --audio-only    remix the sound, keep the last picture
  python build.py <folder> --voice take.wav   add the user's own voiceover (music ducks under it)

Music is composed by code (finish/tools/audio.py music), sound effects come from the CC0 library, so the result is
copyright-free. Run /finish on the MP4 afterwards.
"""
import argparse, glob, json, os, shutil, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
PY = sys.executable
AUDIO = Path.home() / 'claude-video-skills' / 'finish' / 'tools' / 'audio.py'
LIB = Path.home() / 'claude-video-skills' / 'library' / 'sfx'
NODE_PATH = str(Path.home() / 'claude-animation-skills' / 'kit' / 'node_modules')


def ffmpeg():
    f = shutil.which('ffmpeg')
    if f: return f
    hits = glob.glob(str(Path.home() / 'AppData/Local/Microsoft/WinGet/Packages/Gyan.FFmpeg*/*/bin/ffmpeg.exe'))
    if hits: return hits[0]
    sys.exit('ffmpeg not found')


def node(args, cwd):
    env = dict(os.environ, NODE_PATH=NODE_PATH)
    env['PATH'] = str(Path(ffmpeg()).parent) + os.pathsep + env.get('PATH', '')
    r = subprocess.run(['node', str(HERE / 'render.js'), *args], cwd=cwd, env=env)
    if r.returncode: sys.exit('render failed')


def sfx_file(name):
    files = sorted(glob.glob(str(LIB / name / '*.mp3')) + glob.glob(str(LIB / name / '*.wav')) + glob.glob(str(LIB / name / '*.ogg')))
    if files: return files[0]
    subprocess.run([PY, str(AUDIO), 'find', name.replace('-', ' '), '--kind', 'sfx', '--n', '1'], capture_output=True)
    files = sorted(glob.glob(str(LIB / name / '*.*')))
    return files[0] if files else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('folder'); ap.add_argument('--stills'); ap.add_argument('--audio-only', action='store_true')
    ap.add_argument('--voice'); ap.add_argument('--music', help='your own licensed music file instead of composed music')
    a = ap.parse_args()
    d = Path(a.folder).resolve(); name = d.name; b = d / 'build'; b.mkdir(exist_ok=True)
    if not (d / 'story.js').exists(): sys.exit(f'no story.js in {d}')
    if a.stills:
        node(['stills', a.stills], d); print('stills in', d / 'stills'); return
    FF = ffmpeg()
    node(['events'], d)
    ev = json.loads((b / 'events.json').read_text(encoding='utf-8'))
    dur = ev['duration']; m = ev.get('music') or {}

    # music: composed for this video (or the user's own licensed file)
    music = b / 'music.wav'
    if a.music: subprocess.run([FF, '-v', 'error', '-y', '-i', a.music, '-t', f'{dur}', str(music)], check=True)
    else:
        subprocess.run([PY, str(AUDIO), 'music', '--mood', m.get('mood', 'tension'), '--dur', f'{dur + 1:.1f}',
                        '--seed', str(m.get('seed', 1)), '--intensity', str(m.get('intensity', .7)), '--out', str(music)], check=True)

    # sound effects at the engine's cues
    inputs, filt, labels = ['-i', str(music)], [], []
    vol = m.get('volume', .55 if not a.voice else .3)
    filt.append(f'[0:a]volume={vol},afade=t=out:st={max(0, dur - 1.2):.2f}:d=1.2[m]'); labels.append('[m]')
    n = 1
    for e in ev['events']:
        f = sfx_file(e['sfx'])
        if not f: print('  no sound for', e['sfx']); continue
        inputs += ['-i', f]; ms = int(e['at'] * 1000)
        filt.append(f'[{n}:a]atrim=0:2.5,volume={e["gain"]},adelay={ms}|{ms}[s{n}]'); labels.append(f'[s{n}]'); n += 1
    if a.voice:
        inputs += ['-i', a.voice]; filt.append(f'[{n}:a]volume=1.0[v]'); labels.append('[v]')
    filt.append(f'{"".join(labels)}amix=inputs={len(labels)}:normalize=0:duration=first,atrim=0:{dur:.2f}[out]')
    subprocess.run([FF, '-v', 'error', '-y', *inputs, '-filter_complex', ';'.join(filt), '-map', '[out]', '-ar', '48000', '-ac', '2', str(b / 'mix.wav')], check=True)

    silent = b / 'silent.mp4'
    if not (a.audio_only and silent.exists()): node(['video', 'build/silent.mp4'], d)
    node(['thumb'], d)
    out = d / f'{name}.mp4'
    subprocess.run([FF, '-v', 'error', '-y', '-i', str(silent), '-i', str(b / 'mix.wav'), '-map', '0:v', '-map', '1:a', '-c:v', 'copy',
                    '-af', 'alimiter=limit=0.85,loudnorm=I=-14:TP=-1.5:LRA=9', '-c:a', 'aac', '-b:a', '192k', '-shortest',
                    '-movflags', '+faststart', str(out)], check=True)
    used = sorted({sfx_file(e['sfx']) for e in ev['events']} - {None})
    (b / 'sounds-used.txt').write_text('\n'.join(used), encoding='utf-8')
    print('done:', out, f'({dur:.1f} s)')
    print('next: finish.py', out.name, '--for shorts --thumb "2-5 WORDS" --thumb-image build/thumb.jpg')


if __name__ == '__main__':
    main()
