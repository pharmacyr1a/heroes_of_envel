"""16-bit Pixel Art generator for Level 20: Mothership (v0.20.0!).
Generates:
- `exo_broken.png` (58x52 — Chupacabra's wrecked scrap-mech exoskeleton on the scrap island & smoking on the Mothership hold!)
- `exo_vic_fly.png` (58x52 x 2f — Repaired exoskeleton piloted by Vic flying with roaring twin cyan-orange jet thrusters!)
- `mothership_hull.png` (220x130 x 2f — Colossal ominous flying Mothership of Mourgarth with missile batteries & glowing cyan engines!)
- `rocket_missile.png` (20x8 x 2f — Fast fiery red-tipped missile with bright exhaust!)
- `mothership_floor.png` (32x32 — Heavy riveted dark-steel cargo deck tile w/ glowing cyan safety trim!)
- `mothership_crate.png` (36x32 — Armored Morgart cargo warehouse crate!)
- `mothership_bg_fallback.png` (480x270 — Rich 16-bit cargo hold interior w/ panoramic cloud-sky viewports, fallback if NB unavailable!)
"""

from __future__ import annotations

import math
import random
from pathlib import Path

OUTLINE = (14, 14, 22, 255)


def rgb(r: int, g: int, b: int, a: int = 255):
    return (r, g, b, a)


def _poly(c, pts, col):
    if not pts:
        return
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    min_y = max(0, int(min(ys)))
    max_y = min(c.h - 1, int(max(ys)))
    n = len(pts)
    for y in range(min_y, max_y + 1):
        nodes = []
        j = n - 1
        for i in range(n):
            yi, yj = pts[i][1], pts[j][1]
            xi, xj = pts[i][0], pts[j][0]
            if (yi < y <= yj) or (yj < y <= yi):
                nodes.append(xi + (y - yi) / (yj - yi) * (xj - xi))
            j = i
        nodes.sort()
        for k in range(0, len(nodes) - 1, 2):
            x0 = max(0, int(round(nodes[k])))
            x1 = min(c.w - 1, int(round(nodes[k + 1])))
            for x in range(x0, x1 + 1):
                c.px(x, y, col)


def _draw_exo_broken(canvas_cls):
    """58x52 wrecked Chupacabra scrap-mech exoskeleton resting tilted on the ground."""
    c = canvas_cls(58, 52)
    rust = rgb(138, 76, 44)
    rust_dk = rgb(86, 46, 28)
    steel = rgb(98, 108, 124)
    steel_hi = rgb(156, 168, 184)
    dark = rgb(34, 34, 44)
    gold = rgb(224, 178, 68)
    cyan = rgb(62, 232, 224)

    # Fallen bent mech legs & wheel base
    c.rect(8, 38, 42, 10, rust_dk)
    c.circle(16, 46, 5, dark)
    c.circle(42, 46, 5, dark)
    c.circle(16, 46, 2, steel)
    c.circle(42, 46, 2, steel)
    # Tilted round cockpit pod (same iconic round cabin from Level 17!)
    c.circle(29, 26, 15, rust)
    c.circle(27, 23, 12, steel)
    c.circle(26, 22, 9, dark)
    # Cracked glass dome & flickering turquoise circuit spark inside
    c.line(21, 18, 32, 27, steel_hi)
    c.line(29, 17, 23, 28, cyan)
    c.px(27, 22, gold)
    # Broken wing-claw & jetpack thruster nozzle poking out
    _poly(c, [(6, 24), (16, 18), (18, 32), (8, 34)], steel)
    _poly(c, [(41, 20), (52, 26), (48, 36), (39, 32)], rust_dk)
    c.rect(44, 14, 7, 9, steel)
    c.line(18, 14, 38, 14, gold)
    c.outline(OUTLINE)
    return c


