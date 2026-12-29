"""16-bit Pixel Art generator for Level 17: The edge of the map (Junk Island & Trash Monster Boss!).
Generates:
- TrashMonsterBoss strips (112x108 x 4 frames): trash_{idle,walk,charge,fire,magnet,melee}.png
- Broken round cockpit cabin (60x52 x 2 frames): trash_cabin_broken.png
- Trash fire-burst projectile (14x10 x 2 frames): proj_trash_fire.png
- Island junk/treasure cover barricades (44x36): junk_cover_{0,1,2}.png
- Island sky/ocean backdrop (480x270): junk_island_bg.png
- Central junk & treasure mound midground (480x150): junk_mound_bg.png
- Island sandy-scrap ground tile (32x32): junk_island_tile.png
"""

from __future__ import annotations

import math
import random
from pathlib import Path

OUTLINE = (16, 12, 14, 255)


def rgb(r: int, g: int, b: int, a: int = 255):
    return (r, g, b, a)


def _poly(c, pts, col):
    if not pts:
        return
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    min_y = max(0, int(min(ys)))
    max_y = min(c.h - 1, int(max(ys)))
    n = len(pts)
    for y in range(min_y, max_y + 1):
        nodes = []
        j = n - 1
        for i in range(n):
            yi, yj = pts[i][1], pts[j][1]
            xi, xj = pts[i][0], pts[j][0]
            if (yi < y <= yj) or (yj < y <= yi):
                nodes.append(xi + (y - yi) / (yj - yi) * (xj - xi))
            j = i
        nodes.sort()
        for k in range(0, len(nodes) - 1, 2):
            x0 = max(0, int(round(nodes[k])))
            x1 = min(c.w - 1, int(round(nodes[k + 1])))
            for x in range(x0, x1 + 1):
                c.px(x, y, col)


