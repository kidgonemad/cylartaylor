// Powered by https://skillbay.dev
// SPDX-License-Identifier: AGPL-3.0-only
// The brief: Cylar Taylor's cabin on a Montana lakeshore on a clear late-summer
// night. The walker steps out of the cabin door, crosses the railway at its
// plank crossing and comes down to his campfire by the water, where his
// guitar leans on a log. Built with fov-maker (AGPL-3.0); Cylar's music, name
// and likeness are his own and not covered by that licence.

export const BRIEF = {
  // The sample's mark. check-scene.mjs fails while a scene still carries it:
  // the sample is a test rig for the kit, never a look to ship.
  seed: "cylar cabin lakeshore", // every random choice in the scene grows from this
  kicker: "Montana · the lake cabin",
  title: "Cabin and Campfire, 23:10",
  lede: "Step out of Cylar's cabin on a clear summer night and walk down to his fire by the lake.",
  go: "Step outside",
  note: "Cylar Taylor · Montana",
  loader: ["The lake cabin", "Lighting the fire"],
  canvasLabel: "A Montana lakeshore at night seen from chest height: a log cabin with lit windows, a railway, pines, and a campfire by the water with a guitar leaning on a log",
};

// What was asked before anything was built (SKILL.md step 1), each answer in
// the words it was given in. Asked then, so nothing stops half way for it:
//   device: { test: true, which: "an Apple-silicon laptop at its own screen's size", said }
//           or { test: false, said }: nobody times it on a real machine, and the report says so
//   vr:     { want: true | false, said }: false is a page with no headset button and no check-vr
//   sound:  { by: "elevenlabs" | "code" | "none", said }: recordings made with ElevenLabs
//           (the host site plays them; the key, ELEVENLABS_API_KEY, was asked for at the same
//           time), the synthesis alone, or a silent page
//   rounds: { count: 10, said }: how many lookdev rounds to go before it is shown (about ten
//           is the suggestion); lookdev.mjs stops at the count until they say to go on
//   plan:   { first: true | false, said }: true draws the plan in 2D first (scene.js PLAN) for a
//           yes before any model is built (sketch.mjs --plan); false goes straight to 3D lines
// check-scene.mjs fails a scene while any answer is missing. The kit's sample answers for itself.
export const ASKED = {
  device: { test: false, said: "Just the cloud" },
  vr: { want: true, said: "Yes, VR too" },
  sound: { by: "code", said: "cylar songs and made in code option" }, // his songs play at the fire from the site's own player
  rounds: { count: 4, said: "start 4 then go up to 10" },
  plan: { first: true, said: "Plan first (Recommended)" },
};

