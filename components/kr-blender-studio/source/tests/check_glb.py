"""Inspect GLB JSON and re-import with Blender to verify rig/animation survival."""
import json,struct,sys
from pathlib import Path
import bpy
p=Path(sys.argv[sys.argv.index("--")+1])
raw=p.read_bytes()
magic,version,length=struct.unpack_from("<4sII",raw)
assert magic==b"glTF" and version==2 and length==len(raw)
size,kind=struct.unpack_from("<II",raw,12); assert kind==0x4e4f534a
doc=json.loads(raw[20:20+size])
assert doc.get("skins") and doc.get("animations"),"Missing skin/animation"
bpy.ops.object.select_all(action="SELECT"); bpy.ops.object.delete(use_global=False)
bpy.ops.import_scene.gltf(filepath=str(p))
rigs=[o for o in bpy.context.scene.objects if o.type=="ARMATURE"]
assert rigs and any(len(o.data.bones)>=13 for o in rigs)
assert len(bpy.data.actions)>0
print("PASS GLB reimport",len(rigs),"rigs",len(bpy.data.actions),"actions")
