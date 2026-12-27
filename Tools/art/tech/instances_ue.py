"""Editor Python: one instance /Game/Sunset/Materials/MI/<name> for every row of Tools/art/materials.json and Tools/art/materials/*.json.
Tools/ue.sh py Tools/art/tech/instances_ue.py [names] [--all]    New and changed rows, and rows whose picture arrived since. Rules and extra row keys: Docs/MATERIALS.md."""
import os, sys, hashlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import importlib, ue_lib; importlib.reload(ue_lib)
from ue_lib import *
A = [a for a in sys.argv[1:] if a[0] != "-"]; every = "--all" in sys.argv; MI = MAT + "/MI"; MF = ROOT + "/Saved/tech/instances.json"; done = json.load(open(MF)) if os.path.exists(MF) else {}; SETS = json.load(open(ROOT + "/SourceArt/Textures/sets.json")); BASE = json.load(open(ROOT + "/Tools/art/materials.json", encoding="utf-8")); VERSION = 10
INDOOR = ("Plaster_", "Carpet_", "Floor_", "Leather_", "Tile_Checker", "Car_"); LOOSE = ("asphalt_", "sand_", "grass_", "soil", "gravel", "roof_gravel", "rock_coral"); GROUND = LOOSE + ("concrete_slab", "paving_", "tiles_luna")
# dirt at the foot of walls, streaks below edges, by picture
WEAR = dict(stucco_fine=(.65, .45), stucco_worn=(.8, .75), concrete_wall=(.7, .6), concrete_smooth=(.45, .4), brick_red=(.5, .35), brick_white=(.6, .55), wood_painted=(.45, .35), wood_deck=(.2, 0), wood_teak=(.2, .1), metal_painted=(.35, .30), metal_corrugated=(.4, .4), metal_rust=(.2, .2), plaster_wall=(.45, .35), rock_coral=(.3, .2), roof_terracotta=(0, .3), roof_shingle=(0, .3), fabric_canvas=(.2, .2), tile_white=(.3, .2), marble_white=(.2, .1), metal_brushed=(.2, .15))
RAMP = lambda r, lo=.05, hi=.08: r if isinstance(r, list) else [max(.02, r - lo), min(1, r + hi)]; missing = {}


def tset(n, r):
    t = r.get("tex")
    if not t: return "Generic/generic"
    if have(f"{TEX}/Sets/{t}_ORM") and have(f"{TEX}/Sets/{t}_D") and have(f"{TEX}/Sets/{t}_N"): return "Sets/" + t
    missing.setdefault(t, []).append(n); return "Generic/generic"


