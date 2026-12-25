// The scans as the card itself keeps them: packed once (Basis, KTX2) and
// unpacked by a worker into whatever this card reads, a quarter of the memory
// of a plain picture and no wait for the page. Colour carries a fourth
// channel (a cut-out, a roughness, a height); relief its x as grey and its y
// as the fourth channel.
import * as THREE from "three";
import { LITE } from "./quality.js";
import { KTX2Loader } from "three/addons/loaders/KTX2Loader.js";

/** A computer gets the 2K sets and the depth; a phone the small ones. */
export const FINE = new URLSearchParams(location.search).get("quality") !== "low" && !globalThis.matchMedia?.("(pointer: coarse)").matches;

const K = new KTX2Loader().setTranscoderPath(new URL("./vendor/three/addons/libs/basis/", import.meta.url).href).setWorkerLimit(Math.min(4, Math.max(2, (navigator.hardwareConcurrency ?? 4) - 1)));
let ready;
const card = new Promise((r) => (ready = r));
/** Which card it is for: call once, as soon as there is a renderer. */
export function packedFor(renderer) { K.detectSupport(renderer); ready(); }

const got = {};
/** textures/<name>.ktx2, once however often it is asked for. */
export function photo(name, { wrap = false, anisotropy = FINE ? 8 : 2 } = {}) {
  return (got[name] ??= card.then(() => K.loadAsync(new URL(`./textures/${name}.ktx2`, import.meta.url).href)).then((t) => {
    if (wrap) t.wrapS = t.wrapT = THREE.RepeatWrapping;
    t.anisotropy = anisotropy;
    if (LITE && t.mipmaps[0]?.width >= 1024) { t.mipmaps.shift(); t.image = { ...t.image, width: t.mipmaps[0].width, height: t.mipmaps[0].height }; }
    t.needsUpdate = true;
    // (a phone is short of memory: once the card has the picture, the page's own copy of it goes; not the bark's, which flora.js sends a second time, laid closer)
    if (!FINE && !name.startsWith("pbr/bark")) t.onUpdate = () => { for (const m of t.mipmaps) m.data = null; t.onUpdate = null; };
    return t;
  }));
}

const FROM = "vec3 mapN = texture2D( normalMap, vNormalMapUv ).xyz * 2.0 - 1.0;", MAPS = THREE.ShaderChunk.normal_fragment_maps;
if (!MAPS.includes(FROM)) console.warn("tex.js: three's relief chunk has changed");
/** A material whose normalMap is one of these: reads its two slopes. */
export function slopes(m) {
  const before = m.onBeforeCompile, key = m.customProgramCacheKey();
  m.onBeforeCompile = (sh, r) => {
    before?.(sh, r);
    sh.fragmentShader = sh.fragmentShader.replace("#include <normal_fragment_maps>", MAPS.replace(FROM, "vec3 mapN = vec3( texture2D( normalMap, vNormalMapUv ).ra * 2.0 - 1.0, 0.0 ); mapN.z = sqrt( max( 0.0, 1.0 - dot( mapN.xy, mapN.xy ) ) );"));
  };
  m.customProgramCacheKey = () => key + "-slopes";
  return m;
}
