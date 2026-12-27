"""Signal toolbox for every sound of the game: 48 kHz float arrays, mono (n,) or stereo (n,2).

Loops are made periodic by construction: noise comes from an inverse FFT of the whole loop, linear filters run as
circular filters, events wrap around the end. So a loop has no seam at all instead of a hidden one.
"""
import math, zlib
import numpy as np
from numba import njit
from scipy import signal as sg
from scipy.ndimage import minimum_filter1d, uniform_filter1d

SR = 48000


def rng(*key): return np.random.default_rng(zlib.crc32(repr(key).encode()))
def db(x): return 10.0 ** (np.asarray(x) / 20.0)
def todb(x): return 20 * np.log10(np.maximum(np.abs(x), 1e-9))
def N(sec): return int(round(sec * SR))
def tt(n): return np.arange(n) / SR
def silence(sec, ch=1): return np.zeros(N(sec) if ch == 1 else (N(sec), ch))
def rms(x): return float(np.sqrt(np.mean(np.square(x)) + 1e-20))
def unit(x, r=1.0): return x * (r / rms(x))
def peakn(x, p=1.0): return x * (p / max(1e-9, float(np.max(np.abs(x)))))
def mix(*parts):
    """mix((signal, gain), ...) of different lengths."""
    n = max(len(p[0]) for p in parts); st = any(p[0].ndim == 2 for p in parts); y = np.zeros((n, 2) if st else n)
    for x, g in parts: y[:len(x)] += (x[:, None] if st and x.ndim == 1 else x) * g
    return y


# ---------- filters
def _sos(kind, f, n): return sg.butter(n, np.clip(f, 5, SR * 0.49) if np.isscalar(f) else [max(5, f[0]), min(SR * 0.49, f[1])], kind, fs=SR, output='sos')
def lp(x, f, n=2): return sg.sosfilt(_sos('low', f, n), x, axis=0)
def hp(x, f, n=2): return sg.sosfilt(_sos('high', f, n), x, axis=0)
def bp(x, lo, hi, n=2): return sg.sosfilt(_sos('band', (lo, hi), n), x, axis=0)
def _rbj(kind, f, q, g):
    A = 10 ** (g / 40); w = 2 * math.pi * f / SR; c, s = math.cos(w), math.sin(w); al = s / (2 * q); r = 2 * math.sqrt(A) * al
    if kind == 'peak': b = [1 + al * A, -2 * c, 1 - al * A]; a = [1 + al / A, -2 * c, 1 - al / A]
    elif kind == 'low': b = [A * ((A + 1) - (A - 1) * c + r), 2 * A * ((A - 1) - (A + 1) * c), A * ((A + 1) - (A - 1) * c - r)]; a = [(A + 1) + (A - 1) * c + r, -2 * ((A - 1) + (A + 1) * c), (A + 1) + (A - 1) * c - r]
    else: b = [A * ((A + 1) + (A - 1) * c + r), -2 * A * ((A - 1) + (A + 1) * c), A * ((A + 1) + (A - 1) * c - r)]; a = [(A + 1) - (A - 1) * c + r, 2 * ((A - 1) - (A + 1) * c), (A + 1) - (A - 1) * c - r]
    return np.array(b) / a[0], np.array(a) / a[0]
def eq(x, *bands):
    """eq(x, ('peak', f, q, dB), ('low', f, q, dB), ('high', f, q, dB))"""
    for k, f, q, g in bands: b, a = _rbj(k, f, q, g); x = sg.lfilter(b, a, x, axis=0)
    return x
def cyc(fn, x):
    """Run a filter on a loop until it is in its steady state, so the result loops as well."""
    k = max(1, int(np.ceil(0.5 * SR / len(x)))); y = fn(np.concatenate([x] * (k + 1))); return y[k * len(x):]


@njit(cache=True, fastmath=True)
def _svf(x, fc, q, mode):
    y = np.empty_like(x); a = b = 0.0
    for i in range(len(x)):
        g = math.tan(math.pi * min(fc[i], 0.45 * SR) / SR); k = 1.0 / q[i]; a1 = 1.0 / (1.0 + g * (g + k)); a2 = g * a1; a3 = g * a2
        v3 = x[i] - b; v1 = a1 * a + a2 * v3; v2 = b + a2 * a + a3 * v3; a = 2 * v1 - a; b = 2 * v2 - b
        y[i] = v2 if mode == 0 else (v1 * k if mode == 1 else (x[i] - k * v1 - v2))
    return y
