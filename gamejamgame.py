#!/usr/bin/env python3
"""Set In Stone 3D — Panda3D first-person stealth/horror game.

Controls:
  SPACE          Close eyes (enables movement, world unfreezes)
  WASD           Walk (eyes closed only, camera-relative)
  SHIFT          Sprint (drains stamina) / Peek (while hiding)
  Mouse          Look around
  E              Hide in closet / Place rune on pedestal
  Q              Lockpick adjacent door
  F              Throw rock at enemy (stuns, requires LOS + aim)
  G              Throw distraction (noisemaker or bottle)
  H              Show how-to guide (title screen)
  1-3            Select item slot
  TAB            Toggle crafting menu
  Z / V          Cycle craft recipes   X  Craft
  I              Toggle inventory
  P              Pause
  R              Restart run
  1/2/3          Difficulty (title only)
  M              Cycle mutator (title)
  B              Calibrate blink threshold (title only)
  C              Toggle camera (title only)
  ENTER / N      Start run / advance tutorial / skip tutorials
  ESC            Quit
"""
from __future__ import annotations

import math
import os
import random
import struct
import tempfile
import time
import wave
from collections import deque
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Set, Tuple

from direct.showbase.ShowBase import ShowBase
from panda3d.core import (
    AmbientLight,
    CardMaker,
    Fog,
    KeyboardButton,
    NodePath,
    PerspectiveLens,
    PointLight,
    WindowProperties,
    loadPrcFileData,
)

from hud import HUD
from models import (
    make_archway,
    make_bat,
    make_bottle,
    make_cabinet,
    make_closet,
    make_cobweb,
    make_crack_overlay,
    make_debris,
    make_doorframe,
    make_enemy_model,
    make_exclamation,
    make_lantern,
    make_noisemaker,
    make_pedestal,
    make_pillar,
    make_question_mark,
    make_rat,
    make_rock,
    make_rune,
    make_scroll,
    make_spike_trap,
    make_table,
    make_torch,
    make_unit_cube,
)

# ── engine config ────────────────────────────────────────────────────
loadPrcFileData("", "window-title Set In Stone 3D")
loadPrcFileData("", "win-size 1500 940")
loadPrcFileData("", "sync-video #t")
loadPrcFileData("", "high-dpi #f")
loadPrcFileData("", "framebuffer-multisample 0")
loadPrcFileData("", "multisamples 0")
loadPrcFileData("", "show-frame-rate-meter 0")
loadPrcFileData("", "basic-shaders-only #t")
loadPrcFileData("", "shader-generator false")
loadPrcFileData("", "default-fov 80")
loadPrcFileData("", "audio-library-name p3openal_audio")

# ── constants ────────────────────────────────────────────────────────
TILE = 2.0
WORLD_W = 34
WORLD_H = 24
EYE_HEIGHT = 1.5
MOVE_SPEED = 5.0
PLAYER_RADIUS = 0.28
VISION_RADIUS = 9

WALL_HEIGHT = 3.2
FLOOR_Z = 0.0
CEILING_Z = WALL_HEIGHT

FOG_OPEN_DIST = 80.0
FOG_CLOSED_DIST = 3.8
FOG_HIDDEN_DIST = 5.0          # restricted fog when hiding in closet
FOG_TRANSITION_SPEED = 12.0    # faster fade in/out

ENEMY_BASE_SPEED = 1.8         # slightly faster enemies
STUN_DURATION = 8.0
STEP_DISTANCE = 1.6

# Enemy vision cone
ENEMY_VISION_ARC = 110.0       # degrees, total arc (±55 from heading)
ENEMY_VISION_RANGE = 10        # tiles

# Sprint / stamina
SPRINT_SPEED_MUL = 1.5
STAMINA_DRAIN = 0.45           # per second while sprinting
STAMINA_REGEN = 0.22           # per second when not sprinting

# Score combo
COMBO_DECAY_TIME = 3.5         # seconds until combo resets
COMBO_MAX_MUL = 4.0            # max multiplier

# Fear / proximity
FEAR_RANGE = 8.0               # tile distance for fear buildup
FEAR_SHAKE_MAX = 0.012         # max shake offset from fear

# Peek from closet
PEEK_FOG_DIST = 18.0           # fog distance when peeking

# Enemy footprints (minimap)
FOOTPRINT_LIFETIME = 12.0      # seconds before fading

# Sound propagation rings
SOUND_RING_LIFETIME = 2.0      # seconds for ring expand/fade

# Blink debounce (filter natural blinks)
EYE_CLOSE_HOLD_MS = 100
EYE_OPEN_HOLD_MS = 80
BLINK_HOLD_MS_DEFAULT = 120
EYE_CONFIDENCE_MIN = 0.18
CALIBRATION_PHASE_MS = 4000

# ── colour palette (scarier / darker) ────────────────────────────────
FLOOR_RGB_A = (0.14, 0.10, 0.08)
FLOOR_RGB_B = (0.17, 0.12, 0.09)
CEIL_RGB = (0.22, 0.20, 0.18)
WALL_RGB = (0.30, 0.24, 0.18)
WALL_PANEL_RGB = (0.26, 0.20, 0.15)
BASEBOARD_RGB = (0.12, 0.09, 0.06)
CROWN_RGB = (0.20, 0.17, 0.13)
LANTERN_CAGE_RGB = (0.20, 0.17, 0.13)
LANTERN_GLOW_RGB = (0.92, 0.68, 0.22)
DOOR_RGB = (0.28, 0.16, 0.08)
LOCK_RGB = (0.45, 0.45, 0.48)
DADO_RGB = (0.16, 0.12, 0.08)
BEAM_RGB = (0.18, 0.14, 0.10)

# Stone petrification effect (eyes open = you're stone)
STONE_GRAY_TINT = (0.48, 0.46, 0.44)     # desaturated stone gray target
STONE_TINT_STRENGTH = 0.72                # how much to blend toward gray (0=none, 1=full)
CRACK_OVERLAY_ALPHA = 0.52                # crack line opacity when fully petrified

# Lantern flicker
LANTERN_FLICKER_SPEED = 8.0               # Hz of flicker variation
LANTERN_FLICKER_AMOUNT = 0.12             # ±intensity variation

# Transition particle burst
TRANSITION_BURST_COUNT = 18                # particles per eye-state change
TRANSITION_BURST_SPEED = 2.5              # spread speed
TRANSITION_BURST_LIFE = 0.8               # seconds

# Fog wisps
FOG_WISP_COUNT = 15                        # atmospheric wisps per level
FOG_WISP_SPEED = 0.3                       # drift speed

# Footstep dust
FOOTSTEP_DUST_COUNT = 4                   # particles per footstep
FOOTSTEP_DUST_LIFE = 0.6                   # seconds

# Rune glow pulse
RUNE_GLOW_SPEED = 2.0                     # pulse Hz
RUNE_GLOW_RANGE = 0.25                    # color range

# Exit aura
EXIT_AURA_PULSE_SPEED = 1.5
EXIT_AURA_SCALE_RANGE = 0.15

# ── Advanced Features Constants ──────────────────────────────────────
# Enemy eye glow
EYE_GLOW_PULSE_SPEED = 3.0
EYE_GLOW_MIN_ALPHA = 0.45
EYE_GLOW_MAX_ALPHA = 0.95

# Breathing sound
BREATH_BASE_RATE = 3.5        # seconds between breaths (calm)
BREATH_FEAR_RATE = 0.8        # seconds between breaths (terrified)

# Heartbeat screen pulse
HEARTBEAT_PULSE_ALPHA = 0.18  # max red overlay opacity during pulse

# Damage flash
DAMAGE_FLASH_DURATION = 0.35  # seconds for red flash to fade

# Footstep echo
ECHO_ROOM_THRESHOLD = 12      # minimum open tiles for echo effect
ECHO_DELAY = 0.25             # seconds for echo playback
ECHO_VOLUME_MUL = 0.3         # echo volume relative to original

# Enemy silhouette (through walls)
SILHOUETTE_RANGE = 6.0        # tile distance to show silhouette
SILHOUETTE_ALPHA = 0.15       # ghostly transparency

# Directional danger indicator
DIR_INDICATOR_RANGE = 10.0    # tile distance for directional glow

# Sanity warp
SANITY_WARP_THRESHOLD = 0.5   # fear level to begin warping
SANITY_WARP_MAX_FOV = 6.0     # max FOV oscillation

# Dynamic difficulty
DYNAMIC_DIFF_SPEED_PER_LEVEL = 0.08  # enemy speed increase per floor

# Lore notes
LORE_NOTES = [
    "Day 14... the statues moved again. I swear they weren't facing the door before.",
    "Rule 1: Never open your eyes when they're close. Rule 2: NEVER forget rule 1.",
    "The runes keep them at bay, but only when placed correctly. I can feel the stones watching.",
    "I heard scratching behind the walls. Something lives in the maze that shouldn't exist.",
    "To whoever finds this: the exit shifts. Don't trust your memory. Trust the runes.",
    "My partner froze mid-step. Eyes wide open. By morning, he was stone. Completely stone.",
    "The creatures don't see — they SENSE. Close your eyes and they become blind too.",
    "Three days without blinking. My eyelids are raw. But I'm alive. That's what matters.",
    "Found a closet. Safe for now. I can hear them breathing on the other side of the door.",
    "The lanterns flicker when they're near. If the light dies, RUN.",
]

# Enemy archetype definitions (visual + speed + vision)
ENEMY_ARCHETYPES = {
    "normal":  {"speed_mul": 1.0,  "scale": 1.0,  "color_tint": (1, 1, 1),       "vision": 10},
    "stalker": {"speed_mul": 1.5,  "scale": 0.8,  "color_tint": (0.6, 0.4, 0.9), "vision": 8},
    "brute":   {"speed_mul": 0.6,  "scale": 1.4,  "color_tint": (0.9, 0.3, 0.2), "vision": 12},
    "phantom": {"speed_mul": 1.2,  "scale": 0.9,  "color_tint": (0.4, 0.8, 0.5), "vision": 9},
    "lurker":  {"speed_mul": 0.9,  "scale": 1.1,  "color_tint": (0.8, 0.8, 0.2), "vision": 11},
}

# Closet detection risk
CLOSET_DETECT_RANGE = 2.5     # tiles - enemy can hear peeking from this range
CLOSET_DETECT_CHANCE = 0.12   # per-second chance of detection when peeking

# ── Ultimate Upgrade Constants ───────────────────────────────────────

# 1. Trap System
TRAP_ARM_DELAY = 0.8          # seconds before trap re-arms
TRAP_SPIKE_DURATION = 1.2     # seconds spikes stay extended
TRAP_DAMAGE_COOLDOWN = 3.0    # player damage cooldown from traps
TRAP_STUN_DURATION = 5.0      # how long enemies are stunned by traps

# 2. Boss Enemy
BOSS_SCALE = 1.35             # model scale multiplier
BOSS_SPEED_MUL = 1.25         # speed multiplier
BOSS_CHARGE_RANGE = 5.0       # tile distance to initiate charge
BOSS_CHARGE_SPEED = 4.5       # tiles/sec during charge
BOSS_SCREAM_COOLDOWN = 12.0   # seconds between screams

# 3. Ambient Creatures
CREATURE_RAT_COUNT = 6        # rats per level
CREATURE_BAT_COUNT = 4        # bats per level
CREATURE_RAT_SPEED = 2.5      # movement speed
CREATURE_BAT_SPEED = 1.8      # flight speed

# 4. Cinematic Floor Intro
INTRO_DURATION = 2.5          # seconds for camera sweep
INTRO_HEIGHT = 8.0            # camera height during sweep

# 5. Film Grain
GRAIN_INTENSITY_BASE = 0.06   # base grain opacity
GRAIN_INTENSITY_FEAR = 0.15   # max grain when fear is high

# 6. Achievements
ACHIEVEMENTS = {
    "first_stun":     ("First Strike",     "Stun your first enemy"),
    "floor_clear":    ("Survivor",         "Complete Floor 1"),
    "ten_stuns":      ("Brawler",          "Stun 10 enemies total"),
    "no_damage":      ("Ghost",            "Clear a floor without damage"),
    "speed_run":      ("Speed Demon",      "Clear a floor in under 90s"),
    "all_runes":      ("Collector",        "Hold all runes at once"),
    "high_combo":     ("Combo Master",     "Reach 4.0x combo"),
    "nightmare_win":  ("Nightmare Victor", "Win on Nightmare"),
    "secret_finder":  ("Explorer",         "Find a secret passage"),
    "boss_slayer":    ("Warden Slayer",    "Stun the Warden"),
    "perk_master":    ("Upgraded",         "Collect 3 perks"),
    "lore_reader":    ("Chronicler",       "Read 5 lore notes"),
}

# 7. Perk System
PERK_POOL = [
    ("Swift Feet",      "+15% move speed",              "speed"),
    ("Iron Lungs",      "+40% stamina capacity",        "stamina"),
    ("Heavy Hand",      "+50% stun duration",           "stun_dur"),
    ("Eagle Eye",       "+3 vision range",              "vision"),
    ("Deep Pockets",    "+2 rock capacity at start",    "inventory"),
    ("Lucky Pick",      "+15% lockpick success",        "lockpick"),
    ("Stone Skin",      "Extra life this run",          "life"),
    ("Shadow Step",     "Quieter footsteps (-30% noise)", "stealth"),
    ("Scavenger",       "Double scrap/chem pickups",    "scavenger"),
    ("Adrenaline",      "Sprint costs 25% less stamina", "sprint_eff"),
]

# 8. Special Rooms
ROOM_TYPES = ["normal", "library", "crypt", "shrine", "armory"]

# 9. Sound Ring visualization
WORLD_RING_LIFE = 1.5         # seconds for 3D ring to expand/fade
WORLD_RING_MAX_RADIUS = 6.0   # max ring radius in world units

# 10. Flashback Vision
FLASHBACK_DURATION = 2.0      # seconds of flashback effect
FLASHBACK_FOV_PULSE = 15.0    # FOV distortion amount

# 11. Secret Passages
SECRET_WALL_CHANCE = 0.08     # chance per eligible wall to be cracked

# 12. Wall Torches
TORCH_PLACEMENT_CHANCE = 0.12 # chance per wall tile to have torch
TORCH_FLICKER_SPEED = 6.0     # torch flame flicker Hz
TORCH_LIGHT_RANGE = 2.5       # tiles of light influence

# 13. Weather System
WEATHER_TYPES = ["drips", "embers", "mist", "dust_storm"]
WEATHER_PARTICLE_COUNT = 25   # particles per weather system

# 14. Enemy Abilities
ENEMY_CHARGE_RANGE = 4.0      # tiles for charge initiation
ENEMY_CHARGE_SPEED_MUL = 2.5  # speed during charge
ENEMY_SCREAM_RANGE = 15       # tiles for scream alert radius
ENEMY_SCREAM_CHANCE = 0.15    # chance per detection to scream

# 15. Style Rank System
STYLE_RANKS = [
    ("S", 1500, 0.50, "Legendary!"),
    ("A", 1000, 0.30, "Excellent!"),
    ("B", 600,  0.15, "Good work!"),
    ("C", 300,  0.05, "Average"),
    ("D", 0,    0.0,  "Keep trying"),
]

# Screen frost in closet
FROST_BUILDUP_SPEED = 0.4     # alpha per second while hidden
FROST_FADE_SPEED = 1.5        # alpha per second when leaving
FROST_MAX_ALPHA = 0.22        # max frost overlay intensity

# Score popup
SCORE_POPUP_DURATION = 1.5    # seconds for popup to float and fade
SCORE_POPUP_RISE = 0.15       # screen units to rise

# Breadcrumb trail
BREADCRUMB_INTERVAL = 3.0     # seconds between dropping breadcrumbs
BREADCRUMB_MAX = 30            # max breadcrumbs on screen

# Death camera
DEATH_CAM_ZOOM_SPEED = 0.4    # FOV decrease per second during death
DEATH_CAM_DURATION = 1.5      # seconds of dramatic zoom

DIFFICULTIES = {
    "Casual":    {"enemy_base": 1, "runes_required": 2, "time_base": 260.0,
                  "enemy_speed_mul": 0.65, "lives": 4},
    "Jam":       {"enemy_base": 2, "runes_required": 3, "time_base": 220.0,
                  "enemy_speed_mul": 0.80, "lives": 3},
    "Nightmare": {"enemy_base": 3, "runes_required": 4, "time_base": 190.0,
                  "enemy_speed_mul": 1.0, "lives": 2},
}

RUN_MUTATORS = {
    "Classic":    {"time_mul": 1.0, "enemy_speed_bonus": 0.0, "resource_bonus": 0},
    "Relentless": {"time_mul": 0.88, "enemy_speed_bonus": 0.12, "resource_bonus": -1},
    "Scavenger":  {"time_mul": 1.0, "enemy_speed_bonus": -0.06, "resource_bonus": 1},
}

CRAFT_RECIPES = [
    ("Noisemaker", {"scrap": 2}, "noisemaker"),
    ("Adrenal Mix", {"scrap": 1, "chem": 1}, "adrenal"),
    ("Lockpick Kit", {"scrap": 2, "chem": 1}, "lockpick"),
]

# ── tutorials ────────────────────────────────────────────────────────
TUTORIALS = [
    {
        "title": "MOVEMENT",
        "hint": "Hold SPACE to close your eyes, then WASD to walk.\nReach the gold tile to continue.",
        "grid": [
            "########",
            "#S.....G#",
            "########",
        ],
    },
    {
        "title": "LOOKING AROUND",
        "hint": "Move your mouse to look around.\nTurn and find the gold tile.",
        "grid": [
            "#####",
            "#...#",
            "#.S.#",
            "#...#",
            "##.##",
            "#...#",
            "#.G.#",
            "#####",
        ],
    },
    {
        "title": "ENEMIES & VISION",
        "hint": "Enemies MOVE when your eyes are CLOSED.\nOpen eyes (release SPACE) to FREEZE the world.\nEnemies can only see in FRONT of them!",
        "grid": [
            "########",
            "#S.....#",
            "#......#",
            "#..E...#",
            "#......#",
            "#.....G#",
            "########",
        ],
    },
    {
        "title": "HIDING",
        "hint": "Walk to a closet (green shape) and press E to hide.\nWhile hidden, hold SPACE to let time flow.\nRelease SPACE to freeze the world again.",
        "grid": [
            "#########",
            "#S..C...#",
            "#.......#",
            "#...E...#",
            "#.......#",
            "#......G#",
            "#########",
        ],
    },
    {
        "title": "THROWING ROCKS",
        "hint": "Walk over rocks to pick them up.\nPress F to throw — must AIM at an enemy in\nline of sight. Rocks can't phase through walls!",
        "grid": [
            "#########",
            "#S.R....#",
            "#.......#",
            "#....E..#",
            "#.......#",
            "#......G#",
            "#########",
        ],
    },
    {
        "title": "RUNES & PEDESTALS",
        "hint": "Pick up glowing runes (walk over them).\nBring runes to stone pedestals and press E.\nPlace all runes to unlock the exit.",
        "grid": [
            "###########",
            "#S..U.....#",
            "#.........#",
            "#....P....#",
            "#.........#",
            "#........G#",
            "###########",
        ],
    },
]


# ── procedural audio ─────────────────────────────────────────────────

def _gen_footstep_wav() -> str:
    sr = 22050; dur = 0.09; n = int(sr * dur)
    data = []
    for i in range(n):
        t = i / sr
        env = max(0.0, 1.0 - t / dur) ** 2
        v = env * (random.uniform(-0.3, 0.3) + 0.6 * math.sin(2 * math.pi * 55 * t))
        data.append(int(max(-32767, min(32767, v * 18000))))
    path = os.path.join(tempfile.gettempdir(), "sis3d_step.wav")
    with wave.open(path, "w") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes(struct.pack(f"<{n}h", *data))
    return path


def _gen_throw_wav() -> str:
    sr = 22050; dur = 0.12; n = int(sr * dur)
    data = []
    for i in range(n):
        t = i / sr
        env = max(0.0, 1.0 - t / dur) ** 1.5
        v = env * (random.uniform(-0.5, 0.5) + 0.4 * math.sin(2 * math.pi * 220 * t))
        data.append(int(max(-32767, min(32767, v * 12000))))
    path = os.path.join(tempfile.gettempdir(), "sis3d_throw.wav")
    with wave.open(path, "w") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes(struct.pack(f"<{n}h", *data))
    return path


def _gen_heartbeat_wav() -> str:
    """Low double-thump heartbeat."""
    sr = 22050; dur = 0.7; n = int(sr * dur)
    data = []
    for i in range(n):
        t = i / sr
        # Double thump at t=0 and t=0.18
        v = 0.0
        for onset in (0.0, 0.18):
            dt = t - onset
            if 0 <= dt < 0.08:
                env = max(0.0, 1.0 - dt / 0.08) ** 1.5
                v += env * math.sin(2 * math.pi * 42 * dt) * 0.65
        data.append(int(max(-32767, min(32767, v * 22000))))
    path = os.path.join(tempfile.gettempdir(), "sis3d_heartbeat.wav")
    with wave.open(path, "w") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes(struct.pack(f"<{n}h", *data))
    return path


def _gen_enemy_step_wav() -> str:
    """Heavier, ominous footstep for enemies."""
    sr = 22050; dur = 0.06; n = int(sr * dur)
    data = []
    for i in range(n):
        t = i / sr
        env = max(0.0, 1.0 - t / dur) ** 3
        v = env * (random.uniform(-0.2, 0.2) + 0.8 * math.sin(2 * math.pi * 35 * t))
        data.append(int(max(-32767, min(32767, v * 14000))))
    path = os.path.join(tempfile.gettempdir(), "sis3d_enemy_step.wav")
    with wave.open(path, "w") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes(struct.pack(f"<{n}h", *data))
    return path


def _gen_ambient_wav() -> str:
    """Creepy ambient dripping / creaking loop."""
    sr = 22050; dur = 2.0; n = int(sr * dur)
    data = []
    drip_times = [0.3, 0.9, 1.55]
    for i in range(n):
        t = i / sr
        v = random.uniform(-0.015, 0.015)  # subtle noise floor
        for dt0 in drip_times:
            dt = t - dt0
            if 0 <= dt < 0.03:
                env = max(0.0, 1.0 - dt / 0.03) ** 2
                v += env * math.sin(2 * math.pi * 1800 * dt) * 0.12
        # Creak
        if 1.2 < t < 1.4:
            ct = t - 1.2
            env = math.sin(ct / 0.2 * math.pi) * 0.06
            v += env * math.sin(2 * math.pi * (120 + ct * 200) * ct)
        data.append(int(max(-32767, min(32767, v * 16000))))
    path = os.path.join(tempfile.gettempdir(), "sis3d_ambient.wav")
    with wave.open(path, "w") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes(struct.pack(f"<{n}h", *data))
    return path


def _gen_calibration_beep_wav(freq: float = 880.0) -> str:
    """Short beep for calibration cues."""
    sr = 22050; dur = 0.15; n = int(sr * dur)
    data = []
    for i in range(n):
        t = i / sr
        env = max(0.0, 1.0 - t / dur)
        v = env * math.sin(2 * math.pi * freq * t) * 0.3
        data.append(int(max(-32767, min(32767, v * 20000))))
    path = os.path.join(tempfile.gettempdir(), f"sis3d_beep_{int(freq)}.wav")
    with wave.open(path, "w") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes(struct.pack(f"<{n}h", *data))
    return path


def _gen_eyes_closed_drone_wav() -> str:
    """Eerie low drone + whispered wind that plays while eyes are closed.
    Creates an unsettling atmosphere of blindness."""
    sr = 22050; dur = 2.0; n = int(sr * dur)
    data = []
    for i in range(n):
        t = i / sr
        # Fade in/out at edges for looping
        env = 1.0
        if t < 0.15:
            env = t / 0.15
        elif t > dur - 0.15:
            env = (dur - t) / 0.15
        # Deep bass drone (layered detuned sines)
        drone = 0.0
        for freq, amp in ((38, 0.30), (40, 0.25), (76, 0.12), (57, 0.08)):
            drone += amp * math.sin(2 * math.pi * freq * t)
        # Breathy wind noise (filtered random)
        wind = random.uniform(-1, 1) * 0.08
        # Slow sine modulation on wind for "breathing" feel
        wind *= 0.5 + 0.5 * math.sin(2 * math.pi * 0.7 * t)
        # High whisper tone (very subtle)
        whisper = 0.03 * math.sin(2 * math.pi * 520 * t) * (
            0.5 + 0.5 * math.sin(2 * math.pi * 1.3 * t))
        v = env * (drone + wind + whisper)
        data.append(int(max(-32767, min(32767, v * 18000))))
    path = os.path.join(tempfile.gettempdir(), "sis3d_drone.wav")
    with wave.open(path, "w") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes(struct.pack(f"<{n}h", *data))
    return path


