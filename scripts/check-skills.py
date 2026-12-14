#!/usr/bin/env python3
"""Run repository checks locally without installing anything or starting a browser."""

import json
import os
from pathlib import Path
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[1]
CODEX_PYTHON = (
    Path.home() / ".cache/codex-runtimes/codex-primary-runtime/dependencies/python/bin/python3"
)


def interpreter(variable, requirement, probe):
    candidates = [os.environ[variable]] if variable in os.environ else [
        sys.executable, str(CODEX_PYTHON), "/usr/bin/python3"
    ]
    for candidate in candidates:
        try:
            result = subprocess.run(
                [candidate, "-B", "-c", probe], stderr=subprocess.DEVNULL
            )
        except OSError:
            continue
        if result.returncode == 0:
            return candidate
    raise SystemExit(f"Set {variable} to a Python interpreter with {requirement}.")


def run(*args):
    print("+", *args, flush=True)
    try:
        result = subprocess.run(args, cwd=ROOT)
    except FileNotFoundError as error:
        raise SystemExit(f"Missing command: {args[0]}") from error
    if result.returncode:
        raise SystemExit(f"Failed ({result.returncode}): {' '.join(args)}")


def check_sources():
    count = 0
    for root in ("scripts", "skills"):
        for directory, folders, names in os.walk(root):
            folders[:] = [d for d in folders if not d.startswith(".") and d not in {
                "node_modules", "__pycache__", "dist", "build", "artifacts",
                "coverage", "playwright-report", "test-results",
            }]
            for name in sorted(names):
                path = Path(directory, name)
                if path.suffix == ".py":
                    compile(path.read_bytes(), str(path), "exec")
                elif path.suffix == ".json":
                    try:
                        json.loads(path.read_text(encoding="utf-8"))
                    except json.JSONDecodeError as error:
                        raise SystemExit(f"{path}: {error}") from error
                elif path.suffix == ".sh":
                    run("bash", "-n", str(path))
                elif path.suffix == ".mjs":
                    run("node", "--check", str(path))
                else:
                    continue
                count += 1
    print(f"Checked {count} Python, JSON, shell and JavaScript files.", flush=True)


def main():
    os.chdir(ROOT)
    os.environ["PYTHONDONTWRITEBYTECODE"] = "1"
    yaml_python = interpreter(
        "SKILLS_YAML_PYTHON", "Python 3.9+ and PyYAML",
        "import sys, yaml; sys.exit(0 if sys.version_info >= (3, 9) else 1)",
    )
    test_python = interpreter(
        "SKILLS_TEST_PYTHON", "Python 3.10+ and Pillow with WebP",
        "import sys; from PIL import features; "
        "sys.exit(0 if sys.version_info >= (3, 10) and features.check('webp') else 1)",
    )
    check_sources()
    run(yaml_python, "-B", "scripts/evals/validate_catalog.py")
    run(yaml_python, "-B", "scripts/evals/test_validate_catalog.py")
    run("bash", "scripts/test-link-local-skills.sh")
    for suite in (
        "scripts/evals/test_create_goal.py",
        "scripts/evals/test_scaffold.py",
        "scripts/evals/test_screenshot_paths.py",
        "scripts/evals/test_asset_resume.py",
        "scripts/evals/test_evidence.py",
        "scripts/evals/test_flutter_app_size.py",
        "skills/flutter-release-packager/tests/test_release_console_client.py",
        "skills/local-image-to-webp/tests/test_convert_to_webp.py",
        "skills/playwright/scripts/test_browser_runtime.py",
    ):
        run(test_python, "-B", suite)
    run("node", "--test", "scripts/evals/test_threejs_canvas.mjs")
    print("All offline checks passed.")


if __name__ == "__main__":
    main()
