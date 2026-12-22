# Batch Kokoro voice lines for cinecode: kokoro_lines.py <jobs.json>
# jobs.json: [{"text", "voice", "speed", "out"}]. Writes each line as a trimmed 16-bit mono WAV at `out`.
# Runs with the kit's venv python (kokoro_onnx, soundfile, espeakng_loader).
import json, os, shutil, sys, tempfile
import numpy as np, soundfile as sf
from kokoro_onnx import Kokoro, EspeakConfig
import espeakng_loader

KIT = os.path.join(os.path.expanduser('~'), '.claude', 'kit')
data = espeakng_loader.get_data_path()
if len(data) > 100:   # espeak-ng fails on long data paths
    short = os.path.join(tempfile.gettempdir(), 'kokoro-espeak-ng-data')
    if not os.path.exists(os.path.join(short, 'phontab')):
        shutil.rmtree(short, ignore_errors=True); shutil.copytree(data, short)
    data = short
k = Kokoro(os.path.join(KIT, 'models', 'kokoro-v1.0.onnx'), os.path.join(KIT, 'models', 'voices-v1.0.bin'),
           espeak_config=EspeakConfig(lib_path=espeakng_loader.get_library_path(), data_path=data))

jobs = json.load(open(sys.argv[1], encoding='utf-8'))
for i, j in enumerate(jobs):
    v = j['voice']
    samples, sr = k.create(j['text'], voice=v, speed=float(j.get('speed', 1.0)), lang='en-gb' if v.startswith('b') else 'en-us')
    idx = np.where(np.abs(samples) > 0.01)[0]
    if len(idx):
        samples = samples[max(0, idx[0] - int(0.03 * sr)): idx[-1] + int(0.08 * sr)]
    os.makedirs(os.path.dirname(j['out']), exist_ok=True)
    sf.write(j['out'], samples, sr, subtype='PCM_16')
    print(f'{i + 1}/{len(jobs)} {v} {len(samples) / sr:.2f}s  {j["text"][:60]}', flush=True)
