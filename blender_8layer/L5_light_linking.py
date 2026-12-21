"""Layer 5: Key & Rim lights with Blender Light Linking collection setup."""
import bpy


def get_or_create_collection(name: str):
    if name in bpy.data.collections:
        return bpy.data.collections[name]
    col = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(col)
    return col


def make_area_light(name: str, energy: float, color, loc, rot, size: float, col):
    obj = bpy.data.objects.get(name)
    if obj is None:
        ldata = bpy.data.lights.new(f"{name}_DATA", type="AREA")
        obj = bpy.data.objects.new(name, ldata)
        col.objects.link(obj)
    obj.data.energy = energy
    obj.data.color = color
    obj.data.size = size
    obj.location = loc
    obj.rotation_euler = rot
    return obj


def run(cfg: dict):
    col = get_or_create_collection("L5_LIGHTS")
    make_area_light("KEY_LIGHT", cfg["key_energy"], cfg["key_color"], (2.2, -2.5, 3.0), (0.85, 0.0, 0.65), 1.6, col)
    rim = make_area_light("RIM_LIGHT", cfg["rim_energy"], cfg["rim_color"], (-2.0, 1.8, 2.6), (1.1, 0.0, -2.35), 1.2, col)
    hero_col = bpy.data.collections.get("L7_HERO_PROPS")
    if hero_col and hasattr(rim, "light_linking"):
        rim.light_linking.receiver_collection = hero_col
    print("[L5] Key/Rim lighting & Light Linking configured.")
