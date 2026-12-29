"""Part I Grand Finale & Part II (32-bit) Teaser Scene — Heroes of Envel (v0.25.4).

Plays after completing Level 25 ('Final') in 4 smooth animated acts:
  Act 1 (0..6.5s)  — Dawn Over Petersburg: rain stops, golden sunrise breaks over the roofs,
                     heroes stand united beside Lena's amber crystal & Vell's golden butterfly.
  Act 2 (6.5..13s) — Part I Campaign Chronicle & Real Player Stats (levels, cameras, coins, records)
                     with Backvit's warm farewell... and an ominous hint.
  Act 3 (13..20.5s)— Post-Credits Cliffhanger: a dimensional rift opens from 16-bit pixels into
                     radiant 32-bit shards — "ЭТО НЕ КОНЕЦ • ПРОДОЛЖЕНИЕ СЛЕДУЕТ • ЧАСТЬ II (32-BIT)".
  Act 4 (20.5s+)   — Interactive Finale Screen with Part II emblem and navigation buttons.
"""

from __future__ import annotations

import math
import random

import pygame

from src.core.progression import TOTAL_WORLD_LEVELS, format_level_time
from src.core.settings import PALETTE, SPRITES_DIR, VIRTUAL_HEIGHT, VIRTUAL_WIDTH
from src.scenes.base import Scene
from src.ui.widgets import draw_menu_button, draw_panel


