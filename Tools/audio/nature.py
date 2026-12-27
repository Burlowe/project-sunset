"""Weather, sea, animals and town: the beds under everything else, and the single calls placed around the listener."""
import numpy as np
import dsp as d
from dsp import SR, N, tt


# ---------- sea
def bubbles(n, rate_env, key, lo=900, hi=7000, wrap=True):
    """Foam: air bubbles ringing at their own (Minnaert) frequency; rate_env = bubbles a second at every moment."""
    r = d.rng('bub', *key); y = np.zeros(n); c = np.cumsum(rate_env) / SR; total = int(c[-1]); when = np.searchsorted(c, np.sort(r.random(total)) * c[-1])
    for p in when:
        f = lo * (hi / lo) ** (r.random() ** 0.8); m = int(min(0.02, 22.0 / f) * SR); t = np.arange(m) / SR; a = (lo / f) ** 0.4 * r.random() ** 2
        d.add(y, np.sin(2 * np.pi * f * t * (1 + 3.0 * t)) * np.exp(-t * f / 9.0), p, a, wrap)
    return y
def waves(sec=64.0, key='near'):
    """Breakers on sand. Each wave: a low heave, the lip falling (dark to bright in a second), foam running up, water draining back."""
    n = N(sec); r = d.rng('waves', key); y = np.zeros(n); foam = np.zeros(n); drain = np.zeros(n); lowb = d.noise(n, [(25, -3), (55, 0), (110, -4), (220, -14), (500, -30)], key, 'l'); W = d.white(n, 'w', key); p = 1.0; le = np.zeros(n)
    while p < sec - 4.0:
        size = 0.45 + 0.55 * r.random(); m = N(9.0); t = tt(m); rise = 1.5 + 0.9 * r.random(); br = np.where(t < rise, (t / rise) ** 2.0, np.exp(-(t - rise) / (0.9 + 1.1 * size)))
        fc = 260 + 2600 * size * np.where(t < rise, (t / rise) ** 2.4, np.exp(-(t - rise) / 1.8)); body = d.svf(np.roll(W, -N(p))[:m].copy(), fc, 0.6) * br * (1 + 0.25 * d.drift(m, 9, key, p)); d.add(y, body, N(p), size, True)
        d.add(le, np.where(t < rise, (t / rise) ** 2, np.exp(-(t - rise) / 1.1)), N(p), size, True)
        d.add(foam, np.where(t < rise, 0, (1 - np.exp(-(t - rise) / 0.4)) * np.exp(-(t - rise) / (2.0 + 1.2 * size))), N(p), size, True)
        d.add(drain, np.where(t < rise + 1.6, 0, 1) * np.sin(np.pi * np.clip((t - rise - 1.6) / 4.2, 0, 1)) ** 1.4, N(p), 0.5 + 0.5 * size, True); p += 4.2 + 3.6 * r.random()
    hiss = d.noise(n, [(500, -26), (1500, -10), (3500, 0), (7000, -2), (12000, -8), (18000, -18)], key, 'h'); pull = d.noise(n, [(300, -16), (900, -3), (2200, 0), (4500, -5), (9000, -16)], key, 'p') * (1 + 0.3 * d.drift(n, 25, key, 'pp'))
    bed = d.noise(n, [(40, -4), (120, 0), (400, -6), (1200, -14), (4000, -26), (12000, -44)], key, 'b') * (0.8 + 0.2 * d.drift(n, 0.15, key))
    y = d.unit(d.unit(y) * 1.0 + 0.5 * lowb * le + 0.75 * hiss * foam + 3.6 * bubbles(n, 30 + 1700 * foam, (key,)) * (0.25 + foam) + 0.5 * pull * drain + 0.26 * bed, 0.1)
    return d.cyc(lambda x: d.comp(x, -21, 2.2, 0.12, 0.9), y)
