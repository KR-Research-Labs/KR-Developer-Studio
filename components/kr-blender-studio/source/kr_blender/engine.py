"""Blender 4.3+ scene operations. All inputs are validated by schema."""
import bpy,bmesh,json,math,random
from mathutils import Vector
from pathlib import Path
from .schema import reg,validate

def get(n,t=None):
    o=bpy.data.objects.get(n)
    if o is None or (t and o.type!=t): raise ValueError(f"Object {n!r} missing or wrong type")
    return o
def unique(n):
    if bpy.data.objects.get(n): raise ValueError(f"Object already exists: {n}")
def active(o):
    bpy.ops.object.select_all(action="DESELECT")
    o.select_set(True); bpy.context.view_layer.objects.active=o
def mesh(n,v,f):
    unique(n); m=bpy.data.meshes.new(n); m.from_pydata(v,[],f)
    if m.validate(verbose=False): raise ValueError("Invalid mesh data")
    m.update(); o=bpy.data.objects.new(n,m); bpy.context.scene.collection.objects.link(o); return o
def import_asset(a):
    raw=Path(a["path"])
    if not raw.is_absolute(): raise ValueError("Import path must be absolute")
    if raw.is_symlink(): raise ValueError("Import symlinks are not supported")
    source=raw.resolve()
    if not source.is_file(): raise ValueError(f"Import file missing: {source}")
    suffix=source.suffix.lower()
    if suffix not in (".obj",".glb",".gltf"): raise ValueError("Supported import formats: OBJ, GLB, glTF")
    before={o.as_pointer() for o in bpy.context.scene.objects}
    if suffix==".obj": bpy.ops.wm.obj_import(filepath=str(source))
    else: bpy.ops.import_scene.gltf(filepath=str(source))
    imported=[o for o in bpy.context.scene.objects if o.as_pointer() not in before]
    if not imported: raise RuntimeError("Import created no scene objects")
    return {"source":str(source),"format":suffix[1:],"objects":[{"name":o.name,"type":o.type,**({"vertices":len(o.data.vertices),"faces":len(o.data.polygons)} if o.type=="MESH" else {}),**({"bones":len(o.data.bones)} if o.type=="ARMATURE" else {})} for o in imported]}
def texture_directory(raw):
    p=Path(raw)
    if not p.is_absolute(): raise ValueError("Texture directory must be absolute")
    if p.is_symlink(): raise ValueError("Texture directory symlinks are not supported")
    p=p.resolve()
    if not p.is_dir(): raise ValueError(f"Texture directory missing: {p}")
    return p
def import_pbr_textures(a):
    o=get(a["object"],"MESH"); directory=texture_directory(a["directory"])
    aliases={"base_color":("basecolor","base_color","albedo","diffuse","color"),"normal":("normal","nrm"),"roughness":("roughness","rough"),"metallic":("metallic","metalness"),"ao":("ambientocclusion","ambient_occlusion","occlusion","_ao"),"emission":("emission","emissive")}
    files=[p for p in directory.iterdir() if p.is_file() and p.suffix.lower() in {".png",".jpg",".jpeg",".tga",".bmp",".webp",".exr"}]
    found={}
    for kind,words in aliases.items():
        found[kind]=next((p for p in files if any(word in p.stem.lower() for word in words)),None)
    if not found["base_color"]: raise ValueError("No base-color PBR texture found in directory")
    m=bpy.data.materials.get(a.get("material",f"{o.name}_PBR")) or bpy.data.materials.new(a.get("material",f"{o.name}_PBR"))
    m.use_nodes=True; nodes=m.node_tree.nodes; links=m.node_tree.links; nodes.clear()
    out=nodes.new("ShaderNodeOutputMaterial"); bsdf=nodes.new("ShaderNodeBsdfPrincipled"); links.new(bsdf.outputs["BSDF"],out.inputs["Surface"])
    socket={"base_color":"Base Color","roughness":"Roughness","metallic":"Metallic","emission":"Emission Color"}
    loaded=[]
    for kind,path in found.items():
        if not path: continue
        image=bpy.data.images.load(str(path),check_existing=True); tex=nodes.new("ShaderNodeTexImage"); tex.image=image; tex.label=kind
        if kind not in ("base_color","emission"): image.colorspace_settings.name="Non-Color"
        if kind=="normal":
            normal=nodes.new("ShaderNodeNormalMap"); links.new(tex.outputs["Color"],normal.inputs["Color"]); links.new(normal.outputs["Normal"],bsdf.inputs["Normal"])
        elif kind=="ao":
            # AO stays available in the material; multiplying it into albedo is intentionally left to authoring tools.
            tex.name="AO texture"
        else: links.new(tex.outputs["Color"],bsdf.inputs[socket[kind]])
        loaded.append({"kind":kind,"path":str(path)})
    o.data.materials.clear(); o.data.materials.append(m)
    return {"object":o.name,"material":m.name,"textures":loaded}
def normalize_asset(a):
    targets=[get(a["object"],"MESH")] if "object" in a else [o for o in bpy.context.scene.objects if o.type=="MESH"]
    if not targets: raise ValueError("No mesh assets to normalize")
    factor=a.get("unit_scale",1.0); centered=a.get("center",True); result=[]
    for o in targets:
        if centered:
            active(o); bpy.ops.object.origin_set(type="ORIGIN_GEOMETRY",center="BOUNDS"); o.location=(0,0,0)
        o.scale=tuple(x*factor for x in o.scale); active(o); bpy.ops.object.transform_apply(location=False,rotation=True,scale=True)
        result.append({"object":o.name,"dimensions":list(o.dimensions),"location":list(o.location)})
    return {"normalized":result,"unit_scale":factor,"centered":centered}
def ensure_uv(a):
    o=get(a["object"],"MESH"); active(o)
    bpy.ops.object.mode_set(mode="EDIT")
    try:
        bpy.ops.mesh.select_all(action="SELECT")
        if a.get("mode","smart_project")=="smart_project": bpy.ops.uv.smart_project(island_margin=.03)
        else: bpy.ops.uv.lightmap_pack(PREF_NEW_UVLAYER=not bool(o.data.uv_layers),PREF_MARGIN_DIV=.1)
    finally: bpy.ops.object.mode_set(mode="OBJECT")
    if not o.data.uv_layers: raise RuntimeError("UV creation failed")
    return {"object":o.name,"uv_layers":[u.name for u in o.data.uv_layers],"active":o.data.uv_layers.active.name}
def triangles(o): return sum(max(0,len(p.vertices)-2) for p in o.data.polygons)
def generate_lod(a):
    source=get(a["object"],"MESH"); levels=a.get("levels",2); ratio=a.get("ratio",.5); made=[]
    collection=source.users_collection[0] if source.users_collection else bpy.context.scene.collection
    for level in range(1,levels+1):
        copy=source.copy(); copy.data=source.data.copy(); copy.name=f"{source.name}_LOD{level}"; collection.objects.link(copy)
        modifier=copy.modifiers.new("KR LOD Decimate","DECIMATE"); modifier.ratio=ratio**level; active(copy); bpy.ops.object.modifier_apply(modifier=modifier.name)
        made.append({"object":copy.name,"level":level,"triangles":triangles(copy),"ratio":ratio**level})
    return {"source":source.name,"source_triangles":triangles(source),"lods":made}
