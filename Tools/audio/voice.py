"""Turkish voice-over of the mission dialogue, made on this PC with Higgs Audio v3 (Tools/audio/higgs_tr.py, always through the queue).
Everything of it lives apart from the other sounds, because the licence (Boson "Creator Use Grant") allows videos with a credit but not a game that is sold:
  SourceArt/Audio/Voice/V_<id>.flac   the chosen takes, cut and levelled      Content/Data/voices.json   "speaker|line" -> asset, seconds
  /Game/Sunset/Audio/Voice/V_<id>     the imported sounds. Delete these three and the game is silent again but runs as before.
Acting: voice_script.py. Benny is spoken by a person: his recordings only get their level here (gain) and stay out of git; they are never a reference for generated speech.

usage: voice.py refs                              the reference of each character from the casting takes
       voice.py turn <seconds of speech> [file]   next missing takes in story order as a job file for higgs_tr.py
       voice.py carve                             after every turn: takes the lead-in off short lines
       voice.py judge                             measures all takes (pitch, energy, pace, noise) and picks the best of each line; transcripts come from hear.py
       voice.py build                             cuts, filters, levels the chosen takes, writes voices.json
       voice.py list                              what is there, what is missing
"""
import json, os, re, sys, zlib
import numpy as np
import dsp as d, voice_script as V
from dsp import N

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')); RAW = os.path.join(ROOT, 'SourceArt', 'Audio', '_raw', 'voice'); KEPT = os.path.join(ROOT, 'SourceArt', 'Audio', 'Voice'); TABLE = os.path.join(ROOT, 'Content', 'Data', 'voices.json')
CAST = json.load(open(os.path.join(RAW, 'cast.json'), encoding='utf8')) if os.path.exists(os.path.join(RAW, 'cast.json')) else {}
SAY = [('Crane', 'Kreyn'), ('Club Pulsar', 'Klab Pulsar'), ('Halcyon Motors', 'Halsiyon Motors'), ('Strix', 'Striks'), ('Pico', 'Piko'), ('Quintero', 'Kintero'), ('Sunset Drive', 'Sanset Drayv'), ('Café', 'Kafe'), ('Pelican', 'Pelikan'), ('Dex', 'Deks'), ('Monroe', 'Monro')]      # names as a Turkish reader would write them down
CHOICE = {}        # ident -> take, where somebody has listened and prefers another one
MARKS = {'e': 'emotion', 's': 'style', 'p': 'prosody', 'x': 'sfx'}


def tags(t):
    t = t.replace('<pause>', '<|prosody:pause|>').replace('<long>', '<|prosody:long_pause|>'); return re.sub(r'<([espx]):(\w+)>', lambda m: f'<|{MARKS[m[1]]}:{m[2]}|>', t)
def spoken(t):
    for a, b in SAY: t = t.replace(a, b)
    return t
def plain(t): return re.sub(r'\s+', ' ', re.sub(r'<[^>]*>', '', t)).strip()
def ident(who, line):
    a = lambda s: re.sub(r'[^a-z0-9]+', '_', s.lower().translate(str.maketrans('çğıöşüâîû', 'cgiosuaiu')).replace('i̇', 'i')).strip('_'); return f"{a(who.split(' (')[0])}_{'_'.join(a(line).split('_')[:4])}_{zlib.crc32((who + '|' + line).encode()) & 0xffff:04x}"
def lines(): return [(m, w, l, t) for m, r in V.LINES.items() for w, l, t in r]
def cast(who): return CAST.get(who.split(' (')[0])
IMPORTANT = ('Lola', 'Teo', 'Dex', 'Nina Sol', 'Kaptan Ruiz', 'Komiser Hale', 'Viktor Crane', 'Sorel')
def takes(m, who): return 3 if m == 'eve_donus' else 2 if who.split(' (')[0] in ('Lola', 'Viktor Crane') else 1        # good takes wanted: right words, right person, not flat
SHORT = 24        # letters: shorter lines are spoken after a lead-in sentence, because the model forgets the reference in very short ones; carve() cuts the lead-in off again
LEAD = {True: 'Dur bir dakika, sana bir şey soracağım.', False: 'Tamam, anladım, dinle beni şimdi.'}
TEMPER = (0.8, 0.9, 0.72, 0.65, 0.8, 0.7)
def length(l): return 0.6 + len(l) / 13.0