def _gen_stone_crack_wav() -> str:
    """Short cracking/grinding sound for petrification transitions."""
    sr = 22050; dur = 0.25; n = int(sr * dur)
    data = []
    for i in range(n):
        t = i / sr
        env = max(0.0, 1.0 - t / dur) ** 1.8
        # Harsh crackle (noise + low rumble)
        crack = random.uniform(-1, 1) * 0.5
        rumble = 0.4 * math.sin(2 * math.pi * 65 * t)
        grind = 0.15 * math.sin(2 * math.pi * 180 * t + random.uniform(-0.5, 0.5))
        v = env * (crack + rumble + grind)
        data.append(int(max(-32767, min(32767, v * 14000))))
    path = os.path.join(tempfile.gettempdir(), "sis3d_crack.wav")
    with wave.open(path, "w") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes(struct.pack(f"<{n}h", *data))
    return path


def _gen_bg_music_wav() -> str:
    """Procedural background horror music — looping ambient soundtrack.
    Layers: sub-bass pad, dissonant tritone drones, slow rhythmic pulse,
    eerie high harmonics, and subliminal whispers."""
    sr = 22050; dur = 16.0; n = int(sr * dur)
    data = []
    for i in range(n):
        t = i / sr
        # Looping envelope (smooth fade at edges)
        env = 1.0
        if t < 0.5:
            env = t / 0.5
        elif t > dur - 0.5:
            env = (dur - t) / 0.5

        # === Layer 1: Deep sub-bass pad (very low, ominous) ===
        bass = 0.0
        for freq, amp in ((32, 0.20), (33.5, 0.15), (48, 0.08)):
            bass += amp * math.sin(2 * math.pi * freq * t)
        # Slow tremolo on bass
        bass *= 0.7 + 0.3 * math.sin(2 * math.pi * 0.15 * t)

        # === Layer 2: Dissonant tritone drones (unsettling) ===
        # Tritone: root + b5 interval (e.g., 55Hz and 77.78Hz)
        tritone = 0.0
        tritone += 0.08 * math.sin(2 * math.pi * 55 * t)
        tritone += 0.07 * math.sin(2 * math.pi * 77.78 * t)  # tritone of A1
        # Minor second cluster (extremely dissonant)
        tritone += 0.04 * math.sin(2 * math.pi * 116.54 * t)  # Bb2
        tritone += 0.035 * math.sin(2 * math.pi * 110 * t)    # A2
        # Slow phase drift for movement
        tritone *= 0.6 + 0.4 * math.sin(2 * math.pi * 0.08 * t + 1.0)

        # === Layer 3: Rhythmic pulse (slow heartbeat-like throb) ===
        pulse_phase = (t * 0.4) % 1.0  # 0.4 Hz = very slow pulse
        pulse = 0.0
        if pulse_phase < 0.08:
            p_env = math.sin(pulse_phase / 0.08 * math.pi)
            pulse = p_env * 0.12 * math.sin(2 * math.pi * 45 * t)
        elif 0.15 < pulse_phase < 0.22:
            p_env = math.sin((pulse_phase - 0.15) / 0.07 * math.pi) * 0.6
            pulse = p_env * 0.08 * math.sin(2 * math.pi * 45 * t)

        # === Layer 4: High eerie harmonics (glass-like tones) ===
        glass = 0.0
        # Slow swelling high tones
        sw = 0.5 + 0.5 * math.sin(2 * math.pi * 0.05 * t)
        glass += 0.025 * sw * math.sin(2 * math.pi * 880 * t)
        glass += 0.015 * sw * math.sin(2 * math.pi * 932.33 * t)  # Bb5
        glass += 0.012 * (1 - sw) * math.sin(2 * math.pi * 1174.66 * t)  # D6

        # === Layer 5: Subliminal whisper texture ===
        whisper = random.uniform(-1, 1) * 0.015
        w_mod = 0.5 + 0.5 * math.sin(2 * math.pi * 0.25 * t + 2.0)
        whisper *= w_mod
        # Filtered "breathing" noise
        whisper += 0.008 * math.sin(2 * math.pi * 420 * t) * w_mod

        # === Layer 6: Occasional metallic resonance ===
        metal = 0.0
        # 4 metallic "hits" across the loop
        for hit_t in (2.5, 6.8, 10.2, 14.0):
            dt_hit = t - hit_t
            if 0 <= dt_hit < 1.5:
                m_env = max(0, 1.0 - dt_hit / 1.5) ** 3
                metal += m_env * 0.04 * math.sin(2 * math.pi * 311 * dt_hit)
                metal += m_env * 0.02 * math.sin(2 * math.pi * 467 * dt_hit)

        v = env * (bass + tritone + pulse + glass + whisper + metal)
        data.append(int(max(-32767, min(32767, v * 22000))))
    path = os.path.join(tempfile.gettempdir(), "sis3d_bgmusic.wav")
    with wave.open(path, "w") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes(struct.pack(f"<{n}h", *data))
    return path


def _gen_enemy_growl_wav() -> str:
    """Low guttural growl/snarl for when enemies are hunting or near the player."""
    sr = 22050; dur = 1.2; n = int(sr * dur)
    data = []
    for i in range(n):
        t = i / sr
        env = 1.0
        if t < 0.1:
            env = t / 0.1
        elif t > dur - 0.3:
            env = (dur - t) / 0.3
        env = max(0, env)
        # Raw growl: very low frequency with harmonic distortion
        growl = 0.0
        for freq, amp in ((42, 0.35), (63, 0.20), (84, 0.12), (126, 0.06)):
            growl += amp * math.sin(2 * math.pi * freq * t +
                                    0.3 * math.sin(2 * math.pi * 3.5 * t))
        # Add noise/rasp texture
        rasp = random.uniform(-1, 1) * 0.12
        rasp *= 0.5 + 0.5 * math.sin(2 * math.pi * 5.5 * t)
        # Wavering pitch modulation
        pitch_mod = math.sin(2 * math.pi * 2.8 * t) * 0.15
        growl *= (1.0 + pitch_mod)
        v = env * (growl + rasp)
        data.append(int(max(-32767, min(32767, v * 16000))))
    path = os.path.join(tempfile.gettempdir(), "sis3d_growl.wav")
    with wave.open(path, "w") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes(struct.pack(f"<{n}h", *data))
    return path


def _gen_door_creak_wav() -> str:
    """Creaky door sound for closet enter/exit."""
    sr = 22050; dur = 0.6; n = int(sr * dur)
    data = []
    for i in range(n):
        t = i / sr
        env = 1.0
        if t < 0.05:
            env = t / 0.05
        elif t > dur - 0.15:
            env = (dur - t) / 0.15
        env = max(0, env)
        # Rising creak (swept resonance)
        base_f = 280 + t * 400
        creak = 0.30 * math.sin(2 * math.pi * base_f * t)
        creak += 0.15 * math.sin(2 * math.pi * (base_f * 1.5) * t)
        # Add gritty noise
        grit = random.uniform(-1, 1) * 0.08
        # AM modulation (stutter)
        creak *= 0.6 + 0.4 * math.sin(2 * math.pi * 18 * t)
        v = env * (creak + grit)
        data.append(int(max(-32767, min(32767, v * 14000))))
    path = os.path.join(tempfile.gettempdir(), "sis3d_creak.wav")
    with wave.open(path, "w") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes(struct.pack(f"<{n}h", *data))
    return path


def _gen_jumpscare_wav() -> str:
    """Ultra-high frequency FM screech (6kHz - 10kHz)."""
    sr = 22050; dur = 0.55; n = int(sr * dur)
    data = []
    for i in range(n):
        t = i / sr
        # High-tension envelope: instant attack, jagged decay
        env = max(0, 1.0 - t / dur) ** 0.5
        if t < 0.01:
            env = t / 0.01  # Instant pop-in
        # Carrier starts at 6000Hz and sweeps to 10000Hz
        carrier = 6000 + (t * 4000)
        # Modulator creates a 'grating' harmonic texture
        mod = math.sin(2 * math.pi * 150 * t) * 1200
        # Main Signal
        sig = math.sin(2 * math.pi * carrier * t + mod)
        # White noise static
        noise = random.uniform(-1, 1) * 0.5 * max(0, 1.0 - t / 0.2)
        # Distortion & gain — extreme digital clipping
        v = max(-1.0, min(1.0, (sig + noise) * 8.0)) * env
        data.append(int(v * 32760))
    path = os.path.join(tempfile.gettempdir(), "sis3d_ultra_screech.wav")
    with wave.open(path, "w") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes(struct.pack(f"<{n}h", *data))
    return path


def _gen_breathing_wav() -> str:
    """Slow inhale-exhale breathing sound for fear/tension."""
    sr = 22050; dur = 2.0; n = int(sr * dur)
    data = []
    for i in range(n):
        t = i / sr
        # Inhale phase (0-0.9s), exhale phase (1.0-1.8s)
        if t < 0.9:
            phase = t / 0.9
            env = math.sin(phase * math.pi) * 0.8
            # Breathy noise filtered low-freq
            base = random.uniform(-1, 1) * 0.15
            base += 0.10 * math.sin(2 * math.pi * 120 * t)
            base += 0.05 * math.sin(2 * math.pi * 180 * t)
        elif t < 1.0:
            env = 0.0
            base = 0.0
        elif t < 1.8:
            phase = (t - 1.0) / 0.8
            env = math.sin(phase * math.pi) * 0.6
            base = random.uniform(-1, 1) * 0.12
            base += 0.08 * math.sin(2 * math.pi * 90 * t)
        else:
            env = 0.0
            base = 0.0
        v = env * base
        data.append(int(max(-32767, min(32767, v * 18000))))
    path = os.path.join(tempfile.gettempdir(), "sis3d_breath.wav")
    with wave.open(path, "w") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes(struct.pack(f"<{n}h", *data))
    return path


def _gen_echo_step_wav() -> str:
    """Delayed, reverbed footstep for echo effect in large rooms."""
    sr = 22050; dur = 0.5; n = int(sr * dur)
    data = []
    for i in range(n):
        t = i / sr
        env = max(0, 1.0 - t / dur) ** 3
        thud = (0.15 * math.sin(2 * math.pi * 60 * t) +
                0.08 * math.sin(2 * math.pi * 90 * t))
        noise = random.uniform(-1, 1) * 0.04 * max(0, 1.0 - t / 0.1)
        v = env * (thud + noise) * 0.5
        data.append(int(max(-32767, min(32767, v * 12000))))
    path = os.path.join(tempfile.gettempdir(), "sis3d_echo.wav")
    with wave.open(path, "w") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes(struct.pack(f"<{n}h", *data))
    return path


def _gen_enemy_scream_wav() -> str:
    """Piercing enemy scream/roar that alerts all nearby enemies."""
    sr = 22050; dur = 0.8; n = int(sr * dur)
    data = []
    for i in range(n):
        t = i / sr
        env = 1.0
        if t < 0.05:
            env = t / 0.05
        elif t > dur - 0.2:
            env = (dur - t) / 0.2
        env = max(0, env)
        # Harsh screeching tones
        scream = 0.0
        for freq, amp in ((185, 0.30), (278, 0.20), (370, 0.15),
                          (555, 0.08), (148, 0.12)):
            scream += amp * math.sin(2 * math.pi * freq * t +
                                     0.8 * math.sin(2 * math.pi * 7.0 * t))
        # Noise burst
        noise = random.uniform(-1, 1) * 0.18
        # Vibrato
        vib = math.sin(2 * math.pi * 12 * t) * 0.2
        v = env * (scream * (1.0 + vib) + noise)
        data.append(int(max(-32767, min(32767, v * 18000))))
    path = os.path.join(tempfile.gettempdir(), "sis3d_scream.wav")
    with wave.open(path, "w") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes(struct.pack(f"<{n}h", *data))
    return path


def _gen_trap_trigger_wav() -> str:
    """Metallic clank + spring sound for spike trap trigger."""
    sr = 22050; dur = 0.35; n = int(sr * dur)
    data = []
    for i in range(n):
        t = i / sr
        env = max(0, 1.0 - t / dur) ** 1.5
        # Metallic clank
        clank = 0.35 * math.sin(2 * math.pi * 280 * t) * max(0, 1.0 - t / 0.08)
        # Spring release
        spring = 0.2 * math.sin(2 * math.pi * (500 + t * 800) * t)
        # Scraping metal
        scrape = random.uniform(-1, 1) * 0.12 * max(0, 1.0 - t / 0.15)
        v = env * (clank + spring + scrape)
        data.append(int(max(-32767, min(32767, v * 16000))))
    path = os.path.join(tempfile.gettempdir(), "sis3d_trap.wav")
    with wave.open(path, "w") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes(struct.pack(f"<{n}h", *data))
    return path


def _gen_achievement_wav() -> str:
    """Short celebratory chime for achievement unlock."""
    sr = 22050; dur = 0.6; n = int(sr * dur)
    data = []
    for i in range(n):
        t = i / sr
        env = max(0, 1.0 - t / dur)
        # Ascending major chord arpeggio
        v = 0.0
        for onset, freq, amp_m in [(0.0, 523, 0.25), (0.08, 659, 0.22),
                                    (0.16, 784, 0.20), (0.24, 1047, 0.15)]:
            dt_h = t - onset
            if dt_h >= 0:
                note_env = max(0, 1.0 - dt_h / 0.4) ** 1.5
                v += note_env * amp_m * math.sin(2 * math.pi * freq * dt_h)
        v *= env
        data.append(int(max(-32767, min(32767, v * 18000))))
    path = os.path.join(tempfile.gettempdir(), "sis3d_achieve.wav")
    with wave.open(path, "w") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes(struct.pack(f"<{n}h", *data))
    return path


def _gen_rank_reveal_wav() -> str:
    """Dramatic reveal sound for style rank display."""
    sr = 22050; dur = 0.5; n = int(sr * dur)
    data = []
    for i in range(n):
        t = i / sr
        env = 1.0
        if t < 0.03:
            env = t / 0.03
        elif t > 0.3:
            env = max(0, (dur - t) / 0.2)
        # Power chord
        v = 0.0
        for freq, amp_m in [(220, 0.25), (330, 0.18), (440, 0.15), (550, 0.08)]:
            v += amp_m * math.sin(2 * math.pi * freq * t)
        # Impact thud
        if t < 0.1:
            v += 0.3 * math.sin(2 * math.pi * 60 * t) * (1.0 - t / 0.1)
        v *= env
        data.append(int(max(-32767, min(32767, v * 20000))))
    path = os.path.join(tempfile.gettempdir(), "sis3d_rank.wav")
    with wave.open(path, "w") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes(struct.pack(f"<{n}h", *data))
    return path


# ── dataclasses ──────────────────────────────────────────────────────

@dataclass
class Enemy:
    node: NodePath
    tile: Tuple[int, int]
    patrol: List[Tuple[int, int]]
    wx: float
    wy: float
    heading: float = 0.0        # direction enemy faces (degrees)
    patrol_index: int = 0
    mode: str = "patrol"
    target_tile: Optional[Tuple[int, int]] = None
    last_seen_player: Optional[Tuple[int, int]] = None
    next_tile: Optional[Tuple[int, int]] = None
    stunned_timer: float = 0.0
    stun_max: float = STUN_DURATION
    hunt_timer: float = 0.0
    suspicion: float = 0.0
    hearing_cd: float = 0.0
    bob_phase: float = 0.0
    step_dist: float = 0.0     # for enemy footstep sounds
    indicator_node: Optional[NodePath] = None  # ? or ! floating above
    indicator_type: str = ""    # cached indicator mode for lifecycle
    etype: str = "normal"          # archetype: normal/stalker/brute/phantom/lurker
    # Ultimate upgrade: enemy abilities
    charge_timer: float = 0.0       # cooldown for charge attack
    scream_cd: float = 0.0          # cooldown for alert scream
    is_charging: bool = False       # currently in charge lunge
    charge_target: Optional[Tuple[float, float]] = None
    is_boss: bool = False           # boss enemy flag


@dataclass
class ThrownItem:
    node: NodePath
    start: Tuple[float, float]
    target: Tuple[float, float]
    progress: float = 0.0
    speed: float = 14.0
    radius: int = 14
    is_rock: bool = False
    target_enemy: Optional[Enemy] = None


# ═════════════════════════════════════════════════════════════════════
#  GAME
# ═════════════════════════════════════════════════════════════════════

