#!/usr/bin/env python3
"""Create a dated Goal with shared CSS or one self-contained HTML file."""

from __future__ import annotations

import argparse
import datetime as dt
import html
import json
from pathlib import Path
import re
import secrets
import sys

DEFAULT_STATUS = "draft"
SHARED_CSS_HREF = "../_shared/goal.css"
SKILL_ROOT = Path(__file__).resolve().parents[1]
ASSET_CSS = SKILL_ROOT / "assets" / "goal.css"


def validate_goal(value: str, field: str = "goal") -> str:
    text = value.strip()
    if not text:
        raise ValueError(f"{field} must not be empty")
    return text


def validate_slug(value: str) -> str:
    slug = value.strip()
    if not slug:
        raise ValueError("slug must not be empty")
    if slug != slug.lower():
        raise ValueError("slug must use lowercase letters, digits, and hyphens only")
    if len(slug) > 80:
        raise ValueError("slug must be 80 characters or fewer")
    if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", slug):
        raise ValueError("slug must use lowercase kebab-case")
    return slug


def derive_title(goal: str) -> str:
    return re.sub(r"[。！？.!?]+$", "", goal).strip()


def unique_folder(root: Path, created: str, slug: str) -> Path:
    base = root / "goals" / f"{created}-{slug}"
    if not base.exists():
        return base
    for index in range(2, 100):
        candidate = root / "goals" / f"{created}-{slug}-{index}"
        if not candidate.exists():
            return candidate
    return root / "goals" / f"{created}-{slug}-{secrets.token_hex(3)}"


def ensure_shared_css(root: Path) -> tuple[Path, bool]:
    target = root / "goals" / "_shared" / "goal.css"
    for component in (root / "goals", target.parent, target):
        if component.is_symlink():
            raise OSError(f"refusing symlink in default Goal path: {component}")
    if target.exists():
        if target.is_file():
            return target, False
        raise FileExistsError(f"shared CSS path exists but is not a file: {target}")
    if not ASSET_CSS.is_file():
        raise FileNotFoundError(f"bundled goal CSS asset is missing: {ASSET_CSS}")
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("xb") as stream:
        stream.write(ASSET_CSS.read_bytes())
    return target, True


def build_progress(tasks: tuple[str, ...]) -> str:
    if len(tasks) < 2:
        outcome = html.escape(tasks[0]) if tasks else "待补充可观察的验收条件。"
        return f"""      <p>尚未开始。下一步核对验收条件。</p>
      <h3>完成条件</h3>
      <p class="outcome">{outcome}</p>
      <h3>验收证据</h3>
      <p>待验证。</p>"""

    rows = "\n".join(
        f"""          <tr>
            <th scope="row">T{index}</th>
            <td class="outcome">{html.escape(task)}</td>
            <td>待处理</td>
            <td>待验证</td>
            <td>—</td>
          </tr>"""
        for index, task in enumerate(tasks, start=1)
    )
    return f"""      <p>已验收 0/{len(tasks)} 项。下一步处理 T1。</p>
      <table>
        <thead>
          <tr>
            <th scope="col">编号</th>
            <th scope="col">任务与验收条件</th>
            <th scope="col">状态</th>
            <th scope="col">验收证据</th>
            <th scope="col">Git 提交</th>
          </tr>
        </thead>
        <tbody>
{rows}
        </tbody>
      </table>"""


def build_html(
    title: str,
    goal: str,
    status: str,
    created: str,
    tasks: tuple[str, ...] = (),
    *,
    inline_css: str | None = None,
) -> str:
    safe_title = html.escape(title)
    safe_goal = html.escape(goal)
    safe_status = html.escape(status)
    safe_created = html.escape(created)
    stylesheet = (
        f'<link rel="stylesheet" href="{SHARED_CSS_HREF}">'
        if inline_css is None
        else f"<style>\n{inline_css}\n</style>"
    )
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{safe_title}</title>
  {stylesheet}
  <style>.outcome {{ white-space: pre-wrap; overflow-wrap: anywhere; }}</style>
</head>
<body>
  <main>
    <h1 class="outcome">{safe_goal}</h1>

    <div class="meta" aria-label="Goal metadata">
      <div><span class="label">状态</span>{safe_status}</div>
      <div><span class="label">创建日期</span>{safe_created}</div>
    </div>

    <section>
      <h2>当前状态</h2>
{build_progress(tasks)}
    </section>
  </main>
</body>
</html>
"""


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    destination = parser.add_mutually_exclusive_group(required=True)
    destination.add_argument(
        "--slug",
        help=(
            "Descriptive lowercase kebab-case folder slug, "
            "for example subscription-global-analytics."
        ),
    )
    destination.add_argument(
        "--output",
        type=Path,
        metavar="PATH",
        help="Create a new self-contained HTML file at PATH without overwriting.",
    )
    parser.add_argument(
        "--task",
        action="append",
        default=[],
        metavar="OUTCOME",
        help="Repeat in priority order. Two or more outcomes create a task table.",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        dest="as_json",
        help=(
            "Print machine-readable creation metadata instead of only the "
            "goal.html path."
        ),
    )
    parser.add_argument("goal", help="Concise goal outcome.")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    try:
        root = Path.cwd().resolve()
        created = dt.date.today().isoformat()
        status = DEFAULT_STATUS
        goal = validate_goal(args.goal)
        tasks = tuple(validate_goal(task, "task") for task in args.task)
        slug = validate_slug(args.slug) if args.slug is not None else None
    except ValueError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2

    title = derive_title(goal)
    if not title:
        title = f"Goal {created}"

    shared_css_path = None
    shared_css_created = False
    inline_css = None
    try:
        if slug is not None:
            shared_css_path, shared_css_created = ensure_shared_css(root)
            target = unique_folder(root, created, slug) / "goal.html"
            target.parent.mkdir()
        else:
            target = root / args.output
            inline_css = ASSET_CSS.read_text(encoding="utf-8")
            target.parent.mkdir(parents=True, exist_ok=True)
        document = build_html(title, goal, status, created, tasks, inline_css=inline_css)
        with target.open("x", encoding="utf-8") as stream:
            stream.write(document)
    except OSError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    if args.as_json:
        print(
            json.dumps(
                {
                    "goal_html_path": str(target),
                    "shared_css_path": str(shared_css_path) if shared_css_path else None,
                    "shared_css_created": shared_css_created,
                    "status": status,
                },
                ensure_ascii=False,
            )
        )
    else:
        print(target)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
