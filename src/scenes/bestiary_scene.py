"""Enemy Encyclopedia (Bestiary) tab inside the Player Profile.

Displays all 25 enemies and bosses in chronological campaign order (Levels 1–25).
Unmet enemies from future levels appear as dark silhouettes of their real sprite
with a bold white '?' stamped right over their body!
"""

from __future__ import annotations

import math
from typing import Dict, List

import pygame

from src.core.settings import PALETTE, SPRITES_DIR, UI_SCALE, VIRTUAL_HEIGHT, VIRTUAL_WIDTH
from src.data.bestiary import BESTIARY_ENTRIES, BestiaryEntry, is_bestiary_entry_unlocked
from src.scenes.base import Scene
from src.ui.widgets import draw_menu_button, draw_panel, scale_rect


def _build_possessed_citizen_preview() -> List[pygame.Surface]:
    """Builds 2 crisp procedural preview frames for the Possessed Petersburg Citizen (Level 25)."""
    frames: List[pygame.Surface] = []
    for f_idx in range(2):
        surf = pygame.Surface((48, 54), pygame.SRCALPHA)
        bob = 0 if f_idx == 0 else -2
        cx = 24
        # Classic Petersburg coat, beret/hat & glowing cyan eyes + puppet strings
        pygame.draw.line(surf, (96, 224, 255, 190), (cx - 10, 0), (cx - 8, 22 + bob), 1)
        pygame.draw.line(surf, (96, 224, 255, 190), (cx + 10, 0), (cx + 8, 22 + bob), 1)
        # Legs & boots
        pygame.draw.rect(surf, (38, 42, 56), (cx - 6, 36 + bob, 5, 11))
        pygame.draw.rect(surf, (38, 42, 56), (cx + 1, 36 + bob, 5, 11))
        pygame.draw.rect(surf, (22, 24, 32), (cx - 7, 46 + bob, 6, 4))
        pygame.draw.rect(surf, (22, 24, 32), (cx + 1, 46 + bob, 6, 4))
        # Flared long Petersburg coat + warm scarf
        pygame.draw.polygon(
            surf,
            (92, 54, 62),
            [(cx - 8, 20 + bob), (cx + 8, 20 + bob), (cx + 11, 40 + bob), (cx - 11, 40 + bob)],
        )
        pygame.draw.polygon(
            surf,
            (132, 78, 86),
            [(cx - 8, 20 + bob), (cx + 8, 20 + bob), (cx + 11, 40 + bob), (cx - 11, 40 + bob)],
            1,
        )
        pygame.draw.rect(surf, (214, 166, 72), (cx - 6, 18 + bob, 12, 4))
        # Outstretched levitating arms
        pygame.draw.line(surf, (92, 54, 62), (cx - 8, 23 + bob), (cx - 16, 28 + bob), 3)
        pygame.draw.line(surf, (92, 54, 62), (cx + 8, 23 + bob), (cx + 16, 28 + bob), 3)
        pygame.draw.circle(surf, (228, 192, 168), (cx - 16, 28 + bob), 2)
        pygame.draw.circle(surf, (228, 192, 168), (cx + 16, 28 + bob), 2)
        # Head + hair/beret + unmistakable full-cyan possessed eyes!
        pygame.draw.rect(surf, (228, 192, 168), (cx - 6, 8 + bob, 12, 11))
        pygame.draw.rect(surf, (58, 36, 42), (cx - 8, 5 + bob, 16, 5))
        pygame.draw.rect(surf, (88, 244, 255), (cx - 4, 12 + bob, 3, 2))
        pygame.draw.rect(surf, (88, 244, 255), (cx + 1, 12 + bob, 3, 2))
        frames.append(surf)
    return frames


def _make_silhouette(surf: pygame.Surface) -> pygame.Surface:
    """Converts any enemy sprite into a crisp dark silhouette preserving exact alpha shape."""
    mask = pygame.mask.from_surface(surf, threshold=40)
    sil = mask.to_surface(setcolor=(16, 20, 34, 255), unsetcolor=(0, 0, 0, 0))
    # Subtle pale rim outline so dark silhouettes read cleanly against dark panels
    outline = mask.to_surface(setcolor=(76, 92, 124, 180), unsetcolor=(0, 0, 0, 0))
    out = pygame.Surface((surf.get_width() + 2, surf.get_height() + 2), pygame.SRCALPHA)
    for ox, oy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
        out.blit(outline, (1 + ox, 1 + oy))
    out.blit(sil, (1, 1))
    return out


