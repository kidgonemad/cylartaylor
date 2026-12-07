# The Fabulous Cartier Journey: Element Breakdown

Source: Safari webarchive of `cartier.com/en-ca/thefabulouscartierjourney.html` (game host `cartier-eoy23.web.app`, end-of-year 2023 campaign).

## 1. Loading it 1:1

The webarchive contains only the page, the game code (`app.js`, `BaseLevel.js`, the 3 scene modules, vendors), the fonts and 6 achievement images. **None of the 3D models, textures or audio were in it.** They load at runtime from an asset manifest (`baluchon-xejizxh.manifest.json`). I mirrored all 286 manifest assets, the Draco and Basis decoders, and the `locales/en_ca.json` copy file from the live host (235 MB in total). The game then runs fully offline in Chromium, with WebGL on SwiftShader. Trackers and analytics are blocked.

Mirror location (scratch space, temporary): `/tmp/claude-0/s/374775380637/scratchpad/wa/`
To relaunch, run `node tools/load.js <mirror> <outdir>`, `tools/play.js` (autopilot) or `tools/play_god.js` (autopilot with the lose trigger patched out in memory, used to reach chapters 2 and 3).

Screens: `screens/00_landing.png` … `screens/10_storm_section.png`, plus every frame in `screens/all_frames/`.

## 2. Game structure

| | |
|---|---|
| Engine | three.js + Vue 3 UI, Vite build |
| Genre | Side-scrolling flyer: **Space / click / tap = gain altitude**, release = sink |
| Player | Red Cartier **zeppelin** (hitbox radius 0.80) |
| Goal | Catch gems and reach the **Fabulous Cartier House** (the "temple") at the end of each chapter |
| Altitude limits | y between -6 and +10 |
| Speed | 0.04 to 0.10 (boost rings push it up) |
| Fail | Hitting obstacles or the storm → "Try again" (score is kept per chapter) |
| Flow | Landing → tutorial ("Press Space to control your altitude", "Catch the gems…") → 3-2-1 countdown → chapter → score card ("Continue") → next chapter → finale with fireworks ("Congratulations") |
| Meta | 6 "Discoveries" achievements (The iconic / punctual / shining / stylish / singular / celestial voyager), share link, sign-up form |

### Chapters (from each `dataset/data.json`)

| # | Chapter | Length | Big gems | Combo trails (gems) | Boost rings | Checkpoints | Storm zone | Title card |
|---|---|---|---|---|---|---|---|---|
| 1 | **Sea of Clouds** | 405 | 12 | 6 (35) | 12 | 6 | x 196–319 | "Beyond the Clouds" |
| 2 | **Frozen Lake** | 417 | 12 | 6 (41) | 13 | 4 | x 119–220 | "…Lake" |
| 3 | **Starry Night** | 478 | 12 | 6 (34) | 11 | 8 | x 117–206 | "Into the Night" |

Each chapter ends at the Cartier House, placed at the chapter end at scale 5. The storm zone switches to the `lut-storm` colour grade (desaturated grey), with snow particles and drifting smoke.

## 3. Foreground / interactive elements

| Element | Model / sprite | Notes |
|---|---|---|
| Zeppelin (player) | `zeplin.glb` (12 nodes: Ballon, Fin, Ring, 7 Ropes, AirBalloon, Temple gondola), 29k verts | Red envelope with gold "Cartier" lettering and a chain band; the gondola is a mini Cartier boutique façade. PBR: diffuse, normal, metalness, roughness |
| Gem (collectible) | `collectible.glb`, an icosphere (60 verts) + `sprites/gems/*` (glow, flash, directional-flash, sparkles, smoke) | Big gems are single; "combos" are bezier-path trails of small gems |
| Boost ring | `boost-alpha` + `boost-matcap` textures, `sprites/wind/*` (wind strips, energy, sparkles) | The hoop you fly through, with wind streaks after |
| Obstacles | Hot-air balloons, paper lanterns, birds | see §4 |
| Cartier House | `temple.glb`: the building + 23 `case` (red gift boxes) + 5 `anchor`; 129k verts; AO, diffuse, emissive, emissive-windows, metal, rough, normal | The goal: a Parisian Cartier boutique façade lifted by a cluster of red Cartier gift boxes acting as balloons |

## 4. Background structures (by chapter)

Each environment is **one merged mesh**. The material names below are the actual structure list.

### Chapter 1: Sea of Clouds (`env_sea_of_clouds`, 49k verts, ~462 × 356 units)
- **Mountain peaks** poking through clouds: materials `peaks_a`, `peaks_b`, `peaks_c`
- **Rock / cliff masses**: `a`, `c`
- **Cloud sea**: volumetric-looking layered cloud cards (`sprites/clouds`, `sprites/smoke` cloud-blurred-1/2) + HDRI sky (`hdri.ktx2`, 4096×2048)
- Ambient: flocks of **geese** (`sprites/birds`, 67-frame flap animation), sun glare
- Grade: `sea_of_clouds/lut.png` (golden-pink sunset), `lut-storm.png`

### Chapter 2: Frozen Lake (`env_frozen_lake`, 73k verts)
- **Frozen lake surface** `lac`: its own 2048 basecolor, normal and roughness maps; a reflective water plane in `extras.glb` ("frozen-lake / Water")
- **Snowy Alpine peaks**: `peaks_a`, `peaks_c`, and rock `c`
- `empty_areas` mask: keeps clouds/props away from the lake
- Snow particles (`snow.png`), hot-air balloons as obstacles, geese
- Grade: cold blue-white LUT

### Chapter 3: Starry Night (`env_starry_night`, 373k verts, the heaviest)
- **Eiffel Tower**: `eiffel_tower` (its own normal map)
- **Arc de Triomphe**: emissive `arc_triomphe` (lit)
- **Empire State Building**: `empire`
- **Pearl / Oriental-Pearl-style tower**: `pearl` (emissive)
- **City neighbourhoods**: `neighborhood`, `neighborhood2`, with emissive window-light maps and `sprites/city` (glow, glow-rect, flash, circle-blur) for twinkling lights
- **Hills / ground**: `hill`, `floor`, `plane`, `plane_003`, `cube_008`
- Night sky, stars, paper **lanterns** (`lantern.glb`, orange paper), finale **fireworks**
- Grade: deep-blue night LUT plus storm and mobile variants

## 5. UI / 2D
- Preloader: SVG clouds + zeppelin line drawing with a counter
- Fonts: FancyCut Pro (Light/Regular/Italic/Bold), BrilliantCut Pro
- Title sprites: `sprites/titles/{sea_of_clouds,frozen_lake,starry_night,circle}.png` (+ alt set)
- Gift images (`textures/gifts`), achievement medallions (`textures/achievements`), rotate-device prompt
- Audio: 3 chapters × 4 layered music stems + a shared drone/ambience, and one SFX audiosprite (pickup, combo, boost, fireworks, result). A separate mobile mix also exists.

## 6. Folder map
```
screens/   gameplay captures (all 3 chapters, Cartier House, finale)
models/    each 3D model rendered from 3 angles
sprites/   every sprite sheet cut into individual frames (+ _sheet.png)
textures/  normal maps, LUTs, noise, gifts, achievements (by manifest name)
tools/     extract / download / sprite-slice / glb-inspect / play / viewer scripts
```
Not decoded to PNG: the KTX2 (Basis) colour textures. They render correctly in the viewer (`tools/viewer`).
