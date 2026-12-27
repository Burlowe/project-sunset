"""Everything a car says: engines, tyres, wind, horns, siren, doors, crashes.

Engine model: every cylinder firing is a pressure pulse at its real crank angle, with its own strength and small errors from
cycle to cycle. The pulses run through primary pipes, a reflecting tail pipe and one or two expansion chambers (all as complex
transfer functions over the whole loop, so the loop is exactly periodic), then through saturation. Induction, valve gear,
block knock and turbulence are separate layers. rpm, load and geometry are the only differences between two loops.
"""
import numpy as np
import dsp as d
from dsp import SR, N, tt, db

# fire: crank angle (deg of 720) of every firing, per exhaust bank. pipe: primary, tail (m). boxes: silencers (length m, area ratio).
ENGINES = {
    'small4': dict(rpm=[850, 1600, 2600, 3800, 5200, 6600], fire=[[0, 180, 360, 540]], pipe=(0.55, 1.5), boxes=[(0.34, 7), (0.22, 5)], uneven=0.10, rough=0.07, body=0.9, crack=0.36, rasp=0.5, intake=(1.0, [145, 310, 640]), mech=1.0, knock=0.16, tail_lp=5200, sat=1.5, whine=0.0),
    'sedan': dict(rpm=[700, 1400, 2200, 3200, 4500, 6000], fire=[[0, 240, 480], [120, 360, 600]], pipe=(0.7, 2.3), boxes=[(0.52, 11), (0.36, 9)], uneven=0.05, rough=0.045, body=1.1, crack=0.17, rasp=0.28, intake=(0.7, [110, 235, 480]), mech=0.6, knock=0.07, tail_lp=2600, sat=1.0, whine=0.12),
    'v8': dict(rpm=[750, 1500, 2400, 3500, 5000, 6800], fire=[[0, 270, 450, 540], [90, 180, 360, 630]], pipe=(0.8, 1.9), boxes=[(0.42, 5), (0.27, 3.2)], uneven=0.14, rough=0.085, body=1.25, crack=0.5, rasp=0.45, intake=(1.15, [95, 210, 430]), mech=0.6, knock=0.10, tail_lp=6200, sat=2.1, whine=0.0),
    'diesel': dict(rpm=[700, 1150, 1700, 2400, 3200, 4200], fire=[[0, 180, 360, 540]], pipe=(0.6, 2.6), boxes=[(0.46, 8)], uneven=0.12, rough=0.09, body=1.2, crack=0.2, rasp=0.25, intake=(0.5, [90, 190, 380]), mech=1.3, knock=1.0, tail_lp=2300, sat=1.2, whine=0.5),
}


def _chamber(f, length, m, c=510.0):
    k = 2 * np.pi * f / c * (1 - 0.012j) - 1j * 0.0009 * np.sqrt(f); return 1 / (np.cos(k * length) + 0.5j * (m + 1 / m) * np.sin(k * length))
def _pipe(f, length, refl, c=510.0):
    """Quarter-wave pipe: part of the pulse comes back from the open end, inverted and duller."""
    r = refl * np.exp(-(f / 1900.0) ** 1.2); return 1 / (1 + r * np.exp(-2j * np.pi * f * 2 * length / c))
def _res(f, fr, q): return (1j * f * fr / q) / (fr * fr - f * f + 1j * f * fr / q)
def _filt(x, H): return np.fft.irfft(np.fft.rfft(x) * H, len(x))


