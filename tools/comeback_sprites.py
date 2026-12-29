"""16-bit Pixel Art generator for v0.19.0:
- Physical spinning gold coins (`coin_spin.png` 10x10 x 4f, `coin_big_spin.png` 14x14 x 4f)
- Level 19 (Comeback Morgarth): Nighttime version of the Level 17 Scrap & Treasure Island!
  * `junk_night_bg.png` (480x270 — starry deep indigo night sky, bright silver full moon, dark moonlit ocean!)
  * `junk_night_mound.png` (480x150 — nighttime silhouettes of scrap heaps & treasure with cool moonlit rims + glowing embers!)
  * `junk_night_tile.png` (32x32 — moonlit dark sandy scrap-island ground!)
  * `junk_night_cover_{0,1,2}.png` (42x34 — dark nocturnal scrap barricades!)
  * `morgart_dropship.png` (108x56 x 2f — Level-4-style Morgart flying hover-transport dropping Mourgarth & 4 robots!)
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


def _draw_coin_frame(canvas_cls, sz: int, frame_idx: int):
    c = canvas_cls(sz, sz)
    cx = sz // 2
    cy = sz // 2
    ry = sz // 2 - 1
    rx_scales = (1.0, 0.65, 0.28, 0.65)
    rx = max(1, int(round(ry * rx_scales[frame_idx % 4])))
    gold = rgb(248, 198, 46)
    gold_hi = rgb(255, 244, 168)
    gold_sh = rgb(186, 122, 24)
    gold_rim = rgb(104, 62, 16)

    for y in range(cy - ry, cy + ry + 1):
        dy = (y - cy) / max(1, ry)
        for x in range(cx - rx, cx + rx + 1):
            dx = (x - cx) / max(1, rx)
            if dx * dx + dy * dy <= 1.0:
                col = gold
                if dx < -0.25 and dy < 0.1:
                    col = gold_hi
                elif dx > 0.35 or dy > 0.45:
                    col = gold_sh
                c.px(x, y, col)
    # Embossed star / inner gleam on wider frames
    if rx >= 3:
        c.line(cx, cy - ry + 2, cx, cy + ry - 2, gold_hi if frame_idx % 2 == 0 else gold_sh)
        if sz >= 14 and rx >= 4:
            c.line(cx - 2, cy, cx + 2, cy, gold_hi)
    c.outline(gold_rim)
    return c


def _draw_morgart_dropship(canvas_cls, frame_idx: int):
    """108x56 Level-4-style Morgart Flying Hover-Transport carrying Mourgarth & 4 Robots."""
    c = canvas_cls(108, 56)
    hull_dk = rgb(28, 34, 48)
    hull = rgb(52, 62, 82)
    hull_hi = rgb(94, 108, 134)
    trim = rgb(22, 26, 36)
    cyan = rgb(52, 244, 232)
    cyan_hi = rgb(196, 255, 252)
    cyan_dk = rgb(22, 136, 144)

    # Swept dark-iron wing fins (matching Level 4 Flying Morgart Robot aesthetic!)
    _poly(c, [(6, 20), (30, 8), (78, 8), (102, 20), (94, 34), (14, 34)], hull_dk)
    _poly(c, [(16, 19), (34, 11), (74, 11), (92, 19), (86, 29), (22, 29)], hull)
    c.line(34, 12, 74, 12, hull_hi)
    # Armored central troop bay & glowing cyan visor canopy
    _poly(c, [(32, 14), (76, 14), (82, 26), (26, 26)], trim)
    _poly(c, [(38, 16), (70, 16), (73, 22), (35, 22)], cyan_dk)
    c.rect(42, 17, 24, 3, cyan)
    c.rect(46, 17, 12, 1, cyan_hi)
    # Morgart twin horn emblem on top crest
    _poly(c, [(46, 10), (50, 3), (53, 10)], hull_hi)
    _poly(c, [(55, 10), (58, 3), (62, 10)], hull_hi)
    # Under-belly thruster pods (3 glowing cyan hover jets!)
    for tx in (24, 54, 84):
        c.rect(tx - 6, 31, 12, 6, trim)
        c.rect(tx - 4, 34, 8, 3, cyan_dk)
        flame_h = 11 if (frame_idx % 2 == 0) else 15
        _poly(c, [(tx - 5, 37), (tx + 5, 37), (tx, 37 + flame_h)], cyan)
        _poly(c, [(tx - 2, 37), (tx + 2, 37), (tx, 37 + max(5, flame_h - 4))], cyan_hi)
    # Side glowing cyan strip conduits
    c.line(18, 24, 30, 24, cyan)
    c.line(78, 24, 90, 24, cyan)
    c.outline(OUTLINE)
    return c


def build_comeback_assets(canvas_cls, pack_strip, sprites_dir: Path, tiles_dir: Path) -> None:
    # 1. Spinning physical coins (10x10 normal + 14x14 big 5-coin piece)
    pack_strip([_draw_coin_frame(canvas_cls, 10, i) for i in range(4)], sprites_dir / "coin_spin.png")
    pack_strip([_draw_coin_frame(canvas_cls, 14, i) for i in range(4)], sprites_dir / "coin_big_spin.png")

    # 2. Morgart Flying Dropship Transport (108x56 x 2 frames)
    pack_strip([_draw_morgart_dropship(canvas_cls, i) for i in range(2)], sprites_dir / "morgart_dropship.png")

    # 3. Nighttime Scrap & Treasure Island Sky + Moonlit Ocean (`junk_night_bg.png`, 480x270)
    bg = canvas_cls(480, 270)
    rng = random.Random(1919)
    for y in range(194):
        t = y / 193.0
        r = int(8 + 14 * t)
        g = int(12 + 18 * t)
        b = int(28 + 30 * t)
        bg.line(0, y, 479, y, rgb(r, g, b))
    # Twinkling stars across the nocturnal ocean sky
    for _ in range(74):
        sx = rng.randint(4, 475)
        sy = rng.randint(4, 152)
        br = rng.randint(155, 245)
        bg.px(sx, sy, rgb(br, br, min(255, br + 16)))
        if rng.random() < 0.22:
            bg.px(sx + 1, sy, rgb(br // 2, br // 2, br))
    # Luminous full silver moon + pale moonlit cloud bands
    mx, my = 368, 48
    bg.circle(mx, my, 26, rgb(120, 146, 196, 65))
    bg.circle(mx, my, 17, rgb(216, 228, 248))
    bg.circle(mx - 3, my - 3, 13, rgb(244, 248, 255))
    bg.circle(mx + 5, my + 4, 4, rgb(184, 198, 224))
    bg.circle(mx - 6, my + 3, 3, rgb(192, 206, 232))
    # Dark nocturnal clouds drifting beneath the moon
    for cx_c, cy_c, rx, ry in ((74, 62, 54, 12), (218, 46, 66, 14), (356, 74, 52, 11), (442, 52, 42, 10)):
        for dx in range(-rx, rx + 1):
            h_e = int(ry * math.sqrt(max(0.0, 1.0 - (dx / rx) ** 2)))
            bg.line(cx_c + dx, cy_c - h_e // 2, cx_c + dx, cy_c + h_e // 2, rgb(26, 34, 56, 175))
    # Dark night ocean (y=194..269) with shimmering silver moonlight reflection path!
    for y in range(194, 270):
        t = (y - 194) / 76.0
        bg.line(0, y, 479, y, rgb(int(10 + 6 * t), int(22 + 12 * t), int(46 + 18 * t)))
        if y % 3 == 0:
            w_ref = int(14 + 34 * t)
            x0 = mx - w_ref + int(math.sin(y * 0.4) * 5)
            bg.line(max(0, x0), y, min(479, x0 + w_ref * 2), y, rgb(154, 182, 224, 140))
    pack_strip([bg], tiles_dir / "junk_night_bg.png")

    # 4. Nighttime Scrap & Treasure Mounds (`junk_night_mound.png`, 480x150 transparent sky)
    mound = canvas_cls(480, 150)
    dark_s = rgb(18, 22, 34)
    mid_s = rgb(32, 38, 54)
    rim_m = rgb(92, 114, 152)
    rust_n = rgb(62, 38, 34)
    gold_n = rgb(146, 116, 44)
    cyan_n = rgb(44, 186, 192)
    # Towering dark silhouettes of junk mounds matching L17's scrap skyline
    peaks = [
        [(0, 149), (26, 84), (78, 56), (134, 92), (178, 149)],
        [(130, 149), (186, 62), (242, 38), (304, 72), (352, 149)],
        [(308, 149), (364, 54), (424, 74), (479, 108), (479, 149)],
    ]
    for pts in peaks:
        _poly(mound, pts, dark_s)
        for i in range(len(pts) - 2):
            mound.line(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], rim_m)
    # Dark protruding girders, old gears, crates & subtle glinting treasure under moonlight
    for gx, gy, gh in ((52, 74, 34), (198, 56, 42), (264, 48, 38), (376, 66, 36)):
        mound.rect(gx, gy, 4, gh, mid_s)
        mound.line(gx, gy, gx, gy + gh, rim_m)
    for rx, ry in ((92, 104), (218, 92), (274, 108), (392, 98), (154, 118)):
        mound.rect(rx, ry, 18, 12, rust_n)
        mound.rect(rx + 2, ry + 2, 14, 8, mid_s)
        mound.px(rx + 4, ry + 4, gold_n)
    # Faint mysterious turquoise sparks / old screen glints in the dark scrap heap
    for sx, sy in ((84, 88), (246, 64), (358, 92)):
        mound.rect(sx, sy, 3, 2, cyan_n)
    pack_strip([mound], tiles_dir / "junk_night_mound.png")

    # 5. Nighttime Scrap Island Ground Tile (`junk_night_tile.png`, 32x32)
    tile = canvas_cls(32, 32)
    tile.rect(0, 0, 32, 32, rgb(24, 26, 36))
    tile.rect(0, 0, 32, 5, rgb(44, 52, 70))
    tile.line(0, 0, 31, 0, rgb(92, 112, 148))
    for bx, by, bw, bh in ((3, 8, 8, 5), (15, 11, 10, 6), (6, 20, 9, 5), (20, 22, 8, 5)):
        tile.rect(bx, by, bw, bh, rgb(36, 40, 54))
        tile.px(bx + 1, by + 1, rgb(74, 86, 114))
    tile.px(11, 16, rgb(138, 110, 44))
    tile.px(26, 7, rgb(88, 52, 44))
    pack_strip([tile], tiles_dir / "junk_night_tile.png")

    # 6. Nighttime Scrap Cover Barricades (`junk_night_cover_{0,1,2}.png`, 42x34)
    for idx in range(3):
        cv = canvas_cls(42, 34)
        base_col = (rgb(48, 38, 46), rgb(38, 46, 60), rgb(52, 44, 38))[idx]
        hi_col = (rgb(84, 72, 92), rgb(74, 92, 122), rgb(96, 86, 74))[idx]
        _poly(cv, [(2, 33), (5, 10), (16, 4), (30, 6), (39, 14), (40, 33)], base_col)
        cv.line(5, 10, 16, 4, hi_col)
        cv.line(16, 4, 30, 6, hi_col)
        cv.rect(10, 14, 18, 12, rgb(26, 30, 42))
        cv.rect(12, 16, 14, 8, hi_col)
        # Tiny moonlit glint on scrap treasure
        cv.px(22 + idx * 3, 12, rgb(196, 168, 72))
        cv.outline(OUTLINE)
        pack_strip([cv], tiles_dir / f"junk_night_cover_{idx}.png")
