"""16-bit light+dark fantasy sprites for Level 5: The Living Quarter (Creep pet, Karkinos Boss, Gate & Towers)."""

from __future__ import annotations

import math
import random
from pathlib import Path
from typing import Tuple

Color = Tuple[int, int, int, int]
OUTLINE: Color = (20, 16, 28, 255)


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
# 1. CREEP (КРИП) — Adorable purple winged creature w/ glowing mint ear emblems & aqua wings!
#    (36x34 flying strip + 22x22 shoulder-perched pet strip for Kira!)
# ---------------------------------------------------------------------------


def build_creep_sprites(canvas_cls, pack_strip, sprites_dir: Path) -> None:
    purp = rgb(88, 52, 138)
    purp_d = rgb(54, 30, 92)
    purp_hi = rgb(138, 102, 188)
    wing = rgb(98, 242, 224, 195)
    wing_rib = rgb(232, 254, 250, 230)
    mint = rgb(104, 252, 206)
    gold_ring = rgb(168, 146, 74)
    eye_bk = rgb(12, 14, 20)

    def draw_creep_fly(idx: int) -> object:
        c = canvas_cls(36, 34)
        bob = 1 if idx in (1, 2) else 0
        flap = (-5 if idx == 0 else (-1 if idx == 1 else (4 if idx == 2 else 0)))
        cx, cy = 14, 18 + bob

        # Translucent glowing aqua-mint wings with white ribs sweeping behind!
        _poly(c, [(cx + 2, cy - 1), (cx + 18, cy - 8 + flap), (cx + 20, cy + 3 + flap), (cx + 6, cy + 7)], wing)
        c.line(cx + 3, cy, cx + 17, cy - 6 + flap, wing_rib)
        c.line(cx + 4, cy + 2, cx + 18, cy + 1 + flap, wing_rib)
        c.line(cx + 4, cy + 4, cx + 14, cy + 5 + flap, wing_rib)

        # Long slender purple curling tail!
        c.line(cx + 3, cy + 6, cx + 11, cy + 11, purp_d)
        c.line(cx + 11, cy + 11, cx + 16, cy + 9, purp)

        # Slender purple body & paws
        c.ellipse(cx + 1, cy + 4, 3.8, 5.2, purp)
        c.rect(cx - 2, cy + 8, 2, 3, purp_d)
        c.rect(cx + 2, cy + 8, 2, 3, purp)

        # HUGE iconic swept-back purple ears with glowing mint spots in golden rings!
        # Back tall vertical ear
        _poly(c, [(cx - 3, cy - 4), (cx - 6, cy - 16), (cx - 2, cy - 15), (cx, cy - 5)], purp_d)
        # Main sweeping wide ear with glowing mint circle & star spots!
        _poly(c, [(cx - 1, cy - 4), (cx + 9, cy - 16), (cx + 17, cy - 15), (cx + 14, cy - 8), (cx + 3, cy - 2)], purp)
        c.line(cx + 2, cy - 6, cx + 14, cy - 13, purp_hi)
        # Glowing mint ear spots inside golden rings (from ref photo!)
        c.circle(cx + 9, cy - 10, 2, gold_ring)
        c.px(cx + 9, cy - 10, mint)
        c.circle(cx + 13, cy - 12, 2, gold_ring)
        c.px(cx + 13, cy - 12, mint)

        # Cute expressive fox-bat head + lavender face mask + big glossy black eyes!
        c.ellipse(cx - 2, cy - 1, 6.2, 5.0, purp)
        c.ellipse(cx - 3, cy - 1, 4.0, 3.2, purp_hi)
        # Big shiny black eye + bright white catchlight
        c.circle(cx - 4, cy - 1, 2, eye_bk)
        c.px(cx - 5, cy - 2, rgb(255, 255, 255))
        c.px(cx - 8, cy, eye_bk)  # tiny nose
        c.line(cx - 6, cy + 2, cx - 3, cy + 2, rgb(232, 230, 242))  # cute cheerful smile

        c.outline(OUTLINE)
        return c

    pack_strip([draw_creep_fly(i) for i in range(4)], sprites_dir / "creep_fly.png")

    # Compact shoulder-perched pet sprite for Kira (22x22, 4 frames)
    def draw_creep_pet(idx: int) -> object:
        c = canvas_cls(22, 22)
        bob = 1 if idx in (1, 2) else 0
        flap = -2 if idx % 2 == 0 else 2
        cx, cy = 10, 13 + bob
        # Fluttering mint wings
        _poly(c, [(cx - 1, cy - 1), (cx - 9, cy - 5 + flap), (cx - 8, cy + 2 + flap), (cx - 2, cy + 3)], wing)
        c.line(cx - 2, cy, cx - 8, cy - 3 + flap, wing_rib)
        # Tiny purple body & tail
        c.ellipse(cx, cy + 3, 3.0, 3.5, purp)
        c.line(cx - 2, cy + 5, cx - 6, cy + 7, purp_d)
        # Long swept purple ears with glowing mint dots!
        _poly(c, [(cx, cy - 2), (cx - 6, cy - 11), (cx - 1, cy - 10), (cx + 1, cy - 3)], purp_d)
        _poly(c, [(cx + 1, cy - 2), (cx - 3, cy - 11), (cx + 2, cy - 11), (cx + 4, cy - 3)], purp)
        c.px(cx - 2, cy - 8, mint)
        c.px(cx, cy - 9, mint)
        # Head & glossy eye facing right
        c.ellipse(cx + 2, cy - 1, 4.2, 3.5, purp)
        c.circle(cx + 4, cy - 1, 2, eye_bk)
        c.px(cx + 4, cy - 2, rgb(255, 255, 255))
        c.outline(OUTLINE)
        return c

    pack_strip([draw_creep_pet(i) for i in range(4)], sprites_dir / "creep_pet.png")


