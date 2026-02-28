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
    # Body (tapered)
    quads.extend(_cone_quads(8, 0.14, 0.06, 0.055))
    # Neck (narrower)
    quads.extend(_cone_quads(8, 0.04, 0.03, 0.022, z_base=0.14))
    # Lip
    quads.extend(_cylinder_quads(8, 0.015, 0.028, z_base=0.18))
    return _build_geom(quads, "bottle")


def make_noisemaker() -> NodePath:
    quads: List[Tuple[Quad, Vec3]] = []
    # Main body
    quads.extend(_cylinder_quads(8, 0.1, 0.05))
    # Top cap ring
    quads.extend(_cylinder_quads(8, 0.015, 0.06, z_base=0.1))
    # Bottom ring
    quads.extend(_cylinder_quads(8, 0.012, 0.055, z_base=-0.012))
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

    # Dimensions — towering imposing figure, broad shoulders
    bw, bd, bh = 0.34, 0.20, 1.45
    base_z = 0.38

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
    quads.extend(_box_quads(-0.02, sw, -sd, sd, 0, sh))
    for tx in (sw - 0.01, sw - 0.035, sw - 0.06):
        quads.extend(_box_quads(tx, tx + 0.015, -sd, sd, -0.03, 0))
    ring_r = 0.04
    seg = 8
    for i in range(seg):
        a0 = 2 * math.pi * i / seg
        a1 = 2 * math.pi * ((i + 1) % seg) / seg
        ox = -0.02 - ring_r
        c0x, c0y = ox + math.cos(a0) * ring_r, math.sin(a0) * ring_r
        c1x, c1y = ox + math.cos(a1) * ring_r, math.sin(a1) * ring_r
        ir = ring_r * 0.55
        i0x, i0y = ox + math.cos(a0) * ir, math.sin(a0) * ir
        i1x, i1y = ox + math.cos(a1) * ir, math.sin(a1) * ir
        quads.append((((i0x, i0y, sh * 0.5), (c0x, c0y, sh * 0.5),
                       (c1x, c1y, sh * 0.5), (i1x, i1y, sh * 0.5)), (0, 0, 1)))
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
