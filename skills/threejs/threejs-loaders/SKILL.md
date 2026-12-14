---
name: threejs-loaders
description: "Loading three.js assets: glTF with Draco, meshopt and KTX2 compression, other model formats, textures, HDR and EXR environments, progress, caching, cloning and disposal. Use when loading 3D models, textures or environment maps, or managing loading progress, on WebGL or with WebGPU and TSL."
---

# Three.js Loaders

Use the project's locked `three` version, matching addons and renderer.
The examples target r186, while the game scaffold pins r184. Before
using a newer example, check the installed loader exports, decoder
locations and disposal APIs. Match self-hosted decoders to the shipped
release.

## Load a model into an existing scene

```javascript
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";

const gltf = await new GLTFLoader().loadAsync("model.glb");
scene.add(gltf.scene);
```

- Handle a rejected load at the application boundary. Use a shared
  `LoadingManager` for progress across loaders. Completion alone does
  not prove every resource succeeded.
- Check the file's compression extensions and configure the required
  Draco, meshopt or KTX2 support before loading. In the r184 scaffold,
  configure the deployed Draco and Basis directories explicitly. With `WebGPURenderer`,
  await `renderer.init()` before KTX2 detection or PMREM generation.
- If a PBR model is black, check the lights and `scene.environment`.
  For replacement textures on glTF, set `flipY = false`. Use
  `SRGBColorSpace` for LDR color and `NoColorSpace` for scalar data.
- Use `SkeletonUtils.clone()` for independently animated copies. Before
  disposal, check which meshes share geometry, materials and textures.

## Read only the relevant example

- [Models and renderers](references/models.md) covers complete WebGL and
  WebGPU examples, glTF animation, compression, transforms, OBJ, FBX,
  STL, PLY, USD and Gaussian splats.
- [Textures and environments](references/textures.md) covers texture
  uploads, cube faces, HDR, EXR, Ultra HDR and generated environments.
- [Loading and resource lifetime](references/lifecycle.md) covers progress,
  cancellation, parallel loads, buffers, URL rewriting, caching, cloning
  and disposal.

## See Also

- `threejs-fundamentals` - renderer setup, resize handling and the app scaffold around loaded assets
- `threejs-textures` and `threejs-materials` - texture properties and color spaces, and adjusting the materials loaded models come with
- `threejs-asset-pipeline` - compressing and optimizing glTF files before they reach these loaders
- `threejs-animation` - AnimationMixer, clips and skinned-mesh playback
