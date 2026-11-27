# skills

This repository packages my personal agent skills for installation with `npx skill`.
Most skills are maintained for Flutter project work, with a few supporting workflows for Git, browser automation, screenshots, and project documentation.

The installable tree lives under `skills/<skill-name>/SKILL.md`. In the local setup, `~/.agents/skills/<skill-name>` should be a symlink to this tree, and `~/.codex/skills/<skill-name>` should link through `~/.agents/skills/<skill-name>` so Codex discovers the same managed copy.

Breaking changes and migration notes are tracked in [CHANGELOG.md](CHANGELOG.md).

## Install with `npx skill`

After this repository is published to GitHub, install one skill with:

```bash
SKILL_BASE_URL=https://github.com/zyyziyunying/skills/tree/main npx skill skills/<skill-name>
```

Example:

```bash
SKILL_BASE_URL=https://github.com/zyyziyunying/skills/tree/main npx skill skills/flutter-best-layout
```

`npx skill` installs into the current directory at:

```text
.codebuddy/skills/<skill-name>
```

## Install with `npx skills`

The newer `skills` CLI can also scan this repository directly:

```bash
npx skills add zyyziyunying/skills --skill <skill-name>
```

Install all skills:

```bash
npx skills add zyyziyunying/skills --all
```

## Available skills

| Skill | Purpose |
| --- | --- |
| `codex-project-harness` | Build agent-legible project facts, navigation, plans, constraints, and validation loops. |
| `dart-add-unit-test` | Add focused Dart unit tests with `package:test`. |
| `flutter-add-widget-test` | Add Flutter widget tests for rendering and interactions. |
| `flutter-app-size` | Measure, analyze, and reduce Flutter release artifact size. |
| `flutter-best-layout` | Simple Flutter widget choices with flexible constraints and focused layout guardrails. |
| `flutter-implement-json-serialization` | Choose and implement project-aware generated, hybrid, or manual Flutter JSON serialization. |
| `flutter-release-packager` | Guide Flutter release packaging with preflight checks and artifact evidence. |
| `flutter_scene-idioms` | Correct Flutter Scene APIs, initialization, transforms, model loading, and common traps. |
| `flutter_scene-kit` | Flutter Scene gameplay components, character movement, camera rigs, and environments. |
| `flutter_scene-looks` | Flutter Scene lighting and post-processing presets. |
| `flutter_scene-performance` | Measure Flutter Scene frame budgets and diagnose performance. |
| `flutter_scene-procedural` | Generate Flutter Scene terrain, noise, geometry, and instanced content. |
| `flutter_scene-verification-loop` | Verify Flutter Scene output through settled captures, logs, and comparisons. |
| `git-commit-helper` | Plan and create intentional atomic git commits. |
| `goal-first-development` | Goal workflow with concise goal docs, contracts, validation, and evidence. |
| `humanizer` | Manual-only English prose humanizer for removing AI-writing tells. |
| `independent-verifier` | Focused review, bug triage, test design, and test verification with proportionate independence. |
| `local-image-to-webp` | Convert local images to WebP while preserving originals. |
| `mac-android-usb-sharing` | Share a Mac's internet connection with Android over USB and troubleshoot Gnirehtet. |
| `playwright` | Browser automation through Playwright CLI and wrapper scripts. |
| `playwright-interactive` | Persistent Playwright browser and Electron debugging. |
| `r8-analyzer` | Audit Android R8 configuration, analyzer reports, and keep-rule risk. |
| `session-work-report` | Summarize substantial session work into an evidence-backed report or handoff with useful visuals when appropriate. |
| `screenshot` | Capture desktop or app screenshots when OS-level capture is needed. |
| `ui-visual-review` | Review rendered UI across viewports and states, with screenshot evidence and explicit validation limits. |

The six `flutter_scene-*` skills originate from [flutter_scene 0.24.3](https://pub.dev/packages/flutter_scene/versions/0.24.3). `flutter_scene-performance` is maintained locally to align its measurement guidance with that version's source; the other five skill trees remain unchanged.

## Recommended workflow entry

Use [goal-first-development](skills/goal-first-development/SKILL.md) when you
explicitly want goal-driven delivery and goal documentation.
[Codex Project Harness](skills/codex-project-harness/SKILL.md) owns project
knowledge organization; [Independent Verifier](skills/independent-verifier/SKILL.md)
provides bounded verification and can also be used on its own. Each skill's
entrypoint owns its workflow and reference routing.

## Maintain local discovery

Edit skills directly under `skills/<skill-name>`. To refresh local agent and Codex discovery links:

```bash
./scripts/link-local-skills.sh
```

Then verify CLI discovery:

```bash
npx skills add ./skills --list --full-depth
```

For `npx skill`, the package specifier must start with `skills/`, so the published GitHub path must remain:

```text
skills/<skill-name>/SKILL.md
```

## Validate workflow changes

Use the bounded [behavior regression cases](scripts/evals/skill-behavior-cases.md) when
changing skill decisions, alongside structural and reference checks.
