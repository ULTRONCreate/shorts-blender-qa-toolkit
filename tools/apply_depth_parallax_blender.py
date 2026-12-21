"""Apply Photo-to-3D Depth Parallax in Blender 5.x.

Loads any image + its matching grayscale depth PNG onto a subdivided plane
with a Displace modifier and sets up a subtle Rain-Alley style 2.5D parallax
camera rig (Blender 5.x safe: no mat.use_nodes, no action.fcurves).

Usage (headless):
  blender --background --python 02_tools/apply_depth_parallax_blender.py -- \
    --image path/to/scene.png \
    --depth path/to/scene_depth.png \
    --strength 0.65 \
    --subdivisions 6 \
    --save-blend path/to/parallax.blend
"""
import argparse
import os
import sys


def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    ap = argparse.ArgumentParser(description="Create a displaced 2.5D depth-parallax plane in Blender.")
    ap.add_argument("--image", required=True, help="Color image path")
    ap.add_argument("--depth", required=True, help="Grayscale depth PNG path")
    ap.add_argument("--strength", type=float, default=0.65, help="Displace modifier strength (meters)")
    ap.add_argument("--mid-level", type=float, default=0.5, help="Displace mid-level (0.0-1.0)")
    ap.add_argument("--subdivisions", type=int, default=6, help="Simple Subdivision levels (1-8)")
    ap.add_argument("--height", type=float, default=4.0, help="Plane world height in meters")
    ap.add_argument("--frames", type=int, default=180, help="Parallax camera move length in frames")
    ap.add_argument("--parallax-x", type=float, default=0.45, help="Horizontal camera sway (meters)")
    ap.add_argument("--dolly-y", type=float, default=0.55, help="Push-in camera dolly (meters)")
    ap.add_argument("--save-blend", default="", help="Optional .blend output path")
    ap.add_argument("--render-frame", default="", help="Optional PNG path to render frame 1 preview")
    ap.add_argument("--clear", action="store_true", help="Clear existing scene before building")
    return ap.parse_args(argv)


