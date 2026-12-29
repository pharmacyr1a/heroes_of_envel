"""16-bit Pixel Art generator for Level 18: Petersburg (Saint Petersburg historic center!).
Generates:
- Crimson Morgart Robot++ (4x stronger than standard robot, white sleek shell + blazing RED core/eyes/blade/shield!):
  robot_crimson_{idle,run,attack,guard,death}.png (44x46 strips)
- Authentic Saint Petersburg historic center backdrops & props:
  * spb_skyline.png (480x270 — silver Baltic sky, silhouettes of Peter & Paul / Admiralty spire & St. Isaac's golden dome!)
  * spb_facades.png (480x204 — ochre, terracotta, pistachio-mint & cream доходные дома w/ white stuccowork,
                     tall windows, wrought-iron balconies, drainpipes & attic roofs!)
  * spb_archway.png (116x144 — iconic vaulted courtyard arch with warm lantern, classic blue-white street plaque & iron gates!)
  * spb_ground_tile.png (32x32 — rain-slicked granite cobblestone & pale granite поребрик!)
  * spb_lamp.png (24x68 — ornate black cast-iron Saint Petersburg streetlamp w/ warm golden lantern!)
  * spb_cat.png (20x16 x 2 frames — cozy Saint Petersburg courtyard cat flicking its tail!)
"""

from __future__ import annotations

import math
import random
from pathlib import Path

OUTLINE = (16, 14, 18, 255)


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


