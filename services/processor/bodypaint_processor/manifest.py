from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class BodyPaintManifest:
    path: Path
    payload: dict[str, Any]

    @property
    def profile_root(self) -> Path:
        return self.path.parent.parent.parent

    @property
    def package_root(self) -> Path:
        return self.path.parent

    @property
    def sample_id(self) -> str:
        return str(self.payload.get("sample_id") or "")

    @property
    def package_id(self) -> str:
        return str(self.payload.get("package_id") or "")

    @property
    def expected_outputs(self) -> dict[str, str]:
        raw = self.payload.get("expected_outputs") or {}
        return {str(key): str(value) for key, value in raw.items() if str(value)}

    def output_path(self, key: str) -> Path:
        rel = self.expected_outputs.get(key)
        if not rel:
            raise ValueError(f"Manifest missing expected_outputs.{key}: {self.path}")
        return (self.package_root / rel).resolve()

    def source_model_path(self) -> Path:
        source_model = self.payload.get("source_model") or {}
        staged = str(source_model.get("staged_path") or "").strip()
        raw = str(source_model.get("raw_path") or "").strip()
        if staged:
            staged_path = Path(staged)
            if not staged_path.is_absolute():
                staged_path = self.profile_root / staged_path
            if staged_path.exists():
                return staged_path.resolve()
        if raw:
            return Path(raw).expanduser().resolve()
        raise FileNotFoundError(f"Manifest does not identify a source model: {self.path}")


def load_manifest(path: str | Path) -> BodyPaintManifest:
    manifest_path = Path(path).expanduser().resolve()
    payload = json.loads(manifest_path.read_text(encoding="utf-8-sig"))
    if not isinstance(payload, dict):
        raise ValueError(f"Manifest root must be an object: {manifest_path}")
    return BodyPaintManifest(manifest_path, payload)

