bl_info={"name":"KR Blender Studio","author":"KR Research Labs","version":(1,0,0),"blender":(4,3,0),"location":"View3D > Sidebar > KR Studio","category":"3D View"}
def register():
    import bpy
    from . import ui
    for cls in ui.classes: bpy.utils.register_class(cls)
def unregister():
    import bpy
    from . import ui
    for cls in reversed(ui.classes): bpy.utils.unregister_class(cls)
