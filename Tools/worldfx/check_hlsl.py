"""Compiles every custom node of materials_ue.py with the Windows SDK shader compiler, without Unreal (a few seconds).  python Tools/worldfx/check_hlsl.py"""
import glob, os, re, subprocess, sys, tempfile, types
from unittest.mock import MagicMock
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); DXC = sorted(glob.glob(r"C:\Program Files (x86)\Windows Kits\10\bin\*\x64\dxc.exe"))[-1]
src = open(HERE + "/assets_ue.py", encoding="utf-8").read(); SCALARS = set(re.findall(r"(\w+)=", re.search(r"SCALARS = dict\((.*?)\)\n", src, re.S).group(1)))
SIZE = dict(CameraVectorWS=3, SkyAtmosphereViewLuminance=3, SkyAtmosphereLightDiskLuminance=3, SkyAtmosphereLightIlluminance=3, TextureCoordinate=2, VertexNormalWS=3, SceneDepthWithoutWater=1, PixelDepth=1, PerInstanceCustomData=1, Constant3Vector=3, TruncateLWC=3, Constant=1, VertexInterpolator=None, CloudSampleAttribute=1, MaterialFunctionCall=1, ObjectPositionWS=3)
STUB = """struct FP { int a; }; float3 GetN(); 
#define MaterialFloat float
#define Texture2DSample(T, S, UV) T.Sample(S, UV)
"""
bad = total = 0


class N(dict): pass


class Graph:
    def __init__(s, name, function=False, **k): s.name = name; s.a = MagicMock()
    def node(s, cls, **p): n = N(); n[""] = {"SkyAtmosphereViewLuminance": 3}.get(cls, SIZE.get(cls, 3)); n.cls = cls; n.d = n[""]; return n
    def make(s, cls, _in=None, **p):
        n = s.node(cls)
        if cls == "VertexInterpolator": n.d = s.size(list(_in.values())[0])
        if cls == "TextureObjectParameter": n.d = "Texture2D"
        return n
    def const(s, v): n = s.node("Constant"); n.d = 1 if isinstance(v, (int, float)) else 3; return n
    def mpc(s, k): n = N(); n.d = 1 if k in SCALARS else 4; return n
    def tex(s, t): n = N(); n.d = "Texture3D" if str(t).startswith("VT_") else "Texture2D"; return n
    def param(s, name, v, **k): n = N(); n.d = 1 if isinstance(v, (int, float)) else 4; return n
    def world(s, o=False): return s.const((0, 0, 0))
    def camera(s): return s.const((0, 0, 0))
    def time(s): return s.const(0)
    def vs(s, src): n = N(); n.d = s.size(src); return n
    def size(s, v):
        if isinstance(v, tuple): return v[0].outs.get(v[1], v[0].d) if hasattr(v[0], "outs") else 1
        return v.d
    def hlsl(s, body, out=3, extra=None, pre="", **inputs):
        global bad, total; total += 1; T = lambda d: d if isinstance(d, str) else "float" + (str(d) if d > 1 else ""); args, decl, call = [], [], []
        for k, v in inputs.items():
            v = s.mpc(k) if v is True else s.const(v) if isinstance(v, (int, float)) else s.tex(v) if isinstance(v, str) else v; d = s.size(v) or 3
            if getattr(v, "cls", "") == "TextureObjectParameter": d = "Texture2D"
            args.append(f"{T(d)} {k}" + (f", SamplerState {k}Sampler" if isinstance(d, str) else "")); decl.append(f"{T(d)} g_{k};" + (f" SamplerState g_{k}S;" if isinstance(d, str) else "")); call.append(f"g_{k}" + (f", g_{k}S" if isinstance(d, str) else ""))
        ex = [f"inout {T(v)} {k}" for k, v in (extra or {}).items()]; loc = " ".join(f"{T(v)} x_{k} = 0;" for k, v in (extra or {}).items()); add = "".join(f" + x_{k}{'.xyz' if v > 2 else '.x'}" for k, v in (extra or {}).items())
        t = STUB + "\n".join(decl) + "\n" + pre + f"\n{T(out)} F({', '.join(args + ex)})\n{{\n{body}\n}}\nfloat4 main(float4 p : SV_Position) : SV_Target {{ {loc} {T(out)} r = F({', '.join(call + ['x_' + k for k in (extra or {})])}); return float4((float3)(r{'.xyz' if out > 2 else '.x'}){add}, 1); }}"
        f = os.path.join(tempfile.gettempdir(), "sunset_node.hlsl"); open(f, "w", encoding="utf-8").write(t); p = subprocess.run([DXC, "-T", "ps_6_0", "-E", "main", "-HV", "2021", "-Wno-conversion", "-Fo", os.devnull, f], capture_output=True, text=True, encoding="utf-8", errors="replace")
        if p.returncode: bad += 1; print(f"== {s.name}: {body[:70]!r}\n" + "\n".join(l for l in p.stderr.splitlines() if l.strip())[:1500])
        elif "warning" in p.stderr: print(f"-- {s.name}: " + " | ".join(l.split("warning:")[1][:110] for l in p.stderr.splitlines() if "warning:" in l)[:400])
        n = N(); n.d = out; n.outs = {"": out, "return": out, **(extra or {})}; return n
    def finput(s, name, kind, *a, **k): n = N(); n.d = kind; return n
    def out(s, *a): pass
    def link(s, *a): pass
    def foutput(s, *a): pass
    def done(s): pass


u = MagicMock(); sys.modules["unreal"] = u; lib = types.ModuleType("ue_lib"); lib.__dict__.update(Graph=Graph, code=lambda n: open(f"{HERE}/{n}.hlsl", encoding="utf-8").read(), MP=MagicMock(), MEL=MagicMock(), EAL=MagicMock(), D="", unreal=u); sys.modules["ue_lib"] = lib
keep, sys.argv = sys.argv, sys.argv[:1] + sys.argv[1:]; exec(compile(open(HERE + "/materials_ue.py", encoding="utf-8").read(), HERE + "/materials_ue.py", "exec"), {"__file__": HERE + "/materials_ue.py", "__name__": "x"})
print(f"{total} nodes, {bad} with errors"); sys.exit(bad > 0)