def svf(x, fc, q=0.707, mode='lp'):
    """Filter whose cutoff and resonance may move every sample (arrays or numbers)."""
    fc = np.broadcast_to(np.asarray(fc, float), (len(x),)).copy(); q = np.broadcast_to(np.asarray(q, float), (len(x),)).copy(); m = {'lp': 0, 'bp': 1, 'hp': 2}[mode]
    if x.ndim == 2: return np.stack([_svf(x[:, c].copy(), fc, q, m) for c in range(x.shape[1])], 1)
    return _svf(np.ascontiguousarray(x), fc, q, m)


@njit(cache=True, fastmath=True)
def _modes(x, f, t60, a, n):
    y = np.zeros(n)
    for m in range(len(f)):
        r = 10.0 ** (-3.0 / (t60[m] * SR)); w = 2 * math.pi * f[m] / SR; c1 = 2 * r * math.cos(w); c2 = -r * r; g = a[m] * math.sin(w); y1 = y2 = 0.0
        for i in range(n):
            v = c1 * y1 + c2 * y2 + (g * x[i] if i < len(x) else 0.0); y2 = y1; y1 = v; y[i] += v
    return y
def modes(x, f, t60, a, n=None):
    """Bank of damped resonators (a struck body): frequencies, seconds to -60 dB, amplitudes."""
    f = np.asarray(f, float); keep = f < SR * 0.46
    return _modes(np.ascontiguousarray(x, float), f[keep], np.broadcast_to(np.asarray(t60, float), f.shape)[keep].copy(), np.broadcast_to(np.asarray(a, float), f.shape)[keep].copy(), n or len(x))


# ---------- noise and slow movement (all periodic over n samples)
def spectrum(n, pts):
    f = np.log2(np.maximum(np.fft.rfftfreq(n, 1 / SR), 1.0)); p = np.array(pts, float); x, y = np.log2(p[:, 0]), p[:, 1]; g = np.interp(f, x, y)
    last = min(-6.0, (y[-1] - y[-2]) / (x[-1] - x[-2])); return db(g + np.maximum(0, f - x[-1]) * last)                      # beyond the last point the fall goes on, no hiss shelf
def noise(n, pts, *key, ch=1):
    """Gaussian noise with a drawn spectrum: pts = [(Hz, dB), ...] per root Hz, straight lines on a log axis. RMS 1."""
    r = rng('noise', *key); m = spectrum(n, pts); out = []
    for _ in range(ch):
        z = (r.normal(size=len(m)) + 1j * r.normal(size=len(m))) * m; z[0] = 0; out.append(unit(np.fft.irfft(z, n)))
    return out[0] if ch == 1 else np.stack(out, 1)
