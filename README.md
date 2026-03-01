# Set In Stone 3D

A first-person stealth/horror game built with Panda3D for a game jam.

## About

Your eyes are your prison. **Open them** to scout the dungeon — but you turn to stone, frozen in place. **Close them** (hold SPACE) to move freely — but enemies awaken and hunt you in the dark.

Survive **3 dungeon floors** of increasing difficulty. Find ancient **runes** scattered through the maze, place them on **stone pedestals** (press E), and reach the **exit** before time runs out. Between floors, choose from **perks** to power up your run.

Five color-coded **enemy types** roam the halls — from fast Stalkers to hulking Brutes — plus a boss called **The Warden** on later floors. Hide in closets, throw rocks to stun, craft distractions, and use the environment to survive.

Optional **webcam blink detection** lets your real blinks control the eyes-open/closed mechanic.

## Run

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
| N | Skip perk selection |
| P | Pause |
| R | Restart run |
| ESC | Quit |

### Title Screen
| Key | Action |
|-----|--------|
| 1 / 2 / 3 | Select difficulty (Casual / Jam / Nightmare) |
| M | Cycle mutator (Classic / Relentless / Scavenger) |
| C | Toggle webcam blink detection |
| B | Calibrate blink threshold |
| H | How-to guide |
| ENTER | Start (tutorials first) |
| N | Skip tutorials |
