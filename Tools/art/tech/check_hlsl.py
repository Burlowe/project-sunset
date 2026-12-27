"""Checks the HLSL of all master materials without Unreal and without the GPU: runs masters_ue.py with a stand-in for the unreal module, wraps every custom node in a small shader
and compiles it with the compiler of the engine.   python Tools/art/tech/check_hlsl.py [M_...]"""
import os as _os
UE_ROOT = _os.environ.get("UE_ROOT", "C:/Program Files/Epic Games/UE_5.9")
import ctypes as C, importlib, os, sys, types, uuid
from unittest.mock import MagicMock
HERE = os.path.dirname(os.path.abspath(__file__)); D = UE_ROOT + r"\Engine\Binaries\ThirdParty\ShaderConductor\Win64"
os.add_dll_directory(D); dll = C.WinDLL(os.path.join(D, "dxcompiler.dll")); G = lambda s: (C.c_byte * 16)(*uuid.UUID(s).bytes_le)
class Buf(C.Structure): _fields_ = [("p", C.c_void_p), ("n", C.c_size_t), ("e", C.c_uint32)]
def call(o, i, *a, t=()): v = C.cast(C.cast(o, C.POINTER(C.c_void_p))[0], C.POINTER(C.c_void_p)); return C.WINFUNCTYPE(C.c_long, C.c_void_p, *t)(v[i])(o, *a)
comp = C.c_void_p(); assert dll.DxcCreateInstance(G("73e22d93-e6ce-47f3-b5bf-f0664f39c1b0"), G("228B4687-5A6A-4730-900C-9702B2203F54"), C.byref(comp)) == 0


def build(src):
    b = src.encode(); s = C.create_string_buffer(b); buf = Buf(C.cast(s, C.c_void_p), len(b), 65001); A = ["-T", "ps_6_6", "-E", "main", "-HV", "2021", "-Wno-conversion", "-O1"]; arr = (C.c_wchar_p * len(A))(*A); r = C.c_void_p()
    call(comp, 3, C.byref(buf), arr, len(A), None, G("58346CDA-DDE7-4497-9461-6F87AF5E0659"), C.byref(r), t=(C.c_void_p, C.c_void_p, C.c_uint32, C.c_void_p, C.c_void_p, C.c_void_p)); st = C.c_long(); call(r, 3, C.byref(st), t=(C.c_void_p,)); e = C.c_void_p(); call(r, 5, C.byref(e), t=(C.c_void_p,)); m = ""
    if e: v = C.cast(C.cast(e, C.POINTER(C.c_void_p))[0], C.POINTER(C.c_void_p)); p = C.WINFUNCTYPE(C.c_void_p, C.c_void_p)(v[3])(e); n = C.WINFUNCTYPE(C.c_size_t, C.c_void_p)(v[4])(e); m = C.string_at(p, n).decode("utf-8", "replace") if p and n else ""
    return st.value == 0, m


T = {1: "float", 2: "float2", 3: "float3", 4: "float4"}; count = bad = 0
class Node:
    def __init__(s, size, outs=None): s.size, s.outs = size, outs or {}
    def set_editor_property(s, *a): pass
size = lambda x: (x[0].outs.get(x[1]) or {"RGBA": 4, "RGB": 3, "A": 1, "R": 1, "G": 1, "B": 1}.get(x[1], x[0].size)) if isinstance(x, tuple) and isinstance(x[0], Node) else x.size if isinstance(x, Node) else len(x) if isinstance(x, tuple) else 1
class Graph:
    def __init__(s, name, **k): s.name, s.cache, s.a = name, {}, None
    def node(s, cls, **k): return Node({"VertexNormalWS": 3, "CameraVectorWS": 3, "TextureCoordinate": 2, "Time": 1, "VertexColor": 3, "Constant": 1}.get(cls, 3))
    def make(s, cls, _in=None, **k): return Node(size(next(iter(_in.values()))) if cls in ("DDX", "DDY", "TruncateLWC") else 3)
    def const(s, v): return Node(1 if isinstance(v, (int, float)) else 3)
    def once(s, k, f):
        if k not in s.cache: s.cache[k] = f()
        return s.cache[k]
    def par(s, n, v, group="", **k): return Node(1 if isinstance(v, (int, float)) else 3)
    def tex(s, *a, **k): return Node(3)
    def obj(s, *a, **k): return Node(3)
    def switch(s, n, a, b, default=False): return Node(size(a)) if size(a) == size(b) else (_ for _ in ()).throw(ValueError(f"{s.name} switch {n}: {size(a)} and {size(b)}"))
    uv = lambda s, i=0: Node(2); world = cam = local = objpos = vnormal = inv_exposure = lambda s: Node(3); time = lambda s: Node(1)
    def out(s, **k):
        want = dict(BASE_COLOR=3, NORMAL=3, EMISSIVE_COLOR=3, SUBSURFACE_COLOR=3, WORLD_POSITION_OFFSET=3)
        for n, v in k.items():
            z = size(v)
            if n in want and z not in (want[n], 1): print(f"WRONG SIZE {s.name}.{n}: {z}")
    def done(s): print("checked", s.name)
    def hlsl(s, body, out=3, extra=None, pre="", **I):
        global count, bad
        extra = extra or {}; A = [f"{T[(3 if k in ('WindDir', 'SunDir') else 1) if v is True else size(v)]} {k}" for k, v in I.items()]; N = [T[(3 if k in ('WindDir', 'SunDir') else 1) if v is True else size(v)] for k, v in I.items()]
        src = pre + f"\n{T[out]} F({', '.join(A + [f'inout {T[v]} {k}' for k, v in extra.items()])})\n{{\n{body}\n}}\nfloat4 K[64];\nfloat4 main() : SV_Target {{ " + " ".join(f"{T[v]} o{i} = 0;" for i, v in enumerate(extra.values())) + f" {T[out]} r = F({', '.join([f'({t})K[{i}]' + '' for i, t in enumerate(N)] + [f'o{i}' for i in range(len(extra))])}); return float4(((float4)0).xyz + r" + {1: ".xxx", 2: ".xyx", 3: "", 4: ".xyz"}[out] + "".join(f" + o{i}" + {1: "", 2: ".xyx", 3: "", 4: ".xyz"}[v] for i, v in enumerate(extra.values())) + ", 1); }"
        ok, m = build(src); count += 1; bad += not ok
        if not ok or "warning" in m: L = src.splitlines(); print(f"--- {s.name}: {body[:70]!r}"); [print("   ", l[:300]) for l in m.splitlines()[:14] if "note:" not in l]
        return Node(out, dict(extra, **{"return": out}))


sys.modules["unreal"] = MagicMock(); u = types.ModuleType("ue_lib"); importlib.reload = lambda m: m; EAL = MagicMock(); u.__dict__.update(unreal=sys.modules["unreal"], os=os, HERE=HERE, TEX="T", MAT="M", MPC="P", have=lambda p: True, EAL=EAL, MEL=MagicMock(), AT=MagicMock(), ST=MagicMock(), SM=MagicMock(), BM=MagicMock(), Graph=Graph, log=print); sys.modules["ue_lib"] = u
sys.modules["unreal"].log_error = lambda m: print("ERROR", m); exec(compile(open(HERE + "/masters_ue.py", encoding="utf-8").read(), "masters_ue.py", "exec"), {"__file__": HERE + "/masters_ue.py", "__name__": "__main__"}); print(f"{count} nodes, {bad} with errors"); sys.exit(bool(bad))
