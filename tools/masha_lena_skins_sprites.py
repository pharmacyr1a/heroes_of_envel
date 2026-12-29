"""Generates all custom 16-bit pixel-art skin spritesheets for Masha (2 skins) and Lena (3 skins,
including full 10-animation playable Salamander!).

Saves into `assets/sprites/skins/`:
  Masha:
    1. masha_swamp    — Swamp Masha (all turquoise/mint replaced with mossy swamp olive-green)
    2. masha_alpine   — Alpine Masha (fur-trimmed winter parka, knit pom-pom hat, alpine scarf, snow boots, frost guitar)
  Lena (+ `_unarmed` variants for every Lena skin!):
    1. lena_swamp     — Swamp Lena (all turquoise replaced with swamp olive-green)
    2. lena_alpine    — Alpine Lena (fur-trimmed winter mountain parka, Nordic winter hat, snow boots, frost guitar)
    3. lena_salamander — Playable Salamander (authentic Shadow Lizard texture & palette animated across ALL 10 hero poses!)
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools.build_assets import Canvas, pack_strip
from tools.hero_sprites import (
    OUTLINE,
    _draw_stylized_head,
    _draw_tall_legs_and_boots,
    _limb,
    _poly,
    rgb,
)

SKINS_DIR = ROOT / "assets" / "sprites" / "skins"


def _pack_10(draw_fn, prefix: str) -> None:
    SKINS_DIR.mkdir(parents=True, exist_ok=True)
    pack_strip([draw_fn("idle", i) for i in range(6)], SKINS_DIR / f"{prefix}_idle.png")
    pack_strip([draw_fn("run", i) for i in range(8)], SKINS_DIR / f"{prefix}_run.png")
    pack_strip([draw_fn("sprint", i) for i in range(6)], SKINS_DIR / f"{prefix}_sprint.png")
    pack_strip([draw_fn("crouch", 0), draw_fn("crouch", 1)], SKINS_DIR / f"{prefix}_crouch.png")
    pack_strip([draw_fn("jump", 0), draw_fn("jump", 1)], SKINS_DIR / f"{prefix}_jump.png")
    pack_strip([draw_fn("fall", 0), draw_fn("fall", 1)], SKINS_DIR / f"{prefix}_fall.png")
    pack_strip([draw_fn("melee", i) for i in range(5)], SKINS_DIR / f"{prefix}_melee.png")
    pack_strip([draw_fn("skill", i) for i in range(4)], SKINS_DIR / f"{prefix}_skill.png")
    pack_strip([draw_fn("hurt", 0), draw_fn("hurt", 1)], SKINS_DIR / f"{prefix}_hurt.png")
    pack_strip([draw_fn("death", 0)], SKINS_DIR / f"{prefix}_death.png")


def _pose_bob_lean(pose: str, idx: int) -> tuple[int, int]:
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
    lean = (
        5
        if pose == "sprint"
        else (2 if pose in ("run", "crouch") else (3 if pose == "melee" and idx in (1, 2) else (-2 if pose == "hurt" else 0)))
    )
    return bob, lean


# ---------------------------------------------------------------------------
# MASHA SKINS (masha_swamp, masha_alpine)
# ---------------------------------------------------------------------------


def _draw_masha_skin(skin_key: str, pose: str, idx: int) -> Canvas:
    c = Canvas(56, 64)
    skin, skin_hi, skin_sh = rgb(232, 184, 146), rgb(246, 206, 170), rgb(188, 138, 104)
    hair_d, hair_hi = rgb(28, 28, 34), rgb(52, 54, 62)
    eye_v = rgb(56, 52, 118)

    if skin_key == "masha_swamp":
        # All turquoise/mint replaced with rich mossy swamp olive-green!
        accent_hair, accent_hi = rgb(94, 124, 52), rgb(146, 176, 82)
        coat, coat_sh = rgb(224, 224, 204), rgb(174, 174, 148)
        shirt_m = rgb(104, 128, 64)
        pants, pants_sh = rgb(44, 58, 30), rgb(28, 38, 18)
        strap = rgb(166, 170, 136)
        boot, boot_cuff = rgb(124, 136, 94), rgb(96, 124, 56)
        clef = rgb(62, 74, 38)
        glove = rgb(198, 202, 178)
        monocle, monocle_hi = rgb(118, 152, 62), rgb(178, 212, 104)
        guitar_br, guitar_d, guitar_g = rgb(124, 106, 56), rgb(76, 64, 34), rgb(114, 152, 58)
        wave_a, wave_b = rgb(122, 158, 66, 220), rgb(196, 224, 128, 210)
    else:  # masha_alpine
        accent_hair, accent_hi = rgb(54, 198, 162), rgb(138, 242, 212)
        coat, coat_sh = rgb(238, 242, 250), rgb(194, 206, 224)  # Snowy alpine parka!
        shirt_m = rgb(62, 136, 152)
        pants, pants_sh = rgb(38, 64, 86), rgb(24, 42, 60)
        strap = rgb(242, 246, 252)
        boot, boot_cuff = rgb(102, 74, 52), rgb(242, 246, 252)  # Fur-topped winter boots
        clef = rgb(88, 196, 232)
        glove = rgb(94, 114, 136)
        monocle, monocle_hi = rgb(126, 226, 148), rgb(216, 255, 226)
        guitar_br, guitar_d, guitar_g = rgb(146, 116, 72), rgb(88, 68, 42), rgb(118, 228, 252)
        wave_a, wave_b = rgb(148, 228, 255, 230), rgb(238, 250, 255, 220)

    if pose == "death":
        _poly(c, [(12, 52), (36, 50), (40, 57), (14, 58)], coat_sh)
        _draw_stylized_head(c, 34, 44, skin, skin_sh, skin_hi)
        c.rect(35, 42, 8, 4, hair_d)
        c.rect(37, 41, 3, 3, accent_hair)
        c.outline(OUTLINE)
        return c

    bob, lean = _pose_bob_lean(pose, idx)
    cx = 26 + lean
    hip_y = 42 + bob

    wave = int(math.sin(idx * 1.05) * (4 if pose == "sprint" else 2))
    trail = 15 if pose == "sprint" else (11 if pose == "run" else 7)
    if skin_key == "masha_alpine":
        # Fluttering winter scarf + snow-trimmed coat back
        _poly(c, [(cx - 4, 28 + bob), (cx, 29 + bob), (cx - 6 - trail // 2, 38 + bob + wave // 2), (cx - 10 - trail, 40 + bob + wave), (cx - 8 - trail // 2, 34 + bob)], rgb(72, 178, 192))
        c.line(cx - 7 - trail // 2, 37 + bob + wave // 2, cx - 9 - trail, 39 + bob + wave, rgb(246, 218, 108))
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

    def leg_det(cv, bkx, bky, bx, by, fkx, fky, fx, fy):
        if skin_key == "masha_alpine":
            cv.rect(fx - 2, fy - 3, 5, 2, rgb(244, 248, 254))
            cv.rect(bx - 2, by - 3, 5, 2, rgb(244, 248, 254))
        else:
            cv.line(fkx - 2, fky - 3, fkx + 2, fky - 3, strap)
            cv.px(fx + 1, fy - 1, clef)
            cv.px(bx + 1, by - 1, clef)

    _draw_tall_legs_and_boots(c, cx, hip_y, pants, pants_sh, boot, boot_cuff, clef, pose, idx, leg_det)

    sw = int(math.sin(idx * math.tau / 6.0) * 6) if pose == "sprint" else (int(math.sin(idx * 0.8) * 3) if pose == "run" else 0)
    _limb(c, cx - 4, 30 + bob, cx - 8 + sw, 37 + bob, coat_sh, 2)
    c.rect(cx - 9 + sw, 36 + bob, 4, 4, glove)
    c.line(cx - 9 + sw, 36 + bob, cx - 6 + sw, 36 + bob, boot_cuff)

    # Torso
    _poly(c, [(cx - 5, 28 + bob), (cx + 5, 28 + bob), (cx + 4, 41 + bob), (cx - 4, 41 + bob)], coat)
    c.rect(cx - 5, 28 + bob, 2, 13, coat_sh)
    if skin_key == "masha_alpine":
        c.rect(cx - 5, 26 + bob, 10, 3, rgb(246, 250, 255))  # Fluffy fur collar
        c.rect(cx - 4, 39 + bob, 9, 2, rgb(72, 178, 192))    # Nordic teal hem band
        c.rect(cx - 1, 29 + bob, 3, 9, shirt_m)
    else:
        _poly(c, [(cx - 5, 26 + bob), (cx - 2, 29 + bob), (cx - 4, 29 + bob)], coat)
        _poly(c, [(cx + 5, 26 + bob), (cx + 2, 29 + bob), (cx + 4, 29 + bob)], coat)
        c.rect(cx - 1, 27 + bob, 3, 5, shirt_m)
        c.line(cx + 2, 30 + bob, cx + 2, 40 + bob, coat_sh)

    # Head & face
    hx, hy = cx - (4 if pose == "sprint" else 6), 13 + bob + (1 if pose == "sprint" else 0)
    c.rect(cx - 1, 25 + bob, 3, 4, skin_sh)
    _draw_stylized_head(c, hx, hy, skin, skin_sh, skin_hi)

    c.line(hx + 4, hy + 4, hx + 8, hy + 4, hair_d)
    c.line(hx + 10, hy + 4, hx + 13, hy + 4, hair_d)
    if pose == "idle" and idx == 4:
        c.line(hx + 4, hy + 7, hx + 8, hy + 7, OUTLINE)
    else:
        c.rect(hx + 4, hy + 6, 4, 3, rgb(248, 248, 252))
        c.rect(hx + 6, hy + 6, 2, 3, eye_v)
        c.px(hx + 7, hy + 7, OUTLINE)
        c.px(hx + 5, hy + 6, rgb(255, 255, 255))
    c.rect(hx + 9, hy + 5, 5, 4, monocle)
    c.rect(hx + 10, hy + 6, 3, 2, monocle_hi)
    c.px(hx + 12, hy + 7, rgb(52, 128, 62))
    c.line(hx + 7, hy + 11, hx + 10, hy + 11, rgb(148, 64, 68))

    if skin_key == "masha_alpine":
        # Warm knit winter hat w/ pom-pom + peeking dark & mint lock!
        _poly(c, [(hx - 2, hy + 2), (hx, hy - 5), (hx + 11, hy - 5), (hx + 13, hy + 2)], rgb(62, 148, 168))
        c.rect(hx - 2, hy, 15, 3, rgb(244, 248, 254))
        for gx in range(hx - 1, hx + 12, 3):
            c.px(gx, hy + 1, rgb(242, 206, 86))
        c.circle(hx + 6, hy - 7, 3, rgb(246, 250, 255))
        _poly(c, [(hx - 1, hy + 2), (hx - 3, hy + 7), (hx + 1, hy + 6)], accent_hair)
    else:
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
        _poly(c, [(hx, hy - 1), (hx + 1, hy - 6), (hx + 5, hy - 8), (hx + 4, hy - 2)], accent_hair)
        c.line(hx + 2, hy - 6, hx + 4, hy - 3, accent_hi)
        c.rect(hx - 1, hy + 6, 2, 3, coat)

    # Front arm & guitar
    if pose == "melee":
        if idx == 0:
            _limb(c, cx + 2, 30 + bob, cx - 2, 23 + bob, coat, 2)
            _limb(c, cx - 3, 24 + bob, cx - 10, 12 + bob, guitar_br, 3)
        elif idx in (1, 2):
            _limb(c, cx + 3, 30 + bob, cx + 11, 30 + bob, coat, 2)
            c.rect(cx + 10, 29 + bob, 4, 4, glove)
            c.rect(cx + 12, 26 + bob, 10, 8, guitar_br)
            c.circle(cx + 17, 30 + bob, 3, guitar_g)
            c.line(cx + 21, 29 + bob, cx + 27, 29 + bob, guitar_d)
            for a in range(-10, 11):
                ax = cx + 24 + int(4 * math.cos(a * 0.14))
                c.px(ax, 30 + bob + a, wave_a)
                c.px(ax - 1, 30 + bob + a, wave_b)
        else:
            _limb(c, cx + 3, 30 + bob, cx + 9, 34 + bob, coat, 2)
            c.rect(cx + 8, 33 + bob, 8, 5, guitar_br)
            c.circle(cx + 11, 35 + bob, 2, guitar_g)
    else:
        _limb(c, cx + 3, 30 + bob, cx + 7 - sw // 2, 36 + bob, coat, 2)
        gx, gy = cx + 1 - sw // 2, 34 + bob
        c.rect(gx - 2, gy, 9, 7, guitar_br)
        c.box(gx - 2, gy, 9, 7, guitar_d)
        c.circle(gx + 2, gy + 3, 2, guitar_g)
        _limb(c, gx + 6, gy + 2, gx + 17, gy - 4, guitar_d, 2)
        c.line(gx + 6, gy + 2, gx + 16, gy - 3, guitar_br)
        c.rect(gx + 3, gy + 2, 4, 4, glove)
        c.line(gx + 3, gy + 2, gx + 6, gy + 2, boot_cuff)

    c.outline(OUTLINE)
    return c


# ---------------------------------------------------------------------------
# LENA SKINS (lena_swamp, lena_alpine)
# ---------------------------------------------------------------------------


def _draw_lena_skin(skin_key: str, pose: str, idx: int, unarmed: bool = False) -> Canvas:
    c = Canvas(56, 64)
    skin, skin_hi, skin_sh = rgb(236, 198, 168), rgb(250, 218, 188), rgb(194, 152, 122)
    hair_main, hair_hi, hair_sh = rgb(224, 222, 186), rgb(248, 246, 224), rgb(168, 174, 142)
    eye_br = rgb(118, 66, 44)

    if skin_key == "lena_swamp":
        # All turquoise replaced with rich swamp olive-green!
        clip_c, clip_hi = rgb(94, 126, 52), rgb(148, 180, 84)
        jacket, jacket_hi, jacket_dk = rgb(36, 44, 34), rgb(62, 74, 54), rgb(20, 26, 18)
        teal, teal_hi = rgb(88, 118, 48), rgb(134, 168, 76)
        mono_g, mono_hi = rgb(116, 154, 58), rgb(186, 220, 112)
        guitar_br, guitar_d = rgb(134, 118, 62), rgb(82, 72, 38)
        guitar_g, guitar_ghi = rgb(118, 156, 58), rgb(194, 228, 122)
        wave_a, wave_b = rgb(122, 162, 66, 225), rgb(198, 228, 134, 215)
    else:  # lena_alpine
        clip_c, clip_hi = rgb(104, 214, 236), rgb(208, 248, 255)
        jacket, jacket_hi, jacket_dk = rgb(44, 86, 98), rgb(72, 126, 142), rgb(24, 52, 62)
        teal, teal_hi = rgb(104, 74, 52), rgb(136, 98, 68)  # Warm fur-lined alpine winter boots
        mono_g, mono_hi = rgb(78, 226, 168), rgb(204, 255, 234)
        guitar_br, guitar_d = rgb(156, 128, 76), rgb(94, 76, 44)
        guitar_g, guitar_ghi = rgb(116, 228, 252), rgb(232, 252, 255)
        wave_a, wave_b = rgb(146, 228, 255, 230), rgb(236, 250, 255, 220)

    if pose == "death":
        _poly(c, [(12, 52), (36, 50), (40, 57), (14, 58)], jacket_dk)
        _draw_stylized_head(c, 34, 44, skin, skin_sh, skin_hi)
        _poly(c, [(32, 42), (42, 38), (44, 44)], hair_main)
        c.rect(36, 40, 3, 2, clip_c)
        c.outline(OUTLINE)
        return c

    bob, lean = _pose_bob_lean(pose, idx)
    cx = 26 + lean
    hip_y = 42 + bob

    if pose == "run":
        ph = idx * math.tau / 8.0
        f_off, b_off = int(math.sin(ph) * 7), int(math.sin(ph + math.pi) * 7)
        fl, bl = (2 if math.cos(ph) < 0 else 0), (2 if math.cos(ph + math.pi) < 0 else 0)
    elif pose == "sprint":
        ph = idx * math.tau / 6.0
        f_off, b_off = int(math.sin(ph) * 9), int(math.sin(ph + math.pi) * 9)
        fl, bl = (3 if math.cos(ph) < 0 else 0), (3 if math.cos(ph + math.pi) < 0 else 0)
    elif pose in ("jump", "fall"):
        f_off, b_off = (5, -5) if pose == "jump" else (-3, 5)
        fl, bl = (3, 1) if pose == "jump" else (0, 2)
    elif pose == "crouch":
        f_off, b_off, fl, bl = 3, -4, 0, 0
    else:
        f_off, b_off, fl, bl = 3, -3, 0, 0

    # Alpine scarf trailing behind Lena
    if skin_key == "lena_alpine":
        wave = int(math.sin(idx * 1.1) * (4 if pose == "sprint" else 2))
        trail = 14 if pose == "sprint" else (10 if pose == "run" else 6)
        _poly(c, [(cx - 4, 28 + bob), (cx, 29 + bob), (cx - 6 - trail // 2, 38 + bob + wave // 2), (cx - 10 - trail, 40 + bob + wave), (cx - 8 - trail // 2, 34 + bob)], rgb(236, 242, 250))
        c.line(cx - 7 - trail // 2, 37 + bob + wave // 2, cx - 9 - trail, 39 + bob + wave, rgb(78, 198, 214))

    # Legs & boots
    leg_col_b = rgb(36, 48, 60) if skin_key == "lena_alpine" else skin_sh
    leg_col_f = rgb(48, 64, 78) if skin_key == "lena_alpine" else skin
    _limb(c, cx - 2, hip_y, cx - 3 + b_off, 52 - bl, leg_col_b, 2)
    _limb(c, cx - 3 + b_off, 52 - bl, cx - 3 + b_off, 59 - bl, teal, 3)
    c.rect(cx - 5 + b_off, 58 - bl, 6, 3, jacket_dk)
    _limb(c, cx + 2, hip_y, cx + 3 + f_off, 52 - fl, leg_col_f, 2)
    _limb(c, cx + 3 + f_off, 52 - fl, cx + 3 + f_off, 59 - fl, teal_hi, 3)
    c.rect(cx + 1 + f_off, 58 - fl, 6, 3, jacket_dk)
    if skin_key == "lena_alpine":
        c.rect(cx - 5 + b_off, 51 - bl, 5, 2, rgb(244, 248, 254))
        c.rect(cx + 1 + f_off, 51 - fl, 5, 2, rgb(244, 248, 254))

    # Pleated skirt / fur-trimmed parka skirt
    sw_sk = 2 if pose in ("run", "sprint") and idx % 2 else 0
    _poly(c, [(cx - 5, 39 + bob), (cx + 5, 39 + bob), (cx + 9 + sw_sk, 48 + bob), (cx - 9 - sw_sk, 48 + bob)], jacket)
    if skin_key == "lena_alpine":
        c.line(cx - 8 - sw_sk, 47 + bob, cx + 8 + sw_sk, 47 + bob, rgb(244, 248, 254))
    else:
        for px_l in (-6, -2, 2, 6):
            c.line(cx + px_l // 2, 40 + bob, cx + px_l, 47 + bob, jacket_dk)

    # Back arm
    sw = int(math.sin(idx * math.tau / 6.0) * 6) if pose == "sprint" else (int(math.sin(idx * 0.8) * 3) if pose == "run" else 0)
    _limb(c, cx - 4, 30 + bob, cx - 8 + sw, 37 + bob, jacket_dk, 2)
    c.rect(cx - 9 + sw, 36 + bob, 3, 3, skin if skin_key != "lena_alpine" else rgb(236, 242, 250))

    # Jacket torso
    _poly(c, [(cx - 5, 28 + bob), (cx + 5, 28 + bob), (cx + 5, 40 + bob), (cx - 5, 40 + bob)], jacket)
    c.rect(cx - 5, 28 + bob, 2, 12, jacket_dk)
    if skin_key == "lena_alpine":
        c.rect(cx - 5, 26 + bob, 10, 3, rgb(244, 248, 254))  # Fluffy fur collar
        c.line(cx + 1, 29 + bob, cx + 1, 39 + bob, rgb(242, 212, 108))
    else:
        _poly(c, [(cx - 5, 27 + bob), (cx, 32 + bob), (cx + 5, 27 + bob), (cx + 2, 27 + bob), (cx, 30 + bob), (cx - 2, 27 + bob)], teal)
        c.line(cx + 1, 31 + bob, cx + 1, 39 + bob, jacket_hi)
        c.rect(cx + 2, 34 + bob, 3, 2, teal)

    # Head & face
    hx, hy = cx - (4 if pose == "sprint" else 6), 13 + bob + (1 if pose == "sprint" else 0)
    c.rect(cx - 1, 25 + bob, 3, 4, skin_sh)
    _draw_stylized_head(c, hx, hy, skin, skin_sh, skin_hi)

    c.line(hx + 3, hy + 4, hx + 7, hy + 4, hair_sh)
    c.line(hx + 9, hy + 4, hx + 13, hy + 4, hair_sh)
    if pose == "idle" and idx == 4:
        c.line(hx + 3, hy + 7, hx + 7, hy + 7, OUTLINE)
    else:
        c.rect(hx + 3, hy + 6, 4, 3, rgb(248, 248, 252))
        c.rect(hx + 5, hy + 6, 2, 3, eye_br)
        c.px(hx + 4, hy + 6, rgb(255, 255, 255))
    c.circle(hx + 11, hy + 7, 3, mono_g)
    c.circle(hx + 11, hy + 7, 2, mono_hi)
    c.px(hx + 11, hy + 7, rgb(32, 124, 58))
    c.line(hx + 6, hy + 11, hx + 10, hy + 11, rgb(156, 84, 78))

    if skin_key == "lena_alpine":
        # Platinum locks peeking under a Nordic alpine cap w/ white pom-pom!
        _poly(c, [(hx - 3, hy + 6), (hx - 3, hy + 1), (hx + 13, hy + 1), (hx + 14, hy + 5), (hx + 9, hy + 2), (hx + 1, hy + 4)], hair_main)
        _poly(c, [(hx - 2, hy + 1), (hx, hy - 5), (hx + 11, hy - 5), (hx + 13, hy + 1)], jacket)
        c.rect(hx - 2, hy - 1, 15, 3, rgb(244, 248, 254))
        for gx in range(hx - 1, hx + 12, 3):
            c.px(gx, hy, clip_c)
        c.circle(hx + 6, hy - 7, 3, rgb(246, 250, 255))
    else:
        _poly(
            c,
            [
                (hx - 2, hy + 6),
                (hx - 4, hy),
                (hx - 6, hy - 5),
                (hx - 1, hy - 4),
                (hx + 1, hy - 10),
                (hx + 4, hy - 6),
                (hx + 8, hy - 11),
                (hx + 9, hy - 5),
                (hx + 13, hy - 7),
                (hx + 12, hy),
                (hx + 14, hy + 4),
                (hx + 10, hy + 3),
                (hx + 4, hy + 2),
                (hx + 1, hy + 6),
            ],
            hair_main,
        )
        _poly(c, [(hx + 1, hy - 9), (hx + 4, hy - 5), (hx + 7, hy - 9), (hx + 6, hy - 3), (hx + 1, hy - 3)], hair_hi)
        _poly(c, [(hx + 3, hy - 9), (hx + 7, hy - 8), (hx + 6, hy - 5), (hx + 2, hy - 6)], clip_c)
        c.line(hx + 4, hy - 8, hx + 6, hy - 6, clip_hi)
        _poly(c, [(hx + 8, hy - 5), (hx + 11, hy - 2), (hx + 9, hy - 1)], clip_c)

    # Front arm & guitar (or bare hands if unarmed)
    if unarmed:
        if pose == "melee":
            if idx in (1, 2):
                _limb(c, cx + 3, 30 + bob, cx + 15, 29 + bob, jacket, 2)
                c.rect(cx + 14, 28 + bob, 4, 4, skin)
            else:
                _limb(c, cx + 3, 30 + bob, cx + 8, 34 + bob, jacket, 2)
                c.rect(cx + 7, 33 + bob, 3, 3, skin)
        else:
            _limb(c, cx + 3, 30 + bob, cx + 7 - sw // 2, 36 + bob, jacket, 2)
            c.rect(cx + 6 - sw // 2, 35 + bob, 3, 3, skin)
    elif pose == "skill":
        _limb(c, cx + 2, 30 + bob, cx + 10, 32 + bob, jacket, 2)
        gx, gy = cx + 6, 30 + bob
        c.rect(gx, gy - 2, 10, 8, guitar_br)
        c.box(gx, gy - 2, 10, 8, guitar_d)
        c.circle(gx + 5, gy + 2, 3, guitar_g)
        c.circle(gx + 5, gy + 2, 1, guitar_ghi)
        _limb(c, gx + 9, gy + 1, gx + 21, gy - 2, guitar_d, 2)
        c.line(gx + 9, gy + 1, gx + 20, gy - 2, guitar_g)
        r_b = 2 + (idx % 2) * 2
        c.circle(gx + 22, gy - 2, r_b + 1, rgb(252, 214, 72))
        c.circle(gx + 22, gy - 2, max(1, r_b - 1), rgb(255, 250, 218))
    elif pose == "melee":
        if idx == 0:
            _limb(c, cx + 2, 30 + bob, cx - 2, 23 + bob, jacket, 2)
            _limb(c, cx - 3, 24 + bob, cx - 10, 12 + bob, guitar_br, 3)
        elif idx in (1, 2):
            _limb(c, cx + 3, 30 + bob, cx + 11, 30 + bob, jacket, 2)
            c.rect(cx + 10, 29 + bob, 4, 4, skin)
            c.rect(cx + 12, 26 + bob, 10, 8, guitar_br)
            c.circle(cx + 17, 30 + bob, 3, guitar_g)
            c.line(cx + 21, 29 + bob, cx + 27, 29 + bob, guitar_d)
            for a in range(-10, 11):
                ax = cx + 24 + int(4 * math.cos(a * 0.14))
                c.px(ax, 30 + bob + a, wave_a)
                c.px(ax - 1, 30 + bob + a, wave_b)
        else:
            _limb(c, cx + 3, 30 + bob, cx + 9, 34 + bob, jacket, 2)
            c.rect(cx + 8, 33 + bob, 8, 5, guitar_br)
            c.circle(cx + 11, 35 + bob, 2, guitar_g)
    else:
        _limb(c, cx + 3, 30 + bob, cx + 7 - sw // 2, 36 + bob, jacket, 2)
        gx, gy = cx + 1 - sw // 2, 33 + bob
        c.rect(gx - 2, gy, 9, 7, guitar_br)
        c.box(gx - 2, gy, 9, 7, guitar_d)
        c.circle(gx + 2, gy + 3, 2, guitar_g)
        _limb(c, gx + 6, gy + 2, gx + 17, gy - 4, guitar_d, 2)
        c.line(gx + 6, gy + 2, gx + 16, gy - 3, guitar_br)
        c.rect(gx + 3, gy + 2, 4, 4, skin if skin_key != "lena_alpine" else rgb(236, 242, 250))

    c.outline(OUTLINE)
    return c


# ---------------------------------------------------------------------------
# LENA LEGENDARY SKIN: PLAYABLE SALAMANDER (authentic Shadow Lizard texture, all 10 hero poses!)
# ---------------------------------------------------------------------------


def _draw_salamander_hero(pose: str, idx: int) -> Canvas:
    """Authentic Shadow Lizard / Salamander texture & palette (from sewer_sprites.py)
    fully animated into 56x64 hero proportions for all 10 playable animations!"""
    c = Canvas(56, 64)
    body_b = rgb(22, 22, 32)
    body_hi = rgb(44, 46, 62)
    neon_g = rgb(62, 246, 108)
    neon_hi = rgb(186, 255, 204)
    eye_r = rgb(238, 34, 40)
    eye_hi = rgb(255, 134, 92)
    mouth_r = rgb(156, 24, 34)
    teeth = rgb(238, 240, 246)
    claw = rgb(114, 126, 76)

    if pose == "death":
        # Collapsed Salamander flat on the floor (matches sewer_sprites collapse!)
        _poly(c, [(8, 52), (38, 50), (46, 56), (10, 59)], body_b)
        _poly(c, [(36, 48), (50, 51), (46, 57), (36, 56)], body_hi)
        c.rect(41, 51, 3, 2, eye_r)
        c.line(18, 53, 28, 53, neon_g)
        c.outline(OUTLINE)
        return c

    bob = (
        (8 if idx == 0 else 9)
        if pose == "crouch"
        else (1 if idx in (2, 3) else 0)
        if pose == "idle"
        else (2 if idx % 2 else 1)
        if pose == "sprint"
        else (1 if idx % 2 else 0)
        if pose == "run"
        else 0
    )
    lean = (
        5
        if pose == "sprint"
        else (2 if pose in ("run", "crouch") else (4 if pose in ("melee", "skill") and idx in (1, 2) else (-2 if pose == "hurt" else 0)))
    )
    cx = 26 + lean
    by = 30 + bob

    # Long sleek black tail with glowing neon-green stripe trailing left!
    tw = int(math.sin(idx * 1.2) * (4 if pose == "sprint" else 3))
    t_len = 22 if pose == "sprint" else 18
    _poly(c, [(cx - 7, by + 11), (cx - 7 - t_len, by + 18 + tw), (cx - 9 - t_len, by + 14 + tw), (cx - 9, by + 7)], body_b)
    c.line(cx - 10, by + 11, cx - 6 - t_len, by + 16 + tw, neon_g)

    # Agile predatory hind legs & clawed feet anchored cleanly at ground y=60!
    if pose == "run":
        step = int(math.sin(idx * math.tau / 8.0) * 7)
    elif pose == "sprint":
        step = int(math.sin(idx * math.tau / 6.0) * 9)
    elif pose in ("jump", "fall"):
        step = 5 if pose == "jump" else -4
    else:
        step = 0
    lift = -4 if pose == "jump" else (-2 if pose == "fall" else 0)

    # Back hind leg
    _limb(c, cx - 5, by + 12, cx - 9 - step, by + 20 + lift, body_b, 3)
    _limb(c, cx - 9 - step, by + 20 + lift, cx - 6 - step, min(59, by + 29 + lift - bob // 2), body_b, 3)
    c.rect(cx - 7 - step, min(58, by + 28 + lift - bob // 2), 6, 3, claw)

    # Front hind leg + glowing neon thigh stripe
    _limb(c, cx + 2, by + 12, cx + 5 + step, by + 19 + lift, body_hi, 3)
    _limb(c, cx + 5 + step, by + 19 + lift, cx + 3 + step, min(59, by + 29 + lift - bob // 2), body_b, 3)
    c.rect(cx + 2 + step, min(58, by + 28 + lift - bob // 2), 6, 3, claw)
    c.line(cx + 2, by + 15, cx + 5 + step // 2, by + 20 + lift, neon_g)

    # Arched predatory Salamander torso + glowing neon-green cyber-runes!
    _poly(c, [(cx - 9, by + 9), (cx + 6, by + 1), (cx + 11, by + 8), (cx - 4, by + 16)], body_b)
    c.line(cx - 4, by + 7, cx + 6, by + 3, body_hi)
    c.line(cx - 2, by + 6, cx + 2, by + 11, neon_g)
    c.line(cx + 2, by + 4, cx + 6, by + 9, neon_g)
    c.px(cx + 3, by + 6, neon_hi)

    # Front predatory arm + glowing neon-green wrist bracer + sharp claws!
    if pose == "melee" and idx in (1, 2):
        _limb(c, cx + 7, by + 5, cx + 20, by + 7, body_b, 3)
        c.rect(cx + 15, by + 5, 3, 4, neon_g)
        c.line(cx + 19, by + 4, cx + 25, by + 1, claw)
        c.line(cx + 20, by + 7, cx + 26, by + 7, claw)
        c.line(cx + 19, by + 10, cx + 25, by + 12, claw)
        # Neon-green claw slash flash!
        for a in range(-8, 9):
            c.px(cx + 25 + int(3 * math.cos(a * 0.2)), by + 7 + a, rgb(62, 246, 108, 235))
            c.px(cx + 24 + int(3 * math.cos(a * 0.2)), by + 7 + a, rgb(206, 255, 222, 220))
    else:
        arm_sw = step // 2
        _limb(c, cx + 6, by + 5, cx + 11 - arm_sw, by + 15, body_b, 3)
        c.rect(cx + 9 - arm_sw, by + 13, 4, 3, neon_g)
        c.px(cx + 10 - arm_sw, by + 14, neon_hi)
        c.rect(cx + 11 - arm_sw, by + 16, 4, 3, claw)

    # Dragon-lizard head with swept-back spikes & fierce glowing crimson eye!
    hx, hy = cx + 7, by - 7
    # Swept-back head spikes/frills
    _poly(c, [(hx, hy + 2), (hx - 13, hy - 6), (hx - 5, hy + 2)], body_b)
    _poly(c, [(hx - 1, hy + 4), (hx - 11, hy - 1), (hx - 3, hy + 5)], body_hi)
    _poly(c, [(hx, hy + 7), (hx - 7, hy + 12), (hx + 2, hy + 9)], body_b)
    c.line(hx - 10, hy - 4, hx - 3, hy + 1, neon_g)  # Subtle neon crest glint

    jaw_wide = (pose == "skill") or (pose == "melee" and idx in (1, 2))
    if jaw_wide:
        _poly(c, [(hx - 1, hy + 2), (hx + 15, hy - 4), (hx + 13, hy + 1), (hx + 2, hy + 6)], body_b)
        _poly(c, [(hx + 1, hy + 7), (hx + 14, hy + 11), (hx + 11, hy + 14), (hx - 1, hy + 10)], body_b)
        _poly(c, [(hx + 3, hy + 4), (hx + 12, hy + 1), (hx + 11, hy + 10), (hx + 3, hy + 8)], mouth_r)
        for t in range(4):
            c.px(hx + 6 + t * 2, hy + 1 - t // 2, teeth)
            c.px(hx + 6 + t * 2, hy + 9 + t // 2, teeth)
        if pose == "skill" and idx in (1, 2):
            c.circle(hx + 16, hy + 5, 4, rgb(62, 246, 108, 225))
            c.circle(hx + 16, hy + 5, 2, rgb(252, 226, 98, 240))
    else:
        _poly(c, [(hx - 1, hy + 2), (hx + 15, hy + 3), (hx + 12, hy + 8), (hx, hy + 9)], body_b)
        c.line(hx + 4, hy + 7, hx + 12, hy + 6, teeth)

    # Fierce glowing crimson slitted eye!
    c.ellipse(hx + 5, hy + 4, 2.5, 1.8, eye_r)
    c.px(hx + 5, hy + 4, eye_hi)
    c.px(hx + 6, hy + 4, OUTLINE)

    c.outline(OUTLINE)
    return c


def build_all_masha_and_lena_skins() -> None:
    for sk in ("masha_swamp", "masha_alpine"):
        _pack_10(lambda p, i, _sk=sk: _draw_masha_skin(_sk, p, i), sk)
    for sk in ("lena_swamp", "lena_alpine"):
        _pack_10(lambda p, i, _sk=sk: _draw_lena_skin(_sk, p, i, unarmed=False), sk)
        _pack_10(lambda p, i, _sk=sk: _draw_lena_skin(_sk, p, i, unarmed=True), f"{sk}_unarmed")
    # Playable Salamander (both armed & unarmed remain Salamander!)
    _pack_10(lambda p, i: _draw_salamander_hero(p, i), "lena_salamander")
    _pack_10(lambda p, i: _draw_salamander_hero(p, i), "lena_salamander_unarmed")
    print("[OK] Generated Masha (2 skins) & Lena (3 skins incl. Salamander) — 80 strips total!")


def _save_preview_sheet(out_path: Path) -> None:
    import pygame

    pygame.init()
    keys = ("masha_swamp", "masha_alpine", "lena_swamp", "lena_alpine", "lena_salamander")
    scale = 3
    fw, fh = 56 * scale, 64 * scale
    cols = len(keys)
    rows = 3  # idle, run (frame 2), melee (frame 1)
    sheet = pygame.Surface((cols * fw + 20, rows * fh + 60), pygame.SRCALPHA)
    sheet.fill((18, 20, 32, 255))
    font = pygame.font.SysFont("arial", 15, bold=True)
    for ci, sk in enumerate(keys):
        lbl = font.render(sk, True, (242, 224, 134))
        sheet.blit(lbl, (10 + ci * fw + 6, 8))
        for ri, (pose, frame_i) in enumerate((("idle", 0), ("run", 2), ("melee", 1))):
            img = pygame.image.load(str(SKINS_DIR / f"{sk}_{pose}.png"))
            sub = img.subsurface(pygame.Rect(frame_i * 56, 0, 56, 64))
            big = pygame.transform.scale(sub, (fw, fh))
            sheet.blit(big, (10 + ci * fw, 36 + ri * fh))
    pygame.image.save(sheet, str(out_path))
    pygame.quit()


if __name__ == "__main__":
    build_all_masha_and_lena_skins()
    _save_preview_sheet(Path(r"C:\Users\Ivan\.gemini\antigravity\brain\90bc0669-d9cc-4d40-ac31-9c5aa3523868\v0295_masha_lena_skins_preview.png"))
