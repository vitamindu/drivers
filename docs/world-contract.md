# Contract: maps (Blender) -> engine

One folder per map, nothing shared between maps except `blender/common.py`, `sky.py`, `skypack.py`, `pack.mjs` (owner: engine; add helpers to your own folder instead) and the tiling textures in `public/assets/`.

- Scripts: `blender/maps/<id>/*.py`. Raw output: `blender/out/<id>/` (`RAW` in common.py, git-ignored). Game files: `public/assets/maps/<id>/` (`ASSETS`).
- Ids: `la`, `seoul`, `tokyo`, `london`.
- Everything is modelled, painted and rendered in Blender. No downloads, no real company logos or brand names on signs (invent them). Real place names and landmarks are fine.

| file | content |
|---|---|
| `out/<id>/world.glb` | static world merged into spatial chunks (material x ~220 samples of track). three.js Y-up. Mesh name prefix `T_` near terrain, `F_` far things (no shadows), rest anything |
| `track.json` | centre line samples every `ds` ~2 m: x,y,z (three.js axes), k curvature, bank (applied up to +-19 m), sun 0..1, sky 0..1, `half` 17, `wall` 17.75, `tunnel` [a,b] or null, `tunnelU`, `bridge` [a,b] or null, `sunDir` (three.js, unit), `kinds`, `name`, `garage` (metres along the track where the menu shows the car, with the best backdrop), `env` (below) |
| `scatter.bin` | float32 x 7 per plant: kind index, x, y, z, rand, rand2, sun |
| `foliage_c.webp`, `foliage_n.webp`, `foliage.json` | impostor atlas `{cell:[w,h] uv size, kinds:{name:{row, views, w, h}}}`; c = sRGB albedo x AO + alpha (colour dilated), n = view-space normal + alpha as translucency. The 4 views are different individuals |
| `out/<id>/props.glb` + `props.json` | instanced prototypes (origin at ground, metres, face +Z) and `{kind:[[x,y,z,yaw,scale,sun],...]}`, yaw = `rotation.y` |
| `out/<id>/sky.npy` | linear HDR upper hemisphere panorama; `skyp <id>` turns it into `sky.webp` |

## Road (fixed, the game's physics and road shader rely on it)
`half` 17, `wall` 17.75: a 34 m road. Surface to +-19.1 m, curbs 16.25..17.25, barriers with their face at 17.95..18.05, tunnel arch radius 18.45 with its crown about 10.5 m up and lamp strips at +-9.0 m, 8.7 m up (write `tunLamp: [9.0, 8.7]` into track.json; these are the real positions of your strips). Nothing within |lateral| < 18.3 below 5.5 m height. Derive every lateral number from `HALF`, never type them in.

## The lap (`blender/lapcheck.py <id>` must say ALL PASS)
Drivers complained that laps were simple and mostly straight. Every lap now has 15 or more real corners, at most 40 % straight road, one start straight of up to 430 m and nothing else over 270 m. It mixes hairpins (at least two), a chain of esses (at least four alternating corners), a long sweeper that can be drifted from end to end (120 to 220 degrees at R 90..150), tightening and opening radii, and climbs, crests and dips. Two corners in a row never feel the same. Radius 42 m or more, grade 8.5 % or less. Sections side by side are at least 56 m apart, or 9 m higher: a flyover over your own road is allowed. The bank follows the curvature, up to 6 %.

## Materials (the engine swaps these for its own shaders)
`Terrain` (COLOR_0 = sunVis, skyAO, gravelVerge), `Road` (uv = lateral m, distance m; COLOR_0 = sunVis, skyVis, curvature), `Concrete`, `Steel`, `Curb` (COLOR_0.g 0/1 = white/red), `TunnelWall` (uv metres), `Lamp` (emissive), `White`, `Red`, `Dark`.
Any other material is used as exported (base colour, metallic, roughness, normal, emissive, textures made in Blender). Materials called `Window*` or `Neon*` glow: their emissive texture/colour is what lights a night skyline.
COLOR_0 outside Terrain/Road/Curb = (sunVis, skyVis, 1). **COLOR_0 is data, never a tint.**
**Alpha of COLOR_0 = baked artificial light 0..1** (street lamps, shop fronts, floodlights), used only when `env.lamp` is set. Bake it from your real lamp positions, as pools on the road and up the facades. Without `env.lamp`, alpha is ignored. On daytime maps write 1.
There is one water plane at y = 0 across the map (rivers, bays); keep land above 0.4 m and the river bed below -1.

## `env` in track.json (all optional)
`time`: `sunset` | `day` | `dusk` | `night`. The engine derives light, fog and exposure for clear, cloudy and rainy weather from it. Overrides: `sun` [r,g,b], `sunI`, `envI`, `fog` [r,g,b], `fogD`, `haze` [r,g,b], `hor` [r,g,b] (horizon colour), `lamp` [r,g,b] (colour of the baked artificial light, linear, roughly 0..1), `lampI` (strength, default 1). At night `sunDir` is the moon.

## Budgets (a tablet has to hold 60 fps: this is as important as looks)
- Visible from the driving line: <= 160k triangles on average, <= 250k at worst; <= 70 draw calls on average, <= 120 at worst. Whole `world.glb` <= 450k triangles, <= 220 meshes.
- Few materials: facades share 2-4 texture atlases (<= 2048 px each); do not give each building its own material. Far skyline: flat boxes with the same window atlas.
- Download per map after packing <= 7 MB, of which textures <= 3 MB.
- Buildings hide what is behind them: do not model what the driver can never see (backs, roofs out of sight, second rows fully covered). Detail goes within 60 m of the road and into the landmarks.

## Tools (in the scratchpad S=/tmp/claude-0/s/927118276399/scratchpad)
- `$S/blend <id> <script.py>` runs a script of your map. `$S/pack <id>` compresses your GLBs and refreshes the manifests. `$S/skyp <id>` packs the sky.
- `$S/mapshot <id> 120 640:2 900:0:rain @x,y,z,tx,ty,tz` takes in-game screenshots (sample index[:camera 0 chase, 1 hood, 2 bumper[:clear|cloud|rain]], or a free view) into `$S/shots_<id>/game_N.png` and prints triangles and draw calls. This is the real renderer: judge the look here, not in Cycles.
- They share the machine with other agents through a job queue, so a command can wait. Any other heavy command: `$S/heavy <cmd>`.
