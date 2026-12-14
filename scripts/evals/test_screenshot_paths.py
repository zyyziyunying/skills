"""Check screenshot naming without capturing an actual desktop."""
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "skills/screenshot/scripts"))
import take_screenshot as shots


class ScreenshotPaths(unittest.TestCase):
    def test_same_second_different_names_but_explicit_paths_preserved(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(shots, "timestamp", return_value="fixed"):
            def output(path):
                return shots.resolve_output_path(path, "temp", "png", "Darwin")

            self.assertEqual(len({output(tmp) for _ in range(3)}), 3)
            self.assertNotEqual(output(None), output(None))
            explicit = Path(tmp) / "proof.png"
            self.assertEqual(output(str(explicit)), explicit)


if __name__ == "__main__":
    unittest.main()
