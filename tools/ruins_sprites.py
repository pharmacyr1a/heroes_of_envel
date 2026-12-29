"""Generates crisp 16-bit ancient stone ruins tiles & props for Level 22: The Ruins.

Outputs into assets/tiles/:
- ruins_tile.png       (32x32 weathered temple stonework ground/cliff tile with moss & amber rune inlay)
- ruins_plat_tile.png  (32x14 carved ancient floating/crag stepping platform slab)
- ruins_pillar.png     (26x92 crumbled fluted stone column with glowing amber runes)
- ruins_arch.png       (76x84 mossy broken temple archway silhouette)
- ruins_brazier.png    (18x26 carved stone fire brazier)
"""

from __future__ import annotations

import math
import random
from pathlib import Path


def rgb(r: int, g: int, b: int, a: int = 255) -> tuple[int, int, int, int]:
    return (max(0, min(255, int(r))), max(0, min(255, int(g))), max(0, min(255, int(b))), a)


OUTLINE = rgb(16, 14, 22)


def build_ruins_assets(canvas_cls, pack_strip, tiles_dir: Path) -> None:
    stone_dk = rgb(44, 40, 52)
    stone_mid = rgb(72, 66, 80)
    stone_lt = rgb(106, 98, 112)
    stone_hi = rgb(146, 134, 144)
    moss_dk = rgb(44, 78, 52)
    moss_lt = rgb(78, 128, 76)
    amber = rgb(246, 174, 62)
    amber_hi = rgb(255, 232, 146)

    # 1. ruins_tile.png (32x32)
    t = canvas_cls(32, 32, stone_dk)
    rng = random.Random(2201)
    # Top weathered flagstone cap + subtle moss fringe
    t.rect(0, 0, 32, 7, stone_lt)
    t.rect(0, 0, 32, 2, stone_hi)
    t.rect(0, 7, 32, 2, OUTLINE)
    for mx in (2, 3, 4, 5, 14, 15, 16, 25, 26, 27):
        t.rect(mx, 0, 1, rng.randint(2, 4), moss_lt)
        t.px(mx, rng.randint(2, 5), moss_dk)
    # Staggered ancient masonry courses
    for row_y, h in ((9, 7), (17, 7), (25, 7)):
        off = 0 if (row_y % 2 == 1) else 8
        for bx in range(-off, 32, 16):
            t.rect(bx + 1, row_y, 14, h - 1, stone_mid)
            t.line(bx + 1, row_y, bx + 14, row_y, stone_lt)
            t.line(bx, row_y, bx, row_y + h - 1, OUTLINE)
            if rng.random() < 0.5:
                cx = max(2, min(29, bx + rng.randint(3, 11)))
                t.px(cx, row_y + 2, stone_dk)
                t.px(cx + 1, row_y + 3, stone_dk)
        t.line(0, row_y + h - 1, 31, row_y + h - 1, OUTLINE)
    # Subtle glowing carved rune diamond in middle block
    t.px(16, 19, amber)
    t.px(15, 20, amber)
    t.px(17, 20, amber)
    t.px(16, 21, amber)
    t.px(16, 20, amber_hi)
    t.save_png(tiles_dir / "ruins_tile.png")

    # 2. ruins_plat_tile.png (32x14) — ancient carved stone bridge/stepping slab
    p = canvas_cls(32, 14)
    p.rect(0, 1, 32, 10, stone_mid)
    p.rect(0, 1, 32, 3, stone_lt)
    p.line(0, 1, 31, 1, stone_hi)
    p.line(0, 0, 31, 0, OUTLINE)
    p.line(0, 11, 31, 11, OUTLINE)
    for x in (0, 16):
        p.line(x, 1, x, 10, OUTLINE)
    # Underside chipped corbels + subtle moss tufts
    for cx in (3, 11, 20, 27):
        p.rect(cx, 11, 3, 2, stone_dk)
    for mx in (4, 5, 6, 19, 20, 21, 22):
        p.rect(mx, 1, 1, 3, moss_lt)
        p.px(mx, 4, moss_dk)
    # Tiny amber rune inlay
    p.rect(9, 6, 3, 1, amber)
    p.px(10, 6, amber_hi)
    p.rect(24, 6, 3, 1, amber)
    p.px(25, 6, amber_hi)
    p.save_png(tiles_dir / "ruins_plat_tile.png")

    # 3. ruins_pillar.png (26x92) — broken ancient column with glowing amber runes
    col = canvas_cls(26, 92)
    # Base plinth
    col.rect(1, 82, 24, 10, stone_mid)
    col.rect(2, 82, 22, 2, stone_hi)
    col.box(1, 82, 24, 10, OUTLINE)
    # Fluted column shaft (jagged broken top!)
    for y in range(14, 82):
        col.rect(5, y, 16, 1, stone_mid)
        col.px(6, y, stone_lt)
        col.px(7, y, stone_hi if y % 3 else stone_lt)
        col.px(11, y, stone_dk)
        col.px(15, y, stone_dk)
        col.px(19, y, stone_dk)
        col.px(4, y, OUTLINE)
        col.px(21, y, OUTLINE)
    # Jagged crumbled top crown
    for ix, h in enumerate((14, 12, 10, 9, 11, 13, 15, 16, 14, 12, 10, 8, 9, 11, 13, 15)):
        col.rect(5 + ix, h, 1, 16 - h, stone_lt)
        col.px(5 + ix, h, stone_hi)
        col.px(5 + ix, h - 1, OUTLINE)
    # Carved glowing amber runes down center
    for ry in (30, 44, 58, 70):
        col.rect(12, ry, 2, 5, amber)
        col.px(13, ry + 2, amber_hi)
        col.px(11, ry + 1, amber)
        col.px(14, ry + 3, amber)
    # Creeping moss patches
    for mx, my in ((6, 22), (7, 23), (8, 22), (17, 50), (18, 51), (19, 50), (6, 76), (7, 77)):
        col.rect(mx, my, 2, 2, moss_lt)
        col.px(mx, my + 2, moss_dk)
    col.save_png(tiles_dir / "ruins_pillar.png")

    # 4. ruins_arch.png (76x84) — ancient stone archway backdrop prop
    arch = canvas_cls(76, 84)
    # Left & right stone piers
    for px in (4, 56):
        arch.rect(px, 24, 16, 60, stone_dk)
        arch.rect(px + 2, 24, 12, 58, stone_mid)
        arch.line(px + 3, 24, px + 3, 82, stone_lt)
        arch.box(px, 24, 16, 60, OUTLINE)
    # Lintel & broken pediment
    arch.rect(2, 10, 72, 15, stone_mid)
    arch.rect(4, 11, 68, 3, stone_lt)
    arch.line(4, 11, 71, 11, stone_hi)
    arch.box(2, 10, 72, 15, OUTLINE)
    # Arch curve stones
    for a_deg in range(0, 181, 6):
        rad = math.radians(a_deg)
        ax = int(38 + math.cos(rad) * 20)
        ay = int(38 - math.sin(rad) * 18)
        arch.rect(ax - 2, ay - 2, 5, 5, stone_lt)
        arch.px(ax, ay, stone_hi)
    # Glowing amber inscription across lintel
    for rx in range(14, 62, 6):
        arch.rect(rx, 16, 3, 2, amber)
        arch.px(rx + 1, 16, amber_hi)
    # Hanging moss vines from arch top
    for vx, vl in ((10, 14), (24, 10), (50, 12), (66, 15)):
        arch.rect(vx, 22, 2, vl, moss_lt)
        arch.px(vx + 1, 22 + vl, moss_dk)
    arch.save_png(tiles_dir / "ruins_arch.png")

    # 5. ruins_brazier.png (18x26) — carved ancient stone fire pedestal
    br = canvas_cls(18, 26)
    br.rect(3, 21, 12, 5, stone_mid)
    br.rect(5, 13, 8, 8, stone_dk)
    br.rect(6, 13, 5, 8, stone_mid)
    br.rect(1, 7, 16, 6, stone_lt)
    br.rect(3, 9, 12, 3, stone_dk)
    br.box(1, 7, 16, 6, OUTLINE)
    br.box(3, 21, 12, 5, OUTLINE)
    # Glowing embers inside bowl
    br.rect(3, 6, 12, 3, amber)
    br.rect(5, 5, 8, 2, amber_hi)
    br.save_png(tiles_dir / "ruins_brazier.png")
