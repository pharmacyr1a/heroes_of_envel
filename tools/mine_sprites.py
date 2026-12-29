"""Level 16 (Fuel mine) REBUILT high-detail 16-bit pixel-art assets:
- Turquoise Crystal Scorpion boss (112x88 strips: scorpion_idle/attack/beam/spit.png).
- Centipede minions (36x16 strip: centipede_walk.png).
- Underground Miners on generous 44x56 canvases (ZERO clipped heads/helmets!) with idle (2f), walk (4f), AND
  pickaxe-mining (4f) animation strips:
    * Mira (purple skin, huge glowing teal lamp helmet, dark-green puffy pants w/ emerald knee pads)
    * Brom (tall blue giant, teal lamp helmet, white tee, rust-orange patched overalls)
    * Zik (blue skin, spiky neon-lime hair, giant glowing yellow square goggles + side lens, fluffy lime beard, maroon vest)
    * Elder (purple skin, white beard, purple-cap lamp, teal overalls)
    * Typical (blue-teal skin, olive lamp helmet, plum overalls)
- Animated Minecart (48x28, 4 frames w/ spinning spoked wheels & headlamp).
- Crashed / Fueled Morgart Hover-Aircraft (72x40, 3 frames).
- Multi-layer Crystal Mine Shaft backdrops (mine_cave_bg.png, mine_shaft_mid.png), rich Mine Platform stone-and-timber
  tile (mine_platform_tile.png), Underground Miner Village backdrop (mine_village_bg.png), Detailed Miner Cottage
  (mine_hut.png 116x84), and Glowing Turquoise Crystal Ore Vein (mine_crystal_vein.png 80x68).
"""

from __future__ import annotations

import math
import random
from pathlib import Path
from typing import Callable, List, Tuple

Color = Tuple[int, int, int, int]
OUTLINE: Color = (8, 12, 18, 255)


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


