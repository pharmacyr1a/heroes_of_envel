"""Level 13 (Throne room) 16-bit pixel-art assets:
- MourgarthBoss (96x118 strips: mourgarth_idle.png, mourgarth_attack.png) faithful to the user's photo:
  towering dark-navy/obsidian cyber-jester overlord with white diamond-marked jester hood & curved horns,
  glowing cyan eyes & sharp toothy grin, purple rose on chest, gold chain, AND 4 long arms with
  black-and-gold diamond cuffs + glowing orange-red floating energy shard!
- Immortal Crawling Plug-Cable head (cable_head.png 28x16 2-frame strip) faithful to photo 2:
  dark ribbed metallic hose ending in a heavy grooved cylindrical plug with 3 parallel metal prongs!
- Throne Room dark-tech 2-story chamber tiles & props:
  throne_bg.png (480x270), throne_floor.png (32x24), throne_catwalk.png (32x14),
  throne_seat.png (96x128), throne_console.png (48x54).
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
    """Black-and-gold diamond-checkered jester wrist cuff from Mourgarth's photo!"""
    gold = rgb(216, 186, 108)
    gold_d = rgb(146, 120, 62)
    blk = rgb(16, 18, 28)
    c.rect(cx - 4, cy - 2, 9, 5, gold)
    c.rect(cx - 4, cy + 2, 9, 1, gold_d)
    for dx in (-3, -1, 1, 3):
        c.px(cx + dx, cy, blk)
        if dx in (-2, 0, 2):
            c.px(cx + dx, cy - 1, blk)


