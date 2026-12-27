"""A small studio: band-limited oscillators, instruments, drums, effects, and a Song that places notes and mixes tracks.

Every instrument is a function (midi note, seconds, velocity 0..1, **options) -> mono or stereo array that already contains its release.
"""
import functools, math
import numpy as np
from numba import njit
import dsp as d
from dsp import SR, N, tt

NOTE = {'C': 0, 'D': 2, 'E': 4, 'F': 5, 'G': 7, 'A': 9, 'B': 11}
def m(name):
    """'F#4' -> 66"""
    if not isinstance(name, str): return name
    k = NOTE[name[0]]; i = 1
    while name[i] in '#b': k += 1 if name[i] == '#' else -1; i += 1
    return k + 12 * (int(name[i:]) + 1)
def hz(note): return 440.0 * 2 ** ((m(note) - 69) / 12)


# ---------- oscillators
@functools.lru_cache(None)
def _table(kind, nh):
    k = np.arange(1, nh + 1); z = np.zeros(4097, complex)
    a = {'saw': 1 / k, 'square': (k % 2) / k, 'tri': (k % 2) / k ** 2.0 * np.where(k % 4 == 3, -1, 1), 'soft': 1 / k ** 1.5}[kind]; g = np.sinc(k / (nh + 1)) if nh > 3 else 1.0
    z[1:nh + 1] = -1j * a * g; x = np.fft.irfft(z, 8192); x /= np.abs(x).max(); return np.append(x, x[0])
@njit(cache=True, fastmath=True)
def _read(tab, ph):
    y = np.empty(len(ph)); n = len(tab) - 1
    for i in range(len(ph)): p = (ph[i] - math.floor(ph[i])) * n; k = int(p); f = p - k; y[i] = tab[k] * (1 - f) + tab[k + 1] * f
    return y
def osc(kind, f, n, ph0=0.0):
    f = np.broadcast_to(np.asarray(f, float), (n,)); ph = np.cumsum(f) / SR + ph0
    if kind == 'sin': return np.sin(2 * np.pi * ph)
    return _read(_table(kind, int(max(1, min(4096, 19500 / f.max())))), ph)
def pulse_wave(f, n, width=0.5, ph0=0.0):
    ph = np.cumsum(np.broadcast_to(np.asarray(f, float), (n,))) / SR + ph0; t = _table('saw', int(max(1, min(4096, 19500 / np.max(f))))); return (_read(t, ph) - _read(t, ph + width)) * 0.7
def adsr(n, hold, a=0.005, dc=0.2, s=0.7, r=0.1):
    t = tt(n); y = np.where(t < a, t / max(a, 1e-5), s + (1 - s) * np.exp(-np.maximum(0, t - a) / max(dc, 1e-4) * 3)); at_ = np.interp(hold, t, y); return np.where(t < hold, y, at_ * np.exp(-np.maximum(0, t - hold) / max(r, 1e-4) * 4.6))


# ---------- instruments
def pad(note, sec, v=0.8, cut=1800, det=0.11, a=0.7, r=1.4, voices=6, kind='saw', move=0.35):
    n = N(sec + r * 1.1); f = hz(note); g = d.rng('pad', note, round(sec, 3)); y = np.zeros((n, 2)); e = adsr(n, sec, a, 2.0, 0.85, r)
    for k in range(voices): c = det * (2 * k / (voices - 1) - 1); w = osc(kind, f * 2 ** (c / 12) * (1 + 0.0012 * d.drift(n, 0.7, note, k)), n, g.random()); y += d.pan(w, (1 if k % 2 else -1) * (0.3 + 0.7 * k / voices))
    fc = cut * (0.55 + 0.45 * e) * (1 + move * np.sin(2 * np.pi * 0.13 * tt(n) + note)); return d.svf(y / voices, fc, 0.8) * (e * v)[:, None]
def stack(note, sec, v=0.8, cut=5200, det=0.17, voices=7, a=0.006, dc=0.5, s=0.75, r=0.25, fenv=0.6, kind='saw'):
    """The wide detuned saw chord sound."""
    n = N(sec + r * 1.1); f = hz(note); g = d.rng('stack', note, voices); y = np.zeros((n, 2)); e = adsr(n, sec, a, dc, s, r)
    for k in range(voices): c = det * (2 * k / (voices - 1) - 1) if voices > 1 else 0; y += d.pan(osc(kind, f * 2 ** (c / 12), n, g.random()), (-1) ** k * k / max(1, voices - 1) * 0.95) * (1 if abs(c) > 1e-9 else 1.3)
    return d.svf(y / voices ** 0.75, cut * (1 - fenv + fenv * np.exp(-tt(n) / 0.35)) * (0.6 + 0.4 * v), 0.75) * (e * v)[:, None]
