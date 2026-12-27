"""Single source of MCP contracts; strict validation, no free-form Python."""
import math,re
S=lambda **kw: {"type":"string",**kw}
N=lambda **kw: {"type":"number",**kw}
I=lambda **kw: {"type":"integer",**kw}
B={"type":"boolean"}
def vec(n=3,lo=-1000,hi=1000): return {"type":"array","items":N(minimum=lo,maximum=hi),"minItems":n,"maxItems":n}
def arr(item,lo=1,hi=100): return {"type":"array","items":item,"minItems":lo,"maxItems":hi}
def obj(props,required=()): return {"type":"object","properties":props,"required":list(required),"additionalProperties":False}
name=S(minLength=1,maxLength=80)
project=S(pattern="^[A-Za-z0-9][A-Za-z0-9_-]{0,47}$")
enum=lambda *x:S(enum=list(x))
reg={}
def add(n,desc,props,req=(),write=False):
    reg[n]=(desc,obj({"project":project,**props},["project",*req]),write)
add("new_scene","Create an empty project (fails if it exists).",{},write=True)
add("import_asset","Import a local OBJ, GLB or glTF asset into the project scene.",{"path":S(minLength=3,maxLength=260)},["path"],True)
add("import_pbr_textures","Discover and assign local PBR texture maps from a directory.",{"object":name,"directory":S(minLength=3,maxLength=260),"material":name},["object","directory"],True)
add("normalize_asset","Apply predictable transforms, origin and unit scale to imported meshes.",{"object":name,"unit_scale":N(minimum=.001,maximum=1000),"center":B},[],True)
add("inspect_asset","Inspect mesh, material, UV, rig and animation data for one imported asset.",{"object":name},["object"])
add("ensure_uv","Create or repack a UV layer for a mesh.",{"object":name,"mode":enum("smart_project","lightmap_pack"),"repack":B},["object"],True)
add("generate_lod","Create decimated mesh LOD copies while preserving the original mesh.",{"object":name,"levels":I(minimum=1,maximum=4),"ratio":N(minimum=.02,maximum=.95)},["object"],True)
add("bake_texture","Bake a mesh material to a local PNG using its UV layer.",{"object":name,"kind":enum("diffuse","normal","ao","combined"),"resolution":I(minimum=128,maximum=4096)},["object","kind"],True)
bone_map=obj({"source":name,"target":name},["source","target"])
add("retarget_animation","Copy sampled pose animation between compatible armatures.",{"source_armature":name,"target_armature":name,"bone_map":arr(bone_map,1,128),"start":I(minimum=1,maximum=10000),"end":I(minimum=1,maximum=10000),"step":I(minimum=1,maximum=24)},["source_armature","target_armature"],True)
add("save_pose","Store the current armature pose in its local pose library.",{"armature":name,"pose":name},["armature","pose"],True)
add("apply_pose","Apply a stored local pose and optionally keyframe it.",{"armature":name,"pose":name,"frame":I(minimum=1,maximum=10000)},["armature","pose"],True)
add("list_poses","List poses stored on an armature.",{"armature":name},["armature"])
add("quality_audit","Evaluate geometry, UVs, materials, weights and triangle budget for a target profile.",{"object":name,"profile":enum("mobile","desktop","cinematic")},[])
add("create_mesh","Create primitive or custom vertex/face mesh.",{"name":name,"kind":enum("cube","sphere","cylinder","cone","plane","torus","custom"),"location":vec(),"scale":vec(3,.001,100),"rotation":vec(),"vertices":arr(vec(),3,50000),"faces":arr(arr(I(minimum=0,maximum=49999),3,64),1,50000)},["name","kind"],True)
add("transform_object","Set position, Euler degrees and scale.",{"name":name,"location":vec(),"rotation":vec(),"scale":vec(3,.001,100)},["name"],True)
add("create_material","Create and assign a procedural PBR material.",{"name":name,"object":name,"color":vec(4,0,1),"metallic":N(minimum=0,maximum=1),"roughness":N(minimum=0,maximum=1),"texture":enum("solid","noise","checker")},["name","object","color"],True)
add("create_character","Create a stylized articulated humanoid with weighted skinned mesh and skeleton.",{"name":name,"height":N(minimum=.5,maximum=10),"color":vec(4,0,1)},["name"],True)
bone=obj({"name":name,"head":vec(),"tail":vec(),"parent":name},["name","head","tail"])
add("create_armature","Create custom hierarchical armature; parents must precede children.",{"name":name,"bones":arr(bone,1,128)},["name","bones"],True)
add("auto_weight","Bind mesh to armature: heat weights, welded proxy transfer fallback, then envelopes.",{"mesh":name,"armature":name,"strategy":enum("auto","heat","proxy","envelope")},["mesh","armature"],True)
key=obj({"frame":I(minimum=1,maximum=10000),"location":vec(),"rotation":vec(),"scale":vec(3,.001,100)},["frame"])
add("create_animation","Insert object or pose-bone transform keyframes, angles in degrees.",{"object":name,"bone":name,"keys":arr(key,1,500),"interpolation":enum("LINEAR","BEZIER","CONSTANT")},["object","keys"],True)
add("walk_cycle","Animate the built-in humanoid rig.",{"armature":name,"start":I(minimum=1,maximum=9900),"cycles":I(minimum=1,maximum=4)},["armature"],True)
add("generate_idle","Create a loopable breathing and weight-shift idle action.",{"armature":name,"action":name,"start":I(minimum=1,maximum=9900),"cycles":I(minimum=1,maximum=20),"intensity":N(minimum=.05,maximum=2)},["armature","action"],True)
locomotion={"armature":name,"action":name,"start":I(minimum=1,maximum=9900),"cycles":I(minimum=1,maximum=20),"speed":N(minimum=.1,maximum=20),"root_motion":B}
add("generate_walk","Create a loopable walk action with alternating leg and arm gait.",locomotion,["armature","action"],True)
add("generate_run","Create a loopable run action with flight phase and alternating gait.",locomotion,["armature","action"],True)
add("generate_jump","Create a staged crouch, take-off, air and landing action.",{"armature":name,"action":name,"start":I(minimum=1,maximum=9900),"height":N(minimum=.05,maximum=10),"distance":N(minimum=0,maximum=50)},["armature","action"],True)
add("generate_fly","Create a loopable hover or forward-flight action.",{"armature":name,"action":name,"start":I(minimum=1,maximum=9900),"cycles":I(minimum=1,maximum=20),"speed":N(minimum=0,maximum=30),"root_motion":B},["armature","action"],True)
add("generate_turn","Create an in-place or root-motion turning action.",{"armature":name,"action":name,"start":I(minimum=1,maximum=9900),"degrees":N(minimum=-360,maximum=360),"duration":I(minimum=2,maximum=240),"root_motion":B},["armature","action","degrees"],True)
add("generate_emote","Create a short pose gesture action.",{"armature":name,"action":name,"kind":enum("wave","nod","point","celebrate","guard"),"start":I(minimum=1,maximum=9900)},["armature","action","kind"],True)
add("setup_foot_ik","Create local IK foot targets and two-bone leg constraints for a KR humanoid rig.",{"armature":name,"ground_z":N(minimum=-1000,maximum=1000)},["armature"],True)
add("blend_animations","Place two named actions into an NLA blend on an armature.",{"armature":name,"from_action":name,"to_action":name,"start":I(minimum=1,maximum=9900),"blend_frames":I(minimum=1,maximum=240)},["armature","from_action","to_action"],True)
state_pair=obj({"state":enum("idle","walk","run","jump","fly","turn","emote"),"action":name},["state","action"])
add("configure_animation_states","Store an explicit state-to-action map on an armature.",{"armature":name,"states":arr(state_pair,1,7),"initial":enum("idle","walk","run","jump","fly","turn","emote")},["armature","states","initial"],True)
add("set_animation_state","Activate one stored animation state on an armature.",{"armature":name,"state":enum("idle","walk","run","jump","fly","turn","emote")},["armature","state"],True)
add("list_animations","List local actions, metadata and configured animation states.",{"armature":name},["armature"])
add("audit_animation","Check action range, keyed bones, loop closure, root motion and foot drift.",{"armature":name,"action":name,"expect_loop":B,"root_motion":B},["armature"],True)
add("create_terrain","Build deterministic fractal-like grid terrain.",{"name":name,"size":N(minimum=1,maximum=200),"resolution":I(minimum=8,maximum=160),"height":N(minimum=0,maximum=30),"seed":I(minimum=0,maximum=99999)},["name"],True)
studio_country=enum("germany","japan","egypt","brazil","india","norway","mexico","morocco")
studio_genre=enum("neutral","science_fiction","fantasy","historical","contemporary")
add("list_studio_presets","List the available country studio presets and their visual direction.",{})
add("create_country_studio","Create a country-inspired presentation studio sized around an optional character.",{"country":studio_country,"character":name,"genre":studio_genre,"scale":N(minimum=.25,maximum=10)},["country"],True)
add("inspect_studio","Report the active country studio, its character target and generated objects.",{})
add("mesh_modifier","Add/apply modeling modifier.",{"object":name,"kind":enum("SUBSURF","BEVEL","DECIMATE","SOLIDIFY"),"amount":N(minimum=.001,maximum=4),"apply":B},["object","kind"],True)
add("setup_scene","Set render camera and three lights around scene or supplied target.",{"target":vec(),"distance":N(minimum=.1,maximum=1000),"fps":I(minimum=1,maximum=120),"background":vec(4,0,1)},[],True)
add("inspect_scene","List objects, bounds, geometry, rigs and frame range.",{})
add("validate_mesh","Measure topology: boundary/nonmanifold edges, degenerate faces, loose vertices, weight coverage.",{"object":name})
add("render_preview","Render image from an automatically framed view; returns actual PNG to MCP.",{"view":enum("front","side","rear","three_quarter","top"),"frame":I(minimum=1,maximum=10000),"resolution":I(minimum=128,maximum=1024)},[])
add("render_animation","Render numbered PNG frames using existing camera, max 120 frames.",{"start":I(minimum=1,maximum=10000),"end":I(minimum=1,maximum=10000),"resolution":I(minimum=128,maximum=1024)},["start","end"])
add("export_asset","Export scene to GLB, FBX, OBJ, STL or USD.",{"format":enum("glb","fbx","obj","stl","usd")},["format"])
add("save_project","Confirm current persisted native .blend file.",{})
def validate(v,s,path="arguments"):
    t=s["type"]
    ok={"object":lambda:isinstance(v,dict),"array":lambda:isinstance(v,list),"string":lambda:isinstance(v,str),"number":lambda:type(v) in (int,float) and math.isfinite(v),"integer":lambda:type(v) is int,"boolean":lambda:type(v) is bool}[t]()
    if not ok: raise ValueError(f"{path}: expected {t}")
    if "enum" in s and v not in s["enum"]: raise ValueError(f"{path}: invalid choice")
    if t=="object":
        for k in s["required"]:
            if k not in v: raise ValueError(f"{path}: missing {k}")
        for k,x in v.items():
            if k not in s["properties"]: raise ValueError(f"{path}: unknown {k}")
            validate(x,s["properties"][k],path+"."+k)
    elif t=="array":
        if not s.get("minItems",0)<=len(v)<=s.get("maxItems",100000): raise ValueError(f"{path}: invalid length")
        for i,x in enumerate(v): validate(x,s["items"],f"{path}[{i}]")
    elif t=="string":
        if not s.get("minLength",0)<=len(v)<=s.get("maxLength",10000) or ("pattern" in s and not re.fullmatch(s["pattern"],v)): raise ValueError(f"{path}: invalid text")
    elif t in ("integer","number"):
        if not s.get("minimum",-math.inf)<=v<=s.get("maximum",math.inf): raise ValueError(f"{path}: out of range")
