import argparse,base64,json,subprocess,sys,uuid,struct,shutil
from pathlib import Path
root=Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser(); p.add_argument("--protocol-only",action="store_true"); p.add_argument("--animation-render",action="store_true"); args=p.parse_args()
proc=subprocess.Popen([sys.executable,"-B",str(root/"mcp_server.py")],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True,encoding="utf-8")
i=0
def rpc(method,params=None):
    global i
    i+=1; proc.stdin.write(json.dumps(dict(jsonrpc="2.0",id=i,method=method,params=params or {}))+"\n"); proc.stdin.flush()
    line=proc.stdout.readline()
    assert line,"No response"
    r=json.loads(line); assert r["id"]==i,r; assert "error" not in r,r; return r["result"]
project="smoke_"+uuid.uuid4().hex[:8]
def tool(op,fail=False,**kw):
    r=rpc("tools/call",dict(name=op,arguments=dict(project=project,**kw)))
    assert r["isError"]==fail,(op,r)
    print("PASS",op,flush=True)
    if fail:return
    data=json.loads(r["content"][0]["text"])
    if op=="render_preview":
        image=base64.b64decode(r["content"][1]["data"]); assert image.startswith(b"\x89PNG\r\n\x1a\n"); assert struct.unpack(">II",image[16:24])==(128,128)
    return data
