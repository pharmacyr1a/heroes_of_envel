"""16-bit light-fantasy sprite generators for Level 3: Farm (Farmer, Morgart Robot, House, Corn, Mill)."""

from __future__ import annotations

import math
import random
from pathlib import Path
from typing import Tuple

Color = Tuple[int, int, int, int]
OUTLINE: Color = (22, 18, 28, 255)


def rgb(r: int, g: int, b: int, a: int = 255) -> Color:
    return (max(0, min(255, r)), max(0, min(255, g)), max(0, min(255, b)), max(0, min(255, a)))


def _poly(c, pts: list[tuple[int, int]], color: Color) -> None:
    if len(pts) < 3:
        return
    min_y = min(p[1] for p in pts)
    max_y = max(p[1] for p in pts)
    n = len(pts)
    for y in range(min_y, max_y + 1):
        xs = []
        for i in range(n):
            x1, y1 = pts[i]
            x2, y2 = pts[(i + 1) % n]
            if y1 == y2:
                continue
            if min(y1, y2) <= y < max(y1, y2):
                xs.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        xs.sort()
        for j in range(0, len(xs) - 1, 2):
            for x in range(int(round(xs[j])), int(round(xs[j + 1])) + 1):
                c.px(x, y, color)


def _thick_line(c, x0: int, y0: int, x1: int, y1: int, color: Color, thickness: int = 2) -> None:
    dx, dy = x1 - x0, y1 - y0
    steps = max(1, int(max(abs(dx), abs(dy))))
    for s in range(steps + 1):
        ix = int(round(x0 + dx * s / steps))
        iy = int(round(y0 + dy * s / steps))
        if thickness <= 1:
            c.px(ix, iy, color)
        else:
            c.rect(ix, iy, thickness, thickness, color)


# ---------------------------------------------------------------------------
# 1. FARMER NPC (44x52 + 44x44 portrait) — Lavender elf-eared farmer w/ green bandana & overalls!
# ---------------------------------------------------------------------------


