"""Narration with Kokoro (kokoro-onnx, https://github.com/thewh1teagle/kokoro-onnx), on device.

Usage:
    ~/.cache/product-film/venv/bin/python narrate.py <lines.txt> <out-dir> [--voice af_heart] [--speed 1.0] [--lang en-us]

lines.txt has one line per clip: `id|text`. Each clip is written as <out-dir>/<id>.wav (48 kHz mono,
leading and trailing silence trimmed) and its length is printed, so score.py can place it on a bar.
Write brand names the way they should sound (for example "Astra H R" for astraHR).

Model files live in ~/.cache/product-film/kokoro/ (setup.sh downloads them):
    kokoro-v1.0.onnx and voices-v1.0.bin from the kokoro-onnx release "model-files-v1.0".
Good voices: af_heart (best quality), af_bella, am_michael (American); bf_emma, bm_george (British, use --lang en-gb).
"""
import argparse, os, sys, wave
import numpy as np
from scipy.signal import resample_poly

ap = argparse.ArgumentParser()
ap.add_argument('lines'); ap.add_argument('out')
ap.add_argument('--voice', default='af_heart'); ap.add_argument('--speed', type=float, default=1.0)
ap.add_argument('--lang', default='en-us')
ap.add_argument('--model-dir', default=os.path.expanduser('~/.cache/product-film/kokoro'))
a = ap.parse_args()

try:
    from kokoro_onnx import Kokoro
except ImportError:
    sys.exit('kokoro-onnx missing: run setup.sh, or ~/.cache/product-film/venv/bin/pip install kokoro-onnx')
m, v = os.path.join(a.model_dir, 'kokoro-v1.0.onnx'), os.path.join(a.model_dir, 'voices-v1.0.bin')
for f in (m, v):
    if not os.path.exists(f): sys.exit(f'missing {f}: run setup.sh to download the Kokoro model files')
k = Kokoro(m, v)
os.makedirs(a.out, exist_ok=True)

def trim(x, sr, thr=.012, pad=.04):
    idx = np.where(np.abs(x) > thr)[0]
    if not len(idx): return x
    s, e = max(0, idx[0] - int(pad * sr)), min(len(x), idx[-1] + int(pad * 2 * sr))
    return x[s:e]

for raw in open(a.lines, encoding='utf-8'):
    raw = raw.strip()
    if not raw or raw.startswith('#'): continue
    cid, text = raw.split('|', 1)
    x, sr = k.create(text.strip(), voice=a.voice, speed=a.speed, lang=a.lang)
    x = trim(np.asarray(x, dtype=float), sr)
    y = resample_poly(x, 48000, sr) if sr != 48000 else x
    y = y / (np.abs(y).max() or 1) * .9
    fade = int(.01 * 48000); y[:fade] *= np.linspace(0, 1, fade); y[-fade:] *= np.linspace(1, 0, fade)
    with wave.open(os.path.join(a.out, cid + '.wav'), 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(48000)
        w.writeframes((np.clip(y, -1, 1) * 32767).astype('<i2').tobytes())
    print(f'{cid} {len(y) / 48000:.2f}s  {text.strip()}')
