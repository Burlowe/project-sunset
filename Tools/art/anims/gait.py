"""Walk and run cycles: gait() builds one from parameters (planted feet move back at exactly the ground speed), restride() changes the stride of an Epic cycle."""
from rig import *


def per(xs, ys, ph, smooth=True):
    """periodic curve through (phase, value) keys, phase 0..1"""
    return (CubicSpline if smooth else PchipInterpolator)(np.r_[xs, xs[0] + 1], np.r_[ys, ys[0]], **({"bc_type": "periodic"} if smooth else {}))((ph - xs[0]) % 1 + xs[0]) if smooth else PchipInterpolator(np.r_[np.array(xs) - 1, xs, np.array(xs) + 1], np.r_[ys, ys, ys])(ph % 1)


WALK = dict(duty=.62, y0=.236, ypath=None, pitch=[(0, -17), (.07, 0), (.32, 0), (.42, 7), (.50, 24), (.57, 44), (.62, 57), (.70, 60), (.78, 36), (.86, 3), (.94, -15)], lift=4.5, bobphase=.05)
RUN = dict(duty=.36, y0=.10, bobphase=.17, pitch=[(0, -6), (.05, 0), (.16, 4), (.26, 28), (.36, 60), (.46, 84), (.58, 72), (.70, 34), (.82, 0), (.93, -10)],
           ykeys=[(.44, -.285), (.52, -.20), (.62, -.03), (.72, .125), (.82, .195), (.91, .17)], zkeys=[(.44, 20), (.52, 28), (.60, 24), (.70, 14), (.80, 8), (.90, 4)])
SPRINT = dict(duty=.22, y0=.07, bobphase=.12, pitch=[(0, 10), (.05, 6), (.12, 12), (.16, 34), (.22, 60), (.35, 90), (.48, 88), (.60, 56), (.72, 22), (.84, -2), (.94, 2)],
              ykeys=[(.31, -.20), (.41, -.175), (.52, -.075), (.62, .055), (.72, .13), (.81, .152), (.91, .12)], zkeys=[(.31, 20), (.42, 36), (.50, 39), (.60, 35), (.70, 28), (.80, 18), (.90, 8)])


def gait(name, T, stride, cycles=2, width=8, style=WALK, bob=2.2, sway=2.4, plist=4.5, prot=5, chest=6, lean=2, tilt=3, down=0, look=(2, 0, 0), toe_out=6, arm=(0, 22), out=8, turn=12, elbow=(16, 16), pron=10, wrist=5, seed=3, vary=.05, head=.25, desc="", knee=None, heelk=1., clav=(0, 0), hold=None, fingers="relax"):
    """T cycle time (two steps), stride in cm per cycle, arm (mean, amplitude) of the swing, elbow (mean, amplitude), down = lower hips (crouch)."""
    n = int(round(T * cycles * FPS)); D = n / FPS; T = D / cycles; c = Clip(name, D, loop=True, desc=desc, speed=stride / T); ph = c.t / T; o = {**style}; d = o["duty"]; nz = noise(c.t, D, seed, n=6) * vary
    for a, off in (("l", 0.), ("r", .5)):
        p = (ph + off) % 1; y0 = o["y0"] * stride; yE = y0 - d * stride; u = np.clip((p - d) / (1 - d), 0, 1); st = p < d
        if "ykeys" in o:                                                        # swing path relative to the hip, in parts of the stride
            ks = [(d - .02, y0 - (d - .02) * stride), (d, yE)] + [(x, y * stride) for x, y in o["ykeys"]] + [(1, y0), (1.02, y0 - .02 * stride)]; y = np.where(st, y0 - p * stride, CubicSpline(*zip(*ks))(np.maximum(p, d)))
        else: y = np.where(st, y0 - p * stride, y0 - p * stride + stride * (sstep(u) * .82 + .18 * (u - np.sin(2 * np.pi * u) / 2 / np.pi)))
        z = np.where(st, 0, o["lift"] * np.sin(np.pi * np.clip(u, 0, 1)**.8)**1.4 if "zkeys" not in o else PchipInterpolator(*zip(*([(d, 0)] + o["zkeys"] + [(1, 0)])))(np.maximum(p, d)))
        pt = per(*zip(*o["pitch"]), p); pt = np.where(pt > 0, pt * heelk, pt); pt = np.where((p > .07) & (p < .30) & (np.abs(pt) < 6) & (o is not RUN), pt * 0, pt) if d > .5 else pt; toe = np.where(st, 0, np.maximum(pt, 0) * sstep(u * 2.4)) * .85
        g = SG[a]; c.K["f" + a] = [(t, F(g * width, yy, zz, -g * toe_out, pp, 0, tt)) for t, yy, zz, pp, tt in zip(c.t, y, z, pt, toe)]
        w = -np.cos(2 * np.pi * (p - .04)); el = elbow[0] + elbow[1] * .5 * (1 + -np.cos(2 * np.pi * (p - .10)))
        if hold is None or a not in hold: c.K["h" + a] = [(t, Ang(arm[0] + arm[1] * s_ * (1 + q[0]) + (4 * s_ if arm[1] > 5 else 0), out + 2 * s_, turn + turn * .5 * s_, e, pron + 6 * s_, wrist - 5 * s2)) for t, s_, e, q, s2 in zip(c.t, w, el, nz, -np.cos(2 * np.pi * (p - .14)))]
    p = ph % 1; C = lambda x: np.cos(2 * np.pi * x); bp = o["bobphase"]
    keys = np.stack([sway * C(p - .31), .8 * C(2 * p - .2), -bob * C(2 * (p - bp)) - down], 1) * (1 + nz[:, 1:2]); c.K["pelvis"] = list(zip(c.t, keys)); ro = np.stack([tilt + .8 * C(2 * (p - .1)), -plist * C(p - .18), -prot * C(p)], 1) * (1 + nz[:, 2:3]); c.K["prot"] = list(zip(c.t, ro))
    sp = np.stack([lean - tilt + .9 * C(2 * (p - .16)), plist * .85 * C(p - .19), (prot + chest) * C(p - .03)], 1); c.K["spine"] = list(zip(c.t, sp)); hd = np.stack([look[0] + .5 * C(2 * (p - .2)) + 8 * nz[:, 3], look[1] - head * plist * C(p - .2) + 5 * nz[:, 5], look[2] + head * chest * C(p - .05) + 14 * nz[:, 4]], 1); c.K["look"] = list(zip(c.t, hd))
    for a, off in (("l", 0), ("r", .5)): c.K["cl_" + a] = [(t, (clav[0] + 1.2 * C(2 * (x + off) - .1), clav[1] - 2.5 * C(x + off - .04))) for t, x in zip(c.t, p)]
    c.k(0, fi=fingers); c.phase = ph; c.markers = [[m, round((i + o_) * T, 4)] for i in range(cycles) for m, o_ in (("L", 0.), ("R", .5))]; return c