class BestiaryScene(Scene):
    """Profile Tab 3: Complete Enemy Encyclopedia (Levels 1–25)."""

    VISIBLE_ROWS = 9

    def __init__(self, engine, return_to: str = "main_menu") -> None:
        super().__init__(engine)
        self.return_to = return_to
        self.time = 0.0
        self.selected = 0
        self.scroll = 0
        self.sky = self.engine.sprites.load_tile("parallax_sky.png").convert()
        self.mountains = self.engine.sprites.load_tile("parallax_mountains.png")
        self._dim = pygame.Surface((VIRTUAL_WIDTH, VIRTUAL_HEIGHT), pygame.SRCALPHA)
        self._dim.fill((8, 10, 18, 174))

        # Unified 3-tab Profile header bar (centered across 480px)
        self.tab_ach_rect = pygame.Rect(43, 8, 126, 20)
        self.tab_rec_rect = pygame.Rect(177, 8, 126, 20)
        self.tab_best_rect = pygame.Rect(311, 8, 126, 20)
        self.back_rect = pygame.Rect(VIRTUAL_WIDTH // 2 - 58, VIRTUAL_HEIGHT - 27, 116, 20)

        # Preload sprite frames & silhouettes for all 25 entries
        self._frames: Dict[str, List[pygame.Surface]] = {}
        self._silhouettes: Dict[str, pygame.Surface] = {}
        self._load_all_previews()

    def _load_all_previews(self) -> None:
        sp = self.engine.sprites
        for entry in BESTIARY_ENTRIES:
            frames: List[pygame.Surface] = []
            if entry.sprite_file is None:
                frames = _build_possessed_citizen_preview()
            else:
                path = SPRITES_DIR / entry.sprite_file
                if path.exists():
                    r_frames, _ = sp.load_strip(path, entry.frame_w, entry.frame_h)
                    if entry.tint is not None:
                        tinted_list: List[pygame.Surface] = []
                        tr, tg, tb = entry.tint
                        for fr in r_frames:
                            cp = fr.copy()
                            cp.fill((tr // 5, tg // 5, tb // 5, 0), special_flags=pygame.BLEND_RGBA_ADD)
                            tinted_list.append(cp)
                        frames = tinted_list
                    else:
                        frames = list(r_frames)
            if not frames:
                ph = pygame.Surface((32, 32), pygame.SRCALPHA)
                pygame.draw.rect(ph, (96, 112, 148), (4, 4, 24, 24))
                frames = [ph]
            self._frames[entry.id] = frames
            self._silhouettes[entry.id] = _make_silhouette(frames[0])

    def _open_achievements_tab(self) -> None:
        from src.scenes.achievements_scene import AchievementsScene

        self.engine.audio.play("ui_move")
        self.engine.set_scene(AchievementsScene(self.engine, return_to=self.return_to))

    def _open_records_tab(self) -> None:
        from src.scenes.records_scene import RecordsScene

        self.engine.audio.play("ui_move")
        self.engine.set_scene(RecordsScene(self.engine, return_to=self.return_to))

    def _go_back(self) -> None:
        self.engine.audio.play("ui_select")
        if self.return_to == "world_map":
            from src.scenes.world_map import WorldMapScene

            self.engine.set_scene(WorldMapScene(self.engine))
        else:
            from src.scenes.main_menu import MainMenuScene

            self.engine.set_scene(MainMenuScene(self.engine))

    def _ensure_visible(self) -> None:
        if self.selected < self.scroll:
            self.scroll = self.selected
        elif self.selected >= self.scroll + self.VISIBLE_ROWS:
            self.scroll = self.selected - self.VISIBLE_ROWS + 1
        max_scroll = max(0, len(BESTIARY_ENTRIES) - self.VISIBLE_ROWS)
        self.scroll = max(0, min(max_scroll, self.scroll))

    def _row_rect(self, visible_idx: int) -> pygame.Rect:
        return pygame.Rect(18, 49 + visible_idx * 20, 172, 18)

    def update(self, dt: float) -> None:
        self.time += dt
        inp = self.engine.input

        # Profile Tab Switching (clicks, Tab / Q / E / LB / RB / Left arrow)
        if (
            inp.pressed(pygame.K_q, pygame.K_LEFT, pygame.K_a)
            or inp.gp_pressed("lb")
            or (self.tab_rec_rect.collidepoint(inp.mouse_pos) and inp.mouse_just_pressed(1))
        ):
            self._open_records_tab()
            return
        if (
            inp.pressed(pygame.K_TAB, pygame.K_e)
            or inp.gp_pressed("rb")
            or (self.tab_ach_rect.collidepoint(inp.mouse_pos) and inp.mouse_just_pressed(1))
        ):
            self._open_achievements_tab()
            return

        # Navigate list with Up / Down / Mouse Wheel
        if inp.pressed(pygame.K_UP, pygame.K_w):
            self.selected = (self.selected - 1) % len(BESTIARY_ENTRIES)
            self._ensure_visible()
            self.engine.audio.play("ui_move", 0.65)
        elif inp.pressed(pygame.K_DOWN, pygame.K_s):
            self.selected = (self.selected + 1) % len(BESTIARY_ENTRIES)
            self._ensure_visible()
            self.engine.audio.play("ui_move", 0.65)

        if inp.mouse_wheel_y != 0:
            max_scroll = max(0, len(BESTIARY_ENTRIES) - self.VISIBLE_ROWS)
            self.scroll = max(0, min(max_scroll, self.scroll - inp.mouse_wheel_y * 2))

        # Mouse click / hover on list rows
        mx, my = inp.mouse_pos
        for vis_i in range(self.VISIBLE_ROWS):
            idx = self.scroll + vis_i
            if idx >= len(BESTIARY_ENTRIES):
                break
            rr = self._row_rect(vis_i)
            if rr.collidepoint(mx, my) and inp.mouse_just_pressed(1):
                if self.selected != idx:
                    self.selected = idx
                    self.engine.audio.play("ui_move", 0.7)

        if inp.back_pressed:
            self._go_back()
            return
        if self.back_rect.collidepoint(mx, my) and inp.mouse_just_pressed(1):
            self._go_back()

    def render(self, surface: pygame.Surface) -> None:
        surface.blit(self.sky, (0, 0))
        surface.blit(self.mountains, (0, 56))
        surface.blit(self._dim, (0, 0))

    def _fit_surface(self, src: pygame.Surface, max_w: int, max_h: int) -> pygame.Surface:
        sw, sh = src.get_size()
        if sw <= 0 or sh <= 0:
            return src
        scale = min(max_w / sw, max_h / sh)
        nw = max(1, int(round(sw * scale)))
        nh = max(1, int(round(sh * scale)))
        return pygame.transform.scale(src, (nw, nh))

    def render_ui(self, ui_surface: pygame.Surface) -> None:
        fonts = self.engine.fonts
        prog = self.engine.progression
        mx, my = self.engine.input.mouse_pos

        # 1. Unified 3-tab Profile Header Bar
        ach_hov = self.tab_ach_rect.collidepoint(mx, my)
        rec_hov = self.tab_rec_rect.collidepoint(mx, my)
        draw_panel(
            ui_surface,
            self.tab_ach_rect,
            bg=(18, 20, 32) if ach_hov else (14, 15, 24),
            border=PALETTE["panel_gold"] if ach_hov else (64, 72, 98),
            alpha=224,
        )
        fonts.draw_text(
            ui_surface,
            "ДОСТИЖЕНИЯ",
            self.tab_ach_rect.center,
            color=PALETTE["text_light"] if ach_hov else PALETTE["text_muted"],
            size=8,
            bold=True,
            center=True,
        )
        draw_panel(
            ui_surface,
            self.tab_rec_rect,
            bg=(18, 20, 32) if rec_hov else (14, 15, 24),
            border=PALETTE["panel_gold"] if rec_hov else (64, 72, 98),
            alpha=224,
        )
        fonts.draw_text(
            ui_surface,
            "РЕКОРДЫ",
            self.tab_rec_rect.center,
            color=PALETTE["text_light"] if rec_hov else PALETTE["text_muted"],
            size=8,
            bold=True,
            center=True,
        )
        draw_panel(
            ui_surface,
            self.tab_best_rect,
            bg=(24, 26, 42),
            border=PALETTE["panel_gold"],
            accent_top=PALETTE["text_gold"],
            alpha=240,
        )
        unlocked_total = sum(1 for e in BESTIARY_ENTRIES if is_bestiary_entry_unlocked(e, prog))
        fonts.draw_text(
            ui_surface,
            f"ПРОТИВНИКИ ({unlocked_total}/{len(BESTIARY_ENTRIES)})",
            self.tab_best_rect.center,
            color=PALETTE["text_gold"],
            size=7,
            bold=True,
            center=True,
        )

        # 2. Left Scrollable Enemy List Panel
        left_panel = pygame.Rect(14, 33, 186, 204)
        draw_panel(ui_surface, left_panel, bg=(14, 16, 26), border=PALETTE["panel_gold"], accent_top=(116, 152, 214), alpha=236)
        fonts.draw_text(
            ui_surface,
            f"Энциклопедия • {unlocked_total}/{len(BESTIARY_ENTRIES)}",
            (left_panel.x + 8, left_panel.y + 5),
            color=(188, 210, 238),
            size=7,
            bold=True,
        )

        for vis_i in range(self.VISIBLE_ROWS):
            idx = self.scroll + vis_i
            if idx >= len(BESTIARY_ENTRIES):
                break
            entry = BESTIARY_ENTRIES[idx]
            unlocked = is_bestiary_entry_unlocked(entry, prog)
            is_sel = idx == self.selected
            rr = self._row_rect(vis_i)
            bg_c = (32, 36, 58) if is_sel else ((18, 22, 34) if unlocked else (14, 15, 22))
            bdr_c = PALETTE["text_gold"] if is_sel else ((64, 82, 114) if unlocked else (38, 42, 58))
            draw_panel(ui_surface, rr, bg=bg_c, border=bdr_c, alpha=232)

            # Tiny category dot (gold = boss, cyan = normal enemy, gray = locked)
            is_boss = "БОСС" in entry.category
            dot_c = (248, 198, 78) if (unlocked and is_boss) else ((96, 216, 246) if unlocked else (74, 80, 102))
            pygame.draw.circle(ui_surface, dot_c, ((rr.x + 7) * UI_SCALE, rr.centery * UI_SCALE), 2 * UI_SCALE)

            # Level badge
            fonts.draw_text(
                ui_surface,
                f"Ур.{entry.first_level:02d}",
                (rr.x + 13, rr.y + 4),
                color=PALETTE["text_gold"] if (is_sel and unlocked) else (138, 148, 174),
                size=6,
                bold=True,
            )

            # Name or '???'
            disp_name = entry.name if unlocked else "???"
            if len(disp_name) > 20:
                disp_name = disp_name[:19] + "…"
            fonts.draw_text(
                ui_surface,
                disp_name,
                (rr.x + 42, rr.y + 3),
                color=PALETTE["text_gold"] if is_sel else (PALETTE["text_light"] if unlocked else (112, 118, 138)),
                size=7,
                bold=is_sel,
            )

        # Crisp scroll track on right edge of left panel
        track = scale_rect(pygame.Rect(193, 49, 4, self.VISIBLE_ROWS * 20 - 2))
        pygame.draw.rect(ui_surface, (24, 28, 44), track)
        max_scroll = max(1, len(BESTIARY_ENTRIES) - self.VISIBLE_ROWS)
        thumb_h = max(18 * UI_SCALE, int(track.h * (self.VISIBLE_ROWS / len(BESTIARY_ENTRIES))))
        thumb_y = track.y + int((track.h - thumb_h) * (self.scroll / max_scroll))
        pygame.draw.rect(ui_surface, PALETTE["panel_gold"], (track.x, thumb_y, track.w, thumb_h))

        # 3. Right Detailed Enemy Card Panel
        entry: BestiaryEntry = BESTIARY_ENTRIES[self.selected]
        unlocked = is_bestiary_entry_unlocked(entry, prog)
        right_panel = pygame.Rect(206, 33, 260, 204)
        is_boss = "БОСС" in entry.category
        accent_c = (248, 186, 68) if (unlocked and is_boss) else ((86, 224, 248) if unlocked else (82, 92, 118))
        draw_panel(ui_surface, right_panel, bg=(14, 16, 28), border=PALETTE["panel_gold"], accent_top=accent_c, alpha=240)

        # Showcase podium box (upper-left of detail card)
        podium = pygame.Rect(right_panel.x + 10, right_panel.y + 10, 112, 96)
        draw_panel(ui_surface, podium, bg=(10, 12, 22), border=(74, 88, 118) if unlocked else (48, 54, 76), alpha=245)
        spod = scale_rect(podium)
        # Subtle glowing floor disc under the specimen
        disc_col = (44, 62, 92) if unlocked else (24, 28, 44)
        pygame.draw.ellipse(ui_surface, disc_col, (spod.centerx - 36 * UI_SCALE, spod.bottom - 18 * UI_SCALE, 72 * UI_SCALE, 10 * UI_SCALE))

        if unlocked:
            frames = self._frames[entry.id]
            fr = frames[int(self.time * 5.0) % len(frames)]
            scaled = self._fit_surface(fr, (podium.w - 14) * UI_SCALE, (podium.h - 14) * UI_SCALE)
            bob_px = int(math.sin(self.time * 3.0) * 1.5 * UI_SCALE)
            ui_surface.blit(
                scaled,
                (spod.centerx - scaled.get_width() // 2, spod.centery - scaled.get_height() // 2 + bob_px),
            )
        else:
            # UNMET ENEMY: Dark silhouette of the real sprite + crisp WHITE '?' right on its body!
            sil = self._silhouettes[entry.id]
            scaled_sil = self._fit_surface(sil, (podium.w - 14) * UI_SCALE, (podium.h - 14) * UI_SCALE)
            ui_surface.blit(
                scaled_sil,
                (spod.centerx - scaled_sil.get_width() // 2, spod.centery - scaled_sil.get_height() // 2),
            )
            fonts.draw_text(
                ui_surface,
                "?",
                podium.center,
                color=(255, 255, 255),
                size=22,
                bold=True,
                center=True,
            )

        # Meta info block to the right of the podium
        mx0 = podium.right + 10
        cat_label = entry.category if unlocked else "НЕИЗВЕСТНО"
        cat_col = (255, 206, 92) if (unlocked and is_boss) else ((114, 232, 252) if unlocked else (142, 152, 178))
        fonts.draw_text(ui_surface, cat_label, (mx0, podium.y + 4), color=cat_col, size=7, bold=True)

        fonts.draw_text(
            ui_surface,
            f"Уровень {entry.first_level}",
            (mx0, podium.y + 18),
            color=PALETTE["text_gold"],
            size=8,
            bold=True,
        )
        loc_txt = entry.first_level_name if unlocked else "???"
        fonts.draw_text(ui_surface, loc_txt, (mx0, podium.y + 30), color=(178, 194, 222), size=7)

        # HP & Damage stats
        hp_val = entry.hp_text if unlocked else "???"
        dmg_val = entry.damage_text if unlocked else "???"
        fonts.draw_text(ui_surface, "Здоровье:", (mx0, podium.y + 50), color=PALETTE["text_muted"], size=6)
        fonts.draw_text(ui_surface, hp_val, (mx0, podium.y + 60), color=(122, 248, 164) if unlocked else (130, 138, 160), size=8, bold=True)
        fonts.draw_text(ui_surface, "Урон:", (mx0, podium.y + 76), color=PALETTE["text_muted"], size=6)
        fonts.draw_text(ui_surface, dmg_val, (mx0, podium.y + 86), color=(255, 134, 122) if unlocked else (130, 138, 160), size=8, bold=True)

        # Bottom Name + Description + Abilities inside Right Panel
        title_txt = entry.name if unlocked else "???"
        fonts.draw_text(
            ui_surface,
            title_txt,
            (right_panel.x + 12, podium.bottom + 8),
            color=PALETTE["text_gold"] if unlocked else (188, 196, 218),
            size=11,
            bold=True,
        )

        if unlocked:
            desc_lines = fonts.wrap_text(entry.description, right_panel.w - 24, size=7)
            dy = podium.bottom + 25
            for ln in desc_lines[:3]:
                fonts.draw_text(ui_surface, ln, (right_panel.x + 12, dy), color=PALETTE["text_light"], size=7)
                dy += 11
            abil_lines = fonts.wrap_text(f"Способности: {entry.abilities}", right_panel.w - 24, size=7, bold=True)
            ay = max(dy + 4, right_panel.bottom - 30)
            for ln in abil_lines[:2]:
                fonts.draw_text(ui_surface, ln, (right_panel.x + 12, ay), color=(136, 232, 250), size=7, bold=True)
                ay += 11
        else:
            locked_msg = f"Этот противник ещё не встречен. Дойди до Уровня {entry.first_level}, чтобы открыть запись в энциклопедии."
            dy = podium.bottom + 28
            for ln in fonts.wrap_text(locked_msg, right_panel.w - 24, size=7):
                fonts.draw_text(ui_surface, ln, (right_panel.x + 12, dy), color=(156, 166, 192), size=7)
                dy += 12

        # Bottom bar: hint + Back button
        fonts.draw_text(
            ui_surface,
            "↑/↓ / Колесо — выбор • Q/E/Tab — вкладки",
            (16, VIRTUAL_HEIGHT - 20),
            color=PALETTE["text_muted"],
            size=6,
        )
        draw_menu_button(
            ui_surface,
            fonts,
            self.back_rect,
            "Назад",
            selected=self.back_rect.collidepoint(mx, my),
        )
