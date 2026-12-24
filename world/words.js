// What his words bring: every song has its own way through the night, set to
// what is sung in it and when. All times are seconds into the song; the word
// each one waits for stands behind it.
//
// SKY: [it begins to turn, it has turned, which sky (moods.js), what else is so]
// BEAT: [when, what, how much]
//   strike  lightning over the lake     gust   a blow of wind through everything
//   blaze   the fires flare up          knock  three knocks at the front door
const SKY = {
  "Love Doesn't Leave": [
    [0, 9, "aurora"],
    [17, 26, "aurora", { aurora: 1.8, drift: 0.1 }], // floating in your atmosphere
    [40, 54, "cloudy"],
    [57.5, 64.3, "rain"], // pain
    [66.4, 72, "clear"], // smile again
    [79, 88, "aurora", { aurora: 1.7 }], // (the long high part)
    [97.5, 105, "light"], // walking
    [107.5, 113, "clear", { moon: 1.55 }], // that love
    [117, 128, "aurora", { aurora: 1.8 }],
    [138, 150, "heavy"],
    [156, 166, "clear"],
  ],
  "Alone": [
    [0, 8, "storm"],
    [25.5, 36.4, "heavy"], // snowfall
    [41, 47, "heavy", { snow: 0.7, over: 1, moon: 0.4, fire: 0.36, sat: 0.8 }], // the sun's gone
    [58.8, 69, "aurora", { aurora: 1.5 }], // hope
    [84, 99.8, "storm", { wind: 1.35 }], // protection from this wind
    [107.2, 113.2, "clear", { moon: 1.7, fire: 0.6 }], // the moon, I'll call her down
    [127.8, 134, "cloudy"], // here alone
    [136.8, 143.2, "aurora", { aurora: 1.5 }], // hope
    [153.5, 163, "light"], // waiting here
    [173, 184, "heavy"],
  ],
  "Must We": [
    [0, 10, "light"],
    [25.5, 36.8, "storm"], // the storm
    [39.5, 47, "storm", { wind: 1.35, lake: 0.6 }], // the ocean
    [49.5, 58.5, "rain"], // a broken heart
    [61, 68.6, "aurora", { near: 0.7, aurora: 1.5 }], // the cards
    [72, 88, "heavy"],
    [98.5, 106.5, "light"], // alleviate the pain
    [109.5, 117.2, "cloudy", { run: 9, over: 0.2, moon: 1.3 }], // escape: the moon through running cloud
    [119.5, 128, "clear", { fire: 1.2 }], // a friend
    [131.5, 139, "cloudy", { over: 0.95, moon: 0.5 }], // an end
    [145, 156, "heavy"],
    [161.5, 168, "light"], // it lingers
    [173, 178.8, "clear", { moon: 1.6, sat: 1.08, fire: 0.6 }], // blue
    [187, 196, "heavy"],
  ],
  "Blue Mountain": [
    [0, 8, "clear"],
    [35, 39.5, "clear", { fly: 1.9, wind: 0.15 }], // little wings up high
    [48, 56.5, "aurora"], // stay right here
    [58.6, 62, "cloudy", { over: 0.85 }], // disappear
    [77, 86, "clear", { moon: 1.6, lake: 0.1, sheets: 0.2 }], // the mountain
    [91.4, 95, "cloudy", { over: 1, moon: 0.4, sat: 0.9 }], // darker
    [105, 118, "light"], // walking down the only road
    [130, 138.8, "clear", { fire: 1.35 }], // gold
    [150, 162, "rain"],
    [174, 181, "cloudy"],
    [184.5, 191.6, "aurora", { aurora: 1.6 }], // the night
    [193, 198, "light"], // without you
  ],
  "Somebody's Knockin'": [
    [0, 8, "cloudy"],
    [32, 40, "cloudy", { wind: 1.3, run: 9 }], // towards the wind
    [43.5, 51, "clear"], // home
    [66, 77, "storm"], // at the door
    [95, 108.5, "rain"], // the liquor, the thirst
    [113.5, 120.5, "clear", { moon: 1.5 }], // (night has come where he looks)
    [121.5, 126.6, "heavy"], // over the snowy mountain
    [139.5, 146.6, "heavy", { snow: 0.6, near: 1.5, over: 1 }], // through the glass
    [154, 163, "aurora", { near: 0.8 }], // someone
    [164.5, 170, "storm"], // at the door
    [178, 186, "rain"],
    [190, 202, "cloudy"],
  ],
};
const BEAT = {
  "Love Doesn't Leave": [[36.5, "gust", 0.7], [37.4, "blaze", 0.6], [77.2, "blaze", 1], [115.2, "gust", 0.4]],
  "Alone": [[24.6, "strike"], [38.7, "gust", 0.6], [101.8, "gust", 1], [103.1, "strike"], [106.9, "gust", 1]],
  "Must We": [[37.6, "strike"], [44.6, "gust", 0.8], [47.4, "strike"], [48.4, "gust", 1], [117.4, "gust", 0.6]],
  "Blue Mountain": [[96.7, "gust", 0.5], [139, "blaze", 1], [171, "blaze", 0.5]],
  "Somebody's Knockin'": [[40.2, "gust", 1], [77.8, "knock"], [81.2, "strike"], [109, "blaze", 0.4], [126.6, "gust", 0.6], [146.8, "gust", 0.8], [169.8, "knock"], [173.1, "strike"]],
};

/** What a song brings, or null for one nobody has listened through yet. */
export const wordsOf = (title) => (SKY[title] ? { sky: SKY[title], beat: BEAT[title] } : null);
/** Which of a list stands at a time in the song: -1 before the first. */
export function standing(list, time) { let k = -1; while (k + 1 < list.length && list[k + 1][0] <= time) k++; return k; }