def bake_texture(a,out):
    o=get(a["object"],"MESH")
    if not o.data.uv_layers: raise ValueError("Bake requires a UV layer; call ensure_uv first")
    if not o.data.materials: o.data.materials.append(material(f"{o.name}_BakeMaterial",[.8,.8,.8,1]))
    image=bpy.data.images.new(f"{o.name}_{a['kind']}_bake",width=a.get("resolution",1024),height=a.get("resolution",1024),alpha=False)
    for m in o.data.materials:
        if not m: continue
        m.use_nodes=True; node=m.node_tree.nodes.new("ShaderNodeTexImage"); node.image=image; m.node_tree.nodes.active=node
    active(o); bpy.context.scene.render.engine="CYCLES"; bpy.context.scene.cycles.device="CPU"; bpy.context.scene.cycles.samples=8
    kind={"diffuse":"DIFFUSE","normal":"NORMAL","ao":"AO","combined":"COMBINED"}[a["kind"]]
    bpy.ops.object.bake(type=kind)
    path=out/f"{o.name}_{a['kind']}_bake.png"; image.filepath_raw=str(path); image.file_format="PNG"; image.save()
    if not path.is_file(): raise RuntimeError("Bake did not create an image")
    return {"object":o.name,"kind":a["kind"],"image":str(path),"resolution":image.size[:],"bytes":path.stat().st_size}
def retarget_animation(a):
    source=get(a["source_armature"],"ARMATURE"); target=get(a["target_armature"],"ARMATURE"); sc=bpy.context.scene
    pairs=a.get("bone_map") or [{"source":b.name,"target":b.name} for b in source.pose.bones if b.name in target.pose.bones]
    if not pairs: raise ValueError("No compatible bones; supply bone_map")
    start=a.get("start",sc.frame_start); end=a.get("end",sc.frame_end); step=a.get("step",1)
    if end<start: raise ValueError("end must be at least start")
    copied=[]
    for pair in pairs:
        if pair["source"] not in source.pose.bones or pair["target"] not in target.pose.bones: raise ValueError("bone_map contains an unknown bone")
        copied.append(pair)
    for frame in range(start,end+1,step):
        sc.frame_set(frame)
        for pair in copied:
            src=source.pose.bones[pair["source"]]; dst=target.pose.bones[pair["target"]]
            dst.rotation_mode="QUATERNION"; dst.location=src.location.copy(); dst.rotation_quaternion=src.rotation_quaternion.copy(); dst.scale=src.scale.copy()
            for path in ("location","rotation_quaternion","scale"): dst.keyframe_insert(data_path=path,frame=frame)
    return {"source":source.name,"target":target.name,"bones":copied,"frames":[start,end],"step":step}
POSE_KEY="kr_pose_library"
def pose_library(o):
    try: return json.loads(o.get(POSE_KEY,"{}"))
    except (TypeError,json.JSONDecodeError): return {}
def save_pose(a):
    o=get(a["armature"],"ARMATURE"); library=pose_library(o); snapshot={}
    for bone in o.pose.bones:
        snapshot[bone.name]={"location":list(bone.location),"rotation_mode":bone.rotation_mode,"rotation_quaternion":list(bone.rotation_quaternion),"rotation_euler":list(bone.rotation_euler),"scale":list(bone.scale)}
    library[a["pose"]]=snapshot; o[POSE_KEY]=json.dumps(library,sort_keys=True)
    return {"armature":o.name,"pose":a["pose"],"bones":len(snapshot),"poses":sorted(library)}
def apply_pose(a):
    o=get(a["armature"],"ARMATURE"); pose=pose_library(o).get(a["pose"])
    if pose is None: raise ValueError("Stored pose missing")
    for name,value in pose.items():
        bone=o.pose.bones.get(name)
        if not bone: continue
        bone.location=value["location"]; bone.rotation_mode=value["rotation_mode"]; bone.rotation_quaternion=value["rotation_quaternion"]; bone.rotation_euler=value["rotation_euler"]; bone.scale=value["scale"]
        if "frame" in a:
            for path in ("location","rotation_quaternion" if bone.rotation_mode=="QUATERNION" else "rotation_euler","scale"): bone.keyframe_insert(data_path=path,frame=a["frame"])
    return {"armature":o.name,"pose":a["pose"],"keyframed":a.get("frame")}
def list_poses(a):
    o=get(a["armature"],"ARMATURE"); library=pose_library(o)
    return {"armature":o.name,"poses":[{"name":name,"bones":len(data)} for name,data in sorted(library.items())]}
def inspect_asset(a):
    o=get(a["object"]); base={"object":o.name,"type":o.type,"location":list(o.location),"rotation":list(o.rotation_euler),"scale":list(o.scale),"parent":o.parent.name if o.parent else None,"modifiers":[m.type for m in o.modifiers]}
    if o.type=="MESH":
        base.update({"vertices":len(o.data.vertices),"faces":len(o.data.polygons),"triangles":triangles(o),"uv_layers":[u.name for u in o.data.uv_layers],"materials":[m.name for m in o.data.materials if m],"quality":quality(o)})
    elif o.type=="ARMATURE":
        action=o.animation_data.action.name if o.animation_data and o.animation_data.action else None
        base.update({"bones":[b.name for b in o.data.bones],"action":action,"poses":list_poses({"armature":o.name})["poses"]})
    return base
def quality_audit(a):
    budget={"mobile":30000,"desktop":150000,"cinematic":1000000}[a.get("profile","desktop")]
    objects=[get(a["object"],"MESH")] if "object" in a else [o for o in bpy.context.scene.objects if o.type=="MESH"]
    reports=[]; issues=[]; total=0
    for o in objects:
        q=quality(o); tri=triangles(o); total+=tri; local=[]
        if q["nonmanifold_edges_excluding_boundary"] or q["degenerate_faces"]: local.append("invalid_topology")
        if not o.data.uv_layers: local.append("missing_uv")
        if not o.data.materials: local.append("missing_material")
        if o.parent and o.parent.type=="ARMATURE" and q["weighted_vertices"]<q["vertices"]: local.append("incomplete_weights")
        reports.append({"object":o.name,"triangles":tri,"quality":q,"issues":local}); issues += [{"object":o.name,"issue":x} for x in local]
    if total>budget: issues.append({"object":"scene","issue":"triangle_budget_exceeded"})
    return {"profile":a.get("profile","desktop"),"triangle_budget":budget,"triangles":total,"objects":reports,"issues":issues,"passed":not any(x["issue"] in {"invalid_topology","triangle_budget_exceeded"} for x in issues)}
def transform(o,a):
    for k in ("location","scale"):
        if k in a: setattr(o,k,a[k])
    if "rotation" in a: o.rotation_euler=[math.radians(x) for x in a["rotation"]]