def engine(kind, i, load):
    """One loop of about 3 s. load 1: foot down, 0: foot off."""
    s = ENGINES[kind]; rpm = s['rpm'][i]; hi = i / (len(s['rpm']) - 1); per = 120.0 / rpm * SR; ncyc = int(np.ceil((6.0 if i == 0 else 3.0) * SR / per)); n = int(round(ncyc * per)); per = n / ncyc
    r = d.rng('engine', kind, i, load); f = np.fft.rfftfreq(n, 1 / SR); f[0] = 1e-3; idle = i == 0
    rough = s['rough'] * (1.7 if idle else 1.0) * (1.0 if load else 1.7); out = np.zeros(n); flow = np.zeros(n); hits = np.zeros(n); suck = np.zeros(n)
    width = (0.0011 + 0.115 * 60 / rpm) * SR; sharp = (0.00022 if load else 0.0005) * SR * (1.4 if kind in ('sedan', 'diesel') else 1.0)
    wander = 0.012 * d.drift(n, 1.3, kind, i, load) * (1.6 if idle else 0.6)          # the idle hunts a little
    for b, angles in enumerate(s['fire']):
        bank = np.zeros(n)
        for c, ang in enumerate(angles):
            own = 1 + s['uneven'] * r.normal(); lag = (r.normal() * 0.004 + b * 0.0015) * per; cyl = np.zeros(n)
            for k in range(ncyc):
                a = own * (1 + rough * r.normal()); a *= 0.35 if (not load and hi > 0.25 and r.random() < 0.10) else 1.0
                p = (k + ang / 720.0) * per + lag + r.normal() * 0.0018 * per * (1.6 if idle else 1); p += wander[int(p) % n] * per * 0.25
                q = int(np.floor(p)); m = np.arange(int(width * 5) + 8); u = np.maximum(0, m - (p - q))
                blow = (u / sharp) * np.exp(1 - u / sharp) * s['crack'] * (1.0 if load else 0.35) + (1 - np.exp(-u / (sharp * 1.5))) * np.exp(-u / width) * s['body']
                d.add(cyl, blow, q, a, True); d.add(hits, np.array([1.0, -0.6]) * a, q, 1, True)
                v = np.arange(int(per * 0.25)); d.add(suck, np.sin(np.pi * v / len(v)) ** 1.5 * (0.8 + 0.2 * r.random()), p + per * 0.5, 1, True)
            bank += _filt(cyl, np.exp(-2j * np.pi * f * s['pipe'][0] * (1 + 0.13 * c + 0.05 * b) / 510.0) * _pipe(f, s['pipe'][0] * (1 + 0.13 * c), 0.35))
        H = _pipe(f, s['pipe'][1] * (1 + 0.06 * b), 0.62)
        for L, m in s['boxes']: H = H * (0.25 * db(-6 * (1 - load)) + 0.75 * _chamber(f, L * (1 + 0.04 * b), m))    # part of the sound leaks past the silencer
        H = H * (f / 90.0) / np.sqrt(1 + (f / 90.0) ** 2) / np.sqrt(1 + (f / (s['tail_lp'] * (0.35 + 0.65 * load) * (0.6 + 0.5 * hi))) ** 2)
        out += _filt(bank, H) * (1.0 if b == 0 else 0.86); flow += bank
    out = d.unit(out); flow = np.maximum(0, _filt(flow - flow.mean(), 1 / (1 + 1j * f / 700)) / flow.std() + 0.7)
    drive = s['sat'] * (0.5 + 0.7 * load + 0.4 * hi * load); out = d.unit(d.cyc(lambda x: d.sat(x, drive, 0.22), out) if drive > 0.2 else out); out = _filt(out, f / np.sqrt(f * f + 28.0 ** 2))
    jet = d.noise(n, [(100, -30), (500, -8), (1300, 0), (3000, -3), (7000, -14), (16000, -34)], kind, i, load) * flow ** 1.4                     # gas rushing out in puffs
    g_in, modes = s['intake']; Hi = sum(_res(f, m, 5 + 2 * j) * (0.9 ** j) for j, m in enumerate(modes)); air = suck - suck.mean()
    air = d.unit(_filt(air, Hi)) + 0.35 * d.unit(_filt(d.noise(n, [(60, -10), (400, 0), (1500, -8), (6000, -26)], 'in', kind, i) * (0.3 + suck / suck.max()), 0.25 + Hi))
    block = d.cyc(lambda x: d.modes(x, [430, 760, 1180, 1730, 2450, 3380], [0.05, 0.04, 0.028, 0.02, 0.014, 0.01], [0.5, 0.8, 1, 1.0, 0.75, 0.5]), hits)
    knock = d.unit(block + 0.25 * np.std(block) * d.noise(n, [(300, -10), (1500, 0), (4000, -6), (9000, -25)], 'kn', kind, i) * np.maximum(0, 0.4 + block / block.std()))
    ticks = np.zeros(n); ncyl = sum(len(a) for a in s['fire'])                                                                                    # valve gear and injectors
    for k in range(ncyc * ncyl * 2): d.add(ticks, np.array([1, -0.8, 0.3]), (k + 0.5 + 0.06 * r.normal()) * per / (ncyl * 2), 0.4 + 0.6 * r.random(), True)
    mech = d.unit(d.cyc(lambda x: d.modes(x, [2300, 3600, 4900, 7100], [0.006, 0.005, 0.004, 0.003], [0.6, 1, 0.8, 0.5]), ticks)) + 0.5 * d.noise(n, [(300, -26), (1500, -6), (3200, 0), (6000, -8), (12000, -30)], 'me', kind, i) * (1 + 0.3 * np.sin(2 * np.pi * d.cycles(n, rpm / 60.0)))
    y = out + jet * s['rasp'] * (0.045 + 0.13 * load) * (0.5 + 0.9 * hi) + air * 0.22 * g_in * (0.35 + 0.65 * load) * (0.5 + 0.7 * hi) + knock * s['knock'] * (0.30 if idle else 0.24) * (1 if load else 0.7) + mech * s['mech'] * (0.05 if idle else 0.028 + 0.02 * hi)
    if s['whine']:
        w = rpm / 60.0 * (6.0 if kind == 'sedan' else 0); 
        if kind == 'sedan': y += 0.02 * s['whine'] * np.sin(2 * np.pi * d.cycles(n, w))
        else: t = d.cycles(n, (900 + 5200 * hi) * (1 + 0.004 * d.drift(n, 3, kind, i))); y += s['whine'] * (0.012 + 0.03 * hi * load) * (np.sin(2 * np.pi * t) + 0.12 * d.noise(n, [(1500, -20), (4000, 0), (9000, -12)], 'tu', i))   # turbocharger
    y *= 1 + 0.05 * d.drift(n, 4, 'am', kind, i, load)
    y = _filt(y, 1 / np.sqrt(1 + (f / 13000) ** 4))                                  # what a microphone 4 m behind the car hears, not one in the pipe:
    return d.cyc(lambda x: d.eq(x, ('low', 75, 0.7, -6), ('peak', 330 if idle else 480, 0.7, 6 if idle else 4)), y)