def bass(note, sec, v=0.8, cut=900, env=2600, q=1.6, dec=0.10, sub=0.55, r=0.05, drive=1.6, kind='saw'):
    n = N(sec + r * 1.2); f = hz(note); t = tt(n); y = osc(kind, f * 1.003, n) * 0.6 + osc(kind, f * 0.997, n, 0.31) * 0.6 + sub * osc('sin', f, n, 0.0) + 0.25 * osc('square', f / 2 if note > 38 else f, n)
    y = d.svf(y, cut * (0.5 + 0.5 * v) + env * v * np.exp(-t / dec), q); return d.sat(y * 0.55, drive) * adsr(n, sec, 0.003, 0.3, 0.8, r) * v
def upright(note, sec, v=0.8, r=0.12):
    n = N(sec + r * 1.3); f = hz(note) * (1 + 0.012 * np.exp(-tt(n) / 0.03)); t = tt(n); y = sum(osc('sin', f * k * (1 + 0.0004 * k * k), n, 0.1 * k) * a * np.exp(-t * dk) for k, a, dk in ((1, 1.0, 1.6), (2, 0.55, 2.6), (3, 0.30, 4.0), (4, 0.16, 6.0), (5, 0.08, 9), (6, 0.05, 12)))
    y += 0.25 * d.bp(d.white(n, 'up', note), 300, 1600) * np.exp(-t / 0.012); return d.sat(y * 0.7, 1.2) * adsr(n, sec, 0.004, 1.5, 0.75, r) * v
def lead(note, sec, v=0.8, prev=None, cut=3600, vib=0.16, glide=0.05, a=0.012, r=0.18, det=0.06, kind='saw', q=1.1, bright=1.0):
    """Singing lead: two saws and a square below, glide from the last note, vibrato that comes late."""
    n = N(sec + r * 1.2); t = tt(n); f = hz(note) * np.ones(n)
    if prev is not None: f = f * 2 ** ((m(prev) - m(note)) / 12 * np.exp(-t / glide * 1.6))
    f = f * 2 ** (vib / 12 * np.sin(2 * np.pi * 5.3 * t) * np.clip((t - 0.22) / 0.35, 0, 1)); y = np.stack([osc(kind, f * 2 ** (det / 12), n, 0.1) + 0.45 * osc('square', f * 0.5, n), osc(kind, f * 2 ** (-det / 12), n, 0.6) + 0.45 * osc('square', f * 0.5, n, 0.02)], 1) * 0.6
    e = adsr(n, sec, a, 0.5, 0.82, r); return d.svf(y, cut * bright * (0.45 + 0.55 * v) * (0.7 + 0.5 * np.exp(-t / 0.18)), q) * (e * v)[:, None]
def pluck(note, sec, v=0.8, cut=700, env=5200, dec=0.09, r=0.12, q=1.8, kind='saw', det=0.05):
    n = N(min(sec, 0.6) + r * 1.5); t = tt(n); f = hz(note); y = osc(kind, f * 2 ** (det / 12), n) + osc(kind, f * 2 ** (-det / 12), n, 0.4); return d.svf(y * 0.5, cut + env * v * np.exp(-t / dec), q) * adsr(n, min(sec, 0.6), 0.002, 0.22, 0.25, r) * v
def rhodes(note, sec, v=0.7, r=0.25, trem=0.25, rate=4.6):
    """Tine piano: a nearly pure tone, a bell on the attack that grows with the touch, slow movement left and right."""
    n = N(sec + r * 1.4); t = tt(n); f = hz(note); ds = 1.0 + (note - 48) / 40.0; b = np.sin(2 * np.pi * f * t); y = np.sin(2 * np.pi * f * t + (0.9 * v * np.exp(-t * 2.4 * ds) + 0.25) * b) * np.exp(-t * 0.75 * ds) + 0.17 * v * np.sin(2 * np.pi * 14.02 * f * t * (f * 14 < 12000)) * np.exp(-t * 24) + 0.22 * np.sin(2 * np.pi * 2.001 * f * t) * np.exp(-t * 1.6 * ds) + 0.05 * v * np.sin(2 * np.pi * 3.0 * f * t + 1.2 * b) * np.exp(-t * 5)
    y = d.sat(y * (0.6 + 0.6 * v), 1.25) * adsr(n, sec, 0.002, 2, 0.95, r) * (0.35 + 0.65 * v); l = trem * np.sin(2 * np.pi * rate * t + 0.7); return np.stack([y * (1 + l), y * (1 - l)], 1) * 0.7
