"""Unreal editor Python (Tools/ue.sh py Tools/vehicle/import_proto.py): the test car every model falls back to, and the car
materials and effects of the vehicle code. Writes /Game/Sunset/Vehicles/_Proto, /Game/Sunset/Vehicles/Materials and .../FX.

Materials other car models may use (all listed parameters are driven by the game):
  M_SV_Car    opaque with clear coat. Vector Paint, Tint; scalar IsPaint, Metal, Rough, Coat, LampHead, LampTail, LampTurn, LampRev (which lamp this
              material is), Head, Brake, Reverse, TurnL, TurnR, Dirt, Damage, Burn
  M_SV_Glass  translucent; Damage draws cracks
  M_SV_Siren  light bar; Siren 0..1, Tint, Phase
  MF_SV_Dents the crumple: connect WPO and Normal in any other car material and it gets the same dents"""
import os, time, unreal
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); EAL, MEL = unreal.EditorAssetLibrary, unreal.MaterialEditingLibrary; AT = unreal.AssetToolsHelpers.get_asset_tools()
V = "/Game/Sunset/Vehicles"; PROTO, MATS, FX = V + "/_Proto", V + "/Materials", V + "/FX"; MP = unreal.MaterialProperty; CT = unreal.CustomMaterialOutputType; F1, F2, F3, F4 = CT.CMOT_FLOAT1, CT.CMOT_FLOAT2, CT.CMOT_FLOAT3, CT.CMOT_FLOAT4


def save(a):
    """A running game may hold the file for a while: try again before giving up."""
    for _ in range(12):
        if EAL.save_loaded_asset(a, False): return a
        time.sleep(5)
    unreal.log_error(f"PROTO not saved: {a.get_path_name()}"); return a


def bring(file, dest):
    t = unreal.AssetImportTask(); t.filename = file; t.destination_path = dest; t.automated = t.replace_existing = True; t.save = False; AT.import_asset_tasks([t]); return [str(p) for p in t.imported_object_paths]


class G:
    """A material or material function under construction."""
    def __init__(s, path, func=False):
        d, n = path.rsplit("/", 1); s.func = func; s.path = path; s.y = 0      # an asset that exists is refilled, so that others keep their links to it
        if EAL.does_asset_exist(path): s.a = unreal.load_asset(path); (MEL.delete_all_material_expressions_in_function if func else MEL.delete_all_material_expressions)(s.a); return
        s.a = AT.create_asset(n, d, unreal.MaterialFunction if func else unreal.Material, unreal.MaterialFunctionFactoryNew() if func else unreal.MaterialFactoryNew())
    def new(s, cls, **kw):
        s.y += 120; c = getattr(unreal, "MaterialExpression" + cls); e = MEL.create_material_expression_in_function(s.a, c, -900, s.y) if s.func else MEL.create_material_expression(s.a, c, -900, s.y)
        for k, v in kw.items(): e.set_editor_property(k, v)
        return e
    def link(s, a, b, pin=""):
        a, o = a if isinstance(a, tuple) else (a, ""); assert MEL.connect_material_expressions(a, o, b, pin), (s.path, pin)
    def scalar(s, n, v=0.0): return s.new("ScalarParameter", parameter_name=n, default_value=v)
    def vector(s, n, v=(0, 0, 0, 0), **kw): return s.new("VectorParameter", parameter_name=n, default_value=unreal.LinearColor(*v), **kw)
    def custom(s, code, out, outs=None, **ins):
        e = s.new("Custom", code=code, output_type=out, description="sunset"); L = []
        for k in ins: i = unreal.CustomInput(); i.set_editor_property("input_name", k); L.append(i)
        e.set_editor_property("inputs", L); X = []
        for k, t in (outs or {}).items(): o = unreal.CustomOutput(); o.set_editor_property("output_name", k); o.set_editor_property("output_type", t); X.append(o)
        if X: e.set_editor_property("additional_outputs", X)
        for k, n in ins.items(): s.link(n, e, k)
        return e
    def inv_exposure(s):
        """So that lamps look equally bright by day and night."""
        e = s.new("EyeAdaptationInverse"); s.link(s.new("Constant3Vector", constant=unreal.LinearColor(1, 1, 1, 1)), e, "LightValueInput"); s.link(s.new("Constant", r=1.0), e, "AlphaInput"); return e
    def out(s, **props):
        for k, n in props.items():
            n, o = n if isinstance(n, tuple) else (n, ""); assert MEL.connect_material_property(n, o, getattr(MP, "MP_" + k)), (s.path, k)
    def set(s, **kw):
        for k, v in kw.items(): s.a.set_editor_property(k, v)
    def done(s, usages=()):
        if s.func: MEL.update_material_function(s.a)
        else:
            for u in usages: MEL.set_base_material_usage(s.a, u, True)
            for err in MEL.recompile_material(s.a) or []: unreal.log_error(f"{s.path}: {err}")
        return save(s.a)


