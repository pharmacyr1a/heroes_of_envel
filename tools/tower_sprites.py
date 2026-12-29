"""Level 15 (Communication tower) & Lena hero 16-bit pixel-art assets:
- Lena (56x64 strips: lena_idle/run/sprint/crouch/jump/fall/melee/skill/hurt/death.png) faithful to user's photo:
  spiky platinum-blonde hair with mint-teal clip/streak, brown right eye + glowing emerald-green monocle/left eye,
  dark charcoal jacket with teal collar & pleated skirt, teal boots, bronze-gold & neon-emerald electric guitar!
- TV-Monster Boss (72x84 strips: tv_monster_idle/attack/remote/teleport/crawl.png) faithful to user's photo:
  translucent glowing cyan/teal holographic torso & slender arms, retro pompadour hair,
  glitching blue/green/cyan/purple pixel-mosaic face, purple dotted necktie, glowing cyan hands!
- Tower Background (tower_bg.png 480x270): misty teal-slate vertical communication shaft with distant CRT cubes & cables.
"""

from __future__ import annotations

import math
import random
from pathlib import Path
from typing import Callable, List, Tuple

Color = Tuple[int, int, int, int]
OUTLINE: Color = (10, 14, 22, 255)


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


def build_lena_sprites(canvas_cls: Callable, pack_strip: Callable, sprites_dir: Path) -> None:
    from tools.hero_sprites import _draw_stylized_head

    skin = rgb(236, 198, 168)
    skin_hi = rgb(250, 218, 188)
    skin_sh = rgb(194, 152, 122)
    hair_main = rgb(224, 222, 186)  # Platinum blonde!
    hair_hi = rgb(248, 246, 224)
    hair_sh = rgb(168, 174, 142)
    mint_clip = rgb(62, 206, 174)
    mint_hi = rgb(146, 250, 220)
    jacket = rgb(34, 42, 48)
    jacket_hi = rgb(58, 72, 78)
    jacket_dk = rgb(18, 24, 30)
    teal = rgb(48, 154, 134)
    teal_hi = rgb(92, 214, 184)
    eye_br = rgb(118, 66, 44)
    mono_g = rgb(66, 228, 118)
    mono_hi = rgb(192, 255, 206)
    guitar_br = rgb(156, 134, 72)
    guitar_d = rgb(96, 82, 44)
    guitar_g = rgb(66, 248, 174)
    guitar_ghi = rgb(196, 255, 232)

    def draw(pose: str, idx: int, unarmed: bool = False) -> object:
        c = canvas_cls(56, 64)
        if pose == "death":
            _poly(c, [(12, 52), (36, 50), (40, 57), (14, 58)], jacket_dk)
            _draw_stylized_head(c, 34, 44, skin, skin_sh, skin_hi)
            _poly(c, [(32, 42), (42, 38), (44, 44)], hair_main)
            c.rect(36, 40, 3, 2, mint_clip)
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

        # Legs & teal boots (matching photo — bare knees between pleated skirt & teal boots!)
        if pose == "run":
            ph = idx * math.tau / 8.0
            f_off = int(math.sin(ph) * 7)
            b_off = int(math.sin(ph + math.pi) * 7)
            fl = 2 if math.cos(ph) < 0 else 0
            bl = 2 if math.cos(ph + math.pi) < 0 else 0
        elif pose == "sprint":
            ph = idx * math.tau / 6.0
            f_off = int(math.sin(ph) * 9)
            b_off = int(math.sin(ph + math.pi) * 9)
            fl = 3 if math.cos(ph) < 0 else 0
            bl = 3 if math.cos(ph + math.pi) < 0 else 0
        elif pose in ("jump", "fall"):
            f_off, b_off = (5, -5) if pose == "jump" else (-3, 5)
            fl, bl = (3, 1) if pose == "jump" else (0, 2)
        elif pose == "crouch":
            f_off, b_off, fl, bl = 3, -4, 0, 0
        else:
            f_off, b_off, fl, bl = 3, -3, 0, 0

        # Back leg
        _limb(c, cx - 2, hip_y, cx - 3 + b_off, 52 - bl, skin_sh, 2)
        _limb(c, cx - 3 + b_off, 52 - bl, cx - 3 + b_off, 59 - bl, teal, 3)
        c.rect(cx - 5 + b_off, 58 - bl, 6, 3, jacket_dk)
        # Front leg
        _limb(c, cx + 2, hip_y, cx + 3 + f_off, 52 - fl, skin, 2)
        _limb(c, cx + 3 + f_off, 52 - fl, cx + 3 + f_off, 59 - fl, teal_hi, 3)
        c.rect(cx + 1 + f_off, 58 - fl, 6, 3, jacket_dk)

        # Pleated dark charcoal skirt!
        sw_sk = 2 if pose in ("run", "sprint") and idx % 2 else 0
        _poly(
            c,
            [
                (cx - 5, 39 + bob),
                (cx + 5, 39 + bob),
                (cx + 9 + sw_sk, 48 + bob),
                (cx - 9 - sw_sk, 48 + bob),
            ],
            jacket,
        )
        for px_l in (-6, -2, 2, 6):
            c.line(cx + px_l // 2, 40 + bob, cx + px_l, 47 + bob, jacket_dk)

        # Back arm
        sw = int(math.sin(idx * math.tau / 6.0) * 6) if pose == "sprint" else (int(math.sin(idx * 0.8) * 3) if pose == "run" else 0)
        _limb(c, cx - 4, 30 + bob, cx - 8 + sw, 37 + bob, jacket_dk, 2)
        c.rect(cx - 9 + sw, 36 + bob, 3, 3, skin)

        # Dark charcoal cropped jacket with crisp mint-teal collar!
        _poly(c, [(cx - 5, 28 + bob), (cx + 5, 28 + bob), (cx + 5, 40 + bob), (cx - 5, 40 + bob)], jacket)
        c.rect(cx - 5, 28 + bob, 2, 12, jacket_dk)
        _poly(c, [(cx - 5, 27 + bob), (cx, 32 + bob), (cx + 5, 27 + bob), (cx + 2, 27 + bob), (cx, 30 + bob), (cx - 2, 27 + bob)], teal)
        c.line(cx + 1, 31 + bob, cx + 1, 39 + bob, jacket_hi)
        c.rect(cx + 2, 34 + bob, 3, 2, teal)

        # Neck & Head
        hx, hy = cx - (4 if pose == "sprint" else 6), 13 + bob + (1 if pose == "sprint" else 0)
        c.rect(cx - 1, 25 + bob, 3, 4, skin_sh)
        _draw_stylized_head(c, hx, hy, skin, skin_sh, skin_hi)

        # Eyes: warm brown right eye + glowing emerald-green circular monocle/left eye!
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
        c.px(hx + 11, hy + 7, rgb(32, 134, 68))
        c.line(hx + 6, hy + 11, hx + 10, hy + 11, rgb(156, 84, 78))

        # Spiky platinum-blonde hair swept up in sharp anime tufts + mint-teal ribbon/clip!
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
        # Signature mint-teal hair clip & streak (matching Lena's photo!)
        _poly(c, [(hx + 3, hy - 9), (hx + 7, hy - 8), (hx + 6, hy - 5), (hx + 2, hy - 6)], mint_clip)
        c.line(hx + 4, hy - 8, hx + 6, hy - 6, mint_hi)
        _poly(c, [(hx + 8, hy - 5), (hx + 11, hy - 2), (hx + 9, hy - 1)], mint_clip)

        # Front arm & BRONZE-GOLD / NEON-EMERALD ELECTRIC GUITAR (or bare hands when disarmed by Trash Monster's magnet!)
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
            # Glowing golden-cyan Timeball energy burst at guitar headstock!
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
                    c.px(ax, 30 + bob + a, rgb(76, 248, 198, 230))
                    c.px(ax - 1, 30 + bob + a, rgb(212, 255, 236, 215))
            else:
                _limb(c, cx + 3, 30 + bob, cx + 9, 34 + bob, jacket, 2)
                c.rect(cx + 8, 33 + bob, 8, 5, guitar_br)
                c.circle(cx + 11, 35 + bob, 2, guitar_g)
        else:
            _limb(c, cx + 3, 30 + bob, cx + 7 - sw // 2, 36 + bob, jacket, 2)
            gx, gy = cx + 1 - sw // 2, 33 + bob
            c.rect(gx - 3, gy, 10, 8, guitar_br)
            c.box(gx - 3, gy, 10, 8, guitar_d)
            c.circle(gx + 2, gy + 4, 3, guitar_g)
            c.circle(gx + 2, gy + 4, 1, guitar_ghi)
            _limb(c, gx + 6, gy + 2, gx + 19, gy - 3, guitar_d, 2)
            c.line(gx + 6, gy + 2, gx + 18, gy - 3, guitar_br)
            c.px(gx + 18, gy - 3, guitar_g)
            c.rect(gx + 2, gy + 2, 3, 3, skin)

        c.outline(OUTLINE)
        return c

    for suffix, is_unarmed in (("", False), ("_unarmed", True)):
        pack_strip([draw("idle", i, is_unarmed) for i in range(6)], sprites_dir / f"lena{suffix}_idle.png")
        pack_strip([draw("run", i, is_unarmed) for i in range(8)], sprites_dir / f"lena{suffix}_run.png")
        pack_strip([draw("sprint", i, is_unarmed) for i in range(6)], sprites_dir / f"lena{suffix}_sprint.png")
        pack_strip([draw("crouch", 0, is_unarmed), draw("crouch", 1, is_unarmed)], sprites_dir / f"lena{suffix}_crouch.png")
        pack_strip([draw("jump", 0, is_unarmed), draw("jump", 1, is_unarmed)], sprites_dir / f"lena{suffix}_jump.png")
        pack_strip([draw("fall", 0, is_unarmed), draw("fall", 1, is_unarmed)], sprites_dir / f"lena{suffix}_fall.png")
        pack_strip([draw("melee", i, is_unarmed) for i in range(5)], sprites_dir / f"lena{suffix}_melee.png")
        pack_strip([draw("skill", i, is_unarmed) for i in range(4)], sprites_dir / f"lena{suffix}_skill.png")
        pack_strip([draw("hurt", 0, is_unarmed), draw("hurt", 1, is_unarmed)], sprites_dir / f"lena{suffix}_hurt.png")
        pack_strip([draw("death", 0, is_unarmed)], sprites_dir / f"lena{suffix}_death.png")


def build_tower_assets(canvas_cls: Callable, pack_strip: Callable, sprites_dir: Path, tiles_dir: Path) -> None:
    # ------------------------------------------------------------------
    # 1. TV-MONSTER BOSS (72x84 strips) — faithful to user's holographic CRT glitch photo!
    # ------------------------------------------------------------------
    holo_dk = rgb(24, 96, 118, 210)
    holo_mid = rgb(44, 156, 178, 200)
    holo_hi = rgb(118, 238, 246, 225)
    hand_cyan = rgb(146, 250, 255, 248)
    hair_teal = rgb(36, 128, 146, 235)
    hair_hi = rgb(98, 216, 228, 240)
    tie_p = rgb(138, 92, 224, 242)
    tie_dot = rgb(228, 198, 255, 255)
    glitch_cols = [
        rgb(48, 248, 255),
        rgb(96, 255, 138),
        rgb(62, 132, 255),
        rgb(156, 86, 255),
        rgb(218, 255, 255),
    ]

    def _draw_tv_monster(pose: str, idx: int) -> object:
        c = canvas_cls(72, 84)
        rng = random.Random(1500 + hash((pose, idx)) % 1000)
        cx = 36
        sink = 0 if pose != "crawl" else idx * 14
        bob = (0, -2, -1, 1)[idx % 4] if pose == "idle" else 0
        if pose == "teleport":
            bob = 0
        base_y = min(80, 74 + sink)
        top_y = min(76, 14 + bob + sink)

        # Static hologram base pool emerging from the TV screen!
        if base_y < 82:
            c.rect(cx - 18, base_y - 2, 36, 5, rgb(64, 198, 214, 180))
            for sx in range(cx - 16, cx + 16, 3):
                c.px(sx, base_y + (1 if (sx + idx) % 2 else -1), rgb(212, 255, 255))

        if sink >= 48:
            return c

        # Slender holographic translucent torso tapering into the screen!
        if top_y + 22 < base_y:
            _poly(
                c,
                [
                    (cx - 13, top_y + 18),
                    (cx + 13, top_y + 18),
                    (cx + 7, base_y - 2),
                    (cx - 7, base_y - 2),
                ],
                holo_mid,
            )
            _poly(
                c,
                [
                    (cx - 10, top_y + 19),
                    (cx - 4, top_y + 19),
                    (cx - 4, base_y - 4),
                    (cx - 7, base_y - 4),
                ],
                holo_hi,
            )
            # Signature vertical purple polka-dot necktie!
            c.line(cx, top_y + 21, cx, base_y - 10, tie_p)
            c.line(cx + 1, top_y + 21, cx + 1, base_y - 12, tie_p)
            for ty in range(top_y + 23, base_y - 10, 4):
                c.px(cx, ty, tie_dot)

        # Long slender holographic arms & bright cyan hands (single, double-swipe, OR holding TV remote!)
        sh_y = top_y + 20
        if pose == "attack":
            # Dramatic sweeping arms forward/outward!
            swing = (-10, 14, 22, 10)[idx % 4]
            l_end = (cx - 18 - (4 if idx % 2 == 0 else 0), sh_y + 18 - (6 if idx in (1, 2) else 0))
            r_end = (cx + 12 + swing, sh_y + 14 + (6 if idx == 2 else -2))
            _limb(c, cx - 12, sh_y, l_end[0], l_end[1], holo_mid, 4)
            _limb(c, cx + 12, sh_y, r_end[0], r_end[1], holo_hi, 4)
            c.circle(l_end[0], l_end[1], 4, hand_cyan)
            c.circle(r_end[0], r_end[1], 4, hand_cyan)
        elif pose == "remote":
            # Raises a glowing dark CRT remote control pointing toward the hero!
            _limb(c, cx - 12, sh_y, cx - 22, sh_y + 26, holo_mid, 4)
            c.circle(cx - 22, sh_y + 26, 3, hand_cyan)
            _limb(c, cx + 12, sh_y, cx + 26, sh_y + 8, holo_hi, 4)
            c.circle(cx + 26, sh_y + 8, 3, hand_cyan)
            # TV Remote body + blazing red/cyan LED button!
            c.rect(cx + 26, sh_y + 1, 7, 13, rgb(28, 36, 48))
            c.box(cx + 26, sh_y + 1, 7, 13, rgb(134, 248, 255))
            c.px(cx + 29, sh_y + 3, rgb(255, 68, 76))
            c.px(cx + 28, sh_y + 6, rgb(118, 255, 168))
            c.px(cx + 30, sh_y + 9, rgb(255, 224, 92))
        else:
            # Iconic wide arms gripping the sides of the TV cube (exactly like reference photo!)
            _limb(c, cx - 12, sh_y, cx - 25, base_y - 3, holo_mid, 4)
            _limb(c, cx + 12, sh_y, cx + 25, base_y - 3, holo_mid, 4)
            _limb(c, cx - 12, sh_y, cx - 24, base_y - 5, holo_hi, 2)
            _limb(c, cx + 12, sh_y, cx + 24, base_y - 5, holo_hi, 2)
            c.rect(cx - 28, base_y - 5, 7, 5, hand_cyan)
            c.rect(cx + 21, base_y - 5, 7, 5, hand_cyan)

        # Head with retro pompadour hair!
        _poly(c, [(cx - 9, top_y - 3), (cx + 9, top_y - 5), (cx + 10, top_y + 4), (cx - 10, top_y + 4)], hair_teal)
        c.line(cx - 7, top_y - 3, cx + 7, top_y - 4, hair_hi)
        _poly(c, [(cx - 8, top_y + 3), (cx + 8, top_y + 3), (cx + 6, top_y + 18), (cx - 6, top_y + 18)], holo_dk)

        # Chaotically glitching pixel-mosaic face (cyan/green/blue/purple rectangles!)
        for _ in range(18):
            gx = cx - 9 + rng.randint(0, 15)
            gy = top_y + 2 + rng.randint(0, 14)
            gw = rng.randint(2, 6)
            gh = rng.randint(1, 3)
            gcol = glitch_cols[rng.randint(0, len(glitch_cols) - 1)]
            c.rect(gx, gy, gw, gh, gcol)

        # Scanline horizontal slice flicker for authentic holographic CRT look!
        for sy in range(top_y, base_y, 4):
            if (sy // 4 + idx) % 3 == 0:
                for sx in range(cx - 14, cx + 14, 2):
                    if 0 <= sx < c.w and 0 <= sy < c.h and c.buf[(sy * c.w + sx) * 4 + 3] > 0:
                        c.px(sx, sy, rgb(172, 255, 255, 190))

        # Teleport dissolve skips half the rows!
        if pose == "teleport":
            for y in range(c.h):
                if (y + idx * 2) % 3 == 0:
                    row_i = y * c.w * 4
                    c.buf[row_i : row_i + c.w * 4] = b"\x00" * (c.w * 4)
            for _ in range(28):
                tx = rng.randint(12, 60)
                ty = rng.randint(8, 76)
                c.rect(tx, ty, rng.randint(2, 6), 1, rgb(118, 252, 255))

        return c

    pack_strip([_draw_tv_monster("idle", i) for i in range(4)], sprites_dir / "tv_monster_idle.png")
    pack_strip([_draw_tv_monster("attack", i) for i in range(4)], sprites_dir / "tv_monster_attack.png")
    pack_strip([_draw_tv_monster("remote", i) for i in range(4)], sprites_dir / "tv_monster_remote.png")
    pack_strip([_draw_tv_monster("teleport", i) for i in range(4)], sprites_dir / "tv_monster_teleport.png")
    pack_strip([_draw_tv_monster("crawl", i) for i in range(4)], sprites_dir / "tv_monster_crawl.png")

    # ------------------------------------------------------------------
    # 2. COMMUNICATION TOWER BACKDROP (480x270) — misty teal-slate CRT broadcast shaft!
    # ------------------------------------------------------------------
    bg = canvas_cls(480, 270)
    for y in range(270):
        t = y / 269.0
        r = int(28 + 38 * t)
        g = int(52 + 54 * t)
        b = int(68 + 56 * t)
        for x in range(480):
            bg.px(x, y, rgb(r, g, b))

    # Tall subtle communication antenna truss pillars & vertical cables
    for px in (46, 154, 294, 418):
        bg.rect(px, 0, 12, 270, rgb(22, 40, 52, 175))
        bg.rect(px + 2, 0, 2, 270, rgb(42, 74, 88, 130))
        for ry in range(12, 270, 24):
            bg.line(px + 1, ry, px + 10, ry + 12, rgb(18, 34, 46, 155))
            bg.line(px + 10, ry, px + 1, ry + 12, rgb(18, 34, 46, 155))

    rng_bg = random.Random(1515)
    for _ in range(18):
        wx = rng_bg.randint(10, 446)
        wy = rng_bg.randint(18, 224)
        ww = rng_bg.randint(18, 38)
        wh = rng_bg.randint(14, 28)
        # Hanging cable above distant floating CRT cube!
        bg.line(wx + ww // 2, 0, wx + ww // 2, wy, rgb(24, 46, 58, 140))
        bg.rect(wx, wy, ww, wh, rgb(32, 62, 76, 190))
        bg.box(wx, wy, ww, wh, rgb(74, 126, 142, 150))
        bg.rect(wx + 3, wy + 3, ww - 6, wh - 6, rgb(52, 92, 108, 195))
        bg.rect(wx + 5, wy + 4, max(4, ww - 14), 2, rgb(118, 186, 198, 110))

    # Subtle glowing mist horizon band
    for y in range(215, 270):
        a = int(60 * (y - 215) / 55.0)
        bg.rect(0, y, 480, 1, rgb(84, 168, 182, a))

    pack_strip([bg], tiles_dir / "tower_bg.png")
