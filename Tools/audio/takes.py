"""Sounds made by Codex's Sound plugin, cut into game sounds. clips.py holds what was asked for, SourceArt/Audio/takes/<clip>.flac the
untouched takes that are in use (in git, because they cannot be made again), SOUNDS below which take replaces which synthesised sound.
Editing only cuts, fades, closes loops, evens out slow level changes and sets the level; the sound itself stays as it came.
usage: takes.py look <clip> [...]     events and evenness of raw takes;     takes.py keep     copies the takes in use from _raw/codex to SourceArt/Audio/takes
"""
import os, sys
import numpy as np
import dsp as d, clips
from dsp import N

ART = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'SourceArt', 'Audio'); KEPT = os.path.join(ART, 'takes'); FRESH = os.path.join(ART, '_raw', 'codex')
_seen = {}


# ---------- files
def path(clip):
    if clip.startswith('ace/'): p = os.path.join(ART, '_raw', 'compose', clip[4:] + '.flac'); return p if os.path.exists(p) else None
    p = os.path.join(KEPT, clip + '.flac'); r = clips.find(clip); q = os.path.join(FRESH, r[0] if r else '', clip + '.wav'); return p if os.path.exists(p) else q if os.path.exists(q) else None
def _read(p):
    import av
    with av.open(p) as f: s = f.streams.audio[0]; x = [np.atleast_2d(a.to_ndarray()) for a in f.decode(s)]; pl = s.format.is_planar; ch = s.channels; r = s.rate
    x = np.concatenate([a.T if pl else a.reshape(-1, ch) for a in x]); x = x.astype(float) / (1.0 if x.dtype.kind == 'f' else -float(np.iinfo(x.dtype).min))
    if r != d.SR: from scipy import signal as sg; x = sg.resample_poly(x, d.SR, r, axis=0)
    return x
def raw(clip):
    if clip not in _seen: _seen[clip] = _read(path(clip))
    return _seen[clip]
def mono(x):
    """One channel for placed sounds: the mean, unless the two sides cancel each other; then the louder side."""
    if x.ndim == 1: return x
    if x.shape[1] == 1: return x[:, 0]
    a, b = d.rms(x[:, 0]), d.rms(x[:, 1]); c = np.corrcoef(x[:, 0], x[:, 1])[0, 1] if min(a, b) > 1e-7 else 0; return x.mean(1) if c > 0.6 else x[:, 0] if a >= b else x[:, 1]
def keep():
    import subprocess
    os.makedirs(KEPT, exist_ok=True)
    for c in sorted({c for s in SOUNDS.values() for c in s['clips'] if not c.startswith('ace/')}):
        r = clips.find(c); q = os.path.join(FRESH, r[0], c + '.wav'); p = os.path.join(KEPT, c + '.flac')
        if os.path.exists(q) and (not os.path.exists(p) or os.path.getmtime(p) < os.path.getmtime(q)): subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', q, '-compression_level', '12', p], check=True); print('kept', c)