def build_farmer_sprites(canvas_cls, pack_strip, sprites_dir: Path) -> None:
    skin = rgb(176, 140, 178)
    skin_hi = rgb(206, 172, 208)
    skin_sh = rgb(134, 102, 140)
    hair_w = rgb(232, 226, 218)
    hair_sh = rgb(186, 178, 172)
    bandana = rgb(36, 146, 86)
    bandana_d = rgb(22, 98, 56)
    shirt = rgb(228, 208, 176)
    overalls = rgb(88, 94, 106)
    overalls_d = rgb(58, 62, 72)
    belt = rgb(132, 86, 48)
    glove = rgb(146, 92, 50)
    boot = rgb(118, 66, 38)
    eye_g = rgb(196, 162, 56)

    def draw_farmer(bob: int = 0, captured: bool = False, blink: bool = False) -> object:
        c = canvas_cls(44, 52)
        cx = 21
        by = 1 + bob

        # Long dark-slate denim overall legs + chunky brown farm boots
        c.rect(cx - 5, 34 + by, 4, 11, overalls_d)
        c.rect(cx + 1, 34 + by, 4, 11, overalls)
        c.rect(cx - 6, 44 + by, 6, 5, boot)
        c.rect(cx + 1, 44 + by, 6, 5, boot)

        # Cream rolled-sleeve shirt + dark-slate one-strap overalls + brown belt
        c.rect(cx - 6, 22 + by, 12, 13, shirt)
        _poly(c, [(cx - 5, 27 + by), (cx + 5, 22 + by), (cx + 5, 35 + by), (cx - 5, 35 + by)], overalls)
        c.line(cx + 3, 21 + by, cx + 3, 27 + by, overalls)  # single overall strap!
        c.rect(cx - 6, 32 + by, 12, 2, belt)
        c.rect(cx - 1, 32 + by, 3, 2, rgb(206, 210, 216))  # buckle

        # Arms + brown leather work gloves (bound together in front with steel handcuffs when captured!)
        if captured:
            # Slumped shoulders & forearms pulled together in front of waist
            c.rect(cx - 8, 24 + by, 3, 7, shirt)
            c.rect(cx + 5, 24 + by, 3, 7, shirt)
            c.rect(cx - 6, 29 + by, 5, 4, glove)
            c.rect(cx + 1, 29 + by, 5, 4, glove)
            # Medieval iron/steel handcuffs + short chain links across wrists!
            cuff_d = rgb(58, 64, 74)
            cuff_hi = rgb(164, 174, 188)
            c.rect(cx - 6, 28 + by, 4, 3, cuff_d)
            c.line(cx - 5, 28 + by, cx - 3, 28 + by, cuff_hi)
            c.rect(cx + 2, 28 + by, 4, 3, cuff_d)
            c.line(cx + 3, 28 + by, cx + 5, 28 + by, cuff_hi)
            # Short steel chain linking the two cuffs
            c.line(cx - 2, 29 + by, cx + 2, 29 + by, cuff_hi)
            c.px(cx, 30 + by, cuff_d)
        else:
            c.rect(cx - 9, 23 + by, 3, 8, shirt)
            c.rect(cx - 10, 30 + by, 4, 5, glove)
            c.rect(cx + 6, 23 + by, 3, 8, shirt)
            c.rect(cx + 6, 30 + by, 4, 5, glove)

        # Emerald-green bandana around neck!
        _poly(c, [(cx - 4, 20 + by), (cx + 4, 20 + by), (cx, 26 + by)], bandana)
        c.line(cx - 3, 20 + by, cx + 3, 20 + by, bandana_d)

        # Head + big pointed elf-like lavender ears (drooping slightly when sad/captured!)
        hx, hy = cx - 5, (9 if captured else 8) + by
        ear_dy = 2 if captured else 0
        _poly(c, [(hx - 5, hy + 2 + ear_dy), (hx, hy + 4), (hx, hy + 8)], skin_sh)  # Left elf ear!
        _poly(c, [(hx + 15, hy + 2 + ear_dy), (hx + 10, hy + 4), (hx + 10, hy + 8)], skin)  # Right elf ear!
        _poly(c, [(hx + 1, hy + 1), (hx + 9, hy + 1), (hx + 11, hy + 5), (hx + 9, hy + 11), (hx + 5, hy + 13), (hx + 1, hy + 11), (hx - 1, hy + 5)], skin)
        c.rect(hx + 3, hy + 2, 5, 3, skin_hi)

        # Tousled white hair & pointed white goatee beard!
        _poly(c, [(hx, hy + 2), (hx + 1, hy - 3), (hx + 5, hy - 5), (hx + 9, hy - 3), (hx + 10, hy + 2), (hx + 5, hy + 1)], hair_w)
        c.line(hx + 2, hy - 2, hx + 8, hy - 2, hair_sh)
        _poly(c, [(hx + 3, hy + 11), (hx + 7, hy + 11), (hx + 5, hy + 14)], hair_w)  # white goatee!

        # Golden eyes, expressive brows & mouth (clearly sad/worried when captured!)
        if captured:
            # Sad slanted-up inner eyebrows (/ \)
            c.line(hx + 1, hy + 5, hx + 4, hy + 4, hair_w)
            c.line(hx + 6, hy + 4, hx + 9, hy + 5, hair_w)
            # Worried eyes looking down
            c.rect(hx + 2, hy + 6, 2, 2, eye_g)
            c.px(hx + 2, hy + 7, OUTLINE)
            c.rect(hx + 7, hy + 6, 2, 2, eye_g)
            c.px(hx + 7, hy + 7, OUTLINE)
            # Clearly sad downturned frown mouth!
            c.px(hx + 3, hy + 10, OUTLINE)
            c.line(hx + 4, hy + 9, hx + 6, hy + 9, OUTLINE)
            c.px(hx + 7, hy + 10, OUTLINE)
        else:
            c.line(hx + 1, hy + 4, hx + 4, hy + 4, hair_w)
            c.line(hx + 6, hy + 4, hx + 9, hy + 4, hair_w)
            if not blink:
                c.rect(hx + 2, hy + 6, 2, 2, eye_g)
                c.px(hx + 3, hy + 6, OUTLINE)
                c.rect(hx + 7, hy + 6, 2, 2, eye_g)
                c.px(hx + 8, hy + 6, OUTLINE)
            else:
                c.line(hx + 2, hy + 7, hx + 3, hy + 7, OUTLINE)
                c.line(hx + 7, hy + 7, hx + 8, hy + 7, OUTLINE)
            # Friendly calm mouth
            c.line(hx + 4, hy + 10, hx + 6, hy + 10, rgb(104, 66, 98))

        c.outline(OUTLINE)
        return c

    pack_strip([draw_farmer(0), draw_farmer(1), draw_farmer(1, blink=True), draw_farmer(0)], sprites_dir / "farmer_idle.png")
    pack_strip([draw_farmer(0, captured=True), draw_farmer(1, captured=True)], sprites_dir / "farmer_captured.png")

    # Farmer Dialogue Portrait (44x44)
    p = canvas_cls(44, 44, rgb(28, 34, 28))
    p.box(0, 0, 44, 44, rgb(196, 152, 78))
    p.box(1, 1, 42, 42, rgb(52, 62, 48))
    # Elf ears
    _poly(p, [(4, 14), (13, 17), (13, 25)], skin_sh)
    _poly(p, [(40, 14), (31, 17), (31, 25)], skin)
    # Face
    _poly(p, [(13, 11), (31, 11), (33, 21), (29, 32), (22, 35), (15, 32), (11, 21)], skin)
    p.rect(17, 13, 10, 5, skin_hi)
    # White tousled hair & goatee
    _poly(p, [(12, 13), (14, 6), (22, 3), (30, 6), (32, 13), (22, 10)], hair_w)
    _poly(p, [(18, 31), (26, 31), (22, 37)], hair_w)
    # Green bandana
    _poly(p, [(14, 36), (30, 36), (22, 42)], bandana)
    # Eyes & brows
    p.rect(14, 16, 6, 2, hair_w)
    p.rect(24, 16, 6, 2, hair_w)
    p.rect(15, 20, 4, 3, rgb(246, 246, 242))
    p.rect(16, 20, 3, 3, eye_g)
    p.px(17, 21, OUTLINE)
    p.rect(25, 20, 4, 3, rgb(246, 246, 242))
    p.rect(26, 20, 3, 3, eye_g)
    p.px(27, 21, OUTLINE)
    p.save_png(sprites_dir / "farmer_portrait.png")


# ---------------------------------------------------------------------------
# 2. MORGART'S ROBOT SOLDIER (60x56, facing RIGHT) — Carved ivory mask, gear torso, cyan blade & shield!
# ---------------------------------------------------------------------------


