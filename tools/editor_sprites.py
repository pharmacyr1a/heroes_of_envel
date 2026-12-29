"""Level 12 (Level editor) 16-bit pixel-art assets:
- GlitchStalkerBoss (96x112 strips: stalker_body.png, stalker_attack.png) faithful to the user's photo:
  gaunt lanky dark-navy puppet body with frayed sleeves & dangling claws, fiery swept orange-red hair,
  bright glowing neon-magenta rectangular visor screen, floating crimson-magenta rune cube atop head!
  (Its 4 arching black mechanical tentacles with glowing stepped red circuits are rendered dynamically!)
- Petrifying Eye Bullet (proj_petrify.png 16x10 2-frame strip).
- Cosmic Level Editor Room (editor_sky.png 480x270, editor_floor.png 32x24, editor_console.png 84x74)
  in the exact surreal cosmic glitch style of Level 10 (Unknown location) + holographic editor gizmos!
"""

from __future__ import annotations

import math
import random
from pathlib import Path
from typing import Callable, List, Tuple

Color = Tuple[int, int, int, int]
OUTLINE: Color = (14, 10, 22, 255)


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


def build_editor_assets(canvas_cls: Callable, pack_strip: Callable, sprites_dir: Path, tiles_dir: Path) -> None:
    # ------------------------------------------------------------------
    # 1. GLITCH STALKER BOSS (96x112 strips: idle/hover & eye-charge/attack) — faithful to photo!
    # ------------------------------------------------------------------
    navy = rgb(24, 24, 44)
    navy_hi = rgb(40, 42, 68)
    limb_dk = rgb(18, 22, 22)
    cuff_g = rgb(104, 118, 72)  # frayed olive-grey sleeve ends from photo
    hair_dk = rgb(166, 46, 22)
    hair_mid = rgb(224, 86, 30)
    hair_hi = rgb(248, 152, 46)
    visor_r = rgb(252, 24, 108)
    visor_hi = rgb(255, 112, 186)
    cube_dk = rgb(62, 16, 34)
    cube_r = rgb(248, 52, 74)
    cube_m = rgb(232, 48, 226)
    wire_c = rgb(118, 128, 146)

    def _draw_stalker(frame_i: int, charging: bool) -> object:
        c = canvas_cls(96, 112)
        bob = (0, -2, -1, 1)[frame_i % 4]
        sway = (-1, 0, 1, 0)[frame_i % 4]

        # 1. Floating Corrupted Crimson-Magenta Rune Cube atop head/neck (iconic from photo!)
        cx_c = 54 + sway
        cy_c = 12 + bob
        _poly(c, [(cx_c - 10, cy_c - 6), (cx_c + 8, cy_c - 10), (cx_c + 12, cy_c + 6), (cx_c - 6, cy_c + 10)], cube_dk)
        c.line(cx_c - 10, cy_c - 6, cx_c + 8, cy_c - 10, cube_r)
        c.line(cx_c + 8, cy_c - 10, cx_c + 12, cy_c + 6, cube_m)
        c.line(cx_c + 12, cy_c + 6, cx_c - 6, cy_c + 10, cube_m)
        c.line(cx_c - 6, cy_c + 10, cx_c - 10, cy_c - 6, cube_r)
        # Glowing arcane crimson circle sigil inside the cube!
        c.circle(cx_c + 1, cy_c, 5, cube_r)
        c.circle(cx_c + 1, cy_c, 3, cube_dk)
        c.line(cx_c - 4, cy_c, cx_c + 6, cy_c, cube_r)
        c.line(cx_c + 1, cy_c - 5, cx_c + 1, cy_c + 5, cube_r)
        c.circle(cx_c + 5, cy_c + 7, 2, cube_m)

        # 2. Long gaunt lanky dark-navy puppet legs dangling eerily!
        _limb(c, 42 + sway, 46 + bob, 37, 102, navy, 4)
        _limb(c, 52 + sway, 46 + bob, 55, 102, navy, 4)
        _limb(c, 43 + sway, 48 + bob, 38, 98, navy_hi, 1)
        _limb(c, 53 + sway, 48 + bob, 56, 98, navy_hi, 1)
        # Torn boot cuffs at bottom
        c.rect(34, 101, 6, 7, rgb(22, 46, 48))
        c.rect(52, 101, 6, 7, rgb(22, 46, 48))

        # 3. Slim hunched torso + dangling thin wires wrapped around the body
        _poly(c, [(37 + sway, 34 + bob), (57 + sway, 34 + bob), (54 + sway, 54 + bob), (40 + sway, 54 + bob)], navy)
        c.line(39 + sway, 44 + bob, 56 + sway, 52 + bob, wire_c)
        c.line(55 + sway, 38 + bob, 38 + sway, 49 + bob, wire_c)

        # 4. Very long gaunt arms hanging down with frayed sleeves & creepy long clawed fingers!
        l_arm_x = 26 + sway - (3 if charging else 0)
        r_arm_x = 64 + sway + (3 if charging else 0)
        _limb(c, 38 + sway, 36 + bob, l_arm_x, 68 + bob, navy, 3)
        c.rect(l_arm_x - 2, 66 + bob, 5, 4, cuff_g)
        _limb(c, l_arm_x, 70 + bob, l_arm_x - 2, 94 + bob, limb_dk, 2)
        # Subtle round watch/button on left wrist like in photo!
        c.circle(l_arm_x - 2, 86 + bob, 2, rgb(174, 128, 76))
        # Spindly puppet fingers
        for fx in (-3, 0, 3):
            c.line(l_arm_x - 2, 94 + bob, l_arm_x - 2 + fx, 104 + bob, limb_dk)

        _limb(c, 56 + sway, 36 + bob, r_arm_x, 68 + bob, navy, 3)
        c.rect(r_arm_x - 2, 66 + bob, 5, 4, cuff_g)
        _limb(c, r_arm_x, 70 + bob, r_arm_x + 1, 94 + bob, limb_dk, 2)
        for fx in (-3, 0, 3):
            c.line(r_arm_x + 1, 94 + bob, r_arm_x + 1 + fx, 104 + bob, limb_dk)

        # 5. Hunched dark head with BRIGHT NEON-MAGENTA/PINK VISOR SCREEN!
        hx, hy = 46 + sway, 35 + bob
        c.ellipse(hx, hy + 2, 14, 12, rgb(28, 34, 30))
        # Glowing rectangular neon-pink visor tilted slightly downward!
        v_pts = [(hx - 11, hy - 3), (hx + 10, hy - 5), (hx + 8, hy + 8), (hx - 13, hy + 5)]
        _poly(c, v_pts, visor_r)
        _poly(c, [(hx - 8, hy - 1), (hx + 7, hy - 3), (hx + 5, hy + 5), (hx - 9, hy + 3)], visor_hi if charging else rgb(255, 58, 138))
        if charging:
            # Blazing bright petrifying eye-charge flare across the visor!
            c.circle(hx - 2, hy + 1, 5, rgb(255, 224, 246))
            c.line(hx - 14, hy + 1, hx + 12, hy + 1, rgb(255, 186, 236))

        # 6. Dramatic Swept Fiery Orange-Red Hair Tuft crowning the head (signature silhouette from photo!)
        _poly(c, [(hx - 18, hy - 4), (hx - 14, hy - 17), (hx + 2, hy - 21), (hx + 16, hy - 12), (hx + 13, hy - 3), (hx - 4, hy - 6)], hair_dk)
        _poly(c, [(hx - 15, hy - 5), (hx - 10, hy - 16), (hx + 3, hy - 19), (hx + 14, hy - 11), (hx + 6, hy - 5)], hair_mid)
        # Sweeping foreground orange-gold lock curving down over the left side of the visor!
        _poly(c, [(hx - 8, hy - 14), (hx - 19, hy - 2), (hx - 18, hy + 12), (hx - 12, hy + 17), (hx - 10, hy + 5), (hx - 2, hy - 6)], hair_mid)
        _poly(c, [(hx - 7, hy - 12), (hx - 15, hy - 1), (hx - 14, hy + 10), (hx - 11, hy + 14), (hx - 9, hy + 3)], hair_hi)
        # Top spiky highlights
        c.line(hx - 6, hy - 17, hx + 8, hy - 15, hair_hi)
        c.line(hx + 2, hy - 18, hx + 13, hy - 11, hair_hi)

        c.outline(OUTLINE)
        return c

    pack_strip([_draw_stalker(i, False) for i in range(4)], sprites_dir / "stalker_body.png")
    pack_strip([_draw_stalker(i, True) for i in range(4)], sprites_dir / "stalker_attack.png")

    # 2. Petrifying Eye Bullet (16x10 2-frame glowing neon-pink/crimson bolt!)
    pb_frames = []
    for i in range(2):
        c = canvas_cls(16, 10)
        c.ellipse(9, 5, 6, 4, rgb(252, 28, 128))
        c.ellipse(10, 5, 4, 2, rgb(255, 196, 238))
        c.line(1, 5, 7, 5, rgb(255, 68, 168))
        if i == 1:
            c.px(3, 3, rgb(255, 224, 248))
            c.px(3, 7, rgb(255, 224, 248))
        pb_frames.append(c)
    pack_strip(pb_frames, sprites_dir / "proj_petrify.png")

    # ------------------------------------------------------------------
    # 3. LEVEL EDITOR COSMIC ROOM (Level-10 cosmic void style + holographic blueprint grid & console!)
    # ------------------------------------------------------------------
    esky = canvas_cls(480, 270)
    for y in range(270):
        t = y / 270.0
        r = int(10 + 18 * math.sin(t * math.pi))
        g = int(8 + 14 * (1.0 - t))
        b = int(26 + 34 * (1.0 - abs(t - 0.5)))
        esky.rect(0, y, 480, 1, rgb(r, g, b))
    esky.ellipse(140, 88, 126, 44, rgb(92, 24, 134, 52))
    esky.ellipse(345, 146, 134, 48, rgb(24, 96, 146, 52))
    # Crisp glowing cosmic editor blueprint grid!
    for gx in range(0, 480, 32):
        esky.line(gx, 0, gx, 270, rgb(62, 134, 188, 42))
    for gy in range(0, 270, 32):
        esky.line(0, gy, 480, gy, rgb(124, 62, 168, 38))
    # Subtle starfield + floating holographic editor wireframe windows in the background
    rng = random.Random(1200)
    for _ in range(85):
        esky.px(rng.randint(2, 477), rng.randint(2, 266), rng.choice((rgb(235, 245, 255), rgb(96, 246, 255), rgb(252, 92, 218))))
    for wx, wy, ww, wh in ((34, 34, 72, 44), (362, 28, 86, 52)):
        esky.rect(wx, wy, ww, wh, rgb(18, 22, 46, 140))
        esky.box(wx, wy, ww, wh, rgb(76, 236, 255, 160))
        esky.rect(wx, wy, ww, 8, rgb(52, 124, 178, 160))
        esky.line(wx + 8, wy + 18, wx + ww - 10, wy + 18, rgb(255, 92, 212, 160))
        esky.line(wx + 8, wy + 28, wx + ww - 22, wy + 28, rgb(96, 246, 255, 160))
    esky.save_png(tiles_dir / "editor_sky.png")

    # Cosmic Editor Grid Floor Tile (32x24)
    ef = canvas_cls(32, 24)
    ef.rect(0, 0, 32, 24, rgb(20, 16, 38))
    ef.rect(0, 0, 32, 3, rgb(76, 242, 255))
    ef.rect(10, 0, 12, 2, rgb(255, 86, 206))
    ef.box(0, 3, 32, 21, rgb(54, 82, 138))
    ef.line(16, 3, 16, 24, rgb(42, 62, 108))
    ef.line(0, 13, 32, 13, rgb(42, 62, 108))
    ef.save_png(tiles_dir / "editor_floor.png")

    # Holographic Level Editor Terminal Console (84x74)
    ec = canvas_cls(84, 74)
    # Sleek obsidian pedestal & glowing neon desk
    _poly(ec, [(22, 73), (28, 46), (56, 46), (62, 73)], rgb(26, 22, 46))
    ec.rect(12, 40, 60, 8, rgb(38, 32, 68))
    ec.rect(14, 40, 56, 2, rgb(86, 246, 255))
    # Giant floating holographic Level Editor viewport screen hovering above the console!
    ec.rect(6, 4, 72, 32, rgb(18, 28, 56, 215))
    ec.box(6, 4, 72, 32, rgb(96, 248, 255))
    # Mini wireframe level & 3D transform gizmo arrows inside the hologram!
    ec.line(10, 28, 74, 28, rgb(255, 86, 206))
    ec.rect(18, 20, 14, 8, rgb(76, 242, 255))
    ec.rect(44, 15, 16, 13, rgb(255, 214, 72))
    # X/Y/Z axis gizmo icon (red/green/blue arrows)
    ec.line(42, 20, 42, 10, rgb(96, 255, 142))
    ec.line(42, 20, 54, 20, rgb(255, 76, 92))
    ec.line(42, 20, 36, 25, rgb(86, 196, 255))
    ec.outline(OUTLINE)
    ec.save_png(tiles_dir / "editor_console.png")
