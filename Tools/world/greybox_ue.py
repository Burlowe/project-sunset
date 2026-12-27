"""Unreal editor Python: imports the grey city and builds the maps Greybox and TestMap."""
import os, unreal
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem); eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem); EAL = unreal.EditorAssetLibrary
D = "/Game/Sunset/Greybox"


def fresh(path):
    if EAL.does_asset_exist(path): les.new_level("/Engine/Maps/Entry") if False else None; EAL.delete_asset(path)
    assert les.new_level(path), path


def light():
    s = eas.spawn_actor_from_class(unreal.DirectionalLight, unreal.Vector(0, 0, 5000), unreal.Rotator(roll=0, pitch=-35, yaw=60)); s.light_component.set_editor_property("atmosphere_sun_light", True); s.root_component.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE)
    eas.spawn_actor_from_class(unreal.SkyAtmosphere, unreal.Vector()); k = eas.spawn_actor_from_class(unreal.SkyLight, unreal.Vector(0, 0, 3000)); k.light_component.set_editor_property("real_time_capture", True); k.root_component.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE)
    eas.spawn_actor_from_class(unreal.ExponentialHeightFog, unreal.Vector(0, 0, 0))


def mesh(asset, loc=(0, 0, 0), rot=(0, 0, 0), scale=(1, 1, 1), label=None):
    a = eas.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(*loc), unreal.Rotator(roll=rot[0], pitch=rot[1], yaw=rot[2])); a.static_mesh_component.set_static_mesh(asset); a.set_actor_scale3d(unreal.Vector(*scale)); label and a.set_actor_label(label); return a


t = unreal.AssetImportTask(); t.filename = ROOT + "/SourceArt/City/greybox.glb"; t.destination_path = D; t.automated = t.save = t.replace_existing = True; unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([t])
meshes = [unreal.load_asset(p) for p in EAL.list_assets(D, recursive=True)]; meshes = [m for m in meshes if isinstance(m, unreal.StaticMesh)]
for m in meshes:
    b = m.get_editor_property("body_setup"); b.set_editor_property("collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE); EAL.save_loaded_asset(m)
fresh("/Game/Maps/Greybox"); light(); [mesh(m, label=m.get_name()) for m in meshes]; les.save_current_level()
cube, plane = unreal.load_asset("/Engine/BasicShapes/Cube"), unreal.load_asset("/Engine/BasicShapes/Plane")
fresh("/Game/Maps/TestMap"); light(); mesh(plane, scale=(800, 800, 1), label="Ground")
eas.spawn_actor_from_class(unreal.PlayerStart, unreal.Vector(0, 0, 100))
for i, h in enumerate((40, 90, 140, 200)): mesh(cube, (600, -900 + i * 500, h / 2), scale=(2, 3, h / 100), label=f"Engel_{h}")       # vault and climb heights
for i in range(6): mesh(cube, (-600 - i * 35, 0, 7.5 + i * 15), scale=(.35, 4, .15), label=f"Basamak_{i}")
mesh(cube, (3000, 0, 60), (0, 14, 0), (10, 6, .2), "Rampa"); mesh(cube, (0, 6000, 200), scale=(60, 1, 4), label="Duvar")
for i in range(12): mesh(cube, (-4000 + i * 700, 3000 + 350 * (i % 2), 6), scale=(1.5, 3, .12), label=f"Tumsek_{i}")
les.save_current_level(); unreal.log(f"GREYBOX hazir: {[m.get_name() for m in meshes]}")
