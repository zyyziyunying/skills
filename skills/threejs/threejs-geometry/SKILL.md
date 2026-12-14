---
name: threejs-geometry
description: "Creating and shaping three.js geometry: built-in shapes, 3D text, vertex buffers and attributes, merging, instancing, batching, point clouds and lines, on WebGL or with WebGPU and TSL. Use when building 3D shapes or text, custom vertex data, custom meshes, instanced meshes, or point clouds."
---

# Three.js Geometry

Use the locked Three.js version and renderer. Examples target r186 and the
packaged game starter uses r184. Check APIs against the installed version
before copying examples.

Choose the representation from the topology and update pattern. Check the existing
coordinate convention, expected vertex attributes and material before allocating
buffers.

## Implementation checks

- Start with a built-in shape when it fits. For custom geometry, check index bounds,
  attribute counts, winding, normals and UV seams.
- Use instancing for repeated geometry. Compare merging and batching for static or
  varied meshes, taking culling and material boundaries into account.
- After changing positions or instance transforms, mark changed buffers for upload
  and refresh affected bounds.

Inspect silhouettes, back faces, seams and visibility at the edge of the camera
frustum. Measure draw calls on the target renderer when optimizing.

## Load only the relevant reference

- [Quick start, built-in shapes and 3D text](references/shapes.md)
- [Buffer attributes, edges, wireframes, points and lines](references/buffers.md)
- [Instancing, batching, geometry utilities, transforms, morphs and disposal](references/instances.md)
- [WebGPU line, point, batching and TSL attribute differences](references/webgpu.md)
- [Migration pitfalls and common mistakes](references/troubleshooting.md)

## See Also

- `threejs-fundamentals` - scene setup, the render loop, Object3D transforms and disposal.
- `threejs-materials` - material types and settings for the meshes built here.
- `threejs-shaders` - ShaderMaterial vertex and fragment code for WebGLRenderer.
- `threejs-animation` - animating morph target influences and transforms over time.
- `threejs-loaders` - glTF and other formats that bring their own geometry.
- `threejs-performance` - choosing between merging, instancing, batching and LOD by measured draw calls.
