// base-aware asset path (site is served from a GitHub Pages subfolder)
export const asset = (p) => import.meta.env.BASE_URL + p.replace(/^\//, "");
export const DRACO = asset("draco/");
// textures: KTX2 like the original; VITE_TEX_PNG=1 loads the PNG sources while editing the art
export const tex = (n) => asset("textures/" + n + (import.meta.env.VITE_TEX_PNG ? ".png" : ".ktx2"));
