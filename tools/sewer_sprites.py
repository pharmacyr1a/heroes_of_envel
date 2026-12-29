"""16-bit dark fantasy sprite generators for Level 2: Sewers (Robo-Rat, Shadow Lizard, pipes, tiles)."""

from __future__ import annotations

import math
import random
from pathlib import Path
from typing import Tuple

Color = Tuple[int, int, int, int]
OUTLINE: Color = (14, 14, 22, 255)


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
# 1. ROBO-RAT (48x34, facing RIGHT) — Hamster-wheel gear mech with tiny rat inside!
# ---------------------------------------------------------------------------


def build_robo_rat_sprites(canvas_cls, pack_strip, sprites_dir: Path) -> None:
    steel = rgb(98, 114, 118)
    steel_d = rgb(52, 62, 66)
    steel_hi = rgb(146, 166, 170)
    green_glow = rgb(62, 232, 92)
    green_dark = rgb(24, 96, 44)
    rat_fur = rgb(36, 32, 42)
    rat_skin = rgb(186, 128, 112)
    red_seg = rgb(168, 38, 38)
    red_eye = rgb(244, 46, 46)

    def draw_rat(pose: str, idx: int) -> object:
        c = canvas_cls(48, 34)
        if pose == "death":
            # Shattered gear wheel & sparks on ground
            c.circle(24, 26, 7, steel_d, fill=False)
            c.rect(14, 27, 18, 4, steel)
            c.line(8, 28, 16, 26, red_seg)
            c.px(26, 23, green_glow)
            c.px(20, 22, green_glow)
            c.outline(OUTLINE)
            return c

        bob = (1 if idx % 2 else 0) if pose in ("run", "latch") else 0
        cx, cy = 26, 17 + bob

        # Long red-and-steel striped segmented mechanical tail trailing left!
        tail_wave = int(math.sin(idx * 1.4) * 2)
        for seg in range(7):
            tx = 3 + seg * 2
            ty = 23 + tail_wave - seg // 2
            c.rect(tx, ty, 2, 2, red_seg if seg % 2 == 0 else steel_d)

        # Spring-loaded mechanical rear legs & claws
        step = int(math.sin(idx * 1.6) * 4) if pose == "run" else 0
        _thick_line(c, cx - 10, cy + 2, cx - 15 + step, cy + 10, steel_d, 2)
        c.rect(cx - 17 + step, cy + 10, 5, 3, steel)
        c.line(cx - 14 + step, cy + 12, cx - 10 + step, cy + 13, steel_hi)
        # Rear hub wheel
        c.circle(cx - 8, cy - 1, 4, steel_d)
        c.circle(cx - 8, cy - 1, 2, steel)

        # Swept-back metallic dorsal spines on top of the gear wheel!
        for sp in range(4):
            sx = cx - 4 + sp * 3
            c.line(sx, cy - 8, sx - 5, cy - 13 + sp, steel_hi)
            c.line(sx + 1, cy - 8, sx - 4, cy - 12 + sp, steel)

        # Iconic toothed circular hamster-wheel gear torso with glowing emerald inner rim!
        c.circle(cx, cy, 9, steel_d)
        c.circle(cx, cy, 8, steel)
        c.circle(cx, cy, 6, green_dark)
        c.circle(cx, cy, 6, green_glow, fill=False)
        # Rotating gear teeth inside wheel
        for t in range(8):
            ang = (t / 8.0) * math.tau + idx * 0.45
            gx = int(round(cx + math.cos(ang) * 5.5))
            gy = int(round(cy + math.sin(ang) * 5.5))
            c.px(gx, gy, green_glow)

        # Tiny live dark rat scurrying inside the wheel!
        rx_off = 1 if idx % 2 == 0 else -1
        c.ellipse(cx + rx_off, cy + 3, 3.5, 2.0, rat_fur)
        c.px(cx + 3 + rx_off, cy + 2, red_eye)
        c.line(cx - 4 + rx_off, cy + 3, cx - 2 + rx_off, cy + 4, rat_skin)

        # Sharp steel mechanical head & snapping jaws jutting forward (right)!
        jaw_open = 3 if (pose == "attack" and idx in (1, 2)) or pose == "latch" else 0
        # Upper angular steel snout
        _poly(c, [(cx + 6, cy - 6), (cx + 18, cy - 5 - jaw_open // 2), (cx + 15, cy - 1 - jaw_open // 2), (cx + 7, cy - 1)], steel_hi)
        c.px(cx + 11, cy - 4, red_eye)
        # Lower jagged steel jaw blade
        _poly(c, [(cx + 7, cy + 1), (cx + 16, cy + 1 + jaw_open), (cx + 14, cy + 5 + jaw_open), (cx + 7, cy + 4)], steel)
        if jaw_open > 0:
            c.px(cx + 14, cy - 1, rgb(244, 246, 250))
            c.px(cx + 13, cy + 2 + jaw_open, rgb(244, 246, 250))

        # Front mechanical claw arm
        f_step = -step
        _thick_line(c, cx + 6, cy + 5, cx + 12 + f_step, cy + 11, steel_d, 2)
        c.rect(cx + 11 + f_step, cy + 10, 4, 3, steel_hi)

        c.outline(OUTLINE)
        return c

    pack_strip([draw_rat("run", i) for i in range(4)], sprites_dir / "rat_run.png")
    pack_strip([draw_rat("attack", i) for i in range(4)], sprites_dir / "rat_attack.png")
    pack_strip([draw_rat("latch", i) for i in range(2)], sprites_dir / "rat_latch.png")
    pack_strip([draw_rat("hurt", 0), draw_rat("hurt", 1)], sprites_dir / "rat_hurt.png")
    pack_strip([draw_rat("death", 0), draw_rat("death", 1)], sprites_dir / "rat_death.png")


# ---------------------------------------------------------------------------
# 2. SHADOW LIZARD (64x48, facing RIGHT) — Black cyber-runed lizard with red eyes & red whip-tongue!
# ---------------------------------------------------------------------------


def build_lizard_sprites(canvas_cls, pack_strip, sprites_dir: Path) -> None:
    body_b = rgb(22, 22, 32)
    body_hi = rgb(44, 46, 62)
    neon_g = rgb(62, 246, 108)
    neon_hi = rgb(186, 255, 204)
    eye_r = rgb(238, 34, 40)
    eye_hi = rgb(255, 134, 92)
    mouth_r = rgb(156, 24, 34)
    teeth = rgb(238, 240, 246)
    claw = rgb(114, 126, 76)

    def draw_lizard(pose: str, idx: int) -> object:
        c = canvas_cls(64, 48)
        if pose == "collapse":
            # Crashed flat onto the sewer floor before getting back up!
            drop = min(2, idx) * 3
            _poly(c, [(12, 34 + drop), (44, 32 + drop), (52, 38 + drop), (14, 42 + drop)], body_b)
            _poly(c, [(42, 30 + drop), (56, 33 + drop), (52, 39 + drop), (42, 38 + drop)], body_hi)
            c.rect(47, 33 + drop, 3, 2, eye_r)
            c.line(24, 35 + drop, 32, 35 + drop, neon_g)
            c.outline(OUTLINE)
            return c

        bob = (1 if idx % 2 else 0) if pose in ("idle", "walk", "flee") else 0
        crouch = 6 if (pose == "getup" and idx == 0) else (3 if (pose == "getup" and idx == 1) else 0)
        lean = 4 if pose in ("bite", "tongue") and idx in (1, 2) else (3 if pose == "flee" else 0)
        cx = 28 + lean
        by = 18 + bob + crouch

        # Long sleek black tail with glowing neon-green stripe trailing left!
        tw = int(math.sin(idx * 1.2) * 3)
        _poly(c, [(cx - 8, by + 10), (cx - 24, by + 18 + tw), (cx - 26, by + 15 + tw), (cx - 10, by + 7)], body_b)
        c.line(cx - 12, by + 11, cx - 22, by + 16 + tw, neon_g)

        # Agile bent predatory hind legs
        step = int(math.sin(idx * 1.1) * 5) if pose in ("walk", "flee") else 0
        _thick_line(c, cx - 5, by + 11, cx - 9 - step, by + 19, body_b, 3)
        _thick_line(c, cx - 9 - step, by + 19, cx - 6 - step, by + 26 - crouch, body_b, 3)
        c.rect(cx - 7 - step, by + 25 - crouch, 5, 2, claw)

        _thick_line(c, cx + 2, by + 11, cx + 5 + step, by + 18, body_hi, 3)
        _thick_line(c, cx + 5 + step, by + 18, cx + 3 + step, by + 26 - crouch, body_b, 3)
        c.rect(cx + 2 + step, by + 25 - crouch, 5, 2, claw)
        # Glowing green thigh circuit stripe
        c.line(cx + 2, by + 14, cx + 5 + step // 2, by + 18, neon_g)

        # Slender crouching arched predatory torso + glowing neon-green cyber-runes!
        _poly(c, [(cx - 9, by + 8), (cx + 7, by + 1), (cx + 12, by + 7), (cx - 4, by + 15)], body_b)
        c.line(cx - 4, by + 7, cx + 6, by + 3, body_hi)
        # Iconic neon-green geometric shoulder & torso bands (from reference 2!)
        c.line(cx - 2, by + 6, cx + 2, by + 10, neon_g)
        c.line(cx + 2, by + 4, cx + 5, by + 8, neon_g)
        c.px(cx + 3, by + 6, neon_hi)

        # Front predatory arm + glowing neon-green wrist bracer + sharp claws
        if pose == "bite" and idx in (1, 2):
            _thick_line(c, cx + 8, by + 5, cx + 20, by + 8, body_b, 3)
            c.rect(cx + 16, by + 6, 3, 4, neon_g)
            c.line(cx + 20, by + 6, cx + 25, by + 4, claw)
            c.line(cx + 20, by + 9, cx + 25, by + 10, claw)
        else:
            _thick_line(c, cx + 6, by + 5, cx + 11, by + 14, body_b, 3)
            c.rect(cx + 9, by + 12, 4, 3, neon_g)  # glowing wrist bracer!
            c.px(cx + 10, by + 13, neon_hi)
            c.rect(cx + 11, by + 15, 4, 3, claw)

        # Sleek dragon-lizard head with long swept-back head spikes & glowing crimson eye!
        hx, hy = cx + 10, by - 4
        # Swept-back head spikes/frills
        _poly(c, [(hx, hy + 2), (hx - 13, hy - 6), (hx - 5, hy + 2)], body_b)
        _poly(c, [(hx - 1, hy + 4), (hx - 11, hy - 1), (hx - 3, hy + 5)], body_hi)
        _poly(c, [(hx, hy + 7), (hx - 7, hy + 12), (hx + 2, hy + 9)], body_b)

        jaw_wide = (pose == "tongue") or (pose == "bite" and idx in (1, 2))
        if jaw_wide:
            # WIDE OPEN FANGED JAWS! (matching reference 2!)
            # Upper snout angled upward
            _poly(c, [(hx - 1, hy + 2), (hx + 16, hy - 4), (hx + 14, hy + 1), (hx + 2, hy + 6)], body_b)
            # Lower jaw angled downward
            _poly(c, [(hx + 1, hy + 7), (hx + 15, hy + 11), (hx + 12, hy + 14), (hx - 1, hy + 10)], body_b)
            # Deep crimson mouth interior
            _poly(c, [(hx + 3, hy + 4), (hx + 13, hy + 1), (hx + 12, hy + 10), (hx + 3, hy + 8)], mouth_r)
            # Jagged white teeth along upper & lower jaws
            for t in range(4):
                c.px(hx + 6 + t * 2, hy + 1 - t // 2, teeth)
                c.px(hx + 6 + t * 2, hy + 9 + t // 2, teeth)
            if pose == "tongue" and idx in (1, 2):
                # Base of bright red whip-tongue shooting out!
                c.rect(hx + 8, hy + 5, 16, 2, eye_r)
                c.line(hx + 10, hy + 5, hx + 22, hy + 5, eye_hi)
        else:
            # Sleek pointed predatory snout
            _poly(c, [(hx - 1, hy + 2), (hx + 16, hy + 3), (hx + 13, hy + 8), (hx, hy + 9)], body_b)
            c.line(hx + 4, hy + 7, hx + 13, hy + 6, teeth)

        # Fierce glowing crimson slitted eye!
        c.ellipse(hx + 5, hy + 4, 2.5, 1.8, eye_r)
        c.px(hx + 5, hy + 4, eye_hi)
        c.px(hx + 6, hy + 4, OUTLINE)

        c.outline(OUTLINE)
        return c

    pack_strip([draw_lizard("idle", i) for i in range(4)], sprites_dir / "lizard_idle.png")
    pack_strip([draw_lizard("walk", i) for i in range(6)], sprites_dir / "lizard_walk.png")
    pack_strip([draw_lizard("bite", i) for i in range(5)], sprites_dir / "lizard_bite.png")
    pack_strip([draw_lizard("tongue", i) for i in range(4)], sprites_dir / "lizard_tongue.png")
    pack_strip([draw_lizard("collapse", i) for i in range(3)], sprites_dir / "lizard_collapse.png")
    pack_strip([draw_lizard("getup", i) for i in range(4)], sprites_dir / "lizard_getup.png")
    pack_strip([draw_lizard("flee", i) for i in range(4)], sprites_dir / "lizard_flee.png")
    pack_strip([draw_lizard("idle", 0), draw_lizard("idle", 1)], sprites_dir / "lizard_hurt.png")

    # Lizard Dialogue Portrait (44x44) for "Ох, зря вы зашли в эту игру"
    p = canvas_cls(44, 44, rgb(18, 14, 28))
    p.box(0, 0, 44, 44, rgb(64, 152, 92))
    p.box(1, 1, 42, 42, rgb(32, 26, 46))
    # Dark purple-green mist glow behind portrait
    p.circle(22, 22, 16, rgb(34, 22, 54))
    # Black spiky lizard head close-up facing left-ish/center
    _poly(p, [(10, 12), (28, 10), (38, 18), (32, 34), (14, 34), (8, 22)], body_b)
    _poly(p, [(24, 12), (40, 4), (32, 18)], body_b)
    _poly(p, [(28, 18), (42, 12), (34, 24)], body_hi)
    # Fierce glowing crimson eye
    p.ellipse(21, 20, 4.5, 3.0, eye_r)
    p.ellipse(20, 20, 2.0, 1.5, eye_hi)
    p.rect(19, 18, 2, 4, OUTLINE)
    # Toothy sinister grin + green neck rune
    p.line(10, 29, 24, 28, mouth_r)
    for tx in (12, 15, 18, 21):
        p.px(tx, 28, teeth)
    p.line(26, 33, 34, 36, neon_g)
    p.line(24, 36, 32, 39, neon_g)
    p.save_png(sprites_dir / "lizard_portrait.png")


# ---------------------------------------------------------------------------
# 3. SEWERS TILES, WIDE EXIT PIPE, BURST PIPE & SUBTERRANEAN BACKDROP
# ---------------------------------------------------------------------------


def build_sewer_tiles(canvas_cls, pack_strip, tiles_dir: Path) -> None:
    # 1. Wide underground sewer entrance pipe at the end of Level 1 (48x38)
    wp = canvas_cls(48, 38)
    iron_d = rgb(36, 44, 48)
    iron_m = rgb(62, 74, 80)
    iron_hi = rgb(104, 120, 126)
    green_mist = rgb(46, 178, 86)
    # Wide flanged top lip
    wp.rect(2, 2, 44, 10, iron_d)
    wp.rect(4, 3, 40, 7, iron_m)
    wp.rect(6, 4, 16, 4, iron_hi)
    # Dark interior shaft opening with eerie green sewer glow
    wp.rect(8, 3, 32, 4, rgb(12, 20, 18))
    wp.rect(11, 5, 26, 2, green_mist)
    # Vertical cylindrical pipe shaft going into ground
    wp.rect(6, 12, 36, 26, iron_d)
    wp.rect(8, 12, 30, 26, iron_m)
    wp.rect(10, 12, 10, 26, iron_hi)
    # Rivets along flange
    for rx in (6, 14, 24, 34, 41):
        wp.rect(rx, 8, 2, 2, iron_hi)
    wp.outline(OUTLINE)
    wp.save_png(tiles_dir / "sewer_pipe_exit.png")

    # 2. Burst central pipe in Sewers (44x46, 3 frames: 0-1 leaking broken, 2 repaired with welded patch!)
    burst_frames = []
    for st in range(3):
        c = canvas_cls(44, 46)
        c.rect(14, 2, 16, 44, iron_d)
        c.rect(16, 2, 11, 44, iron_m)
        c.rect(18, 2, 4, 44, iron_hi)
        # Flanges
        c.rect(11, 8, 22, 4, iron_d)
        c.rect(12, 9, 20, 2, iron_hi)
        c.rect(11, 34, 22, 4, iron_d)
        c.rect(12, 35, 20, 2, iron_hi)
        if st < 2:
            # Jagged crack gushing toxic emerald water!
            c.rect(15, 19, 14, 9, rgb(14, 22, 18))
            c.line(15, 19, 28, 27, rgb(32, 40, 38))
            spray = rgb(72, 242, 118) if st == 0 else rgb(148, 255, 176)
            for sy in range(18, 29, 2):
                c.line(22, sy, 38 + (st * 3), sy - 2 + (sy % 3), spray)
                c.line(21, sy, 6 - (st * 3), sy - 1 + (sy % 3), spray)
        else:
            # Repaired! Heavy riveted copper/steel patch clamp sealed tight
            c.rect(12, 17, 20, 13, rgb(92, 68, 44))
            c.rect(13, 18, 18, 11, rgb(134, 102, 66))
            c.rect(14, 19, 16, 2, rgb(186, 152, 104))
            for bx, by in ((14, 19), (28, 19), (14, 26), (28, 26)):
                c.rect(bx, by, 2, 2, iron_hi)
        c.outline(OUTLINE)
        burst_frames.append(c)
    pack_strip(burst_frames, tiles_dir / "sewer_burst_pipe.png")

    # 3. Damp Mossy Sewer Brick Tile (32x32)
    tile = canvas_cls(32, 32, rgb(20, 26, 24))
    rng = random.Random(101)
    for row in range(4):
        y0 = row * 8
        off = 8 if row % 2 else 0
        for col in range(-1, 3):
            x0 = col * 16 + off
            sh = rng.randint(-4, 5)
            bc = rgb(30 + sh, 40 + sh, 38 + sh)
            tile.rect(x0 + 1, y0 + 1, 14, 6, bc)
            tile.rect(x0 + 1, y0 + 1, 14, 1, rgb(46 + sh, 62 + sh, 54 + sh))
    # Subtle moss/slime edge on top
    for x in range(32):
        if (x * 5) % 4 != 0:
            tile.rect(x, 0, 1, 2, rgb(42, 116, 62))
            tile.px(x, 0, rgb(68, 168, 86))
    tile.save_png(tiles_dir / "sewer_stone.png")

    # 4. TMNT-style Dark Subterranean Sewer Backdrop (480x270)
    bg = canvas_cls(480, 270)
    for y in range(270):
        t = y / 270.0
        # Deep darkness near ceiling -> moody emerald underglow near toxic green water!
        r = int(8 + 10 * t)
        g = int(11 + 42 * (t ** 2))
        b = int(14 + 14 * t)
        bg.rect(0, y, 480, 1, rgb(r, g, b))
    # Distant vaulted brick arches & silhouetted massive background sewer pipes
    for ax in range(0, 480, 120):
        bg.rect(ax, 18, 22, 210, rgb(14, 22, 20))
        bg.rect(ax + 22, 18, 98, 16, rgb(14, 22, 20))
        # Dark recessed tunnel arch shadow
        bg.ellipse(ax + 71, 86, 36, 48, rgb(7, 12, 11))
        bg.rect(ax + 35, 86, 72, 130, rgb(7, 12, 11))
        # Distant iron grate bars
        for gx in range(ax + 44, ax + 100, 10):
            bg.rect(gx, 72, 2, 68, rgb(18, 30, 26))
    # Overhead horizontal silhouette pipes
    bg.rect(0, 26, 480, 9, rgb(22, 34, 30))
    bg.rect(0, 27, 480, 2, rgb(34, 54, 46))
    bg.rect(0, 48, 480, 6, rgb(18, 28, 26))
    bg.save_png(tiles_dir / "sewer_bg.png")
