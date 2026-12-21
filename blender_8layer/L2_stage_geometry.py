"""Layer 2: Real-world scale architectural base geometry (floor & backdrop)."""
import bpy
import bmesh


def get_or_create_collection(name: str):
    if name in bpy.data.collections:
        return bpy.data.collections[name]
    col = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(col)
    return col


def make_plane(name: str, size_x: float, size_y: float, loc, rot, col):
    mesh = bpy.data.meshes.get(f"{name}_MESH") or bpy.data.meshes.new(f"{name}_MESH")
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=8, y_segments=8, size=0.5)
    for v in bm.verts:
        v.co.x *= size_x
        v.co.y *= size_y
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.get(name)
    if obj is None:
        obj = bpy.data.objects.new(name, mesh)
        col.objects.link(obj)
    else:
        obj.data = mesh
    obj.location = loc
    obj.rotation_euler = rot
    return obj


def run(cfg: dict):
    col = get_or_create_collection("L2_STAGE")
    s = cfg["floor_size"]
    make_plane("STAGE_FLOOR", s, s, (0.0, 0.0, 0.0), (0.0, 0.0, 0.0), col)
    make_plane("STAGE_BACKDROP", s, 6.0, (0.0, cfg["backdrop_distance"], 3.0), (1.5708, 0.0, 0.0), col)
    print("[L2] Stage geometry built.")
