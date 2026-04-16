from __future__ import annotations

from pathlib import Path
from typing import Any

from bodypaint_processor.glb import collect_positions
from bodypaint_processor.manifest import BodyPaintManifest


def _round_vec(values: list[float] | tuple[float, ...]) -> list[float]:
    return [round(float(value), 6) for value in values]


def _confidence_from_size(size: list[float], axis_index: int) -> float:
    largest = max(size) if size else 0.0
    value = size[axis_index] if axis_index < len(size) else 0.0
    if largest <= 0:
        return 0.0
    return round(max(0.0, min(1.0, value / largest)), 4)


def build_analysis(
    *,
    manifest: BodyPaintManifest,
    normalized_glb: Path,
    painted_glb: Path,
) -> dict[str, Any]:
    positions = collect_positions(normalized_glb)
    if positions:
        mins = [min(item[i] for item in positions) for i in range(3)]
        maxs = [max(item[i] for item in positions) for i in range(3)]
        centroid = [
            sum(item[i] for item in positions) / len(positions)
            for i in range(3)
        ]
    else:
        mins = [0.0, 0.0, 0.0]
        maxs = [0.0, 0.0, 0.0]
        centroid = [0.0, 0.0, 0.0]
    center = [(mins[i] + maxs[i]) / 2.0 for i in range(3)]
    size = [maxs[i] - mins[i] for i in range(3)]
    confidence = {
        "up": _confidence_from_size(size, 1),
        "right": _confidence_from_size(size, 0),
        "front": _confidence_from_size(size, 2),
    }
    partitions = [
        {"id": "upper", "type": "axis_half", "axis": "up", "normal": [0, 1, 0], "threshold": center[1], "side": "positive", "color": [0.95, 0.25, 0.25, 1]},
        {"id": "lower", "type": "axis_half", "axis": "up", "normal": [0, 1, 0], "threshold": center[1], "side": "negative", "color": [0.20, 0.42, 0.95, 1]},
        {"id": "right", "type": "axis_half", "axis": "right", "normal": [1, 0, 0], "threshold": center[0], "side": "positive", "color": [0.20, 0.70, 0.45, 1]},
        {"id": "left", "type": "axis_half", "axis": "right", "normal": [1, 0, 0], "threshold": center[0], "side": "negative", "color": [0.58, 0.48, 0.90, 1]},
        {"id": "front", "type": "axis_half", "axis": "front", "normal": [0, 0, 1], "threshold": center[2], "side": "positive", "color": [0.95, 0.72, 0.18, 1]},
        {"id": "back", "type": "axis_half", "axis": "front", "normal": [0, 0, 1], "threshold": center[2], "side": "negative", "color": [0.45, 0.82, 0.92, 1]},
    ]
    return {
        "version": "0.1",
        "source": {
            "manifest_path": str(manifest.path),
            "source_model": str(manifest.source_model_path()),
            "sample_id": manifest.sample_id,
            "package_id": manifest.package_id,
        },
        "bounds": {
            "min": _round_vec(mins),
            "max": _round_vec(maxs),
            "center": _round_vec(center),
            "size": _round_vec(size),
        },
        "centroid": _round_vec(centroid),
        "canonical_axes": {
            "up": [0, 1, 0],
            "right": [1, 0, 0],
            "front": [0, 0, 1],
        },
        "confidence": confidence,
        "partitions": partitions,
        "outputs": {
            "normalized_glb": str(normalized_glb),
            "painted_glb": str(painted_glb),
        },
    }

