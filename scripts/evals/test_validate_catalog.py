"""Offline catalog regressions in temporary skill trees."""
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
import unittest

from validate_catalog import ROOT, validate_catalog


class CatalogTests(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)

    def skill(self, folder, *, name=None, extra="", body="", description="A useful skill"):
        skill = self.root / folder
        skill.mkdir(parents=True, exist_ok=True)
        (skill / "SKILL.md").write_text(
            f"---\nname: {name or skill.name}\ndescription: {description}\n{extra}---\n{body}",
            encoding="utf-8",
        )
        return skill

    def errors(self):
        return "\n".join(validate_catalog(self.root))

    def test_metadata_and_duplicate_names(self):
        self.skill("sample")
        self.skill("group/sample")
        self.skill("wrong-folder", name="other", description="' '", extra="typo: true\n")
        issues = self.errors()
        for reason in ("duplicate", "directory", "description", "typo"):
            self.assertIn(reason, issues)

    def test_browser_consumers_in_grouped_flat_and_minimal_installs(self):
        for layout in ("grouped", "flat", "ui-visual-review", "playwright-interactive"):
            with self.subTest(layout=layout):
                install = self.root / layout
                shutil.copytree(ROOT / "playwright", install / "playwright")
                if layout in ("grouped", "flat"):
                    for entry in (ROOT / "threejs").glob("*/SKILL.md"):
                        location = entry.parent.relative_to(ROOT) if layout == "grouped" else entry.parent.name
                        shutil.copytree(entry.parent, install / location,
                                        ignore=shutil.ignore_patterns("assets", "scripts", "node_modules"))
                else:
                    shutil.copytree(ROOT / layout, install / layout)
                self.assertEqual(validate_catalog(install), [])
                runtime = install / "playwright/references/browser-runtime.md"
                runtime.unlink()
                consumer = "threejs-qa-release" if layout in ("grouped", "flat") else layout
                self.assertTrue(any(consumer in error and "browser-runtime.md" in error
                                    for error in validate_catalog(install)))

    def test_manual_invocation_policy_requires_a_boolean(self):
        skill = self.skill("manual")
        (skill / "agents").mkdir()
        config = skill / "agents/openai.yaml"
        config.write_text('policy:\n  allow_implicit_invocation: "false"\n')
        self.assertIn("allow_implicit_invocation", self.errors())
        config.write_text("policy:\n  allow_implicit_invocation: false\n")
        self.assertEqual("", self.errors())

    def test_upstream_exception_is_narrow(self):
        self.skill("flutter_scene/flutter_scene-kit", extra="version: 8\n")
        self.assertEqual("", self.errors())
        self.skill("flutter_scene/flutter_scene-extra", extra="version: 8\n")
        self.skill("flutter_scene-looks", extra="version: 4\n")
        self.skill("flutter_scene/flutter_scene-idioms", extra="version: true\n")
        self.skill("flutter_scene/flutter_scene-performance", extra="version: -1\n")
        self.skill("flutter_scene/flutter_scene-procedural", extra="version: 4\ntypo: true\n")
        self.skill("ordinary", extra="version: 1\n")
        issues = self.errors()
        for key in ("flutter_scene-extra", "flutter_scene-looks", "flutter_scene-idioms",
                    "flutter_scene-performance", "typo", "ordinary"):
            self.assertIn(key, issues)

    def test_broken_links_and_orphan_references(self):
        skill = self.skill("sample", body="[missing](gone.md) [bad](#missing) `references/lost.md`")
        (skill / "references").mkdir()
        (skill / "gone.md").mkdir()
        (skill / "references/orphan.md").touch()
        issues = self.errors()
        for key in ("gone.md", "#missing", "lost.md", "orphan.md"):
            self.assertIn(key, issues)

    def test_unreachable_reference_cycle_is_reported(self):
        skill = self.skill("sample")
        refs = skill / "references"
        refs.mkdir()
        (refs / "a.md").write_text("[B](b.md)")
        (refs / "b.md").write_text("[A](a.md)")
        issues = self.errors()
        self.assertIn("a.md", issues)
        self.assertIn("b.md", issues)

    def test_links_cross_skills_and_ignore_code_examples(self):
        self.skill("sample", body=(
            "[guide](../group/other/references/start.md#read-me)\n"
            "[site](https://example.com) `[example](missing.md)`\n"
            "```markdown\n[example](missing.md)\n```\n~~~\n`references/gone.md`\n~~~\n"
        ))
        other = self.skill("group/other", body="`references/start.md`")
        (other / "references").mkdir()
        (other / "references/start.md").write_text("# Read me\n[more](more%20info.md)")
        (other / "references/more info.md").touch()
        self.assertEqual("", self.errors())

    def test_ui_prompt_requires_an_exact_skill_name_and_existing_icons(self):
        skill = self.skill("sample")
        (skill / "agents").mkdir()
        ui = skill / "agents/openai.yaml"
        ui.write_text("interface:\n  icon_small: ./missing.png\n  default_prompt: Use $sample-extra\n")
        issues = self.errors()
        self.assertIn("icon_small", issues)
        self.assertIn("default_prompt", issues)
        ui.write_text("interface:\n  default_prompt: Use $sample.\n")
        self.assertEqual("", self.errors())


if __name__ == "__main__":
    unittest.main()