def car_position(g):
    """Position in the car's own space, cm: part-local position + the part's pivot (custom primitive data 0..2)."""
    p = g.new("LocalPosition", included_offsets=unreal.PositionIncludedOffsets.EXCLUDE_OFFSETS, local_origin=unreal.LocalPositionOrigin.PRIMITIVE); q = g.vector("PartPivot", use_custom_primitive_data=True, primitive_data_index=0)
    a = g.new("Add"); g.link(p, a, "A"); g.link(q, a, "B"); return a


DENTS = 6
ARR = "float4 D[%d]={%s}; float4 R[%d]={%s};" % (DENTS, ",".join(f"D{i}" for i in range(DENTS)), DENTS, ",".join(f"R{i}" for i in range(DENTS)))
# how the sheet metal moves at point p (cm, car space): a push inwards with folds no finer than the triangles of the body
FOLD = """float n=sin(p.x*.115+p.z*.07+.4)*sin(p.y*.10+p.x*.045+1.7)*sin(p.z*.13+p.y*.06+.6), m=sin(p.x*.24+p.y*.17)*sin(p.z*.27+p.x*.11+.9); float3 o=0;
for(int i=0;i<%d;i++){ if(D[i].w<=0) continue; float3 d=p-D[i].xyz; float q=dot(d,d)/max(R[i].w*R[i].w,1); if(q>=1) continue; float k=1-q; k=k*k*(1.6-.6*k); o+=R[i].xyz*D[i].w*k*(.80+.50*n+.24*m)+float3(m,n,-abs(m))*D[i].w*.12*k; EXTRA }""" % DENTS
DENT_CODE = ARR + "float3 p=P; float c=0; " + FOLD.replace("EXTRA", "c=max(c,k*saturate(D[i].w*.14));") + " Crush=c; return o;"
# the shading follows the folds for every pixel, with fine creases on top, however coarse the mesh is
BEND_CODE = ARR + """float3 T=normalize(cross(N,abs(N.z)<.9?float3(0,0,1):float3(1,0,0))), B=cross(N,T), S[3]; const float H=1.2;
for(int s=0;s<3;s++){ float3 p=P+(s==1?T*H:s==2?B*H:float3(0,0,0)); float f=sin(p.x*.52+p.y*.31+sin(p.z*.3)*1.5)*sin(p.z*.58+p.y*.4+p.x*.2+sin(p.y*.23)*1.2); """ + FOLD.replace("EXTRA", "o+=R[i].xyz*D[i].w*.045*f*k;") + """ S[s]=o; }
float3 g=normalize(cross(T*H+S[1]-S[0],B*H+S[2]-S[0])); return dot(g,N)<0?-g:g;"""


def make_dents():
    g = G(MATS + "/MF_SV_Dents", True); P = car_position(g); vec4 = {"P": P}; VS, VT = unreal.MaterialVectorCoordTransformSource, unreal.MaterialVectorCoordTransform
    for i in range(DENTS):                         # vector parameters give rgb on the first pin: join rgb and a
        for k, v in ((f"D{i}", g.vector(f"Dent{i}")), (f"R{i}", g.vector(f"DentDir{i}", (0, 0, 0, 1)))): a = g.new("AppendVector"); g.link(v, a, "A"); g.link((v, "A"), a, "B"); vec4[k] = a
    e = g.custom(DENT_CODE, F3, {"Crush": F1}, **vec4); t = g.new("Transform", transform_source_type=VS.TRANSFORMSOURCE_LOCAL, transform_type=VT.TRANSFORM_WORLD); g.link(e, t, "")
    ln = g.new("Transform", transform_source_type=VS.TRANSFORMSOURCE_WORLD, transform_type=VT.TRANSFORM_LOCAL); g.link(g.new("VertexNormalWS"), ln, "")
    b = g.custom(BEND_CODE, F3, N=ln, **vec4); n = g.new("Transform", transform_source_type=VS.TRANSFORMSOURCE_LOCAL, transform_type=VT.TRANSFORM_WORLD); g.link(b, n, "")
    for i, (name, src) in enumerate((("WPO", t), ("Normal", n), ("Crush", (e, "Crush")), ("CarPosition", P))):
        o = g.new("FunctionOutput", output_name=name, sort_priority=i); g.link(src, o, "")
    return g.done()


