---
name: threejs-materials
description: "Choosing and configuring three.js materials - unlit, diffuse, specular, PBR, toon, point and line materials - shared properties like blending and stencil, environment response, and the WebGPU node-material and TSL equivalents. Use when styling meshes or tuning material behavior."
---

# Three.js Materials

Use the locked Three.js version and renderer. Examples target r186 and the
packaged game starter uses r184. Check APIs against the installed version
before copying examples.

Inspect the mesh attributes, lighting, texture roles and renderer. Check whether
other meshes share the material before editing it.

## Implementation checks

- Use an unlit material to isolate texture and geometry issues. Use standard PBR for
  lit surfaces and physical features only when the surface needs them.
- Choose cutouts or blending based on the alpha edge. Check depth writes, sorting and
  back faces when surfaces overlap.
- For custom shading, match the implementation to the renderer. Keep shader variants
  and uniform changes separate.

Inspect the surface under representative lighting and from multiple angles. Recheck
shared instances, map updates and resource ownership on disposal.

## Load only the relevant reference

- [Quick start, material selection, basic, lit, PBR, toon and depth materials](references/surfaces.md)
- [Points, lines and WebGL shader materials](references/specialized.md)
- [Shared properties, groups, environment maps, updates, cloning and disposal](references/properties.md)
- [WebGPU support and node materials](references/webgpu.md)
- [Migration pitfalls and common mistakes](references/troubleshooting.md)

## See Also

- `threejs-textures` - loading, color spaces, filters and channels in depth
- `threejs-shaders` - GLSL authoring, shader chunks and debugging under WebGLRenderer
- `threejs-lighting` - lights, shadows and how they interact with materials