def material(n,color,metallic=0,roughness=.45,texture="solid"):
    m=bpy.data.materials.new(n); m.diffuse_color=color; m.use_nodes=True
    p=m.node_tree.nodes.get("Principled BSDF")
    p.inputs["Base Color"].default_value=color; p.inputs["Metallic"].default_value=metallic; p.inputs["Roughness"].default_value=roughness
    if texture!="solid":
        nd=m.node_tree.nodes.new("ShaderNodeTexNoise" if texture=="noise" else "ShaderNodeTexChecker")
        ramp=m.node_tree.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].color=tuple(x*.25 for x in color[:3])+(color[3],)
        ramp.color_ramp.elements[1].color=color
        m.node_tree.links.new(nd.outputs["Fac"],ramp.inputs["Fac"])
        m.node_tree.links.new(ramp.outputs["Color"],p.inputs["Base Color"])
    return m
def armature(n,bones):
    unique(n)
    data=bpy.data.armatures.new(n); o=bpy.data.objects.new(n,data); bpy.context.scene.collection.objects.link(o)
    active(o); bpy.ops.object.mode_set(mode="EDIT")
    try:
        for b in bones:
            if b["name"] in data.edit_bones or (Vector(b["head"])-Vector(b["tail"])).length<1e-5: raise ValueError("Invalid bone")
            e=data.edit_bones.new(b["name"]); e.head=b["head"]; e.tail=b["tail"]
            if "parent" in b:
                p=data.edit_bones.get(b["parent"])
                if p is None or p==e: raise ValueError("Invalid parent")
                e.parent=p
    finally: bpy.ops.object.mode_set(mode="OBJECT")
    o.show_in_front=True; return o
def character(a):
    n=a["name"]; h=a.get("height",1.8); unique(n); unique(n+"_Rig")
    def point(p): return tuple(x*h for x in p)
    specs=[("pelvis",(0,0,.46),(0,0,.55),None,(.15,.095,.105)),
           ("spine",(0,0,.55),(0,0,.78),"pelvis",(.16,.095,.155)),
           ("head",(0,0,.78),(0,0,.99),"spine",(.105,.09,.115))]
    for side,sign in (("L",1),("R",-1)):
        specs += [(f"upper_arm.{side}",(.13*sign,0,.74),(.27*sign,0,.60),"spine",(.06,.06,.12)),
                  (f"forearm.{side}",(.27*sign,0,.60),(.37*sign,0,.46),f"upper_arm.{side}",(.05,.05,.10)),
                  (f"thigh.{side}",(.09*sign,0,.49),(.095*sign,0,.25),"pelvis",(.075,.075,.15)),
                  (f"shin.{side}",(.095*sign,0,.25),(.095*sign,0,.065),f"thigh.{side}",(.055,.055,.11)),
                  (f"foot.{side}",(.095*sign,0,.065),(.095*sign,-.10,.035),f"shin.{side}",(.06,.09,.05))]
    bones=[dict(name=b,head=point(p),tail=point(q),**({"parent":parent} if parent else {})) for b,p,q,parent,_ in specs]
    rig=armature(n+"_Rig",bones); pieces=[]
    mat=material(n+"_Surface",a.get("color",[.22,.44,.65,1]))
    for b,p,q,_,radius in specs:
        center=(Vector(point(p))+Vector(point(q)))*.5
        bpy.ops.mesh.primitive_uv_sphere_add(segments=16,ring_count=12,location=center)
        o=bpy.context.object; o.scale=point(radius)
        o.rotation_euler=(Vector(point(q))-Vector(point(p))).to_track_quat("Z","Y").to_euler()
        bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
        o.vertex_groups.new(name=b).add(list(range(len(o.data.vertices))),1.0,"REPLACE")
        o.data.materials.append(mat)
        for poly in o.data.polygons: poly.use_smooth=True
        pieces.append(o)
    bpy.ops.object.select_all(action="DESELECT")
    for o in pieces: o.select_set(True)
    bpy.context.view_layer.objects.active=pieces[0]; bpy.ops.object.join()
    o=bpy.context.object; o.name=n; bpy.ops.object.transform_apply(location=True,rotation=True,scale=True)
    mod=o.modifiers.new("KR Skin","ARMATURE"); mod.object=rig; o.parent=rig
    return {"mesh":o.name,"armature":rig.name,"bones":len(bones),"style":"segmented stylized humanoid"}
def bounds():
    pts=[o.matrix_world@Vector(c) for o in bpy.context.scene.objects if o.type=="MESH" for c in o.bound_box]
    if not pts: return Vector((0,0,0)),2
    low=Vector(tuple(min(p[i] for p in pts) for i in range(3))); high=Vector(tuple(max(p[i] for p in pts) for i in range(3)))
    return (low+high)*.5,max((high-low).length, .2)
def aim(o,target): o.rotation_euler=(Vector(target)-o.location).to_track_quat("-Z","Y").to_euler()
STUDIO_PRESETS={
    "germany":{"label":"Bauhaus geometry","palette":[(.08,.09,.11,1),(.82,.12,.08,1),(.95,.75,.08,1)],"note":"clean geometric planes, restrained industrial presentation"},
    "japan":{"label":"Minimal wood and paper","palette":[(.11,.07,.04,1),(.82,.72,.52,1),(.66,.09,.05,1)],"note":"calm framed panels and warm paper-like planes"},
    "egypt":{"label":"Sandstone portal","palette":[(.43,.23,.09,1),(.82,.57,.23,1),(.08,.28,.30,1)],"note":"abstract sandstone columns and a monumental sun-disc backdrop"},
    "brazil":{"label":"Tropical modernism","palette":[(.04,.25,.16,1),(.06,.48,.42,1),(.93,.31,.16,1)],"note":"curved color planes and botanical abstract forms"},
    "india":{"label":"Jewel-toned arch","palette":[(.18,.04,.22,1),(.84,.34,.08,1),(.05,.42,.37,1)],"note":"abstract layered arch and jewel-color illumination"},
    "norway":{"label":"Nordic slate gallery","palette":[(.12,.18,.23,1),(.52,.67,.72,1),(.82,.86,.84,1)],"note":"cool slate planes, pale light and vertical fjord-like forms"},
    "mexico":{"label":"Terracotta courtyard","palette":[(.48,.12,.06,1),(.87,.35,.08,1),(.04,.38,.48,1)],"note":"warm stepped walls and lively geometric color tiles"},
    "morocco":{"label":"Mosaic arch gallery","palette":[(.05,.25,.31,1),(.75,.49,.12,1),(.72,.12,.18,1)],"note":"layered horseshoe-inspired arches and geometric mosaic planes"}}
def studio_bounds(character):
    if character:
        o=get(character); points=[o.matrix_world@Vector(c) for c in o.bound_box]
        low=Vector(tuple(min(p[i] for p in points) for i in range(3))); high=Vector(tuple(max(p[i] for p in points) for i in range(3)))
        return (low+high)*.5,max((high-low).length,.8)
    return bounds()
