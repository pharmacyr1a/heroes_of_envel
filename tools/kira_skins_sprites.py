"""Generates all 5 custom 16-bit pixel-art skin spritesheets for Kira (all 10 animations each)
plus the unique Alpine Kira crossbow SFX (`assets/sfx/crossbow_alpine.wav`).

Saves into `assets/sprites/skins/kira_<skin>_<pose>.png`:
  1. kira_yellow    — Yellow Kira (all purple replaced with bright sunny yellow)
  2. kira_school    — School Kira (from user reference: black hair + purple swept bang + bouncing ponytail, purple star tank over white long-sleeves, ripped dark-indigo flared jeans, black/lime-striped sneakers)
  3. kira_corrupted — Corrupted Mourgarth-style Kira (ashen skin, glowing cyan eyes, jet-black hair w/ cyan streak, obsidian cyber suit & cyan circuits)
  4. kira_alpine    — Alpine Kira (fur-trimmed winter mountain parka, Nordic knit headband, fluttering scarf, snow boots, brass/wood alpine crossbows)
  5. kira_legendary — Legendary Kira (shadow forest assassin punk-rocker: spiky emerald/purple mohawk hair, studded leather jacket, tattered shadow-leaf cloak w/ pale feathers, combat boots, shadow blade-crossbows)
"""

from __future__ import annotations

import array
import math
import random
import sys
import wave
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
SFX_DIR = ROOT / "assets" / "sfx"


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


