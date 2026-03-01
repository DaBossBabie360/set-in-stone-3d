"""Procedural 3-D meshes for Set In Stone 3D.
Every model is generated with raw Geom so we never depend on .egg/.bam files.
"""
from __future__ import annotations

import math
import random
from typing import List, Tuple

from panda3d.core import (
    Geom,
    GeomNode,
    GeomTriangles,
    GeomVertexData,
    GeomVertexFormat,
    GeomVertexWriter,
    NodePath,
)

Vec3 = Tuple[float, float, float]
Quad = Tuple[Vec3, Vec3, Vec3, Vec3]  # 4 verts, CCW winding


# ── helpers ──────────────────────────────────────────────────────────

def _add_quad(vertex: GeomVertexWriter, normal: GeomVertexWriter,
              tris: GeomTriangles, vi: int, quad: Quad, n: Vec3) -> int:
    for v in quad:
        vertex.addData3(*v)
        normal.addData3(*n)
    tris.addVertices(vi, vi + 1, vi + 2)
    tris.addVertices(vi, vi + 2, vi + 3)
    return vi + 4


def _build_geom(quads: List[Tuple[Quad, Vec3]], name: str = "mesh") -> NodePath:
    fmt = GeomVertexFormat.getV3n3()
    vdata = GeomVertexData(name, fmt, Geom.UHStatic)
    vdata.setNumRows(len(quads) * 4)
    vertex = GeomVertexWriter(vdata, "vertex")
    normal = GeomVertexWriter(vdata, "normal")
    tris = GeomTriangles(Geom.UHStatic)
    vi = 0
    for quad, n in quads:
        vi = _add_quad(vertex, normal, tris, vi, quad, n)
    geom = Geom(vdata)
    geom.addPrimitive(tris)
    gnode = GeomNode(name)
    gnode.addGeom(geom)
    return NodePath(gnode)


def _box_quads(x0: float, x1: float, y0: float, y1: float,
               z0: float, z1: float) -> List[Tuple[Quad, Vec3]]:
    """Return 6 face quads for an axis-aligned box."""
    return [
        (((x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)), (0, 0, 1)),
        (((x0, y1, z0), (x1, y1, z0), (x1, y0, z0), (x0, y0, z0)), (0, 0, -1)),
        (((x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)), (0, -1, 0)),
        (((x1, y1, z0), (x0, y1, z0), (x0, y1, z1), (x1, y1, z1)), (0, 1, 0)),
        (((x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1)), (1, 0, 0)),
        (((x0, y1, z0), (x0, y0, z0), (x0, y0, z1), (x0, y1, z1)), (-1, 0, 0)),
    ]


def _cylinder_quads(segments: int, height: float, radius: float,
                    z_base: float = 0.0, cx: float = 0.0,
                    cy: float = 0.0) -> List[Tuple[Quad, Vec3]]:
    """Return side quads for a cylinder at arbitrary position."""
    quads: List[Tuple[Quad, Vec3]] = []
    for i in range(segments):
        a0 = 2.0 * math.pi * i / segments
        a1 = 2.0 * math.pi * ((i + 1) % segments) / segments
        c0x, s0y = cx + math.cos(a0) * radius, cy + math.sin(a0) * radius
        c1x, s1y = cx + math.cos(a1) * radius, cy + math.sin(a1) * radius
        nx = (math.cos(a0) + math.cos(a1)) * 0.5
        ny = (math.sin(a0) + math.sin(a1)) * 0.5
        ln = math.hypot(nx, ny) or 1.0
        q: Quad = ((c0x, s0y, z_base), (c1x, s1y, z_base),
                   (c1x, s1y, z_base + height), (c0x, s0y, z_base + height))
        quads.append((q, (nx / ln, ny / ln, 0)))
    return quads


def _cone_quads(segments: int, height: float, r_bottom: float,
                r_top: float, z_base: float = 0.0) -> List[Tuple[Quad, Vec3]]:
    """Return side quads for a truncated cone / frustum."""
    quads: List[Tuple[Quad, Vec3]] = []
    for i in range(segments):
        a0 = 2.0 * math.pi * i / segments
        a1 = 2.0 * math.pi * ((i + 1) % segments) / segments
        b0x = math.cos(a0) * r_bottom; b0y = math.sin(a0) * r_bottom
        b1x = math.cos(a1) * r_bottom; b1y = math.sin(a1) * r_bottom
        t0x = math.cos(a0) * r_top;    t0y = math.sin(a0) * r_top
        t1x = math.cos(a1) * r_top;    t1y = math.sin(a1) * r_top
        nx = (math.cos(a0) + math.cos(a1)) * 0.5
        ny = (math.sin(a0) + math.sin(a1)) * 0.5
        ln = math.hypot(nx, ny) or 1.0
        q: Quad = ((b0x, b0y, z_base), (b1x, b1y, z_base),
                   (t1x, t1y, z_base + height), (t0x, t0y, z_base + height))
        quads.append((q, (nx / ln, ny / ln, 0)))
    return quads


# ── primitives ───────────────────────────────────────────────────────

def make_unit_cube() -> NodePath:
    return _build_geom(_box_quads(-0.5, 0.5, -0.5, 0.5, -0.5, 0.5), "cube")


def make_cylinder(segments: int = 12, height: float = 1.0, radius: float = 0.5) -> NodePath:
    return _build_geom(_cylinder_quads(segments, height, radius), "cylinder")


# ── furniture ────────────────────────────────────────────────────────

def make_table() -> NodePath:
    """Ornate wooden table with beveled top, carved apron, turned legs, and drawer."""
    quads: List[Tuple[Quad, Vec3]] = []
    tw, td, th = 0.8, 0.5, 0.04
    top_z = 0.7
    # Tabletop with slight overhang edge
    quads.extend(_box_quads(-tw, tw, -td, td, top_z, top_z + th))
    # Edge lip (thicker rim / bevel)
    rim = 0.015
    quads.extend(_box_quads(-tw - rim, tw + rim, -td - rim, td + rim, top_z - 0.02, top_z))
    # Under-bevel (chamfer detail)
    quads.extend(_box_quads(-tw + 0.01, tw - 0.01, -td + 0.01, td - 0.01,
                            top_z - 0.04, top_z - 0.02))
    # Apron rails (decorative skirt around underside)
    apron_h = 0.06
    apron_z = top_z - 0.04 - apron_h
    for sign_x in (-1, 1):
        quads.extend(_box_quads(sign_x * (tw - 0.01), sign_x * tw,
                                -td + 0.08, td - 0.08, apron_z, top_z - 0.04))
    for sign_y in (-1, 1):
        quads.extend(_box_quads(-tw + 0.08, tw - 0.08,
                                sign_y * (td - 0.01), sign_y * td,
                                apron_z, top_z - 0.04))
    # Decorative carved arch on front apron
    quads.extend(_box_quads(-0.12, 0.12, -td - 0.005, -td,
                            apron_z + 0.015, apron_z + apron_h - 0.015))
    # Center drawer under tabletop
    dw, dd, dh = 0.22, td - 0.05, 0.08
    drawer_z = top_z - 0.04 - dh
    quads.extend(_box_quads(-dw, dw, -dd, dd, drawer_z, top_z - 0.04))
    # Drawer face (slightly proud front panel)
    quads.extend(_box_quads(-dw + 0.02, dw - 0.02, -dd - 0.008, -dd,
                            drawer_z + 0.01, top_z - 0.05))
    # Drawer handle (knob)
    quads.extend(_box_quads(-0.025, 0.025, -dd - 0.018, -dd - 0.008,
                            drawer_z + dh * 0.4, drawer_z + dh * 0.6))
    # Legs with turned style (multi-section)
    leg_r = 0.04
    for lx, ly in ((-tw + 0.08, -td + 0.06), (tw - 0.08, -td + 0.06),
                   (-tw + 0.08, td - 0.06), (tw - 0.08, td - 0.06)):
        # Main shaft
        quads.extend(_box_quads(lx - leg_r, lx + leg_r,
                                ly - leg_r, ly + leg_r, 0.05, top_z - 0.04))
        # Turned bulge at mid height
        bulge = leg_r * 1.4
        quads.extend(_box_quads(lx - bulge, lx + bulge,
                                ly - bulge, ly + bulge,
                                top_z * 0.42, top_z * 0.50))
        # Turned ring near top
        quads.extend(_box_quads(lx - leg_r * 1.2, lx + leg_r * 1.2,
                                ly - leg_r * 1.2, ly + leg_r * 1.2,
                                top_z * 0.68, top_z * 0.72))
        # Foot pad at bottom
        quads.extend(_box_quads(lx - leg_r * 1.3, lx + leg_r * 1.3,
                                ly - leg_r * 1.3, ly + leg_r * 1.3,
                                0, 0.05))
    # H-stretcher (cross bracing between legs)
    brace_h = 0.025
    brace_z = top_z * 0.28
    for ly in (-td + 0.06, td - 0.06):
        quads.extend(_box_quads(-tw + 0.08, tw - 0.08, ly - 0.015, ly + 0.015,
                                brace_z, brace_z + brace_h))
    quads.extend(_box_quads(-0.015, 0.015, -td + 0.06, td - 0.06,
                            brace_z, brace_z + brace_h))
    return _build_geom(quads, "table")


