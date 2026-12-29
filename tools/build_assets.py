"""Pure-Python 16-bit dark fantasy pixel-art PNG & 16-bit WAV asset builder.

Requires ZERO external packages (uses only Python stdlib: struct, zlib, wave, math).
Outputs real RGBA PNG spritesheets into assets/sprites/ and assets/tiles/ and WAV SFX
into assets/sfx/, so artists can also hand-edit or replace any PNG at any time.
"""

from __future__ import annotations

import math
import random
import struct
import sys
import wave
import zlib
from pathlib import Path
from typing import Iterable, Tuple

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
SPRITES_DIR = ROOT / "assets" / "sprites"
TILES_DIR = ROOT / "assets" / "tiles"
SFX_DIR = ROOT / "assets" / "sfx"

Color = Tuple[int, int, int, int]
TRANSPARENT: Color = (0, 0, 0, 0)
OUTLINE: Color = (18, 15, 26, 255)


def rgb(r: int, g: int, b: int, a: int = 255) -> Color:
    return (max(0, min(255, r)), max(0, min(255, g)), max(0, min(255, b)), max(0, min(255, a)))


class Canvas:
    """Minimal RGBA pixel buffer with crisp pixel-art drawing primitives and PNG export."""

    def __init__(self, width: int, height: int, fill: Color = TRANSPARENT) -> None:
        self.w = width
        self.h = height
        self.buf = bytearray(width * height * 4)
        if fill != TRANSPARENT:
            r, g, b, a = fill
            row = bytes((r, g, b, a)) * width
            for y in range(height):
                self.buf[y * width * 4 : (y + 1) * width * 4] = row

    def px(self, x: int, y: int, c: Color) -> None:
        if 0 <= x < self.w and 0 <= y < self.h:
            a = c[3]
            if a == 0:
                return
            i = (y * self.w + x) * 4
            if a == 255 or self.buf[i + 3] == 0:
                self.buf[i : i + 4] = bytes(c)
            else:
                # Alpha blend
                da = self.buf[i + 3] / 255.0
                sa = a / 255.0
                out_a = sa + da * (1.0 - sa)
                if out_a > 0:
                    self.buf[i] = int((c[0] * sa + self.buf[i] * da * (1.0 - sa)) / out_a)
                    self.buf[i + 1] = int((c[1] * sa + self.buf[i + 1] * da * (1.0 - sa)) / out_a)
                    self.buf[i + 2] = int((c[2] * sa + self.buf[i + 2] * da * (1.0 - sa)) / out_a)
                    self.buf[i + 3] = int(out_a * 255)

    def get_px(self, x: int, y: int) -> Color:
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 4
            return (self.buf[i], self.buf[i + 1], self.buf[i + 2], self.buf[i + 3])
        return TRANSPARENT

    def rect(self, x: int, y: int, w: int, h: int, c: Color) -> None:
        for yy in range(y, y + h):
            for xx in range(x, x + w):
                self.px(xx, yy, c)

    def box(self, x: int, y: int, w: int, h: int, c: Color) -> None:
        for xx in range(x, x + w):
            self.px(xx, y, c)
            self.px(xx, y + h - 1, c)
        for yy in range(y, y + h):
            self.px(x, yy, c)
            self.px(x + w - 1, yy, c)

    def line(self, x0: int, y0: int, x1: int, y1: int, c: Color) -> None:
        dx = abs(x1 - x0)
        dy = abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx - dy
        while True:
            self.px(x0, y0, c)
            if x0 == x1 and y0 == y1:
                break
            e2 = 2 * err
            if e2 > -dy:
                err -= dy
                x0 += sx
            if e2 < dx:
                err += dx
                y0 += sy

    def circle(self, cx: int, cy: int, r: int, c: Color, fill: bool = True) -> None:
        for yy in range(cy - r, cy + r + 1):
            for xx in range(cx - r, cx + r + 1):
                d2 = (xx - cx) ** 2 + (yy - cy) ** 2
                if fill:
                    if d2 <= r * r + r * 0.35:
                        self.px(xx, yy, c)
                else:
                    if (r - 1) ** 2 < d2 <= r * r + r * 0.4:
                        self.px(xx, yy, c)

    def ellipse(self, cx: int, cy: int, rx: float, ry: float, c: Color) -> None:
        for yy in range(int(cy - ry) - 1, int(cy + ry) + 2):
            for xx in range(int(cx - rx) - 1, int(cx + rx) + 2):
                if rx > 0 and ry > 0:
                    v = ((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2
                    if v <= 1.0:
                        self.px(xx, yy, c)

    def outline(self, color: Color = OUTLINE) -> None:
        """Add crisp 1px pixel-art silhouette outline around all opaque pixels."""
        to_mark = []
        for y in range(self.h):
            for x in range(self.w):
                if self.get_px(x, y)[3] == 0:
                    for nx, ny in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
                        if self.get_px(nx, ny)[3] > 200:
                            to_mark.append((x, y))
                            break
        for x, y in to_mark:
            self.px(x, y, color)

    def blit(self, src: "Canvas", dx: int, dy: int) -> None:
        for y in range(src.h):
            for x in range(src.w):
                c = src.get_px(x, y)
                if c[3] > 0:
                    self.px(dx + x, dy + y, c)

    def save_png(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        raw_rows = bytearray()
        stride = self.w * 4
        for y in range(self.h):
            raw_rows.append(0)  # filter type 0
            raw_rows.extend(self.buf[y * stride : (y + 1) * stride])

        def chunk(tag: bytes, data: bytes) -> bytes:
            return (
                struct.pack("!I", len(data))
                + tag
                + data
                + struct.pack("!I", zlib.crc32(tag + data) & 0xFFFFFFFF)
            )

        ihdr = struct.pack("!IIBBBBB", self.w, self.h, 8, 6, 0, 0, 0)
        png = (
            b"\x89PNG\r\n\x1a\n"
            + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(bytes(raw_rows), 9))
            + chunk(b"IEND", b"")
        )
        path.write_bytes(png)


def pack_strip(frames: Iterable[Canvas], out_path: Path) -> None:
    frames_list = list(frames)
    fw, fh = frames_list[0].w, frames_list[0].h
    sheet = Canvas(fw * len(frames_list), fh)
    for idx, frame in enumerate(frames_list):
        sheet.blit(frame, idx * fw, 0)
    sheet.save_png(out_path)


# ---------------------------------------------------------------------------
# HERO SPRITE GENERATORS (36x40 frames, dark fantasy 16-bit, facing RIGHT)
# ---------------------------------------------------------------------------


def _draw_hero_base(
    skin: Color,
    skin_dark: Color,
    torso: Color,
    torso_hi: Color,
    pants: Color,
    boots: Color,
    boot_glow: Color,
    bob: int = 0,
    leg_pose: int = 0,
    lean: int = 0,
    hurt: bool = False,
    dead: bool = False,
) -> Canvas:
    c = Canvas(36, 40)
    if dead:
        # Fallen silhouette on the ground
        c.rect(7, 31, 18, 6, torso)
        c.rect(23, 29, 8, 8, skin)
        c.rect(4, 33, 6, 4, boots)
        c.px(6, 35, boot_glow)
        c.outline()
        return c

    cx = 16 + lean
    by = 1 + bob

    # Legs (leg_pose: 0=stand, 1..6=run cycle, 7=jump, 8=fall)
    leg_offsets = {
        0: (-3, 0, 3, 0),
        1: (-5, -1, 4, 0),
        2: (-2, 0, 2, -2),
        3: (1, -1, -2, 0),
        4: (4, -1, -5, 0),
        5: (2, 0, -2, -2),
        6: (-1, -1, 2, 0),
        7: (-4, -3, 3, -2),
        8: (-3, -1, 4, -2),
    }
    lx, ly, rx, ry = leg_offsets.get(leg_pose, (-3, 0, 3, 0))

    # Back leg
    c.rect(cx + lx - 1, 26 + by + ly, 4, 7, pants)
    c.rect(cx + lx - 2, 32 + by + ly, 5, 5, boots)
    c.rect(cx + lx, 34 + by + ly, 2, 2, boot_glow)

    # Front leg
    c.rect(cx + rx - 1, 26 + by + ry, 4, 7, pants)
    c.rect(cx + rx - 1, 32 + by + ry, 5, 5, boots)
    c.rect(cx + rx + 1, 34 + by + ry, 2, 2, boot_glow)

    # Torso
    c.rect(cx - 4, 17 + by, 9, 10, torso)
    c.rect(cx - 2, 18 + by, 5, 7, torso_hi)
    # Belt
    c.rect(cx - 4, 25 + by, 9, 2, rgb(32, 28, 40))

    # Neck & Head (heroic 16-bit chibi-action proportions matching references)
    hx = cx - 4 + (1 if hurt else 0)
    hy = 6 + by
    c.rect(cx - 1, 15 + by, 3, 3, skin_dark)
    c.rect(hx, hy, 11, 10, skin)
    c.rect(hx, hy + 7, 11, 3, skin_dark)
    c.rect(hx, hy, 2, 10, skin_dark)
    return c


def build_art_sprites() -> None:
    skin = rgb(148, 104, 78)
    skin_d = rgb(104, 70, 52)
    hair_dark = rgb(44, 26, 36)
    hair_red = rgb(232, 62, 42)
    hair_red_hi = rgb(255, 118, 66)
    armor = rgb(104, 30, 42)
    armor_plate = rgb(62, 60, 76)
    sleeve = rgb(72, 86, 102)
    pants = rgb(58, 86, 104)
    boots = rgb(44, 38, 48)
    glow = rgb(246, 150, 42)
    eye_g = rgb(46, 150, 92)
    steel = rgb(174, 184, 198)
    steel_d = rgb(108, 118, 134)

    def draw_art(
        bob=0,
        leg_pose=0,
        lean=0,
        arm_mode="idle",
        has_sword=False,
        shield_up=False,
        slash_stage=0,
        hurt=False,
        dead=False,
        blink=False,
    ) -> Canvas:
        c = _draw_hero_base(skin, skin_d, armor, armor_plate, pants, boots, glow, bob, leg_pose, lean, hurt, dead)
        if dead:
            return c
        cx = 16 + lean
        by = 1 + bob
        hx, hy = cx - 4, 6 + by

        # Eyes & smirk
        if not blink:
            c.rect(hx + 3, hy + 4, 3, 3, rgb(240, 240, 236))
            c.rect(hx + 4, hy + 4, 2, 3, eye_g)
            c.px(hx + 5, hy + 5, OUTLINE)
            c.rect(hx + 8, hy + 4, 2, 3, rgb(240, 240, 236))
            c.rect(hx + 9, hy + 4, 1, 3, eye_g)
        else:
            c.line(hx + 3, hy + 5, hx + 5, hy + 5, OUTLINE)
            c.line(hx + 8, hy + 5, hx + 9, hy + 5, OUTLINE)
        c.line(hx + 5, hy + 8, hx + 8, hy + 8, rgb(58, 34, 28))

        # Spiky dark hair + red streak (matching reference 1)
        c.rect(hx - 2, hy - 2, 12, 4, hair_dark)
        c.rect(hx - 4, hy - 3, 6, 4, hair_dark)
        c.rect(hx - 5, hy - 4, 4, 3, hair_dark)
        c.rect(hx - 1, hy - 3, 9, 3, hair_red)
        c.rect(hx + 1, hy - 2, 6, 2, hair_red_hi)
        c.rect(hx - 2, hy + 1, 3, 5, hair_dark)
        # Headphones earpiece
        c.circle(hx + 1, hy + 5, 2, rgb(48, 44, 58))
        c.px(hx + 1, hy + 5, rgb(86, 80, 102))

        # Back dual-prong sword resting behind shoulder if unlocked and not swinging
        if has_sword and arm_mode != "melee":
            # Iconic double-bladed grey sword with orange core peeking behind shoulder (from reference 1!)
            c.line(cx - 12, 8 + by, cx - 5, 13 + by, steel)
            c.line(cx - 12, 9 + by, cx - 5, 14 + by, steel_d)
            c.line(cx - 11, 11 + by, cx - 4, 16 + by, steel)
            c.line(cx - 11, 12 + by, cx - 4, 17 + by, steel_d)
            c.rect(cx + 4, 15 + by, 3, 4, rgb(46, 42, 54))
            c.rect(cx + 5, 16 + by, 2, 2, glow)

        # Arms
        if arm_mode == "melee":
            # Forward punch or dual-blade sword slash!
            c.rect(cx - 6, 19 + by, 3, 6, sleeve)
            c.rect(cx + 4, 18 + by, 7, 3, sleeve)
            c.rect(cx + 10, 17 + by, 3, 4, rgb(42, 34, 46))
            c.px(cx + 11, 18 + by, glow)
            if has_sword:
                if slash_stage == 0:
                    # Wind-up overhead
                    c.line(cx + 4, 16 + by, cx - 2, 4 + by, steel)
                    c.line(cx + 6, 16 + by, cx + 1, 4 + by, steel_d)
                elif slash_stage in (1, 2):
                    # Extended twin-blade strike + crimson slash arc!
                    c.rect(cx + 11, 16 + by, 10, 2, steel)
                    c.rect(cx + 11, 19 + by, 10, 2, steel_d)
                    c.px(cx + 12, 18 + by, glow)
                    # Crimson/gold slash arc
                    arc_c = rgb(255, 108, 66, 220) if slash_stage == 1 else rgb(246, 190, 92, 180)
                    for a in range(-6, 7):
                        ax = cx + 18 + int(4 * math.cos(a * 0.22))
                        ay = 18 + by + a
                        c.px(ax, ay, arc_c)
                        c.px(ax - 1, ay, rgb(255, 224, 170, 160))
            else:
                if slash_stage in (1, 2):
                    c.rect(cx + 13, 16 + by, 4, 5, rgb(255, 166, 68, 210))
                    c.rect(cx + 16, 17 + by, 3, 3, rgb(255, 232, 150, 190))
        elif shield_up:
            # Guard stance + glowing crimson dark-fantasy shield!
            c.rect(cx - 5, 19 + by, 3, 6, sleeve)
            c.rect(cx + 4, 18 + by, 5, 4, sleeve)
            # Shield barrier
            sx = cx + 9
            sy = 12 + by
            c.rect(sx, sy, 5, 18, rgb(188, 44, 52, 220))
            c.rect(sx + 1, sy + 1, 3, 16, rgb(246, 118, 76, 230))
            c.rect(sx + 2, sy + 3, 1, 12, rgb(255, 212, 146, 240))
            c.box(sx - 1, sy - 1, 7, 20, rgb(92, 26, 36, 200))
        else:
            # Standard arms
            c.rect(cx - 6, 18 + by, 3, 7, sleeve)
            c.rect(cx - 6, 24 + by, 3, 3, rgb(42, 34, 46))
            c.px(cx - 5, 25 + by, glow)
            c.rect(cx + 4, 18 + by, 3, 7, sleeve)
            c.rect(cx + 4, 24 + by, 3, 3, rgb(42, 34, 46))
            c.px(cx + 5, 25 + by, glow)

        c.outline()
        return c

    for suffix, sw in (("", False), ("_sword", True)):
        pack_strip(
            [
                draw_art(bob=0, has_sword=sw),
                draw_art(bob=1, has_sword=sw),
                draw_art(bob=1, has_sword=sw, blink=True),
                draw_art(bob=0, has_sword=sw),
            ],
            SPRITES_DIR / f"art{suffix}_idle.png",
        )
        pack_strip(
            [draw_art(bob=i % 2, leg_pose=i + 1, lean=1, has_sword=sw) for i in range(6)],
            SPRITES_DIR / f"art{suffix}_run.png",
        )
        pack_strip([draw_art(leg_pose=7, has_sword=sw)], SPRITES_DIR / f"art{suffix}_jump.png")
        pack_strip([draw_art(leg_pose=8, has_sword=sw)], SPRITES_DIR / f"art{suffix}_fall.png")
        pack_strip(
            [
                draw_art(arm_mode="melee", has_sword=sw, slash_stage=0, lean=-1),
                draw_art(arm_mode="melee", has_sword=sw, slash_stage=1, lean=2),
                draw_art(arm_mode="melee", has_sword=sw, slash_stage=2, lean=2),
                draw_art(arm_mode="idle", has_sword=sw, lean=0),
            ],
            SPRITES_DIR / f"art{suffix}_melee.png",
        )
        pack_strip(
            [
                draw_art(bob=0, shield_up=True, has_sword=sw),
                draw_art(bob=1, shield_up=True, has_sword=sw),
            ],
            SPRITES_DIR / f"art{suffix}_skill.png",
        )
        pack_strip(
            [draw_art(hurt=True, lean=-2, has_sword=sw), draw_art(hurt=True, lean=-1, has_sword=sw)],
            SPRITES_DIR / f"art{suffix}_hurt.png",
        )
        pack_strip([draw_art(dead=True)], SPRITES_DIR / f"art{suffix}_death.png")


def build_kira_sprites() -> None:
    skin = rgb(154, 108, 82)
    skin_d = rgb(108, 74, 56)
    hair_dark = rgb(26, 18, 42)
    hair_purp = rgb(164, 82, 236)
    hair_purp_hi = rgb(206, 134, 255)
    top = rgb(98, 44, 134)
    top_star = rgb(62, 22, 92)
    sleeve = rgb(138, 146, 162)
    pants = rgb(36, 30, 58)
    boots = rgb(34, 30, 44)
    boot_glow = rgb(68, 226, 132)
    eye_o = rgb(236, 118, 28)
    xbow = rgb(86, 82, 108)
    xbow_str = rgb(198, 116, 255)

    def draw_kira(bob=0, leg_pose=0, lean=0, mode="idle", stage=0, hurt=False, dead=False, blink=False) -> Canvas:
        c = _draw_hero_base(skin, skin_d, top, top_star, pants, boots, boot_glow, bob, leg_pose, lean, hurt, dead)
        if dead:
            return c
        cx = 16 + lean
        by = 1 + bob
        hx, hy = cx - 4, 6 + by

        # Ripped jeans detail
        c.px(cx + 2, 29 + by, skin)

        # Eyes & confident smirk
        if not blink:
            c.rect(hx + 3, hy + 4, 3, 3, rgb(244, 240, 236))
            c.rect(hx + 4, hy + 4, 2, 3, eye_o)
            c.rect(hx + 8, hy + 4, 2, 3, rgb(244, 240, 236))
            c.rect(hx + 9, hy + 4, 1, 3, eye_o)
        else:
            c.line(hx + 3, hy + 5, hx + 5, hy + 5, OUTLINE)
            c.line(hx + 8, hy + 5, hx + 9, hy + 5, OUTLINE)
        c.rect(hx + 6, hy + 8, 3, 1, rgb(42, 22, 34))

        # Twin dark hair buns + purple front streak (matching reference 3!)
        c.circle(hx + 1, hy - 1, 3, hair_dark)
        c.circle(hx + 9, hy - 1, 3, hair_dark)
        c.rect(hx - 1, hy - 2, 12, 4, hair_dark)
        c.rect(hx + 2, hy + 1, 7, 2, hair_purp)
        c.rect(hx + 1, hy + 2, 4, 2, hair_purp)
        c.rect(hx + 4, hy + 1, 4, 1, hair_purp_hi)

        # Arms & Dual Mini-Crossbows
        if mode == "shoot":
            # Aim both mini-crossbows forward (alternating recoil)
            recoil = -1 if stage == 1 else 0
            # Back arm + crossbow
            c.rect(cx + 2, 17 + by, 6, 3, sleeve)
            c.rect(cx + 8 + recoil, 16 + by, 6, 2, xbow)
            c.line(cx + 11 + recoil, 14 + by, cx + 11 + recoil, 19 + by, xbow_str)
            # Front arm + crossbow
            c.rect(cx + 3, 21 + by, 7, 3, sleeve)
            c.rect(cx + 10 + (0 if stage == 1 else -1), 20 + by, 6, 2, xbow)
            c.line(cx + 13, 18 + by, cx + 13, 23 + by, xbow_str)
            if stage == 1:
                c.rect(cx + 16, 16 + by, 3, 2, rgb(228, 170, 255, 220))
        elif mode == "melee":
            c.rect(cx - 5, 19 + by, 3, 5, sleeve)
            c.rect(cx + 4, 18 + by, 7, 3, sleeve)
            c.rect(cx + 10, 18 + by, 3, 3, rgb(28, 24, 38))
            if stage in (1, 2):
                c.line(cx + 12, 14 + by, cx + 17, 22 + by, rgb(198, 126, 255, 230))
                c.line(cx + 13, 14 + by, cx + 18, 22 + by, rgb(246, 214, 255, 210))
        else:
            c.rect(cx - 6, 18 + by, 3, 6, sleeve)
            c.rect(cx - 6, 23 + by, 3, 3, rgb(28, 24, 38))
            c.rect(cx + 4, 18 + by, 3, 6, sleeve)
            c.rect(cx + 4, 23 + by, 3, 3, rgb(28, 24, 38))
            # Holstered mini-crossbow silhouette at hip
            c.rect(cx + 6, 23 + by, 4, 2, xbow)

        c.outline()
        return c

    pack_strip([draw_kira(0), draw_kira(1), draw_kira(1, blink=True), draw_kira(0)], SPRITES_DIR / "kira_idle.png")
    pack_strip([draw_kira(i % 2, leg_pose=i + 1, lean=1) for i in range(6)], SPRITES_DIR / "kira_run.png")
    pack_strip([draw_kira(leg_pose=7)], SPRITES_DIR / "kira_jump.png")
    pack_strip([draw_kira(leg_pose=8)], SPRITES_DIR / "kira_fall.png")
    pack_strip(
        [
            draw_kira(mode="melee", stage=0, lean=-1),
            draw_kira(mode="melee", stage=1, lean=2),
            draw_kira(mode="melee", stage=2, lean=2),
            draw_kira(mode="idle"),
        ],
        SPRITES_DIR / "kira_melee.png",
    )
    pack_strip(
        [
            draw_kira(mode="shoot", stage=0, lean=1),
            draw_kira(mode="shoot", stage=1, lean=1),
            draw_kira(mode="shoot", stage=2, lean=0),
        ],
        SPRITES_DIR / "kira_skill.png",
    )
    pack_strip([draw_kira(hurt=True, lean=-2), draw_kira(hurt=True, lean=-1)], SPRITES_DIR / "kira_hurt.png")
    pack_strip([draw_kira(dead=True)], SPRITES_DIR / "kira_death.png")


def build_phil_sprites() -> None:
    skin = rgb(156, 114, 88)
    skin_d = rgb(112, 78, 58)
    hair_gold = rgb(188, 158, 66)
    hair_gold_hi = rgb(224, 194, 96)
    hair_navy = rgb(28, 38, 80)
    vest = rgb(104, 34, 52)
    vest_in = rgb(36, 48, 86)
    pants = rgb(124, 134, 148)
    boots = rgb(52, 56, 68)
    boot_glow = rgb(68, 206, 255)
    eye_b = rgb(62, 184, 255)
    staff_wood = rgb(98, 62, 38)

    def draw_phil(
        bob=0,
        leg_pose=0,
        lean=0,
        mode="idle",
        stage=0,
        ice_mode=False,
        hurt=False,
        dead=False,
        blink=False,
    ) -> Canvas:
        c = _draw_hero_base(skin, skin_d, vest, vest_in, pants, boots, boot_glow, bob, leg_pose, lean, hurt, dead)
        if dead:
            return c
        cx = 16 + lean
        by = 1 + bob
        hx, hy = cx - 4, 6 + by

        # Glowing blue eyes & grin (matching reference 2!)
        if not blink:
            c.rect(hx + 3, hy + 4, 3, 3, eye_b)
            c.px(hx + 4, hy + 5, OUTLINE)
            c.rect(hx + 8, hy + 4, 2, 3, eye_b)
            c.px(hx + 9, hy + 5, OUTLINE)
        else:
            c.line(hx + 3, hy + 5, hx + 5, hy + 5, OUTLINE)
            c.line(hx + 8, hy + 5, hx + 9, hy + 5, OUTLINE)
        c.line(hx + 4, hy + 8, hx + 7, hy + 8, rgb(52, 30, 28))

        # Curly blond top + dark navy sides (matching reference 2!)
        c.rect(hx - 2, hy + 1, 3, 4, hair_navy)
        c.rect(hx - 3, hy, 3, 2, hair_navy)
        c.rect(hx, hy - 3, 11, 5, hair_gold)
        c.rect(hx + 2, hy - 5, 6, 3, hair_gold)
        c.rect(hx + 3, hy - 4, 5, 2, hair_gold_hi)

        orb_outer = rgb(72, 206, 255) if ice_mode else rgb(232, 86, 36)
        orb_inner = rgb(210, 248, 255) if ice_mode else rgb(255, 224, 118)

        # Arms & Magic Staff
        if mode == "cast":
            # Raises staff forward to launch fireball / freezeball
            c.rect(cx - 5, 19 + by, 3, 5, vest)
            c.rect(cx + 4, 17 + by, 6, 3, vest)
            c.line(cx + 9, 25 + by, cx + 15, 11 + by, staff_wood)
            c.line(cx + 10, 25 + by, cx + 16, 11 + by, staff_wood)
            rad = 4 if stage in (1, 2) else 3
            c.circle(cx + 16, 10 + by, rad, orb_outer)
            c.circle(cx + 16, 10 + by, max(1, rad - 2), orb_inner)
        elif mode == "melee":
            c.rect(cx - 5, 19 + by, 3, 5, vest)
            c.rect(cx + 4, 18 + by, 6, 3, vest)
            c.line(cx + 8, 19 + by, cx + 18, 16 + by, staff_wood)
            c.circle(cx + 18, 16 + by, 2, orb_outer)
            if stage in (1, 2):
                c.line(cx + 16, 12 + by, cx + 20, 21 + by, orb_inner)
        else:
            c.rect(cx - 5, 18 + by, 3, 6, vest)
            # Off-hand blue arcane tablet
            c.rect(cx - 8, 21 + by, 4, 5, rgb(28, 38, 66))
            c.rect(cx - 7, 22 + by, 2, 3, boot_glow)
            # Staff held on right
            c.rect(cx + 4, 18 + by, 4, 5, vest)
            c.line(cx + 9, 28 + by, cx + 11, 13 + by, staff_wood)
            c.circle(cx + 11, 11 + by, 3, orb_outer)
            c.circle(cx + 11, 11 + by, 1, orb_inner)

        c.outline()
        return c

    for suffix, ice in (("", False), ("_ice", True)):
        pack_strip(
            [draw_phil(0, ice_mode=ice), draw_phil(1, ice_mode=ice), draw_phil(1, ice_mode=ice, blink=True), draw_phil(0, ice_mode=ice)],
            SPRITES_DIR / f"phil{suffix}_idle.png",
        )
        pack_strip([draw_phil(i % 2, leg_pose=i + 1, lean=1, ice_mode=ice) for i in range(6)], SPRITES_DIR / f"phil{suffix}_run.png")
        pack_strip([draw_phil(leg_pose=7, ice_mode=ice)], SPRITES_DIR / f"phil{suffix}_jump.png")
        pack_strip([draw_phil(leg_pose=8, ice_mode=ice)], SPRITES_DIR / f"phil{suffix}_fall.png")
        pack_strip(
            [
                draw_phil(mode="melee", stage=0, lean=-1, ice_mode=ice),
                draw_phil(mode="melee", stage=1, lean=2, ice_mode=ice),
                draw_phil(mode="melee", stage=2, lean=2, ice_mode=ice),
                draw_phil(mode="idle", ice_mode=ice),
            ],
            SPRITES_DIR / f"phil{suffix}_melee.png",
        )
        pack_strip(
            [
                draw_phil(mode="cast", stage=0, lean=0, ice_mode=ice),
                draw_phil(mode="cast", stage=1, lean=2, ice_mode=ice),
                draw_phil(mode="cast", stage=2, lean=1, ice_mode=ice),
                draw_phil(mode="idle", ice_mode=ice),
            ],
            SPRITES_DIR / f"phil{suffix}_skill.png",
        )
        pack_strip([draw_phil(hurt=True, lean=-2, ice_mode=ice), draw_phil(hurt=True, lean=-1, ice_mode=ice)], SPRITES_DIR / f"phil{suffix}_hurt.png")
        pack_strip([draw_phil(dead=True, ice_mode=ice)], SPRITES_DIR / f"phil{suffix}_death.png")


def build_vic_sprites() -> None:
    skin = rgb(154, 108, 82)
    skin_d = rgb(108, 72, 54)
    hair_brn = rgb(52, 30, 26)
    hair_stripe = rgb(164, 232, 72)  # Green/lime tech accent for "Вик (зеленый)"
    vest = rgb(64, 88, 62)
    vest_in = rgb(98, 110, 92)
    pants = rgb(44, 72, 52)
    boots = rgb(58, 52, 44)
    boot_glow = rgb(138, 240, 88)
    goggle_rim = rgb(116, 62, 36)
    goggle_lens = rgb(174, 246, 86)
    gauntlet = rgb(68, 66, 54)

    def draw_vic(bob=0, leg_pose=0, lean=0, mode="idle", stage=0, hurt=False, dead=False, scan=False) -> Canvas:
        c = _draw_hero_base(skin, skin_d, vest, vest_in, pants, boots, boot_glow, bob, leg_pose, lean, hurt, dead)
        if dead:
            return c
        cx = 16 + lean
        by = 1 + bob
        hx, hy = cx - 4, 6 + by

        # Knee accent
        c.px(cx + 3, 29 + by, rgb(146, 48, 44))

        # Ponytail + dark brown hair with bright green-lime streak (matching reference 4!)
        c.rect(hx - 4, hy + 1, 4, 5, hair_brn)
        c.rect(hx - 5, hy + 3, 3, 4, hair_brn)
        c.rect(hx - 1, hy - 2, 12, 4, hair_brn)
        c.rect(hx + 2, hy - 2, 4, 2, hair_stripe)
        c.rect(hx + 8, hy - 1, 2, 2, hair_stripe)

        # Iconic huge round goggles with glowing green-yellow scanner lenses!
        lens_c = rgb(232, 255, 168) if scan else goggle_lens
        c.circle(hx + 4, hy + 5, 3, goggle_rim)
        c.circle(hx + 4, hy + 5, 2, lens_c)
        c.circle(hx + 9, hy + 5, 2, goggle_rim)
        c.rect(hx + 8, hy + 4, 3, 3, lens_c)
        # Determined frown
        c.line(hx + 6, hy + 9, hx + 8, hy + 9, rgb(58, 34, 28))

        # Oversized mechanical gauntlet on right arm + tactical glove on left
        if mode == "melee":
            c.rect(cx - 5, 19 + by, 3, 5, vest)
            reach = 9 if stage in (1, 2) else 4
            c.rect(cx + 3, 18 + by, reach, 4, gauntlet)
            c.rect(cx + 3 + reach - 2, 16 + by, 6, 7, gauntlet)
            c.rect(cx + 3 + reach, 18 + by, 3, 3, boot_glow)
            if stage in (1, 2):
                c.circle(cx + 15, 19 + by, 3, rgb(146, 246, 98, 210))
                c.px(cx + 15, 19 + by, rgb(244, 255, 210))
        else:
            # Huge mechanical gauntlet resting ready
            c.rect(cx - 7, 19 + by, 5, 8, gauntlet)
            c.rect(cx - 8, 22 + by, 6, 6, gauntlet)
            c.rect(cx - 6, 24 + by, 2, 2, boot_glow)
            c.rect(cx + 4, 18 + by, 3, 6, vest)
            c.rect(cx + 4, 23 + by, 4, 3, rgb(118, 44, 36))

        c.outline()
        return c

    pack_strip([draw_vic(0), draw_vic(1), draw_vic(1, scan=True), draw_vic(0)], SPRITES_DIR / "vic_idle.png")
    pack_strip([draw_vic(i % 2, leg_pose=i + 1, lean=1) for i in range(6)], SPRITES_DIR / "vic_run.png")
    pack_strip([draw_vic(leg_pose=7)], SPRITES_DIR / "vic_jump.png")
    pack_strip([draw_vic(leg_pose=8)], SPRITES_DIR / "vic_fall.png")
    pack_strip(
        [
            draw_vic(mode="melee", stage=0, lean=-1),
            draw_vic(mode="melee", stage=1, lean=2, scan=True),
            draw_vic(mode="melee", stage=2, lean=2, scan=True),
            draw_vic(mode="idle"),
        ],
        SPRITES_DIR / "vic_melee.png",
    )
    pack_strip([draw_vic(0, scan=True), draw_vic(1, scan=True)], SPRITES_DIR / "vic_skill.png")
    pack_strip([draw_vic(hurt=True, lean=-2), draw_vic(hurt=True, lean=-1)], SPRITES_DIR / "vic_hurt.png")
    pack_strip([draw_vic(dead=True)], SPRITES_DIR / "vic_death.png")


# ---------------------------------------------------------------------------
# BACKVIT (16-bit Dark Fantasy Wooden Automaton Helper)
# ---------------------------------------------------------------------------


def build_backvit_sprites() -> None:
    wood = rgb(146, 90, 48)
    wood_d = rgb(98, 56, 30)
    wood_hi = rgb(176, 118, 68)
    beret = rgb(156, 34, 42)
    beret_d = rgb(104, 20, 28)
    gold = rgb(206, 158, 58)
    feather = rgb(198, 210, 222)
    iron = rgb(88, 96, 108)
    iron_d = rgb(52, 58, 68)
    eye_y = rgb(232, 204, 52)
    tunic = rgb(124, 34, 46)
    strap = rgb(88, 52, 34)

    def draw_backvit(bob=0, jaw_open=False, blink=False, gesture=0, alpha_fade=255) -> Canvas:
        c = Canvas(36, 44)
        cx = 17
        by = 1 + bob

        # Thin articulated wooden/iron legs
        c.rect(cx - 3, 33 + by, 2, 8, iron_d)
        c.rect(cx + 2, 33 + by, 2, 8, iron_d)
        c.rect(cx - 4, 39 + by, 4, 3, wood_d)
        c.rect(cx + 1, 39 + by, 4, 3, wood_d)

        # Tunic body with cross leather strap
        c.rect(cx - 5, 22 + by, 11, 11, tunic)
        c.rect(cx - 4, 23 + by, 9, 9, beret_d)
        c.line(cx - 4, 23 + by, cx + 4, 31 + by, strap)
        c.rect(cx - 2, 20 + by, 5, 3, iron)
        c.px(cx - 1, 21 + by, gold)
        c.px(cx + 2, 21 + by, gold)

        # Articulated arms / wooden hands
        if gesture == 1:
            c.rect(cx - 8, 23 + by, 3, 6, iron_d)
            c.rect(cx + 6, 21 + by, 5, 3, wood)
        else:
            c.rect(cx - 7, 24 + by, 3, 6, iron_d)
            c.rect(cx + 5, 24 + by, 3, 6, iron_d)
            c.rect(cx - 3, 27 + by, 7, 3, wood)  # clasped hands!

        # Iconic tall rectangular wooden head with vertical seam (matching reference 5!)
        hx, hy = cx - 5, 6 + by
        c.rect(hx, hy, 11, 13, wood)
        c.rect(hx, hy, 3, 13, wood_d)
        c.rect(hx + 7, hy + 1, 3, 11, wood_hi)
        c.line(hx + 5, hy + 1, hx + 5, hy + 12, wood_d)  # center wood seam!

        # Wooden hinged jaw
        jy = hy + 13 + (1 if jaw_open else 0)
        c.rect(hx + 2, jy, 7, 2, wood_d)
        if jaw_open:
            c.rect(hx + 3, hy + 12, 5, 1, OUTLINE)

        # Big riveted iron-rimmed tired eyes + blocky eyebrows
        c.rect(hx + 1, hy + 4, 4, 1, iron)
        c.rect(hx + 7, hy + 4, 4, 1, iron)
        c.circle(hx + 3, hy + 8, 2, iron)
        c.circle(hx + 9, hy + 8, 2, iron)
        if not blink:
            c.rect(hx + 2, hy + 8, 3, 2, eye_y)
            c.px(hx + 3, hy + 8, OUTLINE)
            c.rect(hx + 8, hy + 8, 3, 2, eye_y)
            c.px(hx + 9, hy + 8, OUTLINE)
            # Half-lidded tired upper eyelids
            c.rect(hx + 2, hy + 7, 3, 1, iron_d)
            c.rect(hx + 8, hy + 7, 3, 1, iron_d)
        else:
            c.rect(hx + 2, hy + 8, 3, 1, iron_d)
            c.rect(hx + 8, hy + 8, 3, 1, iron_d)

        # Puffy red Renaissance beret + gold trim + cog + pale feather + side ribbon!
        c.ellipse(cx, hy, 9, 4, beret)
        c.rect(hx - 2, hy - 3, 14, 4, beret)
        c.rect(hx - 1, hy - 1, 12, 1, gold)
        # Hanging crimson ribbon on left
        c.rect(hx - 3, hy, 2, 7, beret_d)
        # Gold cog + white feather on right
        c.rect(hx + 10, hy - 2, 3, 3, gold)
        c.ellipse(hx + 14, hy - 3, 3, 2, feather)

        c.outline()

        if alpha_fade < 255:
            for i in range(3, len(c.buf), 4):
                if c.buf[i] > 0:
                    c.buf[i] = int(c.buf[i] * (alpha_fade / 255.0))
        return c

    pack_strip([draw_backvit(0), draw_backvit(1), draw_backvit(1, blink=True), draw_backvit(0)], SPRITES_DIR / "backvit_idle.png")
    pack_strip(
        [
            draw_backvit(0, jaw_open=True, gesture=1),
            draw_backvit(1, jaw_open=False, gesture=0),
            draw_backvit(0, jaw_open=True, gesture=1),
            draw_backvit(0, jaw_open=False, gesture=0),
        ],
        SPRITES_DIR / "backvit_talk.png",
    )
    pack_strip(
        [draw_backvit(alpha_fade=80), draw_backvit(alpha_fade=150), draw_backvit(alpha_fade=220), draw_backvit(alpha_fade=255)],
        SPRITES_DIR / "backvit_appear.png",
    )

    # Dialogue Portrait (44x44)
    p = Canvas(44, 44, rgb(22, 20, 32))
    # Subtle dark gothic vignette frame
    p.box(0, 0, 44, 44, rgb(92, 80, 102))
    p.box(1, 1, 42, 42, rgb(42, 36, 52))
    # Larger close-up bust of Backvit
    p.rect(12, 14, 20, 22, wood)
    p.rect(12, 14, 5, 22, wood_d)
    p.rect(26, 15, 5, 20, wood_hi)
    p.line(22, 15, 22, 35, wood_d)
    p.rect(15, 36, 14, 5, wood_d)
    # Eyebrows & iron goggles/eyes
    p.rect(13, 20, 7, 2, iron)
    p.rect(24, 20, 7, 2, iron)
    p.circle(16, 26, 4, iron)
    p.circle(28, 26, 4, iron)
    p.rect(14, 26, 5, 3, eye_y)
    p.rect(16, 26, 2, 2, OUTLINE)
    p.rect(26, 26, 5, 3, eye_y)
    p.rect(28, 26, 2, 2, OUTLINE)
    p.rect(13, 24, 7, 2, iron_d)
    p.rect(25, 24, 7, 2, iron_d)
    # Beret
    p.ellipse(22, 12, 15, 6, beret)
    p.rect(10, 12, 24, 2, gold)
    p.rect(7, 13, 3, 11, beret_d)
    p.circle(34, 11, 3, gold)
    p.ellipse(38, 8, 4, 2, feather)
    p.save_png(SPRITES_DIR / "backvit_portrait.png")


# ---------------------------------------------------------------------------
# TRAINING DUMMY MONSTER (44x46 frames, dark fantasy straw+shield+sword+robot legs)
# ---------------------------------------------------------------------------


def build_dummy_sprites() -> None:
    burlap = rgb(148, 126, 86)
    burlap_d = rgb(104, 86, 56)
    burlap_hi = rgb(176, 152, 108)
    wood_head = rgb(138, 112, 74)
    wood_d = rgb(94, 72, 46)
    iron = rgb(78, 88, 98)
    iron_d = rgb(46, 52, 60)
    crimson = rgb(156, 36, 48)
    paint_x = rgb(214, 92, 38)
    shield_o = rgb(196, 82, 40)
    shield_w = rgb(172, 146, 98)
    sword_wood = rgb(124, 88, 56)
    sword_edge = rgb(164, 152, 132)

    def draw_dummy(
        bob=0,
        leg_step=0,
        sword_state="back",  # back, drawing1, drawing2, held, windup, strike, tucked
        guard=False,
        shield_broken=False,
        hurt=False,
        dead=False,
    ) -> Canvas:
        c = Canvas(44, 46)
        if dead:
            # Collapsed burlap & broken wood pile
            c.ellipse(22, 39, 12, 5, burlap_d)
            c.rect(13, 36, 14, 5, burlap)
            c.rect(26, 35, 7, 5, wood_head)
            c.line(15, 38, 23, 34, crimson)
            c.rect(8, 39, 7, 3, iron_d)
            c.outline()
            return c

        cx = 20 + (-2 if hurt else 0)
        by = 2 + bob

        # Sword behind back if still sheathed or drawing
        if sword_state == "back":
            c.line(cx - 7, 6 + by, cx - 2, 15 + by, sword_wood)
            c.line(cx - 8, 7 + by, cx - 3, 16 + by, wood_d)
            c.rect(cx - 9, 6 + by, 4, 2, wood_d)
        elif sword_state == "drawing1":
            c.line(cx - 6, 3 + by, cx - 1, 14 + by, sword_edge)
            c.line(cx - 7, 3 + by, cx - 2, 14 + by, sword_wood)
        elif sword_state == "drawing2":
            c.line(cx + 2, 2 + by, cx + 8, 15 + by, sword_edge)
            c.line(cx + 1, 2 + by, cx + 7, 15 + by, sword_wood)

        # Mechanical steel legs (matching reference 6!)
        lx = -4 + (-2 if leg_step == 1 else 2 if leg_step == 3 else 0)
        rx = 3 + (2 if leg_step == 1 else -2 if leg_step == 3 else 0)
        c.rect(cx + lx, 31 + by, 3, 10, iron)
        c.rect(cx + lx - 1, 40 + by, 5, 3, iron_d)
        c.rect(cx + rx, 31 + by, 3, 10, iron)
        c.rect(cx + rx - 1, 40 + by, 5, 3, iron_d)

        # Straw skirt hem + crimson rope belt
        c.rect(cx - 6, 27 + by, 13, 5, burlap_d)
        c.rect(cx - 7, 30 + by, 15, 2, burlap_hi)
        c.rect(cx - 6, 26 + by, 13, 2, crimson)

        # Burlap torso + painted orange X + 3 crimson cross-stitches (Weak Spot!)
        c.ellipse(cx, 20 + by, 8, 7, burlap)
        c.ellipse(cx - 2, 20 + by, 5, 6, burlap_d)
        # Painted orange X on torso
        c.line(cx - 3, 16 + by, cx + 3, 23 + by, paint_x)
        c.line(cx + 3, 16 + by, cx - 3, 23 + by, paint_x)
        # 3 crimson stitches vertically
        for sy in (16, 19, 22):
            c.line(cx - 1, sy + by, cx + 1, sy + 2 + by, crimson)
            c.line(cx + 1, sy + by, cx - 1, sy + 2 + by, crimson)

        # Wooden bucket head + metal rim (matching reference 6!)
        c.rect(cx - 4, 7 + by, 9, 8, wood_head)
        c.rect(cx - 4, 7 + by, 3, 8, wood_d)
        c.line(cx, 8 + by, cx, 14 + by, wood_d)
        c.rect(cx - 5, 5 + by, 11, 3, iron)
        c.rect(cx - 4, 14 + by, 9, 2, iron_d)

        # Puffy straw arms + sword attack animations
        if sword_state == "held":
            c.rect(cx + 7, 16 + by, 4, 5, burlap)
            c.line(cx + 10, 20 + by, cx + 16, 11 + by, sword_edge)
            c.line(cx + 10, 21 + by, cx + 16, 12 + by, sword_wood)
            c.rect(cx + 9, 19 + by, 3, 2, wood_d)
        elif sword_state == "windup":
            c.rect(cx + 5, 14 + by, 4, 5, burlap)
            c.line(cx + 7, 14 + by, cx + 1, 3 + by, sword_edge)
            c.line(cx + 6, 14 + by, cx, 3 + by, sword_wood)
        elif sword_state == "strike":
            c.rect(cx + 8, 17 + by, 5, 4, burlap)
            c.rect(cx + 12, 18 + by, 10, 2, sword_edge)
            c.rect(cx + 12, 20 + by, 9, 1, sword_wood)
            # Slow heavy slash blur
            for a in range(-4, 6):
                c.px(cx + 19, 18 + by + a, rgb(236, 204, 152, 200))
        else:
            c.rect(cx - 10, 17 + by, 4, 5, burlap)
            c.rect(cx + 7, 17 + by, 4, 5, burlap)

        # Target-painted round shield!
        if not shield_broken:
            if guard:
                # Raised defensively in front of body!
                sx, sy = cx + 9, 20 + by
                c.circle(sx, sy, 8, shield_o)
                c.circle(sx, sy, 6, shield_w)
                c.circle(sx, sy, 4, shield_o)
                c.circle(sx, sy, 2, shield_w)
                c.px(sx, sy, shield_o)
            else:
                # Carried on off-side
                sx, sy = cx - 8, 20 + by
                c.circle(sx, sy, 6, shield_o)
                c.circle(sx, sy, 4, shield_w)
                c.circle(sx, sy, 2, shield_o)

        c.outline()
        return c

    pack_strip([draw_dummy(0, sword_state="back"), draw_dummy(0, sword_state="back")], SPRITES_DIR / "dummy_static.png")
    pack_strip(
        [
            draw_dummy(0, sword_state="back"),
            draw_dummy(0, sword_state="drawing1"),
            draw_dummy(-1, sword_state="drawing2"),
            draw_dummy(0, sword_state="held"),
        ],
        SPRITES_DIR / "dummy_draw.png",
    )
    pack_strip(
        [
            draw_dummy(0, leg_step=0, sword_state="held"),
            draw_dummy(1, leg_step=1, sword_state="held"),
            draw_dummy(0, leg_step=2, sword_state="held"),
            draw_dummy(1, leg_step=3, sword_state="held"),
        ],
        SPRITES_DIR / "dummy_walk.png",
    )
    pack_strip(
        [
            draw_dummy(0, leg_step=0, sword_state="held", shield_broken=True),
            draw_dummy(1, leg_step=1, sword_state="held", shield_broken=True),
            draw_dummy(0, leg_step=2, sword_state="held", shield_broken=True),
            draw_dummy(1, leg_step=3, sword_state="held", shield_broken=True),
        ],
        SPRITES_DIR / "dummy_walk_noshield.png",
    )
    pack_strip(
        [
            draw_dummy(0, sword_state="windup"),
            draw_dummy(-1, sword_state="windup"),
            draw_dummy(0, sword_state="strike"),
            draw_dummy(0, sword_state="strike"),
            draw_dummy(0, sword_state="held"),
        ],
        SPRITES_DIR / "dummy_attack.png",
    )
    pack_strip(
        [
            draw_dummy(0, sword_state="windup", shield_broken=True),
            draw_dummy(-1, sword_state="windup", shield_broken=True),
            draw_dummy(0, sword_state="strike", shield_broken=True),
            draw_dummy(0, sword_state="strike", shield_broken=True),
            draw_dummy(0, sword_state="held", shield_broken=True),
        ],
        SPRITES_DIR / "dummy_attack_noshield.png",
    )
    pack_strip(
        [draw_dummy(0, sword_state="tucked", guard=True), draw_dummy(1, sword_state="tucked", guard=True)],
        SPRITES_DIR / "dummy_guard.png",
    )
    pack_strip([draw_dummy(hurt=True, sword_state="held"), draw_dummy(hurt=False, sword_state="held")], SPRITES_DIR / "dummy_hurt.png")
    pack_strip([draw_dummy(dead=True)], SPRITES_DIR / "dummy_death.png")


# ---------------------------------------------------------------------------
# PROJECTILES, PROPS, ALPINE PARALLAX & RARE MODERN PIPES + HIDDEN MINI-CAMERA
# ---------------------------------------------------------------------------


def build_world_assets() -> None:
    # 1. Crossbow bolt (12x5)
    bolt = Canvas(12, 5)
    bolt.rect(1, 2, 8, 1, rgb(186, 174, 212))
    bolt.rect(8, 1, 3, 3, rgb(224, 166, 255))
    bolt.px(11, 2, rgb(255, 240, 255))
    bolt.px(0, 1, rgb(146, 74, 216))
    bolt.px(0, 3, rgb(146, 74, 216))
    bolt.save_png(SPRITES_DIR / "proj_bolt.png")

    # 2. Fireball (16x16, 4 frames)
    fb_frames = []
    for f in range(4):
        c = Canvas(16, 16)
        c.circle(9, 8, 5, rgb(206, 54, 24))
        c.circle(9, 8, 3, rgb(246, 144, 42))
        c.circle(10, 8, 2, rgb(255, 232, 134))
        for t in range(4):
            c.px(3 - (t + f) % 3, 6 + (t * 2 + f) % 5, rgb(232, 92, 34))
        fb_frames.append(c)
    pack_strip(fb_frames, SPRITES_DIR / "proj_fireball.png")

    # 3. Freezeball (16x16, 4 frames)
    ib_frames = []
    for f in range(4):
        c = Canvas(16, 16)
        c.circle(9, 8, 5, rgb(42, 146, 224))
        c.circle(9, 8, 3, rgb(124, 222, 255))
        c.circle(10, 8, 2, rgb(232, 252, 255))
        # Crystalline shards
        c.px(9, 2 + (f % 2), rgb(186, 242, 255))
        c.px(9, 14 - (f % 2), rgb(186, 242, 255))
        c.px(3, 8 + (1 if f % 2 else -1), rgb(118, 212, 255))
        ib_frames.append(c)
    pack_strip(ib_frames, SPRITES_DIR / "proj_freezeball.png")

    # 4. Animated Medieval Torch (12x24, 4 frames)
    torch_frames = []
    for f in range(4):
        c = Canvas(12, 24)
        c.rect(5, 10, 2, 14, rgb(64, 46, 36))
        c.rect(4, 9, 4, 3, rgb(52, 56, 66))
        jitter = (f % 2) - 1
        c.circle(6 + jitter // 2, 6, 3, rgb(214, 72, 28, 230))
        c.circle(6, 7, 2, rgb(252, 174, 52))
        c.px(6 + (1 if f == 2 else 0), 3, rgb(255, 226, 124))
        torch_frames.append(c)
    pack_strip(torch_frames, TILES_DIR / "torch.png")

    # 5. Rare Modern Industrial Pipe (weathered steel pipe + flange + pressure gauge, 36x48)
    pipe = Canvas(36, 48)
    p_dark = rgb(44, 52, 58)
    p_mid = rgb(68, 80, 88)
    p_hi = rgb(104, 118, 126)
    rust = rgb(108, 62, 42)
    # Vertical pipe segment + 90-deg elbow into stonework
    pipe.rect(10, 8, 8, 40, p_dark)
    pipe.rect(11, 8, 5, 40, p_mid)
    pipe.rect(12, 8, 2, 40, p_hi)
    # Horizontal bend
    pipe.rect(10, 8, 22, 8, p_dark)
    pipe.rect(11, 9, 21, 5, p_mid)
    pipe.rect(12, 10, 20, 2, p_hi)
    # Flanges & bolts
    pipe.rect(8, 22, 12, 3, p_dark)
    pipe.rect(9, 23, 10, 1, p_hi)
    pipe.rect(24, 6, 3, 12, p_dark)
    pipe.rect(25, 7, 1, 10, p_hi)
    # Subtle rust & small analog gauge
    pipe.rect(13, 28, 3, 4, rust)
    pipe.circle(14, 15, 3, p_dark)
    pipe.circle(14, 15, 2, rgb(186, 192, 182))
    pipe.px(15, 14, rgb(172, 42, 42))
    pipe.outline()
    pipe.save_png(TILES_DIR / "modern_pipe.png")

    # 6. Hidden Easter Egg Mini-Camera (10x8, 2 frames: idle vs tiny dim red LED blink)
    cam_frames = []
    for led_on in (False, True):
        c = Canvas(10, 8)
        # Bracket mount
        c.rect(0, 1, 2, 5, rgb(34, 38, 46))
        c.line(2, 3, 4, 4, rgb(44, 48, 58))
        # Tiny matte surveillance body
        c.rect(3, 2, 6, 4, rgb(32, 36, 44))
        c.rect(4, 2, 4, 1, rgb(56, 62, 74))
        # Glass micro-lens
        c.rect(8, 3, 2, 2, rgb(22, 36, 52))
        c.px(9, 3, rgb(86, 134, 168))
        # Barely perceptible 1px dark red blink
        if led_on:
            c.px(6, 4, rgb(178, 32, 36))
        cam_frames.append(c)
    pack_strip(cam_frames, TILES_DIR / "hidden_camera.png")

    # 7. Ground Stone Tile (32x32, snow-dusted dark alpine cobblestone)
    tile = Canvas(32, 32, rgb(34, 36, 48))
    rng = random.Random(42)
    # Stone bricks
    for row in range(4):
        y0 = row * 8
        offset = 8 if row % 2 else 0
        for col in range(-1, 3):
            x0 = col * 16 + offset
            shade = rng.randint(-5, 6)
            bc = rgb(44 + shade, 46 + shade, 58 + shade)
            tile.rect(x0 + 1, y0 + 1, 14, 6, bc)
            tile.rect(x0 + 1, y0 + 1, 14, 1, rgb(64 + shade, 68 + shade, 82 + shade))
    # Top frost/snow dusting
    for x in range(32):
        h = 2 + ((x * 7) % 3)
        tile.rect(x, 0, 1, h, rgb(172, 186, 206))
        tile.px(x, 0, rgb(214, 224, 238))
    tile.save_png(TILES_DIR / "alpine_ground.png")

    # 8. Parallax Sky (480x270)
    sky = Canvas(480, 270)
    for y in range(270):
        t = y / 270.0
        r = int(11 + 22 * t)
        g = int(13 + 22 * t)
        b = int(26 + 34 * t)
        sky.rect(0, y, 480, 1, rgb(r, g, b))
    # Stars
    srng = random.Random(77)
    for _ in range(55):
        sx = srng.randint(4, 475)
        sy = srng.randint(4, 120)
        br = srng.randint(120, 210)
        sky.px(sx, sy, rgb(br, br, min(255, br + 25), 180))
    # Pale dark-fantasy crescent moon
    sky.circle(386, 48, 16, rgb(216, 222, 236, 220))
    sky.circle(392, 44, 14, rgb(15, 18, 33))
    sky.save_png(TILES_DIR / "parallax_sky.png")

    # 9. Parallax Far Alpine Mountains (480x160, seamless loop)
    m_far = Canvas(480, 160)
    peaks = [(0, 110), (55, 42), (110, 96), (175, 24), (240, 88), (305, 36), (365, 92), (425, 46), (480, 110)]
    for x in range(480):
        for i in range(len(peaks) - 1):
            x0, y0 = peaks[i]
            x1, y1 = peaks[i + 1]
            if x0 <= x <= x1:
                t = (x - x0) / max(1, (x1 - x0))
                ridge_y = int(y0 + (y1 - y0) * t + math.sin(x * 0.14) * 3)
                m_far.rect(x, ridge_y, 1, 160 - ridge_y, rgb(28, 32, 50))
                # Snow cap near summits
                if ridge_y < 68:
                    snow_h = max(2, (68 - ridge_y) // 3)
                    m_far.rect(x, ridge_y, 1, snow_h, rgb(124, 138, 164))
                    m_far.px(x, ridge_y, rgb(172, 186, 210))
                break
    m_far.save_png(TILES_DIR / "parallax_mountains.png")

    # 10. Parallax Mid Alpine Pine Forest & Castle Silhouette (480x110)
    pines = Canvas(480, 110)
    # Distant ruined dark-fantasy fortress silhouette
    pines.rect(206, 36, 28, 74, rgb(20, 22, 34))
    pines.rect(202, 28, 10, 82, rgb(20, 22, 34))
    pines.rect(230, 32, 10, 78, rgb(20, 22, 34))
    pines.rect(202, 25, 3, 3, rgb(20, 22, 34))
    pines.rect(209, 25, 3, 3, rgb(20, 22, 34))
    pines.px(206, 42, rgb(228, 146, 62))  # tiny distant warm window!
    pines.px(234, 46, rgb(228, 146, 62))

    # Jagged pine silhouettes
    prng = random.Random(99)
    for x in range(0, 480, 14):
        h = prng.randint(36, 68)
        top_y = 110 - h
        for row in range(h):
            half_w = max(1, int((row / h) * 9) + (row % 5 == 0))
            pines.rect(x - half_w, top_y + row, half_w * 2, 1, rgb(18, 24, 34))
    pines.save_png(TILES_DIR / "parallax_pines.png")


# ---------------------------------------------------------------------------
# 16-BIT RETRO WAV SFX GENERATOR
# ---------------------------------------------------------------------------


def _write_wav(path: Path, samples: list[float], rate: int = 22050) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(rate)
        frames = bytearray()
        for s in samples:
            val = int(max(-1.0, min(1.0, s)) * 32767)
            frames.extend(struct.pack("<h", val))
        wf.writeframes(bytes(frames))


def build_sfx() -> None:
    rate = 22050
    rng = random.Random(1337)

    def gen(duration: float, fn) -> list[float]:
        n = int(rate * duration)
        return [fn(i / rate, i / max(1, n - 1)) for i in range(n)]

    # Menu move & confirm
    _write_wav(SFX_DIR / "ui_move.wav", gen(0.06, lambda t, u: 0.25 * (1 - u) * math.sin(2 * math.pi * (420 + 180 * u) * t)))
    _write_wav(SFX_DIR / "ui_select.wav", gen(0.14, lambda t, u: 0.30 * (1 - u) * (1 if math.sin(2 * math.pi * (520 if u < 0.45 else 780) * t) >= 0 else -1)))

    # Melee swoosh
    _write_wav(
        SFX_DIR / "melee.wav",
        gen(0.13, lambda t, u: 0.32 * (1 - u) * (0.65 * rng.uniform(-1, 1) + 0.35 * math.sin(2 * math.pi * (280 - 190 * u) * t))),
    )
    # Heavy sword slash (Art reward)
    _write_wav(
        SFX_DIR / "sword_heavy.wav",
        gen(0.20, lambda t, u: 0.40 * (1 - u) * (0.5 * rng.uniform(-1, 1) + 0.5 * math.sin(2 * math.pi * (380 - 260 * u) * t))),
    )
    # Crossbow twang
    _write_wav(
        SFX_DIR / "crossbow.wav",
        gen(0.10, lambda t, u: 0.30 * (1 - u) ** 1.4 * math.sin(2 * math.pi * (860 - 520 * u) * t)),
    )
    # Fireball cast
    _write_wav(
        SFX_DIR / "fireball.wav",
        gen(0.28, lambda t, u: 0.36 * (1 - u * 0.85) * (0.55 * rng.uniform(-1, 1) + 0.45 * math.sin(2 * math.pi * (220 - 120 * u) * t))),
    )
    # Freezeball cast (crystalline shimmer)
    _write_wav(
        SFX_DIR / "freezeball.wav",
        gen(0.28, lambda t, u: 0.32 * (1 - u) * (0.5 * math.sin(2 * math.pi * (1120 - 300 * u) * t) + 0.5 * math.sin(2 * math.pi * (1680 + 200 * u) * t))),
    )
    # Hit thud
    _write_wav(
        SFX_DIR / "hit.wav",
        gen(0.11, lambda t, u: 0.38 * (1 - u) * (0.5 * rng.uniform(-1, 1) + 0.5 * math.sin(2 * math.pi * (170 - 110 * u) * t))),
    )
    # Crit weakspot hit (Vic)
    _write_wav(
        SFX_DIR / "crit.wav",
        gen(0.18, lambda t, u: 0.38 * (1 - u) * math.sin(2 * math.pi * (640 + 480 * u) * t)),
    )
    # Shield block clank
    _write_wav(
        SFX_DIR / "shield_block.wav",
        gen(0.15, lambda t, u: 0.34 * (1 - u) ** 1.3 * (math.sin(2 * math.pi * 620 * t) * 0.6 + math.sin(2 * math.pi * 945 * t) * 0.4)),
    )
    # Shield break shatter
    _write_wav(
        SFX_DIR / "shield_break.wav",
        gen(0.26, lambda t, u: 0.42 * (1 - u) * (0.7 * rng.uniform(-1, 1) + 0.3 * math.sin(2 * math.pi * (500 - 350 * u) * t))),
    )
    # Jump
    _write_wav(SFX_DIR / "jump.wav", gen(0.10, lambda t, u: 0.22 * (1 - u) * math.sin(2 * math.pi * (240 + 320 * u) * t)))
    # Dialogue voice blip (Backvit woody knock)
    _write_wav(SFX_DIR / "talk_blip.wav", gen(0.045, lambda t, u: 0.22 * (1 - u) * math.sin(2 * math.pi * (310 - 80 * u) * t)))
    # Victory fanfare
    notes = [(0.0, 523.25), (0.12, 659.25), (0.24, 783.99), (0.38, 1046.5)]

    def victory_fn(t: float, u: float) -> float:
        freq = notes[0][1]
        for start, f in notes:
            if t >= start:
                freq = f
        return 0.28 * (1.0 - u * 0.6) * (0.7 * math.sin(2 * math.pi * freq * t) + 0.3 * math.sin(2 * math.pi * freq * 2 * t))

    _write_wav(SFX_DIR / "victory.wav", gen(0.65, victory_fn))
    # New v0.1.0 Sewers SFX
    _write_wav(
        SFX_DIR / "pipe_repair.wav",
        gen(0.16, lambda t, u: 0.30 * (1 - u) * (0.6 * math.sin(2 * math.pi * 740 * t) + 0.4 * math.sin(2 * math.pi * 1180 * t))),
    )
    _write_wav(
        SFX_DIR / "rat_bite.wav",
        gen(0.11, lambda t, u: 0.34 * (1 - u) * (0.6 * rng.uniform(-1, 1) + 0.4 * math.sin(2 * math.pi * (520 - 300 * u) * t))),
    )
    _write_wav(
        SFX_DIR / "tongue_whip.wav",
        gen(0.19, lambda t, u: 0.36 * (1 - u) * (0.45 * rng.uniform(-1, 1) + 0.55 * math.sin(2 * math.pi * (240 + 680 * u) * t))),
    )
    _write_wav(
        SFX_DIR / "lizard_drop.wav",
        gen(0.32, lambda t, u: 0.46 * (1 - u) * (0.55 * rng.uniform(-1, 1) + 0.45 * math.sin(2 * math.pi * (120 - 75 * u) * t))),
    )

    # Dedicated Level Complete 16-bit triumphant chord fanfare (1.15s)
    lc_steps = [
        (0.00, (392.00, 493.88)),  # G4 + B4
        (0.14, (440.00, 554.37)),  # A4 + C#5
        (0.28, (493.88, 659.25)),  # B4 + E5
        (0.44, (587.33, 739.99)),  # D5 + F#5
        (0.60, (659.25, 987.77)),  # E5 + B5 (heroic resolution!)
    ]

    def level_complete_fn(t: float, u: float) -> float:
        pair = lc_steps[0][1]
        step_t = 0.0
        for st, freqs in lc_steps:
            if t >= st:
                pair = freqs
                step_t = t - st
        env = min(1.0, step_t * 35.0) * (1.0 - max(0.0, (u - 0.55) / 0.45) * 0.78)
        f1, f2 = pair
        sq1 = 1.0 if math.sin(2 * math.pi * f1 * t) >= 0 else -1.0
        sq2 = 1.0 if math.sin(2 * math.pi * f2 * t) >= 0 else -1.0
        return 0.24 * env * (0.45 * sq1 + 0.35 * sq2 + 0.20 * math.sin(2 * math.pi * f1 * 0.5 * t))

    _write_wav(SFX_DIR / "level_complete.wav", gen(1.15, level_complete_fn))

    # Dedicated Defeat / Game Over 16-bit dark-fantasy descending jingle (1.10s)
    def_steps = [
        (0.00, 329.63),  # E4
        (0.20, 311.13),  # D#4
        (0.40, 293.66),  # D4
        (0.60, 246.94),  # B3
        (0.78, 164.81),  # E3 (heavy low finish)
    ]

    def defeat_fn(t: float, u: float) -> float:
        freq = def_steps[0][1]
        step_t = 0.0
        for st, f in def_steps:
            if t >= st:
                freq = f
                step_t = t - st
        env = min(1.0, step_t * 28.0) * (1.0 - max(0.0, (u - 0.65) / 0.35) * 0.85)
        vib = 1.0 + 0.012 * math.sin(2 * math.pi * 5.5 * t)
        s = math.sin(2 * math.pi * freq * vib * t)
        saw = 2.0 * ((freq * vib * t) % 1.0) - 1.0
        return 0.26 * env * (0.60 * s + 0.40 * saw)

    _write_wav(SFX_DIR / "defeat.wav", gen(1.10, defeat_fn))

    # Grand celebratory Level-Up 16-bit fanfare (1.65s): shimmering rapid arpeggio + brassy heroic chord + bell shimmer!
    lu_steps = [
        (0.00, (523.25, 261.63)),   # C5 + C4
        (0.09, (659.25, 329.63)),   # E5 + E4
        (0.18, (783.99, 392.00)),   # G5 + G4
        (0.27, (1046.50, 523.25)),  # C6 + C5
        (0.38, (987.77, 493.88)),   # B5 + B4
        (0.50, (1174.66, 587.33)),  # D6 + D5
        (0.64, (1318.51, 659.25)),  # E6 + E5
        (0.80, (1567.98, 783.99)),  # G6 + G5 (triumphant radiant sustain!)
    ]

    def level_up_fn(t: float, u: float) -> float:
        pair = lu_steps[0][1]
        st = 0.0
        for start, freqs in lu_steps:
            if t >= start:
                pair = freqs
                st = t - start
        env = min(1.0, st * 45.0) * (1.0 - max(0.0, (u - 0.52) / 0.48) * 0.85)
        f1, f2 = pair
        sq = 1.0 if math.sin(2 * math.pi * f1 * t) >= 0 else -1.0
        tri = 2.0 * abs(2.0 * ((f2 * t) % 1.0) - 1.0) - 1.0
        bell = math.sin(2 * math.pi * f1 * 2.0 * t) * math.exp(-st * 6.0)
        # Radiant C-major chord bed during the finale sustain (t >= 0.80)
        chord = 0.0
        if t >= 0.80:
            ct = t - 0.80
            chord = 0.25 * math.exp(-ct * 1.4) * (
                math.sin(2 * math.pi * 523.25 * t)
                + math.sin(2 * math.pi * 659.25 * t)
                + math.sin(2 * math.pi * 1046.50 * t)
            )
        return 0.23 * env * (0.38 * sq + 0.32 * tri + 0.20 * bell + chord)

    _write_wav(SFX_DIR / "level_up.wav", gen(1.65, level_up_fn))
    _write_wav(
        SFX_DIR / "pickup.wav",
        gen(0.14, lambda t, u: 0.28 * (1 - u) * math.sin(2 * math.pi * (580 + 440 * u) * t)),
    )
    _write_wav(
        SFX_DIR / "sprint_dash.wav",
        gen(0.12, lambda t, u: 0.16 * (1 - u) * (0.65 * rng.uniform(-1, 1) + 0.35 * math.sin(2 * math.pi * (220 + 280 * u) * t))),
    )
    # Level 4 Castle & Jetpack Boss Chase SFX
    _write_wav(
        SFX_DIR / "jetpack_shoot.wav",
        gen(0.13, lambda t, u: 0.30 * (1 - u) * (0.6 * math.sin(2 * math.pi * (960 - 520 * u) * t) + 0.4 * rng.uniform(-1, 1))),
    )
    _write_wav(
        SFX_DIR / "robot_dive.wav",
        gen(0.22, lambda t, u: 0.28 * (1 - u * 0.7) * math.sin(2 * math.pi * (620 - 380 * u) * t)),
    )
    _write_wav(
        SFX_DIR / "boss_assemble.wav",
        gen(0.75, lambda t, u: 0.34 * (0.4 + 0.6 * u) * (0.5 * math.sin(2 * math.pi * (80 + 260 * u) * t) + 0.3 * rng.uniform(-1, 1) + 0.2 * math.sin(2 * math.pi * (160 + 520 * u) * t))),
    )
    _write_wav(
        SFX_DIR / "boss_explode.wav",
        gen(0.95, lambda t, u: 0.46 * (1 - u) * (0.65 * rng.uniform(-1, 1) + 0.35 * math.sin(2 * math.pi * (140 - 100 * u) * t))),
    )
    # Level 5: The Living Quarter SFX (Creep chirp, Karkinos awaken roar, heavy stone claw slam!)
    _write_wav(
        SFX_DIR / "creep_chirp.wav",
        gen(0.20, lambda t, u: 0.24 * (1 - u) * (math.sin(2 * math.pi * (720 + 620 * math.sin(u * math.pi)) * t))),
    )
    _write_wav(
        SFX_DIR / "karkinos_slam.wav",
        gen(0.36, lambda t, u: 0.50 * (1 - u) * (0.60 * rng.uniform(-1, 1) + 0.40 * math.sin(2 * math.pi * (110 - 70 * u) * t))),
    )
    _write_wav(
        SFX_DIR / "karkinos_roar.wav",
        gen(0.68, lambda t, u: 0.38 * (1 - u * 0.65) * (0.45 * rng.uniform(-1, 1) + 0.55 * math.sin(2 * math.pi * (135 - 55 * u) * t))),
    )
    # Level 6: The Shop SFX (coin clink, shop purchase chime, zombie-veggie wet snap!)
    _write_wav(
        SFX_DIR / "coin.wav",
        gen(0.14, lambda t, u: 0.24 * (1 - u) * math.sin(2 * math.pi * (980 if u < 0.35 else 1480) * t)),
    )
    _write_wav(
        SFX_DIR / "shop_buy.wav",
        gen(0.32, lambda t, u: 0.28 * (1 - u * 0.7) * math.sin(2 * math.pi * ((523, 659, 784, 1046)[min(3, int(u * 4))]) * t)),
    )
    _write_wav(
        SFX_DIR / "veggie_bite.wav",
        gen(0.16, lambda t, u: 0.30 * (1 - u) * (0.55 * rng.uniform(-1, 1) + 0.45 * math.sin(2 * math.pi * (280 - 150 * u) * t))),
    )
    # Level 7: The Bridge SFX (Phil Lv.3 Energyball zap, Piggy Bank tentacle whip, massive 50 HP sit-slam, toll gate!)
    _write_wav(
        SFX_DIR / "energyball.wav",
        gen(0.24, lambda t, u: 0.32 * (1 - u * 0.75) * (0.55 * math.sin(2 * math.pi * (880 + 520 * math.sin(u * 14)) * t) + 0.45 * rng.uniform(-1, 1))),
    )
    _write_wav(
        SFX_DIR / "piggy_whip.wav",
        gen(0.22, lambda t, u: 0.38 * (1 - u) * (0.65 * rng.uniform(-1, 1) + 0.35 * math.sin(2 * math.pi * (420 - 290 * u) * t))),
    )
    _write_wav(
        SFX_DIR / "piggy_slam.wav",
        gen(0.45, lambda t, u: 0.56 * (1 - u) * (0.55 * rng.uniform(-1, 1) + 0.45 * math.sin(2 * math.pi * (95 - 60 * u) * t))),
    )
    _write_wav(
        SFX_DIR / "bridge_gate.wav",
        gen(0.48, lambda t, u: 0.34 * (1 - u * 0.6) * (0.6 * math.sin(2 * math.pi * (240 + 180 * u) * t) + 0.4 * math.sin(2 * math.pi * (740 if u < 0.4 else 1120) * t))),
    )
    # Level 8: Forest Glade SFX (Vine climbing rustle, Vell glowing bow twang, Carnivorous Tree grab, Morse code beep!)
    _write_wav(
        SFX_DIR / "vine_climb.wav",
        gen(0.11, lambda t, u: 0.16 * (1 - u) * (0.7 * rng.uniform(-1, 1) + 0.3 * math.sin(2 * math.pi * (320 + 180 * u) * t))),
    )
    _write_wav(
        SFX_DIR / "vell_bow.wav",
        gen(0.16, lambda t, u: 0.28 * (1 - u) * (0.65 * math.sin(2 * math.pi * (920 - 440 * u) * t) + 0.35 * rng.uniform(-1, 1))),
    )
    _write_wav(
        SFX_DIR / "tree_grab.wav",
        gen(0.32, lambda t, u: 0.36 * (1 - u * 0.6) * (0.55 * rng.uniform(-1, 1) + 0.45 * math.sin(2 * math.pi * (170 + 110 * math.sin(u * 12)) * t))),
    )
    _write_wav(
        SFX_DIR / "morse_beep.wav",
        gen(0.12, lambda t, u: 0.22 * (1 - u * 0.25) * math.sin(2 * math.pi * 880 * t)),
    )
    # Level 9: The Ravine SFX (Bee stinger dart, Blue pillar crumble, Red pillar swarm alarm, Green checkpoint chime!)
    _write_wav(
        SFX_DIR / "bee_stinger.wav",
        gen(0.10, lambda t, u: 0.22 * (1 - u) * math.sin(2 * math.pi * (1350 - 650 * u) * t)),
    )
    _write_wav(
        SFX_DIR / "pillar_crumble.wav",
        gen(0.32, lambda t, u: 0.36 * (1 - u * 0.5) * (0.65 * rng.uniform(-1, 1) + 0.35 * math.sin(2 * math.pi * (120 - 55 * u) * t))),
    )
    _write_wav(
        SFX_DIR / "pillar_alarm.wav",
        gen(0.28, lambda t, u: 0.30 * (1 - u * 0.3) * math.sin(2 * math.pi * (520 + 260 * math.sin(u * 18)) * t)),
    )
    _write_wav(
        SFX_DIR / "checkpoint.wav",
        gen(0.24, lambda t, u: 0.24 * (1 - u * 0.6) * (math.sin(2 * math.pi * (523 if u < 0.45 else 784) * t))),
    )
    # Level 10: Unknown Location SFX (Falling through textures glitch tear, Chupacabra sword steal & squeak!)
    _write_wav(
        SFX_DIR / "glitch_fall.wav",
        gen(0.45, lambda t, u: 0.34 * (1 - u * 0.35) * (0.55 * math.sin(2 * math.pi * (620 - 480 * u + 160 * math.sin(u * 40)) * t) + 0.45 * rng.uniform(-1, 1))),
    )
    _write_wav(
        SFX_DIR / "chupa_steal.wav",
        gen(0.22, lambda t, u: 0.30 * (1 - u * 0.4) * math.sin(2 * math.pi * (420 + 680 * u) * t)),
    )
    _write_wav(
        SFX_DIR / "chupa_squeak.wav",
        gen(0.18, lambda t, u: 0.26 * (1 - u * 0.5) * math.sin(2 * math.pi * (780 + 320 * math.sin(u * 14)) * t)),
    )
    # Level 11: The Hidden Village SFX (Stone portal open/enter, Forest Pearl chime, Bridge repair, Butterfly transform!)
    _write_wav(
        SFX_DIR / "portal_open.wav",
        gen(0.55, lambda t, u: 0.28 * (1 - u * 0.3) * (0.6 * math.sin(2 * math.pi * (220 + 540 * u) * t) + 0.4 * math.sin(2 * math.pi * (440 + 880 * u) * t))),
    )
    _write_wav(
        SFX_DIR / "portal_enter.wav",
        gen(0.38, lambda t, u: 0.30 * (1 - u * 0.45) * math.sin(2 * math.pi * (380 + 620 * math.sin(u * math.pi)) * t)),
    )
    _write_wav(
        SFX_DIR / "pearl_chime.wav",
        gen(0.42, lambda t, u: 0.26 * (1 - u * 0.55) * (0.6 * math.sin(2 * math.pi * (880 if u < 0.35 else (1175 if u < 0.7 else 1318)) * t) + 0.4 * math.sin(2 * math.pi * 1760 * t))),
    )
    _write_wav(
        SFX_DIR / "bridge_repair.wav",
        gen(0.24, lambda t, u: 0.28 * (1 - u * 0.5) * (0.65 * math.sin(2 * math.pi * (320 + 420 * u) * t) + 0.35 * rng.uniform(-1, 1) * (1 - u))),
    )
    _write_wav(
        SFX_DIR / "butterfly_poof.wav",
        gen(0.44, lambda t, u: 0.26 * (1 - u * 0.45) * (0.55 * math.sin(2 * math.pi * (660 + 520 * u + 90 * math.sin(u * 26)) * t) + 0.45 * math.sin(2 * math.pi * (990 + 380 * u) * t))),
    )
    # Level 12: Level Editor SFX (Eye petrifying laser zap, crystalline stone petrify hit, Backvit teleport warp!)
    _write_wav(
        SFX_DIR / "eye_shoot.wav",
        gen(0.22, lambda t, u: 0.28 * (1 - u * 0.4) * math.sin(2 * math.pi * (1180 - 620 * u) * t)),
    )
    _write_wav(
        SFX_DIR / "petrify_hit.wav",
        gen(0.36, lambda t, u: 0.34 * (1 - u * 0.45) * (0.55 * math.sin(2 * math.pi * (180 + 80 * (1 - u)) * t) + 0.45 * rng.uniform(-1, 1) * (1 - u))),
    )
    _write_wav(
        SFX_DIR / "teleport_warp.wav",
        gen(0.55, lambda t, u: 0.30 * (1 - u * 0.3) * (0.6 * math.sin(2 * math.pi * (280 + 960 * u + 140 * math.sin(u * 32)) * t) + 0.4 * math.sin(2 * math.pi * (560 + 420 * u) * t))),
    )
    # Level 13 & Achievements SFX (Hidden camera shutter chime, golden achievement fanfare, Mourgarth laugh, cable snare!)
    _write_wav(
        SFX_DIR / "camera_find.wav",
        gen(
            0.42,
            lambda t, u: (
                0.34 * rng.uniform(-1, 1) * (1 - u / 0.08)
                if u < 0.08
                else 0.28 * (1 - u * 0.45) * (0.6 * math.sin(2 * math.pi * (1046 if u < 0.35 else (1318 if u < 0.65 else 1568)) * t) + 0.4 * math.sin(2 * math.pi * 2093 * t))
            ),
        ),
    )
    _write_wav(
        SFX_DIR / "achievement_unlock.wav",
        gen(
            0.72,
            lambda t, u: 0.30 * (1 - u * 0.35) * (
                0.55 * math.sin(2 * math.pi * (523 if u < 0.22 else (659 if u < 0.44 else (784 if u < 0.66 else 1046))) * t)
                + 0.45 * math.sin(2 * math.pi * (784 if u < 0.44 else 1318) * t)
            ),
        ),
    )
    _write_wav(
        SFX_DIR / "mourgarth_laugh.wav",
        gen(
            0.64,
            lambda t, u: 0.32 * (0.4 + 0.6 * abs(math.sin(u * math.pi * 5.0))) * (1 - u * 0.25) * (
                0.65 * math.sin(2 * math.pi * (155 + 65 * math.sin(u * 28.0) - 40 * u) * t)
                + 0.35 * math.sin(2 * math.pi * (310 + 90 * math.sin(u * 28.0)) * t)
            ),
        ),
    )
    _write_wav(
        SFX_DIR / "cable_snare.wav",
        gen(
            0.28,
            lambda t, u: 0.30 * (1 - u * 0.4) * (0.55 * math.sin(2 * math.pi * (240 + 380 * (1 - u)) * t) + 0.45 * rng.uniform(-1, 1) * (1 - u * 0.7)),
        ),
    )
    # Level 14 & Masha Lv.2 SFX (Masha flight whoosh, guitar lifesteal chord, red mouth beam, amber crystal seal, floor shatter!)
    _write_wav(
        SFX_DIR / "masha_fly.wav",
        gen(0.32, lambda t, u: 0.25 * (1 - u * 0.4) * (0.6 * math.sin(2 * math.pi * (520 + 480 * u) * t) + 0.4 * math.sin(2 * math.pi * (780 + 320 * u) * t))),
    )
    _write_wav(
        SFX_DIR / "guitar_drain.wav",
        gen(0.42, lambda t, u: 0.30 * (1 - u * 0.35) * (0.5 * math.sin(2 * math.pi * 220 * t) + 0.3 * math.sin(2 * math.pi * 330 * t) + 0.2 * math.sin(2 * math.pi * (440 - 110 * u) * t))),
    )
    _write_wav(
        SFX_DIR / "red_beam.wav",
        gen(0.75, lambda t, u: 0.34 * (1 - u * 0.2) * (0.65 * math.sin(2 * math.pi * (190 + 420 * (1 - u) + 60 * math.sin(u * 40)) * t) + 0.35 * rng.uniform(-1, 1) * 0.45)),
    )
    _write_wav(
        SFX_DIR / "amber_seal.wav",
        gen(0.58, lambda t, u: 0.30 * (1 - u * 0.4) * (0.55 * math.sin(2 * math.pi * (740 + 440 * u) * t) + 0.45 * math.sin(2 * math.pi * (1110 - 220 * u) * t))),
    )
    _write_wav(
        SFX_DIR / "floor_shatter.wav",
        gen(0.72, lambda t, u: 0.38 * (1 - u * 0.35) * (0.55 * rng.uniform(-1, 1) * (1 - u * 0.4) + 0.45 * math.sin(2 * math.pi * (110 - 65 * u) * t))),
    )
    _write_wav(
        SFX_DIR / "time_freeze.wav",
        gen(0.48, lambda t, u: 0.30 * (1 - u * 0.35) * (0.6 * math.sin(2 * math.pi * (960 - 520 * u) * t) + 0.4 * math.sin(2 * math.pi * (1440 - 720 * u) * t))),
    )
    _write_wav(
        SFX_DIR / "time_haste.wav",
        gen(0.36, lambda t, u: 0.28 * (1 - u * 0.35) * (0.55 * math.sin(2 * math.pi * (420 + 680 * u) * t) + 0.45 * math.sin(2 * math.pi * (840 + 420 * u) * t))),
    )
    # Level 15 Communication Tower SFX (TV teleport static, remote click, TV fire, trap glass lock, delete glitch, projectile immune ping!)
    _write_wav(
        SFX_DIR / "tv_teleport.wav",
        gen(0.28, lambda t, u: 0.30 * (1 - u * 0.45) * (0.65 * rng.uniform(-1, 1) * (0.6 + 0.4 * math.sin(u * 40)) + 0.35 * math.sin(2 * math.pi * (380 + 620 * u) * t))),
    )
    _write_wav(
        SFX_DIR / "tv_remote.wav",
        gen(0.18, lambda t, u: 0.30 * (1 - u * 0.5) * (0.7 * math.sin(2 * math.pi * (1120 if u < 0.45 else 1480) * t) + 0.3 * rng.uniform(-1, 1) * 0.3)),
    )
    _write_wav(
        SFX_DIR / "tv_fire.wav",
        gen(0.42, lambda t, u: 0.28 * (1 - u * 0.4) * (0.55 * rng.uniform(-1, 1) + 0.45 * math.sin(2 * math.pi * (190 + 210 * u) * t))),
    )
    _write_wav(
        SFX_DIR / "tv_trap.wav",
        gen(0.45, lambda t, u: 0.30 * (1 - u * 0.35) * (0.6 * math.sin(2 * math.pi * (620 - 340 * u) * t) + 0.4 * rng.uniform(-1, 1) * 0.4)),
    )
    _write_wav(
        SFX_DIR / "tv_delete.wav",
        gen(0.40, lambda t, u: 0.32 * (1 - u * 0.3) * (0.55 * math.sin(2 * math.pi * (540 - 440 * u) * t) + 0.45 * rng.uniform(-1, 1) * (1 - u * 0.3))),
    )
    _write_wav(
        SFX_DIR / "tv_immune.wav",
        gen(0.16, lambda t, u: 0.26 * (1 - u * 0.6) * (0.7 * math.sin(2 * math.pi * 1680 * t) + 0.3 * math.sin(2 * math.pi * 840 * t))),
    )
    # Level 16 Fuel mine SFX (scorpion beam, centipede spit, minecart rumble, fuel gurgle, crystal chime, double-jump whoosh!)
    _write_wav(
        SFX_DIR / "scorpion_beam.wav",
        gen(0.55, lambda t, u: 0.32 * (1 - u * 0.25) * (0.6 * math.sin(2 * math.pi * (260 + 900 * u) * t) + 0.4 * math.sin(2 * math.pi * (520 + 300 * u) * t) + 0.15 * rng.uniform(-1, 1))),
    )
    _write_wav(
        SFX_DIR / "scorpion_spit.wav",
        gen(0.34, lambda t, u: 0.30 * (1 - u * 0.5) * (0.55 * rng.uniform(-1, 1) * (1 - u) + 0.45 * math.sin(2 * math.pi * (180 - 90 * u) * t))),
    )
    _write_wav(
        SFX_DIR / "cart_ride.wav",
        gen(0.60, lambda t, u: 0.26 * (0.5 * math.sin(2 * math.pi * 70 * t) * (0.6 + 0.4 * math.sin(u * 60)) + 0.5 * rng.uniform(-1, 1) * 0.35 * (1 - u * 0.3))),
    )
    _write_wav(
        SFX_DIR / "fuel_fill.wav",
        gen(0.30, lambda t, u: 0.26 * (0.65 * math.sin(2 * math.pi * (300 + 160 * math.sin(u * 22)) * t) + 0.35 * math.sin(2 * math.pi * 620 * t))),
    )
    _write_wav(
        SFX_DIR / "crystal_chime.wav",
        gen(0.42, lambda t, u: 0.28 * (1 - u * 0.65) * (0.5 * math.sin(2 * math.pi * 1320 * t) + 0.3 * math.sin(2 * math.pi * 1980 * t) + 0.2 * math.sin(2 * math.pi * 2640 * t))),
    )
    _write_wav(
        SFX_DIR / "double_jump.wav",
        gen(0.22, lambda t, u: 0.26 * (1 - u * 0.5) * (0.6 * math.sin(2 * math.pi * (480 + 760 * u) * t) + 0.4 * math.sin(2 * math.pi * (960 + 500 * u) * t))),
    )
    _write_wav(
        SFX_DIR / "pickaxe_clink.wav",
        gen(0.16, lambda t, u: 0.30 * (1 - u * 0.7) * (0.65 * math.sin(2 * math.pi * (1860 - 420 * u) * t) + 0.35 * rng.uniform(-1, 1) * (1 - u))),
    )
    # Level 17 The edge of the map SFX (Trash Monster magnet hum, wheel-charge engine rev, rapid fireball burst, scrap collapse, hover-aircraft!)
    _write_wav(
        SFX_DIR / "magnet_pull.wav",
        gen(0.55, lambda t, u: 0.30 * (0.6 * math.sin(2 * math.pi * (240 + 480 * math.sin(u * 14)) * t) + 0.4 * math.sin(2 * math.pi * (620 + 220 * u) * t))),
    )
    _write_wav(
        SFX_DIR / "wheel_rev.wav",
        gen(0.48, lambda t, u: 0.30 * (0.55 * math.sin(2 * math.pi * (75 + 145 * u) * t) + 0.45 * rng.uniform(-1, 1) * 0.45)),
    )
    _write_wav(
        SFX_DIR / "trash_fire.wav",
        gen(0.18, lambda t, u: 0.28 * (1 - u * 0.6) * (0.6 * rng.uniform(-1, 1) + 0.4 * math.sin(2 * math.pi * (380 - 200 * u) * t))),
    )
    _write_wav(
        SFX_DIR / "trash_crash.wav",
        gen(0.65, lambda t, u: 0.34 * (1 - u * 0.4) * (0.65 * rng.uniform(-1, 1) + 0.35 * math.sin(2 * math.pi * (120 - 70 * u) * t))),
    )
    _write_wav(
        SFX_DIR / "aircraft_fly.wav",
        gen(0.50, lambda t, u: 0.24 * (0.55 * math.sin(2 * math.pi * (150 + 210 * u) * t) + 0.45 * rng.uniform(-1, 1) * 0.25)),
    )
    _write_wav(
        SFX_DIR / "stealth_cloak.wav",
        gen(0.28, lambda t, u: 0.24 * (1 - u * 0.5) * (0.65 * rng.uniform(-1, 1) * (0.4 + 0.6 * math.sin(u * math.pi)) + 0.35 * math.sin(2 * math.pi * (860 - 440 * u) * t))),
    )
    _write_wav(
        SFX_DIR / "coin_bounce.wav",
        gen(0.08, lambda t, u: 0.16 * (1 - u * 0.85) * (0.65 * math.sin(2 * math.pi * (1620 + 280 * u) * t) + 0.35 * math.sin(2 * math.pi * 2440 * t))),
    )
    _write_wav(
        SFX_DIR / "rocket_whoosh.wav",
        gen(0.28, lambda t, u: 0.24 * (1 - u * 0.45) * (0.65 * rng.uniform(-1, 1) + 0.35 * math.sin(2 * math.pi * (460 - 240 * u) * t))),
    )
    _write_wav(
        SFX_DIR / "exo_crash.wav",
        gen(0.75, lambda t, u: 0.36 * (1 - u * 0.35) * (0.7 * rng.uniform(-1, 1) + 0.3 * math.sin(2 * math.pi * (110 - 65 * u) * t))),
    )


def build_all() -> None:
    from tools.bridge_sprites import build_bridge_assets
    from tools.build_music import build_all_music
    from tools.castle_sprites import build_castle_tiles, build_flying_robot_sprites, build_hecatoncheir_sprites
    from tools.comeback_sprites import build_comeback_assets
    from tools.editor_sprites import build_editor_assets
    from tools.farm_sprites import build_farm_tiles, build_farmer_sprites, build_robot_sprites
    from tools.filhdor_sprites import build_filhdor_assets, build_grown_creep_sprite
    from tools.forest_sprites import build_forest_assets
    from tools.hero_sprites import build_art_v3, build_kira_v3, build_masha_v3, build_phil_v3, build_vic_v3
    from tools.junk_sprites import build_junk_assets
    from tools.lair_sprites import build_lair_assets
    from tools.mine_sprites import build_mine_assets
    from tools.mothership_sprites import build_mothership_assets
    from tools.quarter_sprites import build_creep_sprites, build_karkinos_sprites, build_quarter_tiles
    from tools.ravine_sprites import build_ravine_assets
    from tools.ruins_sprites import build_ruins_assets
    from tools.sewer_sprites import build_lizard_sprites, build_robo_rat_sprites, build_sewer_tiles
    from tools.shop_sprites import build_shop_tiles, build_veggie_sprites
    from tools.spb_sprites import build_spb_assets
    from tools.throne_sprites import build_throne_assets
    from tools.tower_sprites import build_lena_sprites, build_tower_assets
    from tools.village_sprites import build_village_assets
    from tools.void_sprites import build_void_assets

    build_art_v3(Canvas, pack_strip, SPRITES_DIR)
    build_kira_v3(Canvas, pack_strip, SPRITES_DIR)
    build_phil_v3(Canvas, pack_strip, SPRITES_DIR)
    build_vic_v3(Canvas, pack_strip, SPRITES_DIR)
    build_masha_v3(Canvas, pack_strip, SPRITES_DIR)
    build_backvit_sprites()
    build_dummy_sprites()
    build_robo_rat_sprites(Canvas, pack_strip, SPRITES_DIR)
    build_lizard_sprites(Canvas, pack_strip, SPRITES_DIR)
    build_farmer_sprites(Canvas, pack_strip, SPRITES_DIR)
    build_robot_sprites(Canvas, pack_strip, SPRITES_DIR)
    build_flying_robot_sprites(Canvas, pack_strip, SPRITES_DIR)
    build_hecatoncheir_sprites(Canvas, pack_strip, SPRITES_DIR)
    build_creep_sprites(Canvas, pack_strip, SPRITES_DIR)
    build_karkinos_sprites(Canvas, pack_strip, SPRITES_DIR, TILES_DIR)
    build_world_assets()
    build_sewer_tiles(Canvas, pack_strip, TILES_DIR)
    build_farm_tiles(Canvas, pack_strip, TILES_DIR)
    build_castle_tiles(Canvas, pack_strip, SPRITES_DIR, TILES_DIR)
    build_quarter_tiles(Canvas, pack_strip, TILES_DIR)
    build_veggie_sprites(Canvas, pack_strip, SPRITES_DIR)
    build_shop_tiles(Canvas, pack_strip, TILES_DIR)
    build_bridge_assets(Canvas, pack_strip, SPRITES_DIR, TILES_DIR)
    build_forest_assets(Canvas, pack_strip, SPRITES_DIR, TILES_DIR)
    build_ravine_assets(Canvas, pack_strip, SPRITES_DIR)
    build_void_assets(Canvas, pack_strip, SPRITES_DIR, TILES_DIR)
    build_village_assets(Canvas, pack_strip, SPRITES_DIR, TILES_DIR)
    build_editor_assets(Canvas, pack_strip, SPRITES_DIR, TILES_DIR)
    build_throne_assets(Canvas, pack_strip, SPRITES_DIR, TILES_DIR)
    build_lair_assets(Canvas, pack_strip, SPRITES_DIR, TILES_DIR)
    build_lena_sprites(Canvas, pack_strip, SPRITES_DIR)
    build_tower_assets(Canvas, pack_strip, SPRITES_DIR, TILES_DIR)
    build_mine_assets(Canvas, pack_strip, SPRITES_DIR, TILES_DIR)
    build_junk_assets(Canvas, pack_strip, SPRITES_DIR, TILES_DIR)
    build_spb_assets(Canvas, pack_strip, SPRITES_DIR, TILES_DIR)
    build_comeback_assets(Canvas, pack_strip, SPRITES_DIR, TILES_DIR)
    build_mothership_assets(Canvas, pack_strip, SPRITES_DIR, TILES_DIR)
    build_filhdor_assets(Canvas, pack_strip, TILES_DIR)
    build_grown_creep_sprite(Canvas, pack_strip, SPRITES_DIR)
    build_ruins_assets(Canvas, pack_strip, TILES_DIR)
    build_sfx()
    build_all_music(ROOT / "assets" / "music")
    print(f"Generated v0.25.0 assets & 16-bit BGM in {ROOT / 'assets'}")


if __name__ == "__main__":
    build_all()
