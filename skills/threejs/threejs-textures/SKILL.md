---
name: threejs-textures
description: "Three.js textures: image loading, color spaces, UV channels and transforms, texture types from canvas to HDR and KTX2, render targets, texture memory. Use when working with images on materials, UV coordinates, cubemaps, render targets or texture optimization; on WebGL or with WebGPU and TSL."
---

# Three.js Textures

Use the locked Three.js version and renderer. Examples target r186 and the
packaged game starter uses r184. Check APIs against the installed version
before copying examples.

Identify the texture’s role, source format, UV set, renderer and lifetime. Trace one
map from loading to its material slot before changing global color settings.

## Implementation checks

- Mark ordinary display-encoded color images as sRGB. Keep numeric maps such as
  normals and roughness in their data space.
- For seams or blur inspect UV channels, transforms, wrapping, filtering and mipmaps.
  Match compressed texture transcoders to the locked release.
- Separate environment lighting from the visible background. Avoid sampling the
  render target currently being written.

Check the mapped surface at near and far distances. Verify orientation, color,
repeated tiles and texture memory after replacement and cleanup.

## Load only the relevant reference

- [Quick start, loading, color space, transforms, filters and texture types](references/sampling.md)
- [KTX2, environment maps, render targets and dynamic reflections](references/environment.md)
- [UV channels, atlases, material slots and disposal](references/mapping.md)
- [WebGPU texture setup and TSL sampling](references/webgpu.md)
- [Migration pitfalls and common mistakes](references/troubleshooting.md)

## See Also

- `threejs-materials` — material properties, blending, and physical materials beyond texture slots.
- `threejs-loaders` — loading managers, glTF models, and the loader family generally.
- `threejs-shaders` — custom GLSL texture sampling under WebGLRenderer.
- `threejs-lighting` — environment lighting and light units.
- `threejs-asset-pipeline` — encoding a model's textures to KTX2, WebP or AVIF with gltf-transform.
