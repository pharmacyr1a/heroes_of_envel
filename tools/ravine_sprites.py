"""Level 9 (The ravine) pixel-art sprites:
- Cyber-Bee (32x32 strips: bee_fly.png, bee_attack.png) faithful to the user's reference photo:
  sharp pointed black conical head with 4 glowing crimson insect eyes, dark-violet/black striped
  wasp abdomen with 3 neon-yellow glowing bands & yellow energy pods, scythe foreleg, and glowing
  angular neon-yellow holographic energy wings!
- Venomous Stinger projectile (proj_stinger.png, 12x5).
"""

from __future__ import annotations

from pathlib import Path
from typing import Callable, List, Tuple

Color = Tuple[int, int, int, int]
OUTLINE: Color = (16, 12, 24, 255)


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


def build_ravine_assets(canvas_cls: Callable, pack_strip: Callable, sprites_dir: Path) -> None:
    body_dark = rgb(26, 16, 36)
    body_mid = rgb(44, 24, 58)
    head_blk = rgb(20, 14, 28)
    eye_red = rgb(252, 54, 76)
    eye_hi = rgb(255, 174, 182)
    yellow = rgb(248, 232, 62)
    yellow_hi = rgb(255, 252, 168)
    wing_glow = rgb(246, 236, 92, 145)
    wing_rim = rgb(255, 250, 152, 235)
    wing_cyan = rgb(138, 246, 255, 130)

    def draw_bee(pose: str, idx: int) -> object:
        # Drawn facing RIGHT (sprite loader automatically mirrors for LEFT!)
        c = canvas_cls(32, 32)
        bob = (idx % 2) - 1
        wing_up = (idx % 2 == 0)
        lean = 2 if pose == "attack" else 0
        cx = 16 + lean
        cy = 16 + bob

        # 1. Angular glowing holographic neon-yellow energy wings behind body!
        if wing_up:
            # Left (back) cyan-gold wing & right (front) bright angular yellow wing
            w_back = [(cx - 3, cy - 3), (cx - 12, cy - 13), (cx - 4, cy - 11), (cx - 1, cy - 6)]
            w_front = [(cx - 1, cy - 2), (cx - 13, cy - 9), (cx - 9, cy - 3), (cx - 3, cy - 1)]
        else:
            w_back = [(cx - 3, cy - 2), (cx - 13, cy - 5), (cx - 7, cy + 1), (cx - 2, cy)]
            w_front = [(cx - 1, cy - 1), (cx - 11, cy + 3), (cx - 5, cy + 5), (cx - 1, cy + 1)]
        _poly(c, w_back, wing_cyan)
        _poly(c, w_front, wing_glow)
        # Crisp bright holographic wing rim edges (just like the reference photo!)
        for poly in (w_back, w_front):
            for i in range(len(poly)):
                p0, p1 = poly[i], poly[(i + 1) % len(poly)]
                c.line(p0[0], p0[1], p1[0], p1[1], wing_rim)

        # 2. Tapered dark-violet/black wasp abdomen with 3 bright neon-yellow horizontal stripes!
        abd = [
            (cx - 5, cy - 2),
            (cx + 3, cy - 2),
            (cx + 4, cy + 4),
            (cx + 2, cy + 11),
            (cx - 2, cy + 13),
            (cx - 5, cy + 9),
            (cx - 6, cy + 3),
        ]
        _poly(c, abd, body_dark)
        c.rect(cx - 4, cy, 6, 8, body_mid)
        # Three iconic glowing yellow wasp stripes across the abdomen!
        c.line(cx - 5, cy + 3, cx + 3, cy + 3, yellow)
        c.line(cx - 4, cy + 6, cx + 2, cy + 6, yellow)
        c.line(cx - 3, cy + 9, cx + 1, cy + 9, yellow)
        # Glowing yellow side energy pods (photo detail!)
        c.rect(cx - 6, cy + 1, 2, 3, yellow_hi)
        c.rect(cx + 3, cy + 1, 2, 3, yellow_hi)
        # Sharp dark stinger tip at bottom of abdomen
        c.line(cx - 2, cy + 12, cx - 3, cy + 14, yellow_hi if pose == "attack" else head_blk)

        # 3. Sharp pointed conical black wasp head + 4 glowing crimson slanted insect eyes!
        head = [
            (cx + 2, cy - 12),   # Tall sharp spire horn tip!
            (cx + 6, cy - 5),
            (cx + 7, cy - 1),
            (cx + 2, cy + 1),
            (cx - 3, cy - 2),
            (cx - 2, cy - 7),
        ]
        _poly(c, head, head_blk)
        # Yellow collar energy glow behind head
        c.line(cx - 3, cy - 6, cx - 2, cy - 4, yellow_hi)
        # 4 glowing crimson slanted insect eyes (upper pair + larger lower pair!)
        c.px(cx + 1, cy - 6, eye_red)
        c.px(cx + 2, cy - 7, eye_hi)
        c.px(cx + 4, cy - 6, eye_red)
        c.px(cx + 5, cy - 7, eye_hi)
        c.line(cx + 1, cy - 3, cx + 2, cy - 4, eye_red)
        c.px(cx + 2, cy - 4, eye_hi)
        c.line(cx + 4, cy - 3, cx + 6, cy - 4, eye_red)
        c.px(cx + 5, cy - 4, eye_hi)

        # 4. Angular black mantis/scythe foreleg reaching forward (lashing out in attack pose!)
        if pose == "attack":
            _limb(c, cx + 4, cy + 1, cx + 10, cy - 1, head_blk, 2)
            _poly(c, [(cx + 9, cy - 4), (cx + 13, cy + 1), (cx + 8, cy + 4)], head_blk)
            c.px(cx + 12, cy + 1, yellow_hi)
        else:
            _limb(c, cx + 4, cy + 1, cx + 8, cy + 5, head_blk, 2)
            _poly(c, [(cx + 7, cy + 4), (cx + 10, cy + 8), (cx + 6, cy + 9)], head_blk)

        c.outline(OUTLINE)
        return c

    pack_strip([draw_bee("fly", i) for i in range(4)], sprites_dir / "bee_fly.png")
    pack_strip([draw_bee("attack", i) for i in range(3)], sprites_dir / "bee_attack.png")

    # 2. Glowing Yellow-Black Bee Stinger Projectile (12x5)
    st = canvas_cls(12, 5)
    st.line(1, 2, 9, 2, yellow)
    st.line(2, 1, 7, 1, yellow_hi)
    st.line(2, 3, 7, 3, body_dark)
    st.px(10, 2, yellow_hi)
    st.px(11, 2, eye_red)
    st.outline(OUTLINE)
    st.save_png(sprites_dir / "proj_stinger.png")
