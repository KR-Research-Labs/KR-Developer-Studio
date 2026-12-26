import sys,json,traceback
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import bpy
from kr_blender.engine import execute
from kr_blender.schema import reg
job=Path(sys.argv[sys.argv.index("--")+1])
data=json.loads(job.read_text(encoding="utf-8"))
try:
    scene=Path(data["scene"]); out=job.parent
    if data["tool"]!="new_scene":
        bpy.ops.wm.open_mainfile(filepath=str(scene),use_scripts=False)
    result=execute(data["tool"],data["args"],out)
    if reg[data["tool"]][2]:
        bpy.context.preferences.filepaths.save_version=0
        bpy.ops.wm.save_as_mainfile(filepath=str(out/"next.blend"),check_existing=False)
    (out/"result.json").write_text(json.dumps({"result":result},ensure_ascii=False),encoding="utf-8")
except Exception as exc:
    (job.parent/"result.json").write_text(json.dumps({"error":str(exc)}),encoding="utf-8")
    traceback.print_exc()
    raise