def white(n, *key): return rng('white', *key).normal(size=n)
def drift(n, rate, *key):
    """Slow random movement with about `rate` changes a second, periodic, mean 0, deviation 1."""
    k = max(2, int(round(n / SR * rate))); f = np.arange(n // 2 + 1); r = rng('drift', *key)
    z = np.zeros(n // 2 + 1, complex); top = min(len(z), 3 * k + 2); z[1:top] = (r.normal(size=top - 1) + 1j * r.normal(size=top - 1)) * np.exp(-0.5 * (f[1:top] / k) ** 2)
    x = np.fft.irfft(z, n); return x / max(1e-9, x.std())
def cycles(n, hz):
    """Phase (in turns) of an oscillator that ends exactly where it began. hz may be an array of the moment frequency."""
    p = np.cumsum(np.broadcast_to(np.asarray(hz, float), (n,))) / SR; return p * (max(1, round(p[-1])) / p[-1])


# ---------- events
def add(buf, x, pos, gain=1.0, wrap=False):
    pos = int(pos); n = len(buf)
    if wrap:
        pos %= n; i = 0
        while i < len(x): k = min(len(x) - i, n - pos); buf[pos:pos + k] += x[i:i + k] * gain; i += k; pos = 0
        return buf
    if pos < 0: x = x[-pos:]; pos = 0
    k = min(len(x), n - pos)
    if k > 0: buf[pos:pos + k] += x[:k] * gain
    return buf
def env(n, *pts, curve=1.0):
    """Envelope through (seconds, level) points; curve > 1 makes falls quicker at first."""
    p = np.array(pts, float); y = np.interp(tt(n), p[:, 0], p[:, 1]); return y ** curve if curve != 1 else y
def decay(n, t60, attack=0.0):
    t = tt(n); y = 10.0 ** (-3 * t / t60); return y * np.minimum(1, t / attack) if attack > 0 else y
def fade(x, a=0.002, b=0.01):
    x = x.copy(); i, o = max(1, N(a)), max(1, N(b)); w = 0.5 - 0.5 * np.cos(np.pi * np.arange(i) / i); v = 0.5 + 0.5 * np.cos(np.pi * np.arange(1, o + 1) / o)
    x[:i] *= w[:, None] if x.ndim == 2 else w; x[-o:] *= v[:, None] if x.ndim == 2 else v; return x
def pulse(sec, *key): n = max(3, N(sec)); return np.sin(np.pi * np.arange(n) / n) ** 2
def pan(x, p):
    """Mono to stereo, p -1 left .. 1 right, equal power."""
    a = (np.asarray(p) + 1) * np.pi / 4; return np.stack([x * np.cos(a), x * np.sin(a)], 1) * 1.2
def at(x, f):
    """Read a signal at another speed: f 2 is an octave up."""
    n = int(len(x) / f); i = np.arange(n) * f; k = np.arange(len(x)); return np.interp(i, k, x) if x.ndim == 1 else np.stack([np.interp(i, k, x[:, c]) for c in range(2)], 1)


# ---------- rooms
def room(rt, *key, size=1.0, bright=0.45, pre=0.0, width=1.0, early=(), ch=2):
    """Impulse response of a space: noise that dies faster at high frequencies. rt = seconds to -60 dB at 500 Hz."""
    n = N(rt * 1.25 + 0.05); y = np.zeros((n, ch)); r = rng('room', *key); edges = [90, 180, 355, 710, 1400, 2800, 5600, 11200]
    for i, f in enumerate(edges):
        t60 = rt * (1.15 if f < 300 else 1.0 if f < 1000 else max(0.12, bright ** (math.log2(f / 700))))
        b = r.normal(size=(n, ch)); b = sg.sosfilt(_sos('band', (f / 1.41, min(20000, f * 1.41)), 2), b, axis=0); y += b * decay(n, t60)[:, None] * (1.0 if f < 6000 else 0.7)
    rise = np.minimum(1, tt(n) / (0.012 * size + 1e-4)) ** 1.5; y *= rise[:, None]
    if ch == 2: m = y.mean(1, keepdims=True); y = m + (y - m) * width
    y /= np.sqrt(np.sum(y ** 2) / ch)
    for ms, g, p in early: i = N(ms / 1000 * size); y[i:i + 1] += g * (np.array([[1 - max(0, p), 1 + min(0, p)]]) if ch == 2 else 1)
    return np.concatenate([np.zeros((N(pre), ch)), y]) if pre else y
def conv(x, ir, loop=False):
    if ir.ndim == 2 and x.ndim == 1: x = np.stack([x, x], 1)
    if ir.ndim == 1 and x.ndim == 2: ir = ir[:, None]
    if loop:
        n = len(x); w = np.zeros((n,) + ir.shape[1:]); [w.__iadd__(np.pad(ir[i:i + n], [(0, n - len(ir[i:i + n]))] + [(0, 0)] * (ir.ndim - 1))) for i in range(0, len(ir), n)]
        return np.fft.irfft(np.fft.rfft(x, axis=0) * np.fft.rfft(w, axis=0), n, axis=0)
    return sg.fftconvolve(x, ir, axes=0)
def wet(x, ir, g, loop=False):
    y = conv(x, ir, loop) * g; y[:len(x)] += x if x.ndim == y.ndim else x[:, None]; return y


# ---------- dynamics
def sat(x, drive=1.0, bias=0.0):
    """Soft saturation, four times oversampled so that it does not fold back."""
    u = sg.resample_poly(x, 4, 1, axis=0); return sg.resample_poly(np.tanh(u * drive + bias) - math.tanh(bias), 1, 4, axis=0)[:len(x)] / max(1e-6, math.tanh(drive) if drive > 1 else drive)
@njit(cache=True, fastmath=True)
def _follow(x, a, r):
    y = np.empty_like(x); e = 0.0
    for i in range(len(x)): e = x[i] + (e - x[i]) * (a if x[i] > e else r); y[i] = e
    return y
def follow(x, attack, release):
    m = np.abs(x) if x.ndim == 1 else np.max(np.abs(x), 1); return _follow(np.ascontiguousarray(m), math.exp(-1 / (attack * SR)), math.exp(-1 / (release * SR)))
def comp(x, thresh, ratio, attack=0.01, release=0.15, key=None, knee=6.0, makeup=0.0):
    e = todb(follow(x if key is None else key, attack, release)) - thresh; o = np.where(e <= -knee / 2, 0, np.where(e >= knee / 2, e, (e + knee / 2) ** 2 / (2 * knee)))
    g = db(-o * (1 - 1 / ratio) + makeup); return x * (g[:, None] if x.ndim == 2 else g)
def limit(x, ceiling=-1.0, look=0.004, release=0.08):
    """Look-ahead limiter: the gain is already down when the peak arrives."""
    c = db(ceiling); m = np.abs(x) if x.ndim == 1 else np.max(np.abs(x), 1); w = N(look); g = np.minimum(1, c / np.maximum(m, 1e-9))
    g = minimum_filter1d(g, 2 * w + 1); g = 1 - _follow(1 - g, 0.0, math.exp(-1 / (release * SR))); g = uniform_filter1d(g, w); return np.clip(x * (g[:, None] if x.ndim == 2 else g), -c, c)


# ---------- measuring
def kweight(x):
    x = sg.lfilter([1.53512485958697, -2.69169618940638, 1.19839281085285], [1, -1.69065929318241, 0.73248077421585], x, axis=0)
    return sg.lfilter([1, -2, 1], [1, -1.99004745483398, 0.99007225036621], x, axis=0)
def _blocks(x, win):
    p = kweight(np.concatenate([x, np.zeros((N(win),) + x.shape[1:])]) if len(x) < N(win) * 1.5 else x) ** 2; p = p if p.ndim == 1 else p.sum(1)
    c = np.concatenate([[0], np.cumsum(p)]); w = N(win); s = np.arange(0, len(p) - w + 1, max(1, w // 4)); return np.maximum(1e-12, (c[s + w] - c[s]) / w)
def lufs(x):
    """Integrated loudness, ITU-R BS.1770-4 with gating."""
    b = _blocks(x, 0.4); l = -0.691 + 10 * np.log10(b); k = b[l > -70]
    if not len(k): return -70.0
    g = -0.691 + 10 * np.log10(k.mean()) - 10; return float(-0.691 + 10 * np.log10(k[-0.691 + 10 * np.log10(k) > g].mean()))
def loudmax(x, win=0.4): return float(-0.691 + 10 * np.log10(_blocks(x, win).max()))
def bands(x, lo=31.5):
    """Third-octave levels in dB (relative to full scale), the usual way to compare with measured noise."""
    m = x if x.ndim == 1 else x.mean(1); f, p = sg.welch(m, SR, nperseg=min(len(m), 16384)); c = lo * 2 ** (np.arange(28) / 3); c = c[c < 20000]
    return c, np.array([10 * np.log10(np.sum(p[(f >= q / 1.1225) & (f < q * 1.1225)]) * (f[1] - f[0]) + 1e-14) for q in c])
def seam(x):
    """How odd the loop point is: the kink exactly there against the usual ones and against its near neighbours, so that a note
    or a firing pulse that simply begins at the loop point does not count as a click (1 = like anywhere else)."""
    m = x if x.ndim == 1 else x[:, 0]; k = min(24000, len(m) // 2 - 1); c = np.tile(m, 2) if len(m) < 60000 else np.concatenate([m[-30000:], m[:30000]]); mid = len(m) if len(m) < 60000 else 30000
    h = np.abs(hp(c, 6000, 4)); e = np.abs(np.diff(c, 2)); out = 0.0
    for q, a, b in ((e, mid - 4, mid + 2), (h, mid - 2, mid + 20)): out = max(out, q[a:b].max() / max(np.percentile(q[mid - k:mid + k], 99.96), 0.7 * q[b + 10:b + 130].max(), 1e-7))
    return float(out)


# ---------- files
def save(path, x):
    from scipy.io import wavfile
    d = rng('dither', len(x)).random((2,) + x.shape); y = np.clip(np.round(x * 32767 + d[0] - d[1]), -32768, 32767).astype(np.int16); wavfile.write(path, SR, y)
def load(path):
    from scipy.io import wavfile
    r, x = wavfile.read(path); return x.astype(float) / 32768