// The camera body: the device the visitor wears. This is the series'
// signature, so change it only for what a different device would change
// (references/camera-body.md lists what each number does on screen).
export const BODY = {
  // degrees, top to bottom: a photographer's 30 mm on a wide screen (the wide
  // chest camera this began as made everything small, far off and stretched at
  // the edges), and a little more on a tall one, which sees so little sideways
  fov: 44,
  fovTall: 66,
  lens: 0, // barrel distortion: none, straight things stay straight
  eye: 1.42, // metres: a chest strap on a 1.80 m person
  pitch: [-1.0, 0.55], // how far it tips down and back, radians
  lag: 0.09, // seconds the torso takes to follow a turn
  walk: 1.45, // metres a second
  run: 3.4,
  key: 0.05, // the grey the meter pulls a frame's average to: 0.03 is a dark night
  meter: 0.2, // how the meter averages: 0 the log of each pixel (lamps in a town), 1 the plain average (a headlamp in the dark, post.js MEAN). Nearer the log here: by the fire the plain average closed the camera until the lake and the sky were gone
  meterCap: 5, // stops over the frame's middle that a small bright thing (the fire) counts for in it at most
  adapt: [1.6, 0.55], // seconds to open up into the dark, and to stop down for a lamp
  evMax: 5.0, // (here: the open meadow stays dark, the lit pools carry the frame) // the most the camera opens up, in stops (post.js EV_MAX): a lit place never gets there; with the walker's lamp off it decides what shows (the forest: 4.88, with its floor shaded by the canopy)
  white: 5.5, // where the tone curve clips
  lift: 1.6, // gain ahead of the tone curve
  bloom: 0.015, // (here: a dry, clean dome on a clear night) // the share of the picture that is its own glow
  open: [0.38, -2.7, 2.0], // local exposure by night: how much of the way a dark place is pulled to the grey (stops under white), that grey, and the most it is opened (stops); (lookdev: ?open=)
  shade: [1.15, 0.55, 0.02, 0], // the soft dark where things meet, by night on a computer (post.js OCC): strength, reach in metres
  stars: 0, // six-point stars from an aperture's blades: none. A chest camera has no iris to draw them, and six rays round a porch lamp read at once as fake
  fringe: 0.0007, // colour fringing toward the corners
  grain: 0.09, // sensor noise (1: a small sensor at night)
  smear: 0, // how far a small camera evens out its dark parts (0.4: the chest camera this began as, which made the woods mush)
  sharpen: 0.45, // in-camera sharpening
  shadows: [0.9, 1.03, 1.05], // what the white balance does to the shadows
  saturation: 0.92,
  // the print: how steep, and how bright its lights (a night is mostly dark, and
  // what is lit in it is bright; [1, 1]: as the sensor gave it)
  contrast: [1.3, 2.45],
  contrastSmall: [1.27, 2.3], // a phone's: read out of doors, in the hand
  // indoors by lamplight: opened that many stops, a softer print, and the
  // lamps' orange held back as a camera's white balance would
  dark: -0.45, // where only the moon shines the lens stays closed that many stops more: a night, not a grey day
  room: { open: 1.0, contrast: [1.3, 2.2], saturation: 0.95, tint: [0.985, 1.005, 0.95] },
  rods: 0.34, // how much of its colour a moonlit thing loses
  black: 0.007, // the sensor's black level
  corners: 0.9, // how much light the corners keep
  shutter: 1, // motion blur, in frames of travel
  rolling: 0, // rolling-shutter skew (0: a global shutter)
  // a headlamp on the forehead (L switches it): what shows the ground's
  // detail at one to five metres, as in the forest scene. A 300 lumen lamp,
  // warm white, a hot spot inside a wide flood, aimed a little down
  headlamp: typeof location !== "undefined" && new URLSearchParams(location.search).get("time") === "sunset" ? null : { cd: 65, eyes: 11, color: [1.0, 0.93, 0.82], angle: 0.95, spot: 0.22, flood: 0.2, penumbra: 0.8, tilt: 0.3, mount: [0.3, 0.06], reach: 40 },
};

// The weather and the air.
export const WEATHER = {
  rain: 0, // 0: none falls. 1: a downpour
  wet: 0, // how wet the ground is (it can be soaked with no rain falling)
  wind: [0.34, 0.94], // which way the wind blows, as (x, z)
  windSpeed: 2, // metres a second at chest height
  gusts: { sound: 0.19, shake: 0.1, drive: 0.1 }, // 0..1: how hard the wind gusts: its sound, how it shoves the camera about, and how it drives the rain and the ground's ripples. Or one each, { sound, shake, drive }: in air a hundredth as dense as ours a storm is seen and neither heard nor felt ({ sound: 0, shake: 0, drive: 1 })
  lightning: 0, // seconds between strikes on average (0: none)
  lensWater: 0, // water on the lens dome (0: dry)
  lensSnow: 1, // by day in snow: snow packed onto the dome's cold windward rim, beads frozen white near it (0: none)
  lensDust: 0, // 0..1: dust on the dome in a dry place. A skin of it lifts the dark round every lamp, and its grains and wipe marks show as soft discs where a lamp is near them (a dust storm: 0.5)
  air: 0.0004, // how much the air scatters, per metre (0.0045: heavy rain; 0.0012: a damp night)
  airGlow: [0, 0, 0], // at night: what the air scatters from all round, where no lamp lights it. Black, the sample's: clean air under a dark sky shows only in the lamps' cones. Under a sky that glows (a town under low cloud, a dust storm) give it the sky's colour at about the sky's brightness, and far things fade toward the sky and not to black (a dust storm over a lit port: [0.25, 0.18, 0.13] with PLACE.sky.base to match and WORLD.skyFill "overcast")
  snow: 0, // blowing snow, by day only (DAY below): 1 is a full blizzard at chest height
  airNear: 0, // by day: metres over which the air's haze comes in. The flakes nearer than that are drawn one by one, and counted in the haze too they grey everything within reach (a whiteout: 6)
  ash: 0, // on a dry night by a great fire: ash drifting down through the air, seen where a lamp or a glowing river lights it (1: a steady fall under a smoking mountain). Embers off the fires are the scene's (buildPlace returns embers). In a strong wind the same grains run past nearly level: sand in a dust storm (about 0.3, with MEDIA.dust as the place's medium)
};