def build_depth_parallax(args):
    import bmesh
    import bpy

    if not os.path.isfile(args.image):
        raise FileNotFoundError(f"Image not found: {args.image}")
    if not os.path.isfile(args.depth):
        raise FileNotFoundError(f"Depth map not found: {args.depth}")

    if args.clear:
        bpy.ops.wm.read_factory_settings(use_empty=True)

    scene = bpy.context.scene
    color_img = bpy.data.images.load(os.path.abspath(args.image), check_existing=True)
    color_img.alpha_mode = "STRAIGHT"
    depth_img = bpy.data.images.load(os.path.abspath(args.depth), check_existing=True)
    try:
        depth_img.colorspace_settings.name = "Non-Color"
    except Exception:
        pass

    px_w, px_h = max(1, color_img.size[0]), max(1, color_img.size[1])
    h_m = float(args.height)
    w_m = h_m * (float(px_w) / float(px_h))

    # Build vertical plane facing -Y (camera sits at negative Y looking toward +Y)
    mesh = bpy.data.meshes.new("DepthParallaxPlane_Mesh")
    bm = bmesh.new()
    hw, hh = w_m * 0.5, h_m * 0.5
    v0 = bm.verts.new((-hw, 0.0, -hh))
    v1 = bm.verts.new((+hw, 0.0, -hh))
    v2 = bm.verts.new((+hw, 0.0, +hh))
    v3 = bm.verts.new((-hw, 0.0, +hh))
    face = bm.faces.new((v0, v1, v2, v3))
    uv_layer = bm.loops.layers.uv.new("UVMap")
    for loop, uv in zip(face.loops, [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]):
        loop[uv_layer].uv = uv
    bm.to_mesh(mesh)
    bm.free()

    plane = bpy.data.objects.new("DepthParallaxPlane", mesh)
    bpy.context.collection.objects.link(plane)
    plane.location = (0.0, 0.0, 0.0)

    # Subdivision Surface (SIMPLE keeps exact UV border alignment)
    subsurf = plane.modifiers.new(name="DepthSubsurf", type="SUBSURF")
    subsurf.subdivision_type = "SIMPLE"
    lvl = max(1, min(8, int(args.subdivisions)))
    subsurf.levels = min(lvl, 5)
    subsurf.render_levels = lvl

    # Image texture + Displace modifier along local -Y (toward camera for bright=near)
    disp_tex = bpy.data.textures.new(name="DepthMapTexture", type="IMAGE")
    disp_tex.image = depth_img
    disp_tex.extension = "EXTEND"

    displace = plane.modifiers.new(name="DepthDisplace", type="DISPLACE")
    displace.texture = disp_tex
    displace.texture_coords = "UV"
    displace.uv_layer = "UVMap"
    displace.direction = "NORMAL"
    displace.mid_level = float(args.mid_level)
    displace.strength = -float(args.strength)  # Bright=near pulls toward camera (-Y)

    # Unlit emissive material preserves original photographic color fidelity
    mat = bpy.data.materials.new(name="Mat_DepthParallax")
    nt = mat.node_tree
    if nt is not None:
        bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None) or nt.nodes.new(
            "ShaderNodeBsdfPrincipled"
        )
        tex_node = nt.nodes.new("ShaderNodeTexImage")
        tex_node.image = color_img
        tex_node.extension = "EXTEND"
        bsdf.inputs["Base Color"].default_value = (0.0, 0.0, 0.0, 1.0)
        bsdf.inputs["Specular IOR Level"].default_value = 0.0
        bsdf.inputs["Emission Strength"].default_value = 1.0
        nt.links.new(tex_node.outputs["Color"], bsdf.inputs["Emission Color"])
        nt.links.new(tex_node.outputs["Alpha"], bsdf.inputs["Alpha"])
        if hasattr(mat, "surface_render_method"):
            mat.surface_render_method = "DITHERED"
    plane.data.materials.append(mat)

    # Camera + Track-To Empty for effortless 2.5D Rain-Alley style parallax
    target = bpy.data.objects.new("ParallaxTarget", None)
    target.location = (0.0, 0.0, 0.0)
    bpy.context.collection.objects.link(target)

    cam_data = bpy.data.cameras.new("ParallaxCamera")
    cam_data.lens = 38.0
    cam_data.sensor_fit = "VERTICAL"
    cam_data.sensor_height = 36.0
    cam_obj = bpy.data.objects.new("ParallaxCamera", cam_data)
    bpy.context.collection.objects.link(cam_obj)

    trk = cam_obj.constraints.new(type="TRACK_TO")
    trk.target = target
    trk.track_axis = "TRACK_NEGATIVE_Z"
    trk.up_axis = "UP_Y"

    dist_y = -max(3.0, h_m * 1.15)
    f_end = max(2, int(args.frames))
    scene.frame_start = 1
    scene.frame_end = f_end
    cam_obj.location = (-float(args.parallax_x), dist_y, 0.05)
    cam_obj.keyframe_insert(data_path="location", frame=1)
    cam_obj.location = (float(args.parallax_x), dist_y + float(args.dolly_y), -0.05)
    cam_obj.keyframe_insert(data_path="location", frame=f_end)

    scene.camera = cam_obj
    scene.render.resolution_x = px_w
    scene.render.resolution_y = px_h
    scene.view_settings.view_transform = "Standard"

    enum_ids = [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items]
    scene.render.engine = (
        "BLENDER_EEVEE"
        if "BLENDER_EEVEE" in enum_ids
        else ("BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in enum_ids else enum_ids[0])
    )

    if args.save_blend:
        out_blend = os.path.abspath(args.save_blend)
        os.makedirs(os.path.dirname(out_blend), exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=out_blend)
        print(f"[PARALLAX BLEND SAVED] {out_blend}", flush=True)

    if args.render_frame:
        out_png = os.path.abspath(args.render_frame)
        os.makedirs(os.path.dirname(out_png), exist_ok=True)
        if hasattr(scene.render.image_settings, "media_type"):
            scene.render.image_settings.media_type = "IMAGE"
        scene.render.image_settings.file_format = "PNG"
        scene.frame_set(1)
        scene.render.filepath = out_png
        bpy.ops.render.render(write_still=True)
        print(f"[PARALLAX PREVIEW] {out_png}", flush=True)

    print(
        f"[PARALLAX READY] plane={w_m:.2f}x{h_m:.2f}m | subdiv={lvl} | strength={args.strength} | frames=1..{f_end}",
        flush=True,
    )


def main():
    build_depth_parallax(parse_args())


if __name__ == "__main__":
    main()
