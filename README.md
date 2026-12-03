# 元素肉鸽 · Element Roguelike (v0.2.0)

Pixel-art magic roguelike: **draw fire / water / earth zones directly on the battlefield** (draw-as-you-go, MP per stroke,
fizzle when MP runs out, regen delay, no bullet-time, no gesture recognition). Overlapping elements react
(火+水=风旋, 火+土=熔岩墙, 水+土=泥沼, 三元素=混沌天灾), and three **resonance pillars** amplify reactions.
Spec: `docs/mvp_spec.md` **v0.2.0** · art: `assets/art_style_guide.md` **v3.0/v3.1 true-pixel pack** (ER-64 palette).

## Run
No build step — any static server, native ES modules:
```
python3 -m http.server 8080   # then open http://localhost:8080/
```
URL flags: `?seed=N` deterministic RNG · `?autostart` skip title · `?mute` · `?nospawn` · `?touchui` · `?inset=t,r,b,l` fake safe-area.

## Controls
- Desktop: WASD/arrows move · 1/2/3 (or wheel) element · left-drag to draw · Esc pause.
  Debug: F1 overlay · F2 next wave (Shift+F2 boss) · F3 level-up · F4 infinite MP · F5 restart · F6 tuning · F7 logical width ·
  **F8 reset all pillars · F9 spawn ember bomber at cursor · Shift+F9 spawn spore shroom**.
- Touch (landscape): floating joystick left, octagon fire/water/earth buttons right (tap = select, drag out = start a stroke),
  draw anywhere in the middle. Each finger keeps one role (pointerId isolated). Portrait shows a rotate hint and pauses.

## v0.2.1 — real multi-touch (move + cast at the same time)
Touch fingers are now tracked with native `TouchEvent` (`touch.identifier`, resynced against `event.touches` on every start/end/cancel so a lifted/cancelled finger never wipes or sticks the other one);
PointerEvent is used only for mouse/pen (and as fallback when TouchEvent is unavailable). A 2nd finger in the left zone draws when the joystick is already held; palm rejection only drops gross palms;
page-level `touchstart/touchmove/gesture*` preventDefault + full `touch-action:none` CSS stop system gestures from stealing the 2nd finger. `tools/verify.py` has mt1..mt5 two-finger scenarios.

## What's new in v0.2.0
- Single hero **H2 符文面具术士** (36×40, collision r10) whose sprite follows the selected element (idle / cast).
- Shadow-sanctum arena 1280×640 baked from the v3.1 slabs (`tools/bake_art.py` → `assets/runtime/sanctum_arena_1280x640.png`):
  thick walls, rune circle at (640,320), broken columns, floor ≤ `#343a52` (QC-asserted).
- Roster: wisps (slime), boar, hexer, gargoyle, **ember bomber** (ARMING 0.70 s → 48 px blast, wall target when walled-off,
  spark when killed while arming), **spore shroom** (splits into 2–3 sporelings, cap-aware), elite **boar king**, Boss **elemental golem**;
  top-centre elite/Boss HP bar.
- **Resonance pillars** (brazier fire / spring water / rune earth): a different-colour line → enlarged binary reaction
  (r116: giant cyclone `wind_cyclone_xl`, lava ring, large bog; 10 s cooldown); third element already nearby → enlarged
  Cataclysm (15 s); same colour → ignored. Pillars block movement & bolts, never drawing.
- All sprites / VFX / HUD icons come from real PNG atlases preloaded by `src/render/atlas.js` (fatal on any non-200,
  per-pixel ER-64 QC at load).

## Layout
| path | what |
|---|---|
| `data/*.json` | tuning, player, elements, reactions, enemies, waves (+tips), upgrades, **pillars, arena, art** (atlas manifest) |
| `assets/sprites_v3/export/` | v3.1 sheet (hero, monsters, pillars), `palette_er64.json`, slabs/tiles |
| `assets/sprites_pxl/export/` | `walls.png` (earth wall 4 states + lava wall), `hud.png` (element icons, xp gem, rune node, bullet) |
| `assets/vfx_pixelbolt/export/` | fire wall, water pool, mud bog, lava fx, wind cyclone, cataclysm, earth hit, rune flash (Pixelbolt atlases) |
| `assets/runtime/` | game-side bakes: arena floor, temporary fire/earth hero cast frames, `vfx/wind_cyclone_xl` copy |
| `src/render` | `atlas.js` loader · `renderer.js` world · `fx.js` · `viewport.js` · `pixel.js` fonts/text · `sprites.js` UI glyphs |
| `src/sim` | spell grid, strokes + MP, reactions (+ `forceBinary` / `forceCataclysm`), **pillars**, pathing, enemies, combat, player, spawner |
| `src/game` · `src/input` · `src/ui` | fixed 60 Hz loop + progression · pointer roles · canvas HUD / cards / results |
| `src/debug/hooks.js` | `window.__ELEMENT_GAME__` snapshot (pillars, bomber log, boss bar, atlas QC…) + scenario helpers |
| `tools/bake_art.py` | regenerate `assets/runtime/` (needs Pillow) |
| `tools/verify.py` | Playwright acceptance (1280×720 desktop + 915×412 touch) → `tools-out/verify_report.json`, `previews/v02_0*.png` |

Logical resolution: height 360, width `clamp(round(aspect·360), 640, 840)`, uniform scale, no letterbox, NEAREST only.

## Verify
```
/workspace/pwvenv/bin/python tools/verify.py
```
Starts its own temporary HTTP server on an ephemeral port and shuts it down; writes only the four `previews/v02_*.png`
(every other preview is mtime-protected). Checks: 0 console errors / page errors / 404s, atlas palette QC, MP/fizzle/regen,
earth wall block + break AI, wind, lava, mud, cataclysm α/β, level-up freeze/resume, pillars (binary, same-colour, triple,
F8), ember bomber (blast, wall target, fizzle), shroom split (+cap), elite/Boss bars (+F9), two-finger joystick+draw,
button drag-out, results → restart, portrait rotate hint.

Note: CJK UI text is the system CJK font rasterised and hard-thresholded to 1-bit (no AA) until a licensed bitmap CJK font is supplied.
