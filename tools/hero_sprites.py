"""Sleek 56x64 stylized pixel-art hero generators for Heroes of Envel (v0.0.2).

Crafted from scratch using the 4 3D show screenshots:
- Tall, heroic teen proportions (~1/3 expressive head, ~1/3 slender torso, ~1/3 long legs + chunky boots)
- Exact show details: Kira's glowing green chest diamond & green crossbow strings,
  Vic's red goggles with translucent mint-green lenses showing his eyes,
  Art's brown winged boots & dual-antenna red headphones & jagged red hair streak,
  Phil's open navy longcoat with glowing blue square pendants & sculpted golden-blue waves.
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import Callable, Tuple

Color = Tuple[int, int, int, int]
OUTLINE: Color = (22, 16, 30, 255)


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


def _limb(c, x0: int, y0: int, x1: int, y1: int, color: Color, thickness: int = 3) -> None:
    dx = x1 - x0
    dy = y1 - y0
    steps = max(1, int(max(abs(dx), abs(dy))))
    r = thickness * 0.5
    for s in range(steps + 1):
        px = x0 + dx * s / steps
        py = y0 + dy * s / steps
        ix, iy = int(round(px)), int(round(py))
        if thickness <= 1:
            c.px(ix, iy, color)
        elif thickness == 2:
            c.rect(ix, iy, 2, 2, color)
        else:
            ir = int(math.ceil(r))
            for oy in range(-ir, ir + 1):
                for ox in range(-ir, ir + 1):
                    if ox * ox + oy * oy <= r * r + 0.25:
                        c.px(ix + ox, iy + oy, color)


def _draw_stylized_head(c, hx: int, hy: int, skin: Color, skin_sh: Color, skin_hi: Color) -> None:
    """Smooth stylized 14x13 anime/3D-show head with pointed chin and soft cheek shading."""
    pts = [
        (hx + 2, hy + 1),
        (hx + 12, hy + 1),
        (hx + 14, hy + 5),
        (hx + 13, hy + 10),
        (hx + 9, hy + 13),
        (hx + 4, hy + 12),
        (hx + 1, hy + 8),
    ]
    _poly(c, pts, skin)
    # Soft sunlit forehead/cheek highlight
    c.rect(hx + 6, hy + 2, 5, 3, skin_hi)
    c.rect(hx + 9, hy + 7, 3, 2, skin_hi)
    # Jaw & rear cheek shadow
    c.rect(hx + 1, hy + 3, 2, 6, skin_sh)
    c.line(hx + 3, hy + 11, hx + 8, hy + 12, skin_sh)
    c.line(hx + 9, hy + 12, hx + 12, hy + 10, skin_sh)
    # Ear
    c.rect(hx, hy + 6, 2, 3, skin_sh)
    c.px(hx + 1, hy + 7, skin)


def _draw_face(
    c,
    hx: int,
    hy: int,
    iris: Color,
    brow: Color,
    blink: bool = False,
    mouth_open: bool = False,
    smile: bool = True,
    brow_notch: bool = False,
) -> None:
    # Sleek arched eyebrows
    c.line(hx + 4, hy + 4, hx + 8, hy + 4, brow)
    if brow_notch:
        c.px(hx + 5, hy + 4, rgb(236, 192, 150))  # Art's signature eyebrow notch!
    c.line(hx + 10, hy + 4, hx + 13, hy + 4, brow)

    if blink:
        c.line(hx + 4, hy + 7, hx + 8, hy + 7, OUTLINE)
        c.line(hx + 10, hy + 7, hx + 13, hy + 7, OUTLINE)
    else:
        # Near eye (expressive 4x3 with upper lash, sclera, iris, dark pupil, white catchlight)
        c.rect(hx + 4, hy + 6, 4, 3, rgb(248, 248, 252))
        c.rect(hx + 6, hy + 6, 2, 3, iris)
        c.px(hx + 7, hy + 7, OUTLINE)
        c.px(hx + 5, hy + 6, rgb(255, 255, 255))
        c.line(hx + 4, hy + 5, hx + 8, hy + 5, OUTLINE)
        # Far eye
        c.rect(hx + 10, hy + 6, 3, 3, rgb(248, 248, 252))
        c.rect(hx + 11, hy + 6, 2, 3, iris)
        c.px(hx + 12, hy + 7, OUTLINE)
        c.line(hx + 10, hy + 5, hx + 13, hy + 5, OUTLINE)

    # Subtle nose & mouth
    c.px(hx + 9, hy + 9, rgb(176, 124, 92))
    if mouth_open:
        c.rect(hx + 7, hy + 10, 4, 2, rgb(78, 30, 38))
        c.line(hx + 7, hy + 10, hx + 10, hy + 10, rgb(246, 242, 240))
    elif smile:
        c.line(hx + 7, hy + 11, hx + 10, hy + 10, rgb(118, 62, 52))
    else:
        c.line(hx + 7, hy + 11, hx + 10, hy + 11, rgb(118, 62, 52))


def _tall_leg_kinematics(pose: str, idx: int) -> tuple[tuple[int, int, int, int], tuple[int, int, int, int]]:
    """Tall heroic legs (~18px hip-to-sole) matching the 3D show proportions."""
    if pose == "idle":
        return ((-3, 8, -5, 16), (3, 8, 5, 16))
    if pose == "jump":
        return ((-6, 5, -10, 12), (6, 4, 5, 12))
    if pose == "fall":
        return ((-5, 8, -7, 16), (5, 5, 8, 13))
    if pose == "melee":
        return ((-7, 8, -11, 16), (7, 7, 11, 16))
    if pose == "skill":
        return ((-6, 8, -9, 16), (6, 8, 9, 16))
    if pose == "hurt":
        return ((-5, 8, -7, 16), (4, 7, 6, 15))
    if pose == "crouch":
        # Low tucked knee crouch (feet firmly planted, hips lowered by +9px)
        return ((-6, 2, -5, 8), (7, 2, 5, 8))
    if pose == "sprint":
        # Explosive 6-frame athletic sprint stride: wide leg kick & high knee drive!
        a = (idx / 6.0) * math.tau
        bs, fs = math.sin(a), math.sin(a + math.pi)
        bkx, bky = int(round(bs * 9 - 2)), 7 - max(0, int(round(bs * 5)))
        bfx, bfy = int(round(bs * 13 - 3)), 15 - max(0, int(round(-math.cos(a) * 6)))
        fkx, fky = int(round(fs * 9 - 2)), 7 - max(0, int(round(fs * 5)))
        ffx, ffy = int(round(fs * 13 - 3)), 15 - max(0, int(round(-math.cos(a + math.pi) * 6)))
        return ((bkx, bky, bfx, bfy), (fkx, fky, ffx, ffy))
    # 8-frame athletic run stride
    a = (idx / 8.0) * math.tau
    bs, fs = math.sin(a), math.sin(a + math.pi)
    bkx, bky = int(round(bs * 6)), 8 - max(0, int(round(bs * 3)))
    bfx, bfy = int(round(bs * 10 - 1)), 16 - max(0, int(round(-math.cos(a) * 4)))
    fkx, fky = int(round(fs * 6)), 8 - max(0, int(round(fs * 3)))
    ffx, ffy = int(round(fs * 10 - 1)), 16 - max(0, int(round(-math.cos(a + math.pi) * 4)))
    return ((bkx, bky, bfx, bfy), (fkx, fky, ffx, ffy))


def _draw_tall_legs_and_boots(
    c,
    hip_x: int,
    hip_y: int,
    pants: Color,
    pants_sh: Color,
    boot: Color,
    boot_cuff: Color,
    boot_glow: Color,
    pose: str,
    idx: int,
    extra_fn: Callable | None = None,
) -> None:
    (bkx, bky, bfx, bfy), (fkx, fky, ffx, ffy) = _tall_leg_kinematics(pose, idx)

    # Back leg
    _limb(c, hip_x - 2, hip_y, hip_x + bkx, hip_y + bky, pants_sh, 3)
    _limb(c, hip_x + bkx, hip_y + bky, hip_x + bfx, hip_y + bfy, pants_sh, 3)
    bx, by = hip_x + bfx, hip_y + bfy
    # Chunky stylish boot (cuff + foot + glowing detail)
    c.rect(bx - 3, by - 5, 6, 3, boot_cuff)
    _poly(c, [(bx - 3, by - 2), (bx + 3, by - 2), (bx + 6, by + 3), (bx - 3, by + 3)], boot)
    c.rect(bx + 1, by - 1, 2, 2, boot_glow)

    # Front leg
    _limb(c, hip_x + 2, hip_y, hip_x + fkx, hip_y + fky, pants, 3)
    _limb(c, hip_x + fkx, hip_y + fky, hip_x + ffx, hip_y + ffy, pants, 3)
    fx, fy = hip_x + ffx, hip_y + ffy
    c.rect(fx - 3, fy - 5, 6, 3, boot_cuff)
    _poly(c, [(fx - 3, fy - 2), (fx + 3, fy - 2), (fx + 6, fy + 3), (fx - 3, fy + 3)], boot)
    c.rect(fx + 1, fy - 1, 2, 2, boot_glow)

    if extra_fn:
        extra_fn(c, hip_x + bkx, hip_y + bky, bx, by, hip_x + fkx, hip_y + fky, fx, fy)


# ---------------------------------------------------------------------------
# 1. ART — Red-black dual-antenna headphones, jagged red streak, crimson vest, brown winged boots
# ---------------------------------------------------------------------------


def build_art_v3(canvas_cls, pack_strip, sprites_dir: Path) -> None:
    skin = rgb(236, 192, 150)
    skin_hi = rgb(250, 214, 178)
    skin_sh = rgb(194, 144, 108)
    hair_br = rgb(86, 56, 44)
    hair_d = rgb(56, 36, 28)
    red_streak = rgb(224, 58, 42)
    red_hi = rgb(255, 114, 68)
    vest_red = rgb(176, 36, 50)
    vest_d = rgb(120, 22, 34)
    armor = rgb(100, 94, 78)
    armor_hi = rgb(138, 132, 114)
    silver = rgb(198, 208, 218)
    silver_d = rgb(124, 134, 148)
    pants = rgb(132, 158, 160)
    pants_sh = rgb(94, 118, 122)
    boot_br = rgb(122, 92, 58)
    boot_d = rgb(82, 60, 38)
    glow = rgb(246, 58, 44)
    glove = rgb(44, 40, 48)
    eye_h = rgb(72, 108, 78)

    def boot_details(c, bkx, bky, bx, by, fkx, fky, fx, fy):
        # Iconic little silver wings + red circular ankle hubs from Art's 3D screenshot!
        c.line(bx - 3, by - 2, bx - 6, by - 5, silver)
        c.line(fx - 3, fy - 2, fx - 6, fy - 5, silver)
        c.circle(bx + 1, by - 1, 2, rgb(42, 38, 46))
        c.px(bx + 1, by - 1, glow)
        c.circle(fx + 1, fy - 1, 2, rgb(42, 38, 46))
        c.px(fx + 1, fy - 1, glow)

    def draw(pose: str, idx: int, has_sword: bool = False) -> object:
        c = canvas_cls(56, 64)
        if pose == "death":
            _poly(c, [(12, 52), (36, 50), (40, 57), (14, 58)], vest_d)
            _draw_stylized_head(c, 34, 44, skin, skin_sh, skin_hi)
            c.rect(36, 42, 9, 4, hair_br)
            c.rect(38, 41, 4, 3, red_streak)
            c.outline(OUTLINE)
            return c

        bob = (
            (9 if idx == 0 else 10)
            if pose == "crouch"
            else (1 if idx in (2, 3) else 0)
            if pose == "idle"
            else (2 if idx % 2 else 1)
            if pose == "sprint"
            else (1 if idx % 2 else 0)
            if pose == "run"
            else 0
        )
        lean = 5 if pose == "sprint" else (2 if pose in ("run", "crouch") else (3 if pose == "melee" and idx in (1, 2) else (-2 if pose == "hurt" else 0)))
        cx = 26 + lean
        hip_y = 42 + bob

        # Twin-blade sword behind shoulder when unlocked and not swinging
        if has_sword and pose != "melee":
            if pose == "sprint":
                _limb(c, cx - 21, 18 + bob, cx - 2, 29 + bob, silver, 2)
                _limb(c, cx - 18, 22 + bob, cx - 2, 32 + bob, silver_d, 2)
            else:
                _limb(c, cx - 16, 13 + bob, cx - 1, 28 + bob, silver, 2)
                _limb(c, cx - 13, 18 + bob, cx - 1, 31 + bob, silver_d, 2)
            c.rect(cx - 2, 26 + bob, 4, 5, glove)

        _draw_tall_legs_and_boots(c, cx, hip_y, pants, pants_sh, boot_d, boot_br, glow, pose, idx, boot_details)

        # Back arm
        sw = int(math.sin(idx * math.tau / 6.0) * 7) if pose == "sprint" else (int(math.sin(idx * 0.8) * 4) if pose == "run" else 0)
        if pose == "melee":
            _limb(c, cx - 4, 30 + bob, cx - 10, 36 + bob, skin_sh, 2)
            c.rect(cx - 12, 35 + bob, 4, 4, glove)
        else:
            _limb(c, cx - 4, 30 + bob, cx - 8 + sw, 38 + bob, skin_sh, 2)
            c.rect(cx - 9 + sw, 37 + bob, 4, 4, glove)
            c.px(cx - 8 + sw, 38 + bob, glow)

        # Slender crimson zip vest + olive-grey chest plate + silver shoulder pauldrons
        _poly(c, [(cx - 5, 28 + bob), (cx + 5, 28 + bob), (cx + 4, 42 + bob), (cx - 4, 42 + bob)], vest_red)
        _poly(c, [(cx - 4, 29 + bob), (cx + 4, 29 + bob), (cx + 3, 37 + bob), (cx - 2, 37 + bob)], armor)
        c.line(cx - 3, 30 + bob, cx + 3, 30 + bob, armor_hi)
        # Silver shoulder pauldrons & metallic collar buttons
        c.rect(cx - 6, 27 + bob, 4, 3, silver)
        c.rect(cx + 3, 27 + bob, 4, 3, silver)
        c.px(cx - 2, 30 + bob, silver)
        c.px(cx + 3, 30 + bob, silver)
        # Black belt
        c.rect(cx - 4, 40 + bob, 9, 2, glove)
        c.rect(cx + 1, 40 + bob, 2, 2, silver_d)

        # Neck & Head
        hx, hy = cx - (4 if pose == "sprint" else 6), 13 + bob + (1 if pose == "sprint" else 0)
        c.rect(cx - 1, 25 + bob, 3, 4, skin_sh)
        _draw_stylized_head(c, hx, hy, skin, skin_sh, skin_hi)
        _draw_face(c, hx, hy, eye_h, hair_d, blink=(pose == "idle" and idx == 4), mouth_open=(pose == "melee" and idx in (1, 2)), brow_notch=True)

        # Tall spiky dark-brown hair + sharp jagged red lightning streak (matching 3D screenshot 3!)
        _poly(
            c,
            [
                (hx - 2, hy + 5),
                (hx - 3, hy - 2),
                (hx + 1, hy - 7),
                (hx + 5, hy - 12),
                (hx + 8, hy - 6),
                (hx + 12, hy - 8),
                (hx + 13, hy - 2),
                (hx + 13, hy + 4),
                (hx + 9, hy + 2),
                (hx + 2, hy + 3),
            ],
            hair_br,
        )
        _poly(c, [(hx - 2, hy + 4), (hx - 2, hy - 2), (hx + 2, hy - 6), (hx + 2, hy + 2)], hair_d)
        # Jagged red lightning streak right down the center-front!
        _poly(c, [(hx + 3, hy + 1), (hx + 6, hy - 9), (hx + 8, hy - 3), (hx + 7, hy + 2)], red_streak)
        c.line(hx + 6, hy - 7, hx + 6, hy, red_hi)

        # Iconic black-and-red headphones with thin silver antennas!
        c.rect(hx - 1, hy + 5, 4, 5, glove)
        c.rect(hx, hy + 6, 2, 3, glow)
        c.line(hx, hy + 5, hx - 3, hy - 2, silver)
        c.line(hx + 13, hy + 4, hx + 14, hy - 2, silver)

        # Front arm & weapon / Directional Energy Shield
        if pose == "melee":
            if has_sword:
                if idx == 0:
                    _limb(c, cx + 3, 30 + bob, cx + 1, 22 + bob, skin, 2)
                    _limb(c, cx + 1, 22 + bob, cx - 9, 5 + bob, silver, 2)
                    _limb(c, cx + 4, 20 + bob, cx - 4, 4 + bob, silver_d, 2)
                elif idx in (1, 2):
                    _limb(c, cx + 3, 30 + bob, cx + 11, 30 + bob, skin, 2)
                    c.rect(cx + 10, 28 + bob, 4, 5, glove)
                    c.px(cx + 12, 29 + bob, glow)
                    # Twin parallel wide silver blades + heavy black tech hilt
                    c.rect(cx + 14, 26 + bob, 14, 3, silver)
                    c.rect(cx + 14, 31 + bob, 14, 3, silver_d)
                    c.rect(cx + 13, 27 + bob, 3, 6, glove)
                    for a in range(-11, 12):
                        ax = cx + 23 + int(5 * math.cos(a * 0.13))
                        ay = 30 + bob + a
                        c.px(ax, ay, rgb(255, 84, 44, 235))
                        c.px(ax - 1, ay, rgb(255, 214, 126, 215))
                else:
                    _limb(c, cx + 3, 30 + bob, cx + 9, 34 + bob, skin, 2)
                    c.rect(cx + 8, 33 + bob, 4, 4, glove)
                    _limb(c, cx + 11, 35 + bob, cx + 20, 42 + bob, silver, 2)
            else:
                reach = 11 if idx in (1, 2) else 5
                _limb(c, cx + 3, 30 + bob, cx + 3 + reach, 30 + bob, skin, 2)
                c.rect(cx + 2 + reach, 28 + bob, 5, 5, glove)
                c.rect(cx + 4 + reach, 29 + bob, 2, 3, glow)
                if idx in (1, 2):
                    c.circle(cx + 8 + reach, 30 + bob, 4, rgb(255, 118, 52, 215))
                    c.circle(cx + 8 + reach, 30 + bob, 2, rgb(255, 234, 168, 235))
        elif pose == "skill":
            # Directional frontal energy shield projected right in front of Art!
            _limb(c, cx + 3, 30 + bob, cx + 10, 30 + bob, skin, 2)
            c.rect(cx + 9, 28 + bob, 4, 4, glove)
            c.px(cx + 11, 29 + bob, glow)
            sx = cx + 15
            sy = 16 + bob
            pulse = idx % 2
            _poly(c, [(sx, sy + 3), (sx + 4, sy), (sx + 7, sy + 6), (sx + 7, sy + 24), (sx + 4, sy + 30), (sx, sy + 27)], rgb(218, 44, 52, 195))
            _poly(c, [(sx + 1, sy + 5), (sx + 4, sy + 3), (sx + 5, sy + 25), (sx + 1, sy + 24)], rgb(255, 128, 78, 220))
            c.line(sx + 3, sy + 4 + pulse, sx + 3, sy + 25 - pulse, rgb(255, 230, 170, 240))
        else:
            _limb(c, cx + 3, 30 + bob, cx + 8 - sw, 37 + bob, skin, 2)
            c.rect(cx + 7 - sw, 36 + bob, 4, 4, glove)
            c.rect(cx + 8 - sw, 36 + bob, 2, 2, glow)

        c.outline(OUTLINE)
        return c

    for suffix, sw in (("", False), ("_sword", True)):
        pack_strip([draw("idle", i, sw) for i in range(6)], sprites_dir / f"art{suffix}_idle.png")
        pack_strip([draw("run", i, sw) for i in range(8)], sprites_dir / f"art{suffix}_run.png")
        pack_strip([draw("sprint", i, sw) for i in range(6)], sprites_dir / f"art{suffix}_sprint.png")
        pack_strip([draw("crouch", 0, sw), draw("crouch", 1, sw)], sprites_dir / f"art{suffix}_crouch.png")
        pack_strip([draw("jump", 0, sw), draw("jump", 1, sw)], sprites_dir / f"art{suffix}_jump.png")
        pack_strip([draw("fall", 0, sw), draw("fall", 1, sw)], sprites_dir / f"art{suffix}_fall.png")
        pack_strip([draw("melee", i, sw) for i in range(5)], sprites_dir / f"art{suffix}_melee.png")
        pack_strip([draw("skill", i, sw) for i in range(4)], sprites_dir / f"art{suffix}_skill.png")
        pack_strip([draw("hurt", 0, sw), draw("hurt", 1, sw)], sprites_dir / f"art{suffix}_hurt.png")
        pack_strip([draw("death", 0, sw)], sprites_dir / f"art{suffix}_death.png")


# ---------------------------------------------------------------------------
# 2. KIRA — Striped twin buns, glowing EMERALD chest diamond, white sleeves, green crossbow strings
# ---------------------------------------------------------------------------


def build_kira_v3(canvas_cls, pack_strip, sprites_dir: Path) -> None:
    skin = rgb(240, 196, 154)
    skin_hi = rgb(252, 218, 182)
    skin_sh = rgb(196, 146, 110)
    hair_d = rgb(34, 24, 48)
    hair_p = rgb(168, 86, 228)
    hair_p_hi = rgb(212, 138, 252)
    top = rgb(108, 44, 142)
    top_d = rgb(70, 26, 98)
    cloak = rgb(44, 36, 62)
    white_sl = rgb(232, 234, 242)
    pants = rgb(44, 34, 82)
    pants_sh = rgb(28, 22, 56)
    boot = rgb(62, 54, 86)
    boot_cuff = rgb(76, 174, 176)
    emerald = rgb(62, 240, 134)
    emerald_hi = rgb(186, 255, 212)
    eye_a = rgb(172, 84, 26)
    xbow = rgb(134, 120, 88)
    xbow_d = rgb(86, 76, 54)
    glove = rgb(36, 30, 48)

    def ripped_jeans(c, bkx, bky, bx, by, fkx, fky, fx, fy):
        # Iconic skin rips on Kira's dark navy pants!
        c.rect(fkx - 1, fky - 1, 3, 2, skin)
        c.rect(bkx - 1, bky + 2, 2, 2, skin)

    def draw(pose: str, idx: int) -> object:
        c = canvas_cls(56, 64)
        if pose == "death":
            _poly(c, [(12, 52), (36, 50), (40, 57), (14, 58)], cloak)
            _draw_stylized_head(c, 34, 44, skin, skin_sh, skin_hi)
            c.circle(35, 43, 3, hair_d)
            c.outline(OUTLINE)
            return c

        bob = (
            (9 if idx == 0 else 10)
            if pose == "crouch"
            else (1 if idx in (2, 3) else 0)
            if pose == "idle"
            else (2 if idx % 2 else 1)
            if pose == "sprint"
            else (1 if idx % 2 else 0)
            if pose == "run"
            else 0
        )
        lean = 5 if pose == "sprint" else (2 if pose in ("run", "crouch") else (3 if pose == "melee" and idx in (1, 2) else (-2 if pose == "hurt" else 0)))
        cx = 26 + lean
        hip_y = 42 + bob

        # Subtle dark scarf/hood cape flowing behind shoulders
        wave = int(math.sin(idx * 1.1) * (4 if pose == "sprint" else 3))
        trail = 18 if pose == "sprint" else (13 if pose == "run" else (10 if pose in ("jump", "fall") else 7))
        _poly(
            c,
            [
                (cx - 4, 28 + bob),
                (cx, 29 + bob),
                (cx - 5 - trail // 2, 46 + bob + wave // 2),
                (cx - 9 - trail, 49 + bob + wave),
                (cx - 10 - trail // 2, 39 + bob),
            ],
            cloak,
        )

        _draw_tall_legs_and_boots(c, cx, hip_y, pants, pants_sh, boot, boot_cuff, emerald, pose, idx, ripped_jeans)

        # Back arm (or left mini-crossbow during skill)
        sw = int(math.sin(idx * math.tau / 6.0) * 7) if pose == "sprint" else (int(math.sin(idx * 0.8) * 4) if pose == "run" else 0)
        if pose == "skill":
            recoil = -2 if idx == 1 else 0
            _limb(c, cx + 1, 30 + bob, cx + 10 + recoil, 27 + bob, white_sl, 2)
            c.rect(cx + 10 + recoil, 26 + bob, 8, 2, xbow)
            c.line(cx + 15 + recoil, 22 + bob, cx + 17 + recoil, 26 + bob, xbow_d)
            c.line(cx + 17 + recoil, 27 + bob, cx + 15 + recoil, 31 + bob, xbow_d)
            c.line(cx + 15 + recoil, 23 + bob, cx + 15 + recoil, 30 + bob, emerald)
        else:
            _limb(c, cx - 4, 30 + bob, cx - 8 + sw, 38 + bob, white_sl, 2)
            c.rect(cx - 9 + sw, 37 + bob, 4, 4, glove)
            c.line(cx - 9 + sw, 37 + bob, cx - 6 + sw, 37 + bob, emerald)  # green wrist cuff!

        # Fitted purple top + ICONIC GLOWING EMERALD-GREEN CHEST DIAMOND (from 3D screenshot 1!)
        _poly(c, [(cx - 4, 28 + bob), (cx + 4, 28 + bob), (cx + 3, 41 + bob), (cx - 3, 41 + bob)], top)
        c.rect(cx - 4, 28 + bob, 2, 12, top_d)
        c.rect(cx - 4, 27 + bob, 8, 2, cloak)  # dark collar shrug
        # Glowing green diamond gem right on chest!
        _poly(c, [(cx + 1, 29 + bob), (cx + 4, 32 + bob), (cx + 1, 35 + bob), (cx - 2, 32 + bob)], emerald)
        c.px(cx + 1, 32 + bob, emerald_hi)
        # Belt + diamond buckle
        c.rect(cx - 4, 40 + bob, 8, 2, glove)
        c.rect(cx, 40 + bob, 2, 2, rgb(146, 152, 174))

        # Neck & Head
        hx, hy = cx - (4 if pose == "sprint" else 6), 13 + bob + (1 if pose == "sprint" else 0)
        c.rect(cx - 1, 25 + bob, 3, 4, skin_sh)
        _draw_stylized_head(c, hx, hy, skin, skin_sh, skin_hi)
        _draw_face(c, hx, hy, eye_a, hair_d, blink=(pose == "idle" and idx == 4), mouth_open=(pose == "skill" and idx == 1))

        # Striped black-and-purple cat-ear twin buns + black knot bow + sweeping purple front bang!
        # Back bun
        c.circle(hx + 1, hy - 2, 4, hair_d)
        c.line(hx - 2, hy - 3, hx + 4, hy - 4, hair_p)
        c.line(hx - 2, hy - 1, hx + 4, hy - 2, hair_p_hi)
        # Front bun
        c.circle(hx + 10, hy - 2, 4, hair_d)
        c.line(hx + 7, hy - 3, hx + 13, hy - 4, hair_p)
        c.line(hx + 7, hy - 1, hx + 13, hy - 2, hair_p_hi)
        # Black center knot bow
        _poly(c, [(hx + 3, hy - 3), (hx + 6, hy - 7), (hx + 9, hy - 3)], hair_d)
        # Main crown & sweeping purple bang on left + dark curling lock on right
        _poly(c, [(hx - 1, hy + 2), (hx + 1, hy - 3), (hx + 11, hy - 2), (hx + 13, hy + 3), (hx + 6, hy + 2)], hair_d)
        _poly(c, [(hx + 7, hy - 1), (hx + 2, hy), (hx - 2, hy + 4), (hx - 3, hy + 10), (hx + 1, hy + 8), (hx + 4, hy + 3), (hx + 8, hy + 2)], hair_p)
        c.line(hx + 5, hy + 1, hx - 1, hy + 6, hair_p_hi)

        # Front arm & dual olive-bronze mini-crossbows with glowing green laser bowstrings!
        if pose == "skill":
            recoil = -2 if idx == 2 else 0
            _limb(c, cx + 2, 31 + bob, cx + 11 + recoil, 33 + bob, white_sl, 2)
            c.rect(cx + 10 + recoil, 32 + bob, 9, 2, xbow)
            c.line(cx + 16 + recoil, 27 + bob, cx + 18 + recoil, 33 + bob, xbow_d)
            c.line(cx + 18 + recoil, 33 + bob, cx + 16 + recoil, 39 + bob, xbow_d)
            c.line(cx + 16 + recoil, 28 + bob, cx + 16 + recoil, 38 + bob, emerald)
            if idx in (1, 2):
                c.circle(cx + 20, 27 + bob if idx == 1 else 33 + bob, 3, rgb(186, 255, 212, 230))
        elif pose == "melee":
            reach = 11 if idx in (1, 2) else 4
            _limb(c, cx + 2, 30 + bob, cx + 2 + reach, 30 + bob, white_sl, 2)
            c.rect(cx + 1 + reach, 29 + bob, 4, 3, glove)
            if idx in (1, 2):
                for a in range(-9, 10):
                    ax = cx + 16 + int(4 * math.cos(a * 0.17))
                    ay = 30 + bob + a
                    c.px(ax, ay, rgb(196, 108, 255, 230))
                    c.px(ax - 1, ay, rgb(244, 212, 255, 220))
        else:
            _limb(c, cx + 3, 30 + bob, cx + 8 - sw, 37 + bob, white_sl, 2)
            c.rect(cx + 7 - sw, 36 + bob, 4, 4, glove)
            c.line(cx + 7 - sw, 36 + bob, cx + 10 - sw, 36 + bob, emerald)
            # Olive-bronze mini-crossbow with green string held at hip
            c.rect(cx + 9 - sw, 37 + bob, 7, 2, xbow)
            c.line(cx + 13 - sw, 34 + bob, cx + 13 - sw, 41 + bob, emerald)

        c.outline(OUTLINE)
        return c

    pack_strip([draw("idle", i) for i in range(6)], sprites_dir / "kira_idle.png")
    pack_strip([draw("run", i) for i in range(8)], sprites_dir / "kira_run.png")
    pack_strip([draw("sprint", i) for i in range(6)], sprites_dir / "kira_sprint.png")
    pack_strip([draw("crouch", 0), draw("crouch", 1)], sprites_dir / "kira_crouch.png")
    pack_strip([draw("jump", 0), draw("jump", 1)], sprites_dir / "kira_jump.png")
    pack_strip([draw("fall", 0), draw("fall", 1)], sprites_dir / "kira_fall.png")
    pack_strip([draw("melee", i) for i in range(5)], sprites_dir / "kira_melee.png")
    pack_strip([draw("skill", i) for i in range(4)], sprites_dir / "kira_skill.png")
    pack_strip([draw("hurt", 0), draw("hurt", 1)], sprites_dir / "kira_hurt.png")
    pack_strip([draw("death", 0)], sprites_dir / "kira_death.png")


# ---------------------------------------------------------------------------
# 3. PHIL — Royal-blue hair + sculpted golden swirls, open navy longcoat w/ blue pendants, ring staff
# ---------------------------------------------------------------------------


def build_phil_v3(canvas_cls, pack_strip, sprites_dir: Path) -> None:
    skin = rgb(240, 196, 158)
    skin_hi = rgb(252, 218, 184)
    skin_sh = rgb(196, 148, 114)
    hair_g = rgb(236, 206, 92)
    hair_g_hi = rgb(254, 240, 154)
    hair_b = rgb(34, 68, 156)
    hair_bd = rgb(20, 42, 98)
    sweater = rgb(150, 44, 92)
    coat = rgb(30, 52, 102)
    coat_d = rgb(18, 32, 68)
    strap = rgb(184, 156, 114)
    pants = rgb(214, 210, 200)
    pants_sh = rgb(168, 164, 154)
    boot_cuff = rgb(138, 146, 158)
    boot_d = rgb(72, 78, 92)
    cyan = rgb(62, 196, 255)
    eye_b = rgb(48, 102, 204)
    staff_br = rgb(124, 108, 76)
    staff_d = rgb(68, 60, 48)

    def draw(pose: str, idx: int, spell_mode: str = "fire") -> object:
        c = canvas_cls(56, 64)
        if pose == "death":
            _poly(c, [(12, 52), (36, 50), (40, 57), (14, 58)], coat)
            _draw_stylized_head(c, 34, 44, skin, skin_sh, skin_hi)
            c.rect(34, 41, 10, 4, hair_g)
            c.outline(OUTLINE)
            return c

        bob = (
            (9 if idx == 0 else 10)
            if pose == "crouch"
            else (1 if idx in (2, 3) else 0)
            if pose == "idle"
            else (2 if idx % 2 else 1)
            if pose == "sprint"
            else (1 if idx % 2 else 0)
            if pose == "run"
            else 0
        )
        lean = 5 if pose == "sprint" else (2 if pose in ("run", "crouch") else (2 if pose in ("melee", "skill") and idx in (1, 2) else (-2 if pose == "hurt" else 0)))
        cx = 25 + lean
        hip_y = 42 + bob

        # Long open dark-navy mage duster coat flowing past the knees with dangling blue square pendants!
        wave = int(math.sin(idx * 1.05) * (4 if pose == "sprint" else 3))
        trail = 16 if pose == "sprint" else (11 if pose == "run" else (9 if pose in ("jump", "fall") else 6))
        hem_x = cx - 8 - trail
        hem_y = 51 + bob + wave
        _poly(
            c,
            [
                (cx - 5, 28 + bob),
                (cx + 1, 29 + bob),
                (cx - 3 - trail // 2, 51 + bob + wave // 2),
                (hem_x, hem_y),
                (cx - 9 - trail // 2, 41 + bob),
            ],
            coat,
        )
        # Dangling glowing sky-blue diamond/square pendant at coat hem (from 3D screenshot 4!)
        c.rect(hem_x - 2, hem_y, 4, 4, coat_d)
        c.rect(hem_x - 1, hem_y + 1, 2, 2, cyan)

        _draw_tall_legs_and_boots(c, cx, hip_y, pants, pants_sh, boot_d, boot_cuff, cyan, pose, idx)

        # Back arm holding purple-gold spell tablet/book!
        sw = int(math.sin(idx * math.tau / 6.0) * 6) if pose == "sprint" else (int(math.sin(idx * 0.8) * 3) if pose == "run" else 0)
        _limb(c, cx - 4, 30 + bob, cx - 8 + sw, 38 + bob, sweater, 2)
        c.rect(cx - 11 + sw, 37 + bob, 5, 6, rgb(78, 42, 118))
        c.rect(cx - 10 + sw, 38 + bob, 3, 4, rgb(186, 152, 74))

        # Burgundy-magenta sweater + white collared shirt + open navy coat lapels + diagonal tan leather strap!
        _poly(c, [(cx - 4, 28 + bob), (cx + 4, 28 + bob), (cx + 3, 41 + bob), (cx - 3, 41 + bob)], sweater)
        c.rect(cx - 5, 28 + bob, 3, 14, coat)
        c.rect(cx + 3, 29 + bob, 3, 19, coat_d)  # front longcoat flap
        c.rect(cx + 4, 48 + bob, 3, 3, coat_d)
        c.px(cx + 5, 49 + bob, cyan)  # front coat hem blue gem!
        # White shirt collar
        c.rect(cx - 1, 27 + bob, 4, 2, rgb(244, 246, 250))
        # Diagonal tan leather strap with blue crystal charm!
        c.line(cx - 2, 28 + bob, cx + 4, 37 + bob, strap)
        c.line(cx - 1, 28 + bob, cx + 4, 36 + bob, strap)
        c.rect(cx + 1, 33 + bob, 3, 3, cyan)

        # Neck & Head
        hx, hy = cx - (4 if pose == "sprint" else 6), 13 + bob + (1 if pose == "sprint" else 0)
        c.rect(cx - 1, 25 + bob, 3, 4, skin_sh)
        _draw_stylized_head(c, hx, hy, skin, skin_sh, skin_hi)
        _draw_face(c, hx, hy, eye_b, hair_bd, blink=(pose == "idle" and idx == 4), mouth_open=(pose == "skill" and idx in (1, 2)))

        # Sculpted royal-blue hair base + big dramatic curled golden-blond waves on top (3D screenshot 4!)
        _poly(c, [(hx - 3, hy + 4), (hx - 4, hy - 2), (hx + 2, hy - 5), (hx + 12, hy - 4), (hx + 14, hy + 2), (hx + 9, hy + 2), (hx + 1, hy + 4)], hair_b)
        _poly(c, [(hx - 2, hy + 1), (hx + 1, hy - 6), (hx + 10, hy - 8), (hx + 15, hy - 3), (hx + 12, hy + 1), (hx + 5, hy)], hair_g)
        # Curled golden crest swirls sticking up!
        c.line(hx + 3, hy - 7, hx + 7, hy - 10, hair_g_hi)
        c.line(hx + 8, hy - 8, hx + 12, hy - 10, hair_g_hi)
        c.line(hx + 12, hy - 6, hx + 15, hy - 7, hair_g_hi)
        # Royal blue curl tucked inside wave
        c.line(hx + 4, hy - 3, hx + 10, hy - 4, hair_b)
        c.line(hx - 4, hy + 1, hx - 6, hy - 1, hair_bd)

        # Iconic Bronze/Steel Double-Ring Circular Staff + Fire, Ice, Yellow-Cyan Energy, or Chrono-Violet/Gold Time Orb!
        if spell_mode == "ice":
            orb_out = rgb(62, 198, 255)
            orb_in = rgb(222, 252, 255)
        elif spell_mode == "energy":
            orb_out = rgb(255, 224, 58)   # Vivid solar yellow outer aura
            orb_in = rgb(72, 234, 255)    # Electric sky-blue core!
        elif spell_mode == "time":
            orb_out = rgb(172, 74, 248)   # Vivid chrono-violet outer ring
            orb_in = rgb(255, 226, 98)    # Golden clockwork core!
        else:
            orb_out = rgb(238, 92, 34)
            orb_in = rgb(255, 230, 128)

        if spell_mode == "unarmed":
            # Disarmed by Trash Monster's magnet — bare hands (no staff!)
            if pose == "melee":
                if idx in (1, 2):
                    _limb(c, cx + 3, 30 + bob, cx + 15, 29 + bob, sweater, 2)
                    c.rect(cx + 14, 28 + bob, 4, 4, skin)
                else:
                    _limb(c, cx + 3, 30 + bob, cx + 8, 33 + bob, sweater, 2)
                    c.rect(cx + 7, 32 + bob, 3, 3, skin)
            else:
                _limb(c, cx + 3, 30 + bob, cx + 8 - sw, 36 + bob, sweater, 2)
                c.rect(cx + 7 - sw, 35 + bob, 3, 3, skin)
        elif pose == "skill":
            _limb(c, cx + 3, 30 + bob, cx + 10, 28 + bob, sweater, 2)
            c.rect(cx + 9, 27 + bob, 3, 3, skin)
            _limb(c, cx + 7, 40 + bob, cx + 16, 19 + bob, staff_br, 2)
            rx, ry = cx + 18, 15 + bob
            c.circle(rx, ry, 7, staff_br, fill=False)
            c.circle(rx, ry, 5, staff_d, fill=False)
            rad = 4 if idx in (1, 2) else 2
            c.circle(rx, ry, rad, orb_out)
            c.circle(rx, ry, max(1, rad - 2), orb_in)
        elif pose == "melee":
            _limb(c, cx + 3, 30 + bob, cx + 10, 30 + bob, sweater, 2)
            _limb(c, cx + 8, 32 + bob, cx + 24, 26 + bob, staff_br, 2)
            c.circle(cx + 25, 25 + bob, 4, staff_br, fill=False)
            c.circle(cx + 25, 25 + bob, 2, orb_out)
            if idx in (1, 2):
                for a in range(-8, 9):
                    c.px(cx + 27 + int(3 * math.cos(a * 0.18)), 26 + bob + a, orb_in)
        else:
            _limb(c, cx + 3, 30 + bob, cx + 8 - sw, 35 + bob, sweater, 2)
            c.rect(cx + 7 - sw, 34 + bob, 3, 3, skin)
            _limb(c, cx + 9 - sw, 51 + bob, cx + 13 - sw, 20 + bob, staff_br, 2)
            c.rect(cx + 11 - sw, 25 + bob, 3, 4, staff_d)
            rx, ry = cx + 14 - sw, 15 + bob
            c.circle(rx, ry, 6, staff_br, fill=False)
            c.circle(rx, ry, 4, staff_d, fill=False)
            pulse = 2 if idx % 3 != 0 else 3
            c.circle(rx, ry, pulse, orb_out)
            c.px(rx, ry, orb_in)
            if spell_mode == "energy":
                c.px(rx - 4, ry - 2 + (idx % 2), orb_in)
                c.px(rx + 4, ry + 1 - (idx % 2), orb_out)
            elif spell_mode == "time":
                c.px(rx - 4, ry - 1 + (idx % 2), orb_in)
                c.px(rx + 4, ry - 1 - (idx % 2), orb_in)
                c.px(rx, ry - 4, orb_out)

        c.outline(OUTLINE)
        return c

    for suffix, mode in (("", "fire"), ("_ice", "ice"), ("_energy", "energy"), ("_time", "time"), ("_unarmed", "unarmed")):
        pack_strip([draw("idle", i, mode) for i in range(6)], sprites_dir / f"phil{suffix}_idle.png")
        pack_strip([draw("run", i, mode) for i in range(8)], sprites_dir / f"phil{suffix}_run.png")
        pack_strip([draw("sprint", i, mode) for i in range(6)], sprites_dir / f"phil{suffix}_sprint.png")
        pack_strip([draw("crouch", 0, mode), draw("crouch", 1, mode)], sprites_dir / f"phil{suffix}_crouch.png")
        pack_strip([draw("jump", 0, mode), draw("jump", 1, mode)], sprites_dir / f"phil{suffix}_jump.png")
        pack_strip([draw("fall", 0, mode), draw("fall", 1, mode)], sprites_dir / f"phil{suffix}_fall.png")
        pack_strip([draw("melee", i, mode) for i in range(5)], sprites_dir / f"phil{suffix}_melee.png")
        pack_strip([draw("skill", i, mode) for i in range(4)], sprites_dir / f"phil{suffix}_skill.png")
        pack_strip([draw("hurt", 0, mode), draw("hurt", 1, mode)], sprites_dir / f"phil{suffix}_hurt.png")
        pack_strip([draw("death", 0, mode)], sprites_dir / f"phil{suffix}_death.png")


# ---------------------------------------------------------------------------
# 4. VIC — Spiky brown hair, RED goggles w/ translucent mint-green lenses & real eyes, red harness, bronze gauntlet
# ---------------------------------------------------------------------------


def build_vic_v3(canvas_cls, pack_strip, sprites_dir: Path) -> None:
    skin = rgb(238, 192, 152)
    skin_hi = rgb(252, 214, 178)
    skin_sh = rgb(194, 146, 110)
    hair_br = rgb(72, 46, 36)
    hair_d = rgb(44, 28, 22)
    hair_hi = rgb(104, 72, 54)
    vest = rgb(166, 170, 150)
    vest_sh = rgb(120, 124, 108)
    shirt_y = rgb(214, 178, 68)
    red_strap = rgb(212, 68, 50)
    red_glove = rgb(196, 58, 46)
    pauldron = rgb(76, 80, 48)
    pants = rgb(100, 124, 102)
    pants_sh = rgb(70, 90, 74)
    boot_br = rgb(88, 76, 52)
    boot_d = rgb(58, 50, 36)
    glow = rgb(234, 232, 86)
    goggle_red = rgb(206, 58, 44)
    goggle_metal = rgb(72, 66, 56)
    lens_mint = rgb(156, 234, 184)
    lens_bright = rgb(214, 255, 226)
    gaunt = rgb(84, 80, 50)
    gaunt_hi = rgb(122, 114, 68)

    def knee_pads(c, bkx, bky, bx, by, fkx, fky, fx, fy):
        # Iconic olive knee pads with bright RED straps on both legs!
        c.rect(fkx - 2, fky - 2, 5, 4, red_strap)
        c.rect(fkx - 1, fky - 1, 3, 3, pauldron)
        c.rect(bkx - 2, bky - 2, 4, 3, red_strap)
        c.rect(bkx - 1, bky - 1, 2, 2, pauldron)

    def draw(pose: str, idx: int) -> object:
        c = canvas_cls(56, 64)
        if pose == "death":
            _poly(c, [(12, 52), (36, 50), (40, 57), (14, 58)], vest_sh)
            _draw_stylized_head(c, 34, 44, skin, skin_sh, skin_hi)
            c.circle(40, 49, 4, goggle_red)
            c.circle(40, 49, 2, lens_mint)
            c.outline(OUTLINE)
            return c

        bob = (
            (9 if idx == 0 else 10)
            if pose == "crouch"
            else (1 if idx in (2, 3) else 0)
            if pose == "idle"
            else (2 if idx % 2 else 1)
            if pose == "sprint"
            else (1 if idx % 2 else 0)
            if pose == "run"
            else 0
        )
        lean = 5 if pose == "sprint" else (2 if pose in ("run", "crouch") else (3 if pose == "melee" and idx in (1, 2) else (-2 if pose == "hurt" else 0)))
        cx = 26 + lean
        hip_y = 42 + bob

        _draw_tall_legs_and_boots(c, cx, hip_y, pants, pants_sh, boot_d, boot_br, glow, pose, idx, knee_pads)

        # Back arm (yellow sleeve + bright RED engineer glove from 3D screenshot 2!)
        sw = int(math.sin(idx * math.tau / 6.0) * 7) if pose == "sprint" else (int(math.sin(idx * 0.8) * 4) if pose == "run" else 0)
        _limb(c, cx - 4, 30 + bob, cx - 9 + sw, 38 + bob, shirt_y, 2)
        c.rect(cx - 12 + sw, 37 + bob, 5, 5, red_glove)

        # Cream-olive utility vest over yellow shirt + dark-olive right shoulder pauldron + bold RED harness!
        _poly(c, [(cx - 5, 28 + bob), (cx + 5, 28 + bob), (cx + 4, 41 + bob), (cx - 4, 41 + bob)], vest)
        c.rect(cx - 1, 28 + bob, 3, 12, shirt_y)  # yellow under-shirt center V
        c.rect(cx - 5, 28 + bob, 2, 13, vest_sh)
        # Dark olive armored pauldron on shoulder
        c.rect(cx - 6, 27 + bob, 5, 4, pauldron)
        # Bold bright RED double chest harness straps + belt
        c.line(cx - 3, 28 + bob, cx - 3, 36 + bob, red_strap)
        c.line(cx - 2, 28 + bob, cx - 2, 36 + bob, red_strap)
        c.line(cx + 3, 28 + bob, cx + 3, 36 + bob, red_strap)
        c.rect(cx - 4, 35 + bob, 9, 2, red_strap)
        c.rect(cx, 35 + bob, 2, 2, rgb(186, 192, 198))  # metallic buckle

        # Neck & Head
        hx, hy = cx - (4 if pose == "sprint" else 6), 13 + bob + (1 if pose == "sprint" else 0)
        c.rect(cx - 1, 25 + bob, 3, 4, skin_sh)
        _draw_stylized_head(c, hx, hy, skin, skin_sh, skin_hi)

        # Sleek swept-up spiky dark-brown hair tufts (matching 3D screenshot 2!)
        _poly(
            c,
            [
                (hx - 1, hy + 4),
                (hx - 2, hy - 2),
                (hx + 2, hy - 8),
                (hx + 5, hy - 6),
                (hx + 8, hy - 9),
                (hx + 11, hy - 5),
                (hx + 14, hy - 2),
                (hx + 13, hy + 3),
                (hx + 8, hy + 1),
                (hx + 2, hy + 2),
            ],
            hair_br,
        )
        c.line(hx + 2, hy - 6, hx + 4, hy - 2, hair_hi)
        c.line(hx + 7, hy - 7, hx + 9, hy - 2, hair_hi)
        c.rect(hx - 1, hy + 1, 2, 3, hair_d)

        # ICONIC RED-RIMMED ROUND GOGGLES — perfectly symmetrical matching lenses & eyes!
        scan = (pose == "idle" and idx == 3) or (pose == "melee" and idx in (1, 2)) or pose == "skill"
        glass = lens_bright if scan else lens_mint
        # Red strap on side + symmetric red upper goggle frame & bridge
        c.rect(hx - 1, hy + 6, 3, 2, goggle_red)
        c.rect(hx + 7, hy + 6, 3, 2, goggle_red)
        c.line(hx + 2, hy + 4, hx + 14, hy + 4, goggle_red)

        # Left lens & Right lens — EXACT same radius (3px rim, 2px translucent mint glass) & matching eyes!
        for lx in (hx + 5, hx + 12):
            c.circle(lx, hy + 7, 3, goggle_metal)
            c.px(lx, hy + 4, goggle_red)
            c.px(lx - 1, hy + 4, goggle_red)
            c.px(lx + 1, hy + 4, goggle_red)
            c.circle(lx, hy + 7, 2, glass)
            # Symmetric green-tinted iris + pupil + bright glass glint inside BOTH lenses
            c.rect(lx, hy + 6, 2, 2, rgb(62, 162, 114))
            c.px(lx + 1, hy + 7, OUTLINE)
            c.px(lx - 1, hy + 6, rgb(255, 255, 255))

        # Confident friendly smile
        c.line(hx + 7, hy + 11, hx + 10, hy + 10, rgb(118, 62, 52))

        # Front arm: Sleek dark-olive & bronze mechanical forearm gauntlet with glowing yellow lights!
        if pose == "melee":
            reach = 12 if idx in (1, 2) else 5
            _limb(c, cx + 3, 30 + bob, cx + 3 + reach, 30 + bob, shirt_y, 2)
            gx = cx + 2 + reach
            gy = 26 + bob
            _poly(c, [(gx, gy), (gx + 9, gy - 1), (gx + 11, gy + 3), (gx + 10, gy + 8), (gx + 1, gy + 8)], gaunt)
            c.rect(gx + 1, gy + 1, 7, 2, gaunt_hi)
            c.rect(gx + 3, gy + 3, 3, 3, glow)
            if idx in (1, 2):
                c.circle(gx + 11, gy + 4, 5, rgb(138, 242, 92, 220), fill=False)
                c.circle(gx + 11, gy + 4, 3, rgb(232, 255, 164, 230))
        else:
            _limb(c, cx + 3, 30 + bob, cx + 6 - sw, 34 + bob, shirt_y, 2)
            gx, gy = cx + 4 - sw, 32 + bob
            _poly(c, [(gx, gy), (gx + 7, gy), (gx + 8, gy + 8), (gx + 1, gy + 9)], gaunt)
            c.rect(gx + 1, gy + 1, 5, 2, gaunt_hi)
            c.px(gx + 3, gy + 4, glow)
            c.px(gx + 5, gy + 4, glow)
            c.rect(gx + 3, gy + 6, 3, 2, glow)

        c.outline(OUTLINE)
        return c

    pack_strip([draw("idle", i) for i in range(6)], sprites_dir / "vic_idle.png")
    pack_strip([draw("run", i) for i in range(8)], sprites_dir / "vic_run.png")
    pack_strip([draw("sprint", i) for i in range(6)], sprites_dir / "vic_sprint.png")
    pack_strip([draw("crouch", 0), draw("crouch", 1)], sprites_dir / "vic_crouch.png")
    pack_strip([draw("jump", 0), draw("jump", 1)], sprites_dir / "vic_jump.png")
    pack_strip([draw("fall", 0), draw("fall", 1)], sprites_dir / "vic_fall.png")
    pack_strip([draw("melee", i) for i in range(5)], sprites_dir / "vic_melee.png")
    pack_strip([draw("skill", i) for i in range(4)], sprites_dir / "vic_skill.png")
    pack_strip([draw("hurt", 0), draw("hurt", 1)], sprites_dir / "vic_hurt.png")
    pack_strip([draw("death", 0)], sprites_dir / "vic_death.png")


# ---------------------------------------------------------------------------
# 5. MASHA (NOT Ilya!) — Black hair w/ mint-teal streak, glowing green monocle, white longcoat, electric guitar!
# ---------------------------------------------------------------------------


def build_masha_v3(canvas_cls, pack_strip, sprites_dir: Path) -> None:
    skin = rgb(232, 184, 146)
    skin_hi = rgb(246, 206, 170)
    skin_sh = rgb(188, 138, 104)
    hair_d = rgb(28, 28, 34)
    hair_hi = rgb(52, 54, 62)
    mint_hair = rgb(44, 188, 144)
    mint_hi = rgb(118, 238, 194)
    coat = rgb(232, 228, 218)
    coat_sh = rgb(188, 182, 172)
    shirt_m = rgb(146, 172, 142)
    pants = rgb(22, 52, 62)
    pants_sh = rgb(14, 34, 42)
    strap = rgb(186, 182, 172)
    boot = rgb(174, 166, 198)
    boot_cuff = rgb(128, 176, 180)
    clef = rgb(62, 56, 98)
    glove = rgb(212, 208, 202)
    monocle = rgb(146, 218, 106)
    monocle_hi = rgb(212, 255, 174)
    guitar_br = rgb(138, 114, 62)
    guitar_d = rgb(86, 70, 38)
    guitar_g = rgb(48, 198, 92)
    eye_v = rgb(56, 52, 118)

    def masha_leg_details(c, bkx, bky, bx, by, fkx, fky, fx, fy):
        # Cream thigh strap + musical clef badge on lavender boots!
        c.line(fkx - 2, fky - 3, fkx + 2, fky - 3, strap)
        c.px(fx + 1, fy - 1, clef)
        c.px(bx + 1, by - 1, clef)

    def draw(pose: str, idx: int) -> object:
        c = canvas_cls(56, 64)
        if pose == "death":
            _poly(c, [(12, 52), (36, 50), (40, 57), (14, 58)], coat_sh)
            _draw_stylized_head(c, 34, 44, skin, skin_sh, skin_hi)
            c.rect(35, 42, 8, 4, hair_d)
            c.rect(37, 41, 3, 3, mint_hair)
            c.outline(OUTLINE)
            return c

        bob = (
            (9 if idx == 0 else 10)
            if pose == "crouch"
            else (1 if idx in (2, 3) else 0)
            if pose == "idle"
            else (2 if idx % 2 else 1)
            if pose == "sprint"
            else (1 if idx % 2 else 0)
            if pose == "run"
            else 0
        )
        lean = 5 if pose == "sprint" else (2 if pose in ("run", "crouch") else (3 if pose == "melee" and idx in (1, 2) else (-2 if pose == "hurt" else 0)))
        cx = 26 + lean
        hip_y = 42 + bob

        # Long asymmetric white coattail flowing behind Masha!
        wave = int(math.sin(idx * 1.05) * (4 if pose == "sprint" else 2))
        trail = 15 if pose == "sprint" else (11 if pose == "run" else 7)
        _poly(
            c,
            [
                (cx - 4, 30 + bob),
                (cx + 1, 31 + bob),
                (cx - 4 - trail // 2, 52 + bob + wave // 2),
                (cx - 8 - trail, 53 + bob + wave),
                (cx - 8 - trail // 2, 42 + bob),
            ],
            coat_sh,
        )

        _draw_tall_legs_and_boots(c, cx, hip_y, pants, pants_sh, boot, boot_cuff, clef, pose, idx, masha_leg_details)

        # Back arm
        sw = int(math.sin(idx * math.tau / 6.0) * 6) if pose == "sprint" else (int(math.sin(idx * 0.8) * 3) if pose == "run" else 0)
        _limb(c, cx - 4, 30 + bob, cx - 8 + sw, 37 + bob, coat_sh, 2)
        c.rect(cx - 9 + sw, 36 + bob, 4, 4, glove)
        c.line(cx - 9 + sw, 36 + bob, cx - 6 + sw, 36 + bob, boot_cuff)

        # Stylish white collared moto-jacket over soft sage-mint turtleneck!
        _poly(c, [(cx - 5, 28 + bob), (cx + 5, 28 + bob), (cx + 4, 41 + bob), (cx - 4, 41 + bob)], coat)
        c.rect(cx - 5, 28 + bob, 2, 13, coat_sh)
        # Flared high white collar + mint shirt V-neck
        _poly(c, [(cx - 5, 26 + bob), (cx - 2, 29 + bob), (cx - 4, 29 + bob)], coat)
        _poly(c, [(cx + 5, 26 + bob), (cx + 2, 29 + bob), (cx + 4, 29 + bob)], coat)
        c.rect(cx - 1, 27 + bob, 3, 5, shirt_m)
        c.line(cx + 2, 30 + bob, cx + 2, 40 + bob, coat_sh)  # asymmetric zipper

        # Neck & Head
        hx, hy = cx - (4 if pose == "sprint" else 6), 13 + bob + (1 if pose == "sprint" else 0)
        c.rect(cx - 1, 25 + bob, 3, 4, skin_sh)
        _draw_stylized_head(c, hx, hy, skin, skin_sh, skin_hi)

        # Face: dark violet-blue near eye + ICONIC GLOWING LIME-GREEN MONOCLE VISOR over far eye!
        c.line(hx + 4, hy + 4, hx + 8, hy + 4, hair_d)
        c.line(hx + 10, hy + 4, hx + 13, hy + 4, hair_d)
        if pose == "idle" and idx == 4:
            c.line(hx + 4, hy + 7, hx + 8, hy + 7, OUTLINE)
        else:
            c.rect(hx + 4, hy + 6, 4, 3, rgb(248, 248, 252))
            c.rect(hx + 6, hy + 6, 2, 3, eye_v)
            c.px(hx + 7, hy + 7, OUTLINE)
            c.px(hx + 5, hy + 6, rgb(255, 255, 255))
        # Glowing green oval tech-monocle lens on front eye (matching photo!)
        c.rect(hx + 9, hy + 5, 5, 4, monocle)
        c.rect(hx + 10, hy + 6, 3, 2, monocle_hi)
        c.px(hx + 12, hy + 7, rgb(52, 138, 62))
        c.line(hx + 7, hy + 11, hx + 10, hy + 11, rgb(148, 64, 68))

        # Short dark hair with bold upward swept crest & BRIGHT MINT-TEAL front streak (from photo!)
        _poly(
            c,
            [
                (hx - 2, hy + 6),
                (hx - 2, hy),
                (hx + 1, hy - 6),
                (hx + 6, hy - 10),
                (hx + 8, hy - 5),
                (hx + 12, hy - 3),
                (hx + 13, hy + 3),
                (hx + 8, hy + 2),
                (hx + 1, hy + 3),
            ],
            hair_d,
        )
        c.line(hx + 5, hy - 8, hx + 7, hy - 3, hair_hi)
        # Signature curved mint-teal hair lock on crest!
        _poly(c, [(hx, hy - 1), (hx + 1, hy - 6), (hx + 5, hy - 8), (hx + 4, hy - 2)], mint_hair)
        c.line(hx + 2, hy - 6, hx + 4, hy - 3, mint_hi)
        # Small white ear-comm piece
        c.rect(hx - 1, hy + 6, 2, 3, coat)

        # Front arm & BRONZE-GOLD SCI-FI ELECTRIC GUITAR with glowing emerald green soundhole!
        if pose == "melee":
            # Dramatic guitar swing forward with glowing mint sonic wave arc!
            if idx == 0:
                _limb(c, cx + 2, 30 + bob, cx - 2, 23 + bob, coat, 2)
                _limb(c, cx - 3, 24 + bob, cx - 10, 12 + bob, guitar_br, 3)
            elif idx in (1, 2):
                _limb(c, cx + 3, 30 + bob, cx + 11, 30 + bob, coat, 2)
                c.rect(cx + 10, 29 + bob, 4, 4, glove)
                # Guitar body swung horizontally forward!
                c.rect(cx + 12, 26 + bob, 10, 8, guitar_br)
                c.circle(cx + 17, 30 + bob, 3, guitar_g)
                c.line(cx + 21, 29 + bob, cx + 27, 29 + bob, guitar_d)
                # Glowing mint-green musical sonic shockwave!
                for a in range(-10, 11):
                    ax = cx + 24 + int(4 * math.cos(a * 0.14))
                    c.px(ax, 30 + bob + a, rgb(76, 238, 178, 230))
                    c.px(ax - 1, 30 + bob + a, rgb(212, 255, 236, 215))
            else:
                _limb(c, cx + 3, 30 + bob, cx + 9, 34 + bob, coat, 2)
                c.rect(cx + 8, 33 + bob, 8, 5, guitar_br)
                c.circle(cx + 11, 35 + bob, 2, guitar_g)
        else:
            # Carrying her electric guitar diagonally across front hip (exactly like reference photo!)
            _limb(c, cx + 3, 30 + bob, cx + 7 - sw // 2, 36 + bob, coat, 2)
            gx, gy = cx + 1 - sw // 2, 34 + bob
            # Guitar body + glowing emerald ring + angled fretboard neck!
            c.rect(gx - 2, gy, 9, 7, guitar_br)
            c.box(gx - 2, gy, 9, 7, guitar_d)
            c.circle(gx + 2, gy + 3, 2, guitar_g)
            _limb(c, gx + 6, gy + 2, gx + 17, gy - 4, guitar_d, 2)
            c.line(gx + 6, gy + 2, gx + 16, gy - 3, guitar_br)
            # Gloved hand strumming guitar
            c.rect(gx + 3, gy + 2, 4, 4, glove)
            c.line(gx + 3, gy + 2, gx + 6, gy + 2, boot_cuff)

        c.outline(OUTLINE)
        return c

    pack_strip([draw("idle", i) for i in range(6)], sprites_dir / "masha_idle.png")
    pack_strip([draw("run", i) for i in range(8)], sprites_dir / "masha_run.png")
    pack_strip([draw("sprint", i) for i in range(6)], sprites_dir / "masha_sprint.png")
    pack_strip([draw("crouch", 0), draw("crouch", 1)], sprites_dir / "masha_crouch.png")
    pack_strip([draw("jump", 0), draw("jump", 1)], sprites_dir / "masha_jump.png")
    pack_strip([draw("fall", 0), draw("fall", 1)], sprites_dir / "masha_fall.png")
    pack_strip([draw("melee", i) for i in range(5)], sprites_dir / "masha_melee.png")
    pack_strip([draw("skill", i) for i in range(4)], sprites_dir / "masha_skill.png")
    pack_strip([draw("hurt", 0), draw("hurt", 1)], sprites_dir / "masha_hurt.png")
    pack_strip([draw("death", 0)], sprites_dir / "masha_death.png")
