# Three.js React Three Fiber — Adaptive rendering, frame cost and disposal

## Performance

Render on demand: nothing changes, nothing renders.

```jsx
import { useEffect, useRef } from "react";
import { useThree } from "@react-three/fiber";

function OnDemand() {
  const ref = useRef();
  const invalidate = useThree((state) => state.invalidate);
  // under <Canvas frameloop="demand"> imperative changes are invisible to React — request a frame for them
  useEffect(() => {
    const id = setInterval(() => {
      ref.current.rotation.y += 0.5;
      invalidate();
    }, 100);
    return () => clearInterval(id);
  }, [invalidate]);
  return (
    <mesh ref={ref}>
      <boxGeometry args={[1, 1, 1]} />
      <meshNormalMaterial />
    </mesh>
  );
}
```

React changes (props, state) invalidate automatically. Never call `setState` in `useFrame` — mutate objects through refs, as the Quick Start does; a store or `flushSync` covers the rare case the DOM must follow per-frame values.

Many copies of one shape share one draw call through `Instances`; each `Instance` is a declarative transform (and optional `color`) that composes into the instanced matrix every frame:

```jsx
import { Instance, Instances } from "@react-three/drei";

function Crowd({ count = 200 }) {
  return (
    <Instances limit={count} castShadow>
      <capsuleGeometry args={[0.25, 0.8, 4, 12]} />
      <meshStandardMaterial />
      {Array.from({ length: count }, (_, i) => (
        <Instance
          key={i}
          position={[(i % 15) - 7, 0.65, Math.floor(i / 15) - 7]}
          color={`hsl(${(i * 37) % 360}, 60%, 55%)`}
        />
      ))}
    </Instances>
  );
}
```

`Detailed` picks one of its children by camera distance (three's `LOD`), for cheap far-field geometry: child i shows from `distances[i]` on (the first entry is 0), and `hysteresis` is a fraction of that distance that delays the switch back to finer detail:

```jsx
import { Detailed } from "@react-three/drei";

<Detailed distances={[0, 15, 40]} hysteresis={0.1}>
  <mesh><sphereGeometry args={[1, 64, 32]} /><meshStandardMaterial /></mesh>
  <mesh><sphereGeometry args={[1, 16, 8]} /><meshStandardMaterial /></mesh>
  <mesh><sphereGeometry args={[1, 8, 4]} /><meshStandardMaterial /></mesh>
</Detailed>
```

Adaptive resolution: controls with `regress` drop `performance.current` to `min` (default 0.5) while dragging and restore it after 200 ms; `AdaptiveDpr` sets the pixel ratio to that value times the first ratio the Canvas resolved, so every drag ends at that first ratio. `PerformanceMonitor` samples real frame rates and reports through callbacks — it does not touch the pixel ratio itself. Drive the Canvas `dpr` prop from its callbacks through React state, because the Canvas re-applies that prop whenever it re-renders, which undoes a `setDpr` call made from inside it; keep `AdaptiveDpr` out of that Canvas, or the next drag restores the first ratio over a lowered `dpr`:

```jsx
import { useState } from "react";
import { Canvas } from "@react-three/fiber";
import { OrbitControls, AdaptiveDpr, PerformanceMonitor } from "@react-three/drei";

// lower the resolution while the controls move
export function DragTunedApp() {
  return (
    <Canvas dpr={[1, 2]}>
      <OrbitControls regress />
      <AdaptiveDpr pixelated />
      {/* scene contents */}
    </Canvas>
  );
}

// let the measured frame rate pick the resolution through the dpr prop
export function MonitoredApp() {
  const [dpr, setDpr] = useState([1, 2]);
  return (
    <Canvas dpr={dpr}>
      <OrbitControls />
      <PerformanceMonitor
        onDecline={() => setDpr(1)}
        onIncline={() => setDpr([1, 2])}
        flipflops={3}
        onFallback={() => setDpr(1)}
      />
      {/* scene contents */}
    </Canvas>
  );
}
```

Beyond fiber-specific tools: cap `dpr`, prefer KTX2 textures, merge or instance geometry, dispose what you unmount — see `threejs-performance`.

## Disposal

Fiber disposes what it creates when it unmounts (scheduled for idle time): the object behind every JSX element, geometries, materials and textures declared as JSX children included, and the renderer it built from `gl` props or a factory. Objects passed in through props (`geometry={...}`, `map={...}`) and primitives are never disposed, and `dispose={null}` exempts an element and its children. A renderer instance you passed in is not disposed, but fiber forces its context loss on unmount, so it cannot be reused. Assets loaded through `useLoader`, `useGLTF` and `useTexture` stay cached for remounts; the hook's `clear` only drops the cache entry, so dispose the geometries, materials and textures you no longer need yourself. The module-level `dispose(object)` export calls `dispose()` on the object and on each of its own properties that has one (a mesh's geometry and material); it does not visit children, so traverse a tree yourself.
