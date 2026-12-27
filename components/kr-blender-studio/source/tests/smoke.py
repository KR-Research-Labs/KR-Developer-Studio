import argparse,base64,json,subprocess,sys,uuid,struct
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
    names={x["name"] for x in rpc("tools/list")["tools"]}; assert len(names)==19 and "import_asset" in names,names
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
        tool("create_character",name="Hero",height=1.8)
        q=tool("validate_mesh",object="Hero")["result"][0]; assert q["weighted_vertices"]==q["vertices"] and q["degenerate_faces"]==0,q
        tool("create_armature",name="CustomRig",bones=[dict(name="root",head=[2,0,0],tail=[2,0,2])])
        tool("auto_weight",mesh="Cube",armature="CustomRig")
        tool("create_animation",object="CustomRig",bone="root",keys=[dict(frame=1,rotation=[0,0,0]),dict(frame=24,rotation=[0,0,20])])
        tool("walk_cycle",armature="Hero_Rig")
        tool("create_terrain",name="Ground",size=5,height=.1,resolution=16,seed=42)
        tool("setup_scene")
        data=tool("inspect_scene"); assert any(o["name"]=="Hero_Rig" and len(o["bones"])==13 for o in data["result"]["objects"])
        tool("render_preview",resolution=128,view="three_quarter",frame=7)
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
