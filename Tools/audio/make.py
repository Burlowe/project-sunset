"""Render, level, check and list all sounds.
usage: make.py [--only text[,text]] [--jobs 6] [--list]     without --only everything is made; --list only rewrites the tables from the files that exist
Output: SourceArt/Audio/_raw/<name>.wav (not in git, rebuilt from this folder), SourceArt/Audio/checks.json, SourceArt/Audio/SOUNDS.md, Content/Data/sounds.json
"""
import argparse, json, os, sys, time
from concurrent.futures import ProcessPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); os.environ.setdefault('OMP_NUM_THREADS', '1'); os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')
import numpy as np
import dsp as d

ROOT = os.path.abspath(os.path.join(HERE, '..', '..')); ART = os.path.join(ROOT, 'SourceArt', 'Audio'); RAW = os.path.join(ART, '_raw'); OUT = os.path.join(ROOT, 'Content', 'Data', 'sounds.json')
def files(e): return [e['name']] if e['n'] == 1 else [f"{e['name']}_{i + 1}" for i in range(e['n'])]


def level_file(x, e):
    """Files are stored loud. A sound whose peaks would not let it reach its place in the mix is limited a little (8 dB at most)."""
    if e.get('music'):
        if not e['loop']: k = np.nonzero(np.abs(x).max(1) > 0.0012)[0][-1]; x = d.fade(x[:min(len(x), k + d.N(0.4))], 0.002, 1.2)
        return x
    if e['loop']:
        x = x * d.db(np.clip(e['level'] + 2, -20, -11) - d.loudmax(x)); pk = d.todb(np.abs(x).max())
        if pk > -1.5: x = d.cyc(lambda q: d.limit(q, -1.5), x) if pk < 10 else x * d.db(-1.5 - pk)
        return x
    x = d.peakn(x, d.db(-1.0)); need = min(8.0, e['level'] + 1.0 - d.loudmax(x))
    if need > 0.3: x = d.limit(d.sat(x * d.db(need), 0.7), -1.0, look=0.0015, release=0.05)
    return d.peakn(x, d.db(-1.0))


def render(job):
    import bank
    name, v = job; e = next(b for b in bank.BANK if b['name'] == name); t = time.time(); x = np.asarray(e['make'](v), float)
    if e.get('asis'): f = files(e)[v]; d.save(os.path.join(RAW, f + '.wav'), d.peakn(x, d.db(-1.0))); return f, time.time() - t        # somebody's recording: gain only
    x = d.cyc(lambda q: d.hp(q, 18, 1), x) if e['loop'] else x if e.get('music') else d.hp(np.concatenate([x, np.zeros((N1,) + x.shape[1:])]), 22, 1)[:len(x)]; x = level_file(np.nan_to_num(x), e); f = files(e)[v]; d.save(os.path.join(RAW, f + '.wav'), x); return f, time.time() - t


def check(f, e):
    x = d.load(os.path.join(RAW, f + '.wav')); pk = float(np.abs(x).max()); edge = N5(x); c, b = d.bands(x); lo, hi = (b[c < 200], b[c > 4000]); tot = 10 * np.log10(np.sum(10 ** (b / 10)))
    r = dict(seconds=round(len(x) / d.SR, 4), channels=1 if x.ndim == 1 else 2, peak=round(float(d.todb(pk)), 1), loud=round(d.lufs(x) if e.get('music') or e['loop'] else d.loudmax(x), 1), clipped=int(np.sum(np.abs(x) > 0.9995)), dc=round(float(np.abs(x.mean())), 4), low=round(float(10 * np.log10(np.sum(10 ** (lo / 10))) - tot), 1), high=round(float(10 * np.log10(np.sum(10 ** (hi / 10))) - tot), 1))
    r['seam' if e['loop'] else 'edge'] = round(d.seam(x), 2) if e['loop'] else round(edge, 4); bad = []
    if r['clipped'] > 3: bad.append('clipped')
    if r['dc'] > 0.01: bad.append('dc')
    if e['loop'] and r['seam'] > 2.0: bad.append('click at the loop point')
    if not e['loop'] and edge > 0.02: bad.append('starts or ends with a jump')
    if e['fall'] != 'none' and r['channels'] == 2: bad.append('a placed sound must be mono')
    if r['loud'] < -45: bad.append('too quiet')
    r['bad'] = bad; return r
N1 = 16
def N5(x): return float(max(np.abs(x[0]).max(), np.abs(x[-1]).max()))


