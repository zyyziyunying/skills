---
name: threejs-interaction
description: "Picking with raycasting, camera controls, transform gizmos, drag, hover and box selection for three.js, identical under WebGL and WebGPU. Use when handling mouse, touch or keyboard input, detecting clicks on 3D objects, adding camera controls, or making scene objects interactive."
---

# Three.js Interaction

Use the locked Three.js version and renderer. Examples target r186 and the
packaged game starter uses r184. Check APIs against the installed version
before copying examples.

Determine who owns pointer input, the active camera and the displayed canvas
rectangle. For React Three Fiber events use the renderer’s existing event system.

## Implementation checks

- Convert pointer coordinates relative to the canvas bounds before raycasting. Filter
  candidates by layer and choose the intended hit.
- Keep camera controls and object manipulation from competing for a drag. Restore
  controls on release and cancellation.
- Use a picking proxy when shader displacement makes visible geometry differ from CPU
  geometry.

Check picking after scroll and resize, drag outside the canvas and cancel
mid-gesture. Verify controls recover and listeners are removed on teardown.

## Load only the relevant reference

- [Quick start, intersections and raycasting](references/picking.md)
- [Camera and navigation controls](references/controls.md)
- [Transform and drag controls, selection and coordinate conversion](references/selection.md)
- [WebGPU and displaced-surface picking](references/webgpu.md)
- [Migration pitfalls and common mistakes](references/troubleshooting.md)

## See Also

- `threejs-fundamentals` - scenes, cameras, renderer setup and the animation loop
- `threejs-animation` - animating objects in response to interaction
- `threejs-postprocessing` - outline and bloom effects for selection highlights
- `threejs-loaders` - loading the glTF models you make interactive
- `threejs-react-three-fiber` - pointer-event props and drei controls when the scene is written in React