def _draw_claw_hand(c, x: int, y: int, facing_right: bool = True) -> None:
    pale = rgb(206, 214, 224)
    pale_d = rgb(146, 158, 174)
    d = 1 if facing_right else -1
    c.circle(x, y, 2, pale)
    c.px(x - d, y + 1, pale_d)
    for fy in (-2, 0, 2):
        c.line(x + d, y + fy // 2, x + d * 4, y + fy - 1, pale)


def build_throne_assets(canvas_cls: Callable, pack_strip: Callable, sprites_dir: Path, tiles_dir: Path) -> None:
    # ------------------------------------------------------------------
    # 1. MOURGARTH BOSS (96x118 strips: mourgarth_idle.png & mourgarth_attack.png)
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
    rose_hi = rgb(198, 68, 214)
    gold = rgb(212, 176, 84)
    gold_d = rgb(138, 108, 46)
    shard_r = rgb(252, 74, 34)
    shard_hi = rgb(255, 198, 92)
    slash_c = rgb(58, 242, 232)
    slash_r = rgb(255, 78, 56)

    def _draw_mourgarth(frame_i: int, attacking: bool) -> object:
        c = canvas_cls(96, 118)
        bob = (0, -2, -1, 1)[frame_i % 4] if not attacking else (-2, 1, -1, 0)[frame_i % 4]
        lean = 0 if not attacking else (3, 6, 4, 2)[frame_i % 4]
        cx = 46 + lean

        # 1. Very tall, slender aristocrat legs & gold-trimmed boots!
        _limb(c, cx - 4, 58 + bob, cx - 7, 108, coat_dk, 4)
        _limb(c, cx + 4, 58 + bob, cx + 8, 108, coat_dk, 4)
        _limb(c, cx - 3, 60 + bob, cx - 6, 104, coat_mid, 2)
        _limb(c, cx + 5, 60 + bob, cx + 9, 104, coat_mid, 2)
        # Tall brown/gold boot shins + gold cuffs like photo!
        c.rect(cx - 10, 96, 6, 14, rgb(42, 30, 26))
        c.rect(cx + 5, 92, 6, 18, rgb(58, 38, 26))
        c.rect(cx - 10, 105, 8, 3, gold)
        c.rect(cx + 5, 105, 8, 3, gold)
        c.rect(cx - 11, 108, 9, 5, coat_dk)
        c.rect(cx + 5, 108, 10, 5, coat_dk)

        # 2. BACK PAIR OF ARMS (Lower-back + Upper-back) — 4 ARMS TOTAL!
        if not attacking:
            # Lower-right arm holding glowing orange-red diamond shard!
            l_elx, l_ely = cx + 14, 56 + bob
            l_hx, l_hy = cx + 19, 70 + bob + (frame_i % 2)
            _limb(c, cx + 6, 43 + bob, l_elx, l_ely, coat_dk, 3)
            _limb(c, l_elx, l_ely, l_hx, l_hy, coat_mid, 3)
            _draw_jester_cuff(c, l_hx - 1, l_hy - 3)
            _draw_claw_hand(c, l_hx + 1, l_hy + 1, True)
            # Glowing orange-crimson floating triangular shard!
            _poly(c, [(l_hx + 2, l_hy - 5), (l_hx + 7, l_hy - 1), (l_hx + 2, l_hy + 3), (l_hx - 2, l_hy - 1)], shard_r)
            c.px(l_hx + 2, l_hy - 1, shard_hi)
            c.px(l_hx + 3, l_hy - 2, shard_hi)

            # Lower-left arm angled gracefully downward with jester cuff
            ll_elx, ll_ely = cx - 14, 56 + bob
            ll_hx, ll_hy = cx - 10, 72 + bob
            _limb(c, cx - 6, 43 + bob, ll_elx, ll_ely, coat_dk, 3)
            _limb(c, ll_elx, ll_ely, ll_hx, ll_hy, coat_mid, 3)
            _draw_jester_cuff(c, ll_hx, ll_hy - 3)
            _draw_claw_hand(c, ll_hx - 1, ll_hy + 2, False)
        else:
            # Attacking: ALL 4 ARMS slash outward in a terrifying multi-arm barrage!
            swing = (10, 26, 20, 12)[frame_i % 4]
            # Lower-front arm slashing low-forward
            _limb(c, cx + 6, 45 + bob, cx + 18 + swing // 2, 58 + bob, coat_dk, 3)
            _limb(c, cx + 18 + swing // 2, 58 + bob, cx + 22 + swing, 74 + bob, coat_mid, 3)
            _draw_jester_cuff(c, cx + 19 + swing, 72 + bob)
            _draw_claw_hand(c, cx + 23 + swing, 75 + bob, True)
            # Lower-back arm slashing opposite/underneath!
            _limb(c, cx - 6, 45 + bob, cx - 18 - swing // 3, 62 + bob, coat_dk, 3)
            _limb(c, cx - 18 - swing // 3, 62 + bob, cx - 20 - swing // 2, 78 + bob, coat_mid, 3)
            _draw_jester_cuff(c, cx - 18 - swing // 2, 76 + bob)
            _draw_claw_hand(c, cx - 22 - swing // 2, 78 + bob, False)

        # 3. Tall slender dark-navy aristocratic torso + high collar + purple rose + gold chain!
        _poly(
            c,
            [
                (cx - 10, 32 + bob),
                (cx + 10, 32 + bob),
                (cx + 7, 62 + bob),
                (cx - 7, 62 + bob),
            ],
            coat_dk,
        )
        _poly(
            c,
            [
                (cx - 7, 34 + bob),
                (cx + 6, 34 + bob),
                (cx + 4, 58 + bob),
                (cx - 4, 58 + bob),
            ],
            coat_mid,
        )
        # High flared collar
        _poly(c, [(cx - 9, 27 + bob), (cx + 9, 27 + bob), (cx + 11, 35 + bob), (cx - 11, 35 + bob)], coat_dk)
        c.line(cx - 9, 27 + bob, cx + 9, 27 + bob, coat_hi)
        # Iconic purple rose pinned on chest
        c.circle(cx + 5, 34 + bob, 3, rose)
        c.px(cx + 5, 33 + bob, rose_hi)
        c.px(cx + 6, 34 + bob, rose_hi)
        # Subtle golden vest chain & buttons
        c.line(cx - 4, 50 + bob, cx + 4, 52 + bob, gold)
        c.px(cx, 40 + bob, gold_d)
        c.px(cx, 45 + bob, gold_d)

        # 4. FRONT PAIR OF UPPER ARMS (arms #3 and #4!)
        if not attacking:
            # Upper-front raised gesturing arm (iconic pose from photo!)
            u1_elx, u1_ely = cx + 16, 46 + bob
            u1_hx, u1_hy = cx + 26, 35 + bob - (frame_i % 2)
            _limb(c, cx + 8, 34 + bob, u1_elx, u1_ely, coat_dk, 3)
            _limb(c, u1_elx, u1_ely, u1_hx, u1_hy, coat_mid, 3)
            _draw_jester_cuff(c, u1_hx - 2, u1_hy + 2)
            _draw_claw_hand(c, u1_hx + 2, u1_hy - 1, True)
            # Faint eerie cyan spark above raised hand
            c.px(u1_hx + 3, u1_hy - 5, cyan_eye)
            if frame_i % 2 == 0:
                c.px(u1_hx + 4, u1_hy - 6, cyan_hi)

            # Upper-back arched sinister arm
            u2_elx, u2_ely = cx - 18, 44 + bob
            u2_hx, u2_hy = cx - 24, 56 + bob + (frame_i % 2)
            _limb(c, cx - 8, 34 + bob, u2_elx, u2_ely, coat_dk, 3)
            _limb(c, u2_elx, u2_ely, u2_hx, u2_hy, coat_mid, 3)
            _draw_jester_cuff(c, u2_hx + 1, u2_hy - 2)
            _draw_claw_hand(c, u2_hx - 2, u2_hy + 1, False)
        else:
            swing = (10, 26, 20, 12)[frame_i % 4]
            # Upper-front arm wide high slash!
            _limb(c, cx + 8, 34 + bob, cx + 22 + swing // 2, 26 + bob, coat_dk, 3)
            _limb(c, cx + 22 + swing // 2, 26 + bob, cx + 26 + swing, 42 + bob, coat_hi, 3)
            _draw_jester_cuff(c, cx + 24 + swing, 40 + bob)
            _draw_claw_hand(c, cx + 28 + swing, 43 + bob, True)
            # Upper-back arm high sweeping strike!
            _limb(c, cx - 8, 34 + bob, cx - 22 - swing // 3, 24 + bob, coat_dk, 3)
            _limb(c, cx - 22 - swing // 3, 24 + bob, cx - 24 - swing // 2, 42 + bob, coat_hi, 3)
            _draw_jester_cuff(c, cx - 22 - swing // 2, 40 + bob)
            _draw_claw_hand(c, cx - 26 - swing // 2, 42 + bob, False)

            # Glowing 4-arm energy slash trails!
            if frame_i in (1, 2):
                c.line(cx + 26 + swing, 24 + bob, cx + 32 + swing // 2, 82 + bob, slash_c)
                c.line(cx + 25 + swing, 26 + bob, cx + 31 + swing // 2, 80 + bob, slash_r)
                c.line(cx - 24 - swing // 2, 28 + bob, cx - 28 - swing // 3, 82 + bob, slash_c)

        # 5. ICONIC WHITE JESTER HEAD, CURVED SIDE HORNS, CYAN EYES & WICKED GRIN!
        hx, hy = cx, 18 + bob
        # Sweeping side jester horns (curving out & down on both sides!)
        _poly(c, [(hx - 6, hy - 4), (hx - 18, hy - 2), (hx - 15, hy + 10), (hx - 12, hy + 10), (hx - 12, hy + 1), (hx - 6, hy)], pale_s)
        _poly(c, [(hx + 6, hy - 4), (hx + 19, hy - 2), (hx + 16, hy + 11), (hx + 12, hy + 11), (hx + 12, hy + 1), (hx + 6, hy)], pale_s)
        c.circle(hx - 13, hy + 10, 2, gold_d)
        c.circle(hx + 14, hy + 11, 2, gold_d)
        # Pointed jester crown cap
        _poly(c, [(hx, hy - 14), (hx + 8, hy - 4), (hx + 7, hy + 8), (hx - 7, hy + 8), (hx - 8, hy - 4)], pale)
        _poly(c, [(hx, hy - 14), (hx + 4, hy - 5), (hx - 4, hy - 5)], pale_hi)
        # Black diamond markings on hood forehead
        c.px(hx, hy - 10, OUTLINE)
        c.px(hx - 1, hy - 9, OUTLINE)
        c.px(hx + 1, hy - 9, OUTLINE)
        c.px(hx, hy - 8, OUTLINE)
        c.px(hx - 4, hy - 6, OUTLINE)
        c.px(hx + 4, hy - 6, OUTLINE)
        # Dark shadowed eye triangles + BRIGHT GLOWING CYAN EYES!
        _poly(c, [(hx - 6, hy - 2), (hx - 1, hy - 3), (hx - 2, hy + 2), (hx - 6, hy + 1)], OUTLINE)
        _poly(c, [(hx + 1, hy - 3), (hx + 6, hy - 2), (hx + 6, hy + 1), (hx + 2, hy + 2)], OUTLINE)
        c.rect(hx - 5, hy - 1, 3, 2, cyan_eye)
        c.rect(hx + 2, hy - 1, 3, 2, cyan_eye)
        c.px(hx - 4, hy - 1, cyan_hi)
        c.px(hx + 3, hy - 1, cyan_hi)
        # Wide sharp jagged grin!
        c.line(hx - 5, hy + 5, hx + 5, hy + 5, OUTLINE)
        c.line(hx - 4, hy + 6, hx + 4, hy + 6, OUTLINE)
        for tx in (-4, -2, 0, 2, 4):
            c.px(hx + tx, hy + 5, pale_hi)

        c.outline(OUTLINE)
        return c

    pack_strip([_draw_mourgarth(i, False) for i in range(4)], sprites_dir / "mourgarth_idle.png")
    pack_strip([_draw_mourgarth(i, True) for i in range(4)], sprites_dir / "mourgarth_attack.png")

    # ------------------------------------------------------------------
    # 2. IMMORTAL CRAWLING PLUG-CABLE HEAD (cable_head.png 28x16 2-frame strip) — faithful to photo 2!
    # ------------------------------------------------------------------
    steel_dk = rgb(16, 26, 32)
    steel_mid = rgb(36, 56, 66)
    steel_hi = rgb(98, 148, 162)
    steel_spec = rgb(168, 214, 224)
    spark_g = rgb(62, 242, 178)

    cable_frames = []
    for fi in range(2):
        c = canvas_cls(28, 16)
        # Rear ribbed hose socket (connects seamlessly to procedural trailing ribbed pipe!)
        c.rect(0, 5, 8, 6, steel_mid)
        c.line(0, 6, 7, 6, steel_hi)
        c.line(0, 10, 7, 10, steel_dk)
        for rx in (2, 5):
            c.line(rx, 5, rx, 10, steel_dk)
        # Heavy double-ring cylindrical plug collar (exact silhouette from photo 2!)
        c.rect(7, 2, 9, 12, steel_mid)
        c.rect(8, 3, 7, 2, steel_hi)
        c.rect(9, 3, 2, 2, steel_spec)
        c.rect(7, 12, 9, 2, steel_dk)
        # Deep central groove dividing the two thick cylindrical rings
        c.line(11, 2, 11, 13, steel_dk)
        c.line(12, 2, 12, 13, steel_hi)
        # 3 protruding metallic prongs on the right (facing=+1, auto-flipped for left!)
        for py in (3, 7, 11):
            plen = 11 if py != 7 else 10
            c.rect(16, py, plen, 2, steel_mid)
            c.line(16, py, 16 + plen - 1, py, steel_hi)
            c.px(16 + plen - 1, py, spark_g if fi == 1 else steel_spec)
            c.line(16, py + 1, 16 + plen - 1, py + 1, steel_dk)
        c.outline(OUTLINE)
        cable_frames.append(c)
    pack_strip(cable_frames, sprites_dir / "cable_head.png")

    # ------------------------------------------------------------------
    # 3. THRONE ROOM DARK-TECH CHAMBER BACKGROUND (throne_bg.png 480x270)
    # ------------------------------------------------------------------
    bg = canvas_cls(480, 270)
    # Moody dark abyssal teal-blue gradient matching both reference photos!
    for y in range(270):
        t = y / 269.0
        r = int(6 + 10 * t)
        g = int(12 + 24 * t)
        b = int(22 + 32 * t)
        bg.line(0, y, 479, y, rgb(r, g, b))

    rng = random.Random(13013)
    # Massive dark steel structural pillars & gothic-industrial arches
    for px in range(20, 480, 96):
        bg.rect(px, 0, 22, 270, rgb(10, 18, 28))
        bg.line(px + 2, 0, px + 2, 269, rgb(22, 40, 56))
        bg.line(px + 19, 0, px + 19, 269, rgb(6, 10, 16))
        # Riveted plates along pillar
        for ry in range(16, 260, 26):
            bg.line(px, ry, px + 21, ry, rgb(16, 30, 44))
            bg.px(px + 5, ry + 4, rgb(42, 74, 92))
            bg.px(px + 16, ry + 4, rgb(42, 74, 92))
        # Vertical steel pipes running along pillars!
        bg.rect(px + 23, 0, 6, 270, rgb(18, 32, 42))
        bg.line(px + 25, 0, px + 25, 269, rgb(48, 86, 104))
        for jy in range(28, 250, 44):
            bg.rect(px + 22, jy, 8, 5, rgb(26, 48, 62))
            bg.line(px + 22, jy, px + 29, jy, rgb(68, 114, 132))

    # Sweeping thick dark overhead pipes & hanging catenary cables across the chamber
    for ci in range(9):
        x0 = rng.randint(-40, 240)
        x1 = x0 + rng.randint(150, 310)
        y_top = rng.randint(4, 72)
        sag = rng.randint(24, 68)
        thick = rng.choice((2, 3, 4))
        c_col = rgb(14, 24, 34) if ci % 2 == 0 else rgb(18, 34, 46)
        hi_col = rgb(44, 82, 98)
        prev = None
        for step in range(28):
            u = step / 27.0
            xx = int(x0 + (x1 - x0) * u)
            yy = int(y_top + math.sin(u * math.pi) * sag)
            if prev is not None:
                _limb(bg, prev[0], prev[1], xx, yy, c_col, thick)
                if 0 <= xx < 480 and 0 <= yy - 1 < 270:
                    bg.px(xx, yy - 1, hi_col)
            prev = (xx, yy)

    # Background glowing server-wall indicator bulbs & emerald/cyan bokeh lights (like photo 2!)
    bulb_cols = (
        rgb(38, 232, 136),
        rgb(48, 224, 242),
        rgb(242, 72, 62),
        rgb(246, 194, 58),
    )
    for _ in range(58):
        bx = rng.randint(6, 474)
        by = rng.randint(16, 198)
        bc = rng.choice(bulb_cols)
        # Soft dark-room glow halo
        halo = rgb(bc[0] // 3, bc[1] // 3, bc[2] // 3)
        bg.circle(bx, by, 3, halo)
        bg.rect(bx - 1, by - 1, 2, 2, bc)

    # Recessed background conduit grid & distant giant gear/ring silhouette
    for gx in (140, 340):
        bg.circle(gx, 96, 36, rgb(12, 22, 34))
        bg.circle(gx, 96, 30, rgb(9, 16, 26))
        for ang in range(0, 360, 45):
            rad = math.radians(ang)
            bg.line(gx, 96, int(gx + math.cos(rad) * 34), int(96 + math.sin(rad) * 34), rgb(18, 36, 48))

    pack_strip([bg], tiles_dir / "throne_bg.png")

    # ------------------------------------------------------------------
    # 4. THRONE ROOM HEAVY STEEL FLOOR (throne_floor.png 32x24)
    # ------------------------------------------------------------------
    fl = canvas_cls(32, 24)
    fl.rect(0, 0, 32, 24, rgb(16, 24, 34))
    fl.rect(0, 0, 32, 4, rgb(32, 54, 68))
    fl.line(0, 0, 31, 0, rgb(76, 134, 152))
    fl.line(0, 4, 31, 4, rgb(8, 14, 22))
    # Subtle glowing sub-floor cable conduit seam
    fl.line(0, 11, 31, 11, rgb(10, 16, 24))
    fl.line(4, 12, 12, 12, rgb(34, 176, 162))
    fl.line(20, 12, 28, 12, rgb(34, 176, 162))
    # Heavy bolted plates
    fl.line(15, 0, 15, 23, rgb(10, 16, 24))
    fl.line(16, 1, 16, 23, rgb(42, 68, 84))
    for rx in (3, 12, 19, 28):
        fl.px(rx, 2, rgb(118, 178, 194))
        fl.px(rx, 17, rgb(44, 68, 84))
    pack_strip([fl], tiles_dir / "throne_floor.png")

    # ------------------------------------------------------------------
    # 5. SECOND-FLOOR METAL CATWALK PLATFORM (throne_catwalk.png 32x14)
    # ------------------------------------------------------------------
    cw = canvas_cls(32, 14)
    cw.rect(0, 0, 32, 5, rgb(28, 48, 62))
    cw.line(0, 0, 31, 0, rgb(74, 218, 212))
    cw.line(0, 4, 31, 4, rgb(10, 18, 28))
    # Open industrial diagonal truss girders underneath
    cw.line(0, 5, 31, 5, rgb(18, 32, 44))
    cw.line(0, 11, 31, 11, rgb(16, 28, 38))
    for tx in range(0, 32, 8):
        cw.line(tx, 5, tx + 7, 11, rgb(38, 66, 82))
        cw.line(tx + 7, 5, tx, 11, rgb(24, 42, 54))
    # Tiny glowing green/cyan status bulb hanging underneath
    cw.rect(14, 11, 4, 3, rgb(44, 238, 168))
    cw.px(15, 12, rgb(196, 255, 232))
    pack_strip([cw], tiles_dir / "throne_catwalk.png")

    # ------------------------------------------------------------------
    # 6. MOURGARTH'S COLOSSAL MECHANICAL THRONE (throne_seat.png 96x128)
    # ------------------------------------------------------------------
    th = canvas_cls(96, 128)
    # Massive coiled backdrop pipes & glowing cables fanning behind the throne!
    for side in (-1, 1):
        for k in range(4):
            sx = 48 + side * (16 + k * 8)
            _limb(th, 48 + side * 8, 96, sx, 16 + k * 10, rgb(18, 32, 44), 4)
            _limb(th, 48 + side * 8, 95, sx, 15 + k * 10, rgb(52, 98, 116), 1)
            th.circle(sx, 16 + k * 10, 3, rgb(42, 236, 212) if k % 2 == 0 else rgb(236, 62, 74))

    # Tall spiked dark-steel throne spire & backrest
    _poly(th, [(48, 8), (64, 32), (68, 116), (28, 116), (32, 32)], rgb(18, 22, 36))
    _poly(th, [(48, 16), (59, 36), (61, 108), (35, 108), (37, 36)], rgb(28, 34, 56))
    # Glowing jester-diamond core sigil on backrest!
    _poly(th, [(48, 36), (56, 48), (48, 60), (40, 48)], rgb(24, 148, 146))
    _poly(th, [(48, 40), (53, 48), (48, 56), (43, 48)], rgb(62, 246, 234))
    # Wide mechanical armrests & stepped dais
    th.rect(20, 76, 14, 42, rgb(24, 30, 48))
    th.rect(62, 76, 14, 42, rgb(24, 30, 48))
    th.rect(20, 74, 16, 5, rgb(68, 116, 134))
    th.rect(60, 74, 16, 5, rgb(68, 116, 134))
    th.rect(24, 92, 48, 12, rgb(32, 22, 42))
    th.rect(12, 114, 72, 14, rgb(16, 24, 36))
    th.line(12, 114, 83, 114, rgb(64, 212, 206))
    th.outline(OUTLINE)
    pack_strip([th], tiles_dir / "throne_seat.png")

    # ------------------------------------------------------------------
    # 7. INDUSTRIAL CONTROL CONSOLE WITH LEVERS & BUTTONS (throne_console.png 48x54)
    # ------------------------------------------------------------------
    co = canvas_cls(48, 54)
    # Twin side pipes feeding into the console
    co.rect(2, 6, 5, 48, rgb(22, 38, 50))
    co.line(4, 6, 4, 53, rgb(62, 104, 122))
    co.rect(41, 10, 5, 44, rgb(22, 38, 50))
    co.line(43, 10, 43, 53, rgb(62, 104, 122))
    # Main steel terminal chassis
    co.rect(8, 14, 32, 40, rgb(20, 30, 42))
    co.rect(10, 16, 28, 36, rgb(28, 42, 58))
    # Glowing cyan monitor screen with waveform
    co.rect(12, 18, 24, 12, rgb(10, 26, 36))
    co.line(13, 24, 18, 21, rgb(48, 244, 222))
    co.line(18, 21, 23, 27, rgb(48, 244, 222))
    co.line(23, 27, 29, 20, rgb(48, 244, 222))
    co.line(29, 20, 34, 24, rgb(48, 244, 222))
    # Blinking red/green/amber button panel
    for bi, bcol in enumerate((rgb(246, 58, 66), rgb(46, 236, 134), rgb(248, 202, 56), rgb(52, 216, 248))):
        co.rect(12 + bi * 6, 34, 4, 4, bcol)
    # Heavy industrial levers sticking out the top!
    co.line(16, 14, 13, 4, rgb(146, 168, 182))
    co.circle(13, 4, 2, rgb(246, 62, 68))
    co.line(31, 14, 34, 5, rgb(146, 168, 182))
    co.circle(34, 5, 2, rgb(52, 238, 152))
    co.outline(OUTLINE)
    pack_strip([co], tiles_dir / "throne_console.png")