def _limb(c, x0, y0, x1, y1, col, w=3):
    steps = max(1, int(math.hypot(x1 - x0, y1 - y0)))
    r = max(1, w // 2)
    for s in range(steps + 1):
        t = s / steps
        c.circle(int(x0 + (x1 - x0) * t), int(y0 + (y1 - y0) * t), r, col)


def _draw_spotlight(c, x, y, glow_extra: bool = False):
    """Yellow caged shoulder floodlight faithful to Trash Monster photo!"""
    c.circle(x, y, 8, rgb(124, 62, 34))
    c.circle(x, y, 6, rgb(255, 242, 134) if not glow_extra else rgb(255, 252, 198))
    c.circle(x, y, 4, rgb(255, 252, 204))
    # Dark grill cross-bars over the spotlight glass
    c.line(x - 6, y, x + 6, y, rgb(48, 30, 22))
    c.line(x, y - 6, x, y + 6, rgb(48, 30, 22))
    c.line(x - 4, y - 4, x - 4, y + 4, rgb(48, 30, 22))
    c.line(x + 4, y - 4, x + 4, y + 4, rgb(48, 30, 22))


def _draw_trash_monster_frame(canvas_cls, pose: str, idx: int):
    """112x108 Trash Monster Boss facing RIGHT (auto-flipped left by SpriteManager):
    - Round rusted-brown cockpit sphere head w/ glowing orange-red eyes & white zigzag toothed grin + top hatch chimney!
    - Twin caged yellow shoulder floodlights + hanging colorful scrap charms!
    - Left green-rusted claw-cannon (rapid fireballs) & Right yellow-gold magnetic scoop-claw!
    - Heavy wheel-legs that fold into high-speed rolling treads during charge!"""
    c = canvas_cls(112, 108)
    rust = rgb(138, 66, 36)
    rust_hi = rgb(178, 92, 52)
    rust_dk = rgb(78, 36, 22)
    olive = rgb(76, 98, 56)
    olive_hi = rgb(108, 132, 78)
    yel = rgb(212, 168, 56)
    yel_dk = rgb(138, 104, 34)
    steel = rgb(92, 98, 108)
    steel_dk = rgb(48, 52, 60)
    eye_out = rgb(228, 76, 24)
    eye_in = rgb(255, 186, 54)

    bob = (0, -2, 0, 1)[idx % 4] if pose in ("idle", "walk") else (0, -1, 1, 0)[idx % 4]
    if pose == "charge":
        bob += 8  # Crouches low onto wheel-feet to ram forward!
    cx, cy = 54, 52 + bob
    foot_y = 104

    # 1. Heavy Wheel-Legs (roll smoothly on spinning spoked wheels when charging!)
    step = (0, 6, 0, -6)[idx % 4] if pose == "walk" else 0
    wheel_rot = idx * 45.0 if pose in ("walk", "charge") else 0.0
    for side, wx in ((-1, cx - 18 - step), (1, cx + 18 + step)):
        hip_x = cx + side * 14
        hip_y = cy + 20
        knee_x = wx + side * (4 if pose != "charge" else 8)
        knee_y = foot_y - (18 if pose != "charge" else 13)
        _limb(c, hip_x, hip_y, knee_x, knee_y, rust_dk, 7)
        _limb(c, hip_x, hip_y, knee_x, knee_y, rust, 4)
        _limb(c, knee_x, knee_y, wx, foot_y - 9, steel_dk, 7)
        # Heavy iron roller wheel at the foot!
        wy = foot_y - 9
        c.circle(wx, wy, 9, steel_dk)
        c.circle(wx, wy, 6, steel)
        c.circle(wx, wy, 2, yel)
        for a_off in (0, 90):
            ar = math.radians(wheel_rot + a_off)
            c.line(wx - int(math.cos(ar) * 5), wy - int(math.sin(ar) * 5), wx + int(math.cos(ar) * 5), wy + int(math.sin(ar) * 5), rgb(28, 30, 36))
        if pose == "charge":
            # Fiery wheel sparks kicking backward!
            c.circle(wx - 11 - (idx % 2) * 4, foot_y - 3, 2, rgb(255, 224, 96))
            c.px(wx - 15, foot_y - 5, rgb(255, 128, 42))

    # 2. Shoulder Crane Frames + Twin Yellow Caged Floodlights + Dangling Colorful Trinkets!
    # Back/left crane arm (greenish-orange scrap turret housing)
    c.rect(cx - 34, cy - 30, 14, 34, yel_dk)
    c.rect(cx - 32, cy - 28, 10, 30, yel)
    c.line(cx - 34, cy - 18, cx - 20, cy - 18, rust_dk)
    _draw_spotlight(c, cx - 28, cy - 36, glow_extra=(pose in ("charge", "fire")))
    # Hanging colorful chimes/trinkets on left shoulder (photo detail!)
    for i_t, (tx, tcol) in enumerate(((cx - 31, rgb(76, 198, 232)), (cx - 26, rgb(186, 86, 174)), (cx - 22, rgb(246, 186, 62)))):
        sway = int(math.sin(idx * 1.5 + i_t) * 2)
        c.line(tx, cy - 24, tx + sway, cy - 8, steel_dk)
        c.rect(tx + sway - 1, cy - 14 + i_t * 2, 3, 4, tcol)

    # Right crane arm (orange-red gantry + spotlight)
    c.rect(cx + 20, cy - 30, 14, 34, rust_dk)
    c.rect(cx + 22, cy - 28, 10, 30, rgb(196, 78, 38))
    _draw_spotlight(c, cx + 28, cy - 36, glow_extra=(pose in ("charge", "magnet")))

    # 3. Left Back Arm (Green-Rusted Machine-Gun Fireball Claw-Cannon!)
    fx_off = 12 if pose in ("fire", "melee") else 0
    fy_off = -4 if pose == "fire" else (8 if pose == "melee" and idx in (1, 2) else 0)
    _limb(c, cx + 24, cy - 2, cx + 38 + fx_off, cy + 4 + fy_off, olive, 8)
    _limb(c, cx + 24, cy - 2, cx + 38 + fx_off, cy + 4 + fy_off, olive_hi, 4)
    # Claw-cannon muzzle + twin jaws
    gx, gy = cx + 42 + fx_off, cy + 4 + fy_off
    c.rect(gx - 6, gy - 6, 14, 12, olive)
    c.rect(gx + 4, gy - 4, 8, 8, steel_dk)
    _poly(c, [(gx + 4, gy - 6), (gx + 14, gy - 9), (gx + 11, gy - 3)], steel)
    _poly(c, [(gx + 4, gy + 6), (gx + 14, gy + 9), (gx + 11, gy + 3)], steel)
    if pose == "fire":
        # Blazing machine-gun muzzle flash!
        rad = 6 if idx % 2 == 0 else 4
        c.circle(gx + 14, gy, rad, rgb(255, 118, 32))
        c.circle(gx + 15, gy, max(2, rad - 2), rgb(255, 242, 138))

    # 4. Main Center Round Cockpit Sphere-Head (1-to-1 from photo 1!)
    # Top cylindrical hatch chimney
    c.rect(cx - 10, cy - 37, 20, 14, rust_dk)
    c.rect(cx - 8, cy - 36, 16, 12, rust)
    c.rect(cx - 9, cy - 38, 18, 3, rust_hi)
    # Armored lower collar & iron chassis
    c.rect(cx - 22, cy + 14, 44, 14, steel_dk)
    c.rect(cx - 18, cy + 16, 36, 10, rust_dk)
    # Huge round rusted-brown sphere head!
    c.circle(cx, cy - 2, 24, rust_dk)
    c.circle(cx, cy - 3, 22, rust)
    c.circle(cx - 5, cy - 9, 14, rust_hi)
    # Gritty dark weathered scrap streaks across the sphere (photo detail!)
    c.line(cx - 14, cy - 12, cx - 2, cy - 4, rust_dk)
    c.line(cx - 8, cy - 18, cx + 6, cy - 10, rust_dk)
    c.line(cx - 16, cy + 2, cx - 4, cy + 10, rust_dk)
    # Twin HUGE glowing angled orange-red eyes!
    _poly(c, [(cx - 18, cy - 10), (cx - 6, cy - 18), (cx - 2, cy - 6), (cx - 14, cy - 1)], eye_out)
    _poly(c, [(cx - 15, cy - 9), (cx - 8, cy - 14), (cx - 5, cy - 7), (cx - 12, cy - 4)], eye_in)
    _poly(c, [(cx + 2, cy - 18), (cx + 16, cy - 11), (cx + 18, cy - 1), (cx + 4, cy - 6)], eye_out)
    _poly(c, [(cx + 5, cy - 15), (cx + 14, cy - 10), (cx + 14, cy - 4), (cx + 6, cy - 7)], eye_in)
    # Iconic wide white zigzag toothed grin band!
    _poly(c, [(cx - 22, cy + 4), (cx, cy + 8), (cx + 22, cy + 2), (cx + 20, cy + 11), (cx, cy + 16), (cx - 20, cy + 12)], rgb(228, 226, 214))
    # Sharp dark zigzag teeth line inside the grin!
    zpts = [
        (cx - 19, cy + 7), (cx - 14, cy + 12), (cx - 9, cy + 8), (cx - 4, cy + 13),
        (cx + 2, cy + 9), (cx + 8, cy + 13), (cx + 14, cy + 7), (cx + 19, cy + 10),
    ]
    for i_z in range(len(zpts) - 1):
        c.line(zpts[i_z][0], zpts[i_z][1], zpts[i_z + 1][0], zpts[i_z + 1][1], rgb(42, 34, 30))

    # 5. Right Front Arm (Yellow-Metal Magnetic Scoop-Claw!)
    mx_off = 10 if pose == "magnet" else (14 if pose == "melee" and idx in (1, 2) else 0)
    my_off = -4 if pose == "magnet" else (10 if pose == "melee" and idx in (1, 2) else 0)
    sh_x, sh_y = cx - 22, cy + 6
    hand_x, hand_y = cx - 28 + mx_off * 2, cy + 24 + my_off
    if pose in ("magnet", "melee"):
        hand_x = cx + 22 + mx_off
        hand_y = cy + 18 + my_off
    _limb(c, sh_x, sh_y, (sh_x + hand_x) // 2, hand_y - 6, yel_dk, 8)
    _limb(c, sh_x, sh_y, (sh_x + hand_x) // 2, hand_y - 6, yel, 5)
    # Heavy magnetic claw bucket / pincer
    c.rect(hand_x - 8, hand_y - 7, 16, 14, yel)
    c.rect(hand_x - 6, hand_y - 5, 12, 10, yel_dk)
    # Horseshoe magnet prongs glowing electric blue-violet during magnet pull!
    m_col = rgb(92, 186, 255) if pose == "magnet" else steel
    _poly(c, [(hand_x + 4, hand_y - 8), (hand_x + 15, hand_y - 10), (hand_x + 13, hand_y - 3), (hand_x + 4, hand_y - 3)], m_col)
    _poly(c, [(hand_x + 4, hand_y + 8), (hand_x + 15, hand_y + 10), (hand_x + 13, hand_y + 3), (hand_x + 4, hand_y + 3)], m_col)
    if pose == "magnet":
        c.circle(hand_x + 14, hand_y, 5 + (idx % 2) * 2, rgb(92, 212, 255, 150), fill=False)
        c.circle(hand_x + 14, hand_y, 2, rgb(212, 248, 255))

    c.outline(OUTLINE)
    return c


def build_junk_assets(canvas_cls, pack_strip, sprites_dir: Path, tiles_dir: Path) -> None:
    """Generates all Level 17 (The edge of the map) sprites, covers & backgrounds."""
    # 1. Trash Monster Boss strips (112x108 x 4 frames)
    for pose in ("idle", "walk", "charge", "fire", "magnet", "melee"):
        pack_strip([_draw_trash_monster_frame(canvas_cls, pose, i) for i in range(4)], sprites_dir / f"trash_{pose}.png")

    # 2. Broken Round Cockpit Cabin after Boss Collapse (60x52 x 2 frames: closed hatch vs open hatch for Chupacabra!)
    cab_frames = []
    for open_hatch in (False, True):
        cb = canvas_cls(60, 52)
        rust = rgb(138, 66, 36)
        rust_hi = rgb(178, 92, 52)
        rust_dk = rgb(78, 36, 22)
        # Resting scrap rubble around the fallen round cabin
        _poly(cb, [(4, 50), (14, 38), (46, 38), (56, 50)], rgb(62, 56, 54))
        cb.circle(30, 30, 20, rust_dk)
        cb.circle(30, 29, 18, rust)
        cb.circle(26, 23, 11, rust_hi)
        # Flickering dim orange eyes + zigzag grin
        _poly(cb, [(16, 24), (24, 18), (26, 26), (18, 29)], rgb(146, 54, 24))
        _poly(cb, [(34, 18), (44, 24), (43, 30), (35, 26)], rgb(146, 54, 24))
        _poly(cb, [(13, 34), (30, 38), (47, 34), (45, 42), (30, 45), (15, 42)], rgb(214, 210, 198))
        cb.line(15, 37, 22, 41, rgb(42, 34, 30))
        cb.line(22, 41, 30, 37, rgb(42, 34, 30))
        cb.line(30, 37, 38, 41, rgb(42, 34, 30))
        cb.line(38, 41, 45, 36, rgb(42, 34, 30))
        # Top hatch cylinder (closed vs swung open!)
        if not open_hatch:
            cb.rect(21, 5, 18, 10, rust_dk)
            cb.rect(23, 6, 14, 8, rust)
            cb.rect(20, 4, 20, 3, rust_hi)
        else:
            cb.rect(21, 8, 18, 7, rgb(18, 14, 16))
            # Open lid tilted to the left!
            _poly(cb, [(10, 2), (22, 8), (19, 12), (7, 6)], rust_hi)
        cb.outline(OUTLINE)
        cab_frames.append(cb)
    pack_strip(cab_frames, sprites_dir / "trash_cabin_broken.png")

    # 3. Trash Machine-Gun Fireball Projectile (14x10 x 2 frames)
    pf_frames = []
    for i in range(2):
        pf = canvas_cls(14, 10)
        pf.circle(9, 5, 4, rgb(236, 74, 24))
        pf.circle(9, 5, 2, rgb(255, 228, 96))
        _poly(pf, [(0 + i, 5), (7, 2), (7, 8)], rgb(214, 62, 22))
        pf.px(10, 4, rgb(255, 255, 228))
        pf.outline(OUTLINE)
        pf_frames.append(pf)
    pack_strip(pf_frames, sprites_dir / "proj_trash_fire.png")

    # 4. 3 Solid Junk & Treasure Cover Barricades (44x36 — hero hides behind them to block Trash Monster fireballs!)
    for cid in range(3):
        cv = canvas_cls(44, 36)
        if cid == 0:
            # Rusted steel plate + tire + golden goblet & ruby chest!
            _poly(cv, [(4, 35), (8, 10), (36, 12), (40, 35)], rgb(118, 62, 36))
            cv.rect(8, 14, 26, 19, rgb(146, 82, 46))
            cv.line(10, 18, 32, 18, rgb(76, 38, 22))
            cv.line(10, 26, 32, 26, rgb(76, 38, 22))
            cv.circle(12, 27, 7, rgb(36, 38, 44))
            cv.circle(12, 27, 3, rgb(112, 118, 128))
            # Gleaming golden chalice & ruby peeking over top!
            cv.rect(24, 6, 8, 6, rgb(246, 206, 62))
            cv.rect(26, 12, 4, 3, rgb(206, 158, 38))
            cv.circle(34, 10, 3, rgb(238, 46, 76))
            cv.px(33, 9, rgb(255, 198, 212))
        elif cid == 1:
            # Wooden treasure crate + giant iron gear + emerald gems & scrap pipe!
            cv.rect(4, 12, 26, 23, rgb(104, 68, 42))
            cv.rect(6, 14, 22, 19, rgb(134, 92, 56))
            cv.line(6, 14, 27, 32, rgb(76, 48, 28))
            cv.line(27, 14, 6, 32, rgb(76, 48, 28))
            # Giant gear leaning on right
            cv.circle(32, 25, 9, rgb(84, 92, 102))
            cv.circle(32, 25, 4, rgb(42, 46, 54))
            # Gold coins & emerald pile on top of crate
            for gx, gy, gcol in ((10, 10, rgb(252, 214, 68)), (15, 8, rgb(52, 228, 142)), (21, 9, rgb(252, 214, 68)), (18, 6, rgb(88, 212, 255))):
                cv.circle(gx, gy, 3, gcol)
        else:
            # Tilted old CRT monitor + knight helmet + rusted iron beams + gold crown!
            cv.rect(6, 14, 32, 21, rgb(74, 88, 62))
            cv.rect(9, 17, 18, 13, rgb(42, 62, 68))
            cv.line(11, 20, 24, 27, rgb(118, 212, 224))
            cv.rect(28, 10, 10, 25, rgb(132, 68, 40))
            # Gleaming gold crown on top!
            _poly(cv, [(12, 14), (12, 7), (16, 11), (20, 6), (24, 11), (28, 7), (28, 14)], rgb(252, 212, 64))
            cv.px(20, 9, rgb(238, 42, 72))
        cv.outline(OUTLINE)
        pack_strip([cv], tiles_dir / f"junk_cover_{cid}.png")

    # 5. Bright Sunny Sky & Ocean Horizon Backdrop (480x270 — matching Trash Monster bright cloudy sky photo!)
    bg = canvas_cls(480, 270)
    for y in range(196):
        t = y / 195.0
        bg.line(0, y, 479, y, rgb(int(76 + 88 * t), int(152 + 72 * t), int(236 + 18 * t)))
    # Fluffy bright sunlit cumulus clouds (photo 1 sky vibe!)
    rng = random.Random(1717)
    for cx_c, cy_c, rad in ((64, 48, 24), (92, 42, 28), (122, 50, 20), (246, 38, 26), (278, 44, 30), (312, 48, 20), (412, 56, 24), (442, 50, 26)):
        bg.circle(cx_c, cy_c + 4, rad, rgb(186, 214, 242))
        bg.circle(cx_c, cy_c, rad - 2, rgb(244, 248, 255))
    # Distant sunlit turquoise-blue ocean below horizon (y=192..270)
    for y in range(192, 270):
        t = (y - 192) / 78.0
        bg.line(0, y, 479, y, rgb(int(36 - 16 * t), int(126 - 48 * t), int(188 - 54 * t)))
    for _ in range(90):
        wx = rng.randint(0, 464)
        wy = rng.randint(196, 262)
        bg.line(wx, wy, wx + rng.randint(6, 18), wy, rgb(128, 218, 248, 170))
    # Distant rocky sea stacks on the horizon
    _poly(bg, [(26, 194), (56, 162), (88, 194)], rgb(92, 134, 168))
    _poly(bg, [(376, 194), (418, 152), (456, 194)], rgb(86, 128, 164))
    pack_strip([bg], tiles_dir / "junk_island_bg.png")

    # 6. Central Island Junk & Treasure Mound (480x150 transparent foreground mountain of scrap, gold & relics!)
    jm = canvas_cls(480, 150)
    # Layered silhouettes of towering scrap piles
    _poly(jm, [(18, 149), (74, 88), (138, 66), (218, 34), (276, 48), (344, 26), (416, 78), (464, 149)], rgb(78, 56, 46))
    _poly(jm, [(40, 149), (112, 82), (192, 54), (260, 62), (336, 44), (402, 92), (446, 149)], rgb(104, 72, 54))
    # Protruding rusted girders, steel pipes & giant gears sticking out of the junk mountain!
    _limb(jm, 118, 92, 90, 48, rgb(138, 72, 42), 5)
    _limb(jm, 232, 62, 256, 18, rgb(86, 94, 104), 6)
    _limb(jm, 348, 56, 386, 24, rgb(148, 76, 44), 5)
    for gx, gy, gr in ((148, 108, 16), (294, 96, 20), (376, 116, 14)):
        jm.circle(gx, gy, gr, rgb(64, 68, 76))
        jm.circle(gx, gy, gr - 4, rgb(96, 102, 112))
        jm.circle(gx, gy, 5, rgb(42, 46, 52))
    # Scattered colorful scrap plates, old TVs, tires, knight shields!
    for rx, ry, rw, rh, rc in (
        (82, 116, 28, 20, rgb(76, 104, 68)),
        (178, 86, 32, 24, rgb(164, 92, 46)),
        (234, 108, 34, 26, rgb(188, 146, 48)),
        (314, 112, 28, 22, rgb(72, 106, 118)),
        (388, 122, 26, 18, rgb(142, 62, 44)),
    ):
        jm.rect(rx, ry, rw, rh, rc)
        jm.box(rx, ry, rw, rh, rgb(32, 24, 22))
    # Sparkling treasures mixed into the junk heap: gold chests, chalices, rubies, emeralds & diamonds!
    rng_t = random.Random(777)
    for _ in range(44):
        tx = rng_t.randint(56, 424)
        ty = rng_t.randint(68, 140)
        tcol = rng_t.choice((rgb(255, 218, 68), rgb(246, 56, 86), rgb(62, 238, 154), rgb(96, 228, 255), rgb(255, 246, 168)))
        jm.circle(tx, ty, rng_t.choice((2, 3)), tcol)
        jm.px(tx - 1, ty - 1, rgb(255, 255, 255))
    jm.outline(OUTLINE)
    pack_strip([jm], tiles_dir / "junk_mound_bg.png")

    # 7. Junk Island Ground Tile (32x32 — warm island earth/rock dusted with scrap metal & glinting coins!)
    jt = canvas_cls(32, 32)
    jt.rect(0, 0, 32, 32, rgb(78, 64, 52))
    jt.rect(0, 0, 32, 6, rgb(162, 134, 86))
    jt.rect(0, 0, 32, 2, rgb(206, 178, 118))
    jt.rect(0, 6, 32, 2, rgb(54, 42, 34))
    for bx, by, bw, bh, bc in ((3, 10, 11, 7, rgb(96, 78, 62)), (18, 12, 11, 8, rgb(62, 52, 44)), (6, 22, 13, 7, rgb(92, 74, 58)), (22, 24, 8, 6, rgb(116, 68, 44))):
        jt.rect(bx, by, bw, bh, bc)
    # Embedded metal rivet & glinting gold coin in the dirt
    jt.rect(14, 4, 3, 2, rgb(252, 214, 72))
    jt.px(26, 15, rgb(86, 224, 248))
    pack_strip([jt], tiles_dir / "junk_island_tile.png")