def piano(note, sec, v=0.8, r=0.12, bright=1.0):
    """The hard digital house piano: stretched partials with their own decay, three strings beating, a knock of the hammer."""
    n = N(sec + r * 1.5); t = tt(n); f = hz(note); y = np.zeros((n, 2)); B = 0.00035 * 2 ** ((note - 60) / 14); g = d.rng('piano', note)
    for k in range(1, int(min(26, 15000 / f)) + 1):
        fk = f * k * math.sqrt(1 + B * k * k); a = (k ** -0.85) * math.exp(-k * (0.13 / bright) * (1.5 - v)) * abs(math.sin(math.pi * k * 0.122) + 0.12); dk = (0.9 + 0.32 * k) * 2 ** ((note - 60) / 24)
        for c, dt in ((0, -0.35), (1, 0.4)): y[:, c] += a * np.sin(2 * np.pi * (fk + dt * k ** 0.4) * t + g.random() * 6.28) * np.exp(-t * dk) * (0.75 + 0.25 * np.exp(-t * dk * 3))
    kn = d.peakn(d.modes(d.pulse(0.002), [180, 420, 980, 2100], [0.05, 0.04, 0.025, 0.012], [1, 0.8, 0.5, 0.3], n)); return (y * 0.5 + 0.07 * kn[:, None]) * (adsr(n, sec, 0.0015, 1, 1, r) * (0.3 + 0.7 * v))[:, None]
@njit(cache=True, fastmath=True)
def _string(x, D, loss, blend, n):
    y = np.zeros(n); L = int(D); fr = D - L; ap = (1 - fr) / (1 + fr); lpz = 0.0; ax = ay = 0.0
    for i in range(n):
        v = y[i - L] if i >= L else 0.0; lpz = blend * lpz + (1 - blend) * v; a = ap * lpz + ax - ap * ay; ax = lpz; ay = a; y[i] = (x[i] if i < len(x) else 0.0) + loss * a
    return y
def guitar(note, sec, v=0.8, r=0.10, soft=0.55, body=True):
    """Nylon string: a plucked delay line with losses, picked at one fifth of its length, on a small wooden box."""
    n = N(sec + r * 1.5); f = hz(note); D = SR / f - 1.0 - soft / (1 - soft) * 0.5; k = int(SR / f); x = d.lp(d.rng('pl', note, int(v * 8)).normal(size=k), 1200 + 5200 * v, 1); x -= x.mean(); p = max(1, int(k * 0.2)); x = np.concatenate([x, np.zeros(p)]) - 0.85 * np.concatenate([np.zeros(p), x])
    y = _string(x, D, 0.9965 - 0.0006 * max(0, note - 60) / 12, soft, n); y = d.unit(y, 0.16)
    if body: y = d.eq(y, ('peak', 105, 2.2, 5), ('peak', 215, 2.5, 4), ('peak', 480, 1.2, -2), ('high', 5000, 0.7, -5))
    return y * adsr(n, sec, 0.0015, 3, 1, r) * (0.3 + 0.7 * v)
def brass(note, sec, v=0.85, cut=900, env=3800, rise=0.045, r=0.09, voices=3, fall=False, scoop=0.35):
    """Horn section: each player a little late and a little out of tune; louder is brighter."""
    n = N(sec + r * 1.4 + (0.12 if fall else 0)); t = tt(n); y = np.zeros((n, 2)); g = d.rng('br', note, voices); hold = sec
    for k in range(voices):
        lag = 0.004 + 0.012 * g.random(); u = np.maximum(0, t - lag); f = hz(note) * 2 ** ((-scoop * np.exp(-u / 0.035) + 0.05 * (g.random() - 0.5) + 0.10 * np.sin(2 * np.pi * 5.1 * t + k) * np.clip((t - 0.25) / 0.3, 0, 1)) / 12)
        if fall: f = f * 2 ** (-4.0 * np.clip((t - sec * 0.75) / 0.25, 0, 1) ** 2 / 12)
        e = (1 - np.exp(-u / rise)) * (0.72 + 0.28 * np.exp(-u / 0.16)); w = osc('saw', f, n, g.random()) * 0.8 + 0.25 * osc('square', f, n, g.random()); y += d.pan(d.svf(w, (cut + env * v * e ** 1.5) * (1 + 0.1 * k), 0.9) * e, (k - (voices - 1) / 2) * 0.6)
    y = d.eq(y, ('peak', 1250, 1.0, 3), ('peak', 2700, 1.4, 2)); return y / voices ** 0.6 * (adsr(n, hold, 0.004, 1, 0.95, r) * v)[:, None]