// Daylight: null for a night place, the kit's sample. For a place under an
// overcast (no sun, no shadows: fog, a storm, a whiteout) set it, and the
// sky, the fill light, the air and the camera's limits switch to daylight
// (references/kit.md, "Daylight"). With WEATHER.snow above 0 the ground is
// snow and the rain becomes blowing snow. The whiteout scene's values:
//   { lux: 2000, sky: [0.91, 0.96, 1.08], albedo: [0.87, 0.89, 0.92] }
// lux: light from the sky on open level ground; sky: its colour; albedo: how
// much of it the ground hands back.
// A clear day adds a sun: sun: { azimuth, elevation, lux, color }, where it
// stands in degrees (azimuth turning from -z, 0, toward +x, 90; elevation
// over the horizon), the light it gives ground square to it, and its colour.
// lux and sky are then the blue sky's alone, and the sky is drawn clear
// (sky.js). A sunny afternoon over dry paving:
//   { lux: 15000, sky: [0.7, 0.87, 1.3], albedo: [0.2, 0.19, 0.17],
//     sun: { azimuth: 215, elevation: 38, lux: 80000, color: [1.0, 0.94, 0.85] } }
// This place has two lights: the night (null), and the last sun over the lake
// (?time=sunset), coming in low through the front windows and the open door.
export const SUNSET = { lux: 1500, sky: [1.0, 0.8, 0.86], albedo: [0.2, 0.17, 0.11], warm: [2.6, 0.9, 0.26], sun: { azimuth: 197, elevation: 11, lux: 13000, color: [1.0, 0.6, 0.29] } };
const TIME = typeof location === "undefined" ? null : new URLSearchParams(location.search).get("time");
export const DAY = TIME === "sunset" ? SUNSET : null;
// (by day the camera is exposed for the evening, not for a black field)
if (DAY) Object.assign(BODY, { key: 0.118, meter: 0.4, grain: 0.15, shadows: [0.98, 1.0, 1.04], saturation: 1.14, bloom: 0.03, black: 0.006, corners: 0.8 });