def spec(n, r):
    """-> master, scalars, vectors, textures, switches"""
    k, col, S, V, X, W = r.get("kind", "surface"), srgb(r.get("color", "ffffff")), {}, {}, {}, {}; t = r.get("tex"); f = r.get("tex_file"); f = f"Files/{os.path.splitext(os.path.basename(f))[0]}" if f else None
    if k in ("surface", "foliage", "road") and k != "road":
        s = tset(n, r); q = SETS.get(t, {}) if s != "Generic/generic" else {}; X = dict(TexD=s + "_D", TexN=s + "_N", TexORM=s + "_ORM"); lo, hi = RAMP(r.get("rough", .7), *((.05, .10) if not t else (.05, .05))); base = next((v.get("tile") for v in BASE.values() if isinstance(v, dict) and v.get("tex") == t), None); tile = q["tile"] if q.get("tile") and r.get("tile", 2.0) == base else r.get("tile", 2.0); V["Tint"] = srgb("2b2826") if t == "leather_grain" and r.get("color", "ffffff") == "ffffff" else col; S.update(RoughMin=lo, RoughMax=hi, Tile=tile)
        if k == "foliage": V["Sss"] = srgb(r.get("sss", "9dbb45")); S["BendScale"] = r.get("bend", 1.0); return ("M_Bark" if r.get("bark") else "M_Foliage"), S, V, X, W
        flat = r.get("atlas") or (r.get("tile") == 1 and t and t not in ("metal_brushed",) and not q.get("tile")); g, st = (0, 0) if flat or r.get("indoor") or n.startswith(INDOOR) else WEAR.get(t, (0, 0) if t else (.22, .12)); ground = bool(t) and t.startswith(GROUND) and not flat
        me = r.get("metal", 0); own = s == "Generic/generic" or (q.get("mask") and not q.get("bare")); S.update(Metal=me if own else 1.0 if t == "metal_painted" else 0.0, MetalBase=0.0 if own else me, Bare=1.0 if q.get("bare") else 0.0, Macro=0.0 if flat else r.get("macro", q.get("macro", .18)), Grime=r.get("grime", g), Streaks=r.get("streaks", st), Porosity=r.get("porosity", q.get("por", 0 if r.get("metal") else .15)), Puddles=r.get("puddles", q.get("pud", 0) if ground else 0), Exposed=0.0 if r.get("indoor") or n.startswith(INDOOR) else 1.0, NormalStrength=r.get("normal", 1.0)); W["BreakTiling"] = bool(t) and t.startswith(LOOSE) and not flat and r.get("break", True); W["Ground"] = S["Puddles"] > 0 or W["BreakTiling"]; return "M_Surface", S, V, X, W
    if k == "road": V["Tint"] = col; S.update({a: r[b] for a, b in dict(Repairs="repairs", Tracks="tracks", Paint="paint", PaintWear="wear", Puddles="puddles").items() if b in r}); r.get("color2") and V.update(PaintColor=srgb(r["color2"])); return "M_Road", S, V, X, W
    if k == "stripe": V.update(Tint=col, Color2=srgb(r.get("color2", "f5f2ea"))); S.update(Tile=r.get("tile", .5), Rough=RAMP(r.get("rough", .9))[0]); return "M_Stripe", S, V, X, W
    if k in ("glass_window", "glass_tower"):
        tw = k == "glass_tower"; V["Tint"] = col; S.update(Rough=r.get("rough", .05), Lit=r.get("lit", .34), Office=1.0 if tw or r.get("office") else 0.0, Mirror=r.get("mirror", .62 if tw else .12 if r.get("office") else 0.0), Spandrel=1.0 if tw else 0.0, RoomH=r.get("room_h", 3.9 if tw else 3.3), RoomW=r.get("room_w", 4.2 if tw else 3.4), Dirt=.35 if tw else .7, Curtains=.6 if tw else 1.0); return "M_GlassWindow", S, V, X, W
    if k in ("glass_clear", "car_glass"): V["Tint"] = col; S.update(Rough=r.get("rough", .04), Alpha=r.get("alpha", .16), Frost=1.0 if "Frosted" in n else 0.0, Dirt=.35 if k == "car_glass" else r.get("dirt", .25 if n in ("Glass_Store", "Glass_Clear", "Glass_Railing", "Glass_Yacht") else 1.0)); return "M_GlassClear", S, V, X, W
    if k == "emissive": V["Tint"] = col; neon = n.startswith("Neon") or r.get("neon"); S.update(Emit=r.get("emit", 6), Always=0.0 if r.get("night", True) else 1.0, Core=1.0 if neon else .55, Rough=r.get("rough", .18), Nits=420 if neon else 600 if r.get("signal") else 260); return "M_Emissive", S, V, X, W
    if k == "sign" or k == "car_screen":
        p = f or f"Signs/{t}"; ok = have(f"{TEX}/{p}"); ok or missing.setdefault(p, []).append(n); X["TexD"] = p if ok else "Generic/generic_D"; V["Tint"] = col; rr = r.get("rough", .4); S.update(Rough=rr if not isinstance(rr, list) else rr[0], Emit=r.get("emit", 3.0) if ok else 0, Always=1.0 if r.get("night") is False or r.get("signal") or k == "car_screen" else 0.0, Lit=1.0 if r.get("lit", True) else 0.0, UseAlpha=1.0 if ok else 0.0, Wear=0.0 if r.get("signal") or k == "car_screen" else r.get("wear", .6)); return "M_Sign", S, V, X, W
    if k == "water": V["Tint"] = col; return "M_Water", S, V, X, W
    if k == "car_paint": V.update(PaintColor=col, Color2=srgb(r["color2"]) if "color2" in r else tuple(c * .25 for c in col)); S.update(Rough=r.get("rough", .32), Metal=r.get("metal", .35), Coat=r.get("coat", 1), Flake=r.get("flake", .12 if r.get("metal") else 0), Flop=1.0 if "color2" in r else .5)
    if k == "car": V["Tint"] = col; S.update(Rough=r.get("rough", .5), Metal=r.get("metal", 0), Dirt=0.0 if n in ("Car_Interior", "Car_Seat", "Car_Liner", "Car_Mirror") else .15)
    if k in ("car", "car_paint"):
        q = f or (f"Sets/{t}_D" if t else None)
        if q: ok = have(f"{TEX}/{q}"); ok or missing.setdefault(q, []).append(n); X["TexD"] = q if ok else "Generic/generic_D"; S.update(UseTex=1.0 if ok else 0.0, Tile=r.get("tile", 1.0))
        return ("M_CarPaint" if k == "car_paint" else "M_CarPart"), S, V, X, W
    if k == "car_light":
        V["Tint"] = col; S.update(Rough=r.get("rough", .15), Emit=r.get("emit", 14)); m = {"Head": ("LightHead",), "Brake": ("LightBrake",), "Reverse": ("LightReverse",), "TurnL": ("LightTurnL",), "TurnR": ("LightTurnR",), "Siren": ("Siren",)}
        for a, ws in m.items(): S["Is" + a] = 1.0 if any(w in n for w in ws) else 0.0
        if "LightTail" in n: S["IsHead"] = .55; S["IsBrake"] = 1.0
        return "M_CarLight", S, V, X, W
    if k == "decal": X["TexD"] = f"Decals/{t}"; V["Tint"] = col; have(f"{TEX}/Decals/{t}") or missing.setdefault(t, []).append(n); S.update(Rough=r.get("rough", .8), Opacity=r.get("opacity", 1.0), Worn=r.get("worn", .3)); return "M_Decal", S, V, X, W
    unreal.log_warning(f"TECH unknown kind {k} in {n}: drawn as a plain surface"); return spec(n, {**r, "kind": "surface"})