def turn(sec, out):
    import glob; waiting = {i['name'] for f in glob.glob(os.path.join(ROOT, 'Saved', 'voice', 't[0-9]*.json')) if os.path.abspath(f) != os.path.abspath(out) for i in json.load(open(f, encoding='utf8'))['items']}        # already in the queue
    items = []; total = 0.0; J = json.load(open(os.path.join(RAW, 'judged.json'), encoding='utf8')) if os.path.exists(os.path.join(RAW, 'judged.json')) else {}
    for m, w, l, t in lines():
        c = cast(w)
        if not c: continue
        i = ident(w, l); have = [k for k in range(len(TEMPER)) if os.path.exists(os.path.join(RAW, 'takes', f'{i}__{k}.wav')) or f'{i}__{k}' in waiting]; bad = [q['take'] for q in J.get(i, {}).get('takes', []) if q['slip'] > 0.6 or (q['heard'] or 0) > 0.12 or q['score'] < 9.5]; miss = takes(m, w) - len([k for k in have if k not in bad])
        for k in [k for k in range(len(TEMPER)) if k not in have][:max(0, miss)]:
            if total + length(l) > sec: continue
            # the takes differ in the seed and in how freely the model may choose; late ones go without the emotions, which sometimes turn the speaker into another person
            x = tags(t if k < 2 or m == 'eve_donus' and k < 3 else re.sub(r'<[esp]:\w+>', '', t)); short = len(l) < SHORT; x = LEAD[l.endswith('?')] + tags(' <long> ') + x if short else x; items.append(dict(name=f'{i}__{k}', text=spoken(x), seed=1000 * (k + 1) + zlib.crc32(l.encode()) % 997, temperature=TEMPER[k], ref=c['ref'], ref_text=c['ref_text'], max=int(25 * (length(l) * 1.9 + (7 if short else 3))))); total += length(l)
    os.makedirs(os.path.join(RAW, 'takes'), exist_ok=True); json.dump({ident(w, l): [plain(t), spoken(plain(t)), l, spoken(l)] for _, w, l, t in lines()}, open(os.path.join(RAW, 'wanted.json'), 'w', encoding='utf8'), ensure_ascii=False)
    json.dump(dict(out=os.path.join(RAW, 'takes'), items=items), open(out, 'w', encoding='utf8'), ensure_ascii=False, indent=1); print(f'{len(items)} takes, about {total:.0f} s of speech -> {out}')


