# skills

This repository packages my personal agent skills for Flutter, 3D development,
and day-to-day engineering workflows.

## Repository layout

| Location | Use |
| --- | --- |
| `skills/<skill-name>/SKILL.md` | A skill maintained independently. |
| `skills/<group>/<skill-name>/SKILL.md` | A skill in a family organized around the same engine or upstream package. |

Keep each skill's resources in its own directory. Use one level of grouping.
Link local installs through the top-level skill or group directory.
Find path changes and migration steps in [CHANGELOG.md](CHANGELOG.md).

## Install with `npx skill`

Pass the skill's directory path starting with `skills/`.

```bash
SKILL_BASE_URL=https://github.com/zyyziyunying/skills/tree/main npx skill skills/flutter-best-layout
SKILL_BASE_URL=https://github.com/zyyziyunying/skills/tree/main npx skill skills/flutter_scene/flutter_scene-idioms
```

The installer preserves the path after `skills/` under `.codebuddy/skills/`.

## Install with `npx skills`

The `skills` CLI selects skills by the `name` in their `SKILL.md`. Replace
`flutter_scene-idioms` with the skill you want.

```bash
npx skills add zyyziyunying/skills --skill flutter_scene-idioms
```

`--all` installs the full catalog.

```bash
npx skills add zyyziyunying/skills --all
```

For macOS browser checks with `playwright-interactive`, `ui-visual-review` or
`threejs-qa-release`, also install `playwright` for its shared runtime guide.
Resolve each skill by its installed name. Three.js manifest and scorecard
workflows also use `threejs-game-director` and `threejs-aaa-graphics-builder`.

## Available skills

### Skill groups

| Group | Purpose |
| --- | --- |
| [Flutter Scene](skills/flutter_scene) | Scene APIs, gameplay, lighting, performance, procedural content, and render verification. |
| [Three.js](skills/threejs) | Engine APIs and browser game production. Use [Three.js Game Director](skills/threejs/threejs-game-director/SKILL.md) for whole-game work. |

This repository adapts `flutter_scene-performance` to match the source of the
release that supplies all six skills. [flutter_scene 0.24.3](https://pub.dev/packages/flutter_scene/versions/0.24.3)

### Standalone skills

| Skill | Purpose |
| --- | --- |
| `codex-project-harness` | Build agent-legible project facts, navigation, plans, constraints, and validation loops. |
| `dart-add-unit-test` | Add focused Dart unit tests with `package:test`. |
| `flutter-add-widget-test` | Add Flutter widget tests for rendering and interactions. |
| `flutter-app-size` | Measure, analyze, and reduce Flutter release artifact size. |
| `flutter-best-layout` | Simple Flutter widget choices with flexible constraints and focused layout guardrails. |
| `flutter-implement-json-serialization` | Choose and implement project-aware generated, hybrid, or manual Flutter JSON serialization. |
| `flutter-release-packager` | Guide Flutter release packaging with preflight checks and artifact evidence. |
| `git-commit-helper` | Plan and create intentional atomic git commits. |
| `goal-first-development` | Track one Goal and deliver multiple tasks one at a time by default. |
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

## Recommended workflow entry

Explicitly invoke [goal-first-development](skills/goal-first-development/SKILL.md)
for goal-driven delivery. Single tasks stay lightweight. Multiple tasks default
to [progressive delivery](skills/goal-first-development/SKILL.md#progressive-delivery).
The main session reviews each outcome and records evidence before moving on.
Delegation and per-task commits follow the user's authorization.

[Codex Project Harness](skills/codex-project-harness/SKILL.md) owns project
knowledge organization; [Independent Verifier](skills/independent-verifier/SKILL.md)
provides bounded verification and can also be used on its own. Each skill's
entrypoint owns its workflow and reference routing.

## Maintain local discovery

Edit skills directly in the installable tree. Refresh the links in
`~/.agents/skills/` and the corresponding Codex links after adding or moving a skill.

```bash
./scripts/link-local-skills.sh
```

If a same-name link points outside the managed installation, the script lists
the conflicts before changing links. Inspect both roots first. To replace
links for a specific top-level skill or group, run the following command
with its name. Repeat the option for each additional name you intend to take
over. Regular files and directories remain protected.

```bash
./scripts/link-local-skills.sh --take-over flutter_scene
```

Use `./skills` as the local CLI source to scope discovery to the installable
tree. Add `--full-depth` to discover skills inside groups.

```bash
npx skills add ./skills --list --full-depth
npx skills add ./skills --full-depth --skill flutter_scene-idioms
```

## Validate workflow changes

Run the offline checks from the repository root.

```bash
python3 scripts/check-skills.py
```

This checks the catalog, local references, script syntax, installation links
in temporary directories, and Python and Node regressions. It requires Bash,
Node.js 20+, Python 3.10+ with Pillow and WebP support, and PyYAML. The Python
packages can live in different environments. The runner tries the current
interpreter, the local Codex runtime and system Python. Set
`SKILLS_TEST_PYTHON` and `SKILLS_YAML_PYTHON` to select specific executables.
The six upstream Flutter Scene entries keep their original names and integer
versions. Other entries follow the standard lowercase hyphenated naming rule.

Offline tests exercise the release helper with simulated jobs, Tripo recovery
with simulated responses, local file boundaries, capture manifests, and canvas
metrics. They never package an app or submit a provider job. The
[behavior regression cases](scripts/evals/skill-behavior-cases.md) cover agent
decisions separately. Run relevant cases with a fresh evaluator after changing
instructions. An offline pass does not establish how a model routed a request.
Browser checks run separately in a generated game with dependencies installed.
Follow [Three.js QA](skills/threejs/threejs-qa-release/SKILL.md) for browser
setup, then run `npm run verify:visual` and `npm run verify:production`.
