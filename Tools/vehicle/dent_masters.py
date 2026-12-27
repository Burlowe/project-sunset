"""Unreal editor Python (Tools/ue.sh pygpu Tools/vehicle/dent_masters.py): copies the art team's car masters to /Game/Sunset/Vehicles/Materials/<Master>_Dents
and adds the crumple of MF_SV_Dents to them. The game changes a car to these copies when it is hit. Run again whenever the art masters change (after Tools/vehicle/import_proto.py)."""
import time, unreal
EAL, MEL, MP = unreal.EditorAssetLibrary, unreal.MaterialEditingLibrary, unreal.MaterialProperty; OUT = "/Game/Sunset/Vehicles/Materials"; F = unreal.load_asset(OUT + "/MF_SV_Dents"); assert F, "run import_proto.py first"
for name in ("M_CarPaint", "M_CarPart", "M_CarLight"):
    src, dst = f"/Game/Sunset/Materials/{name}", f"{OUT}/{name}_Dents"
    if not EAL.does_asset_exist(src): unreal.log_warning(f"DENTS {src} missing"); continue
    for _ in range(15):                          # a running game may hold the old file for a while
        if not EAL.does_asset_exist(dst) or EAL.delete_asset(dst): break
        time.sleep(5)
    m = EAL.duplicate_asset(src, dst); assert m, dst + " is in use"; new = lambda c, **k: [e := MEL.create_material_expression(m, getattr(unreal, "MaterialExpression" + c), 600, 400), [e.set_editor_property(a, b) for a, b in k.items()]][0]
    link = lambda a, o, b, p: MEL.connect_material_expressions(a, o, b, p) or unreal.log_error(f"DENTS {name}: {o} -> {p}"); d = new("MaterialFunctionCall"); d.set_material_function(F)

    def mix(prop, code, out, **more):
        """Puts a small piece of HLSL between what feeds a material input now (A) and the input."""
        old = MEL.get_material_property_input_node(m, prop); pin = MEL.get_material_property_input_node_output_name(m, prop) if old else ""; ins = {"C": (d, "Crush"), **more}
        if old: ins["A"] = (old, pin)
        e = new("Custom", code=code if old else code.replace("A", "float3(0,0,1)"), output_type=out); L = []
        for k in ins: i = unreal.CustomInput(); i.set_editor_property("input_name", k); L.append(i)
        e.set_editor_property("inputs", L); [link(n, o, e, k) for k, (n, o) in ins.items()]; assert MEL.connect_material_property(e, "", prop), (name, prop)
    T = unreal.CustomMaterialOutputType; ts = new("Transform", transform_source_type=unreal.MaterialVectorCoordTransformSource.TRANSFORMSOURCE_WORLD, transform_type=unreal.MaterialVectorCoordTransform.TRANSFORM_TANGENT); link(d, "Normal", ts, "")
    if m.get_editor_property("tangent_space_normal"): mix(MP.MP_NORMAL, "float3 a=A; return normalize(float3(a.xy+D.xy*1.15,max(.15,a.z*D.z)));", T.CMOT_FLOAT3, D=(ts, ""))
    if name == "M_CarLight": mix(MP.MP_EMISSIVE_COLOR, "return A*(1-saturate(C*2.2));", T.CMOT_FLOAT3)
    if name == "M_CarPaint": mix(MP.MP_BASE_COLOR, "return lerp(A,float3(.17,.165,.16),saturate(C*1.6-.75)*.55);", T.CMOT_FLOAT3); mix(MP.MP_ROUGHNESS, "return lerp(A,.55,saturate(C*1.4)*.7);", T.CMOT_FLOAT1); mix(MP.MP_CUSTOM_DATA0, "return A*(1-saturate(C*1.3)*.8);", T.CMOT_FLOAT1)
    if MEL.get_material_property_input_node(m, MP.MP_WORLD_POSITION_OFFSET): unreal.log_warning(f"DENTS {name} already moves its vertices; dents replace that")
    assert MEL.connect_material_property(d, "WPO", MP.MP_WORLD_POSITION_OFFSET); err = MEL.recompile_material(m); [unreal.log_error(f"DENTS {name}: {x}") for x in (err or [])]; ok = any(EAL.save_loaded_asset(m, False) or time.sleep(5) for _ in range(15)); ok or unreal.log_error(f"DENTS {dst} not saved, a running game holds it"); unreal.log(f"DENTS {dst} {'ok' if not err else 'ERRORS'}")
