"""16-bit sprites & tiles for v0.6.0 Level 6 (The shop):
- ZombieVeggie (purple ribbed zombie pumpkin with jagged drooling grin & spindly limbs, from user ref!)
- Brighter medieval alpine sky (`shop_sky.png`)
- Grand 3-layer seamless walk-in medieval Shop (`336x156` — bigger than the Farm hut!):
  `shop_interior.png`, `shop_exterior.png`, `shop_roof.png`
- Shiny `coin_icon.png` (12x12)
"""

from __future__ import annotations

import math
import random
from pathlib import Path
from typing import Tuple

Color = Tuple[int, int, int, int]
OUTLINE: Color = (18, 15, 26, 255)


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


def build_veggie_sprites(canvas_cls, pack_strip, sprites_dir: Path) -> None:
    """Purple ribbed Zombie-Vegetable pumpkin monster (36x34) faithful to reference photo!"""
    body_d = rgb(52, 42, 74)
    body = rgb(78, 66, 108)
    body_hi = rgb(116, 104, 152)
    rim = rgb(146, 206, 214)  # Eerie pale-cyan moonlight sheen from reference photo!
    stem = rgb(28, 22, 34)
    stem_hi = rgb(62, 74, 82)
    maw = rgb(20, 14, 28)
    drool = rgb(188, 214, 222)
    drool_hi = rgb(232, 246, 250)
    limb = rgb(64, 52, 92)

    def draw_veggie(pose: str, idx: int) -> object:
        c = canvas_cls(36, 34)
        if pose == "death":
            # Squishes down into purple zombie pumpkin pulp!
            drop = idx * 4
            squash_y = min(29, 20 + drop)
            c.ellipse(18, squash_y, 12.0 + idx * 1.5, max(3.0, 9.0 - idx * 2.0), body)
            c.ellipse(18, squash_y - 1, 8.0, max(2.0, 5.0 - idx), body_d)
            if idx < 3:
                c.rect(16, squash_y - 7, 4, 5, stem)
            c.px(12 - idx, squash_y + 2, drool)
            c.px(24 + idx, squash_y + 1, drool)
            c.outline(OUTLINE)
            return c

        bob = (2 if idx in (1, 3) else 0) if pose == "run" else (-3 if pose == "jump" else 0)
        lean = 2 if pose == "attack" and idx == 1 else (-1 if pose == "hurt" else 0)
        cx = 18 + lean
        cy = 18 - bob

        # Spindly creepy purple arms & scurrying legs (like the reference!)
        sw = int(math.sin(idx * math.pi * 0.5) * 4) if pose == "run" else (3 if pose == "jump" else 0)
        _thick_line(c, cx - 8, cy + 4, cx - 13, cy + 12 - max(0, sw), limb, 2)
        _thick_line(c, cx + 8, cy + 4, cx + 13, cy + 12 + min(0, sw), limb, 2)
        # Scurrying bottom legs
        _thick_line(c, cx - 4, cy + 8, cx - 6 - sw, 31 - (3 if pose == "jump" else 0), body_d, 2)
        _thick_line(c, cx + 4, cy + 8, cx + 6 + sw, 31 - (3 if pose == "jump" else 0), body_d, 2)

        # Curved gnarled dark pumpkin stem on top!
        _thick_line(c, cx - 1, cy - 10, cx - 2, cy - 15, stem, 3)
        _thick_line(c, cx - 2, cy - 15, cx - 5, cy - 14, stem, 2)
        c.px(cx - 2, cy - 15, stem_hi)

        # Bulging ribbed dark-violet zombie pumpkin body!
        c.ellipse(cx, cy, 11.0, 9.5, body_d)
        c.ellipse(cx, cy - 1, 9.8, 8.6, body)
        # Distinct vertical pumpkin ribs + bright cool moonlight rim along left/right ridges!
        for rx in (-6, -2, 2, 6):
            c.line(cx + rx, cy - 8, cx + rx, cy + 7, body_d)
            c.line(cx + rx + 1, cy - 7, cx + rx + 1, cy + 6, body_hi)
        c.line(cx - 9, cy - 5, cx - 9, cy + 3, rim)
        c.line(cx + 9, cy - 4, cx + 9, cy + 2, rim)

        # Sinister wide jagged pumpkin-slit mouth (opens wider during attack/jump!)
        mouth_open = 4 if (pose == "attack" and idx == 1) or pose == "jump" else 2
        c.rect(cx - 7, cy + 2, 15, mouth_open, maw)
        # Jagged pumpkin teeth silhouettes
        for tx in range(cx - 6, cx + 7, 3):
            c.px(tx, cy + 2, body)
            if mouth_open >= 3:
                c.px(tx + 1, cy + 2 + mouth_open - 1, body_d)
        # Creepy glowing pale drool dripping from the corner of the mouth (exact detail from photo!)
        drool_len = 5 if idx % 2 == 0 else 4
        c.rect(cx + 3, cy + 2 + mouth_open, 3, drool_len, drool)
        c.px(cx + 4, cy + 2 + mouth_open + drool_len, drool_hi)
        c.px(cx + 4, cy + 3 + mouth_open, drool_hi)

        # Faint glowing eerie slit eyes when lunging!
        if pose in ("attack", "jump"):
            c.px(cx - 4, cy - 2, rim)
            c.px(cx + 4, cy - 2, rim)

        c.outline(OUTLINE)
        return c

    pack_strip([draw_veggie("run", i) for i in range(4)], sprites_dir / "veggie_run.png")
    pack_strip([draw_veggie("jump", i) for i in range(2)], sprites_dir / "veggie_jump.png")
    pack_strip([draw_veggie("attack", i) for i in range(3)], sprites_dir / "veggie_attack.png")
    pack_strip([draw_veggie("hurt", i) for i in range(2)], sprites_dir / "veggie_hurt.png")
    pack_strip([draw_veggie("death", i) for i in range(4)], sprites_dir / "veggie_death.png")