def lists():
    import bank
    old = {s['name']: s for s in json.load(open(OUT, encoding='utf8'))['sounds']} if os.path.exists(OUT) else {}; p = os.path.join(ART, 'checks.json'); seen = json.load(open(p, encoding='utf8'))['checks'] if os.path.exists(p) else {}; js = dict(_comment='Written by Tools/audio/make.py from Tools/audio/bank.py. gain: linear, brings the file to its place in the mix.', falloff={k: None if v is None else dict(zip(('inner', 'reach', 'dark_from', 'dark_to', 'dark_hz', 'reverb_near', 'reverb_far', 'walls'), v)) for k, v in bank.FALLOFF.items()}, groups={k: dict(max=v[0], rule=v[1]) for k, v in bank.GROUPS.items()}, stations=bank.STATIONS, alias=bank.ALIAS, sounds=[])
    rep = {}; md = ['# Sounds of Santa Vela', '', 'Nothing was downloaded. One character, Benny Ortega, is spoken by a real person (Pronalt; his recordings are private and not in the source); nothing else was recorded. Three sources for the rest: *Codex Sound* (takes made to our own descriptions with OpenAI\'s Sound plugin; the wanted text stands in `Tools/audio/clips.py`, the untouched takes in `SourceArt/Audio/takes`, the cutting in `Tools/audio/takes.py`), *ACE Music* (songs made on this PC, `Tools/audio/compose.py`), and plain synthesis by `Tools/audio` (numpy, scipy) for the rest. Rebuild: `Tools/audio/make.py`, then `Tools/ue.sh py Tools/audio/import_audio.py`.', 'To replace a sound: put a better 48 kHz WAV under the same name into `SourceArt/Audio/_raw`, run `make.py --list` (measures it and corrects its gain) and the import script. For good: a line in `takes.py`, otherwise the next full `make.py` brings the old one back. Without its line there a sound is synthesised again.', 'Quality is the maker\'s own estimate from spectrograms, measurements and theory, not from listening: 1 placeholder, 2 only in the background, 3 decent, 4 good, 5 like a recording.', '', '| Name | Files | Length s | Loop | Ch | Loudness LUFS | Quality | Source |', '|---|---|---|---|---|---|---|---|']
    for e in bank.BANK:
        fs = [f for f in files(e) if os.path.exists(os.path.join(RAW, f + '.wav')) or (f in seen and f in old.get(e['name'], {}).get('files', []))]      # _raw may hold only the few files that are being replaced
        if not fs: print('MISSING', e['name']); continue
        cs = [check(f, e) if os.path.exists(os.path.join(RAW, f + '.wav')) else seen[f] for f in fs]; rep.update(dict(zip(fs, cs))); g = [round(float(d.db(e['level'] - c['loud'])), 4) for c in cs]
        s = dict(name=e['name'], files=fs, gain=g, seconds=[c['seconds'] for c in cs], loop=e['loop'], stereo=cs[0]['channels'] == 2, bus=e['bus'], falloff=e['fall'], group=e['group'], pitch=e['pitch'], vol=e['vol']); s.update({k: e[k] for k in ('rpm', 'title') if k in e}); js['sounds'].append(s)
        md.append(f"| {e['name']} | {len(fs)} | {min(c['seconds'] for c in cs):.2f}{'' if len(cs) == 1 else ' to %.2f' % max(c['seconds'] for c in cs)} | {'yes' if e['loop'] else ''} | {cs[0]['channels']} | {np.mean([c['loud'] for c in cs]):.0f} | {e['q']} | {e['how']} |")
        for f, c in zip(fs, cs):
            if c['bad']: print('BAD', f, c['bad'], c)
    # one sound a line keeps the table readable in a diff
    body = ',\n'.join('  ' + json.dumps(s, ensure_ascii=False) for s in js.pop('sounds')); head = json.dumps(js, ensure_ascii=False, indent=1).rstrip('}').rstrip(); open(OUT, 'w', encoding='utf8', newline='\n').write(head + ',\n "sounds": [\n' + body + '\n ]\n}\n')
    n = len(rep); bad = [f for f, c in rep.items() if c['bad']]; md += ['', f'{n} files, {sum(c["seconds"] for c in rep.values()) / 60:.1f} minutes. {n - len(bad)} pass every measurement (clipping, offset, loop seam, edges, channel count, loudness).']; open(os.path.join(ART, 'SOUNDS.md'), 'w', encoding='utf8', newline='\n').write('\n'.join(md) + '\n'); json.dump(dict(files=n, bad=bad, checks=rep), open(os.path.join(ART, 'checks.json'), 'w', encoding='utf8'), indent=0); print(n, 'files,', len(bad), 'bad')


if __name__ == '__main__':
    a = argparse.ArgumentParser(); a.add_argument('--only', default=''); a.add_argument('--jobs', type=int, default=6); a.add_argument('--list', action='store_true'); a = a.parse_args(); os.makedirs(RAW, exist_ok=True)
    if not a.list:
        import bank
        w = [q for q in a.only.split(',') if q]; jobs = [(e['name'], v) for e in bank.BANK for v in range(e['n']) if not w or any(q in e['name'] for q in w)]; jobs.sort(key=lambda j: -(j[0].startswith(('music', 'club', 'crowd', 'sea', 'city'))))
        with ProcessPoolExecutor(a.jobs) as ex:
            for f, t in ex.map(render, jobs): print(f'{f} {t:.1f}s' if t > 8 else '', end='\n' if t > 8 else '', flush=True)
        print(len(jobs), 'made')
    lists()