def drive(kind, loops, rpm_curve, load_curve):
    """Mix the loops as the game does, to look at a whole acceleration in one picture. loops[(i, load)]"""
    R = ENGINES[kind]['rpm']; n = len(rpm_curve); y = np.zeros(n)
    for i, r0 in enumerate(R):
        lo = R[i - 1] if i else 0; hi = R[i + 1] if i + 1 < len(R) else 1e9; x = rpm_curve
        w = np.where(x <= r0, np.clip((x - lo) / (r0 - lo), 0, 1) if i else 1.0, np.clip((hi - x) / (hi - r0), 0, 1) if i + 1 < len(R) else 1.0); g = np.sin(w * np.pi / 2)
        if g.max() <= 0: continue
        ph = np.cumsum(x / r0)
        for ld in (0, 1): L = loops[(i, ld)]; y += g * np.interp(ph % len(L), np.arange(len(L)), L) * np.sqrt(load_curve if ld else 1 - load_curve)
    return y


def starter(kind, v):
    """Starter motor against the compression, then the engine catches and settles."""
    r = d.rng('start', kind, v); crank = 0.55 + 0.25 * r.random(); n = N(crank + 1.9); t = tt(n); rate = {'small4': 9.5, 'sedan': 9.0, 'v8': 8.0, 'diesel': 7.0}[kind]
    load = 0.5 + 0.5 * np.sin(2 * np.pi * rate * t); rev = (1 - np.exp(-t / 0.05)) * (1 - 0.16 * load); on = (t < crank) * 1.0; on = d.lp(on, 25, 1)
    ph = np.cumsum(rev * 340) / SR; whirr = sum(np.sin(2 * np.pi * ph * k + k) * a for k, a in [(1, 0.5), (2, 1.0), (3, 0.45), (5, 0.4), (7, 0.3), (10, 0.2)]) * (0.55 + 0.45 * load)
    whirr = d.eq(whirr + 0.5 * d.bp(d.white(n, 'st', v), 900, 4200), ('peak', 1500, 1.2, 8), ('high', 5000, 0.7, -8)); y = whirr * on * 0.22; d.add(y, d.peakn(d.modes(d.pulse(0.002), [420, 980, 2100, 3300], [0.06, 0.04, 0.03, 0.02], [1, 1, 0.8, 0.5], N(0.1))), 0, 0.5)
    R = ENGINES[kind]['rpm']; k = N(crank - 0.03); m = n - k; u = tt(m); flare = R[0] + (R[1] * 1.25 - R[0]) * np.minimum(1, u / 0.13) * np.exp(-np.maximum(0, u - 0.18) / 0.33)
    loops = {(i, ld): d.unit(engine(kind, i, ld)) for i in range(3) for ld in (0, 1)}
    for i in range(3, len(R)):
        for ld in (0, 1): loops[(i, ld)] = np.zeros(8)
    e = drive(kind, loops, flare, np.clip(1.2 - u * 1.6, 0.1, 1)); y[k:] += e * 0.3 * np.minimum(1, u / 0.05) * (1 + 0.9 * np.exp(-u / 0.2)); return d.fade(y, 0.002, 0.45)
def stopper(kind):
    n = N(0.9); t = tt(n); R = ENGINES[kind]['rpm']; L = d.unit(engine(kind, 0, 0)); sp = np.clip(1 - (t / 0.62) ** 1.6, 0, 1); y = np.interp(np.cumsum(np.maximum(sp, 0.02)) % len(L), np.arange(len(L)), L) * sp ** 0.6 * 0.3
    r = d.rng('stop', kind)
    for k in range(3): d.add(y, d.peakn(d.modes(d.pulse(0.006), [58 + 8 * k, 105, 210, 410], [0.13, 0.11, 0.07, 0.05], [0.8, 0.8, 0.5, 0.3], N(0.25))), N(0.5 + 0.085 * k), 0.30 * (1 - 0.25 * k))
    return d.fade(y, 0.02, 0.08)
def pops(v):
    """Unburnt fuel lighting in the exhaust when the foot comes off."""
    r = d.rng('pops', v); n = N(0.75); y = np.zeros(n); p = 0.0
    for _ in range(r.integers(2, 6)):
        m = N(0.16); u = tt(m); e = (u / 0.0006) * np.exp(1 - u / 0.0006) + 0.5 * np.exp(-u / 0.012); x = e * 1.0 + 0.7 * d.noise(m, [(80, -4), (400, 0), (1500, -4), (6000, -18)], 'pop', v, p) * np.exp(-u / 0.022); d.add(y, d.modes(x, [92, 185, 330, 610, 1250], [0.1, 0.07, 0.05, 0.03, 0.02], [0.05, 0.04, 0.03, 0.02, 0.015], m) + 0.4 * x, N(p), 0.35 + 0.65 * r.random()); p += 0.05 + 0.13 * r.random()
    return d.fade(d.sat(d.unit(y, 0.25), 2.2), 0.001, 0.1)