def dents(g, mf):
    c = g.new("MaterialFunctionCall"); c.set_material_function(mf); return c


SURFACE = """float h=saturate(1-P.z/95); float n=sin(P.x*.9+sin(P.z*.7)*2)*sin(P.y*1.1+P.z*.8)*.5+.5; float f=frac(sin(dot(floor(P*2.2),float3(12.99,78.23,37.72)))*43758.5);
float3 c=lerp(Base,Paint,IsPaint); float r=Rough, m=Metal, k=Coat;
float s=saturate(C*1.5+Damage*.55*IsPaint-.35*n-.15*f); c=lerp(c,float3(.16,.155,.15)*(.5+.6*f),s*.75*IsPaint); r=lerp(r,.55,s); m=lerp(m,.8,s*IsPaint); k*=1-s;
float d=saturate(Dirt*(.35+.9*h)*(.6+.6*n)); c=lerp(c,float3(.17,.135,.095),d*.75); r=lerp(r,.9,d*.8); k*=1-d*.9;
float b=saturate(Burn*(1.15-.25*f)); c=lerp(c,lerp(float3(.012,.011,.010),float3(.10,.045,.02),n*n*.6),b); r=lerp(r,.92,b); m*=1-b*.6; k*=1-b;
R=r; M=m; K=k; return c;"""
LAMP = """float head=LampHead*(.06+Head*1.0), tail=LampTail*(Head*.10+Brake), turn=LampTurn*(P.y<0?TurnL:TurnR), rev=LampRev*Reverse; float k=(1-saturate(C*2.2))*(1-Burn);
return (float3(.86,.93,1)*head+float3(1,.012,.006)*tail*.9+float3(1,.30,.01)*turn*.8+float3(1,.97,.92)*rev*.5)*k*min(Power*.5*InvExp,Power*900);"""


def make_car(mf):
    g = G(MATS + "/M_SV_Car"); g.set(shading_model=unreal.MaterialShadingModel.MSM_CLEAR_COAT, tangent_space_normal=False, two_sided=True); d = dents(g, mf); P, C = (d, "CarPosition"), (d, "Crush"); burn = g.scalar("Burn")
    s = g.custom(SURFACE, F3, {"R": F1, "M": F1, "K": F1}, P=P, C=C, Base=g.vector("Tint", (.5, .5, .5, 1)), Paint=g.vector("Paint", (.4, .01, .008, 1)), IsPaint=g.scalar("IsPaint"), Rough=g.scalar("Rough", .5), Metal=g.scalar("Metal"), Coat=g.scalar("Coat"), Damage=g.scalar("Damage"), Dirt=g.scalar("Dirt"), Burn=burn)
    e = g.custom(LAMP, F3, P=P, C=C, Burn=burn, Power=g.scalar("LampPower", 14), InvExp=g.inv_exposure(), **{k: g.scalar(k) for k in ("LampHead", "LampTail", "LampTurn", "LampRev", "Head", "Brake", "Reverse", "TurnL", "TurnR")})
    g.out(BASE_COLOR=s, ROUGHNESS=(s, "R"), METALLIC=(s, "M"), CUSTOM_DATA0=(s, "K"), CUSTOM_DATA1=g.new("Constant", r=.05), EMISSIVE_COLOR=e, WORLD_POSITION_OFFSET=(d, "WPO"), NORMAL=(d, "Normal")); return g.done()


