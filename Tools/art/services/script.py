"""Own brush lettering for the neon and shop signs of the "services" buildings, drawn stroke by stroke in code: no font file is used.
   . Tools/env.sh; $PY Tools/art/services/script.py [preview.png]     writes Tools/art/services/script.json  {text: [closed outline, ...]} (x to the right, y up, small letters 1 high)
A letter is a list of strokes through points; ye = height at which the letter before it ends."""
import json, os, sys
import numpy as np, cv2
from scipy.ndimage import gaussian_filter1d
HERE = os.path.dirname(os.path.abspath(__file__)); S, R0, SLANT = 160, .125, .20
TEXTS = ["Ola", "ola", "hola", "Lola's", "Nonna", "eat pie", "open 24 h", "drive into the sunset", "no credit, no crying", "motor oil", "we buy your good memories"]
BOWL = [(.74, .80), (.50, 1.0), (.14, .74), (.07, .34), (.29, .0), (.58, .22), (.78, .92)]; TAIL = [(.80, 1.0), (.74, .36), (.87, .02), (1.06, .15), (1.18, .4)]
HUMP = [(.16, .3), (.31, .80), (.55, 1.0), (.72, .78), (.68, .32), (.81, .02), (1.0, .15), (1.12, .4)]; DOWN = [(.78, 1.0), (.75, .0), (.63, -.68), (.35, -.86), (.19, -.62), (.50, -.20), (1.12, .38)]


def letter(c, ye):
    """strokes, advance, height of the exit, dots"""
    loop = [(0, ye), (.37, 1.35), (.42, 1.9), (.28, 2.02), (.17, 1.6)]
    return {
        "a": ([BOWL, TAIL], 1.18, .4), "d": ([BOWL, [(.93, 2.0), (.76, .5), (.87, .02), (1.06, .15), (1.18, .4)]], 1.18, .4), "g": ([BOWL, DOWN], 1.12, .38), "c": ([[(.66, .76), (.46, 1.0), (.14, .74), (.08, .32), (.35, .0), (.62, .13), (.78, .4)]], .78, .4),
        "o": ([[(.52, 1.0), (.16, .78), (.08, .32), (.36, .0), (.70, .26), (.74, .74), (.52, 1.0), (.60, .82), (.86, .78), (1.04, .88)]], 1.04, .88), "e": ([[(.0, min(ye, .5)), (.34, .46), (.60, .72), (.46, 1.0), (.15, .78), (.09, .32), (.36, .0), (.64, .12), (.82, .4)]], .82, .4),
        "n": ([[(0, ye), (.17, 1.0), (.18, .5), (.15, .0)], HUMP], 1.12, .4), "m": ([[(0, ye), (.17, 1.0), (.18, .5), (.15, .0)], [(.16, .3), (.30, .80), (.50, 1.0), (.66, .78), (.64, .4), (.61, .0)], [(x + .46, y) for x, y in HUMP]], 1.58, .4),
        "u": ([[(0, ye), (.19, 1.0), (.14, .38), (.32, .01), (.62, .3), (.78, .95)], TAIL], 1.18, .4), "y": ([[(0, ye), (.19, 1.0), (.14, .42), (.32, .06), (.62, .3), (.78, .95)], DOWN], 1.12, .38), "i": ([[(0, ye), (.19, 1.0), (.15, .36), (.28, .02), (.47, .15), (.59, .4)]], .59, .4, [(.24, 1.45)]),
        "r": ([[(0, ye), (.17, 1.0), (.18, .5), (.15, .0)], [(.16, .36), (.32, .84), (.53, 1.0), (.72, .88)]], .74, .88), "v": ([[(0, ye), (.17, .98), (.28, .45), (.42, .0)], [(.42, .0), (.68, .5), (.68, .98), (.80, .82), (1.0, .88)]], 1.0, .88),
        "w": ([[(0, ye), (.17, .98), (.18, .4), (.34, .01), (.58, .35), (.66, .92)], [(.66, .92), (.65, .36), (.82, .01), (1.06, .42), (1.08, .98), (1.20, .82), (1.38, .88)]], 1.38, .88), "s": ([[(.62, .84), (.42, 1.0), (.18, .82), (.30, .57), (.54, .38), (.48, .07), (.22, -.01), (.02, .14)]], .78, .3),
        "t": ([[(0, ye), (.23, 1.0), (.28, 1.62)], [(.28, 1.62), (.19, .45), (.32, .02), (.52, .15), (.64, .4)], [(-.02, 1.06), (.26, 1.08), (.56, 1.12)]], .64, .4), "l": ([loop + [(.13, .5), (.27, .02), (.46, .15), (.58, .4)]], .58, .4), "h": ([loop + [(.14, .7), (.13, .0)], HUMP], 1.12, .4),
        "b": ([loop + [(.12, .5), (.32, .0), (.66, .24), (.66, .72), (.46, .92), (.52, .72), (.76, .70), (.94, .86)]], .94, .86), "p": ([[(0, ye), (.19, 1.0), (.14, .0), (.07, -.86)], [(.17, .55), (.40, 1.0), (.72, .76), (.67, .22), (.42, .0), (.17, .14)], [(.44, .0), (.76, .10), (.94, .4)]], .94, .4),
        "O": ([[(.98, 1.92), (.60, 2.0), (.18, 1.5), (.10, .68), (.50, .0), (1.06, .42), (1.22, 1.25), (.98, 1.92), (.72, 1.86), (.90, 1.52), (1.40, 1.62)]], 1.52, .5), "L": ([[(.88, 1.62), (.86, 1.95), (.62, 1.98), (.50, 1.5), (.46, .8), (.30, .16), (.08, .04), (.08, .24), (.40, .20), (.78, .0), (1.12, .10), (1.28, .42)]], 1.24, .4),
        "N": ([[(-.06, .16), (.10, .0), (.28, .55), (.40, 1.92)], [(.40, 1.92), (.62, 1.05), (.94, .04)], [(.94, .04), (1.05, 1.0), (1.22, 1.82), (1.46, 2.0), (1.56, 1.84)]], 1.34, .5), "2": ([[(.12, 1.5), (.38, 1.9), (.74, 1.62), (.52, .85), (.06, .05)], [(.06, .05), (.40, .12), (.84, .02)]], 1.05, .5),
        "4": ([[(.52, 1.9), (.32, 1.2), (.06, .68)], [(.06, .68), (.48, .66), (.92, .72)], [(.72, 1.25), (.66, .6), (.60, .0)]], 1.1, .5), "'": ([[(.20, 2.0), (.10, 1.55)]], .32, .4), ",": ([[(.16, .08), (.02, -.34)]], .42, .4), " ": ([], .74, .4)}[c]


