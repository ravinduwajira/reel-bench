#!/usr/bin/env python3
"""Turn an explainroo project into a Sinhala project that follows the user's own voiceover.

  python setup.py <videos/name> [--doc]          fonts, si-kit.js, video.json (recording voice, no built-in captions)
  python setup.py <videos/name> --sync <voiceover file or folder>   cut it per scene and write timing.js (runs sync.py)

--doc also copies the documentary kit, world map and the Sinhala documentary look.
"""
import json, shutil, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent           # ~/claude-video-skills/sinhala
DOC = HERE.parent / 'documentary'
sys.stdout.reconfigure(encoding='utf-8', errors='replace')


def setup(p, doc):
    (p / 'assets' / 'fonts').mkdir(parents=True, exist_ok=True)
    for f in (HERE / 'fonts').glob('*.ttf'): shutil.copy2(f, p / 'assets' / 'fonts' / f.name)
    shutil.copy2(HERE / 'fonts' / 'OFL.txt', p / 'assets' / 'fonts' / 'OFL.txt')
    shutil.copy2(HERE / 'si-kit.js', p / 'si-kit.js')
    if not (p / 'timing.js').exists():
        (p / 'timing.js').write_text('export default { scenes: {} };\n', encoding='utf-8')
    vj = p / 'video.json'
    v = json.loads(vj.read_text(encoding='utf-8')) if vj.exists() else {}
    fonts = json.loads((HERE / 'fonts.json').read_text(encoding='utf-8'))
    have = {(f.get('family'), f.get('weight')) for f in v.get('fonts', [])}
    v['fonts'] = v.get('fonts', []) + [f for f in fonts if (f['family'], f['weight']) not in have]
    v['voice'] = {'provider': 'recording', 'src': 'assets/narration/'}
    v['captions'] = False            # si-kit captions() draws Sinhala captions from timing.js
    if doc:
        for f in ('doc-kit.js',): shutil.copy2(DOC / f, p / f)
        shutil.copy2(DOC / 'data' / 'world.js', p / 'world.js')
        shutil.copy2(HERE / 'look-doc-si.json', p / 'look.json')
        v['theme'] = 'look.json'
    vj.write_text(json.dumps(v, indent=2, ensure_ascii=False), encoding='utf-8')
    print(f'{p}: Sinhala fonts, si-kit.js, recording voice' + (', documentary kit and look' if doc else ''))


def main():
    a = sys.argv[1:]
    if not a or a[0] in ('-h', '--help'): print(__doc__); return
    p = Path(a[0])
    if '--sync' in a:
        src = a[a.index('--sync') + 1]
        subprocess.run([sys.executable, str(HERE / 'tools' / 'sync.py'), src, str(p / 'script.md'), '--out', str(p), '--report'], check=True)
    else:
        setup(p, '--doc' in a)


if __name__ == '__main__':
    main()