GLASS = """// cracks: edges of a voronoi pattern in car space, growing with damage
float2 u=float2(P.y+P.x*.35,P.z*1.2+P.x*.55)*.075; float2 i=floor(u), f=frac(u); float a=9,b=9;
for(int y=-1;y<=1;y++) for(int x=-1;x<=1;x++){ float2 g=float2(x,y); float2 o=frac(sin(float2(dot(i+g,float2(127.1,311.7)),dot(i+g,float2(269.5,183.3))))*43758.5); float l=length(g+o-f); if(l<a){b=a;a=l;} else if(l<b) b=l; }
float w=saturate(max(Damage-.25,0)*1.3+C*1.2); float e=(1-smoothstep(0,.035+.05*w,b-a))*w; float z=saturate(w*w*.55);
O=saturate(Opacity+e*.75+z*.45+Burn*.4); R=lerp(.04,.7,saturate(e+z)); return lerp(lerp(Tint,float3(.72,.78,.80),saturate(e+z*.6)),float3(.01,.01,.01),Burn*.8);"""


def make_glass(mf):
    g = G(MATS + "/M_SV_Glass"); g.set(blend_mode=unreal.BlendMode.BLEND_TRANSLUCENT, translucency_lighting_mode=unreal.TranslucencyLightingMode.TLM_SURFACE_PER_PIXEL_LIGHTING, tangent_space_normal=False, two_sided=False); d = dents(g, mf)
    s = g.custom(GLASS, F3, {"O": F1, "R": F1}, P=(d, "CarPosition"), C=(d, "Crush"), Tint=g.vector("Tint", (.012, .018, .022, 1)), Opacity=g.scalar("Opacity", .42), Damage=g.scalar("Damage"), Burn=g.scalar("Burn"))
    g.out(BASE_COLOR=s, OPACITY=(s, "O"), ROUGHNESS=(s, "R"), SPECULAR=g.new("Constant", r=.9), WORLD_POSITION_OFFSET=(d, "WPO"), NORMAL=(d, "Normal")); return g.done()


def make_siren():
    g = G(MATS + "/M_SV_Siren"); t = g.new("Time"); g.set(two_sided=False)
    e = g.custom("float a=frac(T*2.1+Phase+saturate(abs(P.y)/70)*.18); float f=step(a,.5)*step(.25,frac(a*6)); return Tint*(.02+Siren*f*min(Power*.5*InvExp,Power*900));", F3, T=t, P=g.new("LocalPosition"), Phase=g.scalar("Phase"), Siren=g.scalar("Siren"), Tint=g.vector("Tint", (1, .02, .02, 1)), Power=g.scalar("LampPower", 24), InvExp=g.inv_exposure())
    g.out(BASE_COLOR=g.new("VectorParameter", parameter_name="Tint", default_value=unreal.LinearColor(1, .02, .02, 1)), ROUGHNESS=g.new("Constant", r=.12), EMISSIVE_COLOR=e); return g.done()


# custom data of a puff: 0 alpha, 1-3 colour, 4 erosion, 5 heat, 6 picture cell
PUFF = """float2 u=UV; float cell=floor(D6*4+.01); u=(u+float2(fmod(cell,2),floor(cell/2)))*.5; float4 t=Tex.Sample(TexSampler,u);
float den=t.r*(.55+.75*t.g), a=smoothstep(D4*.75,D4*.75+.42,den); float3 c=D123*(.62+.5*t.b);
float h=D5*saturate(den*1.7-.18-.35*(1-t.g)); O=a*D0*lerp(1,saturate(h*2.2+.25*saturate(den*1.6-.5)),saturate(D5*1.6));
float3 f=lerp(float3(.55,.035,.004),float3(1,.30,.045),saturate(h*2)); f=lerp(f,float3(1,.72,.34),saturate(h*1.8-.8)); E=f*h*h*min(Fire*InvExp,Fire*900); return c;"""


