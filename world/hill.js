// The lie of the land: level where he lives and walks (the yard, the path,
// the rails, the shore), and rising into the woods on either side and behind
// the house, with swells in it. The rails run through it in a cutting. One
// sum, said twice: here for what is stood on it, and for the shaders.
const st = (a, b, x) => { const t = Math.min(1, Math.max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t); };
export function hillAt(x, z) {
  const ax = Math.abs(x), side = st(11.5, 36, ax), back = st(-11.5, -34, z), n = 0.5 + 0.5 * Math.sin(x * 0.19 + 1.7 * Math.sin(z * 0.11 + 2)) * Math.sin(z * 0.23 + 1.3 * Math.sin(x * 0.13));
  const edge = Math.max(st(10.5, 17, ax), st(-10.5, -17, z));
  return (3.6 * side + 4.4 * back * (1 - 0.5 * side) + 0.75 * n * edge) * st(2.9, 11.5, Math.abs(z - 10.2)) * (1 - st(13, 23.5, z));
}
export const HILL_GLSL = /* glsl */ `
float fvHill(vec2 p) {
  float ax = abs(p.x), side = smoothstep(11.5, 36.0, ax), back = smoothstep(11.5, 34.0, -p.y), n = 0.5 + 0.5 * sin(p.x * 0.19 + 1.7 * sin(p.y * 0.11 + 2.0)) * sin(p.y * 0.23 + 1.3 * sin(p.x * 0.13));
  float edge = max(smoothstep(10.5, 17.0, ax), smoothstep(10.5, 17.0, -p.y));
  return (3.6 * side + 4.4 * back * (1.0 - 0.5 * side) + 0.75 * n * edge) * smoothstep(2.9, 11.5, abs(p.y - 10.2)) * (1.0 - smoothstep(13.0, 23.5, p.y));
}`;
/** A sheet of ground laid over it: cells about `step` metres. area: x0, z0, w, d. */
export function hillSheet(THREE, { x0, z0, w, d }, step) {
  const g = new THREE.PlaneGeometry(w, d, Math.round(w / step), Math.round(d / step)).rotateX(-Math.PI / 2).translate(x0 + w / 2, 0, z0 + d / 2), p = g.attributes.position, n = g.attributes.normal;
  for (let i = 0; i < p.count; i++) {
    const x = p.getX(i), z = p.getZ(i), e = 0.2, a = (hillAt(x + e, z) - hillAt(x - e, z)) / (2 * e), b = (hillAt(x, z + e) - hillAt(x, z - e)) / (2 * e), l = Math.hypot(a, 1, b);
    p.setY(i, hillAt(x, z)); n.setXYZ(i, -a / l, 1 / l, -b / l);
  }
  return g;
}