def _generate_alpine_crossbow_sfx() -> None:
    """Synthesizes a crisp, distinctive frosty-mountain hunting crossbow shot (`crossbow_alpine.wav`)."""
    SFX_DIR.mkdir(parents=True, exist_ok=True)
    sr = 22050
    dur = 0.24
    n = int(sr * dur)
    rng = random.Random(4042)
    samples = array.array("h")
    for i in range(n):
        t = i / sr
        # Crisp mechanical wood/brass latch snap (0..0.03s)
        snap_env = math.exp(-t * 95.0)
        snap = (math.sin(2.0 * math.pi * 1380.0 * t) * 0.55 + math.sin(2.0 * math.pi * 620.0 * t) * 0.45) * snap_env
        # Twangy alpine steel bowstring shimmer (0..0.14s, gentle pitch drop)
        twang_freq = 440.0 + 260.0 * math.exp(-t * 28.0)
        twang_env = math.exp(-t * 20.0)
        twang = (math.sin(2.0 * math.pi * twang_freq * t) + 0.35 * math.sin(2.0 * math.pi * twang_freq * 2.03 * t)) * twang_env * 0.52
        # Soft airy mountain whoosh / frosty puff tail (0.01..0.22s)
        puff_env = math.exp(-max(0.0, t - 0.01) * 16.0) * min(1.0, t / 0.012)
        puff = rng.uniform(-1.0, 1.0) * puff_env * 0.26
        # Subtle high alpine metallic chime ping
        chime = math.sin(2.0 * math.pi * 1960.0 * t) * math.exp(-t * 32.0) * 0.16
        val = (snap * 0.65 + twang + puff + chime) * 0.78
        val = max(-0.95, min(0.95, val))
        samples.append(int(val * 32767))
    out_path = SFX_DIR / "crossbow_alpine.wav"
    with wave.open(str(out_path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(samples.tobytes())


def _draw_kira_skin(skin_key: str, pose: str, idx: int) -> Canvas:
    c = Canvas(56, 64)

    # ---- Per-skin palettes ----
    if skin_key == "kira_yellow":
        skin, skin_hi, skin_sh = rgb(240, 196, 154), rgb(252, 218, 182), rgb(196, 146, 110)
        hair_d = rgb(34, 28, 36)
        hair_acc, hair_acc_hi = rgb(246, 204, 48), rgb(255, 242, 146)  # All purple -> vibrant sunny yellow!
        top, top_d = rgb(228, 182, 34), rgb(168, 126, 18)
        cloak = rgb(118, 92, 26)
        sleeve = rgb(242, 240, 228)
        pants, pants_sh = rgb(52, 46, 36), rgb(34, 28, 22)
        boot, boot_cuff = rgb(86, 70, 34), rgb(248, 214, 72)
        gem, gem_hi = rgb(62, 240, 134), rgb(196, 255, 218)
        eye_col = rgb(172, 84, 26)
        xbow, xbow_d = rgb(154, 132, 72), rgb(96, 78, 38)
        glove = rgb(44, 38, 28)
        slash_a, slash_b = rgb(250, 214, 62, 235), rgb(255, 248, 178, 225)
        muzzle_c = rgb(255, 238, 122, 235)
    elif skin_key == "kira_school":
        # Matched faithfully to user photo: dark hair + purple bang & bouncing ponytail,
        # purple star tank over white long-sleeves, ripped dark-indigo flared jeans, black/lime-striped sneakers!
        skin, skin_hi, skin_sh = rgb(242, 198, 156), rgb(254, 220, 184), rgb(198, 148, 110)
        hair_d = rgb(22, 20, 28)
        hair_acc, hair_acc_hi = rgb(146, 62, 184), rgb(194, 108, 232)
        top, top_d = rgb(112, 36, 136), rgb(74, 20, 96)
        cloak = rgb(24, 22, 34)  # Unused cloak (school look has no cape!)
        sleeve = rgb(228, 224, 232)  # Light grey/white long sleeves from photo
        pants, pants_sh = rgb(24, 24, 66), rgb(14, 14, 44)  # Deep dark-indigo flared jeans
        boot, boot_cuff = rgb(32, 34, 42), rgb(178, 196, 64)  # Black sneakers w/ yellow-lime stripes!
        gem, gem_hi = rgb(64, 14, 68), rgb(98, 24, 102)  # Dark burgundy-purple star on chest!
        eye_col = rgb(142, 72, 24)
        xbow, xbow_d = rgb(124, 114, 96), rgb(76, 68, 56)
        glove = skin  # Bare hands in school outfit (as on reference!)
        slash_a, slash_b = rgb(178, 92, 232, 230), rgb(240, 208, 255, 220)
        muzzle_c = rgb(214, 142, 255, 230)
    elif skin_key == "kira_corrupted":
        # Mourgarth-controlled dark-tech Kira
        skin, skin_hi, skin_sh = rgb(186, 194, 204), rgb(210, 220, 232), rgb(138, 148, 164)
        hair_d = rgb(16, 18, 28)
        hair_acc, hair_acc_hi = rgb(64, 236, 248), rgb(192, 255, 255)
        top, top_d = rgb(26, 30, 46), rgb(14, 16, 26)
        cloak = rgb(18, 22, 36)
        sleeve = rgb(36, 44, 62)
        pants, pants_sh = rgb(22, 26, 40), rgb(12, 14, 24)
        boot, boot_cuff = rgb(28, 34, 48), rgb(64, 238, 248)
        gem, gem_hi = rgb(72, 248, 255), rgb(224, 255, 255)
        eye_col = rgb(72, 248, 255)
        xbow, xbow_d = rgb(52, 62, 82), rgb(26, 32, 46)
        glove = rgb(18, 22, 32)
        slash_a, slash_b = rgb(62, 238, 252, 235), rgb(216, 255, 255, 230)
        muzzle_c = rgb(118, 252, 255, 235)
    elif skin_key == "kira_alpine":
        # Alpine winter mountaineer huntress
        skin, skin_hi, skin_sh = rgb(242, 198, 160), rgb(254, 222, 190), rgb(198, 148, 116)
        hair_d = rgb(34, 26, 46)
        hair_acc, hair_acc_hi = rgb(172, 94, 224), rgb(216, 152, 252)
        top, top_d = rgb(86, 62, 128), rgb(56, 38, 92)  # Warm plum-indigo alpine parka
        cloak = rgb(236, 240, 248)  # Snowy fur hood/scarf trim
        sleeve = rgb(104, 78, 148)
        pants, pants_sh = rgb(44, 68, 86), rgb(28, 46, 62)  # Teal-slate snow pants
        boot, boot_cuff = rgb(102, 72, 48), rgb(238, 242, 248)  # Fur-topped winter boots
        gem, gem_hi = rgb(126, 228, 255), rgb(236, 252, 255)
        eye_col = rgb(156, 82, 32)
        xbow, xbow_d = rgb(146, 102, 58), rgb(86, 56, 30)  # Wood & brass alpine hunting crossbows
        glove = rgb(72, 52, 42)
        slash_a, slash_b = rgb(176, 228, 255, 230), rgb(244, 252, 255, 225)
        muzzle_c = rgb(228, 244, 255, 235)
    else:  # kira_legendary — Shadow Forest Assassin Punk-Rocker!
        skin, skin_hi, skin_sh = rgb(236, 196, 158), rgb(250, 218, 184), rgb(188, 144, 112)
        hair_d = rgb(18, 20, 26)
        hair_acc, hair_acc_hi = rgb(62, 236, 158), rgb(196, 112, 252)  # Emerald + punk violet streaks!
        top, top_d = rgb(30, 32, 38), rgb(18, 18, 24)  # Black leather punk biker jacket
        cloak = rgb(26, 56, 44)  # Tattered shadow-forest assassin cloak
        sleeve = rgb(36, 38, 46)  # Studded leather sleeves
        pants, pants_sh = rgb(28, 36, 34), rgb(16, 22, 22)
        boot, boot_cuff = rgb(24, 24, 30), rgb(186, 196, 208)  # Silver-buckled punk combat boots
        gem, gem_hi = rgb(78, 248, 166), rgb(232, 255, 240)
        eye_col = rgb(78, 244, 162)
        xbow, xbow_d = rgb(56, 72, 66), rgb(26, 36, 34)  # Shadow-forest blade crossbows
        glove = rgb(24, 24, 30)
        slash_a, slash_b = rgb(78, 244, 162, 235), rgb(232, 255, 242, 230)
        muzzle_c = rgb(228, 255, 242, 235)

    # Death pose
    if pose == "death":
        _poly(c, [(12, 52), (36, 50), (40, 57), (14, 58)], cloak if skin_key != "kira_school" else pants)
        _draw_stylized_head(c, 34, 44, skin, skin_sh, skin_hi)
        c.circle(35, 43, 3, hair_d)
        c.line(33, 42, 37, 42, hair_acc)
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

    # ---- Flowing cloak / scarf behind back ----
    wave = int(math.sin(idx * 1.1) * (4 if pose == "sprint" else 3))
    trail = 18 if pose == "sprint" else (13 if pose == "run" else (10 if pose in ("jump", "fall") else 7))
    if skin_key == "kira_alpine":
        # Fluttering alpine cream-gold knit scarf behind shoulders
        scarf_c = rgb(240, 212, 118)
        _poly(
            c,
            [
                (cx - 4, 28 + bob),
                (cx, 29 + bob),
                (cx - 5 - trail // 2, 39 + bob + wave // 2),
                (cx - 9 - trail, 41 + bob + wave),
                (cx - 8 - trail // 2, 35 + bob),
            ],
            scarf_c,
        )
        c.line(cx - 6 - trail // 2, 38 + bob + wave // 2, cx - 8 - trail, 40 + bob + wave, rgb(172, 94, 224))
    elif skin_key == "kira_legendary":
        # Tattered shadow-forest assassin cloak with emerald trim & pale hanging feather accent!
        _poly(
            c,
            [
                (cx - 4, 27 + bob),
                (cx + 1, 28 + bob),
                (cx - 5 - trail // 2, 47 + bob + wave // 2),
                (cx - 10 - trail, 51 + bob + wave),
                (cx - 11 - trail // 2, 42 + bob),
                (cx - 8 - trail, 45 + bob + wave // 2),
            ],
            cloak,
        )
        c.line(cx - 5 - trail // 2, 46 + bob + wave // 2, cx - 10 - trail, 50 + bob + wave, rgb(78, 242, 162))
        # Pale glowing feather pinned on the assassin cloak shoulder
        c.line(cx - 6, 30 + bob, cx - 10 - trail // 3, 35 + bob + wave // 2, rgb(242, 248, 244))
        c.px(cx - 9 - trail // 3, 34 + bob + wave // 2, rgb(206, 255, 228))
    elif skin_key != "kira_school":
        # Standard / Yellow / Corrupted dark flowing cape
        _poly(
            c,
            [
                (cx - 4, 28 + bob),
                (cx, 29 + bob),
                (cx - 5 - trail // 2, 46 + bob + wave // 2),
                (cx - 9 - trail, 49 + bob + wave),
                (cx - 10 - trail // 2, 39 + bob),
            ],
            cloak,
        )
        if skin_key == "kira_corrupted":
            c.line(cx - 6 - trail // 2, 45 + bob + wave // 2, cx - 9 - trail, 48 + bob + wave, gem)
        elif skin_key == "kira_yellow":
            c.line(cx - 6 - trail // 2, 45 + bob + wave // 2, cx - 9 - trail, 48 + bob + wave, hair_acc)

    # ---- Legs & boots ----
    def leg_detail(cv, bkx, bky, bx, by, fkx, fky, fx, fy):
        if skin_key == "kira_school":
            # Prominent knee + lower-shin rips on flared dark-indigo jeans + yellow-lime sneaker stripes (exact photo match!)
            cv.rect(fkx - 1, fky - 1, 3, 2, skin)
            cv.rect(bkx - 1, bky + 1, 3, 2, skin)
            cv.rect(fx - 2, fy - 4, 3, 2, skin)
            # Flared denim cuffs + lime/yellow stripes on black shoes
            cv.line(fx - 2, fy + 1, fx + 2, fy + 1, boot_cuff)
            cv.line(bx - 2, by + 1, bx + 2, by + 1, boot_cuff)
        elif skin_key in ("kira_yellow", "kira_corrupted"):
            cv.rect(fkx - 1, fky - 1, 3, 2, skin)
            cv.rect(bkx - 1, bky + 2, 2, 2, skin)
        elif skin_key == "kira_alpine":
            # Fluffy white fur cuff rings on snow boots
            cv.rect(fx - 2, fy - 3, 5, 2, rgb(242, 246, 252))
            cv.rect(bx - 2, by - 3, 5, 2, rgb(242, 246, 252))
        elif skin_key == "kira_legendary":
            # Silver punk boot buckles & thigh strap
            cv.rect(fkx - 1, fky - 3, 3, 1, rgb(196, 206, 218))
            cv.px(fx, fy - 2, rgb(78, 248, 166))
            cv.px(bx, by - 2, rgb(78, 248, 166))

    _draw_tall_legs_and_boots(c, cx, hip_y, pants, pants_sh, boot, boot_cuff, gem, pose, idx, leg_detail)

    # ---- Back arm / Left mini-crossbow ----
    sw = int(math.sin(idx * math.tau / 6.0) * 7) if pose == "sprint" else (int(math.sin(idx * 0.8) * 4) if pose == "run" else 0)
    if pose == "skill":
        recoil = -2 if idx == 1 else 0
        _limb(c, cx + 1, 30 + bob, cx + 10 + recoil, 27 + bob, sleeve, 2)
        c.rect(cx + 10 + recoil, 26 + bob, 8, 2, xbow)
        c.line(cx + 15 + recoil, 22 + bob, cx + 17 + recoil, 26 + bob, xbow_d)
        c.line(cx + 17 + recoil, 27 + bob, cx + 15 + recoil, 31 + bob, xbow_d)
        c.line(cx + 15 + recoil, 23 + bob, cx + 15 + recoil, 30 + bob, gem)
    else:
        _limb(c, cx - 4, 30 + bob, cx - 8 + sw, 38 + bob, sleeve, 2)
        c.rect(cx - 9 + sw, 37 + bob, 4, 4, glove)
        if skin_key != "kira_school":
            c.line(cx - 9 + sw, 37 + bob, cx - 6 + sw, 37 + bob, gem if skin_key != "kira_alpine" else cloak)

    # ---- Torso / Outfit ----
    if skin_key == "kira_alpine":
        # Thick fur-trimmed alpine parka
        _poly(c, [(cx - 5, 27 + bob), (cx + 5, 27 + bob), (cx + 5, 42 + bob), (cx - 5, 42 + bob)], top)
        c.rect(cx - 5, 28 + bob, 2, 13, top_d)
        # Fluffy cream-white fur collar & hem
        c.rect(cx - 5, 26 + bob, 10, 3, rgb(242, 246, 252))
        c.rect(cx - 5, 40 + bob, 10, 2, rgb(236, 240, 248))
        # Gold zipper & Nordic chevron accent
        c.line(cx + 1, 29 + bob, cx + 1, 40 + bob, rgb(246, 212, 102))
        c.px(cx - 2, 33 + bob, rgb(126, 228, 255))
        c.px(cx + 3, 33 + bob, rgb(126, 228, 255))
    elif skin_key == "kira_legendary":
        # Punk-rocker studded leather biker jacket + cross-chest assassin strap + emerald buckle
        _poly(c, [(cx - 5, 28 + bob), (cx + 5, 28 + bob), (cx + 4, 41 + bob), (cx - 4, 41 + bob)], top)
        c.rect(cx - 5, 28 + bob, 2, 12, top_d)
        # Silver diagonal leather lapel & punk studs
        c.line(cx - 2, 28 + bob, cx + 3, 35 + bob, rgb(196, 206, 218))
        c.line(cx - 4, 30 + bob, cx + 3, 39 + bob, rgb(42, 92, 68))  # Forest assassin strap
        c.px(cx - 3, 29 + bob, rgb(228, 236, 246))  # Shoulder spikes/studs
        c.px(cx + 4, 29 + bob, rgb(228, 236, 246))
        c.rect(cx - 1, 32 + bob, 3, 3, gem)
        c.px(cx, 33 + bob, gem_hi)
        # High forest-assassin scarf mask at neck
        c.rect(cx - 4, 26 + bob, 9, 3, rgb(28, 62, 48))
        c.rect(cx - 4, 40 + bob, 8, 2, rgb(24, 24, 30))
        c.rect(cx, 40 + bob, 2, 2, rgb(216, 224, 236))
    elif skin_key == "kira_school":
        # Fitted purple tank top with dark star emblem + white scoop neckline (exact photo match!)
        _poly(c, [(cx - 4, 28 + bob), (cx + 4, 28 + bob), (cx + 3, 41 + bob), (cx - 3, 41 + bob)], top)
        c.rect(cx - 4, 28 + bob, 2, 12, top_d)
        c.rect(cx - 1, 28 + bob, 3, 2, sleeve)  # White undershirt collar showing
        # Dark burgundy-purple 5-point star on chest!
        c.rect(cx - 1, 31 + bob, 4, 3, gem)
        c.px(cx + 1, 30 + bob, gem)
        c.px(cx - 2, 32 + bob, gem)
        c.px(cx + 3, 32 + bob, gem)
        c.px(cx - 1, 34 + bob, gem)
        c.px(cx + 2, 34 + bob, gem)
    else:
        # Classic / Yellow / Corrupted fitted tunic + glowing chest diamond
        _poly(c, [(cx - 4, 28 + bob), (cx + 4, 28 + bob), (cx + 3, 41 + bob), (cx - 3, 41 + bob)], top)
        c.rect(cx - 4, 28 + bob, 2, 12, top_d)
        c.rect(cx - 4, 27 + bob, 8, 2, cloak)
        _poly(c, [(cx + 1, 29 + bob), (cx + 4, 32 + bob), (cx + 1, 35 + bob), (cx - 2, 32 + bob)], gem)
        c.px(cx + 1, 32 + bob, gem_hi)
        if skin_key == "kira_corrupted":
            c.line(cx - 3, 36 + bob, cx + 2, 36 + bob, gem)
            c.px(cx + 2, 38 + bob, gem)
        c.rect(cx - 4, 40 + bob, 8, 2, glove)
        c.rect(cx, 40 + bob, 2, 2, rgb(146, 152, 174) if skin_key != "kira_corrupted" else gem)

    # ---- Neck & Head ----
    hx, hy = cx - (4 if pose == "sprint" else 6), 13 + bob + (1 if pose == "sprint" else 0)
    c.rect(cx - 1, 25 + bob, 3, 4, skin_sh)
    _draw_stylized_head(c, hx, hy, skin, skin_sh, skin_hi)
    _draw_face(c, hx, hy, eye_col, hair_d, blink=(pose == "idle" and idx == 4), mouth_open=(pose == "skill" and idx == 1))
    if skin_key == "kira_corrupted":
        # Glowing cyan Mourgarth eyes
        c.px(hx + 4, hy + 6, rgb(216, 255, 255))
        c.px(hx + 9, hy + 6, rgb(216, 255, 255))

    # ---- Per-skin Hair & Headgear ----
    if skin_key == "kira_school":
        # School Kira (exact photo): voluminous dark hair + purple side-swept bang + BOUNCING ponytail!
        # Strong lively hair bounce when running / sprinting ("волосы трясутся при беге")!
        if pose == "sprint":
            h_bounce = int(math.sin(idx * math.tau / 3.0) * 4.0)
            h_lag = -3
        elif pose == "run":
            h_bounce = int(math.sin(idx * math.tau / 4.0) * 3.2)
            h_lag = -2
        elif pose in ("jump", "fall"):
            h_bounce = -2 if pose == "fall" else 2
            h_lag = -2
        else:
            h_bounce = 1 if (pose == "idle" and idx in (2, 3)) else 0
            h_lag = 0

        # Bouncing ponytail on back of head with purple hair tie + subtle highlight so it reads on night backgrounds!
        c.rect(hx - 3, hy + 3, 2, 3, hair_acc)  # Purple hair tie
        _poly(
            c,
            [
                (hx - 3, hy + 3),
                (hx - 8 + h_lag, hy + 2 + h_bounce),
                (hx - 11 + h_lag, hy + 6 + h_bounce),
                (hx - 7 + h_lag, hy + 8 + h_bounce),
                (hx - 3, hy + 6),
            ],
            rgb(34, 30, 44),
        )
        c.line(hx - 4, hy + 4, hx - 9 + h_lag, hy + 5 + h_bounce, rgb(66, 58, 86))
        # Main spiky dark crown (from reference)
        _poly(
            c,
            [
                (hx - 2, hy + 3),
                (hx - 1, hy - 3),
                (hx + 3, hy - 6 + (h_bounce // 3)),
                (hx + 7, hy - 4),
                (hx + 11, hy - 6 + (h_bounce // 2)),
                (hx + 12, hy - 1),
                (hx + 13, hy + 4),
                (hx + 6, hy + 2),
            ],
            hair_d,
        )
        # Signature purple swept front bang (shakes subtly on run!)
        bang_dy = h_bounce // 2
        _poly(
            c,
            [
                (hx + 6, hy - 2),
                (hx + 1, hy - 1),
                (hx - 2, hy + 4 + bang_dy),
                (hx - 2, hy + 10 + bang_dy),
                (hx + 1, hy + 8 + bang_dy),
                (hx + 4, hy + 2),
            ],
            hair_acc,
        )
        c.line(hx + 4, hy, hx - 1, hy + 6 + bang_dy, hair_acc_hi)
    elif skin_key == "kira_alpine":
        # Warm Nordic knit alpine hat/headband with pom-pom & peeking dark/purple locks!
        _poly(c, [(hx - 1, hy + 2), (hx + 1, hy - 4), (hx + 11, hy - 4), (hx + 13, hy + 2)], rgb(84, 54, 128))
        # White & gold Nordic band
        c.rect(hx - 1, hy, 14, 3, rgb(242, 246, 252))
        for gx in range(hx, hx + 12, 3):
            c.px(gx, hy + 1, rgb(242, 202, 78))
        # Cute snowy pom-pom on top!
        c.circle(hx + 6, hy - 6, 3, rgb(244, 248, 254))
        # Sweeping purple-dark lock peeking from under the winter hat
        _poly(c, [(hx + 1, hy + 2), (hx - 3, hy + 6), (hx - 2, hy + 11), (hx + 1, hy + 8)], hair_acc)
        c.line(hx, hy + 3, hx - 2, hy + 8, hair_acc_hi)
    elif skin_key == "kira_legendary":
        # Shadow forest assassin punk-rocker spiky mohawk with emerald & violet neon streaks!
        _poly(
            c,
            [
                (hx - 2, hy + 3),
                (hx - 3, hy - 3),
                (hx + 1, hy - 8),
                (hx + 4, hy - 5),
                (hx + 7, hy - 9),
                (hx + 10, hy - 5),
                (hx + 13, hy - 7),
                (hx + 13, hy + 3),
                (hx + 6, hy + 2),
            ],
            hair_d,
        )
        # Emerald & punk-violet mohawk tips + swept assassin lock
        c.line(hx + 1, hy - 7, hx + 3, hy - 2, hair_acc)
        c.line(hx + 7, hy - 8, hx + 8, hy - 2, hair_acc_hi)
        c.line(hx + 12, hy - 6, hx + 11, hy - 1, hair_acc)
        _poly(c, [(hx + 4, hy), (hx - 2, hy + 4), (hx - 3, hy + 10), (hx + 1, hy + 7)], hair_acc)
        c.line(hx + 2, hy + 2, hx - 2, hy + 7, rgb(216, 255, 232))
    else:
        # Classic / Yellow / Corrupted striped twin buns + black bow + sweeping bang
        c.circle(hx + 1, hy - 2, 4, hair_d)
        c.line(hx - 2, hy - 3, hx + 4, hy - 4, hair_acc)
        c.line(hx - 2, hy - 1, hx + 4, hy - 2, hair_acc_hi)
        c.circle(hx + 10, hy - 2, 4, hair_d)
        c.line(hx + 7, hy - 3, hx + 13, hy - 4, hair_acc)
        c.line(hx + 7, hy - 1, hx + 13, hy - 2, hair_acc_hi)
        _poly(c, [(hx + 3, hy - 3), (hx + 6, hy - 7), (hx + 9, hy - 3)], hair_d)
        _poly(c, [(hx - 1, hy + 2), (hx + 1, hy - 3), (hx + 11, hy - 2), (hx + 13, hy + 3), (hx + 6, hy + 2)], hair_d)
        _poly(c, [(hx + 7, hy - 1), (hx + 2, hy), (hx - 2, hy + 4), (hx - 3, hy + 10), (hx + 1, hy + 8), (hx + 4, hy + 3), (hx + 8, hy + 2)], hair_acc)
        c.line(hx + 5, hy + 1, hx - 1, hy + 6, hair_acc_hi)

    # ---- Front arm & mini-crossbow ----
    if pose == "skill":
        recoil = -2 if idx == 2 else 0
        _limb(c, cx + 2, 31 + bob, cx + 11 + recoil, 33 + bob, sleeve, 2)
        c.rect(cx + 10 + recoil, 32 + bob, 9, 2, xbow)
        c.line(cx + 16 + recoil, 27 + bob, cx + 18 + recoil, 33 + bob, xbow_d)
        c.line(cx + 18 + recoil, 33 + bob, cx + 16 + recoil, 39 + bob, xbow_d)
        c.line(cx + 16 + recoil, 28 + bob, cx + 16 + recoil, 38 + bob, gem)
        if idx in (1, 2):
            c.circle(cx + 20, 27 + bob if idx == 1 else 33 + bob, 3, muzzle_c)
    elif pose == "melee":
        reach = 11 if idx in (1, 2) else 4
        _limb(c, cx + 2, 30 + bob, cx + 2 + reach, 30 + bob, sleeve, 2)
        c.rect(cx + 1 + reach, 29 + bob, 4, 3, glove)
        if idx in (1, 2):
            for a in range(-9, 10):
                ax = cx + 16 + int(4 * math.cos(a * 0.17))
                ay = 30 + bob + a
                c.px(ax, ay, slash_a)
                c.px(ax - 1, ay, slash_b)
    else:
        _limb(c, cx + 3, 30 + bob, cx + 8 - sw, 37 + bob, sleeve, 2)
        c.rect(cx + 7 - sw, 36 + bob, 4, 4, glove)
        if skin_key != "kira_school":
            c.line(cx + 7 - sw, 36 + bob, cx + 10 - sw, 36 + bob, gem if skin_key != "kira_alpine" else cloak)
        # Mini-crossbow held at hip (subtle compact wrist crossbow on School Kira)
        c.rect(cx + 9 - sw, 37 + bob, 7, 2, xbow)
        c.line(cx + 13 - sw, 34 + bob, cx + 13 - sw, 41 + bob, gem if skin_key != "kira_school" else rgb(194, 114, 242))

    c.outline(OUTLINE)
    return c


def build_all_kira_skins() -> None:
    for sk in ("kira_yellow", "kira_school", "kira_corrupted", "kira_alpine", "kira_legendary"):
        _pack_all_poses(lambda p, i, _sk=sk: _draw_kira_skin(_sk, p, i), sk)
    _generate_alpine_crossbow_sfx()
    print("[OK] Generated all 5 Kira skins (50 strips) + crossbow_alpine.wav!")


def _save_preview_sheet(out_path: Path) -> None:
    import pygame

    pygame.init()
    keys = ("kira_yellow", "kira_school", "kira_corrupted", "kira_alpine", "kira_legendary")
    # Show idle + run + skill poses side-by-side at 3x zoom for crisp visual QA!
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
    build_all_kira_skins()
    _save_preview_sheet(Path(r"C:\Users\Ivan\.gemini\antigravity\brain\90bc0669-d9cc-4d40-ac31-9c5aa3523868\v0292_kira_skins_preview.png"))
