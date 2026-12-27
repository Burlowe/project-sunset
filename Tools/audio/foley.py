"""Feet, bodies, cloth, small things. A step is heel, then ball, then a little scuff; the ground decides how each of them sounds."""
import numpy as np
import dsp as d
from dsp import SR, N, tt


def grains(n, count, span, lo, hi, key, skew=1.6, power=2.0):
    """A handful of tiny collisions: sand, gravel, dry grass."""
    r = d.rng('grains', *key); y = np.zeros(n)
    for _ in range(count): p = N(span * r.random() ** skew); m = N(0.0012 + 0.004 * r.random()); f = lo * (hi / lo) ** r.random(); u = tt(m); d.add(y, np.sin(2 * np.pi * f * u + 6.28 * r.random()) * np.exp(-u * 900), p, min(5, r.pareto(power)) * r.choice([-1, 1]))
    return y
def burst(n, a, h, r, lo, hi, *key): return d.bp(d.white(n, *key), lo, hi, 1) * d.env(n, (0, 0), (a, 1), (a + h, 0.7), (a + h + r, 0), (n / SR + 1, 0)) ** 1.5
#          thud: Hz, seconds, level | tap modes, T60, level | noise lo, hi, length, level | grains count, lo, hi, level
GROUND = {
    'concrete': dict(thud=(150, 0.028, 0.26), tap=([720, 1380, 2350, 3700, 5600], 0.012, 1.0), hiss=(900, 7000, 0.035, 0.20), grit=(16, 2500, 9000, 0.10), roll=0.45),
    'asphalt': dict(thud=(135, 0.028, 0.28), tap=([520, 1050, 1900, 3100], 0.009, 0.65), hiss=(700, 5500, 0.05, 0.34), grit=(60, 2200, 9000, 0.20), roll=0.5),
    'tile': dict(thud=(170, 0.024, 0.16), tap=([1150, 2300, 3650, 5400, 7800], 0.02, 1.2), hiss=(2000, 9000, 0.02, 0.12), grit=(6, 3500, 9000, 0.06), roll=0.5),
    'sand': dict(thud=(95, 0.04, 0.34), tap=([260, 430], 0.012, 0.15), hiss=(450, 4200, 0.15, 0.55), grit=(420, 1500, 7500, 0.34), roll=0.75),
    'grass': dict(thud=(105, 0.036, 0.34), tap=([300, 520], 0.012, 0.15), hiss=(1500, 8500, 0.12, 0.34), grit=(150, 2800, 10500, 0.24), roll=0.7),
    'gravel': dict(thud=(120, 0.03, 0.26), tap=([610, 1500, 2700], 0.008, 0.4), hiss=(900, 6500, 0.10, 0.3), grit=(150, 1100, 6500, 0.75), roll=0.7),
    'wood': dict(thud=(92, 0.06, 0.36), tap=([128, 214, 345, 560, 890, 1500, 2600], 0.055, 1.1), hiss=(700, 4000, 0.03, 0.10), grit=(8, 2500, 7000, 0.05), roll=0.55),
    'metal': dict(thud=(140, 0.035, 0.2), tap=([228, 415, 690, 1130, 1790, 2640, 3900, 5500], 0.20, 0.9), hiss=(1500, 8000, 0.03, 0.12), grit=(10, 3000, 9000, 0.06), roll=0.5),
}


