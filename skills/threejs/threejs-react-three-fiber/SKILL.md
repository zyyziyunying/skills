---
name: threejs-react-three-fiber
description: "Building three.js scenes from React with React Three Fiber and drei: renderer setup, the scene graph as JSX, frame-loop, state and loading hooks, pointer events, and adaptive performance, on WebGL or with WebGPU and TSL. Use when writing React components that render three.js."
---

# Three.js React Three Fiber

Use the locked Three.js version and renderer. Examples target r186 and the
packaged game starter uses r184. Check APIs against the installed version
before copying examples.

Check the installed React, Fiber, drei and Three.js versions together. Examples
assume React 19, Fiber 9.8 and drei 10.7. Identify the Canvas owner and its parent’s
dimensions.

## Implementation checks

- Use hooks inside Canvas and let Fiber drive the loop. Use refs and frame delta for
  frequent motion, and React state for discrete changes.
- Decide which objects should receive a pointer event before stopping propagation.
  Check intersections and capture behavior.
- Account for loader caches and shared resources. Clone when instances need
  independent state and dispose only resources the component owns.

Exercise loading, interaction and unmount/remount. For demand rendering, verify that
changes invalidate the frame and idle scenes stop drawing.

## Load only the relevant reference

- [Quick start, Canvas props, JSX, hooks and pointer events](references/canvas.md)
- [Asset loading, Suspense and drei helpers](references/assets.md)
- [Adaptive rendering, frame cost and disposal](references/performance.md)
- [Async WebGPU setup, JSX types and TSL](references/webgpu.md)
- [Migration pitfalls and common mistakes](references/troubleshooting.md)

## See Also

- `threejs-fundamentals` - the renderer, scene and camera concepts the Canvas manages for you
- `threejs-loaders` - loader configuration, compression and disposal in depth
- `threejs-interaction` - raycasting and controls beyond fiber's pointer events
- `threejs-shaders` - TSL node materials and slots used inside fiber elements
- `threejs-performance` - profiling and optimization beyond fiber's adaptive tools
- `threejs-asset-pipeline` - gltfjsx components, and compressing models before useGLTF loads them
