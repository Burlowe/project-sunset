"""Nearest neighbour search with the KD tree of Blender (its Python has no scipy)."""
import numpy as np
from mathutils.kdtree import KDTree


class KD:
    def __init__(s, P): s.t = KDTree(len(P)); [s.t.insert(p, i) for i, p in enumerate(np.asarray(P).tolist())]; s.t.balance()
    def query(s, Q): r = [s.t.find(q)[1:] for q in np.asarray(Q).tolist()]; return np.array([x[1] for x in r]), np.array([x[0] for x in r], int)
