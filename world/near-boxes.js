// Where nearness was measured (bake/near.mjs), a point every P metres: each box
// from its corner (at), so many points (n), kept from (to) on in the volume.
export const P = 0.04, FAR = 0.45;
export const SETS = {
  in: { n: [226, 80, 186], row: 15, boxes: [{ at: [-4.5, 0.02, -9.5], n: [226, 80, 186], to: [0, 0, 0] }] },
  out: { n: [296, 88, 222], row: 14, boxes: [
    { at: [-6.9, -0.06, -2.9], n: [296, 88, 86], to: [0, 0, 0] }, // the porch, the house's front, barrel and block
    { at: [1.6, -0.06, 16.9], n: [122, 32, 136], to: [0, 0, 86] }, // the fireside
    { at: [-7.0, -0.06, -10.0], n: [54, 50, 122], to: [124, 0, 86] }, // the woodpile
  ] },
};