def make_cabinet() -> NodePath:
    """Detailed cabinet with shelves, front trim, multi-tier crown, base feet, and dentils."""
    quads: List[Tuple[Quad, Vec3]] = []
    w, d, h = 0.4, 0.3, 1.6
    panel = 0.03
    # Back panel (inner + outer)
    quads.append((((-w, d - panel, 0), (w, d - panel, 0),
                   (w, d - panel, h), (-w, d - panel, h)), (0, -1, 0)))
    quads.append((((w, d, 0), (-w, d, 0), (-w, d, h), (w, d, h)), (0, 1, 0)))
    # Sides (inner + outer)
    quads.append((((-w, -d, 0), (-w, d, 0), (-w, d, h), (-w, -d, h)), (-1, 0, 0)))
    quads.append((((-w + panel, d, 0), (-w + panel, -d, 0),
                   (-w + panel, -d, h), (-w + panel, d, h)), (1, 0, 0)))
    quads.append((((w, d, 0), (w, -d, 0), (w, -d, h), (w, d, h)), (1, 0, 0)))
    quads.append((((w - panel, -d, 0), (w - panel, d, 0),
                   (w - panel, d, h), (w - panel, -d, h)), (-1, 0, 0)))
    # Top
    quads.append((((-w, -d, h), (w, -d, h), (w, d, h), (-w, d, h)), (0, 0, 1)))
    # Bottom
    quads.append((((-w, d, 0.03), (w, d, 0.03), (w, -d, 0.03), (-w, -d, 0.03)), (0, 0, 1)))
    # Shelves (5 shelves with front lip)
    for sz in (0.0, 0.32, 0.64, 0.96, 1.28):
        quads.append((((-w + panel, -d, sz + panel), (w - panel, -d, sz + panel),
                       (w - panel, d - panel, sz + panel),
                       (-w + panel, d - panel, sz + panel)), (0, 0, 1)))
        # Shelf front lip
        quads.extend(_box_quads(-w + panel, w - panel, -d - 0.005, -d,
                                sz + panel, sz + panel + 0.015))
    # Front trim strips (vertical edges)
    trim = 0.022
    for x_off in (-w, w - trim):
        quads.extend(_box_quads(x_off, x_off + trim, -d - 0.008, -d, 0, h))
    # Multi-tier crown moulding
    quads.extend(_box_quads(-w - 0.025, w + 0.025, -d - 0.025, d + 0.025, h, h + 0.02))
    quads.extend(_box_quads(-w - 0.015, w + 0.015, -d - 0.015, d + 0.015,
                            h + 0.02, h + 0.04))
    quads.extend(_box_quads(-w - 0.008, w + 0.008, -d - 0.008, d + 0.008,
                            h + 0.04, h + 0.05))
    # Dentil detail on crown (front face)
    for dx in range(-3, 4):
        cx = dx * 0.08
        quads.extend(_box_quads(cx - 0.02, cx + 0.02, -d - 0.028, -d - 0.018,
                                h + 0.005, h + 0.018))
    # Base moulding with corner feet
    quads.extend(_box_quads(-w - 0.015, w + 0.015, -d - 0.015, d + 0.015, 0, 0.04))
    for fx, fy in ((-w - 0.01, -d - 0.01), (w + 0.01, -d - 0.01),
                   (-w - 0.01, d + 0.01), (w + 0.01, d + 0.01)):
        quads.extend(_box_quads(fx - 0.025, fx + 0.025, fy - 0.025, fy + 0.025,
                                -0.015, 0.02))
    # Decorative recess panels on inner sides
    for sx in (-1, 1):
        quads.extend(_box_quads(sx * (w - panel - 0.01), sx * (w - panel),
                                -d + 0.05, d - 0.05, 0.15, h - 0.15))
    return _build_geom(quads, "cabinet")


def make_closet() -> NodePath:
    quads: List[Tuple[Quad, Vec3]] = []
    w, d, h = 0.55, 0.45, 2.1
    panel = 0.03
    # Back
    quads.append((((-w, d - panel, 0), (w, d - panel, 0),
                   (w, d - panel, h), (-w, d - panel, h)), (0, -1, 0)))
    # Back outer
    quads.append((((w, d, 0), (-w, d, 0), (-w, d, h), (w, d, h)), (0, 1, 0)))
    # Left inner + outer
    quads.append((((-w + panel, -d, 0), (-w + panel, d, 0),
                   (-w + panel, d, h), (-w + panel, -d, h)), (1, 0, 0)))
    quads.append((((-w, d, 0), (-w, -d, 0), (-w, -d, h), (-w, d, h)), (-1, 0, 0)))
    # Right inner + outer
    quads.append((((w - panel, d, 0), (w - panel, -d, 0),
                   (w - panel, -d, h), (w - panel, d, h)), (-1, 0, 0)))
    quads.append((((w, -d, 0), (w, d, 0), (w, d, h), (w, -d, h)), (1, 0, 0)))
    # Top
    quads.append((((-w, -d, h), (w, -d, h), (w, d, h), (-w, d, h)), (0, 0, 1)))
    # Crown moulding on top
    quads.extend(_box_quads(-w - 0.03, w + 0.03, -d - 0.03, d + 0.03, h, h + 0.05))
    quads.extend(_box_quads(-w - 0.02, w + 0.02, -d - 0.02, d + 0.02, h + 0.05, h + 0.07))
    # Base moulding
    quads.extend(_box_quads(-w - 0.02, w + 0.02, -d - 0.02, d + 0.02, 0, 0.06))
    # Doors with slight angle
    a = math.radians(25)
    door_w = w - panel
    dx = door_w * math.cos(a)
    dy = door_w * math.sin(a)
    # Left door
    quads.append((((-w + panel, -d, 0), (-w + panel + dx, -d - dy, 0),
                   (-w + panel + dx, -d - dy, h * 0.95), (-w + panel, -d, h * 0.95)),
                  (math.sin(a), -math.cos(a), 0)))
    # Right door
    quads.append((((w - panel, -d, 0), (w - panel - dx, -d - dy, 0),
                   (w - panel - dx, -d - dy, h * 0.95), (w - panel, -d, h * 0.95)),
                  (-math.sin(a), -math.cos(a), 0)))
    # Door handles (small knobs)
    handle_z = h * 0.45
    ha = math.radians(25)
    for sign in (-1, 1):
        hx = sign * 0.08
        door_x = (-w + panel + 0.15) if sign < 0 else (w - panel - 0.15)
        door_y = -d - 0.15 * math.sin(ha)
        quads.extend(_box_quads(door_x - 0.015, door_x + 0.015,
                                door_y - 0.02, door_y - 0.005,
                                handle_z - 0.015, handle_z + 0.015))
    # Internal shelf
    quads.extend(_box_quads(-w + panel + 0.02, w - panel - 0.02,
                            -d + 0.05, d - panel - 0.02, h * 0.5, h * 0.5 + 0.015))
    return _build_geom(quads, "closet")


def make_bottle() -> NodePath:
    quads: List[Tuple[Quad, Vec3]] = []
    # Base (flat bottom)
    quads.extend(_cylinder_quads(10, 0.008, 0.058, z_base=-0.008))
    # Body (tapered with wider base)
    quads.extend(_cone_quads(10, 0.06, 0.062, 0.060))
    quads.extend(_cone_quads(10, 0.08, 0.060, 0.055, z_base=0.06))
    # Shoulder taper
    quads.extend(_cone_quads(10, 0.03, 0.055, 0.032, z_base=0.14))
    # Neck (narrower)
    quads.extend(_cone_quads(10, 0.04, 0.030, 0.024, z_base=0.17))
    # Lip / rim
    quads.extend(_cylinder_quads(10, 0.012, 0.030, z_base=0.21))
    quads.extend(_cylinder_quads(10, 0.005, 0.026, z_base=0.222))
    # Label band (slightly raised)
    quads.extend(_cylinder_quads(10, 0.035, 0.063, z_base=0.06))
    return _build_geom(quads, "bottle")


def make_noisemaker() -> NodePath:
    quads: List[Tuple[Quad, Vec3]] = []
    # Main body (tin can shape)
    quads.extend(_cylinder_quads(10, 0.1, 0.05))
    # Top cap ring
    quads.extend(_cylinder_quads(10, 0.015, 0.06, z_base=0.1))
    # Bottom ring
    quads.extend(_cylinder_quads(10, 0.012, 0.055, z_base=-0.012))
    # Interior handle / striker rod
    quads.extend(_box_quads(-0.005, 0.005, -0.005, 0.005, 0.02, 0.09))
    # Side rivets (decorative bumps)
    for i in range(4):
        a = 2 * math.pi * i / 4
        rx = math.cos(a) * 0.052
        ry = math.sin(a) * 0.052
        quads.extend(_box_quads(rx - 0.008, rx + 0.008, ry - 0.008, ry + 0.008,
                                0.04, 0.06))
    # Top lid detail
    quads.extend(_box_quads(-0.03, 0.03, -0.03, 0.03, 0.112, 0.118))
    return _build_geom(quads, "noisemaker")


