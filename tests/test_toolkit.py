"""Basic offline smoke tests for shorts-blender-qa-toolkit."""

import importlib.util
import py_compile
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BLENDER_DIR = ROOT / "blender_8layer"
TOOLS_DIR = ROOT / "tools"


def load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(mod)
    return mod


class TestToolkitStructure(unittest.TestCase):
    def test_expected_files_exist(self):
        expected = [
            BLENDER_DIR / "config.py",
            BLENDER_DIR / "build_scene.py",
            BLENDER_DIR / "L1_camera_lock.py",
            BLENDER_DIR / "L2_stage_geometry.py",
            BLENDER_DIR / "L3_surface_shaders.py",
            BLENDER_DIR / "L4_grime_wet_detail.py",
            BLENDER_DIR / "L5_light_linking.py",
            BLENDER_DIR / "L6_atmosphere_depth.py",
            BLENDER_DIR / "L7_dynamic_props.py",
            BLENDER_DIR / "L8_bloom_grade.py",
            TOOLS_DIR / "extract_reference_dna.py",
            TOOLS_DIR / "run_critic_qa.py",
            TOOLS_DIR / "photo_to_depth.py",
            TOOLS_DIR / "apply_depth_parallax_blender.py",
            TOOLS_DIR / "openverse_audio_search.py",
        ]
        for fp in expected:
            self.assertTrue(fp.is_file(), f"Missing expected file: {fp}")

    def test_all_python_files_compile(self):
        py_files = sorted(list(BLENDER_DIR.glob("*.py")) + list(TOOLS_DIR.glob("*.py")))
        self.assertGreaterEqual(len(py_files), 15)
        for fp in py_files:
            py_compile.compile(str(fp), doraise=True)

    def test_blender_config_values(self):
        cfg_mod = load_module("toolkit_config", BLENDER_DIR / "config.py")
        cfg = cfg_mod.CONFIG
        self.assertEqual(cfg["res_x"], 2160)
        self.assertEqual(cfg["res_y"], 3840)
        self.assertEqual(cfg["fps"], 60)

    def test_openverse_helpers(self):
        ov = load_module("openverse_audio_search", TOOLS_DIR / "openverse_audio_search.py")
        self.assertEqual(ov.ALLOWED_LICENSES, "cc0,pdm")
        self.assertEqual(ov.format_duration_ms(12500), "12.50s")
        self.assertEqual(ov.format_duration_ms(65200), "1m05.2s (65.20s)")
        self.assertEqual(ov.sanitize_filename("Cafe Ambience #1!"), "Cafe_Ambience_1")
        self.assertEqual(ov.infer_extension({"filetype": "wav"}, "https://example.com/a"), ".wav")

    def test_cli_help_flags(self):
        cases = [
            ("extract_reference_dna.py", ["--help"]),
            ("run_critic_qa.py", ["--help"]),
            ("photo_to_depth.py", ["--help"]),
            ("apply_depth_parallax_blender.py", ["--", "--help"]),
            ("openverse_audio_search.py", ["--help"]),
        ]
        for script, args in cases:
            res = subprocess.run(
                [sys.executable, str(TOOLS_DIR / script), *args],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(res.returncode, 0, f"{script} {args} failed: {res.stderr}")


if __name__ == "__main__":
    unittest.main()
