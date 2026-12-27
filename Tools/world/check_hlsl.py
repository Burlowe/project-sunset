"""Compiles the custom nodes of ground_ue.py with the Windows shader compiler, without Unreal.   python Tools/world/check_hlsl.py"""
import glob, os, re, subprocess, sys, tempfile, types
from unittest.mock import MagicMock
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); DXC = sorted(glob.glob(r"C:\Program Files (x86)\Windows Kits\10\bin\*\x64\dxc.exe"))[-1]
STUB = "SamplerState WrapS;\n#define WRAP WrapS\nstruct FP { float3x3 TangentToWorld; };\n#define MaterialFloat3x3 float3x3\n#define Texture2DSample(T, S, UV) T.Sample(S, UV)\n"; F = {1: "float", 2: "float2", 3: "float3", 4: "float4"}; bad = total = 0


class N:
    def __init__(s, d, out=None): s.d, s.o = d, out or {}


def dim(v):
    if isinstance(v, (int, float)): return 1
    if isinstance(v, tuple): e, o = v; return 3 if o == "RGB" else 1 if o == "A" else e.o.get(o, e.d)
    return v.d


class Graph:
    def __init__(s, path, **k): s.path = path; s.a = MagicMock()
    def node(s, cls, **p): return N(dict(VertexColor=3, VertexNormalWS=3).get(cls, 1), dict(BaseColor=3, NormalWS=3))
    def make(s, cls, _in=None, **p): return N(dict(ComponentMask=2, AppendVector=4).get(cls, 3))
    def num(s, *a): return N(1)
    def vec(s, *a): return N(4)
    def tex(s, *a): return N("Texture2D")
    def world(s): return N(3)
    def uv(s, i=0): return N(2)
    def mpc(s, *a): return N(1)
    def link(s, *a): pass
    def out(s, *a): pass
    def done(s): return s
    def code(s, n): return next(open(p, encoding="utf-8").read() for p in (HERE + f"/../worldfx/{n}.hlsl", HERE + f"/../../.wt/world/Tools/worldfx/{n}.hlsl") if os.path.exists(p))
    def hlsl(s, body, out=3, extra=None, pre="", **inputs):
        global bad, total
        total += 1; args = []; glob_ = []
        for k, v in inputs.items():
            d = dim(v)
            if d == "Texture2D": glob_.append(f"Texture2D {k}; SamplerState {k}Sampler;")
            else: args.append(f"{F[d]} {k}")
        args += [f"inout {F[v]} {k}" for k, v in (extra or {}).items()]; g = "\n".join(glob_); calls = "".join(f"{F[v]} {k} = 0; " for k, v in (extra or {}).items()); lines = "\n".join(x for x in body.split("\n") if True)
        code = STUB + pre + g + f"\n{F[out]} Node(FP Parameters, {', '.join(args)}) {{\n{lines}\n}}\n" + "float4 main(float4 I : TEXCOORD0, float4 J : TEXCOORD1) : SV_Target { FP p; p.TangentToWorld = float3x3(1,0,0,0,1,0,0,0,1); " + calls + f"float4 r = 0; r.x += dot(1, Node(p, " + ", ".join([f"({F[dim(v)]})(I" + {1: ".x", 2: ".xy", 3: ".xyz", 4: ""}[dim(v)] + ")" for v in inputs.values() if dim(v) != "Texture2D"] + list(extra or {})) + "));" + "".join(f" r.y += dot(1, {k});" for k in (extra or {})) + " return r; }"
        f = tempfile.mktemp(".hlsl"); open(f, "w", encoding="utf-8").write(code); r = subprocess.run([DXC, "-T", "ps_6_0", "-E", "main", "-HV", "2018", f], capture_output=True, text=True); os.remove(f)
        if r.returncode: bad += 1; print("ERROR in", s.path, body[:60].replace("\n", " "), "\n", re.sub(r"[A-Z]:.*?hlsl:", "", r.stderr)[:1500])
        return N(out, extra)


u = MagicMock(); sys.modules["unreal"] = u; import uelib
uelib.Graph = Graph; uelib.have = lambda p: True; uelib.instance = lambda *a, **k: None; sys.argv = ["x", "mat"]; exec(compile(open(HERE + "/ground_ue.py", encoding="utf-8").read().replace("sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))", ""), "ground_ue", "exec")); print(total, "nodes,", bad, "with errors"); sys.exit(bad > 0)
