# Montana texture painter

The Montana ride keeps Mr. Panda's models, camera path and animations. Only the drawings inside his
texture atlases change. These tools repaint them.

1. Decode Panda's original KTX2 textures to PNG (from his repo):
   `node decode.js <panda-repo>/public/textures png <panda-repo>/public/basis/basis_transcoder.wasm` (needs `pngjs`)
2. `node mtserve.js` then `node paint.js` (Playwright/Chromium). Every atlas is repainted into `out/`.
   - `pieces.json`: every paper piece of every model, with its world corners and UVs (dumped from the GLBs).
   - `jobs.js`: what each piece becomes. The dragon becomes a train, the camel a bison, the palm island a pine
     island, the pyramid a snowy mountain, the haunted house a red barn, and so on.
   - `art.js`: the Montana drawings (SVG, marker-outline style). It also uses `../../shared/montana-art.js`.
   - `painter.js`: maps a drawing into a piece's UV area, recolours floors, cleans old baked
     shadows off the paper walls and bakes new soft shadows.
3. Encode `out/*.png` to KTX2 (ETC1S, sRGB, mipmaps). The ktx2-encoder 0.4.2 npm package
   handles 4096² atlases. Copy them to `../public/textures/`.