def make_fx():
    I = unreal.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES; tex = {}
    for n in ("T_Puff", "T_Skid"):
        bring(f"{ROOT}/SourceArt/Vehicle/{n}.png", FX); t = unreal.load_asset(f"{FX}/{n}"); t.set_editor_property("srgb", False); t.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_MASKS); save(t); tex[n] = t
    pid = lambda g, i, v=0.0: g.new("PerInstanceCustomData", data_index=i, const_default_value=v)
    g = G(FX + "/M_SV_Puff"); g.set(blend_mode=unreal.BlendMode.BLEND_TRANSLUCENT, translucency_lighting_mode=unreal.TranslucencyLightingMode.TLM_VOLUMETRIC_NON_DIRECTIONAL, two_sided=True); to = g.new("TextureObject", texture=tex["T_Puff"], sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_MASKS)
    col = g.custom("return float3(A,B,C);", F3, A=pid(g, 1, .7), B=pid(g, 2, .7), C=pid(g, 3, .7))
    e = g.custom(PUFF, F3, {"O": F1, "E": F3}, UV=g.new("TextureCoordinate"), Tex=to, D0=pid(g, 0, 1), D123=col, D4=pid(g, 4), D5=pid(g, 5), D6=pid(g, 6), Fire=g.scalar("Fire", 9), InvExp=g.inv_exposure())
    f = g.new("DepthFade", fade_distance_default=45.0); g.link((e, "O"), f, "InOpacity" if False else "Opacity"); g.out(BASE_COLOR=e, OPACITY=f, EMISSIVE_COLOR=(e, "E"), ROUGHNESS=g.new("Constant", r=1.0)); g.done([I])
    g = G(FX + "/M_SV_Spark"); g.set(blend_mode=unreal.BlendMode.BLEND_ADDITIVE, shading_model=unreal.MaterialShadingModel.MSM_UNLIT, two_sided=True)
    g.out(EMISSIVE_COLOR=g.custom("float2 p=abs(UV*2-1); return float3(1,.45,.12)*A*min(P*InvExp,P*900)*pow(saturate(1-p.x),2)*saturate(1-p.y*p.y);", F3, UV=g.new("TextureCoordinate"), A=pid(g, 0, 1), P=g.scalar("Power", 18), InvExp=g.inv_exposure())); g.done([I])
    g = G(FX + "/M_SV_Chip"); g.set(two_sided=True); g.out(BASE_COLOR=g.custom("return float3(A,B,C);", F3, A=pid(g, 1, .5), B=pid(g, 2, .5), C=pid(g, 3, .5)), ROUGHNESS=g.new("Constant", r=.2)); g.done([I])
    # custom data of a skid piece: 0 birth time, 1 strength at the start, 2 strength at the end, 3 surface (0 rubber, 1 sand, 2 grass)
    g = G(FX + "/M_SV_Skid"); g.set(material_domain=unreal.MaterialDomain.MD_DEFERRED_DECAL, blend_mode=unreal.BlendMode.BLEND_TRANSLUCENT); to = g.new("TextureObject", texture=tex["T_Skid"], sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_MASKS)
    e = g.custom("float s=Tex.Sample(TexSampler,float2(UV.x,W.x*.004+W.y*.0031)).r; float k=lerp(D1,D2,UV.y); float age=T-D0; O=saturate(s*1.5*k)*saturate((Life-age)/(Life*.25))*.88; return D3<.5?float3(.012,.012,.013):(D3<1.5?float3(.22,.16,.10):float3(.06,.045,.025));", F3, {"O": F1}, UV=g.new("TextureCoordinate"), W=g.new("WorldPosition"), Tex=to, T=g.new("Time"), D0=pid(g, 0), D1=pid(g, 1, 1), D2=pid(g, 2, 1), D3=pid(g, 3), Life=g.scalar("Life", 75))
    g.out(BASE_COLOR=e, OPACITY=(e, "O"), ROUGHNESS=g.new("Constant", r=.75)); g.done([I])


def instance(name, parent, scal=None, vec=None):
    p = f"{PROTO}/{name}"
    if EAL.does_asset_exist(p): EAL.delete_asset(p)
    m = AT.create_asset(name, PROTO, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew()); MEL.set_material_instance_parent(m, parent)
    for k, v in (scal or {}).items(): MEL.set_material_instance_scalar_parameter_value(m, k, v)
    for k, v in (vec or {}).items(): MEL.set_material_instance_vector_parameter_value(m, k, unreal.LinearColor(*v, 1))
    MEL.update_material_instance(m); save(m); return m


