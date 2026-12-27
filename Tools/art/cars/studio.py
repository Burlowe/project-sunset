"""Preview studio of the car builder: light, floor, cameras, zebra. EEVEE for quick looks, Cycles for the final pictures."""
import bpy, math, os
import numpy as np
from mathutils import Vector
OUT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))).replace("\\", "/") + "/SourceArt/Models/vehicles/_preview"


def env_picture(kind="studio", w=1024):
    h = w // 2; u = (np.arange(w) + .5) / w; v = (np.arange(h) + .5) / h; az = (u - .5) * 360; el = (v - .5) * 180; AZ, EL = np.meshgrid(az, el); s = lambda a, b, x: np.clip((x - a) / (b - a), 0, 1)**2 * (3 - 2 * np.clip((x - a) / (b - a), 0, 1)); C = np.zeros((h, w, 3))
    if kind == "studio":
        g = .07 + .14 * s(-5, 60, EL); C[:] = g[..., None] * np.array([.92, .97, 1.05]); C[EL < 0] = .055
        top = s(48, 56, EL); C += top[..., None] * 1.5
        for a0, wd, e0, e1, p in ((90, 62, 14, 30, 3.2), (-90, 62, 14, 30, 3.2), (0, 40, 22, 34, 2.2), (180, 40, 22, 34, 2.2)):
            d = np.abs((AZ - a0 + 180) % 360 - 180); C += (s(wd, wd - 5, d) * s(e0 - 2, e0 + 1, EL) * s(e1 + 2, e1 - 1, EL))[..., None] * p if False else ((1 - s(wd - 5, wd, d)) * s(e0 - 2, e0 + 1, EL) * (1 - s(e1 - 1, e1 + 2, EL)))[..., None] * p
    else:                                       # a warm evening street: sky, sun low in one corner, dark band of buildings and palms
        t = s(0, 50, EL); C[:] = (1 - t)[..., None] * np.array([1.25, .62, .34]) + t[..., None] * np.array([.30, .42, .72]); d = np.hypot((AZ - 55 + 180) % 360 - 180, (EL - 9)); C += np.exp(-(d / 26)**2)[..., None] * np.array([2.4, 1.0, .32]); C += np.where(d < 1.6, 1, 0)[..., None] * np.array([420, 230, 90])
        rng = np.random.RandomState(4); hgt = np.repeat(rng.uniform(2, 13, 64), w // 64 + 1)[:w]; m = (EL < hgt[None]) & (np.abs((AZ - 55 + 180) % 360 - 180) > 45) & (EL > 0); C[m] = C[m] * .12 + np.array([.05, .045, .06]); C[EL <= 0] = (.10, .085, .08)
    im = bpy.data.images.new("env_" + kind, w, h, float_buffer=True); px = np.ones((h, w, 4), np.float32); px[..., :3] = C; im.pixels.foreach_set(px.ravel()); im.pack(); return im


def setup(kind="studio", engine="EEVEE", size=(1500, 850), samples=32, floor=True, strength=1.0):
    S = bpy.context.scene; w = bpy.data.worlds.new("w"); S.world = w; w.use_nodes = True; nt = w.node_tree; bg = next(n for n in nt.nodes if n.type == "BACKGROUND"); t = nt.nodes.new("ShaderNodeTexEnvironment"); t.image = env_picture(kind); nt.links.new(t.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = strength
    if floor:
        me = bpy.data.meshes.new("floor"); me.from_pydata([(-60, -60, 0), (60, -60, 0), (60, 60, 0), (-60, 60, 0)], [], [(0, 1, 2, 3)]); o = bpy.data.objects.new("floor", me); m = bpy.data.materials.new("floor"); m.use_nodes = True; b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"); b.inputs["Base Color"].default_value = (.085, .085, .09, 1) if kind == "studio" else (.10, .095, .09, 1); b.inputs["Roughness"].default_value = .45; me.materials.append(m); S.collection.objects.link(o)
    if kind == "studio":
        for loc, e, sz in (((0, 0, 6), 210, (6, 3)), ((3, 5, 3.4), 120, (5, 1.2)), ((3, -5, 3.4), 120, (5, 1.2)), ((-6, 0, 3.2), 90, (3, 1.5)), ((6.5, 0, 3.2), 90, (3, 1.5))):
            l = bpy.data.lights.new("a", "AREA"); l.shape = "RECTANGLE"; l.size, l.size_y = sz; l.energy = e; o = bpy.data.objects.new("a", l); o.location = loc; o.rotation_euler = (Vector((0, 0, .5)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler(); S.collection.objects.link(o); o.visible_camera = False; o.visible_glossy = False
    if engine == "EEVEE":
        S.render.engine = "BLENDER_EEVEE"; S.eevee.taa_render_samples = samples
        try: S.eevee.use_raytracing = True
        except Exception: pass
    else:
        S.render.engine = "CYCLES"; S.cycles.samples = samples; S.cycles.use_denoising = True; S.cycles.max_bounces = 10; S.cycles.transparent_max_bounces = 16; p = bpy.context.preferences.addons["cycles"].preferences
        try:
            p.compute_device_type = "OPTIX"; p.get_devices(); [setattr(d, "use", d.type in ("OPTIX",)) for d in p.devices]; S.cycles.device = "GPU"
        except Exception as e: print("CPU render", e)
    S.render.resolution_x, S.render.resolution_y = size; S.view_settings.view_transform = "AgX"; S.view_settings.look = "AgX - Medium High Contrast"
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); S.collection.objects.link(cam); S.camera = cam; cam.data.clip_end = 300; cam.data.clip_start = .02; os.makedirs(OUT, exist_ok=True)


def shot(name, p, t, lens=50, ortho=None, size=None):
    """A camera inside a car switches a small dome light on."""
    S = bpy.context.scene; c = S.camera; dome = bpy.data.objects.get("dome"); inside = "inside" in name or "seatv" in name
    if not dome: l = bpy.data.lights.new("dome", "POINT"); l.shadow_soft_size = .25; dome = bpy.data.objects.new("dome", l); S.collection.objects.link(dome); dome.visible_glossy = False
    dome.data.energy = 9 if inside else 0; dome.location = (p[0], 0, p[2] + .02); c.location = p; d = Vector(t) - Vector(p); c.rotation_euler = d.to_track_quat("-Z", "Y").to_euler() if abs(d.normalized().z) < .999 else (0, 0, math.pi / 2)
    c.data.type = "ORTHO" if ortho else "PERSP"; c.data.ortho_scale = ortho or 1; c.data.lens = lens; old = (S.render.resolution_x, S.render.resolution_y)
    if size: S.render.resolution_x, S.render.resolution_y = size
    S.render.filepath = f"{OUT}/{name}.png"; bpy.ops.render.render(write_still=True); S.render.resolution_x, S.render.resolution_y = old


def zebra():
    m = bpy.data.materials.new("zebra"); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); o = nt.nodes.new("ShaderNodeOutputMaterial"); e = nt.nodes.new("ShaderNodeEmission"); t = nt.nodes.new("ShaderNodeTexCoord"); s = nt.nodes.new("ShaderNodeSeparateXYZ"); mu = nt.nodes.new("ShaderNodeMath"); mu.operation = "MULTIPLY"; mu.inputs[1].default_value = 9 * math.pi; si = nt.nodes.new("ShaderNodeMath"); si.operation = "SINE"; mp = nt.nodes.new("ShaderNodeMapRange"); mp.inputs[1].default_value = -.18; mp.inputs[2].default_value = .18; mp.inputs[3].default_value = .03; mp.inputs[4].default_value = .9
    nt.links.new(t.outputs["Reflection"], s.inputs[0]); nt.links.new(s.outputs[2], mu.inputs[0]); nt.links.new(mu.outputs[0], si.inputs[0]); nt.links.new(si.outputs[0], mp.inputs[0]); nt.links.new(mp.outputs[0], e.inputs[0]); nt.links.new(e.outputs[0], o.inputs[0]); return m


VIEWS = dict(noser=dict(p=(4.6, -1.2, .55), t=(1.9, -.72, .30), lens=95), nosel=dict(p=(4.2, 1.9, .85), t=(2.0, -.62, .32), lens=80), inside=dict(p=(-.62, .02, 1.17), t=(.6, .06, .88), lens=17), seatv=dict(p=(.30, -.05, 1.20), t=(-1.0, .10, .72), lens=16), lampf=dict(p=(3.55, 1.75, .95), t=(2.1, .62, .60), lens=85), lampr=dict(p=(-3.75, 1.75, 1.15), t=(-2.2, .55, .80), lens=80), doors=dict(p=(2.6, 4.6, 1.75), t=(-.1, .4, .70), lens=42, open=[("Door_FL", "Z", -62), ("Door_RL", "Z", -58), ("Door_FR", "Z", 62), ("Hood", "Y", -48), ("Trunk", "Y", 62)]), under=dict(hide=('floor',), p=(3.2, 2.2, -1.6), t=(0, 0, .3), lens=40), mid=dict(p=(.2, 3.4, 1.35), t=(.1, .7, .85), lens=60),
             side=dict(p=(0, 30, .8), t=(0, 0, .8), ortho=5.4), front=dict(p=(30, 0, .8), t=(0, 0, .8), ortho=3.0), rear=dict(p=(-30, 0, .8), t=(0, 0, .8), ortho=3.0), top=dict(p=(0, 0, 30), t=(0, 0, 0), ortho=5.4),
             f34=dict(p=(5.6, 3.7, 1.55), t=(.25, .1, .62), lens=48), r34=dict(p=(-5.6, 3.7, 1.75), t=(-.25, .1, .66), lens=48), low=dict(p=(5.4, -2.6, .75), t=(.6, -.1, .62), lens=45), cp=dict(p=(-4.2,4.6,2.6), t=(-1.35,.65,1.15), lens=110), nose=dict(p=(5.2,3.0,1.6), t=(2.0,.5,.6), lens=70), hi=dict(p=(4.4, 3.4, 3.4), t=(.1, 0, .6), lens=42))