def make_enemy_model() -> NodePath:
    """Terrifying multi-colored humanoid horror monster.
    Returns a parent NodePath with separately-colored sub-meshes for:
    body (dark charcoal), ribs/bones (pale bone), eyes (glowing amber),
    teeth (off-white), horns (dark brown), claws (bone-pale), cloth (dark
    purple-brown), scars/details (deep crimson).  Each sub-mesh gets its
    own color via setColor in _place_enemy_mesh."""

    # Collect quads for different color groups
    body_q: List[Tuple[Quad, Vec3]] = []     # dark charcoal flesh
    bone_q: List[Tuple[Quad, Vec3]] = []     # pale bone / ribs
    eye_q: List[Tuple[Quad, Vec3]] = []      # glowing amber eyes
    teeth_q: List[Tuple[Quad, Vec3]] = []    # off-white teeth
    horn_q: List[Tuple[Quad, Vec3]] = []     # dark brown horns
    claw_q: List[Tuple[Quad, Vec3]] = []     # pale claw / fingers
    cloth_q: List[Tuple[Quad, Vec3]] = []    # tattered cloth
    scar_q: List[Tuple[Quad, Vec3]] = []     # crimson scars / details

    # Dimensions — towering imposing figure, broad shoulders, even taller
    bw, bd, bh = 0.38, 0.22, 1.85
    base_z = 0.40

    # === TORSO ===
    body_q.extend(_box_quads(-bw, bw, -bd, bd, base_z, base_z + bh))
    body_q.extend(_box_quads(-bw * 0.7, bw * 0.7, bd, bd + 0.06,
                             base_z + bh * 0.65, base_z + bh + 0.04))
    # Spine bumps
    for sp_z in (0.20, 0.35, 0.50, 0.65, 0.78):
        z = base_z + sp_z
        bone_q.extend(_box_quads(-0.03, 0.03, bd, bd + 0.025,
                                 z - 0.025, z + 0.025))

    # === EXPOSED RIBCAGE ===
    for rib_i in range(5):
        rz = base_z + 0.12 + rib_i * 0.13
        for side in (-1, 1):
            rx0 = side * 0.04
            rx1 = side * 0.18
            bone_q.extend(_box_quads(min(rx0, rx1), max(rx0, rx1),
                                     -bd - 0.008, -bd - 0.002,
                                     rz, rz + 0.018))
            rx2 = side * 0.22
            bone_q.extend(_box_quads(min(rx1, rx2), max(rx1, rx2),
                                     -bd - 0.006, -bd - 0.001,
                                     rz - 0.02, rz + 0.008))
    # Dark cavity behind ribs
    scar_q.extend(_box_quads(-0.12, 0.12, -bd + 0.02, -bd + 0.04,
                             base_z + 0.10, base_z + 0.65))

    # === HEAD ===
    hr = 0.13
    head_base = base_z + bh + 0.02
    head_top = head_base + 0.32
    body_q.extend(_cylinder_quads(10, 0.20, hr, z_base=head_base + 0.12))
    body_q.extend(_cylinder_quads(8, 0.12, hr * 0.85, z_base=head_base))
    body_q.extend(_box_quads(-hr * 0.5, hr * 0.5, -hr * 0.5, hr * 0.5,
                             head_top, head_top + 0.06))
    body_q.extend(_box_quads(-hr * 0.3, hr * 0.3, -hr * 0.3, hr * 0.3,
                             head_top + 0.06, head_top + 0.10))

    # === HORNS ===
    hx = -0.08
    for seg_i in range(4):
        z0 = head_top + seg_i * 0.06
        z1 = z0 + 0.06
        offset_y = seg_i * 0.02
        hsz = 0.02 - seg_i * 0.003
        horn_q.extend(_box_quads(hx - hsz, hx + hsz,
                                 offset_y - hsz, offset_y + hsz + 0.01,
                                 z0, z1))
    hx = 0.09
    for seg_i in range(2):
        z0 = head_top + seg_i * 0.055
        z1 = z0 + 0.055
        hsz = 0.022 - seg_i * 0.005
        horn_q.extend(_box_quads(hx - hsz, hx + hsz,
                                 -hsz, hsz + 0.008,
                                 z0, z1))
    horn_q.extend(_box_quads(hx - 0.01, hx + 0.012, -0.008, 0.01,
                             head_top + 0.11, head_top + 0.14))

    # === EYES (glowing amber) ===
    for ex in (-0.065, 0.065):
        body_q.extend(_box_quads(ex - 0.04, ex + 0.04,
                                 -hr - 0.015, -hr - 0.003,
                                 head_base + 0.16, head_base + 0.30))
        eye_q.extend(_box_quads(ex - 0.012, ex + 0.012,
                                -hr - 0.022, -hr - 0.016,
                                head_base + 0.21, head_base + 0.26))

    # === JAW / TEETH ===
    scar_q.extend(_box_quads(-0.08, 0.08, -hr - 0.008, -hr,
                             head_base - 0.02, head_base + 0.12))
    for tx in (-0.06, -0.03, 0.0, 0.03, 0.06):
        tw = 0.012
        teeth_q.extend(_box_quads(tx - tw, tx + tw,
                                  -hr - 0.018, -hr - 0.006,
                                  head_base + 0.08, head_base + 0.12))
    for tx in (-0.05, -0.015, 0.02, 0.055):
        tw = 0.010
        teeth_q.extend(_box_quads(tx - tw, tx + tw,
                                  -hr - 0.016, -hr - 0.005,
                                  head_base - 0.02, head_base + 0.02))
    body_q.extend(_box_quads(-0.06, 0.06, -hr - 0.012, -hr,
                             head_base - 0.05, head_base - 0.01))

    # === NECK ===
    body_q.extend(_cylinder_quads(6, 0.02, 0.055, z_base=base_z + bh))
    for sign in (-1, 1):
        body_q.extend(_box_quads(sign * 0.04, sign * 0.06,
                                 -0.02, 0.02,
                                 base_z + bh - 0.02, head_base + 0.04))

    # === LEGS (digitigrade) ===
    lw, ld = 0.10, 0.12
    for lx in (-bw + lw + 0.04, bw - lw - 0.04):
        body_q.extend(_box_quads(lx - lw, lx + lw, -ld, ld, 0.16, base_z))
        body_q.extend(_box_quads(lx - lw * 0.7, lx + lw * 0.7,
                                 -ld * 0.7, ld * 0.7, 0.02, 0.16))
        bone_q.extend(_box_quads(lx - lw * 0.5, lx + lw * 0.5,
                                 -ld - 0.015, -ld,
                                 0.13, 0.22))
        body_q.extend(_box_quads(lx - lw * 0.9, lx + lw * 0.9,
                                 -ld * 1.5, ld * 0.6, -0.02, 0.04))
        for tc in (-0.04, 0.04):
            claw_q.extend(_box_quads(lx + tc - 0.012, lx + tc + 0.012,
                                     -ld * 1.5 - 0.03, -ld * 1.5,
                                     -0.01, 0.015))

    # === ARMS (elongated with claws) ===
    arm_w = 0.065
    arm_d = 0.07
    for sign in (-1, 1):
        ax = sign * (bw + arm_w + 0.015)
        body_q.extend(_box_quads(ax - arm_w, ax + arm_w, -arm_d, arm_d,
                                 base_z + bh * 0.25, base_z + bh * 0.85))
        bone_q.extend(_box_quads(ax - arm_w * 0.7, ax + arm_w * 0.7,
                                 arm_d, arm_d + 0.02,
                                 base_z + bh * 0.22, base_z + bh * 0.30))
        body_q.extend(_box_quads(ax - arm_w * 0.6, ax + arm_w * 0.6,
                                 -arm_d * 0.65, arm_d * 0.65,
                                 0.08, base_z + bh * 0.25))
        body_q.extend(_box_quads(ax - arm_w * 0.45, ax + arm_w * 0.45,
                                 -arm_d * 0.5, arm_d * 0.5,
                                 0.04, 0.10))
        for fi, fx_off in enumerate((-0.025, 0.0, 0.025)):
            fx = ax + fx_off
            claw_q.extend(_box_quads(fx - 0.008, fx + 0.008,
                                     -0.008, 0.008,
                                     -0.06, 0.04))
            claw_q.extend(_box_quads(fx - 0.005, fx + 0.005,
                                     -0.012, 0.004,
                                     -0.10, -0.06))
        tx = ax - sign * 0.04
        claw_q.extend(_box_quads(tx - 0.007, tx + 0.007,
                                 -0.007, 0.007,
                                 -0.02, 0.05))

    # === SHOULDER SPIKES ===
    for sign in (-1, 1):
        sx = sign * (bw + 0.02)
        body_q.extend(_box_quads(sx - 0.04 if sign < 0 else sx,
                                 sx if sign < 0 else sx + 0.04,
                                 -bd - 0.02, bd + 0.02,
                                 base_z + bh * 0.78, base_z + bh * 0.95))
        spike_x = sx + sign * 0.02
        horn_q.extend(_box_quads(spike_x - 0.012, spike_x + 0.012,
                                 -0.012, 0.012,
                                 base_z + bh * 0.95, base_z + bh * 0.95 + 0.08))
        horn_q.extend(_box_quads(spike_x - 0.006, spike_x + 0.006,
                                 -0.006, 0.006,
                                 base_z + bh * 0.95 + 0.08, base_z + bh * 0.95 + 0.12))

    # === TATTERED CLOTH ===
    for strip_x in (-0.15, -0.05, 0.05, 0.15):
        sw = 0.025
        hang_z = base_z - 0.08
        cloth_q.extend(_box_quads(strip_x - sw, strip_x + sw,
                                  -bd - 0.003, -bd,
                                  hang_z, base_z + 0.05))

    # === CHEST SCAR ===
    scar_q.extend(_box_quads(-0.008, 0.008, -bd - 0.005, -bd - 0.001,
                             base_z + 0.25, base_z + 0.65))

    # === HUNCHED BACK / SPINE RIDGE ===
    for sp_i in range(7):
        sz = base_z + 0.10 + sp_i * 0.22
        sp_size = 0.035 - sp_i * 0.003
        bone_q.extend(_box_quads(-sp_size, sp_size, bd, bd + 0.035,
                                 sz - 0.02, sz + 0.025))
    # Dorsal plates (bony protrusions along upper back)
    for dp_i in range(4):
        dz = base_z + bh * 0.55 + dp_i * 0.12
        plate_h = 0.04 - dp_i * 0.008
        horn_q.extend(_box_quads(-0.015, 0.015, bd + 0.01, bd + 0.04,
                                 dz, dz + plate_h))

    # === EXTRA SHOULDER ARMOR / BONE PLATES ===
    for sign in (-1, 1):
        sx = sign * (bw + 0.01)
        # Layered shoulder plates
        bone_q.extend(_box_quads(sx - 0.05 if sign < 0 else sx,
                                 sx if sign < 0 else sx + 0.05,
                                 -bd * 0.8, bd * 0.8,
                                 base_z + bh * 0.82, base_z + bh * 0.90))
        # Extra outer spike
        horn_q.extend(_box_quads(sx + sign * 0.04 - 0.008, sx + sign * 0.04 + 0.008,
                                 -0.008, 0.008,
                                 base_z + bh * 0.90, base_z + bh * 0.90 + 0.10))

    # === VESTIGIAL TAIL / TENDRIL ===
    tail_w = 0.025
    for ti in range(5):
        tz = base_z - 0.05 - ti * 0.06
        tw = tail_w - ti * 0.004
        t_off = ti * 0.015
        body_q.extend(_box_quads(-tw, tw, bd + t_off, bd + t_off + 0.03,
                                 tz - 0.03, tz))

    # === ADDITIONAL TATTERED CLOTH STRIPS ===
    for strip_x in (-0.22, -0.10, 0.0, 0.10, 0.22):
        sw = 0.020
        hang_z = base_z - 0.12
        cloth_q.extend(_box_quads(strip_x - sw, strip_x + sw,
                                  bd - 0.003, bd,
                                  hang_z, base_z + 0.02))

    # === WRIST WRAPPINGS ===
    arm_w = 0.065
    for sign in (-1, 1):
        ax = sign * (bw + arm_w + 0.015)
        bone_q.extend(_box_quads(ax - arm_w * 0.55, ax + arm_w * 0.55,
                                 -0.045, 0.045,
                                 0.10, 0.16))

    # === BELLY WOUND / CAVITY ===
    scar_q.extend(_box_quads(-0.06, 0.06, -bd + 0.01, -bd + 0.04,
                             base_z + 0.35, base_z + 0.55))

    # Build parent with colored sub-meshes
    parent = NodePath("enemy_root")
    # (name, quads, R, G, B)
    parts = [
        ("body",  body_q,  0.22, 0.18, 0.16),   # dark charcoal flesh
        ("bone",  bone_q,  0.72, 0.68, 0.58),   # pale bone
        ("eye",   eye_q,   1.00, 0.75, 0.15),   # glowing amber
        ("teeth", teeth_q, 0.85, 0.82, 0.72),   # off-white
        ("horn",  horn_q,  0.30, 0.20, 0.12),   # dark brown
        ("claw",  claw_q,  0.78, 0.72, 0.60),   # pale bone claw
        ("cloth", cloth_q, 0.18, 0.12, 0.15),   # dark purple-brown
        ("scar",  scar_q,  0.55, 0.10, 0.08),   # deep crimson
    ]
    for name, qs, r, g, b in parts:
        if not qs:
            continue
        mesh = _build_geom(qs, f"enemy_{name}")
        child = mesh.copyTo(parent)
        child.setColor(r, g, b, 1.0)
        child.setTwoSided(True)
        child.setTextureOff(1)
        child.setLightOff(1)
    return parent


