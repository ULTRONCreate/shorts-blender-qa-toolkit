"""Layer 4: Secondary micro-detail (procedural wet puddles & roughness breakup)."""
import bpy


def run(cfg: dict):
    mat = bpy.data.materials.get("MAT_STAGE_FLOOR")
    if not mat or not mat.use_nodes:
        return
    nt = mat.node_tree
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if not bsdf:
        return
    puddle_noise = nt.nodes.get("PUDDLE_NOISE") or nt.nodes.new("ShaderNodeTexNoise")
    puddle_noise.name = "PUDDLE_NOISE"
    puddle_noise.inputs["Scale"].default_value = 2.8
    puddle_noise.inputs["Detail"].default_value = 5.0

    ramp = nt.nodes.get("PUDDLE_RAMP") or nt.nodes.new("ShaderNodeValToRGB")
    ramp.name = "PUDDLE_RAMP"
    ramp.color_ramp.elements[0].position = 0.42
    ramp.color_ramp.elements[0].color = (0.04, 0.04, 0.04, 1.0)
    ramp.color_ramp.elements[1].position = 0.58
    r_val = max(0.15, cfg["floor_roughness_base"] - cfg["puddle_wetness"] * 0.25)
    ramp.color_ramp.elements[1].color = (r_val, r_val, r_val, 1.0)

    nt.links.new(puddle_noise.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Roughness"])
    print("[L4] Grime & wet puddle detail layered.")
