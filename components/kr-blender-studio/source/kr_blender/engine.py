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
    elif tool=="auto_weight":
        o=get(a["mesh"],"MESH"); rig=get(a["armature"],"ARMATURE"); active(o); rig.select_set(True); bpy.context.view_layer.objects.active=rig; bpy.ops.object.parent_set(type="ARMATURE_AUTO")
        if not any(v.groups for v in o.data.vertices): raise ValueError("Automatic weighting produced no weights")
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
    elif tool=="create_terrain":
        n=a.get("resolution",48); size=a.get("size",10); h=a.get("height",1); rng=random.Random(a.get("seed",0)); phases=[rng.random()*math.tau for _ in range(4)]
        v=[((x/(n-1)-.5)*size,(y/(n-1)-.5)*size,h*sum(math.sin((x+y*.6)*2**k/n*math.tau+phases[k])*math.cos(y*2**k/n*math.tau)/(2**(k+1)) for k in range(4))) for y in range(n) for x in range(n)]
        f=[(y*n+x,y*n+x+1,(y+1)*n+x+1,(y+1)*n+x) for y in range(n-1) for x in range(n-1)]
        mesh(a["name"],v,f)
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
