"""Check the documented Flutter size command combinations without building an app."""

from pathlib import Path
import re
import shlex
import subprocess
import unittest


GUIDE = Path(__file__).resolve().parents[2] / "skills/flutter-app-size/SKILL.md"


class SizeCommands(unittest.TestCase):
    def test_download_estimate_uses_split_apk_set(self):
        commands = [shlex.split(line) for line in GUIDE.read_text().splitlines()
                    if line.startswith("bundletool ")]
        build, *estimates = commands
        self.assertEqual(build[:2], ["bundletool", "build-apks"])
        self.assertNotIn("--mode=universal", build)
        output = next(arg.split("=", 1)[1] for arg in build if arg.startswith("--output="))
        self.assertTrue(output.endswith(".apks"))
        self.assertTrue(estimates)
        for command in estimates:
            self.assertEqual(command[:3], ["bundletool", "get-size", "total"])
            self.assertIn(f"--apks={output}", command)

    def test_build_examples(self):
        android_reports = set()
        blocks = re.findall(r"^```bash\n(.*?)^```", GUIDE.read_text(encoding="utf-8"), re.M | re.S)
        for block in blocks:
            subprocess.run(["bash", "-n"], input=block, text=True, check=True)
            for line in block.replace("\\\n", " ").splitlines():
                args = shlex.split(line, comments=True)
                if args[:2] != ["flutter", "build"]:
                    continue
                with self.subTest(command=line):
                    flags = {arg.split("=", 1)[0] for arg in args[3:]}
                    if "--obfuscate" in flags:
                        self.assertIn("--split-debug-info", flags)
                    if "--analyze-size" not in flags:
                        continue
                    self.assertFalse(flags & {"--split-debug-info", "--debug", "--profile"})
                    if args[2] in {"appbundle", "apk"}:
                        android_reports.add(args[2])
                        abis = [arg.split("=", 1)[1] if "=" in arg else args[i + 1]
                                for i, arg in enumerate(args)
                                if arg.split("=", 1)[0] == "--target-platform"]
                        self.assertEqual(len(abis), 1)
                        self.assertIn(abis[0], {"android-arm", "android-arm64", "android-x64"})
        self.assertEqual(android_reports, {"apk", "appbundle"})


if __name__ == "__main__":
    unittest.main()