def shift():
    n = N(0.28); y = d.modes(d.pulse(0.003), [88, 170, 420, 1150, 2300], [0.11, 0.08, 0.05, 0.03, 0.02], [1, 0.8, 0.5, 0.3, 0.2], n); d.add(y, d.modes(d.pulse(0.0015), [620, 1450, 2900, 4100], [0.04, 0.03, 0.02, 0.015], [0.5, 0.6, 0.4, 0.3], N(0.1)), N(0.055), 0.6); return d.fade(y, 0.001, 0.08)


# ---------- tyres, wind, road
def roll(kind):
    n = N(4.0); am = lambda depth, rate: 1 + depth * d.drift(n, rate, kind, rate)
    if kind == 'asphalt': y = d.noise(n, [(25, -4), (60, 2), (120, -2), (250, -6), (500, -3), (850, 0), (1200, -3), (2500, -15), (5000, -26), (12000, -44)], 'roll') * am(0.10, 9) + 0.05 * np.sin(2 * np.pi * d.cycles(n, 480)) * am(0.5, 3)
    elif kind == 'wet': y = d.noise(n, [(60, -10), (300, -12), (900, -4), (2500, 0), (6000, -3), (11000, -10), (18000, -22)], 'wet') * am(0.16, 14)
    elif kind == 'gravel' or kind == 'sand':
        soft = kind == 'sand'; y = 0.5 * d.noise(n, [(40, 2), (150, 0), (600, -8), (2500, -14 if soft else -8), (8000, -20 if soft else -16)], kind) * am(0.2, 11); r = d.rng(kind); g = np.zeros(n)
        for _ in range(9000 if soft else 5200): g[r.integers(n)] += r.normal() * min(5, r.pareto(2.2))
        y = y + (0.35 if soft else 0.9) * d.unit(d.cyc(lambda x: d.modes(x, [900, 1700, 3100, 4800, 7600] if not soft else [600, 1500, 3500, 6500], 0.004 if not soft else 0.0025, [0.5, 0.9, 1, 0.8, 0.5][:4 if soft else 5]), g))
        if not soft:
            k = np.zeros(n); [k.__setitem__(r.integers(n), r.random()) for _ in range(26)]; y += 0.5 * d.unit(d.cyc(lambda x: d.modes(x, [240, 520, 1100, 2100], [0.03, 0.025, 0.02, 0.01], [1, 1, 0.8, 0.5]), k))      # stones against the floor
    return y
def squeal(kind):
    """Rubber sticking and slipping: three tyres, each a wandering relaxation oscillator with scrubbing noise."""
    n = N(4.0); lock = kind == 'skid'; y = np.zeros(n)
    for w in range(4 if lock else 3):
        base = (585, 660, 742, 803)[w] if lock else (905, 1010, 1175)[w]; dr = d.drift(n, 2.2, kind, w); f = base * (1 + 0.045 * dr + 0.02 * d.drift(n, 17, kind, w) + (0.03 if lock else 0.012) * d.drift(n, 60, kind, w)); ph = 2 * np.pi * d.cycles(n, f)
        s = np.tanh(2.4 * np.sin(ph) + 0.8 * np.sin(2 * ph + 0.6) + 0.5); s -= s.mean(); y += s * np.clip(0.55 + 0.45 * d.drift(n, 5, 'a', kind, w), 0, 2) * (1 + (0.5 if lock else 0.2) * d.drift(n, 42, 'b', kind, w)) * (1, 0.8, 0.6, 0.6)[w]
    scrub = d.noise(n, [(100, -16), (400, -6), (900, 0), (2200, -2), (5000, -9), (12000, -26)], kind, 's') * (1 + 0.35 * d.drift(n, 30, kind, 'c')); y = d.unit(y) + (0.85 if lock else 0.38) * scrub
    return d.cyc(lambda x: d.eq(d.hp(d.lp(x, 7500, 1), 260), ('peak', 1900, 1.4, 4), ('peak', 3300, 2, 3)), y)
def wind():
    n = N(6.0); y = d.noise(n, [(25, -2), (70, 0), (180, -1), (450, -6), (1200, -14), (3000, -23), (8000, -38)], 'wind') * (1 + 0.28 * d.drift(n, 6, 'w1') + 0.12 * d.drift(n, 18, 'w2')); return y + 0.10 * d.noise(n, [(900, -30), (2400, 0), (3800, -4), (9000, -26)], 'wh') * (1 + 0.5 * d.drift(n, 3, 'w3'))
