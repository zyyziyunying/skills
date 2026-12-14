# Three.js React Three Fiber — Async WebGPU setup, JSX types and TSL

## WebGPU and TSL

The `gl` prop takes an async factory: construct the WebGPURenderer with the props fiber hands you, await its initialization, return it — fiber waits for the promise inside the Canvas and renders the children once it resolves (a Suspense fallback around the Canvas does not show meanwhile). Because the Canvas seeds its element catalogue from the plain three namespace (which has no node materials), merge the `three/webgpu` namespace in with `extend` before using node-material elements. TSL nodes from `three/tsl` pass through props the same way, but a material compiles its nodes once: build nodes once (module scope or `useMemo`) and animate through `uniform()` values, because a new node passed on a later render is assigned without a recompile until you set `material.needsUpdate = true`:

```jsx
import * as THREE from "three/webgpu";
import { color } from "three/tsl";
import { Canvas, extend, useFrame } from "@react-three/fiber";
import { useRef } from "react";

extend(THREE); // node materials and WebGPU classes join the element catalogue

function Knot() {
  const ref = useRef();
  useFrame((_, delta) => {
    ref.current.rotation.y += delta;
  });
  return (
    <mesh ref={ref}>
      <torusKnotGeometry args={[0.8, 0.3, 128, 24]} />
      <meshBasicNodeMaterial colorNode={color(0x42699c)} />
    </mesh>
  );
}

export default function App() {
  return (
    <Canvas
      camera={{ position: [3, 2, 4], fov: 50 }}
      gl={async (props) => {
        const renderer = new THREE.WebGPURenderer(props);
        await renderer.init();
        return renderer;
      }}
    >
      <color attach="background" args={["#111827"]} />
      <Knot />
    </Canvas>
  );
}
```

Fiber applies its color defaults to a factory's renderer too: ACESFilmicToneMapping (NoToneMapping with `flat`) and sRGB output. WebGPURenderer tone-maps the whole frame, background included, so the same `<color attach="background">` renders darker than under WebGLRenderer unless the Canvas is `flat`.

Checked by rendering under WebGPURenderer on its WebGPU backend and with `forceWebGL: true` (fiber 9.8.2, drei 10.7.9). Working on both backends: the scene graph, hooks, events (the raycaster tests CPU geometry, so `positionNode` displacement is invisible to it), `useGLTF` (loaded materials convert to node materials), `useTexture`, `Preload`, `Center`, `Bounds`, `Instances`, `Detailed`, `OrbitControls`, `CameraControls`, `Html` without `occlude="blending"`, and `Environment` with `preset`, `map` or `.hdr` files; `useProgress`, `AdaptiveDpr` and `PerformanceMonitor` call no renderer API (read in their source).

Not WebGPU-safe: `Text` draws one untextured quad instead of glyphs (troika injects its SDF shader through `onBeforeCompile`), `ContactShadows` (an `onBeforeCompile` depth material and blur `ShaderMaterial`s, which three reports as not compatible), `Html` with `occlude="blending"`, `Environment` with `ground` or with `.jpg`/`.webp` gainmap `files` (both draw through ShaderMaterials; read in the source), and `Environment` with children, which bakes through a cube camera that gives reflections on the WebGPU backend but leaves them black on the WebGL 2 fallback, with no error. TSL material slots (`colorNode`, `positionNode`) behave exactly as in `threejs-shaders` — write `Fn` code, not GLSL.
