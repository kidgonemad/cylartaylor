// What leaves need that a plain card does not have: pictures whose gaps stay
// open however far off they are, and light that comes through from behind.
import * as THREE from "three";
import { WIND } from "./wind.js";

/** A cut-out picture of leaves as a texture: n by n tiles, each tile's empty
 *  parts filled with its leaves' own mean colour, and every smaller size of it
 *  covering as much as the full one does at the cut-off `cut` (a plain
 *  average closes up the gaps between needles, or loses the needles). */
export async function leafTexture(url, { tiles = 1, cut = 0.35, anisotropy = 4 } = {}) {
  const img = await new THREE.ImageLoader().loadAsync(url), W = img.width, H = img.height;
  const cv = document.createElement("canvas");
  cv.width = W; cv.height = H;
  const cx = cv.getContext("2d", { willReadFrequently: true });
  cx.drawImage(img, 0, 0);
  const px = cx.getImageData(0, 0, W, H).data, tw = W / tiles, th = H / tiles, goal = [], mean = [];
  for (let k = 0; k < tiles * tiles; k++) {
    const x0 = (k % tiles) * tw, y0 = Math.floor(k / tiles) * th;
    let r = 0, g = 0, b = 0, a = 0, on = 0;
    for (let y = y0; y < y0 + th; y++) for (let x = x0; x < x0 + tw; x++) {
      const i = (y * W + x) * 4, v = px[i + 3];
      r += px[i] * v; g += px[i + 1] * v; b += px[i + 2] * v; a += v;
      if (v > cut * 255) on++;
    }
    mean.push([r / a, g / a, b / a]); goal.push(on / (tw * th));
  }
  for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) {
    const i = (y * W + x) * 4;
    if (px[i + 3] < 12) { const m = mean[Math.floor(y / th) * tiles + Math.floor(x / tw)]; px[i] = m[0]; px[i + 1] = m[1]; px[i + 2] = m[2]; }
  }
  const levels = [{ data: new Uint8Array(px.buffer), width: W, height: H }];
  let src = Float32Array.from(px), w = W, h = H;
  while (w > 1 || h > 1) {
    const nw = Math.max(1, w >> 1), nh = Math.max(1, h >> 1), d = new Float32Array(nw * nh * 4), dx = w > 1 ? 4 : 0, dy = h > 1 ? w * 4 : 0;
    for (let y = 0; y < nh; y++) for (let x = 0; x < nw; x++) {
      const i = ((h > 1 ? y * 2 : y) * w + (w > 1 ? x * 2 : x)) * 4, o = (y * nw + x) * 4;
      const a0 = src[i + 3] + 1, a1 = src[i + dx + 3] + 1, a2 = src[i + dy + 3] + 1, a3 = src[i + dx + dy + 3] + 1, s = a0 + a1 + a2 + a3;
      for (let c = 0; c < 3; c++) d[o + c] = (src[i + c] * a0 + src[i + dx + c] * a1 + src[i + dy + c] * a2 + src[i + dx + dy + c] * a3) / s;
      d[o + 3] = s / 4 - 1;
    }
    const out = Uint8Array.from(d), mw = nw / tiles, mh = nh / tiles;
    if (mw >= 2 && mh >= 2) for (let k = 0; k < tiles * tiles; k++) {
      // the gain that puts this tile's cover back to what it was
      const x0 = (k % tiles) * mw, y0 = Math.floor(k / tiles) * mh, as = [];
      for (let y = y0; y < y0 + mh; y++) for (let x = x0; x < x0 + mw; x++) as.push(d[(y * nw + x) * 4 + 3]);
      as.sort((p, q) => q - p);
      const at = Math.max(4, as[Math.min(as.length - 1, Math.floor(goal[k] * (levels.length > 1 ? 0.88 : 0.95) * as.length))]), gain = Math.min(4, (cut * 255) / at);
      for (let y = y0; y < y0 + mh; y++) for (let x = x0; x < x0 + mw; x++) { const o = (y * nw + x) * 4 + 3; out[o] = Math.min(255, d[o] * gain); }
    }
    levels.push({ data: out, width: nw, height: nh });
    src = d; w = nw; h = nh;
  }
  const t = new THREE.DataTexture(levels[0].data, W, H, THREE.RGBAFormat);
  t.mipmaps = levels;
  t.generateMipmaps = false;
  t.minFilter = THREE.LinearMipmapLinearFilter;
  t.magFilter = THREE.LinearFilter;
  t.anisotropy = anisotropy;
  t.colorSpace = THREE.SRGBColorSpace;
  t.needsUpdate = true;
  return t;
}

