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

        self._title_text = OnscreenText(
            text="SET IN STONE",
            pos=(0, 0.52), scale=0.14, fg=_C_ACCENT,
            shadow=(0, 0, 0, 0.8), shadowOffset=(0.04, 0.04),
            align=TextNode.ACenter, parent=self.title_root,
            font=None, mayChange=True,
        )
        self._subtitle = OnscreenText(
            text="A Game of Sight and Stone",
            pos=(0, 0.38), scale=0.048, fg=_C_DIM,
            align=TextNode.ACenter, parent=self.title_root,
            mayChange=True,
        )
        self._diff_text = OnscreenText(
            text="", pos=(0, 0.16), scale=0.045, fg=_C_WHITE,
            align=TextNode.ACenter, parent=self.title_root,
            mayChange=True,
        )
        self._mut_text = OnscreenText(
            text="", pos=(0, 0.08), scale=0.04, fg=_C_CYAN,
            align=TextNode.ACenter, parent=self.title_root,
            mayChange=True,
        )
        self._cam_status_text = OnscreenText(
            text="", pos=(0, -0.02), scale=0.032, fg=_C_GREEN,
            align=TextNode.ACenter, parent=self.title_root,
            mayChange=True,
        )
        self._start_text = OnscreenText(
            text=(
                "[ ENTER ] Start   |   [ N ] Skip Tutorial   |   [ H ] How-To Guide\n"
                "1/2/3 Difficulty   |   M Mutator   |   C Camera   |   B Calibrate"
            ),
            pos=(0, -0.12), scale=0.032, fg=_C_DIM,
            align=TextNode.ACenter, parent=self.title_root,
            mayChange=True,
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
            pos=(0, -0.30), scale=0.028, fg=_C_DIM,
            align=TextNode.ACenter, parent=self.title_root,
            mayChange=False,
        )
        self.title_root.hide()

        # ── how-to page ──
        self._howto_root = base.aspect2d.attachNewNode("howto_root")
        self._nodes.append(self._howto_root)
        _howto_bg = DirectFrame(
            frameColor=(0.03, 0.04, 0.06, 0.92),
            frameSize=(-1.6, 1.6, -1.0, 1.0),
            pos=(0, 0, 0),
            parent=self._howto_root,
        )
        OnscreenText(
            text="H O W   T O   P L A Y",
            pos=(0, 0.82), scale=0.09, fg=_C_ACCENT,
            shadow=(0, 0, 0, 0.9), shadowOffset=(0.03, 0.03),
            align=TextNode.ACenter, parent=self._howto_root,
        )
        OnscreenText(
            text=(
                "THE CURSE OF STONE\n"
                "Your eyes are your prison. Open them to scout — but you turn to\n"
                "stone, frozen in place. Close them (hold SPACE) to move freely,\n"
                "but enemies awaken when you cannot see.\n"
                "\n"
                "YOUR MISSION\n"
                "Find ancient runes hidden in the dungeon. Place them on stone\n"
                "pedestals by pressing E. Once all runes are set, reach the exit.\n"
            ),
            pos=(-1.1, 0.60), scale=0.032, fg=_C_WHITE,
            align=TextNode.ALeft, parent=self._howto_root,
            wordwrap=60,
        )
        OnscreenText(
            text=(
                "CONTROLS\n"
                "SPACE ........... Close eyes (hold to move freely)\n"
                "WASD ............ Walk (only while eyes closed)\n"
                "SHIFT ........... Sprint (drains stamina) / Peek in closet\n"
                "Mouse ........... Look around\n"
                "E ............... Hide in closet / Place rune on pedestal\n"
                "Q ............... Lockpick locked door\n"
                "F ............... Throw rock at enemy (stuns them)\n"
                "G ............... Throw distraction (bottle / noisemaker)\n"
                "TAB ............. Open crafting menu\n"
                "Z/V ............. Cycle recipes     X  Craft selected\n"
                "I ............... Inventory         P  Pause     R  Restart\n"
            ),
            pos=(-1.1, 0.20), scale=0.028, fg=_C_DIM,
            align=TextNode.ALeft, parent=self._howto_root,
        )
        OnscreenText(
            text=(
                "CRAFTING  (collect scrap + chemicals from the dungeon)\n"
                "  Noisemaker ...... 2 scrap ............. Lure enemies away\n"
                "  Adrenal Mix ..... 1 scrap + 1 chem .... Speed boost + stealth\n"
                "  Lockpick Kit .... 2 scrap + 1 chem .... Open locked doors\n"
            ),
            pos=(-1.1, -0.20), scale=0.028, fg=_C_CYAN,
            align=TextNode.ALeft, parent=self._howto_root,
        )
        OnscreenText(
            text=(
                "SURVIVAL TIPS\n"
                "  * Enemies ONLY move when your eyes are closed\n"
                "  * Enemies can only see in FRONT of them\n"
                "  * Hide in closets to stay safe — peek with SHIFT\n"
                "  * Throw rocks to stun enemies, distractions to lure them\n"
                "  * The minimap reveals areas you have explored\n"
                "  * Craft an Adrenal Mix for a burst of speed and brief stealth\n"
            ),
            pos=(-1.1, -0.42), scale=0.028, fg=_C_GREEN,
            align=TextNode.ALeft, parent=self._howto_root,
        )
        OnscreenText(
            text="[ ENTER ] Continue to Title Screen   |   Press H on title to return here",
            pos=(0, -0.82), scale=0.032, fg=_C_DIM,
            align=TextNode.ACenter, parent=self._howto_root,
        )
        self._howto_root.hide()

        # ── tutorial overlay ──
        self._tut_root = base.aspect2d.attachNewNode("tutorial")
        self._nodes.append(self._tut_root)
        self._tut_bg = DirectFrame(
            frameColor=(0.04, 0.05, 0.07, 0.80),
            frameSize=(-1.4, 1.4, -0.22, 0.22),
            pos=(0, 0, 0.78),
            parent=self._tut_root,
        )
        self._tut_title = OnscreenText(
            text="", pos=(0, 0.86), scale=0.055, fg=_C_ACCENT,
            shadow=(0, 0, 0, 0.8), shadowOffset=(0.03, 0.03),
            align=TextNode.ACenter, parent=self._tut_root, mayChange=True,
        )
        self._tut_hint = OnscreenText(
            text="", pos=(0, 0.72), scale=0.032, fg=_C_WHITE,
            align=TextNode.ACenter, parent=self._tut_root, mayChange=True,
        )
        self._tut_skip = OnscreenText(
            text="[ ENTER ] Continue   |   [ N ] Skip all tutorials",
            pos=(0, 0.60), scale=0.025, fg=_C_DIM,
            align=TextNode.ACenter, parent=self._tut_root, mayChange=False,
        )
        self._tut_root.hide()

        # ── gameplay HUD ──
        self.hud_root = base.aspect2d.attachNewNode("hud_root")
        self._nodes.append(self.hud_root)

        # top bar
        self._topbar = DirectFrame(
            frameColor=(0.04, 0.05, 0.07, 0.72),
            frameSize=(-2.0, 2.0, -0.065, 0.065),
            pos=(0, 0, 0.95),
            parent=self.hud_root,
        )
        self._eye_label = OnscreenText(
            text="", pos=(-1.65, 0.94), scale=0.038, fg=_C_ACCENT,
            align=TextNode.ALeft, parent=self.hud_root, mayChange=True,
        )
        self._stats_label = OnscreenText(
            text="", pos=(0, 0.94), scale=0.032, fg=_C_WHITE,
            align=TextNode.ACenter, parent=self.hud_root, mayChange=True,
        )
        self._rune_label = OnscreenText(
            text="", pos=(1.65, 0.94), scale=0.032, fg=_C_PURPLE,
            align=TextNode.ARight, parent=self.hud_root, mayChange=True,
        )

        # bottom bar
        self._botbar = DirectFrame(
            frameColor=(0.04, 0.05, 0.07, 0.65),
            frameSize=(-2.0, 2.0, -0.075, 0.075),
            pos=(0, 0, -0.94),
            parent=self.hud_root,
        )

        # hotbar slots (bottom center) — 3 slots now
        self._slot_frames: list = []
        self._slot_labels: list = []
        slot_w = 0.22
        total_w = slot_w * 3 + 0.03 * 2
        start_x = -total_w / 2 + slot_w / 2
        for i in range(3):
            sx = start_x + i * (slot_w + 0.03)
            frame = DirectFrame(
                frameColor=(0.08, 0.09, 0.12, 0.75),
                frameSize=(-slot_w / 2, slot_w / 2, -0.03, 0.03),
                pos=(sx, 0, -0.94),
                parent=self.hud_root,
            )
            label = OnscreenText(
                text="", pos=(sx, -0.955), scale=0.024, fg=_C_DIM,
                align=TextNode.ACenter, parent=self.hud_root, mayChange=True,
            )
            OnscreenText(
                text=str(i + 1), pos=(sx - slot_w / 2 + 0.02, -0.925),
                scale=0.018, fg=_C_DIM,
                align=TextNode.ALeft, parent=self.hud_root, mayChange=False,
            )
            self._slot_frames.append(frame)
            self._slot_labels.append(label)

        # hint at bottom right
        self._hint_label = OnscreenText(
            text="", pos=(1.65, -0.95), scale=0.025, fg=_C_DIM,
            align=TextNode.ARight, parent=self.hud_root, mayChange=True,
        )

        # centre notice
        self._notice = OnscreenText(
            text="", pos=(0, 0.3), scale=0.055, fg=_C_WHITE,
            shadow=(0, 0, 0, 0.7), shadowOffset=(0.03, 0.03),
            align=TextNode.ACenter, parent=self.hud_root, mayChange=True,
        )
        # context hint (near crosshair)
        self._context = OnscreenText(
            text="", pos=(0, -0.12), scale=0.035, fg=_C_ACCENT,
            align=TextNode.ACenter, parent=self.hud_root, mayChange=True,
        )
        # crosshair
        self._crosshair = OnscreenText(
            text="+", pos=(0, -0.015), scale=0.05, fg=(1, 1, 1, 0.45),
            align=TextNode.ACenter, parent=self.hud_root, mayChange=False,
        )

        # stamina bar (left side, below top bar)
        self._stamina_bg = DirectFrame(
            frameColor=(0.08, 0.08, 0.10, 0.65),
            frameSize=(-0.15, 0.15, -0.012, 0.012),
            pos=(-1.55, 0, 0.87),
            parent=self.hud_root,
        )
        self._stamina_fill = DirectFrame(
            frameColor=(0.2, 0.85, 0.4, 0.85),
            frameSize=(-0.15, 0.15, -0.010, 0.010),
            pos=(-1.55, 0, 0.87),
            parent=self.hud_root,
        )
        self._stamina_label = OnscreenText(
            text="SPRINT", pos=(-1.55, 0.855), scale=0.018, fg=_C_DIM,
            align=TextNode.ACenter, parent=self.hud_root, mayChange=True,
        )

        # combo display (below score in top bar area)
        self._combo_label = OnscreenText(
            text="", pos=(0, 0.895), scale=0.028, fg=_C_ORANGE,
            align=TextNode.ACenter, parent=self.hud_root, mayChange=True,
        )

        # compass / exit direction indicator
        self._compass_label = OnscreenText(
            text="", pos=(-1.65, 0.87), scale=0.024, fg=_C_CYAN,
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
            frameColor=(0.05, 0.06, 0.08, 0.72),
            frameSize=(-mm_w - 0.02, mm_w + 0.02, -mm_h - 0.02, mm_h + 0.02),
            pos=(1.28, 0, 0.68),
            parent=base.aspect2d,
        )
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

    # ── public API ───────────────────────────────────────────────────

    def show_title(self, diff_name: str, mut_name: str,
                   cam_status: str = "") -> None:
        self.title_root.show()
        self.hud_root.hide()
        self._overlay_root.hide()
        self._craft_root.hide()
        self._inv_root.hide()
        self._tut_root.hide()
        self._howto_root.hide()
        self.minimap_node.hide()
        self.minimap_back.hide()
        self._diff_text.setText(f"Difficulty: {diff_name}")
        self._mut_text.setText(f"Mutator: {mut_name}")
        self._cam_status_text.setText(cam_status)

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

    def hide_howto(self) -> None:
        self._howto_root.hide()

    def show_hud(self) -> None:
        self.title_root.hide()
        self._howto_root.hide()
        self.hud_root.show()
        self._overlay_root.hide()
        self.minimap_node.show()
        self.minimap_back.show()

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

    def set_calibration_text(self, text: str) -> None:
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
                self._slot_frames[i]["frameColor"] = (0.22, 0.20, 0.08, 0.85)
                self._slot_labels[i].setFg(_C_ACCENT)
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