def studio_material(country,index,color,genre):
    name=f"KR Studio {country} {index}"; m=bpy.data.materials.get(name) or material(name,color,metallic=.12 if genre=="science_fiction" else 0,roughness=.32)
    if genre=="science_fiction":
        p=m.node_tree.nodes.get("Principled BSDF"); p.inputs["Emission Color"].default_value=color; p.inputs["Emission Strength"].default_value=.25
    return m
def studio_primitive(kind,name,location,scale,mat,rotation=None):
    if kind=="cylinder": bpy.ops.mesh.primitive_cylinder_add(vertices=24,radius=1,depth=2,location=location)
    elif kind=="sphere": bpy.ops.mesh.primitive_uv_sphere_add(segments=24,ring_count=12,location=location)
    else: bpy.ops.mesh.primitive_cube_add(location=location)
    o=bpy.context.object; o.name=name; o.scale=scale
    if rotation: o.rotation_euler=rotation
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True); o.data.materials.append(mat); o["kr_country_studio"]=True
    return o
def clear_country_studio():
    for o in list(bpy.context.scene.objects):
        if o.get("kr_country_studio"): bpy.data.objects.remove(o,do_unlink=True)
def create_country_studio(a):
    country=a["country"]; preset=STUDIO_PRESETS[country]; genre=a.get("genre","neutral"); center,size=studio_bounds(a.get("character")); scale=a.get("scale",1.0)*max(size,1.2); clear_country_studio()
    mats=[studio_material(country,i,color,genre) for i,color in enumerate(preset["palette"])]
    made=[]
    def add(kind,suffix,pos,dims,mat=0,rot=None):
        made.append(studio_primitive(kind,f"KR Studio {country} {suffix}",center+Vector(pos)*scale,Vector(dims)*scale,mats[mat],rot))
    add("cube","Floor",(0,0,-.08),(2.8,2.4,.08)); add("cube","Backdrop",(0,1.8,1.45),(2.8,.12,1.5),1)
    if country=="germany":
        add("cube","RedPanel",(-1.65,1.55,1.2),(.38,.08,1.15),1); add("sphere","YellowDisc",(1.35,1.48,1.7),(.42,.12,.42),2); add("cube","BlackFrame",(0,1.5,2.55),(2.0,.08,.08))
    elif country=="japan":
        for x in (-1.5,-.5,.5,1.5): add("cube",f"Frame{x}",(x,1.58,1.35),(.035,.08,1.2))
        for z in (.55,1.3,2.05): add("cube",f"Rail{z}",(0,1.56,z),(2.0,.08,.025))
        add("sphere","Sun",(1.3,1.45,1.75),(.38,.08,.38),2)
    elif country=="egypt":
        for x in (-1.55,1.55): add("cylinder",f"Column{x}",(x,1.35,1.05),(.26,.26,1.05),1)
        add("sphere","SunDisc",(0,1.35,2.1),(.52,.12,.52),2)
    elif country=="brazil":
        for x,z,sign in ((-1.6,.8,-1),(1.6,1.2,1),(-1.25,2.0,1)):
            add("sphere",f"Leaf{x}",(x,1.45,z),(.32,.08,.8),1,(0,sign*.55,sign*.35))
        add("cube","ColorArc",(0,1.45,2.3),(1.7,.1,.12),2)
    elif country=="india":
        for x in (-1.45,1.45): add("cylinder",f"Pillar{x}",(x,1.42,1.05),(.22,.22,1.05),1)
        add("sphere","ArchCrown",(0,1.4,2.15),(.8,.12,.5),1); add("cube","JewelPanel",(0,1.35,1.2),(.8,.08,.75),2)
    elif country=="norway":
        for x,h in ((-1.65,1.1),(-.95,1.7),(1.1,1.5),(1.75,.9)): add("cube",f"Slate{x}",(x,1.4,h*.5),(.25,.14,h*.5),0)
        add("cube","IceLine",(0,1.35,2.2),(2.1,.07,.05),1)
    elif country=="mexico":
        for i in range(4): add("cube",f"Step{i}",(0,1.45,.12+i*.22),(2.0-i*.32,.4,.11),1 if i%2 else 0)
        for x in (-1.65,-1.1,1.1,1.65): add("cube",f"Tile{x}",(x,1.32,1.9),(.18,.06,.18),2)
    else:
        for x in (-1.45,1.45): add("cylinder",f"ArchPillar{x}",(x,1.38,1.05),(.22,.22,1.05),1)
        add("sphere","Arch",(0,1.35,2.05),(.9,.12,.6),1); add("cube","Mosaic",(0,1.3,1.1),(1.0,.06,.6),2)
    if genre=="science_fiction":
        for x in (-2.15,2.15): add("cube",f"LightStrip{x}",(x,1.3,1.4),(.035,.06,1.3),2)
    elif genre=="fantasy":
        for x in (-1.9,1.9): add("sphere",f"Lantern{x}",(x,.7,1.1),(.12,.12,.12),2)
    bpy.context.scene["kr_country_studio"]=json.dumps({"country":country,"genre":genre,"character":a.get("character"),"label":preset["label"]})
    return {"country":country,"genre":genre,"character":a.get("character"),"style":preset["label"],"note":preset["note"],"objects":[o.name for o in made],"scale":round(scale,4)}
def list_studio_presets(): return {country:{"style":value["label"],"note":value["note"]} for country,value in STUDIO_PRESETS.items()}
def inspect_studio():
    raw=bpy.context.scene.get("kr_country_studio")
    return {"active":json.loads(raw) if raw else None,"objects":[o.name for o in bpy.context.scene.objects if o.get("kr_country_studio")]}
def scene_setup(a):
    sc=bpy.context.scene; center,size=bounds(); center=Vector(a.get("target",center)); dist=a.get("distance",size*2)
    view={"front":(0,-1,.12),"rear":(0,1,.12),"side":(1,0,.12),"top":(0,-.001,1),"three_quarter":(1,-1,.65)}[a.get("view","three_quarter")]
    for n in ("KR_Camera","KR_Key","KR_Fill","KR_Rim"):
        old=bpy.data.objects.get(n)
        if old:
            if not old.get("kr_studio_helper"): raise ValueError(f"Reserved helper name: {n}")
            bpy.data.objects.remove(old,do_unlink=True)
    d=bpy.data.cameras.new("KR_Camera"); cam=bpy.data.objects.new("KR_Camera",d); sc.collection.objects.link(cam); cam["kr_studio_helper"]=True
    cam.location=center+Vector(view).normalized()*dist; aim(cam,center); d.type="ORTHO"; d.ortho_scale=size*1.25; d.clip_end=max(1000,dist*4); sc.camera=cam
    for n,offset,power in [("KR_Key",(1,-2,2),900),("KR_Fill",(-2,-1,.7),450),("KR_Rim",(0,2,2),700)]:
        l=bpy.data.lights.new(n,"AREA"); l.energy=power*size**2/4; l.shape="DISK"; l.size=size
        o=bpy.data.objects.new(n,l); sc.collection.objects.link(o); o["kr_studio_helper"]=True; o.location=center+Vector(offset)*size; aim(o,center)
    if not sc.world: sc.world=bpy.data.worlds.new("KR World")
    sc.world.use_nodes=True; sc.world.node_tree.nodes.get("Background").inputs[0].default_value=a.get("background",(.12,.12,.12,1))
    sc.render.fps=a.get("fps",sc.render.fps)