class Game(ShowBase):
    def __init__(self) -> None:
        super().__init__()

        self.render.setShaderOff(1)
        self.render2d.setShaderOff(1)
        self.aspect2d.setShaderOff(1)
        self.render.setLightOff(1)

        props = WindowProperties()
        props.setCursorHidden(True)
        props.setMouseMode(WindowProperties.M_confined)
        self.win.requestProperties(props)
        self.setBackgroundColor(0.01, 0.015, 0.02, 1.0)
        self.disableMouse()

        # fog
        self.world_fog = Fog("world_fog")
        self.world_fog.setColor(0.01, 0.015, 0.02)
        self.world_fog.setLinearRange(0.5, FOG_OPEN_DIST)
        self.render.setFog(self.world_fog)
        self.current_fog_end = FOG_OPEN_DIST

        # camera lens
        self.camera_lens = PerspectiveLens()
        self.camera_lens.setNearFar(0.05, 500)
        self.camera_lens.setFov(80)
        self.cam.node().setLens(self.camera_lens)

        # audio
        self._sfx_step = self._try_load_sfx(_gen_footstep_wav(), 0.35)
        self._sfx_throw = self._try_load_sfx(_gen_throw_wav(), 0.3)
        self._sfx_heartbeat = self._try_load_sfx(_gen_heartbeat_wav(), 0.45)
        self._sfx_enemy_step = self._try_load_sfx(_gen_enemy_step_wav(), 0.18)
        self._sfx_ambient = self._try_load_sfx(_gen_ambient_wav(), 0.12)
        self._sfx_beep_hi = self._try_load_sfx(_gen_calibration_beep_wav(880), 0.3)
        self._sfx_beep_lo = self._try_load_sfx(_gen_calibration_beep_wav(440), 0.3)
        self._sfx_drone = self._try_load_sfx(_gen_eyes_closed_drone_wav(), 0.0)
        self._sfx_crack = self._try_load_sfx(_gen_stone_crack_wav(), 0.25)
        self._sfx_bgmusic = self._try_load_sfx(_gen_bg_music_wav(), 0.18)
        if self._sfx_drone:
            self._sfx_drone.setLoop(True)
        if self._sfx_bgmusic:
            self._sfx_bgmusic.setLoop(True)
            self._sfx_bgmusic.play()
        self._drone_playing = False
        self._heartbeat_cd = 0.0
        self._ambient_cd = 0.0
        self._sfx_growl = self._try_load_sfx(_gen_enemy_growl_wav(), 0.0)
        self._sfx_creak = self._try_load_sfx(_gen_door_creak_wav(), 0.35)
        self._sfx_jumpscare = self._try_load_sfx(_gen_jumpscare_wav(), 0.45)
        self._growl_cd = 0.0  # cooldown between growls
        self._sfx_breath = self._try_load_sfx(_gen_breathing_wav(), 0.0)
        self._sfx_echo = self._try_load_sfx(_gen_echo_step_wav(), 0.0)
        self._breath_cd = 0.0
        self._echo_cd = 0.0

        # input
        self._admin_mode = False
        self.accept("escape", self.userExit)
        self.accept("enter", self._on_enter)
        self.accept("n", self._on_skip)
        self.accept("1", self._on_key1)
        self.accept("2", self._on_key2)
        self.accept("3", self._on_key3)
        self.accept("m", self._cycle_mut)
        self.accept("e", self._interact)
        self.accept("q", self._try_lockpick)
        self.accept("f", self._throw_rock)
        self.accept("g", self._throw_distraction)
        self.accept("tab", self._toggle_craft)
        self.accept("x", self._craft_selected)
        self.accept("z", self._craft_prev)
        self.accept("v", self._craft_next)
        self.accept("i", self._toggle_inventory)
        self.accept("p", self._toggle_pause)
        self.accept("r", self._on_restart)
        self.accept("b", self._on_calibrate)
        self.accept("c", self._on_toggle_camera)
        self.accept("h", self._on_howto)
        self.accept("a", self._toggle_admin)
        self.accept("]", self._admin_skip_floor)

        # prefab meshes
        self._cube = make_unit_cube()
        self._closet_mesh = make_closet()
        self._cabinet_mesh = make_cabinet()
        self._table_mesh = make_table()
        self._bottle_mesh = make_bottle()
        self._noise_mesh = make_noisemaker()
        self._enemy_mesh = make_enemy_model()
        self._rock_mesh = make_rock()
        self._rune_mesh = make_rune()
        self._pedestal_mesh = make_pedestal()
        self._lantern_mesh = make_lantern()
        self._question_mesh = make_question_mark()
        self._exclamation_mesh = make_exclamation()
        # Ultimate upgrade meshes
        self._spike_trap_mesh = make_spike_trap()
        self._torch_mesh = make_torch()
        self._rat_mesh = make_rat()
        self._bat_mesh = make_bat()
        # Quality polish meshes
        self._scroll_mesh = make_scroll()
        self._pillar_mesh = make_pillar()
        self._cobweb_mesh = make_cobweb()
        self._archway_mesh = make_archway()
        self._debris_mesh = make_debris()
        self._doorframe_mesh = make_doorframe()

        # Ultimate upgrade SFX
        self._sfx_scream = self._try_load_sfx(_gen_enemy_scream_wav(), 0.35)
        self._sfx_trap = self._try_load_sfx(_gen_trap_trigger_wav(), 0.30)
        self._sfx_achieve = self._try_load_sfx(_gen_achievement_wav(), 0.30)
        self._sfx_rank = self._try_load_sfx(_gen_rank_reveal_wav(), 0.30)

        # world root
        self.world_root = self.render.attachNewNode("world")

        # ── stone petrification overlay (eyes open = you're stone) ───
        self._crack_overlay = make_crack_overlay()
        self._crack_root = self.aspect2d.attachNewNode("cracks")
        crack_node = self._crack_overlay.copyTo(self._crack_root)
        crack_node.setColor(0.18, 0.15, 0.12, 0.0)
        crack_node.setTwoSided(True)
        crack_node.setTextureOff(1)
        crack_node.setLightOff(1)
        self._crack_root.setTransparency(1)
        self._crack_root.setBin("fixed", 50)
        self._crack_alpha = 0.0               # current crack opacity
        self._stone_tint = 0.0                # 0 = normal, 1 = full stone gray
        self._prev_eyes_closed = False        # for detecting transitions

        # ── Jumpscare state ──────────────────────────────────────────
        self._jumpscare_timer = 0.0           # >0 while jumpscare is playing
        self._jumpscare_node = None           # enemy mesh copy in front of camera

        # ── Damage flash overlay (full-screen red) ───────────────────
        cm_flash = CardMaker("damage_flash")
        cm_flash.setFrame(-2, 2, -2, 2)
        self._damage_flash_node = self.aspect2d.attachNewNode(cm_flash.generate())
        self._damage_flash_node.setColor(0.9, 0.05, 0.02, 0.0)
        self._damage_flash_node.setTransparency(1)
        self._damage_flash_node.setBin("fixed", 55)

        # ── Frost overlay (closet hiding) ────────────────────────────
        cm_frost = CardMaker("frost_overlay")
        cm_frost.setFrame(-2, 2, -2, 2)
        self._frost_node = self.aspect2d.attachNewNode(cm_frost.generate())
        self._frost_node.setColor(0.7, 0.8, 0.95, 0.0)
        self._frost_node.setTransparency(1)
        self._frost_node.setBin("fixed", 48)

        # ── Heartbeat pulse overlay ──────────────────────────────────
        cm_hbp = CardMaker("heartbeat_pulse")
        cm_hbp.setFrame(-2, 2, -2, 2)
        self._hb_pulse_node = self.aspect2d.attachNewNode(cm_hbp.generate())
        self._hb_pulse_node.setColor(0.6, 0.0, 0.0, 0.0)
        self._hb_pulse_node.setTransparency(1)
        self._hb_pulse_node.setBin("fixed", 45)

        # held item viewmodel
        self._held_root = self.camera.attachNewNode("held_item")
        self._held_root.setPos(0.32, 0.75, -0.28)
        self._held_root.setScale(3.5)
        self._held_model: Optional[NodePath] = None

        # HUD
        self.hud = HUD(self)

        # ── blink detector ───────────────────────────────────────────
        self._blink_detector = None
        self._blink_cam_on = False
        self._blink_debounce_state = "open"   # "open" | "closing" | "closed" | "opening"
        self._blink_debounce_ts = 0.0
        self._blink_hold_ms = BLINK_HOLD_MS_DEFAULT
        self._calibrating = False
        self._cal_phase = ""     # "open" | "closed" | ""
        self._cal_open_samples: list = []
        self._cal_closed_samples: list = []
        self._cal_start_ms = 0.0
        self._raw_eye_closed = False

        # ── game state ───────────────────────────────────────────────
        self.state = "title"
        self.diff_names = list(DIFFICULTIES.keys())
        self.diff_idx = 1
        self.mut_names = list(RUN_MUTATORS.keys())
        self.mut_idx = 0

        # tutorial
        self.tutorial_step = 0
        self.tutorial_goal: Optional[Tuple[int, int]] = None

        # world
        self.grid: List[List[str]] = []
        self.walkable: Set[Tuple[int, int]] = set()
        self.walls: Set[Tuple[int, int]] = set()
        self.locked_doors: Set[Tuple[int, int]] = set()
        self.closets: Set[Tuple[int, int]] = set()
        self.medkits: Set[Tuple[int, int]] = set()
        self.bottles_world: Set[Tuple[int, int]] = set()
        self.scrap_world: Set[Tuple[int, int]] = set()
        self.chem_world: Set[Tuple[int, int]] = set()
        self.rocks_world: Set[Tuple[int, int]] = set()

        # rune/pedestal system
        self.runes_world: Set[Tuple[int, int]] = set()
        self.pedestals: Dict[Tuple[int, int], bool] = {}
        self.runes_held = 0
        self.runes_placed = 0
        self.runes_req = 3

        self.start_tile = (2, 2)
        self.exit_tile = (WORLD_W - 3, WORLD_H - 3)

        self.level = 1
        self.total_floors = 3
        self.time_left = 220.0
        self.lives = 3
        self.score = 0

        # inventory
        self.rocks = 0
        self.bottles = 2
        self.noisemakers = 0
        self.scrap = 0
        self.chem = 0
        self.lockpick_count = 0
        self.active_slot = 0

        self.hidden = False
        self.hide_tile: Optional[Tuple[int, int]] = None
        self.hide_return_pos: Optional[Tuple[float, float]] = None
        self.eyes_closed = False

        self.inv_open = False
        self.craft_open = False
        self.recipe_idx = 0

        self.notice = ""
        self.notice_timer = 0.0

        self.px = 0.0
        self.py = 0.0
        self.yaw = 0.0
        self.pitch = 0.0

        # walking feel
        self._walk_dist = 0.0
        self._last_step_count = 0
        self._head_bob_z = 0.0

        # screen shake
        self._shake_intensity = 0.0
        self._shake_timer = 0.0

        # minimap fog-of-war
        self.explored: Set[Tuple[int, int]] = set()

        self.world_nodes: List[NodePath] = []
        self.item_nodes: Dict[Tuple[str, Tuple[int, int]], NodePath] = {}
        self.enemies: List[Enemy] = []
        self.thrown: List[ThrownItem] = []
        self.decor_types: Dict[Tuple[int, int], str] = {}

        self.hunt_grace = 0.0
        self._danger_level = 0.0   # 0..1, drives vignette + heartbeat

        # sprint / stamina
        self.stamina = 1.0
        self._sprinting = False

        # score combo
        self._combo_mul = 1.0
        self._combo_timer = 0.0

        # fear meter (proximity to enemies)
        self._fear_level = 0.0

        # peek from closet
        self._peeking = False
        self._hide_yaw = 0.0              # player yaw when entering closet
        self._peek_offset = 0.0           # smooth camera offset for peeking

        # floor stats
        self._floor_stuns = 0
        self._floor_start_time = 0.0
        self._floor_items_used = 0

        # enemy footprints visible on minimap
        self._enemy_footprints: List[Tuple[int, int, float]] = []

        # sound propagation rings on minimap
        self._sound_rings: List[List] = []  # [[tx,ty,age,radius], ...]

        # dust particles (simple floating cubes)
        self._dust_nodes: List[Tuple[NodePath, float, float, float]] = []

        # ── NEW: dynamic effect state ────────────────────────────────
        # Lantern glow nodes for flickering
        self._lantern_glow_nodes: List[NodePath] = []

        # Transition burst particles (eye state change)
        self._burst_particles: List[List] = []  # [[node, vx, vy, vz, life], ...]

        # Footstep dust puffs
        self._foot_dust: List[List] = []  # [[node, life], ...]

        # Fog wisps (slow atmospheric particles)
        self._fog_wisps: List[Tuple[NodePath, float, float, float, float]] = []

        # Exit aura nodes
        self._exit_aura_nodes: List[NodePath] = []

        # Rune glow aura nodes
        self._rune_aura_nodes: List[Tuple[NodePath, Tuple[int, int]]] = []

        # Closet nodes (tracked for transparency when peeking)
        self._closet_nodes: List[NodePath] = []
        self._closet_alpha = 1.0  # smooth transparency

        # Adrenal mix effect
        self._adrenal_timer = 0.0     # seconds remaining of adrenal effect
        self._adrenal_speed_mul = 1.4 # speed multiplier during adrenal

        # ── ADVANCED FEATURES STATE ──────────────────────────────────
        # 1. Enemy eye glow nodes
        self._eye_glow_nodes: List[Tuple[NodePath, "Enemy"]] = []

        # 2. Breathing sound
        self._breath_cd_timer = BREATH_BASE_RATE

        # 3. Heartbeat screen pulse
        self._heartbeat_pulse = 0.0  # current pulse alpha (0-1)

        # 4. Damage flash
        self._damage_flash = 0.0     # remaining flash time

        # 5. Footstep echo
        self._pending_echo: Optional[float] = None  # delayed echo timer

        # 6. Enemy silhouette nodes (through walls)
        self._silhouette_nodes: List[Tuple[NodePath, "Enemy"]] = []

        # 7. Directional danger indicator
        self._dir_indicator_alpha = [0.0, 0.0, 0.0, 0.0]  # T, B, L, R

        # 8. Sanity warp
        self._sanity_fov_offset = 0.0

        # 9. Dynamic difficulty speed bonus
        self._dynamic_speed_bonus = 0.0

        # 10. Lore notes in world
        self._lore_tiles: Dict[Tuple[int, int], str] = {}
        self._lore_nodes: Dict[Tuple[int, int], NodePath] = {}

        # 12. Lantern enemy reaction (tracked in dynamic effects)
        self._nearest_enemy_dist = 999.0

        # 13. Enemy variety — now uses enemy.etype field + ENEMY_ARCHETYPES dict

        # 14. Closet detection risk
        self._closet_detect_cd = 0.0

        # 15. Screen frost overlay
        self._frost_alpha = 0.0

        # 16. Score popup list
        self._score_popups: List[List] = []  # [[text_node, life, start_y], ...]

        # 17. Persistent high score
        self._high_score = self._load_high_score()

        # 18. Breadcrumb trail
        self._breadcrumb_nodes: List[NodePath] = []
        self._breadcrumb_timer = 0.0

        # 20. Death camera
        self._death_cam_timer = 0.0
        self._death_cam_active = False

        # ── ULTIMATE UPGRADES STATE ──────────────────────────────────

        # 1. Trap system
        self._traps: List[dict] = []           # [{tile, node, armed, cooldown, spike_timer}]
        self._trap_damage_cd = 0.0             # player damage cooldown

        # 2. Boss enemy
        self._boss_enemy: Optional[Enemy] = None
        self._boss_scream_cd = 0.0

        # 3. Ambient creatures
        self._creatures: List[dict] = []       # [{node, type, wx, wy, wz, target, phase}]

        # 4. Cinematic floor intro
        self._intro_active = False
        self._intro_timer = 0.0
        self._intro_points: List[Tuple[float, float]] = []
        self._intro_saved_pos: Optional[Tuple[float, float]] = None

        # 5. Film grain
        self._grain_timer = 0.0

        # 6. Achievements
        self._unlocked_achievements: Set[str] = self._load_achievements()
        self._total_stuns = 0
        self._total_lore_read = 0
        self._floor_took_damage = False
        self._ach_popup_timer = 0.0
        self._ach_popup_queue: List[Tuple[str, str]] = []
        self._style_rank_timer = 0.0

        # 7. Perks
        self._active_perks: List[str] = []
        self._perk_selection_active = False
        self._perk_choices: List[Tuple[str, str, str]] = []
        self._perk_speed_bonus = 0.0
        self._perk_stamina_bonus = 0.0
        self._perk_stun_bonus = 0.0
        self._perk_vision_bonus = 0
        self._perk_stealth_mul = 1.0

        # 8. Special rooms
        self._room_types: Dict[int, str] = {}  # room_index -> type

        # 9. 3D Sound rings
        self._world_sound_rings: List[List] = []  # [[node, life, max_life, x, y]]

        # 10. Flashback vision
        self._flashback_timer = 0.0
        self._flashback_active = False

        # 11. Secret passages
        self._cracked_walls: Set[Tuple[int, int]] = set()
        self._crack_wall_nodes: Dict[Tuple[int, int], NodePath] = {}

        # 12. Wall torches
        self._wall_torch_nodes: List[Tuple[NodePath, float, float]] = []  # (node, wx, wy)

        # 13. Weather system
        self._weather_type = ""
        self._weather_particles: List[List] = []  # [[node, vx, vy, vz, life, max_life]]

        # 14. Enemy abilities (state per-enemy in Enemy dataclass)

        # 15. Style rank
        self._rank_display_timer = 0.0
        self._pending_rank: Optional[str] = None

        # ── QUALITY POLISH STATE ─────────────────────────────────────
        self._pillar_nodes: List[NodePath] = []
        self._cobweb_nodes: List[NodePath] = []
        self._debris_nodes_polish: List[NodePath] = []
        self._archway_node: Optional[NodePath] = None
        self._doorframe_nodes: List[NodePath] = []
        self._lantern_lights: List[NodePath] = []   # PointLight NodePaths
        self._ambient_light_np: Optional[NodePath] = None
        self._floor_crack_nodes: List[NodePath] = []
        self._ceil_stain_nodes: List[NodePath] = []
        self._wall_brace_nodes: List[NodePath] = []

        # main loop
        self.taskMgr.add(self._update, "main_update")
        self.state = "howto"
        self.hud.show_howto()

    # ── helpers ──────────────────────────────────────────────────────

    def _try_load_sfx(self, path: str, vol: float):
        try:
            sfx = self.loader.loadSfx(path)
            if sfx:
                sfx.setVolume(vol)
            return sfx
        except Exception:
            return None

    def _diff(self) -> dict:
        return DIFFICULTIES[self.diff_names[self.diff_idx]]

    def _mut(self) -> dict:
        return RUN_MUTATORS[self.mut_names[self.mut_idx]]

    def _load_high_score(self) -> int:
        """Load persistent high score from file."""
        try:
            hs_path = os.path.join(os.path.dirname(__file__), ".sis3d_highscore")
            if os.path.exists(hs_path):
                with open(hs_path) as f:
                    return int(f.read().strip())
        except Exception:
            pass
        return 0

    def _save_high_score(self) -> None:
        """Save high score if current score exceeds it."""
        if self.score > self._high_score:
            self._high_score = self.score
            try:
                hs_path = os.path.join(os.path.dirname(__file__), ".sis3d_highscore")
                with open(hs_path, "w") as f:
                    f.write(str(self._high_score))
            except Exception:
                pass

    def _load_achievements(self) -> Set[str]:
        """Load persistent achievements from file."""
        try:
            path = os.path.join(os.path.dirname(__file__), ".sis3d_achievements")
            if os.path.exists(path):
                with open(path) as f:
                    return set(f.read().strip().split(","))
        except Exception:
            pass
        return set()

    def _save_achievements(self) -> None:
        """Persist unlocked achievements."""
        try:
            path = os.path.join(os.path.dirname(__file__), ".sis3d_achievements")
            with open(path, "w") as f:
                f.write(",".join(self._unlocked_achievements))
        except Exception:
            pass

    def _unlock_achievement(self, key: str) -> None:
        """Unlock an achievement if not already unlocked."""
        if key in self._unlocked_achievements:
            return
        if key not in ACHIEVEMENTS:
            return
        self._unlocked_achievements.add(key)
        self._save_achievements()
        name, desc = ACHIEVEMENTS[key]
        self._ach_popup_queue.append((name, desc))
        if self._sfx_achieve:
            self._sfx_achieve.play()

    def _calculate_style_rank(self) -> Tuple[str, int, str]:
        """Calculate floor performance rank. Returns (rank_letter, bonus_score, subtitle)."""
        floor_time = time.time() - self._floor_start_time
        # Base score from floor performance
        perf_score = self.score // max(1, self.level)
        time_factor = max(0.0, 1.0 - floor_time / 180.0)
        stun_factor = min(1.0, self._floor_stuns * 0.15)
        no_damage_bonus = 400 if not self._floor_took_damage else 0
        total_perf = perf_score + int(time_factor * 500) + int(stun_factor * 200) + no_damage_bonus

        for rank, threshold, bonus_pct, subtitle in STYLE_RANKS:
            if total_perf >= threshold:
                bonus = int(self.score * bonus_pct)
                return rank, bonus, subtitle
        return "D", 0, "Keep trying"

    @staticmethod
    def _tw(tx: int, ty: int) -> Tuple[float, float]:
        return tx * TILE, ty * TILE

    @staticmethod
    def _wt(wx: float, wy: float) -> Tuple[int, int]:
        return int(round(wx / TILE)), int(round(wy / TILE))

    def _blocked(self, tx: int, ty: int) -> bool:
        return (tx < 0 or ty < 0 or tx >= WORLD_W or ty >= WORLD_H
                or (tx, ty) in self.walls)

    def _blocked_for_enemy(self, tx: int, ty: int) -> bool:
        """Enemies cannot walk through walls OR closets."""
        return (self._blocked(tx, ty) or (tx, ty) in self.closets)

    def _blocked_world(self, wx: float, wy: float) -> bool:
        return self._blocked(*self._wt(wx, wy))

    def _bfs(self, origin: Tuple[int, int]) -> Set[Tuple[int, int]]:
        if self._blocked(*origin):
            return set()
        seen = {origin}
        q = deque([origin])
        while q:
            cx, cy = q.popleft()
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                n = (cx + dx, cy + dy)
                if n in seen or self._blocked(*n):
                    continue
                seen.add(n)
                q.append(n)
        return seen

    def _path(self, start: Tuple[int, int], goal: Tuple[int, int]) -> List[Tuple[int, int]]:
        if start == goal:
            return [start]
        parent: Dict[Tuple[int, int], Optional[Tuple[int, int]]] = {start: None}
        q = deque([start])
        while q:
            cx, cy = q.popleft()
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                n = (cx + dx, cy + dy)
                if n in parent or self._blocked(*n):
                    continue
                parent[n] = (cx, cy)
                if n == goal:
                    q.clear()
                    break
                q.append(n)
        if goal not in parent:
            return [start]
        out: List[Tuple[int, int]] = []
        cur: Optional[Tuple[int, int]] = goal
        while cur is not None:
            out.append(cur)
            cur = parent[cur]
        out.reverse()
        return out

    def _enemy_path(self, start: Tuple[int, int], goal: Tuple[int, int]) -> List[Tuple[int, int]]:
        """Pathfinding for enemies — avoids walls AND closets."""
        if start == goal:
            return [start]
        parent: Dict[Tuple[int, int], Optional[Tuple[int, int]]] = {start: None}
        q = deque([start])
        while q:
            cx, cy = q.popleft()
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                n = (cx + dx, cy + dy)
                if n in parent or self._blocked_for_enemy(*n):
                    continue
                parent[n] = (cx, cy)
                if n == goal:
                    q.clear()
                    break
                q.append(n)
        if goal not in parent:
            return [start]
        out: List[Tuple[int, int]] = []
        cur: Optional[Tuple[int, int]] = goal
        while cur is not None:
            out.append(cur)
            cur = parent[cur]
        out.reverse()
        return out

    def _fwd(self) -> Tuple[float, float]:
        r = math.radians(self.yaw)
        return math.sin(r), math.cos(r)

    def _has_los(self, a: Tuple[int, int], b: Tuple[int, int]) -> bool:
        """Line-of-sight check through walls (tile-by-tile raycast)."""
        dx, dy = b[0] - a[0], b[1] - a[1]
        d = math.hypot(dx, dy)
        if d < 1e-6:
            return True
        steps = max(1, int(d / 0.35))
        for i in range(1, steps):
            t = i / steps
            tx = int(round(a[0] + dx * t))
            ty = int(round(a[1] + dy * t))
            if self._blocked(tx, ty):
                return False
        return True

    def _has_los_world(self, ax: float, ay: float, bx: float, by: float) -> bool:
        """World-coordinate LOS check (finer resolution)."""
        ddx, ddy = bx - ax, by - ay
        d = math.hypot(ddx, ddy)
        if d < 0.1:
            return True
        step = 0.5
        n = max(1, int(d / step))
        for i in range(1, n):
            t = i / n
            wx = ax + ddx * t
            wy = ay + ddy * t
            if self._blocked_world(wx, wy):
                return False
        return True

    def _trigger_shake(self, intensity: float, duration: float) -> None:
        self._shake_intensity = max(self._shake_intensity, intensity)
        self._shake_timer = max(self._shake_timer, duration)

    # ── blink detector integration ───────────────────────────────────

    def _on_toggle_camera(self) -> None:
        if self.state != "title":
            return
        if self._blink_cam_on:
            self._destroy_blink_detector()
        else:
            self._create_blink_detector()
        self._show_title()

    def _create_blink_detector(self) -> None:
        try:
            from blink_detector import BlinkDetector
            self._blink_detector = BlinkDetector(camera_index=0)
            self._blink_cam_on = True
            self._blink_debounce_state = "open"
            self._blink_debounce_ts = time.time() * 1000
        except Exception as e:
            self.notice, self.notice_timer = f"Camera failed: {e}", 2.0
            self._blink_cam_on = False

    def _destroy_blink_detector(self) -> None:
        if self._blink_detector:
            try:
                self._blink_detector.release()
            except Exception:
                pass
            self._blink_detector = None
        self._blink_cam_on = False
        self._calibrating = False

    def _on_calibrate(self) -> None:
        if self.state != "title":
            return
        if not self._blink_cam_on:
            self.notice, self.notice_timer = "Enable camera first (C)", 1.5
            return
        if not self._calibrating:
            self._calibrating = True
            self._cal_phase = "open"
            self._cal_open_samples = []
            self._cal_closed_samples = []
            self._cal_start_ms = time.time() * 1000
            self.notice, self.notice_timer = "Keep eyes OPEN...", 2.0
            if self._sfx_beep_hi:
                self._sfx_beep_hi.play()

    def _update_calibration(self) -> None:
        if not self._calibrating or not self._blink_detector:
            return
        try:
            state = self._blink_detector.read()
        except Exception:
            return
        now = time.time() * 1000
        elapsed = now - self._cal_start_ms

        if self._cal_phase == "open":
            self._cal_open_samples.append(state.ear)
            self.hud.set_calibration_text(
                f"Keep eyes OPEN... {max(0, CALIBRATION_PHASE_MS - elapsed):.0f}ms")
            if elapsed >= CALIBRATION_PHASE_MS:
                self._cal_phase = "closed"
                self._cal_start_ms = now
                self.notice, self.notice_timer = "Now CLOSE your eyes...", 2.0
                if self._sfx_beep_lo:
                    self._sfx_beep_lo.play()
        elif self._cal_phase == "closed":
            self._cal_closed_samples.append(state.ear)
            self.hud.set_calibration_text(
                f"Keep eyes CLOSED... {max(0, CALIBRATION_PHASE_MS - elapsed):.0f}ms")
            if elapsed >= CALIBRATION_PHASE_MS:
                self._finish_calibration()

    def _finish_calibration(self) -> None:
        if self._cal_open_samples and self._cal_closed_samples:
            avg_open = sum(self._cal_open_samples) / len(self._cal_open_samples)
            avg_closed = sum(self._cal_closed_samples) / len(self._cal_closed_samples)
            new_thresh = (avg_open + avg_closed) / 2.0
            if self._blink_detector:
                self._blink_detector.closed_threshold = new_thresh
            self.notice, self.notice_timer = (
                f"Calibrated! Threshold={new_thresh:.3f}", 2.5)
            if self._sfx_beep_hi:
                self._sfx_beep_hi.play()
        self._calibrating = False
        self._cal_phase = ""
        self.hud.set_calibration_text("")

    def _update_blink_state(self) -> bool:
        """Read blink detector with debounce, return True if eyes should be closed."""
        if not self._blink_detector:
            return False
        try:
            state = self._blink_detector.read()
        except Exception:
            return False
        if state.confidence < EYE_CONFIDENCE_MIN:
            return self._raw_eye_closed  # keep previous state

        raw_closed = state.eyes_closed
        now = time.time() * 1000

        # Debounce state machine to filter natural blinks
        if self._blink_debounce_state == "open":
            if raw_closed:
                self._blink_debounce_state = "closing"
                self._blink_debounce_ts = now
            self._raw_eye_closed = False
        elif self._blink_debounce_state == "closing":
            if not raw_closed:
                # Brief blink, ignore
                self._blink_debounce_state = "open"
                self._raw_eye_closed = False
            elif now - self._blink_debounce_ts >= self._blink_hold_ms * 0.85:
                self._blink_debounce_state = "closed"
                self._raw_eye_closed = True
        elif self._blink_debounce_state == "closed":
            if not raw_closed:
                self._blink_debounce_state = "opening"
                self._blink_debounce_ts = now
            self._raw_eye_closed = True
        elif self._blink_debounce_state == "opening":
            if raw_closed:
                self._blink_debounce_state = "closed"
                self._raw_eye_closed = True
            elif now - self._blink_debounce_ts >= self._blink_hold_ms * 0.65:
                self._blink_debounce_state = "open"
                self._raw_eye_closed = False

        return self._raw_eye_closed

    # ── title / input callbacks ──────────────────────────────────────

    def _show_title(self) -> None:
        cam_status = ""
        if self._blink_cam_on:
            cam_status = "Camera: ON"
            if self._calibrating:
                cam_status += " [Calibrating...]"
        else:
            cam_status = "Camera: OFF"
        hs = f"  |  High Score: {self._high_score}" if self._high_score > 0 else ""
        self.hud.show_title(self.diff_names[self.diff_idx],
                            self.mut_names[self.mut_idx],
                            cam_status + hs,
                            admin_mode=self._admin_mode)

    def _toggle_admin(self) -> None:
        """A key: toggle admin mode from title screen."""
        if self.state == "title":
            self._admin_mode = not self._admin_mode
            self._show_title()

    def _admin_skip_floor(self) -> None:
        """] key: skip to next floor in admin mode."""
        if not self._admin_mode:
            return
        if self.state != "playing":
            return
        # Award completion bonus
        time_bonus = int(self.time_left * 3) + 100
        self.score += time_bonus
        floor_time = time.time() - self._floor_start_time
        stats_msg = (f"Floor {self.level} Skipped (Admin)\n"
                     f"Time: {floor_time:.1f}s  |  Bonus: +{time_bonus}")
        if self.level >= self.total_floors:
            self.state = "win"
            self._save_high_score()
            self.hud.show_overlay("YOU ESCAPED",
                                  f"Final Score: {self.score}  |  High Score: {self._high_score}\n"
                                  f"{stats_msg}\n\n"
                                  "ENTER to return  |  R to restart")
            return
        self.level += 1
        self.runes_held = 0
        self.runes_placed = 0
        self._floor_stuns = 0
        self._floor_items_used = 0
        self._floor_start_time = time.time()
        self._enemy_footprints.clear()
        self._sound_rings.clear()
        self.notice, self.notice_timer = stats_msg, 2.5
        self._show_perk_selection()

    def _on_key1(self) -> None:
        if self._perk_selection_active:
            self._select_perk(0); return
        if self.state == "title":
            self.diff_idx = 0; self._show_title()
        elif self.state in ("playing", "tutorial"):
            self.active_slot = 0

    def _on_key2(self) -> None:
        if self._perk_selection_active:
            self._select_perk(1); return
        if self.state == "title":
            self.diff_idx = 1; self._show_title()
        elif self.state in ("playing", "tutorial"):
            self.active_slot = 1

    def _on_key3(self) -> None:
        if self._perk_selection_active:
            self._select_perk(2); return
        if self.state == "title":
            self.diff_idx = 2; self._show_title()
        elif self.state in ("playing", "tutorial"):
            self.active_slot = 2

    def _cycle_mut(self) -> None:
        if self.state == "title":
            self.mut_idx = (self.mut_idx + 1) % len(self.mut_names)
            self._show_title()

    def _on_howto(self) -> None:
        """H key: show how-to page from title screen."""
        if self.state == "title":
            self.state = "howto"
            self.hud.show_howto()

    def _on_enter(self) -> None:
        if self._perk_selection_active:
            self._skip_perk(); return
        if self.state == "howto":
            self.state = "title"
            self._show_title()
        elif self.state == "title":
            self._start_tutorials()
        elif self.state == "tutorial":
            pt = self._wt(self.px, self.py)
            if self.tutorial_goal and pt == self.tutorial_goal:
                self._advance_tutorial()
        elif self.state in ("gameover", "win"):
            self.state = "title"
            self._death_cam_active = False
            self.camera_lens.setFov(80)
            self._clear_world()
            self._show_title()

    def _on_skip(self) -> None:
        if self.state == "howto":
            self.state = "title"
            self._show_title()
        elif self.state == "title":
            self._start_run()
        elif self.state == "tutorial":
            self._start_run()
        elif self.state in ("gameover", "win"):
            self.state = "title"
            self._death_cam_active = False
            self.camera_lens.setFov(80)
            self._clear_world()
            self._show_title()

    def _on_restart(self) -> None:
        if self.state in ("playing", "paused", "gameover", "win"):
            self._death_cam_active = False
            self.camera_lens.setFov(80)
            self._start_run()

    # ── tutorials ────────────────────────────────────────────────────

    def _start_tutorials(self) -> None:
        self.tutorial_step = 0
        self._build_tutorial(0)

    def _build_tutorial(self, step: int) -> None:
        tut = TUTORIALS[step]
        grid = tut["grid"]
        h = len(grid)
        w = max(len(row) for row in grid)

        # Clear world BEFORE resetting enemies so indicators get removed
        self._clear_world()

        self.grid = [["#"] * w for _ in range(h)]
        self.walkable = set()
        self.walls = set()
        self.closets = set()
        self.locked_doors = set()
        self.rocks_world = set()
        self.runes_world = set()
        self.pedestals = {}
        self.runes_held = 0
        self.runes_placed = 0
        self.runes_req = 0
        self.medkits = set()
        self.bottles_world = set()
        self.scrap_world = set()
        self.chem_world = set()
        self.decor_types = {}
        self.explored = set()
        self.enemies = []
        self.tutorial_goal = None

        start = (1, 1)
        enemy_tiles = []

        for ty in range(h):
            for tx in range(len(grid[ty])):
                ch = grid[ty][tx]
                if ch == "#":
                    self.walls.add((tx, ty))
                    self.grid[ty][tx] = "#"
                else:
                    self.walkable.add((tx, ty))
                    self.grid[ty][tx] = "."
                    if ch == "S":
                        start = (tx, ty)
                    elif ch == "G":
                        self.tutorial_goal = (tx, ty)
                    elif ch == "E":
                        enemy_tiles.append((tx, ty))
                    elif ch == "C":
                        self.closets.add((tx, ty))
                    elif ch == "R":
                        self.rocks_world.add((tx, ty))
                    elif ch == "U":
                        self.runes_world.add((tx, ty))
                        self.runes_req = 1
                    elif ch == "P":
                        self.pedestals[(tx, ty)] = False

        global WORLD_W, WORLD_H
        WORLD_W = w
        WORLD_H = h

        self.start_tile = start
        self.exit_tile = self.tutorial_goal or (w - 2, h - 2)
        sx, sy = self._tw(*start)
        self.px, self.py = sx, sy
        self.yaw = 0.0
        self.pitch = 0.0
        self.eyes_closed = False
        self.hidden = False
        self.hide_tile = None
        self.hide_return_pos = None
        self._walk_dist = 0.0
        self._last_step_count = 0
        self.rocks = 0
        self.hunt_grace = 3.0
        self.time_left = 999.0
        self.lives = 99
        self._danger_level = 0.0

        self.state = "tutorial"
        self._render_world()

        for tile in enemy_tiles:
            wx, wy = self._tw(*tile)
            node = self._place_enemy_mesh(self._enemy_mesh, wx, wy)
            patrol = self._make_patrol(tile)
            self.enemies.append(Enemy(node=node, tile=tile, patrol=patrol,
                                      wx=wx, wy=wy))

        self.hud.show_hud()
        self.hud.hide_overlay()
        self.hud.show_tutorial(tut["title"], tut["hint"])
        self.notice, self.notice_timer = "", 0

    def _advance_tutorial(self) -> None:
        self.tutorial_step += 1
        if self.tutorial_step >= len(TUTORIALS):
            self.hud.hide_tutorial()
            self._start_run()
        else:
            self._build_tutorial(self.tutorial_step)

    # ── run start ────────────────────────────────────────────────────

    def _start_run(self) -> None:
        global WORLD_W, WORLD_H
        WORLD_W = 34
        WORLD_H = 24

        cfg = self._diff()
        self.state = "playing"
        self.level = 1
        self.lives = int(cfg["lives"])
        self.score = 0
        self.rocks = 3
        self.bottles = 1
        self.noisemakers = 0
        self.scrap = 0
        self.chem = 0
        self.lockpick_count = 0
        self.active_slot = 0
        self.runes_held = 0
        self.runes_placed = 0
        self.hidden = False
        self.hide_tile = None
        self.hide_return_pos = None
        self.inv_open = False
        self.craft_open = False
        self.recipe_idx = 0
        self.yaw = 0.0
        self.pitch = 0.0
        self._walk_dist = 0.0
        self._last_step_count = 0
        self.explored = set()
        self._danger_level = 0.0
        self._shake_intensity = 0.0
        self._shake_timer = 0.0
        self.stamina = 1.0
        self._sprinting = False
        self._combo_mul = 1.0
        self._combo_timer = 0.0
        self._fear_level = 0.0
        self._peeking = False
        self._adrenal_timer = 0.0
        self._floor_stuns = 0
        self._floor_start_time = time.time()
        self._floor_items_used = 0
        self._enemy_footprints = []
        self._sound_rings = []
        # Ultimate upgrade resets
        self._active_perks = []
        self._perk_selection_active = False
        self._perk_speed_bonus = 0.0
        self._perk_stamina_bonus = 0.0
        self._perk_stun_bonus = 0.0
        self._perk_vision_bonus = 0
        self._perk_stealth_mul = 1.0
        self._total_stuns = 0
        self._total_lore_read = 0
        self._floor_took_damage = False
        self._boss_enemy = None
        self._trap_damage_cd = 0.0
        self._flashback_timer = 0.0
        self._flashback_active = False
        self._rank_display_timer = 0.0
        self._pending_rank = None
        self._intro_active = False
        self._weather_type = random.choice(WEATHER_TYPES)
        self.notice, self.notice_timer = "Hold SPACE to close eyes and move", 3.0
        self.hunt_grace = 3.0
        self._build_level()
        self.hud.show_hud()
        self.hud.set_admin_badge(self._admin_mode)
        self.hud.hide_overlay()
        self.hud.hide_tutorial()

    # ── perk system ──────────────────────────────────────────────────

    def _show_perk_selection(self) -> None:
        """Show perk selection panel between floors."""
        available = [p for p in PERK_POOL if p[2] not in self._active_perks]
        if len(available) < 3:
            self._continue_after_perk()
            return
        random.shuffle(available)
        self._perk_choices = available[:3]
        choices = [(p[0], p[1]) for p in self._perk_choices]
        self._perk_selection_active = True
        self.hud.show_perk_selection(choices)

    def _select_perk(self, index: int) -> None:
        """Player chose a perk."""
        if not self._perk_selection_active or index >= len(self._perk_choices):
            return
        name, desc, key = self._perk_choices[index]
        self._active_perks.append(key)
        self._apply_perk(key)
        self.notice, self.notice_timer = f"Perk: {name}", 2.5
        self.hud.highlight_perk(index)
        # Check achievement
        if len(self._active_perks) >= 3:
            self._unlock_achievement("perk_master")
        self._perk_selection_active = False
        self.hud.hide_perk_selection()
        self._continue_after_perk()

    def _skip_perk(self) -> None:
        """Skip perk selection."""
        self._perk_selection_active = False
        self.hud.hide_perk_selection()
        self._continue_after_perk()

    def _continue_after_perk(self) -> None:
        """Continue to next floor after perk selection."""
        self._build_level()
        # Start cinematic intro
        self._start_floor_intro()

    def _apply_perk(self, key: str) -> None:
        """Apply perk effect."""
        if key == "speed":
            self._perk_speed_bonus += 0.15
        elif key == "stamina":
            self._perk_stamina_bonus += 0.40
        elif key == "stun_dur":
            self._perk_stun_bonus += 0.50
        elif key == "vision":
            self._perk_vision_bonus += 3
        elif key == "inventory":
            self.rocks += 2
        elif key == "lockpick":
            pass  # handled in lockpick logic
        elif key == "life":
            self.lives += 1
        elif key == "stealth":
            self._perk_stealth_mul *= 0.70
        elif key == "scavenger":
            pass  # handled in pickup logic
        elif key == "sprint_eff":
            pass  # handled in sprint logic

    # ── cinematic floor intro ────────────────────────────────────────

    def _start_floor_intro(self) -> None:
        """Start cinematic camera sweep of the new floor."""
        if self.state != "playing":
            return
        # Pick 3-4 interesting points to sweep through
        points = []
        for t in list(self.runes_world)[:2]:
            points.append(self._tw(*t))
        points.append(self._tw(*self.exit_tile))
        if points:
            self._intro_active = True
            self._intro_timer = 0.0
            self._intro_points = points
            self._intro_saved_pos = (self.px, self.py)

    # ── level generation ─────────────────────────────────────────────

    def _build_level(self) -> None:
        cfg = self._diff()
        mut = self._mut()

        self.grid = [["#"] * WORLD_W for _ in range(WORLD_H)]
        rooms: List[Tuple[int, int, int, int]] = []

        for _ in range(150):
            rw = random.randint(4, 8)
            rh = random.randint(3, 6)
            rx = random.randint(1, WORLD_W - rw - 2)
            ry = random.randint(1, WORLD_H - rh - 2)
            if any(rx < ox + ow + 1 and rx + rw + 1 > ox
                   and ry < oy + oh + 1 and ry + rh + 1 > oy
                   for ox, oy, ow, oh in rooms):
                continue
            rooms.append((rx, ry, rw, rh))
            for y in range(ry, ry + rh):
                for x in range(rx, rx + rw):
                    self.grid[y][x] = "."
            if len(rooms) >= 10 + self.level:
                break

        centres = [(x + w // 2, y + h // 2) for x, y, w, h in rooms]
        for i in range(1, len(centres)):
            x1, y1 = centres[i - 1]
            x2, y2 = centres[i]
            if random.random() < 0.5:
                for x in range(min(x1, x2), max(x1, x2) + 1):
                    self.grid[y1][x] = "."
                for y in range(min(y1, y2), max(y1, y2) + 1):
                    self.grid[y][x2] = "."
            else:
                for y in range(min(y1, y2), max(y1, y2) + 1):
                    self.grid[y][x1] = "."
                for x in range(min(x1, x2), max(x1, x2) + 1):
                    self.grid[y2][x] = "."

        extra = (WORLD_W * WORLD_H) // 72
        for _ in range(extra):
            tx = random.randint(2, WORLD_W - 3)
            ty = random.randint(2, WORLD_H - 3)
            if self.grid[ty][tx] != "#":
                continue
            adj_floor = sum(1 for d2x, d2y in ((1, 0), (-1, 0), (0, 1), (0, -1))
                           if 0 <= tx + d2x < WORLD_W and 0 <= ty + d2y < WORLD_H
                           and self.grid[ty + d2y][tx + d2x] == ".")
            if adj_floor >= 2:
                self.grid[ty][tx] = "."

        for x in range(WORLD_W):
            self.grid[0][x] = "#"
            self.grid[WORLD_H - 1][x] = "#"
        for y in range(WORLD_H):
            self.grid[y][0] = "#"
            self.grid[y][WORLD_W - 1] = "#"

        self.walkable = {(x, y) for y in range(WORLD_H) for x in range(WORLD_W)
                         if self.grid[y][x] == "."}
        self.walls = {(x, y) for y in range(WORLD_H) for x in range(WORLD_W)
                      if self.grid[y][x] == "#"}

        self.start_tile = centres[0] if centres else (2, 2)
        reachable = self._bfs(self.start_tile)
        if len(reachable) < 80:
            self._build_level()
            return

        self.exit_tile = max(reachable,
                             key=lambda t: abs(t[0] - self.start_tile[0]) + abs(t[1] - self.start_tile[1]))

        blocked_tiles = {self.start_tile, self.exit_tile}
        pool = [t for t in reachable if t not in blocked_tiles]
        random.shuffle(pool)
        idx = 0

        self.runes_req = int(cfg["runes_required"])
        self.runes_held = 0
        self.runes_placed = 0
        self.runes_world = set(pool[idx:idx + self.runes_req]); idx += self.runes_req
        self.pedestals = {}
        for t in pool[idx:idx + self.runes_req]:
            self.pedestals[t] = False
        idx += self.runes_req

        n_closets = min(6, 2 + self.level)
        self.closets = set(pool[idx:idx + n_closets]); idx += n_closets

        n_med = min(3, 1 + self.level // 2)
        self.medkits = set(pool[idx:idx + n_med]); idx += n_med

        rb = int(mut["resource_bonus"])
        n_rocks = max(2, min(10, 4 + self.level + rb))
        self.rocks_world = set(pool[idx:idx + n_rocks]); idx += n_rocks
        bc = max(0, min(5, 1 + rb))
        sc = max(0, min(8, 2 + self.level // 2 + rb))
        cc = max(0, min(5, 1 + self.level // 3 + rb))
        self.bottles_world = set(pool[idx:idx + bc]); idx += bc
        self.scrap_world = set(pool[idx:idx + sc]); idx += sc
        self.chem_world = set(pool[idx:idx + cc]); idx += cc

        self.locked_doors = set()
        for t in pool[idx:idx + min(4, len(pool) - idx)]:
            if t in self.runes_world or t in self.closets or t in self.pedestals:
                continue
            self.locked_doors.add(t)
            self.walls.add(t)
            self.walkable.discard(t)
        idx += 4

        self.decor_types.clear()
        for rx, ry, rw, rh in rooms:
            interior = [(x, y) for x in range(rx + 1, rx + rw - 1)
                        for y in range(ry + 1, ry + rh - 1)
                        if (x, y) in self.walkable
                        and (x, y) not in self.closets
                        and (x, y) not in self.runes_world
                        and (x, y) not in self.pedestals
                        and (x, y) not in self.medkits
                        and (x, y) not in self.rocks_world
                        and (x, y) != self.start_tile
                        and (x, y) != self.exit_tile]
            random.shuffle(interior)
            n_decor = min(len(interior) // 3, random.randint(1, 3))
            for dt in interior[:n_decor]:
                self.decor_types[dt] = random.choice(["table", "cabinet"])

        sx, sy = self._tw(*self.start_tile)
        self.px, self.py = sx, sy
        self.explored = set()
        self.time_left = max(70.0, float(cfg["time_base"]) * float(mut["time_mul"]) - self.level * 10)

        # ── Ultimate Upgrade: Level Generation ───────────────────────

        # 8. Special room types — tag rooms
        self._room_types.clear()
        room_type_options = ["library", "crypt", "shrine", "armory"]
        for ri, (rx, ry, rw, rh) in enumerate(rooms):
            if random.random() < 0.35 and ri > 0:  # ~35% chance, not first room
                self._room_types[ri] = random.choice(room_type_options)

        # 1. Trap System — place pressure plate traps
        self._traps.clear()
        trap_candidates = [t for t in self.walkable
                           if t not in self.runes_world and t not in self.closets
                           and t != self.start_tile and t not in self.pedestals
                           and t not in self.decor_types and t != self.exit_tile
                           and t not in self.medkits and t not in self.rocks_world]
        random.shuffle(trap_candidates)
        n_traps = min(3 + self.level, len(trap_candidates), 8)
        for t in trap_candidates[:n_traps]:
            self._traps.append({
                "tile": t, "node": None, "armed": True,
                "cooldown": 0.0, "spike_timer": 0.0,
            })

        # 11. Secret Passages — cracked walls
        self._cracked_walls.clear()
        self._crack_wall_nodes.clear()
        for wy_s in range(2, WORLD_H - 2):
            for wx_s in range(2, WORLD_W - 2):
                if (wx_s, wy_s) not in self.walls:
                    continue
                if (wx_s, wy_s) in self.locked_doors:
                    continue
                # Must have walkable on both sides (horizontal or vertical)
                h_pass = ((wx_s - 1, wy_s) in self.walkable and
                          (wx_s + 1, wy_s) in self.walkable)
                v_pass = ((wx_s, wy_s - 1) in self.walkable and
                          (wx_s, wy_s + 1) in self.walkable)
                if (h_pass or v_pass) and random.random() < SECRET_WALL_CHANCE:
                    self._cracked_walls.add((wx_s, wy_s))

        # 13. Weather — set per-floor weather
        self._weather_type = random.choice(WEATHER_TYPES)
        self._floor_took_damage = False

        self._render_world()

    # ── world rendering ──────────────────────────────────────────────

    def _clear_world(self) -> None:
        for n in self.world_nodes:
            n.removeNode()
        self.world_nodes.clear()
        self.item_nodes.clear()
        for e in self.enemies:
            e.node.removeNode()
            if e.indicator_node:
                e.indicator_node.removeNode()
        self.enemies.clear()
        for t in self.thrown:
            t.node.removeNode()
        self.thrown.clear()
        for dn, _, _, _ in self._dust_nodes:
            dn.removeNode()
        self._dust_nodes.clear()
        # Clean up dynamic effect nodes
        self._lantern_glow_nodes.clear()
        for bp in self._burst_particles:
            bp[0].removeNode()
        self._burst_particles.clear()
        for fd in self._foot_dust:
            fd[0].removeNode()
        self._foot_dust.clear()
        for fw in self._fog_wisps:
            fw[0].removeNode()
        self._fog_wisps.clear()
        for ea in self._exit_aura_nodes:
            ea.removeNode()
        self._exit_aura_nodes.clear()
        for ra, _ in self._rune_aura_nodes:
            ra.removeNode()
        self._rune_aura_nodes.clear()
        self._closet_nodes.clear()
        self._closet_alpha = 1.0
        # Clean up advanced feature nodes
        for gn, _ in self._eye_glow_nodes:
            gn.removeNode()
        self._eye_glow_nodes.clear()
        for sn, _ in self._silhouette_nodes:
            sn.removeNode()
        self._silhouette_nodes.clear()
        for ln in self._lore_nodes.values():
            ln.removeNode()
        self._lore_nodes.clear()
        self._lore_tiles.clear()
        for bn in self._breadcrumb_nodes:
            bn.removeNode()
        self._breadcrumb_nodes.clear()
        self._breadcrumb_timer = 0.0
        self._frost_alpha = 0.0
        self._damage_flash = 0.0
        # Reset jumpscare state on world clear
        self._jumpscare_timer = 0.0
        if self._jumpscare_node:
            self._jumpscare_node.removeNode()
            self._jumpscare_node = None
        for popup in self._score_popups:
            popup[0].removeNode()
        self._score_popups.clear()
        # Clean up ultimate upgrade nodes
        for trap in self._traps:
            if trap.get("node") and not trap["node"].isEmpty():
                trap["node"].removeNode()
        self._traps.clear()
        for cr in self._creatures:
            if cr.get("node") and not cr["node"].isEmpty():
                cr["node"].removeNode()
        self._creatures.clear()
        for wr in self._world_sound_rings:
            if wr[0] and not wr[0].isEmpty():
                wr[0].removeNode()
        self._world_sound_rings.clear()
        for cwn in self._crack_wall_nodes.values():
            cwn.removeNode()
        self._crack_wall_nodes.clear()
        self._cracked_walls.clear()
        self._wall_torch_nodes.clear()
        for wp in self._weather_particles:
            if wp[0] and not wp[0].isEmpty():
                wp[0].removeNode()
        self._weather_particles.clear()
        self._boss_enemy = None
        # Clean up quality polish nodes
        for pn in self._pillar_nodes:
            pn.removeNode()
        self._pillar_nodes.clear()
        for cw in self._cobweb_nodes:
            cw.removeNode()
        self._cobweb_nodes.clear()
        for dn in self._debris_nodes_polish:
            dn.removeNode()
        self._debris_nodes_polish.clear()
        if self._archway_node and not self._archway_node.isEmpty():
            self._archway_node.removeNode()
        self._archway_node = None
        for df in self._doorframe_nodes:
            df.removeNode()
        self._doorframe_nodes.clear()
        for ll in self._lantern_lights:
            self.render.clearLight(ll)
            ll.removeNode()
        self._lantern_lights.clear()
        if self._ambient_light_np:
            self.render.clearLight(self._ambient_light_np)
            self._ambient_light_np.removeNode()
            self._ambient_light_np = None
        for fc in self._floor_crack_nodes:
            fc.removeNode()
        self._floor_crack_nodes.clear()
        for cs in self._ceil_stain_nodes:
            cs.removeNode()
        self._ceil_stain_nodes.clear()
        for wb in self._wall_brace_nodes:
            wb.removeNode()
        self._wall_brace_nodes.clear()

    def _box(self, x: float, y: float, z: float,
             sx: float, sy: float, sz: float,
             rgb: Tuple[float, float, float]) -> NodePath:
        n = self._cube.copyTo(self.world_root)
        n.setPos(x, y, z)
        n.setScale(sx, sy, sz)
        n.setColor(*rgb, 1.0)
        n.setTwoSided(True)
        n.setTextureOff(1)
        n.setLightOff(1)
        self.world_nodes.append(n)
        return n

    def _place_mesh(self, mesh: NodePath, x: float, y: float, z: float,
                    scale: float, rgb: Tuple[float, float, float],
                    h: float = 0.0) -> NodePath:
        n = mesh.copyTo(self.world_root)
        n.setPos(x, y, z)
        n.setScale(scale)
        n.setH(h)
        n.setColor(*rgb, 1.0)
        n.setTwoSided(True)
        n.setTextureOff(1)
        n.setLightOff(1)
        self.world_nodes.append(n)
        return n

    def _place_enemy_mesh(self, mesh: NodePath, x: float, y: float,
                          h: float = 0.0) -> NodePath:
        """Place multi-part enemy model — preserves sub-mesh colors."""
        n = mesh.copyTo(self.world_root)
        n.setPos(x, y, 0)
        n.setScale(1.0)
        n.setH(h)
        self.world_nodes.append(n)
        return n

    def _place_colored_mesh(self, mesh: NodePath, x: float, y: float,
                            z: float, scale: float,
                            h: float = 0.0) -> NodePath:
        """Place multi-colored mesh — preserves sub-mesh colors."""
        n = mesh.copyTo(self.world_root)
        n.setPos(x, y, z)
        n.setScale(scale)
        n.setH(h)
        self.world_nodes.append(n)
        return n

    def _render_world(self) -> None:
        self._clear_world()

        T = TILE
        HT = T / 2.0
        WH = WALL_HEIGHT
        cm = CardMaker("t")

        floor_parent = self.world_root.attachNewNode("floors")
        ceil_parent = self.world_root.attachNewNode("ceilings")
        wall_parent = self.world_root.attachNewNode("walls")
        self.world_nodes.extend([floor_parent, ceil_parent, wall_parent])

        cm.setFrame(-HT, HT, -HT, HT)
        rng_floor = random.Random(self.level * 7919)
        for ty in range(WORLD_H):
            for tx in range(WORLD_W):
                if (tx, ty) not in self.walkable:
                    continue
                wx, wy = tx * T, ty * T
                fr = FLOOR_RGB_A if (tx + ty) % 2 == 0 else FLOOR_RGB_B
                # Quality: subtle per-tile shade variation
                fv = rng_floor.uniform(-0.015, 0.015)
                fr = (fr[0] + fv, fr[1] + fv, fr[2] + fv)
                f = floor_parent.attachNewNode(cm.generate())
                f.setPos(wx, wy, FLOOR_Z)
                f.setP(-90)
                f.setColor(*fr, 1)
                c = ceil_parent.attachNewNode(cm.generate())
                c.setPos(wx, wy, CEILING_Z)
                c.setP(-90)
                c.setColor(*CEIL_RGB, 1)
                # Quality: ceiling water stain patches (~10% of tiles)
                if rng_floor.random() < 0.10:
                    stain = self._cube.copyTo(self.world_root)
                    ssz = rng_floor.uniform(0.15, 0.45)
                    stain.setPos(wx + rng_floor.uniform(-0.3, 0.3),
                                 wy + rng_floor.uniform(-0.3, 0.3),
                                 CEILING_Z - 0.01)
                    stain.setScale(ssz, ssz * rng_floor.uniform(0.6, 1.4), 0.005)
                    stain.setColor(0.18, 0.16, 0.14, 0.6)
                    stain.setTransparency(1)
                    stain.setTwoSided(True)
                    stain.setTextureOff(1)
                    stain.setLightOff(1)
                    self._ceil_stain_nodes.append(stain)
                    self.world_nodes.append(stain)
                # Quality: floor crack details (~8% of tiles)
                if rng_floor.random() < 0.08:
                    crack = self._cube.copyTo(self.world_root)
                    cr_len = rng_floor.uniform(0.2, 0.6)
                    crack.setPos(wx + rng_floor.uniform(-0.3, 0.3),
                                 wy + rng_floor.uniform(-0.3, 0.3),
                                 FLOOR_Z + 0.005)
                    crack.setScale(cr_len, 0.012, 0.003)
                    crack.setH(rng_floor.uniform(0, 180))
                    crack.setColor(0.08, 0.06, 0.04, 0.55)
                    crack.setTransparency(1)
                    crack.setTwoSided(True)
                    crack.setTextureOff(1)
                    crack.setLightOff(1)
                    self._floor_crack_nodes.append(crack)
                    self.world_nodes.append(crack)

        cm.setFrame(-HT, HT, 0, WH)
        rng_wall = random.Random(self.level * 3571)
        for ty in range(WORLD_H):
            for tx in range(WORLD_W):
                if (tx, ty) not in self.walkable:
                    continue
                wx, wy = tx * T, ty * T
                for dtx, dty, heading in [(1, 0, 90), (-1, 0, -90), (0, 1, 180), (0, -1, 0)]:
                    if self._blocked(tx + dtx, ty + dty):
                        w = wall_parent.attachNewNode(cm.generate())
                        w.setPos(wx + dtx * HT, wy + dty * HT, 0)
                        w.setH(heading)
                        # Quality: per-wall shade variation
                        wv = rng_wall.uniform(-0.018, 0.018)
                        w.setColor(WALL_RGB[0] + wv, WALL_RGB[1] + wv,
                                   WALL_RGB[2] + wv, 1)

        # wainscoting
        cm.setFrame(-HT, HT, 0, WH * 0.4)
        for ty in range(WORLD_H):
            for tx in range(WORLD_W):
                if (tx, ty) not in self.walkable:
                    continue
                wx, wy = tx * T, ty * T
                for dtx, dty, heading in [(1, 0, 90), (-1, 0, -90), (0, 1, 180), (0, -1, 0)]:
                    if self._blocked(tx + dtx, ty + dty):
                        p = wall_parent.attachNewNode(cm.generate())
                        p.setPos(wx + dtx * HT - dtx * 0.003,
                                 wy + dty * HT - dty * 0.003, 0)
                        p.setH(heading)
                        p.setColor(*WALL_PANEL_RGB, 1)

        # baseboards
        bb_h = 0.12
        cm.setFrame(-HT, HT, 0, bb_h)
        for ty in range(WORLD_H):
            for tx in range(WORLD_W):
                if (tx, ty) not in self.walkable:
                    continue
                wx, wy = tx * T, ty * T
                for dtx, dty, heading in [(1, 0, 90), (-1, 0, -90), (0, 1, 180), (0, -1, 0)]:
                    if self._blocked(tx + dtx, ty + dty):
                        b = wall_parent.attachNewNode(cm.generate())
                        b.setPos(wx + dtx * HT - dtx * 0.006,
                                 wy + dty * HT - dty * 0.006, 0)
                        b.setH(heading)
                        b.setColor(*BASEBOARD_RGB, 1)

        # crown moulding
        cm_h = 0.08
        cm.setFrame(-HT, HT, 0, cm_h)
        for ty in range(WORLD_H):
            for tx in range(WORLD_W):
                if (tx, ty) not in self.walkable:
                    continue
                wx, wy = tx * T, ty * T
                for dtx, dty, heading in [(1, 0, 90), (-1, 0, -90), (0, 1, 180), (0, -1, 0)]:
                    if self._blocked(tx + dtx, ty + dty):
                        m = wall_parent.attachNewNode(cm.generate())
                        m.setPos(wx + dtx * HT - dtx * 0.006,
                                 wy + dty * HT - dty * 0.006, WH - cm_h)
                        m.setH(heading)
                        m.setColor(*CROWN_RGB, 1)

        # dado rail (decorative strip between wainscoting and upper wall)
        dado_h = 0.05
        cm.setFrame(-HT, HT, 0, dado_h)
        for ty in range(WORLD_H):
            for tx in range(WORLD_W):
                if (tx, ty) not in self.walkable:
                    continue
                wx, wy = tx * T, ty * T
                for dtx, dty, heading in [(1, 0, 90), (-1, 0, -90), (0, 1, 180), (0, -1, 0)]:
                    if self._blocked(tx + dtx, ty + dty):
                        d = wall_parent.attachNewNode(cm.generate())
                        d.setPos(wx + dtx * HT - dtx * 0.004,
                                 wy + dty * HT - dty * 0.004, WH * 0.4)
                        d.setH(heading)
                        d.setColor(*DADO_RGB, 1)

        for grp in (floor_parent, ceil_parent, wall_parent):
            grp.setTwoSided(True)
            grp.setTextureOff(1)
            grp.setLightOff(1)
            grp.flattenStrong()

        # ceiling beams (cross beams every 3 tiles)
        for ty in range(WORLD_H):
            for tx in range(WORLD_W):
                if (tx, ty) not in self.walkable:
                    continue
                wx, wy = tx * T, ty * T
                if ty % 3 == 0:
                    self._box(wx, wy, CEILING_Z - 0.06, T * 0.48, 0.05, 0.06, BEAM_RGB)
                if tx % 3 == 0:
                    self._box(wx, wy, CEILING_Z - 0.06, 0.05, T * 0.48, 0.06, BEAM_RGB)

        # lanterns
        lantern_candidates = [(x, y) for (x, y) in self.walkable
                              if x % 3 == 1 and y % 3 == 1]
        random.shuffle(lantern_candidates)
        for lt in lantern_candidates[:len(lantern_candidates) // 2]:
            lx, ly = self._tw(*lt)
            self._place_mesh(self._lantern_mesh, lx, ly, CEILING_Z - 0.12,
                             1.0, LANTERN_CAGE_RGB)
            glow = self._box(lx, ly, CEILING_Z - 0.08, 0.055, 0.055, 0.06,
                             LANTERN_GLOW_RGB)
            self._lantern_glow_nodes.append(glow)

        # closets
        for t in self.closets:
            wx, wy = self._tw(*t)
            cn = self._place_mesh(self._closet_mesh, wx, wy, 0, 1.0,
                             (0.35, 0.28, 0.18), random.choice([0, 90, 180, 270]))
            self._closet_nodes.append(cn)

        # locked doors (lock texture on BOTH sides, orientation-aware)
        for t in self.locked_doors:
            tx, ty = t
            wx, wy = self._tw(*t)
            # Determine door orientation: check which adjacent tiles are walkable
            horiz = ((tx - 1, ty) in self.walkable or
                     (tx + 1, ty) in self.walkable)
            if horiz:
                # East-west passage: door thin in X, wide in Y
                self._box(wx, wy, WH * 0.5, 0.15, T * 0.48, WH, DOOR_RGB)
                # lock plate + keyhole on front side (negative X face)
                self._box(wx - 0.08, wy, WH * 0.42, 0.02, 0.065, 0.10, LOCK_RGB)
                self._box(wx - 0.085, wy, WH * 0.40, 0.02, 0.015, 0.028,
                          (0.10, 0.08, 0.06))
                # lock plate + keyhole on back side (positive X face)
                self._box(wx + 0.08, wy, WH * 0.42, 0.02, 0.065, 0.10, LOCK_RGB)
                self._box(wx + 0.085, wy, WH * 0.40, 0.02, 0.015, 0.028,
                          (0.10, 0.08, 0.06))
            else:
                # North-south passage: door thin in Y, wide in X
                self._box(wx, wy, WH * 0.5, T * 0.48, 0.15, WH, DOOR_RGB)
                # lock plate + keyhole on front side (negative Y face)
                self._box(wx, wy - 0.08, WH * 0.42, 0.065, 0.02, 0.10, LOCK_RGB)
                self._box(wx, wy - 0.085, WH * 0.40, 0.015, 0.02, 0.028,
                          (0.10, 0.08, 0.06))
                # lock plate + keyhole on back side (positive Y face)
                self._box(wx, wy + 0.08, WH * 0.42, 0.065, 0.02, 0.10, LOCK_RGB)
                self._box(wx, wy + 0.085, WH * 0.40, 0.015, 0.02, 0.028,
                          (0.10, 0.08, 0.06))

        # decor
        for t, kind in self.decor_types.items():
            wx, wy = self._tw(*t)
            if kind == "table":
                self._place_mesh(self._table_mesh, wx, wy, 0, 1.2,
                                 (0.35, 0.26, 0.16), random.uniform(0, 360))
            elif kind == "cabinet":
                self._place_mesh(self._cabinet_mesh, wx, wy, 0, 1.1,
                                 (0.30, 0.24, 0.16), random.choice([0, 90, 180, 270]))

        # runes (with glow aura) — multi-colored mesh
        for t in self.runes_world:
            wx, wy = self._tw(*t)
            n = self._place_colored_mesh(self._rune_mesh, wx, wy, 0.55, 3.0)
            self.item_nodes[("rune", t)] = n
            # Glow aura beneath rune
            aura = self._box(wx, wy, 0.48, 0.35, 0.35, 0.04,
                             (0.55, 0.28, 0.85))
            aura.setTransparency(1)
            aura.setColor(0.55, 0.28, 0.85, 0.35)
            self._rune_aura_nodes.append((aura, t))

        # pedestals — multi-colored mesh with visual effects when filled
        for t, filled in self.pedestals.items():
            wx, wy = self._tw(*t)
            self._place_colored_mesh(self._pedestal_mesh, wx, wy, 0, 1.0)
            if filled:
                # Place a glowing rune on top of the pedestal basin
                self._place_colored_mesh(self._rune_mesh, wx, wy, 0.84, 2.0)
                # Bright green glow aura around the placed rune
                aura = self._box(wx, wy, 0.82, 0.28, 0.28, 0.06,
                                 (0.35, 0.85, 0.50))
                aura.setTransparency(1)
                aura.setColor(0.35, 0.85, 0.50, 0.45)
                # Pulsing column of light above filled pedestal
                beam = self._box(wx, wy, 0.90, 0.06, 0.06, 1.8,
                                 (0.40, 0.90, 0.55))
                beam.setTransparency(1)
                beam.setColor(0.40, 0.90, 0.55, 0.15)

        # rocks
        for t in self.rocks_world:
            wx, wy = self._tw(*t)
            n = self._place_mesh(self._rock_mesh, wx, wy, 0.25, 3.5,
                                 (0.45, 0.40, 0.34))
            self.item_nodes[("rock", t)] = n

        # medkits
        for t in self.medkits:
            wx, wy = self._tw(*t)
            n = self._box(wx, wy, 0.35, 0.22, 0.22, 0.16, (0.22, 0.90, 0.38))
            self.item_nodes[("med", t)] = n

        # bottles
        for t in self.bottles_world:
            wx, wy = self._tw(*t)
            n = self._place_mesh(self._bottle_mesh, wx, wy, 0.3, 2.0,
                                 (0.3, 0.72, 0.85))
            self.item_nodes[("bottle", t)] = n

        # scrap / chem
        for t in self.scrap_world:
            wx, wy = self._tw(*t)
            n = self._box(wx, wy, 0.25, 0.18, 0.18, 0.12, (0.55, 0.58, 0.64))
            self.item_nodes[("scrap", t)] = n
        for t in self.chem_world:
            wx, wy = self._tw(*t)
            n = self._place_mesh(self._bottle_mesh, wx, wy, 0.3, 1.8,
                                 (0.30, 0.82, 0.38))
            self.item_nodes[("chem", t)] = n

        # exit marker with golden aura
        ex, ey = self._tw(*self.exit_tile)
        done = self.runes_placed >= self.runes_req
        exit_rgb = (0.2, 0.95, 0.3) if done else (1.0, 0.55, 0.15)
        self._box(ex, ey, 0.02, 0.7, 0.7, 0.04, exit_rgb)
        # Pulsing aura ring around exit
        for i in range(3):
            sc = 0.85 + i * 0.2
            aura = self._box(ex, ey, 0.01 - i * 0.003, sc, sc, 0.015,
                             exit_rgb)
            aura.setTransparency(1)
            aura.setColor(*exit_rgb, 0.25 - i * 0.06)
            self._exit_aura_nodes.append(aura)

        # enemies
        if self.state != "tutorial":
            n_enemies = min(5, int(self._diff()["enemy_base"]) + self.level // 4 + 1)
            spawnable = [t for t in self.walkable
                         if t not in self.runes_world and t not in self.closets
                         and t != self.start_tile and t not in self.decor_types
                         and t not in self.pedestals]
            random.shuffle(spawnable)
            for idx, tile in enumerate(spawnable[:n_enemies]):
                wx, wy = self._tw(*tile)
                node = self._place_enemy_mesh(self._enemy_mesh, wx, wy)
                patrol = self._make_patrol(tile)
                heading = random.uniform(0, 360)
                enemy = Enemy(node=node, tile=tile, patrol=patrol,
                              wx=wx, wy=wy, heading=heading,
                              bob_phase=random.uniform(0, 6.28))
                self.enemies.append(enemy)
                # Feature 1: Eye glow cubes attached to enemy (+ larger halo)
                for ex_off in (-0.065, 0.065):
                    glow = self._cube.copyTo(node)
                    glow.setPos(ex_off, -0.175, 1.98)
                    glow.setScale(0.016, 0.010, 0.016)
                    glow.setColor(1.0, 0.75, 0.15, 0.8)
                    glow.setTransparency(1)
                    glow.setTwoSided(True)
                    glow.setTextureOff(1)
                    glow.setLightOff(1)
                    glow.setBin("fixed", 30)
                    self._eye_glow_nodes.append((glow, enemy))
                    # Quality: larger glow halo behind each eye
                    halo = self._cube.copyTo(node)
                    halo.setPos(ex_off, -0.18, 1.98)
                    halo.setScale(0.045, 0.010, 0.045)
                    halo.setColor(1.0, 0.55, 0.08, 0.20)
                    halo.setTransparency(1)
                    halo.setTwoSided(True)
                    halo.setTextureOff(1)
                    halo.setLightOff(1)
                    halo.setBin("fixed", 29)
                    self._eye_glow_nodes.append((halo, enemy))
                # Feature 13: Enemy variety (archetype system)
                etype = random.choice(list(ENEMY_ARCHETYPES.keys()))
                stats = ENEMY_ARCHETYPES[etype]
                enemy.etype = etype
                node.setScale(stats["scale"])
                node.setColorScale(*stats["color_tint"], 1.0)

            # Feature 9: Dynamic difficulty
            self._dynamic_speed_bonus = self.level * DYNAMIC_DIFF_SPEED_PER_LEVEL

        # Feature 10: Lore notes scattered in level (1-2 per level, not 3)
        lore_candidates = [t for t in self.walkable
                           if t not in self.runes_world and t not in self.closets
                           and t != self.start_tile and t not in self.decor_types
                           and t not in self.pedestals
                           and t != self.exit_tile]
        random.shuffle(lore_candidates)
        n_lore = min(random.choice([1, 2]), len(LORE_NOTES), len(lore_candidates))
        chosen_lore = random.sample(LORE_NOTES, n_lore) if n_lore > 0 else []
        for i, tile in enumerate(lore_candidates[:n_lore]):
            wx, wy = self._tw(*tile)
            # Quality: scroll model replaces flat paper box
            note = self._place_colored_mesh(self._scroll_mesh, wx, wy, 0.02, 2.0,
                                            random.uniform(0, 360))
            self._lore_tiles[tile] = chosen_lore[i]
            self._lore_nodes[tile] = note

        # ── QUALITY POLISH: pillars at wall corners ──────────────────
        pillar_set: Set[Tuple[int, int]] = set()
        for ty in range(1, WORLD_H - 1):
            for tx in range(1, WORLD_W - 1):
                if (tx, ty) not in self.walkable:
                    continue
                # Count adjacent wall faces at this tile's corners
                wall_dirs = sum(1 for dtx, dty, _ in
                                [(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0)]
                                if self._blocked(tx + dtx, ty + dty))
                # Corner pillar: tile has 2+ adjacent walls at a corner
                if wall_dirs >= 2:
                    for cx, cy in [(1, 1), (1, -1), (-1, 1), (-1, -1)]:
                        wx_p = tx + cx
                        wy_p = ty + cy
                        if (wx_p, wy_p) in self.walls and (wx_p, wy_p) not in pillar_set:
                            # Check both adjacent cells are also walls for a real corner
                            if (self._blocked(tx + cx, ty) and
                                    self._blocked(tx, ty + cy)):
                                pillar_set.add((wx_p, wy_p))
        rng_pil = random.Random(self.level * 4231)
        pil_list = list(pillar_set)
        rng_pil.shuffle(pil_list)
        for pt in pil_list[:min(len(pil_list), 20)]:  # cap for performance
            pwx, pwy = pt[0] * T, pt[1] * T
            pn = self._pillar_mesh.copyTo(self.world_root)
            pn.setPos(pwx, pwy, 0)
            pn.setTwoSided(True)
            pn.setTextureOff(1)
            pn.setLightOff(1)
            self._pillar_nodes.append(pn)
            self.world_nodes.append(pn)

        # ── QUALITY POLISH: cobwebs in some ceiling corners ──────────
        rng_web = random.Random(self.level * 6133)
        web_count = 0
        for ty in range(1, WORLD_H - 1):
            for tx in range(1, WORLD_W - 1):
                if (tx, ty) not in self.walkable:
                    continue
                if web_count >= 12:
                    break
                # Check for corner: 2 adjacent walls at right angle
                for cx, cy, h_rot in [(1, 1, 180), (-1, 1, 270),
                                       (1, -1, 90), (-1, -1, 0)]:
                    if (self._blocked(tx + cx, ty) and
                            self._blocked(tx, ty + cy) and
                            rng_web.random() < 0.18):
                        cwx, cwy = tx * T + cx * HT, ty * T + cy * HT
                        web = self._cobweb_mesh.copyTo(self.world_root)
                        web.setPos(cwx, cwy, CEILING_Z)
                        web.setH(h_rot)
                        web.setTwoSided(True)
                        web.setTextureOff(1)
                        web.setLightOff(1)
                        web.setTransparency(1)
                        self._cobweb_nodes.append(web)
                        self.world_nodes.append(web)
                        web_count += 1

        # ── QUALITY POLISH: floor debris/rubble in some tiles ────────
        rng_deb = random.Random(self.level * 2311)
        debris_tiles = list(self.walkable - self.runes_world -
                            set(self.pedestals.keys()) - self.closets -
                            {self.start_tile, self.exit_tile})
        rng_deb.shuffle(debris_tiles)
        for dt in debris_tiles[:min(len(debris_tiles), 15)]:
            if rng_deb.random() < 0.12:
                dwx, dwy = self._tw(*dt)
                deb = self._debris_mesh.copyTo(self.world_root)
                deb.setPos(dwx + rng_deb.uniform(-0.3, 0.3),
                           dwy + rng_deb.uniform(-0.3, 0.3), 0)
                deb.setH(rng_deb.uniform(0, 360))
                deb.setScale(rng_deb.uniform(1.5, 3.0))
                deb.setTwoSided(True)
                deb.setTextureOff(1)
                deb.setLightOff(1)
                self._debris_nodes_polish.append(deb)
                self.world_nodes.append(deb)

        # ── QUALITY POLISH: archway portal at exit ───────────────────
        ex_tx, ex_ty = self.exit_tile
        ex_wx, ex_wy = self._tw(*self.exit_tile)
        # Determine archway orientation from adjacent walkable
        arch_heading = 0.0
        if (ex_tx + 1, ex_ty) in self.walkable or (ex_tx - 1, ex_ty) in self.walkable:
            arch_heading = 90.0  # EW passage
        an = self._archway_mesh.copyTo(self.world_root)
        an.setPos(ex_wx, ex_wy, 0)
        an.setH(arch_heading)
        an.setTwoSided(True)
        an.setTextureOff(1)
        an.setLightOff(1)
        self._archway_node = an
        self.world_nodes.append(an)

        # ── QUALITY POLISH: doorframes around locked doors ───────────
        for t in self.locked_doors:
            dtx, dty = t
            dwx, dwy = self._tw(*t)
            horiz = ((dtx - 1, dty) in self.walkable or
                     (dtx + 1, dty) in self.walkable)
            df_heading = 0.0 if horiz else 90.0
            df = self._doorframe_mesh.copyTo(self.world_root)
            df.setPos(dwx, dwy, 0)
            df.setH(df_heading)
            df.setTwoSided(True)
            df.setTextureOff(1)
            df.setLightOff(1)
            self._doorframe_nodes.append(df)
            self.world_nodes.append(df)

        # ── QUALITY POLISH: wall support braces ──────────────────────
        rng_brace = random.Random(self.level * 8821)
        brace_count = 0
        for ty in range(WORLD_H):
            for tx in range(WORLD_W):
                if (tx, ty) not in self.walkable or brace_count >= 10:
                    continue
                bwx, bwy = tx * T, ty * T
                for dtx, dty, heading in [(1, 0, 90), (-1, 0, -90),
                                          (0, 1, 180), (0, -1, 0)]:
                    if (self._blocked(tx + dtx, ty + dty) and
                            rng_brace.random() < 0.03 and brace_count < 10):
                        # Diagonal support brace
                        bx = bwx + dtx * (HT - 0.05)
                        by = bwy + dty * (HT - 0.05)
                        brace = self._box(bx, by, WH * 0.5, 0.04, 0.04,
                                          WH * 0.35, (0.16, 0.12, 0.08))
                        self._wall_brace_nodes.append(brace)
                        brace_count += 1

        # ── QUALITY POLISH: rune floor glow stains ───────────────────
        for t in self.runes_world:
            rwx, rwy = self._tw(*t)
            stain = self._cube.copyTo(self.world_root)
            stain.setPos(rwx, rwy, FLOOR_Z + 0.003)
            stain.setScale(0.6, 0.6, 0.002)
            stain.setColor(0.50, 0.25, 0.80, 0.18)
            stain.setTransparency(1)
            stain.setTwoSided(True)
            stain.setTextureOff(1)
            stain.setLightOff(1)
            self.world_nodes.append(stain)

        # ── QUALITY POLISH: ambient lighting system ──────────────────
        # Dim ambient light for overall tone
        alight = AmbientLight("ambient")
        alight.setColor((0.08, 0.07, 0.06, 1))
        self._ambient_light_np = self.render.attachNewNode(alight)
        self.render.setLight(self._ambient_light_np)

        # PointLights at lantern positions (warm glow, limited range)
        lantern_tiles = [(x, y) for (x, y) in self.walkable
                         if x % 3 == 1 and y % 3 == 1]
        rng_lantern = random.Random(self.level * 5501)
        rng_lantern.shuffle(lantern_tiles)
        light_count = 0
        for lt in lantern_tiles[:len(lantern_tiles) // 2]:
            if light_count >= 8:  # cap for performance
                break
            lx, ly = self._tw(*lt)
            plight = PointLight(f"lantern_light_{light_count}")
            plight.setColor((0.85, 0.60, 0.20, 1))
            plight.setAttenuation((1, 0, 0.08))
            plight_np = self.render.attachNewNode(plight)
            plight_np.setPos(lx, ly, CEILING_Z - 0.15)
            self.render.setLight(plight_np)
            self._lantern_lights.append(plight_np)
            light_count += 1

        # spawn dust particles
        self._spawn_dust()

        # spawn atmospheric fog wisps
        self._spawn_fog_wisps()

    def _make_patrol(self, origin: Tuple[int, int]) -> List[Tuple[int, int]]:
        pts = [origin]
        cands = [t for t in self.walkable
                 if abs(t[0] - origin[0]) + abs(t[1] - origin[1]) <= 14
                 and t not in self.decor_types]
        random.shuffle(cands)
        pts.extend(cands[:4])
        route: List[Tuple[int, int]] = []
        for i in range(len(pts)):
            seg = self._path(pts[i], pts[(i + 1) % len(pts)])
            if route and seg:
                seg = seg[1:]
            route.extend(seg)
        return route or [origin]

    def _spawn_dust(self) -> None:
        """Spawn floating dust motes in walkable areas."""
        for dn, _, _, _ in self._dust_nodes:
            dn.removeNode()
        self._dust_nodes.clear()
        candidates = list(self.walkable)
        random.shuffle(candidates)
        for t in candidates[:min(40, len(candidates))]:
            wx, wy = self._tw(*t)
            x = wx + random.uniform(-0.8, 0.8)
            y = wy + random.uniform(-0.8, 0.8)
            z = random.uniform(0.5, 2.8)
            node = self._cube.copyTo(self.world_root)
            node.setPos(x, y, z)
            sc = random.uniform(0.008, 0.018)
            node.setScale(sc, sc, sc)
            node.setColor(0.6, 0.55, 0.45, 0.35)
            node.setTwoSided(True)
            node.setTextureOff(1)
            node.setLightOff(1)
            self.world_nodes.append(node)
            phase = random.uniform(0, 6.28)
            speed = random.uniform(0.15, 0.4)
            self._dust_nodes.append((node, phase, speed, z))

    def _spawn_fog_wisps(self) -> None:
        """Spawn multi-layered elongated fog wisps that drift slowly."""
        for fw in self._fog_wisps:
            fw[0].removeNode()
        self._fog_wisps.clear()
        candidates = list(self.walkable)
        random.shuffle(candidates)
        for t in candidates[:min(FOG_WISP_COUNT, len(candidates))]:
            wx, wy = self._tw(*t)
            x = wx + random.uniform(-0.5, 0.5)
            y = wy + random.uniform(-0.5, 0.5)
            z = random.uniform(0.8, 2.2)
            # Quality: multi-part wisp (parent with 2-3 elongated children)
            parent = self.world_root.attachNewNode("wisp_grp")
            parent.setPos(x, y, z)
            parent.setTransparency(1)
            parent.setTwoSided(True)
            parent.setTextureOff(1)
            parent.setLightOff(1)
            n_layers = random.randint(2, 3)
            for li in range(n_layers):
                part = self._cube.copyTo(parent)
                sc_x = random.uniform(0.15, 0.40)
                sc_y = sc_x * random.uniform(0.3, 0.7)
                sc_z = sc_x * random.uniform(0.15, 0.30)
                part.setPos(random.uniform(-0.08, 0.08),
                            random.uniform(-0.05, 0.05),
                            li * 0.03)
                part.setScale(sc_x, sc_y, sc_z)
                part.setColor(0.20, 0.22, 0.25, 0.06)
                part.setH(random.uniform(0, 360))
            self.world_nodes.append(parent)
            drift_angle = random.uniform(0, 6.28)
            self._fog_wisps.append((parent, x, y, z, drift_angle))

    def _spawn_transition_burst(self) -> None:
        """Spawn stone dust burst at player's position for eye state change."""
        for _ in range(TRANSITION_BURST_COUNT):
            node = self._cube.copyTo(self.world_root)
            node.setPos(self.px, self.py, EYE_HEIGHT * 0.8)
            sc = random.uniform(0.015, 0.035)
            node.setScale(sc)
            node.setColor(0.55, 0.50, 0.42, 0.7)
            node.setTransparency(1)
            node.setTwoSided(True)
            node.setTextureOff(1)
            node.setLightOff(1)
            vx = random.uniform(-1, 1) * TRANSITION_BURST_SPEED
            vy = random.uniform(-1, 1) * TRANSITION_BURST_SPEED
            vz = random.uniform(-0.5, 1.5) * TRANSITION_BURST_SPEED
            self._burst_particles.append([node, vx, vy, vz, TRANSITION_BURST_LIFE])

    def _spawn_footstep_dust(self) -> None:
        """Spawn small dust puff at player's feet."""
        for _ in range(FOOTSTEP_DUST_COUNT):
            node = self._cube.copyTo(self.world_root)
            node.setPos(self.px + random.uniform(-0.15, 0.15),
                        self.py + random.uniform(-0.15, 0.15),
                        random.uniform(0.02, 0.15))
            sc = random.uniform(0.008, 0.020)
            node.setScale(sc)
            node.setColor(0.50, 0.45, 0.38, 0.5)
            node.setTransparency(1)
            node.setTwoSided(True)
            node.setTextureOff(1)
            node.setLightOff(1)
            self._foot_dust.append([node, FOOTSTEP_DUST_LIFE])

    # ── player actions ───────────────────────────────────────────────

    def _interact(self) -> None:
        if self.state not in ("playing", "tutorial"):
            return
        pt = self._wt(self.px, self.py)
        # Toggle hide
        if self.hidden:
            self.hidden = False
            # Return to position before hiding
            if self.hide_return_pos:
                self.px, self.py = self.hide_return_pos
            self.hide_tile = None
            self.hide_return_pos = None
            self.notice, self.notice_timer = "Left closet", 1.0
            if self._sfx_creak:
                self._sfx_creak.play()
            self._emit_noise(pt, 5)
            return
        if pt in self.closets:
            self.hidden = True
            self.hide_tile = pt
            self.hide_return_pos = (self.px, self.py)
            self._hide_yaw = self.yaw  # remember facing direction for peeking
            self._peek_offset = 0.0
            # Snap camera to closet interior
            cwx, cwy = self._tw(*pt)
            self.px, self.py = cwx, cwy
            self.notice, self.notice_timer = (
                "Hiding -- eyes stay open (rest here!). "
                "SPACE = let time flow  |  SHIFT = peek out  |  E = leave"
            ), 4.0
            self._emit_noise(pt, 4)
            if self._sfx_creak:
                self._sfx_creak.play()
            # Make enemies lose track — player is invisible now
            for e in self.enemies:
                if e.mode in ("hunt", "investigate"):
                    e.mode = "patrol"
                    e.target_tile = None
                    e.last_seen_player = None
                    e.suspicion = 0.0
                    e.hunt_timer = 0.0
            return
        # Place rune on adjacent pedestal
        if self.runes_held > 0:
            for dx, dy in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)):
                adj = (pt[0] + dx, pt[1] + dy)
                if adj in self.pedestals and not self.pedestals[adj]:
                    self.pedestals[adj] = True
                    self.runes_held -= 1
                    self.runes_placed += 1
                    self._add_score(180)
                    self.notice, self.notice_timer = (
                        f"Rune placed! ({self.runes_placed}/{self.runes_req})", 1.5)
                    self._render_world()
                    return
            self.notice, self.notice_timer = "No pedestal nearby", 1.0

    def _try_lockpick(self) -> None:
        if self.state not in ("playing", "tutorial"):
            return
        ptx, pty = self._wt(self.px, self.py)
        door = None
        for t in ((ptx + 1, pty), (ptx - 1, pty), (ptx, pty + 1), (ptx, pty - 1)):
            if t in self.locked_doors:
                door = t
                break
        if door is None:
            self.notice, self.notice_timer = "No locked door nearby", 1.0
            return
        if self.lockpick_count <= 0:
            self.notice, self.notice_timer = "No lockpick kits!", 1.0
            return
        self.lockpick_count -= 1
        if random.random() < 0.82:
            self.locked_doors.remove(door)
            self.walls.discard(door)
            self.walkable.add(door)
            self.grid[door[1]][door[0]] = "."
            self.notice, self.notice_timer = "Lock picked!", 1.2
            self._add_score(35)
            self._render_world()
        else:
            self.notice, self.notice_timer = "Lockpick broke!", 1.0
            self._trigger_shake(0.06, 0.3)
            self._emit_noise(self._wt(self.px, self.py), 12)

    def _throw_rock(self) -> None:
        """F key: throw a rock at the nearest enemy in view — requires LOS + aim."""
        if self.state not in ("playing", "tutorial") or self.hidden:
            return
        if self.rocks <= 0:
            self.notice, self.notice_timer = "No rocks!", 0.9
            return

        fx, fy = self._fwd()
        best_enemy: Optional[Enemy] = None
        best_dist = 999.0
        for e in self.enemies:
            if e.stunned_timer > 0:
                continue
            vx, vy = e.wx - self.px, e.wy - self.py
            d = math.hypot(vx, vy)
            if d > 12 or d < 0.1:
                continue
            nvx, nvy = vx / d, vy / d
            dot = nvx * fx + nvy * fy
            if dot < 0.45:
                continue
            # LOS check: can't throw through walls
            if not self._has_los_world(self.px, self.py, e.wx, e.wy):
                continue
            if d < best_dist:
                best_dist = d
                best_enemy = e

        self.rocks -= 1
        self._floor_items_used += 1
        if self._sfx_throw:
            self._sfx_throw.play()

        if best_enemy is not None:
            twx, twy = best_enemy.wx, best_enemy.wy
        else:
            # Throw into empty space — stop at first wall
            twx = self.px + fx * 8
            twy = self.py + fy * 8
            # Walk along ray and stop at wall
            for step_i in range(1, 17):
                check_d = step_i * 0.5
                cx = self.px + fx * check_d
                cy = self.py + fy * check_d
                if self._blocked_world(cx, cy):
                    twx = self.px + fx * max(0, (step_i - 1) * 0.5)
                    twy = self.py + fy * max(0, (step_i - 1) * 0.5)
                    break

        node = self._place_mesh(self._rock_mesh, self.px, self.py,
                                EYE_HEIGHT - 0.2, 3.5, (0.45, 0.40, 0.34))
        ti = ThrownItem(node=node, start=(self.px, self.py),
                        target=(twx, twy), speed=16.0,
                        radius=6, is_rock=True, target_enemy=best_enemy)
        self.thrown.append(ti)
        self.notice, self.notice_timer = (
            "Rock thrown!" if best_enemy else "Missed throw!", 0.9)

    def _throw_distraction(self) -> None:
        """G key: throw noisemaker or bottle as distraction."""
        if self.state not in ("playing", "tutorial") or self.hidden:
            return
        if self.noisemakers + self.bottles <= 0:
            self.notice, self.notice_timer = "Nothing to throw", 1.0
            return
        using_noise = self.noisemakers > 0
        if using_noise:
            self.noisemakers -= 1
            self._floor_items_used += 1
        else:
            self.bottles -= 1
            self._floor_items_used += 1

        if self._sfx_throw:
            self._sfx_throw.play()

        fx, fy = self._fwd()
        pt = self._wt(self.px, self.py)
        target = pt
        for d in range(1, 8):
            tt = (pt[0] + int(round(fx * d)), pt[1] + int(round(fy * d)))
            if self._blocked(*tt):
                break
            target = tt

        twx, twy = self._tw(*target)
        mesh = self._noise_mesh if using_noise else self._bottle_mesh
        rgb = (0.9, 0.6, 0.15) if using_noise else (0.3, 0.72, 0.85)
        node = self._place_mesh(mesh, self.px, self.py, EYE_HEIGHT - 0.3,
                                2.0, rgb)
        ti = ThrownItem(node=node, start=(self.px, self.py),
                        target=(twx, twy),
                        radius=18 if using_noise else 14,
                        is_rock=False)
        self.thrown.append(ti)
        self.notice, self.notice_timer = (
            "Noisemaker thrown!" if using_noise else "Bottle thrown!", 1.0)

    def _emit_noise(self, source: Tuple[int, int], radius: int) -> None:
        """Alert ALL enemies within radius (not just nearest) — suspicion system."""
        # Add sound propagation ring for minimap visualization
        self._sound_rings.append([source[0], source[1], 0.0, radius])
        for e in self.enemies:
            if e.stunned_timer > 0 or e.hearing_cd > 0:
                continue
            d = abs(e.tile[0] - source[0]) + abs(e.tile[1] - source[1])
            if d <= radius:
                # Closer enemies get more suspicious, all investigate
                intensity = max(0.15, 1.0 - (d / max(1, radius)))
                e.mode = "investigate"
                e.target_tile = source
                e.hearing_cd = 1.1
                e.suspicion = min(1.0, e.suspicion + 0.3 * intensity)

    def _toggle_craft(self) -> None:
        if self.state == "playing":
            self.craft_open = not self.craft_open

    def _craft_prev(self) -> None:
        if self.craft_open:
            self.recipe_idx = (self.recipe_idx - 1) % len(CRAFT_RECIPES)

    def _craft_next(self) -> None:
        if self.craft_open:
            self.recipe_idx = (self.recipe_idx + 1) % len(CRAFT_RECIPES)

    def _craft_selected(self) -> None:
        if not self.craft_open:
            return
        name, costs, reward = CRAFT_RECIPES[self.recipe_idx]
        if self.scrap < costs.get("scrap", 0) or self.chem < costs.get("chem", 0):
            self.notice, self.notice_timer = f"Not enough for {name}", 1.0
            return
        self.scrap -= costs.get("scrap", 0)
        self.chem -= costs.get("chem", 0)
        if reward == "noisemaker":
            self.noisemakers = min(9, self.noisemakers + 1)
        elif reward == "adrenal":
            self._adrenal_timer = 12.0
            self.stamina = 1.0
            self._fear_level = 0.0
            self.time_left = min(360, self.time_left + 15)
        else:
            self.lockpick_count = min(3, self.lockpick_count + 1)
        self.notice, self.notice_timer = f"Crafted {name}", 1.0
        if reward == "adrenal":
            self.notice = "Adrenal Mix! Speed boost + stealth for 12s"

    def _toggle_inventory(self) -> None:
        if self.state == "playing":
            self.inv_open = not self.inv_open

    def _toggle_pause(self) -> None:
        if self.state == "playing":
            self.state = "paused"
            self.hud.show_overlay("PAUSED", "P to resume  |  R to restart  |  ESC to quit")
        elif self.state == "paused":
            self.state = "playing"
            self.hud.hide_overlay()

    # ── enemy AI ─────────────────────────────────────────────────────

    def _enemy_can_see_player(self, e: Enemy, pt: Tuple[int, int]) -> bool:
        """Check if enemy can see player: must be in front arc, in range, and LOS clear."""
        if self.hidden:
            return False
        if self.hunt_grace > 0:
            return False
        if self._adrenal_timer > 0:
            return False

        # Distance check
        dx = pt[0] - e.tile[0]
        dy = pt[1] - e.tile[1]
        dist = abs(dx) + abs(dy)
        if dist > ENEMY_VISION_RANGE:
            return False

        # Vision cone: check if player is within ±ENEMY_VISION_ARC/2 of heading
        angle_to_player = math.degrees(math.atan2(dx * TILE, dy * TILE))
        heading = e.heading
        diff = (angle_to_player - heading + 180) % 360 - 180
        if abs(diff) > ENEMY_VISION_ARC / 2:
            return False

        # LOS through walls
        if not self._has_los(e.tile, pt):
            return False

        return True

    def _update_enemies(self, dt: float) -> None:
        """Called when eyes are closed (world unfrozen)."""
        speed_mul = max(0.4, float(self._diff()["enemy_speed_mul"])
                        + float(self._mut()["enemy_speed_bonus"]))
        # Feature 9: Dynamic difficulty speed bonus
        spd = (ENEMY_BASE_SPEED + self._dynamic_speed_bonus) * speed_mul
        pt = self._wt(self.px, self.py)

        any_hunting = False

        for e in self.enemies:
            # Feature 13: Enemy variety speed modifiers (archetype system)
            arch = ENEMY_ARCHETYPES.get(e.etype, ENEMY_ARCHETYPES["normal"])
            e_spd = spd * arch["speed_mul"]
            e.hearing_cd = max(0, e.hearing_cd - dt)
            e.bob_phase += dt * 3.5

            # Stun timer
            if e.stunned_timer > 0:
                e.stunned_timer = max(0, e.stunned_timer - dt)
                e.suspicion = max(0, e.suspicion - dt * 0.6)
                # Tint whole node blue-ish during stun (preserves sub-mesh colors)
                e.node.setColorScale(0.5, 0.6, 1.0, 1.0)
                self._update_indicator(e)
                self._animate_enemy(e, dt, stunned=True)
                continue
            # Restore archetype color tint when stun ends
            arch_tint = ENEMY_ARCHETYPES.get(e.etype, ENEMY_ARCHETYPES["normal"])
            e.node.setColorScale(*arch_tint["color_tint"], 1.0)

            # Vision: check if enemy can see player (requires front-facing + LOS)
            can_see = self._enemy_can_see_player(e, pt)

            if can_see:
                e.suspicion = min(1.0, e.suspicion + dt * 1.8)
                e.last_seen_player = pt
                if e.suspicion >= 0.92:
                    was_patrol = (e.mode != "hunt")
                    e.mode = "hunt"
                    e.target_tile = pt
                    e.hunt_timer = 2.7
                    # Alert chain: hunting enemy alerts nearby patrol enemies
                    if was_patrol:
                        for other in self.enemies:
                            if other is e or other.stunned_timer > 0:
                                continue
                            if other.mode == "patrol":
                                od = abs(other.tile[0] - e.tile[0]) + abs(other.tile[1] - e.tile[1])
                                if od <= 6:
                                    other.mode = "investigate"
                                    other.target_tile = pt
                                    other.suspicion = min(1.0, other.suspicion + 0.4)
            else:
                e.suspicion = max(0, e.suspicion - dt * 0.3)

            if e.mode == "hunt":
                any_hunting = True
                e.hunt_timer = max(0, e.hunt_timer - dt)
                # Chase to last seen position
                e.target_tile = e.last_seen_player
                if e.hunt_timer <= 0:
                    # Lost sight, investigate last known position
                    e.mode = "investigate" if e.last_seen_player else "patrol"
            elif e.mode == "investigate":
                if e.target_tile and e.tile == e.target_tile:
                    e.mode = "patrol"
                    e.target_tile = None

            # Pathfinding + smooth movement (not grid-locked)
            if e.next_tile is None or e.tile == e.next_tile:
                if e.mode in ("hunt", "investigate") and e.target_tile:
                    path = self._enemy_path(e.tile, e.target_tile)
                    e.next_tile = path[1] if len(path) > 1 else e.tile
                elif e.patrol:
                    ptarget = e.patrol[e.patrol_index]
                    if e.tile == ptarget:
                        e.patrol_index = (e.patrol_index + 1) % len(e.patrol)
                        ptarget = e.patrol[e.patrol_index]
                    path = self._enemy_path(e.tile, ptarget)
                    e.next_tile = path[1] if len(path) > 1 else e.tile

            if e.next_tile:
                twx, twy = self._tw(*e.next_tile)
                ddx, ddy = twx - e.wx, twy - e.wy
                d = math.hypot(ddx, ddy)
                move_spd = e_spd * (1.25 if e.mode == "hunt" else
                                  0.95 if e.mode == "investigate" else 0.65)
                step = move_spd * dt

                # Add slight randomness to movement (not perfectly gridlocked)
                if e.mode == "patrol":
                    wobble = 0.15
                    ddx += random.uniform(-wobble, wobble) * dt
                    ddy += random.uniform(-wobble, wobble) * dt
                    d = math.hypot(ddx, ddy)

                if d <= step or d < 0.05:
                    e.wx, e.wy = twx, twy
                    e.tile = e.next_tile
                    e.next_tile = None
                else:
                    e.wx += (ddx / d) * step
                    e.wy += (ddy / d) * step

                # Update heading to face movement direction
                if d > 0.05:
                    e.heading = math.degrees(math.atan2(ddx, ddy))

                # Enemy footsteps
                e.step_dist += step
                if e.step_dist >= STEP_DISTANCE * 1.2:
                    e.step_dist = 0
                    # Record footprint for minimap
                    self._enemy_footprints.append([e.tile[0], e.tile[1], 0.0])
                    # Play enemy step sound if close enough to player
                    pdist = math.hypot(e.wx - self.px, e.wy - self.py)
                    if pdist < 14 and self._sfx_enemy_step:
                        vol = max(0.02, 0.2 * (1.0 - pdist / 14))
                        self._sfx_enemy_step.setVolume(vol)
                        self._sfx_enemy_step.play()

            bob = math.sin(e.bob_phase) * 0.04
            e.node.setPos(e.wx, e.wy, bob)
            e.node.setH(e.heading)  # face movement direction

            self._animate_enemy(e, dt, stunned=False)
            self._update_indicator(e)

        # Update danger level (drives vignette + heartbeat)
        target_danger = 1.0 if any_hunting else 0.0
        self._danger_level += (target_danger - self._danger_level) * min(1.0, dt * 3.0)

        # Enemy growl sounds (when hunting and nearby)
        if any_hunting and self._growl_cd <= 0 and self._sfx_growl:
            closest_hunt = 999.0
            for e in self.enemies:
                if e.mode == "hunt":
                    d = math.hypot(e.wx - self.px, e.wy - self.py)
                    closest_hunt = min(closest_hunt, d)
            if closest_hunt < 10:
                vol = max(0.05, 0.35 * (1.0 - closest_hunt / 10))
                self._sfx_growl.setVolume(vol)
                self._sfx_growl.play()
                self._growl_cd = random.uniform(2.5, 5.0)
        self._growl_cd = max(0, self._growl_cd - dt)

    def _animate_enemy(self, e: Enemy, dt: float, stunned: bool = False) -> None:
        """Animate enemy sub-meshes using bob_phase for organic movement.
        Uses child NodePaths by name for body sway, arm swing, cloth flutter,
        jaw movement, and eye glow pulsing."""
        phase = e.bob_phase
        moving = e.mode in ("hunt", "investigate") or e.next_tile is not None
        speed_factor = 1.5 if e.mode == "hunt" else 1.0

        for child in e.node.getChildren():
            name = child.getName()

            if "body" in name or "enemy_body" in name:
                # Body sway: gentle torso twist while moving
                if moving and not stunned:
                    sway = math.sin(phase * 2.0) * 1.8 * speed_factor
                    lean = math.sin(phase * 1.3) * 0.6
                    child.setR(sway)
                    child.setP(lean)
                else:
                    # Idle breathing sway
                    sway = math.sin(phase * 0.5) * 0.4
                    child.setR(sway)
                    child.setP(0)

            elif "cloth" in name or "enemy_cloth" in name:
                # Cloth flutter: rapid swaying strips
                flutter = math.sin(phase * 4.5 + 1.2) * 4.0
                flutter2 = math.cos(phase * 3.8) * 2.5
                child.setR(flutter)
                child.setP(flutter2)

            elif "claw" in name or "enemy_claw" in name:
                # Claw/arm swing: alternating opposite to body
                if moving and not stunned:
                    swing = math.sin(phase * 2.0 + 3.14) * 3.5 * speed_factor
                    child.setP(swing)
                else:
                    child.setP(math.sin(phase * 0.7) * 0.8)

            elif "eye" in name or "enemy_eye" in name:
                # Eye glow pulse: throb brighter when hunting
                if stunned:
                    continue
                base_r, base_g, base_b = 1.0, 0.75, 0.15
                if e.mode == "hunt":
                    pulse = 0.5 + 0.5 * math.sin(phase * 6.0)
                    child.setColor(1.0, 0.3 + pulse * 0.45,
                                   0.05 + pulse * 0.1, 1.0)
                elif e.suspicion > 0.4:
                    pulse = 0.5 + 0.5 * math.sin(phase * 3.5)
                    child.setColor(1.0, 0.55 + pulse * 0.2,
                                   0.1 + pulse * 0.05, 1.0)
                else:
                    glow = 0.85 + 0.15 * math.sin(phase * 1.5)
                    child.setColor(base_r * glow, base_g * glow,
                                   base_b * glow, 1.0)

            elif "teeth" in name or "enemy_teeth" in name:
                # Jaw movement: slight open/close while hunting
                if e.mode == "hunt" and not stunned:
                    jaw = abs(math.sin(phase * 3.0)) * 1.8
                    child.setP(-jaw)
                elif moving and not stunned:
                    jaw = abs(math.sin(phase * 1.5)) * 0.6
                    child.setP(-jaw)
                else:
                    child.setP(0)

            elif "horn" in name or "enemy_horn" in name:
                # Horns follow head motion subtly
                if moving and not stunned:
                    tilt = math.sin(phase * 1.8) * 0.8
                    child.setR(tilt)
                else:
                    child.setR(0)

            elif "scar" in name or "enemy_scar" in name:
                # Scar detail: subtle pulse color when hunting
                if e.mode == "hunt" and not stunned:
                    pulse = 0.7 + 0.3 * math.sin(phase * 4.0)
                    child.setColor(0.55 * pulse + 0.3, 0.10, 0.08, 1.0)

    def _update_indicator(self, e: Enemy) -> None:
        """Show/update floating ? or ! above enemy based on mode.
        Cached: only recreates when mode actually changes."""
        if e.stunned_timer > 0 or e.mode == "patrol":
            if e.indicator_node:
                e.indicator_node.removeNode()
                e.indicator_node = None
                e.indicator_type = ""
            return

        # Determine which mesh/color to use
        if e.mode == "hunt":
            wanted = "hunt"
            mesh = self._exclamation_mesh
            rgb = (1.0, 0.2, 0.15)
        else:  # investigate
            wanted = "investigate"
            mesh = self._question_mesh
            rgb = (1.0, 0.85, 0.15)

        # Only recreate mesh when type changed (avoid per-frame allocations)
        if e.indicator_type != wanted:
            if e.indicator_node:
                e.indicator_node.removeNode()
            indicator = mesh.copyTo(self.world_root)
            indicator.setScale(3.0)
            indicator.setColor(*rgb, 1.0)
            indicator.setTwoSided(True)
            indicator.setTextureOff(1)
            indicator.setLightOff(1)
            indicator.setBillboardPointEye()
            e.indicator_node = indicator
            e.indicator_type = wanted

        # Always update position
        if e.indicator_node:
            e.indicator_node.setPos(e.wx, e.wy, 2.5)

    # ── thrown items ─────────────────────────────────────────────────

    def _update_thrown(self, dt: float) -> None:
        alive: List[ThrownItem] = []
        for t in self.thrown:
            t.progress += t.speed * dt
            sx, sy = t.start
            tx, ty = t.target
            ddx, ddy = tx - sx, ty - sy
            d = math.hypot(ddx, ddy)
            frac = min(1.0, t.progress / max(0.01, d))
            cx = sx + ddx * frac
            cy = sy + ddy * frac

            # Check wall collision during flight
            if frac < 1.0 and self._blocked_world(cx, cy):
                frac = 1.0  # force landing

            arc = math.sin(frac * math.pi) * 1.5
            t.node.setPos(cx, cy, 0.5 + arc)
            t.node.setH(t.node.getH() + dt * 400)

            if frac >= 1.0:
                if t.is_rock and t.target_enemy is not None:
                    te = t.target_enemy
                    if te.stunned_timer <= 0:
                        te.stunned_timer = STUN_DURATION
                        te.stun_max = STUN_DURATION
                        te.mode = "patrol"
                        te.suspicion = 0.0
                        self._add_score(40)
                        self._floor_stuns += 1
                        self.notice, self.notice_timer = "Enemy stunned!", 1.0
                        self._trigger_shake(0.08, 0.25)
                elif not t.is_rock:
                    landing = self._wt(tx, ty)
                    self._emit_noise(landing, t.radius)
                t.node.removeNode()
            else:
                alive.append(t)
        self.thrown = alive

    # ── movement ─────────────────────────────────────────────────────

    def _move_player(self, dt: float) -> None:
        if self.hidden:
            return
        if not self.eyes_closed:
            return

        rad = math.radians(self.yaw)
        fwx, fwy = math.sin(rad), math.cos(rad)
        rtx, rty = math.sin(rad + math.pi / 2), math.cos(rad + math.pi / 2)

        mx, my = 0.0, 0.0
        mw = self.mouseWatcherNode
        if mw.isButtonDown(KeyboardButton.ascii_key("w")):
            mx += fwx; my += fwy
        if mw.isButtonDown(KeyboardButton.ascii_key("s")):
            mx -= fwx; my -= fwy
        if mw.isButtonDown(KeyboardButton.ascii_key("a")):
            mx -= rtx; my -= rty
        if mw.isButtonDown(KeyboardButton.ascii_key("d")):
            mx += rtx; my += rty

        ln = math.hypot(mx, my)
        if ln < 0.001:
            self._sprinting = False
            return
        mx /= ln; my /= ln

        # Sprint: hold Shift for speed boost, drains stamina
        shift_held = mw.isButtonDown(KeyboardButton.shift())
        if shift_held and self.stamina > 0.05:
            self._sprinting = True
            speed_mul = SPRINT_SPEED_MUL
            self.stamina = max(0, self.stamina - STAMINA_DRAIN * dt)
        else:
            self._sprinting = False
            speed_mul = 1.0
            if self.eyes_closed:
                self.stamina = min(1.0, self.stamina + STAMINA_REGEN * dt)

        # Adrenal mix speed boost
        if self._adrenal_timer > 0:
            speed_mul *= self._adrenal_speed_mul

        step = MOVE_SPEED * speed_mul * dt
        nx = self.px + mx * step
        ny = self.py + my * step

        moved = False
        if not self._blocked_world(nx, ny):
            self.px, self.py = nx, ny
            moved = True
        elif not self._blocked_world(nx, self.py):
            self.px = nx
            moved = True
        elif not self._blocked_world(self.px, ny):
            self.py = ny
            moved = True

        if moved:
            self._walk_dist += step * ln
            cur_step = int(self._walk_dist / STEP_DISTANCE)
            if cur_step != self._last_step_count:
                self._last_step_count = cur_step
                if self._sfx_step:
                    self._sfx_step.play()
                # Feature 5: Queue echo
                self._pending_echo = ECHO_DELAY
                self._spawn_footstep_dust()

    # ── camera ───────────────────────────────────────────────────────

    def _update_camera(self, dt: float) -> None:
        if self.win is not None and self.win.getPointer(0):
            cx = self.win.getXSize() // 2
            cy = self.win.getYSize() // 2
            md = self.win.getPointer(0)
            dx = md.getX() - cx
            dy = md.getY() - cy
            self.yaw += dx * 0.12
            self.pitch = max(-80, min(80, self.pitch - dy * 0.1))
            self.win.movePointer(0, cx, cy)

        mw = self.mouseWatcherNode
        if mw.isButtonDown(KeyboardButton.left()):
            self.yaw -= dt * 90
        if mw.isButtonDown(KeyboardButton.right()):
            self.yaw += dt * 90

        # fog transition — faster now
        if self.hidden and self._peeking:
            target_fog = PEEK_FOG_DIST          # peek widens fog from closet
        elif self.hidden:
            target_fog = FOG_HIDDEN_DIST + 2.0  # slightly wider than before to feel safe
        elif self.eyes_closed:
            target_fog = FOG_CLOSED_DIST
        else:
            target_fog = FOG_OPEN_DIST

        blend = min(1.0, dt * FOG_TRANSITION_SPEED)
        self.current_fog_end += (target_fog - self.current_fog_end) * blend
        fog_start = max(0.2, self.current_fog_end * 0.15)
        self.world_fog.setLinearRange(fog_start, self.current_fog_end)

        # brightness + stone petrification tint — faster transitions
        if self.hidden and not self._peeking:
            target_b = 0.32  # dim in closet but visible (safe resting)
        elif self.hidden and self._peeking:
            target_b = 0.55  # clearer when peeking through gap
        elif self.eyes_closed:
            target_b = 0.35
        else:
            target_b = 0.92
        b_blend = min(1.0, dt * 10.0)
        cur_b = self.world_root.getColorScale()[0]
        new_b = cur_b + (target_b - cur_b) * b_blend

        # Stone effect: when eyes are OPEN and NOT hidden, tint toward desaturated gray
        if not self.eyes_closed and not self.hidden and self.state in ("playing", "tutorial"):
            target_stone = STONE_TINT_STRENGTH
        else:
            target_stone = 0.0
        self._stone_tint += (target_stone - self._stone_tint) * min(1.0, dt * 6.0)

        # Blend RGB toward stone gray
        st = self._stone_tint
        sr = new_b * (1.0 - st) + new_b * STONE_GRAY_TINT[0] * st / 0.48
        sg = new_b * (1.0 - st) + new_b * STONE_GRAY_TINT[1] * st / 0.48
        sb = new_b * (1.0 - st) + new_b * STONE_GRAY_TINT[2] * st / 0.48
        self.world_root.setColorScale(sr, sg, sb, 1)

        # Crack overlay alpha
        target_crack_a = CRACK_OVERLAY_ALPHA if (not self.eyes_closed and
                         not self.hidden and
                         self.state in ("playing", "tutorial")) else 0.0
        self._crack_alpha += (target_crack_a - self._crack_alpha) * min(1.0, dt * 8.0)
        for child in self._crack_root.getChildren():
            child.setColor(0.18, 0.15, 0.12, self._crack_alpha)

        # Head bob
        bob_z = 0.0
        roll = 0.0
        if self.eyes_closed and not self.hidden:
            cycle = self._walk_dist / STEP_DISTANCE
            phase = cycle % 1.0
            if int(cycle) % 2 == 0:
                bob_z = -abs(math.sin(phase * math.pi)) * 0.025
            else:
                bob_z = -abs(math.sin(phase * math.pi)) * 0.055
            roll = math.sin((cycle % 2.0) * math.pi) * 0.6

        self._head_bob_z = bob_z

        # Screen shake (event-based + fear-based)
        shake_x, shake_y = 0.0, 0.0
        # Event shake
        if self._shake_timer > 0:
            self._shake_timer -= dt
            frac = max(0, self._shake_timer)
            shake_x = random.uniform(-1, 1) * self._shake_intensity * frac * 30
            shake_y = random.uniform(-1, 1) * self._shake_intensity * frac * 30
            if self._shake_timer <= 0:
                self._shake_intensity = 0.0
        # Fear shake (subtle, persistent while near enemies with eyes closed)
        if self._fear_level > 0.1 and self.eyes_closed:
            f_amt = self._fear_level * FEAR_SHAKE_MAX
            shake_x += random.uniform(-1, 1) * f_amt * 15
            shake_y += random.uniform(-1, 1) * f_amt * 15

        # Peek camera offset — push camera toward door gap
        peek_x, peek_y = 0.0, 0.0
        if self.hidden:
            target_offset = 0.55 if self._peeking else 0.0
            self._peek_offset += (target_offset - self._peek_offset) * min(1.0, dt * 8.0)
            rad = math.radians(self._hide_yaw)
            peek_x = math.sin(rad) * self._peek_offset
            peek_y = -math.cos(rad) * self._peek_offset

        # Closet transparency when peeking
        target_alpha = 0.12 if (self.hidden and self._peeking) else 1.0
        self._closet_alpha += (target_alpha - self._closet_alpha) * min(1.0, dt * 10.0)
        for cn in self._closet_nodes:
            if not cn.isEmpty():
                cn.setTransparency(1)
                cn.setColor(0.35, 0.28, 0.18, self._closet_alpha)

        self.camera.setPos(self.px + peek_x, self.py + peek_y, EYE_HEIGHT + bob_z)
        self.camera.setHpr(-self.yaw + shake_x, self.pitch + shake_y, roll)

    # ── held item viewmodel ──────────────────────────────────────────

    def _add_score(self, amount: int) -> None:
        """Add score with combo multiplier applied."""
        actual = int(amount * self._combo_mul)
        self.score += actual
        # Refresh combo timer
        self._combo_timer = COMBO_DECAY_TIME
        # Increase combo multiplier (capped)
        self._combo_mul = min(COMBO_MAX_MUL, self._combo_mul + 0.25)
        # Feature 16: Score popup
        if actual > 0:
            self._spawn_score_popup(actual)

    def _spawn_score_popup(self, amount: int) -> None:
        """Create floating score popup text."""
        from direct.gui.OnscreenText import OnscreenText as OST
        from panda3d.core import TextNode as TN
        y_pos = 0.2 + len(self._score_popups) * 0.06
        label = f"+{amount}"
        if self._combo_mul > 1.0:
            label += f" x{self._combo_mul:.1f}"
        node = OST(text=label, pos=(0, y_pos), scale=0.045,
                   fg=(1.0, 0.85, 0.2, 1.0),
                   shadow=(0, 0, 0, 0.6), shadowOffset=(0.02, 0.02),
                   align=TN.ACenter, parent=self.aspect2d, mayChange=True)
        self._score_popups.append([node, SCORE_POPUP_DURATION, y_pos])

    def _update_held_item(self) -> None:
        if self._held_model:
            self._held_model.removeNode()
            self._held_model = None

        mesh = None
        rgb = (0.5, 0.5, 0.5)
        if self.active_slot == 0 and self.rocks > 0:
            mesh = self._rock_mesh
            rgb = (0.45, 0.40, 0.34)
        elif self.active_slot == 1 and self.noisemakers > 0:
            mesh = self._noise_mesh
            rgb = (0.9, 0.6, 0.15)
        elif self.active_slot == 2 and self.bottles > 0:
            mesh = self._bottle_mesh
            rgb = (0.3, 0.72, 0.85)

        if mesh is not None:
            self._held_model = mesh.copyTo(self._held_root)
            self._held_model.setColor(*rgb, 1.0)
            self._held_model.setTwoSided(True)
            self._held_model.setTextureOff(1)
            self._held_model.setLightOff(1)
            self._held_model.setShaderOff(1)
            if self.eyes_closed and self._walk_dist > 0:
                cycle = self._walk_dist / STEP_DISTANCE
                sway = math.sin(cycle * math.pi) * 0.02
                self._held_model.setPos(sway, 0, math.sin(cycle * 2 * math.pi) * 0.01)

    # ── collision / pickups ──────────────────────────────────────────

    def _collect_items(self) -> None:
        t = self._wt(self.px, self.py)
        if t in self.runes_world:
            self.runes_world.remove(t)
            self.runes_held += 1
            self._add_score(120)
            self.notice, self.notice_timer = f"Rune collected! Held:{self.runes_held}", 1.2
            self._emit_noise(t, 6)
        if t in self.rocks_world:
            self.rocks_world.remove(t)
            self.rocks = min(20, self.rocks + 1)
            self._add_score(10)
            self.notice, self.notice_timer = f"Rock ({self.rocks})", 0.8
        if t in self.medkits:
            self.medkits.remove(t)
            self.lives = min(self.lives + 1, int(self._diff()["lives"]) + 1)
            self._add_score(60)
            self.notice, self.notice_timer = "Medkit +1 life", 1.0
        if t in self.bottles_world:
            self.bottles_world.remove(t)
            self.bottles = min(9, self.bottles + 1)
            self._add_score(30)
            self.notice, self.notice_timer = f"Bottle ({self.bottles})", 0.8
        if t in self.scrap_world:
            self.scrap_world.remove(t)
            self.scrap = min(99, self.scrap + 1)
            self._add_score(15)
            self.notice, self.notice_timer = f"Scrap ({self.scrap})", 0.8
        if t in self.chem_world:
            self.chem_world.remove(t)
            self.chem = min(99, self.chem + 1)
            self._add_score(18)
            self.notice, self.notice_timer = f"Chemical ({self.chem})", 0.8

        for (kind, tile), node in list(self.item_nodes.items()):
            if tile == t:
                node.removeNode()
                del self.item_nodes[(kind, tile)]

    def _check_enemy_hits(self) -> None:
        if self.hidden:
            return
        if self._jumpscare_timer > 0:
            return
        for e in self.enemies:
            if e.stunned_timer > 0:
                continue
            if math.hypot(e.wx - self.px, e.wy - self.py) < 0.9:
                self._trigger_jumpscare(e)
                return

    # ── Jumpscare visual ─────────────────────────────────────────
    def _trigger_jumpscare(self, enemy) -> None:
        """Enemy fills the screen for 1.5s before losing a life."""
        self._jumpscare_timer = 1.5
        self._trigger_shake(0.35, 0.65)
        self._damage_flash = 0.65
        if self._sfx_jumpscare:
            self._sfx_jumpscare.play()
        # Copy enemy mesh right in front of the camera
        js = enemy.node.copyTo(self.camera)
        js.setPos(0, 0.7, -0.55)
        js.setH(180)
        js.setDepthTest(False)
        js.setBin("fixed", 60)
        self._jumpscare_node = js

    def _lose_life(self) -> None:
        self.lives -= 1
        self._floor_took_damage = True
        self._trigger_shake(0.15, 0.5)
        # Feature 4: Damage flash
        self._damage_flash = DAMAGE_FLASH_DURATION
        if self.lives <= 0:
            self.state = "gameover"
            # Feature 17: Save high score
            self._save_high_score()
            # Feature 20: Death camera
            self._death_cam_active = True
            self._death_cam_timer = 0.0
            self.hud.show_overlay("GAME OVER",
                                  f"Score: {self.score}  |  High Score: {self._high_score}\n"
                                  f"Floor {self.level}/{self.total_floors}\n\n"
                                  "ENTER to return  |  R to restart")
            return
        self.notice, self.notice_timer = f"Caught! Lives: {self.lives}", 1.8
        sx, sy = self._tw(*self.start_tile)
        self.px, self.py = sx, sy
        self.hunt_grace = 3.2

    def _step_floor(self) -> None:
        if self.runes_placed < self.runes_req:
            return
        pt = self._wt(self.px, self.py)
        if pt != self.exit_tile:
            return
        # Floor completion bonus
        time_bonus = int(self.time_left * 7) + 280
        self.score += time_bonus
        # Style rank
        rank, rank_bonus, rank_subtitle = self._calculate_style_rank()
        self.score += rank_bonus
        rank_bonus_str = f"+{rank_bonus}" if rank_bonus > 0 else ""
        # Floor stats
        floor_time = time.time() - self._floor_start_time
        stats_msg = (f"Floor {self.level} Complete!  —  Rank: {rank} {rank_subtitle}\n"
                     f"Time: {floor_time:.1f}s  |  Stuns: {self._floor_stuns}  |  "
                     f"Items used: {self._floor_items_used}\n"
                     f"Time bonus: +{time_bonus}" +
                     (f"  |  Rank bonus: {rank_bonus_str}" if rank_bonus else ""))
        # Show style rank overlay briefly
        self.hud.show_style_rank(rank, rank_subtitle, rank_bonus_str)
        self._style_rank_timer = 3.0
        if self.level >= self.total_floors:
            self.state = "win"
            # Feature 17: Save high score
            self._save_high_score()
            self.hud.show_overlay("YOU ESCAPED",
                                  f"Final Score: {self.score}  |  High Score: {self._high_score}\n"
                                  f"{stats_msg}\n\n"
                                  "ENTER to return  |  R to restart")
            return
        self.level += 1
        self.runes_held = 0
        self.runes_placed = 0
        # Reset floor stats
        self._floor_stuns = 0
        self._floor_items_used = 0
        self._floor_start_time = time.time()
        self._enemy_footprints.clear()
        self._sound_rings.clear()
        self.notice, self.notice_timer = stats_msg, 3.5
        self._show_perk_selection()

    # ── tutorial goal check ──────────────────────────────────────────

    def _check_tutorial_goal(self) -> None:
        if self.tutorial_goal is None:
            return
        pt = self._wt(self.px, self.py)
        tut = TUTORIALS[self.tutorial_step]
        if tut["title"] == "RUNES & PEDESTALS":
            if self.runes_placed < self.runes_req:
                return
        if pt == self.tutorial_goal:
            self._advance_tutorial()

    # ── fog of war ───────────────────────────────────────────────────

    def _update_explored(self) -> None:
        pt = self._wt(self.px, self.py)
        if not self.eyes_closed:
            reveal_r = 8
            for dy in range(-reveal_r, reveal_r + 1):
                for dx in range(-reveal_r, reveal_r + 1):
                    if dx * dx + dy * dy <= reveal_r * reveal_r:
                        t = (pt[0] + dx, pt[1] + dy)
                        if 0 <= t[0] < WORLD_W and 0 <= t[1] < WORLD_H:
                            self.explored.add(t)
        else:
            for dy in range(-1, 2):
                for dx in range(-1, 2):
                    t = (pt[0] + dx, pt[1] + dy)
                    if 0 <= t[0] < WORLD_W and 0 <= t[1] < WORLD_H:
                        self.explored.add(t)

    def _get_visible_enemies(self) -> List[Enemy]:
        if self.eyes_closed:
            return []
        pt = self._wt(self.px, self.py)
        visible = []
        for e in self.enemies:
            d = abs(e.tile[0] - pt[0]) + abs(e.tile[1] - pt[1])
            if d <= VISION_RADIUS and self._has_los(pt, e.tile):
                visible.append(e)
        return visible

    # ── context hints ────────────────────────────────────────────────

    def _context_hint(self) -> str:
        pt = self._wt(self.px, self.py)
        if pt in self.closets and not self.hidden:
            return "[ E ] Hide in closet"
        if self.hidden:
            return "[ E ] Leave  |  SPACE = time flows  |  SHIFT = peek  |  Eyes open: safe to rest"
        for dx, dy in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)):
            adj = (pt[0] + dx, pt[1] + dy)
            if adj in self.pedestals and not self.pedestals[adj] and self.runes_held > 0:
                return "[ E ] Place rune on pedestal"
        for t in ((pt[0] + 1, pt[1]), (pt[0] - 1, pt[1]),
                  (pt[0], pt[1] + 1), (pt[0], pt[1] - 1)):
            if t in self.locked_doors:
                if self.lockpick_count > 0:
                    return "[ Q ] Lockpick door"
                else:
                    return "Locked — need lockpick kit"
        if pt == self.exit_tile:
            if self.runes_placed >= self.runes_req:
                return "Exit is OPEN — walk through!"
            else:
                return f"Exit LOCKED — place {self.runes_req - self.runes_placed} more rune(s)"
        return ""

    # ── audio ambiance ───────────────────────────────────────────────

    def _update_ambiance(self, dt: float) -> None:
        """Heartbeat during chase, ambient dripping, etc."""
        # Heartbeat when danger level is high
        if self._danger_level > 0.3:
            self._heartbeat_cd -= dt
            if self._heartbeat_cd <= 0 and self._sfx_heartbeat:
                interval = max(0.5, 1.2 - self._danger_level * 0.6)
                self._heartbeat_cd = interval
                self._sfx_heartbeat.setVolume(min(0.5, self._danger_level * 0.5))
                self._sfx_heartbeat.play()
        else:
            self._heartbeat_cd = 0.0

        # Periodic ambient sounds
        self._ambient_cd -= dt
        if self._ambient_cd <= 0 and self._sfx_ambient:
            self._ambient_cd = random.uniform(5.0, 12.0)
            self._sfx_ambient.play()

    # ── dynamic effects ──────────────────────────────────────────────

    def _update_dynamic_effects(self, dt: float) -> None:
        """Per-frame update for all dynamic visual/audio effects."""
        gt = globalClock.getFrameTime()

        # ── Drone sound (eyes-closed ambient) ────────────────────────
        if self.eyes_closed and self.state in ("playing", "tutorial"):
            if not self._drone_playing and self._sfx_drone:
                self._sfx_drone.play()
                self._drone_playing = True
            if self._sfx_drone and self._drone_playing:
                vol = min(0.35, self._sfx_drone.getVolume() + dt * 0.8)
                self._sfx_drone.setVolume(vol)
        else:
            if self._drone_playing and self._sfx_drone:
                vol = max(0.0, self._sfx_drone.getVolume() - dt * 1.5)
                self._sfx_drone.setVolume(vol)
                if vol <= 0.01:
                    self._sfx_drone.stop()
                    self._drone_playing = False

        # ── Eye state transition detection ───────────────────────────
        if self.state in ("playing", "tutorial"):
            if self.eyes_closed != self._prev_eyes_closed:
                # State changed — play crack sound + burst
                if self._sfx_crack:
                    self._sfx_crack.play()
                self._spawn_transition_burst()
            self._prev_eyes_closed = self.eyes_closed

        # ── Lantern flickering (Feature 12: faster near enemies) ────
        # Enemy proximity amplifies flicker speed and intensity
        enemy_proximity_factor = max(0.0, 1.0 - self._nearest_enemy_dist / 8.0) if self._nearest_enemy_dist < 8.0 else 0.0
        flick_speed = LANTERN_FLICKER_SPEED + enemy_proximity_factor * 12.0
        flick_amount = LANTERN_FLICKER_AMOUNT + enemy_proximity_factor * 0.25
        for i, node in enumerate(self._lantern_glow_nodes):
            if node.isEmpty():
                continue
            flicker = math.sin(gt * flick_speed + i * 2.7) * flick_amount
            flicker += math.sin(gt * flick_speed * 2.3 + i * 4.1) * flick_amount * 0.4
            r = LANTERN_GLOW_RGB[0] + flicker
            g = LANTERN_GLOW_RGB[1] + flicker * 0.7
            b = LANTERN_GLOW_RGB[2] + flicker * 0.3
            # Dim lanterns when enemies very close
            dim = 1.0 - enemy_proximity_factor * 0.4
            node.setColor(max(0, r * dim), max(0, g * dim), max(0, b * dim), 0.35)

        # ── Transition burst particles ───────────────────────────────
        alive_burst = []
        for p in self._burst_particles:
            node, vx, vy, vz, life = p
            life -= dt
            if life <= 0:
                node.removeNode()
                continue
            node.setPos(node.getX() + vx * dt,
                        node.getY() + vy * dt,
                        node.getZ() + vz * dt)
            # Gravity
            p[3] -= dt * 2.5  # vz -= gravity
            # Fade out
            frac = max(0, life / TRANSITION_BURST_LIFE)
            node.setColor(0.55, 0.50, 0.42, 0.7 * frac)
            p[4] = life
            alive_burst.append(p)
        self._burst_particles = alive_burst

        # ── Footstep dust ────────────────────────────────────────────
        alive_dust = []
        for p in self._foot_dust:
            node, life = p
            life -= dt
            if life <= 0:
                node.removeNode()
                continue
            frac = max(0, life / FOOTSTEP_DUST_LIFE)
            node.setColor(0.50, 0.45, 0.38, 0.5 * frac)
            # Rise slowly
            node.setZ(node.getZ() + dt * 0.15)
            sc = node.getScale()[0] * (1.0 + dt * 0.8)
            node.setScale(sc)
            p[1] = life
            alive_dust.append(p)
        self._foot_dust = alive_dust

        # ── Fog wisps ────────────────────────────────────────────────
        for wisp in self._fog_wisps:
            node, bx, by, bz, drift_angle = wisp
            if node.isEmpty():
                continue
            drift_x = math.sin(gt * FOG_WISP_SPEED + drift_angle) * 0.4
            drift_y = math.cos(gt * FOG_WISP_SPEED * 0.7 + drift_angle) * 0.3
            bob_z = math.sin(gt * 0.5 + drift_angle * 2.0) * 0.08
            node.setPos(bx + drift_x, by + drift_y, bz + bob_z)

        # ── Rune glow pulse ──────────────────────────────────────────
        for node, tile in self._rune_aura_nodes:
            if node.isEmpty():
                continue
            pulse = math.sin(gt * RUNE_GLOW_SPEED + hash(tile) * 0.3)
            alpha = 0.35 + pulse * RUNE_GLOW_RANGE * 0.5
            sc = 1.0 + pulse * 0.08
            node.setScale(0.6 * sc, 0.6 * sc, 0.02 * sc)
            node.setColor(0.35, 0.10, 0.55, max(0.05, alpha))

        # ── Exit aura pulse ──────────────────────────────────────────
        for i, node in enumerate(self._exit_aura_nodes):
            if node.isEmpty():
                continue
            pulse = math.sin(gt * EXIT_AURA_PULSE_SPEED + i * 1.2)
            base_sc = 0.5 + i * 0.18
            sc = base_sc + pulse * EXIT_AURA_SCALE_RANGE
            node.setScale(sc, sc, 0.03)
            base_alpha = 0.3 - i * 0.08
            node.setColor(0.95, 0.80, 0.25, max(0.05, base_alpha + pulse * 0.1))

        # ── Dynamic music intensity ──────────────────────────────────
        if self._sfx_bgmusic:
            target_vol = 0.12 + self._danger_level * 0.20  # louder when danger
            if self.eyes_closed:
                target_vol += 0.04  # slightly louder when blind
            cur_vol = self._sfx_bgmusic.getVolume()
            self._sfx_bgmusic.setVolume(cur_vol + (target_vol - cur_vol) * min(1.0, dt * 2.0))

    # ── advanced features ──────────────────────────────────────────────

    def _update_advanced_features(self, dt: float) -> None:
        """Per-frame update for all 20 advanced features."""
        gt = globalClock.getFrameTime()
        pt = self._wt(self.px, self.py)

        # ─── Feature 1: Enemy eye glow pulse ─────────────────────────
        for glow_node, enemy in self._eye_glow_nodes:
            if glow_node.isEmpty():
                continue
            pulse = math.sin(gt * EYE_GLOW_PULSE_SPEED + hash(id(enemy)) * 0.7)
            alpha = EYE_GLOW_MIN_ALPHA + (EYE_GLOW_MAX_ALPHA - EYE_GLOW_MIN_ALPHA) * (0.5 + 0.5 * pulse)
            # Brighter when hunting
            if enemy.mode == "hunt":
                alpha = min(1.0, alpha + 0.3)
                glow_node.setColor(1.0, 0.25, 0.05, alpha)
            else:
                glow_node.setColor(1.0, 0.75, 0.15, alpha)

        # ─── Feature 2: Breathing sound (fear-driven rate) ───────────
        if self.state in ("playing", "tutorial"):
            rate = BREATH_BASE_RATE - (BREATH_BASE_RATE - BREATH_FEAR_RATE) * self._fear_level
            self._breath_cd_timer -= dt
            if self._breath_cd_timer <= 0 and self._sfx_breath:
                self._breath_cd_timer = rate
                vol = 0.05 + self._fear_level * 0.25
                self._sfx_breath.setVolume(min(0.35, vol))
                self._sfx_breath.play()

        # ─── Feature 3: Heartbeat screen pulse ───────────────────────
        if self._danger_level > 0.1:
            hb_speed = 1.5 + self._danger_level * 3.0
            pulse = max(0, math.sin(gt * hb_speed * math.pi)) ** 3
            self._heartbeat_pulse = pulse * HEARTBEAT_PULSE_ALPHA * self._danger_level
        else:
            self._heartbeat_pulse *= max(0, 1.0 - dt * 5.0)
        self._hb_pulse_node.setColor(0.6, 0.0, 0.0, self._heartbeat_pulse)

        # ─── Feature 4: Damage flash ─────────────────────────────────
        if self._damage_flash > 0:
            self._damage_flash -= dt
            frac = max(0, self._damage_flash / DAMAGE_FLASH_DURATION)
            self._damage_flash_node.setColor(0.9, 0.05, 0.02, frac * 0.55)
        else:
            self._damage_flash_node.setColor(0.9, 0.05, 0.02, 0.0)

        # ─── Feature 5: Footstep echo ────────────────────────────────
        if self._pending_echo is not None:
            self._pending_echo -= dt
            if self._pending_echo <= 0 and self._sfx_echo:
                # Check room size
                open_count = sum(1 for dx in range(-3, 4)
                                 for dy in range(-3, 4)
                                 if (pt[0] + dx, pt[1] + dy) in self.walkable)
                if open_count >= ECHO_ROOM_THRESHOLD:
                    self._sfx_echo.setVolume(ECHO_VOLUME_MUL)
                    self._sfx_echo.play()
                self._pending_echo = None

        # ─── Feature 6: Enemy silhouette through walls ───────────────
        # Remove old silhouettes
        for sn, _ in self._silhouette_nodes:
            sn.removeNode()
        self._silhouette_nodes.clear()
        if not self.eyes_closed:
            for e in self.enemies:
                if e.stunned_timer > 0:
                    continue
                edist = math.sqrt((e.wx - self.px) ** 2 + (e.wy - self.py) ** 2) / TILE
                if edist <= SILHOUETTE_RANGE:
                    # Check if enemy is behind a wall (not directly visible)
                    # Simple check: if there's a wall tile between player and enemy
                    mid_x = int(round((pt[0] + e.tile[0]) / 2))
                    mid_y = int(round((pt[1] + e.tile[1]) / 2))
                    if (mid_x, mid_y) in self.walls:
                        # Show ghostly silhouette
                        sil = self._cube.copyTo(self.world_root)
                        sil.setPos(e.wx, e.wy, 0.7)
                        sil.setScale(0.15, 0.10, 0.65)
                        sil.setColor(0.15, 0.0, 0.0, SILHOUETTE_ALPHA)
                        sil.setTransparency(1)
                        sil.setTwoSided(True)
                        sil.setTextureOff(1)
                        sil.setLightOff(1)
                        self._silhouette_nodes.append((sil, e))

        # ─── Feature 7: Directional danger indicator ─────────────────
        # Glow screen edges toward nearest enemy
        target_dir = [0.0, 0.0, 0.0, 0.0]  # top, bottom, left, right
        for e in self.enemies:
            if e.stunned_timer > 0:
                continue
            edist = math.sqrt((e.wx - self.px) ** 2 + (e.wy - self.py) ** 2) / TILE
            if edist < DIR_INDICATOR_RANGE:
                intensity = (1.0 - edist / DIR_INDICATOR_RANGE) * 0.4
                dx = e.wx - self.px
                dy = e.wy - self.py
                # Map to screen edges using camera heading
                rad = math.radians(self.yaw)
                rx = dx * math.cos(rad) - dy * math.sin(rad)
                ry = dx * math.sin(rad) + dy * math.cos(rad)
                if ry > 0:
                    target_dir[0] = max(target_dir[0], intensity)  # behind = top
                else:
                    target_dir[1] = max(target_dir[1], intensity)  # front = bottom
                if rx > 0:
                    target_dir[3] = max(target_dir[3], intensity)  # right
                else:
                    target_dir[2] = max(target_dir[2], intensity)  # left
        for i in range(4):
            self._dir_indicator_alpha[i] += (target_dir[i] - self._dir_indicator_alpha[i]) * min(1.0, dt * 6.0)

        # ─── Feature 8: Sanity warp (FOV oscillation at high fear) ───
        if self._fear_level > SANITY_WARP_THRESHOLD:
            warp_amount = (self._fear_level - SANITY_WARP_THRESHOLD) / (1.0 - SANITY_WARP_THRESHOLD)
            self._sanity_fov_offset = math.sin(gt * 2.5) * SANITY_WARP_MAX_FOV * warp_amount
        else:
            self._sanity_fov_offset *= max(0, 1.0 - dt * 4.0)
        self.camera_lens.setFov(80 + self._sanity_fov_offset)

        # ─── Feature 10: Lore note pickup ────────────────────────────
        if pt in self._lore_tiles:
            lore_text = self._lore_tiles.pop(pt)
            if pt in self._lore_nodes:
                self._lore_nodes[pt].removeNode()
                del self._lore_nodes[pt]
            self.notice = f'Note: "{lore_text}"'
            self.notice_timer = 5.0
            self._add_score(50)

        # ─── Feature 12: Lantern flicker faster near enemies ─────────
        self._nearest_enemy_dist = 999.0
        for e in self.enemies:
            if e.stunned_timer > 0:
                continue
            edist = math.sqrt((e.wx - self.px) ** 2 + (e.wy - self.py) ** 2) / TILE
            self._nearest_enemy_dist = min(self._nearest_enemy_dist, edist)

        # ─── Feature 14: Closet detection risk ───────────────────────
        if self.hidden and self._peeking:
            for e in self.enemies:
                if e.stunned_timer > 0:
                    continue
                edist = math.sqrt((e.wx - self.px) ** 2 + (e.wy - self.py) ** 2) / TILE
                if edist <= CLOSET_DETECT_RANGE:
                    if random.random() < CLOSET_DETECT_CHANCE * dt:
                        # Enemy detects player peeking!
                        e.mode = "hunt"
                        e.target_tile = self._wt(self.px, self.py)
                        self.notice = "They heard you peeking!"
                        self.notice_timer = 2.0

        # ─── Feature 15: Screen frost while hidden ───────────────────
        if self.hidden:
            self._frost_alpha = min(FROST_MAX_ALPHA, self._frost_alpha + FROST_BUILDUP_SPEED * dt)
        else:
            self._frost_alpha = max(0.0, self._frost_alpha - FROST_FADE_SPEED * dt)
        self._frost_node.setColor(0.7, 0.8, 0.95, self._frost_alpha)

        # ─── Feature 16: Score popup animation ───────────────────────
        alive_popups = []
        for popup in self._score_popups:
            node, life, start_y = popup
            life -= dt
            if life <= 0:
                node.removeNode()
                continue
            frac = life / SCORE_POPUP_DURATION
            node.setPos(0, start_y + (1.0 - frac) * SCORE_POPUP_RISE)
            node.setFg((1.0, 0.85, 0.2, frac))
            popup[1] = life
            alive_popups.append(popup)
        self._score_popups = alive_popups

        # ─── Feature 18: Breadcrumb trail ────────────────────────────
        if self.state in ("playing",) and not self.hidden:
            self._breadcrumb_timer -= dt
            if self._breadcrumb_timer <= 0:
                self._breadcrumb_timer = BREADCRUMB_INTERVAL
                bc = self._cube.copyTo(self.world_root)
                bc.setPos(self.px, self.py, 0.01)
                bc.setScale(0.04, 0.04, 0.01)
                bc.setColor(0.6, 0.5, 0.3, 0.3)
                bc.setTransparency(1)
                bc.setTwoSided(True)
                bc.setTextureOff(1)
                bc.setLightOff(1)
                self._breadcrumb_nodes.append(bc)
                if len(self._breadcrumb_nodes) > BREADCRUMB_MAX:
                    old = self._breadcrumb_nodes.pop(0)
                    old.removeNode()

        # ─── Feature 20: Death camera (dramatic zoom) ────────────────
        if self._death_cam_active:
            self._death_cam_timer += dt
            if self._death_cam_timer < DEATH_CAM_DURATION:
                zoom_fov = 80 - self._death_cam_timer * DEATH_CAM_ZOOM_SPEED * 60
                self.camera_lens.setFov(max(30, zoom_fov))

    # ── dust particles ───────────────────────────────────────────────

    def _update_dust(self, dt: float) -> None:
        """Animate floating dust motes."""
        gt = globalClock.getFrameTime()
        for node, phase, speed, base_z in self._dust_nodes:
            if node.isEmpty():
                continue
            z = base_z + math.sin(gt * speed + phase) * 0.15
            x = node.getX() + math.sin(gt * 0.3 + phase * 2) * dt * 0.05
            node.setPos(x, node.getY(), z)

    # ── main loop ────────────────────────────────────────────────────

    def _update(self, task):
        dt = min(globalClock.getDt(), 0.05)

        if self.notice_timer > 0:
            self.notice_timer = max(0, self.notice_timer - dt)
            if self.notice_timer <= 0:
                self.notice = ""

        # ── eye state determination ──────────────────────────────────
        if self.state in ("playing", "tutorial"):
            space_held = self.mouseWatcherNode.isButtonDown(KeyboardButton.space())

            if self.hidden:
                # CLOSET HIDING: SPACE = eyes closed = time flows
                # release SPACE = eyes open = world frozen
                if self._blink_cam_on:
                    blink_closed = self._update_blink_state()
                    self.eyes_closed = space_held or blink_closed
                else:
                    self.eyes_closed = space_held
            else:
                # Normal: SPACE = close eyes = move/time flows
                if self._blink_cam_on:
                    blink_closed = self._update_blink_state()
                    self.eyes_closed = space_held or blink_closed
                else:
                    self.eyes_closed = space_held
        else:
            self.eyes_closed = False

        self.hunt_grace = max(0, self.hunt_grace - dt)

        # Adrenal timer tick
        if self._adrenal_timer > 0:
            self._adrenal_timer = max(0, self._adrenal_timer - dt)
            if self._adrenal_timer <= 0:
                self.notice, self.notice_timer = "Adrenal effect wore off", 1.5

        # Calibration update (title screen)
        if self.state == "title" and self._calibrating:
            self._update_calibration()

        self._update_camera(dt)
        self._update_explored()

        if self.state == "title":
            self._show_title()
            return task.cont

        if self.state in ("gameover", "win", "paused"):
            return task.cont

        # ── Jumpscare sequence (freezes world) ───────────────────────
        if self._jumpscare_timer > 0:
            self._jumpscare_timer -= dt
            if self._jumpscare_node:
                elapsed = 1.5 - self._jumpscare_timer
                sc = 1.0 + elapsed * 3.5
                self._jumpscare_node.setScale(sc)
                # Jitter position for extra creep
                jx = random.uniform(-0.03, 0.03) * elapsed
                jz = random.uniform(-0.03, 0.03) * elapsed
                self._jumpscare_node.setPos(jx, 0.7, -0.55 + jz)
            if self._jumpscare_timer <= 0:
                if self._jumpscare_node:
                    self._jumpscare_node.removeNode()
                    self._jumpscare_node = None
                self._lose_life()
            return task.cont

        # tutorial + playing
        self._move_player(dt)
        self._collect_items()
        self._update_thrown(dt)

        # Peek from closet: right-click while hidden
        if self.hidden:
            mw = self.mouseWatcherNode
            self._peeking = mw.isButtonDown(KeyboardButton.shift())
        else:
            self._peeking = False

        # WORLD FREEZE: enemies only move when eyes closed
        if self.eyes_closed:
            self._update_enemies(dt)
            if self.state == "playing":
                self.time_left -= dt
                if self.time_left <= 0:
                    self.time_left = 0
                    self.notice, self.notice_timer = "Time's up!", 1.5
                    self._lose_life()
        else:
            # Decay danger level when eyes open (world frozen)
            self._danger_level = max(0, self._danger_level - dt * 1.5)

        # Stamina regen only when eyes closed or hidden
        if self.eyes_closed or self.hidden:
            self.stamina = min(1.0, self.stamina + STAMINA_REGEN * dt * 0.5)

        # Score combo decay
        if self._combo_timer > 0:
            self._combo_timer -= dt
            if self._combo_timer <= 0:
                self._combo_mul = 1.0

        # Fear meter: proximity to enemies while eyes closed
        if self.eyes_closed and not self.hidden:
            min_dist = 999.0
            for e in self.enemies:
                if e.stunned_timer > 0:
                    continue
                d = math.hypot(e.wx - self.px, e.wy - self.py) / TILE
                if d < min_dist:
                    min_dist = d
            target_fear = max(0.0, 1.0 - min_dist / FEAR_RANGE) if min_dist < FEAR_RANGE else 0.0
            self._fear_level += (target_fear - self._fear_level) * min(1.0, dt * 4.0)
        else:
            self._fear_level *= max(0, 1.0 - dt * 3.0)

        # Age enemy footprints + sound rings
        alive_fp = []
        for fp in self._enemy_footprints:
            fp[2] += dt
            if fp[2] < FOOTPRINT_LIFETIME:
                alive_fp.append(fp)
        self._enemy_footprints = alive_fp

        alive_sr = []
        for sr in self._sound_rings:
            sr[2] += dt
            if sr[2] < SOUND_RING_LIFETIME:
                alive_sr.append(sr)
        self._sound_rings = alive_sr

        self._check_enemy_hits()

        if self.state == "tutorial":
            self._check_tutorial_goal()
        else:
            self._step_floor()

        # Item bob animation (proximity pulse: items near player bob faster/higher)
        phase = globalClock.getFrameTime()
        pt_now = self._wt(self.px, self.py)
        for (kind, tile), node in self.item_nodes.items():
            if not node.isEmpty():
                base_z = 0.55
                pdist = abs(tile[0] - pt_now[0]) + abs(tile[1] - pt_now[1])
                if pdist <= 3:
                    # Proximity glow: bob faster and higher
                    prox = 1.0 - pdist / 3.0
                    bob_speed = 2.5 + prox * 4.0
                    bob_height = 0.08 + prox * 0.12
                else:
                    bob_speed = 2.5
                    bob_height = 0.08
                node.setZ(base_z + math.sin(phase * bob_speed + hash(tile) * 0.1) * bob_height)
                node.setH(node.getH() + dt * (45 + (15 if pdist <= 3 else 0)))

        # Dust + ambiance + dynamic effects
        self._update_dust(dt)
        self._update_ambiance(dt)
        self._update_dynamic_effects(dt)
        self._update_advanced_features(dt)

        # Held item
        self._update_held_item()

        # Gather investigation tiles for minimap
        investigating_tiles = []
        for e in self.enemies:
            if e.mode == "investigate" and e.target_tile:
                investigating_tiles.append(e.target_tile)

        # HUD
        pt = self._wt(self.px, self.py)
        # Feature 11: Environmental storytelling text
        env_msg = ""
        if not self.eyes_closed:
            # Show graffiti/signs near walls
            for dx, dy in [(0, 1), (0, -1), (1, 0), (-1, 0)]:
                adj = (pt[0] + dx, pt[1] + dy)
                if adj in self.walls:
                    # Seeded from wall position for consistency
                    rng = random.Random(hash(adj) + self.level)
                    if rng.random() < 0.08:
                        msgs = [
                            "scratch marks line the wall...",
                            "arrows scraped into the stone ->",
                            "DON'T LOOK",
                            "they can hear you breathe",
                            "count the runes...",
                            "the walls remember",
                        ]
                        env_msg = rng.choice(msgs)
                        break

        self.hud.update_hud(
            eyes_closed=self.eyes_closed,
            level=self.level, total_floors=self.total_floors,
            lives=self.lives, time_left=self.time_left,
            runes_held=self.runes_held,
            runes_placed=self.runes_placed,
            runes_required=self.runes_req,
            score=self.score,
            rocks=self.rocks, noise=self.noisemakers,
            bottles=self.bottles, lockpick=self.lockpick_count,
            active_slot=self.active_slot,
            notice=self.notice, context_hint=self._context_hint(),
            player_hidden=self.hidden,
            difficulty_name=self.diff_names[self.diff_idx],
            mutator_name=self.mut_names[self.mut_idx],
            danger_level=self._danger_level,
            stamina=self.stamina,
            sprinting=self._sprinting,
            combo_mul=self._combo_mul,
            combo_timer=self._combo_timer,
            fear_level=self._fear_level,
            peeking=self._peeking,
            exit_tile=self.exit_tile,
            player_tile=pt,
            high_score=self._high_score,
            dir_indicator=tuple(self._dir_indicator_alpha),
            env_text=env_msg,
        )

        if self.craft_open:
            self.hud.show_craft(CRAFT_RECIPES, self.recipe_idx, self.scrap, self.chem)
        else:
            self.hud.hide_craft()

        if self.inv_open:
            self.hud.show_inventory(self.rocks, self.noisemakers, self.bottles,
                                     self.scrap, self.chem, self.lockpick_count,
                                     self.runes_held)
        else:
            self.hud.hide_inventory()

        # ─── Achievement popups ─────────────────────────────────
        if self._ach_popup_timer > 0:
            self._ach_popup_timer -= dt
            if self._ach_popup_timer <= 0:
                self.hud.hide_achievement()
        elif self._ach_popup_queue:
            name, desc = self._ach_popup_queue.pop(0)
            self.hud.show_achievement(name, desc)
            self._ach_popup_timer = 3.5

        # ─── Style rank timer ────────────────────────────────────────
        if self._style_rank_timer > 0:
            self._style_rank_timer -= dt
            if self._style_rank_timer <= 0:
                self.hud.hide_style_rank()

        # ─── Film grain + danger vignette ────────────────────────────
        epf = getattr(self, '_nearest_enemy_dist', None)
        if epf is not None and epf < 8.0:
            enemy_prox = max(0.0, 1.0 - epf / 8.0)
        else:
            enemy_prox = 0.0
        grain_intensity = 0.06 + enemy_prox * 0.09
        self.hud.update_film_grain(grain_intensity)
        self.hud.set_danger_alpha(enemy_prox)

        # minimap
        self.hud.update_minimap(
            walls=self.walls, walkable=self.walkable,
            explored=self.explored, eyes_closed=self.eyes_closed,
            runes=self.runes_world, pedestals=self.pedestals,
            closets=self.closets, locked_doors=self.locked_doors,
            player_tile=self._wt(self.px, self.py),
            visible_enemies=self._get_visible_enemies(),
            exit_tile=self.exit_tile,
            rocks_world=self.rocks_world,
            investigating_tiles=investigating_tiles,
            enemy_footprints=self._enemy_footprints,
            sound_rings=self._sound_rings,
        )

        return task.cont


# ═════════════════════════════════════════════════════════════════════

if __name__ == "__main__":
    Game().run()
