"""Main Menu Scene: 4 redrawn heroes standing under 'Heroes of Envel' + crisp HD side menu."""

from __future__ import annotations

import math
import random
from typing import List

import pygame

from src.core.animation import AnimationController
from src.core.settings import GAME_VERSION, PALETTE, TILES_DIR, UI_SCALE, VIRTUAL_HEIGHT, VIRTUAL_WIDTH
from src.data.heroes import PLAYABLE_HEROES
from src.scenes.base import Scene
from src.ui.widgets import draw_menu_button, draw_panel, draw_title_logo


class MainMenuScene(Scene):
    def __init__(self, engine) -> None:
        super().__init__(engine)
        self.menu_items = [
            ("Играть", self._start_new_game),
            ("1 на 1", self._open_pvp),
            ("Арена волн", self._open_wave_arena),
            ("Профиль", self._open_profile),
            ("Выход", self.engine.quit),
        ]
        self._arena_lock_notice_t = 0.0
        self.icon_items = [
            ("settings", "Настройки", self._open_settings),
            ("about", "Об игре", self._open_about),
        ]
        self.focus_zone = "main"  # "main" | "icons"
        self.selected = 0
        self.icon_selected = 0
        self.time = 0.0
        self._px_off = 0.0
        self._py_off = 0.0
        self._btn_slides: List[float] = [1.0 if i == 0 else 0.0 for i in range(len(self.menu_items))]
        self._portal_motes = [
            [298.0 + random.uniform(-22, 22), 218.0 + random.uniform(-16, 10), random.uniform(10.0, 24.0), random.uniform(0.0, math.tau)]
            for _ in range(14)
        ]

        # Nano Banana 16-bit 2.5D Parallax Backdrop (512x288 overscan for smooth pointer parallax!)
        nb_path = TILES_DIR / "nb_menu_bg.png"
        self.nb_menu_bg = self.engine.sprites.load_tile("nb_menu_bg.png").convert() if nb_path.exists() else None
        self.sky = self.engine.sprites.load_tile("parallax_sky.png").convert()
        self.mountains = self.engine.sprites.load_tile("parallax_mountains.png")
        self.pines = self.engine.sprites.load_tile("parallax_pines.png")
        self.ground = self.engine.sprites.load_tile("alpine_ground.png").convert()
        self.torch_frames, _ = self.engine.sprites.load_strip(TILES_DIR / "torch.png", 12, 24)
        self._portal_glow = pygame.Surface((120, 90), pygame.SRCALPHA)
        pygame.draw.ellipse(self._portal_glow, (64, 242, 232, 34), (0, 0, 120, 90))
        pygame.draw.ellipse(self._portal_glow, (148, 255, 248, 48), (24, 18, 72, 54))
        self._vignette = pygame.Surface((VIRTUAL_WIDTH, VIRTUAL_HEIGHT), pygame.SRCALPHA)
        for i in range(34):
            a = int(84 * ((1.0 - i / 34.0) ** 2.0))
            pygame.draw.line(self._vignette, (6, 8, 16, a), (0, i), (VIRTUAL_WIDTH - 1, i))
            pygame.draw.line(self._vignette, (6, 8, 16, a), (0, VIRTUAL_HEIGHT - 1 - i), (VIRTUAL_WIDTH - 1, VIRTUAL_HEIGHT - 1 - i))

        self.hero_anims: List[tuple[str, str, tuple[int, int, int], AnimationController]] = []
        for hero in PLAYABLE_HEROES[:4]:
            eq_skin = self.engine.progression.get_equipped_skin(hero.id)
            pref = "art_sword" if (hero.id == "art" and self.engine.progression.art_sword_unlocked) else hero.id
            clips = self.engine.sprites.load_hero_clips(pref, skin_id=eq_skin)
            ctrl = AnimationController(clips, "idle")
            ctrl.time = random.uniform(0.0, 1.2)
            self.hero_anims.append((hero.id, hero.name, hero.accent_color, ctrl))
        self._hovered_hero_idx: int = -1

        # 2-plane snow (mid + close near-lens snow drifting faster for true 2.5D depth!)
        self.snow = [
            [random.uniform(0, VIRTUAL_WIDTH), random.uniform(0, VIRTUAL_HEIGHT), random.uniform(14, 34), random.choice((1, 1, 2))]
            for _ in range(52)
        ]

    def on_enter(self) -> None:
        self.engine.audio.play_music("menu_theme")

    def _button_rects(self) -> List[pygame.Rect]:
        bx = VIRTUAL_WIDTH - 138
        start_y = 78
        return [pygame.Rect(bx, start_y + i * 28, 124, 22) for i in range(len(self.menu_items))]

    def _icon_rects(self) -> List[pygame.Rect]:
        # Two sleek top-right icon buttons: Gear (Settings) and Info (About)
        return [
            pygame.Rect(VIRTUAL_WIDTH - 56, 10, 22, 22),
            pygame.Rect(VIRTUAL_WIDTH - 30, 10, 22, 22),
        ]

    def _start_new_game(self) -> None:
        from src.scenes.world_map import WorldMapScene

        self.engine.audio.play("ui_select")
        self.engine.set_scene(WorldMapScene(self.engine))

    def _open_pvp(self) -> None:
        from src.scenes.pvp_setup import PvPSetupScene

        self.engine.audio.play("ui_select")
        self.engine.set_scene(PvPSetupScene(self.engine))

    def _open_wave_arena(self) -> None:
        if not self.engine.progression.is_wave_arena_unlocked():
            self.engine.audio.play("shield_block", 0.7)
            self._arena_lock_notice_t = 2.6
            return
        from src.scenes.wave_arena_setup import WaveArenaSetupScene

        self.engine.audio.play("ui_select")
        self.engine.set_scene(WaveArenaSetupScene(self.engine))

    def _open_profile(self) -> None:
        from src.scenes.achievements_scene import AchievementsScene

        self.engine.audio.play("ui_select")
        self.engine.set_scene(AchievementsScene(self.engine, return_to="main_menu"))

    def _open_settings(self) -> None:
        from src.scenes.settings_scene import SettingsScene

        self.engine.audio.play("ui_select")
        self.engine.set_scene(SettingsScene(self.engine))

    def _open_about(self) -> None:
        from src.scenes.about_scene import AboutScene

        self.engine.audio.play("ui_select")
        self.engine.set_scene(AboutScene(self.engine))

    def _open_wardrobe(self, hero_id: str) -> None:
        from src.scenes.wardrobe_scene import WardrobeScene

        self.engine.audio.play("ui_select")
        self.engine.set_scene(WardrobeScene(self.engine, initial_hero_id=hero_id))

    def _hero_hitboxes(self) -> List[pygame.Rect]:
        mid_dx = int(-self._px_off * 4.0)
        positions = [62, 124, 186, 248]
        return [pygame.Rect(pos + mid_dx - 24, 160, 48, 92) for pos in positions]

    def update(self, dt: float) -> None:
        self.time += dt
        if self._arena_lock_notice_t > 0.0:
            self._arena_lock_notice_t = max(0.0, self._arena_lock_notice_t - dt)
        for _, _, _, ctrl in self.hero_anims:
            ctrl.update(dt)
        for flake in self.snow:
            spd = flake[2]
            flake[0] = (flake[0] - (8.0 + flake[3] * 6.0) * dt) % VIRTUAL_WIDTH
            flake[1] = (flake[1] + spd * dt) % VIRTUAL_HEIGHT
        for mote in self._portal_motes:
            mote[1] -= mote[2] * dt
            mote[0] += math.sin(self.time * 2.4 + mote[3]) * 7.0 * dt
            if mote[1] < 162.0:
                mote[0] = 298.0 + random.uniform(-20.0, 20.0)
                mote[1] = 224.0 + random.uniform(-4.0, 6.0)
        k_btn = 1.0 - math.exp(-15.0 * dt)
        for i in range(len(self._btn_slides)):
            tgt = 1.0 if (self.focus_zone == "main" and i == self.selected) else 0.0
            self._btn_slides[i] += (tgt - self._btn_slides[i]) * k_btn

        inp = self.engine.input
        # Smooth pointer-driven 2.5D parallax (nano-banana-parallax style!)
        mx, my = inp.mouse_pos
        target_px = max(-1.0, min(1.0, (mx / max(1, VIRTUAL_WIDTH)) * 2.0 - 1.0))
        target_py = max(-1.0, min(1.0, (my / max(1, VIRTUAL_HEIGHT)) * 2.0 - 1.0))
        self._px_off += (target_px - self._px_off) * min(1.0, dt * 5.0)
        self._py_off += (target_py - self._py_off) * min(1.0, dt * 5.0)

        if self.focus_zone == "main":
            if inp.pressed(pygame.K_UP, pygame.K_w):
                if self.selected == 0:
                    self.focus_zone = "icons"
                else:
                    self.selected = (self.selected - 1) % len(self.menu_items)
                self.engine.audio.play("ui_move")
            elif inp.pressed(pygame.K_DOWN, pygame.K_s):
                self.selected = (self.selected + 1) % len(self.menu_items)
                self.engine.audio.play("ui_move")
            elif inp.pressed(pygame.K_RIGHT, pygame.K_d):
                self.focus_zone = "icons"
                self.engine.audio.play("ui_move")
            elif inp.confirm_pressed:
                self.menu_items[self.selected][1]()
        else:
            if inp.pressed(pygame.K_LEFT, pygame.K_a):
                if self.icon_selected > 0:
                    self.icon_selected -= 1
                else:
                    self.focus_zone = "main"
                self.engine.audio.play("ui_move")
            elif inp.pressed(pygame.K_RIGHT, pygame.K_d):
                self.icon_selected = (self.icon_selected + 1) % len(self.icon_items)
                self.engine.audio.play("ui_move")
            elif inp.pressed(pygame.K_DOWN, pygame.K_s) or inp.back_pressed:
                self.focus_zone = "main"
                self.engine.audio.play("ui_move")
            elif inp.confirm_pressed:
                self.icon_items[self.icon_selected][2]()

        for idx, rect in enumerate(self._button_rects()):
            if rect.collidepoint(inp.mouse_pos):
                if self.focus_zone != "main" or self.selected != idx:
                    self.focus_zone = "main"
                    self.selected = idx
                    self.engine.audio.play("ui_move", 0.5)
                if inp.mouse_just_pressed(1):
                    self.menu_items[idx][1]()

        for idx, rect in enumerate(self._icon_rects()):
            if rect.collidepoint(inp.mouse_pos):
                if self.focus_zone != "icons" or self.icon_selected != idx:
                    self.focus_zone = "icons"
                    self.icon_selected = idx
                    self.engine.audio.play("ui_move", 0.5)
                if inp.mouse_just_pressed(1):
                    self.icon_items[idx][2]()

        # Click any of the 4 standing heroes on the Main Menu to enter their Fitting Room / Wardrobe!
        self._hovered_hero_idx = -1
        for idx, hrect in enumerate(self._hero_hitboxes()):
            if hrect.collidepoint(inp.mouse_pos):
                self._hovered_hero_idx = idx
                if inp.mouse_just_pressed(1):
                    self._open_wardrobe(self.hero_anims[idx][0])
                    return
                break

    def render(self, surface: pygame.Surface) -> None:
        # Plane 1 (z-scene): Full-bleed Nano Banana 16-bit Alpine + Castle + Mystical Portal backdrop!
        bg_dx = int(-16 - self._px_off * 10.0 + math.sin(self.time * 0.35) * 3.0)
        bg_dy = int(-9 - self._py_off * 5.0)
        if self.nb_menu_bg is not None:
            surface.blit(self.nb_menu_bg, (bg_dx, bg_dy))
            # Soft pulsing turquoise light + rising Envel portal sparkles!
            pulse = 0.78 + 0.22 * math.sin(self.time * 3.2)
            self._portal_glow.set_alpha(int(215 * pulse))
            surface.blit(self._portal_glow, (238 + bg_dx, 174 + bg_dy))
            for mx_m, my_m, _, ph_m in self._portal_motes:
                px_m = int(mx_m + bg_dx)
                py_m = int(my_m + bg_dy)
                if 0 <= px_m < VIRTUAL_WIDTH and 0 <= py_m < VIRTUAL_HEIGHT:
                    mcol = (186, 255, 252) if math.sin(self.time * 5.0 + ph_m) > 0.0 else (76, 232, 228)
                    surface.set_at((px_m, py_m), mcol)
        else:
            surface.blit(self.sky, (0, 0))
            drift = int(self.time * 4) % VIRTUAL_WIDTH
            surface.blit(self.mountains, (-drift // 3, 66))
            surface.blit(self.mountains, (VIRTUAL_WIDTH - drift // 3, 66))
            surface.blit(self.pines, (0, 120))

        # Plane 2 (z-mid): 4 standing heroes framed cleanly on the lower-left misty stone ridge!
        mid_dx = int(-self._px_off * 4.0)
        floor_y = 236
        positions = [62, 124, 186, 248]
        for idx, (_, _, accent, ctrl) in enumerate(self.hero_anims):
            hx = positions[idx] + mid_dx
            facing = 1 if idx < 2 else -1
            frame = ctrl.current_frame(facing=facing)
            if frame is not None:
                is_hov = idx == self._hovered_hero_idx
                pygame.draw.ellipse(surface, (10, 12, 22), (hx - 16, floor_y - 4, 32, 6))
                if is_hov:
                    pygame.draw.ellipse(surface, PALETTE["text_gold"], (hx - 19, floor_y - 5, 38, 8), 1)
                target_h = 82 if is_hov else 78
                target_w = int(frame.get_width() * (target_h / frame.get_height()))
                big = pygame.transform.scale(frame, (target_w, target_h))
                surface.blit(big, (hx - big.get_width() // 2, floor_y - big.get_height() + 4))

        # Plane 3 (z-near): Opposing-parallax snow + dark near-lens pine boughs framing corners + cinema vignette!
        near_dx = int(self._px_off * 9.0)
        pygame.draw.polygon(surface, (10, 14, 22), [(0, 270), (0, 242), (48 + near_dx, 270)])
        pygame.draw.polygon(surface, (10, 14, 22), [(VIRTUAL_WIDTH, 270), (VIRTUAL_WIDTH, 244), (VIRTUAL_WIDTH - 54 + near_dx, 270)])
        for sx, sy, _, sz in self.snow:
            px = int((sx + (near_dx if sz == 2 else mid_dx)) % VIRTUAL_WIDTH)
            py = int(sy % VIRTUAL_HEIGHT)
            col = (232, 242, 255) if sz == 2 else (178, 198, 224)
            pygame.draw.rect(surface, col, (px, py, sz, sz))
        surface.blit(self._vignette, (0, 0))

    def render_ui(self, ui_surface: pygame.Surface) -> None:
        # Monumental cover title sitting cleanly inside the calm starry twilight sky pocket!
        draw_title_logo(ui_surface, self.engine.fonts, 174, 16)

        mid_dx = int(-self._px_off * 4.0)
        positions = [62, 124, 186, 248]
        for idx, (_, name, accent, _) in enumerate(self.hero_anims):
            is_hov = idx == self._hovered_hero_idx
            self.engine.fonts.draw_text(
                ui_surface,
                name,
                (positions[idx] + mid_dx, 244),
                color=PALETTE["text_gold"] if is_hov else accent,
                size=9,
                bold=True,
                center=True,
            )
            if is_hov:
                self.engine.fonts.draw_text(
                    ui_surface,
                    "Примерочная",
                    (positions[idx] + mid_dx, 255),
                    color=(226, 236, 252),
                    size=6,
                    center=True,
                )

        arena_open = self.engine.progression.is_wave_arena_unlocked()
        for idx, (rect, (label, _)) in enumerate(zip(self._button_rects(), self.menu_items)):
            is_sel = (self.focus_zone == "main" and idx == self.selected)
            is_locked_arena = (label == "Арена волн" and not arena_open)
            disp_lbl = "Арена волн [25]" if is_locked_arena else label
            slide_dx = -int(round(self._btn_slides[idx] * 6.0))
            draw_menu_button(ui_surface, self.engine.fonts, rect.move(slide_dx, 0), disp_lbl, selected=is_sel, disabled=is_locked_arena)
        if self._arena_lock_notice_t > 0.0:
            self.engine.fonts.draw_text(
                ui_surface,
                "Пройди все 25 уровней, чтобы открыть Арену волн!",
                (VIRTUAL_WIDTH - 10, 224),
                color=(255, 198, 92),
                size=6,
                bold=True,
                right=True,
            )

        # Compact Top-Right Corner Icon Buttons: Gear (Settings) & Info (About)
        for idx, (rect, (kind, tip, _)) in enumerate(zip(self._icon_rects(), self.icon_items)):
            is_sel = (self.focus_zone == "icons" and idx == self.icon_selected)
            bdr = PALETTE["panel_gold"] if is_sel else (76, 86, 114)
            bg = (28, 30, 48) if is_sel else (14, 16, 26)
            draw_panel(ui_surface, rect, bg=bg, border=bdr, accent_top=PALETTE["text_gold"] if is_sel else None, alpha=228)
            self._draw_corner_icon(ui_surface, kind, rect.centerx, rect.centery, active=is_sel)
            if is_sel:
                self.engine.fonts.draw_text(
                    ui_surface,
                    tip,
                    (rect.centerx, rect.bottom + 5),
                    color=PALETTE["text_gold"],
                    size=6,
                    bold=True,
                    center=True,
                )

        self.engine.fonts.draw_text(
            ui_surface,
            f"v{GAME_VERSION}",
            (VIRTUAL_WIDTH - 8, VIRTUAL_HEIGHT - 12),
            color=(142, 152, 174),
            size=7,
            right=True,
        )

    def _draw_corner_icon(self, ui_surface: pygame.Surface, kind: str, cx: int, cy: int, active: bool) -> None:
        s = UI_SCALE
        sx, sy = cx * s, cy * s
        col = PALETTE["text_gold"] if active else (210, 220, 238)
        if kind == "settings":
            # Crisp 8-tooth vector gear icon
            for i in range(8):
                ang = i * (math.pi / 4.0)
                tx = sx + int(round(math.cos(ang) * 6.4 * s))
                ty = sy + int(round(math.sin(ang) * 6.4 * s))
                pygame.draw.circle(ui_surface, col, (tx, ty), max(2, int(1.6 * s)))
            pygame.draw.circle(ui_surface, col, (sx, sy), int(5.0 * s), max(2, int(1.8 * s)))
            pygame.draw.circle(ui_surface, (18, 20, 32), (sx, sy), int(2.4 * s))
        else:
            # Crisp circular info (i) icon
            pygame.draw.circle(ui_surface, col, (sx, sy), int(6.6 * s), max(2, int(1.3 * s)))
            pygame.draw.circle(ui_surface, col, (sx, sy - int(3.0 * s)), max(2, int(1.2 * s)))
            pygame.draw.line(ui_surface, col, (sx, sy - int(0.4 * s)), (sx, sy + int(3.8 * s)), max(2, int(1.8 * s)))
