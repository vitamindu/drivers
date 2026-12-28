# Contract: map assets (Blender) -> engine

Owner of the map: `blender/world.py`, `blender/trees.py`, `blender/props.py` (new files are fine; `common.py` is shared: only add, never change signatures).
Owner of engine/car/sky/textures: main agent (`src/game`, `blender/car.py`, `sky.py`, `textures.py`).

Raw GLBs go to `blender/out/` (I run the compression step); data files go to `public/assets/`.

| file | content |
|---|---|
| `blender/out/world.glb` | static world, already merged into spatial chunks. three.js Y-up. Mesh prefix `T_` near terrain, `F_` far terrain, rest anything |
| `public/assets/track.json` | centre line samples every `ds` m: x,y,z (three.js axes), k curvature, bank, sun 0..1, sky 0..1, `half` road half width, `wall` max lateral, `tunnel`/`bridge` index ranges, chevrons, sunDir, `kinds` |
| `public/assets/scatter.bin` | float32 × 7 per instance: kind, x, y, z, rand, rand2, sun |
| `public/assets/foliage_c.webp`, `foliage_n.webp` + `foliage.json` | impostor atlas. json: `{cell:[w,h] uv size, kinds:{name:{row, views, w, h}}}` (w,h metres). c = sRGB albedo×AO + alpha (colour dilated into transparent area); n = view-space normal xyz (0..1) + alpha as translucency |
| `blender/out/props.glb` | instanced prop prototypes, one node per kind (origin at ground, metres) and `public/assets/props.json`: `{kind:[[x,y,z,yaw,scale,sun],...]}` |

Material names (engine replaces them with its own shaders): `Terrain` (COLOR_0 = sunVis, skyAO, gravelVerge), `Road` (uv = lateral m, distance m; COLOR_0 = sunVis, skyVis, curvature), `Concrete`, `Steel`, `Curb` (COLOR_0.g 0/1 = white/red), `TunnelWall` (uv metres), `Lamp` (emissive), `White`, `Red`, `Dark`; everything outside Terrain/Road/Curb: COLOR_0 = (sunVis, skyVis, 1), uv in metres.
Any other material is used as exported from Blender (base colour, metallic, roughness, emissive, textures painted/rendered in Blender) with COLOR_0 as (sunVis, skyVis, 1); emissive `Window*` materials glow.

## Map notes (written by the map agent)

- Build order: `atlas.py` (textures) -> `trees.py` (foliage atlas, slow) -> `world.py` (imports `layout.py`, `landmarks.py`) -> `props.py` -> `check.py` (numeric checks) / `view.py` (Cycles previews).
- Road: `half` 11.5, `wall` 12.25, surface to +-13.6 m, banking clamp +-13. `tunnelU` = arch perimeter in metres = max uv.x of `TunnelWall`.
- Foliage: 4 `views` per row are different individuals, not angles: choose one per instance (oak view 3 = olive; bush = mastic, rosemary, broom, bougainvillea; grass 2/3 have flowers). `rock` is no longer a scatter kind.
- `props.json` yaw is `rotation.y`; prototypes face +Z. Boats have y = 0 (sea level).
- Extra materials (Blender base colour etc. kept): `WindowVillage0..5` (texture + emissive map), `RoofTile`, `StoneWall`, `Rock`, `Signs`, `PropPalette` (palette texture with roughness/metallic), `PitGlass`, `Wood`, `WindowPit`, `WindowLamp`, `WindowRed`. COLOR_0 on all of them is data (sun, sky, 1), never a tint: three.js multiplies it into the base colour unless `vertexColors` is off or the shader reads it.
