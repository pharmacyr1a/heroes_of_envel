"""Generates all 5 custom 16-bit pixel-art skin spritesheets for Vic (all 10 animations each).

Saves into `assets/sprites/skins/vic_<skin>_<pose>.png`:
  1. vic_burgundy  — Burgundy Vic (all green/olive replaced with rich dark crimson/burgundy)
  2. vic_school    — School Vic (from user reference: dark-brown streaked hair w/ top bun tufts, square dark-green glasses w/ clear lenses, khaki-olive vest w/ pocket over yellow long-sleeve shirt, bare left hand, chunky olive-brown tech glove w/ yellow fingertips & hex gem, olive cargo flared pants)
  3. vic_corrupted — Corrupted Mourgarth-style Vic (ashen skin, glowing crimson visor goggles, obsidian hair w/ red/cyan streak, dark cyber armor + compact smoking cyber backpack on back)
  4. vic_alpine    — Alpine Vic (pine-green fur-trimmed winter engineer parka, fur ushanka cap, alpine snow goggles, winter boots, brass/frost mechanical gauntlet)
  5. vic_legendary — Legendary Vic (Steampunk Tactical Special-Ops Engineer: dark tactical beret/helmet, twin brass steampunk goggles w/ amber-emerald lenses, tactical vest w/ copper pipes & steam pack, brass steam-cannon gauntlet)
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


def _pack_all_poses(draw_fn, prefix: str) -> None:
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


def _draw_vic_skin(skin_key: str, pose: str, idx: int) -> Canvas:
    c = Canvas(56, 64)

    # ---- Per-skin palettes ----
    if skin_key == "vic_burgundy":
        # All green/olive replaced with rich dark red / burgundy!
        skin, skin_hi, skin_sh = rgb(238, 192, 152), rgb(252, 214, 178), rgb(194, 146, 110)
        hair_br, hair_d, hair_hi = rgb(72, 46, 36), rgb(44, 28, 22), rgb(104, 72, 54)
        vest, vest_sh = rgb(164, 58, 66), rgb(110, 32, 40)
        shirt_y = rgb(214, 178, 68)
        strap, glove_l = rgb(146, 22, 34), rgb(138, 24, 36)
        pauldron = rgb(116, 22, 34)
        pants, pants_sh = rgb(132, 30, 42), rgb(86, 18, 28)
        boot_br, boot_d = rgb(104, 38, 44), rgb(64, 20, 26)
        glow = rgb(255, 112, 98)
        goggle_frame, goggle_metal = rgb(148, 22, 34), rgb(78, 42, 46)
        lens_a, lens_b = rgb(236, 86, 98), rgb(255, 178, 182)
        iris_c = rgb(176, 38, 48)
        gaunt, gaunt_hi = rgb(118, 26, 38), rgb(166, 52, 64)
        punch_ring, punch_core = rgb(248, 72, 78, 225), rgb(255, 204, 196, 235)
    elif skin_key == "vic_school":
        # Exact match to user photo: dark-brown tufted hair, square dark-green glasses w/ clear lenses,
        # khaki-olive vest w/ pocket over yellow long sleeves, bare left hand, chunky brown-olive glove w/ yellow tips & hex core, olive flared cargo pants!
        skin, skin_hi, skin_sh = rgb(240, 196, 156), rgb(252, 218, 182), rgb(196, 148, 112)
        hair_br, hair_d, hair_hi = rgb(62, 36, 22), rgb(34, 18, 12), rgb(112, 82, 48)
        vest, vest_sh = rgb(156, 148, 118), rgb(118, 110, 86)
        shirt_y = rgb(216, 162, 48)  # Warm golden-ochre long sleeves
        strap, glove_l = rgb(94, 52, 30), skin  # Brown belt + bare left hand!
        pauldron = rgb(132, 126, 98)
        pants, pants_sh = rgb(88, 108, 76), rgb(60, 76, 52)  # Olive flared cargo pants
        boot_br, boot_d = rgb(54, 48, 42), rgb(32, 28, 24)
        glow = rgb(252, 216, 62)
        goggle_frame, goggle_metal = rgb(44, 106, 46), rgb(34, 78, 36)  # Dark-green square glasses frame!
        lens_a, lens_b = rgb(214, 228, 234), rgb(242, 250, 255)  # Clear glass lenses!
        iris_c = rgb(88, 106, 126)
        gaunt, gaunt_hi = rgb(78, 66, 36), rgb(114, 96, 52)  # Chunky brown-olive tech glove
        punch_ring, punch_core = rgb(248, 214, 72, 225), rgb(255, 248, 188, 235)
    elif skin_key == "vic_corrupted":
        # Mourgarth-controlled dark-tech Vic w/ smoking cyber backpack & crimson visor!
        skin, skin_hi, skin_sh = rgb(184, 194, 204), rgb(210, 220, 232), rgb(136, 146, 162)
        hair_br, hair_d, hair_hi = rgb(20, 22, 34), rgb(12, 14, 22), rgb(236, 58, 74)
        vest, vest_sh = rgb(34, 38, 54), rgb(20, 22, 34)
        shirt_y = rgb(46, 52, 72)
        strap, glove_l = rgb(236, 52, 68), rgb(24, 26, 38)
        pauldron = rgb(28, 32, 46)
        pants, pants_sh = rgb(24, 28, 42), rgb(14, 16, 26)
        boot_br, boot_d = rgb(44, 48, 66), rgb(20, 22, 32)
        glow = rgb(255, 62, 78)
        goggle_frame, goggle_metal = rgb(228, 48, 64), rgb(36, 40, 56)
        lens_a, lens_b = rgb(248, 62, 78), rgb(255, 194, 198)
        iris_c = rgb(255, 224, 228)
        gaunt, gaunt_hi = rgb(36, 40, 56), rgb(64, 72, 94)
        punch_ring, punch_core = rgb(252, 54, 72, 235), rgb(255, 206, 212, 235)
    elif skin_key == "vic_alpine":
        # Alpine winter mountain engineer
        skin, skin_hi, skin_sh = rgb(242, 198, 160), rgb(254, 222, 190), rgb(198, 148, 116)
        hair_br, hair_d, hair_hi = rgb(72, 46, 36), rgb(44, 28, 22), rgb(104, 72, 54)
        vest, vest_sh = rgb(58, 118, 92), rgb(36, 82, 64)  # Pine-green alpine parka
        shirt_y = rgb(196, 152, 68)
        strap, glove_l = rgb(212, 64, 52), rgb(84, 58, 44)  # Red rescue harness + warm leather mittens
        pauldron = rgb(238, 242, 250)  # Snowy fur shoulders
        pants, pants_sh = rgb(52, 68, 82), rgb(34, 46, 58)
        boot_br, boot_d = rgb(238, 242, 250), rgb(96, 68, 46)  # Fur-topped winter boots
        glow = rgb(138, 236, 255)
        goggle_frame, goggle_metal = rgb(212, 62, 50), rgb(72, 76, 86)
        lens_a, lens_b = rgb(148, 232, 246), rgb(228, 252, 255)
        iris_c = rgb(56, 152, 168)
        gaunt, gaunt_hi = rgb(146, 112, 58), rgb(198, 162, 92)  # Brass winter gear-gauntlet
        punch_ring, punch_core = rgb(148, 234, 255, 225), rgb(244, 252, 255, 235)
    else:  # vic_legendary — Steampunk Tactical Spec-Ops Engineer!
        skin, skin_hi, skin_sh = rgb(236, 192, 152), rgb(250, 214, 178), rgb(190, 144, 108)
        hair_br, hair_d, hair_hi = rgb(62, 40, 30), rgb(36, 22, 16), rgb(96, 66, 46)
        vest, vest_sh = rgb(56, 60, 56), rgb(34, 38, 36)  # Tactical graphite-olive combat rig
        shirt_y = rgb(88, 62, 42)  # Steampunk leather under-tunic
        strap, glove_l = rgb(206, 148, 56), rgb(38, 34, 32)  # Brass tactical straps & armored glove
        pauldron = rgb(186, 128, 48)  # Copper-brass steampunk pauldron
        pants, pants_sh = rgb(46, 52, 48), rgb(28, 32, 30)  # Tactical spec-ops trousers
        boot_br, boot_d = rgb(184, 128, 48), rgb(34, 32, 32)  # Brass-buckled tactical combat boots
        glow = rgb(92, 248, 186)  # Emerald-amber steam core!
        goggle_frame, goggle_metal = rgb(212, 156, 56), rgb(92, 66, 32)  # Twin brass steampunk goggles!
        lens_a, lens_b = rgb(248, 196, 68), rgb(255, 242, 164)  # Glowing amber steampunk optics!
        iris_c = rgb(72, 224, 168)
        gaunt, gaunt_hi = rgb(176, 118, 44), rgb(236, 184, 86)  # Brass steam-cannon gauntlet!
        punch_ring, punch_core = rgb(246, 192, 74, 230), rgb(244, 252, 248, 235)

    # Death pose
    if pose == "death":
        _poly(c, [(12, 52), (36, 50), (40, 57), (14, 58)], vest_sh)
        _draw_stylized_head(c, 34, 44, skin, skin_sh, skin_hi)
        c.circle(40, 49, 4, goggle_frame)
        c.circle(40, 49, 2, lens_a)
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
        else (2 if pose in ("run", "crouch") else (3 if pose == "melee" and idx in (1, 2) else (-2 if pose == "hurt" else 0)))
    )
    cx = 26 + lean
    hip_y = 42 + bob

    # ---- Back gear: Corrupted cyber backpack / Legendary steampunk steam pack ----
    if skin_key == "vic_corrupted":
        # Compact dark Mourgarth cyber backpack w/ twin exhaust vents (emits light smoke in-game!)
        c.rect(cx - 10, 28 + bob, 6, 11, rgb(28, 32, 46))
        c.rect(cx - 10, 27 + bob, 2, 3, rgb(64, 70, 92))  # Exhaust nozzle
        c.px(cx - 8, 33 + bob, rgb(255, 58, 74))  # Red core LED
    elif skin_key == "vic_legendary":
        # Brass-and-copper steampunk pressure boiler backpack w/ twin exhaust chimneys!
        c.rect(cx - 11, 27 + bob, 7, 13, rgb(92, 64, 38))
        c.rect(cx - 10, 28 + bob, 5, 11, rgb(176, 118, 48))
        c.rect(cx - 10, 24 + bob, 2, 4, rgb(224, 174, 78))  # Brass steam chimney!
        c.rect(cx - 7, 25 + bob, 2, 3, rgb(196, 146, 62))
        c.px(cx - 8, 33 + bob, glow)  # Pressure gauge dial!

    # ---- Legs & boots ----
    def leg_detail(cv, bkx, bky, bx, by, fkx, fky, fx, fy):
        if skin_key == "vic_school":
            # Flared olive cargo pants cuffs (exact photo match — no red knee pads!)
            cv.rect(fx - 2, fy - 4, 5, 3, pants)
            cv.rect(bx - 2, by - 4, 4, 3, pants_sh)
            cv.px(fkx - 1, fky + 1, pants_sh)
        elif skin_key == "vic_alpine":
            # Snowy white fur cuff rings on winter boots
            cv.rect(fx - 2, fy - 3, 5, 2, rgb(242, 246, 252))
            cv.rect(bx - 2, by - 3, 5, 2, rgb(242, 246, 252))
        else:
            # Tactical / burgundy / corrupted knee pads
            cv.rect(fkx - 2, fky - 2, 5, 4, strap)
            cv.rect(fkx - 1, fky - 1, 3, 3, pauldron)
            cv.rect(bkx - 2, bky - 2, 4, 3, strap)
            cv.rect(bkx - 1, bky - 1, 2, 2, pauldron)

    _draw_tall_legs_and_boots(c, cx, hip_y, pants, pants_sh, boot_d, boot_br, glow, pose, idx, leg_detail)

    # ---- Back arm ----
    sw = int(math.sin(idx * math.tau / 6.0) * 7) if pose == "sprint" else (int(math.sin(idx * 0.8) * 4) if pose == "run" else 0)
    _limb(c, cx - 4, 30 + bob, cx - 9 + sw, 38 + bob, shirt_y, 2)
    if skin_key == "vic_school":
        # Dark cuff + bare hand (matching photo!)
        c.px(cx - 8 + sw, 36 + bob, rgb(32, 32, 38))
        c.rect(cx - 11 + sw, 37 + bob, 4, 4, skin)
    else:
        c.rect(cx - 12 + sw, 37 + bob, 5, 5, glove_l)

    # ---- Torso / Vest / Armor ----
    if skin_key == "vic_school":
        # Khaki-olive zipped vest w/ front pocket over yellow long-sleeve shirt + brown belt (exact photo match!)
        _poly(c, [(cx - 4, 28 + bob), (cx + 4, 28 + bob), (cx + 4, 40 + bob), (cx - 4, 40 + bob)], vest)
        c.rect(cx - 4, 28 + bob, 2, 12, vest_sh)
        c.line(cx + 1, 29 + bob, cx + 1, 39 + bob, vest_sh)  # Zipper line
        c.rect(cx + 1, 35 + bob, 3, 3, vest_sh)  # Vest pocket
        c.rect(cx - 4, 39 + bob, 8, 1, shirt_y)  # Yellow hem peeking
        c.rect(cx - 4, 40 + bob, 8, 2, strap)    # Brown belt
    elif skin_key == "vic_alpine":
        # Pine-green fur-trimmed winter parka + red alpine rescue harness!
        _poly(c, [(cx - 5, 27 + bob), (cx + 5, 27 + bob), (cx + 5, 42 + bob), (cx - 5, 42 + bob)], vest)
        c.rect(cx - 5, 28 + bob, 2, 13, vest_sh)
        c.rect(cx - 5, 26 + bob, 10, 3, rgb(242, 246, 252))  # White fur collar
        c.rect(cx - 5, 40 + bob, 10, 2, rgb(236, 240, 248))  # White fur hem
        c.line(cx - 2, 29 + bob, cx - 2, 39 + bob, strap)
        c.line(cx + 3, 29 + bob, cx + 3, 39 + bob, strap)
        c.rect(cx - 4, 35 + bob, 9, 2, strap)
        c.rect(cx, 35 + bob, 2, 2, glow)
    elif skin_key == "vic_legendary":
        # Tactical Spec-Ops steampunk combat vest w/ brass pipes, copper pauldron & glowing steam gauge!
        _poly(c, [(cx - 5, 28 + bob), (cx + 5, 28 + bob), (cx + 5, 41 + bob), (cx - 5, 41 + bob)], vest)
        c.rect(cx - 5, 28 + bob, 2, 13, vest_sh)
        c.rect(cx - 6, 27 + bob, 5, 4, pauldron)  # Copper-brass armored shoulder
        c.line(cx - 3, 29 + bob, cx + 4, 36 + bob, strap)  # Brass cross-bandolier
        c.rect(cx - 4, 35 + bob, 9, 2, strap)
        c.rect(cx - 1, 31 + bob, 4, 4, rgb(212, 156, 56))  # Chest brass pressure gauge
        c.rect(cx, 32 + bob, 2, 2, glow)
    else:
        # Burgundy Vic / Corrupted Vic utility vest + shoulder pauldron + chest harness
        _poly(c, [(cx - 5, 28 + bob), (cx + 5, 28 + bob), (cx + 4, 41 + bob), (cx - 4, 41 + bob)], vest)
        c.rect(cx - 1, 28 + bob, 3, 12, shirt_y)
        c.rect(cx - 5, 28 + bob, 2, 13, vest_sh)
        c.rect(cx - 6, 27 + bob, 5, 4, pauldron)
        c.line(cx - 3, 28 + bob, cx - 3, 36 + bob, strap)
        c.line(cx - 2, 28 + bob, cx - 2, 36 + bob, strap)
        c.line(cx + 3, 28 + bob, cx + 3, 36 + bob, strap)
        c.rect(cx - 4, 35 + bob, 9, 2, strap)
        c.rect(cx, 35 + bob, 2, 2, rgb(186, 192, 198) if skin_key != "vic_corrupted" else glow)

    # ---- Neck & Head ----
    hx, hy = cx - (4 if pose == "sprint" else 6), 13 + bob + (1 if pose == "sprint" else 0)
    c.rect(cx - 1, 25 + bob, 3, 4, skin_sh)
    _draw_stylized_head(c, hx, hy, skin, skin_sh, skin_hi)

    # ---- Hair & Headgear ----
    if skin_key == "vic_school":
        # Rounded segmented brown hair + iconic twin top tufts/bun sticks from reference photo!
        _poly(
            c,
            [
                (hx - 1, hy + 4),
                (hx - 2, hy - 2),
                (hx + 1, hy - 6),
                (hx + 11, hy - 6),
                (hx + 14, hy - 1),
                (hx + 13, hy + 3),
                (hx + 7, hy + 2),
                (hx + 1, hy + 2),
            ],
            hair_br,
        )
        # Signature top hair tufts / sticks protruding at top!
        _limb(c, hx + 4, hy - 5, hx + 2, hy - 10, hair_d, 2)
        _limb(c, hx + 8, hy - 5, hx + 9, hy - 9, hair_br, 2)
        c.line(hx + 3, hy - 5, hx + 6, hy - 1, hair_hi)
        c.line(hx + 8, hy - 5, hx + 11, hy - 1, hair_hi)
    elif skin_key == "vic_alpine":
        # Warm fur-trimmed alpine ushanka / winter cap!
        _poly(c, [(hx - 2, hy + 3), (hx - 1, hy - 5), (hx + 11, hy - 5), (hx + 13, hy + 2)], vest)
        c.rect(hx - 2, hy, 15, 3, rgb(242, 246, 252))  # Snowy fur front brim
        c.rect(hx - 2, hy + 2, 3, 5, rgb(236, 240, 248))  # Cozy fur earflap!
    elif skin_key == "vic_legendary":
        # Tactical Spec-Ops graphite helmet/beret with brass rim & side comm antenna!
        _poly(c, [(hx - 2, hy + 3), (hx - 2, hy - 4), (hx + 3, hy - 7), (hx + 12, hy - 6), (hx + 14, hy + 1), (hx + 12, hy + 3)], rgb(46, 50, 48))
        c.line(hx - 1, hy - 1, hx + 13, hy - 1, strap)  # Brass tactical rim
        c.line(hx - 1, hy - 3, hx - 3, hy - 9, rgb(212, 162, 64))  # Mini brass comm antenna!
        c.px(hx - 3, hy - 9, glow)
    else:
        # Classic spiky dark-brown / corrupted black hair tufts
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

    # ---- Goggles / Square Glasses ----
    scan = (pose == "idle" and idx == 3) or (pose == "melee" and idx in (1, 2)) or pose == "skill"
    glass = lens_b if scan else lens_a
    if skin_key == "vic_school":
        # Iconic square dark-green glasses with clear lenses (exact match to photo!)
        c.line(hx, hy + 5, hx + 14, hy + 5, goggle_frame)  # Bold top brow bar
        for lx in (hx + 3, hx + 10):
            c.rect(lx, hy + 5, 5, 5, goggle_frame)
            c.rect(lx + 1, hy + 6, 3, 3, glass)
            c.rect(lx + 2, hy + 7, 2, 2, iris_c)
            c.px(lx + 3, hy + 8, OUTLINE)
            c.px(lx + 1, hy + 6, rgb(255, 255, 255))
    else:
        # Round goggles (Burgundy / Corrupted / Alpine / Legendary Brass Steampunk!)
        c.rect(hx - 1, hy + 6, 3, 2, goggle_frame)
        c.rect(hx + 7, hy + 6, 3, 2, goggle_frame)
        c.line(hx + 2, hy + 4, hx + 14, hy + 4, goggle_frame)
        for lx in (hx + 5, hx + 12):
            c.circle(lx, hy + 7, 3, goggle_metal)
            c.px(lx, hy + 4, goggle_frame)
            c.px(lx - 1, hy + 4, goggle_frame)
            c.px(lx + 1, hy + 4, goggle_frame)
            c.circle(lx, hy + 7, 2, glass)
            c.rect(lx, hy + 6, 2, 2, iris_c)
            c.px(lx + 1, hy + 7, OUTLINE if skin_key != "vic_corrupted" else rgb(255, 232, 236))
            c.px(lx - 1, hy + 6, rgb(255, 255, 255))

    # Friendly smile
    c.line(hx + 7, hy + 11, hx + 10, hy + 10, rgb(118, 62, 52) if skin_key != "vic_corrupted" else rgb(72, 78, 94))

    # ---- Front arm & Mechanical Gauntlet / Steampunk Steam-Cannon Gauntlet ----
    if pose == "melee":
        reach = 12 if idx in (1, 2) else 5
        _limb(c, cx + 3, 30 + bob, cx + 3 + reach, 30 + bob, shirt_y, 2)
        gx, gy = cx + 2 + reach, 26 + bob
        _poly(c, [(gx, gy), (gx + 9, gy - 1), (gx + 11, gy + 3), (gx + 10, gy + 8), (gx + 1, gy + 8)], gaunt)
        c.rect(gx + 1, gy + 1, 7, 2, gaunt_hi)
        c.rect(gx + 3, gy + 3, 3, 3, glow)
        if skin_key == "vic_school":
            # Yellow glowing fingertips on School Vic's chunky gauntlet!
            c.px(gx + 10, gy + 1, glow)
            c.px(gx + 10, gy + 4, glow)
            c.px(gx + 9, gy + 7, glow)
        if idx in (1, 2):
            c.circle(gx + 11, gy + 4, 5, punch_ring, fill=False)
            c.circle(gx + 11, gy + 4, 3, punch_core)
    elif pose == "skill":
        # Aiming forearm gauntlet cannon forward for fireball shot!
        recoil = -2 if idx == 1 else 0
        _limb(c, cx + 3, 30 + bob, cx + 10 + recoil, 30 + bob, shirt_y, 2)
        gx, gy = cx + 9 + recoil, 26 + bob
        _poly(c, [(gx, gy), (gx + 9, gy), (gx + 11, gy + 4), (gx + 9, gy + 8), (gx + 1, gy + 8)], gaunt)
        c.rect(gx + 1, gy + 1, 7, 2, gaunt_hi)
        c.rect(gx + 3, gy + 3, 3, 3, glow)
        if skin_key == "vic_legendary":
            # Extended brass steampunk barrel nozzle!
            c.rect(gx + 10, gy + 2, 4, 4, rgb(216, 166, 68))
        if idx in (1, 2):
            c.circle(gx + 12, gy + 4, 4, punch_ring)
            c.circle(gx + 12, gy + 4, 2, punch_core)
    else:
        _limb(c, cx + 3, 30 + bob, cx + 6 - sw, 34 + bob, shirt_y, 2)
        gx, gy = cx + 4 - sw, 32 + bob
        _poly(c, [(gx, gy), (gx + 7, gy), (gx + 8, gy + 8), (gx + 1, gy + 9)], gaunt)
        c.rect(gx + 1, gy + 1, 5, 2, gaunt_hi)
        if skin_key == "vic_school":
            c.rect(gx + 3, gy + 4, 3, 3, glow)  # Yellow hex gem on glove back!
            c.px(gx + 7, gy + 2, glow)
            c.px(gx + 7, gy + 6, glow)
        else:
            c.px(gx + 3, gy + 4, glow)
            c.px(gx + 5, gy + 4, glow)
            c.rect(gx + 3, gy + 6, 3, 2, glow)

    c.outline(OUTLINE)
    return c


def build_all_vic_skins() -> None:
    for sk in ("vic_burgundy", "vic_school", "vic_corrupted", "vic_alpine", "vic_legendary"):
        _pack_all_poses(lambda p, i, _sk=sk: _draw_vic_skin(_sk, p, i), sk)
    print("[OK] Generated all 5 Vic skins (50 strips)!")


def _save_preview_sheet(out_path: Path) -> None:
    import pygame

    pygame.init()
    keys = ("vic_burgundy", "vic_school", "vic_corrupted", "vic_alpine", "vic_legendary")
    scale = 3
    fw, fh = 56 * scale, 64 * scale
    cols = len(keys)
    rows = 3  # idle, run (frame 2), skill (frame 1)
    sheet = pygame.Surface((cols * fw + 20, rows * fh + 60), pygame.SRCALPHA)
    sheet.fill((18, 20, 32, 255))
    font = pygame.font.SysFont("arial", 16, bold=True)
    for ci, sk in enumerate(keys):
        lbl = font.render(sk, True, (242, 224, 134))
        sheet.blit(lbl, (10 + ci * fw + 8, 8))
        for ri, (pose, frame_i) in enumerate((("idle", 0), ("run", 2), ("skill", 1))):
            img = pygame.image.load(str(SKINS_DIR / f"{sk}_{pose}.png"))
            sub = img.subsurface(pygame.Rect(frame_i * 56, 0, 56, 64))
            big = pygame.transform.scale(sub, (fw, fh))
            sheet.blit(big, (10 + ci * fw, 36 + ri * fh))
    pygame.image.save(sheet, str(out_path))
    pygame.quit()


if __name__ == "__main__":
    build_all_vic_skins()
    _save_preview_sheet(Path(r"C:\Users\Ivan\.gemini\antigravity\brain\90bc0669-d9cc-4d40-ac31-9c5aa3523868\v0294_vic_skins_preview.png"))