def build_robot_sprites(canvas_cls, pack_strip, sprites_dir: Path) -> None:
    metal = rgb(44, 52, 58)
    metal_hi = rgb(86, 98, 106)
    metal_d = rgb(24, 28, 34)
    cyan = rgb(62, 232, 204)
    cyan_hi = rgb(196, 255, 244)
    cyan_sh = rgb(36, 152, 136)
    mask_iv = rgb(216, 202, 168)
    mask_sh = rgb(154, 138, 106)
    wire_r = rgb(152, 42, 48)

    def draw_robot(pose: str, idx: int, shield_broken: bool = False) -> object:
        c = canvas_cls(60, 56)
        if pose == "death":
            c.circle(28, 44, 8, metal_d, fill=False)
            c.rect(16, 45, 24, 5, metal)
            c.ellipse(36, 43, 4.5, 5.0, mask_iv)
            c.px(35, 43, cyan_sh)
            c.px(38, 43, cyan_sh)
            c.outline(OUTLINE)
            return c

        bob = (1 if idx % 2 else 0) if pose in ("walk", "guard") else 0
        lean = 3 if pose == "attack" and idx in (1, 2) else (-2 if pose == "hurt" else 0)
        cx, cy = 28 + lean, 25 + bob

        # Slender dark mechanical legs with glowing cyan energy stripes!
        step = int(math.sin(idx * 1.1) * 6) if pose == "walk" else 0
        _thick_line(c, cx - 4, cy + 8, cx - 9 - step, cy + 18, metal_d, 3)
        _thick_line(c, cx - 9 - step, cy + 18, cx - 7 - step, cy + 28, metal, 2)
        c.line(cx - 5, cy + 11, cx - 8 - step, cy + 17, cyan)

        _thick_line(c, cx + 4, cy + 8, cx + 8 + step, cy + 18, metal, 3)
        _thick_line(c, cx + 8 + step, cy + 18, cx + 6 + step, cy + 28, metal_d, 2)
        c.line(cx + 5, cy + 11, cx + 7 + step, cy + 17, cyan)

        # Iconic dark circular gear-ring torso with glowing cyan core & red cables!
        c.circle(cx, cy, 10, metal_d)
        c.circle(cx, cy, 9, metal)
        c.circle(cx, cy, 6, cyan_sh)
        c.circle(cx, cy, 4, cyan)
        # Gear teeth around upper shoulders
        for a in range(6):
            ang = -math.pi * 0.85 + a * 0.34
            gx = int(round(cx + math.cos(ang) * 10.5))
            gy = int(round(cy + math.sin(ang) * 10.5))
            c.rect(gx - 1, gy - 1, 3, 3, metal_hi)
        c.line(cx - 4, cy - 8, cx + 4, cy - 7, wire_r)

        # Carved ivory theatrical mask face with glowing cyan oval eyes (matching reference 2!)
        mx, my = cx + 1, cy - 2
        c.ellipse(mx, my, 5.2, 6.2, mask_iv)
        c.ellipse(mx - 2, my, 2.5, 5.2, mask_sh)
        # Dark vertical theatrical eye markings
        c.line(mx - 2, my - 4, mx - 2, my + 4, metal_d)
        c.line(mx + 2, my - 4, mx + 2, my + 4, metal_d)
        # Bright glowing cyan oval eyes!
        c.rect(mx - 3, my - 1, 2, 3, cyan)
        c.px(mx - 2, my, cyan_hi)
        c.rect(mx + 2, my - 1, 2, 3, cyan)
        c.px(mx + 3, my, cyan_hi)
        # Two small dark antennae atop mask
        c.line(mx - 3, my - 5, mx - 6, my - 9, metal)
        c.line(mx + 3, my - 5, mx + 6, my - 9, metal)

        # Right arm & sleek glowing cyan energy sword!
        if pose == "attack":
            if idx == 0:
                _thick_line(c, cx + 7, cy - 3, cx + 4, cy - 12, metal, 2)
                _thick_line(c, cx + 4, cy - 12, cx - 5, cy - 22, cyan, 2)
            elif idx in (1, 2):
                _thick_line(c, cx + 8, cy - 1, cx + 16, cy - 1, metal, 2)
                c.rect(cx + 16, cy - 2, 13, 3, cyan)
                c.line(cx + 17, cy - 1, cx + 28, cy - 1, cyan_hi)
                for a in range(-10, 11):
                    ax = cx + 24 + int(5 * math.cos(a * 0.14))
                    c.px(ax, cy + a, rgb(86, 248, 224, 220))
            else:
                _thick_line(c, cx + 7, cy, cx + 14, cy + 6, metal, 2)
                _thick_line(c, cx + 14, cy + 6, cx + 22, cy + 12, cyan_sh, 2)
        elif pose != "guard":
            _thick_line(c, cx - 8, cy - 2, cx - 15, cy - 7, metal, 2)
            c.line(cx - 11, cy - 4, cx - 14, cy - 6, cyan)
            # Energy blade raised ready
            _thick_line(c, cx - 15, cy - 7, cx - 17, cy - 20, cyan, 2)
            c.line(cx - 15, cy - 8, cx - 16, cy - 19, cyan_hi)

        # Left arm & HUGE dramatic translucent glowing cyan curved energy shield (from ref 2!)
        if not shield_broken:
            if pose == "guard":
                # Raised squarely in front protecting body — loses ability to attack!
                _thick_line(c, cx + 8, cy, cx + 14, cy, metal, 2)
                sx, sy = cx + 13, cy - 14
                _poly(c, [(sx, sy + 2), (sx + 10, sy - 4), (sx + 12, sy + 14), (sx + 9, sy + 30), (sx, sy + 24)], rgb(54, 214, 186, 200))
                _poly(c, [(sx + 2, sy + 4), (sx + 8, sy), (sx + 10, sy + 14), (sx + 7, sy + 26), (sx + 2, sy + 22)], rgb(124, 246, 226, 215))
                # White emblem diamond & inner line
                c.rect(sx + 4, sy + 12, 3, 3, rgb(246, 255, 255))
                c.line(sx + 8, sy + 1, sx + 10, sy + 14, rgb(236, 255, 252))
            else:
                _thick_line(c, cx + 8, cy, cx + 13, cy + 4, metal, 2)
                sx, sy = cx + 12, cy - 7
                _poly(c, [(sx, sy + 2), (sx + 7, sy - 3), (sx + 9, sy + 9), (sx + 6, sy + 20), (sx, sy + 16)], rgb(54, 214, 186, 175))
                c.rect(sx + 3, sy + 7, 2, 2, rgb(246, 255, 255))

        c.outline(OUTLINE)
        return c

    pack_strip([draw_robot("walk", i, False) for i in range(6)], sprites_dir / "robot_walk.png")
    pack_strip([draw_robot("walk", i, True) for i in range(6)], sprites_dir / "robot_walk_noshield.png")
    pack_strip([draw_robot("attack", i, False) for i in range(4)], sprites_dir / "robot_attack.png")
    pack_strip([draw_robot("attack", i, True) for i in range(4)], sprites_dir / "robot_attack_noshield.png")
    pack_strip([draw_robot("guard", i, False) for i in range(2)], sprites_dir / "robot_guard.png")
    pack_strip([draw_robot("hurt", 0, False), draw_robot("hurt", 1, False)], sprites_dir / "robot_hurt.png")
    pack_strip([draw_robot("death", 0, True)], sprites_dir / "robot_death.png")


# ---------------------------------------------------------------------------
# 3. LIGHT FANTASY FARM ENVIRONMENT (Sky, Valley, Windmill, Cornfield Wall, House, Crate, Fruit)
# ---------------------------------------------------------------------------