def kerb(v):
    r = d.rng('kerb', v); n = N(0.5); x = d.pulse(0.0038) ** 0.7; q = 1 + 0.08 * r.normal()
    y = d.modes(x, np.array([34, 58, 88, 128, 225, 236, 410, 690]) * q, [0.22, 0.24, 0.16, 0.12, 0.10, 0.09, 0.05, 0.03], [0.3, 0.6, 0.8, 0.75, 0.6, 0.5, 0.35, 0.2], n)
    d.add(y, d.modes(d.pulse(0.001), np.array([310, 820, 1700, 2900]) * q, [0.06, 0.04, 0.03, 0.02], [0.3, 0.3, 0.25, 0.15], N(0.2)), N(0.012), 0.35 + 0.2 * r.random()); s = d.bp(d.white(n, 'k', v), 300, 2600) * d.decay(n, 0.09, 0.002); return d.fade(y + 0.12 * d.unit(s) * np.abs(y).max(), 0.0005, 0.12)


# ---------- crashes
def shards(n, count, span, key, lo=2200, hi=13000):
    """Broken glass: hundreds of small ringing pieces, dense at first, then single ones tinkling down."""
    r = d.rng('glass', *key); y = np.zeros(n + N(0.4))
    for _ in range(count):
        p = min(0.98, r.exponential(0.24)) * span; m = N(0.02 + 0.09 * r.random()); f0 = lo * (hi / lo) ** r.random(); a = 0.15 + r.pareto(2.6)
        d.add(y, d.modes(np.array([1.0, -1.0, 0.4]), f0 * np.array([1, 1.51 + 0.2 * r.random(), 2.32 + 0.3 * r.random()]), [0.09 * r.random() + 0.012, 0.05, 0.03], [1, 0.6, 0.4], m), N(p + 0.004 * r.random()), min(a, 3) * (1 - 0.6 * p / span))
    return y[:n]
def crash(size, v):
    """Impact: suspension and shell thump, sheet metal buckling in a cascade of small snaps, trim, glass."""
    r = d.rng('crash', size, v); k = {'small': 0, 'medium': 1, 'large': 2}[size]; n = N([0.55, 1.4, 2.6][k]); t = tt(n); y = np.zeros(n)
    fm = 95 * 1.6 ** np.arange(0, 9.2, 0.33) * (1 + 0.09 * r.normal(size=28)); tm = np.clip(26.0 / fm, 0.012, [0.10, 0.17, 0.24][k]) * (0.7 + 0.6 * r.random(28)); am = (fm / 400.0) ** -0.35 * np.where(fm < 200, 0.6, 1) * (0.4 + r.random(28))
    snaps = np.zeros(n); span = [0.07, 0.24, 0.5][k]
    for _ in range([26, 170, 420][k]):
        p = N(min(0.95 * n / SR, r.exponential(span / 2.4))); snaps[p:p + 3] += np.array([1, -0.7, 0.2])[:max(0, min(3, n - p))] * min(8, r.pareto(1.5) + 0.2) * np.exp(-p / SR / span) * r.choice([-1, 1])
    snaps[:N(0.006)] += d.pulse(0.006) * [2.5, 5, 7][k]; metal = d.unit(d.modes(snaps, fm, tm, am), 0.2)
    crunch = d.noise(n, [(90, -6), (300, 0), (900, 0), (2400, -5), (7000, -16)], 'cr', size, v) * d.lp(np.abs(snaps), 45, 1); crunch = d.unit(crunch, 0.12)
    f0 = [105, 78, 62][k]; thump = np.sin(2 * np.pi * np.cumsum(f0 * (0.62 + 0.9 * np.exp(-t / 0.028))) / SR) * d.decay(n, [0.16, 0.3, 0.5][k], 0.0015); air = d.lp(d.white(n, 'air', size, v), 210, 2); air = d.unit(air, 0.3) * d.decay(n, [0.12, 0.25, 0.42][k], 0.002)
    y = metal + crunch + thump * [0.32, 0.6, 0.85][k] + air * [0.3, 0.7, 1.1][k]
    plastic = np.zeros(n)
    for _ in range([3, 11, 24][k]): d.add(plastic, d.modes(d.pulse(0.0015), r.uniform(260, 1900, 4), r.uniform(0.015, 0.05, 4), r.random(4), N(0.12)), N(0.03 + r.exponential(span * 0.9)), 0.2 + r.random() * 0.5)
    y += plastic * [0.06, 0.09, 0.10][k]
    if k: g = shards(n, [0, 110, 330][k], [0, 0.9, 1.9][k], (size, v)); d.add(y, d.unit(g, [0, 0.035, 0.055][k]), N(0.018))
    if k == 2:                                                                       # a hub cap or a piece of trim rolling away
        h = 0.62; p = 0.9
        while h > 0.06: d.add(y, d.modes(d.pulse(0.0012), np.array([540, 1130, 1880, 2950, 4300]) * (1 + 0.02 * r.normal()), [0.22, 0.16, 0.12, 0.08, 0.06], [1, 0.8, 0.8, 0.5, 0.3], N(0.3)), N(p), 0.05 * h); p += 0.26 * h ** 0.8; h *= 0.8
    ir = d.room(0.35, 'crash', ch=1, bright=0.5)[:, 0]; y = d.sat(d.unit(y, 0.2), 3.2); return d.fade(d.wet(y, ir, 0.16)[:n], 0.0005, 0.25 if k else 0.12)
