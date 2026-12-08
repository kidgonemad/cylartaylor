import { asset, DRACO, tex } from "../utils/asset";
import React, { useRef } from "react";
import { useGLTF } from "@react-three/drei";
import { useKTX2Texture } from "../utils/ktxLoader";
import { useFrame } from "@react-three/fiber";
import { gsap } from "gsap";

import * as THREE from "three";
import { openPlatform, hoverCursor } from "../../montana/open";

export default function Model({ scrollProgress, ...props }) {
  const { nodes, materials } = useGLTF(asset("/models/scene_3.glb"), DRACO);

  const pyramidDoorRef = useRef();
  const lastScrollState = useRef(null);

  const firstJobRef = useRef(null);
  const secondJobRef = useRef(null);

  const firstJobHovered = useRef(false);
  const secondJobHovered = useRef(false);

  const firstJobOriginalZ = -2.754;
  const secondJobOriginalZ = -2.754;

  const firstJobHoverZ = firstJobOriginalZ + 5;
  const secondJobHoverZ = secondJobOriginalZ + 5;

  const lerpFactor = 0.08;

  const scene_3 = useKTX2Texture(tex("scene_3"));

  useFrame(() => {
    if (pyramidDoorRef.current) {
      const currentProgress = scrollProgress.current;
      const isAbove052 = currentProgress >= 0.51;

      if (
        lastScrollState.current !== null &&
        lastScrollState.current !== isAbove052
      ) {
        if (isAbove052) {
          gsap.to(pyramidDoorRef.current.rotation, {
            x: Math.PI / 1.4,
            duration: 1,
            ease: "power2.out",
          });
        } else {
          gsap.to(pyramidDoorRef.current.rotation, {
            x: 0,
            duration: 1,
            ease: "power2.out",
          });
        }
      }

      lastScrollState.current = isAbove052;
    }

    if (firstJobRef.current) {
      const targetZ = firstJobHovered.current
        ? firstJobHoverZ
        : firstJobOriginalZ;
      firstJobRef.current.position.z +=
        (targetZ - firstJobRef.current.position.z) * lerpFactor;
    }

    if (secondJobRef.current) {
      const targetZ = secondJobHovered.current
        ? secondJobHoverZ
        : secondJobOriginalZ;
      secondJobRef.current.position.z +=
        (targetZ - secondJobRef.current.position.z) * lerpFactor;
    }
  });

  return (
    <group {...props} dispose={null}>
      <mesh
        geometry={nodes.Plane072.geometry}
        material={scene_3}
        position={[13.378, 2.616, -2.127]}
        rotation={[Math.PI / 2, 0.026, 0]}
      />
      <mesh
        geometry={nodes.Plane073.geometry}
        material={scene_3}
        position={[9.987, 2.4, -2.5]}
        rotation={[Math.PI / 2, -0.051, 0]}
      />
      <mesh
        geometry={nodes.Plane095.geometry}
        material={scene_3}
        position={[11.683, 2.326, -2.296]}
        rotation={[Math.PI / 2, -0.072, 0]}
      />
      <mesh
        geometry={nodes.Plane096.geometry}
        material={scene_3}
        position={[12.548, 2.414, -2.296]}
        rotation={[Math.PI / 2, 0.023, 0]}
      />
      <mesh
        geometry={nodes.Plane111.geometry}
        material={scene_3}
        position={[10.511, 2.48, -2.362]}
        rotation={[Math.PI / 2, 0.023, 0]}
      />
      <mesh
        geometry={nodes.Plane112.geometry}
        material={scene_3}
        position={[8.405, 4.947, -2.744]}
        rotation={[Math.PI / 2, 0.023, 0]}
      />
      <mesh
        ref={firstJobRef}
        geometry={nodes.Human_Resarcher.geometry}
        material={scene_3}
        position={[8.363, 3.436, firstJobOriginalZ]}
        rotation={[Math.PI / 2, 0.073, 0]}
        onPointerEnter={() => ((firstJobHovered.current = true), hoverCursor(true))}
        onClick={() => openPlatform("Spotify")}
        onPointerLeave={() => ((firstJobHovered.current = false), hoverCursor(false))}
      />
      <mesh
        ref={secondJobRef}
        geometry={nodes.Senior_Human_Researcher.geometry}
        material={scene_3}
        position={[10.062, 3.516, secondJobOriginalZ]}
        rotation={[Math.PI / 2, -0.127, 0]}
        onPointerEnter={() => ((secondJobHovered.current = true), hoverCursor(true))}
        onClick={() => openPlatform("Apple Music")}
        onPointerLeave={() => ((secondJobHovered.current = false), hoverCursor(false))}
      />
      <mesh
        geometry={nodes.Plane115.geometry}
        material={scene_3}
        position={[10.712, 2.177, -0.262]}
      />
      <mesh
        geometry={nodes.Plane117.geometry}
        material={scene_3}
        position={[-20.599, 4.634, -2.755]}
        rotation={[Math.PI / 2, 0, 0]}
      />
      <mesh
        geometry={nodes.Plane118.geometry}
        material={scene_3}
        position={[12.525, 2.178, -1.07]}
      />
      <mesh
        ref={pyramidDoorRef}
        geometry={nodes.Pyramid_Door.geometry}
        material={scene_3}
        position={[12.525, 3.395, -0.222]}
      />
    </group>
  );
}

useGLTF.preload(asset("/models/scene_3.glb"), DRACO);
