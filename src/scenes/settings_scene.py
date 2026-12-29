"""Settings Scene: expanded Audio/Display/Gameplay/Controls settings (2-column layout)
plus a living interactive Creep perched on top that unlocks the secret Cheat Cube after 5 clicks!"""

from __future__ import annotations

import math
import random
from typing import List, Tuple

import pygame

from src.core.progression import HERO_MAX_LEVELS
from src.core.settings import PALETTE, SPRITES_DIR, UI_SCALE, VIRTUAL_HEIGHT, VIRTUAL_WIDTH
from src.data.heroes import PLAYABLE_HEROES
from src.scenes.base import Scene
from src.ui.widgets import draw_menu_button, draw_panel

_REWARD_LEFT: tuple[tuple[str, str], ...] = (
    ("art_sword", "Меч Баквита (Арт)"),
    ("phil_freezeball", "Фризболл (Филл)"),
    ("kira_creep", "Питомец Крип (Кира)"),
)
_REWARD_RIGHT: tuple[tuple[str, str], ...] = (
    ("art_speed", "Сапоги +10% (Арт)"),
    ("kira_style", "Капюшон/Неон (Кира)"),
    ("phil_extra_spells", "Кристалл (Филл)"),
    ("vic_extra_fireball", "Огн. модуль (Вик)"),
)

_SHAKE_STEPS: tuple[float, ...] = (0.0, 0.5, 1.0)
_SHAKE_LABELS = {0.0: "Выкл", 0.5: "50%", 1.0: "100%"}


