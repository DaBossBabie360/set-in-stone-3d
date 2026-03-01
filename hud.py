"""HUD / UI overlay for Set In Stone 3D.
Uses DirectGui + OnscreenText with a dark theme.
"""
from __future__ import annotations

from typing import TYPE_CHECKING, Dict, List, Optional, Set, Tuple

from direct.gui.DirectGui import DirectFrame
from direct.gui.OnscreenText import OnscreenText
from panda3d.core import CardMaker, PNMImage, TextNode, Texture, TransparencyAttrib

if TYPE_CHECKING:
    from direct.showbase.ShowBase import ShowBase

# ── Colours ──────────────────────────────────────────────────────────
_C_BG = (0.06, 0.07, 0.09, 0.82)
_C_PANEL = (0.09, 0.10, 0.13, 0.78)
_C_ACCENT = (0.95, 0.72, 0.18, 1)
_C_DIM = (0.55, 0.55, 0.55, 1)
_C_WHITE = (1, 1, 1, 1)
_C_RED = (0.95, 0.28, 0.22, 1)
_C_GREEN = (0.28, 0.92, 0.42, 1)
_C_CYAN = (0.22, 0.88, 0.95, 1)
_C_ORANGE = (1.0, 0.62, 0.18, 1)
_C_PURPLE = (0.72, 0.42, 0.95, 1)
_C_DANGER = (0.92, 0.15, 0.12, 1)

WORLD_W = 34
WORLD_H = 24

SLOT_NAMES = ["Rock", "Noise", "Bottle"]


