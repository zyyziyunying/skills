---
name: threejs-animation
description: "Animate Three.js objects with keyframes or procedural motion, play and blend glTF clips, pose skeletons and drive morph targets on WebGL or WebGPU with TSL."
---

# Three.js Animation

Use the locked Three.js version and renderer. Examples target r186 and the
packaged game starter uses r184. Check APIs against the installed version
before copying examples.

Identify which object owns the animated properties. Inspect clip names, duration,
track bindings and the model hierarchy before changing playback.

## Implementation checks

- Use one mixer per independently controlled root. Advance it once per frame with
  delta time in seconds.
- Use actions and weights for clip transitions. For procedural motion, isolate
  offsets from transforms already written by the mixer.
- Check that each key time has a full value and that position, quaternion and morph
  tracks address the intended nodes.

Play through a transition and a loop boundary. Check motion at different frame rates
and release unused actions and bindings when removing the model.

## Load only the relevant reference

- [Quick start, track formats, mixers and actions](references/clips.md)
- [glTF playback, skeletal poses and morph targets](references/characters.md)
- [Weighted blends, clip utilities, procedural motion and performance](references/blending.md)
- [WebGPU animation and TSL oscillators](references/webgpu.md)
- [Migration pitfalls and common mistakes](references/troubleshooting.md)

## See Also

- `threejs-fundamentals` — render loop, Timer, renderer and scene setup
- `threejs-loaders` — loading glTF models and their animation clips
- `threejs-shaders` — GPU vertex displacement with TSL or ShaderMaterial
