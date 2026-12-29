"""Generates stately, manicured medieval town assets for Level 21: 4K Filhdor!

The underground miner village from Level 16 has flourished into a proud, noble medieval town:
- filhdor_village_bg.png  (480x270 vaulted sunlit-crystal cavern hall + arches + chandeliers)
- filhdor_hut.png         (122x92 stately 1-story half-timbered stone manor with flower boxes)
- filhdor_hut_tall.png    (114x124 grand 2-story medieval guildhouse with banner turret)
- filhdor_fountain.png    (56x44 ornate carved stone square fountain with turquoise crystal water)
- filhdor_cobble_tile.png (32x32 manicured warm cobblestone paving tile)
"""

from __future__ import annotations

import math
import random
from pathlib import Path

from tools.mine_sprites import _crystal, _limb, _poly


def rgb(r: int, g: int, b: int, a: int = 255) -> tuple[int, int, int, int]:
    return (max(0, min(255, int(r))), max(0, min(255, int(g))), max(0, min(255, int(b))), a)


OUTLINE = rgb(16, 18, 28)


def build_filhdor_assets(canvas_cls, pack_strip, tiles_dir: Path) -> None:
    cyan = rgb(72, 238, 232)
    cyan_hi = rgb(198, 255, 252)
    cyan_dk = rgb(28, 126, 134)
    gold = rgb(246, 206, 92)
    gold_hi = rgb(255, 240, 172)
    gold_dk = rgb(164, 122, 44)
    slate = rgb(44, 72, 108)
    slate_hi = rgb(72, 112, 162)
    slate_dk = rgb(26, 44, 72)
    plaster = rgb(228, 218, 198)
    plaster_sh = rgb(196, 184, 162)
    timber = rgb(88, 56, 36)
    timber_hi = rgb(118, 78, 50)
    timber_dk = rgb(52, 32, 22)
    stone = rgb(124, 130, 144)
    stone_hi = rgb(164, 170, 184)
    stone_dk = rgb(76, 82, 96)

    # 1. Noble Vaulted Cavern Hall Backdrop (480x270)
    rng = random.Random(21400)
    bg = canvas_cls(480, 270)
    for y in range(270):
        t = y / 269.0
        for x in range(480):
            n = ((x * 11 + y * 23) ^ (x * 5)) & 7
            r = int(26 + 22 * t + n * 0.45)
            g = int(38 + 30 * t + n * 0.55)
            b = int(54 + 34 * t + n * 0.65)
            bg.px(x, y, rgb(r, g, b))

    # Grand carved gothic stone ceiling arches spanning the underground town
    for ax in range(0, 480, 120):
        bg.rect(ax, 0, 16, 270, rgb(36, 44, 58, 220))
        bg.rect(ax + 2, 0, 4, 270, rgb(62, 74, 94, 210))
        bg.rect(ax + 12, 0, 4, 270, rgb(22, 28, 38, 220))
        # Curved stone arch ribs
        for s in range(0, 121, 3):
            u = s / 120.0
            ay = int(46 - math.sin(u * math.pi) * 34)
            bg.rect(ax + s, ay, 4, 7, rgb(48, 58, 74, 210))
            bg.px(ax + s, ay, rgb(86, 102, 124, 210))
        # Hanging golden-crystal chandelier at center of each arch!
        ch_x = ax + 60
        bg.line(ch_x, 12, ch_x, 44, gold_dk)
        bg.circle(ch_x, 48, 16, rgb(255, 224, 134, 38))
        bg.circle(ch_x, 48, 9, rgb(124, 250, 246, 52))
        bg.rect(ch_x - 10, 44, 21, 3, gold)
        for ox in (-9, 0, 9):
            bg.rect(ch_x + ox - 1, 39, 3, 5, rgb(255, 246, 206))
            bg.px(ch_x + ox, 38, gold_hi)
        _crystal(bg, ch_x, 54, 8, 3, cyan_hi, cyan, cyan_dk)

    # Distant stately manor silhouettes on upper stone terrace (true depth!)
    for dx in (24, 148, 272, 392):
        bg.rect(dx, 114, 58, 96, rgb(34, 42, 56))
        _poly(bg, [(dx - 4, 114), (dx + 29, 86), (dx + 62, 114)], rgb(36, 56, 84))
        bg.line(dx + 29, 80, dx + 29, 88, gold)
        for wx in (dx + 12, dx + 36):
            bg.rect(wx, 128, 10, 12, rgb(255, 222, 128, 210))
            bg.rect(wx, 152, 10, 12, rgb(122, 246, 242, 180))

    # Sparkling turquoise ceiling crystal accents
    for cx_v in (28, 102, 224, 344, 456):
        _crystal(bg, cx_v, 24, 14, 3, cyan_hi, cyan, cyan_dk)

    pack_strip([bg], tiles_dir / "filhdor_village_bg.png")

    # 2. Stately 1-Story Medieval Manor House (122x92)
    h = canvas_cls(122, 92)
    # Neat carved stone chimney on right roof
    h.rect(90, 6, 13, 28, stone)
    h.rect(88, 5, 17, 4, stone_hi)
    h.rect(91, 9, 4, 22, stone_hi)
    # Clean cream plaster main walls
    h.rect(12, 36, 98, 42, plaster)
    h.rect(12, 36, 98, 4, plaster_sh)
    # Ashlar cut-stone stately foundation
    h.rect(10, 74, 102, 16, stone)
    h.rect(10, 74, 102, 2, stone_hi)
    for sx in range(18, 106, 14):
        h.line(sx, 76, sx, 89, stone_dk)
    h.line(10, 82, 111, 82, stone_dk)
    # Crisp dark oak half-timber frame (vertical posts + horizontal beams + X-bracing!)
    for px_t in (12, 42, 76, 106):
        h.rect(px_t, 36, 4, 38, timber)
        h.line(px_t + 1, 36, px_t + 1, 73, timber_hi)
    h.rect(12, 36, 98, 4, timber)
    h.rect(12, 54, 98, 3, timber)
    h.rect(12, 71, 98, 3, timber)
    # Decorative corner timber diagonals
    _limb(h, 15, 55, 24, 71, timber, 2)
    _limb(h, 106, 55, 97, 71, timber, 2)
    # Royal slate-blue pitched tiled roof with golden ridge & ornate gable trim!
    _poly(h, [(3, 38), (61, 6), (119, 38), (111, 41), (61, 14), (11, 41)], slate)
    _poly(h, [(7, 37), (61, 8), (115, 37), (61, 12)], slate_hi)
    for ry in (18, 25, 32):
        span = int((ry - 8) * 1.72)
        h.line(61 - span, ry, 61 + span, ry, slate_dk)
    # Golden crest finial at roof peak
    h.line(61, 2, 61, 9, gold)
    h.circle(61, 4, 2, gold_hi)
    # Central arched oak entrance door with carved stone arch surround & steps
    h.rect(48, 49, 26, 40, stone_hi)
    h.rect(50, 51, 22, 38, timber_dk)
    h.rect(52, 53, 18, 36, timber)
    h.line(61, 53, 61, 88, timber_dk)
    h.line(52, 63, 69, 63, gold_dk)
    h.line(52, 76, 69, 76, gold_dk)
    h.circle(65, 70, 2, gold_hi)
    h.rect(46, 87, 30, 3, stone_hi)
    # Twin warm leaded-glass windows with blooming flower boxes!
    for wx in (20, 82):
        h.rect(wx - 1, 42, 18, 17, timber_dk)
        h.rect(wx, 43, 16, 15, rgb(250, 214, 114))
        h.rect(wx + 1, 44, 14, 6, rgb(255, 244, 188))
        h.line(wx + 8, 43, wx + 8, 57, timber)
        h.line(wx, 50, wx + 15, 50, timber)
        # Manicured window flower box with lush green leaves & bright red/gold/cyan blossoms!
        h.rect(wx - 2, 59, 20, 5, timber)
        h.rect(wx - 1, 57, 18, 3, rgb(48, 158, 86))
        for fx, fcol in ((wx + 1, rgb(246, 78, 92)), (wx + 6, gold_hi), (wx + 11, cyan), (wx + 15, rgb(246, 78, 92))):
            h.rect(fx, 56, 2, 2, fcol)
    # Glowing crystal sconces flanking the front doorway
    for lx in (44, 78):
        h.circle(lx, 56, 6, rgb(76, 244, 234, 68))
        h.rect(lx - 2, 53, 4, 6, cyan)
        h.px(lx, 55, cyan_hi)
    h.outline(OUTLINE)
    pack_strip([h], tiles_dir / "filhdor_hut.png")

    # 3. Grand 2-Story Medieval Guildhouse / Stately Manor Tower (114x124)
    th = canvas_cls(114, 124)
    # Carved stone chimney + fluttering royal crimson-gold spire pennant
    th.rect(82, 10, 12, 26, stone)
    th.rect(80, 9, 16, 4, stone_hi)
    th.line(57, 2, 57, 14, gold)
    _poly(th, [(58, 3), (71, 6), (58, 10)], rgb(206, 46, 66))
    th.line(58, 6, 68, 6, gold_hi)
    # Ground floor: noble dressed stone arcade
    th.rect(12, 72, 90, 50, stone)
    th.rect(10, 106, 94, 16, stone_dk)
    th.rect(10, 104, 94, 3, stone_hi)
    for sx in range(18, 100, 14):
        th.line(sx, 74, sx, 121, stone_dk)
    # Arched grand doorway
    th.rect(44, 82, 26, 40, stone_hi)
    th.rect(46, 84, 22, 38, timber_dk)
    th.rect(48, 86, 18, 36, timber)
    th.circle(61, 104, 2, gold_hi)
    # Cantilevered upper half-timbered 2nd story (bright cream plaster + dark oak frame!)
    th.rect(6, 36, 102, 38, plaster)
    for px_t in (6, 36, 74, 104):
        th.rect(px_t, 36, 4, 38, timber)
        th.line(px_t + 1, 36, px_t + 1, 73, timber_hi)
    th.rect(6, 36, 102, 4, timber)
    th.rect(6, 70, 102, 5, timber)
    th.line(6, 71, 107, 71, gold_dk)
    # Carved corbel brackets under 2nd story
    _limb(th, 12, 82, 20, 74, timber, 3)
    _limb(th, 101, 82, 93, 74, timber, 3)
    # Ornate central balcony & golden guild crest!
    th.rect(41, 62, 32, 9, timber_dk)
    for bx_r in range(44, 71, 5):
        th.line(bx_r, 63, bx_r, 70, gold)
    th.circle(57, 50, 7, slate)
    th.circle(57, 50, 5, gold)
    th.circle(57, 50, 2, cyan_hi)
    # Warm sunlit leaded windows on both stories + flower boxes!
    for wx, wy in ((16, 44), (82, 44), (18, 82), (80, 82)):
        th.rect(wx - 1, wy - 1, 16, 15, timber_dk)
        th.rect(wx, wy, 14, 13, rgb(252, 218, 118))
        th.rect(wx + 1, wy + 1, 12, 5, rgb(255, 246, 194))
        th.line(wx + 7, wy, wx + 7, wy + 12, timber)
        th.line(wx, wy + 6, wx + 13, wy + 6, timber)
        th.rect(wx - 1, wy + 13, 16, 3, rgb(48, 162, 88))
        th.px(wx + 2, wy + 12, rgb(246, 78, 92))
        th.px(wx + 7, wy + 12, gold_hi)
        th.px(wx + 11, wy + 12, cyan)
    # Steep royal slate-blue roof with golden crest trim!
    _poly(th, [(2, 38), (57, 10), (112, 38), (104, 41), (57, 18), (10, 41)], slate)
    _poly(th, [(6, 37), (57, 12), (108, 37), (57, 15)], slate_hi)
    for ry in (20, 27, 34):
        span = int((ry - 10) * 1.85)
        th.line(57 - span, ry, 57 + span, ry, slate_dk)
    th.circle(57, 13, 3, gold)
    th.outline(OUTLINE)
    pack_strip([th], tiles_dir / "filhdor_hut_tall.png")

    # 4. Ornate Carved Stone Crystal Fountain (56x44)
    fn = canvas_cls(56, 44)
    # Wide stepped marble basin
    fn.rect(4, 34, 48, 9, stone)
    fn.rect(6, 32, 44, 4, stone_hi)
    fn.rect(10, 32, 36, 4, cyan)
    fn.rect(12, 32, 32, 2, cyan_hi)
    # Sculpted central pedestal & upper bowl
    fn.rect(22, 16, 12, 18, stone)
    fn.rect(24, 16, 4, 18, stone_hi)
    fn.rect(15, 16, 26, 5, stone_hi)
    fn.rect(17, 15, 22, 2, cyan_hi)
    # Golden finial + glowing crystal spire on top
    fn.rect(25, 9, 6, 7, gold)
    _crystal(fn, 28, 10, 9, 3, cyan_hi, cyan, cyan_dk)
    # Cascading sparkling turquoise water arcs!
    for side in (-1, 1):
        for i in range(1, 14):
            u = i / 13.0
            wx = int(28 + side * (5 + u * 13))
            wy = int(16 + (u * u) * 16)
            fn.rect(wx, wy, 2, 2, cyan_hi if i % 2 == 0 else cyan)
    fn.outline(OUTLINE)
    pack_strip([fn], tiles_dir / "filhdor_fountain.png")

    # 5. Manicured Medieval Cobblestone Street Tile (32x32)
    cb = canvas_cls(32, 32)
    cb.rect(0, 0, 32, 32, rgb(56, 62, 74))
    # Clean warm sandstone-granite top curbstone + golden-turquoise trim
    cb.rect(0, 0, 32, 7, rgb(148, 152, 164))
    cb.rect(0, 0, 32, 2, rgb(196, 200, 212))
    cb.rect(0, 7, 32, 2, rgb(42, 46, 58))
    for cx_s in (0, 8, 16, 24):
        cb.line(cx_s, 0, cx_s, 6, rgb(76, 82, 96))
    # Neat interlocking cobblestone courses below
    for row_i, by in enumerate((10, 18, 25)):
        cb.line(0, by, 31, by, rgb(34, 38, 48))
        off = 4 if row_i % 2 else 0
        for bx_s in range(off, 32, 8):
            cb.rect(bx_s + 1, by + 1, 6, 5, rgb(86, 94, 108))
            cb.line(bx_s + 1, by + 1, bx_s + 6, by + 1, rgb(118, 126, 142))
    # Subtle manicured crystal inlay gem in curbstone
    cb.rect(14, 3, 4, 2, cyan)
    cb.px(15, 3, cyan_hi)
    pack_strip([cb], tiles_dir / "filhdor_cobble_tile.png")


