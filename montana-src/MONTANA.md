# Cylar Taylor · Montana Ride

A remix of **Mr. Panda's Psychologically Safe Portfolio** by Andrew Woan
(MIT licence, see `LICENSE.md`; original: github.com/andrewwoan/mr-pandas-psychologically-safe-portfolio).
The engine is his, unchanged in spirit: React Three Fiber, the camera curve and endless loop, the paper
models, the wobble and hover animations, and the KTX2 textures. The Montana version only changes the
drawings and a few props:

- The texture atlases are repainted with Montana art (`tools/`). The geometry and UVs are untouched.
- The panda on the bike became the van with the guitar on the roof. It rides on Panda's stick and its wheels roll as you scroll.
- The pagoda became a log cabin, a separate paper cut-out (`SceneOne.jsx`).
- The dragon became a train chugging along a hill drawn on the wall.
- The paper cards in scenes 3 and 4 open Spotify, Apple Music, YouTube and Instagram. A links bar holds all
  8 platforms, and Cylar's songs play in the background (`src/montana/`).
- Asset paths respect Vite's `base`, so the build runs from `/cylartaylor/montana/` on GitHub Pages.
- Tall phone screens get a slightly wider camera.

Build: `npm install && npm run build` writes the site to `../montana/`.
Credits from the original README still apply: Plus Jakarta Sans font, Crafty asset pack notebook paper material,
and the "on a stick" idea by @mesqme.