# ── new models ───────────────────────────────────────────────────────

def make_rock() -> NodePath:
    """Small throwable rock – slightly irregular box."""
    quads: List[Tuple[Quad, Vec3]] = []
    s = 0.055
    pts = [
        (-s * 1.1, -s * 0.9, -s * 0.7), (s * 0.9, -s * 1.1, -s * 0.8),
        (s * 1.0, s * 0.9, -s * 0.7), (-s * 0.9, s * 1.1, -s * 0.8),
        (-s * 0.9, -s * 1.0, s * 0.8), (s * 1.1, -s * 0.9, s * 0.7),
        (s * 0.9, s * 1.1, s * 0.8), (-s * 1.1, s * 0.9, s * 0.7),
    ]
    faces = [
        ([4, 5, 6, 7], (0, 0, 1)),
        ([3, 2, 1, 0], (0, 0, -1)),
        ([0, 1, 5, 4], (0, -1, 0)),
        ([2, 3, 7, 6], (0, 1, 0)),
        ([1, 2, 6, 5], (1, 0, 0)),
        ([3, 0, 4, 7], (-1, 0, 0)),
    ]
    for indices, n in faces:
        quad = tuple(pts[i] for i in indices)
        quads.append((quad, n))
    # Extra chip details
    quads.extend(_box_quads(-s * 0.3, s * 0.3, -s * 0.3, s * 0.3,
                            s * 0.7, s * 0.9))
    return _build_geom(quads, "rock")


def make_rune() -> NodePath:
    """Arcane rune tablet with glowing symbols — multi-colored parent NodePath.
    Stone slab body, dark border, glowing purple glyphs, cyan accent marks."""
    stone_q: List[Tuple[Quad, Vec3]] = []    # stone slab body
    glyph_q: List[Tuple[Quad, Vec3]] = []    # glowing arcane symbols
    border_q: List[Tuple[Quad, Vec3]] = []   # dark border frame
    mark_q: List[Tuple[Quad, Vec3]] = []     # glowing corner accents

    w, d, h = 0.12, 0.09, 0.045
    # Main slab
    stone_q.extend(_box_quads(-w, w, -d, d, 0, h))
    # Bevelled base
    bev = 0.018
    stone_q.extend(_box_quads(-w - bev, w + bev, -d - bev, d + bev, 0, bev))
    # Chamfered top edge
    stone_q.extend(_box_quads(-w + 0.005, w - 0.005, -d + 0.005, d - 0.005,
                              h, h + 0.003))

    # Raised border frame (darker stone)
    border = 0.014
    border_q.extend(_box_quads(-w - border, w + border, -d - border, -d, 0, h + 0.006))
    border_q.extend(_box_quads(-w - border, w + border, d, d + border, 0, h + 0.006))
    border_q.extend(_box_quads(-w - border, -w, -d, d, 0, h + 0.006))
    border_q.extend(_box_quads(w, w + border, -d, d, 0, h + 0.006))

    # Central arcane symbol — cross pattern (glowing)
    gw, gd = 0.018, 0.065
    glyph_q.extend(_box_quads(-gw, gw, -gd, gd, h - 0.003, h + 0.008))
    glyph_q.extend(_box_quads(-gd, gd, -gw, gw, h - 0.003, h + 0.008))
    # Diagonal slash marks (arcane energy lines)
    glyph_q.extend(_box_quads(-0.045, -0.012, -0.035, -0.008, h - 0.002, h + 0.007))
    glyph_q.extend(_box_quads(0.012, 0.045, 0.008, 0.035, h - 0.002, h + 0.007))
    glyph_q.extend(_box_quads(-0.045, -0.012, 0.008, 0.035, h - 0.002, h + 0.007))
    glyph_q.extend(_box_quads(0.012, 0.045, -0.035, -0.008, h - 0.002, h + 0.007))
    # Inner circle (approximated with small boxes)
    cr = 0.04
    for i in range(12):
        a = 2 * math.pi * i / 12
        cx = math.cos(a) * cr
        cy = math.sin(a) * cr
        glyph_q.extend(_box_quads(cx - 0.008, cx + 0.008, cy - 0.008, cy + 0.008,
                                  h - 0.001, h + 0.006))

    # Corner rune marks (glowing accent)
    bump = 0.015
    for cx, cy in ((-0.07, -0.055), (0.07, -0.055), (-0.07, 0.055), (0.07, 0.055)):
        mark_q.extend(_box_quads(cx - bump, cx + bump, cy - bump, cy + bump,
                                 h, h + 0.012))
    # Small dots between corners (cardinal directions)
    for cx, cy in ((0, -0.06), (0, 0.06), (-0.085, 0), (0.085, 0)):
        mark_q.extend(_box_quads(cx - 0.008, cx + 0.008, cy - 0.008, cy + 0.008,
                                 h, h + 0.009))
    # Rough bottom chips
    for cx, cy in ((-0.05, 0), (0.04, 0.03)):
        stone_q.extend(_box_quads(cx - 0.02, cx + 0.02, cy - 0.015, cy + 0.015,
                                  -0.006, 0))

    # Build parent with colored sub-meshes
    parent = NodePath("rune_root")
    parts = [
        ("stone",  stone_q,  0.50, 0.46, 0.42),   # warm gray stone
        ("border", border_q, 0.32, 0.28, 0.24),   # dark border
        ("glyph",  glyph_q,  0.70, 0.35, 0.95),   # glowing purple
        ("marks",  mark_q,   0.25, 0.80, 0.92),   # glowing cyan
    ]
    for name, qs, r, g, b in parts:
        if not qs:
            continue
        mesh = _build_geom(qs, f"rune_{name}")
        child = mesh.copyTo(parent)
        child.setColor(r, g, b, 1.0)
        child.setTwoSided(True)
        child.setTextureOff(1)
        child.setLightOff(1)
    return parent


