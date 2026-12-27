"""Blender 4.3+ scene operations. All inputs are validated by schema."""
import bpy,bmesh,math,random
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