def render_settings(res):
    sc=bpy.context.scene; sc.render.engine="CYCLES"; sc.cycles.device="CPU"; sc.cycles.samples=12; sc.cycles.use_denoising=False
    sc.render.resolution_x=res; sc.render.resolution_y=res; sc.render.resolution_percentage=100
    sc.render.image_settings.file_format="PNG"; sc.render.image_settings.color_mode="RGB"; sc.render.film_transparent=False
    sc.render.threads_mode="FIXED"; sc.render.threads=4
def inspect():
    sc=bpy.context.scene
    return {"frame_range":[sc.frame_start,sc.frame_end],"fps":sc.render.fps,"export_formats":["glb","fbx","obj","stl"]+(["usd"] if bpy.app.build_options.usd else []),"objects":[{"name":o.name,"type":o.type,"location":list(o.location),"dimensions":list(o.dimensions),**({"vertices":len(o.data.vertices),"faces":len(o.data.polygons),"materials":[m.name for m in o.data.materials if m]} if o.type=="MESH" else {}),**({"bones":[b.name for b in o.data.bones]} if o.type=="ARMATURE" else {})} for o in sc.objects]}
def quality(o):
    bm=bmesh.new(); bm.from_mesh(o.data)
    try:
        groups={g.index for g in o.vertex_groups}
        return {"object":o.name,"vertices":len(bm.verts),"faces":len(bm.faces),"boundary_edges":sum(e.is_boundary for e in bm.edges),"nonmanifold_edges_excluding_boundary":sum(not e.is_manifold and not e.is_boundary for e in bm.edges),"degenerate_faces":sum(f.calc_area()<1e-10 for f in bm.faces),"loose_vertices":sum(not v.link_edges for v in bm.verts),"weighted_vertices":sum(any(g.group in groups and g.weight>0 for g in v.groups) for v in o.data.vertices),"total_vertices":len(o.data.vertices)}
    finally: bm.free()
def animation(a):
    o=get(a["object"])
    if "bone" in a:
        if o.type!="ARMATURE" or a["bone"] not in o.pose.bones: raise ValueError("Unknown pose bone")
        o=o.pose.bones[a["bone"]]
    o.rotation_mode="XYZ"
    for k in a["keys"]:
        transform(o,k)
        for prop,path in (("location","location"),("rotation","rotation_euler"),("scale","scale")):
            if prop in k: o.keyframe_insert(data_path=path,frame=k["frame"])
    sc=bpy.context.scene; sc.frame_end=max(sc.frame_end,max(k["frame"] for k in a["keys"]))
    owner=o.id_data; action=owner.animation_data.action if owner.animation_data else None
    if action:
        # Blender 4.3 legacy action API; 4.4+ layered actions may expose legacy curves for first slot.
        for fc in getattr(action,"fcurves",[]):
            for k in fc.keyframe_points: k.interpolation=a.get("interpolation","LINEAR")
def humanoid(rig):
    required=("pelvis","spine","head","upper_arm.L","upper_arm.R","thigh.L","thigh.R","shin.L","shin.R","foot.L","foot.R")
    missing=[n for n in required if n not in rig.pose.bones]
    if missing: raise ValueError(f"Not a compatible KR humanoid rig; missing: {', '.join(missing)}")
    return rig
def new_action(rig,name,kind,loop=False,root_motion=False):
    if bpy.data.actions.get(name): raise ValueError(f"Action already exists: {name}")
    rig.animation_data_create(); action=bpy.data.actions.new(name); action.use_fake_user=True; rig.animation_data.action=action
    action["kr_kind"]=kind; action["kr_loop"]=loop; action["kr_root_motion"]=root_motion
    return action
def key_bone(rig,bone,frame,rotation=(0,0,0),location=None):
    p=rig.pose.bones[bone]; p.rotation_mode="XYZ"; p.rotation_euler=[math.radians(x) for x in rotation]
    if location is not None: p.location=location; p.keyframe_insert(data_path="location",frame=frame)
    p.keyframe_insert(data_path="rotation_euler",frame=frame)
    action=rig.animation_data.action if rig.animation_data else None
    if action:
        keyed=set(json.loads(action.get("kr_keyed_bones","[]"))); keyed.add(bone); action["kr_keyed_bones"]=json.dumps(sorted(keyed))
def key_root(rig,frame,location=None,rotation=None):
    if location is not None: rig.location=location; rig.keyframe_insert(data_path="location",frame=frame)
    if rotation is not None: rig.rotation_euler=[math.radians(x) for x in rotation]; rig.keyframe_insert(data_path="rotation_euler",frame=frame)
    action=rig.animation_data.action if rig.animation_data else None
    if action: action["kr_has_root_keys"]=True
def finalize_action(rig,action,start,end,loop):
    action["kr_start"]=start; action["kr_end"]=end; action["kr_loop_closed"]=loop; bpy.context.scene.frame_start=min(bpy.context.scene.frame_start,start); bpy.context.scene.frame_end=max(bpy.context.scene.frame_end,end)
    for curve in getattr(action,"fcurves",[]):
        for point in curve.keyframe_points: point.interpolation="BEZIER"
        if loop: curve.modifiers.new("CYCLES")
    return {"armature":rig.name,"action":action.name,"frames":[start,end],"loop":loop,"root_motion":bool(action["kr_root_motion"])}
def generate_idle(a):
    rig=humanoid(get(a["armature"],"ARMATURE")); start=a.get("start",1); end=start+24*a.get("cycles",2); strength=a.get("intensity",1); action=new_action(rig,a["action"],"idle",True)
    for frame,phase in ((start,0),(start+12,1),(end,0)):
        key_bone(rig,"spine",frame,(0,0,2*strength*phase)); key_bone(rig,"head",frame,(0,2*strength*phase,0)); key_bone(rig,"upper_arm.L",frame,(2*strength*phase,0,3)); key_bone(rig,"upper_arm.R",frame,(-2*strength*phase,0,-3)); key_bone(rig,"pelvis",frame,(0,0,0),[0,0,.015*strength*phase])
    return finalize_action(rig,action,start,end,True)
def generate_locomotion(a,kind):
    rig=humanoid(get(a["armature"],"ARMATURE")); start=a.get("start",1); cycles=a.get("cycles",2); period=16 if kind=="run" else 24; end=start+period*cycles; speed=a.get("speed",4 if kind=="run" else 1.5); root=a.get("root_motion",False); action=new_action(rig,a["action"],kind,True,root)
    leg=52 if kind=="run" else 34; arm=-28 if kind=="run" else -20; knee=70 if kind=="run" else 45
    for i in range(cycles*4+1):
        frame=start+i*period//4; phase=i%4; swing=(0,leg,0,-leg)[phase]; bend=(0,knee,0,knee)[phase]; bob=(0,.035,0,.02)[phase]
        key_bone(rig,"thigh.L",frame,(swing,0,0)); key_bone(rig,"thigh.R",frame,(-swing,0,0)); key_bone(rig,"shin.L",frame,(bend,0,0)); key_bone(rig,"shin.R",frame,(bend if phase in (1,3) else 0,0,0)); key_bone(rig,"upper_arm.L",frame,(swing*arm/leg,0,0)); key_bone(rig,"upper_arm.R",frame,(-swing*arm/leg,0,0)); key_bone(rig,"pelvis",frame,(0,0,0),[0,0,bob])
        if root: key_root(rig,frame,[0,(frame-start)/24*speed,0])
    return finalize_action(rig,action,start,end,True)
