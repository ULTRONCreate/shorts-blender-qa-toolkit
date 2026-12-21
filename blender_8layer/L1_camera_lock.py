"""Layer 1: Lock vertical 9:16 4K60 render settings, camera rig, and look-at target."""
import bpy


def get_or_create_collection(name: str):
    if name in bpy.data.collections:
        return bpy.data.collections[name]
    col = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(col)
    return col


def run(cfg: dict):
    scene = bpy.context.scene
    scene.render.resolution_x = cfg["res_x"]
    scene.render.resolution_y = cfg["res_y"]
    scene.render.resolution_percentage = 100
    scene.render.fps = cfg["fps"]
    scene.frame_start = cfg["frame_start"]
    scene.frame_end = cfg["frame_end"]

    col = get_or_create_collection("L1_CAMERA")
    target = bpy.data.objects.get("CAM_TARGET")
    if target is None:
        target = bpy.data.objects.new("CAM_TARGET", None)
        col.objects.link(target)
    target.location = cfg["camera_target"]

    cam_obj = bpy.data.objects.get("MAIN_CAM")
    if cam_obj is None:
        cam_data = bpy.data.cameras.new("MAIN_CAM_DATA")
        cam_obj = bpy.data.objects.new("MAIN_CAM", cam_data)
        col.objects.link(cam_obj)
    cam_obj.location = cfg["camera_location"]
    cam_obj.data.lens = cfg["camera_lens_mm"]
    cam_obj.data.dof.use_dof = True
    cam_obj.data.dof.focus_object = target
    cam_obj.data.dof.aperture_fstop = cfg["camera_dof_fstop"]

    track = cam_obj.constraints.get("CAM_TRACK") or cam_obj.constraints.new(type="TRACK_TO")
    track.name = "CAM_TRACK"
    track.target = target
    track.track_axis = "TRACK_NEGATIVE_Z"
    track.up_axis = "UP_Y"
    scene.camera = cam_obj
    print("[L1] Camera locked:", cfg["res_x"], "x", cfg["res_y"], "@", cfg["fps"], "fps")
