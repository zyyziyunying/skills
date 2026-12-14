# Current-Run Evidence

The manifest declares what one verification pass must capture. It checks coverage and file existence, not artistic quality, gameplay correctness, or whether an acknowledged state was implemented faithfully. Inspect the pictures, exercise real input, and check motion when animation matters.

## Declare the Capture Set

Choose states and viewports from the change before capturing. A full desktop/mobile game needs active play in both plus relevant failure, late-game, or stress states. A narrow desktop HUD fix can use only the affected desktop state. Do not drop a required entry because its capture failed. Use a fresh run ID and output directory when code or assets change; never relabel old reports as new evidence.

Write `artifacts/evidence.json` in the game project:

```json
{
  "version": 1,
  "runId": "pass-1",
  "captures": [
    {
      "mode": "desktop",
      "state": "active-play",
      "report": "artifacts/pass-1/desktop-active-play.json"
    },
    {
      "mode": "mobile",
      "state": "active-play",
      "report": "artifacts/pass-1/mobile-active-play.json"
    }
  ],
  "artifacts": ["assets/models/hero.glb", "artifacts/pass-1/locomotion.webm"]
}
```

Use version 1 and at least one capture. Give each viewport/state pair its own `.json` report. The adjacent `.png` path is reserved for the screenshot. Both paths must be distinct from the manifest, other captures and any additional files in `artifacts`. The inspector checks for conflicts before opening a browser. Relative paths start at the game project root. Absolute paths and spaces are supported.

`mode` is `desktop` or `mobile`. Use the exact hook state or explicitly set `state` to `null` for an uncontrolled current view. A current view alone cannot prove active play or a boss encounter. Include only required additional files in the optional `artifacts` list.

## Capture and Check

From the project with its server running:

```bash
node <threejs-qa-release-skill-dir>/scripts/inspect-threejs-canvas.mjs \
  --manifest artifacts/evidence.json --url http://127.0.0.1:5188 --seed 42
python3 <director-skill-dir>/scripts/check_evidence.py . --manifest artifacts/evidence.json
```

The inspector writes each report to its declared path, with the screenshot beside it (same name, `.png`), and prints one summary line per capture. The saved CSS-scale screenshot includes the UI. Pixel checks use a separate capture with HTML overlays and CSS backgrounds hidden. A HUD drawn inside the canvas still counts as pixels, so check the scene itself in the saved image.

A named state calls and awaits `setState(name)`. The hook must finish scene setup and return `{ state: name }`. Named captures also require `setPausedForScreenshot(paused)`, which immediately stops simulation/state transitions while rendering continues. The inspector freezes immediately after setup, then awaits visual stabilization and rendered frames within a bounded preparation timeout. Missing hooks, unknown states, timeouts, or mismatched acknowledgments fail. Explicit `--seed` likewise requires a working seed hook. Implement hooks for real project states instead of faking acknowledgments. The inspector records `state`, `requestedState`, `appliedState`, and `runId` alongside existing diagnostics, pixel metrics, and screenshot paths.

Run the standalone inspector from the game directory. It resolves `@playwright/test` and `pngjs` from its own installation or the game's dependencies. On macOS follow the browser setup in `threejs-qa-release`. Both the inspector and the scaffold tests accept the shared launcher's `BROWSER_CDP` endpoint. Only standalone launches need a local Playwright browser installation.

The checker reads only declared reports and verifies run ID, viewport, state fields, successful nonblank inspection, absence of recorded browser errors, and nontrivial artifact files. Historical reports elsewhere are ignored. Motion clips belong in `artifacts`, but their animation quality still needs visual inspection. Builds, input tests, audio, collision, and performance require their own observations; this file checker cannot prove those ran.

## Reports and Legacy Use

Put detailed findings in `artifacts/final-evidence.md` and keep the user-facing close-out concise. Markdown artifact links may be absolute or project-relative; use angle brackets for paths with spaces or parentheses, such as `[motion](<artifacts/pass-1/hero motion.webm>)`.

Without `--manifest`, `check_evidence.py --report <report.md>` only checks that cited files exist and cannot prove freshness or capture coverage; add `--manifest` to scope it to the declared set.