def generate_jump(a):
    rig=humanoid(get(a["armature"],"ARMATURE")); start=a.get("start",1); end=start+36; height=a.get("height",1); distance=a.get("distance",0); action=new_action(rig,a["action"],"jump",False,True)
    for offset,z,knee,arm in ((0,0,0,0),(8,0,55,-35),(14,height,5,55),(26,height,5,45),(36,0,50,-25)):
        f=start+offset; key_bone(rig,"thigh.L",f,(knee,0,0)); key_bone(rig,"thigh.R",f,(knee,0,0)); key_bone(rig,"shin.L",f,(-knee*.65,0,0)); key_bone(rig,"shin.R",f,(-knee*.65,0,0)); key_bone(rig,"upper_arm.L",f,(arm,0,0)); key_bone(rig,"upper_arm.R",f,(arm,0,0)); key_root(rig,f,[0,distance*offset/36,z])
    return finalize_action(rig,action,start,end,False)
def generate_fly(a):
    rig=humanoid(get(a["armature"],"ARMATURE")); start=a.get("start",1); end=start+24*a.get("cycles",2); root=a.get("root_motion",False); speed=a.get("speed",4); action=new_action(rig,a["action"],"fly",True,root)
    for i in range(a.get("cycles",2)*3+1):
        f=start+i*8; wave=(0,18,-18)[i%3]; key_bone(rig,"spine",f,(-18,0,0)); key_bone(rig,"head",f,(15,0,0)); key_bone(rig,"upper_arm.L",f,(wave,0,75)); key_bone(rig,"upper_arm.R",f,(-wave,0,-75)); key_bone(rig,"thigh.L",f,(-18,0,0)); key_bone(rig,"thigh.R",f,(-18,0,0))
        if root: key_root(rig,f,[0,(f-start)/24*speed,1.2+.08*math.sin(i*math.tau/3)])
    return finalize_action(rig,action,start,end,True)
def generate_turn(a):
    rig=humanoid(get(a["armature"],"ARMATURE")); start=a.get("start",1); end=start+a.get("duration",18); degrees=a["degrees"]; root=a.get("root_motion",False); action=new_action(rig,a["action"],"turn",False,root)
    key_root(rig,start,rotation=[0,0,0]); key_bone(rig,"pelvis",start,(0,0,0)); key_root(rig,end,rotation=[0,0,degrees] if root else None); key_bone(rig,"pelvis",end,(0,0,degrees if not root else 0)); key_bone(rig,"spine",end,(0,0,degrees*.25 if not root else 0))
    return finalize_action(rig,action,start,end,False)
def generate_emote(a):
    rig=humanoid(get(a["armature"],"ARMATURE")); start=a.get("start",1); end=start+36; kind=a["kind"]; action=new_action(rig,a["action"],"emote",False)
    poses={"wave":(("upper_arm.R",-25,0,55),("forearm.R",0,0,55)),"nod":(("head",20,0,0),),"point":(("upper_arm.R",-55,0,25),("forearm.R",0,0,10)),"celebrate":(("upper_arm.L",-120,0,-20),("upper_arm.R",-120,0,20)),"guard":(("upper_arm.L",-50,0,-35),("upper_arm.R",-50,0,35))}[kind]
    for f,amount in ((start,0),(start+12,1),(start+24,-1 if kind=="wave" else 1),(end,0)):
        for bone,x,y,z in poses: key_bone(rig,bone,f,(x*amount,y*amount,z*amount))
    return finalize_action(rig,action,start,end,False)
def setup_foot_ik(a):
    rig=humanoid(get(a["armature"],"ARMATURE")); z=a.get("ground_z",0); targets=[]
    for side in ("L","R"):
        name=f"{rig.name}_FootTarget.{side}"; target=bpy.data.objects.get(name)
        if target is None: target=bpy.data.objects.new(name,None); bpy.context.scene.collection.objects.link(target)
        target.empty_display_type="CUBE"; target.empty_display_size=.12; target.location=rig.matrix_world@rig.pose.bones[f"foot.{side}"].head; target.location.z=z
        shin=rig.pose.bones[f"shin.{side}"]; constraint=next((c for c in shin.constraints if c.name=="KR Foot IK"),None) or shin.constraints.new("IK"); constraint.name="KR Foot IK"; constraint.target=target; constraint.chain_count=2; targets.append(target.name)
    return {"armature":rig.name,"targets":targets,"ground_z":z}
def blend_animations(a):
    rig=get(a["armature"],"ARMATURE"); first=bpy.data.actions.get(a["from_action"]); second=bpy.data.actions.get(a["to_action"])
    if not first or not second: raise ValueError("Both named actions must exist")
    rig.animation_data_create(); rig.animation_data.action=None; tracks=rig.animation_data.nla_tracks; track=tracks.new(); track.name=f"Blend_{first.name}_to_{second.name}"; start=a.get("start",1); blend=a.get("blend_frames",8)
    one=track.strips.new(first.name,start,first); duration=max(1,int(first.get("kr_end",first.frame_range[1]))-int(first.get("kr_start",first.frame_range[0]))+1); two=track.strips.new(second.name,start+duration,second); two.blend_type="REPLACE"; two.blend_in=min(blend,duration)
    return {"armature":rig.name,"track":track.name,"from":first.name,"to":second.name,"blend_frames":blend}
STATE_KEY="kr_animation_states"
def configure_animation_states(a):
    rig=get(a["armature"],"ARMATURE"); mapping={x["state"]:x["action"] for x in a["states"]}
    if a["initial"] not in mapping: raise ValueError("initial state must be included in states")
    if any(not bpy.data.actions.get(action) for action in mapping.values()): raise ValueError("A configured action does not exist")
    rig[STATE_KEY]=json.dumps(mapping,sort_keys=True); rig["kr_animation_state"]=a["initial"]; return set_animation_state({"armature":rig.name,"state":a["initial"]})
def set_animation_state(a):
    rig=get(a["armature"],"ARMATURE"); mapping=json.loads(rig.get(STATE_KEY,"{}")); action_name=mapping.get(a["state"])
    if not action_name or not bpy.data.actions.get(action_name): raise ValueError("State is not configured with an existing action")
    rig.animation_data_create(); rig.animation_data.action=bpy.data.actions[action_name]; rig["kr_animation_state"]=a["state"]; return {"armature":rig.name,"state":a["state"],"action":action_name}
