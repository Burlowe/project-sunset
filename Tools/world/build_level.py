"""Editor Python: builds the map /Game/Maps/SantaVela from SourceArt/Models/ground/level.json (made by Tools/world/dress.py).  Tools/ue.sh py Tools/world/build_level.py
Ground, buildings (grey box where a mesh is missing), props as instanced meshes per mesh and 128 m cell. Re-runnable: the map is made new every time."""
import json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import unreal
from uelib import *
t0 = time.time(); L = json.load(open(ROOT + "/SourceArt/Models/ground/level.json", encoding="utf-8")); MAP = "/Game/Maps/SantaVela"
les, eas = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem), unreal.get_editor_subsystem(unreal.EditorActorSubsystem); SDS = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem); SBL = unreal.SubobjectDataBlueprintFunctionLibrary
V, R, T = unreal.Vector, lambda p, y, r: unreal.Rotator(roll=r, pitch=p, yaw=y), unreal.Transform; SM = unreal.ComponentMobility.STATIC
if have(MAP):                                                    # emptied and filled again: deleting the map fails while somebody plays it
    assert les.load_level(MAP), MAP; old = [x for x in eas.get_all_level_actors() if not isinstance(x, (unreal.WorldSettings, unreal.Brush))]; eas.destroy_actors(old); log("emptied", len(old), "actors")
else: assert les.new_level(MAP), MAP

# every mesh the project has, by file name without SM_
found = {}
for d in ("/Game/Sunset/Ground/Meshes", "/Game/Sunset/Built", "/Game/Sunset/Props", "/Game/Sunset/Buildings"):
    for p in (EAL.list_assets(d, recursive=True) if EAL.does_directory_exist(d) else []):
        a = EAL.find_asset_data(p)
        if str(a.asset_class_path.asset_name) == "StaticMesh": n = str(a.asset_name); found[n[3:] if n.startswith("SM_") else n] = p
mesh_ = {}
def mesh(n):
    if n not in mesh_: mesh_[n] = unreal.load_asset(found[n]) if n in found else None
    return mesh_[n]


def actor(cls, label, loc=(0, 0, 0), yaw=0, folder="", tags=()):
    a = eas.spawn_actor_from_class(cls, V(*[c * 100 for c in loc]), R(0, yaw, 0)); a.set_actor_label(label); folder and a.set_folder_path(folder); tags and a.set_editor_property("tags", [unreal.Name(t) for t in tags]); return a


def put(m, label, loc=(0, 0, 0), yaw=0, folder="", ctags=(), atags=(), collide=True, scale=None):
    a = actor(unreal.StaticMeshActor, label, loc, yaw, folder, atags); c = a.static_mesh_component; c.set_static_mesh(m); c.set_mobility(SM); ctags and c.set_editor_property("component_tags", [unreal.Name(t) for t in ctags]); scale and a.set_actor_scale3d(V(*scale))
    if not collide: c.set_collision_profile_name("NoCollision")
    return a


# ---- ground
n = 0
for g in L["ground"]:
    m = mesh(g["name"][3:])
    if not m: unreal.log_warning(f"WORLD ground mesh missing {g['name']}"); continue
    a = put(m, g["name"], folder="Ground", ctags=("Surface." + g["surface"],), atags=("SunsetShore",) if g["name"].startswith("SM_S_") else ()); a.static_mesh_component.set_editor_property("cast_shadow", False); n += 1      # the floor is not Nanite: as a caster it filled the queue of the shadow maps and showed nothing
