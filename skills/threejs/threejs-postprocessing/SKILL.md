---
name: threejs-postprocessing
description: "Three.js post-processing: composer pass chains, built-in renderer effects, and the WebGPU/TSL node pipeline — bloom, depth of field, ambient occlusion, custom screen effects. Use when adding visual effects, color grading, blur, glow, or screen-space shaders, on WebGL or with WebGPU and TSL."
---

# Three.js Post-Processing

Use the locked Three.js version and renderer. Examples target r186 and the
packaged game starter uses r184. Check APIs against the installed version
before copying examples.

Trace the existing render path from the scene to the display. Select WebGL passes or
a WebGPU node graph according to the project renderer.

## Implementation checks

- Establish a working image without effects first. Add one effect at a time and
  identify which pass owns the scene render.
- Keep intermediate lighting in the intended working space and apply tone mapping and
  output conversion once.
- Resize render targets with the canvas. Check depth, antialiasing and resolution
  requirements before chaining effects.

Compare the same frame with effects disabled and enabled. Inspect highlights, edge
artifacts and UI legibility, and measure frame cost at the target resolution.

## Load only the relevant reference

- [Quick start, pass order and composer setup](references/composer.md)
- [Selective bloom, depth of field, occlusion, outlines and other passes](references/effects.md)
- [Custom passes and built-in renderer effects](references/custom.md)
- [WebGPU RenderPipeline and TSL effects](references/webgpu.md)
- [Migration pitfalls and common mistakes](references/troubleshooting.md)

## See Also

- `threejs-fundamentals` — renderer creation, sizing, color spaces and the animation loop.
- `threejs-shaders` — GLSL ShaderMaterial authoring and the TSL node language for custom effects.
- `threejs-textures` — render targets and using a post-processed image as a texture.
