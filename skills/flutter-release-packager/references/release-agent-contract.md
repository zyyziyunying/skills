# Flutter Release Agent Contract

Use a release agent contract when a Flutter project has repeatable release packaging steps that should be safe for agents to inspect and run. `PACKAGING.md` is the human-readable source of truth; the contract is the machine-readable execution surface linked from that document. The contract lives in the app repository because package identities, signing files, release scripts, environment names, upload policy, and evidence paths are project facts.

## Recommended Path

```text
tool/release_console/agent-contract.json
```

Use another path only when the project already has a release tooling convention. Link that path from `PACKAGING.md`; let `AGENTS.md` point readers to `PACKAGING.md` instead of duplicating packaging details.

## Field Model

Keep the contract explicit and boring. Prefer strings, booleans, arrays, and command arrays over prose.

- `schemaVersion`: literal JSON integer contract version (`1` or `2`), not a
  boolean, float, or numeric string. New contracts use version 2; the helper
  retains version 1 compatibility for legacy contracts that predate Git
  identity, release records, exact target commands, and grouped evidence.
- `projectKind`: usually `flutter-app`, `flutter-package`, or `flutter-plugin`.
- `versionSource`: where the package version comes from, such as `pubspec.yaml version`, CI build metadata, or a release file.
- `releaseConsole`: local release-console protocol used by the generic helper.
- `status`: optional extra non-mutating discovery commands.
- `dirtyWorktreePolicy`: `block` rejects any dirty worktree.
  `block-store-release` rejects a dirty worktree only when the selected target
  has `storeLike: true`. `warn` and `allow` permit a dirty worktree at this
  check. A separate `gitIdentity.requiresCleanWorktree: true` still requires a
  clean worktree.
- `gitIdentity`: object containing clean-source requirements, optional
  named-branch template enforcement, package-tag rules, whether tags must reach
  an approved remote, and the separate-push-confirmation boundary. It is
  optional only when `releaseRecords` is absent.
- `releaseRecords`: optional manifest-draft, annotated-tag, append, and remote-tag-push command arrays used after a successful build.
- `stripEnvironmentPrefixes`: environment variable prefixes that must be removed from the parent shell before starting the release console.
- `secretRedaction`: key names, environment prefixes, path fields, or log patterns that must be redacted.
- `targets`: supported package targets.

The `releaseConsole` object should describe:

- `startCommand`: exact command array to start the local console.
- `startupUrlPattern`: regex whose first capture group is the complete absolute
  `http://` or `https://` local console URL, including the query string when it
  carries the auth token. Use non-capturing groups for other regex structure;
  relative, non-HTTP, empty, or unmatched first-group values are invalid.
- `auth`: `tokenQueryParameter` when the startup URL includes a query token.
- `statusEndpoint`: GET endpoint for non-mutating status.
- `buildEndpoint`: POST endpoint for starting a build.
- `jobEndpoint`: GET endpoint template for polling a job, using `{id}`.
  Build responses must provide a nonblank string or integer job ID. If a
  poll returns an ID, it must identify that same job before any logs are used.
- `cancelEndpoint`: optional POST endpoint template for cancellation.

When a build or poll response reports `running: false`, it must include an
integer `exitCode` for the entire job, including any requested upload. Only
integer zero with all required evidence permits successful completion.
Missing, null, boolean, fractional, and string values fail the check and
prevent automatic tagging and record append.

Each target should describe:

- `id`: stable machine-readable target id.
- `label`: human-readable target name.
- `platform`: `android`, `ios`, `web`, or another Flutter-supported platform.
- `artifactType`: APK, AAB, IPA, web build, package archive, or project-specific artifact.
- `audience`: local QA, internal testing, closed testing, production, TestFlight, App Store, Play, or package consumers.
- `storeLike`: whether this target is external/store-facing and should enforce stricter checks.
- `command`: exact command array to run when the user confirms the build.
- `releaseLine`: stable line such as `store` or `daily`.
- `branchTemplate`: exact named-branch shape for this target when `gitIdentity.requiresNamedBranch=true`. It is optional when that flag is `false`, which permits a clean feature branch or detached commit.
- `requiredFiles`: file paths that must exist before running the target.
- `requiredEnvFiles`: env/config files that must exist and be validated.
- `options`: typed parameter schema for agent-supplied build options; its names
  are the allowed option set in schema version 2.
- `allowedOptions`: legacy compatibility allowlist. New schema version 2
  contracts omit it; existing contracts may retain it only when it exactly
  matches the typed option names.
- `forbiddenOptions`: parameters an agent must not pass, usually because the project owns them elsewhere.
- `upload`: whether upload is unsupported, optional, required, which option names trigger upload, whether wait options exist, whether a condition must be true, and whether separate confirmation is required.
- `evidence`: log labels, manifest paths, artifact paths, symbol paths, upload status/log labels, and fields that should appear in final summaries.

The helper reserves `target` for the selected build target in both schema
versions. Do not include it in `options` or `allowedOptions`. Defaults and
forced values must match the option type and any allowed values.

Each `options` entry should define:

- `name`: payload key accepted by the release console.
- `type`: `boolean`, `string`, or `path`.
- `default`: default value when omitted, when the project has a documented default.
- `allowedValues`: valid string values for enum-like parameters.
- `forcedValue`: value fixed by the target that agents must not override.
- `description`: concise human-readable purpose.

The `upload` object should define:

- `supported`: whether this target can upload to an external service.
- `optional` or `required`: whether upload is selectable or mandatory for this target.
- `triggerOptions`: boolean payload keys that request upload, such as `iosUploadAfterBuild`.
- `waitOptions`: boolean payload keys that wait for remote processing after upload.
- `condition`: optional `{ "option": "...", "equals": "..." }` guard that must be satisfied before upload can run.
- `requiresSeparateConfirmation`: keep `true` unless project rules explicitly allow build confirmation to include upload.

For targets with independent external uploads, `upload.actions` may contain
non-empty objects with unique `id` values and the same upload fields above.
Declare `supported: true` on the summary and each enabled action. Remove
disabled actions and their triggers from the summary.
Each action is validated separately, including its own wait and export guard;
trigger options use their effective typed defaults when omitted. Any requested
action requires `--confirm-upload`. Nested actions are not supported.
Keep the outer upload object as a conservative legacy summary: the union of
trigger/wait options and `default: true` exactly when at least one action
is required or defaults on. Set `required: true` on the summary only if
at least one action is mandatory. Older
helpers may request confirmation even after explicit opt-out, but must never
silently bypass a default upload. Use the updated helper to apply action-specific
conditions and honor explicit opt-out.

The `evidence` object may define any `*Labels` arrays. Common labels are `artifactLabels`, `flutterOutputLabels`, `manifestLabels`, `symbolLabels`, `artifactsDirLabels`, `releaseRecordLabels`, `uploadStatusLabels`, and `uploadLogLabels`. When `requiredForSuccess: true`, define `requiredLabelGroups` as the `*Labels` keys that must each contribute at least one final log value. This applies to internal and store targets alike; keep conditional upload groups out of the required set unless upload itself is mandatory.

When the `releaseRecords` key is present, its value must be an object; explicit
`null` is invalid. The object should define:

- `autoRecordAfterBuildSuccess`: optional boolean. When `true`, a successful
  confirmed build automatically runs `tagCommand` and then `appendCommand`.
  The full requested job, including a requested upload, must finish successfully
  before either command runs. Omitted or `false` keeps the draft pending for the
  manual recovery flow.
- `draftLabels`: log labels that expose the generated record draft. During
  automatic closure, relative draft paths are resolved from the project root.
- `tagCommand`: project-owned command that reads `--event-file`, creates or
  verifies an annotated local package tag when needed, and otherwise exits
  successfully without a tag. Before creating a tag, it must run every
  non-mutating append precondition it can detect, including duplicate event-id
  content and append-order checks, so a draft that append would reject does not
  leave an orphan package tag.
- `appendCommand`: idempotently appends the draft and may verify a package tag
  when the project requires one.
- `pushCommand`: required when `gitIdentity.tagPushRequired=true`; it reads
  `--event-file` and pushes and re-verifies the applicable tag on the approved
  remote.

`releaseRecords` requires a `gitIdentity` object with boolean
`requiresNamedBranch` and `requiresCleanWorktree=true`. When
`tagPushRequired=true`, that identity must also define a non-empty `tagRemote`,
`pushTagsAutomatically=false`, and `requiresSeparatePushConfirmation=true`;
`pushCommand` must select that remote explicitly.

The helper treats `--event-file` as opaque: its format and tag-presence logic
belong to project-owned commands, not a generic helper field. A contract may
make local tag/append closure part of the confirmed successful build through
`autoRecordAfterBuildSuccess`; otherwise `record --confirm-record` remains the
manual recovery path. Remote tag push always uses `push-tag --confirm-push` and
is never inferred from build, record, Store upload, or deployment confirmation.

Confirmation flags record authorization for each action. An explicit user
request may authorize build, upload, record, and push together; do not ask again
for an unchanged, already authorized action. Distinct flags remain required by
the helper even when authorization arrives in one request.

## Rules

- Use schema version 2 for new contracts. Version 2 requires each target's
  `platform`, `releaseLine`, `command`, typed `options`, and complete
  `requiredLabelGroups` when evidence is required; it also requires `branchTemplate`
  when `gitIdentity.requiresNamedBranch=true`. Whenever `gitIdentity` is
  present, it must be an object with an explicit boolean
  `requiresNamedBranch`.
  Version 1 remains readable for existing projects, where those newer fields
  are optional and legacy required evidence means at least one non-empty
  configured label.
- When `gitIdentity` is present, the helper enforces its clean-worktree posture;
  it enforces a named branch and the target's exact branch template only when
  `requiresNamedBranch=true`. Version 2 requires an explicit boolean; omitted
  remains non-branch-enforcing only for version 1 compatibility.
- Every helper-consumed Git-identity flag must be a literal JSON boolean when
  present: `requiresNamedBranch`, `requiresCleanWorktree`, `tagPushRequired`,
  `pushTagsAutomatically`, and `requiresSeparatePushConfirmation`.
- Do not store secrets in the contract.
- Do not include absolute machine-local secret paths in the contract.
- Keep upload behavior explicit. Require upload authorization, honoring explicit authorization already provided; build-only authorization does not include upload.
- The helper rejects builds prohibited by `block`. Report the prerequisite without bypassing execution checks. Revising project policy requires an explicit scoped request; do not change it just to make a build pass.
- Keep remote tag push separately confirmable. Project-owned local tag/append
  may run automatically only when the contract explicitly enables successful
  build closure. Required remote push must never run automatically.
- Fail closed for unknown schema versions, unknown options, malformed option/upload/evidence schema, and invalid secret redaction regex patterns.
- Keep the version source explicit. If `pubspec.yaml` owns the release version, forbid ad hoc version overrides.
- Keep release-console protocols in the project repo, not in a public generic skill, when the protocol is project-specific.
- Update `PACKAGING.md` when the release target set, version source, signing posture, or upload policy changes.