/** Patch a material's shaders: uniforms, and [chunk, what goes in its place]
 *  for the vertex and the fragment shader. through: how much of a light behind
 *  the leaf comes out of the side he sees, and its tint. tame: how far a lamp
 *  close by is held back (a camera set for the moon burns out a bough an
 *  arm's length from the headlamp). sheen: how much of a lamp's shine a leaf
 *  gives back (at a low angle the model makes a mirror of every blade alike,
 *  and a field in the train's light turned to one white sheet); silver: how
 *  much of the moon's. */
export function leafy(m, { key, uniforms = {}, vertex = [], fragment = [], through = 0, tint = [1.25, 1.15, 0.55], tame = 0, sheen = 1, silver = 1 } = {}) {
  const before = m.onBeforeCompile;
  m.onBeforeCompile = (sh, r) => {
    before?.(sh, r);
    Object.assign(sh.uniforms, uniforms, { uDrench: WIND.uDrench });
    // (rain: leaves and stones go dark and take a shine)
    sh.fragmentShader = sh.fragmentShader.replace("#include <common>", "#include <common>\nuniform float uDrench;").replace("#include <roughnessmap_fragment>", "#include <roughnessmap_fragment>\ndiffuseColor.rgb *= 1.0 - 0.38 * uDrench; roughnessFactor *= 1.0 - 0.52 * uDrench;");
    for (const [a, b] of vertex) sh.vertexShader = sh.vertexShader.replace(a, b);
    for (const [a, b] of fragment) sh.fragmentShader = sh.fragmentShader.replace(a, b);
    if (through) {
      const c = THREE.ShaderChunk.lights_physical_pars_fragment, at = c.indexOf("void RE_IndirectDiffuse_Physical"), end = c.lastIndexOf("}", at), from = c.lastIndexOf("void RE_Direct_Physical", at), open = c.indexOf("{", from) + 1;
      const held = (s) => (tame ? s.replaceAll("directLight.color", "fvLamp") : s);
      sh.fragmentShader = sh.fragmentShader.replace("#include <lights_physical_pars_fragment>", `${c.slice(0, open)}${sheen < 1 ? "\n\tvec3 fvS0 = reflectedLight.directSpecular;" : ""}${tame ? `
	vec3 fvLamp = directLight.color; fvLamp /= 1.0 + ${tame.toFixed(2)} * max(fvLamp.r, max(fvLamp.g, fvLamp.b));` : ""}${held(c.slice(open, end))}
	{ float fvB = saturate(0.25 - dot(geometryNormal, directLight.direction)), fvF = saturate(-dot(geometryViewDir, directLight.direction));
	reflectedLight.directDiffuse += ${tame ? "fvLamp" : "directLight.color"} * BRDF_Lambert(material.diffuseContribution * vec3(${tint.map((v) => v.toFixed(2))})) * (${through.toFixed(2)} * (0.6 * fvB + 0.9 * fvF * fvF * fvF)); }${sheen < 1 ? `
	reflectedLight.directSpecular = mix(fvS0, reflectedLight.directSpecular, directLight.color.b > directLight.color.r ? ${silver.toFixed(2)} : ${sheen.toFixed(2)}); // (the moon keeps its silver)` : ""}
${c.slice(end)}`);
    }
  };
  m.customProgramCacheKey = () => "fv-leaf-" + key;
  return m;
}

/** A cut-out picture keeps its leaves far off without its small sizes being
 *  made by hand: where the picture is drawn smaller than it is, the cut-off
 *  comes down with it. size: the picture's width. */
export function cutout(m, size, k = 0.28) {
  const before = m.onBeforeCompile, key = m.customProgramCacheKey();
  m.onBeforeCompile = (sh, r) => {
    before?.(sh, r);
    sh.fragmentShader = sh.fragmentShader.replace("#include <map_fragment>", `#include <map_fragment>
{ vec2 fvD = max(abs(dFdx(vMapUv)), abs(dFdy(vMapUv))) * ${size.toFixed(1)}; diffuseColor.a *= 1.0 + ${k.toFixed(2)} * max(0.0, log2(max(max(fvD.x, fvD.y), 1e-4))); }`);
  };
  m.customProgramCacheKey = () => key + "-cut" + size;
  return m;
}