try:
    assert rpc("initialize",{"protocolVersion":"2025-06-18","clientInfo":{"name":"test","version":"1"},"capabilities":{}})["protocolVersion"]=="2025-06-18"
    proc.stdin.write('{"jsonrpc":"2.0","method":"notifications/initialized"}\n'); proc.stdin.flush()
    names={x["name"] for x in rpc("tools/list")["tools"]}; required={"import_asset","import_pbr_textures","normalize_asset","inspect_asset","ensure_uv","generate_lod","bake_texture","retarget_animation","save_pose","apply_pose","list_poses","quality_audit","generate_idle","generate_walk","generate_run","generate_jump","generate_fly","generate_turn","generate_emote","setup_foot_ik","blend_animations","configure_animation_states","set_animation_state","list_animations","audit_animation","list_studio_presets","create_country_studio","inspect_studio"}; assert len(names)==46 and required<=names,names
    assert rpc("ping")=={}
    tool("new_scene",fail=True,unexpected=1)
    if not args.protocol_only:
        tool("new_scene")
        tool("new_scene",fail=True)
        tool("create_mesh",name="Cube",kind="cube",location=[2,0,1])
        tool("create_mesh",name="Custom",kind="custom",vertices=[[0,0,0],[1,0,0],[0,1,0]],faces=[[0,1,2]])
        tool("transform_object",name="Cube",scale=[.5,.5,.5])
        tool("mesh_modifier",object="Cube",kind="BEVEL",amount=.08,apply=True)
        tool("create_material",name="Copper",object="Cube",color=[.7,.3,.1,1],metallic=.8,texture="noise")
        normalized=tool("normalize_asset",object="Cube",unit_scale=1,center=True)["result"]; assert normalized["normalized"][0]["object"]=="Cube",normalized
        uv=tool("ensure_uv",object="Cube",mode="smart_project")["result"]; assert uv["uv_layers"],uv
        lod=tool("generate_lod",object="Cube",levels=2,ratio=.5)["result"]; assert len(lod["lods"])==2,lod
        inspected=tool("inspect_asset",object="Cube")["result"]; assert inspected["uv_layers"] and inspected["materials"],inspected
        audit=tool("quality_audit",object="Cube",profile="mobile")["result"]; assert audit["passed"],audit
        tool("create_character",name="Hero",height=1.8)
        q=tool("validate_mesh",object="Hero")["result"][0]; assert q["weighted_vertices"]==q["vertices"] and q["degenerate_faces"]==0,q
        tool("create_armature",name="CustomRig",bones=[dict(name="root",head=[2,0,0],tail=[2,0,2])])
        direct_weights=tool("auto_weight",mesh="Cube",armature="CustomRig")["result"]; assert direct_weights["stats"]["weighted_vertices"]==direct_weights["stats"]["total_vertices"],direct_weights
        proxy_weights=tool("auto_weight",mesh="Cube",armature="CustomRig",strategy="proxy")["result"]; assert proxy_weights["method"]=="proxy_transfer" and proxy_weights["stats"]["weighted_vertices"]==proxy_weights["stats"]["total_vertices"],proxy_weights
        tool("create_animation",object="CustomRig",bone="root",keys=[dict(frame=1,rotation=[0,0,0]),dict(frame=24,rotation=[0,0,20])])
        tool("walk_cycle",armature="Hero_Rig")
        tool("setup_foot_ik",armature="Hero_Rig",ground_z=0)
        idle=tool("generate_idle",armature="Hero_Rig",action="IdleAction",cycles=1,intensity=.5)["result"]; assert idle["loop"],idle
        walk=tool("generate_walk",armature="Hero_Rig",action="WalkAction",cycles=1,speed=1.5,root_motion=False)["result"]; assert walk["loop"],walk
        tool("generate_run",armature="Hero_Rig",action="RunAction",cycles=1,speed=4,root_motion=True)
        tool("generate_jump",armature="Hero_Rig",action="JumpAction",height=.7,distance=1.2)
        tool("generate_fly",armature="Hero_Rig",action="FlyAction",cycles=1,speed=3,root_motion=True)
        tool("generate_turn",armature="Hero_Rig",action="TurnAction",degrees=90,duration=12,root_motion=False)
        tool("generate_emote",armature="Hero_Rig",action="WaveAction",kind="wave")
        audit_animation=tool("audit_animation",armature="Hero_Rig",action="WalkAction",expect_loop=True,root_motion=False)["result"]; assert audit_animation["passed"],audit_animation
        tool("blend_animations",armature="Hero_Rig",from_action="IdleAction",to_action="WalkAction",start=50,blend_frames=6)
        state=tool("configure_animation_states",armature="Hero_Rig",states=[dict(state="idle",action="IdleAction"),dict(state="walk",action="WalkAction"),dict(state="run",action="RunAction"),dict(state="jump",action="JumpAction"),dict(state="fly",action="FlyAction"),dict(state="turn",action="TurnAction"),dict(state="emote",action="WaveAction")],initial="idle")["result"]; assert state["state"]=="idle",state
        tool("set_animation_state",armature="Hero_Rig",state="run")
        animations=tool("list_animations",armature="Hero_Rig")["result"]; assert len(animations["actions"])>=7 and animations["state"]=="run",animations
        retarget=tool("retarget_animation",source_armature="CustomRig",target_armature="Hero_Rig",bone_map=[dict(source="root",target="pelvis")],start=1,end=24,step=12)["result"]; assert retarget["bones"]==[{"source":"root","target":"pelvis"}],retarget
        tool("save_pose",armature="Hero_Rig",pose="smoke_pose")
        poses=tool("list_poses",armature="Hero_Rig")["result"]; assert poses["poses"][0]["name"]=="smoke_pose",poses
        tool("apply_pose",armature="Hero_Rig",pose="smoke_pose",frame=25)
        tool("create_terrain",name="Ground",size=5,height=.1,resolution=16,seed=42)
        presets=tool("list_studio_presets")["result"]; assert {"germany","japan","egypt","brazil","india","norway","mexico","morocco"}<=set(presets),presets
        german=tool("create_country_studio",country="germany",character="Hero",genre="science_fiction",scale=1)["result"]; assert german["country"]=="germany" and german["objects"],german
        japanese=tool("create_country_studio",country="japan",character="Hero",genre="fantasy",scale=1)["result"]; assert japanese["country"]=="japan" and japanese["objects"],japanese
        studio=tool("inspect_studio")["result"]; assert studio["active"]["country"]=="japan" and studio["active"]["character"]=="Hero",studio
        tool("setup_scene")
        data=tool("inspect_scene"); assert any(o["name"]=="Hero_Rig" and len(o["bones"])==13 for o in data["result"]["objects"])
        preview=tool("render_preview",resolution=128,view="three_quarter",frame=7)
        texture_dir=Path(preview["result"]["image"]).parent/"smoke_pbr"; texture_dir.mkdir(exist_ok=True)
        shutil.copyfile(preview["result"]["image"],texture_dir/"cube_basecolor.png")
        pbr=tool("import_pbr_textures",object="Cube",directory=str(texture_dir))["result"]; assert pbr["textures"],pbr
        baked=tool("bake_texture",object="Cube",kind="diffuse",resolution=128)["result"]; assert Path(baked["image"]).is_file(),baked
        if args.animation_render:
            d=tool("render_animation",start=1,end=2,resolution=128); assert len(d["result"]["frames"])==2
        imported_glb=None
        for fmt in data["result"]["export_formats"]:
            d=tool("export_asset",format=fmt); f=Path(d["result"]["export"]); assert f.stat().st_size>0
            if fmt=="glb": assert f.read_bytes()[:4]==b"glTF"; imported_glb=f
        if "usd" not in data["result"]["export_formats"]:
            tool("export_asset",format="usd",fail=True); print("SKIP USD actual export: Blender build lacks USD",flush=True)
        s=tool("save_project"); assert Path(s["result"]["scene"]).is_file()
        assert imported_glb is not None
        project="import_"+uuid.uuid4().hex[:8]
        tool("new_scene")
        imported=tool("import_asset",path=str(imported_glb))["result"]
        assert imported["format"]=="glb" and imported["objects"],imported
finally:
    proc.stdin.close(); proc.wait(timeout=10)
print("PASS suite")
