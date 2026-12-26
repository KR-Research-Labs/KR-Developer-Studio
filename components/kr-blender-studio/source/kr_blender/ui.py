"""Optional interactive add-on: operate on the open scene, no network listener."""
import bpy
from pathlib import Path
from .engine import execute
class KR_OT_inspect(bpy.types.Operator):
    bl_idname="kr_studio.inspect"; bl_label="Inspect scene"
    def execute(self,context):
        dat=execute("inspect_scene",{"project":"Interactive"},Path("."))
        self.report({"INFO"},f"{len(dat['objects'])} objects; frames {dat['frame_range']}")
        return {"FINISHED"}
class KR_OT_character(bpy.types.Operator):
    bl_idname="kr_studio.character"; bl_label="Add stylized humanoid"; bl_options={"REGISTER","UNDO"}
    def execute(self,context):
        try:
            n="KR_Humanoid"; i=1
            while bpy.data.objects.get(n) or bpy.data.objects.get(n+"_Rig"):
                n=f"KR_Humanoid_{i}"; i+=1
            execute("create_character",{"project":"Interactive","name":n},Path("."))
            return {"FINISHED"}
        except Exception as exc:
            self.report({"ERROR"},str(exc)); return {"CANCELLED"}
class KR_PT_studio(bpy.types.Panel):
    bl_label="KR Blender Studio"; bl_idname="KR_PT_studio"; bl_space_type="VIEW_3D"; bl_region_type="UI"; bl_category="KR Studio"
    def draw(self,context):
        self.layout.operator("kr_studio.character"); self.layout.operator("kr_studio.inspect")
classes=(KR_OT_inspect,KR_OT_character,KR_PT_studio)