def _draw_exo_vic_fly(canvas_cls, frame_idx: int):
    """58x52 repaired flying Chupacabra exoskeleton with Vic's green goggles visible in cockpit!"""
    c = canvas_cls(58, 52)
    rust = rgb(158, 88, 46)
    steel = rgb(118, 132, 152)
    steel_hi = rgb(196, 212, 228)
    dark = rgb(32, 34, 46)
    vic_g = rgb(86, 242, 134)
    vic_hair = rgb(112, 68, 38)
    skin = rgb(236, 192, 154)
    cyan = rgb(62, 244, 236)
    fire = rgb(255, 168, 52)
    fire_hi = rgb(255, 244, 158)

    # Rear twin jet thruster flames (animated!)
    flen = 12 if (frame_idx % 2 == 0) else 16
    for ty in (19, 33):
        c.rect(12, ty - 3, 9, 7, dark)
        _poly(c, [(12, ty - 3), (12, ty + 3), (12 - flen, ty)], fire)
        _poly(c, [(12, ty - 1), (12, ty + 1), (12 - flen + 5, ty)], fire_hi)
    # Swept armored scrap wings & stabilizer fins
    _poly(c, [(18, 14), (36, 8), (44, 16), (20, 20)], steel)
    _poly(c, [(18, 34), (36, 42), (44, 34), (20, 30)], rust)
    c.line(20, 14, 36, 9, steel_hi)
    # Central repaired round cockpit chassis
    c.circle(34, 25, 13, rust)
    c.circle(34, 25, 10, steel)
    c.circle(36, 24, 7, rgb(28, 42, 54))
    # Vic inside the glowing open glass canopy (brown hair + bright green goggles!)
    c.rect(32, 18, 7, 4, vic_hair)
    c.rect(32, 22, 7, 5, skin)
    c.rect(33, 21, 7, 3, vic_g)
    c.px(35, 22, rgb(224, 255, 212))
    c.px(38, 22, rgb(224, 255, 212))
    # Front repaired turquoise energy headlight
    c.rect(46, 23, 5, 4, cyan)
    c.outline(OUTLINE)
    return c


def _draw_mothership_hull(canvas_cls, frame_idx: int):
    """220x130 Colossal Flying Battleship of Mourgarth hovering on the right during the rocket barrage!"""
    c = canvas_cls(220, 130)
    dk = rgb(20, 24, 36)
    mid = rgb(40, 48, 66)
    hi = rgb(78, 92, 118)
    armor = rgb(58, 66, 88)
    cyan = rgb(52, 244, 232)
    cyan_hi = rgb(198, 255, 252)
    red = rgb(246, 56, 74)

    # Upper command citadel & jagged Morgart twin-horn spires
    _poly(c, [(82, 40), (112, 10), (186, 8), (218, 26), (218, 52), (76, 52)], dk)
    _poly(c, [(94, 40), (118, 16), (182, 14), (212, 28), (212, 48), (88, 48)], mid)
    # Twin Morgart crown horns
    _poly(c, [(126, 14), (134, 2), (140, 14)], hi)
    _poly(c, [(148, 14), (156, 2), (162, 14)], hi)
    # Massive armored dreadnought main hull
    _poly(c, [(10, 62), (46, 36), (218, 32), (218, 102), (62, 102), (18, 82)], dk)
    _poly(c, [(22, 62), (52, 42), (214, 38), (214, 94), (66, 94), (28, 78)], armor)
    c.line(52, 42, 214, 38, hi)
    # Glowing cyan bridge windows & armor seam conduits
    c.rect(108, 24, 52, 6, cyan)
    c.rect(116, 25, 34, 2, cyan_hi)
    for wy in (52, 66, 80):
        c.line(42, wy, 210, wy, dk)
        for wx in range(56, 206, 24):
            c.rect(wx, wy + 3, 10, 4, cyan if (wx + wy) % 48 == 0 else rgb(28, 128, 136))
    # Front-facing red missile battery pods (where the dense rocket barrage erupts!)
    for py in (50, 66, 82):
        c.rect(24, py, 16, 8, dk)
        c.rect(22, py + 2, 6, 4, red if (frame_idx % 2 == 0) else rgb(255, 168, 72))
    # Colossal glowing cyan hover-thrusters along the belly
    flame_h = 16 if (frame_idx % 2 == 0) else 22
    for tx in (72, 126, 180):
        c.rect(tx - 14, 98, 28, 8, dk)
        _poly(c, [(tx - 11, 106), (tx + 11, 106), (tx, 106 + flame_h)], cyan)
        _poly(c, [(tx - 5, 106), (tx + 5, 106), (tx, 106 + max(6, flame_h - 6))], cyan_hi)
    c.outline(OUTLINE)
    return c


def _draw_rocket(canvas_cls, frame_idx: int):
    """20x8 fast fiery rocket missile flying LEFT toward Vic's exoskeleton."""
    c = canvas_cls(20, 8)
    _poly(c, [(0, 4), (5, 1), (14, 1), (14, 6), (5, 6)], rgb(186, 194, 210))
    _poly(c, [(0, 4), (5, 1), (5, 6)], rgb(238, 48, 56))
    c.line(5, 2, 13, 2, rgb(246, 250, 255))
    # Rear rocket fins & animated flame plume
    c.rect(11, 0, 3, 2, rgb(188, 38, 46))
    c.rect(11, 6, 3, 2, rgb(188, 38, 46))
    fx = 19 if frame_idx % 2 == 0 else 17
    _poly(c, [(14, 2), (fx, 4), (14, 5)], rgb(255, 178, 52))
    c.px(15, 4, rgb(255, 248, 192))
    c.outline(OUTLINE)
    return c