R = rows(); made = 0
for n, r in R.items():
    if A and n not in A: continue
    try: m, S, V, X, W = spec(n, r)
    except Exception as e: unreal.log_error(f"TECH row {n}: {type(e).__name__} {e}"); continue
    if not have(f"{MAT}/{m}"): unreal.log_error(f"TECH {n}: master {m} is missing"); continue
    X = {k: x for k, x in X.items() if have(f"{TEX}/{x}")}; h = hashlib.md5(json.dumps([VERSION, m, S, V, X, W], sort_keys=True).encode()).hexdigest()
    if not every and not A and done.get(n) == h and have(f"{MI}/{n}"): continue
    i, new = asset(n, MI, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew()); MEL.clear_all_material_instance_parameters(i); MEL.set_material_instance_parent(i, unreal.load_asset(f"{MAT}/{m}"))
    for k, x in S.items(): MEL.set_material_instance_scalar_parameter_value(i, k, float(x))
    for k, x in V.items(): MEL.set_material_instance_vector_parameter_value(i, k, unreal.LinearColor(*x[:3], 1))
    for k, x in X.items(): MEL.set_material_instance_texture_parameter_value(i, k, unreal.load_asset(f"{TEX}/{x}"))
    for k, x in W.items(): x and MEL.set_material_instance_static_switch_parameter_value(i, k, True)
    MEL.update_material_instance(i); ok = save(i); made += 1
    if ok: done[n] = h
    else: done.pop(n, None)
json.dump(done, open(MF, "w"), indent=0); log(f"instances: {made} made, {len(R)} rows"); [log("picture missing:", t, "for", ", ".join(v[:6])) for t, v in missing.items()]
