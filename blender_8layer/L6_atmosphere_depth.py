"""Layer 6: World mood tint and subtle 3D volumetric haze for depth separation."""
import bpy


def run(cfg: dict):
    scene = bpy.context.scene
    world = scene.world or bpy.data.worlds.new("SHORTS_WORLD")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Color"].default_value = cfg["world_color"]
    bg.inputs["Strength"].default_value = 0.6
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])
    if cfg["fog_density"] > 0.0:
        vol = nt.nodes.new("ShaderNodeVolumeScatter")
        vol.inputs["Density"].default_value = cfg["fog_density"]
        vol.inputs["Anisotropy"].default_value = cfg["fog_anisotropy"]
        nt.links.new(vol.outputs["Volume"], out.inputs["Volume"])
    print("[L6] Atmosphere & depth fog configured.")