class PartOneEndingScene(Scene):
    """Cinematic epilogue for completing Part I (16-bit, Levels 1–25) & teasing Part II (32-bit)."""

    ACT1_END = 6.5
    ACT2_END = 13.0
    ACT3_END = 20.5

    def __init__(
        self,
        engine,
        hero_id: str = "art",
        lena_amber_ending: bool = False,
    ) -> None:
        super().__init__(engine)
        self.hero_id = hero_id
        self.lena_amber_ending = lena_amber_ending
        self.time = 0.0
        self.selected_idx = 0
        self._chime_played_act3 = False

        # Deterministic starfield & rift sparks
        rng = random.Random(25032)
        self._stars: list[tuple[float, float, float, int]] = [
            (rng.uniform(0, VIRTUAL_WIDTH), rng.uniform(0, 155), rng.uniform(0.6, 2.4), rng.choice((1, 1, 2)))
            for _ in range(72)
        ]
        self._embers: list[list[float]] = [
            [rng.uniform(0, VIRTUAL_WIDTH), rng.uniform(20, VIRTUAL_HEIGHT), rng.uniform(8.0, 22.0), rng.uniform(0.0, math.tau)]
            for _ in range(34)
        ]
        self._rift_shards: list[tuple[float, float, float, tuple[int, int, int]]] = [
            (
                rng.uniform(0.0, math.tau),
                rng.uniform(22.0, 96.0),
                rng.uniform(0.6, 1.9),
                rng.choice(((86, 246, 255), (255, 214, 96), (178, 126, 255), (255, 246, 210))),
            )
            for _ in range(36)
        ]

        # Load hero idle frames so the actual heroes stand under the Petersburg sunrise!
        sp = self.engine.sprites
        self._hero_sprites: dict[str, pygame.Surface] = {}
        for hid in ("art", "kira", "phil", "vic", "lena", "backvit"):
            path = SPRITES_DIR / f"{hid}_idle.png"
            if path.exists():
                fw, fh = (36, 44) if hid == "backvit" else (56, 64)
                frames_r, _ = sp.load_strip(path, fw, fh)
                if frames_r:
                    self._hero_sprites[hid] = frames_r[0]

        # Snapshot real campaign stats
        prog = self.engine.progression
        self.completed_levels = sum(
            1 for n in range(1, TOTAL_WORLD_LEVELS + 1) if n in prog.completed_levels
        )
        self.cameras_found = len(prog.found_cameras)
        self.coins_total = prog.coins
        self.all_level25_heroes_done = len(prog.missing_heroes_for_level(25)) == 0
        self.full_100_clear = self.completed_levels >= TOTAL_WORLD_LEVELS and self.all_level25_heroes_done
        best_times = [
            t for n in range(1, TOTAL_WORLD_LEVELS + 1)
            if (t := prog.get_best_time(n)) is not None
        ]
        self.total_record_time = sum(best_times) if best_times else None

    def on_enter(self) -> None:
        self.engine.progression.mark_finale_watched()
        self.engine.audio.play_music("menu_theme", fade_ms=900)
        self.engine.audio.play("level_complete", 0.85)

    def _act(self) -> int:
        if self.time < self.ACT1_END:
            return 1
        if self.time < self.ACT2_END:
            return 2
        if self.time < self.ACT3_END:
            return 3
        return 4

    def _options(self) -> list[tuple[str, str]]:
        return [
            ("Карта уровней", "map"),
            ("Пересмотреть финал", "replay"),
            ("Главное меню", "menu"),
        ]

    def _activate(self, action: str) -> None:
        self.engine.audio.play("ui_select")
        if action == "replay":
            self.time = 0.0
            self._chime_played_act3 = False
            self.selected_idx = 0
            return
        if action == "map":
            from src.scenes.world_map import WorldMapScene

            self.engine.set_scene(WorldMapScene(self.engine, focus_level=TOTAL_WORLD_LEVELS))
            return
        from src.scenes.main_menu import MainMenuScene

        self.engine.set_scene(MainMenuScene(self.engine))

    def update(self, dt: float) -> None:
        self.time += dt
        for e in self._embers:
            e[1] -= e[2] * dt
            e[0] += math.sin(self.time * 1.6 + e[3]) * 7.0 * dt
            if e[1] < -6:
                e[1] = VIRTUAL_HEIGHT + 6

        if self.time >= self.ACT2_END and not self._chime_played_act3:
            self._chime_played_act3 = True
            self.engine.audio.play("time_freeze", 0.7)

        inp = self.engine.input
        act = self._act()

        if act < 4:
            # Skip to next act on confirm / click, or jump straight to finale menu on Esc
            if inp.back_pressed:
                self.time = self.ACT3_END
                self.engine.audio.play("ui_move", 0.6)
            elif inp.confirm_pressed or inp.mouse_just_pressed(1):
                if act == 1:
                    self.time = self.ACT1_END
                elif act == 2:
                    self.time = self.ACT2_END
                else:
                    self.time = self.ACT3_END
                self.engine.audio.play("ui_move", 0.6)
            return

        opts = self._options()
        if inp.pressed(pygame.K_UP, pygame.K_w, pygame.K_LEFT, pygame.K_a):
            self.selected_idx = (self.selected_idx - 1) % len(opts)
            self.engine.audio.play("ui_move")
        elif inp.pressed(pygame.K_DOWN, pygame.K_s, pygame.K_RIGHT, pygame.K_d):
            self.selected_idx = (self.selected_idx + 1) % len(opts)
            self.engine.audio.play("ui_move")
        elif inp.confirm_pressed:
            self._activate(opts[self.selected_idx][1])
        elif inp.back_pressed:
            self._activate("menu")

        for i, (_, action) in enumerate(opts):
            r = self._button_rect(i)
            if r.collidepoint(inp.mouse_pos):
                self.selected_idx = i
                if inp.mouse_just_pressed(1):
                    self._activate(action)

    def _button_rect(self, idx: int) -> pygame.Rect:
        btn_w = 132
        gap = 12
        total_w = btn_w * 3 + gap * 2
        x0 = (VIRTUAL_WIDTH - total_w) // 2
        return pygame.Rect(x0 + idx * (btn_w + gap), VIRTUAL_HEIGHT - 36, btn_w, 22)

    # ------------------------------------------------------------------
    # Pixel-art Canvas Rendering (480x270)
    # ------------------------------------------------------------------

    def render(self, surface: pygame.Surface) -> None:
        act = self._act()
        if act in (1, 2):
            self._render_petersburg_dawn(surface, act)
        else:
            self._render_part2_rift(surface, act)

    def _render_petersburg_dawn(self, surface: pygame.Surface, act: int) -> None:
        # Smooth sunrise progress across Acts 1-2
        dawn_p = min(1.0, self.time / 5.5)

        # Sky gradient: deep Petersburg night -> warm rose-gold dawn
        for row in range(0, 196, 2):
            t = row / 196.0
            r = int((14 + 34 * dawn_p) + t * (28 + 158 * dawn_p))
            g = int((20 + 26 * dawn_p) + t * (26 + 92 * dawn_p))
            b = int((42 + 24 * dawn_p) + t * (40 + 44 * dawn_p))
            pygame.draw.rect(surface, (min(255, r), min(255, g), min(255, b)), (0, row, VIRTUAL_WIDTH, 2))

        # Fading stars at the top of the dawn sky
        star_vis = max(0.0, 1.0 - dawn_p * 0.72)
        for sx, sy, phase, sz in self._stars:
            if sy < 110:
                tw = 0.55 + 0.45 * math.sin(self.time * 2.6 + phase)
                col = int(210 * star_vis * tw)
                if col > 28:
                    pygame.draw.rect(surface, (col, col, min(255, col + 24)), (int(sx), int(sy), sz, sz))

        # Rising sun disc + warm glow behind Petersburg spire silhouette
        sun_y = int(196 - 48 * dawn_p)
        sun_x = VIRTUAL_WIDTH // 2
        glow = pygame.Surface((180, 140), pygame.SRCALPHA)
        for rad, alpha in ((78, 22), (56, 36), (36, 58), (20, 96)):
            pygame.draw.circle(glow, (255, 206, 128, int(alpha * dawn_p)), (90, 70), rad)
        surface.blit(glow, (sun_x - 90, sun_y - 70))
        if dawn_p > 0.15:
            pygame.draw.circle(surface, (255, 238, 178), (sun_x, sun_y), 14)

        # Iconic St. Petersburg skyline silhouette: Admiralty/Petropavlovsk spire, dome & drawbridge!
        sky_col = (26, 28, 44)
        sky_hi = (48, 46, 68)
        # Left classical roofs & chimneys
        pygame.draw.rect(surface, sky_col, (0, 148, 142, 64))
        pygame.draw.rect(surface, sky_hi, (12, 138, 52, 74))
        pygame.draw.rect(surface, sky_col, (76, 142, 66, 70))
        # Central Cathedral Dome + Golden Spire
        pygame.draw.ellipse(surface, sky_col, (160, 128, 56, 48))
        pygame.draw.rect(surface, sky_col, (152, 152, 72, 60))
        # Spire on right-center
        pygame.draw.polygon(surface, (212, 184, 98), [(240, 82), (236, 138), (244, 138)])
        pygame.draw.rect(surface, sky_col, (226, 138, 28, 74))
        # Right Petersburg rooftops & classic raised drawbridge wings
        pygame.draw.rect(surface, sky_col, (338, 144, 142, 68))
        pygame.draw.rect(surface, sky_hi, (388, 134, 62, 78))
        # Distant Neva Palace Bridge silhouette
        pygame.draw.polygon(surface, sky_col, [(262, 196), (294, 158), (299, 162), (274, 196)])
        pygame.draw.polygon(surface, sky_col, [(334, 196), (304, 158), (299, 162), (322, 196)])
        # Warm lit windows waking up in the city
        for wx in range(18, 136, 16):
            for wy in (154, 168):
                if (wx + wy) % 3 != 0:
                    pygame.draw.rect(surface, (255, 214, 118), (wx, wy, 5, 7))
        for wx in range(350, 466, 16):
            for wy in (152, 166):
                if (wx + wy) % 2 == 0:
                    pygame.draw.rect(surface, (255, 208, 110), (wx, wy, 5, 7))

        # Foreground granite Neva embankment / cobblestone promenade
        ground_y = 208
        pygame.draw.rect(surface, (42, 46, 58), (0, ground_y, VIRTUAL_WIDTH, VIRTUAL_HEIGHT - ground_y))
        pygame.draw.rect(surface, (96, 102, 118), (0, ground_y, VIRTUAL_WIDTH, 3))
        for gx in range(0, VIRTUAL_WIDTH, 24):
            pygame.draw.rect(surface, (56, 60, 74), (gx + 2, ground_y + 6, 20, 8))
            pygame.draw.rect(surface, (34, 38, 48), (gx + 8, ground_y + 18, 18, 8))

        # Heroes standing together in victory on the embankment!
        lineup = [
            ("backvit", 104),
            ("art", 162),
            ("kira", 206),
            ("phil", 252),
            ("vic", 296),
        ]
        for hid, hx in lineup:
            spr = self._hero_sprites.get(hid)
            if spr is not None:
                bob = int(math.sin(self.time * 2.4 + hx * 0.05) * 1.5)
                foot_pad = 3 if hid == "backvit" else 10
                pygame.draw.ellipse(surface, (18, 20, 28), (hx - 12, ground_y - 2, 24, 5))
                surface.blit(spr, (hx - spr.get_width() // 2, ground_y - spr.get_height() + foot_pad + bob))

        # Lena's glowing amber crystal (memorializing her sacrifice / fate) on the right embankment
        ax, ay = 356, ground_y
        lena_spr = self._hero_sprites.get("lena")
        if lena_spr is not None:
            surface.blit(lena_spr, (ax - lena_spr.get_width() // 2, ay - lena_spr.get_height() + 10))
        crystal = pygame.Surface((40, 56), pygame.SRCALPHA)
        pts = [(20, 2), (34, 14), (36, 42), (28, 54), (12, 54), (4, 42), (6, 14)]
        pygame.draw.polygon(crystal, (255, 164, 34, 138), pts)
        pygame.draw.polygon(crystal, (255, 224, 116, 210), [(20, 2), (34, 14), (22, 26), (10, 14)])
        pygame.draw.polygon(crystal, (255, 244, 184, 225), pts, 2)
        surface.blit(crystal, (ax - 20, ay - 52))

        # Vell's golden butterfly gently fluttering above Vic & the amber crystal!
        bx = 326 + math.sin(self.time * 1.9) * 16.0
        by = 160 + math.cos(self.time * 2.7) * 7.0
        flap = int(abs(math.sin(self.time * 14.0)) * 5) + 2
        pygame.draw.polygon(surface, (255, 232, 92), [(int(bx), int(by)), (int(bx - flap - 2), int(by - 4)), (int(bx - flap), int(by + 3))])
        pygame.draw.polygon(surface, (255, 232, 92), [(int(bx), int(by)), (int(bx + flap + 2), int(by - 4)), (int(bx + flap), int(by + 3))])
        pygame.draw.circle(surface, (255, 250, 210), (int(bx), int(by)), 1)

        # Rising golden dawn embers
        for ex, ey, _, phase in self._embers:
            tw = 0.5 + 0.5 * math.sin(self.time * 3.0 + phase)
            col = (255, int(200 + 48 * tw), int(104 + 60 * tw))
            pygame.draw.rect(surface, col, (int(ex), int(ey), 2, 2))

        # Slight dim during Act 2 so the Chronicle stats panel pops cleanly
        if act == 2:
            dim = pygame.Surface((VIRTUAL_WIDTH, VIRTUAL_HEIGHT), pygame.SRCALPHA)
            dim.fill((8, 10, 20, 118))
            surface.blit(dim, (0, 0))

    def _render_part2_rift(self, surface: pygame.Surface, act: int) -> None:
        # Deep cosmic void transitioning from 16-bit dark night to radiant 32-bit dimensional rift!
        t3 = max(0.0, self.time - self.ACT2_END)
        rift_p = min(1.0, t3 / 3.2)

        for row in range(0, VIRTUAL_HEIGHT, 2):
            f = row / VIRTUAL_HEIGHT
            r = int(8 + 14 * math.sin(f * math.pi) * rift_p)
            g = int(10 + 18 * math.sin(f * math.pi) * rift_p)
            b = int(24 + 42 * math.sin(f * math.pi) * rift_p)
            pygame.draw.rect(surface, (r, g, b), (0, row, VIRTUAL_WIDTH, 2))

        # Twinkling deep-space stars
        for sx, sy, phase, sz in self._stars:
            tw = 0.5 + 0.5 * math.sin(self.time * 2.2 + phase)
            c = max(0, min(255, int(90 + 150 * tw)))
            pygame.draw.rect(surface, (c, min(255, c + 20), 255), (int(sx), int(sy), sz, sz))

        # Central dimensional rift (16-bit pixels transforming into luminous 32-bit crystalline portal!)
        cx, cy = VIRTUAL_WIDTH // 2, 126
        pulse = 1.0 + 0.08 * math.sin(self.time * 3.4)
        glow = pygame.Surface((260, 180), pygame.SRCALPHA)
        for rad, col in (
            (int(82 * rift_p * pulse), (64, 212, 255, 22)),
            (int(58 * rift_p * pulse), (146, 106, 255, 36)),
            (int(36 * rift_p * pulse), (86, 248, 244, 62)),
            (int(18 * rift_p * pulse), (255, 240, 188, 120)),
        ):
            if rad > 2:
                pygame.draw.ellipse(glow, col, (130 - rad, 90 - int(rad * 0.62), rad * 2, int(rad * 1.24)))
        surface.blit(glow, (cx - 130, cy - 90))

        # Rotating dimensional energy rings
        if rift_p > 0.12:
            rx = int(68 * rift_p * pulse)
            ry = int(26 * rift_p * pulse)
            pygame.draw.ellipse(surface, (82, 242, 255), (cx - rx, cy - ry, rx * 2, ry * 2), 1)
            rx2 = int(46 * rift_p)
            ry2 = int(40 * rift_p)
            pygame.draw.ellipse(surface, (255, 214, 102), (cx - rx2, cy - ry2, rx2 * 2, ry2 * 2), 1)

        # Orbiting 16-bit -> 32-bit shards spiraling into the Part II portal
        for ang0, dist0, spd, col in self._rift_shards:
            ang = ang0 + self.time * spd
            d = dist0 * (0.45 + 0.55 * rift_p)
            px = cx + math.cos(ang) * d * 1.45
            py = cy + math.sin(ang) * d * 0.62
            sz = 3 if dist0 < 54 else 2
            pygame.draw.rect(surface, col, (int(px), int(py), sz, sz))

        # Horizontal cinematic letterbox bars in Act 3
        bar_h = 18 if act == 3 else 10
        pygame.draw.rect(surface, (4, 5, 10), (0, 0, VIRTUAL_WIDTH, bar_h))
        pygame.draw.rect(surface, (4, 5, 10), (0, VIRTUAL_HEIGHT - bar_h, VIRTUAL_WIDTH, bar_h))

    # ------------------------------------------------------------------
    # Crisp HD UI Overlay Rendering
    # ------------------------------------------------------------------

    def render_ui(self, ui_surface: pygame.Surface) -> None:
        act = self._act()
        fonts = self.engine.fonts

        if act == 1:
            # Act 1: Dawn Over Petersburg
            box = pygame.Rect(48, 16, VIRTUAL_WIDTH - 96, 62)
            draw_panel(ui_surface, box, bg=(12, 16, 28), border=PALETTE["panel_gold"], accent_top=(255, 208, 96))
            fonts.draw_text(
                ui_surface,
                "МОРГАРТ ПОВЕРЖЕН НАВСЕГДА",
                (VIRTUAL_WIDTH // 2, 32),
                color=PALETTE["text_gold"],
                size=13,
                bold=True,
                center=True,
            )
            sub = (
                "Лена осталась в янтаре... но Петербург свободен, а небо светлеет."
                if self.lena_amber_ending
                else "Туман рассеивается над Петербургом. Все 25 жителей освобождены."
            )
            fonts.draw_text(
                ui_surface,
                sub,
                (VIRTUAL_WIDTH // 2, 50),
                color=PALETTE["text_light"],
                size=8,
                center=True,
            )
            fonts.draw_text(
                ui_surface,
                "Нажми Enter / A / ЛКМ, чтобы продолжить",
                (VIRTUAL_WIDTH // 2, VIRTUAL_HEIGHT - 12),
                color=(210, 218, 234),
                size=6,
                center=True,
            )
            return

        if act == 2:
            # Act 2: Part I Chronicle & Real Player Stats
            box = pygame.Rect(64, 24, VIRTUAL_WIDTH - 128, 178)
            draw_panel(ui_surface, box, bg=PALETTE["panel_dark"], border=PALETTE["panel_gold"], accent_top=PALETTE["vic_green"])
            fonts.draw_text(
                ui_surface,
                "ГЕРОИ ЭНВЕЛЛА — ЧАСТЬ I ПРОЙДЕНА!",
                (VIRTUAL_WIDTH // 2, 42),
                color=PALETTE["text_gold"],
                size=12,
                bold=True,
                center=True,
            )
            if self.full_100_clear:
                fonts.draw_text(
                    ui_surface,
                    "★ ПОЛНОЕ ПРОХОЖДЕНИЕ • ВСЕ 25 УРОВНЕЙ И ВСЕ ГЕРОИ ★",
                    (VIRTUAL_WIDTH // 2, 58),
                    color=(126, 250, 174),
                    size=7,
                    bold=True,
                    center=True,
                )
            else:
                fonts.draw_text(
                    ui_surface,
                    "16-битная кампания • 25 уровней от Альп до ночного Петербурга",
                    (VIRTUAL_WIDTH // 2, 58),
                    color=(188, 212, 242),
                    size=7,
                    center=True,
                )

            stats_rows = [
                ("Пройдено уровней:", f"{self.completed_levels} / {TOTAL_WORLD_LEVELS}", PALETTE["text_gold"]),
                ("Найдено мини-камер:", f"{self.cameras_found} / {TOTAL_WORLD_LEVELS}", (118, 242, 248)),
                ("Монет в казне:", f"{self.coins_total}", (255, 224, 102)),
            ]
            if self.total_record_time is not None:
                stats_rows.append(("Сумма лучших времён:", format_level_time(self.total_record_time), (144, 246, 184)))

            y = 78
            for lbl, val, vcol in stats_rows:
                fonts.draw_text(ui_surface, lbl, (96, y), color=PALETTE["text_light"], size=8)
                fonts.draw_text(ui_surface, val, (VIRTUAL_WIDTH - 96, y), color=vcol, size=8, bold=True, right=True)
                y += 18

            # Backvit's warm line transitioning into the cliffhanger
            fonts.draw_text(
                ui_surface,
                "Баквит: «Вы спасли этот мир... Но слышите тихий гул за краем карты?»",
                (VIRTUAL_WIDTH // 2, 166),
                color=(255, 222, 142),
                size=7,
                bold=True,
                center=True,
            )
            fonts.draw_text(
                ui_surface,
                "«В янтаре вспыхнула искра. История ещё не закончена...»",
                (VIRTUAL_WIDTH // 2, 180),
                color=(180, 214, 248),
                size=7,
                center=True,
            )
            fonts.draw_text(
                ui_surface,
                "Нажми Enter / A / ЛКМ, чтобы продолжить",
                (VIRTUAL_WIDTH // 2, VIRTUAL_HEIGHT - 12),
                color=(210, 218, 234),
                size=6,
                center=True,
            )
            return

        # Act 3 & Act 4: Part II (32-bit) Cliffhanger & Teaser
        t3 = max(0.0, self.time - self.ACT2_END)
        fonts.draw_text(
            ui_surface,
            "ЭТО ЕЩЁ НЕ КОНЕЦ...",
            (VIRTUAL_WIDTH // 2, 42),
            color=(142, 238, 255),
            size=10,
            bold=True,
            center=True,
        )

        if t3 >= 1.2 or act == 4:
            fonts.draw_text(
                ui_surface,
                "ПРОДОЛЖЕНИЕ СЛЕДУЕТ",
                (VIRTUAL_WIDTH // 2, 86),
                color=PALETTE["text_gold"],
                size=18,
                bold=True,
                center=True,
            )

        if t3 >= 2.4 or act == 4:
            card = pygame.Rect(74, 114, VIRTUAL_WIDTH - 148, 86)
            draw_panel(ui_surface, card, bg=(10, 14, 28), border=(86, 236, 255), accent_top=PALETTE["panel_gold"])
            fonts.draw_text(
                ui_surface,
                "ГЕРОИ ЭНВЕЛЛА • ЧАСТЬ II",
                (VIRTUAL_WIDTH // 2, 132),
                color=(255, 236, 152),
                size=12,
                bold=True,
                center=True,
            )
            fonts.draw_text(
                ui_surface,
                "НОВЫЙ 32-BIT ДВИЖОК  •  НОВЫЕ МИРЫ И СЕКРЕТЫ",
                (VIRTUAL_WIDTH // 2, 152),
                color=(116, 244, 255),
                size=8,
                bold=True,
                center=True,
            )
            fonts.draw_text(
                ui_surface,
                "Вторая глава уже впереди — судьба Лены, Крипа и Энвелла ждёт.",
                (VIRTUAL_WIDTH // 2, 170),
                color=PALETTE["text_light"],
                size=7,
                center=True,
            )
            fonts.draw_text(
                ui_surface,
                "Спасибо за прохождение Первой части!",
                (VIRTUAL_WIDTH // 2, 185),
                color=(158, 246, 188),
                size=7,
                bold=True,
                center=True,
            )

        if act == 3:
            fonts.draw_text(
                ui_surface,
                "Enter / A / ЛКМ — перейти к кнопкам",
                (VIRTUAL_WIDTH // 2, VIRTUAL_HEIGHT - 9),
                color=(188, 206, 232),
                size=6,
                center=True,
            )
        else:
            for i, (label, _) in enumerate(self._options()):
                draw_menu_button(
                    ui_surface,
                    fonts,
                    self._button_rect(i),
                    label,
                    selected=(i == self.selected_idx),
                )
