"""Level 14 (Moukgarth's lair) 16-bit pixel-art assets:
- Mourgarth Armed (96x118 strips: mourgarth_armed_idle.png, mourgarth_armed_attack.png):
  4-armed Mourgarth wielding ALL 4 heroes' signature weapons:
    * Kira's purple Mini-Crossbow (upper-left)
    * Art's blazing crimson-gold Energy Shield (lower-left)
    * Phil's blue-gold Magic Staff (upper-right)
    * Masha's teal-pink Electric Guitar (lower-right)
- MorgartRobotPlus (60x56 strips: robot_plus_walk/attack/guard/hurt/death) faithful to the user's photo:
  tall sleek white/ivory porcelain-armored robot, glowing cyan ring torso, twin black curved head cables,
  pointed ivory mask with bright cyan slanted eyes, spindly white limbs & dark-teal pointed feet!
- Older / Less Alive Collapsed Lower Vault tiles:
  lair_old_bg.png (480x270), lair_old_floor.png (32x24), lair_old_catwalk.png (32x14).
- Faceted Golden-Orange Amber Prison Crystal (amber_crystal.png 44x52) for Masha's Level 14 ending!
"""

from __future__ import annotations

import math
import random
from pathlib import Path
from typing import Callable, List, Tuple

Color = Tuple[int, int, int, int]
OUTLINE: Color = (10, 12, 20, 255)


def rgb(r: int, g: int, b: int, a: int = 255) -> Color:
    return (r, g, b, a)


def _poly(c, pts: List[Tuple[int, int]], col: Color) -> None:
    if len(pts) < 3:
        return
    ys = [p[1] for p in pts]
    min_y, max_y = max(0, min(ys)), min(c.h - 1, max(ys))
    for y in range(min_y, max_y + 1):
        xs: List[float] = []
        n = len(pts)
        for i in range(n):
            x0, y0 = pts[i]
            x1, y1 = pts[(i + 1) % n]
            if (y0 <= y < y1) or (y1 <= y < y0):
                xs.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            for x in range(max(0, int(xs[i])), min(c.w, int(xs[i + 1]) + 1)):
                c.px(x, y, col)


