"""Interface sounds and stingers. One identity: the first notes of the main theme (A D E F#) on one instrument, a mallet with a
little glass in it. Good news climbs through the motif, bad news falls through its minor shadow."""
import numpy as np
import dsp as d, synths as s, foley
from dsp import N
from synths import Song, m


def mallet(note, sec=0.4, v=0.8): a = s.marimba(note, sec, v); b = s.bell(note + 12, sec, v * 0.55, ratio=2.0, idx=1.1, dec=0.55)[:, 0]; return d.mix((a, 0.8), (b, 0.42))
def seq(notes, step, v=0.8, tail=0.5, room=0.10, fall=0.0):
    q = notes.split(); y = np.zeros(N(step * len(q) + tail))
    for i, x in enumerate(q):
        if x != '-': d.add(y, mallet(m(x), 0.4, v * (1 - fall * i)), N(step * i))
    return d.fade(d.wet(y, d.room(0.7, 'ui', ch=1, bright=0.6)[:, 0], room)[:len(y)], 0.0005, 0.15)
def tick(note, v=0.6): return d.fade(d.mix((s.marimba(m(note), 0.1, v), 0.9), (d.peakn(d.modes(d.pulse(0.0006), [3100, 5200], [0.012, 0.008], [1, 0.6], N(0.05))), 0.12))[:N(0.14)], 0.0004, 0.05)
def error(): return d.fade(d.mix((seq('D4 - C#4', 0.07, 0.9, 0.25), 1.0), (d.lp(s.pulse_wave(s.hz('D3'), N(0.22), 0.3), 900) * d.env(N(0.22), (0, 0), (0.004, 1), (0.22, 0)), 0.16)), 0.0005, 0.08)
def cash(v, spend=False):
    """The drawer of an old till: lever, bell, coins; the bell is tuned to the motif."""
    n = N(1.25); y = np.zeros(n); r = d.rng('cash', v)
    d.add(y, d.peakn(d.modes(d.pulse(0.0016), [240, 610, 1320, 2500], [0.06, 0.05, 0.03, 0.02], [1, 1, 0.7, 0.5], N(0.2))), 0, 0.45)
    if not spend: d.add(y, s.bell(m('A6') if v % 2 == 0 else m('F#6'), 0.5, 0.8, ratio=2.76, idx=0.9, dec=0.8)[:, 0], N(0.055), 0.75); d.add(y, s.bell(m('D7'), 0.4, 0.6, ratio=2.76, idx=0.6, dec=0.6)[:, 0], N(0.115), 0.35); d.add(y, d.peakn(foley.coins(v, 6)), N(0.13), 0.38)
    else: d.add(y, d.peakn(foley.paper(v)), N(0.03), 0.55); d.add(y, mallet(m('E5'), 0.3, 0.6), N(0.10), 0.35); d.add(y, mallet(m('A4'), 0.3, 0.6), N(0.19), 0.3); d.add(y, d.peakn(foley.coins(v + 5, 2)), N(0.25), 0.2)
    return d.fade(y, 0.0005, 0.3)
def phone(): n = N(2.4); y = np.zeros(n); [d.add(y, mallet(m(x), 0.3, 0.8), N(0.02 + 0.13 * i + (0.62 if i > 3 else 0))) for i, x in enumerate('A5 D6 E6 F#6 A5 D6 E6 F#6'.split())]; b = np.sin(2 * np.pi * 172 * d.tt(n)) * (np.sin(2 * np.pi * 26 * d.tt(n)) > -0.3); d.add(y, b * d.env(n, (0, 0), (0.02, 1), (0.6, 1), (0.64, 0), (1.14, 0), (1.18, 1), (1.72, 1), (1.76, 0)), 0, 0.05); return d.fade(y, 0.001, 0.2)
def tuner(v):
    """Between two stations: hiss, a whistle that sweeps by, scraps of somebody else's music."""
    n = N(0.55); r = d.rng('tuner', v); u = np.linspace(0, 1, n); y = d.bp(d.white(n, 'tu', v), 500, 4600) * (0.6 + 0.4 * d.drift(n, 25, 'tu', v)); f = 400 + 2600 * np.abs(u - 0.35 - 0.3 * r.random()) ** 1.3 * 2; w = np.sin(2 * np.pi * np.cumsum(f) / d.SR) * np.exp(-((u - 0.5) / 0.25) ** 2)
    return d.fade((d.unit(y) * 0.6 + 0.5 * w + 0.25 * d.bp(d.sat(d.noise(n, [(200, 0), (800, -3), (3000, -12)], 'tm', v) * (np.sin(2 * np.pi * 7 * u) > 0), 2), 500, 3000)) * np.sin(np.pi * u) ** 0.4, 0.004, 0.03)


