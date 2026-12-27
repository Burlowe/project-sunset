"""Engine loops cut from one long pull and one long coast down of a car (takes of clips.py, run r11): every step comes from the same car and the same microphone.
The glide is straightened: the firing frequency is followed through the take, and a stretch around the wanted speed is read back at an even pitch."""
import numpy as np
import dsp as d, takes
from dsp import N


def ridge(m, t0, f0, ks=(1, 2, 3, 4, 5, 6), hop=0.02, win=0.16, wide=0.035, lo=25, hi=700):
    """Follow a harmonic series from (t0, f0) to both ends. Returns times and frequencies."""
    from scipy import signal as sg
    x = sg.decimate(m, 8, ftype='fir'); r = d.SR / 8; w = int(win * r); h = int(hop * r); nf = 16384; W = np.hanning(w); n = (len(x) - w) // h; S = np.log(np.abs(np.fft.rfft(np.stack([x[i * h:i * h + w] * W for i in range(n)]), nf)) + 1e-7); df = r / nf; F = np.zeros(n); i0 = min(n - 1, max(0, int((t0 - win / 2) / hop)))
    def best(i, c, wide):
        f = c * np.exp(np.linspace(-wide, wide, 61)); s = sum(np.interp(f * k / df, np.arange(S.shape[1]), S[i]) / k ** 0.4 for k in ks if c * k < r * 0.45); s = s - 6.0 * (np.linspace(-1, 1, 61) * wide / 0.035) ** 2 * 0.08; return f[int(np.argmax(s))]
    F[i0] = best(i0, f0, 0.08)
    for rng_ in (range(i0 + 1, n), range(i0 - 1, -1, -1)):
        v = 0.0; p = F[i0]
        for i in rng_: f = best(i, float(np.clip(p * np.exp(v), lo, hi)), wide); v = 0.8 * v + 0.2 * np.log(f / p); p = f; F[i] = f
    F = np.exp(np.convolve(np.pad(np.log(F), 6, 'edge'), np.hanning(15)[1:-1] / np.hanning(15).sum(), 'valid')); return np.arange(n) * hop + win / 2, F


def straight(m, t, f, target, sec, at=None):
    """`sec` seconds at an even `target` Hz, read from where the take runs nearest to it. Returns the sound and the mean speed change."""
    at = float(t[int(np.argmin(np.abs(np.log(f / target))))]) if at is None else at; a = N(max(t[0], at - sec * 0.75)); T = np.arange(a, len(m)) / d.SR; ph = np.cumsum(np.interp(T, t, f)) / d.SR; need = int(sec * d.SR)
    if ph[-1] * d.SR / target < need: a = max(0, len(m) - int(need * 1.25)); T = np.arange(a, len(m)) / d.SR; ph = np.cumsum(np.interp(T, t, f)) / d.SR
    from scipy import signal as sg
    n = min(need, int(ph[-1] * d.SR / target)); pos = np.interp(np.arange(n) * target / d.SR, ph, np.arange(len(ph))); up = sg.resample_poly(m[a:a + int(pos[-1]) + 400], 4, 1); return np.interp(pos * 4, np.arange(len(up)), up), target / float(np.interp(at, t, f))
def cut(clip, target, sec=2.6, xf=0.35, at=None):
    """One loop: straightened, evened out, closed where the waves meet. target: turns of the crank a second."""
    m = takes.mono(takes.raw(clip)); t, f = track(clip); x, speed = straight(m, t, f, target, sec + xf + 0.12, at); return takes.loop(fast(d.hp(x, 22, 2)), min(sec, len(x) / d.SR - xf - 0.07), xf, 0.0, tone=True), speed