def glass(v): n = N(1.3); y = d.unit(shards(n, 260, 0.9, ('g', v)), 0.1); d.add(y, d.bp(d.white(N(0.05), 'gb', v), 1500, 9000) * d.decay(N(0.05), 0.035, 0.0005), 0, 0.5); d.add(y, d.modes(d.pulse(0.002), [310, 720, 1500], [0.05, 0.04, 0.03], [1, 1, 0.6], N(0.1)), 0, 0.3); return d.fade(y, 0.0005, 0.25)
def scrape():
    """A door along a wall."""
    n = N(3.0); r = d.rng('scrape'); g = np.zeros(n)
    for _ in range(4200): g[r.integers(n)] += r.normal() * min(6, r.pareto(1.8))
    return d.unit(d.cyc(lambda x: d.modes(x, [420, 760, 1340, 1910, 2780, 3900, 5600], [0.05, 0.05, 0.04, 0.035, 0.025, 0.02, 0.012], [0.5, 0.9, 1, 1, 0.9, 0.6, 0.4]), g * (1 + 0.6 * d.drift(n, 9, 'sc')))) + 0.55 * d.noise(n, [(150, -8), (700, 0), (2500, -3), (7000, -14)], 'scr')


# ---------- doors, switches, horns, siren
def door(kind, v=0):
    r = d.rng('door', kind, v)
    if kind == 'open':
        n = N(0.55); y = np.zeros(n); d.add(y, d.modes(d.pulse(0.0009), [780, 1650, 2700, 4200, 6100], [0.03, 0.026, 0.02, 0.014, 0.01], [0.5, 1, 0.9, 0.6, 0.3], N(0.12)), N(0.02), 0.6); d.add(y, d.modes(d.pulse(0.002), [165, 340, 950, 2100, 3400], [0.07, 0.05, 0.035, 0.025, 0.015], [1, 0.8, 0.7, 0.6, 0.3], N(0.2)), N(0.082), 0.9)
        s = d.noise(N(0.3), [(200, -10), (700, 0), (2500, -4), (8000, -20)], 'seal', v) * d.env(N(0.3), (0, 0), (0.02, 1), (0.09, 0.25), (0.3, 0)); d.add(y, s, N(0.095), 0.09); return d.fade(y, 0.001, 0.1)
    n = N(0.6); y = d.modes(d.pulse(0.008), np.array([62, 98, 142, 215, 330, 520]) * (1 + 0.04 * r.normal()), [0.16, 0.15, 0.11, 0.08, 0.05, 0.035], [1, 1, 0.75, 0.5, 0.28, 0.16], n)
    puff = d.lp(d.white(n, 'puff', v), 420, 2) * d.env(n, (0, 0), (0.004, 1), (0.05, 0.25), (0.14, 0)); y = d.peakn(y) + 0.3 * d.peakn(puff)
    d.add(y, d.peakn(d.modes(d.pulse(0.001), [690, 1480, 2450, 3700, 5200], [0.035, 0.03, 0.022, 0.015, 0.01], [0.7, 1, 0.8, 0.5, 0.3], N(0.12))), N(0.009), 0.33); d.add(y, d.peakn(d.modes(d.pulse(0.0016), [260, 610, 1240, 2300], [0.05, 0.04, 0.03, 0.02], [0.8, 0.8, 0.6, 0.4], N(0.16))), N(0.042 + 0.01 * r.random()), 0.13); return d.fade(y, 0.0008, 0.15)
def click(freqs, sec, dur=0.06): return d.fade(d.modes(d.pulse(sec), freqs, 0.018, np.linspace(1, 0.5, len(freqs)), N(dur)), 0.0003, 0.02)
def horn(tones, bright, reed=0.12, sec=2.0):
    """Two electric disc horns: a steel membrane hammering against its core, so a narrow pulse with a loud 2 to 4 kHz region."""
    n = N(sec); y = np.zeros(n)
    for i, f in enumerate(tones):
        ph = 2 * np.pi * d.cycles(n, f * (1 + 0.0006 * d.drift(n, 4, 'h', f))); k = np.arange(1, int(15000 / f)); a = np.sinc(k * reed) * np.exp(-k * f / 9000.0); w = np.zeros(n)
        for kk, aa in zip(k, a): w += aa * np.cos(kk * ph + 0.4 * kk * (i + 1))
        y += w * (1 if i == 0 else 0.92)
    y = d.cyc(lambda x: d.eq(d.hp(x, 250), ('peak', 2300, 1.3, bright), ('peak', 3300, 2.2, bright * 0.7), ('high', 7000, 0.7, -9)), y); return d.unit(d.cyc(lambda x: d.hp(d.sat(d.unit(x), 0.9), 200, 3), y)) + 0.012 * d.noise(n, [(500, -10), (3000, 0), (9000, -20)], 'horn')
