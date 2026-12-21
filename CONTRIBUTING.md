# Contributing

Thanks for contributing to `shorts-blender-qa-toolkit`!

## Guidelines
1. Keep scripts self-contained and dependency-light. Prefer Python stdlib where practical.
2. Never hardcode local machine paths, API keys, credentials, or private media.
3. Preserve Blender 5.x compatibility (avoid deprecated viewport-only `bpy.ops` assumptions when `bpy.data` works cleanly).
4. Format and verify all changes before opening a pull request:
   ```bash
   python -m py_compile blender_8layer/*.py tools/*.py tests/*.py
   python -m unittest discover -s tests -v
   ```
5. Do not commit heavy binaries (`.mp4`, `.wav`, `.mp3`, `.blend`, `.onnx`) or cache directories.

## Reporting Issues
Include your OS, Python version, Blender/FFmpeg version (when relevant), and the exact command and error output.
