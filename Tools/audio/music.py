"""Original music of Santa Vela, written as notes and played by synths.py. Everything here was composed for this game.

Radio: Gün Batımı FM (synthwave), Radio Candela (latin house), Gelgit Radyo (slow lo-fi), two pieces each. Also the menu theme, the two pursuit layers, the club.
"""
import numpy as np
import dsp as d, synths as s
from synths import Song, m, N


def up(notes, k): return [m(x) + k for x in notes.split()] if isinstance(notes, str) else [m(x) + k for x in notes]
def arp(S, tr, fn, bar, notes, order, step=0.25, dur=0.22, v=0.7, k=0, accent=4, **kw):
    q = up(notes, k)
    for i, o in enumerate(order):
        if o is not None: S.note(tr, fn, q[o % len(q)] + 12 * (o // len(q)), bar * 4 + i * step, dur, v * (1.0 if i % accent == 0 else 0.78), **kw)


# ======================================================================= synthwave
def neon_kiyi():
    """Neon Kıyı: A minor, 104 bpm. Night drive along the ocean road; the last chorus lifts by a whole tone."""
    S = Song(104, 66, tail=5); T = S.track
    T('kick', level=-20.5); T('snare', level=-21, rev=0.10); T('hats', level=-33, pan=0.15); T('toms', level=-25, rev=0.25); T('crash', level=-29, rev=0.2)
    T('bass', level=-19.5, duck=0.55, fx=lambda x: d.eq(x, ('low', 60, 0.7, -2), ('peak', 900, 1, 2)))
    T('pad', level=-26, duck=0.45, rev=0.35, fx=lambda x: s.chorus(d.hp(x, 170), mix=0.5)); T('saws', level=-23.5, duck=0.6, rev=0.25, fx=lambda x: d.hp(x, 220))
    T('arp', level=-27, duck=0.35, rev=0.22, echo=0.45, pan=-0.2); T('bell', level=-26, rev=0.4, echo=0.35, pan=0.2); T('lead', level=-19.5, duck=0.15, rev=0.28, echo=0.26, fx=lambda x: s.chorus(x, mix=0.3)); T('harm', level=-26.5, duck=0.2, rev=0.35, echo=0.2)
    V = [('A3 C4 E4 G4', 'A1'), ('A3 C4 E4 G4', 'A1'), ('A3 C4 E4 F4', 'F1'), ('A3 C4 F4 G4', 'F1'), ('G3 C4 E4 G4', 'C2'), ('G3 B3 C4 E4', 'C2'), ('G3 B3 D4 E4', 'G1'), ('G3 B3 D4 E4', 'E1')]
    C = [('A3 C4 F4 G4', 'F1'), ('G3 B3 D4 G4', 'G1'), ('A3 C4 E4 A4', 'A1'), ('G3 C4 E4 G4', 'C2'), ('A3 C4 F4 A4', 'F1'), ('G3 B3 D4 G4', 'G1'), ('G3 B3 E4 G4', 'E1'), ('A3 C4 E4 A4', 'A1')]
    B = [('F3 A3 C4 E4', 'D2'), ('F3 A3 C4 E4', 'D2'), ('G3 B3 E4 G4', 'C2'), ('G3 C4 E4 G4', 'C2'), ('F3 A3 D4 F4', 'D2'), ('G3 B3 D4 G4', 'E1'), ('A3 C4 F4 A4', 'F1'), ('B3 D4 F4 G4', 'G1')]
    up16 = [0, 2, 1, 3, 4, 3, 5, 3, 6, 5, 4, 3, 5, 4, 2, 1]
    def bassline(bar, root, k, busy):
        r = m(root) + k; pat = 'r.rR.rrR' if not busy else 'rrRrrrRr'
        for i, c in enumerate(pat):
            if c != '.': S.note('bass', s.bass, r + (12 if c == 'R' else 0), bar * 4 + i * 0.5, 0.44 if not busy else 0.40, 0.85 if i % 2 == 0 else 0.7, cut=520 if not busy else 700, env=1900 if not busy else 2700)
    def drums(bar, kind, fill=False):
        if kind == 'verse': S.hits('kick', s.kick, bar, 'X......x|X.......', kick=True); S.hits('snare', s.snare, bar, '....X.......X...', gate=0.16); S.hits('hats', s.hat, bar, 'x.o.x.o.x.o.x.oo')
        else: S.hits('kick', s.kick, bar, 'X...X...X...X...', kick=True); S.hits('snare', s.snare, bar, '....X.......X...', gate=0.2); S.hits('hats', s.hat, bar, '..x...x...x...x.', open_=0.16); S.hits('hats', s.hat, bar, 'x.o-x.o-x.o-x.o-')
        if fill:
            for i, (f, b) in enumerate(((165, 2.5), (165, 2.75), (128, 3.0), (128, 3.25), (98, 3.5), (82, 3.75))): S.hits('toms', s.tom, bar, '.' * int(b * 4) + 'X', f=f)
    def chorus_(at, k, second):
        for i, (c, r) in enumerate(C * 2 if not second else C):
            b = at + i; S.chord('pad', s.pad, up(c, k), b * 4, 4, 0.8, cut=2600); S.chord('saws', s.stack, up(c, k), b * 4, 3.6, 0.7, cut=4200, dc=1.6); bassline(b, r, k, True); arp(S, 'arp', s.pluck, b, c, up16, k=k + 12); drums(b, 'chorus', i % 8 == 7)
        A1 = ['0:1.5:C5 1.5:.5:D5 2:1.5:E5 3.5:.5:C5', '0:2.5:D5 2.5:.5:B4 3:1:G4', '0:1.5:E5 1.5:.5:D5 2:1:C5 3:1:A4', '0:3:G4 3.5:.5:G4', '0:1.5:A4 1.5:.5:C5 2:1.5:F5 3.5:.5:E5', '0:1.5:D5 1.5:.5:E5 2:1:D5 3:1:B4', '0:1.5:G5 1.5:.5:E5 2:1:B4 3:1:D5', '0:1:C5 1:.5:B4 1.5:.5:C5 2:1.8:A4']
        A2 = ['0:1.5:C5 1.5:.5:D5 2:1.5:E5 3.5:.5:C5', '0:2.5:D5 2.5:.5:E5 3:1:G5', '0:1.5:A5 1.5:.5:G5 2:1:E5 3:1:C5', '0:2:E5 2:1.5:G5 3.5:.5:G5', '0:1.5:A5 1.5:.5:G5 2:1:F5 3:1:E5', '0:1.5:D5 1.5:.5:E5 2:2:G5', '0:1.5:B5 1.5:.5:A5 2:1:G5 3:1:E5', '0:3.7:A5']
        H2 = ['0:2:A4 2:2:G4', '0:4:G4', '0:2:E5 2:2:A4', '0:2:C5 2:2:E5', '0:2:F5 2:2:C5', '0:2:B4 2:2:D5', '0:2:G5 2:2:B4', '0:3.7:E5']
        for i, l in enumerate(A2 if second else A1 + A2):
            S.line('lead', s.lead, at + i, l, 0.85, glide=True, oct=0) if not k else [S.line('lead', s.lead, at + i, l, 0.88, glide=True) if False else None, S.line('lead', _shift(s.lead, k), at + i, l, 0.88, glide=False)]
            if second or i >= 8: S.line('harm', _shift(s.stack, k), at + i, H2[i % 8], 0.6)
    for i in range(8):                                                              # intro: the filter opens
        c, r = V[i]; S.chord('pad', s.pad, up(c, 0), i * 4, 4, 0.8, cut=500 + 240 * i); arp(S, 'arp', s.pluck, i, c, up16, k=12, v=0.35 + 0.05 * i, env=1200 + 500 * i)
        if i >= 4: S.hits('kick', s.kick, i, 'X.......X.......', kick=True); S.hits('hats', s.hat, i, 'o.-.o.-.o.-.o.-.')
        if i >= 4: S.note('bass', s.bass, r, i * 4, 3.8, 0.6, cut=260, env=300)
    drums(7, 'verse', True); S.put('crash', s.riser(2 * 4 * S.spb, 0.5), 24); S.hits('crash', s.crash, 8, 'X')
    for i in range(16):
        b = 8 + i; c, r = V[i % 8]; S.chord('pad', s.pad, up(c, 0), b * 4, 4, 0.75, cut=1700); bassline(b, r, 0, False); arp(S, 'arp', s.pluck, b, c, up16, k=12 if i % 8 < 6 else 0, v=0.55); drums(b, 'verse', i % 8 == 7)
    for a in (8, 16):
        for i, l in enumerate(('0:1:E5 1.5:.5:D5 2:2:C5', '2.5:.5:B4 3:1:C5', '0:1:A4 1.5:.5:C5 2:2:E5', '', '0:1:G5 1.5:.5:E5 2:2:D5', '2.5:.5:C5 3:1:D5', '0:1:B4 1.5:.5:D5 2:2:E5', '2:.5:D5 2.5:.5:B4 3:1:G4')):
            if l: S.line('bell', s.bell, a + i, l, 0.7, oct=0 if a == 8 else 0)
            if l and a == 16: S.line('lead', s.lead, a + i, l, 0.45, glide=True, oct=-1, cut=1500)
    S.put('crash', s.riser(4 * S.spb, 0.6), 92); S.hits('crash', s.crash, 24, 'X'); chorus_(24, 0, False); S.hits('crash', s.crash, 32, 'X')
    for i, (c, r) in enumerate(B):                                                  # the drums fall away over the water
        b = 40 + i; S.chord('pad', s.pad, up(c, 0), b * 4, 4, 0.85, cut=1500 + 130 * i, a=0.4); S.note('bass', s.bass, r, b * 4, 3.7, 0.7, cut=300, env=500, sub=0.8); arp(S, 'arp', s.pluck, b, c, [0, None, 2, None, 3, None, 5, None, 4, None, 3, None, 2, None, 1, None], k=12, v=0.5)
        if i >= 4: S.hits('kick', s.kick, b, 'X...X...X...X...', v=0.8, kick=True); S.hits('snare', s.snare, b, '........o...x.x.' if i < 7 else 'o.o.x.x.xxxxXXXX', gate=0.05)
        S.line('bell', s.bell, b, ('0:1.5:A5 1.5:.5:G5 2:2:E5', '1:1:F5 2:1:E5 3:1:C5', '0:1.5:G5 1.5:.5:E5 2:2:B4', '1:1:C5 2:1:D5 3:1:E5', '0:1.5:F5 1.5:.5:E5 2:2:D5', '0:1.5:G5 1.5:.5:F5 2:2:E5', '0:1.5:A5 1.5:.5:G5 2:2:F5', '0:1:G5 1:1:A5 2:2:B5')[i], 0.75)
    S.put('crash', s.riser(8 * S.spb, 0.7), 184); S.hits('crash', s.crash, 48, 'X'); chorus_(48, 2, True)
    for i in range(8): c, r = C[i]; b = 56 + i; S.chord('pad', s.pad, up(c, 2), b * 4, 4, 0.8, cut=2300 - 220 * i); bassline(b, r, 2, False) if i < 6 else S.note('bass', s.bass, m(r) + 2, b * 4, 3.8, 0.7, cut=300, env=300); arp(S, 'arp', s.pluck, b, c, up16, k=14, v=0.6 - 0.05 * i); (drums(b, 'verse', i == 3) if i < 6 else None)
    for i, l in enumerate(('0:4:E5', '', '0:1:E5 1.5:.5:D5 2:2:C5', '', '0:4:A4', '', '0:1:B4 1.5:.5:D5 2:2:E5', '0:4:A4')):
        if l: S.line('bell', _shift(s.bell, 2), 56 + i, l, 0.6)
    S.hits('crash', s.crash, 56, 'X'); S.chord('pad', s.pad, up('B3 D4 F#4 C#5', 0), 256, 6, 0.8, cut=900); S.note('bass', s.bass, 'B1', 256, 5, 0.7, cut=250, env=200)
    return S.mix(d.room(2.2, 'neon', bright=0.52, pre=0.02), 0.72, 0.75, 0.42)
def _shift(fn, k):
    def g(note, sec, v=0.8, **kw):
        if kw.get('prev') is not None: kw['prev'] = m(kw['prev']) + k
        return fn(note + k, sec, v, **kw)
    g.__name__ = f'{fn.__name__}{k:+d}'; return g


def son_feribot():
    """Son Feribot: F minor, 86 bpm, half-time. The last boat leaves; a big slow beat, a lead that takes its time."""
    S = Song(86, 53, tail=5); T = S.track
    T('kick', level=-20); T('snare', level=-20.5, rev=0.14); T('hats', level=-34, pan=0.15); T('toms', level=-24, rev=0.25); T('cym', level=-29, rev=0.25); T('bass', level=-19.5, duck=0.45); T('pad', level=-24.5, duck=0.35, rev=0.35, fx=lambda x: s.chorus(d.hp(x, 160), mix=0.55)); T('arp', level=-28, duck=0.3, rev=0.2, echo=0.5, pan=0.25); T('ep', level=-24.5, rev=0.3, echo=0.2, fx=lambda x: s.chorus(x, mix=0.5)); T('lead', level=-19.5, rev=0.32, echo=0.3, fx=lambda x: s.chorus(x, mix=0.25)); T('str', level=-26, rev=0.4)
    A = [('F3 Ab3 C4 G4', 'F1'), ('F3 Ab3 C4 Eb4', 'F1'), ('F3 Ab3 Db4 C4', 'Db2'), ('G3 Bb3 C4 Eb4', 'Eb2')]; B = [('F3 Ab3 Db4 F4', 'Db2'), ('G3 Bb3 Eb4 G4', 'Eb2'), ('F3 Ab3 C4 F4', 'F1'), ('G3 C4 Eb4 Ab4', 'C2'), ('F3 Ab3 Db4 F4', 'Db2'), ('G3 Bb3 Eb4 G4', 'Eb2'), ('E3 G3 Bb3 C4', 'C2'), ('F3 Ab3 C4 F4', 'F1')]
    C = [('F3 Bb3 Db4 Ab4', 'Bb1'), ('G3 Bb3 Eb4 F4', 'Eb2'), ('Eb3 Ab3 C4 G4', 'Ab1'), ('F3 G3 Bb3 C4', 'C2')]
    LA = ['', '0:1.5:C5 1.5:.5:Ab4 2:2:G4', '', '0:1:Eb5 1:.5:C5 1.5:.5:Bb4 2:2:C5', '', '0:1.5:C5 1.5:.5:Eb5 2:2:G5', '2:1:F5 3:1:Eb5', '0:1.5:C5 1.5:.5:Bb4 2:2:G4']
    LB = ['0:2:F5 2:.75:Eb5 2.75:.25:F5 3:1:Ab5', '0:2.5:G5 2.5:.5:Eb5 3:1:Bb4', '0:1.5:C5 1.5:.5:Eb5 2:1:F5 3:1:Ab5', '0:3:G5 3:.5:F5 3.5:.5:Eb5', '0:2:F5 2:.75:Eb5 2.75:.25:F5 3:1:C6', '0:2:Bb5 2:.5:Ab5 2.5:.5:G5 3:1:Eb5', '0:1.5:E5 1.5:.5:G5 2:1:Bb5 3:.5:Ab5 3.5:.5:G5', '0:3.6:F5']
    def beat(b, big, fill): S.hits('kick', s.kick, b, 'X.....x...X.....' if b % 2 == 0 else 'X.....x...x..x..', kick=True, f=46); S.hits('snare', s.snare, b, '........X.......', gate=0.34 if big else 0.22, f=172, sec=0.3); S.hits('hats', s.hat, b, 'x.o.x.o.x.o.x.oo' if big else 'x...o...x...o...'); [S.hits('toms', s.tom, b, '.' * int(q * 4) + 'X', f=f) for f, q in ((150, 2.5), (120, 2.75), (120, 3.0), (92, 3.25), (92, 3.5), (74, 3.75))] if fill else None
    def low(b, r, busy): r = m(r); [S.note('bass', s.bass, r + (12 if i in (3, 11, 14) else 0), b * 4 + i * 0.25, 0.21, 0.85 if i % 4 == 0 else 0.62, cut=430, env=1700, dec=0.08) for i in range(16)] if busy else S.note('bass', s.bass, r, b * 4, 3.8, 0.75, cut=300, env=500, sub=0.8)
    form = ['i'] * 4 + ['a'] * 8 + ['b'] * 8 + ['a2'] * 8 + ['c'] * 4 + ['b2'] * 8 + ['b3'] * 8 + ['o'] * 4; cnt = {}
    for b, f in enumerate(form):
        i = cnt[f] = cnt.get(f, -1) + 1; k = 0; c, r = (A if f in ('i', 'a', 'a2', 'o') else C if f == 'c' else B)[i % (4 if f in ('i', 'a', 'a2', 'o', 'c') else 8)]; big = f[0] == 'b'; S.chord('pad', s.pad, up(c, k), b * 4, 4, 0.8, cut={'i': 700 + 200 * i, 'a': 1300, 'c': 1100, 'o': 1200 - 200 * i}.get(f, 2300), a=0.5)
        if f != 'i': low(b, r, f in ('a2', 'b', 'b2', 'b3'))
        if f in ('a', 'a2', 'b', 'b2', 'b3'): beat(b, big, i == 7)
        if f in ('i', 'a', 'a2', 'c', 'o'): arp(S, 'ep', s.rhodes, b, c, [0, None, 2, None, 1, None, 3, None, 2, None, 4, None, 3, None, 2, None], k=0, v=0.5, dur=0.45)
        if f in ('a2', 'b', 'b2', 'b3'): arp(S, 'arp', s.pluck, b, c, [0, 1, 2, 3, 4, 3, 2, 1] * 2, k=12, v=0.55, env=3600)
        if f in ('a', 'a2') and LA[i]: S.line('lead', s.lead, b, LA[i], 0.65 if f == 'a' else 0.75, glide=True, cut=1900 if f == 'a' else 2700)
        if big and f != 'b2': S.line('lead', s.lead, b, LB[i], 0.88, glide=True, cut=3400)
        if f == 'b2': S.line('ep', s.bell, b, LB[i], 0.6, dec=1.3)
        if f in ('b2', 'b3'): S.chord('str', s.strings, [q + 12 for q in up(c, 0)[-2:]], b * 4, 4, 0.7)
        if f == 'c': S.line('lead', s.lead, b, ('0:3:Db5 3:1:C5', '0:3:Bb4 3:1:C5', '0:2:C5 2:2:Eb5', '0:2:F5 2:1:E5 3:1:G5')[i], 0.55, glide=True, cut=1500)
        if i == 0 and f in ('b', 'a2', 'b2', 'b3', 'o'): S.hits('cym', s.crash, b, 'X')
    S.put('cym', s.riser(4 * S.spb, 0.7), 44); S.put('cym', s.riser(8 * S.spb, 0.7), 120); S.chord('pad', s.pad, up('F3 Ab3 C4 G4', 0), 208, 5, 0.7, cut=700); S.note('bass', s.bass, 'F1', 208, 4, 0.7, cut=240, env=200)
    return S.mix(d.room(2.6, 'ferry', bright=0.5, pre=0.025), 0.7, 0.75, 0.42)


# ======================================================================= latin house
def candela():
    """Calle Candela: D minor, 124 bpm. Son clave under a house beat, piano montuno, horns that answer each other."""
    S = Song(124, 78, tail=4); T = S.track
    T('kick', level=-19.5); T('clap', level=-24, rev=0.12); T('hats', level=-31, pan=0.1); T('shaker', level=-32, pan=-0.25); T('conga', level=-24.5, pan=-0.2, rev=0.10); T('bell', level=-31, pan=0.3, rev=0.08); T('clave', level=-33, pan=0.35, rev=0.2); T('timb', level=-28, pan=0.25, rev=0.18); T('guiro', level=-35, pan=-0.4)
    T('bass', level=-19.5, duck=0.45); T('piano', level=-20.5, duck=0.28, rev=0.12, fx=lambda x: d.eq(d.hp(x, 160), ('peak', 2600, 0.8, 3))); T('brass', level=-19.5, rev=0.16, duck=0.12); T('organ', level=-28, duck=0.55, rev=0.15, fx=lambda x: d.hp(x, 200)); T('gtr', level=-20.5, rev=0.25, echo=0.18); T('trp', level=-20, rev=0.22, echo=0.15); T('pad', level=-28, duck=0.5, rev=0.3, fx=lambda x: d.hp(x, 220)); T('fx', level=-29, rev=0.2)
    A = [('D3', 'F4 A4 C5', 'D4'), ('G2', 'F4 Bb4 D5', 'G4'), ('A2', 'E4 G4 C#5', 'A4'), ('D3', 'F4 A4 D5', 'D4')]
    B = [('Bb2', 'F4 Bb4 D5', 'Bb4'), ('C3', 'E4 G4 C5', 'C4'), ('A2', 'E4 G4 C5', 'A4'), ('D3', 'F4 A4 D5', 'D4')]
    def montuno(bar, ch, v=0.8, thin=False):
        """Two bars of the figure: on the one, then all off the beat; octaves outside, thirds inside."""
        for h in (0, 1):
            _, c, top = ch[(bar + h) % 4]; c = up(c, 0); hits = [(0, 'o'), (0.5, 'c'), (1.5, 'c'), (2.0, 'o'), (2.5, 'c'), (3.5, 'o')] if (bar + h) % 2 == 0 else [(0.5, 'c'), (1.0, 'o'), (1.5, 'c'), (2.5, 'o'), (3.0, 'c'), (3.5, 'o')]
            for b, k in hits:
                nxt = up(ch[(bar + h + 1) % 4][1], 0) if b == 3.5 else c
                for q in ([nxt[0], nxt[0] + 12] if k == 'o' and not thin else [c[1], c[2]] if k == 'c' else [nxt[0]]): S.note('piano', s.piano, q + (0 if not thin else 12), (bar + h) * 4 + b, 0.42, v * (0.95 if k == 'o' else 0.75), bright=1.25)
    def tumbao(bar, ch, busy=True):
        r = m(ch[bar % 4][0]); nx = m(ch[(bar + 1) % 4][0]); r = r - 12 if r > 45 else r; nx = nx - 12 if nx > 45 else nx
        if bar % 4 == 0: S.note('bass', s.bass, r, bar * 4, 1.2, 0.8, cut=420, env=1300, sub=0.8)
        S.note('bass', s.bass, r + 7, bar * 4 + 1.5, 1.3, 0.8, cut=420, env=1500, sub=0.8); S.note('bass', s.bass, nx, bar * 4 + 3.0, 1.4 if bar % 4 != 3 else 0.9, 0.85, cut=420, env=1500, sub=0.8)
        if busy: S.note('bass', s.bass, r + 12, bar * 4 + 2.75, 0.2, 0.6, cut=600, env=1500)
    def perc(bar, lv):
        S.hits('kick', s.kick, bar, 'X...X...X...X...', kick=True, f=47, click=0.7) if lv >= 1 else None; S.hits('shaker', s.shaker, bar, 'x-o-x-o-x-o-x-o-', human=2)
        S.hits('hats', s.hat, bar, '..X...X...X...X.', open_=0.14) if lv >= 1 else None
        if lv >= 2: S.hits('clap', s.clap, bar, '....X.......X...'); S.hits('hats', s.hat, bar, 'o-.oo-.oo-.oo-.o')
        for kind, p in (('heel', 'o..-o...o..-....'), ('mute', '..o...o...o.....'), ('slap', '....X.......x...' if bar % 2 == 0 else '....X..o....x...'), ('open', '............X.X.' if bar % 2 == 0 else '..........x.X.X.'), ('low', '................' if bar % 2 == 0 else '......x.x.......')): S.hits('conga', s.conga, bar, p, kind=kind, human=3)
        S.hits('clave', s.clave, bar, '........x...x...'.replace('........x...x...', '....x...x.......') if bar % 2 == 0 else 'x.....x.....x...') if lv >= 1 else None
        if lv >= 3: S.hits('bell', s.cowbell, bar, 'X...o.x.x...o.x.' if bar % 2 else 'x.o.x...x.o.x.o.', human=2); S.hits('guiro', s.guiro, bar, 'X.......X.......')
    def horns(at, high=False):
        L = ['.5:.5:D5 1:.5:F5 1.5:.5:D5 2.5:.5:F5 3:.5:G5 3.5:.5:F5', '0:1:E5 1.5:.5:C5 2:.5:E5 2.5:1.3:G5', '.5:.5:E5 1:.5:G5 1.5:.5:E5 2.5:.5:G5 3:.5:A5 3.5:.5:G5', '0:1:F5 1.5:.5:D5 2:.5:E5 2.5:1.4:D5']
        L2 = ['.5:.5:D5 1:.5:F5 1.5:.5:G5 2.5:.5:A5 3:.5:Bb5 3.5:.5:A5', '0:1:G5 1.5:.5:E5 2:.5:G5 2.5:1.3:C6', '.5:.5:A5 1:.5:G5 1.5:.5:E5 2.5:.5:C5 3:.5:E5 3.5:.5:G5', '0:1:F5 1.5:.5:E5 2:.5:F5 2.5:1.4:D5']
        lo = {'D5': 'Bb4', 'F5': 'D5', 'G5': 'E5', 'E5': 'C5', 'C5': 'A4', 'A5': 'F5', 'Bb5': 'G5', 'C6': 'G5'}
        for i, l in enumerate((L + L2) if high else L + L): S.line('brass', s.brass, at + i, l, 0.85); S.line('brass', s.brass, at + i, ' '.join(':'.join(w.split(':')[:2] + [lo[w.split(':')[2]]]) for w in l.split()), 0.6)
    def fill(bar): S.hits('timb', s.timbale, bar, '........x.xxX.X.', f=330); S.hits('timb', s.timbale, bar, '...........x..xX', f=248)
    for b in range(0, 78):
        lv = 1 if b < 4 else 2 if b < 16 else 3 if b < 32 else 0 if b < 40 else 2 if b < 44 else 3 if b < 68 else 2 if b < 74 else 1
        if b not in (31, 39, 43): perc(b, lv)
        ch = B if 24 <= b < 32 or 44 <= b < 60 else A
        if 4 <= b < 32 or 44 <= b < 74: tumbao(b, ch, b >= 16)
        if b % 2 == 0 and (8 <= b < 32 or 40 <= b < 70): montuno(b, ch, 0.6 if b < 16 else 0.8, thin=40 <= b < 44)
        if 16 <= b < 32 or 44 <= b < 68: S.chord('organ', s.organ, up(ch[b % 4][1], 0), b * 4 + 0.5, 0.3, 0.7); S.chord('organ', s.organ, up(ch[b % 4][1], 0), b * 4 + 2.5, 0.3, 0.6)
        if b in (15, 23, 31, 43, 51, 59, 67): fill(b)
        if b in (8, 16, 24, 44, 52, 60, 68): S.hits('fx', s.crash, b, 'x')
    for i, l in enumerate(('0:.5:D5 1.5:.5:D5 2:.5:F5 2.5:1.2:E5', '1.5:.5:D5 2:1:Bb4', '0:.5:C#5 1.5:.5:C#5 2:.5:E5 2.5:1.2:G5', '1.5:.5:F5 2:1.6:D5')):  # the horns announce the song
        S.line('brass', s.brass, 16 + i, l, 0.7); S.line('brass', s.brass, 20 + i, l, 0.8)
    horns(24); horns(44, True); horns(52, True)
    G = ['0:.75:A4 .75:.25:Bb4 1:.5:A4 1.5:.5:F4 2:1.8:D4', '.5:.5:G4 1:.5:Bb4 1.5:.5:D5 2:1:F5 3:.9:D5', '0:.5:E5 .5:.5:C#5 1:.5:A4 1.5:.5:G4 2:1.8:E4', '.5:.5:F4 1:.5:A4 1.5:.5:D5 2:1.8:F5', '0:.75:A5 .75:.25:G5 1:.5:F5 1.5:.5:E5 2:1.8:D5', '.5:.5:Bb4 1:.5:D5 1.5:.5:G5 2:1:F5 3:.9:D5', '0:.33:E5 .33:.33:F5 .66:.34:E5 1:.5:C#5 1.5:.5:A4 2:1.8:G4', '0:.5:F4 .5:.5:E4 1:2.6:D4']
    for i, l in enumerate(G): S.line('gtr', s.guitar, 32 + i, l, 0.85); r, c, _ = A[i % 4]; S.chord('gtr', s.guitar, up(c, -12), (32 + i) * 4, 3.5, 0.35, strum=0.03); S.note('bass', s.upright, m(r) - 12 if m(r) > 45 else m(r), (32 + i) * 4, 3.4, 0.7); S.chord('pad', s.pad, up(c, 0), (32 + i) * 4, 4, 0.7, cut=1300)
    S.put('fx', s.riser(8 * S.spb, 0.9), 168)
    Tq = ['0:.5:A5 .5:.5:F5 1:1:D5 2.5:.5:E5 3:1:F5', '0:1.5:G5 1.5:.5:F5 2:2:D5', '0:.5:E5 .5:.5:G5 1:1:A5 2.5:.5:G5 3:1:E5', '0:.75:F5 .75:.25:E5 1:3:D5', '0:.5:A5 .5:.5:C6 1:1:D6 2.5:.5:C6 3:1:A5', '0:1.5:Bb5 1.5:.5:A5 2:2:G5', '0:.5:A5 .5:.5:G5 1:.5:E5 1.5:.5:C#5 2:1:E5 3:1:G5', '0:4:D5']
    for i, l in enumerate(Tq): S.line('trp', s.trumpet, 60 + i, l, 0.8, glide=False)
    S.chord('piano', s.piano, ['D3', 'D4', 'F4', 'A4', 'D5'], 74 * 4, 3, 0.9); S.note('bass', s.bass, 'D2', 74 * 4, 1, 0.9, cut=400, env=1200); S.hits('timb', s.timbale, 73, '....x.x.xxxxXXXX', f=300)
    for b in (74, 75, 76, 77): S.hits('shaker', s.shaker, b, 'x-o-x-o-x-o-x-o-', v=1 - 0.2 * (b - 74)); S.hits('conga', s.conga, b, '....o.......o.o.', kind='open', v=0.8 - 0.15 * (b - 74))
    return S.mix(d.room(1.2, 'candela', bright=0.55, pre=0.012), 1.0, 0.75, 0.3)


def sal_y_sol():
    """Sal y Sol: E minor to D major, 118 bpm. The softer side of Candela: nylon guitar comping, tine piano, a muted trumpet by the water."""
    S = Song(118, 72, tail=4); T = S.track
    T('kick', level=-20.5); T('rim', level=-28, pan=0.2, rev=0.12); T('clap', level=-27, rev=0.15); T('hats', level=-33, pan=0.15); T('shaker', level=-31, pan=-0.25); T('conga', level=-26, pan=-0.3, rev=0.1); T('bass', level=-19.5, duck=0.4); T('gtr', level=-22.5, rev=0.15, pan=-0.12, duck=0.15); T('keys', level=-22.5, rev=0.2, duck=0.3, pan=0.12, fx=lambda x: s.chorus(x, mix=0.35)); T('trp', level=-19.5, rev=0.25, echo=0.22); T('solo', level=-20.5, rev=0.25, echo=0.2); T('pad', level=-28, rev=0.35, duck=0.45, fx=lambda x: d.hp(x, 220)); T('brass', level=-22, rev=0.2); T('fx', level=-30, rev=0.2)
    A = [('G3 B3 D4 F#4', 'E2'), ('G3 C#4 E4 F#4', 'A1'), ('F#3 A3 C#4 E4', 'D2'), ('F#3 A3 B3 D4', 'B1')]; B = [('G3 B3 D4 E4', 'G1'), ('A3 C#4 E4 G4', 'A1'), ('F#3 A3 C#4 E4', 'F#1'), ('A3 B3 D#4 G4', 'B1')]
    TA = ['0:.5:B4 .5:.5:D5 1:1:F#5 2.5:.5:E5 3:1:D5', '.5:.5:C#5 1:.5:E5 1.5:2:F#5', '0:.5:A4 .5:.5:C#5 1:1:E5 2.5:.5:D5 3:1:C#5', '.5:.5:D5 1:.5:B4 1.5:2:F#4', '0:.5:B4 .5:.5:D5 1:1:A5 2.5:.5:G5 3:1:E5', '.5:.5:C#5 1:.5:E5 1.5:1:A5 2.5:.5:G5 3:.9:E5', '0:1.5:F#5 1.5:.5:E5 2:1:A4 3:.9:C#5', '0:3:D5']
    TB = ['0:1:B5 1:.5:A5 1.5:1.4:G5 3:1:F#5', '0:1:A5 1:.5:G5 1.5:1.4:E5 3:1:C#5', '.5:.5:C#5 1:.5:E5 1.5:1:A5 2.5:.5:G5 3:.9:E5', '0:.75:F#5 .75:.75:G5 1.5:1:F#5 2.5:1.4:D#5', '0:1:B5 1:.5:A5 1.5:1.4:G5 3:1:D6', '0:1:C#6 1:.5:B5 1.5:1.4:A5 3:1:G5', '.5:.5:F#5 1:.5:A5 1.5:1:C#6 2.5:.5:B5 3:.9:A5', '0:1:B5 1:1:A5 2:1.8:F#5']
    G = ['0:.5:E4 .5:.5:F#4 1:.5:G4 1.5:.5:B4 2:.5:D5 2.5:1.4:F#5', '0:.5:E5 .5:.5:C#5 1:.5:A4 1.5:.5:G4 2:1.9:F#4', '0:.33:A4 .33:.33:B4 .66:.34:C#5 1:.5:E5 1.5:.5:F#5 2:1.9:A5', '0:.5:F#5 .5:.5:D5 1:.5:B4 1.5:.5:A4 2:1.9:F#4', '0:.75:F#5 .75:.25:G5 1:.5:E5 1.5:.5:D5 2:1.9:B4', '.5:.5:C#5 1:.5:D5 1.5:.5:E5 2:.5:G5 2.5:1.4:F#5', '0:.5:E5 .5:.5:C#5 1:.5:D5 1.5:.5:A4 2:1.9:F#4', '0:3.5:B4']
    for b in range(72):
        sec = 'i' if b < 8 else 'a' if b < 24 else 'b' if b < 32 else 'g' if b < 40 else 'k' if b < 44 else 'a2' if b < 52 else 'b2' if b < 68 else 'o'; ch = B if sec in ('b', 'b2') else A; c, r = ch[b % 4]; q = up(c, 0); nx = m(ch[(b + 1) % 4][1]); r = m(r)
        if sec != 'k':
            for i, x in enumerate('x..x..x...x..x..' if b % 2 == 0 else '..x..x..x..x....'):      # two bars of bossa comping
                if x == 'x': S.chord('gtr', s.guitar, q, b * 4 + i * 0.25, 0.45, 0.62 if i else 0.75, strum=0.012, soft=0.5)
            S.hits('shaker', s.shaker, b, 'x-o-x-o-x-o-x-o-', human=2)
        else: S.chord('keys', s.rhodes, q, b * 4, 3.8, 0.55, strum=0.05); S.chord('pad', s.pad, q, b * 4, 4, 0.7, cut=1300)
        if b >= 4 and sec != 'k':
            S.hits('kick', s.kick, b, 'X...X...X...X...', kick=True, f=48, click=0.4); S.hits('rim', s.rim, b, 'x..x..x...x.x...' if b % 2 == 0 else '..x..x..x..x..x.', human=3)
            S.note('bass', s.upright, r, b * 4, 1.4, 0.85); S.note('bass', s.upright, r + 7, b * 4 + 1.5, 1.3, 0.75); S.note('bass', s.upright, nx + (12 if nx < r - 6 else 0), b * 4 + 3.5, 0.45, 0.7)
        if sec in ('a', 'b', 'g', 'a2', 'b2') and b >= 12: S.hits('hats', s.hat, b, '..X...X...X...X.', open_=0.11); S.hits('clap', s.clap, b, '....X.......X...'); [S.hits('conga', s.conga, b, p, kind=k, human=3) for k, p in (('heel', 'o..-o...o..-....'), ('slap', '....x.......x...'), ('open', '............x.x.' if b % 2 == 0 else '..........o.x.x.'))]
        if sec in ('a2', 'b', 'b2', 'g'): S.chord('keys', s.rhodes, q[1:], b * 4 + 0.5, 0.9, 0.5, strum=0.01); S.chord('keys', s.rhodes, q[1:], b * 4 + 2.75, 0.7, 0.45, strum=0.01); S.chord('pad', s.pad, q, b * 4, 4, 0.6, cut=1500)
        if 8 <= b < 24: S.line('trp', s.trumpet, b, TA[b % 8], 0.72, mute=True)
        if sec == 'a2': S.line('trp', s.trumpet, b, TA[(b - 44) % 8], 0.8)
        if sec == 'b': S.line('trp', s.trumpet, b, TB[b % 8], 0.8)
        if sec == 'b2': S.line('trp', s.trumpet, b, TB[(b - 52) % 8], 0.85); (S.line('brass', s.brass, b, ('.5:.5:D5 1.5:.5:D5 2.5:1:B4', '.5:.5:E5 1.5:.5:E5 2.5:1:C#5', '.5:.5:C#5 1.5:.5:C#5 2.5:1:A4', '.5:.5:D#5 1.5:.5:D#5 2.5:1:F#5')[(b - 52) % 4], 0.6) if b >= 60 else None)
        if sec == 'g': S.line('solo', s.guitar, b, G[b - 32], 0.9, soft=0.5)
        if b in (12, 24, 44, 52, 60, 68): S.hits('fx', s.crash, b, 'x')
    S.put('fx', s.riser(8 * S.spb, 0.8), 168); S.chord('gtr', s.guitar, up('D3 A3 C#4 F#4 A4', 0), 288, 3.5, 0.7, strum=0.06); S.note('bass', s.upright, 'D2', 288, 3, 0.7)
    return S.mix(d.room(1.3, 'sal', bright=0.5, pre=0.015), 0.85, 0.75, 0.3)


# ======================================================================= lo-fi
def alcak_gelgit():
    """Alçak Gelgit: B flat, 76 bpm, lazy sixteenths. Tine piano, a nylon guitar, dust on the record."""
    S = Song(76, 50, tail=5, swing=0.30); T = S.track
    T('kick', level=-20.5); T('snare', level=-23, rev=0.08); T('hats', level=-35, pan=0.12); T('perc', level=-36, pan=-0.3, rev=0.2); T('bass', level=-20, duck=0.2, fx=lambda x: d.lp(x, 1500, 1)); T('keys', level=-19.5, duck=0.22, rev=0.18, fx=lambda x: s.chorus(d.lp(x, 4200, 1), mix=0.35, rate=0.4)); T('gtr', level=-21, rev=0.28, echo=0.22, pan=0.1); T('pad', level=-30, rev=0.4, duck=0.3, fx=lambda x: d.lp(d.hp(x, 250), 2600)); T('bell', level=-30, rev=0.45, echo=0.4, pan=-0.2)
    P = [('Eb3 G3 Bb3 D4 F4', 'Eb2'), ('D3 F3 A3 C4', 'D2'), ('C3 Eb3 G3 Bb3 D4', 'C2'), ('Eb3 G3 A3 D4', 'F2'), ('G3 Bb3 D4 F4 A4', 'G1'), ('F3 A3 C4 D4', 'D2'), ('Eb3 G3 Bb3 D4', 'Eb2'), ('F#3 A3 C4 F4', 'D2')]
    Q = [('Ab3 C4 Eb4 G4', 'Ab1'), ('G3 Bb3 D4 F4', 'G1'), ('Eb3 G3 Bb3 D4', 'C2'), ('Eb3 A3 C4 D4', 'F1')]
    M1 = ['.5:.5:D5 1:.5:F5 1.5:1:D5 2.75:.25:C5 3:1:Bb4', '0:1.5:A4 2:.5:C5 2.5:1.4:D5', '.5:.5:G4 1:.5:Bb4 1.5:1:D5 2.75:.25:Eb5 3:1:D5', '0:2.5:C5', '.5:.5:D5 1:.5:F5 1.5:.75:A5 2.25:.25:G5 2.5:1.4:F5', '0:.75:D5 .75:.25:C5 1:2:A4', '.5:.5:Bb4 1:.5:D5 1.5:1:G5 2.75:.25:F5 3:1:D5', '0:1:C5 1:.5:D5 1.5:2:A4']
    M2 = ['0:.5:G5 .5:.5:Eb5 1:1.5:C5 2.75:.25:D5 3:.9:Eb5', '0:1.5:D5 1.5:.5:Bb4 2:1.8:G4', '.5:.5:G4 1:.5:Bb4 1.5:.5:D5 2:.5:Eb5 2.5:1.4:D5', '0:2.5:C5 3:.5:A4 3.5:.5:Bb4']
    def beat(b, lv, fill=False):
        S.hits('kick', s.kick, b, 'X......x..x.....' if b % 2 == 0 else 'X..x......x.....', kick=True, f=52, click=0.25, sec=0.34, drive=2.4, human=5); S.hits('snare', s.snare, b, '....X.......X...' if not fill else '....X..o....X.ox', f=205, tone=0.8, sec=0.2, bright=3200, human=7)
        S.hits('hats', s.hat, b, 'x.o.x.o-x.o.x.oo' if lv > 1 else 'x...o...x...o...', bright=0.8, human=5)
        if lv > 1: S.hits('perc', s.rim, b, '..........o..o..' if b % 2 else '......o.........', human=6)
    def keys(b, c, r, v=0.62, soft=False):
        c = up(c, 0); S.chord('keys', s.rhodes, c, b * 4, 1.6 if not soft else 3.7, v, strum=0.025)
        if not soft: S.chord('keys', s.rhodes, c[1:], b * 4 + 2.5, 1.3, v * 0.7, strum=0.02)
        S.note('bass', s.upright, r, b * 4, 1.6, 0.8)
        if not soft: S.note('bass', s.upright, m(r) + (7 if b % 2 == 0 else 12), b * 4 + 2.5, 0.9, 0.65); S.note('bass', s.upright, m(r) + 0, b * 4 + 3.5, 0.45, 0.55)
    form = ['i'] * 4 + ['a'] * 16 + ['b'] * 8 + ['a2'] * 8 + ['k'] * 4 + ['b2'] * 8 + ['o'] * 2; cnt = {}
    for b, f in enumerate(form):
        i = cnt[f] = cnt.get(f, -1) + 1; c, r = (Q[i % 4] if f in ('b', 'b2') else P[i % 8])
        keys(b, c, r, 0.55 if f in 'iok' else 0.65, f in ('i', 'k', 'o')); S.chord('pad', s.pad, up(c, 0)[-3:], b * 4, 4, 0.6, cut=1000) if f in ('b', 'b2', 'a2') else None
        if f not in ('i', 'k', 'o'): beat(b, 1 if f == 'a' and i < 4 else 2, i % 8 == 7 or b in (27, 47))
        if f == 'a' and i >= 4: S.line('gtr', s.guitar, b, M1[i % 8] if i < 12 else M1[i % 4 + 4], 0.75, soft=0.6)
        if f in ('b', 'b2'): S.line('gtr', s.guitar, b, M2[i % 4], 0.8, soft=0.6)
        if f == 'b2': S.line('bell', s.bell, b, ('0:1:C6 1.5:2:G5', '0:1:Bb5 1.5:2:F5', '0:1:G5 1.5:2:D5', '0:1:A5 1.5:2:C5')[i % 4], 0.5, dec=1.0)
        if f == 'a2': S.line('keys', s.rhodes, b, ('.5:.5:F5 1:.75:D5 1.75:.25:C5 2:1.6:D5', '1.5:.5:A4 2:.5:C5 2.5:1:F5', '.5:.5:Eb5 1:.75:D5 1.75:.25:Bb4 2:1.6:G4', '2:.5:A4 2.5:.5:C5 3:.8:Eb5', '.5:.5:F5 1:.75:A5 1.75:.25:G5 2:1.6:F5', '1.5:.5:D5 2:.5:C5 2.5:1:A4', '.5:.5:G4 1:.75:Bb4 1.75:.25:D5 2:1.6:F5', '0:3:C5')[i], 0.6)
        if f in ('i', 'k'): S.line('bell', s.bell, b, ('0:2:F5 2.5:1:D5', '1:2:C5', '0:2:G5 2.5:1:D5', '1:2:A4')[i % 4], 0.45, dec=1.2)
    S.chord('keys', s.rhodes, ['Bb2', 'F3', 'A3', 'D4', 'F4', 'C5'], 200, 6, 0.55, strum=0.09); S.note('bass', s.upright, 'Bb1', 200, 5, 0.7)
    dust = lambda x: s.tape(x, lp=8200, hiss=0.0012) + np.stack([s.crackle(len(x), 1), s.crackle(len(x), 2)], 1)
    return S.mix(d.room(1.5, 'lofi', bright=0.35, pre=0.02), 0.8, 0.75, 0.35, 2200, loud=-15.0, master=dust, air=0)


def tuzlu_kahve():
    """Tuzlu Kahve: D flat, 82 bpm. Same crackle, another afternoon: bell melody, brushed beat, guitar answers."""
    S = Song(82, 49, tail=5, swing=0.34); T = S.track
    T('kick', level=-21); T('snare', level=-24.5, rev=0.1); T('hats', level=-34, pan=-0.12); T('perc', level=-35, pan=0.3, rev=0.2); T('bass', level=-20, duck=0.15, fx=lambda x: d.lp(x, 1300, 1)); T('keys', level=-20, duck=0.2, rev=0.2, fx=lambda x: s.chorus(d.lp(x, 3800, 1), mix=0.4, rate=0.35)); T('mel', level=-21, rev=0.35, echo=0.3, pan=0.08, fx=lambda x: d.lp(x, 5200, 1)); T('gtr', level=-23.5, rev=0.3, echo=0.2, pan=-0.2); T('pad', level=-29, rev=0.4, duck=0.3, fx=lambda x: d.lp(d.hp(x, 250), 2300))
    P = [('Db3 F3 Ab3 C4 Eb4', 'Db2'), ('Db3 F3 Ab3 C4', 'Bb1'), ('Db3 Gb3 Bb3 Eb4', 'Eb2'), ('C3 F3 Gb3 Bb3', 'Ab1')]; Q = [('F3 Ab3 Bb3 Db4', 'Gb1'), ('Eb3 Gb3 B3 Db4', 'Gb1'), ('F3 Ab3 C4 Eb4', 'F1'), ('D3 Ab3 C4 F4', 'Bb1'), ('Db3 Gb3 Bb3 Eb4', 'Eb2'), ('C3 Gb3 Bb3 F4', 'Ab1'), ('Db3 F3 Ab3 C4 Eb4', 'Db2'), ('C3 E3 Bb3 Db4', 'C2')]
    M1 = ['0:.5:Ab5 .5:.5:F5 1:1:Eb5 2.5:.5:C5 3:1:Bb4', '1:.5:F5 1.5:1:Ab5 3:.5:Bb5 3.5:.5:Ab5', '0:1.5:Gb5 1.5:.5:F5 2:1.8:Db5', '.5:.5:Bb4 1:.5:C5 1.5:1:Eb5 3:1:C5', '0:.5:Ab5 .5:.5:F5 1:1:Eb5 2.5:.5:F5 3:1:Ab5', '1:.5:C6 1.5:1:Bb5 3:1:Ab5', '0:1:Gb5 1:.5:F5 1.5:.5:Eb5 2:1.8:Bb4', '0:1:C5 1:.5:Db5 1.5:2:Eb5']
    M2 = ['0:1:Db5 1.5:.5:F5 2:1.8:Ab5', '0:1:Gb5 1.5:.5:Eb5 2:1.8:Db5', '0:1:C5 1.5:.5:Eb5 2:1.8:Ab5', '0:1:F5 1.5:.5:D5 2:1.8:C5', '.5:.5:Bb4 1:.5:Db5 1.5:1:F5 3:1:Gb5', '0:1:F5 1.5:.5:Eb5 2:1.8:C5', '0:2.5:F5 3:1:Eb5', '0:1.5:E5 1.5:2:G5']
    form = ['i'] * 4 + ['a'] * 16 + ['b'] * 8 + ['k'] * 4 + ['a2'] * 8 + ['b2'] * 8; cnt = {}
    for b, f in enumerate(form):
        i = cnt[f] = cnt.get(f, -1) + 1; c, r = Q[i % 8] if f[0] == 'b' else P[i % 4]; q = up(c, 0); soft = f in ('i', 'k'); S.chord('keys', s.rhodes, q, b * 4, 3.7 if soft else 1.4, 0.55, strum=0.03)
        if not soft: S.chord('keys', s.rhodes, q[1:], b * 4 + 1.75, 0.6, 0.38, strum=0.015); S.chord('keys', s.rhodes, q[1:], b * 4 + 2.5, 1.3, 0.45, strum=0.02)
        S.note('bass', s.upright, r, b * 4, 1.9 if not soft else 3.4, 0.8)
        if not soft: S.note('bass', s.upright, m(r) + 7, b * 4 + 2.25, 0.5, 0.6); S.note('bass', s.upright, m(r) + 12, b * 4 + 2.75, 0.9, 0.62)
        if not soft: S.hits('kick', s.kick, b, 'X.....x...x.....' if b % 2 == 0 else 'X.x.......x..x..', kick=True, f=50, click=0.2, sec=0.32, drive=2.2, human=6); S.hits('snare', s.snare, b, '....X.......X...' if i % 8 != 7 else '....X.......X.oo', f=230, tone=0.4, sec=0.22, bright=2800, human=8); S.hits('hats', s.shaker, b, 'x-o-x-o-x-o-x-oo', human=5); S.hits('perc', s.rim, b, '......o....o....' if b % 2 else '..............o.', human=6)
        if f[0] == 'b' or f == 'a2': S.chord('pad', s.pad, q[-3:], b * 4, 4, 0.6, cut=950)
        if f == 'a' and i >= 4: S.line('mel', s.bell, b, M1[i % 8] if i < 12 else M1[i % 8], 0.6, ratio=1.0, idx=1.4, dec=1.1, oct=0)
        if f == 'a' and i >= 12 or f == 'a2': S.line('gtr', s.guitar, b, ('2.5:.5:Ab4 3:.9:C5', '0:.5:Bb4 .5:.5:Ab4 1:1.5:F4', '2.5:.5:Bb4 3:.9:Db5', '0:.5:Eb5 .5:.5:C5 1:1.5:Ab4')[i % 4], 0.6, soft=0.62)
        if f == 'a2': S.line('mel', s.rhodes, b, M1[i % 8], 0.65)
        if f in ('b', 'b2'): S.line('gtr' if f == 'b' else 'mel', s.guitar if f == 'b' else s.bell, b, M2[i % 8], 0.75, **(dict(soft=0.6) if f == 'b' else dict(ratio=1.0, idx=1.4, dec=1.2)))
        if soft: S.line('gtr', s.guitar, b, ('0:1:Ab4 1.5:2:F4', '1:2.5:C5', '0:1:Bb4 1.5:2:Gb4', '1:2.5:Eb4')[i % 4], 0.5, soft=0.65)
    S.chord('keys', s.rhodes, up('Db3 Ab3 C4 Eb4 F4', 0), 192, 5, 0.5, strum=0.10); S.note('bass', s.upright, 'Db2', 192, 4, 0.7)
    dust = lambda x: s.tape(x, wow=0.0011, lp=7600, hiss=0.0012) + np.stack([s.crackle(len(x), 3), s.crackle(len(x), 4)], 1)
    return S.mix(d.room(1.6, 'kahve', bright=0.35, pre=0.02), 0.8, 0.75, 0.35, 2200, loud=-15.0, master=dust, air=0)


def ident(kind):
    """Four seconds between two songs: the station says its name in its own instruments, always with the five notes of the town."""
    S = Song({'sunset': 104, 'candela': 124, 'gelgit': 76}[kind], 2, tail=2.5, swing=0.3 if kind == 'gelgit' else 0); T = S.track; T('mel', level=-19, rev=0.35, echo=0.3); T('pad', level=-24, rev=0.35); T('bass', level=-22); T('drum', level=-21, rev=0.15); T('fx', level=-26, rev=0.3)
    if kind == 'sunset':
        S.line('mel', s.lead, 0, '0:.5:A4 .5:.5:D5 1:.5:E5 1.5:2:F#5 3.5:.5:E5 4:3:A5', 0.85, glide=True); S.chord('pad', s.stack, 'D4 F#4 A4'.split(), 0, 3.4, 0.7, cut=3600); S.chord('pad', s.stack, 'E4 G4 A4 D5'.split(), 4, 3.4, 0.7, cut=3000); S.note('bass', s.bass, 'D2', 0, 3.4, 0.8); S.note('bass', s.bass, 'A1', 4, 3, 0.8); S.hits('drum', s.kick, 0, 'X.......X.......'); S.hits('drum', s.snare, 0, '....X.......X.xx', gate=0.2); S.hits('drum', s.kick, 1, 'X...............'); S.put('fx', s.riser(4 * S.spb, 0.6), 0); S.hits('fx', s.crash, 1, 'X')
    elif kind == 'candela':
        S.line('mel', s.brass, 0, '0:.5:A4 .5:.5:D5 1.5:.5:E5 2.5:1.3:F#5 4:.5:E5 5:.5:F#5 5.5:1.6:A5', 0.9); S.line('mel', s.brass, 0, '0:.5:F#4 .5:.5:A4 1.5:.5:B4 2.5:1.3:D5 4:.5:C#5 5:.5:D5 5.5:1.6:F#5', 0.6); S.chord('pad', s.piano, 'D4 F#4 A4 D5'.split(), 0.5, 0.4, 0.8); S.chord('pad', s.piano, 'D4 F#4 B4'.split(), 2.5, 1, 0.8); S.chord('pad', s.piano, 'D3 A3 D4 F#4'.split(), 5.5, 1.6, 0.9); S.note('bass', s.bass, 'D2', 0, 1.2, 0.8); S.note('bass', s.bass, 'G2', 2.5, 1.2, 0.8); S.note('bass', s.bass, 'D2', 5.5, 1.5, 0.9)
        S.hits('drum', s.kick, 0, 'X...X...X...X...'); S.hits('drum', s.kick, 1, 'X.....X.........'); S.hits('drum', s.conga, 0, '..x.X.x...x.x.X.'); S.hits('fx', s.timbale, 0, '............xxxX'); S.hits('fx', s.shaker, 0, 'x-o-x-o-x-o-x-o-')
    else:
        S.line('mel', s.bell, 0, '0:1:A4 1:.75:D5 1.75:.25:E5 2:3:F#5 5:.75:E5 5.75:2:A4', 0.65, ratio=1.0, idx=1.4, dec=1.5); S.chord('pad', s.rhodes, 'D3 A3 C#4 F#4'.split(), 0, 3.6, 0.5, strum=0.06); S.chord('pad', s.rhodes, 'G2 F#3 B3 D4'.split(), 4, 3.6, 0.5, strum=0.06); S.note('bass', s.upright, 'D2', 0, 3, 0.7); S.note('bass', s.upright, 'G1', 4, 3, 0.7); S.hits('drum', s.kick, 0, 'X......x........', f=52, click=0.2); S.hits('drum', s.snare, 0, '............x...', f=205, bright=2800); S.hits('fx', s.shaker, 0, 'x.o.x.o.x.o.x.oo')
    for k in [k for k, x in S.tracks.items() if not np.any(x)]: S.tracks.pop(k)
    return S.mix(d.room(1.6, 'ident', bright=0.45), 0.8, 0.75, 0.35, loud=-15.0, air=0 if kind == 'gelgit' else 3.5, master=(lambda x: s.tape(x, lp=8200, hiss=0.0012)) if kind == 'gelgit' else None)


# ======================================================================= menu theme
THEME = ['0:1:A4 1:1:D5 2:.5:E5 2.5:1.5:F#5', '0:1.5:E5 1.5:.5:D5 2:2:A4', '0:1:D5 1:.5:E5 1.5:.5:F#5 2:1.5:A5 3.5:.5:F#5', '0:3.5:E5', '0:1:F#5 1:.5:E5 1.5:1:D5 2.5:.5:B4 3:1:D5', '0:1.5:E5 1.5:.5:G5 2:1:F#5 3:1:E5', '0:1:D5 1:.5:B4 1.5:.5:D5 2:2:F#5', '0:1.5:E5 1.5:.5:D5 2:2:E5']
def santa_vela():
    """Santa Vela, main theme: D major, 84 bpm, loops without an end. The first five notes are the sound of the whole interface."""
    S = Song(84, 40, loop=True); T = S.track
    T('pad', level=-23.5, rev=0.35, duck=0.2, fx=lambda x: s.chorus(d.hp(x, 130), mix=0.45)); T('piano', level=-21, rev=0.32); T('gtr', level=-23, rev=0.3, echo=0.25, pan=-0.15); T('lead', level=-20.5, rev=0.32, echo=0.28); T('str', level=-24.5, rev=0.4); T('bass', level=-20.5, duck=0.25); T('arp', level=-29, rev=0.25, echo=0.4, pan=0.2, duck=0.3); T('kick', level=-21.5); T('snare', level=-25, rev=0.25); T('hats', level=-35, pan=0.15); T('cym', level=-30, rev=0.3)
    H = [('D3 A3 E4 F#4', 'D2'), ('C#3 A3 E4 A4', 'C#2'), ('B2 A3 D4 F#4', 'B1'), ('G2 B3 D4 A4', 'G1'), ('D3 A3 D4 F#4', 'F#1'), ('E3 G3 B3 D4', 'E2'), ('G3 B3 D4 F#4', 'G1'), ('A3 D4 E4 G4', 'A1')]
    for b in range(40):
        c, r = H[b % 8]; sec = b // 8; q = up(c, 0); S.chord('pad', s.pad, q, b * 4, 4, 0.8, cut=(1100, 1500, 2300, 1400, 2600)[sec], a=0.9)
        if sec in (0, 3): S.chord('piano', s.piano, [q[0]] + q[2:], b * 4, 3.6, 0.42, strum=0.06, bright=0.55); S.note('piano', s.piano, q[1], b * 4 + 1.5, 1.2, 0.3, bright=0.5); S.note('piano', s.piano, q[-1], b * 4 + 2.5, 1.2, 0.32, bright=0.5)
        if sec in (0, 3): S.line('piano', s.piano, b, THEME[b % 8], 0.62, bright=0.7) if sec == 0 else S.line('gtr', s.guitar, b, THEME[b % 8], 0.8)
        if sec in (1, 2, 4):
            pat = 'r..r..r.' if sec == 1 else 'r.rr.rRr'
            for i, ch in enumerate(pat):
                if ch != '.': S.note('bass', s.bass, m(r) + (12 if ch == 'R' else 0), b * 4 + i * 0.5, 0.45 if sec != 1 else 1.0, 0.75, cut=420, env=1100 if sec == 1 else 1700)
            arp(S, 'arp', s.pluck, b, c, [0, 2, 3, 2, 1, 3, 2, 3, 4, 3, 2, 3, 1, 2, 3, 2], k=12, v=0.5 if sec == 1 else 0.65, env=2600); S.hits('hats', s.hat, b, 'x.o.x.o.x.o.x.oo'); S.hits('kick', s.kick, b, 'X.......X.x.....' if sec == 1 else 'X......xX.x.....', kick=True); S.hits('snare', s.snare, b, '....X.......X...', gate=0.18, f=176)
        else: S.note('bass', s.bass, r, b * 4, 3.8, 0.6, cut=240, env=250, sub=0.9)
        if sec == 1: S.line('gtr', s.guitar, b, ('.5:.5:A4 1:.5:D5 1.5:1.5:F#5 3:.9:E5', '.5:.5:A4 1:.5:C#5 1.5:2.3:E5', '.5:.5:F#4 1:.5:B4 1.5:1.5:D5 3:.9:E5', '0:3.6:B4', '.5:.5:A4 1:.5:D5 1.5:1.5:A5 3:.9:F#5', '0:1:G5 1:.5:F#5 1.5:.5:E5 2:1.8:D5', '.5:.5:B4 1:.5:D5 1.5:1.5:F#5 3:.9:D5', '0:3.6:E5')[b % 8], 0.75)
        if sec in (2, 4): S.line('lead', s.lead, b, THEME[b % 8], 0.8, glide=True, cut=3000); S.chord('str', s.strings, [x + 12 for x in q[-2:]], b * 4, 4, 0.65)
        if sec == 4: S.line('str', s.strings, b, ('0:2:F#5 2:2:A5', '0:2:G5 2:2:E5', '0:4:F#5', '0:2:G5 2:2:B5', '0:2:A5 2:2:F#5', '0:4:G5', '0:2:F#5 2:2:D5', '0:2:G5 2:2:A5')[b % 8], 0.7)
    for b in (8, 16, 32): S.hits('cym', s.crash, b, 'x'); 
    S.put('cym', s.riser(4 * S.spb, 0.7), 60); S.put('cym', s.riser(8 * S.spb, 0.7), 120)
    return S.mix(d.room(2.6, 'menu', bright=0.5, pre=0.025), 0.62, 0.75, 0.42, loud=-16.0)


# ======================================================================= pursuit (two layers, same length, played together)
def pursuit(high):
    S = Song(132, 32, loop=True); T = S.track
    T('bass', level=-19, duck=0.35); T('sub', level=-23, duck=0.3); T('tick', level=-32, pan=0.2, rev=0.1); T('pulse', level=-27, echo=0.35, rev=0.2, duck=0.4); T('str', level=-25, rev=0.3); T('hit', level=-24, rev=0.35)
    T('kick', level=-18); T('snare', level=-20, rev=0.12); T('hats', level=-29); T('tom', level=-22, rev=0.2); T('brass', level=-20.5, rev=0.25); T('lead', level=-22.5, rev=0.2, echo=0.2)
    R = ['E1', 'E1', 'E1', 'E1', 'C2', 'C2', 'D2', 'B1']; CH = ['E3 G3 B3', 'E3 G3 B3', 'E3 G3 C4', 'E3 G3 B3', 'E3 G3 C4', 'E3 A3 C4', 'F#3 A3 D4', 'F#3 A3 D#4']
    for b in range(32):
        r = m(R[b % 8]); c = CH[b % 8]
        if not high:
            for i in range(16):
                k = [0, 0, 12, 0, 0, 10, 0, 12, 0, 0, 12, 0, 7, 0, 10, 12][i]; S.note('bass', s.bass, r + k, b * 4 + i * 0.25, 0.19, 0.85 if i % 4 == 0 else 0.62, cut=300 + 260 * (1 + np.sin(b / 32 * 2 * np.pi * 2)), env=1500, dec=0.06)
            S.note('sub', s.bass, r, b * 4, 3.9, 0.6, cut=140, env=0, sub=1.0); S.hits('tick', s.hat, b, 'x-o-x-o-x-o-x-oo'); S.hits('tick', s.rim, b, '...o..o....o..o.')
            if b % 8 in (6, 7): S.chord('str', s.strings, up(c, 12), b * 4, 4, 0.7)
            else: S.chord('str', s.strings, up(c, 12)[-2:], b * 4, 4, 0.35)
            if b % 4 == 0: S.hits('hit', s.tom, b, 'X', f=62)
            if b % 2 == 1: arp(S, 'pulse', s.pluck, b, c, [None, None, 0, None, None, 2, None, None, 1, None, None, 2, None, 3, None, None], k=24, v=0.6)
        else:
            S.hits('kick', s.kick, b, 'X..x..x.X..x....' if b % 4 != 3 else 'X..x..x.X.x.x.x.', kick=True, f=50); S.hits('snare', s.snare, b, '....X.......X...' if b % 8 != 7 else '....X..x.xx.XxXX', gate=0.08); S.hits('hats', s.hat, b, 'x-o-x-o-x-o-x-o-'); S.hits('hats', s.hat, b, '..x...x...x...x.', open_=0.12)
            if b % 4 == 3: S.hits('tom', s.tom, b, '..........X.x.X.', f=140); S.hits('tom', s.tom, b, '...........x.X.X', f=95)
            ost = [0, 0, 3, 0, 7, 0, 3, 2, 0, 0, 3, 0, 8, 7, 3, 2]; base = m('E4') if b % 8 < 4 else m('C4') if b % 8 < 6 else m('D4') if b % 8 == 6 else m('B3')
            if b % 8 >= 4: ost = [0, 0, 4, 0, 7, 0, 4, 2, 0, 0, 4, 0, 9, 7, 4, 2]
            for i, o in enumerate(ost): S.note('lead' if b >= 16 else 'str', s.strings, base + o + 12, b * 4 + i * 0.25, 0.2, 0.9 if i % 4 == 0 else 0.6, short=True, cut=5200)
            if b % 8 in (0, 4): S.chord('brass', s.brass, up(c, 0) + [m(c.split()[0]) - 12], b * 4, 2.6, 0.95, rise=0.09); S.chord('brass', s.brass, up(c, 0), b * 4 + 3, 0.4, 0.8)
            if b % 8 in (2, 6): S.chord('brass', s.brass, up(c, 0), b * 4, 0.35, 0.9); S.chord('brass', s.brass, up(c, 0), b * 4 + 0.75, 0.35, 0.9); S.chord('brass', s.brass, up(c, 0), b * 4 + 1.5, 1.6, 0.9)
            if b % 8 == 7: S.line('brass', s.brass, b, '0:.5:B4 .5:.5:C5 1:.5:D#5 1.5:.5:F#5 2:1.9:A5', 0.85)
    for k in [k for k, x in S.tracks.items() if not np.any(x)]: S.tracks.pop(k)
    return S.mix(d.room(1.4, 'pursuit', bright=0.45), 1.0, 0.75, 0.35, loud=-16.0)


# ======================================================================= club
def club():
    """Pulsar: what plays in the club, 126 bpm, sixteen bars that never stop."""
    S = Song(126, 16, loop=True); T = S.track
    T('kick', level=-16); T('clap', level=-23, rev=0.2); T('hats', level=-28); T('sh', level=-31, pan=0.3); T('bass', level=-17.5, duck=0.7); T('stab', level=-22, rev=0.3, echo=0.45, duck=0.4); T('acid', level=-24, echo=0.2, rev=0.1, duck=0.4); T('perc', level=-28, pan=-0.3, rev=0.15); T('pad', level=-28, duck=0.8, rev=0.3)
    for b in range(16):
        S.hits('kick', s.kick, b, 'X...X...X...X...' if b % 8 != 7 else 'X...X...X.....x.', kick=True, f=46, click=0.8); S.hits('clap', s.clap, b, '....X.......X...'); S.hits('hats', s.hat, b, '..X...X...X...X.', open_=0.13); S.hits('hats', s.hat, b, 'o-.-o-.-o-.-o-.-'); S.hits('sh', s.shaker, b, 'x-oxx-oxx-oxx-ox'); S.hits('perc', s.conga, b, '...x..x....x..o.', kind='open', f=240); S.hits('perc', s.rim, b, '.......x......x.')
        r = m('F1') if b % 8 < 6 else m('Db2') if b % 8 == 6 else m('Eb2')
        for i, k in enumerate([None, None, 0, 0, None, None, 0, 12, None, None, 0, 0, None, 3, 0, 10]):
            if k is not None: S.note('bass', s.bass, r + k, b * 4 + i * 0.25, 0.22, 0.85, cut=300, env=1700, dec=0.07)
        c = 'F3 Ab3 C4 Eb4' if b % 8 < 6 else 'F3 Ab3 Db4' if b % 8 == 6 else 'G3 Bb3 Eb4'
        for p in ((0.75, 1.5, 3.25) if b % 2 == 0 else (0.75, 2.5)): S.chord('stab', s.stack, up(c, 12), b * 4 + p, 0.16, 0.8, cut=2600, voices=3, dc=0.1, s=0.2)
        S.chord('pad', s.pad, up(c, 0), b * 4, 4, 0.7, cut=700 + 900 * (0.5 - 0.5 * np.cos(2 * np.pi * b / 16)))
        if b >= 8:
            for i, k in enumerate([0, 12, 0, 3, None, 0, 15, None, 0, 10, None, 12, 3, None, 0, 7]):
                if k is not None: S.note('acid', s.bass, m('F2') + k, b * 4 + i * 0.25, 0.18, 0.7, cut=500 + 180 * (b - 8), env=2400, q=6.0, dec=0.08, sub=0.0, drive=2.5)
    return S.mix(d.room(0.9, 'club', bright=0.4), 1.0, 0.75, 0.35, loud=-12.0)
def through_wall(x):
    """The same club from the pavement: only the low end and the door gap come through, and the shop window hums along."""
    q = x.mean(1); low = d.cyc(lambda u: d.lp(u, 105, 3), q); mid = d.cyc(lambda u: d.lp(d.bp(u, 180, 620, 1), 700, 2), q); w = d.cyc(lambda u: d.modes(d.lp(u, 200, 2), [61, 97, 143, 212], [0.3, 0.25, 0.18, 0.1], [1, 0.8, 0.5, 0.25]), q)
    return d.conv(d.unit(low) + 0.10 * d.unit(mid) + 0.35 * d.unit(w), d.room(0.5, 'wall', ch=1, bright=0.3)[:, 0] * 0.25 + np.eye(1, N(0.675))[0], True)
