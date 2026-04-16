from __future__ import annotations

import json
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from bodypaint_processor.cli import main
from bodypaint_processor.converter import resolve_blender
from bodypaint_processor.glb import make_minimal_glb, read_glb
from bodypaint_processor.manifest import load_manifest
from bodypaint_processor.processor import process_manifest


class ProcessorTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.root = Path(self.temp_dir.name) / "bodypaint-packet"
        self.package_dir = self.root / "assets" / "pkg_hero"
        self.source_dir = self.package_dir / "source"
        self.source_dir.mkdir(parents=True)
        self.source_glb = self.source_dir / "hero.glb"
        make_minimal_glb(
            self.source_glb,
            [
                (-0.5, 0.0, -0.2),
                (0.5, 0.0, 0.2),
                (0.0, 1.8, 0.0),
            ],
        )
        self.manifest_path = self.package_dir / "bodypaint_input_manifest.json"
        self.manifest_path.write_text(
            json.dumps(
                {
                    "export_contract_version": "toy-yard-bodypaint-0.1",
                    "sample_id": "sample_hero",
                    "package_id": "pkg_hero",
                    "source_model": {
                        "staged_path": "assets/pkg_hero/source/hero.glb",
                        "raw_path": str(self.source_glb),
                    },
                    "expected_outputs": {
                        "normalized_glb": "outputs/model.glb",
                        "painted_glb": "outputs/model.bodypaint.glb",
                        "analysis_json": "outputs/bodypaint.analysis.json",
                        "manual_overrides": "outputs/bodypaint.manual-overrides.json",
                        "engineering_mask": "outputs/bodypaint.engineering-mask.png",
                    },
                }
            ),
            encoding="utf-8",
        )

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def test_manifest_resolves_staged_source_and_outputs(self) -> None:
        manifest = load_manifest(self.manifest_path)

        self.assertEqual(manifest.source_model_path(), self.source_glb.resolve())
        self.assertEqual(manifest.output_path("painted_glb"), (self.package_dir / "outputs" / "model.bodypaint.glb").resolve())

    def test_glb_passthrough_analysis_and_painted_vertex_colors(self) -> None:
        result = process_manifest(self.manifest_path)
        analysis = json.loads(Path(result["analysis_json"]).read_text(encoding="utf-8"))
        painted_gltf, _ = read_glb(result["painted_glb"])
        primitive_attrs = painted_gltf["meshes"][0]["primitives"][0]["attributes"]

        self.assertTrue(Path(result["normalized_glb"]).exists())
        self.assertTrue(Path(result["painted_glb"]).exists())
        self.assertEqual(analysis["version"], "0.1")
        self.assertEqual(analysis["source"]["package_id"], "pkg_hero")
        self.assertEqual(analysis["bounds"]["size"][1], 1.8)
        self.assertIn("COLOR_0", primitive_attrs)

    def test_missing_blender_for_fbx_writes_failure_report(self) -> None:
        fbx_path = self.source_dir / "hero.fbx"
        fbx_path.write_text("fbx", encoding="utf-8")
        payload = json.loads(self.manifest_path.read_text(encoding="utf-8"))
        payload["source_model"]["staged_path"] = "assets/pkg_hero/source/hero.fbx"
        payload["source_model"]["raw_path"] = str(fbx_path)
        self.manifest_path.write_text(json.dumps(payload), encoding="utf-8")

        with mock.patch("bodypaint_processor.converter.shutil.which", return_value=None):
            code = main(["process", "--manifest", str(self.manifest_path)])

        failure_path = self.package_dir / "outputs" / "bodypaint.process-failure.json"
        failure = json.loads(failure_path.read_text(encoding="utf-8"))
        self.assertEqual(code, 2)
        self.assertEqual(failure["error"]["code"], "blender_unavailable")

    def test_pmx_returns_explicit_unsupported_code(self) -> None:
        pmx_path = self.source_dir / "hero.pmx"
        pmx_path.write_text("pmx", encoding="utf-8")
        payload = json.loads(self.manifest_path.read_text(encoding="utf-8"))
        payload["source_model"]["staged_path"] = "assets/pkg_hero/source/hero.pmx"
        payload["source_model"]["raw_path"] = str(pmx_path)
        self.manifest_path.write_text(json.dumps(payload), encoding="utf-8")

        code = main(["process", "--manifest", str(self.manifest_path)])

        failure_path = self.package_dir / "outputs" / "bodypaint.process-failure.json"
        failure = json.loads(failure_path.read_text(encoding="utf-8"))
        self.assertEqual(code, 2)
        self.assertEqual(failure["error"]["code"], "unsupported_pmx_without_addon")

    def test_resolve_blender_prefers_explicit_existing_path(self) -> None:
        fake_blender = self.root / "blender.exe"
        fake_blender.write_text("exe", encoding="utf-8")

        self.assertEqual(resolve_blender(str(fake_blender)), fake_blender.resolve())


if __name__ == "__main__":
    unittest.main()