def build_mothership_assets(canvas_cls, pack_strip, sprites_dir: Path, tiles_dir: Path) -> None:
    pack_strip([_draw_exo_broken(canvas_cls)], sprites_dir / "exo_broken.png")
    pack_strip([_draw_exo_vic_fly(canvas_cls, i) for i in range(2)], sprites_dir / "exo_vic_fly.png")
    pack_strip([_draw_mothership_hull(canvas_cls, i) for i in range(2)], sprites_dir / "mothership_hull.png")
    pack_strip([_draw_rocket(canvas_cls, i) for i in range(2)], sprites_dir / "rocket_missile.png")

    # Deck floor tile (32x32)
    fl = canvas_cls(32, 32)
    fl.rect(0, 0, 32, 32, rgb(24, 30, 42))
    fl.rect(0, 0, 32, 5, rgb(48, 60, 80))
    fl.line(0, 0, 31, 0, rgb(92, 118, 146))
    fl.line(0, 5, 31, 5, rgb(52, 224, 218))
    fl.rect(2, 9, 12, 9, rgb(34, 42, 58))
    fl.rect(18, 9, 12, 9, rgb(34, 42, 58))
    fl.rect(6, 21, 20, 8, rgb(30, 36, 50))
    for rx, ry in ((3, 10), (12, 10), (19, 10), (28, 10)):
        fl.px(rx, ry, rgb(118, 134, 158))
    pack_strip([fl], tiles_dir / "mothership_floor.png")

    # Cargo warehouse crate (36x32)
    cr = canvas_cls(36, 32)
    cr.rect(1, 1, 34, 30, rgb(42, 50, 66))
    cr.rect(3, 3, 30, 26, rgb(30, 36, 50))
    cr.line(3, 3, 32, 28, rgb(52, 62, 82))
    cr.line(32, 3, 3, 28, rgb(52, 62, 82))
    cr.rect(12, 11, 12, 10, rgb(22, 28, 40))
    cr.rect(14, 13, 8, 2, rgb(58, 238, 228))
    cr.rect(14, 17, 6, 2, rgb(58, 238, 228))
    cr.outline(OUTLINE)
    pack_strip([cr], tiles_dir / "mothership_crate.png")

    # Fallback cargo hold interior (480x270) with panoramic night-cloud viewports
    bg = canvas_cls(480, 270)
    bg.rect(0, 0, 480, 270, rgb(16, 20, 32))
    # Upper panoramic armored viewport windows showing starry night clouds outside!
    for wx in (28, 184, 340):
        bg.rect(wx, 28, 112, 76, rgb(10, 14, 24))
        for y in range(30, 102):
            t = (y - 30) / 72.0
            bg.line(wx + 2, y, wx + 109, y, rgb(int(14 + 18 * t), int(22 + 28 * t), int(48 + 42 * t)))
        # Moonlight cloud wisps inside viewport
        bg.rect(wx + 12, 74, 42, 8, rgb(64, 82, 118))
        bg.rect(wx + 56, 62, 38, 9, rgb(76, 96, 134))
        bg.px(wx + 24, 40, rgb(226, 238, 255))
        bg.px(wx + 86, 46, rgb(212, 228, 255))
        # Armored window struts
        bg.line(wx + 56, 28, wx + 56, 104, rgb(26, 32, 46))
        bg.rect(wx, 28, 112, 4, rgb(52, 64, 84))
        bg.rect(wx, 100, 112, 4, rgb(52, 64, 84))
    # Massive vertical steel cargo ribs & glowing cyan pipes
    for px in range(0, 480, 156):
        bg.rect(px, 0, 20, 270, rgb(28, 34, 48))
        bg.line(px + 2, 0, px + 2, 269, rgb(66, 80, 104))
        bg.line(px + 10, 16, px + 10, 250, rgb(44, 198, 196))
    # Lower steel bulkhead wainscot
    bg.rect(0, 120, 480, 150, rgb(22, 28, 40))
    bg.line(0, 120, 479, 120, rgb(58, 212, 210))
    for rx in range(16, 480, 64):
        bg.rect(rx, 136, 44, 62, rgb(28, 34, 48))
        bg.rect(rx + 6, 144, 32, 46, rgb(20, 24, 36))
    pack_strip([bg], tiles_dir / "mothership_bg_fallback.png")