def make_pedestal() -> NodePath:
    """Ornate stone pedestal with tiered base, fluted cylindrical shaft, capital, and basin.
    Returns a parent NodePath with colored sub-meshes (stone, bronze trim, basin)."""
    stone_q: List[Tuple[Quad, Vec3]] = []   # dark granite body
    trim_q: List[Tuple[Quad, Vec3]] = []    # bronze/brass accent
    basin_q: List[Tuple[Quad, Vec3]] = []   # lighter stone basin

    # --- Multi-tier base with chamfered edges ---
    stone_q.extend(_box_quads(-0.34, 0.34, -0.34, 0.34, 0, 0.03))
    trim_q.extend(_box_quads(-0.35, 0.35, -0.35, 0.35, 0.03, 0.045))
    stone_q.extend(_box_quads(-0.31, 0.31, -0.31, 0.31, 0.045, 0.085))
    trim_q.extend(_box_quads(-0.32, 0.32, -0.32, 0.32, 0.085, 0.095))
    stone_q.extend(_box_quads(-0.28, 0.28, -0.28, 0.28, 0.095, 0.13))

    # Corner ornament blocks on base
    for cx, cy in ((-0.30, -0.30), (0.30, -0.30), (-0.30, 0.30), (0.30, 0.30)):
        stone_q.extend(_box_quads(cx - 0.05, cx + 0.05, cy - 0.05, cy + 0.05,
                                  0, 0.12))
        trim_q.extend(_box_quads(cx - 0.02, cx + 0.02, cy - 0.02, cy + 0.02,
                                 0.12, 0.15))

    # --- Fluted cylindrical shaft ---
    stone_q.extend(_cylinder_quads(12, 0.56, 0.14, z_base=0.13))
    # Vertical fluting channels (8 grooves around shaft)
    for i in range(8):
        a = 2 * math.pi * i / 8
        gx = math.cos(a) * 0.15
        gy = math.sin(a) * 0.15
        stone_q.extend(_box_quads(gx - 0.018, gx + 0.018,
                                  gy - 0.007, gy + 0.007, 0.16, 0.66))
    # Decorative band rings at 1/3 and 2/3 of shaft
    for bz in (0.30, 0.50):
        trim_q.extend(_cylinder_quads(12, 0.025, 0.155, z_base=bz))

    # --- Capital (ornate top section) ---
    stone_q.extend(_cylinder_quads(12, 0.04, 0.16, z_base=0.69))
    trim_q.extend(_cylinder_quads(12, 0.025, 0.19, z_base=0.73))
    stone_q.extend(_box_quads(-0.22, 0.22, -0.22, 0.22, 0.755, 0.78))
    # Volute scrolls at corners of capital
    for cx, cy in ((-0.19, -0.19), (0.19, -0.19), (-0.19, 0.19), (0.19, 0.19)):
        trim_q.extend(_box_quads(cx - 0.03, cx + 0.03, cy - 0.03, cy + 0.03,
                                 0.73, 0.78))
        trim_q.extend(_box_quads(cx - 0.015, cx + 0.015, cy - 0.015, cy + 0.015,
                                 0.78, 0.81))

    # --- Top basin / platform ---
    basin_q.extend(_box_quads(-0.24, 0.24, -0.24, 0.24, 0.78, 0.84))
    # Raised basin rim
    basin_q.extend(_box_quads(-0.26, 0.26, -0.26, -0.22, 0.84, 0.87))
    basin_q.extend(_box_quads(-0.26, 0.26, 0.22, 0.26, 0.84, 0.87))
    basin_q.extend(_box_quads(-0.26, -0.22, -0.22, 0.22, 0.84, 0.87))
    basin_q.extend(_box_quads(0.22, 0.26, -0.22, 0.22, 0.84, 0.87))
    # Carved rune circle in basin (grooved ring on top surface)
    cr = 0.13
    for i in range(12):
        a = 2 * math.pi * i / 12
        cx = math.cos(a) * cr
        cy = math.sin(a) * cr
        trim_q.extend(_box_quads(cx - 0.012, cx + 0.012, cy - 0.012, cy + 0.012,
                                 0.83, 0.85))

    # Build parent with colored sub-meshes
    parent = NodePath("pedestal_root")
    parts = [
        ("stone", stone_q, 0.38, 0.36, 0.33),   # dark granite
        ("trim",  trim_q,  0.55, 0.42, 0.22),   # bronze/brass
        ("basin", basin_q, 0.48, 0.46, 0.42),   # lighter stone
    ]
    for name, qs, r, g, b in parts:
        if not qs:
            continue
        mesh = _build_geom(qs, f"pedestal_{name}")
        child = mesh.copyTo(parent)
        child.setColor(r, g, b, 1.0)
        child.setTwoSided(True)
        child.setTextureOff(1)
        child.setLightOff(1)
    return parent


def make_lantern() -> NodePath:
    """Ornate ceiling lantern with 8 bars, decorative crown/finial, chain links, and glow."""
    quads: List[Tuple[Quad, Vec3]] = []
    s = 0.06
    bh = 0.14
    bar = 0.008
    # 8 vertical bars (octagonal cage)
    for i in range(8):
        a = 2 * math.pi * i / 8
        x = math.cos(a) * s
        y = math.sin(a) * s
        quads.extend(_box_quads(x - bar, x + bar, y - bar, y + bar, 0, bh))
    # Bottom frame
    quads.extend(_box_quads(-s - bar, s + bar, -s - bar, s + bar, 0, bar * 2.5))
    # Bottom decorative finial (hanging tip)
    quads.extend(_box_quads(-bar * 1.5, bar * 1.5, -bar * 1.5, bar * 1.5,
                            -0.025, 0))
    quads.extend(_box_quads(-bar, bar, -bar, bar, -0.04, -0.025))
    # Top frame
    quads.extend(_box_quads(-s - bar, s + bar, -s - bar, s + bar,
                            bh - bar * 2.5, bh))
    # Decorative crown ring at top of cage
    quads.extend(_box_quads(-s - bar * 2, s + bar * 2, -s - bar * 2, s + bar * 2,
                            bh, bh + 0.012))
    # Mid-height cross bars (X-pattern)
    mid = bh * 0.5
    quads.extend(_box_quads(-s + bar, s - bar, -bar, bar, mid - bar, mid + bar))
    quads.extend(_box_quads(-bar, bar, -s + bar, s - bar, mid - bar, mid + bar))
    # Diagonal braces at mid height
    for i in range(4):
        a = 2 * math.pi * (i + 0.5) / 4
        dx = math.cos(a) * s * 0.5
        dy = math.sin(a) * s * 0.5
        quads.extend(_box_quads(dx - bar, dx + bar, dy - bar, dy + bar,
                                mid - 0.02, mid + 0.02))
    # Stem to ceiling (articulated with joint)
    quads.extend(_box_quads(-bar * 1.5, bar * 1.5, -bar * 1.5, bar * 1.5,
                            bh, bh + 0.02))
    quads.extend(_box_quads(-bar, bar, -bar, bar, bh + 0.02, bh + 0.08))
    quads.extend(_box_quads(-bar * 1.5, bar * 1.5, -bar * 1.5, bar * 1.5,
                            bh + 0.08, bh + 0.10))
    # Chain links (3 alternating orientation links)
    link_r = 0.018
    for ci in range(3):
        lz = bh + 0.10 + ci * 0.025
        if ci % 2 == 0:
            quads.extend(_box_quads(-link_r - bar, link_r + bar, -bar, bar,
                                    lz, lz + 0.022))
        else:
            quads.extend(_box_quads(-bar, bar, -link_r - bar, link_r + bar,
                                    lz, lz + 0.022))
    # Ceiling mounting plate
    quads.extend(_box_quads(-0.04, 0.04, -0.04, 0.04,
                            bh + 0.175, bh + 0.19))
    # Glow cube center (inner flame)
    gs = 0.038
    quads.extend(_box_quads(-gs, gs, -gs, gs, bh * 0.12, bh * 0.88))
    # Inner flame lick (smaller taller glow)
    quads.extend(_box_quads(-gs * 0.4, gs * 0.4, -gs * 0.4, gs * 0.4,
                            bh * 0.2, bh * 0.95))
    return _build_geom(quads, "lantern")


