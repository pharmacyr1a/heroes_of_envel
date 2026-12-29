"""16-bit sprites & tiles for v0.7.0 Level 7 (The bridge):
- PiggyBankBoss (`piggy_body.png`, 116x76 x 4 frames) faithful to user's black-and-gold toothed Piggy Bank monster!
- Forest Bridge Toll Gate (`bridge_gate.png`, 64x112 x 2 frames: closed/100-coin seal & open!)
- Forest Edge backdrop (`bridge_forest_edge.png`, 220x160)
- Phil Lv.3 Energyball projectile (`proj_energyball.png`, 16x16 x 4 frames)
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import Tuple

Color = Tuple[int, int, int, int]
OUTLINE: Color = (16, 12, 24, 255)


def rgb(r: int, g: int, b: int, a: int = 255) -> Color:
    return (max(0, min(255, r)), max(0, min(255, g)), max(0, min(255, b)), max(0, min(255, a)))


def _poly(c, pts: list[tuple[int, int]], col: Color) -> None:
    if len(pts) < 3:
        return
    min_y = max(0, min(p[1] for p in pts))
    max_y = min(c.h - 1, max(p[1] for p in pts))
    for y in range(min_y, max_y + 1):
        xs: list[float] = []
        n = len(pts)
        for i in range(n):
            x1, y1 = pts[i]
            x2, y2 = pts[(i + 1) % n]
            if (y1 <= y < y2) or (y2 <= y < y1):
                xs.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        xs.sort()
        for k in range(0, len(xs) - 1, 2):
            for x in range(int(xs[k]), int(xs[k + 1]) + 1):
                c.px(x, y, col)


def _thick_line(c, x0: int, y0: int, x1: int, y1: int, col: Color, w: int = 2) -> None:
    steps = max(1, max(abs(x1 - x0), abs(y1 - y0)))
    r = max(0, w // 2)
    for i in range(steps + 1):
        px = int(round(x0 + (x1 - x0) * (i / steps)))
        py = int(round(y0 + (y1 - y0) * (i / steps)))
        for dy in range(-r, r + 1):
            for dx in range(-r, r + 1):
                c.px(px + dx, py + dy, col)


def build_bridge_assets(canvas_cls, pack_strip, sprites_dir: Path, tiles_dir: Path) -> None:
    # 1. PiggyBankBoss main armored black-and-gold chest body (116x76 x 4 animated frames!)
    obsidian = rgb(26, 20, 36)
    obsidian_hi = rgb(46, 36, 62)
    obsidian_d = rgb(14, 10, 22)
    gold = rgb(214, 162, 54)
    gold_hi = rgb(252, 218, 104)
    gold_d = rgb(138, 94, 28)
    eye_red = rgb(252, 78, 28)
    eye_org = rgb(255, 168, 42)
    eye_core = rgb(255, 242, 168)
    maw_bg = rgb(22, 10, 18)
    maw_red = rgb(146, 28, 34)

    def draw_piggy(idx: int) -> object:
        c = canvas_cls(116, 76)
        jaw_open = 4 if idx in (1, 2) else 1
        cx = 58

        # Upper trapezoidal crown hull (narrower top, wider flared gold-rimmed jaw!)
        top_poly = [(cx - 26, 6), (cx + 26, 6), (cx + 46, 30), (cx - 46, 30)]
        _poly(c, top_poly, obsidian)
        _poly(c, [(cx - 20, 8), (cx + 20, 8), (cx + 36, 28), (cx - 36, 28)], obsidian_hi)
        # Central vertical dark-gold rib pillars on crown (exact detail from photo!)
        _poly(c, [(cx - 10, 6), (cx - 6, 6), (cx - 8, 30), (cx - 14, 30)], gold_d)
        _poly(c, [(cx + 6, 6), (cx + 10, 6), (cx + 14, 30), (cx + 8, 30)], gold_d)
        _thick_line(c, cx - 26, 6, cx - 46, 30, gold, 3)
        _thick_line(c, cx + 26, 6, cx + 46, 30, gold, 3)
        c.rect(cx - 26, 5, 52, 4, gold)
        c.line(cx - 25, 6, cx + 25, 6, gold_hi)

        # 3 glowing vertical amber/orange slit eyes on upper crown!
        for ex, ey, er in ((cx - 22, 17, 4), (cx, 16, 5), (cx + 22, 17, 4)):
            c.circle(ex, ey, er, eye_red)
            c.circle(ex, ey, max(2, er - 1), eye_org)
            c.rect(ex - 1, ey - er + 2, 2, er * 2 - 3, obsidian_d)
            c.px(ex + 1, ey - 1, eye_core)

        # Gaping toothed maw right between the heavy beveled gold lips!
        maw_top = 31
        maw_bot = 43 + jaw_open
        _poly(c, [(cx - 42, maw_top), (cx + 42, maw_top), (cx + 38, maw_bot), (cx - 38, maw_bot)], maw_bg)
        c.rect(cx - 6, maw_top + 2, 12, maw_bot - maw_top - 2, maw_red)  # sinister red coin-slot tongue/core!
        # Sharp curved golden teeth lining upper & lower jaw!
        for tx in range(cx - 34, cx + 35, 10):
            if abs(tx - cx) < 6:
                continue
            _poly(c, [(tx - 3, maw_top), (tx + 4, maw_top), (tx + 1, maw_top + 7 + (jaw_open // 2))], gold)
            _poly(c, [(tx - 2, maw_top), (tx + 2, maw_top), (tx + 1, maw_top + 5)], gold_hi)
            _poly(c, [(tx - 2, maw_bot), (tx + 3, maw_bot), (tx, maw_bot - 5)], gold_d)

        # Iconic flared heavy gold upper-jaw brow plates (angled downward toward center!)
        _poly(c, [(cx - 49, 27), (cx - 10, 29), (cx - 6, 35), (cx - 46, 33)], gold)
        _poly(c, [(cx + 49, 27), (cx + 10, 29), (cx + 6, 35), (cx + 46, 33)], gold)
        c.line(cx - 48, 28, cx - 10, 30, gold_hi)
        c.line(cx + 48, 28, cx + 10, 30, gold_hi)

        # Lower armored trapezoid jaw body (tapers slightly inward at bottom!)
        low_y = maw_bot - 1
        bot_y = min(72, low_y + 24)
        low_poly = [(cx - 44, low_y), (cx + 44, low_y), (cx + 36, bot_y), (cx - 36, bot_y)]
        _poly(c, low_poly, obsidian)
        _poly(c, [(cx - 38, low_y + 2), (cx + 38, low_y + 2), (cx + 31, bot_y - 3), (cx - 31, bot_y - 3)], obsidian_d)
        # Heavy gold lower armor brackets & central divider
        _thick_line(c, cx - 44, low_y, cx - 36, bot_y, gold, 4)
        _thick_line(c, cx + 44, low_y, cx + 36, bot_y, gold, 4)
        c.rect(cx - 36, bot_y - 4, 72, 4, gold)
        c.rect(cx - 4, low_y, 8, bot_y - low_y, gold_d)
        c.rect(cx - 2, low_y + 1, 4, bot_y - low_y - 2, gold)

        # Iconic twin angled glowing orange-red lower visor eyes!
        eye_y = low_y + 8
        _poly(c, [(cx - 33, eye_y), (cx - 10, eye_y + 3), (cx - 12, eye_y + 8), (cx - 31, eye_y + 5)], eye_red)
        _poly(c, [(cx - 30, eye_y + 2), (cx - 13, eye_y + 4), (cx - 14, eye_y + 6), (cx - 29, eye_y + 4)], eye_org)
        _poly(c, [(cx + 33, eye_y), (cx + 10, eye_y + 3), (cx + 12, eye_y + 8), (cx + 31, eye_y + 5)], eye_red)
        _poly(c, [(cx + 30, eye_y + 2), (cx + 13, eye_y + 4), (cx + 14, eye_y + 6), (cx + 29, eye_y + 4)], eye_org)
        if idx % 2 == 0:
            c.line(cx - 26, eye_y + 3, cx - 16, eye_y + 4, eye_core)
            c.line(cx + 16, eye_y + 4, cx + 26, eye_y + 3, eye_core)

        c.outline(OUTLINE)
        return c

    pack_strip([draw_piggy(i) for i in range(4)], sprites_dir / "piggy_body.png")

    # 2. Forest Bridge Toll Gate (64x112 x 2 frames: Closed with 100-coin golden seal, and Open!)
    stone = rgb(86, 84, 98)
    stone_hi = rgb(128, 126, 142)
    stone_d = rgb(48, 46, 60)
    iron = rgb(46, 50, 64)
    iron_hi = rgb(86, 94, 114)

    def draw_gate(opened: bool) -> object:
        c = canvas_cls(64, 112)
        # Tall twin medieval stone toll pillars + carved lintel arch
        c.rect(4, 16, 14, 96, stone)
        c.rect(46, 16, 14, 96, stone)
        c.rect(6, 18, 4, 92, stone_hi)
        c.rect(48, 18, 4, 92, stone_hi)
        c.rect(2, 10, 60, 14, stone)
        c.rect(2, 10, 60, 4, stone_hi)
        c.box(2, 10, 60, 14, stone_d)
        c.box(4, 24, 14, 88, stone_d)
        c.box(46, 24, 14, 88, stone_d)
        # Golden toll emblem crest atop the arch
        c.circle(32, 17, 6, gold_d)
        c.circle(32, 17, 4, gold)
        c.px(31, 16, gold_hi)
        if not opened:
            # Closed heavy iron portcullis bars + central golden coin lock plate!
            for bx in range(21, 45, 5):
                c.rect(bx, 24, 3, 88, iron)
                c.line(bx, 24, bx, 110, iron_hi)
            for by in (42, 68, 92):
                c.rect(18, by, 28, 4, iron)
                c.line(18, by, 45, by, iron_hi)
            # Glowing golden lock seal in center ("100 coins")
            c.rect(23, 56, 18, 16, gold_d)
            c.rect(25, 58, 14, 12, gold)
            c.circle(32, 64, 4, gold_hi)
            c.rect(31, 61, 2, 6, gold_d)
        else:
            # Raised portcullis teeth visible right under the arch — road to the forest is OPEN!
            for bx in range(21, 45, 5):
                c.rect(bx, 24, 3, 12, iron)
                c.px(bx + 1, 36, iron_hi)
            c.rect(18, 28, 28, 3, iron_hi)
        c.outline(OUTLINE)
        return c

    pack_strip([draw_gate(False), draw_gate(True)], tiles_dir / "bridge_gate.png")

    # 3. Mythical Avatar-Style Bioluminescent Forest Edge beyond the Bridge (220x160 — replaces pine trees!)
    forest = canvas_cls(220, 160)
    trunk_d = rgb(36, 26, 58)
    trunk_m = rgb(58, 42, 88)
    vein = rgb(62, 232, 224)
    canopy_d = rgb(24, 34, 72)
    canopy_m = rgb(38, 66, 118)
    canopy_hi = rgb(58, 178, 198)
    blossom = rgb(214, 74, 146)
    blossom_hi = rgb(255, 162, 214)
    spore = rgb(146, 255, 234)
    # Giant twisted mythical trees with bioluminescent teal-indigo canopies & glowing hanging vines!
    for tx, tw, top_y in ((36, 62, 42), (108, 78, 22), (176, 68, 34)):
        _poly(forest, [(tx - 9, 160), (tx - 5, top_y + 28), (tx + 5, top_y + 28), (tx + 11, 160)], trunk_d)
        forest.rect(tx - 3, top_y + 30, 5, 130 - top_y, trunk_m)
        # Glowing cyan sap veins snaking up the ancient bark
        for vy in range(top_y + 36, 154, 14):
            forest.line(tx - 2, vy, tx + 2, vy + 7, vein)
        # Lush umbrella-like bioluminescent Pandora tree crown!
        forest.ellipse(tx, top_y + 18, tw * 0.52, 20.0, canopy_d)
        forest.ellipse(tx, top_y + 13, tw * 0.46, 15.0, canopy_m)
        forest.ellipse(tx - 6, top_y + 9, tw * 0.28, 9.0, canopy_hi)
        # Hanging luminous bioluminescent tendrils under the canopy
        for vx in range(tx - tw // 3, tx + tw // 3, 12):
            vlen = 26 + ((vx * 7) % 28)
            forest.line(vx, top_y + 24, vx, top_y + 24 + vlen, vein)
            forest.circle(vx, top_y + 24 + vlen, 2, spore)
        # Exotic magenta-pink glowing forest blossoms
        forest.circle(tx + tw // 5, top_y + 12, 4, blossom)
        forest.px(tx + tw // 5, top_y + 11, blossom_hi)
    # Floating Pandora spirit spores & glowing undergrowth
    for sx, sy in ((22, 92), (66, 68), (88, 114), (138, 74), (156, 122), (196, 86), (122, 138)):
        forest.circle(sx, sy, 2, rgb(86, 242, 255, 130))
        forest.px(sx, sy, rgb(255, 248, 186))
    forest.save_png(tiles_dir / "bridge_forest_edge.png")

    # 4. Phil Lv.3 ENERGYBALL projectile (16x16 x 4 vivid YELLOW-AND-BLUE plasma frames!)
    eb_frames = []
    for i in range(4):
        eb = canvas_cls(16, 16)
        eb.circle(8, 8, 6, rgb(52, 198, 255, 195))  # Bright sky-blue outer plasma
        eb.circle(8, 8, 5, rgb(255, 224, 62))        # Vivid solar-yellow energy ring
        eb.circle(8, 8, 3, rgb(92, 238, 255))        # Electric cyan-blue core
        eb.circle(8, 8, 1, rgb(255, 252, 196))       # White-yellow spark center
        # Crackling yellow & sky-blue lightning arcs spinning around the orb
        ang0 = i * (math.pi * 0.5)
        for k in range(3):
            a = ang0 + k * (math.tau / 3.0)
            x1 = int(8 + math.cos(a) * 6.5)
            y1 = int(8 + math.sin(a) * 6.5)
            x2 = int(8 + math.cos(a + 0.55) * 4.0)
            y2 = int(8 + math.sin(a + 0.55) * 4.0)
            eb.line(x1, y1, x2, y2, rgb(255, 236, 78) if k % 2 == 0 else rgb(118, 242, 255))
        eb.outline(OUTLINE)
        eb_frames.append(eb)
    pack_strip(eb_frames, sprites_dir / "proj_energyball.png")
