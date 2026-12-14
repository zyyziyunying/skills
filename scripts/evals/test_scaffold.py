"""Exercise scaffold destination checks without installing dependencies."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPT = (Path(__file__).resolve().parents[2] /
          "skills/threejs/threejs-gameplay-systems/scripts/create_threejs_game.py")


class Scaffold(unittest.TestCase):
    def test_force_checks_before_any_copy(self):
        for kind in ("file", "folder", "hardlink", "dangling"):
            with self.subTest(kind=kind), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                game = root / "game"
                game.mkdir()
                outside = root / "outside"
                if kind == "folder":
                    outside.mkdir()
                    (game / "src").symlink_to(outside)
                else:
                    if kind != "dangling":
                        outside.write_text("original")
                    dest = game / "package.json"
                    if kind == "hardlink":
                        dest.hardlink_to(outside)
                    else:
                        dest.symlink_to(outside)
                result = subprocess.run([sys.executable, str(SCRIPT), str(game), "--force"],
                                        capture_output=True)
                self.assertNotEqual(result.returncode, 0)
                self.assertFalse((game / "index.html").exists())
                if kind == "folder":
                    self.assertEqual(list(outside.iterdir()), [])
                elif kind == "dangling":
                    self.assertFalse(outside.exists())
                else:
                    self.assertEqual(outside.read_text(), "original")

    def test_force_keeps_unrelated_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            game = Path(tmp) / "My Game"
            game.mkdir()
            (game / "notes").write_text("keep")
            (game / "package.json").write_text("{}")
            subprocess.run([sys.executable, str(SCRIPT), str(game), "--force"],
                           capture_output=True, check=True)
            self.assertEqual((game / "notes").read_text(), "keep")
            self.assertEqual(json.loads((game / "package.json").read_text())["name"], "my-game")


if __name__ == "__main__":
    unittest.main()