# ---------------------------------------------------------------------------
# 2. BOSS KARKINOS (128x118 body + 76x48 articulated giant claw!) & CLOSED STONE GATE (118x124)
#    Crafted directly from user's dramatic Karkinos screenshot!
# ---------------------------------------------------------------------------


def build_karkinos_sprites(canvas_cls, pack_strip, sprites_dir: Path, tiles_dir: Path) -> None:
    st = rgb(104, 108, 118)
    st_hi = rgb(146, 150, 162)
    st_d = rgb(58, 62, 72)
    brick = rgb(176, 134, 92)
    brick_d = rgb(124, 88, 58)
    wood = rgb(148, 86, 48)
    wood_d = rgb(88, 48, 28)
    lava = rgb(255, 206, 42)
    lava_hi = rgb(255, 248, 168)
    lava_o = rgb(246, 138, 28)
    leg_d = rgb(36, 40, 52)
    iron = rgb(56, 62, 74)

    # A. Closed Medieval Stone Gate (before opening with Creep's Golden Key — then transforms into Karkinos!)
    g = canvas_cls(118, 124)
    # Stone castle gatehouse turret on top
    g.rect(24, 8, 70, 32, brick)
    g.rect(20, 4, 78, 8, rgb(148, 62, 48))
    for bx in range(26, 90, 12):
        g.rect(bx, 14, 10, 8, brick_d)
        g.rect(bx + 4, 26, 10, 8, brick_d)
    # Main massive arched stone gate frame
    g.rect(14, 38, 90, 84, st)
    g.rect(14, 38, 10, 84, st_hi)
    g.rect(94, 38, 10, 84, st_d)
    for sy in range(44, 120, 12):
        g.line(14, sy, 103, sy, st_d)
    # Huge arched wooden double-door gate with iron bands & golden keyhole!
    g.rect(30, 58, 58, 64, wood)
    g.circle(59, 58, 29, wood)
    g.box(30, 58, 58, 64, wood_d)
    g.line(59, 30, 59, 121, wood_d)
    for hy in (68, 92, 112):
        g.rect(30, hy, 58, 4, iron)
    # Glowing golden lock plate right on center of gate!
    g.rect(52, 78, 14, 16, rgb(186, 148, 54))
    g.box(52, 78, 14, 16, wood_d)
    g.circle(59, 84, 3, OUTLINE)
    g.rect(58, 86, 3, 5, OUTLINE)
    g.outline(OUTLINE)
    g.save_png(tiles_dir / "quarter_gate.png")

    # B. Awakened Boss KARKINOS Body (128x118, 4 frames of breathing molten stone-crab!)
    def draw_karkinos(idx: int) -> object:
        c = canvas_cls(128, 118)
        bob = 2 if idx in (1, 2) else 0
        pulse = (idx % 2 == 0)
        cx, cy = 66, 62 + bob

        # Spider-crab dark arched stone legs splayed underneath!
        leg_off = 2 if idx % 2 == 0 else -2
        for side in (-1, 1):
            for k, (lx, ly, fx, fy) in enumerate(((26, 14, 52, 46), (22, 24, 46, 50), (16, 32, 34, 52))):
                _thick_line(c, cx + side * lx, cy + ly, cx + side * fx, cy + fy + (leg_off if k % 2 == 0 else -leg_off), leg_d, 6)
                c.line(cx + side * lx, cy + ly + 1, cx + side * (fx - 4), cy + fy - 3, st_d)

        # Crooked medieval brick gatehouse turret perched on top of Karkinos's shell (from ref photo!)
        _poly(c, [(cx - 28, cy - 30), (cx + 22, cy - 36), (cx + 28, cy - 56), (cx - 22, cy - 50)], brick)
        _poly(c, [(cx - 22, cy - 38), (cx + 22, cy - 44), (cx + 24, cy - 50), (cx - 20, cy - 44)], rgb(232, 226, 214))
        for ry in (-50, -42, -34):
            c.line(cx - 24, cy + ry, cx + 22, cy + ry - 4, brick_d)

        # Giant ribbed stone cylinder crab shell with BLAZING GOLDEN LAVA CRACKS between stone courses!
        c.ellipse(cx, cy, 42.0, 36.0, st)
        c.ellipse(cx - 10, cy - 4, 30.0, 30.0, st_hi)
        # Glowing molten golden seams curving along the shell ribs (exact match to screenshot!)
        for ry in (-22, -10, 2, 14, 24):
            c.line(cx - 38, cy + ry, cx + 38, cy + ry - 3, st_d)
            c.line(cx - 35, cy + ry + 2, cx - 12, cy + ry + 1, lava if pulse else lava_o)
            c.line(cx + 16, cy + ry - 1, cx + 35, cy + ry - 2, lava if pulse else lava_o)
        # Bright glowing molten side joints
        c.circle(cx - 38, cy + 2, 5, lava_o)
        c.circle(cx - 38, cy + 2, 3, lava_hi if pulse else lava)
        c.circle(cx + 38, cy - 2, 5, lava_o)
        c.circle(cx + 38, cy - 2, 3, lava_hi if pulse else lava)

        # TERRIFYING JAGGED WOODEN GATE-MAW gaping open in front!
        mx, my = cx - 4, cy + 4
        c.ellipse(mx, my, 24.0, 22.0, wood)
        c.ellipse(mx, my, 21.0, 19.0, wood_d)
        c.ellipse(mx, my + 2, 16.0, 15.0, rgb(18, 16, 24))  # deep dark hollow maw!
        # Jagged wooden teeth biting around the gaping gate mouth!
        for tx in range(mx - 14, mx + 14, 6):
            _poly(c, [(tx, my - 13), (tx + 3, my - 6), (tx + 6, my - 13)], wood)
            _poly(c, [(tx, my + 16), (tx + 3, my + 9), (tx + 6, my + 16)], wood)
        # Twisted iron gate handles / mandibles protruding from the mouth
        _thick_line(c, mx + 8, my + 2, mx + 24, my - 6, iron, 3)
        _thick_line(c, mx - 18, my + 6, mx - 6, my - 4, iron, 3)
        # Glowing fiery eyes glaring from inside the upper maw!
        c.circle(mx - 7, my - 3, 3, lava_o)
        c.px(mx - 7, my - 3, lava_hi)
        c.circle(mx + 6, my - 3, 3, lava_o)
        c.px(mx + 6, my - 3, lava_hi)

        c.outline(OUTLINE)
        return c

    pack_strip([draw_karkinos(i) for i in range(4)], sprites_dir / "karkinos_body.png")

    # C. Giant Articulated Stone Claw (76x48, 2 frames: open jaws / snapping shut! — x2 WEAK POINT!)
    def draw_claw(snapping: bool) -> object:
        c = canvas_cls(76, 48)
        # Heavy blocky stone forearm with glowing molten gold cracks
        c.rect(38, 16, 36, 16, st)
        c.rect(40, 16, 32, 4, st_hi)
        c.rect(38, 28, 36, 4, st_d)
        c.line(48, 18, 52, 28, lava)
        c.line(60, 18, 64, 28, lava_o)
        # Giant jagged upper stone pincer jaw!
        uy = 4 if not snapping else 10
        _poly(c, [(42, 18), (22, uy), (4, uy + 8), (12, uy + 14), (38, 22)], st)
        _poly(c, [(40, 18), (22, uy + 2), (8, uy + 8), (24, uy + 8)], st_hi)
        c.line(18, uy + 7, 34, 19, lava)
        # Lower stone pincer jaw!
        ly = 42 if not snapping else 34
        _poly(c, [(42, 30), (22, ly), (6, ly - 6), (16, ly - 10), (38, 26)], st_d)
        c.line(18, ly - 5, 34, 27, lava_o)
        # Glowing golden core crack at claw joint (signals x2 vulnerability visually!)
        c.circle(38, 24, 5, lava_o)
        c.circle(38, 24, 3, lava_hi)
        c.outline(OUTLINE)
        return c

    pack_strip([draw_claw(False), draw_claw(True)], sprites_dir / "karkinos_claw.png")