def list_animations(a):
    rig=get(a["armature"],"ARMATURE"); return {"armature":rig.name,"state":rig.get("kr_animation_state"),"states":json.loads(rig.get(STATE_KEY,"{}")),"actions":[{"name":x.name,"frames":[float(x.frame_range[0]),float(x.frame_range[1])],"kind":x.get("kr_kind"),"loop":bool(x.get("kr_loop",False)),"root_motion":bool(x.get("kr_root_motion",False))} for x in bpy.data.actions if x.get("kr_kind")]}
def audit_animation(a):
    rig=humanoid(get(a["armature"],"ARMATURE")); action=bpy.data.actions.get(a["action"])
    if not action: raise ValueError("Action missing")
    start,end=int(action.get("kr_start",action.frame_range[0])),int(action.get("kr_end",action.frame_range[1])); curves=list(getattr(action,"fcurves",[])); keyed=json.loads(action.get("kr_keyed_bones","[]")); loop=a.get("expect_loop",bool(action.get("kr_loop",False))); root=a.get("root_motion",bool(action.get("kr_root_motion",False))); issues=[]
    if not keyed: issues.append("no_keyframes")
    if loop:
        if curves:
            gap=max((abs(c.evaluate(start)-c.evaluate(end)) for c in curves),default=0)
            if gap>.001: issues.append("loop_not_closed")
        elif not action.get("kr_loop_closed",False): issues.append("loop_not_closed")
    old_action=rig.animation_data.action if rig.animation_data else None; old_frame=bpy.context.scene.frame_current; rig.animation_data_create(); rig.animation_data.action=action
    foot_drift={}
    for side in ("L","R"):
        bone=rig.pose.bones[f"foot.{side}"]; bpy.context.scene.frame_set(start); p0=(rig.matrix_world@bone.head).copy(); bpy.context.scene.frame_set(end); p1=(rig.matrix_world@bone.head).copy(); foot_drift[side]=round((p1-p0).length,6)
    bpy.context.scene.frame_set(old_frame); rig.animation_data.action=old_action
    if not root and any(v>.02 for v in foot_drift.values()) and loop: issues.append("foot_drift")
    return {"armature":rig.name,"action":action.name,"frames":[start,end],"keyed_bones":keyed,"root_motion":root,"expect_loop":loop,"foot_drift":foot_drift,"issues":issues,"passed":not issues}
def weight_stats(o):
    weighted=sum(any(g.weight>0 for g in vertex.groups) for vertex in o.data.vertices)
    return {"weighted_vertices":weighted,"total_vertices":len(o.data.vertices),"vertex_groups":len(o.vertex_groups)}
def clear_armature_binding(o,rig):
    for group in list(o.vertex_groups): o.vertex_groups.remove(group)
    for modifier in list(o.modifiers):
        if modifier.type=="ARMATURE" and modifier.object==rig: o.modifiers.remove(modifier)
    if o.parent==rig: o.parent=None
def parent_with_weights(o,rig,kind):
    active(o); rig.select_set(True); bpy.context.view_layer.objects.active=rig
    result=bpy.ops.object.parent_set(type=kind)
    if "FINISHED" not in result: raise RuntimeError(f"Blender did not finish {kind} weighting")
def heat_weights(o,rig):
    clear_armature_binding(o,rig); parent_with_weights(o,rig,"ARMATURE_AUTO")
    stats=weight_stats(o)
    if stats["weighted_vertices"]!=stats["total_vertices"]: raise RuntimeError(f"heat weights covered {stats['weighted_vertices']}/{stats['total_vertices']} vertices")
    return stats
def add_armature_modifier(o,rig):
    o.parent=rig
    modifier=o.modifiers.new("KR Armature","ARMATURE"); modifier.object=rig
def proxy_heat_transfer(o,rig):
    clear_armature_binding(o,rig)
    proxy=o.copy(); proxy.data=o.data.copy(); proxy_mesh=proxy.data; proxy.name=f"{o.name}_KR_WeightProxy"; (o.users_collection[0] if o.users_collection else bpy.context.scene.collection).objects.link(proxy)
    try:
        bm=bmesh.new(); bm.from_mesh(proxy.data)
        try: bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=.0005); bm.to_mesh(proxy.data); proxy.data.update()
        finally: bm.free()
        heat=heat_weights(proxy,rig)
        if heat["weighted_vertices"]!=heat["total_vertices"]: raise RuntimeError("proxy heat weights are incomplete")
        clear_armature_binding(o,rig)
        for group in proxy.vertex_groups: o.vertex_groups.new(name=group.name)
        transfer=o.modifiers.new("KR Weight Transfer","DATA_TRANSFER"); transfer.object=proxy; transfer.use_vert_data=True; transfer.data_types_verts={"VGROUP_WEIGHTS"}; transfer.vert_mapping="POLYINTERP_NEAREST"; transfer.mix_mode="REPLACE"; transfer.mix_factor=1.0; transfer.layers_vgroup_select_src="ALL"; transfer.layers_vgroup_select_dst="NAME"
        active(o); bpy.ops.object.modifier_apply(modifier=transfer.name)
        add_armature_modifier(o,rig); stats=weight_stats(o)
        if stats["weighted_vertices"]!=stats["total_vertices"]: raise RuntimeError(f"transferred weights covered {stats['weighted_vertices']}/{stats['total_vertices']} vertices")
        return stats
    finally:
        if proxy.name in bpy.data.objects: bpy.data.objects.remove(proxy,do_unlink=True)
        if proxy_mesh.users==0: bpy.data.meshes.remove(proxy_mesh)
def envelope_weights(o,rig):
    clear_armature_binding(o,rig); parent_with_weights(o,rig,"ARMATURE_ENVELOPE")
    stats=weight_stats(o)
    if stats["weighted_vertices"]!=stats["total_vertices"]: raise RuntimeError(f"envelope weights covered {stats['weighted_vertices']}/{stats['total_vertices']} vertices")
    return stats
def robust_auto_weight(a):
    o=get(a["mesh"],"MESH"); rig=get(a["armature"],"ARMATURE"); strategy=a.get("strategy","auto"); attempts=[]
    options={"heat":[("heat",heat_weights)],"proxy":[("proxy_transfer",proxy_heat_transfer)],"envelope":[("envelope",envelope_weights)],"auto":[("heat",heat_weights),("proxy_transfer",proxy_heat_transfer),("envelope",envelope_weights)]}[strategy]
    for method,operation in options:
        try:
            stats=operation(o,rig); return {"mesh":o.name,"armature":rig.name,"method":method,"strategy":strategy,"stats":stats,"attempts":attempts+[{"method":method,"result":"accepted"}]}
        except Exception as error:
            clear_armature_binding(o,rig); attempts.append({"method":method,"result":"rejected","reason":str(error)[:240]})
    raise RuntimeError("Automatic weighting failed: "+json.dumps(attempts,ensure_ascii=False))