def trumpet(note, sec, v=0.8, prev=None, r=0.07, mute=False):
    n = N(sec + r * 1.4); t = tt(n); f = hz(note) * 2 ** ((-0.5 * np.exp(-t / 0.028) + 0.18 * np.sin(2 * np.pi * 5.6 * t) * np.clip((t - 0.2) / 0.25, 0, 1)) / 12); e = (1 - np.exp(-t / 0.018)) * (0.8 + 0.2 * np.exp(-t / 0.08)); ph = np.cumsum(f) / SR; y = np.zeros(n); br = (0.35 + 0.65 * v) * e
    for k in range(1, int(min(22, 14000 / f.max())) + 1): y += np.sin(2 * np.pi * k * ph + 0.3 * k) * np.exp(-((k - 1) / (1.2 + 6.5 * br)) ** 1.1) * (1 if k > 1 else 0.7)
    y = y + 0.02 * d.bp(d.white(n, 'tp', note), 1500, 6000) * (np.exp(-t / 0.03) + 0.2); y = d.eq(y, ('peak', 1150, 1.4, 5), ('peak', 2300, 1.6, 3)) if not mute else d.eq(d.hp(y, 700, 2), ('peak', 1700, 2.5, 10), ('peak', 3100, 2.5, 6)); return y * 0.24 * adsr(n, sec, 0.003, 1, 0.95, r) * v
def bell(note, sec, v=0.8, ratio=3.5, idx=2.4, dec=1.4, r=0.5):
    n = N(max(sec, dec) + 0.1); t = tt(n); f = hz(note); md = np.sin(2 * np.pi * f * ratio * t) * idx * v * np.exp(-t / dec * 5); y = np.sin(2 * np.pi * f * t + md) * np.exp(-t / dec * 3.2) + 0.35 * np.sin(2 * np.pi * f * 2.002 * t + 0.5 * md) * np.exp(-t / dec * 4.5); return np.stack([y, np.roll(y, 9)], 1) * (v * np.minimum(1, t / 0.0015) * np.minimum(1, (t[-1] - t) / 0.05))[:, None] * 0.6
def marimba(note, sec, v=0.8):
    n = N(0.7); t = tt(n); f = hz(note); y = np.sin(2 * np.pi * f * t) * np.exp(-t * 9) + 0.30 * np.sin(2 * np.pi * 3.93 * f * t) * np.exp(-t * 26) + 0.12 * np.sin(2 * np.pi * 9.2 * f * t * (f * 9.2 < 15000)) * np.exp(-t * 70); y += 0.10 * d.lp(d.white(n, 'mar', note), 2500) * np.exp(-t / 0.004); return y * np.minimum(1, t / 0.0008) * v
def strings(note, sec, v=0.8, short=False, cut=3400):
    r = 0.10 if short else 0.7; n = N(sec + r * 1.2); y = np.zeros((n, 2)); g = d.rng('str', note, short)
    for k in range(6): f = hz(note) * 2 ** ((0.07 * g.normal() + 0.07 * np.sin(2 * np.pi * (5.0 + g.random()) * tt(n) + k)) / 12); y += d.pan(osc('saw', f, n, g.random()), 2 * g.random() - 1)
    e = adsr(n, sec, 0.012 if short else 0.28, 0.16 if short else 2, 0.35 if short else 0.9, r); y = d.svf(y / 4, cut * (0.5 + 0.5 * v), 0.7); return d.eq(y, ('peak', 700, 1, 2), ('low', 200, 0.7, -3)) * (e * v)[:, None]
