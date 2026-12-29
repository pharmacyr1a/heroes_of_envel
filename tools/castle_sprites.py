"""16-bit dark-fantasy Castle Level 4 sprites: Flying Morgart Robots, Hecatoncheir Boss, Jetpack & Gorge Obstacles."""

from __future__ import annotations

import math
from pathlib import Path
from typing import Tuple

Color = Tuple[int, int, int, int]
OUTLINE: Color = (18, 14, 26, 255)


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
# 1. FLYING SHIELDLESS MORGART ROBOT (56x52) — twin thruster wings & diving cyan blades!
# ---------------------------------------------------------------------------


def build_flying_robot_sprites(canvas_cls, pack_strip, sprites_dir: Path) -> None:
    metal = rgb(44, 52, 60)
    metal_hi = rgb(86, 98, 108)
    metal_d = rgb(22, 26, 34)
    cyan = rgb(62, 236, 206)
    cyan_hi = rgb(198, 255, 246)
    cyan_sh = rgb(34, 152, 138)
    mask_iv = rgb(216, 202, 168)
    mask_sh = rgb(154, 138, 106)
    wire_r = rgb(164, 42, 48)

    def draw_flyer(pose: str, idx: int) -> object:
        c = canvas_cls(56, 52)
        if pose == "death":
            c.circle(28, 36, 7, metal_d, fill=False)
            c.ellipse(34, 38, 4.5, 5.0, mask_iv)
            c.rect(18, 38, 14, 4, metal)
            c.outline(OUTLINE)
            return c

        bob = int(math.sin(idx * 1.5) * 2) if pose == "hover" else 0
        cx, cy = 28, 22 + bob
        wing_flap = 3 if idx % 2 == 0 else -2

        # Twin dark mechanical thruster wings with glowing cyan energy edges!
        _poly(c, [(cx - 7, cy - 3), (cx - 23, cy - 11 + wing_flap), (cx - 19, cy - 2 + wing_flap), (cx - 8, cy + 3)], metal_d)
        c.line(cx - 22, cy - 10 + wing_flap, cx - 18, cy - 2 + wing_flap, cyan)
        _poly(c, [(cx + 7, cy - 3), (cx + 23, cy - 11 + wing_flap), (cx + 19, cy - 2 + wing_flap), (cx + 8, cy + 3)], metal)
        c.line(cx + 22, cy - 10 + wing_flap, cx + 18, cy - 2 + wing_flap, cyan)

        # Hover thruster plume underneath
        flame_h = 8 + (idx % 2) * 4 if pose == "hover" else 12
        _poly(c, [(cx - 4, cy + 9), (cx + 4, cy + 9), (cx, cy + 9 + flame_h)], rgb(54, 218, 198, 210))
        _poly(c, [(cx - 2, cy + 9), (cx + 2, cy + 9), (cx, cy + 7 + flame_h // 2)], cyan_hi)

        # Circular gear-ring torso + cyan core
        c.circle(cx, cy, 9, metal_d)
        c.circle(cx, cy, 8, metal)
        c.circle(cx, cy, 5, cyan_sh)
        c.circle(cx, cy, 3, cyan)
        for a in range(5):
            ang = -math.pi * 0.8 + a * 0.4
            c.rect(int(cx + math.cos(ang) * 9) - 1, int(cy + math.sin(ang) * 9) - 1, 3, 3, metal_hi)
        c.line(cx - 4, cy - 7, cx + 4, cy - 6, wire_r)

        # Carved ivory mask face with glowing cyan eyes
        mx, my = cx, cy - 1
        c.ellipse(mx, my, 4.8, 5.8, mask_iv)
        c.ellipse(mx - 2, my, 2.2, 4.8, mask_sh)
        c.line(mx - 2, my - 3, mx - 2, my + 3, metal_d)
        c.line(mx + 2, my - 3, mx + 2, my + 3, metal_d)
        c.rect(mx - 3, my - 1, 2, 3, cyan)
        c.px(mx - 2, my, cyan_hi)
        c.rect(mx + 1, my - 1, 2, 3, cyan)
        c.px(mx + 2, my, cyan_hi)

        # Twin downward diving cyan energy blades (NO shield!)
        if pose == "dive":
            _thick_line(c, cx - 8, cy + 4, cx - 13, cy + 16, metal, 2)
            _thick_line(c, cx - 13, cy + 16, cx - 11, cy + 27, cyan, 2)
            c.line(cx - 12, cy + 17, cx - 10, cy + 26, cyan_hi)
            _thick_line(c, cx + 8, cy + 4, cx + 13, cy + 16, metal, 2)
            _thick_line(c, cx + 13, cy + 16, cx + 11, cy + 27, cyan, 2)
            c.line(cx + 12, cy + 17, cx + 10, cy + 26, cyan_hi)
        else:
            _thick_line(c, cx - 8, cy + 3, cx - 14, cy + 11, metal, 2)
            _thick_line(c, cx - 14, cy + 11, cx - 18, cy + 18, cyan, 2)
            _thick_line(c, cx + 8, cy + 3, cx + 14, cy + 11, metal, 2)
            _thick_line(c, cx + 14, cy + 11, cx + 18, cy + 18, cyan, 2)

        c.outline(OUTLINE)
        return c

    pack_strip([draw_flyer("hover", i) for i in range(4)], sprites_dir / "flyer_hover.png")
    pack_strip([draw_flyer("dive", i) for i in range(2)], sprites_dir / "flyer_dive.png")
    pack_strip([draw_flyer("hurt", 0), draw_flyer("hurt", 1)], sprites_dir / "flyer_hurt.png")
    pack_strip([draw_flyer("death", 0)], sprites_dir / "flyer_death.png")


# ---------------------------------------------------------------------------
# 2. MASSIVE BOSS: HECATONCHEIR (112x104) — Muscular Morgart Colossus from ref 2!
#    Blazing orange gear core, cracked ivory mask w/ fiery red eyes, braided neon-cyan muscular cable arms,
#    and vertical black-steel shoulder plates with glowing cyan chevron strips!
# ---------------------------------------------------------------------------


def build_hecatoncheir_sprites(canvas_cls, pack_strip, sprites_dir: Path) -> None:
    dark = rgb(24, 30, 36)
    steel = rgb(44, 54, 62)
    steel_hi = rgb(78, 92, 102)
    cyan = rgb(48, 246, 198)
    cyan_d = rgb(24, 128, 108)
    cyan_hi = rgb(196, 255, 240)
    fire_o = rgb(246, 118, 28)
    fire_y = rgb(255, 202, 68)
    fire_r = rgb(198, 48, 22)
    mask_iv = rgb(214, 198, 168)
    mask_sh = rgb(146, 132, 106)
    gold_fin = rgb(164, 134, 66)

    def draw_boss(pose: str, idx: int) -> object:
        c = canvas_cls(112, 104)
        bob = int(math.sin(idx * math.pi * 0.5) * 2)
        cx, cy = 56, 46 + bob
        pulse = (idx % 2 == 0)

        # Massive coiled muscular braided cable-arms on LEFT and RIGHT (glowing cyan veins!)
        arm_sw = int(math.sin(idx * 1.5) * 4)
        for side in (-1, 1):
            # Upper shoulder bulge -> huge bicep -> heavy forearm cables!
            sx = cx + side * 34
            sy = cy - 6
            ex = cx + side * 44
            ey = cy + 20 + (arm_sw * side)
            fx = cx + side * 38
            fy = cy + 44 + (arm_sw * side // 2)
            # Thick braided dark muscle cable bundles
            _thick_line(c, sx, sy, ex, ey, dark, 12)
            _thick_line(c, sx + side * 2, sy + 2, ex, ey, steel, 8)
            _thick_line(c, ex, ey, fx, fy, dark, 10)
            _thick_line(c, ex, ey, fx, fy, steel, 6)
            # Glowing twisted cyan vein strands spiraling along both giant arms!
            for s in range(0, 24, 4):
                t = s / 24.0
                vx = int(sx + (ex - sx) * t + math.sin(t * 7.0 + idx) * 3)
                vy = int(sy + (ey - sy) * t)
                c.rect(vx - 1, vy, 3, 2, cyan if (s // 4) % 2 == 0 else cyan_d)
                vx2 = int(ex + (fx - ex) * t + math.cos(t * 7.0 + idx) * 3)
                vy2 = int(ey + (fy - ey) * t)
                c.rect(vx2 - 1, vy2, 3, 2, cyan if (s // 4) % 2 == 1 else cyan_d)
            # Heavy bronze-steel gauntlet fists
            c.rect(fx - 6, fy - 4, 12, 9, dark)
            c.rect(fx - 5, fy - 3, 10, 4, gold_fin)
            c.line(fx - 4, fy + 2, fx + 4, fy + 2, cyan)

        # Lower twisted cable legs / thrusters (compact & powerful for flying/hovering!)
        for side in (-1, 1):
            lx = cx + side * 14
            _thick_line(c, lx, cy + 22, lx + side * 5, cy + 46, dark, 7)
            _thick_line(c, lx, cy + 24, lx + side * 4, cy + 44, cyan_d, 2)
            if pose == "chase":
                # Blazing chase thruster jet beneath!
                _poly(c, [(lx - 4, cy + 45), (lx + 4, cy + 45), (lx, cy + 54 + (3 if pulse else 0))], fire_o)
                c.circle(lx, cy + 47, 2, fire_y)

        # Giant circular armored outer torso shell with glowing cyan outer wire rings!
        c.circle(cx, cy, 31, dark)
        c.circle(cx, cy, 29, steel)
        c.circle(cx, cy, 27, dark)
        c.circle(cx, cy, 29, cyan_d, fill=False)
        c.circle(cx, cy, 24, fire_r)
        # Blazing molten orange-gold furnace core!
        c.circle(cx, cy, 21, fire_o)
        c.circle(cx, cy, 16, fire_y if pulse else fire_o)
        # Inner dark steel gear ring with glowing orange gear teeth (exact match to ref 2!)
        c.circle(cx, cy, 17, dark, fill=False)
        c.circle(cx, cy, 16, dark, fill=False)
        for g in range(8):
            ang = g * (math.tau / 8.0) + (0.2 if pulse else 0.0)
            gx = int(round(cx + math.cos(ang) * 14.5))
            gy = int(round(cy + math.sin(ang) * 14.5))
            c.rect(gx - 2, gy - 2, 4, 4, fire_y)

        # Twin vertical black-steel shoulder armor plates with glowing CYAN CHEVRONS (v v v) + shoulder fins!
        for side in (-1, 1):
            px = cx + side * 28 - 5
            py = cy - 28
            # Golden-bronze jagged wing fins atop shoulders
            _poly(c, [(px + 5, py + 2), (px + 5 + side * 18, py - 6), (px + 5 + side * 12, py + 4)], gold_fin)
            # Glowing ribbed thruster pods beside fins
            c.circle(px + 5 + side * 6, py + 5, 4, dark)
            c.line(px + 3 + side * 6, py + 4, px + 7 + side * 6, py + 4, cyan)
            c.line(px + 3 + side * 6, py + 6, px + 7 + side * 6, py + 6, cyan)
            # Vertical chevron plate
            c.rect(px, py + 8, 10, 26, dark)
            c.box(px, py + 8, 10, 26, steel_hi)
            for vy in (py + 12, py + 19, py + 26):
                c.line(px + 2, vy, px + 5, vy + 3, cyan)
                c.line(px + 8, vy, px + 5, vy + 3, cyan)
                c.px(px + 5, vy + 2, cyan_hi)

        # ICONIC CRACKED IVORY FACE MASK WITH FIERY GLOWING RED-ORANGE EYES!
        mx, my = cx, cy
        c.ellipse(mx, my, 11.5, 14.5, mask_iv)
        c.ellipse(mx - 4, my + 1, 5.5, 12.0, mask_sh)
        # Dramatic dark cracks across upper mask forehead & cheek (from ref 2!)
        c.line(mx - 3, my - 13, mx - 1, my - 7, dark)
        c.line(mx - 1, my - 7, mx - 5, my - 3, dark)
        c.line(mx - 1, my - 7, mx + 2, my - 4, dark)
        c.line(mx + 4, my + 8, mx + 8, my + 11, dark)
        # Wavy carved mouth/chin grooves
        for wy in (my + 5, my + 7, my + 9):
            c.line(mx - 8, wy + 2, mx, wy - 1, mask_sh)
            c.line(mx, wy - 1, mx + 8, wy + 2, mask_sh)
        # Fiery glowing red-orange oval eyes with bright yellow vertical slit irises!
        for ex in (mx - 5, mx + 5):
            c.circle(ex, my - 1, 4, fire_r)
            c.circle(ex, my - 1, 3, fire_o)
            c.rect(ex - 1, my - 3, 2, 4, fire_y)
            c.px(ex, my - 1, rgb(255, 252, 224))

        c.outline(OUTLINE)
        return c

    pack_strip([draw_boss("idle", i) for i in range(4)], sprites_dir / "hecatoncheir_idle.png")
    pack_strip([draw_boss("chase", i) for i in range(4)], sprites_dir / "hecatoncheir_chase.png")
    pack_strip([draw_boss("hurt", 0), draw_boss("hurt", 1)], sprites_dir / "hecatoncheir_hurt.png")


# ---------------------------------------------------------------------------
# 3. CASTLE PROPS: Jetpack Pickup, Worn Jetpack, Jet Bolt, Blocked Pipe & Gorge Obstacles
# ---------------------------------------------------------------------------


def build_castle_tiles(canvas_cls, pack_strip, sprites_dir: Path, tiles_dir: Path) -> None:
    metal = rgb(92, 102, 118)
    metal_hi = rgb(164, 178, 198)
    metal_d = rgb(44, 50, 62)
    fire_o = rgb(248, 134, 42)
    fire_y = rgb(255, 232, 128)
    cyan = rgb(78, 228, 255)

    # 1. Jetpack Pickup standing on glowing pedestal at the cliff edge (28x32, 2 frames)
    jp_frames = []
    for f in range(2):
        c = canvas_cls(28, 32)
        # Pedestal stand
        c.rect(6, 26, 16, 5, metal_d)
        c.rect(8, 24, 12, 2, metal)
        # Twin sleek metallic rocket canisters + central harness + glowing cyan fuel gauge!
        bob = -1 if f == 1 else 0
        c.rect(5, 6 + bob, 7, 17, metal)
        c.rect(6, 7 + bob, 2, 14, metal_hi)
        c.rect(16, 6 + bob, 7, 17, metal)
        c.rect(17, 7 + bob, 2, 14, metal_hi)
        # Rocket nose cones
        _poly(c, [(5, 6 + bob), (8, 2 + bob), (12, 6 + bob)], rgb(206, 62, 54))
        _poly(c, [(16, 6 + bob), (19, 2 + bob), (23, 6 + bob)], rgb(206, 62, 54))
        # Center bridge & glowing cyan core
        c.rect(11, 10 + bob, 6, 8, metal_d)
        c.rect(12, 12 + bob, 4, 4, cyan if f == 0 else rgb(196, 252, 255))
        # Nozzles
        c.rect(6, 23 + bob, 5, 2, metal_d)
        c.rect(17, 23 + bob, 5, 2, metal_d)
        c.outline(OUTLINE)
        jp_frames.append(c)
    pack_strip(jp_frames, tiles_dir / "jetpack_pickup.png")

    # 2. Worn Jetpack attached to hero's back (20x28, 2 frames with blazing thrust!)
    worn = []
    for f in range(2):
        c = canvas_cls(20, 28)
        c.rect(4, 3, 10, 14, metal)
        c.rect(5, 4, 3, 12, metal_hi)
        c.rect(8, 5, 4, 5, cyan)
        _poly(c, [(4, 3), (9, 0), (14, 3)], rgb(206, 62, 54))
        c.rect(5, 17, 8, 3, metal_d)
        # Blazing rocket exhaust flame!
        fh = 7 if f == 0 else 10
        _poly(c, [(5, 20), (13, 20), (9, 20 + fh)], fire_o)
        _poly(c, [(7, 20), (11, 20), (9, 19 + fh // 2)], fire_y)
        c.outline(OUTLINE)
        worn.append(c)
    pack_strip(worn, sprites_dir / "jetpack_worn.png")

    # 3. Jetpack Energy Cannon Shot (14x7, 2 frames, glowing cyan-gold bolt fired backward at Hecatoncheir!)
    bolts = []
    for f in range(2):
        c = canvas_cls(14, 7)
        c.rect(1, 2, 11, 3, cyan if f == 0 else rgb(118, 242, 255))
        c.rect(3, 1, 7, 5, rgb(76, 196, 255))
        c.rect(4, 2, 6, 3, rgb(238, 255, 255))
        c.outline(OUTLINE)
        bolts.append(c)
    pack_strip(bolts, sprites_dir / "proj_jet_bolt.png")

    # 4. Blocked Level 2 Exit Pipe (48x46 — heavy welded iron bars + stone rubble blocking the pipe!)
    bp = canvas_cls(48, 46)
    bp.rect(4, 6, 40, 40, rgb(66, 74, 82))
    bp.rect(2, 2, 44, 9, rgb(88, 98, 108))
    bp.rect(8, 11, 32, 35, rgb(24, 28, 32))
    # Heavy welded iron X-bars & rivets blocking entrance
    _thick_line(bp, 8, 12, 38, 42, rgb(146, 52, 46), 4)
    _thick_line(bp, 38, 12, 8, 42, rgb(146, 52, 46), 4)
    for bx in (14, 24, 34):
        bp.rect(bx, 11, 3, 34, rgb(114, 122, 134))
    bp.outline(OUTLINE)
    bp.save_png(tiles_dir / "blocked_pipe.png")

    # 5. Dark-Fantasy Alpine Castle Gorge Obstacle Pillar (34x160)
    pil = canvas_cls(34, 160)
    stone = rgb(72, 74, 92)
    stone_hi = rgb(104, 108, 128)
    stone_d = rgb(42, 44, 58)
    pil.rect(3, 0, 28, 160, stone)
    pil.rect(3, 0, 5, 160, stone_hi)
    pil.rect(25, 0, 6, 160, stone_d)
    for sy in range(0, 160, 14):
        pil.line(3, sy, 30, sy, stone_d)
        pil.line(3, sy + 1, 30, sy + 1, stone_hi)
        off = 12 if (sy // 14) % 2 == 0 else 20
        pil.line(off, sy, off, sy + 13, stone_d)
    # Iron reinforcing bands & medieval spikes along edges
    for by in (12, 68, 124):
        pil.rect(2, by, 30, 5, rgb(48, 52, 64))
        pil.px(6, by + 2, rgb(164, 174, 188))
        pil.px(26, by + 2, rgb(164, 174, 188))
    pil.outline(OUTLINE)
    pil.save_png(tiles_dir / "gorge_pillar.png")
