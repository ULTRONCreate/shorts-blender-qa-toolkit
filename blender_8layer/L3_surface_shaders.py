"""Layer 3: Procedural PBR base shaders (zero flat plastic)."""
import bpy


def build_floor_shader(cfg: dict):
    mat = bpy.data.materials.get("MAT_STAGE_FLOOR") or bpy.data.materials.new("MAT_STAGE_FLOOR")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    bump = nt.nodes.new("ShaderNodeBump")
    noise.inputs["Scale"].default_value = 14.0
    noise.inputs["Detail"].default_value = 8.0
    bsdf.inputs["Base Color"].default_value = cfg["floor_base_color"]
    bsdf.inputs["Roughness"].default_value = cfg["floor_roughness_base"]
    bump.inputs["Strength"].default_value = 0.12
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def run(cfg: dict):
    floor = bpy.data.objects.get("STAGE_FLOOR")
    if floor:
        mat = build_floor_shader(cfg)
        floor.data.materials.clear()
        floor.data.materials.append(mat)
    print("[L3] Procedural surface shaders assigned.")
