# BLINK 3D

A first-person stealth/horror game built with Panda3D for a game jam. The 3D evolution of [BLINK 2D](https://github.com/DaBossBabie360/blink-2d).

## The Concept

**Your eyes are your prison.** Open them to scout the dungeon — but you turn to stone, frozen in place. Close them (hold SPACE) to move freely — but enemies awaken and hunt you in the dark.

Survive 3 dungeon floors of increasing difficulty. Find ancient runes scattered through the maze, place them on stone pedestals, and reach the exit before time runs out.

## Features

- **First-person 3D** — Full 3D dungeon environment rendered with Panda3D, with mouse-look camera control.
- **Webcam blink detection** — Your real blinks control whether your eyes are open or closed in-game. Uses OpenCV for real-time eye tracking.
- **5 enemy types** — Color-coded enemies with distinct behaviors: Stalkers (fast), Brutes (powerful), and more. A boss called The Warden appears on later floors.
- **Perk system** — Choose upgrades between floors to power up your run.
- **Crafting and inventory** — Craft noisemakers and distractions from scavenged materials.
- **Stealth mechanics** — Hide in closets, throw rocks to stun, lockpick doors, and use the environment to survive.
- **Difficulty and mutators** — Three difficulty presets (Casual, Jam, Nightmare) and three run mutators (Classic, Relentless, Scavenger).

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python3 gamejamgame.py
```

## Controls

### Gameplay
| Key | Action |
|-----|--------|
| SPACE (hold) | Close eyes — enables movement, unfreezes world |
| WASD | Walk (eyes closed only, camera-relative) |
| SHIFT | Sprint (drains stamina) / Peek while hiding |
| Mouse | Look around |
| E | Hide in closet / Place rune on pedestal |
| Q | Lockpick adjacent locked door |
| F | Throw rock at enemy (stuns, requires aim + line of sight) |
| G | Throw distraction (noisemaker or bottle) |
| TAB | Toggle crafting menu |
| Z / V | Cycle craft recipes |
| X | Craft selected recipe |
| I | Toggle inventory |
| 1 / 2 / 3 | Select item slot / Choose perk between floors |
| P | Pause |
| R | Restart run |

### Title Screen
| Key | Action |
|-----|--------|
| 1 / 2 / 3 | Select difficulty (Casual / Jam / Nightmare) |
| M | Cycle mutator (Classic / Relentless / Scavenger) |
| C | Toggle webcam blink detection |
| B | Calibrate blink threshold |
| ENTER | Start (tutorials first) |
| N | Skip tutorials |

## See Also

**[BLINK 2D](https://github.com/DaBossBabie360/blink-2d)** — The original 2D top-down prototype built with Pygame.
