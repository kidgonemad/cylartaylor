# Montana landmarks: proposal (not applied)

`montana_landmarks_proposal.png` compares the current night-city buildings with the proposed Montana replacements:

1. Eiffel Tower → Butte mine headframe (steel gallows frame, red night lights)
2. Empire State Building → Cathedral of St. Helena (twin Gothic spires, rose window)
3. Oriental Pearl Tower → Montana State Capitol (copper dome, Lady Liberty)
4. Arc de Triomphe → Roosevelt Arch, Gardiner (the game ships an Arc texture but places no Arc model)

`landmarks_concepts.html` holds the procedural three.js models used for the renders. Once the designs are approved, they will be exported to the game's model format and placed at the original buildings' positions and scale. Nothing in `game/` has changed for this.

## Version 2: detailed models

The sheet now shows the detailed models:

| Landmark | Detail | Triangles |
|---|---|---|
| Butte headframe | I-beam legs, lattice bracing, sheave wheels, hoist cables, ladder, brick hoist house with stack, red lights | ~14.6k |
| Cathedral of St. Helena | Towers with buttresses, openwork spires with crockets, rose window, three portals, flying buttresses, transept | ~12.5k |
| Montana State Capitol | Wings with pilasters and lit windows, balustrade, Ionic portico, drum colonnade, ribbed copper dome, lantern, gilded Liberty | ~22.0k |
| Roosevelt Arch | Rough basalt blocks, voussoirs, inscription plaques, wing walls, lamps | ~1.6k |

Each model is within the triangle range of the buildings it replaces.

### Free model search

No free (CC0 or CC-BY) 3D model of any of these four buildings exists. Sources searched: Sketchfab, Poly Pizza, the Smithsonian 3D collection, the NPS Yellowstone pages and Wikimedia. The only results were generic models (the US Capitol, wooden mine gallows, Devils Tower). That is why the models are built procedurally in `landmarks_concepts.html`.

### On approval

1. Export the models with GLTFExporter.
2. Compress them with Draco, and compress their textures to KTX2 (the same pipeline used for the balloons and the "41").
3. Place them at the original buildings' positions and scale.