def _limb(c, x0: int, y0: int, x1: int, y1: int, col: Color, thickness: int = 2) -> None:
    r = max(0, thickness // 2)
    steps = max(abs(x1 - x0), abs(y1 - y0), 1)
    for i in range(steps + 1):
        t = i / steps
        xx = int(round(x0 + (x1 - x0) * t))
        yy = int(round(y0 + (y1 - y0) * t))
        if r == 0:
            c.px(xx, yy, col)
        else:
            c.circle(xx, yy, r, col)


def _draw_jester_cuff(c, cx: int, cy: int) -> None:
    gold = rgb(216, 186, 108)
    gold_d = rgb(146, 120, 62)
    blk = rgb(16, 18, 28)
    c.rect(cx - 4, cy - 2, 9, 5, gold)
    c.rect(cx - 4, cy + 2, 9, 1, gold_d)
    for dx in (-3, -1, 1, 3):
        c.px(cx + dx, cy, blk)


def build_lair_assets(canvas_cls: Callable, pack_strip: Callable, sprites_dir: Path, tiles_dir: Path) -> None:
    # ------------------------------------------------------------------
    # 1. MOURGARTH ARMED WITH ALL 4 HERO WEAPONS (96x118 strips)
    # ------------------------------------------------------------------
    coat_dk = rgb(14, 16, 30)
    coat_mid = rgb(26, 28, 52)
    coat_hi = rgb(44, 48, 84)
    pale = rgb(216, 224, 232)
    pale_s = rgb(156, 168, 182)
    pale_hi = rgb(244, 248, 252)
    cyan_eye = rgb(42, 246, 232)
    cyan_hi = rgb(174, 255, 250)
    rose = rgb(142, 34, 154)
    gold = rgb(212, 176, 84)
    gold_d = rgb(138, 108, 46)

    def _draw_mourgarth_armed(frame_i: int, attacking: bool) -> object:
        c = canvas_cls(96, 118)
        bob = (0, -2, -1, 1)[frame_i % 4] if not attacking else (-2, 1, -1, 0)[frame_i % 4]
        lean = 0 if not attacking else (2, 5, 3, 1)[frame_i % 4]
        cx = 46 + lean

        # Tall slender legs & gold-trimmed boots
        _limb(c, cx - 4, 58 + bob, cx - 7, 108, coat_dk, 4)
        _limb(c, cx + 4, 58 + bob, cx + 8, 108, coat_dk, 4)
        c.rect(cx - 10, 96, 6, 14, rgb(42, 30, 26))
        c.rect(cx + 5, 92, 6, 18, rgb(58, 38, 26))
        c.rect(cx - 10, 105, 8, 3, gold)
        c.rect(cx + 5, 105, 8, 3, gold)
        c.rect(cx - 11, 108, 9, 5, coat_dk)
        c.rect(cx + 5, 108, 10, 5, coat_dk)

        # Lower-back arm (Arm #1): MOURGARTH-HEAD SCEPTER WAND (raised high before his floor-shaking leap!)
        g_hx, g_hy = cx - 18 - (4 if attacking else 0), 68 + bob - (6 if attacking else 0)
        _limb(c, cx - 6, 44 + bob, cx - 15, 58 + bob, coat_dk, 3)
        _limb(c, cx - 15, 58 + bob, g_hx, g_hy, coat_mid, 3)
        _draw_jester_cuff(c, g_hx + 2, g_hy - 2)
        # Slim black-gold wand shaft
        _limb(c, g_hx + 1, g_hy + 6, g_hx - 7, g_hy - 15, rgb(22, 20, 34), 2)
        c.line(g_hx, g_hy + 4, g_hx - 6, g_hy - 13, gold_d)
        c.rect(g_hx - 8, g_hy - 15, 4, 2, gold)
        # Miniature Mourgarth jester head on top: curved horns, pale mask, cyan eyes, grin
        wh_x, wh_y = g_hx - 7, g_hy - 21
        _poly(c, [(wh_x - 3, wh_y - 2), (wh_x - 8, wh_y - 1), (wh_x - 6, wh_y + 4), (wh_x - 4, wh_y + 1)], pale_s)
        _poly(c, [(wh_x + 3, wh_y - 2), (wh_x + 8, wh_y - 1), (wh_x + 6, wh_y + 4), (wh_x + 4, wh_y + 1)], pale_s)
        _poly(c, [(wh_x, wh_y - 6), (wh_x + 4, wh_y - 1), (wh_x + 3, wh_y + 4), (wh_x - 3, wh_y + 4), (wh_x - 4, wh_y - 1)], pale)
        c.px(wh_x, wh_y - 4, pale_hi)
        c.px(wh_x - 2, wh_y, OUTLINE)
        c.px(wh_x + 2, wh_y, OUTLINE)
        c.px(wh_x - 2, wh_y - 1, cyan_eye if frame_i % 2 == 0 else cyan_hi)
        c.px(wh_x + 2, wh_y - 1, cyan_eye if frame_i % 2 == 0 else cyan_hi)
        c.line(wh_x - 2, wh_y + 2, wh_x + 2, wh_y + 2, OUTLINE)
        c.px(wh_x, wh_y + 2, pale_hi)

        # Upper-back arm (Arm #2): KIRA'S PURPLE MINI-CROSSBOW (infinite 10 HP bolts!)
        cb_hx, cb_hy = cx - 20 - (5 if attacking else 0), 38 + bob
        _limb(c, cx - 8, 34 + bob, cx - 16, 42 + bob, coat_dk, 3)
        _limb(c, cx - 16, 42 + bob, cb_hx, cb_hy, coat_mid, 3)
        _draw_jester_cuff(c, cb_hx + 2, cb_hy + 1)
        c.rect(cb_hx - 10, cb_hy - 2, 12, 4, rgb(146, 68, 218))
        c.line(cb_hx - 8, cb_hy - 7, cb_hx - 8, cb_hy + 7, rgb(212, 138, 255))
        c.line(cb_hx - 11, cb_hy, cb_hx - 3, cb_hy, rgb(248, 216, 255))

        # Aristocrat torso + high collar + purple rose + gold chain
        _poly(c, [(cx - 10, 32 + bob), (cx + 10, 32 + bob), (cx + 7, 62 + bob), (cx - 7, 62 + bob)], coat_dk)
        _poly(c, [(cx - 7, 34 + bob), (cx + 6, 34 + bob), (cx + 4, 58 + bob), (cx - 4, 58 + bob)], coat_mid)
        _poly(c, [(cx - 9, 27 + bob), (cx + 9, 27 + bob), (cx + 11, 35 + bob), (cx - 11, 35 + bob)], coat_dk)
        c.circle(cx + 5, 34 + bob, 3, rose)
        c.line(cx - 4, 50 + bob, cx + 4, 52 + bob, gold)

        # Lower-front arm (Arm #3): ART'S BLAZING RED-GOLD ENERGY SHIELD (50 HP)!
        sh_hx, sh_hy = cx + 21 + (4 if attacking else 0), 64 + bob
        _limb(c, cx + 6, 45 + bob, cx + 16, 56 + bob, coat_dk, 3)
        _limb(c, cx + 16, 56 + bob, sh_hx, sh_hy, coat_mid, 3)
        _draw_jester_cuff(c, sh_hx - 2, sh_hy - 2)
        _poly(
            c,
            [(sh_hx + 1, sh_hy - 14), (sh_hx + 11, sh_hy - 9), (sh_hx + 12, sh_hy + 7), (sh_hx + 5, sh_hy + 16), (sh_hx, sh_hy + 10)],
            rgb(228, 52, 48),
        )
        _poly(
            c,
            [(sh_hx + 3, sh_hy - 10), (sh_hx + 9, sh_hy - 6), (sh_hx + 9, sh_hy + 5), (sh_hx + 5, sh_hy + 11), (sh_hx + 2, sh_hy + 7)],
            rgb(255, 178, 72),
        )
        c.px(sh_hx + 6, sh_hy, rgb(255, 248, 224))

        # Upper-front arm (Arm #4): PHIL'S BLUE-GOLD MAGIC STAFF (unlimited Fire/Freezeballs w/ cooldown!)
        st_hx, st_hy = cx + 22 + (6 if attacking else 0), 36 + bob
        _limb(c, cx + 8, 34 + bob, cx + 17, 42 + bob, coat_dk, 3)
        _limb(c, cx + 17, 42 + bob, st_hx, st_hy, coat_hi, 3)
        _draw_jester_cuff(c, st_hx - 2, st_hy + 1)
        # Long glowing wizard staff held upright/forward
        _limb(c, st_hx + 2, st_hy + 18, st_hx + 6, st_hy - 22, rgb(76, 134, 228), 2)
        c.circle(st_hx + 6, st_hy - 23, 5, rgb(64, 196, 255))
        c.circle(st_hx + 6, st_hy - 23, 3, rgb(255, 212, 86) if frame_i % 2 == 0 else rgb(186, 248, 255))

        # White jester head, curved side horns, glowing cyan eyes & crimson-lit grin
        hx, hy = cx, 18 + bob
        _poly(c, [(hx - 6, hy - 4), (hx - 18, hy - 2), (hx - 15, hy + 10), (hx - 12, hy + 10), (hx - 12, hy + 1), (hx - 6, hy)], pale_s)
        _poly(c, [(hx + 6, hy - 4), (hx + 19, hy - 2), (hx + 16, hy + 11), (hx + 12, hy + 11), (hx + 12, hy + 1), (hx + 6, hy)], pale_s)
        c.circle(hx - 13, hy + 10, 2, gold_d)
        c.circle(hx + 14, hy + 11, 2, gold_d)
        _poly(c, [(hx, hy - 14), (hx + 8, hy - 4), (hx + 7, hy + 8), (hx - 7, hy + 8), (hx - 8, hy - 4)], pale)
        _poly(c, [(hx, hy - 14), (hx + 4, hy - 5), (hx - 4, hy - 5)], pale_hi)
        c.px(hx, hy - 10, OUTLINE)
        c.px(hx - 1, hy - 9, OUTLINE)
        c.px(hx + 1, hy - 9, OUTLINE)
        c.px(hx, hy - 8, OUTLINE)
        _poly(c, [(hx - 6, hy - 2), (hx - 1, hy - 3), (hx - 2, hy + 2), (hx - 6, hy + 1)], OUTLINE)
        _poly(c, [(hx + 1, hy - 3), (hx + 6, hy - 2), (hx + 6, hy + 1), (hx + 2, hy + 2)], OUTLINE)
        c.rect(hx - 5, hy - 1, 3, 2, cyan_eye)
        c.rect(hx + 2, hy - 1, 3, 2, cyan_eye)
        c.px(hx - 4, hy - 1, cyan_hi)
        c.px(hx + 3, hy - 1, cyan_hi)
        c.line(hx - 5, hy + 5, hx + 5, hy + 5, OUTLINE)
        for tx in (-4, -2, 0, 2, 4):
            c.px(hx + tx, hy + 5, pale_hi)

        c.outline(OUTLINE)
        return c

    pack_strip([_draw_mourgarth_armed(i, False) for i in range(4)], sprites_dir / "mourgarth_armed_idle.png")
    pack_strip([_draw_mourgarth_armed(i, True) for i in range(4)], sprites_dir / "mourgarth_armed_attack.png")

    # ------------------------------------------------------------------
    # 2. MORGART ROBOT+ (2x Empowered White Porcelain Robot — faithful to user's photo!)
    # ------------------------------------------------------------------
    ivory = rgb(224, 224, 212)
    ivory_hi = rgb(246, 248, 240)
    ivory_sh = rgb(156, 166, 162)
    teal_foot = rgb(26, 68, 76)
    cable_blk = rgb(26, 30, 36)
    cyan = rgb(44, 238, 242)
    cyan_hi = rgb(192, 255, 255)
    cyan_sh = rgb(24, 152, 164)

    def _draw_robot_plus(pose: str, idx: int, shield_broken: bool = False) -> object:
        c = canvas_cls(60, 56)
        if pose == "death":
            c.circle(28, 44, 8, ivory_sh, fill=False)
            c.rect(16, 45, 24, 5, ivory)
            _poly(c, [(32, 38), (40, 42), (35, 49)], ivory)
            c.px(36, 43, cyan_sh)
            c.outline(OUTLINE)
            return c

        bob = (1 if idx % 2 else 0) if pose in ("walk", "guard") else 0
        lean = 3 if pose == "attack" and idx in (1, 2) else (-2 if pose == "hurt" else 0)
        cx, cy = 28 + lean, 23 + bob

        # Long spindly white porcelain legs ending in sharp dark-teal pointed stilt-feet (exact photo silhouette!)
        step = int(math.sin(idx * 1.1) * 7) if pose == "walk" else 0
        # Back leg
        _limb(c, cx - 3, cy + 12, cx - 9 - step, cy + 20, ivory_sh, 2)
        _limb(c, cx - 9 - step, cy + 20, cx - 7 - step, cy + 28, ivory, 2)
        _limb(c, cx - 7 - step, cy + 28, cx - 7 - step, cy + 31, teal_foot, 2)
        # Front leg
        _limb(c, cx + 3, cy + 12, cx + 8 + step, cy + 20, ivory, 2)
        _limb(c, cx + 8 + step, cy + 20, cx + 6 + step, cy + 28, ivory_hi, 2)
        _limb(c, cx + 6 + step, cy + 28, cx + 6 + step, cy + 31, teal_foot, 2)
        # Slim waist spine + pelvis ring
        _limb(c, cx, cy + 6, cx, cy + 13, ivory_sh, 2)
        c.circle(cx, cy + 13, 3, ivory)

        # Iconic ROUND HOLLOW WHITE SHELL TORSO with BLAZING CYAN CORE RING (from photo!)
        c.circle(cx, cy - 2, 10, ivory_sh)
        c.circle(cx, cy - 2, 9, ivory)
        c.circle(cx, cy - 2, 6, cyan_sh)
        c.circle(cx, cy - 2, 4, cyan)
        c.circle(cx, cy - 2, 2, cyan_hi)
        # Twin arched black cables curving over top of torso/neck (iconic detail in photo!)
        c.line(cx - 5, cy - 11, cx - 2, cy - 15, cable_blk)
        c.line(cx - 2, cy - 15, cx + 2, cy - 11, cable_blk)
        c.line(cx - 2, cy - 11, cx + 2, cy - 15, cable_blk)
        c.line(cx + 2, cy - 15, cx + 6, cy - 11, cable_blk)

        # Pointed elongated white bird-like mask with sharp glowing cyan slanted eyes!
        mx, my = cx + 3, cy - 4
        _poly(c, [(mx - 4, my - 6), (mx + 5, my - 5), (mx + 6, my + 2), (mx + 1, my + 8), (mx - 4, my + 1)], ivory)
        _poly(c, [(mx - 1, my - 5), (mx + 4, my - 4), (mx + 4, my + 1), (mx + 1, my + 6)], ivory_hi)
        # Slanted glowing cyan eyes!
        c.line(mx - 2, my - 2, mx, my + 1, cyan)
        c.px(mx - 1, my - 1, cyan_hi)
        c.line(mx + 2, my + 1, mx + 4, my - 2, cyan)
        c.px(mx + 3, my - 1, cyan_hi)

        # Sleek white energy-conduit arms + blazing cyan blade!
        if pose == "attack":
            if idx == 0:
                _limb(c, cx + 7, cy - 4, cx + 4, cy - 13, ivory, 2)
                _limb(c, cx + 4, cy - 13, cx - 5, cy - 22, cyan, 2)
            elif idx in (1, 2):
                _limb(c, cx + 8, cy - 2, cx + 17, cy - 2, ivory_hi, 2)
                c.rect(cx + 16, cy - 3, 14, 4, cyan)
                c.line(cx + 17, cy - 2, cx + 29, cy - 2, cyan_hi)
            else:
                _limb(c, cx + 7, cy, cx + 15, cy + 7, ivory, 2)
                _limb(c, cx + 15, cy + 7, cx + 23, cy + 13, cyan_sh, 2)
        elif pose != "guard":
            # Long elegant porcelain back arm with glowing cyan elbow conduit
            _limb(c, cx - 8, cy - 3, cx - 15, cy + 4, ivory, 2)
            c.line(cx - 11, cy - 1, cx - 14, cy + 3, cyan)
            _limb(c, cx - 15, cy + 4, cx - 17, cy - 12, cyan, 2)
            c.line(cx - 15, cy + 3, cx - 16, cy - 11, cyan_hi)

        # Curved translucent glowing cyan shield (50 HP!) matching original Robot silhouette
        if not shield_broken:
            if pose == "guard":
                _limb(c, cx + 8, cy, cx + 14, cy, ivory, 2)
                sx, sy = cx + 13, cy - 14
                _poly(c, [(sx, sy + 2), (sx + 10, sy - 4), (sx + 12, sy + 14), (sx + 9, sy + 30), (sx, sy + 24)], rgb(46, 224, 232, 210))
                _poly(c, [(sx + 2, sy + 4), (sx + 8, sy), (sx + 10, sy + 14), (sx + 7, sy + 26), (sx + 2, sy + 22)], rgb(154, 252, 255, 225))
                c.rect(sx + 4, sy + 12, 3, 3, rgb(250, 255, 255))
            else:
                _limb(c, cx + 8, cy, cx + 13, cy + 4, ivory, 2)
                sx, sy = cx + 12, cy - 7
                _poly(c, [(sx, sy + 2), (sx + 7, sy - 3), (sx + 9, sy + 9), (sx + 6, sy + 20), (sx, sy + 16)], rgb(46, 224, 232, 185))
                c.rect(sx + 3, sy + 7, 2, 2, rgb(250, 255, 255))

        c.outline(OUTLINE)
        return c

    pack_strip([_draw_robot_plus("walk", i, False) for i in range(6)], sprites_dir / "robot_plus_walk.png")
    pack_strip([_draw_robot_plus("walk", i, True) for i in range(6)], sprites_dir / "robot_plus_walk_noshield.png")
    pack_strip([_draw_robot_plus("attack", i, False) for i in range(4)], sprites_dir / "robot_plus_attack.png")
    pack_strip([_draw_robot_plus("attack", i, True) for i in range(4)], sprites_dir / "robot_plus_attack_noshield.png")
    pack_strip([_draw_robot_plus("guard", i, False) for i in range(2)], sprites_dir / "robot_plus_guard.png")
    pack_strip([_draw_robot_plus("hurt", 0, False), _draw_robot_plus("hurt", 1, False)], sprites_dir / "robot_plus_hurt.png")
    pack_strip([_draw_robot_plus("death", 0, True)], sprites_dir / "robot_plus_death.png")

    # ------------------------------------------------------------------
    # 3. OLD / LESS ALIVE COLLAPSED LOWER VAULT (lair_old_bg/floor/catwalk)
    # ------------------------------------------------------------------
    obg = canvas_cls(480, 270)
    for y in range(270):
        t = y / 269.0
        # Darker, dusty, desaturated rust-slate & cold dead chamber!
        r = int(10 + 12 * t)
        g = int(12 + 12 * t)
        b = int(14 + 14 * t)
        obg.line(0, y, 479, y, rgb(r, g, b))
    rng = random.Random(14014)
    # Aged rusted pillars + broken dead pipes
    for px in range(24, 480, 96):
        obg.rect(px, 0, 22, 270, rgb(16, 17, 20))
        obg.line(px + 2, 0, px + 2, 269, rgb(32, 34, 38))
        # Rust streaks & cracks
        for ry in range(18, 250, 32):
            obg.rect(px + 4, ry, 14, 2, rgb(42, 28, 22))
            obg.line(px + 6, ry + 4, px + 14, ry + 12, rgb(8, 9, 12))
        # Corroded broken pipe stopping mid-way
        obg.rect(px + 23, 0, 6, rng.randint(110, 185), rgb(28, 30, 32))
        obg.line(px + 25, 0, px + 25, 110, rgb(56, 46, 38))
    # Snapped dangling dead wires from ceiling
    for wi in range(14):
        wx = rng.randint(10, 470)
        wlen = rng.randint(36, 124)
        for dy in range(0, wlen, 3):
            sx = wx + int(math.sin(dy * 0.08 + wi) * 5)
            obg.rect(sx, dy, 2, 3, rgb(18, 20, 24))
    # Very sparse dim dying bulbs (far less alive than Level 13!)
    for _ in range(12):
        bx = rng.randint(12, 468)
        by = rng.randint(24, 188)
        bc = rng.choice((rgb(122, 114, 52), rgb(44, 108, 106), rgb(118, 42, 44)))
        obg.rect(bx, by, 2, 2, bc)
    # Subtle cobweb diagonals in upper corners of pillars
    for px in range(46, 460, 96):
        obg.line(px, 14, px + 24, 42, rgb(44, 46, 52))
        obg.line(px, 28, px + 16, 44, rgb(38, 40, 46))
    pack_strip([obg], tiles_dir / "lair_old_bg.png")

    ofl = canvas_cls(32, 24)
    ofl.rect(0, 0, 32, 24, rgb(22, 22, 26))
    ofl.rect(0, 0, 32, 4, rgb(40, 38, 36))
    ofl.line(0, 0, 31, 0, rgb(76, 68, 56))
    ofl.line(0, 4, 31, 4, rgb(12, 12, 14))
    # Cracks & rust spots
    ofl.line(6, 5, 11, 14, rgb(10, 10, 12))
    ofl.line(11, 14, 9, 21, rgb(10, 10, 12))
    ofl.rect(20, 8, 6, 4, rgb(52, 34, 24))
    ofl.line(15, 0, 15, 23, rgb(12, 12, 14))
    pack_strip([ofl], tiles_dir / "lair_old_floor.png")

    ocw = canvas_cls(32, 14)
    ocw.rect(0, 0, 32, 5, rgb(36, 36, 38))
    ocw.line(0, 0, 31, 0, rgb(78, 72, 62))
    ocw.line(0, 5, 31, 5, rgb(16, 16, 18))
    for tx in range(0, 32, 8):
        ocw.line(tx, 5, tx + 7, 11, rgb(48, 38, 30))
    pack_strip([ocw], tiles_dir / "lair_old_catwalk.png")

    # ------------------------------------------------------------------
    # 4. TRANSLUCENT GOLDEN-ORANGE AMBER CRYSTAL PRISON (amber_crystal.png 44x52)
    # ------------------------------------------------------------------
    amb = canvas_cls(44, 52)
    _poly(
        amb,
        [(22, 2), (37, 11), (41, 32), (33, 49), (11, 49), (3, 32), (7, 11)],
        rgb(228, 132, 22, 175),
    )
    _poly(
        amb,
        [(22, 5), (34, 13), (36, 30), (29, 45), (15, 45), (8, 30), (10, 13)],
        rgb(252, 182, 46, 145),
    )
    # Sharp gleaming crystal facet highlights
    amb.line(22, 2, 10, 14, rgb(255, 236, 156, 230))
    amb.line(22, 2, 34, 13, rgb(255, 224, 118, 220))
    amb.line(10, 14, 14, 44, rgb(255, 214, 96, 195))
    amb.line(34, 13, 29, 45, rgb(186, 86, 14, 210))
    amb.line(12, 22, 32, 18, rgb(255, 242, 184, 170))
    amb.outline(rgb(132, 58, 8, 240))
    pack_strip([amb], sprites_dir / "amber_crystal.png")

    # ------------------------------------------------------------------
    # 5. PHIL LV.4 & MOURGARTH TIMEBALL PROJECTILE (proj_timeball.png 16x16 2-frame strip)
    # ------------------------------------------------------------------
    tb_frames = []
    for fi in range(2):
        tb = canvas_cls(16, 16)
        tb.circle(8, 8, 6, rgb(52, 224, 246, 210))
        tb.circle(8, 8, 5, rgb(246, 206, 74))
        tb.circle(8, 8, 3, rgb(24, 42, 68))
        # Crisp golden clock hands spinning inside the Timeball!
        tb.line(8, 8, 8, 5, rgb(255, 248, 198))
        if fi == 0:
            tb.line(8, 8, 11, 8, rgb(124, 252, 255))
        else:
            tb.line(8, 8, 10, 10, rgb(124, 252, 255))
        tb.px(8, 8, rgb(255, 255, 255))
        tb_frames.append(tb)
    pack_strip(tb_frames, sprites_dir / "proj_timeball.png")