def _limb(c, x0, y0, x1, y1, col, w=2):
    steps = max(1, int(math.hypot(x1 - x0, y1 - y0)))
    r = max(1, w // 2)
    for s in range(steps + 1):
        t = s / steps
        c.circle(int(x0 + (x1 - x0) * t), int(y0 + (y1 - y0) * t), r, col)


def _draw_crimson_robot(canvas_cls, pose: str, idx: int):
    """44x46 Elite Crimson Morgart Robot++ (same sleek white silhouette as L14 Robot+,
    with blazing CRIMSON-RED energy core, eyes, energy conduits, blade & curved shield!)."""
    c = canvas_cls(44, 46)
    shell = rgb(232, 230, 224)
    shell_hi = rgb(252, 250, 246)
    shell_sh = rgb(164, 158, 154)
    dark = rgb(36, 30, 34)
    red_dk = rgb(164, 22, 34)
    red = rgb(244, 42, 56)
    red_hi = rgb(255, 168, 156)

    if pose == "death":
        _poly(c, [(8, 38), (22, 32), (36, 37), (34, 44), (10, 44)], shell_sh)
        c.circle(22, 37, 4, red_dk)
        c.px(22, 37, red)
        c.outline(OUTLINE)
        return c

    bob = (0, -1, 0, 1)[idx % 4] if pose in ("idle", "guard") else (0, -2, 0, -1)[idx % 4]
    cx = 20
    hip_y = 26 + bob
    foot_y = 43

    # Slender mechanical stalk legs with red energy knee joints & dark needle feet
    st = (0, 5, 0, -5)[idx % 4] if pose == "run" else 0
    for side, ox in ((-1, -4 - st), (1, 4 + st)):
        kx = cx + ox // 2 + side * 2
        ky = 34 + bob
        fx = cx + ox + side * 2
        _limb(c, cx + side * 3, hip_y, kx, ky, shell_sh, 3)
        _limb(c, cx + side * 3, hip_y, kx, ky, shell, 2)
        _limb(c, kx, ky, fx, foot_y - 3, dark, 2)
        c.px(kx, ky, red)
        _poly(c, [(fx - 1, foot_y - 3), (fx + 2, foot_y - 3), (fx + 1, foot_y)], dark)

    # Pelvis & thin spine
    c.rect(cx - 5, hip_y - 2, 10, 4, shell_sh)
    c.rect(cx - 2, hip_y - 8, 4, 8, shell)

    # Iconic circular ring-torso with BLAZING CRIMSON CORE!
    ty = 15 + bob
    c.circle(cx, ty, 9, shell_sh)
    c.circle(cx, ty, 8, shell)
    c.circle(cx, ty, 5, dark)
    c.circle(cx, ty, 4, red_dk)
    c.circle(cx, ty, 3 if idx % 2 == 0 else 2, red)
    c.px(cx, ty, red_hi)
    # Dark dorsal intake cables arcing over the ring collar
    c.line(cx - 5, ty - 7, cx - 2, ty - 11, dark)
    c.line(cx + 2, ty - 7, cx + 5, ty - 11, dark)

    # Sleek tapered alien-white mask head with glowing CRIMSON eyes!
    hx, hy = cx + 4, 14 + bob
    _poly(c, [(hx - 4, hy - 5), (hx + 4, hy - 5), (hx + 6, hy + 1), (hx + 1, hy + 6), (hx - 3, hy + 2)], shell_hi)
    _poly(c, [(hx - 3, hy - 4), (hx + 3, hy - 4), (hx + 5, hy + 1), (hx + 1, hy + 5)], shell)
    # Sharp glowing red slit eyes
    c.line(hx - 1, hy - 1, hx + 1, hy + 1, red)
    c.px(hx, hy, red_hi)
    c.line(hx + 3, hy - 1, hx + 5, hy + 1, red)
    c.px(hx + 4, hy, red_hi)

    # Right arm & blazing CRIMSON energy blade!
    if pose == "attack":
        if idx == 0:
            _limb(c, cx + 4, ty, cx - 3, ty - 8, shell, 3)
            _limb(c, cx - 3, ty - 8, cx - 8, ty - 14, red, 2)
        elif idx in (1, 2):
            _limb(c, cx + 4, ty + 1, cx + 14, ty + 2, shell, 3)
            # Sweeping blazing crimson energy blade + wide crimson arc!
            _limb(c, cx + 14, ty + 2, cx + 23, ty - 5, red, 3)
            _limb(c, cx + 14, ty + 2, cx + 23, ty - 5, red_hi, 1)
            for a in range(-10, 11):
                c.px(min(43, cx + 21 + int(2 * math.cos(a * 0.2))), max(1, min(44, ty + a)), red if abs(a) > 4 else red_hi)
        else:
            _limb(c, cx + 4, ty + 1, cx + 12, ty + 8, shell, 3)
            _limb(c, cx + 12, ty + 8, cx + 18, ty + 12, red_dk, 2)
    else:
        _limb(c, cx + 4, ty + 1, cx + 11, ty + 7, shell, 3)
        c.px(cx + 8, ty + 4, red)
        _limb(c, cx + 11, ty + 7, cx + 18, ty + 3, red, 2)
        c.px(cx + 17, ty + 3, red_hi)

    # Back arm + curved translucent CRIMSON energy shield when guarding!
    if pose == "guard":
        _limb(c, cx - 4, ty + 1, cx + 6, ty + 6, shell_sh, 3)
        # Dramatic curved glowing crimson energy shield in front!
        for sy in range(ty - 11, ty + 18):
            curve = int(math.sin(((sy - (ty - 11)) / 29.0) * math.pi) * 4)
            sx = min(42, cx + 12 + curve)
            c.px(sx - 1, sy, rgb(244, 42, 56, 150))
            c.px(sx, sy, rgb(255, 86, 98, 225))
            c.px(sx + 1, sy, rgb(255, 198, 192, 240))
    else:
        _limb(c, cx - 5, ty + 1, cx - 10, ty + 9, shell_sh, 3)
        c.px(cx - 8, ty + 5, red)

    c.outline(OUTLINE)
    return c


def build_spb_assets(canvas_cls, pack_strip, sprites_dir: Path, tiles_dir: Path) -> None:
    """Generates Level 18 (Petersburg) Crimson Robot++ & authentic Saint Petersburg art!"""
    # 1. Elite Crimson Morgart Robot++ (44x46 strips)
    for pose, n in (("idle", 4), ("run", 4), ("attack", 4), ("guard", 4), ("death", 1)):
        pack_strip([_draw_crimson_robot(canvas_cls, pose, i) for i in range(n)], sprites_dir / f"robot_crimson_{pose}.png")

    # 2. Saint Petersburg Baltic Sky & Historic Skyline Backdrop (480x270)
    sky = canvas_cls(480, 270)
    for y in range(270):
        t = y / 269.0
        # Classic cool silver-pearl St. Petersburg sky warming subtly toward horizon
        r = int(134 + 54 * t)
        g = int(152 + 48 * t)
        b = int(172 + 38 * t)
        sky.line(0, y, 479, y, rgb(r, g, b))
    # Soft layered Baltic cloud banks
    rng = random.Random(1703)  # Year Saint Petersburg was founded!
    for cx_c, cy_c, rx, ry in ((52, 42, 46, 14), (168, 34, 58, 16), (298, 48, 52, 15), (424, 36, 48, 14)):
        for dx in range(-rx, rx + 1):
            h_e = int(ry * math.sqrt(max(0.0, 1.0 - (dx / rx) ** 2)))
            sky.line(cx_c + dx, cy_c - h_e, cx_c + dx, cy_c + h_e // 2, rgb(212, 220, 228, 145))
    # Distant historic silhouette of Saint Petersburg rooftops, chimneys, St. Isaac's Dome & Admiralty/Peter-Paul Spire!
    sil_far = rgb(86, 98, 114)
    sil_mid = rgb(64, 74, 88)
    gold_sp = rgb(228, 192, 84)
    gold_hi = rgb(252, 232, 148)
    # Distant St. Isaac's Cathedral golden dome & colonnade (left-center horizon, rising proudly above SPb roofs!)
    ix = 148
    sky.rect(ix - 28, 86, 56, 78, sil_far)
    sky.rect(ix - 18, 66, 36, 22, sil_far)
    for col_x in range(ix - 15, ix + 16, 4):
        sky.line(col_x, 68, col_x, 85, rgb(128, 142, 158))
    sky.circle(ix, 64, 16, gold_sp)
    sky.circle(ix - 3, 60, 10, gold_hi)
    sky.rect(ix - 3, 43, 6, 8, gold_sp)
    sky.line(ix, 34, ix, 44, gold_hi)
    # Corner bell-towers around St. Isaac's
    for btx in (ix - 24, ix + 24):
        sky.rect(btx - 3, 74, 6, 14, sil_far)
        sky.circle(btx, 73, 3, gold_sp)
    # Iconic slender golden needle Spire of Admiralty / Peter & Paul Fortress (right-center horizon!)
    sx = 342
    sky.rect(sx - 18, 88, 36, 78, sil_far)
    sky.rect(sx - 11, 68, 22, 22, sil_far)
    sky.rect(sx - 6, 54, 12, 16, sil_far)
    _poly(sky, [(sx - 4, 54), (sx, 12), (sx + 4, 54)], gold_sp)
    sky.line(sx, 10, sx, 53, gold_hi)
    # Tiny golden ship/angel silhouette right atop the spire!
    sky.rect(sx - 2, 8, 5, 2, gold_hi)
    # Distant St. Petersburg mansard rooftops & classic chimney rows along the skyline
    for rx in range(0, 480, 42):
        rh = 116 + rng.randint(-8, 12)
        sky.rect(rx, rh, 44, 270 - rh, sil_mid)
        _poly(sky, [(rx, rh), (rx + 6, rh - 9), (rx + 38, rh - 9), (rx + 44, rh)], sil_far)
        # Classic brick chimneys poking up from Petersburg roofs
        sky.rect(rx + 12, rh - 17, 5, 9, sil_mid)
        sky.rect(rx + 30, rh - 15, 4, 7, sil_mid)
    pack_strip([sky], tiles_dir / "spb_skyline.png")

    # 3. Authentic Saint Petersburg Historic Facades — Доходные дома (480x204 transparent top!)
    # Roofs sit at y=72..84 so St. Isaac's golden dome & Admiralty spire shine proudly above the historic rooftops!
    fac = canvas_cls(480, 204)
    houses = [
        # (x, w, top_y, wall_rgb, shade_rgb, trim_rgb, roof_rgb)
        (0, 114, 76, rgb(212, 174, 102), rgb(172, 136, 74), rgb(242, 238, 228), rgb(78, 86, 96)),      # Classic SPb Ochre Yellow!
        (114, 112, 68, rgb(146, 178, 162), rgb(110, 142, 128), rgb(244, 242, 236), rgb(72, 82, 92)),    # Classic SPb Pistachio / Mint!
        (256, 110, 78, rgb(196, 124, 98), rgb(156, 92, 72), rgb(242, 236, 226), rgb(82, 74, 74)),       # Classic SPb Dusty Terracotta! (leaves a cozy 30px narrow Petersburg lane gap at x=226..256!)
        (366, 114, 72, rgb(214, 198, 166), rgb(174, 158, 130), rgb(246, 244, 238), rgb(74, 82, 94)),    # Classic SPb Cream Sandstone!
    ]
    # Narrow misty Petersburg side-lane fence & iron gate inside the x=226..256 gap!
    fac.rect(226, 162, 30, 42, rgb(54, 62, 72))
    for gx in range(229, 255, 5):
        fac.line(gx, 142, gx, 203, rgb(28, 32, 38))
    fac.line(226, 142, 255, 142, rgb(28, 32, 38))
    fac.line(226, 156, 255, 156, rgb(28, 32, 38))

    for hx, hw, ty, wall, wall_sh, trim, roof in houses:
        # Pitched sheet-metal Petersburg roof + attic dormer + classic brick chimneys
        _poly(fac, [(hx, ty), (hx + 7, ty - 14), (hx + hw - 7, ty - 14), (hx + hw, ty)], roof)
        fac.line(hx + 7, ty - 14, hx + hw - 7, ty - 14, rgb(124, 134, 146))
        fac.rect(hx + 20, ty - 22, 6, 9, rgb(92, 74, 68))
        fac.rect(hx + hw - 26, ty - 20, 6, 8, rgb(92, 74, 68))
        # Main stucco facade
        fac.rect(hx, ty, hw, 204 - ty, wall)
        # Rusticated stone ground floor (цоколь)
        fac.rect(hx, 156, hw, 48, wall_sh)
        for ry in range(160, 204, 10):
            fac.line(hx, ry, hx + hw - 1, ry, rgb(wall_sh[0] - 24, wall_sh[1] - 24, wall_sh[2] - 24))
        # Classic white Neoclassical cornices & pilasters!
        fac.rect(hx, ty, hw, 5, trim)
        fac.rect(hx, ty + 6, hw, 2, wall_sh)
        fac.rect(hx, 152, hw, 4, trim)
        fac.rect(hx + 2, ty + 5, 5, 145 - ty, trim)
        fac.rect(hx + hw - 7, ty + 5, 5, 145 - ty, trim)
        # Subtle lived-in Petersburg plaster wear patches (authentic, not ruined!)
        fac.rect(hx + 14, 166, 12, 6, rgb(wall_sh[0] - 12, wall_sh[1] - 14, wall_sh[2] - 12))
        # Tall symmetrical SPb windows with white pediments & warm evening/overcast indoor glow!
        cols = 3
        col_sp = (hw - 28) // cols
        for row_idx, wy in enumerate((ty + 13, ty + 45)):
            if wy + 22 > 149:
                continue
            for ci in range(cols):
                wx = hx + 15 + ci * col_sp
                # White classical window pediment / lintel
                fac.rect(wx - 2, wy - 3, 17, 3, trim)
                fac.rect(wx - 1, wy + 22, 15, 2, trim)
                # Window frame & panes (mix of warm yellow lamps & cool silver sky reflections)
                warm = ((hx // 100) + row_idx + ci) % 3 == 0
                glass = rgb(238, 206, 122) if warm else rgb(76, 94, 112)
                glass_hi = rgb(252, 236, 174) if warm else rgb(118, 138, 158)
                fac.rect(wx, wy, 13, 22, rgb(42, 46, 54))
                fac.rect(wx + 1, wy + 1, 11, 20, glass)
                fac.rect(wx + 2, wy + 2, 9, 8, glass_hi)
                # Classic SPb cross mullions (Т-образная расстекловка!)
                fac.line(wx + 6, wy + 1, wx + 6, wy + 20, trim)
                fac.line(wx + 1, wy + 8, wx + 11, wy + 8, trim)
            # Ornate wrought-iron balcony on the 2nd floor!
            if row_idx == 1:
                bx0 = hx + 12 + col_sp
                fac.rect(bx0, wy + 22, 22, 3, rgb(44, 46, 52))
                for bar_x in range(bx0 + 1, bx0 + 22, 3):
                    fac.line(bar_x, wy + 13, bar_x, wy + 22, rgb(32, 34, 40))
                fac.line(bx0, wy + 13, bx0 + 21, wy + 13, rgb(32, 34, 40))
        # Iconic galvanized steel drainpipe (водосточная труба) running right down the facade edge!
        fac.rect(hx + hw - 5, ty + 2, 4, 196 - ty, rgb(124, 134, 144))
        fac.line(hx + hw - 4, ty + 2, hx + hw - 4, 198, rgb(174, 184, 194))
        fac.rect(hx + hw - 6, ty + 2, 6, 5, rgb(104, 114, 124))
        # Ground-floor парадная (ornate heavy wooden entrance door w/ wrought-iron canopy!)
        dx = hx + hw // 2 - 14
        fac.rect(dx - 2, 162, 28, 42, trim)
        fac.rect(dx, 164, 24, 40, rgb(64, 44, 34))
        fac.rect(dx + 2, 166, 9, 14, rgb(86, 62, 48))
        fac.rect(dx + 13, 166, 9, 14, rgb(86, 62, 48))
        fac.line(dx + 12, 164, dx + 12, 203, rgb(36, 24, 18))
        # Wrought-iron entrance visor (козырёк над парадной)
        _poly(fac, [(dx - 6, 164), (dx + 12, 156), (dx + 30, 164)], rgb(34, 38, 44))
        fac.line(hx, ty, hx, 203, rgb(42, 40, 44))
    pack_strip([fac], tiles_dir / "spb_facades.png")

    # 4. Iconic Saint Petersburg Vaulted Courtyard Archway — Арка во двор-колодец (116x144)
    arch = canvas_cls(116, 144)
    ochre = rgb(206, 164, 92)
    ochre_sh = rgb(162, 124, 66)
    cream = rgb(242, 238, 228)
    # Building facade framing the archway
    arch.rect(4, 10, 108, 134, ochre)
    arch.rect(4, 90, 108, 54, ochre_sh)
    arch.rect(4, 10, 108, 6, cream)
    arch.rect(4, 86, 108, 4, cream)
    # Deep vaulted dark-blue courtyard tunnel arch opening!
    acx, acy, ar = 58, 86, 34
    arch.rect(acx - ar, acy, ar * 2, 144 - acy, rgb(24, 28, 38))
    arch.circle(acx, acy, ar, rgb(24, 28, 38))
    # Subtle depth rings inside the vaulted arch tunnel
    arch.rect(acx - ar + 7, acy + 4, (ar - 7) * 2, 140 - acy, rgb(36, 44, 58))
    arch.circle(acx, acy + 4, ar - 7, rgb(36, 44, 58))
    # Inner courtyard glimpse bathed in pale Petersburg daylight + distant yellow wall!
    arch.rect(acx - 18, acy + 10, 36, 48, rgb(174, 146, 94))
    arch.rect(acx - 10, acy + 18, 8, 14, rgb(64, 80, 96))
    arch.rect(acx + 3, acy + 18, 8, 14, rgb(236, 206, 118))
    # White semicircular keystone arch border!
    for a_deg in range(180, 361):
        arad = math.radians(a_deg)
        for rr in (ar, ar + 1, ar + 2):
            arch.px(int(acx + math.cos(arad) * rr), int(acy + math.sin(arad) * rr), cream)
    arch.rect(acx - 4, acy - ar - 4, 8, 7, cream)  # Keystone
    # Classic SPb blue-and-white metal street address plaque beside the arch!
    arch.rect(12, 62, 18, 11, rgb(36, 78, 146))
    arch.box(12, 62, 18, 11, cream)
    arch.line(15, 66, 27, 66, cream)
    arch.line(17, 69, 25, 69, cream)
    # Hanging warm lantern right inside the vault crown!
    arch.line(acx, acy - ar + 3, acx, acy - ar + 12, rgb(32, 34, 40))
    arch.circle(acx, acy - ar + 15, 7, rgb(255, 224, 116, 75))
    arch.circle(acx, acy - ar + 15, 3, rgb(255, 240, 164))
    # Cast-iron wheel-guard bollards (чугунные тумбы-отбойники) flanking the arch!
    for bx in (acx - ar - 3, acx + ar - 2):
        arch.rect(bx, 128, 6, 16, rgb(36, 40, 48))
        arch.circle(bx + 3, 128, 3, rgb(58, 64, 74))
    # Upper-floor windows above the arch
    for wx in (22, 80):
        arch.rect(wx, 24, 14, 24, rgb(42, 46, 54))
        arch.rect(wx + 1, 25, 12, 22, rgb(236, 204, 120) if wx == 22 else rgb(82, 100, 118))
        arch.line(wx + 7, 25, wx + 7, 46, cream)
        arch.line(wx + 1, 33, wx + 12, 33, cream)
    arch.outline(OUTLINE)
    pack_strip([arch], tiles_dir / "spb_archway.png")

    # 5. Rain-slicked Granite Cobblestone & Pale Granite Поребрик (32x32)
    gt = canvas_cls(32, 32)
    gt.rect(0, 0, 32, 32, rgb(58, 64, 72))
    # Pale granite поребрик edge along the top!
    gt.rect(0, 0, 32, 6, rgb(146, 152, 160))
    gt.rect(0, 0, 32, 2, rgb(186, 192, 200))
    gt.line(15, 0, 15, 5, rgb(92, 98, 106))
    gt.line(31, 0, 31, 5, rgb(92, 98, 106))
    gt.rect(0, 6, 32, 2, rgb(38, 42, 50))
    # Wet grey-blue granite cobblestones with warm puddle reflections!
    for row, ry in enumerate((9, 17, 25)):
        off = 6 if row % 2 else 0
        for cx_b in range(-off, 32, 10):
            col_b = rgb(74, 80, 90) if (cx_b + row) % 2 == 0 else rgb(64, 70, 80)
            gt.rect(max(0, cx_b + 1), ry, min(8, 32 - max(0, cx_b + 1)), 6, col_b)
            if row == 0 and cx_b in (0, 20):
                # Wet rain reflection glint on cobblestone
                gt.line(cx_b + 2, ry + 1, cx_b + 6, ry + 1, rgb(148, 164, 182))
    pack_strip([gt], tiles_dir / "spb_ground_tile.png")

    # 6. Ornate Cast-Iron Saint Petersburg Streetlamp (24x68)
    lp = canvas_cls(24, 68)
    iron = rgb(30, 34, 40)
    iron_hi = rgb(62, 68, 78)
    lp.rect(8, 58, 8, 10, iron)
    lp.rect(9, 58, 2, 10, iron_hi)
    lp.rect(10, 16, 4, 44, iron)
    lp.line(11, 16, 11, 58, iron_hi)
    # Decorative iron scrollwork near lantern neck
    lp.line(7, 22, 17, 22, iron)
    lp.px(7, 21, iron_hi)
    lp.px(17, 21, iron_hi)
    # Six-sided classic Petersburg lantern head w/ warm golden glow!
    lp.circle(12, 11, 10, rgb(255, 224, 116, 65))
    _poly(lp, [(7, 16), (6, 8), (12, 4), (18, 8), (17, 16)], rgb(255, 232, 138))
    lp.circle(12, 11, 3, rgb(255, 252, 214))
    _poly(lp, [(5, 8), (12, 2), (19, 8)], iron)
    lp.line(12, 0, 12, 4, iron)
    lp.line(7, 16, 17, 16, iron)
    lp.line(12, 5, 12, 16, iron)
    pack_strip([lp], tiles_dir / "spb_lamp.png")

    # 7. Cozy Saint Petersburg Courtyard Cat (20x16 x 2 frames, ginger tabby flicking its tail!)
    cat_frames = []
    for f in range(2):
        ct = canvas_cls(20, 16)
        fur = rgb(212, 128, 62)
        fur_d = rgb(146, 78, 34)
        # Curled tail flicking gently
        _limb(ct, 13, 12, 17, 9 - f * 2, fur_d, 2)
        ct.px(18, 8 - f * 2, fur)
        # Sitting cat body
        _poly(ct, [(5, 14), (6, 7), (13, 8), (14, 14)], fur)
        ct.line(8, 9, 11, 9, fur_d)
        ct.line(7, 11, 12, 11, fur_d)
        # Cute round head + pointed ears + green eyes
        ct.circle(8, 6, 3, fur)
        _poly(ct, [(5, 4), (6, 1), (7, 4)], fur_d)
        _poly(ct, [(9, 4), (10, 1), (11, 4)], fur_d)
        ct.px(7, 6, rgb(96, 224, 118))
        ct.px(9, 6, rgb(96, 224, 118))
        ct.outline(OUTLINE)
        cat_frames.append(ct)
    pack_strip(cat_frames, sprites_dir / "spb_cat.png")
