"""Measure what the game really played: recordings of the AudioPlaces test (Saved/BouncedWavFiles/audio_*.wav).
usage: listen.py [out.png]"""
import glob, os, sys
import numpy as np
import dsp as d, look
from scipy.io import wavfile

D = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'Saved', 'BouncedWavFiles'); items = []
for p in sorted(glob.glob(os.path.join(D, 'audio_*.wav'))):
    r, x = wavfile.read(p); x = x.astype(float) / (32768 if x.dtype == np.int16 else 2 ** 31 if x.dtype == np.int32 else 1); x = x[:, :2] if x.ndim == 2 else x; name = os.path.basename(p)[6:-4]
    if not len(x) or np.abs(x).max() < 1e-6: print(name, 'SILENT'); continue
    m = x.mean(1) if x.ndim == 2 else x; e = np.abs(np.diff(m, 2)); w = 480; k = len(e) // w; b = e[:k * w].reshape(k, w); clicks = int(np.sum(b.max(1) > 14 * np.sqrt((b ** 2).mean(1)))); c, q = d.bands(x); holes = np.sqrt((m[:len(m) // 960 * 960].reshape(-1, 960) ** 2).mean(1))
    if name.startswith('level_'):                                                              # AudioLevels: does the loudness of the table arrive?
        import json; T = {s['name']: s for s in json.load(open(os.path.join(D, '..', '..', 'Content', 'Data', 'sounds.json'), encoding='utf8'))['sounds']}; import bank; B = {b['name']: b for b in bank.BANK}
        no, rest = name[6:].split('_', 1); snd, dist, mode = rest.rsplit('_', 2); b = B[snd]; F = bank.FALLOFF[b['fall']]; m0 = float(dist[:-1]); want = b['level'] + (0 if not F or m0 <= F[0] else 20 * 0.92 * np.log10(F[0] / m0)); got = d.lufs(x) if b['loop'] else d.loudmax(x)
        if mode == '4':                                                                   # across the loop point: a hole or a tick there would be the codec's fault
            m = x.mean(1); q = np.sqrt((m[:len(m) // 240 * 240].reshape(-1, 240) ** 2).mean(1)); e = np.abs(np.diff(m, 2)); s0 = int(0.55 * d.SR); w = slice(s0, s0 + int(0.6 * d.SR)); print(f"{no} {snd:18s} loop point: quietest 5 ms {d.todb(q[w.start // 240:w.stop // 240].min() / np.median(q)):+.1f} dB against the median ({d.todb(np.r_[q[:w.start // 240], q[w.stop // 240:]].min() / np.median(q)):+.1f} elsewhere), sharpest kink {e[w].max() / max(1e-9, np.r_[e[:w.start], e[w.stop:]].max()):.2f} of the sharpest elsewhere"); continue
        print(f"{no} {snd:18s} {dist:>5s} mode {mode}  wanted {want:6.1f}  heard {got:6.1f}  difference {got - want:+5.1f} LU   L/R {d.todb(d.rms(x[:,0]))-d.todb(d.rms(x[:,1])):+.1f} dB"); continue
    print(f"{name:12s} {len(x)/r:5.1f}s {r} Hz  {d.lufs(x):6.1f} LUFS  peak {d.todb(np.abs(x).max()):5.1f}  at the limit {100*np.mean(np.abs(x)>0.74):.2f}%  suspicious ticks {clicks}  silent 20 ms blocks {int(np.sum(holes < 1e-5))}  L/R {d.todb(d.rms(x[:,0]))-d.todb(d.rms(x[:,1])):+.1f} dB\n             bands " + ' '.join('%4.0f' % v for v in (q - q.max())[1::2])); items.append((name, d.peakn(x, 0.8)))
if len(sys.argv) > 1 and items: look.sheet(sys.argv[1], items, 3)
