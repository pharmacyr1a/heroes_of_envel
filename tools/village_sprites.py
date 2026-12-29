"""Level 11 (The hidden village) handcrafted 16-bit pixel-art assets (v0.11.1 overhaul!):
- Withered/Infected Grey Forest (withered_sky.png, withered_trunks.png, withered_stone.png,
  withered_canopy.png, withered_flora.png) — DENSE overgrown dead/wilted Pandora vegetation drained of life!
- Giant Stone Portal (stone_portal.png — 2 frames: closed cracked monolith / open blazing cyan-turquoise portal!)
- Handcrafted Luminous Avatar Treehouse Village (village_sky.png, village_bg_trees.png, village_house.png,
  village_house_b.png, village_castle_int.png, village_castle_ext.png) — sculpted curved jade-petal domes,
  woven organic Pandora arches, glowing lantern eaves, waterfalls & floating spires!
- Adult Pandora Villagers holding Vell-style energy bows (villager_male.png, villager_female.png)
- The Village King / Vell's Father (king_idle.png, king_portrait.png)
- Glowing Yellow Butterfly (vell_butterfly.png), Forest Pearl (forest_pearl.png), Royal Feast Dish (feast_plate.png).
"""

from __future__ import annotations

import math
import random
from pathlib import Path
from typing import Callable, List, Tuple

Color = Tuple[int, int, int, int]
OUTLINE: Color = (16, 14, 24, 255)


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


def _arc(c, cx: int, cy: int, rx: int, ry: int, a0: float, a1: float, col: Color, thick: int = 2) -> None:
    steps = max(12, int(max(rx, ry) * 1.6))
    prev = None
    for i in range(steps + 1):
        a = a0 + (a1 - a0) * (i / steps)
        px = int(round(cx + math.cos(a) * rx))
        py = int(round(cy + math.sin(a) * ry))
        if prev is not None:
            _limb(c, prev[0], prev[1], px, py, col, thick)
        prev = (px, py)


