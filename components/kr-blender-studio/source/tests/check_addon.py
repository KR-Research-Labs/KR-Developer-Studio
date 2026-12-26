import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import bpy,kr_blender
kr_blender.register()
assert bpy.ops.kr_studio.character.poll()
assert bpy.ops.kr_studio.character()=={"FINISHED"}
assert bpy.data.objects.get("KR_Humanoid_Rig") is not None
assert bpy.ops.kr_studio.inspect()=={"FINISHED"}
kr_blender.unregister()
print("PASS Add-on register, create, inspect, unregister")