log(f"ground {n} meshes, {time.time() - t0:.1f} s")
for g in L.get("built", []):                                      # pier, docks, promenade wall, water faces, far shore: modelled in world metres
    far = g["mesh"].startswith("far_"); gl = mesh(g["mesh"] + "__glass"); m = mesh(g["mesh"])
    if not m and not gl: unreal.log_warning(f"WORLD built piece missing: {g['mesh']}"); continue
    if m and g["mesh"] != "waters":
        a = put(m, g["mesh"], folder="Built", ctags=("Surface." + g["surface"],) if g["surface"] else (), collide=not far)
        if far: a.static_mesh_component.set_editor_property("cast_shadow", False)
    if gl: put(gl, g["mesh"] + "_glass", folder="Built", ctags=("Surface.water" if g["mesh"] == "waters" else "Surface.glass",), collide=False).static_mesh_component.set_editor_property("cast_shadow", False)
# ---- buildings
cube = unreal.load_asset("/Engine/BasicShapes/Cube"); grey = 0; SWAP = dict(club_neon={"Neon_Purple": "Glow_Violet"})      # its glass block corner, 8 m high, was as bright as a tube
for b in L["buildings"]:
    m = mesh(b["mesh"]); lab = f"{b['mesh']}_{b['i']:02d}"
    sc = (1, -1, 1) if b.get("mirror") else None
    if m:
        a_ = put(m, lab, b["p"], b["yaw"], "Buildings", scale=sc, ctags=("Surface.concrete",), atags=("Building", b["mesh"])); g = mesh(b["mesh"] + "__glass")
        for slot, mi in SWAP.get(b["mesh"], {}).items():
            q = [i for i, z in enumerate(m.get_editor_property("static_materials")) if str(z.get_editor_property("material_slot_name")) == slot]; w_ = unreal.load_asset("/Game/Sunset/Materials/MI/" + mi); [a_.static_mesh_component.set_material(i, w_) for i in q] if w_ else log("no material", mi)
        if g: put(g, lab + "_glass", b["p"], b["yaw"], "Buildings", ctags=("Surface.glass",), scale=sc).static_mesh_component.set_editor_property("cast_shadow", False)
    else: w, d, h = b["dims"]; put(cube, lab + "_box", (b["p"][0], b["p"][1], b["p"][2] + h / 2), b["yaw"], "Buildings", scale=(d, w, h)); grey += 1
