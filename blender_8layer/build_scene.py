"""Sequential 8-Layer Blender Scene Runner. Supports --only L5 for fast single-layer rebuilds."""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from config import CONFIG
import L1_camera_lock
import L2_stage_geometry
import L3_surface_shaders
import L4_grime_wet_detail
import L5_light_linking
import L6_atmosphere_depth
import L7_dynamic_props
import L8_bloom_grade

LAYERS = [
    ("L1", L1_camera_lock),
    ("L2", L2_stage_geometry),
    ("L3", L3_surface_shaders),
    ("L4", L4_grime_wet_detail),
    ("L5", L5_light_linking),
    ("L6", L6_atmosphere_depth),
    ("L7", L7_dynamic_props),
    ("L8", L8_bloom_grade),
]


def main():
    only = None
    if "--only" in sys.argv:
        idx = sys.argv.index("--only")
        if idx + 1 < len(sys.argv):
            only = sys.argv[idx + 1].upper()
    for code, mod in LAYERS:
        if only is None or only == code:
            mod.run(CONFIG)


if __name__ == "__main__":
    main()
