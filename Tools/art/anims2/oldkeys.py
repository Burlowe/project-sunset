"""Mannequin pose -> SOMA pose: turns frames of our first (hand written) clips into key poses for Kimodo."""
from soma import *
from retarget import CLAV0, CLAVS
from pops import read
RX180 = A(1., 0, 0, 0)


def to30(P, Q, dz=1.5):
    """mannequin local tracks -> positions (cm) and rotations of the 30 SOMA joints, component space. dz: the raw output of Kimodo stands 1.5 cm lower than the mannequin."""
    gp, gq = fk(P, Q); N = len(P); G = np.zeros((N, 30, 4)); d = lambda b: qm(gq[:, IX[b]], qc(QT[b])); G[:, 0] = d("pelvis"); G[:, 1] = d("spine_02"); G[:, 2] = d("spine_03"); G[:, 3] = slerp(d("spine_04"), d("spine_05"), np.full(N, .5)); G[:, 4], G[:, 5], G[:, 6] = d("neck_01"), d("neck_02"), d("head"); G[:, 7:10] = G[:, 6:7]; Rch = d("spine_05")
    for s in "lr":
        S, g = SIDE[s], SG[s]; k = lambda n: SX[S + n]; G[:, k("Shoulder")] = qm(G[:, 3], qm(qm(qm(qc(Rch), gq[:, CL[s]]), qc(CLAV0[s])), CLAVS[s]))
        for b, n in ((UP, "Arm"), (LO, "ForeArm")): G[:, k(n)] = gq[:, b[s]] if s == "l" else qm(gq[:, b[s]], RX180)
        G[:, k("Hand")] = G[:, k("HandThumbEnd")] = G[:, k("HandMiddleEnd")] = d("hand_" + s)
        for b, n, n2 in ((TH, "Leg", "Shin"), (CA, "Shin", "Foot")):              # the rest bones of SOMA lean back a little
            R_ = q2mat(gq[:, b[s]]); a, b2, z = -g * R_[..., 0], -g * R_[..., 1], R_[..., 2]; r0 = norm(REST[k(n2)] - REST[k(n)]); p0 = norm(A(0, 1, 0) - r0[1] * r0); q0 = m2q(np.cross(p0, -r0), p0, -r0); G[:, k(n)] = qm(m2q(-z, -b2, -a), qc(q0))
        G[:, k("Foot")] = d("foot_" + s); G[:, k("ToeBase")] = d("ball_" + s)
    hj = (gp[:, TH["l"]] + gp[:, TH["r"]]) / 2; mid = (REST[SX["LeftLeg"]] + REST[SX["RightLeg"]]) / 2; hips = hj - qv(G[:, 0], np.broadcast_to(mid, (N, 3))) - A(0, 0, dz); return fk30(loc30(G), hips)


def clip30(name, dz=1.5):
    h, P, Q = read(OUT + f"clips/A_{name}.anim.gz"); X, G = to30(P, Q, dz); return h, X, G, P, Q


if __name__ == "__main__":
    from retarget import *
    for n in sys.argv[1:]:
        h, X, G, P, Q = clip30(n); gp, gq = fk(P, Q); print(n, {k: np.abs(X[:, SX[a]] - gp[:, IX[b]]).max().round(1) for k, a, b in (("handl", "LeftHand", "hand_l"), ("handr", "RightHand", "hand_r"), ("footl", "LeftFoot", "foot_l"), ("footr", "RightFoot", "foot_r"), ("head", "Head", "head"), ("kneel", "LeftShin", "calf_l"), ("elbowr", "RightForeArm", "lowerarm_r"))})

        m = Mo(X, G, np.zeros((len(X), 4)), "raw"); c = solve(m, "back_" + n, feet="free", dz=1.5); g2, _ = fk(c.P, c.Q); print("   round trip", {b: np.abs(g2[:, IX[b]] - gp[:, IX[b]]).max().round(1) for b in ("pelvis", "head", "hand_l", "hand_r", "foot_l", "foot_r", "lowerarm_l", "calf_l")})
