# flutter_scene performance reference

Companion to the `flutter_scene-performance` skill. The skill states the budget, the measure-first rule, and the fixed remediation order. This file expands each step with the real API, when it helps and when it does not, the diagnosis that maps a wrong frame time to a thread, and an honest account of the measurement tooling.

Verify any symbol here against `lib/src` before relying on it; the inventory in the `flutter_scene-idioms` skill (`references/what-exists.md`) is the fuller API map.

## The two threads, concretely

A frame is built on the UI thread and drawn on the raster thread, and they overlap across frames (frame N rasters while frame N+1 builds). Either thread over budget drops the frame.

- **UI thread work** is Dart. flutter_scene walks the scene graph, computes world transforms, runs frustum culling, ticks every component's `update`, and encodes the draw list. Cost scales with node count, component count, and how much per-frame Dart you run in `onTick` or component `update`.
- **Raster thread work** runs on the CPU and coordinates Flutter/Impeller rendering with the GPU. Raster duration can include backend waits. Pixel count, overdraw, shadows, and post-processing affect rendering cost, but a long raster frame alone does not measure hardware GPU execution. See the [Flutter profiling guide](https://docs.flutter.dev/perf/ui-performance#review-the-threads).

## Diagnosis, symptom to thread

Read the two thread graphs in DevTools (or the performance overlay) and match the over-budget one to a cause.

| Observation | Over-budget thread | Likely cause | Go to step |
| --- | --- | --- | --- |
| UI time high, raster fine | UI | Too many nodes/draws or heavy per-frame Dart | 1 instancing, 3 culling |
| UI time scales with object count | UI | Thousands of separate nodes for one repeated mesh | 1 instancing |
| UI time high with a huge static world | UI | No culling; whole graph walked every frame | 3 culling |
| Raster time high, UI fine | Raster | Too many pixels or post passes | 4 post stack, 5 consolidation |
| Raster time high, and it tracks resolution | Raster | Fill-bound; too many pixels | 4 `renderScale`, AA |
| Raster spikes only when shadows are on | Raster | Every caster re-encoded per frame | 6 static shadows |
| Raster time tracks the number of distinct materials | Raster | State-change churn from per-node materials/textures | 5 consolidation |
| Jank only on phone or web, smooth on desktop | Whichever is over budget there | Desktop GPU was hiding it | measure on the real target |

If both threads are near budget, fix the UI thread first (steps 1 to 3); a lighter draw list also lightens the raster thread.

## Measurement tooling, honestly

Built-in runtime statistics are available through `scene.renderStats`, exported by `package:flutter_scene/scene.dart`. Read `latest` after a scene frame completes; it is null before the first one. `history` retains completed frames (120 by default, controlled by `historyLength`), and `frameCount` counts them. Collection does not require a profiling define or render-graph capture.

| API | What it measures |
| --- | --- |
| `frame.counters` from `scene.renderStats.latest` | Draw calls, instances, processed vertices/indices, culling, batching, and pipeline counters. `vertices` includes instance multiplicity; it is not a visible-triangle count. |
| `frame.cpuMicros` | Elapsed CPU-side time scoped inside `Scene.renderViews`; it does not cover the complete Flutter frame or display presentation. |
| `frame.views[i].cpuMicros` and `frame.views[i].passes[j].cpuMicros` | Elapsed CPU-side view/render-graph and pass-encoding scopes. These stopwatch durations can include synchronous backend waits. |
| `RenderPassStats.gpuMicros` | Null in flutter_scene 0.24.3: GPU timestamp queries are not populated. Report GPU execution time as unmeasured. |

`scene.frameTime` does not exist. Keep the scene's CPU scopes separate from Flutter's build/raster timings and from hardware GPU execution time.

- **Profile mode is mandatory.** `flutter run --profile --enable-flutter-gpu`. Debug builds carry assertions and skip AOT optimization, so their timings do not reflect a release build. A number taken in debug mode is not a performance number.
- **DevTools Performance view** shows per-frame UI and raster durations, flags janky frames, and lets you expand a frame's timeline. Use it alongside the scene's counters and CPU scopes. Flutter's [FrameTiming](https://api.flutter.dev/flutter/dart-ui/FrameTiming-class.html) exposes build/raster durations; neither is a hardware GPU timestamp measurement.
- **The performance overlay** gives the same two thread graphs in-app for a quick read without attaching DevTools. Even its graph labeled GPU reports raster-thread time; the raster thread itself runs on the CPU.
- **Optional stdout profiling.** `--dart-define=FLUTTER_SCENE_PROFILE=true` adds sampled CPU pass timings and encoder summaries. `FLUTTER_SCENE_PROFILE_ENCODER` is the encoder log prefix, not another required define.
- **A `Stopwatch`** around the per-frame work (the `onTick` body, or a component `update`) measures only that CPU-side elapsed scope. It cannot establish raster-thread or hardware GPU execution time.
- **Render-graph capture and editor MCP.** `scene.captureRenderGraph(...)` supplies `CapturedPass.cpuMicros` and optional snapshots of GPU textures. The timings come from the same CPU stopwatch around each pass's `execute`; texture capture does not add GPU timestamp measurements. Capture requires `Scene.debugAllowRenderGraphCapture = true` and a frame that actually renders. Editor MCP tools are available only when connected; do not assume a general running app has them.

Source scope: checked against flutter_scene 0.24.3, especially `lib/src/scene.dart`, `lib/src/render/render_stats.dart`, `lib/src/render/render_graph.dart`, and `lib/src/render/render_graph_capture.dart`. Recheck these files in the resolved package when upgrading.

## Step 1, instancing

`InstancedMesh` holds one `geometry`/`material` pair and one transform per copy. The whole set encodes as a single draw and, by default, a single frustum cull test.

```dart
final mesh = InstancedMesh(
  geometry: someGeometry,
  material: sharedMaterial,   // one material for the whole batch
);
for (final placement in placements) {
  mesh.addInstance(placement.transform, color: placement.tint); // matrix is cloned
}
scene.add(Node()..addComponent(InstancedMeshComponent(mesh)));
```

- `addInstance(Matrix4, {Vector4? color})` returns an index; the matrix is cloned, so mutating your copy afterward is safe. Per-instance `color` is a linear RGBA multiplier.
- Edit later with `setInstanceTransform(i, m)`, `setInstanceColor(i, color)`, `removeInstanceAt(i)`, `clearInstances()`, or move the whole batch in one pass with `updateInstanceTransforms((list) { ... })`.
- **Culling default.** `cullInstances` defaults to `false`, so the batch is culled as one unit against its combined bounds, not per instance. Turn `cullInstances: true` on only for a batch spread across a large area where many instances are off-screen, since per-instance culling adds CPU work.
- **When it helps.** Repeated geometry, foliage, crowds, tiles, debris, particles-as-meshes. It is the largest UI-thread win available, because N separate nodes become one. It does nothing for a scene of distinct meshes.
- **Winding trap.** A mirrored (negative-determinant) instance edited with `updateInstanceTransforms(recomputeWinding: false)` renders inside-out. Keep instance edits orientation-preserving, or let winding recompute.

See the `flutter_scene-procedural` skill for the full scatter-on-terrain pattern.

## Step 2, level of detail

`LodComponent(List<LodLevel>)` draws one of several mesh variants per frame, chosen from how large the object appears on screen.

```dart
node.addComponent(LodComponent([
  LodLevel(geometry: high, material: mat, screenSize: 0.4),
  LodLevel(geometry: mid,  material: mat, screenSize: 0.15),
  LodLevel(geometry: low,  material: mat, screenSize: 0.04), // set 0.0 to never cull
]));
```

- `screenSize` is the projected bounding-sphere diameter as a fraction of viewport height. Levels are highest detail first, strictly descending. The engine draws the highest-detail level whose threshold the object still meets, and draws nothing below the last threshold (the cull floor).
- Selection is screen-size based, so it is field-of-view aware and resolution independent, and it is per view (a split-screen frame can pick different levels per view).
- `LodComponent(levels, {lodBias = 1.0, hysteresis = 0.1, blendRange = 0.0})`. `lodBias` above `1` keeps detail farther away; `hysteresis` is a dead-band so an object on a boundary does not flip-flop; `blendRange` above `0` dither-cross-fades adjacent levels to remove the pop (honored by the built-in lit and unlit materials).
- **Limitation that matters for shadows.** The shadow and depth-prepass passes always draw the highest-detail level and ignore the LOD cull. So LOD lightens the color pass, not shadow or depth cost. A shadow-heavy scene needs step 6, not LOD.
- **Not for instanced draws.** A `LodComponent` draws a single mesh and picks one level for the whole node; it does not combine with hardware instancing.

## Step 3, culling

Skip work for things the camera cannot see.

- **`Node.frustumCulled`** (default `true`) skips a subtree whose `combinedLocalBounds` do not intersect the camera frustum. Leave it on. Set it `false` only where the cached bound is known-stale or misleading (procedural geometry you regenerate, large terrain pieces). A subtree that reports no bound (skinned content, geometry without a computable bound) is treated as always visible regardless of the flag.
- **`RenderView.cullingPlanes`** (`List<Plane>`, default empty) adds extra clip planes beyond the frustum, for portal or region culling.
- **Layers.** `node.layers` (a 32-bit mask, default `kRenderLayerDefault` which is layer 0, not inherited by children) against `RenderView.layerMask` (default `kRenderLayerAll`) decides whether a view draws a node at all, when `node.layers & view.layerMask != 0`. Put editor gizmos, an inset viewport's contents, or a minimap's set on their own layer and give each view the mask it needs, so a view skips whole sets cheaply.
- **When it helps.** Large worlds where much of the graph is off-screen each frame. Culling is a UI-thread win (fewer nodes encoded) that also lightens the raster thread (fewer draws).

## Step 4, shrink the post stack

Screen-space effects add GPU work; some also add passes and CPU encoding work. Turning off effects you do not need can reduce rendering cost; re-measure the over-budget stage to verify the effect. All the scene-wide look fields live on `EnvironmentSettings` (see the `flutter_scene-looks` skill); each effect has an `*Enabled` flag, off by default.

- **Turn effects off.** `ambientOcclusionEnabled`, `screenSpaceReflectionsEnabled`, `godRaysEnabled`, `depthOfFieldEnabled`, `bloomEnabled`, and the rest default `false`. A preset the app copied may have turned several on; drop the ones the scene does not visibly need. Ambient occlusion, screen-space reflections, god rays, and depth of field are the heavy ones.
- **Half-resolution AO.** `ambientOcclusionHalfResolution` defaults `true`; keep it. Full-resolution AO roughly doubles that pass's cost for little visible gain on most content.
- **Cheaper depth of field.** `depthOfFieldQuality` (`DepthOfFieldQuality.low`/`medium`/`high`, default `medium`) trades gather taps and cleanup passes for time. Step it down to `low` on mobile.
- **Render fewer pixels.** `Scene.renderScale` (default `1.0`), or per-view `RenderView.renderScale`, renders the scene at a fraction of resolution and upscales. Dropping to `0.75` cuts fill cost by nearly half and is often barely visible after anti-aliasing. This is the biggest lever for a fill-bound (resolution-tracking) raster time.
- **Step anti-aliasing down.** `Scene.antiAliasingMode`. `AntiAliasingMode.auto` picks `msaa` where supported else `fxaa`. `msaa` is cheap on mobile tilers and highest quality; `fxaa` is a single post pass on every backend; `smaa` is cleaner than `fxaa` but three post passes (~3x its cost), so step it down to `fxaa` or `none` on a raster-bound target; `none` is free. Read what actually runs with `Scene.effectiveAntiAliasingMode`.
- **Do not re-capture reflection probes per frame.** A `ReflectionProbeComponent` capture (or `Scene.captureEnvironment`) renders the scene six times, a large one-frame spike. Let it capture once on activate and only call `requestCapture()` when the scene visibly changes, never every frame.
- **When it helps.** Any raster-bound scene. The `clean` look in the looks skill is nearly free; a full `moody` stack (AO plus SSR plus god rays plus DoF plus grain) is the heaviest. Do not stack all of those on a low-end target without profiling.

## Step 5, texture and material consolidation

Every distinct material and texture is a potential state change and bind on the raster thread. Fewer of them means a shorter, cheaper draw list.

- **`TextureAtlas`** packs many equally sized tiles (voxel faces, sprite sheets, terrain tiles) into one texture, so a single material and draw call cover every tile. Resolve a tile's UV box with `tileBounds(index)` or map a within-tile coordinate with `tileUv(index, u, v)`, write those into the mesh's texture coordinates, and build the bound material with `toMaterial()`. `generateSolidColorAtlasPixels(tileColors:, columns:, tileSize:, padding:)` builds placeholder pixels to bring the atlas path up before real art exists.
- **Share one `Material` instance** across many nodes rather than constructing a new one per node. Identical materials that are separate objects still churn binds; the same object does not. Build the material once and reuse the reference.
- **`MaterialsVariantsComponent`** switches an imported model between its named `KHR_materials_variants` sets in place (`MaterialsVariantsComponent.of(model)?.select('name')`), instead of duplicating a model per look. Read `variants` for the declared names; `select(null)` restores defaults.
- **When it helps.** Scenes whose raster time tracks the count of distinct materials or textures, tile-based worlds, and models shown in several finishes.

## Step 6, static shadows

Shadow casting re-encodes every caster into the shadow map each frame by default. `Node.shadowStatic = true` promises a caster will not change and lets the engine cache its shadow-map tiles across frames.

```dart
staticWorldNode.shadowStatic = true;  // set per mesh-bearing node; not inherited
```

- **The contract.** The node's geometry, material coverage, and world transform must not change while mounted. In return, the engine renders it into cached shadow-map tiles reused across frames instead of re-encoding it every frame. Dynamic nodes (the default) still cast per-frame shadows on top of the cache, so a moving character over a static world works.
- **Not inherited.** Set it on each mesh-bearing node, not once on a root.
- **Stale-shadow caveat.** A static node that does change (moves, remeshes, edits material coverage) shows stale shadows until its render item re-registers. Flag only genuinely static content.
- **Displacement caveat.** A material with a `vertex { }` displacement stage should stay dynamic, since its cached shadow would not follow a camera-dependent displacement.
- **When it helps.** Large static worlds with a shadow-casting `DirectionalLight`. The win scales with how many static casters you have; a mostly static level with a few moving actors is the ideal case.

## Order and stopping

Fix the measured over-budget thread first, top-down within it, and re-measure after each change so cause and effect stay legible. Stop when the frame chart clears budget on the real target; there is no reason to keep optimizing a thread that is already under budget while the other one janks. The whole point of measuring first is to avoid spending a step's effort on the thread that was never the problem.
