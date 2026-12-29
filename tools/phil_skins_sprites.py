"""Generates all 5 custom 16-bit pixel-art skin spritesheets for Phil across ALL 5 staff modes
(fire `""`, `_ice`, `_energy`, `_time`, `_unarmed` — 250 strips total!).

Saves into `assets/sprites/skins/phil_<skin>[_<mode>]_<pose>.png`:
  1. phil_red       — Red Phil (all blue replaced with Art's vivid crimson red)
  2. phil_school    — School Phil (from user reference: golden wavy hair w/o blue, burgundy sweater w/ grey collar, light-grey backpack, light khaki-grey flared jeans w/ cuffs, navy sneakers w/ green toes)
  3. phil_corrupted — Corrupted Mourgarth-style Phil (ashen skin, glowing cyan eyes, obsidian hair w/ green-violet static sparks, dark obsidian mage duster & circuits)
  4. phil_alpine    — Alpine Phil (warm frost-teal winter mage coat w/ white fur trim, Nordic winter hat, alpine scarf, fur boots, cedar-silver staff)
  5. phil_legendary — Legendary Phil (Archmage Alchemist in starry cosmic cloak, pointed archmage star hat, alchemist belt w/ emerald & ruby potions, golden astrolabe staff)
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
    _draw_face,
    _draw_stylized_head,
    _draw_tall_legs_and_boots,
    _limb,
    _poly,
    rgb,
)

SKINS_DIR = ROOT / "assets" / "sprites" / "skins"

_MODES = (("", "fire"), ("_ice", "ice"), ("_energy", "energy"), ("_time", "time"), ("_unarmed", "unarmed"))


def _pack_all_modes(draw_fn, prefix: str) -> None:
    SKINS_DIR.mkdir(parents=True, exist_ok=True)
    for suffix, mode in _MODES:
        pack_strip([draw_fn("idle", i, mode) for i in range(6)], SKINS_DIR / f"{prefix}{suffix}_idle.png")
        pack_strip([draw_fn("run", i, mode) for i in range(8)], SKINS_DIR / f"{prefix}{suffix}_run.png")
        pack_strip([draw_fn("sprint", i, mode) for i in range(6)], SKINS_DIR / f"{prefix}{suffix}_sprint.png")
        pack_strip([draw_fn("crouch", 0, mode), draw_fn("crouch", 1, mode)], SKINS_DIR / f"{prefix}{suffix}_crouch.png")
        pack_strip([draw_fn("jump", 0, mode), draw_fn("jump", 1, mode)], SKINS_DIR / f"{prefix}{suffix}_jump.png")
        pack_strip([draw_fn("fall", 0, mode), draw_fn("fall", 1, mode)], SKINS_DIR / f"{prefix}{suffix}_fall.png")
        pack_strip([draw_fn("melee", i, mode) for i in range(5)], SKINS_DIR / f"{prefix}{suffix}_melee.png")
        pack_strip([draw_fn("skill", i, mode) for i in range(4)], SKINS_DIR / f"{prefix}{suffix}_skill.png")
        pack_strip([draw_fn("hurt", 0, mode), draw_fn("hurt", 1, mode)], SKINS_DIR / f"{prefix}{suffix}_hurt.png")
        pack_strip([draw_fn("death", 0, mode)], SKINS_DIR / f"{prefix}{suffix}_death.png")


def _draw_phil_skin(skin_key: str, pose: str, idx: int, spell_mode: str = "fire") -> Canvas:
    c = Canvas(56, 64)

    # ---- Per-skin palettes ----
    if skin_key == "phil_red":
        skin, skin_hi, skin_sh = rgb(240, 196, 158), rgb(252, 218, 184), rgb(196, 148, 114)
        hair_g, hair_g_hi = rgb(236, 206, 92), rgb(254, 240, 154)
        hair_acc, hair_acc_d = rgb(196, 38, 46), rgb(124, 20, 28)  # All blue -> Art's vibrant crimson red!
        sweater = rgb(146, 38, 66)
        coat, coat_d = rgb(156, 32, 40), rgb(98, 18, 26)
        strap = rgb(184, 156, 114)
        pants, pants_sh = rgb(214, 210, 200), rgb(168, 164, 154)
        boot_cuff, boot_d = rgb(168, 118, 118), rgb(96, 34, 40)
        gem = rgb(248, 76, 72)  # Red crystal gems!
        eye_col = rgb(186, 46, 48)
        staff_br, staff_d = rgb(136, 102, 74), rgb(78, 52, 42)
    elif skin_key == "phil_school":
        # Matched faithfully to user photo: wavy golden hair, burgundy sweater w/ grey shirt collar,
        # light-grey backpack, light khaki-grey flared jeans w/ cuffs, navy sneakers w/ green toes!
        skin, skin_hi, skin_sh = rgb(242, 198, 160), rgb(254, 222, 186), rgb(198, 150, 116)
        hair_g, hair_g_hi = rgb(236, 194, 72), rgb(254, 234, 142)
        hair_acc, hair_acc_d = rgb(188, 142, 44), rgb(138, 100, 32)  # Natural golden-brown hair shading (no blue!)
        sweater = rgb(126, 34, 80)  # Burgundy-plum sweater from photo
        coat, coat_d = rgb(188, 190, 196), rgb(138, 142, 150)  # Light grey backpack palette
        strap = rgb(196, 198, 204)
        pants, pants_sh = rgb(186, 184, 174), rgb(142, 140, 132)  # Light khaki-grey flared jeans
        boot_cuff, boot_d = rgb(154, 154, 148), rgb(34, 42, 68)  # Flared cuff + dark navy sneakers
        gem = rgb(126, 178, 74)  # Green sneaker toe accents!
        eye_col = rgb(78, 72, 68)
        staff_br, staff_d = rgb(124, 108, 76), rgb(68, 60, 48)
    elif skin_key == "phil_corrupted":
        # Mourgarth-controlled dark-tech Phil
        skin, skin_hi, skin_sh = rgb(184, 194, 204), rgb(210, 220, 232), rgb(136, 146, 162)
        hair_g, hair_g_hi = rgb(36, 40, 56), rgb(78, 246, 134)  # Dark corrupted hair w/ glitch green-violet sheen
        hair_acc, hair_acc_d = rgb(168, 72, 242), rgb(24, 26, 40)
        sweater = rgb(32, 34, 52)
        coat, coat_d = rgb(20, 22, 34), rgb(12, 14, 24)
        strap = rgb(52, 58, 78)
        pants, pants_sh = rgb(26, 30, 44), rgb(16, 18, 28)
        boot_cuff, boot_d = rgb(54, 64, 84), rgb(20, 24, 36)
        gem = rgb(72, 248, 255)
        eye_col = rgb(72, 248, 255)
        staff_br, staff_d = rgb(62, 72, 92), rgb(28, 34, 48)
    elif skin_key == "phil_alpine":
        # Alpine winter mountain mage
        skin, skin_hi, skin_sh = rgb(242, 198, 160), rgb(254, 222, 190), rgb(198, 148, 116)
        hair_g, hair_g_hi = rgb(236, 204, 92), rgb(254, 238, 152)
        hair_acc, hair_acc_d = rgb(44, 118, 168), rgb(26, 72, 112)
        sweater = rgb(146, 48, 56)  # Warm alpine crimson-knit sweater underneath
        coat, coat_d = rgb(44, 98, 148), rgb(26, 62, 102)  # Frost-blue alpine winter mage coat
        strap = rgb(238, 242, 250)  # Snowy fur trim
        pants, pants_sh = rgb(54, 68, 86), rgb(34, 44, 58)
        boot_cuff, boot_d = rgb(240, 244, 252), rgb(104, 74, 48)  # Fur-topped winter boots
        gem = rgb(146, 232, 255)
        eye_col = rgb(48, 112, 206)
        staff_br, staff_d = rgb(144, 108, 68), rgb(186, 214, 236)  # Cedar & frost-silver alpine staff
    else:  # phil_legendary — Archmage Alchemist in Starry Cloak!
        skin, skin_hi, skin_sh = rgb(240, 196, 158), rgb(252, 218, 184), rgb(194, 148, 114)
        hair_g, hair_g_hi = rgb(246, 218, 106), rgb(255, 246, 182)
        hair_acc, hair_acc_d = rgb(36, 38, 98), rgb(20, 20, 62)
        sweater = rgb(86, 28, 76)  # Royal plum-crimson alchemist doublet
        coat, coat_d = rgb(24, 28, 82), rgb(14, 16, 52)  # Deep midnight-cosmos starry cloak
        strap = rgb(242, 198, 74)  # Gilded astrolabe trim & belt
        pants, pants_sh = rgb(38, 36, 68), rgb(24, 22, 46)
        boot_cuff, boot_d = rgb(242, 198, 74), rgb(44, 34, 64)
        gem = rgb(255, 228, 102)
        eye_col = rgb(102, 214, 255)
        staff_br, staff_d = rgb(236, 194, 72), rgb(156, 112, 34)  # Golden Archmage Astrolabe Staff!

    # Death pose
    if pose == "death":
        _poly(c, [(12, 52), (36, 50), (40, 57), (14, 58)], coat if skin_key != "phil_school" else sweater)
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
    lean = (
        5
        if pose == "sprint"
        else (2 if pose in ("run", "crouch") else (2 if pose in ("melee", "skill") and idx in (1, 2) else (-2 if pose == "hurt" else 0)))
    )
    cx = 25 + lean
    hip_y = 42 + bob

    # ---- Back layer: Duster coat / Starry archmage cloak / School backpack ----
    wave = int(math.sin(idx * 1.05) * (4 if pose == "sprint" else 3))
    trail = 16 if pose == "sprint" else (11 if pose == "run" else (9 if pose in ("jump", "fall") else 6))
    hem_x = cx - 8 - trail
    hem_y = 51 + bob + wave

    if skin_key == "phil_school":
        # Light-grey rounded school backpack with dark side pocket (exact match to photo!)
        b_sway = 1 if (pose in ("run", "sprint") and idx % 2) else 0
        c.rect(cx - 10, 28 + bob + b_sway, 7, 12, coat)
        c.rect(cx - 10, 35 + bob + b_sway, 7, 5, coat_d)
        c.rect(cx - 9, 32 + bob + b_sway, 2, 4, rgb(42, 44, 52))  # Dark pocket detail
        c.line(cx - 9, 28 + bob + b_sway, cx - 5, 28 + bob + b_sway, rgb(224, 226, 232))
    else:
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
        if skin_key == "phil_legendary":
            # Shimmering golden stars & constellations across the Archmage cloak!
            c.line(cx - 4 - trail // 2, 50 + bob + wave // 2, hem_x + 1, hem_y - 1, strap)  # Gold hem
            c.px(cx - 6, 35 + bob, rgb(255, 238, 134))
            c.px(cx - 7 - trail // 3, 41 + bob + wave // 2, rgb(228, 244, 255))
            c.px(cx - 5 - trail // 2, 46 + bob + wave // 2, rgb(255, 224, 92))
            c.px(hem_x + 3, hem_y - 3, rgb(214, 186, 255))
            c.px(cx - 4, 39 + bob, rgb(255, 248, 198))
        elif skin_key == "phil_alpine":
            # Snowy white fur trim along the winter coat hem + fluttering alpine scarf
            c.line(cx - 3 - trail // 2, 50 + bob + wave // 2, hem_x, hem_y, rgb(242, 246, 252))
            _poly(
                c,
                [
                    (cx - 4, 28 + bob),
                    (cx, 29 + bob),
                    (cx - 6 - trail // 2, 36 + bob + wave // 2),
                    (cx - 10 - trail, 38 + bob + wave),
                    (cx - 8 - trail // 2, 33 + bob),
                ],
                rgb(212, 68, 62),
            )
            c.line(cx - 7 - trail // 2, 35 + bob + wave // 2, cx - 9 - trail, 37 + bob + wave, rgb(248, 214, 96))
        elif skin_key == "phil_corrupted":
            # Glowing violet/green corrupted circuit hem
            c.rect(hem_x - 2, hem_y, 4, 4, coat_d)
            c.rect(hem_x - 1, hem_y + 1, 2, 2, rgb(74, 248, 128) if idx % 2 == 0 else rgb(196, 86, 255))
            c.line(cx - 6 - trail // 2, 45 + bob + wave // 2, hem_x + 1, hem_y - 1, rgb(168, 72, 242))
        else:
            # Red Phil coat hem red crystal pendant
            c.rect(hem_x - 2, hem_y, 4, 4, coat_d)
            c.rect(hem_x - 1, hem_y + 1, 2, 2, gem)

    # ---- Legs & boots ----
    def leg_detail(cv, bkx, bky, bx, by, fkx, fky, fx, fy):
        if skin_key == "phil_school":
            # Flared grey jeans cuffs + green sneaker toe caps (exact photo match!)
            cv.rect(fx - 2, fy - 2, 5, 2, rgb(156, 156, 148))
            cv.rect(bx - 2, by - 2, 5, 2, rgb(156, 156, 148))
            cv.rect(fx + 1, fy + 1, 3, 2, gem)  # Green toe cap
            cv.rect(bx + 1, by + 1, 3, 2, gem)
        elif skin_key == "phil_alpine":
            cv.rect(fx - 2, fy - 3, 5, 2, rgb(242, 246, 252))
            cv.rect(bx - 2, by - 3, 5, 2, rgb(242, 246, 252))

    _draw_tall_legs_and_boots(c, cx, hip_y, pants, pants_sh, boot_d, boot_cuff, gem, pose, idx, leg_detail)

    # ---- Back arm ----
    sw = int(math.sin(idx * math.tau / 6.0) * 6) if pose == "sprint" else (int(math.sin(idx * 0.8) * 3) if pose == "run" else 0)
    _limb(c, cx - 4, 30 + bob, cx - 8 + sw, 38 + bob, sweater, 2)
    if skin_key == "phil_school":
        # Bare hand + dark wristwatch (from reference!)
        c.rect(cx - 9 + sw, 37 + bob, 3, 3, skin)
        c.px(cx - 7 + sw, 36 + bob, rgb(32, 34, 42))
    elif skin_key == "phil_legendary":
        # Glowing emerald alchemist vial/grimoire held in back hand!
        c.rect(cx - 11 + sw, 37 + bob, 5, 6, rgb(42, 32, 76))
        c.rect(cx - 10 + sw, 38 + bob, 3, 4, rgb(246, 206, 82))
        c.px(cx - 9 + sw, 39 + bob, rgb(78, 248, 166))
    else:
        c.rect(cx - 11 + sw, 37 + bob, 5, 6, rgb(78, 42, 118) if skin_key != "phil_red" else rgb(118, 28, 34))
        c.rect(cx - 10 + sw, 38 + bob, 3, 4, rgb(186, 152, 74))

    # ---- Torso / Outfit ----
    if skin_key == "phil_school":
        # Burgundy sweater + grey shirt collar + light-grey backpack straps
        _poly(c, [(cx - 4, 28 + bob), (cx + 4, 28 + bob), (cx + 3, 41 + bob), (cx - 3, 41 + bob)], sweater)
        c.rect(cx - 1, 27 + bob, 4, 2, rgb(188, 192, 198))  # Grey shirt collar
        c.line(cx - 3, 28 + bob, cx - 3, 35 + bob, strap)  # Backpack shoulder strap
        c.rect(cx - 4, 40 + bob, 8, 1, rgb(74, 18, 48))
    elif skin_key == "phil_alpine":
        # Thick fur-trimmed winter mage coat
        _poly(c, [(cx - 5, 27 + bob), (cx + 5, 27 + bob), (cx + 4, 42 + bob), (cx - 4, 42 + bob)], coat)
        c.rect(cx - 2, 29 + bob, 5, 11, sweater)
        c.rect(cx - 5, 26 + bob, 10, 3, rgb(242, 246, 252))  # Fluffy white fur collar
        c.rect(cx - 4, 40 + bob, 9, 2, rgb(236, 240, 248))   # Fur hem
        c.rect(cx, 33 + bob, 3, 3, gem)
    elif skin_key == "phil_legendary":
        # Royal Archmage-Alchemist doublet + golden sash + emerald & ruby alchemy potion vials on belt!
        _poly(c, [(cx - 5, 28 + bob), (cx + 5, 28 + bob), (cx + 4, 41 + bob), (cx - 4, 41 + bob)], sweater)
        c.rect(cx - 5, 28 + bob, 3, 14, coat)
        c.rect(cx + 3, 29 + bob, 3, 18, coat_d)
        c.px(cx + 4, 44 + bob, strap)  # Star on front flap
        c.rect(cx - 4, 27 + bob, 9, 2, strap)  # Golden archmage mantle collar
        c.line(cx - 2, 29 + bob, cx + 3, 38 + bob, strap)
        # Alchemist belt with glowing emerald + ruby potion vials!
        c.rect(cx - 4, 39 + bob, 9, 2, rgb(64, 42, 28))
        c.rect(cx - 3, 38 + bob, 2, 3, rgb(72, 248, 152))  # Emerald alchemy potion
        c.rect(cx + 2, 38 + bob, 2, 3, rgb(246, 72, 92))   # Ruby alchemy potion
    else:
        # Red Phil / Corrupted Phil sweater + open duster lapels + diagonal strap + crystal charm
        _poly(c, [(cx - 4, 28 + bob), (cx + 4, 28 + bob), (cx + 3, 41 + bob), (cx - 3, 41 + bob)], sweater)
        c.rect(cx - 5, 28 + bob, 3, 14, coat)
        c.rect(cx + 3, 29 + bob, 3, 19, coat_d)
        c.rect(cx + 4, 48 + bob, 3, 3, coat_d)
        c.px(cx + 5, 49 + bob, gem)
        c.rect(cx - 1, 27 + bob, 4, 2, rgb(244, 246, 250) if skin_key == "phil_red" else rgb(64, 72, 94))
        c.line(cx - 2, 28 + bob, cx + 4, 37 + bob, strap)
        c.line(cx - 1, 28 + bob, cx + 4, 36 + bob, strap)
        c.rect(cx + 1, 33 + bob, 3, 3, gem if skin_key != "phil_corrupted" else rgb(74, 248, 128))
        if skin_key == "phil_corrupted":
            c.line(cx - 3, 37 + bob, cx + 2, 37 + bob, rgb(196, 86, 255))

    # ---- Neck & Head ----
    hx, hy = cx - (4 if pose == "sprint" else 6), 13 + bob + (1 if pose == "sprint" else 0)
    c.rect(cx - 1, 25 + bob, 3, 4, skin_sh)
    _draw_stylized_head(c, hx, hy, skin, skin_sh, skin_hi)
    _draw_face(c, hx, hy, eye_col, hair_acc_d, blink=(pose == "idle" and idx == 4), mouth_open=(pose == "skill" and idx in (1, 2)))
    if skin_key == "phil_corrupted":
        c.px(hx + 4, hy + 6, rgb(216, 255, 255))
        c.px(hx + 9, hy + 6, rgb(216, 255, 255))

    # ---- Per-skin Hair & Headgear ----
    if skin_key == "phil_school":
        # Full wavy golden-blond hair matching photo (no blue streak/band!)
        _poly(c, [(hx - 3, hy + 3), (hx - 3, hy - 3), (hx + 2, hy - 7), (hx + 10, hy - 8), (hx + 14, hy - 3), (hx + 13, hy + 2), (hx + 6, hy + 1)], hair_g)
        c.line(hx + 1, hy - 6, hx + 6, hy - 8, hair_g_hi)
        c.line(hx + 6, hy - 7, hx + 12, hy - 6, hair_g_hi)
        c.line(hx - 2, hy + 1, hx + 2, hy - 1, hair_acc)
        c.line(hx + 9, hy - 2, hx + 13, hy, hair_acc)
    elif skin_key == "phil_alpine":
        # Warm Nordic knit alpine cap with snow pom-pom + golden side hair peeking out
        _poly(c, [(hx - 2, hy + 3), (hx - 1, hy - 4), (hx + 11, hy - 5), (hx + 13, hy + 2)], coat)
        c.rect(hx - 2, hy, 15, 3, rgb(242, 246, 252))
        for gx in range(hx - 1, hx + 12, 3):
            c.px(gx, hy + 1, rgb(212, 68, 62))
        c.circle(hx + 6, hy - 7, 3, rgb(246, 250, 255))
        c.rect(hx - 2, hy + 2, 3, 3, hair_g)
        c.rect(hx + 10, hy + 2, 3, 2, hair_g)
    elif skin_key == "phil_legendary":
        # Pointed Cosmic Archmage Hat with golden rim & twinkling star + alchemist monocle/goggle glint!
        c.rect(hx - 2, hy + 1, 15, 3, hair_g)  # Golden locks underneath hat
        # Wide brim
        _poly(c, [(hx - 5, hy + 1), (hx + 16, hy + 1), (hx + 14, hy - 1), (hx - 3, hy - 1)], coat)
        c.line(hx - 4, hy + 1, hx + 15, hy + 1, strap)  # Gold brim trim
        # Tall tilted pointed wizard crown!
        _poly(c, [(hx - 1, hy - 1), (hx + 12, hy - 1), (hx + 8, hy - 8), (hx + 1, hy - 12), (hx - 3, hy - 8)], coat)
        c.line(hx, hy - 2, hx + 11, hy - 2, strap)  # Golden hatband
        c.px(hx + 4, hy - 6, rgb(255, 240, 146))  # Star emblem on hat!
        c.px(hx + 1, hy - 9, rgb(224, 244, 255))
        # Subtle golden alchemist eyeglass rim
        c.rect(hx + 8, hy + 5, 3, 3, strap)
        c.px(hx + 9, hy + 6, rgb(146, 236, 255))
    else:
        # Red Phil / Corrupted Phil sculpted two-tone hair waves
        _poly(c, [(hx - 3, hy + 4), (hx - 4, hy - 2), (hx + 2, hy - 5), (hx + 12, hy - 4), (hx + 14, hy + 2), (hx + 9, hy + 2), (hx + 1, hy + 4)], hair_acc)
        _poly(c, [(hx - 2, hy + 1), (hx + 1, hy - 6), (hx + 10, hy - 8), (hx + 15, hy - 3), (hx + 12, hy + 1), (hx + 5, hy)], hair_g)
        c.line(hx + 3, hy - 7, hx + 7, hy - 10, hair_g_hi)
        c.line(hx + 8, hy - 8, hx + 12, hy - 10, hair_g_hi)
        c.line(hx + 12, hy - 6, hx + 15, hy - 7, hair_g_hi)
        c.line(hx + 4, hy - 3, hx + 10, hy - 4, hair_acc)
        c.line(hx - 4, hy + 1, hx - 6, hy - 1, hair_acc_d)

    # ---- Staff & Elemental Orb (supports all 5 modes!) ----
    if spell_mode == "ice":
        orb_out, orb_in = rgb(62, 198, 255), rgb(222, 252, 255)
    elif spell_mode == "energy":
        orb_out, orb_in = rgb(255, 224, 58), rgb(72, 234, 255)
    elif spell_mode == "time":
        orb_out, orb_in = rgb(172, 74, 248), rgb(255, 226, 98)
    else:
        if skin_key == "phil_red":
            orb_out, orb_in = rgb(236, 44, 56), rgb(255, 192, 184)
        elif skin_key == "phil_corrupted":
            orb_out, orb_in = rgb(186, 74, 248), rgb(74, 248, 128)
        else:
            orb_out, orb_in = rgb(238, 92, 34), rgb(255, 230, 128)

    if spell_mode == "unarmed":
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


def build_all_phil_skins() -> None:
    for sk in ("phil_red", "phil_school", "phil_corrupted", "phil_alpine", "phil_legendary"):
        _pack_all_modes(lambda p, i, m, _sk=sk: _draw_phil_skin(_sk, p, i, m), sk)
    print("[OK] Generated all 5 Phil skins (250 strips across 5 staff modes)!")


def _save_preview_sheet(out_path: Path) -> None:
    import pygame

    pygame.init()
    keys = ("phil_red", "phil_school", "phil_corrupted", "phil_alpine", "phil_legendary")
    scale = 3
    fw, fh = 56 * scale, 64 * scale
    cols = len(keys)
    rows = 3  # idle (fire), run (ice), skill (fire)
    sheet = pygame.Surface((cols * fw + 20, rows * fh + 60), pygame.SRCALPHA)
    sheet.fill((18, 20, 32, 255))
    font = pygame.font.SysFont("arial", 16, bold=True)
    for ci, sk in enumerate(keys):
        lbl = font.render(sk, True, (242, 224, 134))
        sheet.blit(lbl, (10 + ci * fw + 8, 8))
        for ri, (suffix, pose, frame_i) in enumerate((("", "idle", 0), ("_ice", "run", 2), ("", "skill", 1))):
            img = pygame.image.load(str(SKINS_DIR / f"{sk}{suffix}_{pose}.png"))
            sub = img.subsurface(pygame.Rect(frame_i * 56, 0, 56, 64))
            big = pygame.transform.scale(sub, (fw, fh))
            sheet.blit(big, (10 + ci * fw, 36 + ri * fh))
    pygame.image.save(sheet, str(out_path))
    pygame.quit()


if __name__ == "__main__":
    build_all_phil_skins()
    _save_preview_sheet(Path(r"C:\Users\Ivan\.gemini\antigravity\brain\90bc0669-d9cc-4d40-ac31-9c5aa3523868\v0293_phil_skins_preview.png"))
