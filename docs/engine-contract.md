# Contract between the app shell (`src/app`) and the race engine (`src/game`)

Ownership: `src/game/**`, `blender/**`, `public/assets/**` = engine. `index.html`, `src/main.js`, `src/app/**`, `src/styles/**`, `package.json`, `vite.config.js` = app shell.

```js
import { createEngine } from './game/index.js'
const engine = await createEngine(canvas)      // WebGL2; throws Error('webgl') if unsupported
await engine.load(p => {})                     // p: 0..1 real progress (bytes)
engine.setQuality('auto'|'low'|'medium'|'high'|'ultra')
engine.setAudio({ master, engine, sfx })       // 0..1 each
engine.unlockAudio()                           // from a user gesture

engine.showGarage({ paint })                   // paint: { color:'#rrggbb', metal:0..1, rough:0..1 }; slow orbit, drag to rotate
engine.setPaint(paint)
engine.startRace({ mode:'race'|'timeattack', laps, opponents, difficulty:0..1, paint, upgrades:{engine,handling,nitro}, assist:{autoAccel, steering:0..1} })
                                               // engine runs intro camera and 3-2-1 countdown itself
engine.pause(); engine.resume(); engine.restart(); engine.stop()   // stop -> back to the garage scene
engine.cycleCamera()

engine.input   // plain object written by the shell each frame/event:
               // { steer:-1..1, throttle:0..1, brake:0..1, nitro:boolean, drift:boolean, reset:boolean }  steer +1 = right
engine.hud     // live object, mutated every frame (read it in rAF, no allocations):
               // { state:'idle'|'intro'|'countdown'|'racing'|'finished', countdown:3|2|1|0, speed (km/h), rpm:0..1, gear:number,
               //   nitro:0..1, nitroActive, drifting, driftScore, lap, laps, position, racers, time (ms), lapTime (ms), bestLap (ms|null),
               //   progress:0..1, wrongWay, fps, map:[{x,y,player}] (0..1 coords) }
engine.track   // { name, lengthKm, map:[[x,y],...] } closed outline in 0..1 coords for the minimap
engine.on(event, cb) // 'countdown'(n) 'lap'({lap,ms,best}) 'hit'(0..1) 'nitro'(bool) 'drift'({score}) 'takeover'... 
                     // 'finish'({ position, racers, timeMs, bestLapMs, laps, topSpeed, driftScore, results:[{name,timeMs,player}] })
```

Drift / booster additions — `engine.hud`: `driftLevel` 0..3, `driftCharge` 0..1 towards the next stage, `driftMult`, `boost` 0..1 (drift exit boost left), `nitroFull`, `overdrive`, `draft` 0..1 (slipstream).
Events: `driftlevel`({level}), `boost`({kind:'nitro'|'over'|'drift', level}).

Weather: `startRace({weather: 'clear'|'cloud'|'rain'})`. Rain cuts grip by 10% and braking by 14% for everyone.
Online: `startRace({net})` with `net = {players:[{id,name,paint,me}] in grid order, elapsed() seconds since the shared intro start, state(id) -> {s,f,gone}, send(report), finish(ms)}`. `pause`/`restart` do nothing. `standing()` returns the live order; event `left`({name}).