def organ(note, sec, v=0.7, r=0.06): n = N(sec + r * 1.3); f = hz(note); t = tt(n); y = sum(a * np.sin(2 * np.pi * f * k * t + k) for k, a in ((0.5, 0.5), (1, 1), (1.5, 0.35), (2, 0.6), (3, 0.3), (4, 0.25), (6, 0.12), (8, 0.1))) + 0.4 * np.sin(2 * np.pi * f * 3 * t) * np.exp(-t / 0.04); return d.sat(y * 0.35, 1.5) * adsr(n, sec, 0.003, 1, 0.9, r) * v


# ---------- drums: every hit slightly different (k = hit counter)
def kick(v=1.0, k=0, f=49, click=0.5, sec=0.42, drop=0.045, drive=1.8): n = N(sec); t = tt(n); y = np.sin(2 * np.pi * np.cumsum(f * (1 + 4.2 * np.exp(-t / 0.0075) + 1.1 * np.exp(-t / drop))) / SR) * np.exp(-(t / (sec * 0.45)) ** 1.6); y += click * 0.4 * d.bp(d.white(n, 'kc', k % 3), 1500, 7000) * np.exp(-t / 0.0035); return d.fade(d.sat(y, drive), 0.0004, 0.03) * v
def snare(v=1.0, k=0, f=188, tone=0.6, sec=0.26, bright=5200, gate=0.0):
    n = N(sec + gate); t = tt(n); g = 1 + 0.02 * (k % 4); y = tone * (np.sin(2 * np.pi * np.cumsum(f * g * (1 + 0.6 * np.exp(-t / 0.008))) / SR) * np.exp(-t / 0.055) + 0.55 * np.sin(2 * np.pi * f * 1.78 * g * t) * np.exp(-t / 0.035)); y += 0.8 * d.peakn(d.eq(d.hp(d.white(n, 'sn', k % 5), 900), ('peak', bright, 0.8, 5))) * np.exp(-t / (sec * 0.27)); y = np.stack([y, y], 1)
    if gate: w = d.conv(y[:N(0.12)], d.room(1.1, 'gate', bright=0.62, size=1.5))[:n]; w *= (np.interp(t, [0, 0.02, gate * 0.8, gate, sec + gate], [0, 1, 0.75, 0, 0]))[:, None]; y = y + 0.42 * d.peakn(w)
    return d.fade(d.sat(y, 1.4), 0.0003, 0.02) * v
def clap(v=1.0, k=0): n = N(0.30); t = tt(n); e = sum(np.where(t >= o, np.exp(-(t - o) / w), 0) for o, w in ((0, 0.005), (0.011, 0.005), (0.023, 0.006), (0.034, 0.055))); y = np.stack([d.bp(d.white(n, 'clap', c, k % 4), 850, 5200) for c in range(2)], 1); return d.fade(d.peakn(d.eq(y, ('peak', 1250, 1.2, 6)) * e[:, None]), 0.0003, 0.05) * v
def hat(v=1.0, k=0, open_=0.0, bright=1.0):
    n = N(0.07 if not open_ else open_ + 0.05); t = tt(n); y = sum(osc('square', f * 1.35 * bright, n, 0.13 * i) for i, f in enumerate((263, 400, 421, 474, 587, 845))) / 6; y = 0.6 * d.hp(y, 7000, 4) * 6 + 0.55 * d.hp(d.white(n, 'hat', k % 7), 7800, 2) * 0.5; return d.fade(y * np.exp(-t / (0.016 if not open_ else open_ * 0.42)), 0.0004, 0.01) * v * 0.6