def sea_far(sec=48.0):
    """Surf from several hundred metres: no single wave stands out, only slow swells; the air has eaten the highs."""
    n = N(sec); out = []
    for c in range(2):
        y = np.zeros(n)
        for k in range(5): y += d.noise(n, [(35, -6), (80, 0), (220, -1), (500, -6), (1200, -17), (2600, -31), (6000, -52)], 'far', k, c // 1 if k > 1 else 0) * np.clip(0.6 + 0.4 * d.drift(n, 0.11 + 0.03 * k, 'far', k, c if k > 2 else 0), 0.05, 3)
        out.append(d.unit(y))
    return np.stack(out, 1)
def lapping(sec=30.0):
    """Marina: small water against hulls and piles, rope creaks, halyards tapping on masts."""
    n = N(sec); r = d.rng('marina'); y = 0.10 * d.noise(n, [(60, -6), (250, 0), (900, -9), (3000, -24)], 'mar'); p = 0.3
    while p < sec - 0.8:
        m = N(0.5 + 0.5 * r.random()); e = np.sin(np.pi * np.linspace(0, 1, m) ** 0.5) ** 2; f = 260 + 500 * r.random(); slap = d.svf(d.white(m, 'sl', p), f * (1.6 - 0.8 * np.linspace(0, 1, m)), 2.2, 'bp') * e; g = np.zeros(m); tt_ = np.linspace(0, 1, m)
        for _ in range(r.integers(2, 6)):
            q = r.integers(0, m // 2); u = np.arange(min(m - q, 2600)) / SR; fb = 330 + 700 * r.random(); g[q:q + len(u)] += np.sin(2 * np.pi * fb * u * (1 + 5 * u)) * np.exp(-u * 60) * r.random()
        d.add(y, 0.9 * d.unit(slap, 0.25) + 0.16 * g, N(p), 0.4 + 0.6 * r.random(), True); p += 0.45 + 1.5 * r.random() ** 2
    for _ in range(9):
        f = 1450 + 900 * r.random(); t0 = r.random() * sec
        for k in range(r.integers(1, 5)): d.add(y, d.peakn(d.modes(d.pulse(0.0006), [f, f * 1.72, f * 2.61, f * 3.9], [0.7, 0.42, 0.3, 0.16], [1, 0.7, 0.5, 0.3], N(0.8))), N(t0 + 0.42 * k + 0.06 * r.random()), 0.10 * (0.4 + 0.6 * r.random()), True)
    for _ in range(6):
        m = N(0.7); u = np.linspace(0, 1, m); f = 170 + 90 * np.sin(np.pi * u) + 25 * d.drift(m, 12, 'cr', _); saw = 2 * ((np.cumsum(f) / SR) % 1) - 1; d.add(y, d.bp(saw * np.sin(np.pi * u) ** 2, 260, 1600) * np.clip(0.6 + 0.6 * d.drift(m, 30, 'crr', _), 0, 2), N(r.random() * sec), 0.13, True)
    return y


# ---------- wind and leaves
def wind(sec=40.0, kind='sea'):
    n = N(sec); out = []; gust = 0.38 * d.drift(n, 0.16, kind, 'g') + 0.18 * d.drift(n, 0.6, kind, 'g2')
    for c in range(2):
        g = np.clip(gust + 0.18 * d.drift(n, 0.9, kind, c), -1.2, 2.0); w = d.white(n, kind, 'w', c)
        y = d.cyc(lambda x: d.svf(x, np.tile(330 * 2 ** (1.0 * g), 2)[:len(x)], 0.55), w); y = d.unit(d.cyc(lambda x: d.hp(d.lp(x, 2600, 1), 45, 1), y)) * 10 ** (g * 0.33)
        y += 0.05 * d.unit(d.cyc(lambda x: d.svf(x, np.tile(820 * 2 ** (0.5 * g), 2)[:len(x)], 9.0, 'bp'), d.white(n, kind, 'wh', c))) * np.clip(g, 0, 2) ** 1.5; out.append(y)
    return np.stack(out, 1)
def leaves(sec=24.0, kind='palm'):
    """Palm fronds: stiff leaflets clattering, brighter and more separate than broad leaves."""
    n = N(sec); out = []; g = np.clip(0.8 + 0.32 * d.drift(n, 0.25, kind) + 0.18 * d.drift(n, 1.1, kind, 2), 0.3, 3)
    for c in range(2):
        r = d.rng(kind, c); x = np.zeros(n); k = r.integers(0, n, 26000 if kind == 'palm' else 40000); np.add.at(x, k, r.normal(size=len(k)) * np.minimum(5, r.pareto(2.0, len(k))) * g[k] ** 1.5)
        y = d.unit(d.cyc(lambda q: d.modes(q, [1900, 3100, 4700, 7000, 10500], 0.0022, [0.6, 1, 1, 0.8, 0.5]), x)) + 0.6 * d.noise(n, [(700, -14), (2500, -2), (5000, 0), (9000, -5), (16000, -18)], kind, c) * g; out.append(y)
    return np.stack(out, 1)


# ---------- rain and thunder
def rain(sec=20.0, kind='street'):
    r = d.rng('rain', kind); n = N(sec); out = []
    for c in range(1 if kind == 'roof' else 2):
        if kind == 'street':                                                       # the bed of thousands of drops, near drops on hard ground, puddle plinks
            y = d.noise(n, [(100, -24), (400, -16), (1200, -8), (3000, -2), (6500, 0), (11000, -3), (18000, -12)], 'r1', c) * (1 + 0.06 * d.drift(n, 3, 'r', c)); x = np.zeros(n); k = r.integers(0, n, int(420 * sec)); np.add.at(x, k, r.normal(size=len(k)) * np.minimum(6, r.pareto(1.7, len(k))))
            y = y + 0.55 * d.unit(d.cyc(lambda q: d.modes(q, [1300, 2700, 4600, 8200], [0.004, 0.003, 0.002, 0.0015], [0.4, 0.8, 1, 0.7]), x)) + 1.6 * bubbles(n, np.full(n, 34.0), ('plink', c), 1500, 6500) + 0.12 * d.noise(n, [(60, -4), (200, 0), (600, -10)], 'rl', c)
        elif kind == 'leaves': y = d.noise(n, [(200, -20), (900, -6), (2600, 0), (6000, -3), (13000, -14)], 'rv', c) * (1 + 0.1 * d.drift(n, 2, 'rv', c)); x = np.zeros(n); k = r.integers(0, n, int(300 * sec)); np.add.at(x, k, r.normal(size=len(k)) * np.minimum(5, r.pareto(1.8, len(k)))); y = y + 0.6 * d.unit(d.cyc(lambda q: d.modes(q, [700, 1500, 2600], [0.008, 0.005, 0.003], [1, 0.9, 0.6]), x))
        else:                                                                      # on the car roof, heard inside: every drop hits a thin damped panel
            x = np.zeros(n); k = r.integers(0, n, int(260 * sec)); np.add.at(x, k, np.minimum(7, r.pareto(1.6, len(k)) + 0.15)); x = np.convolve(np.r_[x, x[:60]], np.hanning(24), 'same')[:n]
            y = d.unit(d.cyc(lambda q: d.modes(q, [118, 187, 262, 355, 470, 640, 905, 1330, 2100], [0.05, 0.05, 0.045, 0.04, 0.032, 0.025, 0.018, 0.011, 0.006], [0.45, 0.7, 0.9, 1, 1, 0.9, 0.7, 0.55, 0.4]), x)) + 0.33 * d.noise(n, [(150, -8), (500, 0), (1500, -8), (5000, -22)], 'rr')
        out.append(d.unit(y))
    return out[0] if len(out) == 1 else np.stack(out, 1)
def drip(v):
    r = d.rng('drip', v); n = N(0.35); t = tt(n); y = np.zeros(n); d.add(y, d.pulse(0.0012), 0, 0.3)
    for k in range(r.integers(1, 4)): f = 700 + 1500 * r.random(); u = tt(N(0.12)); d.add(y, np.sin(2 * np.pi * f * u * (1 + 2.6 * u)) * np.exp(-u * 45), N(0.012 + 0.05 * k * r.random()), 0.6 + 0.4 * r.random())
    return d.fade(d.wet(y, d.room(0.5, 'drip', ch=1)[:, 0], 0.2)[:n], 0.0005, 0.12)
def thunder(v, near):
    """Every bend of the lightning channel sends an N-shaped shock; the far ends arrive later and duller, with echoes from clouds and town."""
    r = d.rng('thunder', v, near); sec = 9.0 if near else 12.0; n = N(sec); y = np.zeros(n); base = 260.0 if near else 1900.0; pos = np.array([0.0, base, 0.0]); segs = []
    for _ in range(900): pos = pos + np.array([r.normal() * 5, r.normal() * 5, 6.0]) + (np.array([14 * np.sin(_ / 90 + v), 9, 0]) if _ > 250 else 0); segs.append(np.linalg.norm(pos))
    segs = np.array(segs); t0 = (segs - segs.min()) / 343.0 + 0.02
    for s, t in zip(segs, t0):
        w = (0.0035 + 0.004 * r.random()) * (1 + s / 900.0); m = N(w); u = np.linspace(-1, 1, m); d.add(y, -u * np.minimum(1, (1 - np.abs(u)) * 12), N(t), (base / s) ** 1.1 * (0.35 + min(4, r.pareto(1.6))) * r.choice([-1, 1]))
    late = np.minimum(1, tt(n) / 1.2); y = d.svf(y, (5200 if near else 640) * np.exp(-tt(n) / (1.6 if near else 5)) + (150 if near else 110), 0.6); rum = d.noise(n, [(18, -4), (35, 0), (70, -3), (140, -12), (400, -30)], 'th', v, near) * np.convolve(np.abs(y), np.ones(N(0.09)) / N(0.09), 'same')
    y = d.unit(y) + 1.1 * d.unit(rum); ir = d.room(3.6, 'thunder', v, bright=0.28, size=5); st = d.wet(d.unit(y), ir, 0.55)[:n]; st = d.limit(d.unit(st, 0.2), -2, release=0.25) * d.env(n, (0, 1), (sec * 0.55, 0.9), (sec - 0.05, 0), (sec, 0))[:, None]; return d.fade(st.mean(1), 0.002, 1.0)


# ---------- birds and insects
def syrinx(pts, amp, key='', h2=0.12, h3=0.03, rough=0.0):
    """One bird note: pts = [(s, Hz)...], amp = [(s, level)...]"""
    n = N(pts[-1][0]); t = tt(n); p = np.array(pts, float); f = np.exp(np.interp(t, p[:, 0], np.log(p[:, 1]))); f = np.convolve(np.r_[np.full(200, f[0]), f, np.full(200, f[-1])], np.hanning(240) / np.hanning(240).sum(), 'same')[200:-200]
    if rough: f = f * (1 + rough * d.drift(n, 90, key))
    ph = 2 * np.pi * np.cumsum(f) / SR; a = np.array(amp, float); e = np.interp(t, a[:, 0], a[:, 1]); return (np.sin(ph) + h2 * np.sin(2 * ph) + h3 * np.sin(3 * ph)) * e
def bird(v):
    """Six small song birds, each with an own phrase."""
    r = d.rng('bird', v); y = np.zeros(N(2.6)); p = 0.02
    if v == 0:                                                                     # clear falling whistles, then quick ones
        for k in range(3): s = 0.30; d.add(y, syrinx([(0, 4300), (0.05, 3900), (s, 2100)], [(0, 0), (0.03, 1), (s * 0.7, 0.8), (s, 0)]), N(p)); p += 0.42
        for k in range(6): d.add(y, syrinx([(0, 2300), (0.06, 3300), (0.09, 2500)], [(0, 0), (0.015, 0.8), (0.06, 0.7), (0.09, 0)]), N(p)); p += 0.125
    elif v == 1:                                                                   # sparrow chatter
        for k in range(9): f = 3300 + 700 * r.random(); s = 0.05 + 0.03 * r.random(); d.add(y, syrinx([(0, f), (s * 0.4, f * 1.35), (s, f * 0.85)], [(0, 0), (0.006, 1), (s, 0)], (v, k), 0.25, 0.1, 0.01), N(p), 0.5 + 0.5 * r.random()); p += 0.13 + 0.12 * r.random()
    elif v == 2:                                                                   # mimic thrush: every little phrase twice or three times
        for g in range(3):
            f = 1900 + 1500 * r.random(); up = r.choice([0.72, 1.42]); s = 0.10 + 0.05 * r.random()
            for k in range(3): d.add(y, syrinx([(0, f), (s * 0.5, f * up), (s, f * (1.1 if up < 1 else 0.9))], [(0, 0), (0.012, 1), (s * 0.8, 0.8), (s, 0)], h2=0.18), N(p), 0.8); p += s + 0.055
            p += 0.16
    elif v == 3:                                                                   # trill
        for k in range(17): d.add(y, syrinx([(0, 5200), (0.028, 4100)], [(0, 0), (0.005, 1), (0.028, 0)]), N(p), min(1, 0.3 + k * 0.08)); p += 0.058
    elif v == 4:                                                                   # mourning dove: low, breathy, slow
        for s, a, f in ((0.55, 0.7, (470, 640, 500)), (0.42, 1, (505, 500, 490)), (0.42, 0.95, (500, 495, 485)), (0.45, 0.85, (498, 490, 470))): d.add(y, syrinx([(0, f[0]), (s * 0.5, f[1]), (s, f[2])], [(0, 0), (0.08, a), (s * 0.7, a), (s, 0)], h2=0.05), N(p), 0.9); p += s + 0.13
    else:                                                                          # thin contact calls
        for k in range(4): d.add(y, syrinx([(0, 6100), (0.04, 6900), (0.12, 6300)], [(0, 0), (0.01, 1), (0.12, 0)], h2=0.03), N(p), 0.7); p += 0.36 + 0.2 * r.random()
    y = y[:min(len(y), N(p + 0.55))]; return d.fade(d.wet(d.unit(y, 0.1), d.room(0.9, 'open', ch=1, bright=0.55)[:, 0], 0.18)[:len(y)], 0.002, 0.3)
def gull(v):
    """Gulls: a harsh, harmonic-rich cry, bent down at the end, shaped by a short vocal tract; alone or in a laughing row."""
    r = d.rng('gull', v); rowlen = [1, 5, 2, 7, 3][v]; y = np.zeros(N(0.62 * rowlen + 1.4)); p = 0.03
    for k in range(rowlen):
        s = (0.62 if rowlen < 3 else 0.30) * (0.85 + 0.3 * r.random()); n = N(s); u = np.linspace(0, 1, n); top = (880 + 160 * r.random()) * (1 - 0.03 * k); f = top * np.interp(u, [0, 0.12, 0.45, 1], [0.68, 1.0, 1.05, 0.62]) * (1 + 0.008 * d.drift(n, 45, 'g', v, k)); ph = 2 * np.pi * np.cumsum(f) / SR
        src = sum(np.sin(i * ph) * i ** -0.55 for i in range(1, 13)); src *= 1 + 0.35 * np.sin(ph / 2) * np.interp(u, [0, 0.2, 0.6, 1], [1, 0.1, 0.2, 1]); src += 0.25 * d.white(n, 'gn', v, k); x = 0.8 * d.svf(src, 1500 + 700 * np.sin(np.pi * u) ** 1.0, 3.2, 'bp') + 0.9 * d.svf(src, 2900 + 500 * np.sin(np.pi * u), 5, 'bp') + 0.12 * src
        d.add(y, x * np.interp(u, [0, 0.06, 0.5, 0.85, 1], [0, 1, 0.9, 0.4, 0]), N(p), (0.7 + 0.3 * r.random()) * (1 - 0.06 * k)); p += s + (0.05 if rowlen > 3 else 0.22)
    y = y[:N(p + 0.8)]; return d.fade(d.wet(d.unit(y, 0.1), d.room(1.1, 'open2', ch=1, bright=0.5)[:, 0], 0.22)[:len(y)], 0.002, 0.4)
def crickets(sec=24.0):
    """A warm night: many tree crickets and ground crickets, each with its own pitch, pulse rate, place and rests."""
    n = N(sec); y = np.zeros((n, 2)); r = d.rng('crickets'); t = tt(n)
    for k in range(26):
        ground = k % 3 != 0; f = (4150 + 750 * r.random()) if ground else (2850 + 500 * r.random()); chirp = round((2.1 + 0.9 * r.random()) * sec) / sec; ph = (t * chirp + r.random()) % 1; pulses = 3 + k % 2; duty = 0.34; pr = pulses / duty
        e = np.where(ph < duty, np.sin(np.pi * ((ph * pr) % 1)) ** 1.6 * (0.6 + 0.4 * np.minimum(1, ph / duty * 2)), 0) if ground else np.sin(np.pi * ((t * round(46 * sec) / sec) % 1)) ** 2 * 0.6
        rest = np.clip(1.4 * d.drift(n, 0.12, 'rest', k) + 1.0, 0, 1); dist = 1 / (1 + 5 * r.random() ** 1.5); c = np.sin(2 * np.pi * d.cycles(n, f * (1 + 0.0015 * d.drift(n, 2, 'cf', k)))); y += d.pan((c + 0.08 * np.sin(2 * np.arcsin(np.clip(c, -1, 1)))) * e * rest, r.uniform(-1, 1)) * dist
    y = d.unit(y) + 0.10 * d.noise(n, [(1500, -30), (3500, -4), (4600, 0), (6000, -6), (9000, -24)], 'crn', ch=2); return d.unit(d.conv(y, d.room(0.5, 'night', bright=0.5), True)) * 0.35 + d.unit(y)
def frogs(sec=24.0):
    n = N(sec); y = np.zeros((n, 2)); r = d.rng('frogs'); t = tt(n)
    for k in range(7):
        f = 2500 + 500 * r.random(); per = round((1.5 + 0.5 * r.random()) * sec) / sec; ph = (t * per + r.random()) % 1; e = np.where(ph < 0.16, np.sin(np.pi * np.clip(ph / 0.16, 0, 1)) ** 0.6, 0) * np.clip(1.3 * d.drift(n, 0.1, 'fr', k) + 0.5, 0, 1)
        g = np.sin(2 * np.pi * d.cycles(n, f + 0 * t) + 0.9 * np.sin(2 * np.pi * d.cycles(n, 118 + 20 * k * 0.3 + 0 * t))) * (0.6 + 0.4 * np.sin(2 * np.pi * d.cycles(n, 59 + 3 * k + 0 * t))); y += d.pan(g * e, r.uniform(-0.9, 0.9)) / (1 + 3 * r.random())
    return d.unit(y)
def cicadas(sec=20.0):
    n = N(sec); out = []
    for c in range(2): swell = np.clip(0.75 + 0.25 * d.drift(n, 0.22, 'cic', c // 2), 0.3, 2); y = d.noise(n, [(3000, -40), (5000, -8), (6200, 0), (7800, -4), (10500, -22), (15000, -40)], 'cic', c) * (0.55 + 0.45 * np.sin(2 * np.pi * d.cycles(n, 173 + 4 * d.drift(n, 1, 'cc', c)))) * swell; out.append(y)
    return d.unit(np.stack(out, 1))


# ---------- town and people
def city(sec=40.0, night=False):
    """Traffic far away: hundreds of tyres and engines blurred by the streets, single cars swelling up, plant on the roofs."""
    n = N(sec); out = []; r = d.rng('city', night); t = tt(n); passes = [(r.random() * sec, 2.5 + 3 * r.random(), r.random(), 0.4 + r.random()) for _ in range(5 if night else 13)]
    for c in range(2):
        y = d.noise(n, [(28, -6), (55, 0), (110, -2), (250, -7), (500, -14), (1000, -20), (2000, -31), (4500, -48), (12000, -70)] if not night else [(28, -3), (55, 0), (110, -4), (250, -11), (600, -19), (1500, -30), (4000, -50), (12000, -70)], 'city', night, c) * (1 + 0.14 * d.drift(n, 0.4, 'cy', c))
        for p, w, side, a in passes:
            dt = (t - p + sec / 2) % sec - sec / 2; e = 1 / (1 + (dt / w * 2.2) ** 2) ** 1.4; b = d.noise(n, [(50, -3), (120, 0), (400, -8), (900, -7), (2000, -20), (5000, -40)], 'pass', p, c); y = y + b * e * a * 0.9 * (side if c else 1 - side)
        for f, g in ((59.7, 0.10), (119.4, 0.07), (238.8, 0.02)): y = y + g * np.sin(2 * np.pi * d.cycles(n, f + 0 * t) + c)
        out.append(d.unit(y))
    return np.stack(out, 1)
def hum(kind):
    n = N(4.0); t = tt(n)
    if kind == 'neon': y = sum(np.sin(2 * np.pi * d.cycles(n, 120.0 * k + 0 * t) + k * k) * k ** -0.75 * (1 if k % 2 else 0.6) for k in range(1, 40)); return d.cyc(lambda x: d.eq(d.hp(x, 160), ('peak', 2400, 1.2, 8)), y * (1 + 0.12 * d.drift(n, 13, 'neon')) + 0.5 * d.noise(n, [(1000, -14), (4000, 0), (9000, -8)], 'neon'))
    y = 0.8 * d.noise(n, [(60, -6), (150, 0), (420, -5), (900, -10), (2200, -20), (7000, -40)], 'ac')                                                      # air conditioner on a wall
    for k, g in ((1, 0.5), (2, 0.9), (3, 0.25), (4, 0.4), (6, 0.15)): y = y + g * np.sin(2 * np.pi * d.cycles(n, 58.5 * k + 0 * t) + k)
    return y + 0.25 * np.sin(2 * np.pi * d.cycles(n, 147.0 + 0 * t)) * (1 + 0.3 * d.drift(n, 6, 'ac'))
def fountain(): n = N(12.0); return d.noise(n, [(120, -16), (400, -6), (1000, 0), (2600, -2), (6000, -6), (14000, -18)], 'fo') * (1 + 0.12 * d.drift(n, 5, 'fo')) + 2.2 * bubbles(n, np.full(n, 420.0), ('fo',), 500, 3800)


def plane():
    """A small propeller plane pulling a banner along the beach: blade tones drifting down as it passes, from left to right."""
    n = N(26.0); t = tt(n); x = (t - 13.0) * 52.0; dist = np.hypot(x, 420.0); rate = 1 / (1 + 52.0 * x / dist / 343.0); f = 84.0 * rate * (1 + 0.003 * d.drift(n, 0.6, 'plane')); ph = np.cumsum(f) / SR; y = np.zeros(n); r = d.rng('plane')
    for k in range(1, 15): y += np.sin(2 * np.pi * k * ph + 6.28 * r.random()) * k ** -0.55 * (1 + 0.25 * d.drift(n, 7, 'plane', k)) + 0.35 * np.sin(2 * np.pi * (k + 0.5) * ph + k) * k ** -0.8
    y = d.unit(y) + 0.5 * d.noise(n, [(80, -4), (300, 0), (900, -8), (3000, -26)], 'plane') * (1 + 0.4 * np.sin(2 * np.pi * ph)); g = (420.0 / dist) ** 1.6; y = d.svf(y, 260 + 1500 * g ** 2, 0.7) * g * d.env(n, (0, 0), (3, 1), (23, 1), (26, 0)); w = d.conv(y, d.room(1.4, 'sky', bright=0.4))[:n]; return d.fade(d.pan(d.unit(y, 0.1), 0.75 * x / dist) + 0.35 * d.unit(w, 0.1), 0.05, 0.5)
def ship():
    """A freighter far out, answering itself from the shore."""
    n = N(9.0); t = tt(n); y = np.zeros(n)
    for f, a in ((116.5, 1.0), (146.8, 0.75)):
        ph = np.cumsum(f * (1 - 0.05 * np.exp(-t / 0.12) - 0.04 * np.clip((t - 2.7) / 0.3, 0, 1))) / SR
        for k in range(1, 12): y += a * np.sin(2 * np.pi * k * ph + k) * k ** -0.9
    y = d.lp(d.sat(d.unit(y, 0.3), 1.4), 620, 2) * d.env(n, (0, 0), (0.12, 0.7), (0.5, 1), (2.7, 1), (3.0, 0)); return d.fade(d.wet(y * 0.6, d.room(4.2, 'bay', bright=0.25, size=6, pre=0.05), 1.0)[:n], 0.01, 2.0)
def sprinkler():
    """An impact sprinkler on a lawn: the arm knocks the jet nine times, then runs back."""
    n = N(8.0); y = 0.18 * d.noise(n, [(500, -12), (2000, -2), (5000, 0), (10000, -6)], 'spk'); p = 0.05; k = 0
    while p < 7.85:
        back = p > 6.6; m = N(0.05 if back else 0.15); u = np.linspace(0, 1, m); d.add(y, d.bp(d.white(m, 'spk', k), 1800, 9500) * np.interp(u, [0, 0.06, 0.4, 1], [0, 1, 0.45, 0]) ** 1.3, N(p), 0.42 if back else 0.62, True); d.add(y, d.peakn(d.modes(d.pulse(0.0008), [1250, 2700, 4100], [0.02, 0.014, 0.01], [1, 0.7, 0.4], N(0.05))), N(p), 0.35 if back else 0.6, True); p += 0.062 if back else 0.262; k += 1
    return y


VOWELS = [(730, 1090, 2440), (270, 2290, 3010), (300, 870, 2240), (530, 1840, 2480), (570, 840, 2410), (440, 1020, 2240), (660, 1720, 2410), (390, 1990, 2550)]
def crowd(sec=24.0, people=44, key='crowd', laugh=True):
    """People talking a few metres away. Every voice has pitch melody, syllables, moving vowels and breath sounds, but no words."""
    keep = N(sec); xf = N(1.5); sec += 1.5; n = N(sec); y = np.zeros((n, 2)); r = d.rng(key); k = 32; m = n // k + 2; ts = np.arange(m) * k / SR
    for p in range(people):
        woman = r.random() < 0.5; f0 = (205 if woman else 115) * (0.88 + 0.28 * r.random()); scale = 1.16 if woman else 1.0; ev = []; q = r.random() * 2.0
        while q < sec + 1:                                                         # talk in phrases with pauses
            for _ in range(r.integers(4, 13)): s = 0.11 + 0.13 * r.random(); ev.append((q, s, r.integers(len(VOWELS)), 0.5 + 0.5 * r.random())); q += s
            q += 0.4 + 2.6 * r.random()
        a = np.zeros(m); F = np.zeros((3, m)); fr = np.zeros(m); last = VOWELS[0]
        for q0, s, v, g in ev:
            i, j = int(q0 * SR / k), int((q0 + s) * SR / k); i, j = min(i, m), min(j, m)
            if j <= i: continue
            u = np.linspace(0, 1, j - i); a[i:j] = g * np.sin(np.pi * u) ** 0.7; F[:, i:j] = (np.array(last)[:, None] * (1 - np.minimum(1, u * 2.5)) + np.array(VOWELS[v])[:, None] * np.minimum(1, u * 2.5)); last = VOWELS[v]
            if r.random() < 0.35: fr[i:i + max(1, (j - i) // 3)] = 0.5 * r.random()
        ip = lambda z: np.interp(np.arange(n), np.arange(m) * k, z); amp = ip(a); pitch = f0 * (1 + 0.10 * d.drift(n, 1.2, key, p) + 0.02 * d.drift(n, 6, key, p, 2)); ph = np.cumsum(pitch) / SR % 1.0
        src = np.where(ph < 0.6, np.sin(np.pi * ph / 0.6) ** 2, 0); src = np.diff(src, prepend=0) * 9 + 0.02 * d.white(n, key, p); x = np.zeros(n)
        for b, (gain, Q) in enumerate(((1.0, 6), (1.7, 9), (1.3, 11))): x += gain * d.svf(src, np.maximum(150, ip(np.where(F[b] == 0, 500 * (b + 1), F[b])) * scale), Q, 'bp')
        x = x * amp + 0.03 * d.bp(d.white(n, key, p, 'f'), 3200, 7500) * ip(np.convolve(fr, np.hanning(40) / np.hanning(40).sum(), 'same')); y += d.pan(d.unit(x), r.uniform(-1, 1)) / (1 + 2.5 * r.random())
    a = np.linspace(0, np.pi / 2, xf)[:, None]; y[:xf] = y[:xf] * np.sin(a) + y[keep:] * np.cos(a); y = y[:keep]
    return d.unit(d.cyc(lambda x: d.eq(d.lp(x, 6500, 1), ('peak', 230, 0.9, -5), ('peak', 640, 0.9, 6), ('peak', 1700, 0.8, 5)), y)) + 0.35 * d.unit(d.conv(y, d.room(0.8, key, bright=0.4), True))
