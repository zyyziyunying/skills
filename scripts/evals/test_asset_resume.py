"""Offline CLI regression tests for the Tripo journal and download gates."""
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2] /
                       "skills/threejs/threejs-3d-generator/scripts"))
import threejs_3d_asset as asset


class AssetResume(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.journal = self.root / "job.json"
        self.task = {"task_id": "accepted", "status": "success", "output": {}}
        self.calls = []
        def request(key, method, path, payload=None):
            self.calls.append(method)
            return {"data": self.task}
        for handle in (patch.object(asset, "json_request", request),
                       patch.object(asset, "request_once", return_value=(b"fixture", {}))):
            handle.start()
            self.addCleanup(handle.stop)

    def cli(self, *args):
        argv = ["asset", *map(str, args), "--api-key", "dummy"]
        if args[0] != "resume":
            argv += ["--checkpoint", str(self.journal), "--out-dir", str(self.root)]
        with patch.object(sys, "argv", argv), patch("sys.stdout", io.StringIO()), patch("sys.stderr", io.StringIO()):
            return asset.main()

    def test_signed_postprocess_url(self):
        self.check_input("https://example.invalid/hero.glb?signature=fixture")

    def test_opaque_file_token(self):
        self.check_input("opaque-token-fixture")

    def check_input(self, value):
        self.assertEqual(self.cli("postprocess", "--type", "conversion", "--input", value,
                                  "--format", "GLB"), 0)
        self.assertNotIn(value, self.journal.read_text())
        self.task["output"]["model_url"] = "https://example.invalid/model.glb"
        self.assertEqual(self.cli("resume", self.journal), 0)
        self.assertEqual(self.calls, ["POST", "GET"])

    def test_missing_model_then_safe_resume(self):
        self.assertEqual(self.cli("text", "--prompt", "test", "--wait", "--download"), 1)
        data = json.loads(self.journal.read_text())
        self.assertFalse(data["stages"]["task"].get("downloads_complete"))
        # An older helper could mark an empty download complete.
        data["stages"]["task"]["downloads_complete"] = True
        self.journal.write_text(json.dumps(data))
        self.task["output"]["rendered_image_url"] = "https://example.invalid/preview.png"
        self.assertEqual(self.cli("resume", self.journal), 1)
        self.task["output"]["model_url"] = "https://example.invalid/model.glb"
        self.assertEqual(self.cli("resume", self.journal), 0)
        self.assertEqual(self.cli("resume", self.journal), 0)
        self.assertEqual(self.calls, ["POST", "GET", "GET", "GET"])
        self.assertTrue((self.root / "accepted-model.glb").is_file())

    def test_uncertain_postprocess_reconciles_by_fingerprint_without_resubmitting(self):
        with patch.object(asset, "submit_task", side_effect=asset.TripoError("lost", "unknown_submission")):
            self.assertEqual(self.cli("postprocess", "--type", "conversion", "--input", "source",
                                      "--format", "GLB"), 1)
        self.assertEqual(self.cli("resume", self.journal, "--input", "source"), 1)
        self.task["input"] = "different"
        self.assertEqual(self.cli("resume", self.journal, "--task-id", "accepted"), 1)
        self.task["input"] = "source"
        self.task["output"]["model_url"] = "https://example.invalid/model.glb"
        self.assertEqual(self.cli("resume", self.journal, "--task-id", "accepted"), 0)
        self.assertNotIn("POST", self.calls)

    def test_rig_check_has_no_model(self):
        self.task["output"] = {"riggable": False}
        self.assertEqual(self.cli("postprocess", "--type", "rig-check", "--input", "parent",
                                  "--wait", "--download"), 0)


if __name__ == "__main__":
    unittest.main()
