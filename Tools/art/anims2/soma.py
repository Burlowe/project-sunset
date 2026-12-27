"""SOMA (Kimodo, 30 joints, metres, Y up, Z front, X left) <-> UE5 mannequin (cm, component space of the mesh: +Y front, +X left, +Z up).
Both skeletons have nearly the same bone lengths (legs 85.5 / 85.5 cm, arms 55.1 / 55.8 cm), so nothing is scaled; only heights of ankle and hips and the shoulder width differ."""
import os, sys, re
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, "../anims")]
from rig import *                                                      # skel maths, limb IK, finger presets, foot helper
from scipy.spatial.transform import Rotation as Ro
KIM = OUT + "kimodo/"; RAW = KIM + "_raw/"
J30 = ["Hips", "Spine1", "Spine2", "Chest", "Neck1", "Neck2", "Head", "Jaw", "LeftEye", "RightEye", "LeftShoulder", "LeftArm", "LeftForeArm", "LeftHand", "LeftHandThumbEnd", "LeftHandMiddleEnd", "RightShoulder", "RightArm", "RightForeArm", "RightHand", "RightHandThumbEnd", "RightHandMiddleEnd", "LeftLeg", "LeftShin", "LeftFoot", "LeftToeBase", "RightLeg", "RightShin", "RightFoot", "RightToeBase"]
P30 = [-1, 0, 1, 2, 3, 4, 5, 6, 6, 6, 3, 10, 11, 12, 13, 13, 3, 16, 17, 18, 19, 19, 0, 22, 23, 24, 0, 26, 27, 28]; SX = {n: i for i, n in enumerate(J30)}
SIDE = {"l": "Left", "r": "Right"}; M = np.array([[1., 0, 0], [0, 0, 1], [0, 1, 0]])                  # swaps Y and Z (also changes the handedness, as Unreal wants it)
REST = np.load(KIM + "soma30_rest.npy") @ M.T * 100.                    # rest (T pose) joints in Unreal axes, hips at 0


def m2quat(R): s = R.shape[:-2]; return Ro.from_matrix(R.reshape(-1, 3, 3)).as_quat().reshape(s + (4,))
def q2mat(q): s = q.shape[:-1]; return Ro.from_quat(q.reshape(-1, 4)).as_matrix().reshape(s + (3, 3))
def to_ue(pos, rot): return pos @ M.T * 100., m2quat(M @ rot @ M.T)
def to_soma(pos, quat): return pos / 100. @ M, M.T @ q2mat(quat) @ M


def loc30(GQ): L = GQ.copy(); L[:, 1:] = qm(qc(GQ[:, P30[1:]]), GQ[:, 1:]); return L


def fk30(L, hips):
    GQ, GP = np.empty_like(L), np.empty(L.shape[:-1] + (3,)); GQ[:, 0] = L[:, 0]; GP[:, 0] = hips
    for i in range(1, 30): p = P30[i]; GQ[:, i] = qm(GQ[:, p], L[:, i]); GP[:, i] = GP[:, p] + qv(GQ[:, p], np.broadcast_to(REST[i] - REST[p], GP[:, i].shape))
    return GP, GQ


# ---- the mannequin in SOMA's T pose: rotation of every bone while SOMA is at rest
QT = {}
for _b in ["pelvis", "spine_01", "spine_02", "spine_03", "spine_04", "spine_05", "neck_01", "neck_02", "head"]: QT[_b] = GREFQ[IX[_b]]
for _s in "lr":
    _g = SG[_s]; v_ = BALLV[_s]; yaw_ = np.degrees(np.arctan2(v_[0], v_[1])); _r = euler(0., 0., -yaw_)
    if abs(qv(_r, v_)[0]) > .5: _r = euler(0., 0., yaw_)
    QT["foot_" + _s] = qm(_r, GREFQ[FO[_s]]); QT["ball_" + _s] = qm(_r, GREFQ[BA[_s]]); QT["hand_" + _s] = handq(A(_g, 0, 0), A(0, 0, -1), _g); QT["clavicle_" + _s] = GREFQ[CL[_s]]
    BALLT = {**globals().get("BALLT", {}), _s: qv(_r, v_)}
HEELT = A(0, -5.0, -ANKZ); BALLZ = float(GREFP[BA["l"]][2]); ANK_S = float(-(REST[SX["LeftToeBase"]] - REST[SX["LeftFoot"]])[2])      # 5.1: SOMA's ankle over its toe joint
SPINE = [("spine_01", "Hips", "Spine1", .5), ("spine_02", "Spine1", "Spine2", .1), ("spine_03", "Spine2", "Chest", .25), ("spine_04", "Spine2", "Chest", .85), ("spine_05", "Chest", "Chest", 0), ("neck_01", "Neck1", "Neck1", 0), ("neck_02", "Neck2", "Neck2", 0), ("head", "Head", "Head", 0)]