# ---------------------------------------------------------------------------
# 3. LIVING QUARTER ENVIRONMENT (Light+Dark Fantasy Mix: Sky, Towers, Platforms & Golden Key)
# ---------------------------------------------------------------------------


def build_quarter_tiles(canvas_cls, pack_strip, tiles_dir: Path) -> None:
    rng = random.Random(5052)

    # 1. Atmospheric MEDIEVAL Light-meets-Dark Fantasy Sky (480x270):
    #    Deep gothic indigo-violet storm heavens -> glowing warm amber-gold cathedral horizon -> brooding twilight abyss!
    sky = canvas_cls(480, 270)
    for y in range(270):
        t = y / 270.0
        if t < 0.52:
            k = t / 0.52
            # Dark-fantasy twilight indigo -> warm light-fantasy dawn rose-gold
            r = int(28 + 158 * (k ** 1.45))
            g = int(26 + 124 * (k ** 1.35))
            b = int(58 + 74 * (k ** 0.9))
        else:
            k = (t - 0.52) / 0.48
            # Warm amber horizon -> brooding dark-violet abyss mist below
            r = int(186 - 152 * (k ** 1.15))
            g = int(150 - 122 * (k ** 1.15))
            b = int(132 - 84 * (k ** 1.1))
        sky.rect(0, y, 480, 1, rgb(r, g, b))

    # Faint stars twinkling in the dark-fantasy upper heavens
    for _ in range(36):
        sx = rng.randint(6, 474)
        sy = rng.randint(6, 78)
        sky.px(sx, sy, rgb(246, 232, 198, rng.randint(90, 190)))

    # Radiant pale-gold eclipse sun breaking through brooding clouds (Light + Dark duality!)
    sun_x, sun_y = 148, 86
    sky.circle(sun_x, sun_y, 44, rgb(255, 224, 152, 42))
    sky.circle(sun_x, sun_y, 28, rgb(255, 236, 178, 88))
    sky.circle(sun_x, sun_y, 16, rgb(255, 248, 224, 175))

    # Diagonal golden cathedral sunbeams slicing across the twilight sky
    for i in range(4):
        x0 = 48 + i * 104
        _poly(sky, [(x0, 0), (x0 + 28, 0), (x0 + 132, 270), (x0 + 84, 270)], rgb(255, 228, 164, 18))

    # Dramatic dark-violet storm cloud banks with warm sunlit golden undersides
    clouds = [(40, 34, 48, 14), (168, 26, 60, 16), (318, 38, 66, 17), (434, 28, 46, 13), (244, 62, 50, 11)]
    for cx, cy, rx, ry in clouds:
        sky.ellipse(cx, cy + 4, rx * 0.92, ry * 0.72, rgb(228, 178, 126, 76))
        sky.ellipse(cx, cy, rx, ry, rgb(36, 30, 56, 155))
        sky.ellipse(cx - rx * 0.35, cy + 2, rx * 0.55, ry * 0.7, rgb(44, 36, 68, 145))

    # Far misty alpine mountain ridge & distant gothic citadel silhouette
    pts = [(0, 190)]
    for x in range(0, 481, 24):
        mh = 148 + int(math.sin(x * 0.025) * 18 + math.cos(x * 0.06) * 10)
        pts.append((x, mh))
    pts.append((480, 270))
    pts.append((0, 270))
    _poly(sky, pts, rgb(44, 38, 62, 165))
    sky.save_png(tiles_dir / "quarter_sky.png")

    # 2. Authentic MEDIEVAL Light & Dark Fantasy Quarter (480x200, seamless parallax!)
    #    Gothic cathedral spires, stone aqueduct arches, battlements, and fachwerk half-timbered houses!
    tw = canvas_cls(480, 200)

    def _draw_lancet_window(surf, wx: int, wy: int, w: int, h: int, glow_c, frame_c) -> None:
        """Draws a classic pointed gothic arched window (NOT a modern square rectangle!)."""
        surf.rect(wx, wy + w // 2, w, max(2, h - w // 2), glow_c)
        _poly(surf, [(wx, wy + w // 2), (wx + w // 2, wy), (wx + w, wy + w // 2)], glow_c)
        # Stone arch frame & vertical mullion cross
        surf.line(wx, wy + w // 2, wx + w // 2, wy, frame_c)
        surf.line(wx + w // 2, wy, wx + w, wy + w // 2, frame_c)
        surf.line(wx, wy + w // 2, wx, wy + h, frame_c)
        surf.line(wx + w, wy + w // 2, wx + w, wy + h, frame_c)
        surf.line(wx, wy + h, wx + w, wy + h, frame_c)
        if w >= 6:
            surf.line(wx + w // 2, wy + 2, wx + w // 2, wy + h - 1, frame_c)
            surf.line(wx + 1, wy + h // 2 + 1, wx + w - 1, wy + h // 2 + 1, frame_c)

    def _draw_battlements(surf, x0: int, y0: int, w: int, col, hi_col, dark_col) -> None:
        surf.rect(x0 - 2, y0, w + 4, 4, col)
        surf.line(x0 - 2, y0, x0 + w + 1, y0, hi_col)
        for mx in range(x0 - 2, x0 + w, 8):
            surf.rect(mx, y0 - 5, 5, 5, col)
            surf.line(mx, y0 - 5, mx + 4, y0 - 5, hi_col)
            surf.line(mx + 4, y0 - 5, mx + 4, y0 - 1, dark_col)

    # A) Far Gothic Citadel & Stone Aqueduct Viaduct spanning the misty chasm!
    far_st = rgb(62, 56, 78, 225)
    far_hi = rgb(98, 86, 112, 225)
    far_dk = rgb(38, 34, 54, 232)
    far_roof = rgb(84, 42, 56, 235)
    far_win = rgb(252, 212, 126, 200)

    # Grand stone aqueduct bridge running seamlessly across the background
    tw.rect(0, 126, 480, 12, far_st)
    tw.line(0, 126, 479, 126, far_hi)
    for ax in range(0, 480, 48):
        tw.rect(ax, 138, 14, 62, far_st)
        tw.rect(ax + 10, 138, 4, 62, far_dk)
        # Gothic stone arch haunches between viaduct piers
        _poly(tw, [(ax + 14, 138), (ax + 24, 138), (ax + 14, 152)], far_st)
        _poly(tw, [(ax + 48, 138), (ax + 38, 138), (ax + 48, 152)], far_st)

    # Distant Gothic Cathedral Spires & Battlemented Keeps (varied medieval silhouettes!)
    cathedrals = [(22, 42, 34, True), (126, 56, 42, False), (232, 28, 48, True), (346, 50, 38, False), (426, 44, 34, True)]
    for tx, ty, w, has_spire in cathedrals:
        tw.rect(tx, ty, w, 134 - ty, far_st)
        tw.rect(tx, ty, 5, 134 - ty, far_hi)
        tw.rect(tx + w - 6, ty, 6, 134 - ty, far_dk)
        if has_spire:
            # Steep gothic needle spire + iron finial cross!
            _poly(tw, [(tx - 3, ty + 2), (tx + w // 2, ty - 28), (tx + w + 3, ty + 2)], far_roof)
            _poly(tw, [(tx - 3, ty + 2), (tx + w // 2, ty - 28), (tx + w // 2 - 4, ty + 2)], rgb(118, 62, 74, 225))
            tw.line(tx + w // 2, ty - 34, tx + w // 2, ty - 26, far_dk)
            tw.line(tx + w // 2 - 2, ty - 31, tx + w // 2 + 2, ty - 31, far_dk)
            # Glowing stained-glass rose window on central cathedral!
            if w >= 46:
                tw.circle(tx + w // 2, ty + 18, 7, far_dk)
                tw.circle(tx + w // 2, ty + 18, 5, rgb(248, 194, 98, 210))
                tw.circle(tx + w // 2, ty + 18, 2, rgb(186, 108, 236, 215))
            _draw_lancet_window(tw, tx + w // 2 - 3, ty + 32, 6, 14, far_win, far_dk)
        else:
            # Battlemented medieval castle watchtower!
            _draw_battlements(tw, tx, ty, w, far_st, far_hi, far_dk)
            _draw_lancet_window(tw, tx + w // 2 - 3, ty + 14, 6, 12, far_win, far_dk)

    # B) Closer Medieval Half-Timbered (Fachwerk) Living Quarter Houses & Stone Gatehouses!
    st_m = rgb(58, 56, 72)
    st_hi = rgb(92, 88, 106)
    st_dk = rgb(32, 30, 44)
    plaster = rgb(196, 178, 146)
    plaster_sh = rgb(156, 138, 112)
    timber = rgb(62, 40, 28)
    timber_hi = rgb(94, 64, 42)
    roof_r = rgb(128, 46, 44)
    roof_hi = rgb(164, 68, 56)
    roof_dk = rgb(78, 28, 32)
    win_glow = rgb(255, 214, 112)
    moss = rgb(62, 98, 64)

    houses = [
        (42, 94, 58, "fachwerk"),
        (178, 78, 52, "watchtower"),
        (308, 90, 64, "fachwerk"),
    ]
    for hx, hy, hw, kind in houses:
        # Heavy battered stone foundation descending into the chasm with gothic masonry joints!
        tw.rect(hx, hy + 26, hw, 200 - (hy + 26), st_m)
        tw.rect(hx, hy + 26, 7, 200 - (hy + 26), st_hi)
        tw.rect(hx + hw - 8, hy + 26, 8, 200 - (hy + 26), st_dk)
        for sy in range(hy + 34, 185, 10):
            tw.line(hx, sy, hx + hw - 1, sy, st_dk)
            tw.line(hx + 1, sy + 1, hx + hw - 9, sy + 1, st_hi)
        # Mossy vines clinging to medieval stone base
        for mx in range(hx + 4, hx + hw - 6, 11):
            tw.rect(mx, hy + 27, 4, rng.randint(4, 10), moss)

        if kind == "fachwerk":
            # Overhanging medieval half-timbered upper story supported by carved wooden corbels!
            ox, ow, oh = hx - 6, hw + 12, 32
            for cx in range(hx + 2, hx + hw - 4, 12):
                _poly(tw, [(cx, hy + 26), (cx + 5, hy + 26), (cx, hy + 33)], timber)
            tw.rect(ox, hy - 4, ow, oh, plaster)
            tw.rect(ox + ow - 10, hy - 4, 10, oh, plaster_sh)
            # Authentic dark-oak medieval fachwerk cross-bracing beams!
            tw.box(ox, hy - 4, ow, oh, timber)
            tw.rect(ox, hy - 4, ow, 3, timber)
            tw.rect(ox, hy + oh - 7, ow, 3, timber)
            tw.line(ox + ow // 2, hy - 4, ox + ow // 2, hy + oh - 5, timber)
            tw.line(ox + 2, hy - 3, ox + 14, hy + oh - 7, timber)
            tw.line(ox + ow - 3, hy - 3, ox + ow - 15, hy + oh - 7, timber)
            tw.line(ox + ow // 2, hy + 10, ox + ow // 2 - 10, hy + oh - 7, timber)
            tw.line(ox + ow // 2, hy + 10, ox + ow // 2 + 10, hy + oh - 7, timber)

            # Steep medieval pitched terracotta shingle roof + stone chimney!
            tw.rect(ox + ow - 18, hy - 26, 8, 18, st_m)
            tw.rect(ox + ow - 19, hy - 27, 10, 3, st_hi)
            _poly(tw, [(ox - 7, hy - 2), (ox + ow // 2, hy - 32), (ox + ow + 7, hy - 2)], roof_r)
            _poly(tw, [(ox - 7, hy - 2), (ox + ow // 2, hy - 32), (ox + ow // 2 - 6, hy - 2)], roof_hi)
            _poly(tw, [(ox + ow // 2 + 4, hy - 28), (ox + ow + 7, hy - 2), (ox + ow - 2, hy - 2)], roof_dk)
            # Roof shingle texture lines & timber gable trim
            for ry in range(hy - 22, hy - 4, 5):
                span = int((ry - (hy - 32)) * (ow * 0.56) / 30.0)
                tw.line(ox + ow // 2 - span, ry, ox + ow // 2 + span, ry, roof_dk)
            tw.line(ox - 7, hy - 2, ox + ow // 2, hy - 32, timber)
            tw.line(ox + ow // 2, hy - 32, ox + ow + 7, hy - 2, timber)
            tw.line(ox - 6, hy - 1, ox + ow // 2, hy - 31, timber_hi)

            # Warm candlelit gothic arched windows + wooden shutters!
            _draw_lancet_window(tw, ox + 12, hy + 4, 9, 14, win_glow, timber)
            _draw_lancet_window(tw, ox + ow - 21, hy + 4, 9, 14, win_glow, timber)
            # Small arched attic dormer window in gable
            _draw_lancet_window(tw, ox + ow // 2 - 3, hy - 18, 6, 9, win_glow, timber)
        else:
            # Tall Medieval Dark-Fantasy Bell/Watchtower with battlements, pointed belfry & warm lantern arch!
            tw.rect(hx, hy - 14, hw, 42, st_m)
            tw.rect(hx, hy - 14, 7, 42, st_hi)
            tw.rect(hx + hw - 8, hy - 14, 8, 42, st_dk)
            _draw_battlements(tw, hx - 2, hy - 14, hw + 4, st_m, st_hi, st_dk)
            # Pointed medieval slate-crimson witch-hat turret roof!
            _poly(tw, [(hx + 3, hy - 18), (hx + hw // 2, hy - 54), (hx + hw - 3, hy - 18)], roof_r)
            _poly(tw, [(hx + 3, hy - 18), (hx + hw // 2, hy - 54), (hx + hw // 2 - 4, hy - 18)], roof_hi)
            tw.line(hx + hw // 2, hy - 62, hx + hw // 2, hy - 52, st_dk)
            tw.line(hx + hw // 2 - 3, hy - 58, hx + hw // 2 + 3, hy - 58, st_dk)
            # Tall gothic belfry lancet window glowing with warm amber lantern light!
            _draw_lancet_window(tw, hx + hw // 2 - 6, hy - 4, 12, 22, win_glow, st_dk)
            # Lower arrow-slit windows
            tw.rect(hx + 12, hy + 40, 3, 12, st_dk)
            tw.rect(hx + hw - 15, hy + 40, 3, 12, st_dk)

    # Swirling violet-amber twilight abyss mist rising smoothly from the chasm below!
    for y in range(140, 200):
        k = (y - 140) / 60.0
        a = int(195 * (k ** 1.15))
        r = int(42 - 16 * k)
        g = int(34 - 12 * k)
        b = int(58 - 14 * k)
        tw.rect(0, y, 480, 1, rgb(r, g, b, a))
    tw.save_png(tiles_dir / "quarter_towers.png")

    # 3. Hand-Hewn Medieval Castle Flagstone & Mossy Masonry Platform Tile (32x32)
    tile = canvas_cls(32, 32, rgb(76, 70, 82))
    # Sunlit warm carved sandstone walkway cornice along top edge!
    tile.rect(0, 0, 32, 5, rgb(146, 134, 118))
    tile.line(0, 0, 31, 0, rgb(206, 192, 162))  # warm golden-light rim!
    tile.line(0, 1, 31, 1, rgb(174, 160, 138))
    tile.line(0, 5, 31, 5, rgb(34, 30, 44))
    # Carved gothic dentil stone teeth right below cornice
    for dx in range(0, 32, 6):
        tile.rect(dx, 5, 4, 3, rgb(104, 96, 108))
        tile.px(dx, 5, rgb(156, 146, 134))
        tile.px(dx + 4, 5, rgb(32, 28, 42))
        tile.px(dx + 4, 6, rgb(32, 28, 42))

    # Irregular weathered medieval dressed stone ashlar blocks (warm stone + cool gothic slate mix)
    blocks = [
        (0, 9, 14, 10, rgb(92, 86, 98)),
        (14, 9, 18, 10, rgb(74, 70, 86)),
        (0, 19, 9, 13, rgb(68, 64, 78)),
        (9, 19, 15, 13, rgb(88, 82, 92)),
        (24, 19, 8, 13, rgb(72, 68, 84)),
    ]
    for bx, by, bw, bh, col in blocks:
        tile.rect(bx, by, bw, bh, col)
        tile.line(bx, by, bx + bw - 1, by, rgb(min(255, col[0] + 28), min(255, col[1] + 24), min(255, col[2] + 20)))
        tile.line(bx, by, bx, by + bh - 1, rgb(min(255, col[0] + 18), min(255, col[1] + 16), min(255, col[2] + 14)))
        tile.line(bx, by + bh - 1, bx + bw - 1, by + bh - 1, rgb(34, 30, 44))
        tile.line(bx + bw - 1, by, bx + bw - 1, by + bh - 1, rgb(34, 30, 44))
    # Subtle medieval moss tufts & weathered stone chips
    for mx, my in ((4, 5), (5, 6), (22, 4), (23, 5), (14, 19), (15, 20)):
        tile.px(mx, my, rgb(78, 118, 72))
    for _ in range(12):
        tile.px(rng.randint(1, 30), rng.randint(10, 30), rgb(46, 42, 58))
    tile.save_png(tiles_dir / "quarter_stone.png")

    # 4. Golden Gate Key (16x16, sparkling!)
    k = canvas_cls(16, 16)
    gold = rgb(246, 202, 64)
    gold_hi = rgb(255, 246, 174)
    gold_d = rgb(164, 118, 32)
    k.circle(5, 8, 3, gold, fill=False)
    k.px(4, 6, gold_hi)
    k.rect(8, 7, 7, 2, gold)
    k.rect(11, 9, 2, 3, gold_d)
    k.rect(14, 9, 2, 2, gold)
    k.outline(OUTLINE)
    k.save_png(tiles_dir / "golden_key.png")