def step(ground, v):
    if ground == 'water': return splash(v, 0.55)
    g = GROUND[ground]; r = d.rng('step', ground, v); n = N(0.55 if ground in ('metal', 'wood') else 0.42); y = np.zeros(n); gap = 0.062 + 0.03 * r.random()
    for part, (t0, w) in enumerate(((0.0, 1.0), (gap, g['roll'] * (0.8 + 0.4 * r.random())))):
        q = 2 ** (0.12 * r.normal()) * (1.12 if part else 1); f, len_, lev = g['thud']; m = N(0.2); u = tt(m); heel = np.sin(2 * np.pi * np.cumsum(f * q * (0.75 + 0.6 * np.exp(-u / 0.012))) / SR) * np.exp(-u * 6.9 / (len_ * 3.2)) * np.minimum(1, u / 0.0015); d.add(y, heel, N(t0), lev * w)
        fm, tm, lt = g['tap']; fm = np.array(fm) * q * (1 + 0.05 * r.normal(size=len(fm))); tap = d.modes(d.pulse(0.0011 if ground in ('tile', 'metal') else 0.0018), fm, tm * (fm[0] / fm) ** 0.5, (0.5 + 0.5 * r.random(len(fm))), N(0.4)); d.add(y, d.peakn(tap), N(t0), 0.55 * lt * w)
        lo, hi, ln, lh = g['hiss']; d.add(y, d.peakn(burst(N(ln * 3 + 0.03), 0.004 + 0.25 * ln * part, ln * 0.35, ln, lo, hi, 'st', ground, v, part)), N(t0), lh * w)
        c, lo, hi, lg = g['grit']; k = N(ln * 2 + 0.1); d.add(y, d.peakn(grains(k, int(c * w) + 1, ln * 1.7 + 0.03, lo, hi, (ground, v, part))), N(t0), lg * w)
    if ground == 'wood' and v % 3 == 1:                                                # now and then a board complains
        m = N(0.16); u = np.linspace(0, 1, m); saw = 2 * ((np.cumsum(420 + 160 * u + 30 * d.drift(m, 40, 'creak', v)) / SR) % 1) - 1; d.add(y, d.bp(saw, 500, 2600) * np.sin(np.pi * u) ** 2, N(0.09), 0.06)
    return d.fade(y, 0.0006, 0.09)
def splash(v, size=1.0):
    r = d.rng('splash', v, size); n = N(0.5 + 0.6 * size); y = 0.6 * d.unit(burst(n, 0.008, 0.05 * size, 0.28 * size, 500, 6500, 'sp', v), 0.1); d.add(y, d.svf(d.white(N(0.25), 'sp2', v), np.linspace(1100, 260, N(0.25)), 1.2, 'bp') * d.decay(N(0.25), 0.22, 0.004), 0, 0.22)
    for _ in range(int(34 * size) + 8): f = 480 + 2600 * r.random() ** 2; u = tt(N(0.05)); d.add(y, np.sin(2 * np.pi * f * u * (1 + 5 * u)) * np.exp(-u * (50 + f / 25)), N(0.02 + 0.32 * size * r.random() ** 1.5), 0.05 + 0.10 * r.random())
    return d.fade(y, 0.002, 0.2)
def land(ground, v): s = step(ground, v); n = N(0.6); y = np.zeros(n); u = tt(n); y += np.sin(2 * np.pi * np.cumsum(88 * (0.7 + 0.7 * np.exp(-u / 0.02))) / SR) * d.decay(n, 0.22, 0.002) * 0.7; d.add(y, d.peakn(s), 0, 0.7); d.add(y, d.peakn(step(ground, v + 11)), N(0.028), 0.55); return d.fade(y, 0.0006, 0.15)
def cloth(v, sec=0.28):
    r = d.rng('cloth', v); n = N(sec); x = d.svf(d.white(n, 'cl', v), 1700 + 1500 * r.random() + 900 * d.drift(n, 9, 'cl', v), 0.8, 'bp'); return d.fade(x * np.sin(np.pi * np.linspace(0, 1, n) ** (0.5 + 0.5 * r.random())) ** 1.5 * np.clip(1 + 0.6 * d.drift(n, 28, 'cl2', v), 0, 3) + 0.1 * grains(n, 40, sec * 0.9, 2500, 9000, ('cloth', v), 1.0), 0.01, 0.05)
def whoosh(v, heavy=False):
    n = N(0.30 if heavy else 0.22); u = np.linspace(0, 1, n); e = np.exp(-((u - 0.55) / 0.2) ** 2); return d.fade(d.svf(d.white(n, 'wh', v), (420 if heavy else 650) + (1500 if heavy else 2600) * e, 1.5, 'bp') * e, 0.01, 0.03)
