"""Create a standalone example character in a fresh project via MCP."""
import json,subprocess,sys,uuid
from pathlib import Path
root=Path(__file__).resolve().parents[1]
project="demo_"+uuid.uuid4().hex[:8]
proc=subprocess.Popen([sys.executable,"-B",str(root/"mcp_server.py")],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True,encoding="utf-8")
i=0
def rpc(method,params):
    global i
    i+=1; proc.stdin.write(json.dumps({"jsonrpc":"2.0","id":i,"method":method,"params":params})+"\n"); proc.stdin.flush()
    reply=json.loads(proc.stdout.readline()); assert reply["id"]==i and "error" not in reply,reply
    return reply["result"]
def tool(n,**a):
    r=rpc("tools/call",{"name":n,"arguments":{"project":project,**a}})
    assert not r["isError"],r
    return json.loads(r["content"][0]["text"])
try:
    rpc("initialize",{"protocolVersion":"2025-06-18","capabilities":{},"clientInfo":{"name":"demo","version":"1"}})
    proc.stdin.write('{"jsonrpc":"2.0","method":"notifications/initialized"}\n'); proc.stdin.flush()
    tool("new_scene")
    tool("create_character",name="KR_Scout",height=1.8,color=[.12,.32,.54,1])
    tool("walk_cycle",armature="KR_Scout_Rig",cycles=2)
    tool("setup_scene")
    a=tool("render_preview",view="three_quarter",resolution=384,frame=4)
    b=tool("render_preview",view="front",resolution=384,frame=1)
    c=tool("export_asset",format="glb")
    print(json.dumps({"scene":a["scene"],"three_quarter":a["result"]["image"],"front":b["result"]["image"],"glb":c["result"]["export"]}))
finally:
    proc.stdin.close(); proc.wait(timeout=10)