def shaker(v=1.0, k=0): n = N(0.085); u = np.linspace(0, 1, n); return d.bp(d.white(n, 'shk', k % 6), 4200, 11500) * np.exp(-((u - 0.32) / 0.2) ** 2) * v * 0.45
def crash(v=1.0, k=0, sec=2.4): n = N(sec); t = tt(n); y = np.stack([d.noise(n, [(300, -26), (1500, -12), (4000, -3), (8000, 0), (13000, -5), (18000, -14)], 'crsh', c, k % 2) for c in range(2)], 1); y += 0.35 * sum(np.sin(2 * np.pi * f * t + i) for i, f in enumerate((2110, 3340, 4170, 5230, 6890, 8110)))[:, None] / 3; return d.fade(y * (np.exp(-t / (sec * 0.2)))[:, None], 0.001, 0.2) * v * 0.3
def tom(v=1.0, k=0, f=110): n = N(0.42); t = tt(n); y = np.sin(2 * np.pi * np.cumsum(f * (1 + 0.65 * np.exp(-t / 0.03))) / SR) * np.exp(-t / 0.13) + 0.25 * d.bp(d.white(n, 'tom', k % 3), 400, 4000) * np.exp(-t / 0.018); w = d.conv(y[:N(0.15)], d.room(0.8, 'tom', bright=0.5))[:n]; return d.fade(np.stack([y, y], 1) + 0.25 * d.peakn(w) * np.interp(t, [0, 0.25, 0.32, 1], [1, 0.8, 0, 0])[:, None], 0.0004, 0.05) * v
def rim(v=1.0, k=0): return d.fade(d.peakn(d.modes(d.pulse(0.0007), [510, 1720, 2480, 3900], [0.05, 0.035, 0.02, 0.012], [0.7, 1, 0.6, 0.3], N(0.1))), 0.0002, 0.03) * v
def clave(v=1.0, k=0): return d.fade(d.peakn(d.modes(d.pulse(0.0006), [2480, 5150], [0.09, 0.03], [1, 0.25], N(0.14))), 0.0002, 0.03) * v
def cowbell(v=1.0, k=0, f=562): n = N(0.32); t = tt(n); y = osc('square', f, n) + 0.9 * osc('square', f * 1.503, n, 0.3); return d.fade(d.bp(y, 700, 5200, 1) * (0.6 * np.exp(-t / 0.018) + 0.4 * np.exp(-t / 0.10)), 0.0004, 0.05) * v * 0.5
def conga(kind='open', v=1.0, k=0, f=205):
    r = d.rng('conga', kind, k % 6); q = 1 + 0.012 * r.normal(); n = N({'open': 0.42, 'low': 0.5, 'slap': 0.16, 'mute': 0.11, 'heel': 0.12}[kind]); f = {'open': f, 'low': f * 0.73, 'slap': f * 1.5, 'mute': f * 1.05, 'heel': f * 0.6}[kind] * q; t60 = {'open': 0.38, 'low': 0.48, 'slap': 0.07, 'mute': 0.06, 'heel': 0.07}[kind]
    y = d.modes(d.pulse(0.0016 if kind != 'slap' else 0.0008), f * np.array([1, 1.59, 2.14, 2.65, 3.6, 5.1]), t60 * np.array([1, 0.45, 0.35, 0.25, 0.16, 0.1]), [1, 0.45, 0.35, 0.25, 0.2, 0.15], n); y = d.peakn(y) + {'slap': 0.9, 'open': 0.22, 'low': 0.18, 'mute': 0.35, 'heel': 0.25}[kind] * d.peakn(d.bp(d.white(n, 'cng', kind, k % 4), 900 if kind != 'slap' else 1800, 5000 if kind != 'slap' else 8000) * np.exp(-tt(n) / (0.012 if kind == 'slap' else 0.005))); return d.fade(d.peakn(y), 0.0003, 0.03) * v
def timbale(v=1.0, k=0, f=310): n = N(0.3); return d.fade(d.peakn(d.modes(d.pulse(0.0008), f * np.array([1, 1.6, 2.13, 2.9, 4.1, 6.2, 8.8]), 0.26 * np.array([1, 0.8, 0.7, 0.6, 0.5, 0.35, 0.25]), [1, 0.8, 0.7, 0.6, 0.55, 0.4, 0.3], n)) + 0.2 * d.bp(d.white(n, 'tim', k % 3), 2500, 9000) * np.exp(-tt(n) / 0.02), 0.0003, 0.05) * v
def guiro(v=1.0, k=0, sec=0.2): n = N(sec); y = np.zeros(n); q = N(0.0075); [d.add(y, d.modes(d.pulse(0.0005), [2300, 3600, 5200], 0.004, [0.7, 1, 0.6], N(0.01)), i, 0.4 + 0.6 * i / n) for i in range(0, n - N(0.01), q)]; return d.fade(d.peakn(y), 0.002, 0.01) * v
def riser(sec, v=1.0, lo=300, hi=9000): n = N(sec); u = np.linspace(0, 1, n); return np.stack([d.svf(d.white(n, 'rise', c), lo * (hi / lo) ** u, 1.6, 'bp') for c in range(2)], 1) * (u ** 1.7 * v)[:, None]


