"""Personal Best Speedrun Records Table Scene (single-player local profile, Levels 1..20+)."""

from __future__ import annotations

import pygame

from src.core.progression import format_level_time
from src.core.settings import PALETTE, TILES_DIR, VIRTUAL_HEIGHT, VIRTUAL_WIDTH
from src.scenes.base import Scene
from src.scenes.world_map import PLAYABLE_LEVELS
from src.ui.widgets import draw_menu_button, draw_panel


class RecordsScene(Scene):
    def __init__(self, engine, return_to: str = "main_menu") -> None:
        super().__init__(engine)
        self.return_to = return_to
        self.time = 0.0
        self.page = 0
        self.per_page = 20  # 2 columns x 10 rows fits crisply on 960x540 HD UI!
        self.sky = self.engine.sprites.load_tile("parallax_sky.png").convert()
        self.mountains = self.engine.sprites.load_tile("parallax_mountains.png")
        self.pines = self.engine.sprites.load_tile("parallax_pines.png")
        self._dim = pygame.Surface((VIRTUAL_WIDTH, VIRTUAL_HEIGHT), pygame.SRCALPHA)
        self._dim.fill((8, 10, 18, 168))
        self.tab_ach_rect = pygame.Rect(43, 8, 126, 20)
        self.tab_rec_rect = pygame.Rect(177, 8, 126, 20)
        self.tab_best_rect = pygame.Rect(311, 8, 126, 20)

    def _open_achievements_tab(self) -> None:
        from src.scenes.achievements_scene import AchievementsScene

        self.engine.audio.play("ui_move")
        self.engine.set_scene(AchievementsScene(self.engine, return_to=self.return_to))

    def _open_bestiary_tab(self) -> None:
        from src.scenes.bestiary_scene import BestiaryScene

        self.engine.audio.play("ui_move")
        self.engine.set_scene(BestiaryScene(self.engine, return_to=self.return_to))

    def _level_entries(self) -> list[tuple[int, str]]:
        return [(num, info[0]) for num, info in sorted(PLAYABLE_LEVELS.items())]

    def _total_pages(self) -> int:
        return max(1, (len(self._level_entries()) + self.per_page - 1) // self.per_page)

    def _back_rect(self) -> pygame.Rect:
        return pygame.Rect(VIRTUAL_WIDTH // 2 - 58, VIRTUAL_HEIGHT - 27, 116, 20)

    def _go_back(self) -> None:
        self.engine.audio.play("ui_select")
        if self.return_to == "world_map":
            from src.scenes.world_map import WorldMapScene

            self.engine.set_scene(WorldMapScene(self.engine))
        else:
            from src.scenes.main_menu import MainMenuScene

            self.engine.set_scene(MainMenuScene(self.engine))

    def update(self, dt: float) -> None:
        self.time += dt
        inp = self.engine.input
        if (
            inp.pressed(pygame.K_LEFT, pygame.K_a, pygame.K_q)
            or inp.gp_pressed("lb")
            or (self.tab_ach_rect.collidepoint(inp.mouse_pos) and inp.mouse_just_pressed(1))
        ):
            self._open_achievements_tab()
            return
        if (
            inp.pressed(pygame.K_TAB, pygame.K_e)
            or inp.gp_pressed("rb")
            or (self.tab_best_rect.collidepoint(inp.mouse_pos) and inp.mouse_just_pressed(1))
        ):
            self._open_bestiary_tab()
            return
        pages = self._total_pages()
        if pages > 1:
            if inp.pressed(pygame.K_RIGHT, pygame.K_d) or inp.gp_pressed("dpad_right"):
                self.page = (self.page + 1) % pages
                self.engine.audio.play("ui_move")
        elif inp.pressed(pygame.K_RIGHT, pygame.K_d):
            self._open_bestiary_tab()
            return

        if inp.back_pressed or inp.confirm_pressed:
            self._go_back()
            return
        if self._back_rect().collidepoint(inp.mouse_pos) and inp.mouse_just_pressed(1):
            self._go_back()

    def render(self, surface: pygame.Surface) -> None:
        surface.blit(self.sky, (0, 0))
        surface.blit(self.mountains, (0, 56))
        surface.blit(self.pines, (0, 118))
        surface.blit(self._dim, (0, 0))

    def render_ui(self, ui_surface: pygame.Surface) -> None:
        fonts = self.engine.fonts
        prog = self.engine.progression
        entries = self._level_entries()
        total_lvls = len(entries)
        recorded = [prog.get_best_time(n) for n, _ in entries if prog.get_best_time(n) is not None]
        cleared_cnt = len(recorded)
        total_sec = sum(t for t in recorded if t is not None)

        # Top Profile Tab Bar (Достижения | Рекорды | Противники)
        ach_hov = self.tab_ach_rect.collidepoint(self.engine.input.mouse_pos)
        draw_panel(ui_surface, self.tab_ach_rect, bg=(18, 20, 32) if ach_hov else (14, 15, 24), border=PALETTE["panel_gold"] if ach_hov else (64, 72, 98), alpha=224)
        fonts.draw_text(
            ui_surface,
            "ДОСТИЖЕНИЯ",
            self.tab_ach_rect.center,
            color=PALETTE["text_light"] if ach_hov else PALETTE["text_muted"],
            size=8,
            bold=True,
            center=True,
        )
        draw_panel(ui_surface, self.tab_rec_rect, bg=(24, 26, 42), border=PALETTE["panel_gold"], accent_top=PALETTE["text_gold"], alpha=240)
        fonts.draw_text(
            ui_surface,
            "РЕКОРДЫ",
            self.tab_rec_rect.center,
            color=PALETTE["text_gold"],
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

        panel = pygame.Rect(14, 32, VIRTUAL_WIDTH - 28, VIRTUAL_HEIGHT - 64)
        draw_panel(ui_surface, panel, bg=(14, 16, 26), border=PALETTE["panel_gold"], accent_top=PALETTE["text_gold"], alpha=236)

        sum_txt = (
            f"Уровни: {cleared_cnt}/{total_lvls} ({format_level_time(total_sec)})  •  Арена волн: 1P {prog.arena_best_wave_1p} / 2P {prog.arena_best_wave_2p}"
            if cleared_cnt > 0
            else f"Уровни: 0/{total_lvls}  •  Арена волн: 1P {prog.arena_best_wave_1p} / 2P {prog.arena_best_wave_2p}"
        )
        fonts.draw_text(ui_surface, sum_txt, (VIRTUAL_WIDTH // 2, 40), color=(194, 212, 236), size=7, center=True)

        start = self.page * self.per_page
        page_entries = entries[start : start + self.per_page]
        col_w = (panel.w - 28) // 2
        row_h = 18
        y0 = 52

        for idx, (lv_num, lv_name) in enumerate(page_entries):
            col = 0 if idx < 10 else 1
            row = idx if idx < 10 else idx - 10
            rx = panel.x + 10 + col * (col_w + 8)
            ry = y0 + row * row_h
            row_r = pygame.Rect(rx, ry, col_w, row_h - 2)
            bt = prog.get_best_time(lv_num)
            bg_c = (20, 26, 38) if bt is not None else (16, 18, 28)
            bdr_c = (68, 92, 128) if bt is not None else (40, 44, 62)
            draw_panel(ui_surface, row_r, bg=bg_c, border=bdr_c, alpha=216)

            fonts.draw_text(
                ui_surface,
                f"{lv_num:02d}.",
                (row_r.x + 5, row_r.y + 3),
                color=PALETTE["text_gold"] if bt is not None else PALETTE["text_muted"],
                size=7,
                bold=True,
            )
            short_name = lv_name if len(lv_name) <= 18 else (lv_name[:17] + "…")
            fonts.draw_text(
                ui_surface,
                short_name,
                (row_r.x + 22, row_r.y + 3),
                color=PALETTE["text_light"] if bt is not None else (142, 148, 168),
                size=7,
            )
            t_str = format_level_time(bt) if bt is not None else "--:--.-"
            t_col = (122, 248, 172) if bt is not None else (96, 102, 122)
            fonts.draw_text(
                ui_surface,
                t_str,
                (row_r.right - 5, row_r.y + 3),
                color=t_col,
                size=7,
                bold=(bt is not None),
                right=True,
            )

        if self._total_pages() > 1:
            fonts.draw_text(
                ui_surface,
                f"Стр. {self.page + 1}/{self._total_pages()} (◀/▶)",
                (panel.right - 12, 20),
                color=PALETTE["text_muted"],
                size=7,
                right=True,
            )

        draw_menu_button(ui_surface, fonts, self._back_rect(), "Назад", selected=True)
