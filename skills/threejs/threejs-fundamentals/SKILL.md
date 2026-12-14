---
name: threejs-fundamentals
description: "Three.js scene setup: scenes and fog, cameras, the renderer and tone mapping, the animation loop, object hierarchies, transforms, core math and cleanup, on WebGL or with WebGPU and TSL. Use when creating a scene from scratch, configuring a camera or renderer, handling resize, or arranging objects."
---

# Three.js Fundamentals

Use the locked Three.js version and renderer. Examples target r186 and the
packaged game starter uses r184. Check APIs against the installed version
before copying examples.

Find the code that owns the canvas, scene, renderer, camera and render loop. Reuse
that lifecycle. For a React-owned Canvas, start with `threejs-react-three-fiber`.

## Implementation checks

- Choose a perspective or orthographic camera for the framing. On resize, update the
  renderer and camera projection from the actual container dimensions.
- Use one animation loop and advance the timer once per frame. Keep CSS dimensions
  separate from drawing-buffer pixels.
- Decide whether a transform is local or world-space before reparenting or converting
  coordinates.

Render a known object, resize the container and remount the scene. Check framing,
duplicate loops and disposal of resources owned by the scene.

## Load only the relevant reference

- [Quick start, imports, fog, cameras and WebGLRenderer](references/setup.md)
- [Object hierarchy, coordinate conventions and math](references/transforms.md)
- [Loading managers, cleanup and performance](references/lifecycle.md)
- [WebGPU initialization and node materials](references/webgpu.md)
- [Migration pitfalls and common mistakes](references/troubleshooting.md)

## See Also

- `threejs-geometry` — creating and editing BufferGeometry, instancing, merging, bounding volumes.
- `threejs-materials` — choosing and configuring materials and their texture slots.
- `threejs-textures` — loading textures, color spaces, UV channels.
- `threejs-lighting` — light types, units, and shadow configuration.
- `threejs-animation` — the AnimationMixer and clip system for keyframed motion.
- `threejs-interaction` — raycasting, pointer events, and camera controls.
- `threejs-loaders` — glTF and other file loaders, async loading patterns.
- `threejs-shaders` — ShaderMaterial and GLSL on WebGLRenderer, TSL node materials on WebGPURenderer.
- `threejs-postprocessing` — EffectComposer passes and the WebGPU render pipeline.
- `threejs-performance` — measuring frame cost and cutting draw calls, memory and fill rate.
- `threejs-react-three-fiber` — the same scene graph written as React components.
