"""A small GLB writer: game metres (x north, y east, z up) in, Unreal gets the same axes in cm. Several meshes per file, several materials per mesh, two UV sets, vertex colours."""
import json, struct
import numpy as np


class Glb:
    def __init__(self): self.bin = bytearray(); self.views, self.acc, self.meshes, self.nodes, self.mats = [], [], [], [], []

    def _put(self, a, kind, comp, target, lohi=False, norm=False):
        while len(self.bin) % 4: self.bin.append(0)
        self.views.append(dict(buffer=0, byteOffset=len(self.bin), byteLength=a.nbytes, target=target)); self.bin += a.tobytes(); d = dict(bufferView=len(self.views) - 1, componentType=comp, count=len(a), type=kind)
        if lohi: d["min"], d["max"] = a.min(0).tolist(), a.max(0).tolist()
        if norm: d["normalized"] = True
        self.acc.append(d); return len(self.acc) - 1

    def mesh(self, name, parts):
        """parts: list of dict(mat, P (n,3), N (n,3), uv (n,2), uv1, col (n,4), T (m,3)); triangles are given with their front seen counter-clockwise from outside, in x north, y WEST, z up."""
        prims = []
        for p in parts:
            if p["mat"] not in self.mats: self.mats.append(p["mat"])
            sw = lambda a: np.stack([a[:, 0], a[:, 2], a[:, 1]], 1).astype("<f4"); at = dict(POSITION=self._put(sw(p["P"]), "VEC3", 5126, 34962, True), NORMAL=self._put(sw(p["N"]), "VEC3", 5126, 34962), TEXCOORD_0=self._put(p["uv"].astype("<f4"), "VEC2", 5126, 34962))
            if p.get("uv1") is not None: at["TEXCOORD_1"] = self._put(p["uv1"].astype("<f4"), "VEC2", 5126, 34962)
            if p.get("col") is not None: at["COLOR_0"] = self._put(np.clip(p["col"] * 255 + .5, 0, 255).astype(np.uint8), "VEC4", 5121, 34962, norm=True)
            prims.append(dict(attributes=at, indices=self._put(p["T"].astype("<u4").ravel(), "SCALAR", 5125, 34963), material=self.mats.index(p["mat"])))
        self.meshes.append(dict(name=name, primitives=prims)); self.nodes.append(dict(name=name, mesh=len(self.meshes) - 1))

    def save(self, path):
        while len(self.bin) % 4: self.bin.append(0)
        j = json.dumps(dict(asset=dict(version="2.0", generator="sunset world"), scene=0, scenes=[dict(nodes=list(range(len(self.nodes))))], nodes=self.nodes, meshes=self.meshes, accessors=self.acc, bufferViews=self.views, buffers=[dict(byteLength=len(self.bin))],
                            materials=[dict(name=m, pbrMetallicRoughness=dict(baseColorFactor=[.5, .5, .5, 1], metallicFactor=0, roughnessFactor=.8)) for m in self.mats])).encode(); j += b" " * (-len(j) % 4)
        with open(path, "wb") as f: f.write(struct.pack("<III", 0x46546C67, 2, 28 + len(j) + len(self.bin)) + struct.pack("<II", len(j), 0x4E4F534A) + j + struct.pack("<II", len(self.bin), 0x004E4942) + bytes(self.bin))
