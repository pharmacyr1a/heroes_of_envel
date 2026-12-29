"""Level 10 (Unknown location) pixel-art assets:
- Cosmic Out-of-Bounds Void backdrop (void_sky.png 480x270) with nebulae, stars, and wireframe horizon.
- Fractured Cosmic Obsidian/Glitch Platform tile (void_platform.png 32x24).
- Surreal floating cosmic props (void_piano.png, void_cube.png, void_weapon.png, void_rock.png).
- Chupacabra (48x48 strips: chupa_idle.png, chupa_run.png, chupa_apologize.png + chupa_portrait.png 48x48)
  faithful to the user's reference photo: crimson-red & white swirled tribal fur, navy face mask,
  4 sharp fangs, glowing crimson-orange eyes, golden headband with cracked yellow lens, pointed ears
  with cyan ear-ring, glowing neon-emerald chest gem, navy belted wrist cuff, and bushy striped tail!
"""

from __future__ import annotations

import math
import random
from pathlib import Path
from typing import Callable, List, Tuple

Color = Tuple[int, int, int, int]
OUTLINE: Color = (14, 10, 24, 255)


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


def build_void_assets(canvas_cls: Callable, pack_strip: Callable, sprites_dir: Path, tiles_dir: Path) -> None:
    # 1. Cosmic Glitch-Space Sky (480x270)
    sky = canvas_cls(480, 270)
    for y in range(270):
        t = y / 270.0
        r = int(8 + 20 * math.sin(t * math.pi))
        g = int(6 + 12 * (1.0 - t))
        b = int(22 + 34 * (1.0 - abs(t - 0.45)))
        sky.rect(0, y, 480, 1, rgb(r, g, b))
    # Swirling cosmic magenta & cyan nebula clouds
    sky.ellipse(125, 86, 110, 42, rgb(86, 22, 118, 48))
    sky.ellipse(340, 148, 128, 48, rgb(22, 92, 134, 46))
    sky.ellipse(240, 210, 150, 38, rgb(124, 24, 96, 38))
    # Subtle surreal wireframe horizon grid lines floating in cosmic space
    for gx in range(0, 480, 48):
        sky.line(gx, 0, gx, 270, rgb(52, 92, 136, 26))
    for gy in range(0, 270, 36):
        sky.line(0, gy, 480, gy, rgb(92, 46, 128, 24))
    # Crisp starfield + distant glowing glitch squares
    rng = random.Random(1010)
    for _ in range(95):
        sx, sy = rng.randint(2, 477), rng.randint(2, 266)
        sc = rng.choice((rgb(235, 242, 255), rgb(118, 244, 255), rgb(246, 138, 232), rgb(255, 224, 118)))
        sky.px(sx, sy, sc)
        if rng.random() < 0.22:
            sky.px(sx + 1, sy, sc)
    sky.save_png(tiles_dir / "void_sky.png")

    # 2. Wild Fractured Cosmic Obsidian & Neon-Glitch Platform Tile (32x24)
    plat = canvas_cls(32, 24)
    plat.rect(0, 2, 32, 22, rgb(24, 18, 40))
    plat.rect(0, 2, 32, 5, rgb(44, 30, 74))
    plat.rect(0, 0, 32, 3, rgb(148, 62, 236))
    plat.rect(2, 0, 10, 2, rgb(96, 246, 255))
    plat.rect(18, 0, 8, 2, rgb(246, 108, 226))
    # Jagged cosmic crystal fractures across the rock face
    plat.line(5, 7, 11, 14, rgb(86, 236, 255))
    plat.line(11, 14, 9, 21, rgb(186, 76, 246))
    plat.line(22, 6, 26, 13, rgb(246, 98, 212))
    plat.line(26, 13, 21, 19, rgb(86, 236, 255))
    plat.rect(14, 10, 4, 4, rgb(36, 26, 58))
    plat.box(14, 10, 4, 4, rgb(112, 232, 255))
    plat.save_png(tiles_dir / "void_platform.png")

    # 3. Surreal Floating Cosmic Props (Grand Piano, Glowing Wireframe Cube, Floating Sword, Cosmic Rock)
    # 3a. Grand Piano (36x28)
    piano = canvas_cls(36, 28)
    _poly(piano, [(4, 14), (16, 4), (32, 8), (30, 18), (18, 20), (6, 20)], rgb(22, 18, 32))
    _poly(piano, [(6, 13), (17, 5), (30, 9), (18, 15)], rgb(46, 38, 66))
    # Open piano lid & crimson inner harp
    _poly(piano, [(15, 5), (27, 2), (31, 8), (18, 9)], rgb(34, 26, 50))
    piano.line(18, 7, 28, 7, rgb(226, 176, 72))
    # Iconic black & white piano keyboard strip!
    piano.rect(6, 16, 16, 4, rgb(242, 244, 252))
    for kx in range(7, 21, 3):
        piano.rect(kx, 16, 2, 2, rgb(18, 16, 26))
    # Three spindly legs floating in zero-G
    piano.line(8, 20, 6, 26, rgb(32, 24, 44))
    piano.line(20, 20, 21, 26, rgb(32, 24, 44))
    piano.line(28, 18, 30, 25, rgb(32, 24, 44))
    piano.outline(rgb(112, 238, 255, 190))
    piano.save_png(sprites_dir / "void_piano.png")

    # 3b. Floating Glowing Cosmic Cube (26x26)
    cube = canvas_cls(26, 26)
    _poly(cube, [(13, 2), (24, 8), (13, 14), (2, 8)], rgb(62, 224, 248, 150))
    _poly(cube, [(2, 8), (13, 14), (13, 24), (2, 18)], rgb(138, 48, 222, 175))
    _poly(cube, [(13, 14), (24, 8), (24, 18), (13, 24)], rgb(52, 92, 206, 175))
    cube.line(13, 2, 24, 8, rgb(186, 252, 255))
    cube.line(24, 8, 13, 14, rgb(186, 252, 255))
    cube.line(13, 14, 2, 8, rgb(186, 252, 255))
    cube.line(2, 8, 13, 2, rgb(186, 252, 255))
    cube.line(13, 14, 13, 24, rgb(236, 176, 255))
    cube.line(2, 8, 2, 18, rgb(236, 176, 255))
    cube.line(24, 8, 24, 18, rgb(236, 176, 255))
    cube.line(2, 18, 13, 24, rgb(186, 252, 255))
    cube.line(24, 18, 13, 24, rgb(186, 252, 255))
    cube.save_png(sprites_dir / "void_cube.png")

    # 3c. Floating Oversized Glitch Weapon / Greatsword (30x14)
    wpn = canvas_cls(30, 14)
    _poly(wpn, [(8, 5), (26, 4), (29, 7), (26, 10), (8, 9)], rgb(184, 212, 236))
    wpn.line(9, 7, 27, 7, rgb(255, 252, 244))
    wpn.rect(6, 2, 3, 10, rgb(236, 178, 62))
    wpn.rect(1, 5, 5, 4, rgb(128, 36, 54))
    wpn.px(7, 7, rgb(92, 248, 224))
    wpn.outline(OUTLINE)
    wpn.save_png(sprites_dir / "void_weapon.png")

    # 3d. Floating Cosmic Rock (24x20)
    rock = canvas_cls(24, 20)
    _poly(rock, [(5, 3), (15, 2), (22, 8), (19, 17), (8, 18), (2, 11)], rgb(46, 38, 68))
    _poly(rock, [(6, 4), (15, 3), (18, 8), (8, 9)], rgb(76, 62, 108))
    rock.line(7, 11, 16, 14, rgb(238, 112, 232))
    rock.outline(OUTLINE)
    rock.save_png(sprites_dir / "void_rock.png")

    # 4. CHUPACABRA (48x48 strips: idle, run, apologize + 48x48 portrait) — faithful to attached photo!
    fur_r = rgb(146, 26, 44)
    fur_hi = rgb(192, 44, 62)
    fur_w = rgb(232, 228, 224)
    mask_n = rgb(30, 44, 78)
    eye_r = rgb(252, 62, 54)
    eye_hi = rgb(255, 198, 152)
    band_g = rgb(208, 134, 42)
    lens_y = rgb(248, 214, 64)
    gem_g = rgb(52, 246, 134)
    ear_c = rgb(62, 242, 214)

    def draw_chupa(pose: str, idx: int) -> object:
        # Drawn facing RIGHT (sprite loader mirrors cleanly!)
        c = canvas_cls(48, 48)
        bob = (idx % 2) if pose == "run" else (1 if idx == 1 else 0)
        lean = 3 if pose == "run" else (-2 if pose == "apologize" else 0)
        cx = 23 + lean
        hy = 16 + bob

        # 1. Bushy crimson-and-white jagged striped raccoon/fox tail behind!
        t_wag = int(math.sin(idx * 1.6) * 3)
        _poly(c, [(cx - 6, 32 + bob), (cx - 19, 27 + t_wag), (cx - 17, 36 + t_wag), (cx - 6, 37 + bob)], fur_r)
        _poly(c, [(cx - 12, 29 + t_wag), (cx - 16, 28 + t_wag), (cx - 15, 35 + t_wag), (cx - 11, 35 + t_wag)], fur_w)
        c.px(cx - 18, 30 + t_wag, fur_w)

        # 2. Compact hunched crimson body + bright glowing NEON-EMERALD chest gem!
        _poly(c, [(cx - 6, 25 + bob), (cx + 6, 25 + bob), (cx + 5, 37 + bob), (cx - 5, 37 + bob)], fur_r)
        c.rect(cx - 1, 27 + bob, 5, 4, gem_g)
        c.px(cx + 1, 28 + bob, rgb(216, 255, 228))

        # 3. Agile dark-navy legs (pumping fast in run pose!)
        stride = int(math.sin(idx * math.pi * 0.5) * 6) if pose == "run" else 0
        _limb(c, cx - 3, 37 + bob, cx - 5 - stride, 44, mask_n, 2)
        _limb(c, cx + 3, 37 + bob, cx + 5 + stride, 44, mask_n, 2)

        # 4. Arms (front arm has navy belted wrist cuff; hands raised up pleadingly in apologize pose!)
        if pose == "apologize":
            _limb(c, cx - 5, 27 + bob, cx - 10, 19 + bob, fur_r, 2)
            _limb(c, cx + 5, 27 + bob, cx + 11, 18 + bob, fur_r, 2)
            c.rect(cx + 8, 20 + bob, 4, 3, mask_n)
            c.px(cx + 9, 21 + bob, band_g)
            c.circle(cx - 10, 18 + bob, 2, mask_n)
            c.circle(cx + 11, 17 + bob, 2, mask_n)
        else:
            arm_sw = -stride // 2
            _limb(c, cx - 5, 27 + bob, cx - 9 + arm_sw, 36 + bob, fur_r, 2)
            c.circle(cx - 9 + arm_sw, 37 + bob, 2, mask_n)
            _limb(c, cx + 5, 27 + bob, cx + 10 - arm_sw, 35 + bob, fur_r, 2)
            c.rect(cx + 7 - arm_sw, 32 + bob, 4, 3, mask_n)
            c.px(cx + 8 - arm_sw, 33 + bob, band_g)
            c.circle(cx + 10 - arm_sw, 36 + bob, 2, mask_n)

        # 5. Expressive wide triangular fox/chupacabra head with red-white swirls, navy mask, crimson eyes & headband lens!
        # Pointed ears (back ear has tiny glowing cyan ear-ring!)
        _poly(c, [(cx - 7, hy - 2), (cx - 15, hy - 8), (cx - 6, hy + 3)], fur_r)
        c.circle(cx - 11, hy - 5, 1, ear_c)
        _poly(c, [(cx + 5, hy - 3), (cx + 14, hy - 7), (cx + 7, hy + 2)], fur_r)
        # Hair crest tuft
        _poly(c, [(cx - 2, hy - 8), (cx + 2, hy - 13), (cx + 4, hy - 7)], fur_hi)
        # Wide angular head base
        _poly(c, [(cx - 9, hy - 2), (cx - 5, hy - 8), (cx + 6, hy - 8), (cx + 10, hy - 1), (cx + 8, hy + 7), (cx + 1, hy + 10), (cx - 7, hy + 6)], fur_r)
        # White forehead swirl markings!
        c.line(cx - 3, hy - 6, cx + 1, hy - 3, fur_w)
        c.line(cx + 3, hy - 6, cx + 2, hy - 2, fur_w)
        # Navy cheek mask + white jaw/snout!
        _poly(c, [(cx - 8, hy - 1), (cx + 9, hy - 1), (cx + 8, hy + 5), (cx - 6, hy + 5)], mask_n)
        _poly(c, [(cx - 5, hy + 4), (cx + 7, hy + 4), (cx + 2, hy + 9)], fur_w)
        # Grinning/pleading mouth with sharp little fangs
        c.line(cx - 2, hy + 6, cx + 6, hy + 6, rgb(56, 22, 34))
        c.px(cx, hy + 6, fur_w)
        c.px(cx + 3, hy + 6, fur_w)
        # Glowing fiery crimson-orange eyes + pale expressive brows!
        c.rect(cx - 4, hy - 3, 4, 1, fur_w)
        c.rect(cx + 3, hy - 3, 4, 1, fur_w)
        c.rect(cx - 3, hy - 1, 3, 3, eye_r)
        c.px(cx - 2, hy, eye_hi)
        c.rect(cx + 3, hy - 1, 3, 3, eye_r)
        c.px(cx + 4, hy, eye_hi)
        # Golden headband + cracked yellow monocle lens on forehead!
        c.line(cx - 6, hy - 6, cx + 7, hy - 5, band_g)
        c.circle(cx + 4, hy - 7, 3, band_g)
        c.circle(cx + 4, hy - 7, 2, lens_y)
        c.line(cx + 4, hy - 9, cx + 5, hy - 6, OUTLINE)

        c.outline(OUTLINE)
        return c

    pack_strip([draw_chupa("idle", i) for i in range(4)], sprites_dir / "chupa_idle.png")
    pack_strip([draw_chupa("run", i) for i in range(4)], sprites_dir / "chupa_run.png")
    pack_strip([draw_chupa("apologize", i) for i in range(2)], sprites_dir / "chupa_apologize.png")

    # 5. Chupacabra Dialogue Portrait (48x48) — matching photo!
    cp = canvas_cls(48, 48, rgb(22, 16, 40))
    # Pointed crimson ears + cyan ear-ring
    _poly(cp, [(11, 18), (2, 10), (13, 26)], fur_r)
    cp.circle(8, 15, 2, ear_c)
    _poly(cp, [(37, 18), (46, 12), (35, 26)], fur_r)
    # Head shape
    _poly(cp, [(10, 22), (16, 9), (32, 9), (38, 22), (33, 36), (24, 42), (15, 36)], fur_r)
    # White tribal forehead swirls
    cp.rect(19, 12, 3, 6, fur_w)
    cp.rect(26, 12, 3, 7, fur_w)
    # Navy raccoon mask across eyes & cheeks
    _poly(cp, [(11, 21), (37, 21), (35, 32), (13, 32)], mask_n)
    # White chin/jaw & grinning sharp fangs
    _poly(cp, [(15, 31), (33, 31), (24, 41)], fur_w)
    cp.rect(17, 32, 14, 4, rgb(66, 22, 36))
    for fx in range(18, 30, 3):
        cp.px(fx, 33, fur_w)
        cp.px(fx + 1, 35, fur_w)
    # Thick pale eyebrows + big glowing crimson eyes
    cp.rect(14, 19, 8, 2, fur_w)
    cp.rect(26, 20, 8, 2, fur_w)
    cp.circle(18, 25, 4, eye_r)
    cp.circle(18, 25, 2, rgb(86, 16, 18))
    cp.px(17, 24, eye_hi)
    cp.circle(30, 26, 4, eye_r)
    cp.circle(30, 26, 2, rgb(86, 16, 18))
    cp.px(29, 25, eye_hi)
    # Golden headband + cracked yellow lens on upper right forehead!
    cp.line(18, 10, 35, 16, band_g)
    cp.circle(30, 12, 5, band_g)
    cp.circle(30, 12, 3, lens_y)
    cp.line(30, 9, 31, 14, OUTLINE)
    # Glowing emerald gem peek at neck!
    cp.rect(21, 43, 6, 4, gem_g)
    cp.box(0, 0, 48, 48, rgb(186, 86, 248))
    cp.save_png(sprites_dir / "chupa_portrait.png")
