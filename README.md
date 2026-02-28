# Set In Stone 3D (gamejam2026-3D)

A full 3D adaptation of your jam game built with `Ursina`.

## Core loop
- Eyes open => player is stone/frozen, enemies stop moving, stone pulse charges.
- Eyes closed => player can move, enemies update AI.

## Included systems (3D adaptation)
- Procedural multi-floor house layout.
- Tutorial sequence with staged objectives.
- Enemy AI states: patrol / investigate / hunt.
- **Line-of-sight memory chase**: enemies pursue last seen LOS position, not through walls.
- Lockpickable doors (`Q`) with success/fail behavior.
- Closets + hide/unhide (`E`).
- Attack stun (`F` while eyes closed).
- Stone pulse (`F` while eyes open) with charge-based stun radius/time.
- Throw distractions (`G`) using bottle/noisemaker flow.
- Inventory + crafting flow (`TAB`, arrows/A-D, `X`, `I`).
- Difficulty presets and run mutators (`M` on title).
- Seeded runs via `SET_IN_STONE_SEED`.
- Webcam blink mode via OpenCV Haar detector + keyboard fallback (`SPACE`).
- HUD, objective text, notices, run stats.

## Run
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python main.py
```

If Ursina shows black/white output on your GPU profile, run the direct Panda3D fallback renderer:

```bash
python main_panda3d.py
```

### Panda FP controls
- Enter / N: start run
- Mouse: look around (first-person)
- WASD: move (while eyes are closed)
- Space (hold): close eyes and move / run enemy simulation
- F: attack (eyes closed) / stone pulse (eyes open)
- E: hide in closet
- Q: lockpick nearby door
- G: throw distraction
- Tab: craft menu toggle
- Z / C: previous/next recipe
- X: craft selected recipe
- I: inventory toggle
- P: pause
- R: restart
- 1/2/3 + M on title: difficulty and mutator

### Panda FP systems currently included
- Procedural multi-floor levels
- Enemy patrol/investigate/hunt with LOS memory chase
- Keys + locked doors + exit objective
- Closets/hiding, attack/pulse, distraction throws
- Crafting resources and recipes
- Corner minimap with player, enemies, keys, closets, doors, exit

Optional deterministic seed:
```bash
SET_IN_STONE_SEED=123456 python main.py
```

## Controls
- `1/2/3`: difficulty on title
- `M`: cycle mutator on title
- `Enter`: start
- `N`: start and skip tutorial
- `WASD` / arrows: move (eyes closed)
- `SPACE`: keyboard eyes-closed fallback
- `C`: toggle webcam eye input
- `E`: hide/unhide in closet
- `F`: attack (eyes closed) / stone pulse (eyes open)
- `Q`: lockpick nearby locked door
- `G`: throw distraction
- `TAB`: open/close crafting
- `A/D` or arrows while crafting: recipe select
- `X`: craft selected recipe
- `I`: inventory toggle
- `F1`: toggle compact help overlay
- `F6`: playtest-complete key objective
- `F7`: playtest resource boost + full stone charge
- `F8`: playtest enemy freeze toggle
- `P`: pause/resume
- `R`: restart run

## Troubleshooting
- If text appears clipped, the game now starts with a larger default window size (`1500x940`).
- On some macOS OpenGL profiles, shader version warnings can appear. The build now forces Panda3D `basic-shaders-only` mode for compatibility.
- The build now defaults to **shader-safe UI mode** (no on-screen `Text` objects) to avoid GLSL text shader failures on older macOS GL profiles. Core gameplay/menu controls still work via keyboard.
- To re-enable on-screen text UI once stable on your machine:

```bash
SIS_TEXT_UI=1 python main.py
```
