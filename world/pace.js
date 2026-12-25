// The cabin handed to an old phone in portions (main.js rest()): iOS takes the
// graphics from a page that gives it too much in one go. Nothing here changes
// what is drawn, only when the pictures, shapes and programs for it are sent.
import * as THREE from "three";

const draws = (o) => o.isMesh || o.isPoints || o.isLine || o.isSprite;
/** What the camera sees of the scene, drawn a few things at a time where
 *  nobody looks, and before it what each lamp sees of it: all the first picture
 *  needs is there when it comes. rest(): waits for the phone; at(text): how far it is. */
export async function inPortions(renderer, scene, camera, { rest, at = () => {}, few = 6 }) {
  const rt = new THREE.WebGLRenderTarget(16, 16, { type: THREE.HalfFloatType }), shadow = renderer.shadowMap, lost = () => renderer.getContext().isContextLost();
  const draw = (some, eye) => {
    // (only these: the rest stand on a layer no camera has, and are put back before anything else can look)
    const hid = [], was = [renderer.getRenderTarget(), renderer.autoClear, shadow.needsUpdate];
    if (some) scene.traverseVisible((o) => { if (draws(o) && !some.has(o)) { hid.push(o, o.layers.mask); o.layers.mask = 0; } });
    shadow.needsUpdate = !some; renderer.autoClear = true;
    try { renderer.setRenderTarget(rt); renderer.render(scene, eye); } finally {
      for (let i = 0; i < hid.length; i += 2) hid[i].layers.mask = hid[i + 1];
      renderer.setRenderTarget(was[0]); renderer.autoClear = was[1]; shadow.needsUpdate = was[2];
    }
  };
  // the lamps' own pictures first (what they light cannot be drawn without them), one lamp at a time, with an eye that looks away from everything
  const lamps = []; scene.traverseVisible((o) => { if (o.isLight && o.castShadow && !o.shadow.autoUpdate && (o.shadow.needsUpdate || !o.shadow.map)) lamps.push(o); });
  const away = new THREE.PerspectiveCamera(1, 1, 0.1, 1); away.position.y = 1e5; away.lookAt(0, 2e5, 1); away.updateMatrixWorld(true);
  // (what is drawn whichever way the eye looks is drawn plain here: a lamp may still be without its picture)
  const plain = new THREE.MeshBasicMaterial(), own = scene.overrideMaterial;
  if (shadow.enabled) for (const l of lamps) {
    if (lost()) break;
    at(`lamp ${lamps.indexOf(l)} of ${lamps.length}`);
    for (const o of lamps) o.shadow.needsUpdate = o === l;
    scene.overrideMaterial = plain;
    draw(null, away);
    scene.overrideMaterial = own;
    for (const o of lamps) o.shadow.needsUpdate = true; // (the first picture looks again, as it always did)
    await rest();
  }
  plain.dispose();
  // (things of a kind together: what shares a material shares its program and its pictures)
  const all = []; scene.traverseVisible((o) => { if (draws(o)) all.push(o); });
  const kind = (o) => [].concat(o.material)[0]?.id ?? 0; all.sort((a, b) => kind(a) - kind(b));
  for (let i = 0; i < all.length && !lost(); i += few) { at(`things ${i} of ${all.length}`); draw(new Set(all.slice(i, i + few)), camera); await rest(); }
  rt.dispose();
}
