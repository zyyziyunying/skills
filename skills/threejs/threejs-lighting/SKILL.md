---
name: threejs-lighting
description: "Set up and tune Three.js lights, physical intensity, shadows, probes and HDR image-based lighting on WebGL or WebGPU. Use for shadow acne, environment brightness and lighting cost."
---

# Three.js Lighting

Use the locked Three.js version and renderer. Examples target r186 and the
packaged game starter uses r184. Check APIs against the installed version
before copying examples.

Identify the material model, tone mapping, exposure and environment before adjusting
light intensity. Hold camera and exposure fixed while comparing lighting changes.

## Implementation checks

- Choose light types by direction, falloff and source size. Check the target object
  and physical units for the selected light.
- For missing shadows inspect renderer settings, casting lights, mesh flags and the
  shadow camera volume before increasing map resolution.
- Evaluate reflections and diffuse fill separately. Check the scene environment
  independently of the visible background.

Compare the same view before and after. Inspect contact shadows, highlights and dark
detail, then measure shadow cost on the target device.

## Load only the relevant reference

- [Quick start, light types, units and area lights](references/lights.md)
- [Shadow settings, bias, alternative shadows and helpers](references/shadows.md)
- [Image-based lighting, probes, setups, animation and performance](references/environment.md)
- [WebGPU lights, probes and shadow differences](references/webgpu.md)
- [Migration pitfalls and common mistakes](references/troubleshooting.md)

## See Also

- threejs-materials — how materials respond to light (roughness, metalness, material.envMap).
- threejs-textures — loading environment maps and setting texture color spaces.
- threejs-shaders — custom GLSL effects such as fresnel rims, extending lit built-in materials with onBeforeCompile, and lit node materials in TSL.
- threejs-postprocessing — bloom and other light-adjacent effects.
- threejs-fundamentals — renderer setup, tone mapping and exposure for physically scaled lights and HDR environments.