def make_question_mark() -> NodePath:
    """Floating '?' indicator for investigating enemies."""
    quads: List[Tuple[Quad, Vec3]] = []
    quads.extend(_box_quads(-0.02, 0.02, -0.005, 0.005, 0.08, 0.22))
    quads.extend(_box_quads(-0.02, 0.06, -0.005, 0.005, 0.22, 0.26))
    quads.extend(_box_quads(0.04, 0.08, -0.005, 0.005, 0.14, 0.26))
    quads.extend(_box_quads(-0.04, 0.08, -0.005, 0.005, 0.26, 0.30))
    quads.extend(_box_quads(-0.02, 0.02, -0.005, 0.005, 0.0, 0.04))
    return _build_geom(quads, "question_mark")


def make_exclamation() -> NodePath:
    """Floating '!' indicator for chasing enemies."""
    quads: List[Tuple[Quad, Vec3]] = []
    quads.extend(_box_quads(-0.025, 0.025, -0.005, 0.005, 0.08, 0.30))
    quads.extend(_box_quads(-0.025, 0.025, -0.005, 0.005, 0.0, 0.04))
    return _build_geom(quads, "exclamation")


def make_key_model() -> NodePath:
    quads: List[Tuple[Quad, Vec3]] = []
    sw, sd, sh = 0.12, 0.015, 0.025
    # Main shaft
    quads.extend(_box_quads(-0.02, sw, -sd, sd, 0, sh))
    # Decorative groove along shaft
    quads.extend(_box_quads(0.01, sw - 0.01, -sd - 0.003, sd + 0.003,
                            sh * 0.3, sh * 0.7))
    # 3 teeth (ward cuts)
    for tx in (sw - 0.01, sw - 0.035, sw - 0.06):
        quads.extend(_box_quads(tx, tx + 0.018, -sd, sd, -0.035, 0))
    # Extra small tooth
    quads.extend(_box_quads(sw - 0.075, sw - 0.06, -sd, sd, -0.02, 0))
    # Ring / bow (ornate with inner cutout approximation)
    ring_r = 0.045
    seg = 10
    for i in range(seg):
        a0 = 2 * math.pi * i / seg
        a1 = 2 * math.pi * ((i + 1) % seg) / seg
        ox = -0.02 - ring_r
        c0x, c0y = ox + math.cos(a0) * ring_r, math.sin(a0) * ring_r
        c1x, c1y = ox + math.cos(a1) * ring_r, math.sin(a1) * ring_r
        ir = ring_r * 0.50
        i0x, i0y = ox + math.cos(a0) * ir, math.sin(a0) * ir
        i1x, i1y = ox + math.cos(a1) * ir, math.sin(a1) * ir
        quads.append((((i0x, i0y, sh * 0.5), (c0x, c0y, sh * 0.5),
                       (c1x, c1y, sh * 0.5), (i1x, i1y, sh * 0.5)), (0, 0, 1)))
    # Decorative dot at top of bow
    quads.extend(_box_quads(-0.02 - ring_r - 0.01, -0.02 - ring_r + 0.01,
                            -0.01, 0.01, sh * 0.3, sh * 0.7))
    return _build_geom(quads, "key")


# ── screen overlay geometry ──────────────────────────────────────────

def make_crack_overlay() -> NodePath:
    """2D crack lines for stone petrification overlay. Returns a NodePath
    with flat quads in the -1..1 screen coordinate range (for aspect2d).
    Uses procedural random generation for natural-looking cracks each run."""
    import random as _rng
    quads: List[Tuple[Quad, Vec3]] = []

    def _random_crack_tree(sx: float, sy: float, angle: float,
                           length: float, depth: int,
                           segments: list) -> None:
        """Recursively grow a crack from (sx,sy) in given angle."""
        if depth <= 0 or length < 0.03:
            return
        n_segs = _rng.randint(2, 4)
        cx, cy = sx, sy
        seg_len = length / n_segs
        for _ in range(n_segs):
            # Jitter angle slightly each segment
            angle += _rng.uniform(-0.45, 0.45)
            ex = cx + math.cos(angle) * seg_len
            ey = cy + math.sin(angle) * seg_len
            # Clamp to screen bounds
            ex = max(-1.05, min(1.05, ex))
            ey = max(-1.05, min(1.05, ey))
            segments.append((cx, cy, ex, ey))
            cx, cy = ex, ey
            # Random branch
            if _rng.random() < 0.35 and depth > 1:
                branch_angle = angle + _rng.choice([-1, 1]) * _rng.uniform(0.4, 1.1)
                branch_len = length * _rng.uniform(0.25, 0.5)
                _random_crack_tree(cx, cy, branch_angle, branch_len,
                                   depth - 1, segments)

    cracks: list = []

    # Major crack networks originating from screen edges/corners
    origins = [
        # (x, y, base_angle, length, depth)
        (0.65 + _rng.uniform(-0.15, 0.15), 0.90 + _rng.uniform(-0.08, 0.02),
         -2.2 + _rng.uniform(-0.3, 0.3), _rng.uniform(0.6, 1.0), 3),
        (-0.75 + _rng.uniform(-0.1, 0.1), 0.85 + _rng.uniform(-0.08, 0.02),
         -0.8 + _rng.uniform(-0.3, 0.3), _rng.uniform(0.5, 0.9), 3),
        (-0.85 + _rng.uniform(-0.1, 0.05), -0.55 + _rng.uniform(-0.1, 0.1),
         0.5 + _rng.uniform(-0.3, 0.3), _rng.uniform(0.4, 0.7), 3),
        (0.80 + _rng.uniform(-0.1, 0.1), -0.65 + _rng.uniform(-0.1, 0.1),
         2.3 + _rng.uniform(-0.3, 0.3), _rng.uniform(0.5, 0.8), 3),
        # Spider web near center
        (_rng.uniform(-0.15, 0.15), _rng.uniform(-0.15, 0.15),
         _rng.uniform(0, 6.28), _rng.uniform(0.3, 0.5), 2),
        # Extra edge cracks
        (-0.90 + _rng.uniform(-0.05, 0.05), _rng.uniform(-0.3, 0.3),
         _rng.uniform(-0.6, 0.6), _rng.uniform(0.2, 0.45), 2),
        (_rng.uniform(-0.2, 0.2), -0.85 + _rng.uniform(-0.1, 0.05),
         _rng.uniform(1.0, 2.1), _rng.uniform(0.3, 0.55), 2),
    ]
    for ox, oy, ang, ln, dep in origins:
        _random_crack_tree(ox, oy, ang, ln, dep, cracks)

    # Build quads from segments with varied thickness
    for x0, y0, x1, y1 in cracks:
        dx = x1 - x0
        dy = y1 - y0
        seg_len = math.hypot(dx, dy) or 1e-6
        thickness = _rng.uniform(0.002, 0.005)
        nx = -dy / seg_len * thickness
        ny = dx / seg_len * thickness
        # Taper: thicker at start, thinner at end
        taper = _rng.uniform(0.4, 0.8)
        nx2 = nx * taper
        ny2 = ny * taper
        q: Quad = (
            (x0 + nx, 0, y0 + ny),
            (x0 - nx, 0, y0 - ny),
            (x1 - nx2, 0, y1 - ny2),
            (x1 + nx2, 0, y1 + ny2),
        )
        quads.append((q, (0, -1, 0)))

    return _build_geom(quads, "cracks")

# ── Ultimate Upgrade Models ──────────────────────────────────────────