def _crystal(c, x: int, y: int, h: int, w: int, hi: Color, mid: Color, dk: Color) -> None:
    _poly(c, [(x - w, y), (x - w // 2, y - h + 4), (x, y - h), (x + w // 2, y - h + 4), (x + w, y)], mid)
    _poly(c, [(x, y), (x, y - h), (x + w // 2, y - h + 4), (x + w, y)], dk)
    _poly(c, [(x - w + 1, y - 1), (x - w // 2, y - h + 6), (x - 1, y - h + 2), (x - 2, y - 3)], hi)


def build_mine_assets(canvas_cls: Callable, pack_strip: Callable, sprites_dir: Path, tiles_dir: Path) -> None:
    teal_dk = rgb(16, 58, 66)
    teal = rgb(30, 112, 118)
    teal_hi = rgb(78, 194, 194)
    belly = rgb(52, 138, 136)
    cyan = rgb(72, 242, 232)
    cyan_hi = rgb(196, 255, 252)
    cyan_dk = rgb(26, 158, 168)
    leg = rgb(18, 24, 30)
    leg_hi = rgb(54, 64, 74)

    # ------------------------------------------------------------------
    # 1. TURQUOISE CRYSTAL SCORPION BOSS (112x88)
    # ------------------------------------------------------------------
    def _scorpion(pose: str, idx: int) -> object:
        c = canvas_cls(112, 88)
        bob = (0, -1, 0, 1)[idx % 4] if pose == "idle" else 0
        ground = 84

        for i, lx in enumerate((34, 44, 54, 64)):
            wob = int(math.sin(idx * 1.6 + i * 1.1) * 2) if pose in ("idle", "attack") else 0
            _limb(c, lx, 58 + bob, lx - 7 + wob, 70, leg, 2)
            _limb(c, lx - 7 + wob, 70, lx - 10 + wob, ground, leg, 2)
            c.px(lx - 10 + wob, ground, leg_hi)
            _limb(c, lx + 2, 60 + bob, lx + 9 - wob, 72, leg_hi, 1)
            _limb(c, lx + 9 - wob, 72, lx + 12 - wob, ground - 1, leg_hi, 1)

        for i, sx in enumerate((28, 38, 48, 58, 68)):
            r = 10 - (1 if i in (0, 4) else 0)
            c.circle(sx, 52 + bob, r, teal_dk)
            c.circle(sx, 51 + bob, r - 1, teal)
            c.circle(sx - 1, 49 + bob, max(2, r - 5), teal_hi)
            c.rect(sx - 4, 58 + bob, 9, 3, belly)
        _crystal(c, 40, 43 + bob, 17, 5, cyan_hi, cyan, cyan_dk)
        _crystal(c, 52, 41 + bob, 22, 6, cyan_hi, cyan, cyan_dk)
        _crystal(c, 63, 43 + bob, 15, 4, cyan_hi, cyan, cyan_dk)
        _crystal(c, 31, 45 + bob, 11, 3, cyan_hi, cyan, cyan_dk)

        tail_pts = [(24, 50 + bob), (14, 42 + bob), (10, 30 + bob), (14, 18 + bob), (24, 10 + bob), (36, 9 + bob)]
        if pose == "beam":
            tail_pts = [(24, 50 + bob), (13, 40 + bob), (8, 27 + bob), (11, 15 + bob), (22, 8 + bob), (38, 8 + bob)]
        for (x0, y0), (x1, y1) in zip(tail_pts, tail_pts[1:]):
            _limb(c, x0, y0, x1, y1, teal_dk, 6)
            _limb(c, x0, y0, x1, y1, teal, 4)
            _limb(c, x0 - 1, y0 - 1, x1 - 1, y1 - 1, teal_hi, 1)
        for (px_, py_) in tail_pts[1:-1]:
            c.circle(px_, py_, 2, cyan_dk)
        sx_t, sy_t = tail_pts[-1]
        _poly(c, [(sx_t, sy_t - 4), (sx_t + 11, sy_t + 1), (sx_t, sy_t + 5)], leg)
        glow = 3 + (2 if (pose == "beam" and idx % 2 == 0) else 0)
        c.circle(sx_t + 9, sy_t + 1, glow, cyan)
        c.circle(sx_t + 9, sy_t + 1, max(1, glow - 2), cyan_hi)
        if pose == "beam":
            for k in range(1, 4):
                c.circle(sx_t + 9 + k * 3, sy_t + 1, 1, cyan_hi)

        hx, hy = 84, 44 + bob
        jaw_open = {"idle": 4, "attack": 3, "beam": 3, "spit": 11}[pose]
        _poly(c, [(hx - 8, hy - 8), (hx + 8, hy - 10), (hx + 24, hy - 3), (hx + 24, hy + 2), (hx + 4, hy + 4), (hx - 8, hy + 8)], teal_dk)
        _poly(c, [(hx - 6, hy - 7), (hx + 8, hy - 9), (hx + 21, hy - 3), (hx + 5, hy + 1), (hx - 6, hy + 5)], teal)
        _poly(c, [(hx - 4, hy - 6), (hx + 6, hy - 8), (hx + 14, hy - 4), (hx - 2, hy - 2)], teal_hi)
        _poly(c, [(hx - 4, hy + 4), (hx + 22, hy + 2 + jaw_open // 3), (hx + 20, hy + 6 + jaw_open), (hx, hy + 9 + jaw_open // 2)], teal_dk)
        c.rect(hx + 1, hy + 3, 20, 1 + jaw_open // 2, rgb(8, 26, 36))
        for tx in range(hx + 3, hx + 21, 4):
            _poly(c, [(tx, hy + 3), (tx + 2, hy + 3), (tx + 1, hy + 6 + jaw_open // 3)], rgb(236, 232, 214))
            _poly(c, [(tx, hy + 4 + jaw_open // 2), (tx + 2, hy + 4 + jaw_open // 2), (tx + 1, hy + 1 + jaw_open // 3)], rgb(214, 210, 190))
        c.rect(hx + 5, hy - 5, 3, 2, cyan_hi)
        c.rect(hx + 11, hy - 4, 3, 2, cyan_hi)
        _crystal(c, hx - 2, hy - 8, 14, 4, cyan_hi, cyan, cyan_dk)
        _crystal(c, hx + 6, hy - 10, 18, 5, cyan_hi, cyan, cyan_dk)
        _crystal(c, hx + 14, hy - 8, 10, 3, cyan_hi, cyan, cyan_dk)
        _poly(c, [(hx - 8, hy - 8), (hx - 4, hy - 16), (hx, hy - 8)], teal_dk)

        if pose == "attack":
            sw = (4, 18, 26, 12)[idx % 4]
            _limb(c, 74, 54, 90 + sw // 3, 56 + sw // 2, leg, 4)
            _limb(c, 90 + sw // 3, 56 + sw // 2, 98, ground - 4 - (sw // 4), leg, 3)
            _poly(c, [(96, ground - 10), (108, ground - 2), (100, ground)], leg)
            _poly(c, [(96, ground - 10), (104, ground - 14), (108, ground - 2)], leg_hi)
        else:
            _limb(c, 74, 54, 90, 62 + bob, leg, 4)
            _limb(c, 90, 62 + bob, 100, 70 + bob, leg, 3)
            _poly(c, [(98, 66 + bob), (110, 72 + bob), (100, 77 + bob)], leg)
            _poly(c, [(98, 66 + bob), (106, 64 + bob), (110, 72 + bob)], leg_hi)

        c.outline(OUTLINE)
        return c

    for pose, n in (("idle", 4), ("attack", 4), ("beam", 4), ("spit", 4)):
        pack_strip([_scorpion(pose, i) for i in range(n)], sprites_dir / f"scorpion_{pose}.png")

    # ------------------------------------------------------------------
    # 2. CENTIPEDE MINIONS (36x16)
    # ------------------------------------------------------------------
    def _centipede(idx: int) -> object:
        c = canvas_cls(36, 16)
        for i in range(7):
            sx = 5 + i * 4
            wob = int(math.sin(idx * 1.5 + i * 0.9) * 1)
            c.circle(sx, 8 + wob, 3, teal_dk)
            c.circle(sx, 7 + wob, 2, teal)
            c.px(sx - 1, 6 + wob, teal_hi)
            ph = int(math.sin(idx * 1.8 + i * 1.3) * 2)
            _limb(c, sx, 10 + wob, sx - 1 + ph, 14, leg, 1)
            _limb(c, sx, 10 + wob, sx + 2 - ph, 14, leg_hi, 1)
        c.circle(32, 8, 4, teal_dk)
        c.circle(32, 7, 3, teal)
        c.px(33, 6, cyan_hi)
        c.px(30, 6, cyan_hi)
        _limb(c, 34, 4, 36, 1, leg, 1)
        _limb(c, 30, 4, 29, 1, leg, 1)
        c.outline(OUTLINE)
        return c

    pack_strip([_centipede(i) for i in range(4)], sprites_dir / "centipede_walk.png")

    # ------------------------------------------------------------------
    # 3. REBUILT UNDERGROUND MINERS (44x56 — FULL HEADS & HELMETS + WALK + PICKAXE MINING!)
    # ------------------------------------------------------------------
    wood = rgb(138, 92, 52)
    wood_d = rgb(84, 54, 30)
    steel = rgb(168, 184, 198)
    steel_hi = rgb(228, 240, 248)

    def _draw_miner(kind: str, pose: str, idx: int) -> object:
        c = canvas_cls(44, 56)
        cx = 20
        foot_y = 53
        if kind == "mira":
            skin, skin_sh = rgb(162, 106, 204), rgb(120, 74, 162)
            hair = rgb(44, 24, 82)
            top, pants, pants_hi = rgb(174, 214, 196), rgb(24, 42, 40), rgb(44, 134, 84)
            helm, helm_hi = rgb(78, 152, 158), rgb(156, 224, 222)
            leg_h, torso_h, head_r = 14, 11, 6
        elif kind == "brom":
            skin, skin_sh = rgb(88, 162, 218), rgb(56, 120, 178)
            hair = rgb(38, 60, 74)
            top, pants, pants_hi = rgb(228, 236, 224), rgb(180, 88, 42), rgb(232, 150, 78)
            helm, helm_hi = rgb(62, 108, 96), rgb(128, 184, 164)
            leg_h, torso_h, head_r = 18, 15, 6
        elif kind == "zik":
            skin, skin_sh = rgb(64, 116, 200), rgb(42, 82, 158)
            hair = rgb(188, 236, 74)
            top, pants, pants_hi = rgb(146, 52, 78), rgb(24, 26, 38), rgb(52, 56, 74)
            helm, helm_hi = rgb(188, 236, 74), rgb(228, 255, 156)
            leg_h, torso_h, head_r = 15, 12, 6
        elif kind == "elder":
            skin, skin_sh = rgb(172, 144, 212), rgb(130, 104, 174)
            hair = rgb(238, 238, 244)
            top, pants, pants_hi = rgb(196, 224, 178), rgb(30, 100, 82), rgb(58, 148, 118)
            helm, helm_hi = rgb(84, 80, 142), rgb(146, 140, 204)
            leg_h, torso_h, head_r = 15, 13, 6
        else:
            skin, skin_sh = rgb(72, 168, 194), rgb(46, 124, 154)
            hair = rgb(28, 52, 98)
            top, pants, pants_hi = rgb(208, 226, 124), rgb(96, 38, 82), rgb(146, 68, 124)
            helm, helm_hi = rgb(150, 174, 62), rgb(208, 228, 122)
            leg_h, torso_h, head_r = 15, 13, 6

        bob = (0, 1)[idx % 2] if pose == "idle" else ((0, -1, 0, 1)[idx % 4] if pose == "walk" else (0, -1, 1, 0)[idx % 4])
        hip_y = foot_y - leg_h
        torso_y = hip_y - torso_h + bob
        head_y = torso_y - head_r - 1

        st = (0, 4, 0, -4)[idx % 4] if pose == "walk" else 0

        _limb(c, cx - 3, hip_y, cx - 4 - st, foot_y - 3, pants, 4)
        _limb(c, cx + 3, hip_y, cx + 4 + st, foot_y - 3, pants, 4)
        c.rect(cx - 7 - st, foot_y - 3, 6, 3, rgb(52, 36, 30))
        c.rect(cx + 2 + st, foot_y - 3, 6, 3, rgb(52, 36, 30))
        if kind == "mira":
            _poly(c, [(cx - 8, hip_y), (cx + 8, hip_y), (cx + 9, hip_y + 10), (cx - 9, hip_y + 10)], pants)
            c.rect(cx - 7, hip_y + 3, 4, 6, pants_hi)
            c.rect(cx + 3, hip_y + 3, 4, 6, pants_hi)
        elif kind == "brom":
            c.rect(cx + 2 + st, hip_y + 4, 4, 4, pants_hi)

        tw = 7 if kind == "brom" else 6
        _poly(c, [(cx - tw, torso_y), (cx + tw, torso_y), (cx + tw, hip_y + 2), (cx - tw, hip_y + 2)], top)
        if kind in ("brom", "typical", "elder"):
            c.rect(cx - tw, torso_y + 5, tw * 2 + 1, max(4, hip_y - torso_y - 3), pants)
            c.rect(cx - tw + 1, torso_y + 1, 2, 6, pants)
            c.rect(cx + tw - 2, torso_y + 1, 2, 6, pants)
            c.px(cx - tw + 1, torso_y + 5, rgb(246, 214, 96))
            c.px(cx + tw - 2, torso_y + 5, rgb(246, 214, 96))
        elif kind == "mira":
            c.rect(cx - tw, torso_y + 4, tw * 2 + 1, max(4, hip_y - torso_y - 2), pants)
            c.rect(cx - tw + 1, torso_y + 4, 5, 4, pants_hi)
        elif kind == "zik":
            c.rect(cx - 2, torso_y + 2, 5, max(4, hip_y - torso_y - 2), rgb(172, 66, 92))
            for by in range(torso_y + 3, hip_y, 3):
                c.px(cx, by, rgb(236, 206, 134))
        c.line(cx - tw, hip_y, cx + tw, hip_y, rgb(74, 48, 32))

        _limb(c, cx - tw, torso_y + 2, cx - tw - 3 - st // 2, torso_y + 10, skin_sh, 3)
        c.circle(cx - tw - 3 - st // 2, torso_y + 11, 2, rgb(34, 40, 48))

        c.circle(cx, head_y, head_r, skin)
        _poly(c, [(cx - head_r, head_y - 1), (cx - head_r - 5, head_y - 4), (cx - head_r, head_y + 3)], skin_sh)
        _poly(c, [(cx + head_r, head_y - 1), (cx + head_r + 5, head_y - 4), (cx + head_r, head_y + 3)], skin_sh)

        if kind == "zik":
            c.rect(cx - 5, head_y - 2, 5, 4, rgb(248, 228, 52))
            c.rect(cx + 1, head_y - 2, 5, 4, rgb(248, 228, 52))
            c.box(cx - 5, head_y - 2, 5, 4, rgb(64, 52, 36))
            c.box(cx + 1, head_y - 2, 5, 4, rgb(64, 52, 36))
            c.px(cx - 3, head_y - 1, rgb(255, 255, 224))
            c.px(cx + 3, head_y - 1, rgb(255, 255, 224))
            _poly(c, [(cx - 6, head_y + 2), (cx + 6, head_y + 2), (cx + 4, head_y + 9), (cx - 4, head_y + 9)], hair)
            for i, hxo in enumerate((-5, -2, 1, 4)):
                _poly(c, [(cx + hxo, head_y - 5), (cx + hxo + 1, head_y - 11 - (i % 2) * 2), (cx + hxo + 3, head_y - 5)], hair)
            c.circle(cx - 7, head_y - 3, 3, rgb(146, 194, 214))
            c.circle(cx - 7, head_y - 3, 1, rgb(226, 250, 255))
        else:
            c.rect(cx - 3, head_y - 1, 2, 2, rgb(28, 28, 48))
            c.rect(cx + 2, head_y - 1, 2, 2, rgb(28, 28, 48))
            c.px(cx - 3, head_y - 1, rgb(206, 255, 246))
            c.px(cx + 2, head_y - 1, rgb(206, 255, 246))
            c.line(cx - 2, head_y + 3, cx + 2, head_y + 3, rgb(124, 54, 72))
            if kind == "elder":
                _poly(c, [(cx - 5, head_y + 2), (cx + 5, head_y + 2), (cx + 3, head_y + 8), (cx - 3, head_y + 8)], hair)
            _poly(c, [(cx - head_r - 2, head_y - 2), (cx - head_r, head_y - 9), (cx + head_r, head_y - 9), (cx + head_r + 2, head_y - 2)], helm)
            c.rect(cx - head_r - 2, head_y - 3, head_r * 2 + 5, 2, helm_hi)
            c.circle(cx + 1, head_y - 6, 3, rgb(255, 244, 152))
            c.circle(cx + 1, head_y - 6, 1, rgb(255, 255, 242))

        if pose == "mine":
            if idx in (0, 3):
                _limb(c, cx + tw - 1, torso_y + 2, cx + 5, torso_y - 8, skin, 3)
                _limb(c, cx + 5, torso_y - 8, cx - 5, torso_y - 17, wood, 2)
                _limb(c, cx - 10, torso_y - 12, cx + 1, torso_y - 20, steel, 2)
                c.px(cx + 1, torso_y - 20, steel_hi)
            else:
                _limb(c, cx + tw - 1, torso_y + 2, cx + 13, torso_y + 6, skin, 3)
                _limb(c, cx + 11, torso_y + 7, cx + 21, torso_y - 1, wood, 2)
                _limb(c, cx + 19, torso_y - 7, cx + 22, torso_y + 6, steel, 2)
                c.px(cx + 22, torso_y + 6, cyan_hi)
                c.px(cx + 21, torso_y - 6, steel_hi)
        else:
            _limb(c, cx + tw, torso_y + 2, cx + tw + 3 + st // 2, torso_y + 10, skin, 3)
            c.circle(cx + tw + 3 + st // 2, torso_y + 11, 2, rgb(34, 40, 48))
            if pose == "walk":
                _limb(c, cx + tw + 2, torso_y + 9, cx + tw + 6, torso_y - 7, wood_d, 2)
                _limb(c, cx + tw + 1, torso_y - 8, cx + tw + 11, torso_y - 5, steel, 2)

        c.outline(OUTLINE)
        return c

    for kind in ("mira", "brom", "zik", "elder", "typical"):
        pack_strip([_draw_miner(kind, "idle", i) for i in range(2)], sprites_dir / f"miner_{kind}.png")
        pack_strip([_draw_miner(kind, "walk", i) for i in range(4)], sprites_dir / f"miner_{kind}_walk.png")
        pack_strip([_draw_miner(kind, "mine", i) for i in range(4)], sprites_dir / f"miner_{kind}_mine.png")

    # ------------------------------------------------------------------
    # 4. ANIMATED MINECART (48x28, 4 frames) & HOVER-AIRCRAFT (72x40, 3 frames)
    # ------------------------------------------------------------------
    def _minecart(idx: int) -> object:
        cart = canvas_cls(48, 28)
        _poly(cart, [(4, 6), (44, 6), (40, 21), (8, 21)], rgb(74, 84, 96))
        _poly(cart, [(6, 8), (42, 8), (39, 19), (9, 19)], rgb(46, 54, 64))
        cart.rect(4, 5, 40, 3, rgb(146, 160, 174))
        cart.line(6, 13, 41, 13, rgb(104, 118, 132))
        for rx in (10, 19, 28, 37):
            cart.px(rx, 10, rgb(186, 200, 214))
            cart.px(rx, 16, rgb(186, 200, 214))
        cart.rect(41, 9, 4, 5, cyan)
        cart.px(43, 11, cyan_hi)
        ang = idx * math.pi * 0.5
        for wx in (13, 35):
            cart.circle(wx, 22, 4, rgb(28, 34, 42))
            cart.circle(wx, 22, 2, rgb(142, 154, 166))
            sx_w = int(round(math.cos(ang) * 3))
            sy_w = int(round(math.sin(ang) * 3))
            cart.line(wx - sx_w, 22 - sy_w, wx + sx_w, 22 + sy_w, rgb(204, 218, 230))
        cart.outline(OUTLINE)
        return cart

    pack_strip([_minecart(i) for i in range(4)], sprites_dir / "minecart.png")

    def _aircraft(frame: int) -> object:
        c = canvas_cls(72, 40)
        hull, hull_hi, hull_dk = rgb(58, 66, 82), rgb(108, 120, 142), rgb(30, 34, 48)
        c.rect(4, 14, 14, 12, hull_dk)
        c.rect(4, 14, 14, 3, hull)
        _poly(c, [(14, 12), (52, 10), (68, 20), (62, 30), (16, 30)], hull)
        _poly(c, [(16, 14), (50, 12), (62, 20), (18, 20)], hull_hi)
        _poly(c, [(16, 24), (60, 24), (62, 30), (16, 30)], hull_dk)
        _poly(c, [(30, 12), (44, 11), (48, 18), (30, 18)], rgb(46, 148, 166))
        c.rect(32, 13, 10, 2, rgb(144, 236, 244))
        c.rect(52, 20, 8, 5, rgb(18, 24, 30))
        c.rect(53, 21, 6, 3, rgb(42, 48, 56) if frame == 0 else cyan)
        _poly(c, [(14, 12), (6, 4), (22, 11)], hull_dk)
        _poly(c, [(14, 30), (6, 38), (24, 31)], hull_dk)
        if frame > 0:
            fl = 6 + (frame % 2) * 5
            _poly(c, [(4, 16), (4 - fl, 20), (4, 24)], rgb(86, 236, 255))
            _poly(c, [(4, 18), (4 - fl // 2, 20), (4, 22)], rgb(218, 255, 255))
        else:
            c.line(30, 30, 34, 36, rgb(222, 126, 44))
            c.rect(26, 22, 3, 2, rgb(20, 22, 28))
        c.outline(OUTLINE)
        return c

    pack_strip([_aircraft(0), _aircraft(1), _aircraft(2)], sprites_dir / "fuel_aircraft.png")

    # ------------------------------------------------------------------
    # 5. RICH LAYERED CRYSTAL MINE CAVERN, PLATFORM TILE, COTTAGES & ORE VEIN!
    # ------------------------------------------------------------------
    rng = random.Random(16160)
    far = canvas_cls(480, 270)
    for y in range(270):
        t = y / 269.0
        for x in range(480):
            n = ((x * 17 + y * 31) ^ (x * 7)) & 7
            r = int(12 + 12 * t + (n - 3) * 0.6)
            g = int(20 + 26 * t + (n - 3) * 0.8)
            b = int(30 + 32 * t + (n - 3) * 0.9)
            far.px(x, y, rgb(max(6, r), max(10, g), max(16, b)))
    for i in range(0, 480, 30):
        sh = 18 + rng.randint(8, 38)
        sw = rng.randint(10, 20)
        _poly(far, [(i - sw, 0), (i + sw, 0), (i, sh)], rgb(10, 18, 28))
        _poly(far, [(i - sw + 3, 0), (i, 0), (i, sh - 4)], rgb(20, 36, 48))
    for px_p in (38, 134, 246, 358, 444):
        pw = rng.randint(24, 42)
        far.rect(px_p, 0, pw, 270, rgb(14, 24, 34, 220))
        far.rect(px_p + 2, 0, 5, 270, rgb(26, 46, 60, 200))
        vx = px_p + pw // 2
        for vy in range(28, 220, 16):
            nx = vx + rng.randint(-4, 4)
            far.line(vx, vy, nx, vy + 16, rgb(42, 188, 192, 160))
            vx = nx
    for y in range(218, 270):
        a = int(110 * (y - 218) / 52.0)
        far.rect(0, y, 480, 1, rgb(44, 196, 202, a))
    pack_strip([far], tiles_dir / "mine_cave_bg.png")

    mid = canvas_cls(480, 270)
    for bx in (24, 144, 264, 384):
        mid.rect(bx, 0, 10, 270, rgb(56, 38, 28, 235))
        mid.rect(bx + 1, 0, 3, 270, rgb(88, 62, 44, 230))
        mid.rect(bx + 8, 0, 2, 270, rgb(28, 18, 14, 235))
        _limb(mid, bx + 9, 52, bx + 42, 14, rgb(64, 44, 32, 230), 4)
        _limb(mid, bx + 9, 52, bx + 42, 14, rgb(96, 68, 48, 210), 2)
        mid.line(bx + 26, 26, bx + 26, 56, rgb(34, 40, 48))
        mid.circle(bx + 26, 62, 12, rgb(255, 208, 96, 36))
        mid.rect(bx + 23, 56, 7, 9, rgb(42, 34, 30))
        mid.rect(bx + 24, 58, 5, 5, rgb(255, 224, 114))
        mid.px(bx + 26, 60, rgb(255, 252, 224))
    mid.rect(0, 8, 480, 8, rgb(54, 36, 26, 230))
    mid.rect(0, 8, 480, 2, rgb(92, 64, 44, 220))
    for cx_, cy_ in ((78, 94), (196, 134), (326, 86), (438, 128)):
        _crystal(mid, cx_ - 5, cy_, 16, 4, cyan_hi, cyan, cyan_dk)
        _crystal(mid, cx_ + 4, cy_ + 2, 22, 5, cyan_hi, cyan, cyan_dk)
        _crystal(mid, cx_ + 11, cy_ + 3, 12, 3, cyan_hi, cyan, cyan_dk)
    pack_strip([mid], tiles_dir / "mine_shaft_mid.png")

    pt = canvas_cls(32, 32)
    pt.rect(0, 0, 32, 32, rgb(34, 44, 52))
    pt.rect(0, 0, 32, 6, rgb(98, 68, 44))
    pt.rect(0, 0, 32, 2, rgb(142, 102, 66))
    pt.rect(0, 6, 32, 2, rgb(38, 26, 18))
    for px_b in (4, 15, 26):
        pt.px(px_b, 3, rgb(186, 204, 214))
        pt.line(px_b + 5, 0, px_b + 5, 5, rgb(54, 36, 24))
    for by in (8, 18, 26):
        pt.line(0, by, 31, by, rgb(18, 26, 34))
    for bx_s, by_s in ((10, 8), (24, 8), (6, 18), (20, 18), (14, 26)):
        pt.line(bx_s, by_s, bx_s, min(31, by_s + 9), rgb(18, 26, 34))
        pt.line(bx_s + 1, by_s + 1, bx_s + 1, min(30, by_s + 8), rgb(52, 68, 78))
    pt.rect(12, 13, 3, 2, cyan)
    pt.px(25, 22, cyan_hi)
    pack_strip([pt], tiles_dir / "mine_platform_tile.png")

    vil = canvas_cls(480, 270)
    for y in range(270):
        t = y / 269.0
        for x in range(480):
            n = ((x * 13 + y * 29) ^ (y * 5)) & 7
            vil.px(x, y, rgb(int(18 + 18 * t + n * 0.5), int(26 + 24 * t + n * 0.6), int(34 + 26 * t + n * 0.7)))
    for i in range(0, 480, 36):
        sh = 14 + rng.randint(6, 24)
        _poly(vil, [(i - 20, 0), (i + 20, 0), (i, sh)], rgb(14, 20, 28))
    for cx_v in (58, 174, 298, 416):
        _crystal(vil, cx_v, 30, 18, 4, cyan_hi, cyan, cyan_dk)
        _crystal(vil, cx_v + 8, 26, 12, 3, cyan_hi, cyan, cyan_dk)
    for ax in (30, 160, 290, 410):
        vil.rect(ax, 124, 52, 92, rgb(24, 30, 38))
        _poly(vil, [(ax - 4, 124), (ax + 26, 102), (ax + 56, 124)], rgb(46, 34, 30))
        vil.rect(ax + 10, 140, 10, 10, rgb(246, 198, 92, 190))
        vil.rect(ax + 32, 140, 10, 10, rgb(92, 232, 228, 170))
    for x0, x1 in ((0, 160), (160, 320), (320, 480)):
        for x in range(x0, x1, 4):
            u = (x - x0) / float(x1 - x0)
            ly = int(48 + math.sin(u * math.pi) * 20)
            vil.px(x, ly, rgb(66, 52, 42))
            if (x - x0) % 28 == 14:
                col_l = rgb(255, 224, 114) if (x // 28) % 2 == 0 else cyan
                vil.circle(x, ly + 4, 5, (col_l[0], col_l[1], col_l[2], 55))
                vil.circle(x, ly + 4, 2, col_l)
    pack_strip([vil], tiles_dir / "mine_village_bg.png")

    # Slightly weathered cozy miner cottage (116x84) — worn timber planks, patched boards, subtle moss & cracks!
    hut = canvas_cls(116, 84)
    hut.rect(86, 6, 12, 26, rgb(56, 60, 68))
    hut.rect(84, 5, 16, 4, rgb(78, 84, 94))
    hut.px(88, 12, rgb(32, 36, 42))
    hut.px(93, 18, rgb(32, 36, 42))
    hut.rect(12, 34, 92, 48, rgb(76, 52, 38))
    for ly in range(36, 72, 6):
        hut.line(12, ly, 103, ly, rgb(44, 30, 22))
        hut.line(12, ly + 1, 103, ly + 1, rgb(98, 68, 48))
    # Subtle nailed wooden patch boards & worn spots (slightly weathered, still cozy!)
    hut.rect(18, 62, 16, 6, rgb(94, 68, 46))
    hut.box(18, 62, 16, 6, rgb(42, 28, 18))
    hut.rect(78, 38, 18, 5, rgb(64, 46, 34))
    hut.rect(10, 72, 96, 11, rgb(58, 66, 76))
    for sx in range(18, 102, 14):
        hut.line(sx, 72, sx, 82, rgb(30, 36, 44))
    # Tiny foundation cracks & subtle cavern moss tufts
    hut.line(26, 73, 29, 79, rgb(24, 28, 34))
    hut.line(82, 74, 80, 81, rgb(24, 28, 34))
    hut.rect(12, 71, 8, 2, rgb(48, 96, 82))
    hut.rect(92, 71, 7, 2, rgb(48, 96, 82))
    _poly(hut, [(4, 36), (58, 6), (112, 36), (104, 38), (58, 14), (12, 38)], rgb(44, 70, 76))
    _poly(hut, [(8, 35), (58, 8), (108, 35), (58, 12)], rgb(72, 114, 122))
    # Weathered roof patches & subtle moss along eaves
    hut.rect(34, 20, 9, 4, rgb(54, 46, 42))
    hut.rect(72, 22, 8, 4, rgb(48, 92, 80))
    hut.line(58, 8, 58, 34, rgb(38, 26, 20))
    hut.rect(46, 48, 24, 34, rgb(38, 24, 16))
    hut.rect(48, 50, 20, 32, rgb(66, 42, 28))
    hut.line(58, 50, 58, 81, rgb(36, 22, 14))
    hut.line(49, 60, 67, 62, rgb(42, 26, 18))
    hut.circle(64, 66, 2, rgb(224, 186, 82))
    for wx in (20, 78):
        hut.rect(wx - 1, 45, 18, 16, rgb(38, 24, 16))
        hut.rect(wx, 46, 16, 14, rgb(242, 202, 102))
        hut.rect(wx + 1, 47, 14, 6, rgb(252, 234, 164))
        hut.line(wx + 8, 46, wx + 8, 59, rgb(48, 30, 20))
        hut.line(wx, 53, wx + 15, 53, rgb(48, 30, 20))
    # One wooden shutter half-ajar on the right window
    hut.rect(95, 45, 5, 16, rgb(62, 42, 28))
    hut.box(95, 45, 5, 16, rgb(34, 22, 16))
    hut.circle(42, 52, 6, rgb(76, 244, 234, 65))
    hut.rect(40, 49, 4, 6, cyan)
    hut.px(42, 51, cyan_hi)
    hut.outline(OUTLINE)
    pack_strip([hut], tiles_dir / "mine_hut.png")

    # 2-Story Weathered Miner House (106x114) for a rich multi-level underground village (like Level 11!)
    thut = canvas_cls(106, 114)
    thut.rect(76, 6, 11, 24, rgb(54, 58, 66))
    thut.rect(74, 5, 15, 4, rgb(76, 82, 92))
    # Lower stone-and-timber floor
    thut.rect(12, 66, 82, 46, rgb(64, 54, 48))
    thut.rect(10, 96, 86, 16, rgb(54, 62, 72))
    for sx in range(18, 92, 14):
        thut.line(sx, 96, sx, 111, rgb(28, 34, 42))
    thut.rect(42, 78, 22, 34, rgb(38, 24, 16))
    thut.rect(44, 80, 18, 32, rgb(64, 42, 28))
    thut.circle(58, 96, 2, rgb(224, 186, 82))
    # Upper overhanging timber 2nd floor + weathered balcony rail
    thut.rect(6, 32, 94, 36, rgb(78, 54, 38))
    for ly in range(34, 66, 6):
        thut.line(6, ly, 99, ly, rgb(44, 30, 22))
        thut.line(6, ly + 1, 99, ly + 1, rgb(96, 68, 48))
    thut.rect(6, 64, 94, 5, rgb(48, 34, 24))
    # Diagonal wooden support braces under overhanging 2nd story
    _limb(thut, 12, 76, 20, 66, rgb(58, 40, 28), 3)
    _limb(thut, 93, 76, 85, 66, rgb(58, 40, 28), 3)
    # Warm windows on both floors
    for wx, wy in ((18, 42), (72, 42), (18, 76), (72, 76)):
        thut.rect(wx - 1, wy - 1, 16, 14, rgb(38, 24, 16))
        thut.rect(wx, wy, 14, 12, rgb(242, 204, 102))
        thut.rect(wx + 1, wy + 1, 12, 5, rgb(252, 236, 170))
        thut.line(wx + 7, wy, wx + 7, wy + 11, rgb(48, 30, 20))
        thut.line(wx, wy + 6, wx + 13, wy + 6, rgb(48, 30, 20))
    # Pitched weathered roof + crystal porch lantern
    _poly(thut, [(2, 34), (53, 8), (104, 34), (96, 36), (53, 15), (10, 36)], rgb(44, 70, 76))
    _poly(thut, [(6, 33), (53, 10), (100, 33), (53, 13)], rgb(70, 112, 120))
    thut.rect(64, 20, 8, 4, rgb(48, 92, 80))
    thut.rect(26, 22, 8, 3, rgb(54, 46, 42))
    thut.circle(53, 56, 6, rgb(76, 244, 234, 65))
    thut.rect(51, 53, 4, 6, cyan)
    thut.px(53, 55, cyan_hi)
    thut.outline(OUTLINE)
    pack_strip([thut], tiles_dir / "mine_hut_tall.png")

    vein = canvas_cls(80, 68)
    _poly(vein, [(6, 66), (14, 42), (36, 30), (62, 36), (76, 66)], rgb(26, 38, 48))
    _poly(vein, [(14, 66), (24, 46), (52, 42), (66, 66)], rgb(40, 56, 68))
    _crystal(vein, 20, 58, 34, 9, cyan_hi, cyan, cyan_dk)
    _crystal(vein, 36, 56, 52, 12, cyan_hi, cyan, cyan_dk)
    _crystal(vein, 54, 58, 44, 10, cyan_hi, cyan, cyan_dk)
    _crystal(vein, 66, 62, 28, 7, cyan_hi, cyan, cyan_dk)
    _crystal(vein, 12, 63, 22, 6, cyan_hi, cyan, cyan_dk)
    vein.outline(OUTLINE)
    pack_strip([vein], tiles_dir / "mine_crystal_vein.png")
