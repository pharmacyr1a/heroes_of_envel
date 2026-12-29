"""Achievements Scene: showcases persistent achievements, progress bars, and hidden camera count."""

from __future__ import annotations

import math

import pygame

from src.core.progression import ACHIEVEMENTS
from src.core.settings import PALETTE, UI_SCALE, VIRTUAL_HEIGHT, VIRTUAL_WIDTH
from src.scenes.base import Scene
from src.ui.widgets import draw_menu_button, draw_panel, scale_rect


class AchievementsScene(Scene):
    def __init__(self, engine, return_to: str = "main_menu") -> None:
        super().__init__(engine)
        self.return_to = return_to
        self.time = 0.0
        self.sky = self.engine.sprites.load_tile("parallax_sky.png").convert()
        self.back_rect = pygame.Rect(VIRTUAL_WIDTH // 2 - 64, VIRTUAL_HEIGHT - 34, 128, 22)
        self.back_hover = False
        self.tab_ach_rect = pygame.Rect(43, 10, 126, 20)
        self.tab_rec_rect = pygame.Rect(177, 10, 126, 20)
        self.tab_best_rect = pygame.Rect(311, 10, 126, 20)

    def _open_records_tab(self) -> None:
        from src.scenes.records_scene import RecordsScene

        self.engine.audio.play("ui_move")
        self.engine.set_scene(RecordsScene(self.engine, return_to=self.return_to))

    def _open_bestiary_tab(self) -> None:
        from src.scenes.bestiary_scene import BestiaryScene

        self.engine.audio.play("ui_move")
        self.engine.set_scene(BestiaryScene(self.engine, return_to=self.return_to))

    def _go_back(self) -> None:
        self.engine.audio.play("ui_move")
        if self.return_to == "world_map":
            from src.scenes.world_map import WorldMapScene

            self.engine.set_scene(WorldMapScene(self.engine))
        else:
            from src.scenes.main_menu import MainMenuScene

            self.engine.set_scene(MainMenuScene(self.engine))

    def update(self, dt: float) -> None:
        self.time += dt
        inp = self.engine.input
        self.back_hover = self.back_rect.collidepoint(inp.mouse_pos)
        if (
            inp.pressed(pygame.K_RIGHT, pygame.K_d, pygame.K_TAB, pygame.K_e)
            or inp.gp_pressed("rb")
            or (self.tab_rec_rect.collidepoint(inp.mouse_pos) and inp.mouse_just_pressed(1))
        ):
            self._open_records_tab()
            return
        if (
            inp.pressed(pygame.K_LEFT, pygame.K_a, pygame.K_q)
            or inp.gp_pressed("lb")
            or (self.tab_best_rect.collidepoint(inp.mouse_pos) and inp.mouse_just_pressed(1))
        ):
            self._open_bestiary_tab()
            return
        if inp.back_pressed or inp.confirm_pressed:
            self._go_back()
        elif self.back_hover and inp.mouse_just_pressed(1):
            self._go_back()

    def render(self, surface: pygame.Surface) -> None:
        surface.blit(self.sky, (0, 0))
        # Subtle dark atmospheric stars/particles
        for i in range(22):
            sx = (i * 47 + int(self.time * 4)) % VIRTUAL_WIDTH
            sy = (i * 31 + 14) % (VIRTUAL_HEIGHT - 20)
            col = (88, 122, 162) if i % 2 == 0 else (186, 152, 92)
            surface.set_at((sx, sy), col)

    def _draw_icon(self, ui_surface: pygame.Surface, kind: str, cx: int, cy: int, unlocked: bool) -> None:
        s = UI_SCALE
        sx, sy = cx * s, cy * s
        bg = (42, 34, 18) if unlocked else (22, 24, 34)
        border = (248, 212, 92) if unlocked else (78, 86, 108)
        pygame.draw.circle(ui_surface, bg, (sx, sy), 18 * s)
        pygame.draw.circle(ui_surface, border, (sx, sy), 18 * s, 2 * s)
        if kind == "camera":
            # Crisp 16-bit hidden mini-camera icon with blinking red/gold REC LED!
            body = (218, 226, 238) if unlocked else (118, 128, 146)
            lens = (62, 226, 248) if unlocked else (68, 86, 104)
            pygame.draw.rect(ui_surface, body, (sx - 10 * s, sy - 6 * s, 16 * s, 12 * s))
            pygame.draw.polygon(
                ui_surface,
                body,
                [(sx + 6 * s, sy - 4 * s), (sx + 12 * s, sy - 7 * s), (sx + 12 * s, sy + 7 * s), (sx + 6 * s, sy + 4 * s)],
            )
            pygame.draw.circle(ui_surface, lens, (sx - 2 * s, sy), 4 * s)
            led = (255, 58, 66) if int(self.time * 4) % 2 == 0 else (142, 28, 34)
            pygame.draw.circle(ui_surface, led, (sx - 7 * s, sy - 3 * s), 2 * s)
        else:
            # Golden Invincible Crown / No-Death Shield emblem!
            col = (252, 212, 74) if unlocked else (122, 128, 144)
            pts = [
                (sx - 10 * s, sy + 6 * s),
                (sx - 11 * s, sy - 5 * s),
                (sx - 4 * s, sy + 1 * s),
                (sx, sy - 9 * s),
                (sx + 4 * s, sy + 1 * s),
                (sx + 11 * s, sy - 5 * s),
                (sx + 10 * s, sy + 6 * s),
            ]
            pygame.draw.polygon(ui_surface, col, pts)
            pygame.draw.rect(ui_surface, (248, 92, 62) if unlocked else (74, 78, 96), (sx - 10 * s, sy + 6 * s, 20 * s, 3 * s))

    def render_ui(self, ui_surface: pygame.Surface) -> None:
        prog = self.engine.progression
        fonts = self.engine.fonts

        # Top Profile Tab Bar (Достижения | Рекорды | Противники)
        unlocked_cnt = sum(1 for a in ACHIEVEMENTS if a["id"] in prog.unlocked_achievements)
        draw_panel(ui_surface, self.tab_ach_rect, bg=(24, 26, 42), border=PALETTE["panel_gold"], accent_top=PALETTE["text_gold"], alpha=240)
        fonts.draw_text(
            ui_surface,
            f"ДОСТИЖЕНИЯ ({unlocked_cnt}/{len(ACHIEVEMENTS)})",
            self.tab_ach_rect.center,
            color=PALETTE["text_gold"],
            size=7,
            bold=True,
            center=True,
        )
        rec_hov = self.tab_rec_rect.collidepoint(self.engine.input.mouse_pos)
        draw_panel(ui_surface, self.tab_rec_rect, bg=(18, 20, 32) if rec_hov else (14, 15, 24), border=PALETTE["panel_gold"] if rec_hov else (64, 72, 98), alpha=224)
        fonts.draw_text(
            ui_surface,
            "РЕКОРДЫ",
            self.tab_rec_rect.center,
            color=PALETTE["text_light"] if rec_hov else PALETTE["text_muted"],
            size=8,
            bold=True,
            center=True,
        )
        best_hov = self.tab_best_rect.collidepoint(self.engine.input.mouse_pos)
        draw_panel(ui_surface, self.tab_best_rect, bg=(18, 20, 32) if best_hov else (14, 15, 24), border=PALETTE["panel_gold"] if best_hov else (64, 72, 98), alpha=224)
        fonts.draw_text(
            ui_surface,
            "ПРОТИВНИКИ",
            self.tab_best_rect.center,
            color=PALETTE["text_light"] if best_hov else PALETTE["text_muted"],
            size=8,
            bold=True,
            center=True,
        )

        # Achievement cards
        card_w = VIRTUAL_WIDTH - 56
        card_h = 74
        for idx, ach in enumerate(ACHIEVEMENTS):
            cur, target, unlocked = prog.achievement_progress(ach["id"])
            cy = 48 + idx * (card_h + 12)
            card = pygame.Rect(28, cy, card_w, card_h)
            accent = (248, 210, 84) if unlocked else (96, 156, 214)
            border = (248, 210, 84) if unlocked else PALETTE["panel_border"]
            draw_panel(ui_surface, card, bg=(16, 18, 30), border=border, accent_top=accent, alpha=236)

            self._draw_icon(ui_surface, ach["icon"], card.x + 28, card.y + card_h // 2, unlocked)

            tx = card.x + 56
            title_col = (255, 224, 108) if unlocked else PALETTE["text_light"]
            fonts.draw_text(ui_surface, ach["title"], (tx, card.y + 9), color=title_col, size=10, bold=True)

            badge_text = "ПОЛУЧЕНО!" if unlocked else "В ПРОЦЕССЕ"
            badge_col = (102, 246, 148) if unlocked else (164, 174, 198)
            fonts.draw_text(ui_surface, badge_text, (card.right - 10, card.y + 10), color=badge_col, size=8, bold=True, right=True)

            fonts.draw_text(ui_surface, ach["desc"], (tx, card.y + 26), color=(198, 206, 224), size=7)

            # Progress bar
            bar_rect = pygame.Rect(tx, card.y + 48, card_w - 134, 10)
            sbar = scale_rect(bar_rect)
            pygame.draw.rect(ui_surface, (10, 12, 20), sbar)
            ratio = max(0.0, min(1.0, cur / max(1, target)))
            if ratio > 0.0:
                fw = int(sbar.w * ratio)
                fill_col = (94, 236, 138) if unlocked else (74, 198, 232)
                pygame.draw.rect(ui_surface, fill_col, (sbar.x, sbar.y, fw, sbar.h))
            pygame.draw.rect(ui_surface, border, sbar, 2)

            fonts.draw_text(
                ui_surface,
                f"{cur} / {target}",
                (card.right - 10, card.y + 47),
                color=(244, 218, 126) if unlocked else PALETTE["text_light"],
                size=8,
                bold=True,
                right=True,
            )

        # Helpful hint note
        pulse = 0.5 + 0.5 * math.sin(self.time * 3.0)
        hint_c = (int(156 + 40 * pulse), int(186 + 32 * pulse), 220)
        fonts.draw_text(
            ui_surface,
            "Подсказка: на каждом уровне спрятана мини-камера — кликни по ней курсором!",
            (VIRTUAL_WIDTH // 2, VIRTUAL_HEIGHT - 50),
            color=hint_c,
            size=7,
            center=True,
        )

        draw_menu_button(ui_surface, fonts, self.back_rect, "Назад", selected=self.back_hover)
