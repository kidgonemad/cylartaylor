# Tools for working on world/ (temporary; never merged into the site's branch)

`bash bots/setup.sh` once per machine (packers, server on 8134). Pictures land in `bots/out/`.

| Tool | Use |
|---|---|
| `node bots/shot.cjs pre a=home:3 b=home:x,y,z,lx,ly,lz` | pictures of numbered views or any eye and target. `SHAPE=phone` is the phone (393x669, small files), `SHAPE=phone FINE=1` its shape with the computer's files, default is a computer at 960x540. `Q='&fov=30'` zooms |
| `node bots/around.cjs name x,y,z distance` | one thing from three sides |
| `bash bots/check.sh > bots/out/check.log 2>&1` | the whole check, about 15 minutes, ends with CHECK DONE. Expect: no errors, `over16` 0, walk from hearth to shore only through the door, every still spot ok, five covers play, mute silent |
| `python3 -I bots/ktx.py scan <polyhaven texture> <set> [--turn]` | a scanned surface as a set for `surface(m, "<set>", ...)` |
| `python3 -I bots/ktx.py file in.png room/name srgb\|linear\|relief` | any one picture |
| `python3 -I bots/model.py 2k <polyhaven model>` | a scanned model with its pictures |
| `python3 bots/sheet.py out.jpg cols w h files...`, `beforeafter.py out.jpg w h "label:file" ...` | sheets |

A picture is drawn on the processor: a load takes 60 to 90 s, a computer view 1 to 3 minutes, a phone view well under one. So take several views from one load, at most two pages at once on four cores, and small sizes while trying things.

## The place
+x is the visitor's LEFT when facing the lake (+z), y up, metres. House x -4.4..4.4, z -9.4..-2.2, door in the middle of its +z wall, porch to z -0.4. Fence z 7.7, track z 10.2 (rail tops 0.3), plank crossing x 0..2.6, crossing sign beside it, log seat (4, 18.4), guitar against it, campfire (4, 20), shore z 25.2, moon direction [-0.35, 0.36, 1]. The walk is PATH in scene.js; eye height EYE. Views 1..11 are SHOTS in scene.js.

## The code
Plain ES modules, three.js r186 in vendor/, WebGL2, no build step, static host. Read these first: `scene.js` (the place, its materials from line 1590, `surface()` calls from 1676), `surface.js` (scans laid on from three sides, with relief and depth), `kit.js` (shapes: box, rbox with rounded edges, timber, extrude, tube, lathe, Parts), `materials.js` (paintMaterial, KIND), `tex.js` (photo(), FINE), `house.js` (the room: one mesh, one material, `PH` kinds, FRAG), `roomlight.js`, `yardlight.js` (the traced light outside).
* A shader may read at most 16 pictures (`bots/units.js` counts: `over16` must be 0). The ground and the room are at 16 already.
* Phones: files ending in `1` are the small ones; `FINE` (tex.js) is false on touch screens. New rule: phones get the same shapes and materials as computers, only smaller files where a file is large. Budgets for a phone in one view: 2 M triangles, 300 draws; whole page 60 MB.
* Merge still things that share a material into one mesh (Parts does it). Never one draw per object.
* Everything new goes into its own module with a small hook in scene.js or house.js, so that several people can work at once.
* Styles of the code: compact, comments say what a thing is and why. New files start with the two header lines the other files have. Name the source and licence of anything taken from elsewhere in the header comment and in world/LICENSE, nothing visible on the page.