def execute(tool,a,out):
    validate(a,reg[tool][1]); sc=bpy.context.scene; out=Path(out)
    if tool=="new_scene":
        bpy.ops.object.select_all(action="SELECT"); bpy.ops.object.delete(use_global=False)
    elif tool=="import_asset": return import_asset(a)
    elif tool=="import_pbr_textures": return import_pbr_textures(a)
    elif tool=="normalize_asset": return normalize_asset(a)
    elif tool=="ensure_uv": return ensure_uv(a)
    elif tool=="generate_lod": return generate_lod(a)
    elif tool=="bake_texture": return bake_texture(a,out)
    elif tool=="retarget_animation": return retarget_animation(a)
    elif tool=="save_pose": return save_pose(a)
    elif tool=="apply_pose": return apply_pose(a)
    elif tool=="list_poses": return list_poses(a)
    elif tool=="inspect_asset": return inspect_asset(a)
    elif tool=="quality_audit": return quality_audit(a)
    elif tool=="create_mesh":
        n=a["name"]; unique(n); k=a["kind"]
        if k=="custom":
            v=a["vertices"]; f=a["faces"]
            if any(max(face)>=len(v) or len(set(face))!=len(face) for face in f): raise ValueError("Invalid face indices")
            o=mesh(n,v,f)
        else:
            ops={"cube":bpy.ops.mesh.primitive_cube_add,"sphere":bpy.ops.mesh.primitive_uv_sphere_add,"cylinder":bpy.ops.mesh.primitive_cylinder_add,"cone":bpy.ops.mesh.primitive_cone_add,"plane":bpy.ops.mesh.primitive_plane_add,"torus":bpy.ops.mesh.primitive_torus_add}
            ops[k](); o=bpy.context.object; o.name=n
        transform(o,a)
    elif tool=="transform_object": transform(get(a["name"]),a)
    elif tool=="create_material":
        o=get(a["object"],"MESH"); m=material(a["name"],a["color"],a.get("metallic",0),a.get("roughness",.45),a.get("texture","solid")); o.data.materials.clear(); o.data.materials.append(m)
    elif tool=="create_character": return character(a)
    elif tool=="create_armature": armature(a["name"],a["bones"])
    elif tool=="auto_weight": return robust_auto_weight(a)
    elif tool=="create_animation": animation(a)
    elif tool=="walk_cycle":
        rig=get(a["armature"],"ARMATURE"); start=a.get("start",1); cycles=a.get("cycles",1)
        for bone in ("thigh.L","thigh.R","shin.L","shin.R","upper_arm.L","upper_arm.R"):
            if bone not in rig.pose.bones: raise ValueError("Not a KR humanoid rig")
            sign=1 if bone.endswith("L") else -1
            amp=30 if bone.startswith("thigh") else 18 if bone.startswith("shin") else -20
            keys=[{"frame":start+i*6,"rotation":[sign*amp*math.sin(i*math.pi/2),0,0]} for i in range(cycles*4+1)]
            animation({"object":rig.name,"bone":bone,"keys":keys})
        sc.frame_start=start; sc.frame_end=start+cycles*24
    elif tool=="generate_idle": return generate_idle(a)
    elif tool=="generate_walk": return generate_locomotion(a,"walk")
    elif tool=="generate_run": return generate_locomotion(a,"run")
    elif tool=="generate_jump": return generate_jump(a)
    elif tool=="generate_fly": return generate_fly(a)
    elif tool=="generate_turn": return generate_turn(a)
    elif tool=="generate_emote": return generate_emote(a)
    elif tool=="setup_foot_ik": return setup_foot_ik(a)
    elif tool=="blend_animations": return blend_animations(a)
    elif tool=="configure_animation_states": return configure_animation_states(a)
    elif tool=="set_animation_state": return set_animation_state(a)
    elif tool=="list_animations": return list_animations(a)
    elif tool=="audit_animation": return audit_animation(a)
    elif tool=="create_terrain":
        n=a.get("resolution",48); size=a.get("size",10); h=a.get("height",1); rng=random.Random(a.get("seed",0)); phases=[rng.random()*math.tau for _ in range(4)]
        v=[((x/(n-1)-.5)*size,(y/(n-1)-.5)*size,h*sum(math.sin((x+y*.6)*2**k/n*math.tau+phases[k])*math.cos(y*2**k/n*math.tau)/(2**(k+1)) for k in range(4))) for y in range(n) for x in range(n)]
        f=[(y*n+x,y*n+x+1,(y+1)*n+x+1,(y+1)*n+x) for y in range(n-1) for x in range(n-1)]
        mesh(a["name"],v,f)
    elif tool=="list_studio_presets": return list_studio_presets()
    elif tool=="create_country_studio": return create_country_studio(a)
    elif tool=="inspect_studio": return inspect_studio()
    elif tool=="mesh_modifier":
        o=get(a["object"],"MESH"); active(o); k=a["kind"]; m=o.modifiers.new("KR "+k,k); val=a.get("amount",.2)
        if k=="SUBSURF": m.levels=max(1,min(3,round(val))); m.render_levels=m.levels
        elif k=="BEVEL": m.width=val; m.segments=3
        elif k=="DECIMATE": m.ratio=min(1,val)
        else: m.thickness=val
        if a.get("apply"): bpy.ops.object.modifier_apply(modifier=m.name)
    elif tool=="setup_scene": scene_setup(a)
    elif tool=="inspect_scene": return inspect()
    elif tool=="validate_mesh": return [quality(o) for o in sc.objects if o.type=="MESH" and ("object" not in a or o.name==a["object"])] if "object" not in a else [quality(get(a["object"],"MESH"))]
    elif tool=="render_preview":
        sc.frame_set(a.get("frame",1)); bpy.context.view_layer.update(); scene_setup(a); render_settings(a.get("resolution",384))
        p=out/"preview.png"; sc.render.filepath=str(p); bpy.ops.render.render(write_still=True); return {"image":str(p)}
    elif tool=="render_animation":
        if not sc.camera: raise ValueError("Call setup_scene first")
        if not 0<=a["end"]-a["start"]<120: raise ValueError("Range must contain 1–120 frames")
        render_settings(a.get("resolution",256)); sc.frame_start=a["start"]; sc.frame_end=a["end"]; sc.render.filepath=str(out/"frame_"); bpy.ops.render.render(animation=True)
        return {"frames":[str(p) for p in sorted(out.glob("frame_*.png"))]}
    elif tool=="export_asset":
        fmt=a["format"]; p=out/("asset."+fmt)
        if fmt=="glb": bpy.ops.export_scene.gltf(filepath=str(p),export_format="GLB")
        elif fmt=="fbx": bpy.ops.export_scene.fbx(filepath=str(p))
        elif fmt=="obj": bpy.ops.wm.obj_export(filepath=str(p))
        elif fmt=="stl": bpy.ops.wm.stl_export(filepath=str(p))
        else:
            if not bpy.app.build_options.usd: raise ValueError("USD unavailable: this Blender build has no USD support")
            bpy.ops.wm.usd_export(filepath=str(p))
        if not p.is_file(): raise RuntimeError("Export did not create a file")
        return {"export":str(p),"bytes":p.stat().st_size}
    elif tool=="save_project": return {"saved":True}
    else: raise ValueError("Unknown tool")
    bpy.context.view_layer.update()
    return inspect()
