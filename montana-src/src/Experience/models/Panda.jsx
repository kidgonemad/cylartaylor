import { asset, DRACO, tex } from "../utils/asset";
import React, { useRef, useState, useMemo } from "react";
import { useGLTF } from "@react-three/drei";
import { useKTX2Texture } from "../utils/ktxLoader";
import { useScrollCurve } from "../hooks/useScrollCurve";
import * as THREE from "three";
import { useCutoutGeometry } from "../utils/cutout";
import { useFrame } from "@react-three/fiber";
import Guitar from "./Guitar";
import {
  initialPandaPoints,
  PANDA_SHIFT_X_AMOUNT,
  pandaCurve,
} from "../components/curve";

// van on the ship: size, and how far up/along to put its wheels on the deck
const VAN_GROUND = 5.68;
const BOAT_SCALE = 0.6;
const BOAT_LIFT = 0.52;
const BOAT_DX = 0.32;
// van sits a little in front of the stick, so the stick is behind it like a puppet stick
const VAN_Z = 0.12;

export default function Model({ scrollProgress, cameraScrollCurve, ...props }) {
  const { nodes, materials } = useGLTF(asset("/models/Panda.glb"), DRACO);
  // Montana: the panda's stick stays, the panda itself is swapped for the van with the guitar
  const stick = useKTX2Texture(tex("stick"));
  const vanMat = useKTX2Texture(tex("van"));
  const wheelMat = useKTX2Texture(tex("wheel"));
  const regular = stick, samurai = stick, pirate = stick, desert = stick, zombie = stick;
  const vanGeo = useCutoutGeometry(1.9, 1.21);
  const wheelGeo = useCutoutGeometry(0.375, 0.375);
  const pandaRef = useRef();
  const wheelRefs = [useRef(), useRef()];
  const lastX = useRef(null);
  const vanRef = useRef();
  const vanMeshRef = useRef();
  const onBoat = useRef(0);

  const textureMap = useMemo(
    () => [
      { threshold: 0, texture: regular, name: "regular" },
      { threshold: 0.136, texture: samurai, name: "samurai" },
      { threshold: 0.306, texture: pirate, name: "pirate" },
      { threshold: 0.501, texture: desert, name: "desert" },
      { threshold: 0.603, texture: zombie, name: "zombie" },
      { threshold: 0.705, texture: regular, name: "regular" },
    ],
    [regular, samurai, pirate, desert, zombie]
  );

  const getCurrentTexture = (progress) => {
    let currentTexture = textureMap[0];

    for (let i = textureMap.length - 1; i >= 0; i--) {
      if (progress >= textureMap[i].threshold) {
        currentTexture = textureMap[i];
        break;
      }
    }

    return currentTexture.texture;
  };

  const [randomOffset] = useState(() => ({
    position: new THREE.Vector3(),
    rotation: new THREE.Euler(),
    time: 0,
  }));

  const currentTextureRef = useRef(regular);

  const pandaScrollCurve = useScrollCurve(
    pandaCurve,
    initialPandaPoints,
    PANDA_SHIFT_X_AMOUNT
  );

  useFrame((state, delta) => {
    if (pandaRef.current && scrollProgress && cameraScrollCurve) {
      let currentProgress = scrollProgress.current;
      if (!cameraScrollCurve.transitionCurveActive.current) {
        const newTexture = getCurrentTexture(currentProgress);
        if (newTexture !== currentTextureRef.current) {
          currentTextureRef.current = newTexture;
          // (costume swap not needed: the van is the same in every scene)
        }
      }

      if (
        cameraScrollCurve.transitionCurveActive.current !==
        pandaScrollCurve.transitionCurveActive.current
      ) {
        pandaScrollCurve.transitionCurveActive.current =
          cameraScrollCurve.transitionCurveActive.current;

        if (cameraScrollCurve.transitionCurveActive.current) {
          pandaScrollCurve.loopCounter.current =
            cameraScrollCurve.loopCounter.current;
          pandaScrollCurve.initiateTransitionCurve();
        } else {
          const direction =
            cameraScrollCurve.loopCounter.current >
            pandaScrollCurve.loopCounter.current
              ? "forward"
              : "backward";

          pandaScrollCurve.shiftCurvePoints(direction);
          pandaScrollCurve.loopCounter.current =
            cameraScrollCurve.loopCounter.current;
        }
      }

      const pandaPoint = pandaScrollCurve.getCurrentPoint(currentProgress);

      randomOffset.time += delta;

      const positionAmplitude = 0.05;
      const rotationAmplitude = 0.02;

      randomOffset.position.x =
        Math.sin(randomOffset.time * 1.8 + 0.5) * positionAmplitude * 0.3;
      randomOffset.position.y =
        Math.sin(randomOffset.time * 1.8 + 1.2) * positionAmplitude * 0.3 - 0.4;
      randomOffset.position.z =
        Math.sin(randomOffset.time * 1.1 + 2.1) * positionAmplitude * 0.2;

      randomOffset.rotation.x =
        Math.sin(randomOffset.time * 2 + 0.8) * rotationAmplitude * 0.2;
      randomOffset.rotation.y =
        Math.sin(randomOffset.time * 0.9 + 1.5) * rotationAmplitude * 0;
      randomOffset.rotation.z =
        Math.sin(randomOffset.time * 0.6 + 2.3) * rotationAmplitude * 0;

      pandaRef.current.position.x = THREE.MathUtils.lerp(
        pandaRef.current.position.x,
        pandaPoint.x + randomOffset.position.x,
        0.1
      );
      pandaRef.current.position.y = THREE.MathUtils.lerp(
        pandaRef.current.position.y,
        pandaPoint.y + randomOffset.position.y,
        0.1
      );
      pandaRef.current.position.z = THREE.MathUtils.lerp(
        pandaRef.current.position.z,
        pandaPoint.z + randomOffset.position.z,
        0.1
      );

      pandaRef.current.rotation.x = randomOffset.rotation.x;
      pandaRef.current.rotation.y = randomOffset.rotation.y;
      pandaRef.current.rotation.z = randomOffset.rotation.z;

      // on the lake (scenes where it rides the ship) the van shrinks, sits on the deck and rocks with the waves
      const p = currentProgress;
      const boatTarget = p > 0.315 && p < 0.485 && !cameraScrollCurve.transitionCurveActive.current ? 1 : 0;
      onBoat.current = THREE.MathUtils.lerp(onBoat.current, boatTarget, 0.08);
      const b = onBoat.current;
      if (vanRef.current) {
        const sc = 1 - (1 - BOAT_SCALE) * b;
        vanRef.current.scale.setScalar(sc);
        vanRef.current.position.set(BOAT_DX * b, VAN_GROUND + BOAT_LIFT * b, VAN_Z);
        vanRef.current.rotation.z = b * (0.06 * Math.sin(randomOffset.time * 1.4) + 0.03 * Math.sin(randomOffset.time * 2.3));
      }

      // roll the wheels with the distance the van travelled
      const x = pandaRef.current.position.x;
      if (lastX.current !== null) {
        const dx = x - lastX.current;
        if (Math.abs(dx) < 2) wheelRefs.forEach((w) => w.current && (w.current.rotation.z -= dx / 0.165));
      }
      lastX.current = x;
    }
  });

  return (
    <group {...props} dispose={null}>
      <group ref={pandaRef} position={[-20.664, -5.242, -1.466]}>
        <mesh
          geometry={nodes.Mr_Panda004.geometry}
          material={stick}
          rotation={[Math.PI, 0, Math.PI]}
        />
        {/* pivot at the bottom of the wheels, so it can shrink/rock standing on its wheels */}
        <group ref={vanRef} position={[0, VAN_GROUND, VAN_Z]}>
          <mesh ref={vanMeshRef} material={vanMat} geometry={vanGeo} position={[0, 6.225 - VAN_GROUND, 0.03]} />
          {[-0.468, 0.519].map((x, i) => (
            <mesh key={i} ref={wheelRefs[i]} material={wheelMat} geometry={wheelGeo} position={[x, 5.845 - VAN_GROUND, 0.04]} />
          ))}
        </group>
      </group>
      <Guitar scrollProgress={scrollProgress} vanRef={vanRef} vanMeshRef={vanMeshRef} vanMat={vanMat} />
    </group>
  );
}

useGLTF.preload(asset("/models/Panda.glb"), DRACO);