// The place's own sounds beyond the weather (scape.js): beds that loop under
// everything, calls from round about now and then, the wearer's own shots,
// and a boot for each ground. null: the weather's synthesis alone, the
// kit's sample. Each name has a voice synthesised in scape.js VOICES (what
// the download package plays) and, on the host site, recordings in the
// scene's pack (references/sound.md). The night forest's, in part:
//   { beds: [{ name: "night", voice: "crickets", level: 0.9 },
//            { name: "stream", voice: "brook", level: 0.8, at: [40, -12, 90], near: 18 }],
//     calls: [{ name: "owl", voice: "hoot", level: 0.22, every: [35, 80], dist: [60, 140], high: [8, 20] }],
//     shots: { "nvg-on": { voice: "whine", level: 0.5 } },
//     grounds: { litter: { voice: "leaves" }, trail: { voice: "earth" } } }
// A bed with cue: true is silent until the scene says how loud it is, moment
// by moment, from its update: sound.bed(name, v), 0 silent, 1 its level (an
// engine's roar that follows the engine's own clock and the walker's
// distance from it).
export const SOUNDSCAPE = {
  beds: [
    { name: "night", voice: "crickets", level: 0.4, cue: true },
    { name: "trees", voice: "needles", level: 0.5, cue: true },
    { name: "grass", voice: "grass", level: 0.32, cue: true },
    { name: "train", voice: "freight", level: 1.5, at: [300, 2, 10.2], near: 9, cue: true },
    { name: "hearth", voice: "crackle", level: 0.55, at: [0, 0.5, -8.8], near: 1.2 },
    { name: "campfire", voice: "crackle", level: 0.95, at: [4, 0.3, 20], near: 1.8, cue: true },
    { name: "lake", voice: "lap", level: 0.6, at: [2, 0, 27], near: 5 },
    { name: "drips", voice: "drips", level: 0.5, cue: true },
    { name: "eaves", voice: "gutter", level: 0.8, at: [0, 0.6, -0.2], near: 2.2, cue: true },
  ],
  shots: { fish: { voice: "plop", level: 0.1 }, latch: { voice: "latch", level: 0.1 }, hinge: { voice: "hinge", level: 0.12 }, shut: { voice: "shut", level: 0.34 }, thud: { voice: "thud", level: 0.12 }, puff: { voice: "puff", level: 0.12 }, match: { voice: "match", level: 0.1 } },
  calls: [{ name: "owl", voice: "hoot", level: 0.16, every: [40, 95], dist: [50, 110], high: [8, 18], answer: "second owl" },
    { name: "second owl", voice: "kewick", level: 0.05, dist: [80, 150], high: [8, 18], cue: true },
    { name: "loon", voice: "loon", level: 0.17, every: [110, 260], first: [38, 80], dist: [90, 170] },
    { name: "dog", voice: "dog", level: 0.05, every: [170, 380], first: [90, 200], dist: [150, 260] },
    { name: "horn", voice: "horn", level: 0.12, dist: [150, 150], cue: true },
    { name: "logs", voice: "settle", level: 0.2, dist: [7, 7], cue: true },
    { name: "beam", voice: "creak", level: 0.05, dist: [7, 7], cue: true },
    { name: "shutter", voice: "shutter", level: 0.32, dist: [7, 7], cue: true },
    { name: "hiss", voice: "quench", level: 0.2, dist: [7, 7], cue: true },
  ],
  grounds: { boards: { voice: "boards" }, stones: { voice: "gravel" }, earth: { voice: "earth" }, litter: { voice: "leaves" }, grass: { voice: "meadow" }, mud: { voice: "mud" } },
};

// The rectangles the baked maps cover, in metres. x runs across, z away.
// The shaders carry these as constants, so they are read when a module loads.
export const WORLD = {
  // the ground plane and its baked fields
  ground: { x0: -70, z0: -50, w: 140, d: DAY ? 100 : 82 }, // (by night it ends under the lake, where the bottom is lost)
  // the height map: what shelters rain, blocks the sky and catches splashes
  heights: { x0: -48, z0: -34, w: 96, d: 68, cell: 0.25, maxH: 16 },
  // the lamps' baked shadows (covers everything a lamp can light)
  shadows: { x0: -56, z0: -40, w: 112, d: 80, cell: 0.25, maxH: 16 },
  // the box of air whose light is baked, up to just above the highest lamp
  air: { x0: -64, z0: -48, w: 128, d: 96, h: 18, cell: 1 },
  // where a body may walk
  walk: { x0: -46, x1: 46, z0: -32, z1: 32 },
  // a river that glows from within, in a walled channel below the street
  // (river.js): null, the sample's. A walled city river by night:
  //   { path: [[-90, 0], [90, 0]], width: 14, level: -2.4, lip: 0,
  //     glow: [0.3, 1, 0.32], radiance: 2, flow: 0.35, wall: 0.1, bounce: 0.0125,
  //     spans: [{ s0: 84, s1: 96, deck: -0.9 }], churn: [[96, -3], [96, 3]],
  //     mist: { top: 1.2, density: 0.05, self: 0.08 } }
  // (bounce: the light the lit town gives back, as a share of the water's
  // radiance from all round; it falls off over 20 m from the channel.
  // edge: { h: 0.96, at: 0, t: 0.42 }, a parapet along the channel, its
  // height over the lip, its water face back from the edge, its thickness)
  river: null,
  // how the night's fill light (PLACE.ambient) falls off between tall
  // things: null, steeply (the cube of the share of sky a point sees: right
  // under a black sky, where the fill is a little light from far off).
  // "overcast": by that share itself, as by day: for a night whose whole sky
  // glows, which lights a street from above nearly as well as an open yard.
  skyFill: "overcast",
};