def punch(v):
    """Knuckles on a jacket: a dull body blow, a slap of cloth and skin, no Hollywood."""
    r = d.rng('punch', v); n = N(0.34); u = tt(n); f = 118 * 2 ** (0.18 * r.normal()); y = 0.72 * np.sin(2 * np.pi * np.cumsum(f * (0.65 + 0.9 * np.exp(-u / 0.014))) / SR) * d.decay(n, 0.13, 0.0012)
    y += 0.5 * d.peakn(d.bp(d.white(n, 'pu', v), 380, 1700) * d.decay(n, 0.055, 0.0008)) + 0.34 * d.peakn(d.bp(d.white(n, 'pu2', v), 1600, 5200) * d.decay(n, 0.024, 0.0004)); y += 0.16 * d.peakn(d.modes(d.pulse(0.002), [240, 390, 610], [0.05, 0.04, 0.03], [1, 1, 0.6], n)); d.add(y, d.peakn(cloth(v + 40, 0.16)), N(0.03), 0.10); return d.fade(d.sat(y, 1.6), 0.0004, 0.08)
def fall(v):
    r = d.rng('fall', v); n = N(0.95); y = np.zeros(n)
    for t0, g, f in ((0.0, 0.7, 96), (0.13 + 0.05 * r.random(), 1.0, 74), (0.31 + 0.08 * r.random(), 0.45, 110)):
        m = N(0.4); u = tt(m); d.add(y, np.sin(2 * np.pi * np.cumsum(f * (0.7 + 0.6 * np.exp(-u / 0.02))) / SR) * d.decay(m, 0.2, 0.002) + 0.35 * d.peakn(d.lp(d.white(m, 'fa', v, t0), 900) * d.decay(m, 0.09, 0.001)), N(t0), g); d.add(y, d.peakn(cloth(v * 7 + int(t0 * 50), 0.24)), N(t0), 0.16 * g)
    return d.fade(y, 0.001, 0.2)
def bodyhit(v): y = np.zeros(N(0.8)); d.add(y, punch(v + 20), 0, 1.0); d.add(y, d.peakn(d.modes(d.pulse(0.004), [74, 138, 205, 420, 860], [0.2, 0.16, 0.12, 0.06, 0.03], [1, 0.9, 0.6, 0.35, 0.2], N(0.5))), N(0.004), 0.75); d.add(y, d.peakn(fall(v)), N(0.10), 0.22); return d.fade(y, 0.0005, 0.15)
def breath(v):
    """Air pushed out by effort or pain. Unvoiced on purpose: a synthetic voice would sound worse than none."""
    r = d.rng('breath', v); n = N(0.26 + 0.12 * r.random()); u = np.linspace(0, 1, n); e = np.interp(u, [0, 0.07, 0.3, 1], [0, 1, 0.55, 0]) ** 1.3; s = d.white(n, 'br', v); f1, f2 = 620 * (1 + 0.2 * r.normal()), 1350 * (1 + 0.12 * r.normal()); return d.fade((d.svf(s, f1 * (1.2 - 0.4 * u), 5, 'bp') + 0.8 * d.svf(s, f2 * (1.1 - 0.2 * u), 7, 'bp') + 0.35 * d.svf(s, 2700, 5, 'bp') + 0.06 * d.hp(s, 4000)) * e, 0.004, 0.06)
def coins(v, count=7):
    r = d.rng('coins', v); n = N(0.75); y = np.zeros(n); p = 0.0
    for k in range(count): f = 3300 + 2300 * r.random(); d.add(y, d.modes(d.pulse(0.0004), f * np.array([1, 1.38, 1.83, 2.46]), [0.26, 0.18, 0.12, 0.08], [1, 0.8, 0.7, 0.4], N(0.4)), N(p), (0.4 + 0.6 * r.random()) * (1 - 0.07 * k)); p += 0.018 + 0.05 * r.random()
    return d.fade(y, 0.0004, 0.2)
def paper(v): n = N(0.42); y = np.zeros(n); r = d.rng('paper', v); [d.add(y, d.peakn(d.bp(d.white(N(0.05), 'pa', v, k), 1600, 9000) * d.env(N(0.05), (0, 0), (0.004, 1), (0.05, 0)) ** 2), N(0.02 + 0.052 * k + 0.012 * r.random()), 0.5 + 0.5 * r.random()) for k in range(6)]; return d.fade(y, 0.001, 0.05)
def shop_bell():
    n = N(1.6); y = np.zeros(n)
    for t0, g in ((0, 1), (0.11, 0.6), (0.27, 0.35)): d.add(y, d.modes(d.pulse(0.0005), [2093, 4310, 6480, 8820], [1.1, 0.7, 0.4, 0.25], [1, 0.6, 0.4, 0.2], n), N(t0), g)
    return d.fade(y, 0.0005, 0.4)