def build_grown_creep_sprite(canvas_cls, pack_strip, sprites_dir: Path) -> None:
    """Generates powerful winged player-sized Grown Creep (64x56, 4-frame full wingbeat flight strip!):
    - Huge sweeping violet-and-cyan bat/dragon wings beating powerfully up and down ("whoosh, whoosh, whoosh!")
    - Full player size (~44px body), deep violet head & back, long curved dark horns + dark nose horn,
    - Fluffy pale-white chest/belly, drooping violet ear with TWO yellow-green button studs,
    - Almond dark eyes with pale lavender outline & bright glint, fanged grin, neon-cyan stripes on sturdy limbs!"""
    v_dk = rgb(44, 26, 72)
    v_mid = rgb(68, 42, 108)
    v_hi = rgb(104, 72, 148)
    wing_mem = rgb(52, 34, 92)
    wing_hi = rgb(88, 60, 134)
    horn = rgb(30, 22, 46)
    horn_hi = rgb(66, 52, 92)
    fur_w = rgb(220, 228, 246)
    fur_sh = rgb(166, 178, 208)
    cyan = rgb(64, 246, 232)
    cyan_hi = rgb(192, 255, 250)
    eye_rim = rgb(186, 170, 216)
    eye_dk = rgb(16, 12, 24)
    mouth_red = rgb(148, 36, 52)
    stud_y = rgb(178, 210, 56)
    stud_hi = rgb(236, 248, 126)

    def _draw_wing(c, ax: int, ay: int, tip_x: int, tip_y: int, mid_x: int, mid_y: int, back_x: int, back_y: int, is_back: bool) -> None:
        mem = v_dk if is_back else wing_mem
        rib = v_mid if is_back else wing_hi
        # Fill wing membrane polygon via two triangles
        _poly(c, [(ax, ay), (mid_x, mid_y), (tip_x, tip_y), (back_x, back_y)], mem)
        # Wing bone & glowing cyan vein highlights
        c.line(ax, ay, mid_x, mid_y, rib)
        c.line(mid_x, mid_y, tip_x, tip_y, rib)
        c.line(ax, ay + 1, mid_x, mid_y + 1, cyan if not is_back else v_hi)
        c.line(mid_x, mid_y + 1, (mid_x + back_x) // 2, (mid_y + back_y) // 2, cyan if not is_back else v_hi)

    frames = []
    # 4 dramatic power-flap phases: 0=wings high up, 1=powerful wide downstroke, 2=deep downthrust, 3=upstroke sweep!
    wing_poses = (
        # (body_bob, back_wing(tip, mid, back), front_wing(tip, mid, back), wind_streaks)
        (2, (6, 2, 16, 7, 14, 20), (3, 5, 16, 10, 12, 24), False),
        (0, (2, 18, 12, 16, 15, 30), (1, 22, 11, 20, 14, 34), True),
        (-3, (6, 42, 14, 34, 20, 38), (4, 46, 12, 36, 19, 42), True),
        (-1, (3, 14, 14, 15, 16, 27), (2, 17, 13, 18, 16, 30), False),
    )

    for bob, bw, fw, wind in wing_poses:
        c = canvas_cls(64, 56)
        ox = 14  # shift body right so huge sweeping wings fit cleanly behind his back!
        oy = 4 + bob

        # 1. Far/Back Wing sweeping behind shoulder
        _draw_wing(c, ox + 13, oy + 20, bw[0], bw[1] + bob, bw[2], bw[3] + bob, bw[4], bw[5] + bob, is_back=True)

        # 2. Tucked flying sturdy legs with glowing neon-cyan stripes
        c.rect(ox + 12, oy + 35, 6, 10, v_dk)
        c.rect(ox + 14, oy + 39, 3, 2, cyan)
        c.rect(ox + 16, oy + 34, 7, 11, v_mid)
        c.rect(ox + 26, oy + 33, 7, 11, v_mid)
        c.rect(ox + 17, oy + 38, 4, 2, cyan)
        c.px(ox + 18, oy + 38, cyan_hi)
        c.rect(ox + 27, oy + 37, 4, 2, cyan)
        c.px(ox + 28, oy + 37, cyan_hi)
        for cx_f in (ox + 16, ox + 20, ox + 26, ox + 30):
            c.rect(cx_f, oy + 44, 2, 2, fur_w)

        # 3. Powerful violet torso + broad fluffy pale-white chest & belly
        c.rect(ox + 11, oy + 19, 23, 17, v_mid)
        c.rect(ox + 13, oy + 18, 18, 4, v_hi)
        c.rect(ox + 19, oy + 22, 15, 13, fur_w)
        c.rect(ox + 22, oy + 24, 11, 10, fur_w)
        c.rect(ox + 17, oy + 26, 4, 7, fur_sh)
        for fy in (24, 27, 30, 32):
            c.px(ox + 34, oy + fy, fur_w)

        # 4. Near/Front Wing beating powerfully!
        _draw_wing(c, ox + 15, oy + 22, fw[0], fw[1] + bob, fw[2], fw[3] + bob, fw[4], fw[5] + bob, is_back=False)

        # 5. Muscular forward arm with glowing cyan stripes
        c.rect(ox + 30, oy + 22, 6, 12, v_mid)
        c.line(ox + 31, oy + 25, ox + 34, oy + 28, cyan)
        c.line(ox + 31, oy + 29, ox + 34, oy + 32, cyan_hi)

        # 6. Expressive big violet head (facing right)
        c.rect(ox + 15, oy + 8, 21, 16, v_mid)
        c.rect(ox + 17, oy + 7, 16, 3, v_hi)
        c.rect(ox + 33, oy + 12, 5, 9, v_mid)  # snout

        # TWO tall curved dark horns!
        for dy_h in range(9):
            c.rect(ox + 18 - (dy_h // 2), oy + 7 - dy_h, 4, 2, horn)
            c.px(ox + 19 - (dy_h // 2), oy + 7 - dy_h, horn_hi)
            c.rect(ox + 26 - (dy_h // 3), oy + 7 - dy_h, 4, 2, horn)
            c.px(ox + 27 - (dy_h // 3), oy + 7 - dy_h, horn_hi)

        # Prominent dark nose horn!
        c.rect(ox + 33, oy + 10, 3, 5, horn)
        c.px(ox + 34, oy + 9, horn)
        c.px(ox + 33, oy + 11, horn_hi)

        # Large drooping violet ear with TWO yellow-green button studs!
        c.rect(ox + 7, oy + 10, 9, 9, v_dk)
        c.rect(ox + 8, oy + 11, 7, 6, v_mid)
        c.rect(ox + 9, oy + 14, 2, 2, stud_y)
        c.px(ox + 9, oy + 14, stud_hi)
        c.rect(ox + 12, oy + 14, 2, 2, stud_y)
        c.px(ox + 12, oy + 14, stud_hi)

        # Almond dark eye with pale lavender outline + crisp white glint!
        c.rect(ox + 23, oy + 12, 7, 5, eye_rim)
        c.rect(ox + 24, oy + 13, 5, 3, eye_dk)
        c.rect(ox + 25, oy + 12, 3, 5, eye_dk)
        c.px(ox + 26, oy + 13, fur_w)

        # Fanged grin!
        c.rect(ox + 26, oy + 19, 9, 4, mouth_red)
        for tx in (ox + 27, ox + 30, ox + 33):
            c.px(tx, oy + 19, fur_w)
        c.px(ox + 28, oy + 22, fur_w)
        c.px(ox + 31, oy + 22, fur_w)

        c.outline(OUTLINE)
        # Optional crisp bright cyan-white downstroke wind-gust lines beneath wings!
        if wind:
            c.line(4, 48, 12, 52, cyan_hi)
            c.line(9, 46, 17, 50, cyan)
        frames.append(c)

    pack_strip(frames, sprites_dir / "creep_grown.png")
