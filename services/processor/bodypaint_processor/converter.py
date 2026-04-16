from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path

from bodypaint_processor.errors import BlenderUnavailableError, UnsupportedFormatError


def resolve_blender(blender_exe: str | None = None) -> Path | None:
    candidates = [
        blender_exe,
        os.environ.get("BODYPAINT_BLENDER_EXE"),
        shutil.which("blender"),
    ]
    for candidate in candidates:
        if not candidate:
            continue
        path = Path(candidate).expanduser()
        if path.exists():
            return path.resolve()
    return None


def convert_to_glb(source: Path, destination: Path, *, blender_exe: str | None = None) -> None:
    ext = source.suffix.lower()
    destination.parent.mkdir(parents=True, exist_ok=True)
    if ext == ".glb":
        shutil.copy2(source, destination)
        return
    if ext == ".pmx":
        raise UnsupportedFormatError(
            "unsupported_pmx_without_addon",
            "PMX conversion requires a Blender PMX addon and is not enabled in BodyPaint V0.1.",
        )
    if ext not in {".fbx", ".obj"}:
        raise UnsupportedFormatError("unsupported_source_format", f"Unsupported source format: {ext or '<none>'}")

    blender = resolve_blender(blender_exe)
    if blender is None:
        raise BlenderUnavailableError(
            "blender_unavailable",
            "Blender is required for FBX/OBJ conversion. Set --blender-exe or BODYPAINT_BLENDER_EXE.",
        )

    script_path = Path(__file__).with_name("blender_convert.py")
    result = subprocess.run(
        [str(blender), "--background", "--python", str(script_path), "--", str(source), str(destination)],
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode != 0:
        raise RuntimeError(result.stderr.strip() or result.stdout.strip() or "Blender conversion failed")

