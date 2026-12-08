import { useMemo } from "react";
import * as THREE from "three";

// flat paper cut-out for the Montana extras (van, wheels, cabin).
// Panda's textures are glTF style (not flipped), so the plane's v coordinate is flipped to match.
export const useCutoutGeometry = (w, h) =>
  useMemo(() => {
    const g = new THREE.PlaneGeometry(w, h);
    const uv = g.attributes.uv;
    for (let i = 0; i < uv.count; i++) uv.setY(i, 1 - uv.getY(i));
    return g;
  }, [w, h]);