def build_shop_tiles(canvas_cls, pack_strip, tiles_dir: Path) -> None:
    rng = random.Random(606)

    # 1. Brighter Alpine Medieval Sky (480x270) — like Level 1 Alpine, but noticeably brighter & clearer!
    sky = canvas_cls(480, 270)
    for y in range(270):
        t = y / 270.0
        r = int(58 + 132 * (t ** 0.95))
        g = int(78 + 114 * (t ** 0.95))
        b = int(124 + 88 * (t ** 0.85))
        sky.rect(0, y, 480, 1, rgb(r, g, b))
    # Bright alpine morning sun + sunlit cloud bands
    sky.circle(342, 54, 34, rgb(255, 240, 186, 56))
    sky.circle(342, 54, 18, rgb(255, 248, 224, 165))
    for cx, cy, rx, ry in ((72, 42, 48, 12), (210, 34, 58, 14), (392, 58, 52, 13), (144, 72, 38, 10)):
        sky.ellipse(cx, cy, rx, ry, rgb(236, 232, 244, 105))
        sky.ellipse(cx, cy + 3, rx * 0.85, ry * 0.65, rgb(255, 234, 194, 78))
    sky.save_png(tiles_dir / "shop_sky.png")

    # 2. Grand Seamless Walk-In Medieval Shop (448x156 — spacious interior with 6 display stands!)
    W, H = 448, 156
    wood_d = rgb(58, 38, 26)
    wood = rgb(98, 66, 44)
    wood_hi = rgb(138, 96, 62)
    wall_in = rgb(78, 56, 42)
    wall_in_d = rgb(56, 40, 30)
    plaster = rgb(214, 198, 168)
    plaster_sh = rgb(176, 160, 134)
    stone = rgb(88, 86, 98)
    stone_hi = rgb(128, 124, 138)
    stone_d = rgb(52, 50, 62)
    roof = rgb(146, 52, 46)
    roof_hi = rgb(184, 76, 58)
    roof_d = rgb(92, 32, 34)
    gold = rgb(246, 202, 72)

    # A) SHOP INTERIOR (always behind actors — Backvit's counter on left, shelves above, clean floor for 6 display stands!)
    interior = canvas_cls(W, H)
    # Warm timber interior back wall
    interior.rect(14, 50, W - 28, H - 50, wall_in)
    for py in range(54, H, 10):
        interior.line(14, py, W - 15, py, wall_in_d)
    # Heavy vertical timber support beams
    for bx in (14, 86, 194, 302, 396, W - 22):
        interior.rect(bx, 50, 8, H - 50, wood_d)
        interior.rect(bx + 2, 50, 4, H - 50, wood)
    # Warm wooden floor planks + royal crimson carpet runner beneath the 6 display stands!
    interior.rect(14, H - 8, W - 28, 8, wood)
    interior.line(14, H - 8, W - 15, H - 8, wood_hi)
    interior.rect(92, H - 7, 294, 4, rgb(138, 38, 46))
    interior.line(92, H - 7, 385, H - 7, gold)

    # Upper Potion & Relic Shelves (kept high at y=68..88 so the 6 floor stands remain crystal-clear!)
    for sx in (26, 104, 212, 318):
        sw = 52 if sx == 26 else 74
        for sy in (72, 90):
            interior.rect(sx, sy, sw, 4, wood_hi)
            interior.rect(sx, sy + 4, sw, 2, wood_d)
            potion_cols = (rgb(232, 66, 62), rgb(76, 172, 252), rgb(92, 232, 118), rgb(184, 96, 244), rgb(248, 198, 66))
            count_p = (sw - 8) // 11
            for k in range(count_p):
                px_b = sx + 5 + k * 11
                pcol = potion_cols[(k + sy + sx) % len(potion_cols)]
                interior.rect(px_b, sy - 7, 6, 7, pcol)
                interior.rect(px_b + 1, sy - 9, 4, 2, rgb(224, 214, 196))
                interior.px(px_b + 1, sy - 5, rgb(255, 255, 255))

    # Warm Brass Hanging Chandeliers with candle flames
    for lx in (140, 248, 354):
        interior.line(lx, 50, lx, 60, gold)
        interior.rect(lx - 12, 60, 24, 3, gold)
        for cx_f in (lx - 10, lx, lx + 10):
            interior.rect(cx_f - 1, 56, 2, 4, rgb(246, 238, 214))
            interior.circle(cx_f, 54, 2, rgb(255, 216, 88))

    # Backvit's Compact Oak Cashier Desk on the far left (x=26..82)
    interior.rect(26, H - 28, 56, 20, wood)
    interior.rect(24, H - 30, 60, 5, wood_hi)
    interior.box(26, H - 28, 56, 20, wood_d)
    # Ledger book + shiny gold coins on Backvit's desk!
    interior.rect(32, H - 35, 14, 5, rgb(156, 44, 48))
    interior.rect(34, H - 34, 10, 3, rgb(242, 232, 206))
    for cx_c in (60, 64, 68, 62, 66):
        interior.circle(cx_c, H - 32, 2, gold)
    interior.save_png(tiles_dir / "shop_interior.png")

    # B) SHOP EXTERIOR FACADE (smoothly fades out as hero walks inside from the right street!)
    exterior = canvas_cls(W, H)
    # Lower dressed-stone plinth + upper medieval half-timbered plaster facade
    exterior.rect(12, 52, W - 24, H - 52, plaster)
    exterior.rect(12, H - 40, W - 24, 40, stone)
    for sy in range(H - 40, H, 10):
        exterior.line(12, sy, W - 13, sy, stone_d)
        exterior.line(12, sy + 1, W - 13, sy + 1, stone_hi)
    # Rich dark-oak fachwerk timber beams & diagonal cross-bracing
    exterior.box(12, 52, W - 24, H - 52, wood_d)
    for bx in (12, 92, 172, 252, 332, W - 20):
        exterior.rect(bx, 52, 8, H - 52, wood_d)
        exterior.rect(bx + 2, 52, 4, H - 52, wood)
    exterior.rect(12, 52, W - 24, 6, wood_d)
    exterior.rect(12, H - 44, W - 24, 5, wood_d)
    for x0 in (20, 100, 180, 260):
        _thick_line(exterior, x0, 58, x0 + 70, H - 45, wood_d, 3)
        _thick_line(exterior, x0 + 70, 58, x0, H - 45, wood_d, 3)

    # 4 wide glowing medieval leaded display windows + striped crimson-cream market awnings!
    for wx in (36, 116, 196, 276):
        exterior.rect(wx, 70, 38, 32, rgb(252, 218, 126))
        exterior.box(wx, 70, 38, 32, wood_d)
        exterior.line(wx + 19, 70, wx + 19, 101, wood_d)
        exterior.line(wx, 86, wx + 37, 86, wood_d)
        for k in range(6):
            ac = roof if k % 2 == 0 else rgb(236, 226, 204)
            exterior.rect(wx - 2 + k * 7, 62, 7, 10, ac)
        exterior.box(wx - 2, 62, 42, 10, wood_d)

    # Wide open arched entrance doorway on the right side facing the street!
    dx, dw, dh = 360, 56, 74
    exterior.rect(dx, H - dh, dw, dh, rgb(26, 18, 22))
    exterior.circle(dx + dw // 2, H - dh, dw // 2, rgb(26, 18, 22))
    for a_i in range(28):
        ang = math.pi + (a_i / 27.0) * math.pi
        ax = int(dx + dw // 2 + math.cos(ang) * (dw // 2 + 2))
        ay = int(H - dh + math.sin(ang) * (dw // 2 + 2))
        exterior.rect(ax - 2, ay - 2, 5, 5, stone_hi)
    # Hanging ornate golden Shop Sign beside doorway!
    exterior.line(W - 14, 72, W - 2, 72, wood_d)
    exterior.rect(W - 36, 74, 28, 20, wood)
    exterior.box(W - 36, 74, 28, 20, gold)
    exterior.circle(W - 22, 84, 6, gold)
    exterior.circle(W - 22, 84, 3, rgb(255, 246, 186))
    exterior.save_png(tiles_dir / "shop_exterior.png")

    # C) GRAND MEDIEVAL SHOP ROOF (always drawn on top so entering feels seamless!)
    roof_c = canvas_cls(W, H)
    roof_c.rect(54, 8, 20, 38, stone)
    roof_c.rect(52, 6, 24, 5, stone_hi)
    roof_c.box(54, 8, 20, 38, stone_d)
    _poly(roof_c, [(2, 56), (52, 12), (W - 52, 12), (W - 2, 56)], roof)
    _poly(roof_c, [(2, 56), (52, 12), (W // 2, 12), (W // 2 - 22, 56)], roof_hi)
    for ry in range(18, 54, 7):
        inset = int((56 - ry) * 0.95)
        roof_c.line(4 + inset, ry, W - 5 - inset, ry, roof_d)
    _poly(roof_c, [(W // 2 - 38, 54), (W // 2, 18), (W // 2 + 38, 54)], plaster)
    _poly(roof_c, [(W // 2 - 44, 54), (W // 2, 12), (W // 2 + 44, 54), (W // 2 + 36, 54), (W // 2, 20), (W // 2 - 36, 54)], wood_d)
    roof_c.rect(W // 2 - 7, 36, 14, 14, rgb(252, 218, 126))
    roof_c.box(W // 2 - 7, 36, 14, 14, wood_d)
    roof_c.rect(2, 52, W - 4, 6, wood_d)
    roof_c.line(2, 52, W - 3, 52, wood_hi)
    roof_c.save_png(tiles_dir / "shop_roof.png")

    # 3. Shiny Gold Coin Icon (12x12) for HUD & Shop!
    coin = canvas_cls(12, 12)
    coin.circle(6, 6, 5, rgb(184, 130, 28))
    coin.circle(6, 6, 4, gold)
    coin.circle(5, 5, 2, rgb(255, 246, 174))
    coin.rect(5, 3, 2, 6, rgb(184, 130, 28))
    coin.px(5, 4, rgb(255, 250, 210))
    coin.outline(OUTLINE)
    coin.save_png(tiles_dir / "coin_icon.png")

    # 4. In-World Shop Display Pedestals (34x32): active velvet stand & empty future-expansion stand!
    for fname, velvet, velvet_hi, trim in (
        ("shop_pedestal.png", rgb(138, 30, 44), rgb(186, 52, 66), gold),
        ("shop_pedestal_empty.png", rgb(62, 56, 72), rgb(88, 82, 102), rgb(134, 124, 114)),
    ):
        ped = canvas_cls(34, 32)
        # Carved wooden stand base & column
        ped.rect(3, 27, 28, 4, wood_d)
        ped.rect(4, 26, 26, 3, wood)
        ped.rect(6, 10, 22, 17, wood)
        ped.rect(8, 12, 18, 13, wood_d)
        ped.box(6, 10, 22, 17, wood_d)
        # Brass corner rivets
        for rx_p, ry_p in ((8, 12), (24, 12), (8, 23), (24, 23)):
            ped.px(rx_p, ry_p, trim)
        # Top tabletop ledge + velvet display cushion!
        ped.rect(2, 6, 30, 5, wood_hi)
        ped.box(2, 6, 30, 5, wood_d)
        ped.rect(5, 3, 24, 4, velvet)
        ped.line(6, 3, 27, 3, velvet_hi)
        ped.line(4, 7, 29, 7, trim)
        # Small parchment price-plaque plate mounted on front of pedestal
        ped.rect(8, 14, 18, 9, rgb(42, 30, 26))
        ped.box(8, 14, 18, 9, trim)
        ped.outline(OUTLINE)
        ped.save_png(tiles_dir / fname)

    # 5. Four 16-bit In-World Shop Upgrade Item Icons (20x20 each)!
    # A) Art: Winged Crimson Speed Boots (+10% speed)
    ic_art = canvas_cls(20, 20)
    # Boot silhouette
    ic_art.rect(5, 5, 6, 11, rgb(188, 38, 44))
    ic_art.rect(5, 12, 11, 5, rgb(216, 52, 52))
    ic_art.rect(5, 16, 11, 2, rgb(52, 46, 58))
    ic_art.rect(6, 6, 2, 8, rgb(244, 104, 86))
    ic_art.rect(5, 5, 6, 2, gold)
    # Golden speed wings fluttering off the heel!
    _poly(ic_art, [(1, 6), (6, 8), (6, 11), (2, 10)], rgb(255, 224, 106))
    _poly(ic_art, [(2, 4), (6, 6), (6, 8), (3, 7)], rgb(255, 246, 188))
    ic_art.px(16, 9, rgb(255, 224, 106))
    ic_art.px(17, 11, rgb(255, 184, 72))
    ic_art.outline(OUTLINE)
    ic_art.save_png(tiles_dir / "shop_icon_art_speed.png")

    # B) Kira: Assassin Hood + Neon Lime Glow ([Ctrl] hood / [C] neon)
    ic_kira = canvas_cls(20, 20)
    _poly(ic_kira, [(3, 16), (4, 6), (10, 2), (16, 6), (17, 16), (13, 14), (10, 16), (7, 14)], rgb(56, 30, 88))
    _poly(ic_kira, [(6, 14), (6, 8), (10, 5), (14, 8), (14, 14)], rgb(24, 14, 38))
    # Bright neon-lime trim along hood edge & glowing center diamond!
    ic_kira.line(4, 6, 10, 2, rgb(118, 255, 86))
    ic_kira.line(10, 2, 16, 6, rgb(118, 255, 86))
    ic_kira.line(5, 15, 7, 13, rgb(118, 255, 86))
    ic_kira.line(15, 15, 13, 13, rgb(118, 255, 86))
    _poly(ic_kira, [(10, 8), (12, 10), (10, 12), (8, 10)], rgb(126, 255, 96))
    ic_kira.px(10, 10, rgb(236, 255, 224))
    ic_kira.outline(OUTLINE)
    ic_kira.save_png(tiles_dir / "shop_icon_kira_style.png")

    # C) Phil: Elemental Fire + Ice Crystal (+1 Fireball & +1 Freezeball)
    ic_phil = canvas_cls(20, 20)
    # Left fiery orb
    ic_phil.circle(7, 11, 5, rgb(238, 92, 34))
    ic_phil.circle(7, 10, 3, rgb(255, 186, 62))
    ic_phil.px(6, 9, rgb(255, 248, 204))
    # Right frosty ice orb
    ic_phil.circle(13, 9, 5, rgb(56, 162, 242))
    ic_phil.circle(13, 8, 3, rgb(154, 232, 255))
    ic_phil.px(12, 7, rgb(242, 252, 255))
    # Golden arcane ring binding both elements
    ic_phil.line(6, 16, 14, 16, gold)
    ic_phil.px(10, 4, gold)
    ic_phil.px(10, 15, gold)
    ic_phil.outline(OUTLINE)
    ic_phil.save_png(tiles_dir / "shop_icon_phil_extra_spells.png")

    # D) Vic: Tech Flame Module (+1 Fireball per level)
    ic_vic = canvas_cls(20, 20)
    # Emerald-steel tech casing
    ic_vic.rect(4, 9, 12, 8, rgb(52, 146, 74))
    ic_vic.box(4, 9, 12, 8, rgb(114, 232, 126))
    ic_vic.rect(6, 11, 8, 4, rgb(26, 38, 36))
    # Blazing fireball core erupting from top of module!
    ic_vic.circle(10, 8, 4, rgb(246, 104, 34))
    ic_vic.circle(10, 7, 2, rgb(255, 214, 82))
    ic_vic.px(10, 3, rgb(255, 238, 142))
    ic_vic.px(8, 4, rgb(255, 142, 46))
    ic_vic.px(12, 4, rgb(255, 142, 46))
    ic_vic.rect(8, 12, 4, 2, rgb(255, 186, 64))
    ic_vic.outline(OUTLINE)
    ic_vic.save_png(tiles_dir / "shop_icon_vic_extra_fireball.png")
