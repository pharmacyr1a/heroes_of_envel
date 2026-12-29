"""Revamped About Scene (Part I — 16-bit Edition, v0.25.0) with 3 clean interactive tabs:
  1. ОБ ИГРЕ   — Story, 25-level Part I campaign, modes (1P / 2P Co-op / PvP) & Part II teaser.
  2. ГЕРОИ     — All playable heroes (Art, Kira, Phil, Vic, Masha & Lena) with actual abilities.
  3. УПРАВЛЕНИЕ — Clean keyboard/mouse & Bluetooth/2.4G gamepad reference.
"""

from __future__ import annotations

import pygame

from src.core.progression import TOTAL_WORLD_LEVELS
from src.core.settings import GAME_TITLE, GAME_VERSION, PALETTE, VIRTUAL_HEIGHT, VIRTUAL_WIDTH
from src.data.heroes import HERO_MAP
from src.scenes.base import Scene
from src.ui.widgets import draw_menu_button, draw_panel


class AboutScene(Scene):
    TABS = ("ОБ ИГРЕ", "ГЕРОИ", "УПРАВЛЕНИЕ")

    def __init__(self, engine) -> None:
        super().__init__(engine)
        self.tab_idx = 0
        self.time = 0.0
        self.sky = self.engine.sprites.load_tile("parallax_sky.png").convert()
        self.mountains = self.engine.sprites.load_tile("parallax_mountains.png")
        self._dim = pygame.Surface((VIRTUAL_WIDTH, VIRTUAL_HEIGHT), pygame.SRCALPHA)
        self._dim.fill((8, 10, 18, 176))
        self.tab_rects = [
            pygame.Rect(43, 10, 126, 20),
            pygame.Rect(177, 10, 126, 20),
            pygame.Rect(311, 10, 126, 20),
        ]
        self.back_rect = pygame.Rect(VIRTUAL_WIDTH // 2 - 66, VIRTUAL_HEIGHT - 28, 132, 20)

    def _go_back(self) -> None:
        from src.scenes.main_menu import MainMenuScene

        self.engine.audio.play("ui_move")
        self.engine.set_scene(MainMenuScene(self.engine))

    def update(self, dt: float) -> None:
        self.time += dt
        inp = self.engine.input
        mx, my = inp.mouse_pos

        if inp.pressed(pygame.K_LEFT, pygame.K_a, pygame.K_q) or inp.gp_pressed("lb"):
            self.tab_idx = (self.tab_idx - 1) % len(self.TABS)
            self.engine.audio.play("ui_move")
        elif inp.pressed(pygame.K_RIGHT, pygame.K_d, pygame.K_e, pygame.K_TAB) or inp.gp_pressed("rb"):
            self.tab_idx = (self.tab_idx + 1) % len(self.TABS)
            self.engine.audio.play("ui_move")

        for i, r in enumerate(self.tab_rects):
            if r.collidepoint(mx, my) and inp.mouse_just_pressed(1):
                if self.tab_idx != i:
                    self.tab_idx = i
                    self.engine.audio.play("ui_move")

        if inp.back_pressed or inp.confirm_pressed:
            self._go_back()
        elif self.back_rect.collidepoint(mx, my) and inp.mouse_just_pressed(1):
            self._go_back()

    def render(self, surface: pygame.Surface) -> None:
        surface.blit(self.sky, (0, 0))
        surface.blit(self.mountains, (0, 56))
        surface.blit(self._dim, (0, 0))

    def render_ui(self, ui_surface: pygame.Surface) -> None:
        fonts = self.engine.fonts
        mx, my = self.engine.input.mouse_pos

        # Top 3-tab bar
        for i, (label, rect) in enumerate(zip(self.TABS, self.tab_rects)):
            active = i == self.tab_idx
            hov = rect.collidepoint(mx, my)
            draw_panel(
                ui_surface,
                rect,
                bg=(24, 26, 42) if active else ((18, 20, 32) if hov else (14, 15, 24)),
                border=PALETTE["panel_gold"] if (active or hov) else (64, 72, 98),
                accent_top=PALETTE["text_gold"] if active else None,
                alpha=240 if active else 224,
            )
            fonts.draw_text(
                ui_surface,
                label,
                rect.center,
                color=PALETTE["text_gold"] if active else (PALETTE["text_light"] if hov else PALETTE["text_muted"]),
                size=8,
                bold=True,
                center=True,
            )

        outer = pygame.Rect(16, 35, VIRTUAL_WIDTH - 32, VIRTUAL_HEIGHT - 68)
        draw_panel(ui_surface, outer, bg=PALETTE["panel_dark"], border=PALETTE["panel_gold"], accent_top=(156, 36, 44), alpha=238)

        if self.tab_idx == 0:
            self._render_overview(ui_surface, outer)
        elif self.tab_idx == 1:
            self._render_heroes(ui_surface, outer)
        else:
            self._render_controls(ui_surface, outer)

        draw_menu_button(
            ui_surface,
            fonts,
            self.back_rect,
            "Назад [Esc]",
            selected=self.back_rect.collidepoint(mx, my),
        )

    def _render_overview(self, ui_surface: pygame.Surface, outer: pygame.Rect) -> None:
        fonts = self.engine.fonts
        fonts.draw_text(
            ui_surface,
            f"{GAME_TITLE} — Часть I (16-bit • v{GAME_VERSION})",
            (VIRTUAL_WIDTH // 2, outer.y + 13),
            color=PALETTE["text_gold"],
            size=11,
            bold=True,
            center=True,
        )

        intro = (
            f"Сюжетный 16-битный экшн-платформер на {TOTAL_WORLD_LEVELS} уровней: от альпийского полигона, "
            "канализации, биолюминесцентного леса и кристальной шахты до решающей битвы с Моргартом "
            "в ночном дворе-колодце Петербурга."
        )
        y = outer.y + 28
        for ln in fonts.wrap_text(intro, outer.w - 28, size=7):
            fonts.draw_text(ui_surface, ln, (outer.x + 14, y), color=PALETTE["text_light"], size=7)
            y += 11

        # Feature cards (2 columns x 2 rows)
        cards = [
            (
                "РЕЖИМЫ ИГРЫ",
                (112, 232, 252),
                "• Кампания на 1 игрока и локальный Кооператив (2P)\n"
                "• Арена 1 на 1 (PvP) на локациях кампании\n"
                "• Сложности: Мирный, Лёгкий, Нормальный, Хардкор",
            ),
            (
                "ПРОКАЧКА И СЕКРЕТЫ",
                (255, 214, 96),
                "• Уровни героев (1–4) и магазин Баквита\n"
                f"• {TOTAL_WORLD_LEVELS} спрятанных мини-камер на уровнях\n"
                "• Рекорды на скорость, Достижения и Бестиарий",
            ),
            (
                "УПРАВЛЕНИЕ И УДОБСТВО",
                (132, 246, 174),
                "• Клавиатура + мышь (с колесом смены стихий)\n"
                "• Полная поддержка геймпада (Bluetooth / 2.4G)\n"
                "• Автосохранение прогресса и рекордов",
            ),
            (
                "ПРОДОЛЖЕНИЕ СЛЕДУЕТ",
                (224, 152, 255),
                "• Часть I (уровни 1–25) полностью завершена!\n"
                "• Впереди Часть II на новом 32-битном движке\n"
                "• Судьба Лены, Крипа и мира Энвелла ждёт дальше",
            ),
        ]
        cw = (outer.w - 30) // 2
        ch = 58
        y0 = outer.y + 66
        for idx, (ctitle, col, body) in enumerate(cards):
            cx = outer.x + 10 + (idx % 2) * (cw + 10)
            cy = y0 + (idx // 2) * (ch + 8)
            cr = pygame.Rect(cx, cy, cw, ch)
            draw_panel(ui_surface, cr, bg=(18, 22, 36), border=(62, 74, 106), accent_top=col, alpha=232)
            fonts.draw_text(ui_surface, ctitle, (cr.x + 8, cr.y + 6), color=col, size=7, bold=True)
            by = cr.y + 19
            for line in body.split("\n"):
                fonts.draw_text(ui_surface, line, (cr.x + 8, by), color=PALETTE["text_light"], size=6)
                by += 11

    def _render_heroes(self, ui_surface: pygame.Surface, outer: pygame.Rect) -> None:
        fonts = self.engine.fonts
        fonts.draw_text(
            ui_surface,
            "ИГРАБЕЛЬНЫЕ ГЕРОИ ПЕРВОЙ ЧАСТИ",
            (VIRTUAL_WIDTH // 2, outer.y + 12),
            color=PALETTE["text_gold"],
            size=10,
            bold=True,
            center=True,
        )
        heroes_info = [
            ("Арт", HERO_MAP["art"].accent_color, "Рыцарь-лидер: Меч и энергощит (50 HP), бластер (ПКМ) и двойной прыжок (с ур. 4)."),
            ("Кира", HERO_MAP["kira"].accent_color, "Лучница: парные арбалеты (5+5 стрел, урон растёт с уровнем), капюшон-невидимость (Ctrl) и полёт на Крипе (C)."),
            ("Филл", HERO_MAP["phil"].accent_color, "Маг: посох с 4 стихиями (Фаерболл, Фризболл, Энергоболл, Таймболл) и Суперскорость (C)."),
            ("Вик", HERO_MAP["vic"].accent_color, "Инженер: силовая перчатка, огненные выстрелы (урон растёт с уровнем), очки-сканер, Починка и экзоскелет (ур. 24)."),
            ("Маша и Лена", HERO_MAP["lena"].accent_color, "Волшебная гитара: звуковая волна, левитация в воздухе и таймболлы. Лена сменяет Машу с 15-го уровня."),
        ]
        y = outer.y + 27
        for name, col, desc in heroes_info:
            card = pygame.Rect(outer.x + 10, y, outer.w - 20, 31)
            draw_panel(ui_surface, card, bg=(18, 22, 36), border=(58, 70, 98), accent_top=col, alpha=232)
            fonts.draw_text(ui_surface, name, (card.x + 8, card.y + 4), color=col, size=8, bold=True)
            lines = fonts.wrap_text(desc, card.w - 16, size=6)
            ly = card.y + 15
            for ln in lines[:2]:
                fonts.draw_text(ui_surface, ln, (card.x + 8, ly), color=PALETTE["text_light"], size=6)
                ly += 8
            y += 34

    def _render_controls(self, ui_surface: pygame.Surface, outer: pygame.Rect) -> None:
        fonts = self.engine.fonts
        fonts.draw_text(
            ui_surface,
            "УПРАВЛЕНИЕ — КЛАВИАТУРА, МЫШЬ И ГЕЙМПАД",
            (VIRTUAL_WIDTH // 2, outer.y + 12),
            color=PALETTE["text_gold"],
            size=10,
            bold=True,
            center=True,
        )
        cw = (outer.w - 30) // 2
        left_r = pygame.Rect(outer.x + 10, outer.y + 26, cw, outer.h - 36)
        right_r = pygame.Rect(outer.x + 20 + cw, outer.y + 26, cw, outer.h - 36)
        draw_panel(ui_surface, left_r, bg=(18, 22, 36), border=(62, 74, 106), accent_top=(112, 232, 252), alpha=232)
        draw_panel(ui_surface, right_r, bg=(18, 22, 36), border=(62, 74, 106), accent_top=(255, 214, 96), alpha=232)

        fonts.draw_text(ui_surface, "КЛАВИАТУРА + МЫШЬ", (left_r.centerx, left_r.y + 8), color=(112, 232, 252), size=8, bold=True, center=True)
        kb_rows = [
            ("A / D", "Ходьба"),
            ("Shift", "Бег / Спринт"),
            ("Space / W", "Прыжок / Полёт"),
            ("S", "Присед / Спуск"),
            ("ЛКМ / J", "Ближний удар"),
            ("ПКМ / K", "Навык / Щит / Стрельба"),
            ("Q / Колесо", "Смена стихии Филла"),
            ("E", "Действие / Починка"),
            ("Ctrl / C", "Капюшон / Ускор / Крип"),
            ("Клик по камере", "Собрать мини-камеру"),
        ]
        ky = left_r.y + 22
        for k, v in kb_rows:
            fonts.draw_text(ui_surface, k, (left_r.x + 8, ky), color=PALETTE["text_gold"], size=6, bold=True)
            fonts.draw_text(ui_surface, v, (left_r.right - 8, ky), color=PALETTE["text_light"], size=6, right=True)
            ky += 14

        fonts.draw_text(ui_surface, "ГЕЙМПАД (BT / 2.4G)", (right_r.centerx, right_r.y + 8), color=(255, 214, 96), size=8, bold=True, center=True)
        gp_rows = [
            ("Левый стик", "Ходьба / Присед"),
            ("A", "Прыжок / Подтвердить"),
            ("LT", "Бег / Спринт"),
            ("X", "Ближний удар"),
            ("RT", "Навык / Щит / Стрельба"),
            ("Y", "Действие (как E)"),
            ("Правый стик", "Смена магии / Прицел"),
            ("LB / RB", "Капюшон / Ускор / Крип"),
            ("B / Start", "Назад / Пауза"),
            ("X+Home / A+Home", "2.4G / Android режим"),
        ]
        gy = right_r.y + 22
        for k, v in gp_rows:
            fonts.draw_text(ui_surface, k, (right_r.x + 8, gy), color=(255, 214, 96), size=6, bold=True)
            fonts.draw_text(ui_surface, v, (right_r.right - 8, gy), color=PALETTE["text_light"], size=6, right=True)
            gy += 14