def build_village_assets(canvas_cls: Callable, pack_strip: Callable, sprites_dir: Path, tiles_dir: Path) -> None:
    # ------------------------------------------------------------------
    # 1. WITHERED / INFECTED GREY FOREST (Zone A — dense dead vegetation drained of life!)
    # ------------------------------------------------------------------
    wsky = canvas_cls(480, 270)
    for y in range(270):
        t = y / 270.0
        r = int(26 + 24 * t + 8 * math.sin(t * math.pi))
        g = int(25 + 22 * t)
        b = int(31 + 22 * t + 6 * (1.0 - t))
        wsky.rect(0, y, 480, 1, rgb(r, g, b))
    # Ominous overcast ash clouds & faint distant Morgart purple blight haze
    wsky.ellipse(110, 56, 130, 30, rgb(42, 38, 48, 86))
    wsky.ellipse(340, 74, 150, 34, rgb(36, 32, 44, 82))
    wsky.ellipse(240, 175, 220, 46, rgb(56, 46, 62, 74))
    # Distant dead forested hills & jagged withered ridge silhouettes (not empty!)
    ridge_pts = [(0, 270), (0, 162)]
    for rx in range(0, 481, 20):
        ry = int(142 + math.sin(rx * 0.025) * 18 + math.cos(rx * 0.06) * 8)
        ridge_pts.append((rx, ry))
    ridge_pts.append((480, 270))
    _poly(wsky, ridge_pts, rgb(30, 28, 36))
    # Distant silhouettes of dead barren tree crowns dotting the ridge
    rng = random.Random(1101)
    for tx in range(14, 470, 24):
        ty = int(142 + math.sin(tx * 0.025) * 18 + math.cos(tx * 0.06) * 8)
        th = rng.randint(14, 28)
        wsky.line(tx, ty + 4, tx, ty - th, rgb(24, 22, 30))
        wsky.ellipse(tx, ty - th, rng.randint(10, 16), rng.randint(5, 9), rgb(26, 24, 32))
    # Faint ash motes drifting in the dead sky
    for _ in range(55):
        wsky.px(rng.randint(4, 476), rng.randint(8, 190), rgb(78, 76, 86))
    wsky.save_png(tiles_dir / "withered_sky.png")

    # DENSE Gnarled Withered Pandora Trunks, Twisted Branches, Sagging Grey Canopies & Hanging Dead Moss! (480x220)
    wtr = canvas_cls(480, 220)
    # Back silhouette layer of smaller dead trees & tangled branches so forest feels thick and overgrown!
    for btx in (48, 108, 164, 242, 302, 368, 434):
        bw = 14 + (btx % 7)
        wtr.rect(btx, 10, bw, 210, rgb(28, 26, 33))
        _limb(wtr, btx + bw // 2, 54, btx - 24, 78, rgb(28, 26, 33), 2)
        _limb(wtr, btx + bw // 2, 42, btx + bw + 26, 66, rgb(28, 26, 33), 2)
        wtr.ellipse(btx + bw // 2, 22, 34, 16, rgb(32, 30, 38))
    # Main ancient gnarled Pandora trunks with flared roots, twisted dead branches, wilted canopy boughs & blight veins!
    for tx, tw in ((18, 34), (126, 28), (210, 42), (324, 32), (408, 38)):
        # Flared gnarled roots anchoring trunk to the withered ground
        _poly(wtr, [(tx - 12, 220), (tx + 2, 182), (tx + tw - 2, 182), (tx + tw + 14, 220)], rgb(40, 38, 44))
        wtr.rect(tx, 0, tw, 220, rgb(42, 40, 46))
        wtr.rect(tx + 3, 0, max(5, tw // 4), 220, rgb(58, 56, 62))
        wtr.rect(tx + tw - 7, 0, 7, 220, rgb(24, 22, 28))
        # Rough horizontal bark grooves
        for by in range(14, 206, 18):
            wtr.line(tx + 4, by, tx + tw - 8, by + 2, rgb(30, 28, 35))
        # Sweeping gnarled dead branches with smaller twigs & sagging dead foliage clumps!
        _limb(wtr, tx + 2, 52, tx - 34, 74, rgb(44, 42, 48), 4)
        _limb(wtr, tx - 18, 62, tx - 32, 48, rgb(38, 36, 42), 2)
        _limb(wtr, tx + tw - 2, 74, tx + tw + 36, 94, rgb(44, 42, 48), 4)
        _limb(wtr, tx + tw + 18, 84, tx + tw + 34, 68, rgb(38, 36, 42), 2)
        _limb(wtr, tx + 4, 128, tx - 26, 148, rgb(38, 36, 44), 3)
        # Sagging, wilted ash-grey canopy leaf-masses overhead
        wtr.ellipse(tx + tw // 2, 16, 46, 22, rgb(44, 42, 48))
        wtr.ellipse(tx - 18, 34, 28, 14, rgb(38, 36, 42))
        wtr.ellipse(tx + tw + 20, 44, 28, 14, rgb(38, 36, 42))
        # Drooping lifeless grey hanging willow tendrils (same Pandora trees, sucked dry!)
        for dx_m in range(tx - 34, tx + tw + 34, 10):
            mlen = 18 + ((dx_m * 7 + tx) % 26)
            wtr.line(dx_m, 26, dx_m + ((dx_m % 3) - 1), 26 + mlen, rgb(56, 54, 62))
        # Pulsing dark-violet Morgart corruption veins draining the sap out of the tree!
        for cy in range(16, 204, 28):
            wtr.line(tx + tw // 2 - 4, cy, tx + tw // 2 + 5, cy + 16, rgb(92, 48, 108))
            wtr.px(tx + tw // 2 + 2, cy + 10, rgb(126, 64, 148))
    wtr.save_png(tiles_dir / "withered_trunks.png")

    # Withered Forest Foreground Flora Sheet (4 distinct dead/wilted Pandora plants of 40x36 = 160x36 strip!)
    # 0: Wilted drooping Pandora fern bush | 1: Shriveled grey-violet giant mushroom cluster
    # 2: Dead curled Pandora flower-bulb (drained version of Level 8 flora!) | 3: Tangled thorny dead briar & hollow stump
    wf_frames = []
    # 0: Drooping wilted fern bush
    c0 = canvas_cls(40, 36)
    for ang, ln in ((-2.4, 18), (-1.9, 22), (-1.4, 24), (-0.9, 20), (-0.5, 16)):
        ex = int(20 + math.cos(ang) * ln)
        ey = int(34 + math.sin(ang) * ln)
        _limb(c0, 20, 34, ex, ey, rgb(58, 56, 62), 2)
        _limb(c0, ex, ey, ex + (4 if ex >= 20 else -4), ey + 6, rgb(76, 74, 80), 2)
    c0.ellipse(20, 32, 11, 4, rgb(44, 42, 48))
    c0.outline(OUTLINE)
    wf_frames.append(c0)

    # 1: Wilted grey-ash mushroom cluster with dark purple infection spots
    c1 = canvas_cls(40, 36)
    for mx, mh, mr in ((12, 14, 7), (22, 20, 9), (31, 12, 6)):
        c1.rect(mx - 2, 35 - mh, 4, mh, rgb(74, 72, 78))
        c1.ellipse(mx, 35 - mh, mr, mr // 2 + 2, rgb(58, 54, 66))
        c1.ellipse(mx, 34 - mh, mr - 2, max(2, mr // 2), rgb(82, 78, 88))
        c1.px(mx - 2, 33 - mh, rgb(118, 66, 138))
        c1.px(mx + 2, 34 - mh, rgb(118, 66, 138))
    c1.outline(OUTLINE)
    wf_frames.append(c1)

    # 2: Drained, drooping shriveled Pandora bulb-plant (grey-ash stalk, wilted dark-plum bud!)
    c2 = canvas_cls(40, 36)
    _limb(c2, 18, 35, 16, 18, rgb(54, 52, 58), 3)
    _limb(c2, 16, 18, 24, 12, rgb(64, 62, 68), 2)
    _poly(c2, [(24, 10), (31, 14), (29, 24), (22, 22), (20, 14)], rgb(68, 56, 74))
    c2.line(25, 13, 27, 21, rgb(104, 62, 118))
    _limb(c2, 16, 26, 8, 30, rgb(68, 66, 72), 2)
    _limb(c2, 19, 28, 30, 32, rgb(68, 66, 72), 2)
    c2.outline(OUTLINE)
    wf_frames.append(c2)

    # 3: Dead mossy hollow stump with tangled thorny grey briars
    c3 = canvas_cls(40, 36)
    _poly(c3, [(8, 35), (12, 16), (28, 16), (32, 35)], rgb(52, 50, 56))
    c3.rect(14, 18, 5, 16, rgb(68, 66, 72))
    c3.ellipse(20, 16, 8, 3, rgb(36, 34, 42))
    _arc(c3, 20, 26, 14, 10, math.pi, math.tau, rgb(74, 70, 80), 2)
    for tx_b, ty_b in ((9, 20), (16, 16), (25, 17), (32, 22)):
        c3.px(tx_b, ty_b - 1, rgb(106, 62, 122))
    c3.outline(OUTLINE)
    wf_frames.append(c3)
    pack_strip(wf_frames, tiles_dir / "withered_flora.png")

    # Withered grey cracked forest stone/soil tile (32x32) with wilted grey grass blades & dead moss
    wst = canvas_cls(32, 32)
    wst.rect(0, 0, 32, 32, rgb(44, 43, 49))
    wst.rect(0, 0, 32, 6, rgb(62, 60, 66))
    wst.rect(0, 0, 32, 2, rgb(84, 82, 88))
    for gx in (2, 8, 15, 21, 27):
        wst.line(gx, 0, gx + 2, 4, rgb(48, 46, 54))
    wst.line(5, 10, 12, 19, rgb(26, 24, 32))
    wst.line(20, 11, 27, 24, rgb(26, 24, 32))
    wst.line(12, 18, 19, 29, rgb(82, 48, 98))
    wst.save_png(tiles_dir / "withered_stone.png")

    # Withered Canopy Ledge Tile (32x24 — drained grey-ash & blighted-plum version of Level 8's forest_canopy.png!)
    wc = canvas_cls(32, 24)
    wc.rect(0, 4, 32, 14, rgb(42, 40, 48))
    wc.rect(0, 2, 32, 7, rgb(58, 56, 64))
    wc.rect(0, 0, 32, 3, rgb(76, 74, 82))
    for lx in range(0, 32, 8):
        wc.ellipse(lx + 4, 18, 5, 4, rgb(34, 32, 40))
        wc.line(lx + 3, 2, lx + 6, 8, rgb(96, 54, 112))
    wc.save_png(tiles_dir / "withered_canopy.png")

    # ------------------------------------------------------------------
    # 2. GIANT STONE PORTAL (2 frames of 76x92: closed boulder / blazing cyan-turquoise open door!)
    # ------------------------------------------------------------------
    portal_frames = []
    for is_open in (False, True):
        c = canvas_cls(76, 92)
        _poly(c, [(6, 91), (4, 48), (18, 16), (38, 6), (58, 14), (72, 46), (70, 91)], rgb(54, 54, 62))
        _poly(c, [(10, 88), (10, 48), (22, 20), (38, 12), (52, 20), (48, 88)], rgb(70, 70, 78))
        c.line(16, 28, 24, 44, rgb(36, 36, 44))
        c.line(54, 26, 62, 48, rgb(36, 36, 44))
        arch = [(22, 91), (22, 42), (30, 28), (46, 28), (54, 42), (54, 91)]
        _poly(c, arch, rgb(36, 38, 46))
        if not is_open:
            c.line(38, 30, 38, 90, rgb(26, 28, 36))
            c.line(25, 44, 32, 44, rgb(68, 138, 148))
            c.line(44, 44, 51, 44, rgb(68, 138, 148))
            c.circle(38, 56, 4, rgb(62, 136, 148))
        else:
            _poly(c, [(24, 91), (24, 43), (31, 31), (45, 31), (52, 43), (52, 91)], rgb(26, 186, 224))
            _poly(c, [(28, 91), (28, 46), (34, 36), (42, 36), (48, 46), (48, 91)], rgb(104, 248, 255))
            _poly(c, [(33, 91), (33, 50), (38, 42), (43, 50), (43, 91)], rgb(228, 255, 255))
            for px_r, py_r in ((22, 46), (26, 34), (38, 26), (50, 34), (54, 46), (22, 68), (54, 68)):
                c.circle(px_r, py_r, 2, rgb(128, 255, 250))
        c.outline(OUTLINE)
        portal_frames.append(c)
    pack_strip(portal_frames, tiles_dir / "stone_portal.png")

    # ------------------------------------------------------------------
    # 3. HANDCRAFTED LUMINOUS AVATAR TREEHOUSE VILLAGE (Pandora / Envel aesthetic!)
    # ------------------------------------------------------------------
    # 3a. Rich multi-depth turquoise-violet Pandora Sky with god-rays, floating mountain spires & waterfalls!
    vsky = canvas_cls(480, 270)
    for y in range(270):
        t = y / 270.0
        r = int(12 + 38 * (1.0 - t) ** 1.3 + 22 * math.sin(t * math.pi))
        g = int(38 + 108 * (1.0 - t * 0.58))
        b = int(76 + 118 * (1.0 - t * 0.35))
        vsky.rect(0, y, 480, 1, rgb(min(255, r), min(255, g), min(255, b)))
    # Soft diagonal sunlight / aurora god-rays streaming down through the sacred canopy
    for rx in (45, 165, 310, 420):
        _poly(vsky, [(rx, 0), (rx + 36, 0), (rx - 28, 270), (rx - 74, 270)], rgb(146, 252, 248, 22))
    # Ethereal glowing Pandora mist clouds
    vsky.ellipse(135, 52, 138, 32, rgb(118, 252, 242, 48))
    vsky.ellipse(365, 76, 132, 34, rgb(196, 112, 252, 44))
    vsky.ellipse(240, 206, 220, 48, rgb(76, 232, 238, 46))
    # Majestic floating Pandora mountain spires with glowing mossy tops, hanging roots & cascading waterfalls!
    for fx, fy, fw, fh in ((44, 48, 58, 72), (192, 26, 74, 88), (362, 42, 62, 76)):
        _poly(
            vsky,
            [(fx, fy), (fx + fw, fy), (fx + fw - 8, fy + fh - 16), (fx + fw // 2 + 4, fy + fh + 14), (fx + 10, fy + fh - 12)],
            rgb(26, 68, 94),
        )
        _poly(
            vsky,
            [(fx + 4, fy), (fx + fw // 2, fy), (fx + fw // 2 - 4, fy + fh + 4), (fx + 12, fy + fh - 14)],
            rgb(42, 98, 128),
        )
        # Lush emerald canopy cap atop each floating island
        vsky.ellipse(fx + fw // 2, fy + 2, fw // 2 + 4, 8, rgb(42, 174, 152))
        vsky.ellipse(fx + fw // 2, fy, fw // 2 - 4, 5, rgb(86, 236, 214))
        # Shimmering cascading turquoise waterfall plunging into the mist!
        wx_f = fx + fw // 2 + 6
        vsky.rect(wx_f, fy + 6, 4, fh + 46, rgb(134, 248, 255, 165))
        vsky.line(wx_f + 1, fy + 6, wx_f + 1, fy + fh + 52, rgb(228, 255, 255))
    vsky.save_png(tiles_dir / "village_sky.png")

    # 3b. Dedicated Parallax Layer: Distant Giant Sacred Banyan Trees, Glowing Willow Curtains & Tiny Distant Village Pods!
    vbg = canvas_cls(480, 240)
    for tx, tw, canopy_y in ((32, 34, 42), (168, 44, 30), (316, 36, 46), (428, 38, 36)):
        # Sweeping organic curved trunk & roots in soft atmospheric teal-indigo
        _poly(vbg, [(tx - 14, 240), (tx, 165), (tx + 2, canopy_y), (tx + tw - 2, canopy_y), (tx + tw, 165), (tx + tw + 16, 240)], rgb(26, 58, 86, 195))
        _poly(vbg, [(tx + 4, canopy_y), (tx + 12, canopy_y), (tx + 10, 240), (tx, 240)], rgb(42, 92, 124, 175))
        # Glowing turquoise sap lines meandering down the distant trunks
        for sy in range(canopy_y + 18, 224, 26):
            vbg.line(tx + tw // 2 - 3, sy, tx + tw // 2 + 4, sy + 14, rgb(86, 236, 232, 160))
        # Sweeping organic emerald boughs & glowing distant tree-lantern pods!
        _limb(vbg, tx + 4, canopy_y + 28, tx - 46, canopy_y + 6, rgb(28, 72, 96, 200), 6)
        _limb(vbg, tx + tw - 4, canopy_y + 24, tx + tw + 48, canopy_y + 2, rgb(28, 72, 96, 200), 6)
        vbg.ellipse(tx + tw // 2, canopy_y, 64, 22, rgb(30, 108, 118, 190))
        vbg.ellipse(tx + tw // 2, canopy_y - 6, 48, 14, rgb(52, 164, 164, 180))
        # Tiny glowing distant treehouse silhouette nestled on a high branch!
        vbg.ellipse(tx + tw + 24, canopy_y + 2, 12, 9, rgb(42, 138, 136, 210))
        vbg.circle(tx + tw + 24, canopy_y + 3, 3, rgb(255, 224, 126, 220))
        # Hanging bioluminescent Pandora willow curtains
        for wx in range(tx - 44, tx + tw + 46, 12):
            wlen = 20 + ((wx * 13 + tx) % 28)
            wc = rgb(96, 246, 242, 150) if (wx // 12) % 2 == 0 else rgb(232, 126, 248, 135)
            vbg.line(wx, canopy_y + 12, wx, canopy_y + 12 + wlen, wc)
            vbg.px(wx, canopy_y + 12 + wlen, rgb(238, 255, 255, 200))
    vbg.save_png(tiles_dir / "village_bg_trees.png")

    # 3c. Handcrafted Sculpted Pandora Treehouse Variant A (124x102) — Organic Curved Jade-Lotus Dome + Woven Arches!
    def _build_treehouse(variant: int) -> object:
        c = canvas_cls(124, 102)
        jade_dk = rgb(20, 96, 92) if variant == 0 else rgb(28, 86, 112)
        jade_mid = rgb(36, 154, 142) if variant == 0 else rgb(48, 146, 178)
        jade_hi = rgb(92, 232, 212) if variant == 0 else rgb(112, 226, 248)
        wood_dk = rgb(54, 34, 46)
        wood_mid = rgb(86, 52, 62)
        wood_hi = rgb(124, 78, 76)
        gold = rgb(246, 202, 82)
        warm = rgb(255, 224, 124)
        banner_c = rgb(166, 46, 122) if variant == 0 else rgb(76, 186, 212)

        # Curved organic timber & jade-vine support struts under the curved veranda
        _arc(c, 62, 96, 52, 16, math.pi, math.tau, wood_dk, 3)

        # Main woven curved wooden pavilion pod (rounded barrel silhouette, NOT a flat box!)
        _poly(c, [(22, 92), (16, 62), (24, 46), (100, 46), (108, 62), (102, 92)], wood_dk)
        _poly(c, [(26, 90), (22, 62), (28, 48), (96, 48), (102, 62), (98, 90)], wood_mid)
        # Curved organic vertical wooden ribs framing the pavilion
        for rx in (38, 86):
            c.line(rx, 48, rx, 90, wood_hi)
            c.line(rx + 1, 48, rx + 1, 90, wood_dk)

        # Sweeping sculpted green organic arches across the front (inspired by user's Avatar village photo!)
        _arc(c, 62, 92, 44, 34, math.pi * 1.05, math.pi * 1.95, jade_dk, 4)
        _arc(c, 62, 92, 42, 32, math.pi * 1.08, math.pi * 1.92, jade_mid, 2)

        # Layered lotus-petal curved bio-dome roof (3 overlapping curved organic leaf tiers!)
        _poly(c, [(4, 52), (18, 28), (62, 12), (106, 28), (120, 52), (108, 58), (16, 58)], jade_dk)
        _poly(c, [(12, 48), (26, 24), (62, 10), (98, 24), (112, 48), (98, 52), (26, 52)], jade_mid)
        # Upper crown petal cap & glowing golden lotus finial spire!
        _poly(c, [(32, 32), (46, 14), (62, 6), (78, 14), (92, 32), (62, 36)], jade_hi)
        _poly(c, [(40, 30), (50, 16), (62, 10), (74, 16), (84, 30)], jade_mid)
        c.line(62, 2, 62, 48, jade_hi)
        c.line(34, 24, 18, 50, jade_hi)
        c.line(90, 24, 106, 50, jade_hi)
        c.circle(62, 4, 3, gold)
        c.px(62, 3, rgb(255, 254, 232))

        # Hanging glowing fairy-lanterns dangling from the curved outer roof eaves!
        for lx in (10, 114):
            c.line(lx, 54, lx, 64, gold)
            c.circle(lx, 66, 3, warm)
            c.px(lx, 65, rgb(255, 255, 240))

        # Ornate pointed-arch turquoise doorway + warm lattice round windows + fluttering silk banners!
        _poly(c, [(50, 92), (50, 66), (62, 54), (74, 66), (74, 92)], rgb(26, 18, 42))
        _poly(c, [(53, 92), (53, 68), (62, 58), (71, 68), (71, 92)], rgb(96, 236, 238))
        _poly(c, [(57, 92), (57, 72), (62, 64), (67, 72), (67, 92)], rgb(188, 255, 252))
        for wx in (35, 89):
            c.circle(wx, 70, 7, gold)
            c.circle(wx, 70, 5, warm)
            c.line(wx - 5, 70, wx + 5, 70, wood_mid)
            c.line(wx, 65, wx, 75, wood_mid)
        # Silk village banner hanging beside door
        c.rect(44, 58, 4, 18, banner_c)
        c.line(45, 60, 45, 72, gold)
        c.rect(76, 58, 4, 18, banner_c)
        c.line(77, 60, 77, 72, gold)

        # Curved wooden balcony deck & woven emerald rail
        c.rect(8, 91, 108, 9, wood_dk)
        c.rect(10, 91, 104, 5, wood_mid)
        c.rect(10, 91, 104, 2, jade_hi)
        _arc(c, 30, 86, 18, 6, math.pi, math.tau, jade_mid, 2)
        _arc(c, 94, 86, 18, 6, math.pi, math.tau, jade_mid, 2)
        c.outline(OUTLINE)
        return c

    _build_treehouse(0).save_png(tiles_dir / "village_house.png")
    _build_treehouse(1).save_png(tiles_dir / "village_house_b.png")

    # 3d. Grand Royal Treehouse Castle — Seamless Walk-In INTERIOR (280x148)
    ci = canvas_cls(280, 148)
    _poly(ci, [(8, 146), (8, 46), (52, 12), (228, 12), (272, 46), (272, 146)], rgb(32, 24, 56))
    ci.rect(16, 38, 248, 102, rgb(46, 34, 76))
    # Vaulted glowing emerald-gold organic ceiling arches inside the royal hall!
    _arc(ci, 140, 118, 118, 96, math.pi * 1.12, math.pi * 1.88, rgb(42, 138, 134), 4)
    _arc(ci, 140, 118, 116, 94, math.pi * 1.15, math.pi * 1.85, rgb(242, 198, 82), 1)
    # 3 Grand panoramic arched Pandora windows with glowing waterfalls outside
    for wx in (48, 124, 200):
        ci.rect(wx, 52, 32, 44, rgb(64, 212, 228))
        ci.ellipse(wx + 16, 52, 16, 12, rgb(118, 246, 250))
        ci.line(wx + 16, 40, wx + 16, 96, rgb(236, 192, 82))
        ci.line(wx, 72, wx + 32, 72, rgb(236, 192, 82))
        ci.box(wx, 52, 32, 44, rgb(242, 196, 78))
    # Royal violet-and-gold tapestries & floating crystal chandelier!
    for tx_t in (92, 170):
        ci.rect(tx_t, 50, 18, 50, rgb(124, 34, 96))
        ci.line(tx_t + 9, 54, tx_t + 9, 92, rgb(248, 208, 84))
        _poly(ci, [(tx_t + 9, 64), (tx_t + 14, 70), (tx_t + 9, 76), (tx_t + 4, 70)], rgb(104, 248, 244))
    ci.line(140, 14, 140, 34, rgb(242, 198, 78))
    ci.circle(140, 38, 9, rgb(104, 248, 244))
    ci.circle(140, 38, 5, rgb(255, 252, 224))
    # Opulent Royal Banquet Table (centered x=140, bottom y=142) & Carved Throne Chairs
    ci.rect(96, 122, 88, 7, rgb(118, 70, 48))
    ci.rect(98, 122, 84, 3, rgb(246, 208, 98))
    ci.rect(106, 129, 7, 15, rgb(84, 48, 36))
    ci.rect(167, 129, 7, 15, rgb(84, 48, 36))
    # Royal velvet chairs flanking the banquet table
    ci.rect(78, 124, 14, 18, rgb(112, 36, 78))
    ci.rect(78, 110, 5, 32, rgb(236, 192, 78))
    ci.rect(188, 124, 14, 18, rgb(112, 36, 78))
    ci.rect(197, 110, 5, 32, rgb(236, 192, 78))
    ci.rect(8, 140, 264, 8, rgb(76, 52, 86))
    ci.rect(8, 140, 264, 2, rgb(124, 248, 238))
    ci.save_png(tiles_dir / "village_castle_int.png")

    # 3e. Grand Royal Treehouse Castle — EXTERIOR Facade (280x148, smooth alpha fade on walk-in!)
    ce = canvas_cls(280, 148)
    # Sweeping multi-tiered emerald-gold Pandora palace dome + twin flanking spire pavilions!
    _poly(ce, [(6, 56), (48, 14), (140, 4), (232, 14), (274, 56), (264, 64), (16, 64)], rgb(22, 108, 104))
    _poly(ce, [(20, 52), (58, 20), (140, 10), (222, 20), (260, 52)], rgb(42, 174, 158))
    _poly(ce, [(76, 34), (106, 12), (140, 4), (174, 12), (204, 34)], rgb(86, 232, 214))
    # Central golden crown spire + twin side lantern spires
    _poly(ce, [(126, 16), (140, 0), (154, 16)], rgb(248, 206, 82))
    ce.circle(140, 12, 4, rgb(124, 252, 250))
    for sx_sp in (54, 226):
        _poly(ce, [(sx_sp - 8, 26), (sx_sp, 8), (sx_sp + 8, 26)], rgb(242, 196, 74))
        ce.circle(sx_sp, 22, 3, rgb(255, 244, 152))
    # Curved palace walls with interwoven emerald arch ribs!
    ce.rect(14, 58, 252, 86, rgb(52, 36, 82))
    ce.rect(20, 62, 240, 78, rgb(70, 48, 104))
    _arc(ce, 140, 142, 118, 72, math.pi * 1.06, math.pi * 1.94, rgb(42, 168, 154), 4)
    # Grand open left royal entrance arch inviting Vic inside!
    _poly(ce, [(20, 144), (20, 88), (38, 72), (56, 88), (56, 144)], rgb(18, 14, 30))
    _limb(ce, 20, 88, 38, 72, rgb(248, 208, 84), 2)
    _limb(ce, 38, 72, 56, 88, rgb(248, 208, 84), 2)
    # Central glowing lotus stained-glass rose window + flanking warm arched windows
    ce.circle(140, 92, 16, rgb(246, 202, 78))
    ce.circle(140, 92, 13, rgb(104, 246, 242))
    ce.circle(140, 92, 7, rgb(255, 232, 124))
    for wx in (88, 192):
        ce.ellipse(wx, 96, 10, 15, rgb(246, 202, 78))
        ce.ellipse(wx, 96, 7, 11, rgb(255, 228, 128))
    ce.rect(8, 138, 264, 10, rgb(86, 56, 46))
    ce.rect(8, 138, 264, 2, rgb(248, 208, 84))
    ce.outline(OUTLINE)
    ce.save_png(tiles_dir / "village_castle_ext.png")

    # ------------------------------------------------------------------
    # 4. ADULT AVATAR VILLAGERS WITH VELL-STYLE ENERGY BOWS (44x52 strips, faithful to photo!)
    # ------------------------------------------------------------------
    def _draw_bow(c, bx: int, by: int) -> None:
        c.line(bx, by - 11, bx + 5, by - 5, rgb(196, 174, 58))
        c.line(bx + 5, by - 5, bx + 5, by + 5, rgb(196, 174, 58))
        c.line(bx + 5, by + 5, bx, by + 11, rgb(196, 174, 58))
        c.line(bx, by - 11, bx, by + 11, rgb(255, 238, 112))
        c.circle(bx + 5, by, 2, rgb(96, 250, 232))

    vm_frames = []
    for i in range(4):
        c = canvas_cls(44, 52)
        bob = 1 if i in (1, 2) else 0
        skin = rgb(148, 56, 88)
        skin_hi = rgb(176, 76, 108)
        hair = rgb(142, 178, 224)
        tunic = rgb(30, 34, 46)
        gold = rgb(238, 192, 68)
        _limb(c, 19, 34 + bob, 18, 48, tunic, 3)
        _limb(c, 25, 34 + bob, 26, 48, tunic, 3)
        c.rect(16, 45, 5, 4, rgb(24, 26, 36))
        c.rect(24, 45, 5, 4, rgb(24, 26, 36))
        c.px(18, 46, gold)
        c.px(26, 46, gold)
        _poly(c, [(16, 19 + bob), (28, 19 + bob), (26, 35 + bob), (18, 35 + bob)], tunic)
        _limb(c, 17, 21 + bob, 13, 30 + bob, skin, 2)
        _limb(c, 27, 21 + bob, 31, 26 + bob, skin_hi, 2)
        c.circle(22, 13 + bob, 6, skin)
        c.px(25, 12 + bob, rgb(242, 246, 255))
        c.px(26, 12 + bob, rgb(28, 46, 74))
        c.line(18, 10 + bob, 25, 10 + bob, rgb(228, 234, 244))
        _poly(c, [(16, 10 + bob), (22, 6 + bob), (27, 9 + bob), (22, 11 + bob)], hair)
        c.circle(15, 7 + bob, 3, hair)
        _poly(c, [(16, 13 + bob), (12, 11 + bob), (15, 15 + bob)], gold)
        _draw_bow(c, 31, 26 + bob)
        c.outline(OUTLINE)
        vm_frames.append(c)
    pack_strip(vm_frames, sprites_dir / "villager_male.png")

    vf_frames = []
    for i in range(4):
        c = canvas_cls(44, 52)
        bob = 1 if i in (1, 2) else 0
        skin = rgb(138, 62, 148)
        neon_m = rgb(255, 62, 218)
        hair = rgb(198, 212, 236)
        dress = rgb(94, 28, 46)
        gold = rgb(238, 192, 68)
        _limb(c, 19, 36 + bob, 18, 48, skin, 2)
        _limb(c, 25, 36 + bob, 26, 48, skin, 2)
        c.rect(16, 45, 5, 4, rgb(24, 26, 36))
        c.rect(24, 45, 5, 4, rgb(24, 26, 36))
        c.px(18, 46, gold)
        c.px(26, 46, gold)
        _poly(c, [(17, 20 + bob), (27, 20 + bob), (29, 39 + bob), (15, 39 + bob)], dress)
        _limb(c, 17, 22 + bob, 14, 31 + bob, skin, 2)
        _limb(c, 27, 22 + bob, 31, 26 + bob, skin, 2)
        c.line(28, 23 + bob, 30, 26 + bob, neon_m)
        _poly(c, [(14, 14 + bob), (17, 6 + bob), (27, 6 + bob), (29, 18 + bob), (14, 21 + bob)], hair)
        c.circle(22, 13 + bob, 6, skin)
        c.px(20, 14 + bob, neon_m)
        c.px(21, 15 + bob, neon_m)
        c.px(19, 13 + bob, neon_m)
        c.px(25, 12 + bob, rgb(244, 248, 255))
        c.px(26, 12 + bob, rgb(42, 34, 62))
        c.rect(15, 20 + bob, 2, 2, gold)
        c.px(24, 7 + bob, gold)
        _draw_bow(c, 31, 26 + bob)
        c.outline(OUTLINE)
        vf_frames.append(c)
    pack_strip(vf_frames, sprites_dir / "villager_female.png")

    # ------------------------------------------------------------------
    # 5. THE VILLAGE KING — VELL'S FATHER (52x58 strip + 48x48 portrait, faithful to photo!)
    # ------------------------------------------------------------------
    k_skin = rgb(34, 78, 76)
    k_skin_hi = rgb(52, 108, 102)
    k_beard = rgb(198, 194, 224)
    k_beard_sh = rgb(154, 148, 186)
    k_robe = rgb(54, 30, 88)
    k_robe_dk = rgb(32, 20, 56)
    k_gold = rgb(242, 188, 56)
    k_glow = rgb(255, 244, 148)

    king_frames = []
    for i in range(4):
        c = canvas_cls(52, 58)
        bob = 1 if i in (1, 2) else 0
        c.circle(26, 26 + bob, 14, k_gold)
        c.circle(26, 26 + bob, 12, rgb(0, 0, 0, 0))
        _poly(c, [(13, 22 + bob), (39, 22 + bob), (43, 55), (9, 55)], k_robe)
        _poly(c, [(16, 24 + bob), (36, 24 + bob), (38, 55), (14, 55)], k_robe_dk)
        c.line(13, 22 + bob, 9, 55, k_gold)
        c.line(39, 22 + bob, 43, 55, k_gold)
        _poly(c, [(26, 37 + bob), (32, 40 + bob), (26, 43 + bob), (20, 40 + bob)], k_gold)
        _poly(c, [(26, 38 + bob), (30, 40 + bob), (26, 42 + bob), (22, 40 + bob)], k_glow)
        c.rect(22, 46 + bob, 8, 2, k_glow)
        c.rect(21, 50 + bob, 10, 2, k_gold)
        _limb(c, 15, 26 + bob, 12, 36 + bob, k_robe_dk, 3)
        c.circle(13, 37 + bob, 3, k_skin_hi)
        _limb(c, 37, 26 + bob, 39, 34 + bob, k_robe_dk, 3)
        c.circle(39, 35 + bob, 3, k_skin_hi)
        c.circle(26, 15 + bob, 8, k_skin)
        _poly(c, [(18, 14 + bob), (14, 8 + bob), (19, 17 + bob)], k_gold)
        _poly(c, [(34, 14 + bob), (38, 8 + bob), (33, 17 + bob)], k_gold)
        c.line(21, 8 + bob, 24, 10 + bob, k_glow)
        c.line(31, 8 + bob, 28, 10 + bob, k_glow)
        c.rect(19, 11 + bob, 5, 2, k_beard)
        c.rect(28, 11 + bob, 5, 2, k_beard)
        c.circle(22, 15 + bob, 2, k_gold)
        c.px(22, 15 + bob, rgb(120, 198, 242))
        c.circle(30, 15 + bob, 2, k_gold)
        c.px(30, 15 + bob, rgb(120, 198, 242))
        c.line(24, 15 + bob, 28, 15 + bob, k_gold)
        _poly(c, [(17, 19 + bob), (35, 19 + bob), (33, 33 + bob), (26, 36 + bob), (19, 33 + bob)], k_beard)
        c.line(21, 21 + bob, 21, 32 + bob, k_beard_sh)
        c.line(26, 21 + bob, 26, 34 + bob, k_beard_sh)
        c.line(31, 21 + bob, 31, 32 + bob, k_beard_sh)
        for gx, gy in ((19, 30), (23, 32), (29, 32), (33, 30)):
            c.rect(gx - 1, gy + bob, 3, 3, k_gold)
        c.outline(OUTLINE)
        king_frames.append(c)
    pack_strip(king_frames, sprites_dir / "king_idle.png")

    kp = canvas_cls(48, 48)
    kp.rect(0, 0, 48, 48, rgb(26, 20, 44))
    _poly(kp, [(4, 47), (10, 34), (38, 34), (44, 47)], k_robe)
    kp.line(10, 34, 4, 47, k_gold)
    kp.line(38, 34, 44, 47, k_gold)
    _poly(kp, [(11, 20), (5, 7), (13, 25)], k_gold)
    _poly(kp, [(37, 20), (43, 7), (35, 25)], k_gold)
    kp.circle(24, 18, 12, k_skin)
    kp.line(16, 9, 21, 11, k_glow)
    kp.line(32, 9, 27, 11, k_glow)
    kp.rect(14, 12, 8, 3, k_beard)
    kp.rect(26, 12, 8, 3, k_beard)
    kp.circle(19, 19, 4, k_gold)
    kp.circle(19, 19, 2, rgb(124, 208, 248))
    kp.px(19, 19, rgb(24, 32, 48))
    kp.circle(29, 19, 4, k_gold)
    kp.circle(29, 19, 2, rgb(124, 208, 248))
    kp.px(29, 19, rgb(24, 32, 48))
    kp.line(23, 19, 25, 19, k_gold)
    kp.rect(18, 23, 12, 2, k_beard)
    kp.rect(20, 25, 8, 2, rgb(248, 248, 252))
    _poly(kp, [(12, 24), (36, 24), (35, 41), (24, 46), (13, 41)], k_beard)
    for bx in (16, 21, 27, 32):
        kp.line(bx, 27, bx, 40, k_beard_sh)
        kp.rect(bx - 1, 38, 4, 4, k_gold)
    kp.box(0, 0, 48, 48, k_gold)
    kp.save_png(sprites_dir / "king_portrait.png")

    # ------------------------------------------------------------------
    # 6. VELL'S GLOWING YELLOW BUTTERFLY, FOREST PEARL & ROYAL FEAST PLATTER!
    # ------------------------------------------------------------------
    bf_frames = []
    for i in range(4):
        c = canvas_cls(24, 20)
        flap = (0, 3, 6, 3)[i]
        wing_y = rgb(255, 224, 52)
        wing_hi = rgb(255, 252, 168)
        wing_edge = rgb(242, 146, 24)
        _poly(c, [(12, 10), (3, 2 + flap), (2, 10), (11, 12)], wing_y)
        _poly(c, [(12, 10), (21, 2 + flap), (22, 10), (13, 12)], wing_y)
        _poly(c, [(11, 11), (5, 12 + flap // 2), (7, 17), (12, 13)], wing_edge)
        _poly(c, [(13, 11), (19, 12 + flap // 2), (17, 17), (12, 13)], wing_edge)
        c.circle(7, 7 + flap // 2, 2, wing_hi)
        c.circle(17, 7 + flap // 2, 2, wing_hi)
        c.rect(11, 7, 2, 7, rgb(92, 54, 18))
        c.line(11, 7, 9, 4, rgb(255, 232, 92))
        c.line(13, 7, 15, 4, rgb(255, 232, 92))
        bf_frames.append(c)
    pack_strip(bf_frames, sprites_dir / "vell_butterfly.png")

    prl_frames = []
    for i in range(4):
        c = canvas_cls(16, 16)
        r_out = 6 if i in (1, 2) else 5
        c.circle(8, 8, r_out, rgb(52, 226, 238, 180))
        c.circle(8, 8, 4, rgb(146, 255, 252))
        c.circle(7, 7, 2, rgb(255, 254, 236))
        c.px(11, 5, rgb(255, 226, 108))
        prl_frames.append(c)
    pack_strip(prl_frames, sprites_dir / "forest_pearl.png")

    fp = canvas_cls(28, 16)
    fp.ellipse(14, 12, 12, 3, rgb(236, 192, 74))
    fp.ellipse(14, 11, 10, 2, rgb(255, 232, 134))
    fp.circle(9, 8, 3, rgb(196, 76, 236))
    fp.circle(14, 7, 3, rgb(255, 182, 68))
    fp.circle(18, 9, 2, rgb(86, 246, 212))
    fp.rect(20, 4, 4, 6, rgb(242, 198, 72))
    fp.rect(21, 5, 2, 2, rgb(104, 248, 255))
    fp.outline(OUTLINE)
    fp.save_png(sprites_dir / "feast_plate.png")