log(f"buildings {len(L['buildings'])}, grey boxes {grey}, {time.time() - t0:.1f} s")
# ---- props: one actor per cell, one instanced component per mesh in it
cells, missing, count = {}, {}, 0
for name, d in L["props"].items():
    parts = [m for m in (mesh(name.split("@")[0]), mesh(name.split("@")[0] + "__glass")) if m]
    if not parts: missing[name] = len(d["at"]); continue
    for t in d["at"]: cells.setdefault((int(t[0] // 128), int(t[1] // 128)) if abs(t[0]) < 420 and abs(t[1]) < 420 else (90, 90), {}).setdefault(name, []).append(t)
def instanced(a, root, name, ts, d, m, glass):
    """One instanced component of actor a. Its own transform is identity, so instances are world positions."""
    r = SDS.add_new_subobject(unreal.AddNewSubobjectParams(parent_handle=root, new_class=unreal.InstancedStaticMeshComponent.static_class())); h = r[0] if isinstance(r, tuple) else r; c = SBL.get_associated_object(SBL.get_data(h)); c.set_mobility(SM); c.set_static_mesh(m)
    if "@" in name and not glass:                                   # "ad_wall@Sign_Ad_Rayo": the slot with the picture gets another one
        q = [i for i, z in enumerate(m.get_editor_property("static_materials")) if str(z.get_editor_property("material_slot_name")).startswith(("Sign_", "Poster_"))]; w_ = unreal.load_asset("/Game/Sunset/Materials/MI/" + name.split("@")[1]); [c.set_material(i, w_) for i in q] if q and w_ else unreal.log_warning(f"WORLD no picture slot or material for {name}")
    c.add_instances([T(V(t[0] * 100, t[1] * 100, t[2] * 100), R(t[3], t[4], t[5]), V(t[6], t[7], t[8])) for t in ts], False, False, False); c.set_collision_profile_name("BlockAll" if d.get("solid") and not glass and name not in TRUNK else "NoCollision"); c.set_editor_property("component_tags", [unreal.Name("Surface." + d.get("surface", "metal"))] + [unreal.Name(q) for q in d.get("tags", [])])
    if d.get("far"): c.set_editor_property("instance_end_cull_distance", int(d["far"] * 100)); c.set_editor_property("instance_start_cull_distance", int(d["far"] * 80))
    small = name.startswith(("grass", "flowers", "litter", "leaves", "shells", "towel")); wind = 2500 if small else 4500 if name.startswith(("bush", "hedge", "agave", "palm_cluster", "vine", "ivy")) else 9000 if name.startswith(("palm", "tree")) else 0
    if wind: c.set_editor_property("world_position_offset_disable_distance", wind)       # leaves far away stand still: their shadows stay in the cache
    if small: c.set_editor_property("affect_distance_field_lighting", False); c.set_editor_property("affect_dynamic_indirect_lighting", False)
    if d.get("shadow") is False or glass: c.set_editor_property("cast_shadow", False)
    return c


TRUNK = dict(palm_fan_s=(.2, 1.4), tree_poinciana=(.33, 2.2), tree_ficus=(.7, 2.4), tree_ficus_s=(.27, 2.2)); cyl = unreal.load_asset("/Engine/BasicShapes/Cylinder")      # low crowns: people and cars only touch the trunk, an unseen cylinder
errors = 0
for (cx, cy), items in sorted(cells.items()):
    a = actor(unreal.Actor, f"Props_{cx + 9:02d}_{cy + 9:02d}", folder="Props"); root = SDS.k2_gather_subobject_data_for_instance(a)[0]; tr = [[t[0], t[1], t[2] + h * t[6] / 2, 0, 0, 0, 2 * r * t[6], 2 * r * t[6], h * t[6]] for n, (r, h) in TRUNK.items() for t in items.get(n, [])] if cx < 90 else []
    if tr: c = instanced(a, root, "trunks", tr, dict(solid=True, surface="wood"), cyl, False); c.set_visibility(False); c.set_editor_property("cast_shadow", False)
    for name, ts in sorted(items.items()):
        for m, glass in ((mesh(name.split("@")[0]), False), (mesh(name.split("@")[0] + "__glass"), True)):
            if not m: continue
            try: instanced(a, root, name, ts, L["props"][name], m, glass); count += len(ts) * (not glass)
            except Exception as e:
                errors += 1
                if errors < 4: unreal.log_error(f"WORLD instances of {name}: {type(e).__name__} {e}")
log(f"props {count} instances, {sum(len(i) for i in cells.values())} components, {time.time() - t0:.1f} s"); missing and unreal.log_warning(f"WORLD missing prop meshes {missing}")
log("meshes without Nanite, apart from glass and ground:", sorted(n for n, m in mesh_.items() if m and isinstance(m, unreal.StaticMesh) and not n.endswith("__glass") and not n.startswith(("G_", "S_")) and not m.get_editor_property("nanite_settings").get_editor_property("enabled"))[:40])
# ---- wear and dirt
n = 0
for m, x, y, z, pitch, yaw, w, h, depth in L.get("decals", []):
    p = f"/Game/Sunset/Materials/MI/Decal_{m}"
    if p not in mesh_: mesh_[p] = unreal.load_asset(p) if have(p) else None
    if not mesh_[p]: continue
    wall = pitch > -45; a = eas.spawn_actor_from_class(unreal.DecalActor, V(x * 100, y * 100, z * 100), R(pitch, yaw, 90) if wall else R(pitch, yaw + 90, 0));      # the picture runs to the right along the Z axis of the decal and down along its Y axis
    a.set_folder_path("Decals"); a.set_actor_label(f"Decal_{m}_{n}"); c = a.decal; c.set_decal_material(mesh_[p]); c.set_editor_property("decal_size", V(depth * 50, h * 50, w * 50)); c.set_editor_property("fade_screen_size", .012); n += 1
log(f"decals {n}, {time.time() - t0:.1f} s")
# ---- small night lights: unseen instances with the tag NightLight, read by USunsetLamps when the game starts
if L.get("night"):
    a = actor(unreal.Actor, "NightLights", folder="Lights"); root = SDS.k2_gather_subobject_data_for_instance(a)[0]; n = 0
    for key, ts in L["night"].items():
        kind, color, lumens, radius, cone, always = key.split("|"); d = dict(solid=False, shadow=False, tags=["NightLight", "Kind=" + kind, "Color=" + color, "Lumens=" + lumens, f"Radius={float(radius) * 100:.0f}", "Cone=" + cone, "Glow=0", "AlwaysOn=" + always])
        c = instanced(a, root, "night", [[*t[:3], t[3], t[4], 0, .01, .01, .01] for t in ts], d, cube, True); c.set_visibility(False); c.set_editor_property("hidden_in_game", True); n += len(ts)
    log(f"night lights {n}")
# ---- rooms: inside, the automatic exposure may go down to the light of the lamps; outside, the sky rig keeps it near the value of the hour
def sub(a, parent, cls):
    r = SDS.add_new_subobject(unreal.AddNewSubobjectParams(parent_handle=parent, new_class=cls.static_class())); h = r[0] if isinstance(r, tuple) else r; return h, SBL.get_associated_object(SBL.get_data(h))
n = 0
for r in L.get("rooms", []):
    try:
        a = actor(unreal.Actor, f"Room_{r['name']}_{n}", (0, 0, 0), 0, "Lights"); root = SDS.k2_gather_subobject_data_for_instance(a)[0]; h, box = sub(a, root, unreal.BoxComponent); box.set_editor_property("box_extent", V(*[100 * v for v in r["half"]])); box.set_collision_enabled(unreal.CollisionEnabled.QUERY_ONLY); box.set_collision_response_to_all_channels(unreal.CollisionResponseType.ECR_IGNORE); box.set_editor_property("generate_overlap_events", False)
        g, pp = sub(a, h, unreal.PostProcessComponent); pp.set_editor_properties(dict(unbound=False, blend_radius=180.0, priority=5.0)); s = pp.get_editor_property("settings"); s.set_editor_properties(dict(override_auto_exposure_min_brightness=True, override_auto_exposure_max_brightness=True, auto_exposure_min_brightness=r["night"] - .4, auto_exposure_max_brightness=r["day"])); pp.set_editor_property("settings", s)
        a.set_actor_location_and_rotation(V(*[100 * v for v in r["p"]]), R(0, r["yaw"], 0), False, True); n += 1
        if n == 1: log("room", a.get_actor_label(), "box at", box.get_world_location(), "parent of the exposure:", pp.get_attach_parent() and pp.get_attach_parent().get_class().get_name(), "max", pp.get_editor_property("settings").get_editor_property("auto_exposure_max_brightness"))
    except Exception as e: unreal.log_error(f"WORLD room {r['name']}: {type(e).__name__} {e}"); break
log(f"rooms {n}")
# ---- start and limits
s = L["start"]; a = eas.spawn_actor_from_class(unreal.PlayerStart, V(s[0] * 100, s[1] * 100, s[2] * 100 + 95), R(0, s[3], 0)); a.set_actor_label("PlayerStart")
a = eas.spawn_actor_from_class(unreal.CameraActor, V(0, 0, 20000), R(-60, 0, 0)); a.set_actor_label("ShootCamera"); a.set_editor_property("tags", [unreal.Name("ShootCamera")])      # used by Tools/world/shoot.py
for k in range(260):                                              # somebody may play this map: Windows gives the file free only when the last of them ends
    if les.save_current_level(): log(f"map saved, {time.time() - t0:.1f} s"); break
    k % 15 == 0 and log("map is in use, trying again", k); time.sleep(2)
else: unreal.log_error("WORLD the map could not be saved")
