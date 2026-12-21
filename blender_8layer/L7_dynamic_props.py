"""Layer 7: Hero/dynamic props container ready for whisper_words.json beat sync."""
import bpy


def get_or_create_collection(name: str):
    if name in bpy.data.collections:
        return bpy.data.collections[name]
    col = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(col)
    return col


def run(cfg: dict):
    col = get_or_create_collection("L7_HERO_PROPS")
    anchor = bpy.data.objects.get("HERO_ANCHOR")
    if anchor is None:
        anchor = bpy.data.objects.new("HERO_ANCHOR", None)
        col.objects.link(anchor)
    anchor.location = (0.0, 0.0, 0.0)
    print("[L7] Hero/dynamic props collection ready:", col.name)
