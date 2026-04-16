from __future__ import annotations

import sys
from pathlib import Path


def _args() -> tuple[Path, Path]:
    if "--" not in sys.argv:
        raise SystemExit("Expected -- <source> <destination>")
    tail = sys.argv[sys.argv.index("--") + 1 :]
    if len(tail) != 2:
        raise SystemExit("Expected exactly <source> <destination>")
    return Path(tail[0]), Path(tail[1])


def main() -> None:
    import bpy

    source, destination = _args()
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete()

    ext = source.suffix.lower()
    if ext == ".fbx":
        bpy.ops.import_scene.fbx(filepath=str(source))
    elif ext == ".obj":
        if hasattr(bpy.ops.wm, "obj_import"):
            bpy.ops.wm.obj_import(filepath=str(source))
        else:
            bpy.ops.import_scene.obj(filepath=str(source))
    else:
        raise SystemExit(f"Unsupported Blender conversion format: {ext}")

    destination.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.export_scene.gltf(filepath=str(destination), export_format="GLB")


if __name__ == "__main__":
    main()

