"""16-bit sprites, portraits & Avatar-style mythical Pandora forest tiles for v0.8.0 Level 8 (Forest glade):
- Mythical Avatar-style sky (`forest_sky.png`) & giant bioluminescent trunks (`forest_trunks.png`)
- Wild mossy stone platforms (`forest_stone.png`) & luminous upper tree-crown canopies (`forest_canopy.png`)
- Vell (masked archer w/ glowing yellow-gold energy bow, captured in handcuffs, & unmasked purple elf face!)
- Vell masked & unmasked HD portraits (`vell_portrait.png`, `vell_unmasked_portrait.png`)
- Carnivorous Trap Tree (`carnivorous_tree.png` — crimson-patterned bulb w/ yellow flower crown & spiny vines!)
- Vell's golden-emerald arrow (`proj_vell_arrow.png`)
"""

from __future__ import annotations

import math
import random
from pathlib import Path
from typing import Tuple

Color = Tuple[int, int, int, int]
OUTLINE: Color = (16, 12, 26, 255)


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


def _limb(c, x0: int, y0: int, x1: int, y1: int, col: Color, w: int = 2) -> None:
    steps = max(1, max(abs(x1 - x0), abs(y1 - y0)))
    r = max(0, w // 2)
    for i in range(steps + 1):
        px = int(round(x0 + (x1 - x0) * (i / steps)))
        py = int(round(y0 + (y1 - y0) * (i / steps)))
        for dy in range(-r, r + 1):
            for dx in range(-r, r + 1):
                c.px(px + dx, py + dy, col)


def build_forest_assets(canvas_cls, pack_strip, sprites_dir: Path, tiles_dir: Path) -> None:
    rng = random.Random(808)

    # 1. Avatar-Style Mythical Pandora Forest Sky (480x270)
    sky = canvas_cls(480, 270)
    for y in range(270):
        t = y / 270.0
        r = int(20 + 36 * (t ** 1.1) + 18 * math.sin(t * math.pi))
        g = int(16 + 78 * (t ** 1.25))
        b = int(52 + 86 * (t ** 0.85))
        sky.rect(0, y, 480, 1, rgb(r, g, b))
    # Giant luminous gas-giant moon / celestial aurora halo in background
    sky.circle(362, 56, 38, rgb(76, 178, 224, 48))
    sky.circle(362, 56, 22, rgb(144, 212, 246, 118))
    sky.circle(372, 50, 19, rgb(32, 34, 72, 130))
    # Distant floating Pandora rock islands & mist silhouettes
    for ix, iy, iw, ih in ((84, 72, 44, 18), (234, 54, 56, 22), (412, 92, 38, 16)):
        _poly(sky, [(ix - iw // 2, iy), (ix + iw // 2, iy), (ix + iw // 4, iy + ih), (ix - iw // 5, iy + ih + 4)], rgb(34, 42, 82))
        sky.ellipse(ix, iy - 2, iw * 0.54, 6.0, rgb(38, 126, 146))
        # Hanging waterfall / vine ribbons from floating island
        sky.line(ix - 4, iy + ih, ix - 4, iy + ih + 26, rgb(92, 226, 242, 140))
        sky.line(ix + 5, iy + ih - 2, ix + 5, iy + ih + 18, rgb(162, 126, 232, 130))
    # Twinkling spirit stars
    for _ in range(52):
        sx, sy = rng.randint(2, 477), rng.randint(4, 120)
        sky.px(sx, sy, rgb(186, 246, 255) if rng.random() < 0.6 else rgb(255, 222, 168))
    sky.save_png(tiles_dir / "forest_sky.png")

    # 2. Bioluminescent Giant Pandora Tree Trunks Parallax (480x270)
    trunks = canvas_cls(480, 270)
    t_dark = rgb(24, 22, 50)
    t_mid = rgb(40, 34, 76)
    t_vein = rgb(54, 218, 228, 190)
    leaf_d = rgb(22, 46, 86)
    leaf_b = rgb(44, 152, 186)
    bloom = rgb(216, 74, 148)
    for tx, tw in ((38, 30), (144, 44), (266, 36), (382, 48), (456, 26)):
        _poly(trunks, [(tx - tw // 2, 270), (tx - tw // 3, 0), (tx + tw // 3, 0), (tx + tw // 2, 270)], t_dark)
        trunks.rect(tx - tw // 5, 0, max(4, tw // 3), 270, t_mid)
        # Glowing cyan bioluminescent veins spiraling along each colossal trunk
        for vy in range(18, 258, 26):
            trunks.line(tx - tw // 4, vy, tx + tw // 4, vy + 12, t_vein)
            trunks.px(tx, vy + 6, rgb(198, 255, 252))
        # High canopy arches & dangling luminous lotus pods
        trunks.ellipse(tx, 18, tw * 1.4, 26.0, leaf_d)
        trunks.ellipse(tx + 8, 24, tw * 0.9, 14.0, leaf_b)
        for lx in (tx - tw, tx + tw):
            llen = 28 + (tx % 24)
            trunks.line(lx, 26, lx, 26 + llen, rgb(66, 214, 224, 150))
            trunks.circle(lx, 26 + llen, 2, rgb(255, 228, 134))
        # Glowing pink/magenta forest mushrooms on trunk sides
        my = 152 + (tx % 40)
        trunks.ellipse(tx + tw // 3, my, 7.0, 3.0, bloom)
        trunks.px(tx + tw // 3, my - 1, rgb(255, 194, 232))
    trunks.save_png(tiles_dir / "forest_trunks.png")

    # 3. Wild Mossy Stone Platform Tile (32x32) for Lower Floor (Floor 1)
    stone = canvas_cls(32, 32, rgb(42, 46, 66))
    for y in range(0, 32, 10):
        stone.line(0, y, 31, y, rgb(24, 26, 40))
    for x in (0, 15, 31):
        stone.line(x, 0, x, 31, rgb(24, 26, 40))
    # Wild glowing teal-emerald moss & tangled roots blanketing top edge!
    stone.rect(0, 0, 32, 5, rgb(32, 118, 106))
    stone.rect(0, 0, 32, 2, rgb(68, 224, 198))
    for mx in range(2, 30, 5):
        mlen = 4 + (mx % 5)
        stone.rect(mx, 4, 3, mlen, rgb(28, 96, 88))
        stone.px(mx + 1, 3 + mlen, rgb(118, 255, 232))
    # Tiny glowing purple/gold wildflowers on stone moss
    stone.px(8, 1, rgb(248, 122, 196))
    stone.px(22, 2, rgb(255, 232, 118))
    stone.save_png(tiles_dir / "forest_stone.png")

    # 4. Bioluminescent Upper Tree-Crown Canopy Platform Tile (64x26) for Upper Floor (Floor 2)!
    canopy = canvas_cls(64, 26)
    # Thick twisted dark-violet branch underneath supporting the crown
    canopy.rect(0, 12, 64, 8, rgb(48, 34, 72))
    canopy.rect(0, 14, 64, 4, rgb(32, 22, 50))
    canopy.line(0, 13, 63, 13, rgb(92, 64, 126))
    # Lush glowing Pandora leaf tufts crowning the top walkable surface!
    for lx in range(6, 62, 11):
        canopy.ellipse(lx, 8, 9.0, 6.5, rgb(26, 76, 116))
        canopy.ellipse(lx, 6, 7.0, 4.5, rgb(46, 158, 186))
        canopy.ellipse(lx - 1, 4, 4.0, 2.2, rgb(104, 242, 232))
    # Glowing pink blossoms & tiny luminous tendrils dangling below the bough
    for bx in (14, 38, 54):
        canopy.circle(bx, 6, 2, rgb(236, 92, 168))
        canopy.px(bx, 5, rgb(255, 204, 236))
    for vx in (10, 28, 48):
        canopy.line(vx, 19, vx, 24, rgb(68, 224, 224))
        canopy.px(vx, 25, rgb(255, 238, 142))
    canopy.outline(OUTLINE)
    canopy.save_png(tiles_dir / "forest_canopy.png")

    # 5. VELL — Agile Mythical Forest Archer (56x64) faithful to BOTH user reference photos!
    # Photo 1 (masked): dark teal hood w/ pale cyan band, golden wing-ears, shadowed mask, emerald quiver, glowing yellow bow!
    # Photo 2 (unmasked): purple elf skin, braided white hair, golden ear fins & brow markings, glowing teal eyes, white cheek mark!
    v_hood_d = rgb(16, 36, 46)
    v_hood = rgb(26, 62, 74)
    v_hood_hi = rgb(86, 168, 166)
    v_cloak = rgb(20, 44, 52)
    v_gold = rgb(246, 178, 44)
    v_gold_hi = rgb(255, 244, 138)
    v_skin = rgb(108, 62, 118)       # Exact purple skin from Photo 2!
    v_skin_hi = rgb(142, 86, 152)
    v_hair = rgb(236, 232, 242)      # Braided silvery-white hair from Photo 2!
    v_hair_sh = rgb(184, 178, 202)
    v_eye = rgb(44, 212, 214)        # Bright cyan-teal eyes from Photo 2!
    v_pants = rgb(26, 24, 44)
    v_boot = rgb(36, 118, 122)
    v_emerald = rgb(54, 228, 146)

    def draw_vell(pose: str, idx: int) -> object:
        c = canvas_cls(56, 64)
        bob = (1 if idx % 2 else 0) if pose in ("run", "flee") else (1 if idx == 1 else 0)
        lean = 4 if pose == "flee" else (2 if pose == "run" else (0 if pose in ("captured", "unmasked") else 1))
        cx = 26 + lean
        hip_y = 42 + bob

        # Emerald quiver with glowing fletched arrows strapped behind back (except when captured!)
        if pose not in ("captured", "unmasked"):
            _limb(c, cx - 10, 20 + bob, cx - 3, 33 + bob, rgb(74, 48, 42), 3)
            for k in range(3):
                c.line(cx - 12 + k * 2, 16 + bob + k, cx - 8 + k * 2, 21 + bob + k, v_emerald)

        # Agile slender legs & turquoise-trimmed assassin boots (from Photo 1!)
        step = int(math.sin(idx * math.pi * 0.5) * 6) if pose in ("run", "flee") else 0
        _limb(c, cx - 2, hip_y, cx - 4 - step, 58, v_pants, 2)
        _limb(c, cx + 2, hip_y, cx + 4 + step, 58, v_pants, 2)
        c.rect(cx - 6 - step, 52, 6, 8, v_boot)
        c.rect(cx + 2 + step, 52, 6, 8, v_boot)
        c.line(cx - 6 - step, 52, cx - 1 - step, 52, v_hood_hi)
        c.line(cx + 2 + step, 52, cx + 7 + step, 52, v_hood_hi)

        # Forest tunic & teal-trimmed cloak skirt
        _poly(c, [(cx - 6, 28 + bob), (cx + 6, 28 + bob), (cx + 8, 44 + bob), (cx - 8, 44 + bob)], v_cloak)
        c.line(cx - 7, 43 + bob, cx + 7, 43 + bob, v_hood_hi)
        c.rect(cx - 4, 28 + bob, 8, 12, v_hood)

        # Head (Masked w/ dark teal hood & golden ear tips vs Unmasked showing purple elf face & white braids!)
        hx, hy = cx - 6, 13 + bob
        if pose == "unmasked":
            # Long flowing white braid behind shoulder
            _limb(c, cx - 3, 22 + bob, cx - 10, 38 + bob, v_hair, 3)
            c.px(cx - 7, 30 + bob, v_hood_d)
            c.px(cx - 9, 35 + bob, v_hood_d)
            # Purple elven face
            c.ellipse(cx, hy + 7, 6.5, 6.8, v_skin)
            c.ellipse(cx + 1, hy + 6, 4.5, 4.8, v_skin_hi)
            # Swept white hair + golden elf ear tips + golden brow markings!
            _poly(c, [(cx - 7, hy + 5), (cx - 6, hy - 1), (cx + 6, hy - 1), (cx + 7, hy + 4), (cx + 2, hy + 2), (cx - 3, hy + 2)], v_hair)
            c.line(cx - 5, hy + 1, cx + 4, hy + 1, v_hair_sh)
            _poly(c, [(cx - 6, hy + 5), (cx - 11, hy + 2), (cx - 6, hy + 8)], v_gold)
            _poly(c, [(cx + 6, hy + 5), (cx + 10, hy + 3), (cx + 6, hy + 7)], v_gold)
            # Golden brow crests + large luminous turquoise eyes + white cheek mark!
            c.line(cx - 2, hy + 3, cx, hy + 3, v_gold)
            c.line(cx + 3, hy + 3, cx + 5, hy + 3, v_gold)
            c.rect(cx - 1, hy + 6, 3, 3, v_eye)
            c.rect(cx + 4, hy + 6, 3, 3, v_eye)
            c.px(cx, hy + 7, rgb(16, 30, 42))
            c.px(cx + 5, hy + 7, rgb(16, 30, 42))
            c.px(cx + 3, hy + 10, rgb(246, 248, 255))  # Glowing white mark on cheek!
        else:
            # Iconic dark teal hood w/ pale cyan band, golden wing-ear tips & dark shadowed triangular mask!
            _poly(c, [(cx - 8, hy + 14), (cx - 9, hy + 3), (cx, hy - 4), (cx + 9, hy + 3), (cx + 8, hy + 14)], v_hood_d)
            _poly(c, [(cx - 6, hy + 3), (cx, hy - 3), (cx + 6, hy + 3), (cx + 3, hy + 4), (cx - 3, hy + 4)], v_hood_hi)
            # Golden ear-fins peeking from hood sides
            _poly(c, [(cx - 8, hy + 5), (cx - 12, hy + 1), (cx - 7, hy + 8)], v_gold)
            _poly(c, [(cx + 8, hy + 5), (cx + 12, hy + 1), (cx + 7, hy + 8)], v_gold)
            # Pointed dark wooden/shadowed forest mask (from Photo 1!)
            _poly(c, [(cx - 5, hy + 5), (cx + 6, hy + 5), (cx + 1, hy + 17)], rgb(46, 34, 30))
            c.line(cx - 2, hy + 7, cx, hy + 14, rgb(28, 20, 22))
            c.line(cx + 3, hy + 7, cx + 1, hy + 14, rgb(28, 20, 22))

        # Arms & Glowing Golden Energy Bow (or steel handcuffs when captured!)
        if pose == "captured":
            _limb(c, cx - 4, 30 + bob, cx + 2, 35 + bob, v_hood, 2)
            _limb(c, cx + 4, 30 + bob, cx + 4, 35 + bob, v_hood, 2)
            # Heavy steel handcuffs around her wrists (matching Farmer's capture!)
            c.rect(cx - 1, 34 + bob, 4, 4, rgb(156, 168, 186))
            c.rect(cx + 4, 34 + bob, 4, 4, rgb(156, 168, 186))
            c.line(cx + 2, 36 + bob, cx + 4, 36 + bob, rgb(224, 232, 246))
        elif pose == "unmasked":
            _limb(c, cx - 4, 30 + bob, cx - 7, 38 + bob, v_hood, 2)
            _limb(c, cx + 4, 30 + bob, cx + 8, 37 + bob, v_hood, 2)
        else:
            # Iconic glowing golden energy bow w/ radiant golden ring-sight! (Photo 1)
            bx = cx + 10 if pose == "shoot" else cx + 7
            by = 30 + bob
            _limb(c, cx + 3, 30 + bob, bx, by, v_hood, 2)
            # Curved olive-gold bow limbs
            _limb(c, bx - 2, by - 12, bx + 4, by, rgb(138, 128, 62), 2)
            _limb(c, bx + 4, by, bx - 2, by + 12, rgb(138, 128, 62), 2)
            # Bright glowing yellow-gold laser bowstring!
            pull = -5 if (pose == "shoot" and idx >= 1) else 0
            c.line(bx - 2, by - 11, bx - 2 + pull, by, v_gold_hi)
            c.line(bx - 2 + pull, by, bx - 2, by + 11, v_gold_hi)
            # Glowing circular golden sight ring at center of bow!
            c.circle(bx + 2, by, 3, v_gold)
            c.px(bx + 2, by, v_gold_hi)
            if pose == "shoot" and idx >= 1:
                c.line(bx - 2 + pull, by, bx + 11, by, v_emerald)
                c.px(bx + 11, by, v_gold_hi)

        c.outline(OUTLINE)
        return c

    pack_strip([draw_vell("idle", i) for i in range(4)], sprites_dir / "vell_idle.png")
    pack_strip([draw_vell("run", i) for i in range(4)], sprites_dir / "vell_run.png")
    pack_strip([draw_vell("shoot", i) for i in range(3)], sprites_dir / "vell_shoot.png")
    pack_strip([draw_vell("flee", i) for i in range(4)], sprites_dir / "vell_flee.png")
    pack_strip([draw_vell("captured", i) for i in range(2)], sprites_dir / "vell_captured.png")
    pack_strip([draw_vell("unmasked", i) for i in range(2)], sprites_dir / "vell_unmasked.png")

    # 6. Vell's Portraits (48x48): Masked ("...") & Unmasked (Photo 2 — purple elf face, white braids, teal eyes!)
    pm = canvas_cls(48, 48, rgb(20, 26, 44))
    _poly(pm, [(8, 46), (10, 14), (24, 4), (38, 14), (40, 46)], v_hood_d)
    _poly(pm, [(13, 14), (24, 6), (35, 14), (30, 18), (18, 18)], v_hood_hi)
    _poly(pm, [(10, 18), (4, 10), (12, 24)], v_gold)
    _poly(pm, [(38, 18), (44, 10), (36, 24)], v_gold)
    _poly(pm, [(14, 18), (34, 18), (24, 42)], rgb(46, 34, 30))
    pm.line(20, 22, 24, 36, rgb(24, 18, 20))
    pm.line(28, 22, 24, 36, rgb(24, 18, 20))
    pm.box(0, 0, 48, 48, v_hood_hi)
    pm.save_png(sprites_dir / "vell_portrait.png")

    pu = canvas_cls(48, 48, rgb(28, 22, 52))
    # Silvery-white flowing braids & hair framing her face (exact Photo 2!)
    pu.ellipse(24, 18, 19.0, 15.0, v_hair)
    pu.ellipse(24, 16, 16.0, 11.0, rgb(248, 246, 255))
    _limb(pu, 10, 24, 8, 44, v_hair, 4)
    _limb(pu, 38, 24, 40, 44, v_hair, 4)
    pu.rect(7, 32, 4, 3, v_hood_d)
    pu.rect(37, 32, 4, 3, v_hood_d)
    # Golden pointed elf ear fins!
    _poly(pu, [(9, 24), (2, 18), (8, 30)], v_gold)
    _poly(pu, [(39, 24), (46, 18), (40, 30)], v_gold)
    # Purple elf face & neck
    pu.rect(19, 36, 10, 12, v_cloak)
    pu.rect(20, 34, 8, 6, v_skin)
    pu.ellipse(24, 24, 13.5, 13.0, v_skin)
    pu.ellipse(24, 23, 11.0, 10.5, v_skin_hi)
    # Golden flame-like forehead markings above eyebrows!
    _poly(pu, [(14, 15), (21, 14), (22, 17), (15, 17)], v_gold)
    _poly(pu, [(34, 15), (27, 14), (26, 17), (33, 17)], v_gold)
    # Large luminous cyan-teal eyes + dark pupils + crisp highlights!
    for ex in (18, 30):
        pu.ellipse(ex, 24, 4.5, 3.6, rgb(236, 246, 252))
        pu.circle(ex, 24, 3, v_eye)
        pu.circle(ex, 24, 1, rgb(16, 22, 34))
        pu.px(ex - 1, 22, rgb(255, 255, 255))
    # Soft mouth & iconic glowing white '<' mark on right cheek!
    pu.line(21, 32, 27, 32, rgb(146, 76, 116))
    pu.line(31, 29, 34, 28, rgb(250, 252, 255))
    pu.line(31, 29, 34, 31, rgb(250, 252, 255))
    pu.box(0, 0, 48, 48, v_gold)
    pu.save_png(sprites_dir / "vell_unmasked_portrait.png")

    # 7. Vell's Glowing Energy Arrow (16x6)
    arr = canvas_cls(16, 6)
    arr.line(1, 3, 12, 3, v_emerald)
    arr.line(2, 2, 11, 2, v_gold_hi)
    _poly(arr, [(11, 1), (15, 3), (11, 5)], v_gold_hi)
    arr.line(1, 1, 4, 3, v_emerald)
    arr.line(1, 5, 4, 3, v_emerald)
    arr.outline(OUTLINE)
    arr.save_png(sprites_dir / "proj_vell_arrow.png")

    # 8. Carnivorous Trap Tree (64x86 x 4 frames) faithful to Photo 3 (spiny green stalk, crimson bulb w/ eye pattern, yellow top flower!)
    stem_d = rgb(34, 62, 28)
    stem_m = rgb(62, 116, 44)
    stem_hi = rgb(118, 186, 74)
    bulb_d = rgb(86, 20, 46)
    bulb_m = rgb(156, 36, 74)
    bulb_hi = rgb(216, 72, 114)
    bulb_eye = rgb(255, 116, 146)
    petal = rgb(252, 214, 52)
    petal_hi = rgb(255, 248, 152)

    def draw_tree(idx: int) -> object:
        c = canvas_cls(64, 86)
        sway = int(math.sin(idx * math.pi * 0.5) * 3)
        cx = 32 + sway
        # Thick gnarled spiny green stalk rising from roots
        _poly(c, [(24, 85), (cx - 7, 46), (cx + 7, 46), (40, 85)], stem_d)
        _poly(c, [(28, 85), (cx - 4, 46), (cx + 4, 46), (36, 85)], stem_m)
        for sy in range(52, 82, 7):
            c.px(cx - 7, sy, stem_hi)
            c.px(cx + 7, sy + 2, stem_hi)
        # Curled luminous green sepal leaves beneath the crimson bulb
        _limb(c, cx - 6, 48, cx - 18, 56 + (idx % 2) * 2, stem_m, 3)
        _limb(c, cx + 6, 48, cx + 18, 56 - (idx % 2) * 2, stem_m, 3)
        _limb(c, cx - 18, 56, cx - 24, 48, stem_hi, 2)
        _limb(c, cx + 18, 56, cx + 24, 48, stem_hi, 2)
        # Massive teardrop-shaped crimson-magenta pitcher bulb (Photo 3!)
        _poly(c, [(cx, 13), (cx + 15, 26), (cx + 17, 42), (cx + 9, 50), (cx - 9, 50), (cx - 17, 42), (cx - 15, 26)], bulb_d)
        _poly(c, [(cx, 15), (cx + 13, 27), (cx + 14, 41), (cx + 7, 48), (cx - 7, 48), (cx - 14, 41), (cx - 13, 27)], bulb_m)
        # Iconic dark crimson arched tribal rings & glowing pink center eye-spot on the bulb!
        c.ellipse(cx, 35, 9.0, 10.0, bulb_d)
        c.ellipse(cx, 35, 7.0, 8.0, bulb_hi)
        c.circle(cx, 33, 4, bulb_d)
        c.circle(cx, 33, 2, bulb_eye if idx % 2 == 0 else petal)
        # Bright yellow flower crown blossoming right at the top of the crimson bulb (Photo 3!)
        for dx_p, dy_p in ((-6, 11), (0, 8), (6, 11), (-4, 14), (4, 14)):
            c.circle(cx + dx_p, dy_p, 3, petal)
            c.px(cx + dx_p, dy_p - 1, petal_hi)
        c.outline(OUTLINE)
        return c

    pack_strip([draw_tree(i) for i in range(4)], sprites_dir / "carnivorous_tree.png")

    # 9. Dormant Stealth Trap-Tree / Harmless Pandora Flora (64x86 x 2 frames) — blends naturally into the forest!
    f_stem_d = rgb(24, 46, 54)
    f_stem_m = rgb(36, 78, 86)
    f_leaf_d = rgb(28, 66, 82)
    f_leaf_m = rgb(44, 126, 134)
    f_leaf_hi = rgb(98, 224, 214)
    f_bud_d = rgb(46, 28, 72)
    f_bud_m = rgb(78, 46, 112)
    f_bud_hi = rgb(138, 198, 232)

    def draw_dormant_flora(idx: int) -> object:
        c = canvas_cls(64, 86)
        sway = 1 if idx == 1 else 0
        cx = 32 + sway
        # Low serene Pandora fern base & slender dark-teal stem blending with mossy rock!
        _poly(c, [(27, 85), (cx - 4, 58), (cx + 4, 58), (37, 85)], f_stem_d)
        _poly(c, [(30, 85), (cx - 2, 58), (cx + 2, 58), (34, 85)], f_stem_m)
        # Soft drooping bioluminescent fern fronds on left & right
        for side in (-1, 1):
            _limb(c, cx + side * 2, 74, cx + side * 16, 66 + sway, f_leaf_d, 3)
            _limb(c, cx + side * 16, 66 + sway, cx + side * 21, 74, f_leaf_m, 2)
            _limb(c, cx + side * 2, 64, cx + side * 13, 56 - sway, f_leaf_m, 2)
            c.px(cx + side * 21, 74, f_leaf_hi)
            c.px(cx + side * 14, 56 - sway, f_leaf_hi)
        # Small closed calm indigo-violet forest bud (hides the crimson predator completely!)
        _poly(c, [(cx, 46), (cx + 7, 54), (cx + 5, 62), (cx - 5, 62), (cx - 7, 54)], f_bud_d)
        _poly(c, [(cx, 48), (cx + 5, 55), (cx + 3, 60), (cx - 3, 60), (cx - 5, 55)], f_bud_m)
        c.px(cx, 50, f_bud_hi)
        c.px(cx - 2, 54, f_leaf_hi)
        c.px(cx + 2, 54, f_leaf_hi)
        c.outline(OUTLINE)
        return c

    pack_strip([draw_dormant_flora(i) for i in range(2)], sprites_dir / "carnivorous_tree_dormant.png")