def stinger(kind):
    S = Song({'passed': 104, 'failed': 72, 'start': 96, 'wanted': 120, 'clear': 100, 'busted': 80, 'wasted': 60, 'objective': 110}[kind], {'passed': 3, 'failed': 2, 'start': 2, 'wanted': 1, 'clear': 1, 'busted': 2, 'wasted': 1, 'objective': 1}[kind], tail={'passed': 2.6, 'wanted': 1.4, 'objective': 1.0}.get(kind, 2.0)); T = S.track
    T('mal', level=-22, rev=0.3); T('pad', level=-25, rev=0.35); T('brass', level=-21, rev=0.3); T('bass', level=-22); T('hit', level=-20, rev=0.3); T('lead', level=-20.5, rev=0.3, echo=0.2); L = lambda tr, fn, t, v=0.8, **k: S.line(tr, fn, 0, t, v, **k)
    if kind == 'passed':
        L('lead', s.lead, '0:.5:A4 .5:.5:D5 1:.25:E5 1.25:1.6:F#5 3:.5:E5 3.5:.5:F#5 4:1:A5 5:.5:F#5 5.5:.5:A5 6:4:D6', 0.9); L('mal', s.bell, '0:.5:A5 .5:.5:D6 1:.25:E6 1.25:1.5:F#6 6:.5:D6 6.5:.5:F#6 7:.5:A6 7.5:2:D7', 0.7, dec=1.2)
        for b, c, r, l in ((0, 'D4 F#4 A4', 'D2', 2.8), (3, 'E4 A4 C#5', 'A1', 1), (4, 'D4 G4 B4', 'G1', 2), (6, 'D4 F#4 A4 D5', 'D2', 5)): S.chord('brass', s.brass, c.split(), b, l * 0.9, 0.8, rise=0.06); S.chord('pad', s.pad, c.split(), b, l, 0.8, cut=2600, a=0.08); S.note('bass', s.bass, r, b, l * 0.95, 0.9, cut=500, env=1500)
        S.hits('hit', s.kick, 0, 'X.....X.....X.x.', f=50); S.hits('hit', s.snare, 0, '....X......xX...', gate=0.2); S.hits('hit', s.tom, 1, 'x.x.X.X.........', f=120); S.hits('hit', s.crash, 1, '........X.......'); S.hits('hit', s.kick, 1, 'X.......X.......', f=48)
    elif kind == 'failed':
        L('lead', s.lead, '0:1:A4 1:.75:F4 1.75:.25:E4 2:3.4:C#4', 0.8, cut=1500, glide=True); L('mal', s.bell, '0:1:A5 1:.75:F5 1.75:.25:E5 2:3:C#5', 0.5, dec=1.6)
        for b, c, r, l in ((0, 'D3 F3 A3', 'D2', 2), (2, 'C#3 G3 Bb3 E4', 'A1', 4.5)): S.chord('pad', s.pad, c.split(), b, l, 0.9, cut=1100, a=0.1); S.chord('brass', s.brass, c.split(), b, l * 0.7, 0.5, cut=300, env=1200, rise=0.12); S.note('bass', s.bass, r, b, l, 0.9, cut=260, env=500)
        S.hits('hit', s.tom, 0, 'X.......X.....xX', f=58)
    elif kind == 'start':
        L('mal', mallet_, '0:.5:A4 .5:.5:D5 1:.5:E5 1.5:2.5:F#5 4:.5:E5 4.5:.5:D5 5:2:A5', 0.8); S.chord('pad', s.pad, 'D3 A3 E4 F#4'.split(), 0, 4, 0.8, cut=1500, a=0.3); S.chord('pad', s.pad, 'G3 B3 D4 A4'.split(), 4, 3.5, 0.8, cut=1900, a=0.2); S.note('bass', s.bass, 'D2', 1.5, 2.4, 0.8, cut=360, env=800); S.note('bass', s.bass, 'G1', 4, 3, 0.8, cut=360, env=800); S.put('hit', s.riser(1.5 * S.spb, 0.4), 0); S.hits('hit', s.kick, 0, '......X.........', f=48)
    elif kind == 'wanted':
        S.chord('brass', s.brass, 'E3 Bb3 E4'.split(), 0, 0.35, 0.95); S.chord('brass', s.brass, 'F3 B3 F4'.split(), 0.75, 1.5, 0.9, fall=True); S.note('bass', s.bass, 'E1', 0, 2.2, 1, cut=600, env=2200); S.hits('hit', s.tom, 0, 'X..X............', f=66); S.hits('hit', s.snare, 0, 'X..X............', gate=0.18); L('mal', mallet_, '0:.5:E5 .75:.5:Bb5', 0.7)
    elif kind == 'clear': L('mal', mallet_, '0:.5:F#5 .5:.5:E5 1:.5:D5 1.5:1.5:A4', 0.7); S.chord('pad', s.pad, 'D3 A3 E4 F#4'.split(), 0, 3.4, 0.7, cut=1300, a=0.25); S.note('bass', s.bass, 'D2', 1.5, 1.8, 0.6, cut=280, env=300)
    elif kind == 'busted':
        for b in (0, 1.5, 2, 4): S.put('hit', s.tom(1.0, 0, 55 if b != 1.5 else 70), b, 1.0); S.chord('brass', s.brass, 'D3 Ab3 D4'.split(), b, 0.4 if b < 4 else 2.6, 0.9, rise=0.03, fall=b == 4)
        S.note('bass', s.bass, 'D1', 0, 3.8, 1, cut=350, env=900); S.note('bass', s.bass, 'Ab1', 4, 3, 1, cut=350, env=900); L('lead', s.lead, '4:.5:F4 4.5:.5:E4 5:2.5:D4', 0.6, cut=1200)
    elif kind == 'wasted': S.chord('pad', s.pad, 'D2 A2 D3 F3 Bb3'.split(), 0, 4, 1.0, cut=800, a=0.02, r=2.0); S.put('hit', s.tom(1.0, 0, 44), 0); S.put('hit', d.lp(s.crash(1.0, 0, 3.0), 1800), 0, 0.8); L('lead', s.lead, '0:1:F5 1:1:D5 2:2:Bb4', 0.6, cut=1100, glide=True)
    else: L('mal', mallet_, '0:.25:D5 .25:.25:E5 .5:1.5:A5', 0.8); S.chord('pad', s.pad, 'D4 E4 A4'.split(), 0, 1.5, 0.5, cut=1800, a=0.05, r=0.7)
    for k in [k for k, x in S.tracks.items() if not np.any(x)]: S.tracks.pop(k)
    y = S.mix(d.room(1.8, 'sting', bright=0.5, pre=0.015), 1.0, 0.75, 0.3, loud=-16.0); return d.fade(y, 0.001, 0.8 if kind != 'objective' else 0.5)
def mallet_(note, sec, v=0.8): return mallet(note, sec, v)
def message(): y = seq('D6 A5 D6', 0.085, 0.75, 0.5, fall=0.1); n = len(y); t = d.tt(n); return y + 0.05 * np.sin(2 * np.pi * 168 * t) * d.env(n, (0, 0), (0.01, 1), (0.2, 1), (0.23, 0), (9, 0))
def beep(note, sec): n = N(sec + 0.12); f = s.hz(note); y = s.osc('square', f, n) * 0.35 + s.osc('sin', f, n) * 0.6 + 0.3 * s.osc('sin', 2 * f, n); return d.fade(d.lp(y, 5200, 1) * s.adsr(n, sec, 0.004, 1, 0.9, 0.05), 0.001, 0.03)
def go(): y = np.zeros(N(1.1)); d.add(y, beep('D6', 0.5), 0, 0.7); [d.add(y, mallet(m(x), 0.4, 0.9), N(0.04 * i), 0.6) for i, x in enumerate(('D5', 'A5', 'D6'))]; return d.fade(y, 0.001, 0.2)