def carve():
    """Cut the lead-in sentence off short lines: at the longest silence after the first second. The whole take stays in takes_full."""
    full = os.path.join(RAW, 'takes_full'); os.makedirs(full, exist_ok=True); short = {ident(w, l): l for _, w, l, _ in lines() if len(l) < SHORT}
    for f in sorted(os.listdir(os.path.join(RAW, 'takes'))):
        i = f.split('__')[0]; p = os.path.join(RAW, 'takes', f)
        if i not in short or not f.endswith('.wav') or os.path.exists(os.path.join(full, f)): continue
        x = read(p); w = N(0.01); e = d.todb(np.sqrt((x[:len(x) // w * w].reshape(-1, w) ** 2).mean(1)) + 1e-9); q = e < np.percentile(e, 97) - 32; best = (0, 0); a = None
        for k in range(len(q)):
            if q[k] and a is None: a = k
            if (not q[k] or k == len(q) - 1) and a is not None:
                if a > 100 and k < len(q) - 12 and k - a > best[0]: best = (k - a, k)
                a = None
        os.replace(p, os.path.join(full, f))
        if best[0] < 14: print('no pause to cut at:', f); d.save(p, np.zeros(N(0.5))); continue
        y = x[max(0, best[1] * w - N(0.06)):]; d.save(p, d.fade(y, 0.02, 0.02)); print(f'{f}: {len(x) / d.SR:.1f} -> {len(y) / d.SR:.1f} s')


# ---------- Benny: recorded by a person. The recordings are not in this repository; without them his lines stay silent. Only gain here, nothing is learnt from them
MAIN = os.path.abspath(os.path.join(ROOT, '..', '..')) if os.path.basename(os.path.dirname(ROOT)) == '.wt' else ROOT; HUMAN = os.path.join(MAIN, 'SourceArt', 'Audio', '_raw', 'insan', 'benny')
BENNY = ('Bay Varga? Benny Ortega. Sayılarla aram iyi, virajlarla kötü.', 'Önce banka. Kasamda defterin bir sayfası var. Sonra karakol. Ve lütfen, düz.', 'O zaman nazik viraj. Kahvaltım hâlâ benimle, öyle kalsın.', 'Palmiyeleri sayıyorum. Saymak iyi geliyor. Yetmiş iki, yetmiş üç...',
         'O viraj şart mıydı?', 'İki dakika. Şifre annemin doğum günü. Yılını kendisi de söylemiyor.', 'Crane yokluğumu fark etmiştir. Beni sever. Eşyalarını sever yani.', "Size bir sayfa getirdim. Defterin kendisi Depo 9'da.")
def human(f): return read(os.path.join(HUMAN, f + '.wav'))
def benny(T):
    """Better takes may arrive under the same names: build again, import again."""
    for n, line in enumerate(BENNY, 1):
        if not os.path.exists(os.path.join(HUMAN, f'benny_{n:02d}.wav')): print('no recording yet: benny', n); continue
        x = human(f'benny_{n:02d}'); g = min(-20 - d.lufs(x), -0.8 - float(d.todb(np.abs(x).max()))); d.save(os.path.join(RAW, 'final', f'V_benny_{n:02d}.wav'), x * d.db(g)); T[f'Benny|{line}'] = dict(asset=f'V_benny_{n:02d}', seconds=round(len(x) / d.SR, 2)); print(f'benny_{n:02d} {g:+.1f} dB -> {d.lufs(x) + g:.1f} LUFS, peak {float(d.todb(np.abs(x).max())) + g:.1f}')


# ---------- measuring
def read(p):
    from scipy.io import wavfile
    from scipy import signal as sg
    r, x = wavfile.read(p); x = x.astype(float) / (32768.0 if x.dtype == np.int16 else 2 ** 31 if x.dtype == np.int32 else 1.0); x = x.mean(1) if x.ndim == 2 else x; g = np.gcd(r, d.SR); return sg.resample_poly(x, d.SR // g, r // g) if r != d.SR else x
def pitch(x):
    y = d.lp(x, 900, 4)[::4]; r = d.SR // 4; w, h = int(0.045 * r), int(0.01 * r); f = []; e = np.array([d.rms(y[i:i + w]) for i in range(0, len(y) - w, h)])
    if not len(e): return np.array([]), e
    for k, i in enumerate(range(0, len(y) - w, h)):
        if e[k] < 0.12 * e.max(): f.append(0); continue
        s = y[i:i + w] * np.hanning(w); q = np.fft.irfft(np.abs(np.fft.rfft(s, 2048)) ** 2); q = q / (q[0] + 1e-12) / np.maximum(0.15, 1 - np.arange(len(q)) / w); a, b = r // 420, r // 65; j = a + int(np.argmax(q[a:b])); f.append(r / j if q[j] > 0.5 else 0)
    f = np.array(f); v = f > 0; md = np.median(f[v]) if v.any() else 0; f[(f > md * 1.9) | (f < md * 0.5)] = 0; return f, e
def tract(x):
    """Median formants 3 and 4: the length of the throat, the surest sign of who speaks (the model sometimes slips into another person)."""
    from scipy import signal as sg
    from scipy.linalg import solve_toeplitz
    y = sg.resample_poly(x, 1, 5); r = d.SR / 5; g = d.rms(y); F = []
    for i in range(0, len(y) - 400, 160):
        s = y[i:i + 400]
        if d.rms(s) < 0.6 * g: continue
        s = np.append(s[0], s[1:] - 0.95 * s[:-1]) * np.hamming(400); a = np.correlate(s, s, 'full')[399:410]; c = solve_toeplitz(a[:-1] + np.r_[a[0] * 1e-3, np.zeros(9)], a[1:]); z = np.roots(np.r_[1, -c]); z = z[z.imag > 0.01]; f = np.angle(z) * r / 2 / np.pi; f = np.sort(f[-np.log(np.abs(z)) * r / np.pi < 500])
        if len(f) >= 4: F.append(f[2:4])
    return [float(q) for q in np.median(np.array(F), 0)] if F else [0.0, 0.0]
def measure(p, line):
    x = read(p); w = N(0.01); e = d.todb(np.sqrt((x[:len(x) // w * w].reshape(-1, w) ** 2).mean(1)) + 1e-9); top = np.percentile(e, 97); on = np.nonzero(e > top - 32)[0]; a, b = (on[0] * w, (on[-1] + 1) * w) if len(on) else (0, len(x)); s = x[a:b]; f, en = pitch(s); v = f[f > 0]
    quiet = (e[a // w:b // w] < top - 30); pauses = float(quiet.sum() * 0.01); syl = len(re.findall('[aeıioöuüâîûAEIİOÖUÜ]', line)); talk = max(0.2, (b - a) / d.SR - pauses)
    st = 12 * np.log2(np.percentile(v, 92) / np.percentile(v, 8)) if len(v) > 10 else 0.0; floor = np.percentile(e, 4) - top; P = np.abs(np.fft.rfft(s)) ** 2; fr = np.fft.rfftfreq(len(s), 1 / d.SR)
    f3, f4 = tract(s); return dict(f3=round(f3), f4=round(f4), seconds=round((b - a) / d.SR, 2), f0=round(float(np.median(v)) if len(v) else 0), range=round(float(st), 1), energy=round(float(np.std(d.todb(en[en > 0.05 * en.max()]))), 1) if len(en) else 0, pace=round(syl / talk, 1), pauses=round(pauses, 2), floor=round(float(floor)), low=round(float(d.todb(np.sqrt(P[fr < 60].sum() / P.sum()))), 1), peak=round(float(d.todb(np.abs(x).max())), 1), ends=round(float(d.todb(d.rms(x[-N(0.03):])) - top)))
ONES, TENS = ['', 'bir', 'iki', 'üç', 'dört', 'beş', 'altı', 'yedi', 'sekiz', 'dokuz'], ['', 'on', 'yirmi', 'otuz', 'kırk', 'elli', 'altmış', 'yetmiş', 'seksen', 'doksan']
def number(n): return 'sıfır' if n == 0 else (number(n // 1000) if n >= 2000 else '') * (n >= 2000) + ('bin' if n >= 1000 else '') + (ONES[n // 100 % 10] if n // 100 % 10 > 1 else '') + ('yüz' if n // 100 % 10 else '') + TENS[n // 10 % 10] + ONES[n % 10]
def flat(s): s = s.replace('.000', '000'); s = re.sub(r'\d+', lambda m: number(int(m[0])), s); return re.sub(r'[^a-zçğıöşü]+', '', s.replace('I', 'ı').replace('İ', 'i').lower().translate(str.maketrans('âîû', 'aiu')))
def wrong(want, got):
    """Share of letters that differ, against the nearest of several spellings."""
    out = 1.0; b = flat(got)
    for w in want:
        a = flat(w); p = list(range(len(b) + 1))
        for i, x in enumerate(a, 1):
            q = [i]
            for j, y in enumerate(b, 1): q.append(min(p[j] + 1, q[-1] + 1, p[j - 1] + (x != y)))
            p = q
        out = min(out, p[-1] / max(1, len(a)))
    return round(out, 3)
def slip(m, home):
    """How far a take is from its character: 0 the same person, over 1 somebody else."""
    if not home or not m['f4']: return 0.0
    return round(max(0.0, (abs(m['f4'] / home['f4'] - 1) + abs(m['f3'] / home['f3'] - 1)) / 0.2 - 0.45) + max(0.0, abs(12 * np.log2(max(m['f0'], 40) / home['f0'])) - 5) / 4, 2)
def score(m, h, home=None):
    """Flat takes lose, wrong words lose most, and so does a voice that wanders away from its character (home: the measures of its reference). h: share of wrong letters in the transcript (hear.py), None: not heard yet."""
    s = min(m['range'], 14) * 1.0 + min(m['energy'], 9) * 0.8 - 2.2 * max(0, m['pace'] - 6.6) - 2.2 * max(0, 3.6 - m['pace']) - 0.25 * max(0, m['floor'] + 38) - (4 if m['ends'] > -14 else 0) - 3 * max(0, m['pauses'] - 2.2); return round(s - (60 * max(0, h - 0.06) if h is not None else 0) - 12 * slip(m, home), 1)
def judge():
    H = json.load(open(os.path.join(RAW, 'heard.json'), encoding='utf8')) if os.path.exists(os.path.join(RAW, 'heard.json')) else {}; R = {}
    home = {w: measure(c['ref'], c['ref_text']) for w, c in CAST.items()}
    for m, w, l, t in lines():
        i = ident(w, l); c = []
        for k in range(6):
            p = os.path.join(RAW, 'takes', f'{i}__{k}.wav')
            if os.path.exists(p): q = {a: float(b) for a, b in measure(p, plain(t)).items()}; h = H.get(f'{i}__{k}'); e = wrong((plain(t), spoken(plain(t)), l, spoken(l), l.replace('Crane', 'Crain')), h['text']) if h else None; c.append(dict(take=k, heard=e, text=h and h['text'], score=score(q, e, home[w.split(' (')[0]]), slip=slip(q, home[w.split(' (')[0]]), **q))
        if c: best = max(c, key=lambda q: q['score']); R[i] = dict(who=w, line=l, best=best['take'], takes=c)
    json.dump(R, open(os.path.join(RAW, 'judged.json'), 'w', encoding='utf8'), ensure_ascii=False, indent=1); return R


def tighten(x, most=0.38, long=0.85):
    """The model likes to wait too long between sentences: silences become at most `most` seconds, very long ones `long`."""
    w = N(0.01); e = d.todb(np.sqrt((x[:len(x) // w * w].reshape(-1, w) ** 2).mean(1)) + 1e-9); q = e < np.percentile(e, 97) - 34; out = []; i = 0; n = len(q)
    while i < n:
        j = i
        while j < n and q[j] == q[i]: j += 1
        a, b = i * w, j * w if j < n else len(x); t = (b - a) / d.SR; m = long if t > 1.1 else most
        if q[i] and t > m and i > 0 and j < n: h = N(m / 2); k = N(0.02); p, r = x[a:a + h].copy(), x[b - h:b].copy(); u = np.linspace(0, 1, k); p[-k:] *= 1 - u; r[:k] *= u; out += [p, r]
        else: out.append(x[a:b])
        i = j
    return np.concatenate(out)
# reference of every character: (take of the casting turns, playback speed); another speed makes another person of the same recording
WHO = {'Lola': ('lola_1', 1.0), 'Teo': ('teo_3', 1.0), 'Dex': ('dex_1', 1.0), 'Nina Sol': ('nina_3', 1.0), 'Kaptan Ruiz': ('ruiz_6', 1.0), 'Komiser Hale': ('hale_1', 1.0), 'Viktor Crane': ('crane_3', 1.0), 'Sorel': ('sorel_1', 1.0),
       'Garson': ('lola_3', 1.07), 'Kapıcı': ('teo_4', 0.92), 'Resepsiyon': ('nina_2', 1.06), "Crane'in asistanı": ('crane_2', 1.05), 'Nöbetçi': ('dex_2', 0.88), 'Terzi': ('teo_2', 1.04), 'Hemşire': ('lola_4', 0.97), 'Marina görevlisi': ('ruiz_4', 1.16), 'Suflör': ('nina_2', 0.98), 'Güvenlik': ('hale_1', 0.9),
       'Turist': ('dex_2', 1.08), 'Nergis Hanım': ('nina_1', 0.9), 'Avukat': ('teo_2', 1.1), 'Dansçı': ('lola_4', 1.1), 'Aşçı': ('crane_4', 0.95), 'Emlakçı': ('lola_2', 1.04), 'Öğrenci': ('teo_4', 1.18), 'Müzisyen': ('ruiz_5', 1.07), 'Doktor': ('nina_3', 1.09)}
def refs():
    X = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'voice_refs.json'), encoding='utf8')); C = {}; os.makedirs(os.path.join(RAW, 'refs'), exist_ok=True)
    for who, (f, sp) in WHO.items():
        x = tighten(read(os.path.join(RAW, 'cast', f + '.wav'))); w = N(0.01); e = np.abs(x) > 0.02 * np.abs(x).max(); x = x[max(0, int(np.argmax(e)) - N(0.05)):len(x) - int(np.argmax(e[::-1])) + N(0.1)]
        if sp != 1.0: from scipy import signal as sg; x = sg.resample(x, int(len(x) / sp))
        x = d.fade(d.hp(x, 60, 2), 0.01, 0.05); x = d.limit(x * d.db(-20 - d.lufs(x)), -1.5); p = os.path.join(RAW, 'refs', f'{f}_{int(sp * 100)}.wav'); d.save(p, x); C[who] = dict(ref=p.replace('\\', '/'), ref_text=plain(X[f.rsplit('_', 1)[0]])); print(who, f, sp, f'{len(x) / d.SR:.1f} s')
    CAST.clear(); CAST.update(C); json.dump(C, open(os.path.join(RAW, 'cast.json'), 'w', encoding='utf8'), ensure_ascii=False, indent=1)


# ---------- finishing
def phone(x):
    """A telephone: 300 to 3400 Hz, pressed together, a little rough, with a trace of line noise."""
    y = d.bp(np.concatenate([x, np.zeros(N(0.05))]), 320, 3300, 3); y = d.comp(d.unit(y, 0.1), -24, 4, 0.003, 0.08); y = d.sat(y * 3.2, 1.6); y = d.lp(d.hp(y, 300, 2), 3400, 4); e = d.follow(y, 0.01, 0.12); return y + d.noise(len(y), [(300, -6), (1200, 0), (3200, -8), (5000, -60)], 'line') * 0.004 * (0.4 + e / max(1e-6, e.max()))
def finish(x, on_phone):
    w = N(0.01); e = d.todb(np.sqrt((x[:len(x) // w * w].reshape(-1, w) ** 2).mean(1)) + 1e-9); on = np.nonzero(e > np.percentile(e, 97) - 38)[0]; x = x[max(0, on[0] * w - N(0.05)):min(len(x), (on[-1] + 1) * w + N(0.14))]; x = d.hp(x, 70, 2)
    if on_phone: x = phone(x)
    x = d.fade(x, 0.012, 0.07); x = x * d.db(-20 - d.lufs(x)); return d.limit(x, -1.5) if np.abs(x).max() > d.db(-1.5) else x
def build():
    import subprocess
    J = json.load(open(os.path.join(RAW, 'judged.json'), encoding='utf8')) if os.path.exists(os.path.join(RAW, 'judged.json')) else {}; over = CHOICE; os.makedirs(KEPT, exist_ok=True); os.makedirs(os.path.join(RAW, 'final'), exist_ok=True); T = {}; benny(T)
    for i, j in J.items():
        k = over.get(i, j['best']); q = next(t for t in j['takes'] if t['take'] == k)
        if q['heard'] is not None and q['heard'] > 0.25: print('SILENT, words not understood:', j['who'], '|', j['line'], '->', q['text']); continue
        if q['slip'] > (1.0 if j['who'].split(' (')[0] in IMPORTANT else 1.5): print('SILENT, sounds like somebody else:', j['who'], '|', j['line']); continue
        x = finish(tighten(read(os.path.join(RAW, 'takes', f'{i}__{k}.wav')), 0.42, 0.9), '(telefon)' in j['who']); p = os.path.join(RAW, 'final', f'V_{i}.wav')
        if not os.path.exists(p) or (lambda y: len(y) != len(x) or np.abs(y - x).max() > 2e-4)(d.load(p)) or not os.path.exists(os.path.join(KEPT, f'V_{i}.flac')): d.save(p, x); subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', p, '-compression_level', '12', os.path.join(KEPT, f'V_{i}.flac')], check=True)        # unchanged ones are not imported again
        T[f"{j['who']}|{j['line']}"] = dict(asset=f'V_{i}', seconds=round(len(x) / d.SR, 2))
    for w in (ROOT, os.path.join(MAIN, '.wt', 'missions'), MAIN):
        if os.path.exists(os.path.join(w, 'Content', 'Data', 'missions.json')): break
    M = json.load(open(os.path.join(w, 'Content', 'Data', 'missions.json'), encoding='utf8')) if os.path.exists(os.path.join(w, 'Content', 'Data', 'missions.json')) else {}; look = {c['name']: c.get('look', k) for k, c in M.get('cast', {}).items()}
    for p in M.get('passengers', []):
        for w, _ in (l for k in ('start', 'mid', 'good', 'bad') for l in p.get(k, [])):
            if w != 'Teo': look.setdefault(w, p['look'])
    head = dict(_comment='Written by Tools/audio/voice.py. Voices: Boson Higgs Audio v3 (Creator Use Grant): videos with a credit are allowed, selling the game with them is not. Benny: spoken by a person.', player='Teo', looks=look); body = ',\n'.join('  ' + json.dumps(k, ensure_ascii=False) + ': ' + json.dumps(v) for k, v in T.items())
    open(TABLE, 'w', encoding='utf8', newline='\n').write(json.dumps(head, ensure_ascii=False, indent=1).rstrip('}').rstrip() + ',\n "lines": {\n' + body + '\n }\n}\n'); print(len(T), 'lines spoken,', len(lines()) + len(BENNY) - len(T), 'without a voice,', round(sum(v['seconds'] for v in T.values())), 's')


if __name__ == '__main__':
    c = sys.argv[1]; sys.stdout.reconfigure(encoding='utf8')
    if c == 'turn': turn(float(sys.argv[2]), sys.argv[3] if len(sys.argv) > 3 else os.path.join(ROOT, 'Saved', 'voice', 'turn.json'))
    elif c == 'judge':
        for i, j in judge().items(): print(f"{i:52s} " + '  '.join(f"[{'*' if t['take'] == j['best'] else ' '}{t['take']}: {t['score']:5.1f} r{t['range']:4.1f} e{t['energy']:3.1f} p{t['pace']:3.1f} w{t['heard'] if t['heard'] is not None else '-'}]" for t in j['takes']))
    elif c == 'build': build()
    elif c == 'refs': refs()
    elif c == 'carve': carve()
    else: h = [ident(w, l) for _, w, l, _ in lines()]; print(len(h), 'lines,', len(set(h)), 'ids,', sum(any(os.path.exists(os.path.join(RAW, 'takes', f'{i}__{k}.wav')) for k in range(6)) for i in h), 'with takes; without a cast:', sorted({w.split(' (')[0] for _, w, _, _ in lines()} - set(CAST)))