# ---------- cutting
def events(clip, drop=26, rest=0.18, lo=60):
    """(start, end) in samples of the separate events: louder than `drop` dB below the loudest moment, quiet for `rest` seconds between them."""
    m = d.hp(mono(raw(clip)), lo); w = N(0.005); e = d.todb(np.sqrt((m[:len(m) // w * w].reshape(-1, w) ** 2).mean(1)) + 1e-9); on = np.nonzero(e > e.max() - drop)[0]
    if not len(on): return []
    k = np.nonzero(np.diff(on) * w > N(rest))[0]; return [(int(a * w), int((b + 1) * w)) for a, b in zip(np.r_[on[0], on[k + 1]], np.r_[on[k], on[-1]])]
def hit(clip, i, most=1.0, pre=0.006, tail=0.25, drop=26, rest=0.18, out=None):
    """Event number i with a hair of air before it and its natural end, at most `most` seconds."""
    ev = events(clip, drop, rest); a, b = ev[i]; nxt = ev[i + 1][0] if i + 1 < len(ev) else len(raw(clip)); a = max(0, a - N(pre)); b = min(b + N(tail), nxt - N(0.02), a + N(most)); x = mono(raw(clip))[a:b]; return d.fade(x, pre * 0.6, out or min(0.12, len(x) / d.SR * 0.35))
def span(clip, a, b, fi=0.004, fo=0.05): return d.fade(mono(raw(clip))[N(a):N(b)], fi, fo)


def firm(x, dB): return d.limit(d.peakn(x, d.db(-1.0 + dB)), -1.0, look=0.0015, release=0.05)        # a single click must not decide how loud the rest is
def even(x, most=6.0, slow=1.5, depth=1.0):
    """Take out slow level changes (slower than `slow` seconds), at most `most` dB; x is treated as a loop."""
    m = x if x.ndim == 1 else x.mean(1); n = len(m); f = np.fft.rfftfreq(n, 1 / d.SR); e = np.fft.irfft(np.fft.rfft(m ** 2) * np.exp(-0.5 * (f * slow) ** 2 * 2), n); g = -10 * np.log10(np.maximum(e, 1e-12)) * depth; g -= np.median(g); g = d.db(np.clip(g, -most, most)); return x * (g[:, None] if x.ndim == 2 else g)
def loop(x, sec, xf=1.0, a=0.0, tone=False):
    """Seamless loop of `sec` seconds: the piece after the end is blended over the beginning. tone: move the end so that the waves meet (engines, horns)."""
    a, n, k = N(a), N(sec), N(xf); m = x if x.ndim == 1 else x.mean(1)
    if tone:
        w = min(N(0.12), k); best = -9; r = m[a:a + w]
        for q in range(max(0, n - N(0.05)), min(n + N(0.05), len(m) - a - k)):
            s = m[a + q:a + q + w]; c = float(r @ s) / (np.linalg.norm(r) * np.linalg.norm(s) + 1e-12)
            if c > best: best, n = c, q
    if a + n + k > len(x): raise ValueError(f'take too short: {len(x) / d.SR:.2f} s for {sec} + {xf} from {a / d.SR:.2f}')
    t = (np.arange(k) + 0.5) / k; u, v = (t, 1 - t) if tone else (np.sin(t * np.pi / 2), np.cos(t * np.pi / 2)); y = x[a:a + n].copy(); s = x[a + n:a + n + k]
    if x.ndim == 2: u, v = u[:, None], v[:, None]
    y[:k] = y[:k] * u + s * v
    if y.ndim == 2: r = np.sqrt(np.mean(d.kweight(y) ** 2, 0)); y = y * np.sqrt(r[::-1] / r)        # both sides equally loud
    return y


def speed(x, f):
    """The same recording played faster or slower."""
    from scipy import signal as sg; n = int(round(len(x) / f)); return sg.resample(np.concatenate([x, x[::-1]]), 2 * n, axis=0)[:n]
def chord(notes, sec=2.0):
    """Horns: a pair of notes made from one recorded note each: (take, playback speed, gain, start)."""
    x = [even(mono(raw(c))[N(0.3):N(4.7)], 6, 0.5) for c, *_ in notes]; x = [speed(q, f) for q, (_, f, _, _) in zip(x, notes)]; n = min(len(q) - N(a) for q, (*_, a) in zip(x, notes)); return loop(sum(d.unit(q[N(a):N(a) + n]) * g for q, (_, _, g, a) in zip(x, notes)), sec, 0.3, 0.0, tone=True)
def pieces(x, parts, xf=0.25):
    """Good stretches of a take laid end to end, blended over xf seconds; the last one closes the loop."""
    k = N(xf); t = (np.arange(k) + 0.5) / k * np.pi / 2; y = np.zeros(sum(N(b) - N(a) - k for a, b in parts))
    p = 0
    for a, b in parts: q = d.unit(x[N(a):N(b)]).copy(); q[:k] *= np.sin(t); q[-k:] *= np.cos(t); d.add(y, q, p, 1, True); p += len(q) - k
    return y


# ---------- songs (ACE Music, compose.py): only trimmed, faded or closed to a loop on the beat
def onsets(x, hop=240):
    """How suddenly the sound gets louder, 200 values a second, all frequencies weighed alike."""
    m = x if x.ndim == 1 else x.mean(1); n = 1024; w = np.hanning(n); k = (len(m) - n) // hop; S = np.stack([np.abs(np.fft.rfft(m[i * hop:i * hop + n] * w)) for i in range(k)]); S = np.log1p(60 * S / S.max()); f = np.maximum(0, np.diff(S, axis=0)); return np.concatenate([[0], f.sum(1)]) , S
def beat(x, guess):
    """Tempo near `guess` bpm and time of the first beat, from the whole piece."""
    o, _ = onsets(x); o = o - np.convolve(o, np.ones(200) / 200, 'same'); r = d.SR / 240; t = np.arange(len(o)) / r; best = (-1, guess, 0.0)
    for span_, step in ((0.05, 0.02), (0.0008, 0.0002)):
        c = best[1]
        for b in np.arange(c * (1 - span_), c * (1 + span_), step):
            z = np.sum(o * np.exp(-2j * np.pi * t * b / 60)); v = abs(z)
            if v > best[0] or best[0] < 0: best = (v, b, (-np.angle(z) / (2 * np.pi)) % 1 * 60 / b)
        best = (0, best[1], best[2]) if step == 0.02 else best
    return best[1], best[2]
def song(clip, fade_out=1.5):
    x = raw(clip); e = d.follow(x, 0.01, 0.3); on = np.nonzero(e > 0.004 * e.max())[0]; a = max(0, on[0] - N(0.05)); b = min(len(x), on[-1] + N(0.6)); x = d.hp(x[a:b], 24, 2); k = np.abs(x).max(); x = d.fade(x, 0.01, fade_out); return x * (0.89 / k) if k > 0.89 else x
def barloop(clip, guess, bars, first=None, xf=0.03):
    """A loop of whole bars, cut where the bars after its beginning and after its end are most alike."""
    x = raw(clip); bpm, t0 = beat(x, guess); q = 60 / bpm; o, S = onsets(x); r = d.SR / 240; L = bars * 4 * q; best = (-9, 0)
    for k in range(int((len(x) / d.SR - L - 4 * q - xf - t0) / q)):
        a = t0 + k * q
        if first and not first[0] <= a <= first[1]: continue
        i, j, n = int(a * r), int((a + L) * r), int(8 * q * r); n = min(n, len(S) - j); u, v = S[i:i + n].ravel(), S[j:j + n].ravel(); c = float(np.corrcoef(u, v)[0, 1])
        if c > best[0]: best = (c, a)
    c, a = best; k = N(xf); s = N(a) - k; m = x.mean(1); n0 = N(L); w = N(0.08); ref = m[s:s + w]; off = max(range(-N(0.012), N(0.012)), key=lambda z: float(ref @ m[s + n0 + z:s + n0 + z + w]) if s + n0 + z + w <= len(m) else -1e9); n = n0 + off; t = ((np.arange(k) + 0.5) / k)[:, None]
    y = x[s:s + n].copy(); y[:k] = y[:k] * np.sin(t * np.pi / 2) ** 2 + x[s + n:s + n + k] * np.cos(t * np.pi / 2) ** 2; print(f'{clip}: {bpm:.2f} bpm, loop of {bars} bars from {a:.2f} s, likeness {c:.2f}, {n / d.SR:.2f} s'); return y


# ---------- which take is used for what: name -> clips, make(v), n, q
SOUNDS = {}
def use(name, clips_, make, q, n=1, note=''): SOUNDS[name] = dict(clips=clips_.split(), make=make, n=n, q=q, note=note)
def picks(name, clip, order, q, note='', **kw): use(name, clip, lambda v: hit(clip, order[v], **kw), q, len(order), note)
use('crowd_loop', 'crowd', lambda v: loop(even(mono(raw('crowd')), 4), 36, 2.5), 4)
use('frogs_loop', 'frogs', lambda v: loop(even(raw('frogs'), 4), 36, 2.5), 4)
picks('car_shift', 'shift', (0, 2, 4, 6), 4, most=0.5)
picks('car_lock', 'lock', (0, 1, 2, 4), 4, most=0.6)
picks('breath', 'breath_m', range(7), 4, most=0.7)
picks('grunt_m', 'grunt_m', range(8), 4, most=0.6)
picks('grunt_f', 'grunt_f', range(8), 4, most=0.6)
for k, a, b in (('small4', 0.10, 2.05), ('sedan', 0.30, 2.15), ('v8', 0.18, 2.0), ('diesel', 0.20, 2.45)):
    use(f'engine_{k}_start', f'start_{k}', lambda v, k=k, a=a: span(f'start_{k}', a, a + 2.7, 0.01, 0.9), 4); use(f'engine_{k}_stop', f'stop_{k}', lambda v, k=k, b=b: firm(span(f'stop_{k}', b - 0.25, b + 0.75, 0.05, 0.25), 9 if k == 'sedan' else 3), 4)
def many(name, picks_, q, note='', **kw): use(name, ' '.join(dict.fromkeys(c for c, _ in picks_)), lambda v: hit(*picks_[v], **kw), q, len(picks_), note)
many('car_door_close', [('door_close', 0), ('door_close', 3), ('door_close', 5), ('door_close~1', 0), ('door_close~1', 1), ('door_close~1', 2)], 5, most=1.0)
many('car_door_open', [('door_open', i) for i in range(5)] + [('door_open~1', 1)], 4, most=0.9, rest=0.45)
many('crash_small', [('crash_small', i) for i in range(6)] + [('crash_small~1', 1), ('crash_small~1', 3)], 4, most=0.9)
many('crash_medium', [('crash_medium', i) for i in range(4)], 5, most=2.2, tail=0.7, rest=1.0)
use('crash_large', 'crash_large_a crash_large_b crash_large_b~1 crash_large_c', lambda v: (lambda c, a, n: span(c, a, a + n, 0.003, 0.8))(*[('crash_large_a', 0.05, 4.8), ('crash_large_b', 0.0, 5.2), ('crash_large_b~1', 0.38, 2.6), ('crash_large_c', 0.25, 4.6)][v]), 5, 4)
many('glass_break', [('glass', i) for i in range(4)], 5, most=1.8, tail=0.6, rest=1.0)
use('scrape_loop', 'scrape', lambda v: loop(even(mono(raw('scrape')), 9, 0.6), 10, 1.0, 0.4), 4)
use('tyre_squeal_loop', 'squeal~1', lambda v: even(pieces(mono(raw('squeal~1')), [(0.3, 2.9), (4.1, 5.7), (6.7, 8.3), (9.9, 11.8)]), 4, 0.4), 4, note='without the moments of grip')
use('tyre_skid_loop', 'skid', lambda v: loop(even(mono(raw('skid')), 6, 0.6), 8.0, 0.8, 0.6), 4)
use('tyre_chirp', 'chirp', lambda v: d.fade(speed(hit('chirp', v, 0.8), 0.58)[:N(0.62)], 0.004, 0.16), 3, 6, 'played slower, because the take whistles')
many('kerb', [('kerb', i) for i in range(5)], 4, most=0.7, drop=12)
picks('handbrake', 'handbrake', (0, 2, 3, 4), 4, most=0.8)
use('horn_small_loop', 'horn_small', lambda v: chord([('horn_small', 438 / 392.4, 1, 0)]), 4)
PAIR = 'two notes, each a recorded horn at another speed'
use('horn_sedan_loop', 'horn_sedan horn_small', lambda v: chord([('horn_sedan', 415 / 392.7, 0.8, 0), ('horn_small', 498 / 392.4, 1, 0.3)]), 4, note=PAIR)
use('horn_sport_loop', 'horn_small horn_truck~1', lambda v: chord([('horn_small', 466 / 392.4, 1, 0), ('horn_truck~1', 587 / 466.1, 0.7, 0.3)]), 4, note=PAIR)
use('horn_truck_loop', 'horn_sedan horn_small', lambda v: chord([('horn_sedan', 262 / 392.7, 0.8, 0), ('horn_small', 330 / 392.4, 1, 0.3)]), 4, note=PAIR)
use('siren_wail_loop', 'wail', lambda v: loop(even(mono(raw('wail')), 3, 1.0), 20.0, 0.12, 2.25, tone=True), 5)
use('siren_yelp_loop', 'yelp', lambda v: loop(mono(raw('yelp')), 8.0, 0.05, 0.5, tone=True), 5)
picks('siren_blast', 'blast', range(5), 4, most=0.7)
picks('exhaust_pop', 'pops~1', range(8), 4, most=0.7)
picks('pain_m', 'pain_m', range(8), 4, most=0.7)
picks('pain_f', 'pain_f', range(8), 4, most=0.7)
picks('punch', 'punch', range(8), 5, most=0.5)
picks('punch_heavy', 'punch_heavy', range(5), 5, most=0.7)
picks('punch_metal', 'punch_metal', range(5), 4, most=0.9)
picks('block', 'block', range(6), 4, most=0.4)
picks('body_fall', 'body_fall', range(5), 4, most=1.3, tail=0.5, rest=0.8)
picks('body_hit', 'body_hit', range(4), 4, most=1.0, tail=0.5)
picks('land', 'land', range(6), 4, most=0.7)
for k, o in (('whoosh', (0, 2, 3, 4, 5)), ('whoosh_heavy', (1, 6))): use(k, 'whoosh', lambda v, o=o: d.hp(hit('whoosh', o[v], 0.6, drop=38), 170, 3), 4, len(o), 'without the wind in the microphone')
for g, o in (('concrete~1', (0, 1, 2, 3, 5, 7, 8, 10)), ('asphalt~1', (0, 1, 2, 3, 4, 5, 6, 7)), ('sand~1', (0, 1, 2, 3, 4, 5, 6, 9)), ('grass', (0, 1, 2, 3, 4, 7, 9)), ('gravel', (0, 2, 3, 4, 5, 6)), ('wood', (0, 2, 4, 5, 7, 9)), ('metal', (0, 2, 3, 5, 6, 7, 8)), ('water~1', (0, 1, 2, 4, 6, 7, 9))): use(f'step_{g}'[:-2] if g.endswith('~1') else f'step_{g}', f'step_{g}', lambda v, g=g, o=o: d.hp(hit(f'step_{g}', o[v], 0.55, tail=0.2, rest=0.4), 85, 2), 4, len(o), 'less rumble')
use('sea_near_loop', 'sea_a', lambda v: loop(even(mono(raw('sea_a')), 3, 6.0), 55, 3.5, 0.8), 5)
use('sea_far_loop', 'sea_far', lambda v: loop(even(raw('sea_far'), 2, 5.0), 55, 4.0, 0.5), 4)
use('city_day_loop', 'city_day', lambda v: loop(even(raw('city_day'), 5, 5.0), 54, 5.0, 0.5), 4)
use('city_night_loop', 'city_night', lambda v: d.cyc(lambda x: d.lp(x, 3200, 2), loop(even(raw('city_night'), 4, 5.0), 54, 5.0, 0.5)), 4, note='without the hiss of the quiet take')
use('marina_loop', 'marina', lambda v: d.cyc(lambda x: d.hp(x, 70, 2), loop(mono(raw('marina')), 36, 3.0, 0.5)), 4)
picks('gull', 'gulls', (0, 2, 3, 4, 5, 6, 7), 5, most=3.0, tail=0.5, rest=0.5)
use('rain_street_loop', 'rain_street', lambda v: loop(even(raw('rain_street')[N(2):], 3, 3.0), 34, 2.5), 5)
use('rain_leaves_loop', 'rain_leaves', lambda v: loop(even(raw('rain_leaves'), 2, 4.0), 36, 2.5, 0.5), 5)
use('rain_roof_loop', 'rain_roof', lambda v: loop(even(mono(raw('rain_roof')), 4, 3.0), 36, 2.5, 0.5), 5)
use('thunder_near', 'thunder_near_a thunder_near_b', lambda v: (span('thunder_near_a', 0.26, 9.6, 0.01, 2.5), span('thunder_near_b', 0.33, 11.9, 0.01, 3.0))[v], 4, 2)
use('thunder_far', 'thunder_far_a thunder_far_b thunder_near_b~1', lambda v: (span('thunder_far_a', 1.2, 13.9, 0.4, 2.5), span('thunder_far_b', 3.4, 13.9, 0.6, 2.5), d.lp(span('thunder_near_b~1', 0.2, 11.8, 0.12, 3.0), 900, 1))[v], 4, 3)
use('palm_loop', 'palm', lambda v: loop(even(raw('palm'), 8, 5.0), 34, 3.0, 1.0), 4)
use('tyre_asphalt_loop', 'roll_asphalt~1', lambda v: loop(even(mono(raw('roll_asphalt~1')), 3, 1.0), 17, 1.5, 0.5), 5)
use('tyre_gravel_loop', 'roll_gravel', lambda v: d.cyc(lambda x: d.hp(x, 45, 2), loop(even(mono(raw('roll_gravel')), 4, 1.0), 12, 1.5, 0.3)), 4)
use('tyre_sand_loop', 'roll_sand', lambda v: loop(even(mono(raw('roll_sand')), 9, 0.35), 13, 1.5, 0.5), 4, note='its slow pulses evened out')
many('splash', [('splash', i) for i in range(4)], 5, most=2.0, tail=0.6, rest=0.5)
use('explosion', 'explosion', lambda v: span('explosion', 0.205, 6.6, 0.003, 1.5), 5)
many('bird', [('birds~1', i) for i in range(8)] + [('birds', i) for i in (0, 1, 3, 4, 5, 6, 7)], 5, most=2.4, tail=0.35, rest=0.5)
use('cicadas_loop', 'cicadas', lambda v: loop(even(raw('cicadas'), 3, 2.0), 27, 2.0, 0.5), 5)
picks('metal_clang', 'clang', range(5), 5, most=2.0, tail=0.9, rest=0.5)
for k, o in (('vault', (0, 2, 4)), ('climb', (1, 3, 5))): use(k, 'climb', lambda v, o=o: d.hp(hit('climb', o[v], 1.6, rest=0.95), 60, 2), 4, 3)
use('cloth', 'cloth', lambda v: d.hp(hit('cloth', v, 0.6), 140, 2), 4, 7, 'without the rumble')
use('garage_repair', 'garage_repair', lambda v: span('garage_repair', 0.05, 5.9, 0.01, 0.6), 5)
use('garage_paint', 'garage_paint', lambda v: span('garage_paint', 0.05, 5.95, 0.01, 0.4), 5)
picks('prop_break', 'smash', range(6), 5, most=1.6, tail=0.5, rest=0.5)
use('step_tile', 'step_tile~1', lambda v: d.hp(hit('step_tile~1', v, 0.5, tail=0.2, rest=0.4), 85, 2), 4, 8, 'less rumble')
use('land_soft', 'land_soft', lambda v: d.hp(hit('land_soft', v, 0.6, drop=30, rest=0.4), 50, 2), 4, 6)
ACE = 'ACE Music, made on this PC: '
_bars = {}
def bars(clip, *a, **k):
    if clip not in _bars: _bars[clip] = barloop(clip, *a, **k) * 0.7        # room for the peaks when it is split
    return _bars[clip]
use('club_inside_loop', 'ace/club', lambda v: bars('ace/club', 126, 40, first=(16.3, 16.8)), 4, note=ACE + 'melodic tech house, A minor, 40 bars')
use('club_wall_loop', 'ace/club', lambda v: __import__('music').through_wall(bars('ace/club', 126, 40, first=(16.3, 16.8))), 4, note=ACE + 'the club track through a wall: low end and ringing windows')
use('music_menu', 'ace/menu', lambda v: bars('ace/menu', 84, 36, first=(29, 42), xf=0.6), 4, note=ACE + 'main theme, D major, 36 bars')
def chase(high):
    """One recording in two layers of the same length: below 280 Hz with a muffled rest while they look for you, the open sound on top of it when they have you."""
    x = bars('ace/pursuit', 140, 40, first=(36.4, 36.6)); low = d.cyc(lambda q: d.lp(q, 280, 4), x); return x - low if high else low + 0.35 * d.cyc(lambda q: d.lp(d.hp(q, 280, 2), 1500, 2), x)
use('music_pursuit_low', 'ace/pursuit', lambda v: chase(False), 4, note=ACE + 'pursuit, first layer: the low end and a muffled rest')
use('music_pursuit_high', 'ace/pursuit', lambda v: chase(True), 4, note=ACE + 'pursuit, second layer: everything above 280 Hz of the same recording')
# engines: loops at the six speeds of the table, straightened out of one long pull and one coast down (pulls.py). The quiet saloon came out as a plain hum, it keeps its synthesised loops
for k in ('v8', 'small4', 'diesel'):
    for i in range(6):
        for ld in (1, 0): use(f"engine_{k}_{'on' if ld else 'off'}_{i + 1}", f'pull_{k} coast_{k}' if i else {'v8': 'start_v8', 'small4': 'stop_small4', 'diesel': 'stop_diesel'}[k], lambda v, k=k, i=i, ld=ld: __import__('pulls').engine(k, i, ld), 4, note='straightened to an even speed')
def bank(BANK):
    """Put the takes in the place of the synthesised sounds of bank.py. Without the take the old sound stays."""
    for e in BANK:
        s = SOUNDS.get(e['name'])
        if s and all(path(c) for c in s['clips']): e.update(make=s['make'], n=s['n'], q=s['q'], how=s['note'] if s['clips'][0].startswith('ace/') else 'Codex Sound: "' + ' / '.join(clips.find(c)[2].split(' Each one is')[0].split(' The level and')[0] for c in s['clips'][:1]) + '"' + (f"; {s['note']}" if s['note'] else ''))


if __name__ == '__main__':
    if sys.argv[1] == 'keep': keep(); sys.exit()
    for c in sys.argv[2:]:
        x = raw(c); m = mono(x); w = d.SR; ev = events(c); cor = np.corrcoef(x[:, 0], x[:, 1])[0, 1] if x.ndim == 2 and x.shape[1] == 2 else 1
        print(f"{c}: {len(x) / d.SR:.2f} s, {x.shape[1] if x.ndim == 2 else 1} ch, L/R correlation {cor:.2f}, peak {d.todb(np.abs(x).max()):.1f}, {d.lufs(m):.1f} LUFS\n   level each second: {' '.join('%.0f' % d.todb(d.rms(m[i:i + w])) for i in range(0, len(m) - w // 2, w))}\n   {len(ev)} events: " + ' '.join(f'{a / d.SR:.2f}-{b / d.SR:.2f}({d.todb(np.abs(m[a:b]).max()):.0f})' for a, b in ev[:16]))
