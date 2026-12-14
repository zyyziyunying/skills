---
name: flutter-app-size
description: Measure and reduce Flutter release artifact size, analyze size reports, and compare regressions while distinguishing package, download, and installed size.
---

# Flutter App Size

## Overview

Use this skill to establish a reproducible release-size baseline, inspect the generated code-size report, apply targeted reductions, and compare before/after evidence. Treat upload package size, installed size, and user download size as different measurements.

## Command Boundary

Read the relevant project build, signing, and CI guidance before measuring.
Choose the target and flags from project facts and the user's goal. Apply the
existing project and user authorization without repeat approval for covered
builds or local exports. Ask only when a material choice or required authorization
remains unresolved.

Size measurement does not itself authorize store submission, production
distribution, account operations, or changes to signing assets. If the user also
requests release packaging or signing work, follow the project release workflow;
use `flutter-release-packager` when available and relevant.

## Triage

Identify these facts before measuring or changing code:

1. Target platform: `apk`, `appbundle`, `ios`, `linux`, `macos`, or `windows`.
2. Distribution path: direct APK, Play Store/App Store, internal QA, desktop installer, or local artifact.
3. Goal: establish baseline, investigate a regression, reduce below a threshold, compare branches, or prepare release evidence.
4. Constraints: available SDKs, signing/export requirements, CI-only builds, and whether obfuscation or split debug info is acceptable.

Resolve these from project files and existing artifacts first. Ask only for a missing fact that prevents a reliable measurement or leaves a material user choice unresolved; continue independent report inspection while it is pending.

## Measurement Workflow

Use release-mode measurements only. Debug builds and `flutter run` artifacts are not representative.

1. Record the revision, project-selected Flutter SDK, target, flavor, entrypoint, build flags, artifact path, and size goal. Save baseline sizes and reports before another build can replace them.
2. For code-size attribution, choose the matching command below using the project's SDK and build settings. Android APK and AAB analysis requires one ABI. Choose a representative supported ABI and keep it fixed across comparisons. These examples use ARM64.

```bash
flutter build apk --release --analyze-size --target-platform=android-arm64
flutter build appbundle --release --analyze-size --target-platform=android-arm64
flutter build ios --analyze-size
flutter build linux --analyze-size
flutter build macos --analyze-size
flutter build windows --analyze-size
```

3. Use the final JSON path printed in the build summary. Flutter 3.47.8 writes it under `~/.flutter-devtools/` by default. The snapshot and trace files in the build directory are intermediate inputs.
4. Open the report using the printed DevTools command or load the JSON in the DevTools App Size Tool.
5. Prefer concrete findings from the treemap, dominator tree, package/library grouping, and diff view over broad guesses.
6. For release artifact size, measure the actual distribution build with its intended ABI set and release flags separately. A single-ABI attribution report cannot establish the size of a multi-ABI release.

## iOS Size Estimates

For iOS, do not rely on the `.app` bundle size as the end-user download estimate. When accurate user-facing estimates matter, build an IPA and generate an App Thinning Size Report through Xcode:

```bash
flutter build ipa --export-method development
```

Then use Xcode distribution/export to select all compatible device variants, strip Swift symbols when appropriate, export the IPA, and inspect `App Thinning Size Report.txt`. Use the project export configuration and existing authorization for local execution. If signing or export setup is unavailable, report that limitation and provide the remaining export steps.

## Android Download And Install Estimates

For Android, distinguish local artifacts from user-facing estimates:

- Local APK/AAB sizes and `--analyze-size` reports are useful for breakdowns, regressions, and relative comparisons.
- For Play-reported download and installed sizes, use authorized read-only
  Play Console access or a supplied report. Measurement alone grants no upload
  or store mutation permission.
- For a local compressed download estimate, reuse a matching split APK set
  (`.apks`) when available. Otherwise use the distribution AAB and an installed
  [bundletool](https://developer.android.com/tools/bundletool) with a fresh output path
  if local generation is in scope. Avoid universal mode. Use a device spec only
  when estimating for that configuration.

```bash
bundletool build-apks --bundle=app.aab --output=estimate.apks
bundletool get-size total --apks=estimate.apks
bundletool get-size total --apks=estimate.apks --device-spec=device.json
```

Report the local download estimate or range with the device assumptions,
module selection and tool version. Keep it separate from installed size and
Play-reported data. If the tool or inputs are unavailable, label local package
bytes and code-size findings explicitly and leave download size unverified.

## Reduction Playbook

Choose reductions based on report evidence:

- When the project permits it, split debug info and optionally obfuscate the distribution build. Flutter requires `--split-debug-info` for `--obfuscate`. Omit both from the attribution run because `--analyze-size` rejects `--split-debug-info`. For an obfuscated AAB, set a unique `BUILD_ID` for the symbol archive or use the project's existing archive path.

```bash
flutter build appbundle --release --obfuscate --split-debug-info="release-symbols/appbundle/${BUILD_ID:?Set a unique BUILD_ID}"
```

- Preserve the `--split-debug-info` output so crash symbolication remains possible. Prefer a project-approved archive path or CI artifact path; avoid leaving the only copy under `build/` unless the pipeline immediately archives it. Report the saved symbol path in the final evidence.
- Compress or replace large image/audio/video assets only after checking where they are used and whether quality constraints exist.
- Remove unused assets, fonts, generated files, packages, and platform plugins only after verifying no route, flavor, localization, or dynamic lookup depends on them.
- For direct Android APK distribution, consider ABI splits such as `flutter build apk --split-per-abi` when that matches the release channel. Do not equate a universal APK or AAB upload size with end-user download size.
- Keep icon tree shaking enabled unless the project deliberately disabled it for dynamic icon use.
- Use conditional imports, deferred imports, platform-specific packages, and platform gates when the report shows code that should not ship to a target. Validate the result with a size diff instead of assuming the compiler removed it.
- For large dependencies, inspect whether a lighter package, narrower import, feature flag, or lazy/deferred loading strategy fits the product requirements.

## Validation

After changes:

1. Repeat the relevant measurement with the same SDK, target, ABI set, flavor, entrypoint, and environment. Vary only the change under test.
2. Compare matching attribution reports in the DevTools diff view. For split debug info or obfuscation, compare the actual release artifact byte counts before and after the flag change.
3. Run the project-approved static checks and targeted tests for touched code.
4. Report artifact paths, JSON report paths when available, before/after sizes, major contributors, changed files, and any residual uncertainty.

If the size did not improve, stop and re-check the report before applying unrelated optimizations.

## Constraints

- Do not measure app size from debug builds, IDE play buttons, hot reload, or simulator install footprints.
- Do not assume upload size equals download size; app stores and devices can split by ABI, density, architecture, and device variant.
- Always pass a real directory to `--split-debug-info`.
- Do not remove assets, packages, or platform code purely because they look large; tie removals to report evidence and code references.
- Do not change signing, bundle identifiers, store metadata, provisioning profiles, or release channels while doing size work unless the user explicitly asks.
