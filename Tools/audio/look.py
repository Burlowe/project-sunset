"""Pictures of sounds, because nobody listens while we build: spectrogram, waveform, third-octave bars.
usage: look.py out.png name [name...]      (names from SourceArt/Audio/_raw, or paths of wav files)
"""
import os, sys
import numpy as np, matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import dsp as d

RAW = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'SourceArt', 'Audio', '_raw')


def picture(m, fmin=30.0, fmax=20000.0, rows=220, width=560, span=85.0):
    """Log-frequency spectrogram in dB below the loudest spot. Long windows for the lows, short ones for the highs."""
    c = fmin * (fmax / fmin) ** (np.arange(rows) / (rows - 1)); out = np.full((rows, width), -200.0); pos = np.linspace(0, len(m) - 1, width).astype(int)
    for nf, lo, hi in ((8192 if len(m) > 40000 else 4096, 0, 250), (2048, 250, 1500), (512, 1500, 1e9)):
        p = np.pad(m, nf); w = np.hanning(nf); S = np.empty((width, nf // 2 + 1))
        for i in range(0, width, 64): idx = pos[i:i + 64, None] + nf // 2 + np.arange(nf)[None]; S[i:i + 64] = np.abs(np.fft.rfft(p[idx] * w, axis=1)) * 2 / w.sum()
        k = (c >= lo) & (c < hi); f = c[k] * nf / d.SR; b = np.minimum(f.astype(int), nf // 2 - 1); r = np.maximum(1, (f * (2 ** (1 / 12) - 1)).astype(int)); L = S ** 2; cs = np.concatenate([np.zeros((width, 1)), np.cumsum(L, 1)], 1)
        out[k] = 10 * np.log10(np.maximum(1e-20, cs[:, np.minimum(b + r, nf // 2 + 1)] - cs[:, b])).T
    return np.maximum(out - out.max(), -span), c


def sheet(out, items, cols=4):
    rows = -(-len(items) // cols); fig = plt.figure(figsize=(cols * 5, rows * 3.5)); gs = fig.add_gridspec(rows * 2, cols, height_ratios=[4, 1] * rows, hspace=0.3, wspace=0.1, left=0.03, right=0.99, top=0.98, bottom=0.02)
    for i, (name, x) in enumerate(items):
        m = x if x.ndim == 1 else x.mean(1); r, c = divmod(i, cols); a = fig.add_subplot(gs[r * 2, c]); P, fr = picture(m); a.imshow(P, origin='lower', aspect='auto', cmap='magma', extent=[0, len(m) / d.SR, 0, 1])
        t = [50, 100, 200, 500, 1000, 2000, 5000, 10000]; a.set_yticks(np.log(np.array(t) / fr[0]) / np.log(fr[-1] / fr[0]), ['50', '100', '200', '500', '1k', '2k', '5k', '10k'], fontsize=6); a.tick_params(axis='x', labelsize=6)
        a.set_title(f'{name}  {len(x)/d.SR:.2f}s  {d.lufs(x):.0f} LUFS  pk {d.todb(np.abs(x).max()):.1f}', fontsize=8); b = fig.add_subplot(gs[r * 2 + 1, c]); k = max(1, len(m) // 1200); e = m[:len(m) // k * k].reshape(-1, k); q = np.abs(m).max() + 1e-9
        b.fill_between(np.arange(len(e)), e.min(1) / q, e.max(1) / q, lw=0, step='mid'); b.set_xlim(0, len(e)); b.set_ylim(-1, 1); b.axis('off')
    fig.savefig(out, dpi=75); plt.close(fig)


if __name__ == '__main__':
    sheet(sys.argv[1], [(os.path.basename(n).replace('.wav', ''), d.load(n if n.endswith('.wav') else os.path.join(RAW, n + '.wav'))) for n in sys.argv[2:]])