class HUD:
    """All on-screen UI panels."""

    def __init__(self, base: "ShowBase") -> None:
        self.base = base
        self._nodes: list = []

        # ── title screen ──
        self.title_root = base.aspect2d.attachNewNode("title_root")
        self._nodes.append(self.title_root)

        # Full-screen dark atmospheric background
        DirectFrame(
            frameColor=(0.03, 0.03, 0.05, 0.90),
            frameSize=(-2.0, 2.0, -1.1, 1.1),
            pos=(0, 0, 0),
            parent=self.title_root,
        )
        # Decorative border frame (outer)
        for bx0, bx1, by0, by1 in [
            (-1.55, 1.55, 0.88, 0.90),    # top
            (-1.55, 1.55, -0.88, -0.86),   # bottom
            (-1.55, -1.53, -0.88, 0.90),   # left
            (1.53, 1.55, -0.88, 0.90),     # right
        ]:
            DirectFrame(
                frameColor=(0.65, 0.48, 0.15, 0.45),
                frameSize=(bx0, bx1, by0, by1),
                pos=(0, 0, 0),
                parent=self.title_root,
            )
        # Inner decorative border
        for bx0, bx1, by0, by1 in [
            (-1.48, 1.48, 0.84, 0.85),     # top
            (-1.48, 1.48, -0.84, -0.83),    # bottom
            (-1.48, -1.47, -0.84, 0.85),    # left
            (1.47, 1.48, -0.84, 0.85),      # right
        ]:
            DirectFrame(
                frameColor=(0.55, 0.40, 0.12, 0.30),
                frameSize=(bx0, bx1, by0, by1),
                pos=(0, 0, 0),
                parent=self.title_root,
            )

        # Decorative divider line below title
        DirectFrame(
            frameColor=(0.65, 0.48, 0.15, 0.40),
            frameSize=(-0.6, 0.6, -0.003, 0.003),
            pos=(0, 0, 0.34),
            parent=self.title_root,
        )
        # Diamond ornament at center of divider
        DirectFrame(
            frameColor=(0.80, 0.60, 0.18, 0.55),
            frameSize=(-0.015, 0.015, -0.015, 0.015),
            pos=(0, 0, 0.34),
            parent=self.title_root,
        )

        self._title_text = OnscreenText(
            text="SET IN STONE",
            pos=(0, 0.55), scale=0.16, fg=_C_ACCENT,
            shadow=(0, 0, 0, 0.9), shadowOffset=(0.05, 0.05),
            align=TextNode.ACenter, parent=self.title_root,
            font=None, mayChange=True,
        )
        self._subtitle = OnscreenText(
            text="A   G a m e   o f   S i g h t   a n d   S t o n e",
            pos=(0, 0.40), scale=0.038, fg=(0.70, 0.62, 0.50, 0.85),
            align=TextNode.ACenter, parent=self.title_root,
            mayChange=True,
        )

        # Settings panel background
        DirectFrame(
            frameColor=(0.06, 0.07, 0.10, 0.60),
            frameSize=(-0.65, 0.65, -0.10, 0.10),
            pos=(0, 0, 0.12),
            parent=self.title_root,
        )
        self._diff_text = OnscreenText(
            text="", pos=(0, 0.16), scale=0.042, fg=_C_WHITE,
            align=TextNode.ACenter, parent=self.title_root,
            mayChange=True,
        )
        self._mut_text = OnscreenText(
            text="", pos=(0, 0.09), scale=0.036, fg=_C_CYAN,
            align=TextNode.ACenter, parent=self.title_root,
            mayChange=True,
        )
        self._cam_status_text = OnscreenText(
            text="", pos=(0, 0.01), scale=0.030, fg=_C_GREEN,
            align=TextNode.ACenter, parent=self.title_root,
            mayChange=True,
        )

        # Divider above controls
        DirectFrame(
            frameColor=(0.45, 0.35, 0.12, 0.25),
            frameSize=(-0.5, 0.5, -0.002, 0.002),
            pos=(0, 0, -0.06),
            parent=self.title_root,
        )

        self._start_text = OnscreenText(
            text=(
                "[ ENTER ] Start   |   [ N ] Skip Tutorial   |   [ H ] How-To Guide\n"
                "1/2/3 Difficulty   |   M Mutator   |   C Camera   |   B Calibrate\n"
                "[ A ] Admin Mode"
            ),
            pos=(0, -0.12), scale=0.030, fg=(0.65, 0.62, 0.55, 0.90),
            shadow=(0, 0, 0, 0.5), shadowOffset=(0.02, 0.02),
            align=TextNode.ACenter, parent=self.title_root,
            mayChange=True,
        )

        # Controls section with subtle panel background
        DirectFrame(
            frameColor=(0.05, 0.06, 0.08, 0.50),
            frameSize=(-0.85, 0.85, -0.22, 0.03),
            pos=(0, 0, -0.35),
            parent=self.title_root,
        )
        self._controls_text = OnscreenText(
            text=(
                "SPACE  Close eyes / Move\n"
                "WASD   Walk (eyes closed)\n"
                "SHIFT  Sprint / Peek from closet\n"
                "Mouse  Look around\n"
                "E  Hide / Place rune   Q  Lockpick\n"
                "F  Throw rock (stun)   G  Throw distraction\n"
                "1-3 Select item   TAB Craft   I Inventory   P Pause"
            ),
            pos=(0, -0.28), scale=0.026, fg=(0.50, 0.48, 0.44, 0.75),
            align=TextNode.ACenter, parent=self.title_root,
            mayChange=False,
        )

        # Admin mode indicator (hidden by default)
        self._admin_bg = DirectFrame(
            frameColor=(0.80, 0.15, 0.10, 0.55),
            frameSize=(-0.28, 0.28, -0.022, 0.022),
            pos=(0, 0, -0.64),
            parent=self.title_root,
        )
        self._admin_text = OnscreenText(
            text="ADMIN MODE: ON   [ ] Skip Floor",
            pos=(0, -0.65), scale=0.028,
            fg=(1.0, 0.85, 0.25, 1.0),
            shadow=(0, 0, 0, 0.8), shadowOffset=(0.02, 0.02),
            align=TextNode.ACenter, parent=self.title_root,
            mayChange=True,
        )
        self._admin_bg.hide()
        self._admin_text.hide()

        # Atmospheric flavor text at bottom
        OnscreenText(
            text="The curse binds you. Open your eyes to see... but you turn to stone.",
            pos=(0, -0.72), scale=0.022,
            fg=(0.42, 0.38, 0.32, 0.55),
            align=TextNode.ACenter, parent=self.title_root,
        )
        self.title_root.hide()

        # ── how-to page ──
        self._howto_root = base.aspect2d.attachNewNode("howto_root")
        self._nodes.append(self._howto_root)
        _howto_bg = DirectFrame(
            frameColor=(0.02, 0.03, 0.05, 0.95),
            frameSize=(-1.7, 1.7, -1.05, 1.05),
            pos=(0, 0, 0),
            parent=self._howto_root,
        )
        # Decorative border frame
        for bx0, bx1, by0, by1 in [
            (-1.62, 1.62, 0.95, 0.97),
            (-1.62, 1.62, -0.92, -0.90),
            (-1.62, -1.60, -0.92, 0.97),
            (1.60, 1.62, -0.92, 0.97),
        ]:
            DirectFrame(
                frameColor=(0.55, 0.40, 0.12, 0.40),
                frameSize=(bx0, bx1, by0, by1),
                pos=(0, 0, 0),
                parent=self._howto_root,
            )
        OnscreenText(
            text="H O W   T O   P L A Y",
            pos=(0, 0.88), scale=0.080, fg=_C_ACCENT,
            shadow=(0, 0, 0, 0.9), shadowOffset=(0.04, 0.04),
            align=TextNode.ACenter, parent=self._howto_root,
        )
        DirectFrame(
            frameColor=(0.65, 0.48, 0.15, 0.35),
            frameSize=(-0.45, 0.45, -0.003, 0.003),
            pos=(0, 0, 0.83),
            parent=self._howto_root,
        )

        # ── LEFT COLUMN ──
        _col_left = -1.50

        OnscreenText(
            text=(
                "THE CURSE OF STONE\n"
                "Open eyes to scout — but you freeze in place.\n"
                "Close them (SPACE) to move — but enemies awaken.\n"
                "\n"
                "YOUR MISSION  —  Survive 3 dungeon floors.\n"
                "Find runes, place on pedestals (E), reach the exit.\n"
                "Choose a perk between floors (1/2/3, N to skip).\n"
            ),
            pos=(_col_left, 0.74), scale=0.034, fg=_C_WHITE,
            align=TextNode.ALeft, parent=self._howto_root,
            wordwrap=42,
        )

        # Controls
        OnscreenText(
            text=(
                "CONTROLS\n"
                "SPACE ........ Close eyes (hold to move)\n"
                "WASD ......... Walk (eyes closed only)\n"
                "SHIFT ........ Sprint / Peek in closet\n"
                "Mouse ........ Look around\n"
                "E ............ Hide in closet / Place rune\n"
                "Q ............ Lockpick locked door\n"
                "F ............ Throw rock (stuns enemy)\n"
                "G ............ Throw distraction\n"
                "TAB .......... Crafting    I Inventory\n"
                "P ............ Pause    R Restart    ESC Quit\n"
            ),
            pos=(_col_left, 0.30), scale=0.032, fg=(0.60, 0.58, 0.52, 0.90),
            align=TextNode.ALeft, parent=self._howto_root,
        )

        # Crafting section
        DirectFrame(
            frameColor=(0.05, 0.08, 0.12, 0.50),
            frameSize=(-1.52, -0.02, -0.13, 0.03),
            pos=(0, 0, -0.17),
            parent=self._howto_root,
        )
        OnscreenText(
            text=(
                "CRAFTING  (scrap + chemicals from dungeon)\n"
                "  Noisemaker ... 2 scrap ......... Lure enemies\n"
                "  Adrenal Mix .. 1 scrap + 1 chem  Speed + stealth\n"
                "  Lockpick Kit . 2 scrap + 1 chem  Open locked doors\n"
            ),
            pos=(_col_left, -0.16), scale=0.032, fg=_C_CYAN,
            align=TextNode.ALeft, parent=self._howto_root,
        )

        # Enemies section
        DirectFrame(
            frameColor=(0.08, 0.04, 0.04, 0.40),
            frameSize=(-1.52, -0.02, -0.16, 0.03),
            pos=(0, 0, -0.38),
            parent=self._howto_root,
        )
        OnscreenText(
            text=(
                "ENEMIES  (5 color-coded types)\n"
                "  Normal (white)   Stalker (purple, fast)\n"
                "  Brute (red, slow)  Phantom (green, fast)\n"
                "  Lurker (yellow, steady)\n"
                "  The Warden (boss) — charges & screams!\n"
            ),
            pos=(_col_left, -0.37), scale=0.032, fg=(0.9, 0.45, 0.35, 0.9),
            align=TextNode.ALeft, parent=self._howto_root,
        )

        # Tips section
        DirectFrame(
            frameColor=(0.04, 0.06, 0.05, 0.40),
            frameSize=(-1.52, -0.02, -0.20, 0.03),
            pos=(0, 0, -0.60),
            parent=self._howto_root,
        )
        OnscreenText(
            text=(
                "SURVIVAL TIPS\n"
                "  * Enemies ONLY move when your eyes are closed\n"
                "  * Enemies see in front — sneak behind them\n"
                "  * Hide in closets, peek with SHIFT\n"
                "  * Spike traps stun enemies too!\n"
                "  * Cracked walls hide secret passages\n"
                "  * Pick up lore scrolls for bonus score\n"
            ),
            pos=(_col_left, -0.59), scale=0.032, fg=_C_GREEN,
            align=TextNode.ALeft, parent=self._howto_root,
        )

        # ── RIGHT COLUMN ──
        _col_right_x = 0.15

        # Title screen options
        OnscreenText(
            text=(
                "TITLE SCREEN\n"
                "1 / 2 / 3 .... Difficulty (Casual/Jam/Nightmare)\n"
                "M ............ Cycle mutator\n"
                "C ............ Toggle webcam blink detection\n"
                "B ............ Calibrate blink threshold\n"
                "H ............ This how-to guide\n"
                "ENTER ........ Start    N Skip tutorials\n"
            ),
            pos=(_col_right_x, 0.74), scale=0.032, fg=(0.65, 0.62, 0.55, 0.90),
            align=TextNode.ALeft, parent=self._howto_root,
        )

        # Webcam section
        DirectFrame(
            frameColor=(0.06, 0.05, 0.10, 0.45),
            frameSize=(0.12, 1.58, -0.08, 0.03),
            pos=(0, 0, 0.32),
            parent=self._howto_root,
        )
        OnscreenText(
            text=(
                "BLINK DETECTION (optional webcam)\n"
                "Toggle C, calibrate B on title screen.\n"
                "Real blinks control eyes! SPACE as fallback.\n"
            ),
            pos=(_col_right_x, 0.33), scale=0.032, fg=(0.6, 0.55, 0.85, 0.9),
            align=TextNode.ALeft, parent=self._howto_root,
        )

        # Scoring section
        DirectFrame(
            frameColor=(0.08, 0.07, 0.03, 0.40),
            frameSize=(0.12, 1.58, -0.16, 0.03),
            pos=(0, 0, 0.10),
            parent=self._howto_root,
        )
        OnscreenText(
            text=(
                "SCORING & RANKS\n"
                "  Rune +180  Stun +35  Pickup +40  Lore +50\n"
                "  No-damage floor bonus: +400\n"
                "  Combo multiplier builds with rapid actions\n"
                "  Floor rank: S / A / B / C / D\n"
                "  S rank = +50%% score bonus\n"
            ),
            pos=(_col_right_x, 0.11), scale=0.032, fg=_C_ACCENT,
            align=TextNode.ALeft, parent=self._howto_root,
        )

        # Perks
        DirectFrame(
            frameColor=(0.05, 0.07, 0.05, 0.40),
            frameSize=(0.12, 1.58, -0.14, 0.03),
            pos=(0, 0, -0.18),
            parent=self._howto_root,
        )
        OnscreenText(
            text=(
                "PERKS (choose between floors: 1/2/3, N skip)\n"
                "  Swift Feet, Iron Lungs, Heavy Hand,\n"
                "  Eagle Eye, Deep Pockets, Lucky Pick,\n"
                "  Stone Skin, Shadow Step, Scavenger,\n"
                "  Adrenaline — each lasts the entire run\n"
            ),
            pos=(_col_right_x, -0.17), scale=0.032, fg=_C_GREEN,
            align=TextNode.ALeft, parent=self._howto_root,
        )

        # Achievements
        DirectFrame(
            frameColor=(0.07, 0.05, 0.08, 0.40),
            frameSize=(0.12, 1.58, -0.12, 0.03),
            pos=(0, 0, -0.41),
            parent=self._howto_root,
        )
        OnscreenText(
            text=(
                "ACHIEVEMENTS (12 — persistent across runs)\n"
                "  First Strike, Survivor, Ghost, Brawler,\n"
                "  Speed Demon, Collector, Combo Master,\n"
                "  Explorer, Warden Slayer, Chronicler...\n"
            ),
            pos=(_col_right_x, -0.40), scale=0.032, fg=(0.7, 0.55, 0.8, 0.9),
            align=TextNode.ALeft, parent=self._howto_root,
        )

        # Hazards note
        OnscreenText(
            text=(
                "WARNING: This game contains jumpscares.\n"
                "Spike traps and bosses guard later floors!"
            ),
            pos=(_col_right_x, -0.62), scale=0.033, fg=_C_RED,
            align=TextNode.ALeft, parent=self._howto_root,
        )

        OnscreenText(
            text="[ ENTER ] Continue to Title   |   H to return here",
            pos=(0, -0.88), scale=0.035, fg=(0.55, 0.50, 0.42, 0.80),
            shadow=(0, 0, 0, 0.5), shadowOffset=(0.02, 0.02),
            align=TextNode.ACenter, parent=self._howto_root,
        )
        self._howto_root.hide()

        # ── tutorial overlay ──
        self._tut_root = base.aspect2d.attachNewNode("tutorial")
        self._nodes.append(self._tut_root)
        self._tut_bg = DirectFrame(
            frameColor=(0.03, 0.04, 0.06, 0.88),
            frameSize=(-1.5, 1.5, -0.26, 0.26),
            pos=(0, 0, 0.78),
            parent=self._tut_root,
        )
        # Border accent lines on tutorial panel
        DirectFrame(
            frameColor=(0.65, 0.48, 0.15, 0.50),
            frameSize=(-1.48, 1.48, 0.24, 0.26),
            pos=(0, 0, 0.78),
            parent=self._tut_root,
        )
        DirectFrame(
            frameColor=(0.65, 0.48, 0.15, 0.30),
            frameSize=(-1.48, 1.48, -0.26, -0.24),
            pos=(0, 0, 0.78),
            parent=self._tut_root,
        )
        self._tut_title = OnscreenText(
            text="", pos=(0, 0.88), scale=0.052, fg=_C_ACCENT,
            shadow=(0, 0, 0, 0.9), shadowOffset=(0.03, 0.03),
            align=TextNode.ACenter, parent=self._tut_root, mayChange=True,
        )
        self._tut_hint = OnscreenText(
            text="", pos=(0, 0.74), scale=0.030, fg=_C_WHITE,
            align=TextNode.ACenter, parent=self._tut_root, mayChange=True,
        )
        self._tut_skip = OnscreenText(
            text="[ ENTER ] Continue   |   [ N ] Skip all tutorials",
            pos=(0, 0.58), scale=0.023, fg=(0.55, 0.50, 0.42, 0.70),
            align=TextNode.ACenter, parent=self._tut_root, mayChange=False,
        )
        self._tut_root.hide()

        # ── gameplay HUD ──
        self.hud_root = base.aspect2d.attachNewNode("hud_root")
        self._nodes.append(self.hud_root)

        # top bar — gradient-style with accent line
        self._topbar = DirectFrame(
            frameColor=(0.03, 0.04, 0.06, 0.80),
            frameSize=(-2.0, 2.0, -0.070, 0.070),
            pos=(0, 0, 0.95),
            parent=self.hud_root,
        )
        # Gold accent line at bottom of top bar
        DirectFrame(
            frameColor=(0.65, 0.48, 0.15, 0.45),
            frameSize=(-2.0, 2.0, -0.003, 0.003),
            pos=(0, 0, 0.878),
            parent=self.hud_root,
        )
        self._eye_label = OnscreenText(
            text="", pos=(-1.65, 0.94), scale=0.040, fg=_C_ACCENT,
            shadow=(0, 0, 0, 0.6), shadowOffset=(0.02, 0.02),
            align=TextNode.ALeft, parent=self.hud_root, mayChange=True,
        )
        self._stats_label = OnscreenText(
            text="", pos=(0, 0.94), scale=0.030, fg=(0.85, 0.82, 0.75, 1),
            align=TextNode.ACenter, parent=self.hud_root, mayChange=True,
        )
        self._rune_label = OnscreenText(
            text="", pos=(1.65, 0.94), scale=0.030, fg=_C_PURPLE,
            shadow=(0, 0, 0, 0.5), shadowOffset=(0.02, 0.02),
            align=TextNode.ARight, parent=self.hud_root, mayChange=True,
        )

        # bottom bar — styled with accent
        self._botbar = DirectFrame(
            frameColor=(0.03, 0.04, 0.06, 0.75),
            frameSize=(-2.0, 2.0, -0.080, 0.080),
            pos=(0, 0, -0.94),
            parent=self.hud_root,
        )
        # Gold accent line at top of bottom bar
        DirectFrame(
            frameColor=(0.65, 0.48, 0.15, 0.35),
            frameSize=(-2.0, 2.0, -0.003, 0.003),
            pos=(0, 0, -0.858),
            parent=self.hud_root,
        )

        # hotbar slots (bottom center) — enhanced look
        self._slot_frames: list = []
        self._slot_labels: list = []
        slot_w = 0.24
        total_w = slot_w * 3 + 0.04 * 2
        start_x = -total_w / 2 + slot_w / 2
        for i in range(3):
            sx = start_x + i * (slot_w + 0.04)
            # Slot outer border
            DirectFrame(
                frameColor=(0.45, 0.35, 0.12, 0.35),
                frameSize=(-slot_w / 2 - 0.005, slot_w / 2 + 0.005,
                           -0.035, 0.035),
                pos=(sx, 0, -0.94),
                parent=self.hud_root,
            )
            frame = DirectFrame(
                frameColor=(0.06, 0.07, 0.10, 0.85),
                frameSize=(-slot_w / 2, slot_w / 2, -0.032, 0.032),
                pos=(sx, 0, -0.94),
                parent=self.hud_root,
            )
            label = OnscreenText(
                text="", pos=(sx, -0.955), scale=0.024, fg=_C_DIM,
                shadow=(0, 0, 0, 0.4), shadowOffset=(0.01, 0.01),
                align=TextNode.ACenter, parent=self.hud_root, mayChange=True,
            )
            # Key number badge (styled)
            DirectFrame(
                frameColor=(0.20, 0.18, 0.10, 0.55),
                frameSize=(-0.012, 0.012, -0.012, 0.012),
                pos=(sx - slot_w / 2 + 0.018, 0, -0.916),
                parent=self.hud_root,
            )
            OnscreenText(
                text=str(i + 1), pos=(sx - slot_w / 2 + 0.018, -0.924),
                scale=0.016, fg=_C_ACCENT,
                align=TextNode.ACenter, parent=self.hud_root, mayChange=False,
            )
            self._slot_frames.append(frame)
            self._slot_labels.append(label)

        # hint at bottom right
        self._hint_label = OnscreenText(
            text="", pos=(1.65, -0.955), scale=0.023, fg=(0.55, 0.50, 0.42, 0.80),
            align=TextNode.ARight, parent=self.hud_root, mayChange=True,
        )

        # centre notice — larger with glow effect
        self._notice = OnscreenText(
            text="", pos=(0, 0.3), scale=0.058, fg=_C_WHITE,
            shadow=(0, 0, 0, 0.85), shadowOffset=(0.04, 0.04),
            align=TextNode.ACenter, parent=self.hud_root, mayChange=True,
        )
        # context hint (near crosshair)
        self._context = OnscreenText(
            text="", pos=(0, -0.12), scale=0.033, fg=_C_ACCENT,
            shadow=(0, 0, 0, 0.4), shadowOffset=(0.02, 0.02),
            align=TextNode.ACenter, parent=self.hud_root, mayChange=True,
        )
        # crosshair — diamond style
        self._crosshair = OnscreenText(
            text="+", pos=(0, -0.015), scale=0.045,
            fg=(0.85, 0.78, 0.55, 0.50),
            shadow=(0, 0, 0, 0.25), shadowOffset=(0.01, 0.01),
            align=TextNode.ACenter, parent=self.hud_root, mayChange=False,
        )

        # Admin mode badge (top-left, during gameplay)
        self._admin_badge_bg = DirectFrame(
            frameColor=(0.80, 0.15, 0.10, 0.50),
            frameSize=(-0.09, 0.09, -0.015, 0.015),
            pos=(-1.45, 0, 0.895),
            parent=self.hud_root,
        )
        self._admin_badge = OnscreenText(
            text="ADMIN", pos=(-1.45, 0.885), scale=0.022,
            fg=(1.0, 0.85, 0.25, 1.0),
            shadow=(0, 0, 0, 0.7), shadowOffset=(0.01, 0.01),
            align=TextNode.ACenter, parent=self.hud_root, mayChange=False,
        )
        self._admin_badge_bg.hide()
        self._admin_badge.hide()

        # stamina bar (left side, below top bar) — styled with border
        DirectFrame(
            frameColor=(0.45, 0.35, 0.12, 0.30),
            frameSize=(-0.155, 0.155, -0.015, 0.015),
            pos=(-1.55, 0, 0.855),
            parent=self.hud_root,
        )
        self._stamina_bg = DirectFrame(
            frameColor=(0.06, 0.06, 0.08, 0.75),
            frameSize=(-0.15, 0.15, -0.012, 0.012),
            pos=(-1.55, 0, 0.855),
            parent=self.hud_root,
        )
        self._stamina_fill = DirectFrame(
            frameColor=(0.2, 0.85, 0.4, 0.90),
            frameSize=(-0.15, 0.15, -0.010, 0.010),
            pos=(-1.55, 0, 0.855),
            parent=self.hud_root,
        )
        self._stamina_label = OnscreenText(
            text="SPRINT", pos=(-1.55, 0.838), scale=0.016,
            fg=(0.60, 0.55, 0.45, 0.80),
            align=TextNode.ACenter, parent=self.hud_root, mayChange=True,
        )

        # combo display (below score in top bar)
        self._combo_label = OnscreenText(
            text="", pos=(0, 0.895), scale=0.030, fg=_C_ORANGE,
            shadow=(0, 0, 0, 0.6), shadowOffset=(0.02, 0.02),
            align=TextNode.ACenter, parent=self.hud_root, mayChange=True,
        )

        # compass / exit direction indicator
        self._compass_label = OnscreenText(
            text="", pos=(-1.65, 0.83), scale=0.022, fg=_C_CYAN,
            shadow=(0, 0, 0, 0.4), shadowOffset=(0.01, 0.01),
            align=TextNode.ALeft, parent=self.hud_root, mayChange=True,
        )

        # fear indicator (subtle text near crosshair)
        self._fear_label = OnscreenText(
            text="", pos=(0, -0.055), scale=0.022,
            fg=_C_RED, shadow=(0, 0, 0, 0.6), shadowOffset=(0.02, 0.02),
            align=TextNode.ACenter, parent=self.hud_root, mayChange=True,
        )

        # danger / chase indicator (red border vignette simulated with bars)
        self._danger_frames: list = []
        bar_thin = 0.04
        for pos_args, size in [
            ((0, 0, 1.0), (-2, 2, -bar_thin, bar_thin)),   # top
            ((0, 0, -1.0), (-2, 2, -bar_thin, bar_thin)),  # bottom
            ((-1.78, 0, 0), (-bar_thin, bar_thin, -1.05, 1.05)),  # left
            ((1.78, 0, 0), (-bar_thin, bar_thin, -1.05, 1.05)),   # right
        ]:
            df = DirectFrame(
                frameColor=(0.9, 0.08, 0.05, 0.0),
                frameSize=size,
                pos=pos_args,
                parent=self.hud_root,
            )
            self._danger_frames.append(df)

        # Feature 7: Directional danger indicator (orange glow bars)
        self._dir_frames: list = []
        dir_thin = 0.06
        for pos_args, size in [
            ((0, 0, 0.96), (-1.2, 1.2, -dir_thin, dir_thin)),    # top
            ((0, 0, -0.96), (-1.2, 1.2, -dir_thin, dir_thin)),   # bottom
            ((-1.7, 0, 0), (-dir_thin, dir_thin, -0.7, 0.7)),    # left
            ((1.7, 0, 0), (-dir_thin, dir_thin, -0.7, 0.7)),     # right
        ]:
            df = DirectFrame(
                frameColor=(1.0, 0.5, 0.0, 0.0),
                frameSize=size,
                pos=pos_args,
                parent=self.hud_root,
            )
            self._dir_frames.append(df)

        # Feature 11: Environmental storytelling / graffiti text near crosshair
        self._env_text = OnscreenText(
            text="", pos=(0, -0.18), scale=0.020,
            fg=(0.5, 0.4, 0.3, 0.6),
            align=TextNode.ACenter, parent=self.hud_root, mayChange=True,
        )

        # calibration overlay
        self._cal_label = OnscreenText(
            text="", pos=(0, 0.5), scale=0.05, fg=_C_ORANGE,
            shadow=(0, 0, 0, 0.8), shadowOffset=(0.03, 0.03),
            align=TextNode.ACenter, parent=self.hud_root, mayChange=True,
        )

        self.hud_root.hide()

        # ── minimap ──
        self.minimap_scale = 6
        mw = WORLD_W * self.minimap_scale
        mh = WORLD_H * self.minimap_scale
        self.minimap_img = PNMImage(mw, mh, 4)
        self.minimap_tex = Texture("minimap")
        self.minimap_tex.setMagfilter(Texture.FTNearest)
        self.minimap_tex.setMinfilter(Texture.FTNearest)
        self.minimap_tex.load(self.minimap_img)

        card = CardMaker("minimap_card")
        mm_w = 0.32
        mm_h = mm_w * (WORLD_H / WORLD_W)
        card.setFrame(-mm_w, mm_w, -mm_h, mm_h)
        self.minimap_node = base.aspect2d.attachNewNode(card.generate())
        self.minimap_node.setPos(1.28, 0, 0.68)
        self.minimap_node.setTexture(self.minimap_tex)
        self.minimap_node.setTransparency(TransparencyAttrib.MAlpha)
        self._nodes.append(self.minimap_node)

        self.minimap_back = DirectFrame(
            frameColor=(0.04, 0.05, 0.07, 0.80),
            frameSize=(-mm_w - 0.025, mm_w + 0.025, -mm_h - 0.025, mm_h + 0.025),
            pos=(1.28, 0, 0.68),
            parent=base.aspect2d,
        )
        # Minimap border accent
        self._minimap_border = DirectFrame(
            frameColor=(0.50, 0.38, 0.12, 0.35),
            frameSize=(-mm_w - 0.028, mm_w + 0.028, -mm_h - 0.028, mm_h + 0.028),
            pos=(1.28, 0, 0.68),
            parent=base.aspect2d,
        )
        self._nodes.append(self._minimap_border)
        self._nodes.append(self.minimap_back)
        self.minimap_node.reparentTo(base.aspect2d)

        # ── overlay (pause / gameover / win) ──
        self._overlay_root = base.aspect2d.attachNewNode("overlay")
        self._nodes.append(self._overlay_root)
        self._overlay_bg = DirectFrame(
            frameColor=(0.02, 0.03, 0.05, 0.82),
            frameSize=(-2, 2, -2, 2),
            parent=self._overlay_root,
        )
        self._overlay_title = OnscreenText(
            text="", pos=(0, 0.25), scale=0.1, fg=_C_ACCENT,
            shadow=(0, 0, 0, 0.9), shadowOffset=(0.04, 0.04),
            align=TextNode.ACenter, parent=self._overlay_root, mayChange=True,
        )
        self._overlay_body = OnscreenText(
            text="", pos=(0, 0.05), scale=0.04, fg=_C_DIM,
            align=TextNode.ACenter, parent=self._overlay_root, mayChange=True,
        )
        self._overlay_root.hide()

        # ── craft panel ──
        self._craft_root = base.aspect2d.attachNewNode("craft")
        self._nodes.append(self._craft_root)
        self._craft_bg = DirectFrame(
            frameColor=(0.06, 0.07, 0.1, 0.85),
            frameSize=(-0.45, 0.45, -0.22, 0.22),
            parent=self._craft_root,
        )
        self._craft_title = OnscreenText(
            text="CRAFTING", pos=(0, 0.14), scale=0.04, fg=_C_ACCENT,
            align=TextNode.ACenter, parent=self._craft_root, mayChange=False,
        )
        self._craft_labels: list = []
        for i in range(3):
            t = OnscreenText(
                text="", pos=(0, 0.04 - i * 0.1), scale=0.032,
                fg=_C_WHITE, align=TextNode.ACenter,
                parent=self._craft_root, mayChange=True,
            )
            self._craft_labels.append(t)
        self._craft_hint = OnscreenText(
            text="Z/C navigate  |  X craft  |  TAB close",
            pos=(0, -0.17), scale=0.024, fg=_C_DIM,
            align=TextNode.ACenter, parent=self._craft_root, mayChange=False,
        )
        self._craft_root.hide()

        # ── inventory panel ──
        self._inv_root = base.aspect2d.attachNewNode("inventory")
        self._nodes.append(self._inv_root)
        self._inv_bg = DirectFrame(
            frameColor=(0.06, 0.07, 0.1, 0.85),
            frameSize=(-0.42, 0.42, -0.28, 0.28),
            pos=(-0.95, 0, -0.6),
            parent=self._inv_root,
        )
        self._inv_title = OnscreenText(
            text="INVENTORY", pos=(-0.95, -0.35), scale=0.038, fg=_C_ACCENT,
            align=TextNode.ACenter, parent=self._inv_root, mayChange=False,
        )
        self._inv_body = OnscreenText(
            text="", pos=(-0.95, -0.42), scale=0.028, fg=_C_DIM,
            align=TextNode.ACenter, parent=self._inv_root, mayChange=True,
        )
        self._inv_root.hide()

        # ── achievement popup (slides in from top-right) ──
        self._ach_root = base.aspect2d.attachNewNode("ach_root")
        self._nodes.append(self._ach_root)
        self._ach_bg = DirectFrame(
            frameColor=(0.04, 0.06, 0.10, 0.92),
            frameSize=(-0.42, 0.42, -0.065, 0.065),
            pos=(1.18, 0, 0.78),
            parent=self._ach_root,
        )
        # Gold border
        DirectFrame(
            frameColor=(0.85, 0.65, 0.15, 0.60),
            frameSize=(-0.425, 0.425, -0.068, 0.068),
            pos=(1.18, 0, 0.78),
            parent=self._ach_root,
        )
        self._ach_title = OnscreenText(
            text="ACHIEVEMENT", pos=(1.18, 0.80), scale=0.020,
            fg=_C_ACCENT,
            align=TextNode.ACenter, parent=self._ach_root, mayChange=True,
        )
        self._ach_name = OnscreenText(
            text="", pos=(1.18, 0.765), scale=0.028,
            fg=_C_WHITE,
            shadow=(0, 0, 0, 0.8), shadowOffset=(0.02, 0.02),
            align=TextNode.ACenter, parent=self._ach_root, mayChange=True,
        )
        self._ach_desc = OnscreenText(
            text="", pos=(1.18, 0.735), scale=0.018,
            fg=_C_DIM,
            align=TextNode.ACenter, parent=self._ach_root, mayChange=True,
        )
        self._ach_root.hide()

        # ── perk selection panel (between floors) ──
        self._perk_root = base.aspect2d.attachNewNode("perk_root")
        self._nodes.append(self._perk_root)
        DirectFrame(
            frameColor=(0.02, 0.03, 0.05, 0.90),
            frameSize=(-2.0, 2.0, -1.1, 1.1),
            pos=(0, 0, 0),
            parent=self._perk_root,
        )
        # Decorative border
        for bx0, bx1, by0, by1 in [
            (-1.2, 1.2, 0.58, 0.60),
            (-1.2, 1.2, -0.52, -0.50),
            (-1.2, -1.18, -0.52, 0.60),
            (1.18, 1.2, -0.52, 0.60),
        ]:
            DirectFrame(
                frameColor=(0.65, 0.48, 0.15, 0.45),
                frameSize=(bx0, bx1, by0, by1),
                pos=(0, 0, 0),
                parent=self._perk_root,
            )
        OnscreenText(
            text="CHOOSE AN UPGRADE",
            pos=(0, 0.48), scale=0.065, fg=_C_ACCENT,
            shadow=(0, 0, 0, 0.9), shadowOffset=(0.04, 0.04),
            align=TextNode.ACenter, parent=self._perk_root,
        )
        # Divider
        DirectFrame(
            frameColor=(0.55, 0.40, 0.12, 0.35),
            frameSize=(-0.6, 0.6, -0.003, 0.003),
            pos=(0, 0, 0.40),
            parent=self._perk_root,
        )
        self._perk_cards: list = []
        self._perk_labels: list = []
        self._perk_descs: list = []
        card_w = 0.34
        spacing = 0.04
        total_card_w = 3 * card_w + 2 * spacing
        for i in range(3):
            cx = -total_card_w / 2 + card_w / 2 + i * (card_w + spacing)
            # Card outer border
            DirectFrame(
                frameColor=(0.50, 0.38, 0.12, 0.40),
                frameSize=(-card_w / 2 - 0.005, card_w / 2 + 0.005, -0.22, 0.22),
                pos=(cx, 0, -0.02),
                parent=self._perk_root,
            )
            card = DirectFrame(
                frameColor=(0.06, 0.08, 0.12, 0.85),
                frameSize=(-card_w / 2, card_w / 2, -0.215, 0.215),
                pos=(cx, 0, -0.02),
                parent=self._perk_root,
            )
            self._perk_cards.append(card)
            label = OnscreenText(
                text="", pos=(cx, 0.12), scale=0.032, fg=_C_WHITE,
                shadow=(0, 0, 0, 0.7), shadowOffset=(0.02, 0.02),
                align=TextNode.ACenter, parent=self._perk_root, mayChange=True,
            )
            self._perk_labels.append(label)
            desc = OnscreenText(
                text="", pos=(cx, 0.02), scale=0.022, fg=_C_DIM,
                align=TextNode.ACenter, parent=self._perk_root, mayChange=True,
                wordwrap=14,
            )
            self._perk_descs.append(desc)
            # Key badge
            OnscreenText(
                text=str(i + 1), pos=(cx, -0.18), scale=0.035,
                fg=_C_ACCENT,
                align=TextNode.ACenter, parent=self._perk_root,
            )
        self._perk_hint = OnscreenText(
            text="Press 1, 2, or 3 to choose  |  ENTER to skip",
            pos=(0, -0.42), scale=0.026, fg=_C_DIM,
            align=TextNode.ACenter, parent=self._perk_root, mayChange=True,
        )
        self._perk_root.hide()

        # ── style rank display (large letter in center) ──
        self._rank_root = base.aspect2d.attachNewNode("rank_root")
        self._nodes.append(self._rank_root)
        self._rank_letter = OnscreenText(
            text="", pos=(0, 0.15), scale=0.25, fg=_C_ACCENT,
            shadow=(0, 0, 0, 0.9), shadowOffset=(0.06, 0.06),
            align=TextNode.ACenter, parent=self._rank_root, mayChange=True,
        )
        self._rank_subtitle = OnscreenText(
            text="", pos=(0, -0.02), scale=0.035,
            fg=_C_WHITE,
            shadow=(0, 0, 0, 0.6), shadowOffset=(0.02, 0.02),
            align=TextNode.ACenter, parent=self._rank_root, mayChange=True,
        )
        self._rank_bonus = OnscreenText(
            text="", pos=(0, -0.08), scale=0.030,
            fg=_C_GREEN,
            align=TextNode.ACenter, parent=self._rank_root, mayChange=True,
        )
        self._rank_root.hide()

        # ── film grain overlay ──
        self._grain_root = base.aspect2d.attachNewNode("grain_root")
        self._nodes.append(self._grain_root)
        self._grain_dots: list = []
        # Create a grid of tiny dots that will flicker
        for gx in range(24):
            for gy in range(16):
                sx_g = -1.6 + gx * 0.14
                sy_g = -0.95 + gy * 0.125
                dot = DirectFrame(
                    frameColor=(0.12, 0.10, 0.08, 0.0),
                    frameSize=(-0.035, 0.035, -0.030, 0.030),
                    pos=(sx_g, 0, sy_g),
                    parent=self._grain_root,
                )
                self._grain_dots.append(dot)
        self._grain_root.setTransparency(1)
        self._grain_root.setBin("fixed", 42)

    # ── public API ───────────────────────────────────────────────────

    def show_title(self, diff_name: str, mut_name: str,
                   cam_status: str = "",
                   admin_mode: bool = False) -> None:
        self.title_root.show()
        self.hud_root.hide()
        self._overlay_root.hide()
        self._craft_root.hide()
        self._inv_root.hide()
        self._tut_root.hide()
        self._howto_root.hide()
        self._perk_root.hide()
        self._rank_root.hide()
        self._ach_root.hide()
        self.minimap_node.hide()
        self.minimap_back.hide()
        self._minimap_border.hide()
        self._diff_text.setText(f"Difficulty: {diff_name}")
        self._mut_text.setText(f"Mutator: {mut_name}")
        self._cam_status_text.setText(cam_status)
        if admin_mode:
            self._admin_bg.show()
            self._admin_text.show()
        else:
            self._admin_bg.hide()
            self._admin_text.hide()

    def show_howto(self) -> None:
        """Show the how-to-play screen."""
        self._howto_root.show()
        self.title_root.hide()
        self.hud_root.hide()
        self._overlay_root.hide()
        self._craft_root.hide()
        self._inv_root.hide()
        self._tut_root.hide()
        self.minimap_node.hide()
        self.minimap_back.hide()
        self._minimap_border.hide()

    def hide_howto(self) -> None:
        self._howto_root.hide()

    def set_admin_badge(self, visible: bool) -> None:
        """Show/hide the ADMIN badge during gameplay."""
        if visible:
            self._admin_badge_bg.show()
            self._admin_badge.show()
        else:
            self._admin_badge_bg.hide()
            self._admin_badge.hide()

    def set_calibration_text(self, text: str) -> None:
        """Update the calibration overlay label."""
        self._cal_label.setText(text)

    def show_hud(self) -> None:
        self.title_root.hide()
        self._howto_root.hide()
        self.hud_root.show()
        self._overlay_root.hide()
        self.minimap_node.show()
        self.minimap_back.show()
        self._minimap_border.show()

    def show_tutorial(self, title: str, hint: str) -> None:
        self._tut_root.show()
        self._tut_title.setText(f"TUTORIAL: {title}")
        self._tut_hint.setText(hint)

    def hide_tutorial(self) -> None:
        self._tut_root.hide()

    def show_overlay(self, title: str, body: str) -> None:
        self._overlay_root.show()
        self._overlay_title.setText(title)
        self._overlay_body.setText(body)

    def hide_overlay(self) -> None:
        self._overlay_root.hide()

    def show_craft(self, recipes, recipe_index: int, scrap: int, chem: int) -> None:
        self._craft_root.show()
        for i, (name, costs, _) in enumerate(recipes):
            can = scrap >= costs.get("scrap", 0) and chem >= costs.get("chem", 0)
            sel = ">> " if i == recipe_index else "   "
            cost_str = ", ".join(f"{v} {k}" for k, v in costs.items())
            colour = _C_GREEN if can else _C_RED
            self._craft_labels[i].setText(f"{sel}{name}  [{cost_str}]")
            self._craft_labels[i].setFg(colour if i == recipe_index else _C_DIM)

    def hide_craft(self) -> None:
        self._craft_root.hide()

    def show_inventory(self, rocks: int, noise: int, bottles: int,
                       scrap: int, chem: int, lockpick: int,
                       runes_held: int) -> None:
        self._inv_root.show()
        self._inv_body.setText(
            f"Rocks: {rocks}   Noisemakers: {noise}   Bottles: {bottles}\n"
            f"Scrap: {scrap}   Chemicals: {chem}\n"
            f"Lockpick Kits: {lockpick}   Runes held: {runes_held}"
        )

    def hide_inventory(self) -> None:
        self._inv_root.hide()

    # ── achievement popup ────────────────────────────────────────────

    def show_achievement(self, name: str, desc: str) -> None:
        """Show achievement popup (caller manages hide timer)."""
        self._ach_name.setText(name)
        self._ach_desc.setText(desc)
        self._ach_root.show()

    def hide_achievement(self) -> None:
        self._ach_root.hide()

    # ── perk selection ───────────────────────────────────────────────

    def show_perk_selection(self, perks: list) -> None:
        """Show perk selection panel. perks = [(name, desc), ...]"""
        for i in range(3):
            if i < len(perks):
                self._perk_labels[i].setText(perks[i][0])
                self._perk_descs[i].setText(perks[i][1])
                self._perk_cards[i]["frameColor"] = (0.06, 0.08, 0.12, 0.85)
            else:
                self._perk_labels[i].setText("")
                self._perk_descs[i].setText("")
        self._perk_root.show()
        self.hud_root.hide()
        self.minimap_node.hide()
        self.minimap_back.hide()
        self._minimap_border.hide()

    def hide_perk_selection(self) -> None:
        self._perk_root.hide()
        self.hud_root.show()
        self.minimap_node.show()
        self.minimap_back.show()
        self._minimap_border.show()

    def highlight_perk(self, index: int) -> None:
        """Highlight selected perk card."""
        for i in range(3):
            if i == index:
                self._perk_cards[i]["frameColor"] = (0.15, 0.18, 0.08, 0.95)
            else:
                self._perk_cards[i]["frameColor"] = (0.06, 0.08, 0.12, 0.85)

    # ── style rank ───────────────────────────────────────────────────

    def show_style_rank(self, rank: str, subtitle: str, bonus: str) -> None:
        """Show big rank letter (S/A/B/C/D) with subtitle."""
        self._rank_letter.setText(rank)
        self._rank_subtitle.setText(subtitle)
        self._rank_bonus.setText(bonus)
        # Color by rank
        colors = {
            "S": (1.0, 0.85, 0.15, 1),
            "A": (0.15, 0.95, 0.35, 1),
            "B": (0.30, 0.70, 0.95, 1),
            "C": (0.75, 0.55, 0.20, 1),
            "D": (0.65, 0.25, 0.20, 1),
        }
        self._rank_letter.setFg(colors.get(rank, _C_WHITE))
        self._rank_root.show()

    def hide_style_rank(self) -> None:
        self._rank_root.hide()

    # ── film grain ───────────────────────────────────────────────────

    def update_film_grain(self, intensity: float = 0.08) -> None:
        """Update film grain effect — randomize dot alphas."""
        import random as _rng
        for dot in self._grain_dots:
            if _rng.random() < 0.35:
                a = _rng.uniform(0.0, intensity)
                dot["frameColor"] = (
                    _rng.uniform(0.08, 0.15),
                    _rng.uniform(0.06, 0.12),
                    _rng.uniform(0.04, 0.10),
                    a,
                )
            else:
                dot["frameColor"] = (0.1, 0.08, 0.06, 0.0)


        self._cal_label.setText(text)

    def set_danger_alpha(self, alpha: float) -> None:
        """Set red vignette border opacity (0=off, 1=full danger)."""
        a = max(0.0, min(0.6, alpha * 0.6))
        for df in self._danger_frames:
            df["frameColor"] = (0.9, 0.08, 0.05, a)

    def update_hud(self, *, eyes_closed: bool, level: int, total_floors: int,
                   lives: int, time_left: float,
                   runes_held: int, runes_placed: int, runes_required: int,
                   score: int,
                   rocks: int, noise: int, bottles: int, lockpick: int,
                   active_slot: int,
                   notice: str, context_hint: str, player_hidden: bool,
                   difficulty_name: str, mutator_name: str,
                   danger_level: float = 0.0,
                   stamina: float = 1.0, sprinting: bool = False,
                   combo_mul: float = 1.0, combo_timer: float = 0.0,
                   fear_level: float = 0.0, peeking: bool = False,
                   exit_tile: tuple = (0, 0),
                   player_tile: tuple = (0, 0),
                   high_score: int = 0,
                   dir_indicator: tuple = (0.0, 0.0, 0.0, 0.0),
                   env_text: str = "") -> None:
        mode = "EYES CLOSED" if eyes_closed else "EYES OPEN"
        self._eye_label.setText(mode)
        self._eye_label.setFg(_C_RED if eyes_closed else _C_GREEN)

        placed_status = "EXIT OPEN" if runes_placed >= runes_required else "LOCKED"
        self._rune_label.setText(
            f"Runes {runes_placed}/{runes_required}  Held:{runes_held}  LP:{lockpick}  {placed_status}"
        )
        self._rune_label.setFg(
            _C_GREEN if runes_placed >= runes_required else _C_PURPLE
        )

        # Hotbar slots (3 slots)
        counts = [rocks, noise, bottles]
        for i in range(3):
            self._slot_labels[i].setText(f"{SLOT_NAMES[i]}:{counts[i]}")
            if i == active_slot:
                self._slot_frames[i]["frameColor"] = (0.18, 0.16, 0.06, 0.90)
                self._slot_labels[i].setFg(_C_ACCENT)
            else:
                self._slot_frames[i]["frameColor"] = (0.06, 0.07, 0.10, 0.85)
                self._slot_labels[i].setFg(_C_DIM)

        # Hint label (outside hotbar loop)
        if player_hidden:
            peek_hint = "  [SHIFT peek]" if not peeking else "  PEEKING"
            self._hint_label.setText(f"HIDDEN - E to leave  SPACE time{peek_hint}")
        else:
            sprint_hint = "  SPRINTING" if sprinting else ""
            self._hint_label.setText(f"F throw  E interact  Q lockpick{sprint_hint}")

        self._notice.setText(notice)
        self._context.setText(context_hint)
        self.set_danger_alpha(danger_level)

        # Stamina bar
        fill_w = 0.15 * max(0, min(1, stamina))
        self._stamina_fill["frameSize"] = (-fill_w, fill_w, -0.010, 0.010)
        if stamina < 0.25:
            self._stamina_fill["frameColor"] = (0.9, 0.25, 0.15, 0.85)
        elif sprinting:
            self._stamina_fill["frameColor"] = (0.95, 0.75, 0.15, 0.85)
        else:
            self._stamina_fill["frameColor"] = (0.2, 0.85, 0.4, 0.85)
        if sprinting:
            self._stamina_label.setText(f"SPRINT {stamina*100:.0f}%")
        else:
            self._stamina_label.setText(f"Stamina {stamina*100:.0f}%")

        # Combo display
        if combo_mul > 1.0 and combo_timer > 0:
            self._combo_label.setText(f"x{combo_mul:.1f} COMBO")
            self._combo_label.setFg(_C_ORANGE if combo_mul < 3.0 else _C_RED)
        else:
            self._combo_label.setText("")

        # Compass / exit direction
        dx = exit_tile[0] - player_tile[0]
        dy = exit_tile[1] - player_tile[1]
        dist = (abs(dx) + abs(dy))
        if dist > 0:
            import math
            angle = math.degrees(math.atan2(dx, dy))
            # Convert to compass direction (ASCII-safe arrows)
            if -22.5 <= angle < 22.5:
                direction = "N"
                arrow = "^ "
            elif 22.5 <= angle < 67.5:
                direction = "NE"
                arrow = "/^ "
            elif 67.5 <= angle < 112.5:
                direction = "E"
                arrow = "> "
            elif 112.5 <= angle < 157.5:
                direction = "SE"
                arrow = "\\v "
            elif angle >= 157.5 or angle < -157.5:
                direction = "S"
                arrow = "v "
            elif -157.5 <= angle < -112.5:
                direction = "SW"
                arrow = "/v "
            elif -112.5 <= angle < -67.5:
                direction = "W"
                arrow = "< "
            else:
                direction = "NW"
                arrow = "\\^ "
            self._compass_label.setText(f"EXIT {arrow}{direction} [{dist}]")
        else:
            self._compass_label.setText("EXIT HERE")

        # Fear indicator
        if fear_level > 0.3:
            dots = int(fear_level * 5)
            self._fear_label.setText("!" * dots)
            a = min(0.8, fear_level)
            self._fear_label.setFg((0.95, 0.15, 0.12, a))
        else:
            self._fear_label.setText("")

        # Feature 7: Directional danger indicator
        for i, df in enumerate(self._dir_frames):
            di_alpha = dir_indicator[i] if i < len(dir_indicator) else 0
            df["frameColor"] = (1.0, 0.35, 0.0, min(0.5, di_alpha))

        # Feature 11: Environmental text
        self._env_text.setText(env_text)

        # Feature 17: High score display
        if high_score > 0:
            hs_label = f"  |  Best: {high_score}"
        else:
            hs_label = ""
        self._stats_label.setText(
            f"Floor {level}/{total_floors}  |  "
            f"{difficulty_name} / {mutator_name}  |  "
            f"Lives {lives}  |  Time {time_left:05.1f}  |  Score {score}{hs_label}"
        )

    def update_minimap(self, *, walls: set, walkable: set,
                       explored: set, eyes_closed: bool,
                       runes: set, pedestals: dict,
                       closets: set, locked_doors: set,
                       player_tile: tuple, visible_enemies: list,
                       exit_tile: tuple, rocks_world: set,
                       investigating_tiles: list = None,
                       enemy_footprints: list = None,
                       sound_rings: list = None) -> None:
        """Fog-of-war minimap with investigation indicators, footprints, and sound rings."""
        if investigating_tiles is None:
            investigating_tiles = []
        if enemy_footprints is None:
            enemy_footprints = []
        if sound_rings is None:
            sound_rings = []
        s = self.minimap_scale
        img = self.minimap_img
        for y in range(WORLD_H):
            iy = WORLD_H - 1 - y
            for x in range(WORLD_W):
                if (x, y) not in explored:
                    r, g, b = 0.04, 0.04, 0.06
                elif (x, y) in walls:
                    r, g, b = 0.20, 0.22, 0.28
                else:
                    r, g, b = 0.10, 0.11, 0.14
                for dy in range(s):
                    for dx in range(s):
                        px = x * s + dx
                        py = iy * s + dy
                        if 0 <= px < img.getXSize() and 0 <= py < img.getYSize():
                            img.setXelA(px, py, r, g, b, 1.0)

        def _dot(tx: int, ty: int, cr: float, cg: float, cb: float,
                 size: int = 2) -> None:
            iy = WORLD_H - 1 - ty
            for dy2 in range(-size, size + 1):
                for dx2 in range(-size, size + 1):
                    px = tx * s + s // 2 + dx2
                    py = iy * s + s // 2 + dy2
                    if 0 <= px < img.getXSize() and 0 <= py < img.getYSize():
                        img.setXelA(px, py, cr, cg, cb, 1.0)

        if not eyes_closed:
            for t in runes:
                if t in explored:
                    _dot(t[0], t[1], 0.75, 0.45, 0.98)
            for t, filled in pedestals.items():
                if t in explored:
                    if filled:
                        _dot(t[0], t[1], 0.35, 0.90, 0.45)
                    else:
                        _dot(t[0], t[1], 0.50, 0.50, 0.55)
            for t in closets:
                if t in explored:
                    _dot(t[0], t[1], 0.2, 0.72, 0.28)
            for t in locked_doors:
                if t in explored:
                    _dot(t[0], t[1], 0.72, 0.45, 0.2)
            for t in rocks_world:
                if t in explored:
                    _dot(t[0], t[1], 0.55, 0.50, 0.42, 1)
            if exit_tile in explored:
                _dot(exit_tile[0], exit_tile[1], 1.0, 0.55, 0.12, 3)

            for enemy in visible_enemies:
                if enemy.tile in explored:
                    _dot(enemy.tile[0], enemy.tile[1], 0.94, 0.22, 0.22, 2)

            # Investigation targets (yellow dots)
            for it in investigating_tiles:
                if it in explored:
                    _dot(it[0], it[1], 0.95, 0.85, 0.15, 2)

        if eyes_closed and exit_tile in explored:
            _dot(exit_tile[0], exit_tile[1], 0.5, 0.3, 0.12, 2)

        # Enemy footprints (fading red/brown dots) — hidden when eyes closed
        if not eyes_closed:
            for fp in enemy_footprints:
                ftx, fty, age = int(fp[0]), int(fp[1]), fp[2]
                if (ftx, fty) in explored:
                    fade = max(0.05, 1.0 - age / 12.0)
                    _dot(ftx, fty, 0.6 * fade, 0.15 * fade, 0.1 * fade, 1)

        # Sound propagation rings (expanding circles) — hidden when eyes closed
        import math as _m
        if not eyes_closed:
            for sr in sound_rings:
                stx, sty, age, radius = int(sr[0]), int(sr[1]), sr[2], sr[3]
                if (stx, sty) not in explored:
                    continue
                fade = max(0.0, 1.0 - age / 2.0)
                ring_r = int(age / 2.0 * radius)
                if ring_r < 1:
                    ring_r = 1
                steps = max(8, ring_r * 4)
                for i in range(steps):
                    angle = 2 * _m.pi * i / steps
                    rx = stx + int(round(ring_r * _m.cos(angle)))
                    ry = sty + int(round(ring_r * _m.sin(angle)))
                    if (rx, ry) in explored:
                        _dot(rx, ry, 0.95 * fade, 0.85 * fade, 0.2 * fade, 0)

        _dot(player_tile[0], player_tile[1], 0.15, 0.95, 0.98, 3)

        self.minimap_tex.load(img)

    def destroy(self) -> None:
        for n in self._nodes:
            n.removeNode()
        self._nodes.clear()
