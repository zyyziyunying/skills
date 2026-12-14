---
name: threejs-shaders
description: "Custom GLSL vertex and fragment shaders: uniforms, varyings, shader chunks, extending built-in materials, instanced attributes, plus the same effects as node materials with TSL on WebGPU. Use when writing a shader, a custom material or effect, moving vertices in a shader, or porting GLSL to TSL."
---

# Three.js Shaders

Use the project's locked `three` version and renderer. The examples target
r186, while the game scaffold pins r184. Check chunk names and TSL exports
against the installed package before porting examples across releases.

## Choose the renderer path

- With `WebGLRenderer`, use `ShaderMaterial` for custom GLSL. Use
  `onBeforeCompile` to retain a built-in material's lighting and maps.
- With `WebGPURenderer`, including its WebGL fallback, use node materials
  from `three/webgpu` and TSL from `three/tsl`. Build displacements on
  `positionLocal` to retain skinning, morphs and instancing.

## Minimal WebGL material

For an existing scene, start with a uniform color before adding motion.

```javascript
import * as THREE from "three";

const material = new THREE.ShaderMaterial({
  uniforms: { tint: { value: new THREE.Color(0x0066ff) } },
  vertexShader: `
    void main() {
      gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
    }
  `,
  fragmentShader: `
    uniform vec3 tint;
    void main() {
      gl_FragColor = vec4(tint, 1.0);
      #include <tonemapping_fragment>
      #include <colorspace_fragment>
    }
  `,
});
```

Keep `glslVersion` unset for this material's `gl_FragColor` alias. Update
`material.uniforms.tint.value` in place. Avoid redeclaring injected matrices
and attributes. For instanced meshes apply `instanceMatrix` explicitly.
Keep normals and view vectors in the same coordinate space.

## Read only the relevant example

- [WebGL materials](references/webgl-materials.md) covers a complete animated
  example, raw GLSL declarations, uniform types, opacity and color output.
- [GLSL effects and debugging](references/glsl-effects.md) covers displacement,
  Fresnel, dissolve, custom attributes, shader chunks, program caching and
  compile failures. Check the assembled source when a patch fails.
- [WebGPU and TSL](references/webgpu-tsl.md) covers node material setup,
  portable functions, animation, discard, displacement and renamed APIs.

## See Also

- `threejs-materials` — built-in materials and their texture maps, when a standard material already does the job
- `threejs-textures` — loading textures, color spaces and UV channels for maps sampled in shaders
- `threejs-postprocessing` — full-screen passes (bloom, outline) instead of per-object shaders
