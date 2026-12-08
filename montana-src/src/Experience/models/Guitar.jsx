import React, { useMemo, useRef } from "react";
import * as THREE from "three";
import { useFrame } from "@react-three/fiber";
import { tex } from "../utils/asset";
import { useKTX2Texture } from "../utils/ktxLoader";
import { useCutoutGeometry } from "../utils/cutout";
import { stage } from "../../montana/stage";

// The guitar on the van's roof jumps into the country guy's hands at the end of the ride,
// then he strums it while you scroll past. Scroll back and it flies home to the van.
const PLANE_W = 2.5, PLANE_H = 0.52, BBOX_W = 2.405; // guitar texture plane vs the drawn guitar
const ON_VAN = { x: -0.064, y: 0.949, z: 0.05, len: 0.588 }; // in the van group, same spot as the painted one
const HOLD = { len: 1.4, angle: -0.62, hole: 0.55 }; // in his hands: length, tilt, soundhole offset (plane units)
const FLY_TIME = 1.1;

const _m = new THREE.Matrix4(), _inv = new THREE.Matrix4();
const v = () => new THREE.Vector3();

export default function Guitar({ scrollProgress, vanRef, vanMeshRef, vanMat }) {
  const guitarMat = useKTX2Texture(tex("guitar"));
  const vanNg = useKTX2Texture(tex("van_ng"));
  const noteMat = useKTX2Texture(tex("note"));
  const geo = useCutoutGeometry(PLANE_W, PLANE_H);
  const noteGeo = useCutoutGeometry(0.5, 0.5);
  const ref = useRef();
  const notes = [useRef(), useRef(), useRef()];
  const st = useMemo(() => ({ t: 0, time: 0,
    a: { o: v(), x: v(), y: v() }, b: { o: v(), x: v(), y: v() }, c: { o: v(), x: v(), y: v(), z: v() } }), []);

  useFrame((state, delta) => {
    const g = ref.current, van = vanRef.current, guy = stage.guy;
    if (!g || !van) return;
    st.time += delta;
    const want = scrollProgress.current >= 0.76 && guy ? 1 : 0;
    st.t = THREE.MathUtils.clamp(st.t + (want ? 1 : -1) * delta / FLY_TIME, 0, 1);
    const t = st.t;
    if (vanMeshRef.current) vanMeshRef.current.material = t > 0 ? vanNg : vanMat;
    g.visible = t > 0;
    const playing = t >= 1 ? 1 : 0;
    stage.playing = THREE.MathUtils.lerp(stage.playing, playing, 0.1);
    notes.forEach((n) => n.current && (n.current.visible = stage.playing > 0.05));
    if (!g.visible) return;

    // frame A: on the van roof (van group axes, plane units scaled to the painted size)
    van.updateWorldMatrix(true, false);
    const sa = ON_VAN.len / BBOX_W;
    st.a.o.set(ON_VAN.x, ON_VAN.y, ON_VAN.z).applyMatrix4(van.matrixWorld);
    const ws = van.getWorldScale(v()).x * sa;
    st.a.x.set(1, 0, 0).transformDirection(van.matrixWorld).multiplyScalar(ws);
    st.a.y.set(0, 1, 0).transformDirection(van.matrixWorld).multiplyScalar(ws);

    // frame B: in his hands (his art axes), with a strum wiggle while playing
    const m = guy.mesh;
    m.updateWorldMatrix(true, false);
    const hand = v().copy(guy.hand).applyMatrix4(m.matrixWorld);
    const ux = v().copy(guy.o).add(guy.ex).applyMatrix4(m.matrixWorld).sub(v().copy(guy.o).applyMatrix4(m.matrixWorld)); // world per art unit, art-right
    const uy = v().copy(guy.o).sub(guy.ey).applyMatrix4(m.matrixWorld).sub(v().copy(guy.o).applyMatrix4(m.matrixWorld)); // art-up
    const sb = (HOLD.len / BBOX_W) * 100;
    const ang = HOLD.angle + stage.playing * 0.06 * Math.sin(st.time * 11);
    const c = Math.cos(ang), s = Math.sin(ang);
    st.b.x.copy(ux).multiplyScalar(c * sb).addScaledVector(uy, s * sb);
    st.b.y.copy(ux).multiplyScalar(-s * sb).addScaledVector(uy, c * sb);
    const nrm = v().crossVectors(ux, uy).normalize();
    if (nrm.dot(v().copy(state.camera.position).sub(hand)) < 0) nrm.negate();
    st.b.o.copy(hand).addScaledVector(st.b.x, -HOLD.hole).addScaledVector(nrm, 0.04);

    // blend A -> B along an arc, with a flip on the way
    const e = t * t * (3 - 2 * t);
    const C = st.c;
    C.o.lerpVectors(st.a.o, st.b.o, e);
    C.o.y += Math.sin(Math.PI * e) * 2.2;
    C.x.lerpVectors(st.a.x, st.b.x, e);
    C.y.lerpVectors(st.a.y, st.b.y, e);
    const spin = Math.sin(Math.PI * e) * Math.PI * 2 * e;
    if (spin) { const q = new THREE.Quaternion().setFromAxisAngle(v().crossVectors(C.x, C.y).normalize(), spin); C.x.applyQuaternion(q); C.y.applyQuaternion(q); }
    C.z.crossVectors(C.x, C.y).normalize();
    _m.makeBasis(C.x, C.y, C.z).setPosition(C.o);
    g.parent.updateWorldMatrix(true, false);
    _inv.copy(g.parent.matrixWorld).invert();
    g.matrix.multiplyMatrices(_inv, _m);
    g.matrixWorldNeedsUpdate = true;

    // little notes drifting up off the guitar while he plays
    notes.forEach((n, i) => {
      const o = n.current; if (!o) return;
      const ph = (st.time * 0.45 + i / 3) % 1;
      const p = v().copy(hand).addScaledVector(ux, 75 + 18 * i + 12 * Math.sin(ph * 6 + i)).addScaledVector(uy, 20 + ph * 120).addScaledVector(nrm, 0.06);
      o.position.copy(g.parent.worldToLocal(p));
      o.scale.setScalar((0.5 + 0.5 * Math.sin(Math.PI * ph)) * stage.playing * (0.55 + 0.1 * i));
      o.rotation.z = 0.3 * Math.sin(st.time * 2 + i);
    });
  });

  return (
    <group>
      <mesh ref={ref} geometry={geo} material={guitarMat} matrixAutoUpdate={false} visible={false} renderOrder={2} />
      {notes.map((r, i) => <mesh key={i} ref={r} geometry={noteGeo} material={noteMat} visible={false} />)}
    </group>
  );
}
