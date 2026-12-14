#!/usr/bin/env python3
"""Check the installable skills and their local references without network access."""
from __future__ import annotations

from pathlib import Path
import re
import sys
from urllib.parse import unquote, urlsplit

import yaml


ROOT = Path(__file__).resolve().parents[2] / "skills"
KEYS = {"name", "description", "license", "metadata", "allowed-tools"}
# The upstream Flutter Scene installer compares the integer version by name.
SCENE_NAMES = {
    "flutter_scene-idioms", "flutter_scene-kit", "flutter_scene-looks",
    "flutter_scene-performance", "flutter_scene-procedural", "flutter_scene-verification-loop",
}


def mapping(text: str) -> dict:
    value = yaml.safe_load(text)
    if not isinstance(value, dict):
        raise ValueError("expected a YAML mapping")
    return value


def check_metadata(entry: Path, root: Path, meta: dict, names: dict, errors: list[str]):
    name = meta.get("name")
    if not isinstance(name, str) or not name.strip():
        errors.append(f"{entry}: missing or invalid name")
        return
    if name != entry.parent.name:
        errors.append(f"{entry}: name {name!r} differs from directory")
    if name in names:
        errors.append(f"{entry}: duplicate name {name!r} from {names[name]}")
    names[name] = entry.parent
    upstream = name in SCENE_NAMES and entry.parent == root / "flutter_scene" / name
    if upstream:
        if type(meta.get("version")) is not int or meta["version"] < 0:
            errors.append(f"{entry}: expected a nonnegative integer version")
    elif len(name) > 64 or not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", name):
        errors.append(f"{entry}: invalid name {name!r}")
    for key in meta.keys() - KEYS:
        if not (upstream and key == "version"):
            errors.append(f"{entry}: unsupported frontmatter key {key!r}")
    desc = meta.get("description")
    if (not isinstance(desc, str) or not desc.strip() or len(desc.strip()) > 1024
            or re.search(r"[<>]", desc) or desc.strip().startswith("[TODO:")):
        errors.append(f"{entry}: invalid description")


def check_ui(skill: Path, errors: list[str]):
    ui = skill / "agents/openai.yaml"
    if not ui.is_file():
        return
    try:
        config = mapping(ui.read_text(encoding="utf-8"))
        policy = config.get("policy", {})
        if not isinstance(policy, dict) or type(policy.get("allow_implicit_invocation", True)) is not bool:
            raise ValueError("expected a boolean policy.allow_implicit_invocation")
        interface = config.get("interface", {})
        if not isinstance(interface, dict):
            raise ValueError("expected interface mapping")
    except (OSError, ValueError, yaml.YAMLError) as exc:
        errors.append(f"{ui}: {exc}")
        return
    prompt = interface.get("default_prompt")
    if "default_prompt" in interface and (
        not isinstance(prompt, str) or not re.search(r"\$" + re.escape(skill.name) + r"(?![\w-])", prompt)
    ):
        errors.append(f"{ui}: default_prompt must mention ${skill.name}")
    for key in ("icon_small", "icon_large"):
        icon = interface.get(key)
        if key in interface and (not isinstance(icon, str) or not (skill / icon).is_file()
                                 or not (skill / icon).resolve().is_relative_to(skill)):
            errors.append(f"{ui}: missing {key} {icon!r}")


def prose(text: str) -> str:
    """Keep link-bearing prose, skipping fenced examples."""
    lines = []
    fence = ""
    for line in text.splitlines():
        if fence:
            if line.strip().startswith(fence) and not line.strip().strip(fence[0]):
                fence = ""
        elif match := re.match(r"^\s*(`{3,}|~{3,})", line):
            fence = match[1]
        else:
            lines.append(line)
    return "\n".join(lines)


def links(doc: Path, text: str, names: dict, skill: Path, entry_text: str):
    # Inline code paths in this catalog are relative to the owning skill.
    for match in re.finditer(r"`(?:([\w-]+)/)?(references/[\w./-]+\.md)`", text):
        owner, ref = match.groups()
        base = names.get(owner, skill / owner) if owner else skill
        if not owner and not (base / ref).exists():
            # Some upstream guides name a sibling skill separately in prose.
            siblings = [p for n, p in names.items() if p.parent == skill.parent
                        and (n in text or n in entry_text) and (p / ref).is_file()]
            if len(siblings) == 1:
                base = siblings[0]
        yield base / ref, "", match[0]

    plain = re.sub(r"`[^`\n]*`", "", text)
    for match in re.finditer(r"\]\(\s*(?:<([^>\n]+)>|([^\s)]+))(?:\s+\"[^\n\"]*\")?\s*\)", plain):
        raw = match[1] or match[2]
        url = urlsplit(raw)
        if url.scheme or url.netloc:
            continue
        target = doc.parent / unquote(url.path) if url.path else doc
        yield target, unquote(url.fragment), raw


def validate_catalog(root: Path) -> list[str]:
    root = root.resolve()
    entries = sorted([*root.glob("*/SKILL.md"), *root.glob("*/*/SKILL.md")])
    if not entries:
        return [f"{root}: no skills found"]
    names, docs, errors = {}, {}, []
    for entry in entries:
        try:
            text = entry.read_text(encoding="utf-8")
            header = re.match(r"^---\n(.*?)\n---(?:\n|$)", text, re.S)
            if not header:
                raise ValueError("missing YAML frontmatter")
            check_metadata(entry, root, mapping(header[1]), names, errors)
            docs[entry] = (entry.parent, prose(text[header.end():]))
            check_ui(entry.parent, errors)
            for ref in sorted((entry.parent / "references").rglob("*.md")):
                if ref.is_file():
                    docs[ref] = (entry.parent, prose(ref.read_text(encoding="utf-8")))
        except (OSError, ValueError, yaml.YAMLError) as exc:
            errors.append(f"{entry}: {exc}")

    destinations = {doc: set() for doc in docs}
    for doc, (skill, text) in docs.items():
        if re.search(r"(?m)^ {0,3}\[TODO:[^\n]*\][ \t]*$", text):
            errors.append(f"{doc}: unfinished TODO placeholder")
        for target, anchor, raw in links(doc, text, names, skill, docs[skill / "SKILL.md"][1]):
            target = target.resolve()
            if not target.is_file() and not (target.is_dir() and not target.suffix):
                errors.append(f"{doc}: broken link {raw}")
                continue
            if target in docs:
                destinations[doc].add(target)
            if anchor and target in docs:
                headings = re.findall(r"(?m)^#+\s+(.+)$", docs[target][1])
                if anchor not in {re.sub(r"[^\w -]", "", h.lower()).strip().replace(" ", "-") for h in headings}:
                    errors.append(f"{doc}: missing anchor {raw}")
    # A cycle between two reference pages is still unreachable without an entry link.
    pending = list(entries)
    reached = set()
    while pending:
        doc = pending.pop()
        if doc not in reached:
            reached.add(doc)
            pending.extend(destinations.get(doc, ()))
    for ref in sorted(docs.keys() - reached):
        errors.append(f"{ref}: unreferenced document")
    return errors


if __name__ == "__main__":
    problems = validate_catalog(ROOT)
    if problems:
        print("\n".join(problems), file=sys.stderr)
        sys.exit(1)
    print("PASS: catalog metadata, UI and local references")