class SettingsScene(Scene):
    def __init__(self, engine) -> None:
        super().__init__(engine)
        self.selected = 0
        self.total_items = 13  # 0..5 left column, 6..11 right column, 12 Back
        self.notice_text = ""
        self.notice_color: Tuple[int, int, int] = PALETTE["vic_green"]
        self.notice_timer = 0.0
        self.reset_confirm_timer = 0.0
        self.time = 0.0

        # Living Creep perched on top of the Settings panel!
        self.creep_frames_r, self.creep_frames_l = self.engine.sprites.load_strip(
            SPRITES_DIR / "creep_pet.png", 22, 22
        )
        self._creep_ui_r = [
            pygame.transform.scale(f, (f.get_width() * UI_SCALE, f.get_height() * UI_SCALE))
            for f in self.creep_frames_r
        ]
        self._creep_ui_l = [
            pygame.transform.scale(f, (f.get_width() * UI_SCALE, f.get_height() * UI_SCALE))
            for f in self.creep_frames_l
        ]
        self.creep_rect = pygame.Rect(344, 2, 34, 28)
        self.creep_clicks = 0
        self.creep_hop_timer = 0.0
        self.creep_flap_timer = 0.0
        self.creep_look_timer = 2.2
        self.creep_facing = -1
        self._sparks: List[list] = []

        # Secret Cheat Cube (unlocked after clicking living Creep 5 times!)
        self.cube_unlocked = False
        self.cube_open = False
        self.cube_rect = pygame.Rect(420, 27, 22, 22)
        self.cube_hero_idx = 0
        self.cube_notice = ""
        self.cube_notice_timer = 0.0
        self._cube_pulse_timer = 0.0

    def _set_notice(self, text: str, color: Tuple[int, int, int] = PALETTE["vic_green"], duration: float = 2.2) -> None:
        self.notice_text = text
        self.notice_color = color
        self.notice_timer = duration

    def _emit_sparks(self, cx: float, cy: float, colors: Tuple[Tuple[int, int, int], ...], count: int = 10) -> None:
        for _ in range(count):
            ang = random.uniform(0.0, math.tau)
            spd = random.uniform(22.0, 74.0)
            self._sparks.append(
                [cx, cy, math.cos(ang) * spd, math.sin(ang) * spd - 16.0, random.uniform(0.28, 0.55), random.choice(colors)]
            )

    def _go_back(self) -> None:
        from src.scenes.main_menu import MainMenuScene

        self.engine.audio.play("ui_move")
        self.engine.config.save()
        self.engine.set_scene(MainMenuScene(self.engine))

    @staticmethod
    def _item_rect(idx: int) -> pygame.Rect:
        if 0 <= idx <= 5:
            return pygame.Rect(36, 60 + idx * 22, 198, 18)
        if 6 <= idx <= 11:
            return pygame.Rect(246, 60 + (idx - 6) * 22, 198, 18)
        return pygame.Rect(140, 196, 200, 19)

    def _adjust(self, delta: int) -> None:
        cfg = self.engine.config
        if self.selected != 11:
            self.reset_confirm_timer = 0.0

        if self.selected == 0:
            cfg.sfx_volume = round(max(0.0, min(1.0, cfg.sfx_volume + delta * 0.1)), 2)
            self.engine.audio.set_volume(cfg.sfx_volume)
            self.engine.audio.play("ui_move")
            cfg.save()
        elif self.selected == 1:
            cfg.music_volume = round(max(0.0, min(1.0, cfg.music_volume + delta * 0.1)), 2)
            self.engine.audio.set_music_volume(cfg.music_volume)
            self.engine.audio.play("ui_move")
            cfg.save()
        elif self.selected == 2:
            cfg.fullscreen = not cfg.fullscreen
            self.engine.apply_display_settings()
            self.engine.audio.play("ui_select")
        elif self.selected == 3:
            scales = [2, 3, 4]
            idx = scales.index(cfg.window_scale) if cfg.window_scale in scales else 1
            cfg.window_scale = scales[(idx + delta) % len(scales)]
            if not cfg.fullscreen:
                self.engine.apply_display_settings()
            else:
                cfg.save()
            self.engine.audio.play("ui_move")
        elif self.selected == 4:
            cfg.show_fps = not cfg.show_fps
            cfg.save()
            self.engine.audio.play("ui_move")
        elif self.selected == 5:
            cfg.auto_hide_cursor = not cfg.auto_hide_cursor
            cfg.save()
            self.engine.audio.play("ui_move")
        elif self.selected == 6:
            idx = _SHAKE_STEPS.index(cfg.screen_shake) if cfg.screen_shake in _SHAKE_STEPS else 2
            cfg.screen_shake = _SHAKE_STEPS[(idx + delta) % len(_SHAKE_STEPS)]
            cfg.save()
            self.engine.audio.play("ui_move")
        elif self.selected == 7:
            cfg.combat_fx = not cfg.combat_fx
            cfg.save()
            self.engine.audio.play("ui_move")
        elif self.selected == 8:
            cfg.gamepad_rumble = not cfg.gamepad_rumble
            self.engine.input.rumble_enabled = cfg.gamepad_rumble
            cfg.save()
            self.engine.audio.play("ui_move")
            if cfg.gamepad_rumble:
                self.engine.input.rumble(0.35, 0.45, 90)
        elif self.selected == 9:
            cfg.show_timer = not cfg.show_timer
            cfg.save()
            self.engine.audio.play("ui_move")
        elif self.selected == 10:
            was_fs = cfg.fullscreen
            was_scale = cfg.window_scale
            cfg.reset_defaults()
            self.engine.audio.set_volume(cfg.sfx_volume)
            self.engine.audio.set_music_volume(cfg.music_volume)
            self.engine.input.rumble_enabled = cfg.gamepad_rumble
            if cfg.fullscreen != was_fs or (not cfg.fullscreen and cfg.window_scale != was_scale):
                self.engine.apply_display_settings()
            self.engine.audio.play("ui_select")
            self._set_notice("Настройки возвращены к стандартным!", PALETTE["text_gold"])
        elif self.selected == 11:
            if self.reset_confirm_timer <= 0.0:
                self.reset_confirm_timer = 3.5
                self.engine.audio.play("ui_move")
                self._set_notice("Нажми ещё раз, чтобы точно сбросить весь прогресс!", PALETTE["danger"], 3.5)
            else:
                self.reset_confirm_timer = 0.0
                self.engine.progression.reset()
                self.engine.audio.play("shield_break", 0.6)
                self._set_notice("Прогресс сброшен! Открыт только 1-й уровень.", PALETTE["vic_green"], 2.5)
        elif self.selected == 12:
            self._go_back()

    def _click_creep(self) -> None:
        self.creep_clicks += 1
        self.creep_hop_timer = 0.28
        self.creep_flap_timer = 0.50
        self.creep_facing = -self.creep_facing
        self.engine.audio.play("creep_chirp")
        self._emit_sparks(
            float(self.creep_rect.centerx),
            float(self.creep_rect.centery),
            ((94, 246, 212), (176, 102, 246), (255, 224, 102)),
            count=10,
        )
        if self.creep_clicks >= 5 and not self.cube_unlocked:
            self.cube_unlocked = True
            self._cube_pulse_timer = 1.4
            self.engine.audio.play("level_up")
            self._emit_sparks(
                float(self.cube_rect.centerx),
                float(self.cube_rect.centery),
                ((255, 224, 92), (186, 106, 255), (108, 248, 220)),
                count=22,
            )

    def _cube_set_notice(self, text: str) -> None:
        self.cube_notice = text
        self.cube_notice_timer = 2.0

    def _cube_layout(self) -> dict:
        """Single source of truth for clickable rectangles in the Secret Cube modal."""
        panel = pygame.Rect(34, 10, VIRTUAL_WIDTH - 68, VIRTUAL_HEIGHT - 20)
        return {
            "panel": panel,
            "hero_prev": pygame.Rect(166, 42, 22, 18),
            "hero_next": pygame.Rect(298, 42, 22, 18),
            "lvl_minus": pygame.Rect(166, 64, 22, 18),
            "lvl_plus": pygame.Rect(298, 64, 22, 18),
            "coin_btns": [
                (pygame.Rect(142, 88, 38, 17), -100, "-100"),
                (pygame.Rect(184, 88, 34, 17), -10, "-10"),
                (pygame.Rect(222, 88, 34, 17), 10, "+10"),
                (pygame.Rect(260, 88, 40, 17), 100, "+100"),
                (pygame.Rect(304, 88, 42, 17), 500, "+500"),
                (pygame.Rect(350, 88, 36, 17), None, "0"),
            ],
            "left_rewards": [
                (pygame.Rect(48, 120 + i * 20, 184, 17), key, lbl)
                for i, (key, lbl) in enumerate(_REWARD_LEFT)
            ],
            "unlock_lvl_btn": pygame.Rect(48, 120 + 3 * 20, 184, 17),
            # Bottom-left open slot right opposite "Открыть ВСЕ ур. + камеры" -> Unlock ALL Achievements!
            "unlock_ach_btn": pygame.Rect(48, 120 + 4 * 20, 184, 17),
            "right_rewards": [
                (pygame.Rect(248, 120 + i * 20, 184, 17), key, lbl)
                for i, (key, lbl) in enumerate(_REWARD_RIGHT)
            ],
            "unlock_all_btn": pygame.Rect(248, 120 + 4 * 20, 184, 17),
            "grant_all": pygame.Rect(48, 224, 120, 18),
            "grant_all_heroes": pygame.Rect(174, 224, 132, 18),
            "close": pygame.Rect(312, 224, 120, 18),
        }

    def _update_cube_modal(self, dt: float) -> None:
        if self.cube_notice_timer > 0.0:
            self.cube_notice_timer = max(0.0, self.cube_notice_timer - dt)
        inp = self.engine.input
        prog = self.engine.progression
        hero = PLAYABLE_HEROES[self.cube_hero_idx]
        max_lv = HERO_MAX_LEVELS.get(hero.id, 1)

        if inp.back_pressed:
            self.cube_open = False
            self.engine.audio.play("ui_move")
            return

        # Direct keyboard digit typing for ANY exact coin amount!
        for k in range(pygame.K_0, pygame.K_9 + 1):
            if k in inp.keys_pressed:
                digit = k - pygame.K_0
                new_c = min(999999, prog.coins * 10 + digit)
                prog.set_coins(new_c)
                self.engine.audio.play("coin", 0.4)
        for k in range(pygame.K_KP0, pygame.K_KP9 + 1):
            if k in inp.keys_pressed:
                digit = k - pygame.K_KP0
                new_c = min(999999, prog.coins * 10 + digit)
                prog.set_coins(new_c)
                self.engine.audio.play("coin", 0.4)
        if pygame.K_BACKSPACE in inp.keys_pressed:
            prog.set_coins(prog.coins // 10)
            self.engine.audio.play("ui_move", 0.5)

        if inp.pressed(pygame.K_LEFT, pygame.K_a):
            self.cube_hero_idx = (self.cube_hero_idx - 1) % len(PLAYABLE_HEROES)
            self.engine.audio.play("ui_move")
        elif inp.pressed(pygame.K_RIGHT, pygame.K_d):
            self.cube_hero_idx = (self.cube_hero_idx + 1) % len(PLAYABLE_HEROES)
            self.engine.audio.play("ui_move")

        if not inp.mouse_just_pressed(1) and not inp.mouse_just_pressed(3):
            return

        mx, my = inp.mouse_pos
        lmb = inp.mouse_just_pressed(1)
        lay = self._cube_layout()

        if lmb and lay["hero_prev"].collidepoint((mx, my)):
            self.cube_hero_idx = (self.cube_hero_idx - 1) % len(PLAYABLE_HEROES)
            self.engine.audio.play("ui_move")
            return
        if lmb and lay["hero_next"].collidepoint((mx, my)):
            self.cube_hero_idx = (self.cube_hero_idx + 1) % len(PLAYABLE_HEROES)
            self.engine.audio.play("ui_move")
            return
        if lmb and lay["lvl_minus"].collidepoint((mx, my)):
            cur = prog.get_hero_level(hero.id)
            nl = prog.force_set_hero_level(hero.id, max(1, cur - 1))
            self.engine.audio.play("ui_move")
            self._cube_set_notice(f"{hero.name}: Уровень {nl}")
            return
        if lmb and lay["lvl_plus"].collidepoint((mx, my)):
            cur = prog.get_hero_level(hero.id)
            nl = prog.force_set_hero_level(hero.id, min(max_lv, cur + 1))
            self.engine.audio.play("level_up" if nl > cur else "ui_move")
            self._cube_set_notice(f"{hero.name}: Уровень {nl}")
            return

        if lmb:
            for rect, delta, _ in lay["coin_btns"]:
                if rect.collidepoint((mx, my)):
                    if delta is None:
                        prog.set_coins(0)
                    else:
                        prog.set_coins(prog.coins + delta)
                    self.engine.audio.play("coin", 0.55)
                    self._cube_set_notice(f"Монеты: {prog.coins}")
                    return

            for rect, key, lbl in lay["left_rewards"] + lay["right_rewards"]:
                if rect.collidepoint((mx, my)):
                    on = prog.toggle_reward(key)
                    self.engine.audio.play("shop_buy" if on else "ui_move")
                    self._cube_set_notice(f"{lbl}: {'ВКЛ' if on else 'ВЫКЛ'}")
                    return

        rmb = inp.mouse_just_pressed(3)
        if (lmb or rmb) and lay["unlock_lvl_btn"].collidepoint((mx, my)):
            from src.scenes.world_map import PLAYABLE_LEVELS

            max_playable = max(PLAYABLE_LEVELS)
            step_d = 1 if lmb else -1
            nxt = ((prog.unlocked_level - 1 + step_d) % max_playable) + 1
            prog.set_unlocked_level(nxt)
            self.engine.audio.play("ui_select")
            self._cube_set_notice(f"Открыты уровни: 1..{nxt}")
            return

        if lmb and lay["unlock_ach_btn"].collidepoint((mx, my)):
            prog.unlock_all_achievements()
            self.engine.audio.play("level_up")
            self._cube_set_notice("Открыты ВСЕ достижения и 25 мини-камер!")
            return

        if lmb and lay["unlock_all_btn"].collidepoint((mx, my)):
            from src.scenes.world_map import PLAYABLE_LEVELS

            max_playable = max(PLAYABLE_LEVELS)
            prog.set_unlocked_level(max_playable)
            prog.completed_levels.update(PLAYABLE_LEVELS)
            prog.found_cameras.update(PLAYABLE_LEVELS)
            prog.finale_watched = True
            prog.save()
            self.engine.audio.play("level_up")
            self._cube_set_notice(f"Открыты ВСЕ {max_playable} ур., камеры и Арена волн!")
            return

        if lmb and lay["grant_all"].collidepoint((mx, my)):
            prog.grant_all_for_hero(hero.id)
            prog.set_coins(max(prog.coins, 200))
            self.engine.audio.play("level_up")
            self._cube_set_notice(f"{hero.name}: макс. ур. и все награды!")
            return
        if lmb and lay["grant_all_heroes"].collidepoint((mx, my)):
            for h in PLAYABLE_HEROES:
                prog.grant_all_for_hero(h.id)
            prog.set_coins(max(prog.coins, 500))
            self.engine.audio.play("level_up")
            self._cube_set_notice("ВСЕМ героям выданы макс. ур. и все награды!")
            return
        if lmb and lay["close"].collidepoint((mx, my)):
            self.cube_open = False
            self.engine.audio.play("ui_move")
            return

    def update(self, dt: float) -> None:
        self.time += dt
        if self.notice_timer > 0.0:
            self.notice_timer = max(0.0, self.notice_timer - dt)
        if self.reset_confirm_timer > 0.0:
            self.reset_confirm_timer = max(0.0, self.reset_confirm_timer - dt)
        if self.creep_hop_timer > 0.0:
            self.creep_hop_timer = max(0.0, self.creep_hop_timer - dt)
        if self.creep_flap_timer > 0.0:
            self.creep_flap_timer = max(0.0, self.creep_flap_timer - dt)
        if self._cube_pulse_timer > 0.0:
            self._cube_pulse_timer = max(0.0, self._cube_pulse_timer - dt)

        # Living Creep idle curiosity
        self.creep_look_timer -= dt
        if self.creep_look_timer <= 0.0:
            self.creep_look_timer = random.uniform(2.0, 4.2)
            self.creep_facing = -self.creep_facing
            self.creep_flap_timer = 0.35

        alive_sparks: List[list] = []
        for sp in self._sparks:
            sp[0] += sp[2] * dt
            sp[1] += sp[3] * dt
            sp[3] += 95.0 * dt
            sp[4] -= dt
            if sp[4] > 0.0:
                alive_sparks.append(sp)
        self._sparks = alive_sparks

        if self.cube_open:
            self._update_cube_modal(dt)
            return

        inp = self.engine.input
        if inp.back_pressed:
            self._go_back()
            return

        # Clicking the living Creep perched on top of the Settings panel (5 clicks -> reveals Cube!)
        if inp.mouse_just_pressed(1) and self.creep_rect.collidepoint(inp.mouse_pos):
            self._click_creep()
            return

        # Clicking the unlocked Secret Cube opens the reward/level/coins editor!
        if self.cube_unlocked and inp.mouse_just_pressed(1) and self.cube_rect.collidepoint(inp.mouse_pos):
            self.cube_open = True
            self.engine.audio.play("ui_select")
            return

        # Smart 2-column keyboard/gamepad navigation
        if inp.pressed(pygame.K_UP, pygame.K_w):
            if self.selected == 12:
                self.selected = 5
            elif self.selected in (0, 6):
                self.selected = 12
            else:
                self.selected -= 1
            self.engine.audio.play("ui_move")
        elif inp.pressed(pygame.K_DOWN, pygame.K_s):
            if self.selected in (5, 11):
                self.selected = 12
            elif self.selected == 12:
                self.selected = 0
            else:
                self.selected += 1
            self.engine.audio.play("ui_move")
        elif inp.pressed(pygame.K_TAB):
            if 0 <= self.selected <= 5:
                self.selected += 6
            elif 6 <= self.selected <= 11:
                self.selected -= 6
            self.engine.audio.play("ui_move")
        elif inp.pressed(pygame.K_LEFT, pygame.K_a):
            if self.selected in (0, 1, 3, 6):
                self._adjust(-1)
            elif 6 <= self.selected <= 11:
                self.selected -= 6
                self.engine.audio.play("ui_move")
        elif inp.pressed(pygame.K_RIGHT, pygame.K_d):
            if self.selected in (0, 1, 3, 6):
                self._adjust(1)
            elif 0 <= self.selected <= 5:
                self.selected += 6
                self.engine.audio.play("ui_move")
        elif inp.confirm_pressed:
            self._adjust(1)

        # Mouse interaction for all 13 items (left-half/RMB decreases sliders & cycles, wheel adjusts volume!)
        for i in range(self.total_items):
            rect = self._item_rect(i)
            if rect.collidepoint(inp.mouse_pos):
                self.selected = i
                if i in (0, 1) and inp.mouse_wheel_y != 0:
                    self._adjust(1 if inp.mouse_wheel_y > 0 else -1)
                elif inp.mouse_just_pressed(1):
                    if i in (0, 1, 3, 6):
                        delta = -1 if inp.mouse_pos[0] < rect.centerx else 1
                        self._adjust(delta)
                    else:
                        self._adjust(1)
                elif inp.mouse_just_pressed(3) and i in (0, 1, 3, 6):
                    self._adjust(-1)

    def render(self, surface: pygame.Surface) -> None:
        surface.fill(PALETTE["bg_night"])

    def _draw_magic_cube(self, ui_surface: pygame.Surface, hovered: bool) -> None:
        """Draws a glowing 3D pixel-art Envel Cube button inside Settings once unlocked!"""
        bob = int(math.sin(self.time * 4.5) * 2.0)
        cx = self.cube_rect.centerx * UI_SCALE
        cy = (self.cube_rect.centery + bob) * UI_SCALE
        r = 9 * UI_SCALE

        glow_r = r + (5 if hovered or self._cube_pulse_timer > 0.0 else 2) * UI_SCALE
        gcol = (255, 224, 96) if hovered or int(self.time * 6) % 2 == 0 else (186, 108, 255)
        pygame.draw.circle(ui_surface, gcol, (cx, cy), glow_r, 2)

        top_pts = [(cx, cy - r), (cx + r, cy - r // 2), (cx, cy), (cx - r, cy - r // 2)]
        left_pts = [(cx - r, cy - r // 2), (cx, cy), (cx, cy + r), (cx - r, cy + r // 2)]
        right_pts = [(cx + r, cy - r // 2), (cx, cy), (cx, cy + r), (cx + r, cy + r // 2)]
        pygame.draw.polygon(ui_surface, (248, 206, 92) if hovered else (228, 178, 66), top_pts)
        pygame.draw.polygon(ui_surface, (148, 74, 224), left_pts)
        pygame.draw.polygon(ui_surface, (86, 42, 154), right_pts)
        for pts in (top_pts, left_pts, right_pts):
            pygame.draw.polygon(ui_surface, (255, 242, 186) if hovered else (28, 20, 40), pts, 2)

        pygame.draw.circle(ui_surface, (255, 252, 224), (cx, cy - r // 2), 3)
        pygame.draw.circle(ui_surface, (112, 248, 220), (cx - r // 2, cy + 4), 2)
        pygame.draw.circle(ui_surface, (255, 224, 118), (cx + r // 2, cy + 4), 2)

    def _render_cube_modal(self, ui_surface: pygame.Surface) -> None:
        dim = pygame.Surface((VIRTUAL_WIDTH * UI_SCALE, VIRTUAL_HEIGHT * UI_SCALE))
        dim.fill((8, 6, 16))
        dim.set_alpha(188)
        ui_surface.blit(dim, (0, 0))

        lay = self._cube_layout()
        panel = lay["panel"]
        draw_panel(ui_surface, panel, bg=(20, 14, 30), border=PALETTE["panel_gold"], accent_top=(176, 96, 244))
        self.engine.fonts.draw_text(
            ui_surface,
            "КУБИК ЭНВЕЛЛА • РЕДАКТОР НАГРАД",
            (VIRTUAL_WIDTH // 2, 22),
            color=PALETTE["text_gold"],
            size=10,
            bold=True,
            center=True,
        )

        prog = self.engine.progression
        hero = PLAYABLE_HEROES[self.cube_hero_idx]
        cur_lv = prog.get_hero_level(hero.id)
        max_lv = HERO_MAX_LEVELS.get(hero.id, 1)
        mpos = self.engine.input.mouse_pos

        # Row 1: Hero selector
        self.engine.fonts.draw_text(ui_surface, "Герой:", (50, 51), color=PALETTE["text_light"], size=8, bold=True)
        draw_menu_button(ui_surface, self.engine.fonts, lay["hero_prev"], "<", selected=lay["hero_prev"].collidepoint(mpos))
        self.engine.fonts.draw_text(ui_surface, hero.name, (243, 51), color=hero.accent_color, size=9, bold=True, center=True)
        draw_menu_button(ui_surface, self.engine.fonts, lay["hero_next"], ">", selected=lay["hero_next"].collidepoint(mpos))

        # Row 2: Hero level selector
        self.engine.fonts.draw_text(ui_surface, "Уровень героя:", (50, 73), color=PALETTE["text_light"], size=8, bold=True)
        draw_menu_button(ui_surface, self.engine.fonts, lay["lvl_minus"], "-", selected=lay["lvl_minus"].collidepoint(mpos), disabled=(cur_lv <= 1))
        self.engine.fonts.draw_text(ui_surface, f"Ур. {cur_lv} / {max_lv}", (243, 73), color=PALETTE["text_gold"], size=9, bold=True, center=True)
        draw_menu_button(ui_surface, self.engine.fonts, lay["lvl_plus"], "+", selected=lay["lvl_plus"].collidepoint(mpos), disabled=(cur_lv >= max_lv))

        # Row 3: Coins (buttons + direct keyboard digits 0-9!)
        self.engine.fonts.draw_text(ui_surface, f"Монеты: {prog.coins}", (50, 96), color=(255, 224, 96), size=8, bold=True)
        for rect, _, lbl in lay["coin_btns"]:
            draw_menu_button(ui_surface, self.engine.fonts, rect, lbl, selected=rect.collidepoint(mpos))
        self.engine.fonts.draw_text(
            ui_surface,
            "Подсказка: можно вводить любое кол-во монет цифрами 0-9 / Backspace",
            (VIRTUAL_WIDTH // 2, 111),
            color=PALETTE["text_muted"],
            size=6,
            center=True,
        )

        # Row 4: Story & Shop Rewards toggles
        for rect, key, lbl in lay["left_rewards"] + lay["right_rewards"]:
            on = prog.has_any_reward(key)
            tag = f"{lbl}: {'ВКЛ' if on else 'ВЫКЛ'}"
            hov = rect.collidepoint(mpos)
            bg = (28, 52, 34) if on else (28, 22, 36)
            bdr = PALETTE["text_gold"] if hov else (PALETTE["vic_green"] if on else (96, 86, 116))
            draw_panel(ui_surface, rect, bg=bg, border=bdr, alpha=236)
            self.engine.fonts.draw_text(
                ui_surface,
                tag,
                (rect.centerx, rect.centery),
                color=PALETTE["vic_green"] if on else PALETTE["text_muted"],
                size=7,
                bold=on or hov,
                center=True,
            )

        # Unlocked levels cycler button
        ul_r = lay["unlock_lvl_btn"]
        hov_u = ul_r.collidepoint(mpos)
        draw_panel(ui_surface, ul_r, bg=(30, 34, 56), border=PALETTE["text_gold"] if hov_u else (112, 134, 186), alpha=236)
        self.engine.fonts.draw_text(
            ui_surface,
            f"Открыты ур.: 1..{prog.unlocked_level} (ЛКМ/ПКМ)",
            (ul_r.centerx, ul_r.centery),
            color=(172, 214, 255),
            size=7,
            bold=True,
            center=True,
        )

        # Bottom-left slot: Unlock ALL Achievements!
        ach_r = lay["unlock_ach_btn"]
        hov_ach = ach_r.collidepoint(mpos)
        draw_panel(ui_surface, ach_r, bg=(46, 38, 18), border=PALETTE["text_gold"] if hov_ach else (228, 186, 76), alpha=236)
        self.engine.fonts.draw_text(
            ui_surface,
            "Открыть все достижения",
            (ach_r.centerx, ach_r.centery),
            color=(255, 226, 108),
            size=7,
            bold=True,
            center=True,
        )

        # Bottom-right slot: One-click unlock ALL 25 levels + cameras + Wave Arena!
        ua_r = lay["unlock_all_btn"]
        hov_ua = ua_r.collidepoint(mpos)
        draw_panel(ui_surface, ua_r, bg=(34, 52, 42), border=PALETTE["text_gold"] if hov_ua else PALETTE["vic_green"], alpha=236)
        self.engine.fonts.draw_text(
            ui_surface,
            "Открыть ВСЕ ур. + камеры",
            (ua_r.centerx, ua_r.centery),
            color=PALETTE["vic_green"],
            size=7,
            bold=True,
            center=True,
        )

        # Bottom action buttons
        draw_menu_button(ui_surface, self.engine.fonts, lay["grant_all"], f"ВСЁ ({hero.name})", selected=lay["grant_all"].collidepoint(mpos))
        draw_menu_button(ui_surface, self.engine.fonts, lay["grant_all_heroes"], "ВСЕМ героям", selected=lay["grant_all_heroes"].collidepoint(mpos))
        draw_menu_button(ui_surface, self.engine.fonts, lay["close"], "Закрыть [Esc]", selected=lay["close"].collidepoint(mpos))

        if self.cube_notice_timer > 0.0:
            self.engine.fonts.draw_text(
                ui_surface,
                self.cube_notice,
                (VIRTUAL_WIDTH // 2, 250),
                color=PALETTE["vic_green"],
                size=7,
                bold=True,
                center=True,
            )

    def _draw_setting_cell(
        self,
        ui_surface: pygame.Surface,
        idx: int,
        text: str,
        value_color: Tuple[int, int, int] | None = None,
        bar_ratio: float | None = None,
        danger: bool = False,
    ) -> None:
        rect = self._item_rect(idx)
        sel = idx == self.selected
        if danger:
            bg = (68, 22, 28) if sel else (42, 16, 22)
            bdr = PALETTE["text_gold"] if sel else PALETTE["danger"]
            txt_c = (255, 224, 148) if sel else (255, 134, 134)
        elif sel:
            bg = (34, 24, 42)
            bdr = PALETTE["panel_gold"]
            txt_c = PALETTE["text_gold"]
        else:
            bg = (14, 17, 28)
            bdr = (54, 62, 82)
            txt_c = value_color if value_color is not None else (226, 230, 242)

        draw_panel(ui_surface, rect, bg=bg, border=bdr, alpha=236 if sel else 214)
        self.engine.fonts.draw_text(
            ui_surface,
            text,
            rect.center,
            color=txt_c,
            size=7,
            bold=sel or danger,
            center=True,
        )
        if bar_ratio is not None:
            bar_r = pygame.Rect((rect.x + 6) * UI_SCALE, (rect.bottom - 3) * UI_SCALE, (rect.w - 12) * UI_SCALE, 2 * UI_SCALE)
            pygame.draw.rect(ui_surface, (34, 40, 56), bar_r)
            fw = int(bar_r.w * max(0.0, min(1.0, bar_ratio)))
            if fw > 0:
                pygame.draw.rect(ui_surface, PALETTE["text_gold"] if sel else (92, 224, 212), (bar_r.x, bar_r.y, fw, bar_r.h))

    def render_ui(self, ui_surface: pygame.Surface) -> None:
        outer = pygame.Rect(24, 22, VIRTUAL_WIDTH - 48, VIRTUAL_HEIGHT - 30)
        draw_panel(ui_surface, outer, bg=PALETTE["panel_dark"], border=PALETTE["panel_gold"], accent_top=(156, 36, 44))
        self.engine.fonts.draw_text(
            ui_surface,
            "НАСТРОЙКИ",
            (VIRTUAL_WIDTH // 2, 35),
            color=PALETTE["text_gold"],
            size=12,
            bold=True,
            center=True,
        )

        # Column headers
        self.engine.fonts.draw_text(ui_surface, "ЗВУК И ЭКРАН", (135, 51), color=(146, 214, 255), size=7, bold=True, center=True)
        self.engine.fonts.draw_text(ui_surface, "ИГРА И УПРАВЛЕНИЕ", (345, 51), color=(148, 242, 176), size=7, bold=True, center=True)

        # Living animated Creep perched right on top of the Settings panel!
        hop_y = -int(math.sin((self.creep_hop_timer / 0.28) * math.pi) * 9.0) if self.creep_hop_timer > 0.0 else 0
        breathe = int(math.sin(self.time * 3.4) * 1.2)
        flap_fps = 14.0 if self.creep_flap_timer > 0.0 else 3.2
        cframes = self._creep_ui_r if self.creep_facing >= 0 else self._creep_ui_l
        cframe = cframes[int(self.time * flap_fps) % len(cframes)]
        crx = (self.creep_rect.centerx - 11) * UI_SCALE
        cry = (self.creep_rect.y + 4 + hop_y + breathe) * UI_SCALE
        ui_surface.blit(cframe, (crx, cry))

        # Secret Magic Cube appears inside Settings once Creep has been clicked 5 times!
        if self.cube_unlocked:
            hovered_cube = (not self.cube_open) and self.cube_rect.collidepoint(self.engine.input.mouse_pos)
            self._draw_magic_cube(ui_surface, hovered=hovered_cube)

        cfg = self.engine.config
        shake_lbl = _SHAKE_LABELS.get(cfg.screen_shake, "100%")

        # Left column (Audio & Display)
        self._draw_setting_cell(ui_surface, 0, f"-  Звук (SFX): {int(round(cfg.sfx_volume * 100))}%  +", bar_ratio=cfg.sfx_volume)
        self._draw_setting_cell(ui_surface, 1, f"-  Музыка: {int(round(cfg.music_volume * 100))}%  +", bar_ratio=cfg.music_volume)
        self._draw_setting_cell(ui_surface, 2, f"Экран: {'Полный' if cfg.fullscreen else 'Оконный'}")
        self._draw_setting_cell(ui_surface, 3, f"-  Масштаб: {cfg.window_scale}x ({480 * cfg.window_scale}×{270 * cfg.window_scale})  +")
        self._draw_setting_cell(ui_surface, 4, f"Счётчик FPS: {'Вкл' if cfg.show_fps else 'Выкл'}")
        self._draw_setting_cell(ui_surface, 5, f"Скрывать курсор: {'Вкл' if cfg.auto_hide_cursor else 'Выкл'}")

        # Right column (Gameplay & Controls)
        self._draw_setting_cell(ui_surface, 6, f"-  Тряска камеры: {shake_lbl}  +")
        self._draw_setting_cell(ui_surface, 7, f"Эффекты боя: {'Полные' if cfg.combat_fx else 'Мягкие'}")
        self._draw_setting_cell(ui_surface, 8, f"Вибрация: {'Вкл' if cfg.gamepad_rumble else 'Выкл'}")
        self._draw_setting_cell(ui_surface, 9, f"Таймер уровня: {'Вкл' if cfg.show_timer else 'Выкл'}")
        self._draw_setting_cell(ui_surface, 10, "Сбросить настройки", value_color=(242, 212, 134))
        reset_lbl = "Точно сбросить? Ещё раз!" if self.reset_confirm_timer > 0.0 else "Сбросить прогресс"
        self._draw_setting_cell(ui_surface, 11, reset_lbl, danger=(self.reset_confirm_timer > 0.0), value_color=(244, 152, 152))

        # Back button centered below columns
        back_r = self._item_rect(12)
        b_sel = self.selected == 12
        draw_panel(ui_surface, back_r, bg=(34, 24, 42) if b_sel else (14, 17, 28), border=PALETTE["panel_gold"] if b_sel else (64, 72, 94), alpha=238)
        self.engine.fonts.draw_text(
            ui_surface,
            "Назад в главное меню [Esc]",
            back_r.center,
            color=PALETTE["text_gold"] if b_sel else (232, 236, 246),
            size=8,
            bold=b_sel,
            center=True,
        )

        if self.notice_timer > 0.0:
            self.engine.fonts.draw_text(
                ui_surface,
                self.notice_text,
                (VIRTUAL_WIDTH // 2, 229),
                color=self.notice_color,
                size=7,
                bold=True,
                center=True,
            )
        else:
            gp_on = self.engine.input.gamepad_connected
            if gp_on:
                gname = self.engine.input.gamepad_name[:24]
                self.engine.fonts.draw_text(
                    ui_surface,
                    f"Геймпад: {gname} • A Прыжок • X Удар • RT Навык • LT Бег • Y Действ",
                    (VIRTUAL_WIDTH // 2, 226),
                    color=PALETTE["vic_green"],
                    size=6,
                    bold=True,
                    center=True,
                )
            else:
                self.engine.fonts.draw_text(
                    ui_surface,
                    "Геймпад: не подключён (B+Home Bluetooth / X+Home 2.4G — подхватится сам)",
                    (VIRTUAL_WIDTH // 2, 226),
                    color=PALETTE["text_muted"],
                    size=6,
                    center=True,
                )
            self.engine.fonts.draw_text(
                ui_surface,
                "ЛКМ левая/правая часть, ПКМ или колесо меняют громкость • A/D, Shift, Space, J/K, E",
                (VIRTUAL_WIDTH // 2, 237),
                color=PALETTE["text_muted"],
                size=6,
                center=True,
            )

        # Sparkle burst particles from Creep & Cube unlock!
        for sp in self._sparks:
            sx, sy = int(sp[0] * UI_SCALE), int(sp[1] * UI_SCALE)
            pygame.draw.rect(ui_surface, sp[5], (sx, sy, 4, 4))

        if self.cube_open:
            self._render_cube_modal(ui_surface)