def siren(kind):
    """Electronic siren: the pitch climbs like a capacitor charging and falls back slower; heard through a compression horn."""
    if kind == 'wail': T = 4.8; n = N(T * 2); u = (tt(n) % T) / T; up = 0.40; e = np.where(u < up, (1 - np.exp(-u / up * 2.6)) / (1 - np.exp(-2.6)), (np.exp(-(u - up) / (1 - up) * 2.1) - np.exp(-2.1)) / (1 - np.exp(-2.1))); f = 610 * (1390 / 610) ** e
    elif kind == 'yelp': T = 0.31; n = N(T * 12); u = (tt(n) % T) / T; e = np.where(u < 0.5, 1 - np.exp(-u * 7), np.exp(-(u - 0.5) * 5.5) * (1 - np.exp(-3.5))); f = 660 * (1420 / 660) ** e
    else: n = N(1.2); f = np.full(n, 212.0)
    f = d.cyc(lambda x: d.lp(x - x.mean(), 300, 1), f) + f.mean(); ph = d.cycles(n, f); y = np.zeros(n)
    for k in range(1, 24): y += np.sin(2 * np.pi * k * ph) / k * (1.0 if k % 2 else 0.35) * (f * k < 15000)
    if kind == 'blast': y += 0.8 * np.sign(np.sin(2 * np.pi * d.cycles(n, 171))); y = d.unit(y)
    return d.cyc(lambda x: d.eq(d.sat(d.unit(d.bp(x, 520, 5200, 2)), 1.6), ('peak', 1150, 1.6, 5), ('peak', 2700, 2.0, 5), ('high', 6500, 0.7, -8)), y)


# ---------- workshop and street furniture
def repair():
    """Lola at work: ratchet, two bursts of the impact wrench, a hammer, a tool on the floor."""
    r = d.rng('repair'); n = N(3.0); y = np.zeros(n); steel = lambda f, t, m=0.3: d.peakn(d.modes(d.pulse(0.0008), f * np.array([1, 1.62, 2.41, 3.37, 4.9]), t * np.array([1, 0.7, 0.5, 0.35, 0.2]), [1, 0.8, 0.8, 0.5, 0.3], N(m)))
    for k in range(9): d.add(y, d.peakn(d.modes(d.pulse(0.0006), [2100, 3400, 5100], [0.02, 0.014, 0.01], [0.8, 1, 0.6], N(0.05))), N(0.02 + 0.047 * k + 0.004 * r.random()), 0.28)
    for t0, sec in ((0.62, 0.48), (1.22, 0.36)):
        m = N(sec); u = tt(m); w = np.zeros(m); [d.add(w, steel(640, 0.03, 0.06), N(p), 0.7 + 0.3 * r.random()) for p in np.arange(0.05, sec - 0.02, 1 / 31.0)]; motor = sum(np.sin(2 * np.pi * np.cumsum(330 * (1 - np.exp(-u / 0.05)) * k) / SR) / k for k in (1, 2, 3, 5)); d.add(y, d.fade(0.75 * w + 0.13 * motor + 0.16 * d.unit(d.bp(d.white(m, 'air', t0), 1500, 8000), 0.4), 0.01, 0.04), N(t0), 0.75)
    for t0, g in ((1.78, 0.9), (2.0, 1.0), (2.24, 0.8)): d.add(y, steel(430, 0.16), N(t0), 0.75 * g)
    for t0, g in ((2.52, 0.5), (2.6, 0.3), (2.65, 0.18)): d.add(y, steel(1250, 0.10, 0.2), N(t0), g)
    return d.fade(d.wet(y, d.room(0.9, 'garage', ch=1, bright=0.5)[:, 0], 0.22)[:n], 0.001, 0.25)
def paint():
    n = N(2.6); y = np.zeros(n); r = d.rng('paint'); [d.add(y, d.peakn(d.modes(d.pulse(0.0007), [1650, 2900, 4700], [0.03, 0.02, 0.012], [1, 0.8, 0.5], N(0.08))), N(0.02 + 0.105 * k + 0.02 * r.random()), 0.45) for k in range(5)]
    for t0, sec in ((0.62, 0.75), (1.5, 0.85)): m = N(sec); u = np.linspace(0, 1, m); d.add(y, d.svf(d.white(m, 'spray', t0), 5200 + 1500 * np.sin(np.pi * u), 0.7, 'bp') * np.interp(u, [0, 0.03, 0.9, 1], [0, 1, 0.9, 0]) * (1 + 0.08 * d.drift(m, 30, 'spr', t0)), N(t0), 0.42)
    return d.fade(d.wet(y, d.room(0.7, 'garage2', ch=1, bright=0.5)[:, 0], 0.16)[:n], 0.001, 0.1)
