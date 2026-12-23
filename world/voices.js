// SPDX-License-Identifier: AGPL-3.0-only
// The place's voices, made off the page's own thread: [id, name, rate, seed]
// in, [id, samples] out (scape.js asks; making them there held the picture
// still for most of a second as the visitor stepped outside).
import { VOICES } from "./scape.js";

onmessage = ({ data: [id, name, rate, seed] }) => {
  let s = seed;
  const rand = () => ((s = (s * 16807) % 2147483647) - 1) / 2147483646;
  const x = VOICES[name](rate, rand);
  postMessage([id, x], [x.buffer]);
};