# ---------- effects
def chorus(x, depth=0.0032, rate=0.55, mix=0.5):
    x = x if x.ndim == 2 else np.stack([x, x], 1); n = len(x); i = np.arange(n); y = x.copy()
    for c in range(2): dl = (0.009 + depth * np.sin(2 * np.pi * rate * i / SR + c * np.pi / 2)) * SR; y[:, c] = x[:, c] * (1 - mix * 0.4) + mix * np.interp(i - dl, i, x[:, c])
    return y
def echo(x, sec, fb=0.38, tone=3200, taps=6, loop=False):
    """Ping-pong delay without the dry sound."""
    x = x if x.ndim == 2 else np.stack([x, x], 1); D = N(sec); y = np.zeros_like(x); s = x.mean(1); run = d.cyc if loop else (lambda f, q: f(q)); s = run(lambda q: d.hp(d.lp(q, tone, 1), 220, 1), s)
    for k in range(1, taps + 1):
        if loop: y[:, k % 2] += np.roll(s, D * k) * fb ** (k - 1)
        elif D * k < len(s): y[D * k:, k % 2] += s[:-D * k] * fb ** (k - 1)
        s = run(lambda q: d.lp(q, tone, 1), s)
    return y
def tape(x, wow=0.0009, flutter=0.00018, lp=9000, hiss=0.0):
    n = len(x); i = np.arange(n) + (wow * d.drift(n, 0.5, 'wow') * 0.5 + flutter * d.drift(n, 7, 'flu')) * SR; y = np.stack([np.interp(i, np.arange(n), x[:, c]) for c in range(2)], 1); y = d.lp(d.sat(y, 1.1), lp, 1); return y + hiss * d.noise(n, [(100, -10), (1000, -4), (6000, 0), (14000, -4)], 'hiss', ch=2)
def crackle(n, *key): r = d.rng('crackle', *key); y = np.zeros(n); k = r.integers(0, n, int(n / SR * 9)); np.add.at(y, k, r.normal(size=len(k)) * np.minimum(6, r.pareto(1.5, len(k)))); return d.lp(d.modes(y, [1100, 2700, 5200], 0.0015, [0.6, 1, 0.7]), 7500, 1) * 0.05 + 0.0025 * d.noise(n, [(60, -2), (300, -8), (2000, -3), (8000, 0)], 'vinyl', *key)