def clang(v):
    """A lamp post or a hydrant takes the bumper: long, inharmonic, slightly beating."""
    r = d.rng('clang', v); n = N(1.7); f = (165, 205, 138)[v % 3] * np.array([1, 1.006, 2.32, 3.9, 4.42, 6.1, 8.6, 11.3, 14.9, 19.0]) * (1 + 0.01 * r.normal(size=10)); y = d.peakn(d.modes(d.pulse(0.0006), f, 1.5 * np.array([1, 1, 0.75, 0.6, 0.55, 0.42, 0.3, 0.22, 0.16, 0.1]), [0.7, 0.7, 1, 0.9, 0.8, 0.8, 0.6, 0.5, 0.35, 0.25], n)); d.add(y, d.peakn(d.modes(d.pulse(0.005), [72, 130, 240], [0.18, 0.12, 0.08], [1, 0.8, 0.5], N(0.4))), 0, 0.6); return d.fade(d.sat(y, 1.3), 0.0005, 0.4)
def taser(v):
    """The cartridge pops, then some twenty arcs a second jump the gap: each a sharp snap of air with a little ring of the plastic, fizzing in between, dying at the end."""
    r = d.rng('taser', v); n = N(0.9); y = np.zeros(n); rate = (21.0, 24.0, 18.5)[v % 3]; d.add(y, d.peakn(d.modes(d.pulse(0.0012), [310, 720, 1900, 4300], [0.03, 0.02, 0.012, 0.006], [1, 0.8, 0.7, 0.5], N(0.12))), 0, 1.0); d.add(y, d.bp(d.white(N(0.05), 'tp', v), 900, 9000) * d.decay(N(0.05), 0.04), 0, 0.25)
    t = 0.045
    while t < 0.84:
        a = (0.65 + 0.35 * r.random()) * (1.0 if t < 0.7 else 0.55); m = N(0.03); snap = d.bp(d.white(m, 'sn', v, int(t * 1e5)), 1500, 14000) * d.decay(m, 0.006 + 0.004 * r.random()); ring = d.modes(d.pulse(0.00025), np.array([1150, 2600, 4100, 6700]) * (1 + 0.05 * r.normal(size=4)), [0.012, 0.009, 0.007, 0.004], [0.5, 1, 0.8, 0.6], m)
        d.add(y, d.peakn(snap) + 0.8 * d.peakn(ring), N(t), a)
        if r.random() < 0.45: d.add(y, d.peakn(snap[::1][:N(0.012)]), N(t + 0.004 + 0.008 * r.random()), a * 0.45)        # the arc strikes twice
        t += (1 + 0.22 * r.normal()) / rate
    fizz = d.bp(d.white(n, 'fz', v), 3500, 12000) * (0.5 + 0.5 * np.maximum(0, np.sin(2 * np.pi * 120 * tt(n)))) * d.env(n, (0, 0), (0.05, 1), (0.72, 0.8), (0.88, 0)); return d.fade(d.hp(y + 0.06 * d.unit(fizz), 180, 2), 0.0004, 0.06)


def smash(v):
    """Bins, signs, tables and fences: hollow boards and plastic breaking, pieces landing."""
    r = d.rng('smash', v); n = N(1.1); y = np.zeros(n)
    for k in range(34):
        p = r.exponential(0.05) if k < 12 else 0.12 + r.exponential(0.22)
        if p < 0.95: d.add(y, d.peakn(d.modes(d.pulse(0.0012 + 0.001 * r.random()), r.uniform(170, 2400, 5), r.uniform(0.02, 0.07, 5), r.random(5), N(0.14))), N(p), (0.4 + r.pareto(2.5) * 0.3) * np.exp(-p * 2.4))
    b = d.noise(n, [(120, -6), (500, 0), (1800, -3), (6000, -12)], 'smash', v) * d.decay(n, 0.12, 0.001); d.add(y, d.peakn(d.modes(d.pulse(0.006), [82, 150, 260], [0.12, 0.09, 0.06], [1, 0.8, 0.5], N(0.3))), 0, 0.8); return d.fade(d.sat(d.unit(y, 0.2) + 0.12 * b, 2.0), 0.0005, 0.2)
def explosion():
    """A car's tank: pressure step, fireball rush, a long low roll between the houses, parts raining down."""
    n = N(5.0); t = tt(n); shock = (t / 0.0009) * np.exp(1 - t / 0.0009) - 0.5 * (t / 0.02) * np.exp(1 - t / 0.02); f = np.sin(2 * np.pi * np.cumsum(38 + 70 * np.exp(-t / 0.05)) / SR) * d.decay(n, 1.1, 0.002); roar = d.svf(d.white(n, 'boom'), 90 + 3800 * np.exp(-t / 0.16), 0.6) * (np.exp(-t / 0.35) + 0.25 * np.exp(-t / 1.2)) * (1 + 0.3 * d.drift(n, 12, 'boom'))
    y = 0.8 * shock + 1.1 * f + 0.9 * d.peakn(roar); r = d.rng('boom')
    for _ in range(26): p = 0.5 + 2.2 * r.random() ** 1.4; d.add(y, d.peakn(d.modes(d.pulse(0.001), r.uniform(350, 3600, 5), r.uniform(0.03, 0.14, 5), r.random(5), N(0.25))), N(p), 0.05 + 0.10 * r.random())
    return d.fade(d.sat(d.wet(y, d.room(2.8, 'boom', ch=1, bright=0.32, size=3)[:, 0], 0.5)[:n], 2.4), 0.0004, 1.2)
