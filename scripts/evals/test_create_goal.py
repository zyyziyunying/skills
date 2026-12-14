"""Exercise the Goal creator through its public CLI in isolated directories."""

import html
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest


HELPER = (
    Path(__file__).resolve().parents[2]
    / "skills/goal-first-development/scripts/create_goal.py"
)


class CreateGoalTest(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name).resolve()

    def create(self, *args, success=True):
        result = subprocess.run(
            [sys.executable, str(HELPER), "--json", *args, "CSV 校验"],
            cwd=self.root,
            capture_output=True,
            text=True,
        )
        if success:
            self.assertEqual(result.returncode, 0, result.stderr)
            return json.loads(result.stdout)
        self.assertNotEqual(result.returncode, 0)

    def test_custom_destination_preserves_task_text_and_existing_file(self):
        path = Path("docs/发布 说明/goal.html")
        task = '将 "a  b" 和 "a\tb"\n分别转为 <a b> & 保留记录'
        result = self.create("--output", path, "--task", f"  {task}  ")
        target = self.root / path
        self.assertEqual(Path(result["goal_html_path"]), target)
        self.assertIsNone(result["shared_css_path"])
        self.assertFalse(result["shared_css_created"])
        self.assertEqual([p for p in self.root.rglob("*") if p.is_file()], [target])
        doc = target.read_text(encoding="utf-8")
        self.assertIn(html.escape(task), doc)
        self.assertNotIn("<link ", doc)
        self.assertNotIn("<table", doc)
        self.create("--output", target, success=False)
        self.assertEqual(target.read_text(encoding="utf-8"), doc)

    def test_default_path_reuses_styles_and_keeps_distinct_outcomes(self):
        first, second = '保留 "a  b"', '保留 "a b"'
        info = self.create("--slug", "spaces", "--task", first, "--task", second)
        doc = Path(info["goal_html_path"]).read_text(encoding="utf-8")
        self.assertLess(doc.index(html.escape(first)), doc.index(html.escape(second)))
        css = Path(info["shared_css_path"])
        self.assertTrue(info["shared_css_created"])
        css.write_text("/* project styles */", encoding="utf-8")
        again = self.create("--slug", "spaces")
        self.assertNotEqual(again["goal_html_path"], info["goal_html_path"])
        self.assertFalse(again["shared_css_created"])
        self.assertEqual(css.read_text(encoding="utf-8"), "/* project styles */")

    def test_default_path_rejects_links_before_writing(self):
        with TemporaryDirectory() as outside:
            dest = Path(outside)
            for name in ("goals", "goals/_shared", "goals/_shared/goal.css"):
                with self.subTest(name=name):
                    link = self.root / name
                    link.parent.mkdir(parents=True, exist_ok=True)
                    link.symlink_to(dest / "style" if link.suffix else dest)
                    try:
                        self.create("--slug", "test", success=False)
                        self.assertEqual(list(dest.iterdir()), [])
                    finally:
                        link.unlink()

    def test_invalid_inputs_do_not_create_files(self):
        self.create("--slug", "csv", "--output", "file.html", success=False)
        self.create("--output", "docs/file.html", "--task", " \t\n ", success=False)
        self.assertEqual(list(self.root.iterdir()), [])


if __name__ == "__main__":
    unittest.main()