def make_spike_trap() -> NodePath:
    """Pressure plate with retractable spike trap."""
    parent = NodePath("spike_trap")

    # Base plate (pressure plate) — dark iron
    plate_q = _box_quads(-0.38, 0.38, -0.38, 0.38, 0.0, 0.04)
    plate = _build_geom(plate_q, "plate")
    plate.reparentTo(parent)
    plate.setColor(0.25, 0.22, 0.20, 1)

    # Plate edge bevel
    for ox, oy in [(-0.38, 0), (0.38, 0), (0, -0.38), (0, 0.38)]:
        edge = _build_geom(_box_quads(
            ox - 0.02, ox + 0.02, oy - 0.38, oy + 0.38, 0.01, 0.05
        ) if abs(ox) > 0.01 else _box_quads(
            ox - 0.38, ox + 0.38, oy - 0.02, oy + 0.02, 0.01, 0.05
        ), "edge")
        edge.reparentTo(parent)
        edge.setColor(0.18, 0.16, 0.14, 1)

    # Spike slots (4 spikes in a grid pattern)
    for sx, sy in [(-0.15, -0.15), (0.15, -0.15), (-0.15, 0.15), (0.15, 0.15)]:
        slot = _build_geom(_box_quads(sx - 0.025, sx + 0.025,
                                       sy - 0.025, sy + 0.025,
                                       0.04, 0.06), "slot")
        slot.reparentTo(parent)
        slot.setColor(0.10, 0.08, 0.06, 1)

        # Spike (starts retracted, animated in game)
        spike_q = []
        spike_q.extend(_box_quads(sx - 0.018, sx + 0.018,
                                   sy - 0.018, sy + 0.018,
                                   0.06, 0.35))
        # Spike tip (tapered)
        spike_q.extend(_box_quads(sx - 0.010, sx + 0.010,
                                   sy - 0.010, sy + 0.010,
                                   0.35, 0.48))
        spike_q.extend(_box_quads(sx - 0.004, sx + 0.004,
                                   sy - 0.004, sy + 0.004,
                                   0.48, 0.55))
        spike = _build_geom(spike_q, "spike")
        spike.reparentTo(parent)
        spike.setColor(0.55, 0.52, 0.48, 1)

    return parent


def make_torch() -> NodePath:
    """Wall-mounted torch with bracket and flame."""
    parent = NodePath("torch")

    # Wall bracket (L-shaped mount)
    bracket_q = []
    # Vertical mount plate
    bracket_q.extend(_box_quads(-0.025, 0.025, -0.02, 0.0, -0.08, 0.12))
    # Horizontal arm
    bracket_q.extend(_box_quads(-0.018, 0.018, 0.0, 0.15, -0.01, 0.02))
    bracket = _build_geom(bracket_q, "bracket")
    bracket.reparentTo(parent)
    bracket.setColor(0.22, 0.18, 0.12, 1)

    # Torch handle (cylinder-like from boxes)
    handle_q = []
    handle_q.extend(_box_quads(-0.022, 0.022, 0.10, 0.16, -0.022, 0.30))
    # Wrapped section
    for wz in [0.04, 0.10, 0.16, 0.22]:
        handle_q.extend(_box_quads(-0.028, 0.028, 0.09, 0.17, wz, wz + 0.025))
    handle = _build_geom(handle_q, "handle")
    handle.reparentTo(parent)
    handle.setColor(0.30, 0.20, 0.10, 1)

    # Flame (layered glowing boxes)
    flame_q = []
    # Inner flame core (bright)
    flame_q.extend(_box_quads(-0.025, 0.025, 0.105, 0.155, 0.30, 0.42))
    flame = _build_geom(flame_q, "flame_core")
    flame.reparentTo(parent)
    flame.setColor(1.0, 0.85, 0.25, 1)

    # Outer flame glow
    glow_q = _box_quads(-0.04, 0.04, 0.09, 0.17, 0.28, 0.48)
    glow = _build_geom(glow_q, "flame_glow")
    glow.reparentTo(parent)
    glow.setColor(1.0, 0.55, 0.12, 0.5)
    glow.setTransparency(1)

    # Top flame tip
    tip_q = _box_quads(-0.015, 0.015, 0.11, 0.15, 0.42, 0.54)
    tip = _build_geom(tip_q, "flame_tip")
    tip.reparentTo(parent)
    tip.setColor(1.0, 0.35, 0.05, 0.6)
    tip.setTransparency(1)

    return parent


def make_rat() -> NodePath:
    """Tiny rat model for ambient creatures."""
    parent = NodePath("rat")

    # Body (elongated oval-ish)
    body_q = _box_quads(-0.035, 0.035, -0.06, 0.06, 0.01, 0.04)
    body = _build_geom(body_q, "body")
    body.reparentTo(parent)
    body.setColor(0.25, 0.20, 0.16, 1)

    # Head
    head_q = _box_quads(-0.022, 0.022, 0.06, 0.09, 0.015, 0.042)
    head = _build_geom(head_q, "head")
    head.reparentTo(parent)
    head.setColor(0.28, 0.22, 0.18, 1)

    # Snout
    snout_q = _box_quads(-0.012, 0.012, 0.09, 0.105, 0.018, 0.032)
    snout = _build_geom(snout_q, "snout")
    snout.reparentTo(parent)
    snout.setColor(0.35, 0.28, 0.24, 1)

    # Ears
    for ex in [-0.02, 0.02]:
        ear_q = _box_quads(ex - 0.008, ex + 0.008, 0.065, 0.075, 0.042, 0.058)
        ear = _build_geom(ear_q, "ear")
        ear.reparentTo(parent)
        ear.setColor(0.38, 0.28, 0.24, 1)

    # Tail (segmented)
    for i in range(4):
        seg_y = -0.06 - i * 0.035
        thickness = 0.006 - i * 0.001
        tail_q = _box_quads(-thickness, thickness, seg_y - 0.035, seg_y,
                             0.015, 0.020 + i * 0.002)
        tail = _build_geom(tail_q, "tail")
        tail.reparentTo(parent)
        tail.setColor(0.35, 0.28, 0.22, 1)

    # Legs (tiny)
    for lx, ly in [(-0.03, -0.03), (0.03, -0.03), (-0.03, 0.03), (0.03, 0.03)]:
        leg_q = _box_quads(lx - 0.006, lx + 0.006, ly - 0.006, ly + 0.006, 0, 0.012)
        leg = _build_geom(leg_q, "leg")
        leg.reparentTo(parent)
        leg.setColor(0.22, 0.18, 0.14, 1)

    # Eyes (tiny bright spots)
    for ex in [-0.015, 0.015]:
        eye_q = _box_quads(ex - 0.004, ex + 0.004, 0.085, 0.092, 0.032, 0.038)
        eye = _build_geom(eye_q, "eye")
        eye.reparentTo(parent)
        eye.setColor(0.15, 0.10, 0.08, 1)

    return parent


def make_bat() -> NodePath:
    """Small bat model for ambient flying creatures."""
    parent = NodePath("bat")

    # Body (small, dark)
    body_q = _box_quads(-0.018, 0.018, -0.025, 0.025, -0.012, 0.012)
    body = _build_geom(body_q, "body")
    body.reparentTo(parent)
    body.setColor(0.12, 0.10, 0.08, 1)

    # Head
    head_q = _box_quads(-0.014, 0.014, 0.025, 0.042, -0.008, 0.010)
    head = _build_geom(head_q, "head")
    head.reparentTo(parent)
    head.setColor(0.15, 0.12, 0.10, 1)

    # Ears (pointed)
    for ex in [-0.008, 0.008]:
        ear_q = _box_quads(ex - 0.004, ex + 0.004, 0.032, 0.038, 0.010, 0.025)
        ear = _build_geom(ear_q, "ear")
        ear.reparentTo(parent)
        ear.setColor(0.12, 0.10, 0.08, 1)

    # Wings (wide, thin, attached at body sides)
    for side in [-1, 1]:
        # Inner wing segment
        w1_q = _box_quads(side * 0.018, side * 0.10,
                           -0.02, 0.02, -0.003, 0.003)
        w1 = _build_geom(w1_q, "wing_inner")
        w1.reparentTo(parent)
        w1.setColor(0.10, 0.08, 0.06, 0.8)
        w1.setTransparency(1)

        # Outer wing segment
        w2_q = _box_quads(side * 0.10, side * 0.16,
                           -0.015, 0.01, -0.002, 0.002)
        w2 = _build_geom(w2_q, "wing_outer")
        w2.reparentTo(parent)
        w2.setColor(0.10, 0.08, 0.06, 0.6)
        w2.setTransparency(1)

        # Wing membrane ribs
        for rib_off in [0.04, 0.07, 0.12]:
            rib_q = _box_quads(side * rib_off - 0.002, side * rib_off + 0.002,
                                -0.018, 0.015, -0.002, 0.002)
            rib = _build_geom(rib_q, "rib")
            rib.reparentTo(parent)
            rib.setColor(0.15, 0.12, 0.10, 1)

    # Eyes (tiny red glints)
    for ex in [-0.008, 0.008]:
        eye_q = _box_quads(ex - 0.003, ex + 0.003, 0.040, 0.045, 0.002, 0.008)
        eye = _build_geom(eye_q, "eye")
        eye.reparentTo(parent)
        eye.setColor(0.80, 0.15, 0.08, 1)

    return parent


