// The scans as the card itself keeps them: packed once (Basis, KTX2) and
// unpacked by a worker into whatever this card reads, a quarter of the memory
// of a plain picture and no wait for the page. Colour carries a fourth
// channel (a cut-out, a roughness, a height); relief its x as grey and its y
// as the fourth channel.
import * as THREE from "three";
import { LITE, SMALL } from "./quality.js";
import { captureMode } from "./_shared/stage.js";
import { KTX2Loader } from "three/addons/loaders/KTX2Loader.js";

/** A computer gets the 2K sets and the depth; a phone the small ones. */
export const FINE = !SMALL;

const K = new KTX2Loader().setTranscoderPath(new URL("./vendor/three/addons/libs/basis/", import.meta.url).href).setWorkerLimit(Math.min(LITE ? 1 : FINE ? 4 : 2, Math.max(2, (navigator.hardwareConcurrency ?? 4) - 1)));
let ready;
const card = new Promise((r) => (ready = r));
/** Which card it is for: call once, as soon as there is a renderer. */
export function packedFor(renderer) { K.detectSupport(renderer); ready(); }

// A computer opens the house on the small pictures too, and is given the full
// ones once he is standing in it (sharpen). The same pictures in the same
// layout, so nothing moves; not where a cut-out is counted from a picture's
// size (flora, trees), and not for a capture, which waits for the best.
const LATER = FINE && !captureMode && !/[?&](shot|still|noscan|capture)=/.test(globalThis.location?.search ?? "");
const ONLY = /^(room\/cloth|built\/winter-frost|pbr\/.*-h)$/, coarse = [];
const YARD = /^(ground|pbr|room\/covered_car|built\/(cross|track|fire-|loco|boxcar|hopper|yard|metal-|signal|walls))/;
const smaller = (n) => (!LATER || !/^(built|pbr|ground|room)\//.test(n) || n.startsWith("pbr/bark") || ONLY.test(n) ? n : n.startsWith("room/") ? n.replace(/(-[nm])?$/, "1$1") : n + "1");
const load = (n) => K.loadAsync(new URL(`./textures/${n}.ktx2`, import.meta.url).href);

const got = {};
/** textures/<name>.ktx2, once however often it is asked for. */
export function photo(name, { wrap = false, anisotropy = FINE ? 8 : 2 } = {}) {
  return (got[name] ??= card.then(() => load(smaller(name))).then((t) => {
    if (smaller(name) !== name) coarse.push([name, t]);
    if (wrap) t.wrapS = t.wrapT = THREE.RepeatWrapping;
    t.anisotropy = anisotropy;
    if (LITE && t.mipmaps[0]?.width >= 1024 && t.mipmaps[1]?.width % 4 === 0 && t.mipmaps[1].height % 4 === 0) { t.mipmaps.shift(); t.image = { ...t.image, width: t.mipmaps[0].width, height: t.mipmaps[0].height }; }
    t.needsUpdate = true;
    // (a phone is short of memory: once the card has the picture, the page's own copy of it goes; not the bark's, which flora.js sends a second time, laid closer)
    if (!FINE && !name.startsWith("pbr/bark")) t.onUpdate = () => { for (const m of t.mipmaps) m.data = null; t.onUpdate = null; };
    return t;
  }));
}

/** The full pictures for the small ones, one after another while he looks
 *  about: each is sent to the card in a frame of its own. */
export async function sharpen(renderer) {
  const lost = () => renderer.getContext().isContextLost(), frame = () => new Promise((r) => requestAnimationFrame(r));
  const one = async () => {
    // (the room he stands in first, the yard after it)
    for (let c; !lost() && (c = coarse.splice(Math.max(0, coarse.findIndex(([n]) => !YARD.test(n))), 1)[0]); ) {
      const [name, t] = c, b = await load(name).catch(() => null);
      if (!b || lost()) continue; // (it did not come: the small one stays)
      await (turn = turn.then(frame));
      t.dispose();
      t.source = b.source; t.mipmaps = b.mipmaps; t.format = b.format; t.type = b.type;
      t.needsUpdate = true;
      renderer.initTexture(t);
    }
  };
  let turn = Promise.resolve();
  // (what is still on its way in when these run out is seen to as well)
  do { await Promise.all([one(), one(), one()]); } while (coarse.length && !lost());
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
