"""Generates all 5 custom 16-bit pixel-art skin spritesheets for Art (base + _sword, all 10 animations each).

Saves into `assets/sprites/skins/art_<skin>[_sword]_<pose>.png`:
  1. art_blue      — Blue Art (all red replaced with Phil's royal blue)
  2. art_school    — School Art (from user reference: brown spiky hair, crimson quilted vest, grey tee, navy/red backpack, sage jeans, grey sneakers + swaying cloth/strap on run)
  3. art_corrupted — Corrupted Mourgarth-style Art (ashen skin, glowing cyan eyes, jet-black hair w/ glitch-cyan streak, dark obsidian tech armor & cyan circuits)
  4. art_alpine    — Alpine Art (fur-trimmed winter parka, fluttering scarf, forehead snow goggles, winter boots, frost-silver sword)
  5. art_legendary — Legendary Art (golden retro-cyber paladin knight armor, winged pauldrons, visor crown, royal cape, radiant golden sword)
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


def _pack_all_poses(draw_fn, prefix: str) -> None:
    SKINS_DIR.mkdir(parents=True, exist_ok=True)
    for suffix, sw in (("", False), ("_sword", True)):
        pack_strip([draw_fn("idle", i, sw) for i in range(6)], SKINS_DIR / f"{prefix}{suffix}_idle.png")
        pack_strip([draw_fn("run", i, sw) for i in range(8)], SKINS_DIR / f"{prefix}{suffix}_run.png")
        pack_strip([draw_fn("sprint", i, sw) for i in range(6)], SKINS_DIR / f"{prefix}{suffix}_sprint.png")
        pack_strip([draw_fn("crouch", 0, sw), draw_fn("crouch", 1, sw)], SKINS_DIR / f"{prefix}{suffix}_crouch.png")
        pack_strip([draw_fn("jump", 0, sw), draw_fn("jump", 1, sw)], SKINS_DIR / f"{prefix}{suffix}_jump.png")
        pack_strip([draw_fn("fall", 0, sw), draw_fn("fall", 1, sw)], SKINS_DIR / f"{prefix}{suffix}_fall.png")
        pack_strip([draw_fn("melee", i, sw) for i in range(5)], SKINS_DIR / f"{prefix}{suffix}_melee.png")
        pack_strip([draw_fn("skill", i, sw) for i in range(4)], SKINS_DIR / f"{prefix}{suffix}_skill.png")
        pack_strip([draw_fn("hurt", 0, sw), draw_fn("hurt", 1, sw)], SKINS_DIR / f"{prefix}{suffix}_hurt.png")
        pack_strip([draw_fn("death", 0, sw)], SKINS_DIR / f"{prefix}{suffix}_death.png")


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
        else (
            2
            if pose in ("run", "crouch")
            else (3 if pose == "melee" and idx in (1, 2) else (-2 if pose == "hurt" else 0))
        )
    )
    return bob, lean


def _draw_art_skin(skin_key: str, pose: str, idx: int, has_sword: bool = False) -> Canvas:
    c = Canvas(56, 64)

    # ---- Per-skin palettes ----
    if skin_key == "art_blue":
        skin, skin_hi, skin_sh = rgb(236, 192, 150), rgb(250, 214, 178), rgb(194, 144, 108)
        hair_br, hair_d = rgb(86, 56, 44), rgb(56, 36, 28)
        streak, streak_hi = rgb(78, 154, 242), rgb(164, 224, 255)
        vest, vest_d = rgb(44, 104, 206), rgb(26, 64, 138)
        armor, armor_hi = rgb(84, 96, 114), rgb(124, 140, 164)
        blade, blade_d = rgb(198, 218, 244), rgb(112, 144, 186)
        pants, pants_sh = rgb(122, 148, 168), rgb(86, 110, 132)
        boot_br, boot_d = rgb(118, 92, 62), rgb(78, 58, 38)
        glow = rgb(86, 178, 255)
        glove = rgb(38, 42, 56)
        eye_h = rgb(72, 108, 78)
        slash_a, slash_b = rgb(78, 168, 255, 235), rgb(194, 238, 255, 225)
        sh_a, sh_b, sh_c = rgb(44, 122, 228, 195), rgb(104, 194, 255, 220), rgb(216, 244, 255, 240)
    elif skin_key == "art_school":
        skin, skin_hi, skin_sh = rgb(238, 196, 154), rgb(252, 218, 182), rgb(196, 148, 112)
        hair_br, hair_d = rgb(88, 58, 42), rgb(54, 34, 24)
        streak, streak_hi = hair_br, rgb(112, 74, 54)  # Pure brown spiky hair (no red streak!)
        vest, vest_d = rgb(162, 30, 46), rgb(112, 18, 32)
        armor, armor_hi = rgb(156, 162, 168), rgb(190, 196, 202)  # Grey t-shirt underneath
        blade, blade_d = rgb(198, 208, 218), rgb(124, 134, 148)
        pants, pants_sh = rgb(126, 152, 146), rgb(92, 116, 112)  # Sage-grey flared jeans
        boot_br, boot_d = rgb(138, 142, 148), rgb(92, 92, 98)    # Grey high-top sneakers
        glow = rgb(72, 116, 114)
        glove = rgb(42, 54, 58)  # Fingerless dark teal-grey gloves
        eye_h = rgb(78, 114, 62)
        slash_a, slash_b = rgb(232, 74, 62, 230), rgb(255, 216, 146, 215)
        sh_a, sh_b, sh_c = rgb(218, 44, 52, 195), rgb(255, 128, 78, 220), rgb(255, 230, 170, 240)
    elif skin_key == "art_corrupted":
        skin, skin_hi, skin_sh = rgb(188, 198, 210), rgb(216, 226, 236), rgb(134, 146, 164)
        hair_br, hair_d = rgb(28, 30, 42), rgb(14, 16, 24)
        streak, streak_hi = rgb(52, 232, 242), rgb(196, 255, 255)
        vest, vest_d = rgb(26, 30, 46), rgb(14, 18, 30)
        armor, armor_hi = rgb(42, 48, 68), rgb(76, 90, 118)
        blade, blade_d = rgb(76, 238, 246), rgb(34, 62, 86)
        pants, pants_sh = rgb(36, 42, 58), rgb(22, 26, 38)
        boot_br, boot_d = rgb(48, 56, 76), rgb(24, 28, 42)
        glow = rgb(76, 248, 255)
        glove = rgb(20, 22, 34)
        eye_h = rgb(86, 252, 255)  # Glowing Mourgarth cyan eyes!
        slash_a, slash_b = rgb(62, 244, 252, 240), rgb(214, 255, 255, 230)
        sh_a, sh_b, sh_c = rgb(32, 186, 206, 205), rgb(96, 248, 255, 228), rgb(224, 255, 255, 245)
    elif skin_key == "art_alpine":
        skin, skin_hi, skin_sh = rgb(238, 194, 154), rgb(252, 218, 182), rgb(196, 146, 112)
        hair_br, hair_d = rgb(86, 56, 44), rgb(56, 36, 28)
        streak, streak_hi = rgb(218, 62, 56), rgb(255, 138, 96)
        vest, vest_d = rgb(48, 74, 108), rgb(32, 50, 76)         # Cozy alpine winter parka
        armor, armor_hi = rgb(168, 46, 54), rgb(218, 84, 78)     # Crimson parka chest panel
        blade, blade_d = rgb(202, 238, 255), rgb(104, 162, 198)  # Frost-forged alpine blade
        pants, pants_sh = rgb(66, 78, 96), rgb(44, 54, 68)       # Warm winter trousers
        boot_br, boot_d = rgb(124, 88, 56), rgb(78, 54, 34)      # Fur-lined snow boots
        glow = rgb(138, 228, 255)
        glove = rgb(44, 52, 68)
        eye_h = rgb(72, 108, 78)
        slash_a, slash_b = rgb(134, 224, 255, 235), rgb(236, 250, 255, 230)
        sh_a, sh_b, sh_c = rgb(88, 186, 238, 195), rgb(168, 232, 255, 225), rgb(242, 252, 255, 245)
    else:  # art_legendary — Golden retro-cyber paladin knight!
        skin, skin_hi, skin_sh = rgb(240, 198, 156), rgb(254, 222, 186), rgb(198, 148, 112)
        hair_br, hair_d = rgb(94, 60, 42), rgb(58, 36, 24)
        streak, streak_hi = rgb(255, 214, 74), rgb(255, 250, 196)
        vest, vest_d = rgb(228, 174, 48), rgb(156, 104, 20)      # Radiant golden plate armor
        armor, armor_hi = rgb(248, 212, 92), rgb(255, 246, 186)  # Gleaming gold breastplate
        blade, blade_d = rgb(255, 224, 96), rgb(196, 134, 32)    # Golden cyber-paladin greatsword
        pants, pants_sh = rgb(196, 146, 44), rgb(134, 92, 22)    # Golden cyber greaves
        boot_br, boot_d = rgb(244, 196, 68), rgb(162, 112, 24)   # Gilded winged knight boots
        glow = rgb(104, 252, 246)
        glove = rgb(168, 116, 28)
        eye_h = rgb(82, 232, 226)
        slash_a, slash_b = rgb(255, 206, 64, 240), rgb(255, 250, 206, 235)
        sh_a, sh_b, sh_c = rgb(238, 182, 42, 205), rgb(255, 232, 118, 228), rgb(255, 252, 224, 248)

    if pose == "death":
        _poly(c, [(12, 52), (36, 50), (40, 57), (14, 58)], vest_d)
        _draw_stylized_head(c, 34, 44, skin, skin_sh, skin_hi)
        c.rect(36, 42, 9, 4, hair_br)
        c.rect(38, 41, 4, 3, streak)
        c.outline(OUTLINE)
        return c

    bob, lean = _pose_bob_lean(pose, idx)
    cx = 26 + lean
    hip_y = 42 + bob
    sway = int(round(math.sin(idx * 1.1) * 3)) if pose in ("run", "sprint") else 0

    # ---- Back accessories (drawn BEHIND body!) ----
    if skin_key == "art_legendary":
        # Flowing royal crimson & gold paladin cape fluttering behind Art!
        cape_fl = (5 + abs(sway)) if pose in ("run", "sprint", "jump", "fall") else 1
        _poly(
            c,
            [(cx - 5, 29 + bob), (cx - 10 - cape_fl, 44 + bob), (cx - 7 - cape_fl, 51 + bob), (cx - 1, 43 + bob)],
            rgb(168, 26, 42),
        )
        c.line(cx - 10 - cape_fl, 44 + bob, cx - 7 - cape_fl, 51 + bob, rgb(255, 218, 86))
    elif skin_key == "art_alpine":
        # Fluttering alpine crimson-gold scarf tail trailing behind neck!
        sc_fl = (5 + abs(sway)) if pose in ("run", "sprint", "jump") else 1
        _poly(
            c,
            [(cx - 4, 27 + bob), (cx - 10 - sc_fl, 31 + bob + sway // 2), (cx - 11 - sc_fl, 35 + bob + sway // 2), (cx - 4, 31 + bob)],
            rgb(198, 46, 54),
        )
        c.line(cx - 9 - sc_fl, 33 + bob + sway // 2, cx - 6, 30 + bob, rgb(248, 212, 92))
    elif skin_key == "art_school":
        # Navy-blue & dark-red school backpack from the reference photo (+ swaying strap tail on run!)
        _poly(
            c,
            [(cx - 10, 27 + bob), (cx - 4, 26 + bob), (cx - 4, 41 + bob), (cx - 11, 39 + bob)],
            rgb(34, 48, 86),
        )
        # Bottom dark-red backpack pocket
        c.rect(cx - 10, 35 + bob, 6, 5, rgb(124, 28, 42))
        c.line(cx - 9, 28 + bob, cx - 9, 34 + bob, rgb(62, 84, 134))
        # Subtle dangling strap / cloth ribbon that sways when running!
        if pose in ("run", "sprint"):
            c.line(cx - 9, 40 + bob, cx - 12 - abs(sway), 44 + bob + (sway // 2), rgb(34, 48, 86))
            c.px(cx - 12 - abs(sway), 44 + bob + (sway // 2), rgb(162, 30, 46))

    # Sword behind shoulder when unlocked and not swinging
    if has_sword and pose != "melee":
        if pose == "sprint":
            _limb(c, cx - 21, 18 + bob, cx - 2, 29 + bob, blade, 2)
            _limb(c, cx - 18, 22 + bob, cx - 2, 32 + bob, blade_d, 2)
        else:
            _limb(c, cx - 16, 13 + bob, cx - 1, 28 + bob, blade, 2)
            _limb(c, cx - 13, 18 + bob, cx - 1, 31 + bob, blade_d, 2)
        c.rect(cx - 2, 26 + bob, 4, 5, glove)

    def boot_details(c_, bkx, bky, bx, by, fkx, fky, fx, fy):
        if skin_key == "art_school":
            # Grey high-top sneaker cuffs & laces (no sci-fi wings!)
            c_.line(bx - 2, by - 4, bx + 2, by - 4, rgb(186, 190, 196))
            c_.line(fx - 2, fy - 4, fx + 2, fy - 4, rgb(186, 190, 196))
            c_.line(bx - 3, by + 3, bx + 5, by + 3, rgb(42, 42, 48))
            c_.line(fx - 3, fy + 3, fx + 5, fy + 3, rgb(42, 42, 48))
            c_.px(bx + 2, by, rgb(76, 46, 38))
            c_.px(fx + 2, fy, rgb(76, 46, 38))
        elif skin_key == "art_alpine":
            # Snowy white fur cuff trim on winter boots!
            c_.rect(bx - 3, by - 5, 6, 2, rgb(236, 244, 252))
            c_.rect(fx - 3, fy - 5, 6, 2, rgb(236, 244, 252))
            c_.px(bx + 1, by, rgb(138, 228, 255))
            c_.px(fx + 1, fy, rgb(138, 228, 255))
        elif skin_key == "art_legendary":
            # Radiant golden plasma knight boot wings!
            c_.line(bx - 3, by - 2, bx - 7, by - 6, rgb(255, 242, 162))
            c_.line(fx - 3, fy - 2, fx - 7, fy - 6, rgb(255, 242, 162))
            c_.line(bx - 3, by - 1, bx - 6, by - 3, glow)
            c_.line(fx - 3, fy - 1, fx - 6, fy - 3, glow)
        else:
            wing_c = rgb(76, 244, 252) if skin_key == "art_corrupted" else rgb(198, 208, 218)
            c_.line(bx - 3, by - 2, bx - 6, by - 5, wing_c)
            c_.line(fx - 3, fy - 2, fx - 6, fy - 5, wing_c)
            c_.circle(bx + 1, by - 1, 2, rgb(32, 34, 46))
            c_.px(bx + 1, by - 1, glow)
            c_.circle(fx + 1, fy - 1, 2, rgb(32, 34, 46))
            c_.px(fx + 1, fy - 1, glow)

    _draw_tall_legs_and_boots(c, cx, hip_y, pants, pants_sh, boot_d, boot_br, glow, pose, idx, boot_details)

    # Back arm
    sw = int(math.sin(idx * math.tau / 6.0) * 7) if pose == "sprint" else (int(math.sin(idx * 0.8) * 4) if pose == "run" else 0)
    arm_sh = vest_d if skin_key in ("art_alpine", "art_legendary", "art_corrupted") else skin_sh
    if pose == "melee":
        _limb(c, cx - 4, 30 + bob, cx - 10, 36 + bob, arm_sh, 2)
        c.rect(cx - 12, 35 + bob, 4, 4, glove)
    else:
        _limb(c, cx - 4, 30 + bob, cx - 8 + sw, 38 + bob, arm_sh, 2)
        c.rect(cx - 9 + sw, 37 + bob, 4, 4, glove)
        if skin_key == "art_school":
            c.px(cx - 7 + sw, 38 + bob, skin)  # Fingerless glove knuckle!
        else:
            c.px(cx - 8 + sw, 38 + bob, glow)

    # ---- Torso / Outfit ----
    _poly(c, [(cx - 5, 28 + bob), (cx + 5, 28 + bob), (cx + 4, 42 + bob), (cx - 4, 42 + bob)], vest)
    if skin_key == "art_school":
        # Grey short-sleeve tee + dark teal cuff on shoulder, quilted crimson vest lines, navy backpack strap!
        c.rect(cx - 6, 28 + bob, 3, 4, armor)
        c.rect(cx + 4, 28 + bob, 3, 4, armor)
        c.line(cx - 6, 31 + bob, cx - 4, 31 + bob, rgb(58, 92, 96))
        c.line(cx + 4, 31 + bob, cx + 6, 31 + bob, rgb(58, 92, 96))
        # Quilted vest seams + grey inner collar triangle
        c.line(cx - 4, 32 + bob, cx + 4, 32 + bob, vest_d)
        c.line(cx - 4, 36 + bob, cx + 4, 36 + bob, vest_d)
        c.line(cx + 1, 29 + bob, cx + 1, 40 + bob, vest_d)
        c.rect(cx - 1, 28 + bob, 3, 2, armor)
        # Navy backpack shoulder straps across front!
        c.line(cx - 3, 28 + bob, cx - 3, 39 + bob, rgb(34, 48, 86))
        c.line(cx + 3, 28 + bob, cx + 3, 38 + bob, rgb(34, 48, 86))
        # Subtle swaying light-grey shirt hem peeking at waist
        hem_dx = sway // 2
        c.rect(cx - 4 + hem_dx, 41 + bob, 8, 2, rgb(206, 208, 212))
    elif skin_key == "art_corrupted":
        # Dark Mourgarth obsidian tunic with glowing electric-cyan circuit ribs!
        _poly(c, [(cx - 4, 29 + bob), (cx + 4, 29 + bob), (cx + 3, 39 + bob), (cx - 2, 39 + bob)], armor)
        c.line(cx - 3, 31 + bob, cx + 3, 31 + bob, glow)
        c.line(cx, 31 + bob, cx, 39 + bob, glow)
        c.rect(cx - 6, 27 + bob, 4, 3, rgb(38, 44, 62))
        c.rect(cx + 3, 27 + bob, 4, 3, rgb(38, 44, 62))
        c.px(cx - 5, 28 + bob, glow)
        c.px(cx + 5, 28 + bob, glow)
        c.rect(cx - 4, 40 + bob, 9, 2, rgb(16, 18, 28))
        c.rect(cx, 40 + bob, 3, 2, glow)
    elif skin_key == "art_alpine":
        # Alpine winter parka with crimson chest panel, plush snowy fur collar, and scarf wrap!
        _poly(c, [(cx - 4, 30 + bob), (cx + 4, 30 + bob), (cx + 3, 40 + bob), (cx - 3, 40 + bob)], armor)
        c.rect(cx - 6, 27 + bob, 13, 3, rgb(236, 244, 252))  # Snowy white fur collar!
        c.rect(cx - 4, 29 + bob, 9, 2, rgb(198, 46, 54))     # Red scarf wrap
        c.px(cx + 1, 29 + bob, rgb(248, 212, 92))            # Gold scarf accent
        c.rect(cx - 5, 40 + bob, 10, 2, rgb(236, 244, 252))  # White fur parka hem
    elif skin_key == "art_legendary":
        # Gleaming golden paladin breastplate with winged pauldrons & glowing turquoise cyber core!
        _poly(c, [(cx - 4, 29 + bob), (cx + 4, 29 + bob), (cx + 3, 39 + bob), (cx - 3, 39 + bob)], armor)
        c.line(cx - 3, 30 + bob, cx + 3, 30 + bob, armor_hi)
        # Radiant cyan cyber-paladin emblem in center of chest
        c.rect(cx - 1, 32 + bob, 3, 3, glow)
        c.px(cx, 33 + bob, rgb(255, 255, 255))
        # Winged golden pauldrons
        _poly(c, [(cx - 8, 26 + bob), (cx - 3, 27 + bob), (cx - 3, 31 + bob), (cx - 7, 30 + bob)], armor)
        _poly(c, [(cx + 3, 27 + bob), (cx + 8, 26 + bob), (cx + 7, 30 + bob), (cx + 3, 31 + bob)], armor)
        c.line(cx - 8, 26 + bob, cx - 4, 27 + bob, armor_hi)
        c.line(cx + 4, 27 + bob, cx + 8, 26 + bob, armor_hi)
        # Royal gold belt + glowing buckle
        c.rect(cx - 4, 40 + bob, 9, 2, rgb(148, 28, 42))
        c.rect(cx, 40 + bob, 3, 2, armor_hi)
    else:
        # art_blue (exact Art vest/armor geometry in royal blue!)
        _poly(c, [(cx - 4, 29 + bob), (cx + 4, 29 + bob), (cx + 3, 37 + bob), (cx - 2, 37 + bob)], armor)
        c.line(cx - 3, 30 + bob, cx + 3, 30 + bob, armor_hi)
        c.rect(cx - 6, 27 + bob, 4, 3, blade)
        c.rect(cx + 3, 27 + bob, 4, 3, blade)
        c.rect(cx - 4, 40 + bob, 9, 2, glove)
        c.rect(cx + 1, 40 + bob, 2, 2, blade_d)

    # ---- Neck, Head & Face ----
    hx, hy = cx - (4 if pose == "sprint" else 6), 13 + bob + (1 if pose == "sprint" else 0)
    c.rect(cx - 1, 25 + bob, 3, 4, skin_sh)
    _draw_stylized_head(c, hx, hy, skin, skin_sh, skin_hi)
    _draw_face(
        c,
        hx,
        hy,
        eye_h,
        hair_d,
        blink=(pose == "idle" and idx == 4),
        mouth_open=(pose == "melee" and idx in (1, 2)),
        brow_notch=(skin_key != "art_corrupted"),
    )
    if skin_key == "art_corrupted" and not (pose == "idle" and idx == 4):
        # Extra vivid glowing cyan Mourgarth eyes!
        c.rect(hx + 5, hy + 6, 3, 2, rgb(124, 255, 255))
        c.rect(hx + 10, hy + 6, 3, 2, rgb(124, 255, 255))

    # ---- Hair & Headgear ----
    _poly(
        c,
        [
            (hx - 2, hy + 5),
            (hx - 3, hy - 2),
            (hx + 1, hy - 7),
            (hx + 5, hy - 12),
            (hx + 8, hy - 6),
            (hx + 12, hy - 8),
            (hx + 13, hy - 2),
            (hx + 13, hy + 4),
            (hx + 9, hy + 2),
            (hx + 2, hy + 3),
        ],
        hair_br,
    )
    _poly(c, [(hx - 2, hy + 4), (hx - 2, hy - 2), (hx + 2, hy - 6), (hx + 2, hy + 2)], hair_d)

    if skin_key != "art_school":
        # Jagged lightning streak (blue / glitch-cyan / alpine red / golden paladin)
        _poly(c, [(hx + 3, hy + 1), (hx + 6, hy - 9), (hx + 8, hy - 3), (hx + 7, hy + 2)], streak)
        c.line(hx + 6, hy - 7, hx + 6, hy, streak_hi)

    if skin_key == "art_blue":
        c.rect(hx - 1, hy + 5, 4, 5, glove)
        c.rect(hx, hy + 6, 2, 3, glow)
        c.line(hx, hy + 5, hx - 3, hy - 2, blade)
        c.line(hx + 13, hy + 4, hx + 14, hy - 2, blade)
    elif skin_key == "art_corrupted":
        # Dark obsidian horned tech headset with glowing cyan side lenses!
        c.rect(hx - 1, hy + 5, 4, 5, rgb(18, 22, 34))
        c.rect(hx, hy + 6, 2, 3, glow)
        c.line(hx, hy + 5, hx - 4, hy - 4, rgb(64, 238, 248))
        c.line(hx + 13, hy + 4, hx + 15, hy - 4, rgb(64, 238, 248))
    elif skin_key == "art_alpine":
        # Frosted alpine snow goggles resting neatly across Art's forehead!
        c.line(hx - 1, hy + 2, hx + 13, hy + 2, rgb(42, 52, 68))
        c.rect(hx + 2, hy, 5, 4, rgb(198, 212, 226))
        c.rect(hx + 3, hy + 1, 3, 2, rgb(92, 218, 255))
        c.rect(hx + 8, hy, 5, 4, rgb(198, 212, 226))
        c.rect(hx + 9, hy + 1, 3, 2, rgb(92, 218, 255))
    elif skin_key == "art_legendary":
        # Golden retro-cyber paladin crown/diadem & glowing cyan ear fins!
        c.line(hx + 1, hy + 2, hx + 13, hy + 2, armor)
        _poly(c, [(hx + 5, hy + 2), (hx + 7, hy - 3), (hx + 9, hy + 2)], armor_hi)
        c.px(hx + 7, hy, glow)
        c.rect(hx - 1, hy + 5, 4, 5, armor)
        c.rect(hx, hy + 6, 2, 3, glow)
        c.line(hx, hy + 5, hx - 3, hy - 3, armor_hi)
        c.line(hx + 13, hy + 4, hx + 15, hy - 3, armor_hi)

    # ---- Front Arm, Melee Weapon & Shield ----
    arm_c = vest if skin_key in ("art_alpine", "art_legendary", "art_corrupted") else skin
    if pose == "melee":
        if has_sword:
            if idx == 0:
                _limb(c, cx + 3, 30 + bob, cx + 1, 22 + bob, arm_c, 2)
                _limb(c, cx + 1, 22 + bob, cx - 9, 5 + bob, blade, 2)
                _limb(c, cx + 4, 20 + bob, cx - 4, 4 + bob, blade_d, 2)
            elif idx in (1, 2):
                _limb(c, cx + 3, 30 + bob, cx + 11, 30 + bob, arm_c, 2)
                c.rect(cx + 10, 28 + bob, 4, 5, glove)
                c.px(cx + 12, 29 + bob, glow)
                c.rect(cx + 14, 26 + bob, 14, 3, blade)
                c.rect(cx + 14, 31 + bob, 14, 3, blade_d)
                c.rect(cx + 13, 27 + bob, 3, 6, glove)
                for a in range(-11, 12):
                    ax = cx + 23 + int(5 * math.cos(a * 0.13))
                    ay = 30 + bob + a
                    c.px(ax, ay, slash_a)
                    c.px(ax - 1, ay, slash_b)
            else:
                _limb(c, cx + 3, 30 + bob, cx + 9, 34 + bob, arm_c, 2)
                c.rect(cx + 8, 33 + bob, 4, 4, glove)
                _limb(c, cx + 11, 35 + bob, cx + 20, 42 + bob, blade, 2)
        else:
            reach = 11 if idx in (1, 2) else 5
            _limb(c, cx + 3, 30 + bob, cx + 3 + reach, 30 + bob, arm_c, 2)
            c.rect(cx + 2 + reach, 28 + bob, 5, 5, glove)
            c.rect(cx + 4 + reach, 29 + bob, 2, 3, glow)
            if idx in (1, 2):
                c.circle(cx + 8 + reach, 30 + bob, 4, slash_a)
                c.circle(cx + 8 + reach, 30 + bob, 2, slash_b)
    elif pose == "skill":
        _limb(c, cx + 3, 30 + bob, cx + 10, 30 + bob, arm_c, 2)
        c.rect(cx + 9, 28 + bob, 4, 4, glove)
        c.px(cx + 11, 29 + bob, glow)
        sx, sy = cx + 15, 16 + bob
        pulse = idx % 2
        _poly(c, [(sx, sy + 3), (sx + 4, sy), (sx + 7, sy + 6), (sx + 7, sy + 24), (sx + 4, sy + 30), (sx, sy + 27)], sh_a)
        _poly(c, [(sx + 1, sy + 5), (sx + 4, sy + 3), (sx + 5, sy + 25), (sx + 1, sy + 24)], sh_b)
        c.line(sx + 3, sy + 4 + pulse, sx + 3, sy + 25 - pulse, sh_c)
    else:
        _limb(c, cx + 3, 30 + bob, cx + 8 - sw, 37 + bob, arm_c, 2)
        c.rect(cx + 7 - sw, 36 + bob, 4, 4, glove)
        if skin_key == "art_school":
            c.px(cx + 8 - sw, 37 + bob, skin)
        else:
            c.rect(cx + 8 - sw, 36 + bob, 2, 2, glow)

    c.outline(OUTLINE)
    return c


def build_all_art_skins() -> None:
    for skin_key in ("art_blue", "art_school", "art_corrupted", "art_alpine", "art_legendary"):
        _pack_all_poses(lambda pose, idx, sw, sk=skin_key: _draw_art_skin(sk, pose, idx, sw), skin_key)
        print(f"Generated 20 sprite strips for {skin_key}!")


if __name__ == "__main__":
    build_all_art_skins()