# ── quality polish models ────────────────────────────────────────────

def make_scroll() -> NodePath:
    """Decorative parchment scroll for lore notes — rolled ends + flat body."""
    parent = NodePath("scroll")

    # Flat parchment body
    body_q = _box_quads(-0.10, 0.10, -0.06, 0.06, 0.0, 0.004)
    body = _build_geom(body_q, "body")
    body.reparentTo(parent)
    body.setColor(0.82, 0.76, 0.58, 1)

    # Rolled top end (cylinder)
    roll_top = _cylinder_quads(8, 0.22, 0.012, z_base=0.002, cy=0.06)
    rt = _build_geom(roll_top, "roll_top")
    rt.reparentTo(parent)
    rt.setPos(-0.11, 0, 0)
    rt.setR(90)
    rt.setColor(0.75, 0.68, 0.50, 1)

    # Rolled bottom end (cylinder)
    roll_bot = _cylinder_quads(8, 0.22, 0.012, z_base=0.002, cy=-0.06)
    rb = _build_geom(roll_bot, "roll_bot")
    rb.reparentTo(parent)
    rb.setPos(-0.11, 0, 0)
    rb.setR(90)
    rb.setColor(0.75, 0.68, 0.50, 1)

    # Ink marks (3 thin dark lines representing text)
    for i, y_off in enumerate([-0.025, 0.0, 0.025]):
        w = 0.06 - i * 0.01
        mark_q = _box_quads(-w, w, y_off - 0.003, y_off + 0.003,
                             0.005, 0.006)
        mk = _build_geom(mark_q, f"ink{i}")
        mk.reparentTo(parent)
        mk.setColor(0.25, 0.18, 0.10, 0.7)

    # Wax seal (small red circle)
    seal = _cylinder_quads(6, 0.005, 0.015, z_base=0.004, cx=0.06, cy=-0.03)
    s = _build_geom(seal, "seal")
    s.reparentTo(parent)
    s.setColor(0.72, 0.12, 0.08, 1)

    return parent


def make_pillar() -> NodePath:
    """Stone column pillar for wall intersections — base + fluted shaft + capital."""
    parent = NodePath("pillar")

    # Square base plinth
    base_q = _box_quads(-0.12, 0.12, -0.12, 0.12, 0.0, 0.15)
    base = _build_geom(base_q, "base")
    base.reparentTo(parent)
    base.setColor(0.25, 0.21, 0.17, 1)

    # Main shaft (cylinder with grooves implied by low segment count)
    shaft = _cylinder_quads(8, 2.7, 0.08, z_base=0.15)
    sh = _build_geom(shaft, "shaft")
    sh.reparentTo(parent)
    sh.setColor(0.32, 0.27, 0.22, 1)

    # Capital block (wider top piece)
    cap_q = _box_quads(-0.11, 0.11, -0.11, 0.11, 2.85, 3.05)
    cap = _build_geom(cap_q, "capital")
    cap.reparentTo(parent)
    cap.setColor(0.28, 0.24, 0.19, 1)

    # Capital transition bevel
    bevel_q = _box_quads(-0.095, 0.095, -0.095, 0.095, 2.80, 2.85)
    bv = _build_geom(bevel_q, "bevel")
    bv.reparentTo(parent)
    bv.setColor(0.30, 0.26, 0.21, 1)

    return parent


def make_cobweb() -> NodePath:
    """Corner cobweb — triangular web fan with radial threads."""
    parent = NodePath("cobweb")

    # Main triangular web (2 thin triangular planes)
    quads: list = []
    # Fan-like web from corner (0,0,WH) outward
    n_strands = 5
    web_size = 0.45
    for i in range(n_strands):
        a0 = (math.pi / 2) * i / n_strands
        a1 = (math.pi / 2) * (i + 1) / n_strands
        x0 = math.cos(a0) * web_size
        z0 = -math.sin(a0) * web_size
        x1 = math.cos(a1) * web_size
        z1 = -math.sin(a1) * web_size
        # Thread strand (thin quad from origin to edge)
        t = 0.004
        quads.append((
            ((0, -t, 0), (x0, -t, z0), (x0, t, z0), (0, t, 0)),
            (0, 0, 1),
        ))
        # Cross-strand connecting consecutive radials
        quads.append((
            ((x0, -t, z0), (x1, -t, z1), (x1, t, z1), (x0, t, z0)),
            (0, 0, 1),
        ))

    web = _build_geom(quads, "web")
    web.reparentTo(parent)
    web.setColor(0.65, 0.62, 0.58, 0.25)
    web.setTransparency(1)

    return parent


def make_archway() -> NodePath:
    """Exit archway portal — two pillars + curved arch top."""
    parent = NodePath("archway")

    # Left pillar
    lp_q = _box_quads(-0.50, -0.35, -0.08, 0.08, 0.0, 2.8)
    lp = _build_geom(lp_q, "left_pil")
    lp.reparentTo(parent)
    lp.setColor(0.35, 0.28, 0.18, 1)

    # Right pillar
    rp_q = _box_quads(0.35, 0.50, -0.08, 0.08, 0.0, 2.8)
    rp = _build_geom(rp_q, "right_pil")
    rp.reparentTo(parent)
    rp.setColor(0.35, 0.28, 0.18, 1)

    # Arch top (series of boxes forming a curved arch)
    n_seg = 8
    for i in range(n_seg + 1):
        angle = math.pi * i / n_seg
        x = math.cos(angle) * 0.42
        z = 2.8 + math.sin(angle) * 0.35
        q = _box_quads(x - 0.06, x + 0.06, -0.08, 0.08, z - 0.05, z + 0.05)
        seg = _build_geom(q, f"arch_{i}")
        seg.reparentTo(parent)
        seg.setColor(0.38, 0.30, 0.20, 1)

    # Keystone (center top, slightly larger)
    ks_q = _box_quads(-0.07, 0.07, -0.09, 0.09, 3.10, 3.22)
    ks = _build_geom(ks_q, "keystone")
    ks.reparentTo(parent)
    ks.setColor(0.45, 0.35, 0.22, 1)

    # Inner rune glyph on keystone
    gl_q = _box_quads(-0.03, 0.03, -0.095, -0.09, 3.12, 3.18)
    gl = _build_geom(gl_q, "glyph")
    gl.reparentTo(parent)
    gl.setColor(0.60, 0.35, 0.85, 0.8)

    # Base trim on both pillars
    for x0, x1 in [(-0.53, -0.32), (0.32, 0.53)]:
        bt_q = _box_quads(x0, x1, -0.10, 0.10, 0.0, 0.08)
        bt = _build_geom(bt_q, "base_trim")
        bt.reparentTo(parent)
        bt.setColor(0.25, 0.20, 0.14, 1)

    return parent


def make_debris() -> NodePath:
    """Small floor rubble — a few irregular stone chunks."""
    parent = NodePath("debris")

    chunks = [
        (-0.06, -0.03, 0.04, 0.025),
        (0.03, 0.04, 0.035, 0.02),
        (-0.02, 0.06, 0.03, 0.018),
        (0.07, -0.05, 0.028, 0.015),
    ]
    for i, (cx, cy, sz, h) in enumerate(chunks):
        q = _box_quads(cx - sz, cx + sz, cy - sz * 0.8, cy + sz * 0.8,
                       0.0, h)
        chunk = _build_geom(q, f"chunk{i}")
        chunk.reparentTo(parent)
        shade = 0.22 + random.uniform(-0.04, 0.04)
        chunk.setColor(shade, shade * 0.9, shade * 0.8, 1)

    return parent


def make_doorframe() -> NodePath:
    """Door frame surround — two thick jambs + lintel header."""
    parent = NodePath("doorframe")
    HT = 1.0  # half tile (will be scaled by caller)
    WH = 3.2  # wall height

    # Left jamb
    lj_q = _box_quads(-HT - 0.06, -HT + 0.06, -0.10, 0.10, 0.0, WH)
    lj = _build_geom(lj_q, "left_jamb")
    lj.reparentTo(parent)
    lj.setColor(0.22, 0.15, 0.08, 1)

    # Right jamb
    rj_q = _box_quads(HT - 0.06, HT + 0.06, -0.10, 0.10, 0.0, WH)
    rj = _build_geom(rj_q, "right_jamb")
    rj.reparentTo(parent)
    rj.setColor(0.22, 0.15, 0.08, 1)

    # Lintel (top crossbar)
    lt_q = _box_quads(-HT - 0.06, HT + 0.06, -0.10, 0.10,
                      WH - 0.12, WH + 0.02)
    lt = _build_geom(lt_q, "lintel")
    lt.reparentTo(parent)
    lt.setColor(0.24, 0.17, 0.09, 1)

    # Threshold (floor strip)
    th_q = _box_quads(-HT, HT, -0.12, 0.12, 0.0, 0.03)
    th = _build_geom(th_q, "threshold")
    th.reparentTo(parent)
    th.setColor(0.18, 0.13, 0.07, 1)

    return parent