class Song:
    """Beats and bars in, stereo mix out. A looping song wraps every tail around its end."""
    def __init__(self, bpm, bars, tail=3.0, loop=False, swing=0.0, beats=4):
        self.bpm, self.bars, self.loop, self.swing, self.beats = bpm, bars, loop, swing, beats; self.spb = 60.0 / bpm; self.n = N(bars * beats * self.spb) + (0 if loop else N(tail)); self.tracks = {}; self.cfg = {}; self.count = {}; self.kicks = []; self.cache = {}
    def track(self, name, **cfg):
        """cfg: level (LUFS the finished track is brought to), pan, rev, echo (sends), duck (0..1 side-chain depth), fx (function of the finished track)"""
        self.cfg[name] = dict(dict(level=-24.0, pan=0.0, rev=0.0, echo=0.0, duck=0.0, fx=None), **cfg); self.tracks[name] = np.zeros((self.n, 2), np.float32); return name
    def pos(self, beat):
        s = beat * 2 % 1.0
        if self.swing and abs(s - 0.5) < 1e-6: beat += self.swing * 0.25       # push every second sixteenth
        return N(beat * self.spb)
    def put(self, name, x, beat, gain=1.0): x = x if x.ndim == 2 else np.stack([x, x], 1); d.add(self.tracks[name], x.astype(np.float32), self.pos(beat), gain, self.loop)
    def note(self, name, fn, note, beat, dur, v=0.8, **kw):
        key = (fn.__name__, m(note), round(dur, 3), round(v, 2), tuple(sorted((a, b) for a, b in kw.items())))
        if key not in self.cache: self.cache[key] = fn(m(note), dur * self.spb, v, **kw).astype(np.float32)
        self.put(name, self.cache[key], beat)
    def chord(self, name, fn, notes, beat, dur, v=0.8, strum=0.0, **kw): [self.note(name, fn, q, beat + i * strum, dur - i * strum, v, **kw) for i, q in enumerate(notes)]
    def line(self, name, fn, bar, notes, v=0.8, glide=False, oct=0, **kw):
        """notes = 'beat:dur:note[:vel]' separated by blanks, beats from the start of that bar"""
        prev = None
        for w in notes.split():
            q = w.split(':'); b, l, p = float(q[0]), float(q[1]), m(q[2]) + 12 * oct; k = dict(kw)
            if glide: k['prev'] = prev
            self.note(name, fn, p, bar * self.beats + b, l, v * (float(q[3]) if len(q) > 3 else 1), **k); prev = p
    def hits(self, name, fn, bar, pattern, step=0.25, v=1.0, kick=False, human=0.0, **kw):
        """'x...X.o.' : X loud, x normal, o soft"""
        for i, c in enumerate(pattern.replace('|', '').replace(' ', '')):
            if c == '.': continue
            k = self.count[name] = self.count.get(name, 0) + 1; b = bar * self.beats + i * step; g = {'X': 1.0, 'x': 0.8, 'o': 0.5, '-': 0.28}[c] * v
            key = (fn.__name__, k % 12, tuple(sorted(kw.items())))
            if key not in self.cache: self.cache[key] = fn(v=1.0, k=k % 12, **kw).astype(np.float32)
            self.put(name, self.cache[key], b + human * d.rng('hum', name, k).normal() / self.spb * 0.001, g * (1 + 0.06 * d.rng('v', name, k).normal()))
            if kick: self.kicks.append(self.pos(b))
    def pump(self, depth=1.0, hold=0.03, rel=0.22):
        """The side-chain curve every ducked track follows."""
        g = np.ones(self.n, np.float32); m_ = N(hold + rel * 1.6); t = tt(m_); c = 1 - depth * np.where(t < hold, 1, np.exp(-((t - hold) / rel) * 2.4)); w = np.minimum(1, t / 0.004); c = 1 - (1 - c) * w
        for p in self.kicks:
            i = (p + np.arange(m_)); i = i % self.n if self.loop else i[i < self.n]; g[i] = np.minimum(g[i], c[:len(i)])
        return g
    def mix(self, rev=None, revgain=1.0, echo_beats=0.75, fb=0.38, tone=3200, loud=-14.0, glue=True, master=None, solo=None, air=3.5):
        n = self.n; out = np.zeros((n, 2)); rb = np.zeros((n, 2)); eb = np.zeros((n, 2)); rev = rev if rev is not None else d.room(1.8, 'hall', bright=0.5, pre=0.018); stat = {}
        for name in list(self.tracks):
            c = self.cfg[name]; x = self.tracks.pop(name).astype(np.float64)
            if solo and name not in solo: continue
            if c['fx']: x = (d.cyc(c['fx'], x) if self.loop else c['fx'](x))[:n]
            if c['duck'] and self.kicks: x *= self.pump(c['duck'])[:, None]
            if c['pan']: x *= np.array([[min(1, 1 - c['pan']), min(1, 1 + c['pan'])]])
            x *= d.db(c['level'] - d.lufs(x)); stat[name] = c['level']; out += x; rb += x * c['rev']; eb += x * c['echo']
        if np.any(eb): e = echo(eb, echo_beats * self.spb, fb, tone, loop=self.loop); out += e; rb += 0.35 * e
        run = d.cyc if self.loop else (lambda f, q: f(q))
        if np.any(rb): w = d.conv(run(lambda q: d.hp(q, 180, 1), rb), rev, self.loop)[:n] * revgain; w = run(lambda q: d.lp(q, 9000, 1), w); out += w; stat['(reverb)'] = d.lufs(w)
        self.cache.clear(); out = d.hp(out, 24, 2) if not self.loop else d.cyc(lambda x: d.hp(x, 24, 2), out)
        if air: q = lambda x: d.eq(x, ('high', 3000, 0.6, air), ('peak', 300, 0.7, -1.0)); out = d.cyc(q, out) if self.loop else q(out)
        if master: out = master(out)
        f = lambda x: d.comp(x, -13, 1.8, 0.03, 0.22, makeup=0.5) if glue else x
        out *= d.db(-16 - d.lufs(out)); out = d.cyc(f, out) if self.loop else f(out)
        for _ in range(3): y = d.cyc(lambda x: d.limit(x, -1.0), d.sat(out, 0.9)) if self.loop else d.limit(d.sat(out, 0.9), -1.0); out *= d.db(loud - d.lufs(y))
        self.stat = stat; return y
