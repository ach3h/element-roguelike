# 元素肉鸽 · Element Roguelike (MVP v0.1)

Pixel-art magic roguelike: **draw fire / water / earth zones directly on the battlefield**; overlapping elements react
(火+水=风旋, 火+土=熔岩墙, 水+土=泥沼, 三元素=混沌天灾). Spec: `docs/mvp_spec.md` v0.1.2 · art: `assets/art_style_guide.md` v1.0.

## Run
No build step — any static server:
```
python3 -m http.server 8080   # then open http://localhost:8080/
```
URL flags: `?seed=N` deterministic RNG · `?autostart` skip title · `?mute` · `?nospawn` · `?touchui` · `?inset=t,r,b,l` fake safe-area.

## Controls
- Desktop: WASD/arrows move · 1/2/3 (or wheel) element · left-drag to draw · Esc pause · F1 debug overlay · F2 next wave (Shift+F2 boss) · F3 level-up · F4 infinite MP · F5 restart · F6 tuning panel · F7 cycle logical width.
- Touch (landscape): floating joystick on the left, fire/water/earth buttons on the right (tap = select, drag out = start a stroke), draw anywhere in the middle. Each finger keeps one role (pointerId isolated).

## Layout
| path | what |
|---|---|
| `data/*.json` | tuning, player, elements, reactions, enemies, waves, upgrades (all balance lives here) |
| `assets/palettes/palette_32.json` | the exact 32-colour palette (art R2/R3) |
| `assets/sprites/pixel_matrices.json` | sprite/font matrices exported from `assets/generate_pixel_previews.py` by `tools/export_art_matrices.py` |
| `assets/sprites/manifest.json` | drop-in point for final PNG sprite sheets (overrides procedural sprites by key) |
| `src/core` | config loader, utils · `src/render` viewport / pixel buffer / sprite bank / renderer / fx |
| `src/sim` | spell grid, strokes + MP, reactions, flow-field pathing, enemies + wall-breaking AI, combat, player, spawner |
| `src/game` | game loop (fixed 60 Hz, no time scaling) + progression · `src/input` pointer roles · `src/ui` canvas HUD/cards · `src/audio` |
| `src/debug/hooks.js` | `window.__ELEMENT_GAME__` read-only snapshot + scenario helpers for automated tests |
| `tools/verify.py` | Playwright acceptance (1280×720 desktop + 915×412 touch) → `tools-out/verify_report.json`, `previews/mvp_0*.png` |

Logical resolution: height 360, width `clamp(round(aspect·360), 640, 840)`, integer-free uniform scale, no letterbox.
Note: CJK UI text is the system CJK font rasterised and hard-thresholded to 1-bit (no AA) as a placeholder until a licensed bitmap CJK font is supplied.
