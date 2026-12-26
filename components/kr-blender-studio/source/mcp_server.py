"""MCP JSON-RPC stdio server with isolated Blender jobs, Python standard library only."""
import base64,json,os,sys,subprocess,uuid,traceback
from pathlib import Path
from kr_blender.schema import reg,validate
ROOT=Path(__file__).resolve().parent
CONFIG=json.loads((ROOT/"runtime.json").read_text(encoding="utf-8-sig"))
STORE=Path(CONFIG["workspace"]).resolve()
BRIDGE=Path(CONFIG["bridge"]).resolve()
BLENDER=Path(CONFIG["blender"]).resolve()
VERSIONS={"2024-11-05","2025-03-26","2025-06-18","2025-11-25"}
def invoke(tool,a):
    validate(a,reg[tool][1])
    project=STORE/a["project"]; project.mkdir(parents=True,exist_ok=True)
    if project.resolve().parent!=STORE: raise ValueError("Project escapes workspace")
    lock=project/".lock"
    try: lock.mkdir()
    except FileExistsError: raise RuntimeError("Project is locked by another job; inspect before removing stale .lock")
    try:
        scene=project/"scene.blend"
        if scene.is_symlink(): raise ValueError("Scene symlink not supported")
        if tool=="new_scene" and scene.exists(): raise ValueError("Project already exists")
        if tool!="new_scene" and not scene.is_file(): raise ValueError("Create project with new_scene first")
        if tool=="save_project": return {"result":{"saved":True,"scene":str(scene)}}
        jobs=project/"jobs"; jobs.mkdir(exist_ok=True)
        if jobs.resolve().parent!=project: raise ValueError("Jobs directory escapes project")
        out=jobs/uuid.uuid4().hex; out.mkdir()
        job=out/"job.json"; job.write_text(json.dumps({"tool":tool,"args":a,"scene":str(scene)},ensure_ascii=False),encoding="utf-8")
        env=os.environ.copy()
        local=ROOT/"runtime"; local.mkdir(exist_ok=True)
        for k,d in {"TMP":"temp","TEMP":"temp","TMPDIR":"temp","BLENDER_USER_CONFIG":"blender-config","BLENDER_USER_SCRIPTS":"blender-scripts","BLENDER_USER_DATAFILES":"blender-data","PYTHONPYCACHEPREFIX":"pycache","XDG_CACHE_HOME":"cache","APPDATA":"appdata","LOCALAPPDATA":"localappdata"}.items():
            p=local/d; p.mkdir(exist_ok=True); env[k]=str(p)
        with (out/"blender.log").open("wb") as log:
            try: proc=subprocess.run([str(BRIDGE),str(BLENDER),str(ROOT/"worker.py"),str(job)],stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT,env=env,cwd=out,timeout=CONFIG.get("timeout",600))
            except subprocess.TimeoutExpired: raise RuntimeError(f"Blender timed out; log: {out/'blender.log'}")
        result_file=out/"result.json"
        if not result_file.exists(): raise RuntimeError(f"Blender failed ({proc.returncode}); log: {out/'blender.log'}")
        result=json.loads(result_file.read_text(encoding="utf-8"))
        if proc.returncode or "error" in result: raise RuntimeError(f"{result.get('error','Blender failed')}; log: {out/'blender.log'}")
        if reg[tool][2]:
            if not (out/"next.blend").is_file(): raise RuntimeError("Missing .blend output")
            os.replace(out/"next.blend",scene)
        return {"result":result["result"],"scene":str(scene),"job":str(out)}
    finally: lock.rmdir()
def reply(msg): print(json.dumps(msg,ensure_ascii=True,allow_nan=False),flush=True)
def handle(m):
    if not isinstance(m,dict) or m.get("jsonrpc")!="2.0": return None,{"code":-32600,"message":"Invalid Request"}
    method=m.get("method"); p=m.get("params",{})
    if "id" not in m: return None,None
    if not isinstance(p,dict): return None,{"code":-32602,"message":"Invalid params"}
    if method=="initialize":
        v=p.get("protocolVersion")
        return {"protocolVersion":v if v in VERSIONS else "2025-06-18","capabilities":{"tools":{"listChanged":False}},"serverInfo":{"name":"kr-blender-studio","version":"1.0.0"}},None
    if method=="ping": return {},None
    if method=="tools/list":
        return {"tools":[{"name":n,"description":d,"inputSchema":s} for n,(d,s,_) in reg.items()]},None
    if method=="tools/call":
        try:
            n=p.get("name")
            if n not in reg: return None,{"code":-32602,"message":"Unknown tool"}
            result=invoke(n,p.get("arguments",{}))
            content=[{"type":"text","text":json.dumps(result,ensure_ascii=False)}]
            if n=="render_preview":
                b=Path(result["result"]["image"]).read_bytes()
                content.append({"type":"image","mimeType":"image/png","data":base64.b64encode(b).decode("ascii")})
            return {"content":content,"isError":False},None
        except Exception as exc:
            return {"content":[{"type":"text","text":str(exc)}],"isError":True},None
    return None,{"code":-32601,"message":"Method not found"}
def main():
    for line in sys.stdin.buffer:
        try:
            if len(line)>16*1024*1024: raise ValueError("Request too large")
            m=json.loads(line); result,error=handle(m)
            if isinstance(m,dict) and "id" not in m and error is None: continue
            r={"jsonrpc":"2.0","id":m.get("id") if isinstance(m,dict) else None}
            r["error" if error else "result"]=error if error else result
            reply(r)
        except Exception:
            traceback.print_exc(file=sys.stderr); reply({"jsonrpc":"2.0","id":None,"error":{"code":-32700,"message":"Invalid JSON or request"}})
if __name__=="__main__": main()
