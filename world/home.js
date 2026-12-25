// The house by itself, for an old phone (quality.js HOME): the same room as
// everywhere, the same fire, lamps, records and laptop, and in its windows the
// same night and mountains. What stands out of doors is not hidden but never
// fetched or built; the front door stays shut. It answers to main.js as
// scene.js buildPlace does.
import { buildHouse, HEARTH_FIRES } from "./house.js";
import { buildStars } from "./stars.js";
import { setNight, buildRange } from "./night.js";
import { hangLights } from "./xmas.js";
import { WIND, setWind, gustAt } from "./wind.js";
import { MOOD } from "./moods.js";
import { TOUCH } from "./touch.js";

/** Once round the room, for whoever only looks (scene.js PATH goes outside). */
export const HOME_PATH = [[0.25, -4.2], [0.35, -5.2], [0.3, -6.2], [-0.2, -6.9]];

export async function buildHome({ scene, uniforms, sky }) {
  uniforms.uGlow.value.x = 0; // (a dry night, as scene.js has it)
  const house = await buildHouse({ scene, uniforms });
  await Promise.all([buildRange(scene), buildStars(scene, uniforms, sky.moon.r)]);
  const strings = hangLights(scene);
  let gl = null, lastCreak = 0;
  return {
    solids: [...house.solids],
    fires: HEARTH_FIRES,
    embers: [],
    openness: () => 0.03,
    groundAt: () => "boards",
    callFrom: () => (MOOD.now.calls > 0.3 ? undefined : null),
    sights: () => [[0, 0.8, -8.8], [-3.0, 1.25, -8.86], [-3.7, 1.35, -5.1], [3.7, 1.1, -5.6]],
    relight: () => gl && house.relight(gl),
    mirror: async (renderer, rest) => { await house.mirror(renderer, 128, rest); gl = renderer; },
    update({ time, sound }) {
      setWind(time); setNight(); strings?.(time);
      if (gl) house.refresh(gl);
      const m = MOOD.now, wet = (WIND.uDrench.value = uniforms.uWet.value);
      if (!sound?.started) return;
      sound.bed("night", 0.16 * m.calls);
      sound.bed("trees", (0.12 + 1.9 * gustAt(0, -1)) * 0.22);
      sound.bed("eaves", Math.min(1, m.rain * 1.2));
      sound.bed("drips", Math.min(1, wet * 2.5) * (1 - Math.min(1, m.rain * 2)));
      sound.bed("hearth", Math.min(1.3, TOUCH.uHearth.value));
      if (gustAt(0, -1) > 0.3 && time - lastCreak > 24) { lastCreak = time + 14 * Math.abs(Math.sin(time * 3.7)); sound.callAt("beam", [3.6 * Math.sin(time * 5.1), 2.6, -5.7 + 3 * Math.cos(time * 7.3)]); }
    },
    facts: () => ({ meshes: scene.children.length, home: true }),
  };
}
