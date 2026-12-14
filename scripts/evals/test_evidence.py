"""Verify current-run report identity and error evidence on disk."""
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] /
                       "skills/threejs/threejs-game-director/scripts"))
import check_evidence


class CaptureEvidence(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.manifest = self.root / "manifest.json"
        captures = []
        for mode in ("desktop", "mobile"):
            captures.append(dict(mode=mode, state=None, report=f"{mode}.json"))
            report = dict(runId="run", mode=mode, state=None, requestedState=None,
                          appliedState=None, screenshotPath=f"{mode}.png", result={"ok": True},
                          pageErrors=[], consoleErrors=[], pageErrorCount=0, consoleErrorCount=0)
            (self.root / f"{mode}.json").write_text(json.dumps(report))
            (self.root / f"{mode}.png").write_bytes(b"x" * 2048)
        self.manifest.write_text(json.dumps(dict(captures=captures, version=1, runId="run")))
        self.assertEqual(self.failures(), [])

    def failures(self):
        return check_evidence.check_manifest(self.root, self.manifest)[1]

    def test_shared_screenshot_or_error_count(self):
        mobile = self.root / "mobile.json"
        original = json.loads(mobile.read_text())
        for change in (dict(screenshotPath="desktop.png"), dict(pageErrorCount=1),
                       dict(consoleErrorCount=False)):
            with self.subTest(change=change):
                mobile.write_text(json.dumps({**original, **change}))
                self.assertTrue(self.failures())

    def test_shared_inode(self):
        mobile = self.root / "mobile.png"
        mobile.unlink()
        mobile.hardlink_to(self.root / "desktop.png")
        self.assertTrue(self.failures())


if __name__ == "__main__":
    unittest.main()