def lock(): n = N(0.5); y = np.zeros(n); [d.add(y, d.peakn(d.modes(d.pulse(0.0008), [900 + 300 * k, 2100, 3700, 5200], [0.03, 0.02, 0.015, 0.01], [0.8, 1, 0.7, 0.4], N(0.1))), N(t0), g) for k, (t0, g) in enumerate(((0.0, 0.5), (0.09, 0.8), (0.21, 1.0)))]; return d.fade(y, 0.0005, 0.1)
def heavy(v): y = np.zeros(N(0.42)); d.add(y, punch(v + 50), 0, 1.0); u = tt(N(0.36)); d.add(y, np.sin(2 * np.pi * np.cumsum(82 * (0.7 + 0.8 * np.exp(-u / 0.02))) / SR) * d.decay(len(u), 0.2, 0.0015), 0, 0.7); d.add(y, d.peakn(d.bp(d.white(N(0.1), 'hv', v), 700, 3000) * d.decay(N(0.1), 0.05, 0.0006)), N(0.004), 0.35); return d.fade(d.sat(y, 1.8), 0.0004, 0.08)
def panel(v):
    """A fist on a car door."""
    r = d.rng('panel', v); n = N(0.55); y = d.peakn(d.modes(d.pulse(0.0035), np.array([112, 168, 241, 356, 520, 810, 1240]) * (1 + 0.03 * r.normal()), [0.28, 0.24, 0.18, 0.12, 0.08, 0.05, 0.03], [1, 0.9, 0.8, 0.6, 0.45, 0.3, 0.2], n)); d.add(y, d.peakn(punch(v + 70)), 0, 0.45); return d.fade(y, 0.0005, 0.12)
def block(v): y = np.zeros(N(0.26)); d.add(y, d.peakn(d.modes(d.pulse(0.003), [170, 290, 460], [0.05, 0.04, 0.03], [1, 0.8, 0.5], N(0.2))), 0, 0.8); d.add(y, d.peakn(d.bp(d.white(N(0.08), 'bl', v), 500, 2800) * d.decay(N(0.08), 0.045, 0.0008)), 0, 0.55); d.add(y, d.peakn(cloth(v + 80, 0.18)), N(0.015), 0.2); return d.fade(y, 0.0005, 0.06)
def vault(v, climb=False):
    """Two palms on the wall, cloth, a shoe that scrapes over it."""
    n = N(0.75 if climb else 0.55); y = np.zeros(n); r = d.rng('vault', v, climb)
    for t0, g in ((0.0, 1.0), (0.05 + 0.03 * r.random(), 0.7)): d.add(y, d.peakn(d.modes(d.pulse(0.0025), [190, 330, 620], [0.04, 0.03, 0.02], [1, 0.8, 0.6], N(0.12))) + 0.8 * d.peakn(d.bp(d.white(N(0.12), 'vp', v, t0), 900, 4200) * d.decay(N(0.12), 0.05, 0.0008)), N(t0), 0.6 * g)
    d.add(y, d.peakn(cloth(v + 90, 0.36)), N(0.08), 0.32); m = N(0.2); s = d.svf(d.white(m, 'sc', v), 1500 + 900 * d.drift(m, 12, 'sc', v), 1.1, 'bp') * np.sin(np.pi * np.linspace(0, 1, m)) ** 1.2; d.add(y, d.peakn(s), N(0.22 if not climb else 0.34), 0.34); d.add(y, d.peakn(step('concrete', v + 20)), N(0.33 if not climb else 0.5), 0.4); return d.fade(y, 0.0008, 0.1)
def jump(v): y = np.zeros(N(0.34)); d.add(y, d.peakn(cloth(v + 95, 0.26)), 0, 0.5); m = N(0.09); d.add(y, d.peakn(d.bp(d.white(m, 'jp', v), 700, 5200) * np.sin(np.pi * np.linspace(0, 1, m)) ** 1.5), N(0.01), 0.6); return d.fade(y, 0.002, 0.06)
