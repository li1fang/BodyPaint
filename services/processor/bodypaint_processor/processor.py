from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from bodypaint_processor.analysis import build_analysis
from bodypaint_processor.converter import convert_to_glb
from bodypaint_processor.errors import BodyPaintError
from bodypaint_processor.glb import write_vertex_color_glb
from bodypaint_processor.manifest import BodyPaintManifest, load_manifest


def _write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def _failure_path(manifest: BodyPaintManifest) -> Path:
    return manifest.package_root / "outputs" / "bodypaint.process-failure.json"


def write_failure_report(manifest: BodyPaintManifest, *, code: str, message: str) -> Path:
    path = _failure_path(manifest)
    _write_json(
        path,
        {
            "version": "0.1",
            "status": "failed",
            "error": {"code": code, "message": message},
            "sample_id": manifest.sample_id,
            "package_id": manifest.package_id,
            "manifest_path": str(manifest.path),
        },
    )
    return path


def process_manifest(manifest_path: str | Path, *, blender_exe: str | None = None) -> dict[str, Any]:
    manifest = load_manifest(manifest_path)
    source_model = manifest.source_model_path()
    normalized_glb = manifest.output_path("normalized_glb")
    painted_glb = manifest.output_path("painted_glb")
    analysis_json = manifest.output_path("analysis_json")

    try:
        convert_to_glb(source_model, normalized_glb, blender_exe=blender_exe)
        write_vertex_color_glb(normalized_glb, painted_glb)
        analysis = build_analysis(manifest=manifest, normalized_glb=normalized_glb, painted_glb=painted_glb)
        _write_json(analysis_json, analysis)
    except BodyPaintError as exc:
        failure_path = write_failure_report(manifest, code=exc.code, message=str(exc))
        raise BodyPaintError(exc.code, f"{exc}; failure_report={failure_path}") from exc
    except Exception as exc:
        write_failure_report(manifest, code="processing_failed", message=str(exc))
        raise

    return {
        "status": "succeeded",
        "sample_id": manifest.sample_id,
        "package_id": manifest.package_id,
        "source_model": str(source_model),
        "normalized_glb": str(normalized_glb),
        "painted_glb": str(painted_glb),
        "analysis_json": str(analysis_json),
    }