def fast(x):
    """Level changes quicker than takes.even: the throttle is held still."""
    from scipy import signal as sg; w = N(0.35); e = np.sqrt(np.maximum(0, sg.fftconvolve(np.pad(x ** 2, w // 2, 'reflect'), np.hanning(w) / np.hanning(w).sum(), 'same')[w // 2:w // 2 + len(x)])) + 1e-9; return x * (np.median(e) / e) ** 0.9
# take -> a moment, the firing frequency there, multiples that stand out
START = {'pull_v8': (6, 293, (0.5, 1, 1.25, 1.75, 2.25)), 'coast_v8': (14, 184, (1, 2, 3, 4)), 'pull_small4': (6, 130, (1, 2, 3, 4)), 'coast_small4': (14, 169, (1, 2, 3, 4)), 'pull_sedan': (14, 119.6, (1, 2, 3, 5)), 'coast_sedan': (14, 213, (1, 2, 3, 4)),
         'pull_diesel': (14, 124.4, (1, 2, 3, 4)), 'coast_diesel': (14, 160.5, (1, 2, 3, 4)), 'start_v8': (4.2, 70.3, (0.5, 0.75, 1, 1.5, 2)), 'stop_small4': (1.0, 44, (0.5, 1, 1.5, 2, 2.5)), 'start_sedan': (4.2, 31.3, (1, 2, 3, 4)), 'stop_diesel': (1.2, 29.8, (1, 1.5, 2, 2.5))}
FIRE = {'small4': 30, 'sedan': 20, 'v8': 15, 'diesel': 30}         # rpm for one firing a second
IDLE = {'v8': ('start_v8', 2.7, 5.75), 'small4': ('stop_small4', 0.05, 1.95), 'sedan': ('start_sedan', 2.7, 5.9), 'diesel': ('stop_diesel', 0.05, 2.35)}
_t = {}
def track(clip):
    if clip not in _t: t, f, ks = START[clip]; _t[clip] = ridge(takes.mono(takes.raw(clip)), t, f, ks, lo=15, hi=1200)
    return _t[clip]
def soft(x, shelf=-9, top=3200): return d.cyc(lambda q: d.lp(d.eq(q, ('high', 1100, 0.7, shelf)), top, 1), x)       # the same car with the foot off: duller
def fits(clip, hz):
    t, f = track(clip); k = int(np.argmin(np.abs(np.log(f / hz)))); return float(t[k]), hz / float(f[k])
def engine(kind, i, load):
    import cars
    hz = cars.ENGINES[kind]['rpm'][i] / FIRE[kind]
    if i == 0:
        c, a, b = IDLE[kind]; m = takes.mono(takes.raw(c)); t, f = track(c); q = m[N(a):N(b)]; k = (t >= a) & (t <= b); x, sp = straight(q, t[k] - a, f[k], hz, (b - a) * float(np.median(f[k])) / hz - 0.05, 0.0); x = fast(d.hp(x, 18, 2)); xf = 0.3; x = takes.loop(x, len(x) / d.SR - xf - 0.06, xf, 0.0, tone=True); return x if load else soft(x)
    p, c = f'pull_{kind}', f'coast_{kind}'; tp, sp = fits(p, hz); tc, sc = fits(c, hz)
    if kind == 'sedan' and i == 5: p, tp, sp = c, tc, sc                   # the pull of this car ends before the red line
    if load: return cut(p, hz, 3.0, 0.35, max(tp, 1.7))[0]
    def dull(x): b, q = d.bands(x); q = 10 ** (q / 10); return soft(x, -11, 2600) if 10 * np.log10(q[b > 2000].sum() / q.sum()) > -25 else x        # some coast downs came out brighter than the pull
    return dull(cut(c, hz, 3.0, 0.35, tc)[0]) if 0.62 < sc < 1.5 and not (kind == 'sedan' and i == 5) else soft(cut(p, hz, 2.7, 0.35, max(tp, 1.7) + 0.3)[0])
for _k in ('small4', 'sedan', 'v8', 'diesel'): globals()[_k] = lambda i, load, k=_k: engine(k, i, load)