def spline(P, n=26):
    """Centripetal Catmull-Rom through the points."""
    P = np.array(P, float)
    if len(P) == 2: return np.linspace(P[0], P[1], n)
    P = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]]); out = []
    for i in range(1, len(P) - 2):
        a, b, c, d = P[i - 1:i + 3]; t = np.cumsum([0] + [max(np.linalg.norm(q - p), 1e-6) ** .5 for p, q in ((a, b), (b, c), (c, d))]); u = np.linspace(t[1], t[2], n, endpoint=i == len(P) - 3)[:, None]
        A1 = ((t[1] - u) * a + (u - t[0]) * b) / (t[1] - t[0]); A2 = ((t[2] - u) * b + (u - t[1]) * c) / (t[2] - t[1]); A3 = ((t[3] - u) * c + (u - t[2]) * d) / (t[3] - t[2])
        B1 = ((t[2] - u) * A1 + (u - t[0]) * A2) / (t[2] - t[0]); B2 = ((t[3] - u) * A2 + (u - t[1]) * A3) / (t[3] - t[1]); out.append(((t[2] - u) * B1 + (u - t[1]) * B2) / (t[2] - t[1]))
    return np.vstack(out)


def word(txt):
    x, ye, D = 0., .4, []
    for c in txt:
        g = letter(c, ye); ye = g[2]
        for s in g[0]:
            q = spline(s); d = np.gradient(q, axis=0); d /= np.linalg.norm(d, axis=1)[:, None] + 1e-9; r = R0 * gaussian_filter1d(1.0 - .24 * d[:, 1], 5, mode="nearest"); D += [(x + a, b, w) for (a, b), w in zip(q, r)]       # down strokes thick, up strokes thin, like a brush
        for a, b in (g[3] if len(g) > 3 else []): D.append((x + a, b, R0 * 1.35))
        x += g[1]
    D = np.array(D); D[:, 0] += SLANT * D[:, 1]; lo, hi = D[:, :2].min(0) - .3, D[:, :2].max(0) + .3; im = np.zeros((int((hi[1] - lo[1]) * S), int((hi[0] - lo[0]) * S)), np.uint8)
    for a, b, r in D: cv2.circle(im, (int((a - lo[0]) * S * 16), int((hi[1] - b) * S * 16)), int(r * S * 16), 255, -1, cv2.LINE_AA, 4)
    out = []
    for c in cv2.findContours((im > 127).astype(np.uint8), cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)[0]:
        if cv2.contourArea(c) < 60: continue
        q = gaussian_filter1d(c[:, 0].astype(float), 3.0, axis=0, mode="wrap"); q = cv2.approxPolyDP(q.astype(np.float32)[:, None], 1.5 if len(txt) > 8 else .6, True)[:, 0]; out.append([[round(float(a / S + lo[0]), 4), round(float(hi[1] - b / S), 4)] for a, b in q])
    return out


if __name__ == "__main__":
    J = {t: word(t) for t in TEXTS}; json.dump(J, open(HERE + "/script.json", "w"), separators=(",", ":")); print({t: sum(map(len, v)) for t, v in J.items()})
    if len(sys.argv) > 1:
        k = 48; im = np.full((len(J) * k * 4, 1300, 3), 40, np.uint8)
        for i, v in enumerate(J.values()): cv2.fillPoly(im, [(np.array([[p[0] * k + 60, (i * 4 + 2.6) * k - p[1] * k] for p in c]) * 16).astype(np.int32) for c in v], (200, 225, 245), cv2.LINE_AA, 4)
        cv2.imwrite(sys.argv[1], im)
