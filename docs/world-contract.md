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
