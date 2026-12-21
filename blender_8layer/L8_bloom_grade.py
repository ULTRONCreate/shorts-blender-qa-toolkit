"""Layer 8: Blender 5.x Compositor Fog-Glow bloom and AgX filmic grade."""
import bpy


def run(cfg: dict):
    scene = bpy.context.scene
    scene.view_settings.view_transform = "AgX"
    try:
        scene.view_settings.look = cfg["look"]
    except Exception:
        pass
    scene.view_settings.exposure = cfg["exposure"]

    scene.use_nodes = True
    nt = getattr(scene, "compositing_node_group", None) or getattr(scene, "node_tree", None)
    if nt is None:
        print("[L8] Color management applied.")
        return

    rl = next((n for n in nt.nodes if n.type == "R_LAYERS"), None)
    comp = next((n for n in nt.nodes if n.type == "COMPOSITE"), None)
    if rl and comp:
        glare = nt.nodes.get("BLOOM_GLARE") or nt.nodes.new("CompositorNodeGlare")
        glare.name = "BLOOM_GLARE"
        if hasattr(glare, "glare_type"):
            glare.glare_type = "FOG_GLOW"
        if hasattr(glare, "threshold"):
            glare.threshold = cfg["bloom_threshold"]
        if hasattr(glare, "mix"):
            glare.mix = cfg["bloom_mix"]
        nt.links.new(rl.outputs["Image"], glare.inputs["Image"])
        nt.links.new(glare.outputs["Image"], comp.inputs["Image"])
    print("[L8] Bloom & AgX color grade configured.")