def build_farm_tiles(canvas_cls, pack_strip, tiles_dir: Path) -> None:
    # 1. Rich Light-Fantasy Golden Afternoon Sky with Sunbeams, Painterly Clouds & Birds (480x270)
    sky = canvas_cls(480, 270)
    for y in range(270):
        t = y / 270.0
        r = int(84 + 162 * (t ** 1.18))
        g = int(148 + 78 * (t ** 1.15))
        b = int(228 - 66 * (t ** 1.25))
        sky.rect(0, y, 480, 1, rgb(r, g, b))
    # Subtle diagonal golden sunbeams from upper-left sun
    for bx in range(4):
        x0 = 112 + bx * 14
        _poly(
            sky,
            [(x0, 48), (x0 + 18, 48), (x0 + 88, 195), (x0 + 54, 195)],
            rgb(255, 244, 196, 20),
        )
    # Warm sunlit orb with soft atmospheric rings
    sky.circle(132, 54, 30, rgb(255, 232, 162, 55))
    sky.circle(132, 54, 20, rgb(255, 238, 184, 120))
    sky.circle(132, 54, 13, rgb(255, 248, 214))
    # Layered painterly cumulus clouds (warm sunlit tops + soft blue-lavender undersides)
    cloud_specs = [
        (68, 46, 15),
        (228, 38, 19),
        (366, 52, 16),
        (446, 36, 12),
    ]
    for cx, cy, cr in cloud_specs:
        # Flat shadowed underside
        sky.ellipse(cx, cy + int(cr * 0.42), cr * 1.65, cr * 0.45, rgb(212, 218, 236, 210))
        # Fluffy cloud puffs
        sky.circle(cx - int(cr * 1.1), cy + 3, int(cr * 0.68), rgb(246, 244, 238, 225))
        sky.circle(cx - int(cr * 0.5), cy - 2, int(cr * 0.85), rgb(254, 250, 242, 235))
        sky.circle(cx + int(cr * 0.2), cy - 4, cr, rgb(255, 254, 248, 242))
        sky.circle(cx + int(cr * 1.05), cy + 2, int(cr * 0.72), rgb(248, 246, 238, 225))
        # Warm golden top rim
        sky.circle(cx + int(cr * 0.15), cy - 6, int(cr * 0.72), rgb(255, 252, 236, 180))
    # Tiny distant birds gliding across the valley sky
    for bx, by in ((184, 62), (194, 57), (202, 64), (312, 72), (322, 68)):
        sky.line(bx - 3, by - 1, bx, by + 1, rgb(76, 94, 122))
        sky.line(bx, by + 1, bx + 3, by - 1, rgb(76, 94, 122))
    sky.save_png(tiles_dir / "farm_sky.png")

    # 2. Detailed Multi-Layered Medieval Valley (480x154, seamless loop):
    #    Distant alpine peaks -> Golden wheat patchwork & winding river -> Oak groves, cottages, haystacks, fences & wildflowers!
    val = canvas_cls(480, 154)
    vrng = random.Random(512)

    # Layer A: Distant hazy alpine mountain silhouettes with snowy peaks
    for x in range(480):
        mt_y = int(
            26
            + math.sin(x * math.tau / 480.0 * 2.0 + 0.4) * 14
            + math.cos(x * math.tau / 480.0 * 5.0) * 6
            + math.sin(x * math.tau / 480.0 * 9.0) * 2
        )
        val.rect(x, mt_y, 1, 154 - mt_y, rgb(134, 162, 184))
        if mt_y < 23:
            snow_h = min(9, 24 - mt_y)
            val.rect(x, mt_y, 1, snow_h, rgb(232, 238, 246))
            val.rect(x, mt_y + snow_h, 1, 3, rgb(188, 206, 222))

    # Layer B: Far sunlit rolling valley hills with patchwork golden wheat & green meadows
    far_profile = []
    for x in range(480):
        fy = int(50 + math.sin(x * math.tau / 480.0 * 2.0) * 12 + math.cos(x * math.tau / 480.0) * 6)
        far_profile.append(fy)
        val.rect(x, fy, 1, 154 - fy, rgb(104, 158, 102))
        val.px(x, fy, rgb(146, 198, 118))
        # Patchwork sunlit wheat fields on far slopes!
        if 35 <= x <= 145 or 285 <= x <= 385:
            if fy + 8 < 96:
                wheat_c = rgb(206, 182, 92) if (x // 6) % 2 == 0 else rgb(188, 164, 78)
                val.rect(x, fy + 8, 1, 24, wheat_c)
                if x % 3 == 0:
                    val.px(x, fy + 10 + (x % 14), rgb(232, 212, 118))

    # Winding silver-blue valley river curving through the far hills!
    for step in range(480):
        rx = step
        ry = int(78 + math.sin(step * math.tau / 480.0 * 2.0 + 0.9) * 8)
        rw = 5 + int(2 * math.sin(step * 0.04))
        val.rect(rx, ry, 1, rw, rgb(92, 168, 214))
        if step % 5 < 3:
            val.px(rx, ry + 1, rgb(176, 228, 250))

    # Tiny stone arch bridge & distant medieval village cottages nestled by the river!
    br_x, br_y = 204, 76
    val.rect(br_x, br_y, 18, 6, rgb(156, 148, 136))
    val.rect(br_x + 4, br_y + 3, 10, 4, rgb(74, 134, 178))
    val.line(br_x, br_y, br_x + 17, br_y, rgb(198, 190, 174))

    for vx, vy in ((168, 60), (186, 63), (398, 56)):
        # Distant thatched cottage + smoke wisp
        val.rect(vx, vy, 12, 8, rgb(196, 172, 136))
        _poly(val, [(vx - 2, vy + 1), (vx + 6, vy - 6), (vx + 14, vy + 1)], rgb(154, 96, 54))
        val.rect(vx + 5, vy + 3, 2, 3, rgb(248, 222, 126))
        val.px(vx + 9, vy - 7, rgb(230, 234, 240, 150))
        val.px(vx + 10, vy - 10, rgb(230, 234, 240, 110))

    # Layer C: Mid-ground lush green hills + oak tree groves + dirt path + haystacks + wooden fences
    mid_profile = []
    for x in range(480):
        my = int(84 + math.sin(x * math.tau / 480.0 * 2.0 + 1.45) * 11 + math.cos(x * math.tau / 480.0 * 3.0) * 3)
        mid_profile.append(my)
        val.rect(x, my, 1, 154 - my, rgb(76, 142, 72))
        val.rect(x, my, 1, 2, rgb(138, 198, 96))

    # Winding warm dirt farm path along mid hill
    for x in range(110, 340):
        py = mid_profile[x] + 10 + int(math.sin(x * 0.05) * 3)
        val.rect(x, py, 1, 4, rgb(168, 142, 98))
        if x % 4 == 0:
            val.px(x, py + 1, rgb(194, 170, 122))

    # Leafy medieval oak & cypress groves along mid hills
    for tx in (26, 42, 128, 144, 256, 274, 348, 434, 450):
        ty = mid_profile[tx % 480]
        # Trunk
        val.rect(tx - 1, ty - 6, 3, 10, rgb(92, 62, 38))
        # Rounded shaded foliage canopy
        val.circle(tx, ty - 11, 8, rgb(46, 104, 52))
        val.circle(tx - 3, ty - 10, 6, rgb(56, 118, 56))
        val.circle(tx + 3, ty - 12, 6, rgb(84, 156, 68))
        val.circle(tx + 1, ty - 14, 4, rgb(118, 184, 82))

    # Golden haystacks on mid hills
    for hx in (74, 92, 312, 328):
        hy = mid_profile[hx % 480] + 6
        val.ellipse(hx, hy, 7.0, 5.0, rgb(198, 166, 68))
        val.ellipse(hx - 1, hy - 2, 5.0, 3.0, rgb(228, 200, 96))
        val.line(hx - 6, hy + 4, hx + 6, hy + 4, rgb(132, 106, 42))

    # Rustic wooden pasture fences
    for start_x, count in ((152, 7), (362, 6)):
        for i in range(count):
            fx = (start_x + i * 9) % 480
            fy = mid_profile[fx] + 4
            val.rect(fx, fy - 5, 2, 8, rgb(112, 74, 44))
            if i < count - 1:
                nx = (fx + 9) % 480
                if nx > fx:
                    ny = mid_profile[nx] + 4
                    val.line(fx, fy - 3, nx, ny - 3, rgb(138, 94, 56))
                    val.line(fx, fy, nx, ny, rgb(138, 94, 56))

    # Layer D: Foreground meadow ridge with lush grass tufts, bushes & wildflowers!
    for x in range(480):
        ny = int(112 + math.sin(x * math.tau / 480.0 * 3.0 + 0.5) * 7)
        val.rect(x, ny, 1, 154 - ny, rgb(58, 120, 58))
        val.rect(x, ny, 1, 2, rgb(104, 174, 78))
        if vrng.random() < 0.08:
            # Wildflowers: daisies, buttercups, bluebells
            fc = vrng.choice((rgb(252, 248, 224), rgb(248, 214, 74), rgb(146, 198, 250), rgb(232, 134, 214)))
            val.px(x, ny + vrng.randint(3, 18), fc)
    for bx in (54, 178, 294, 412):
        by = int(112 + math.sin(bx * math.tau / 480.0 * 3.0 + 0.5) * 7) + 4
        val.circle(bx, by, 6, rgb(42, 96, 46))
        val.circle(bx + 5, by + 1, 5, rgb(54, 114, 52))
        val.circle(bx + 2, by - 2, 4, rgb(88, 154, 68))

    val.save_png(tiles_dir / "farm_valley.png")

    # 3. Detailed Medieval Stone & Timber Windmill (76x92, 16 smooth frames of spinning lattice sails + grounded hill mound!)
    mill_frames = []
    for f in range(16):
        c = canvas_cls(76, 92)
        # Lush grassy valley hillside mound anchoring the windmill foundation so it NEVER looks floating!
        _poly(c, [(2, 91), (14, 82), (24, 79), (52, 79), (62, 82), (74, 91)], rgb(86, 152, 66))
        _poly(c, [(8, 91), (18, 84), (58, 84), (68, 91)], rgb(66, 128, 54))
        # Tapered stone base + timber-framed upper tower
        _poly(c, [(28, 26), (48, 26), (55, 86), (21, 86)], rgb(206, 188, 156))
        _poly(c, [(28, 26), (35, 26), (30, 86), (21, 86)], rgb(164, 146, 118))
        # Cobblestone foundation courses rooted into the hill
        _poly(c, [(24, 62), (52, 62), (55, 86), (21, 86)], rgb(142, 136, 128))
        for sy in (68, 76, 83):
            c.line(23, sy, 53, sy, rgb(108, 102, 96))
        # Wooden mid-tower balcony ring & beams
        c.rect(24, 52, 28, 4, rgb(118, 76, 44))
        c.line(24, 48, 52, 48, rgb(138, 92, 52))
        for px in range(26, 51, 5):
            c.line(px, 48, px, 52, rgb(96, 62, 36))
        # Arched timber door & warm lit window
        c.rect(34, 71, 8, 15, rgb(92, 56, 34))
        c.circle(38, 71, 4, rgb(92, 56, 34))
        c.rect(35, 36, 6, 8, rgb(246, 214, 118))
        c.box(35, 36, 6, 8, rgb(92, 58, 36))
        # Curved wooden-shingle medieval cap roof
        _poly(c, [(23, 28), (30, 14), (38, 10), (46, 14), (53, 28)], rgb(134, 68, 46))
        _poly(c, [(27, 28), (38, 13), (49, 28)], rgb(164, 84, 54))
        if f == 0:
            # Save bladeless static tower for true silky-smooth 60 FPS procedural sail rotation!
            c.outline(OUTLINE)
            c.save_png(tiles_dir / "farm_windmill_tower.png")
            # Re-open clean tower pixels for frame 0 blades
        # Silky-smooth 16-frame rotating 4-blade medieval lattice sails (0..90 deg symmetry)!
        hub_x, hub_y = 38, 28
        base_ang = f * (math.pi / 32.0)
        for b in range(4):
            ang = base_ang + b * (math.pi / 2.0)
            tx = int(round(hub_x + math.cos(ang) * 28))
            ty = int(round(hub_y + math.sin(ang) * 28))
            _thick_line(c, hub_x, hub_y, tx, ty, rgb(104, 66, 36), 2)
            px = int(round(-math.sin(ang) * 6))
            py = int(round(math.cos(ang) * 6))
            mx = int(round(hub_x + math.cos(ang) * 8))
            my = int(round(hub_y + math.sin(ang) * 8))
            _poly(c, [(mx, my), (tx, ty), (tx + px, ty + py), (mx + px, my + py)], rgb(242, 228, 192, 228))
            for frac in (0.45, 0.72):
                rx = int(round(hub_x + math.cos(ang) * (28 * frac)))
                ry = int(round(hub_y + math.sin(ang) * (28 * frac)))
                c.line(rx, ry, rx + px, ry + py, rgb(126, 84, 48))
        c.circle(hub_x, hub_y, 3, rgb(86, 54, 32))
        c.px(hub_x, hub_y, rgb(198, 166, 104))
        c.outline(OUTLINE)
        mill_frames.append(c)
    pack_strip(mill_frames, tiles_dir / "farm_windmill.png")

    # 4. Sunlit Meadow Grass & Soil Tile (32x32)
    tile = canvas_cls(32, 32, rgb(114, 78, 48))
    rng = random.Random(303)
    for _ in range(34):
        tile.rect(rng.randint(0, 30), rng.randint(8, 30), 2, 2, rgb(94, 62, 38))
    for x in range(32):
        gh = 5 + ((x * 3) % 3)
        tile.rect(x, 0, 1, gh, rgb(76, 152, 62))
        tile.rect(x, 0, 1, 2, rgb(132, 198, 78))
    tile.px(7, 1, rgb(248, 224, 86))
    tile.px(22, 2, rgb(236, 134, 214))
    tile.save_png(tiles_dir / "farm_grass.png")

    # 5. Tall Dense Cornfield Left Boundary Wall (104x144)
    corn = canvas_cls(104, 144)
    crng = random.Random(707)
    for col in range(0, 96, 8):
        top_y = crng.randint(8, 28)
        stalk_c = rgb(54 + (col % 16), 116 + (col % 20), 42)
        leaf_c = rgb(78 + (col % 12), 148 + (col % 18), 54)
        corn.rect(col + 2, top_y, 4, 144 - top_y, stalk_c)
        corn.line(col + 3, top_y, col + 1, top_y - 6, rgb(214, 182, 86))
        corn.line(col + 4, top_y, col + 6, top_y - 5, rgb(214, 182, 86))
        for ly in range(top_y + 14, 132, 22):
            corn.line(col + 3, ly, col + 10, ly - 5, leaf_c)
            corn.line(col + 3, ly + 1, col + 9, ly - 4, leaf_c)
            corn.line(col + 2, ly + 6, col - 5, ly + 2, leaf_c)
            if (col + ly) % 3 == 0:
                corn.rect(col + 5, ly + 2, 3, 7, rgb(238, 198, 62))
                corn.px(col + 6, ly + 4, rgb(255, 232, 128))
    corn.outline(OUTLINE)
    corn.save_png(tiles_dir / "farm_corn_wall.png")

    # 6. WALK-IN MEDIEVAL WOODEN HUT / ИЗБА (260x136, split into 3 layers: interior, exterior wall, roof!)
    #    - Players walk straight inside without any loading screen!
    #    - Exterior facade fades smoothly when player enters, revealing cozy log interior, stove, fruit crates & Farmer!
    hut_w, hut_h = 260, 136
    log_a = rgb(138, 90, 50)
    log_b = rgb(118, 74, 40)
    log_hi = rgb(166, 114, 66)
    log_d = rgb(78, 46, 26)
    in_log_a = rgb(86, 56, 34)
    in_log_b = rgb(72, 46, 28)
    in_beam = rgb(58, 36, 22)
    stone = rgb(128, 122, 112)
    stone_d = rgb(88, 82, 76)
    straw = rgb(188, 148, 68)
    straw_d = rgb(142, 106, 44)
    straw_hi = rgb(218, 182, 92)

    # 6a. HUT INTERIOR (background layer behind player & Farmer)
    hi = canvas_cls(hut_w, hut_h)
    # Recessed horizontal interior log wall (x=18..244, y=50..130)
    for ly in range(52, 130, 8):
        col = in_log_a if (ly // 8) % 2 == 0 else in_log_b
        hi.rect(18, ly, 226, 7, col)
        hi.line(18, ly, 243, ly, rgb(104, 68, 42))
        hi.line(18, ly + 7, 243, ly + 7, rgb(48, 30, 18))
    # Heavy vertical timber support beams & ceiling joists
    for bx in (18, 92, 174, 240):
        hi.rect(bx, 50, 6, 82, in_beam)
    hi.rect(18, 50, 228, 6, in_beam)
    # Warm wooden floorboards & woven village rug
    hi.rect(16, 128, 230, 8, rgb(114, 74, 42))
    hi.line(16, 128, 245, 128, rgb(146, 98, 56))
    hi.rect(76, 129, 86, 4, rgb(156, 54, 48))
    hi.rect(82, 130, 74, 2, rgb(218, 178, 76))

    # Left open sunlit doorway arch (inside view)
    hi.rect(14, 82, 10, 48, rgb(76, 48, 28))

    # Cozy whitewashed medieval village stone oven / stove (печь) with glowing embers!
    hi.rect(176, 62, 34, 66, rgb(198, 190, 174))
    hi.rect(176, 62, 5, 66, rgb(154, 146, 132))
    hi.rect(172, 96, 42, 6, rgb(124, 82, 46))  # wooden stove ledge
    # Glowing hearth arch with warm fire & iron pot!
    hi.rect(184, 104, 18, 22, rgb(42, 24, 18))
    hi.circle(193, 104, 9, rgb(42, 24, 18))
    hi.circle(193, 121, 7, rgb(236, 96, 28))
    hi.circle(193, 121, 4, rgb(255, 206, 86))
    hi.rect(189, 111, 8, 6, rgb(48, 48, 54))  # hanging iron cauldron
    hi.line(193, 102, 193, 111, rgb(64, 64, 70))

    # Wooden wall shelf with clay jugs, jars, hanging garlic & dried corn!
    hi.rect(42, 72, 44, 4, rgb(116, 74, 42))
    hi.rect(46, 64, 6, 8, rgb(168, 104, 64))  # clay pitcher
    hi.rect(56, 66, 5, 6, rgb(72, 168, 132))  # green glass jar
    hi.rect(65, 65, 6, 7, rgb(154, 54, 176))  # purple jam jar
    hi.rect(75, 67, 5, 5, rgb(208, 176, 108))  # honey pot
    # Hanging dried corn cobs & herbs from rafters
    for cx in (110, 120, 130):
        hi.line(cx, 56, cx, 66, rgb(112, 86, 46))
        hi.rect(cx - 2, 65, 4, 8, rgb(228, 186, 64) if cx != 120 else rgb(82, 142, 66))

    # Back window letting warm golden daylight inside!
    hi.rect(108, 72, 24, 20, rgb(252, 228, 146))
    hi.box(108, 72, 24, 20, rgb(88, 54, 30))
    hi.line(120, 72, 120, 91, rgb(88, 54, 30))
    hi.line(108, 82, 131, 82, rgb(88, 54, 30))

    # Rustic wooden farm table with bread loaf, pitcher & bowl of purple fruits!
    hi.rect(102, 106, 44, 5, rgb(138, 88, 48))
    hi.rect(106, 111, 4, 18, rgb(104, 64, 34))
    hi.rect(138, 111, 4, 18, rgb(104, 64, 34))
    # Loaf of bread + purple fruit basket on table
    hi.ellipse(114, 104, 6.0, 3.0, rgb(198, 136, 62))
    hi.rect(126, 100, 12, 6, rgb(124, 78, 40))
    for fx in (129, 133, 136):
        hi.circle(fx, 100, 3, rgb(152, 34, 186))
        hi.px(fx - 1, 99, rgb(228, 144, 252))

    # Stacked wooden barrels, burlap grain sacks & crates brimming with purple fruits!
    # Left interior barrel & sack
    hi.rect(42, 104, 18, 24, rgb(126, 80, 42))
    hi.line(42, 110, 59, 110, rgb(76, 76, 84))
    hi.line(42, 122, 59, 122, rgb(76, 76, 84))
    hi.ellipse(66, 120, 7.0, 8.0, rgb(186, 162, 118))  # grain sack
    hi.rect(63, 110, 6, 3, rgb(138, 96, 52))
    # Right interior stacked fruit crates!
    for cx, cy in ((214, 110), (218, 94)):
        for fx in (cx + 5, cx + 11, cx + 17):
            hi.circle(fx, cy, 3, rgb(146, 30, 178))
            hi.px(fx - 1, cy - 1, rgb(224, 136, 250))
        hi.rect(cx, cy + 2, 22, 16, rgb(138, 92, 48))
        hi.box(cx, cy + 2, 22, 16, rgb(78, 48, 26))
        hi.line(cx + 1, cy + 8, cx + 20, cy + 8, rgb(92, 58, 32))
        hi.line(cx + 1, cy + 13, cx + 20, cy + 13, rgb(92, 58, 32))

    # Hanging lantern glowing softly from ceiling rafter
    hi.line(156, 56, 156, 68, rgb(72, 68, 66))
    hi.circle(156, 72, 10, rgb(255, 222, 124, 55))
    hi.rect(153, 68, 6, 8, rgb(255, 232, 136))
    hi.box(153, 68, 6, 8, rgb(68, 48, 30))
    hi.outline(OUTLINE)
    hi.save_png(tiles_dir / "farm_hut_interior.png")

    # 6b. HUT EXTERIOR FACADE (fades out smoothly when player walks inside!)
    he = canvas_cls(hut_w, hut_h)
    # Stone cobble foundation along bottom
    he.rect(14, 122, 234, 14, stone)
    for sx in range(18, 244, 12):
        he.box(sx, 124, 10, 10, stone_d)
    # Horizontal notched log cabin walls (сруб!) from y=50..122
    for ly in range(52, 122, 7):
        col = log_a if (ly // 7) % 2 == 0 else log_b
        he.rect(16, ly, 230, 6, col)
        he.line(16, ly, 245, ly, log_hi)
        he.line(16, ly + 6, 245, ly + 6, log_d)
        # Protruding notched log ends at left & right corners (классический сруб!)
        he.rect(11, ly + 1, 6, 5, log_b)
        he.box(11, ly + 1, 6, 5, log_d)
        he.rect(244, ly + 1, 6, 5, log_b)
        he.box(244, ly + 1, 6, 5, log_d)
    # Timber corner & doorway framing beams
    he.rect(16, 50, 5, 84, log_d)
    he.rect(241, 50, 5, 84, log_d)
    # INVITING OPEN ARCHED WOODEN DOORWAY on the left (x=26..60, y=76..134) so player sees they can walk right in!
    he.rect(24, 74, 38, 62, log_d)  # heavy door frame
    # Clear transparent opening inside the archway so the cozy lit interior peeks through!
    for yy in range(78, 136):
        for xx in range(28, 58):
            idx = (yy * he.w + xx) * 4
            he.buf[idx : idx + 4] = b"\x00\x00\x00\x00"
    # Open wooden door swung inward/aside with iron hinges + hanging porch lantern!
    he.rect(58, 78, 9, 54, rgb(104, 64, 36))
    he.box(58, 78, 9, 54, log_d)
    he.line(58, 88, 64, 88, rgb(66, 66, 74))
    he.line(58, 118, 64, 118, rgb(66, 66, 74))
    # Hanging lantern beside doorway
    he.line(20, 74, 20, 84, rgb(62, 62, 70))
    he.rect(17, 84, 6, 7, rgb(255, 224, 116))
    he.box(17, 84, 6, 7, rgb(56, 42, 28))

    # Two carved wooden village windows with painted green medieval shutters (ставни и наличники)!
    for wx in (92, 168):
        # Shutters open on sides
        he.rect(wx - 10, 72, 9, 26, rgb(52, 114, 68))
        he.box(wx - 10, 72, 9, 26, rgb(34, 74, 44))
        he.rect(wx + 27, 72, 9, 26, rgb(52, 114, 68))
        he.box(wx + 27, 72, 9, 26, rgb(34, 74, 44))
        # Carved wooden sill & crown (наличник)
        he.rect(wx - 3, 68, 32, 4, log_hi)
        he.rect(wx - 3, 98, 32, 4, log_hi)
        # Warm glowing leaded glass window
        he.rect(wx, 72, 26, 26, rgb(252, 224, 134))
        he.box(wx, 72, 26, 26, log_d)
        he.line(wx + 13, 72, wx + 13, 97, log_d)
        he.line(wx, 85, wx + 25, 85, log_d)
        # Small wooden flower box under window!
        he.rect(wx + 1, 102, 24, 6, log_b)
        for fx in (wx + 5, wx + 12, wx + 19):
            he.px(fx, 100, rgb(76, 162, 66))
            he.px(fx, 99, rgb(232, 92, 186) if fx == wx + 12 else rgb(248, 212, 72))

    he.outline(OUTLINE)
    he.save_png(tiles_dir / "farm_hut_exterior.png")

    # 6c. MEDIEVAL THATCHED & TIMBER GABLE ROOF (always visible on top of hut!)
    hr = canvas_cls(hut_w, hut_h)
    # Rustic cobblestone chimney on right slope
    hr.rect(182, 8, 18, 38, stone)
    hr.rect(180, 6, 22, 4, rgb(164, 158, 146))
    for sy in (14, 22, 30):
        hr.line(182, sy, 199, sy, stone_d)
    # Steep pitched golden-straw medieval roof (соломенная крыша избы!) with overhanging eaves
    _poly(hr, [(2, 56), (48, 14), (214, 14), (258, 56)], straw_d)
    _poly(hr, [(8, 54), (50, 18), (212, 18), (252, 54)], straw)
    # Textured overlapping thatch straw rows + warm highlights
    trng = random.Random(909)
    for ry in range(20, 54, 6):
        indent = int((54 - ry) * 1.15)
        x_l = max(8, 8 + indent)
        x_r = min(252, 252 - indent)
        hr.line(x_l, ry, x_r, ry, straw_d)
        hr.line(x_l + 2, ry + 1, x_r - 2, ry + 1, straw_hi)
        for sx in range(x_l + 4, x_r - 4, 7):
            hr.line(sx, ry, sx + trng.randint(-1, 1), ry + 4, straw_d)
    # Heavy carved wooden roof ridge beam + traditional carved finials (коньки)!
    hr.rect(46, 12, 170, 5, log_b)
    hr.line(46, 12, 215, 12, log_hi)
    # Carved wooden finial ornaments at ridge ends
    _poly(hr, [(44, 14), (38, 6), (46, 7), (50, 14)], log_hi)
    _poly(hr, [(216, 14), (222, 6), (214, 7), (210, 14)], log_hi)
    # Dark underside eaves shadow & rafter beam
    hr.rect(6, 54, 248, 4, log_d)
    # Little patches of vibrant green medieval moss on thatch
    for mx, my in ((76, 36), (138, 28), (194, 42)):
        hr.ellipse(mx, my, 5.0, 2.5, rgb(86, 144, 64))
    hr.outline(OUTLINE)
    hr.save_png(tiles_dir / "farm_hut_roof.png")
    # Keep farm_house.png pointing to exterior for any legacy test check
    he.save_png(tiles_dir / "farm_house.png")

    # 7. Wooden Harvest Crate (32x26, 2 frames: empty / filled with purple fruits!)
    crates = []
    for filled in (False, True):
        c = canvas_cls(32, 26)
        if filled:
            for fx, fy in ((8, 5), (14, 3), (20, 5), (11, 7), (18, 7)):
                c.circle(fx, fy, 4, rgb(146, 32, 178))
                c.px(fx - 1, fy - 1, rgb(218, 126, 248))
        c.rect(3, 8, 26, 17, rgb(138, 92, 48))
        c.rect(5, 10, 22, 13, rgb(112, 72, 38))
        for py in (11, 16, 21):
            c.line(4, py, 27, py, rgb(84, 52, 28))
        c.box(3, 8, 26, 17, rgb(76, 46, 24))
        c.outline(OUTLINE)
        crates.append(c)
    pack_strip(crates, tiles_dir / "farm_crate.png")

    # 8. Purple Clustered Farm Fruit (16x16, 2 frames with sparkle!)
    fruits = []
    for f in range(2):
        c = canvas_cls(16, 16)
        c.line(8, 3, 5, 5, rgb(64, 168, 68))
        c.line(8, 3, 11, 5, rgb(64, 168, 68))
        c.circle(8, 10, 5, rgb(124, 24, 152))
        c.circle(6, 9, 3, rgb(164, 42, 198))
        c.circle(10, 10, 3, rgb(148, 34, 182))
        c.px(6, 7, rgb(236, 168, 255))
        if f == 1:
            c.px(12, 5, rgb(255, 240, 192))
            c.px(4, 5, rgb(224, 156, 255))
        c.outline(OUTLINE)
        fruits.append(c)
    pack_strip(fruits, tiles_dir / "farm_fruit.png")

    # 9. Compact Hand-Held Purple Fruit (10x10) — sits snugly in a hero's single free hand!
    hf = canvas_cls(10, 10)
    hf.px(4, 1, rgb(64, 168, 68))
    hf.px(6, 1, rgb(64, 168, 68))
    hf.px(5, 2, rgb(84, 188, 78))
    hf.circle(5, 5, 3, rgb(132, 26, 162))
    hf.circle(4, 5, 2, rgb(168, 44, 202))
    hf.px(4, 4, rgb(238, 174, 255))
    hf.outline(OUTLINE)
    hf.save_png(tiles_dir / "farm_fruit_held.png")