def main():
    import sys
    if "fx" in sys.argv: make_fx(); unreal.log("PROTO only effects"); return      # Tools/ue.sh pygpu Tools/vehicle/import_proto.py fx
    for d in (PROTO, MATS, FX): EAL.make_directory(d)
    mf = make_dents(); car, glass, siren = make_car(mf), make_glass(mf), make_siren(); make_fx()
    I = {"M_Boya_Kirmizi": instance("MI_Paint", car, {"IsPaint": 1, "Rough": .30, "Metal": .35, "Coat": 1}), "M_Plastik_Siyah": instance("MI_Plastic", car, {"Rough": .5}, {"Tint": (.012, .012, .013)}), "M_Cam": instance("MI_Glass", glass),
         "M_Koltuk": instance("MI_Seat", car, {"Rough": .75}, {"Tint": (.06, .052, .046)}), "M_Krom": instance("MI_Chrome", car, {"Rough": .12, "Metal": 1}, {"Tint": (.8, .81, .83)}), "M_Jant": instance("MI_Rim", car, {"Rough": .27, "Metal": 1}, {"Tint": (.46, .47, .5)}),
         "M_Far": instance("MI_LampHead", car, {"Rough": .1, "LampHead": 1}, {"Tint": (.8, .82, .85)}), "M_Stop": instance("MI_LampTail", car, {"Rough": .15, "LampTail": 1}, {"Tint": (.35, .004, .004)}), "M_Sinyal": instance("MI_LampTurn", car, {"Rough": .2, "LampTurn": 1}, {"Tint": (.7, .22, .01)}),
         "M_Plaka": instance("MI_Plate", car, {"Rough": .42}, {"Tint": (.82, .82, .8)}), "M_Lastik": instance("MI_Tyre", car, {"Rough": .88}, {"Tint": (.018, .018, .019)}), "M_Fren_Diski": instance("MI_Disc", car, {"Rough": .38, "Metal": 1}, {"Tint": (.3, .3, .31)}), "M_Kaliper_Sari": instance("MI_Caliper", car, {"Rough": .35}, {"Tint": (.85, .52, .02)}),
         "M_SirenRed": instance("MI_SirenRed", siren, {"Phase": 0}, {"Tint": (1, .015, .01)}), "M_SirenBlue": instance("MI_SirenBlue", siren, {"Phase": .5}, {"Tint": (.01, .06, 1)}), "M_SirenWhite": instance("MI_SirenWhite", siren, {"Phase": .25, "LampPower": 10}, {"Tint": (.9, .95, 1)}),
         "M_TaxiSign": instance("MI_TaxiSign", car, {"Rough": .3, "LampHead": 1, "LampPower": 5}, {"Tint": (.95, .62, .06)})}
    got = [unreal.load_asset(p) for p in bring(ROOT + "/SourceArt/Models/_proto/proto_parts.glb", PROTO + "/_Import")]
    got = got if any(isinstance(m, unreal.StaticMesh) for m in got) else [unreal.load_asset(p) for p in EAL.list_assets(PROTO + "/_Import", recursive=True)]
    meshes = [m for m in got if isinstance(m, unreal.StaticMesh)]; assert meshes, "nothing imported"; sub = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
    for m in meshes:
        n = m.get_name(); dst = f"{PROTO}/{n}"
        if EAL.does_asset_exist(dst): EAL.delete_asset(dst)
        sm = m.get_editor_property("static_materials"); [s.set_editor_property("material_interface", I[str(s.get_editor_property("material_slot_name"))]) for s in sm if str(s.get_editor_property("material_slot_name")) in I]; m.set_editor_property("static_materials", sm)
        unknown = [str(s.get_editor_property("material_slot_name")) for s in sm if str(s.get_editor_property("material_slot_name")) not in I]
        if unknown: unreal.log_warning(f"{n}: unknown slots {unknown}")
        ns = m.get_editor_property("nanite_settings"); ns.enabled = False; m.set_editor_property("nanite_settings", ns)
        EAL.rename_asset(m.get_path_name().split(".")[0], dst); a = unreal.load_asset(dst); save(a); b = a.get_bounding_box(); unreal.log(f"PROTO {n}: {b.min.to_tuple()} .. {b.max.to_tuple()} slots {len(sm)}")
    EAL.delete_directory(PROTO + "/_Import"); unreal.log("PROTO hazir")


main()
