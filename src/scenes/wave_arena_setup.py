"""Endless Wave Arena Setup Scene — pick 1P Solo or 2P Co-op, hero(es), and ANY campaign arena!

Unlocks strictly after completing all 25 campaign levels. Displays live wave high-score records!
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

import pygame

from src.core.animation import AnimationClip, AnimationController
from src.core.settings import PALETTE, SPRITES_DIR, TILES_DIR, VIRTUAL_HEIGHT, VIRTUAL_WIDTH
from src.data.heroes import PLAYABLE_HEROES
from src.scenes.base import Scene
from src.scenes.pvp_setup import PVP_LEVELS
from src.ui.widgets import draw_menu_button, draw_panel

# Exact same 18 verified real campaign levels as 1v1 PvP Arena!
ARENA_LEVELS: tuple[Tuple[int, str, Tuple[int, int, int]], ...] = PVP_LEVELS


@dataclass
class WaveArenaConfig:
    is_coop: bool = False
    hero1_id: str = "art"
    hero2_id: str = "kira"
    level_idx: int = 15  # Defaults to 18. Petersburg (just like 1v1 Arena!)

    @property
    def level_num(self) -> int:
        return ARENA_LEVELS[self.level_idx % len(ARENA_LEVELS)][0]

    @property
    def level_name(self) -> str:
        return ARENA_LEVELS[self.level_idx % len(ARENA_LEVELS)][1]


class WaveArenaSetupScene(Scene):
    """Clean setup screen for 1P / 2P Endless Wave Arena with live wave records."""

    def __init__(self, engine, prev_config: Optional[WaveArenaConfig] = None) -> None:
        super().__init__(engine)
        self.heroes = list(PLAYABLE_HEROES)
        self.cfg = (
            WaveArenaConfig(**prev_config.__dict__)
            if prev_config is not None
            else WaveArenaConfig(is_coop=False, hero1_id="art", hero2_id="kira", level_idx=15)
        )
        self.row_idx = 0  # 0: Mode (1P/2P), 1: Hero 1, 2: Hero 2 (if 2P), 3: Arena Location, 4: START, 5: Back
        self.time = 0.0
        self._row_slides: List[float] = [0.0] * 6

        nb_path = TILES_DIR / "nb_menu_bg.png"
        self.bg_img = (
            pygame.transform.smoothscale(pygame.image.load(str(nb_path)).convert(), (VIRTUAL_WIDTH, VIRTUAL_HEIGHT))
            if nb_path.exists()
            else self.engine.sprites.load_tile("parallax_sky.png").convert()
        )
        self._dim = pygame.Surface((VIRTUAL_WIDTH, VIRTUAL_HEIGHT), pygame.SRCALPHA)
        self._dim.fill((8, 10, 18, 178))

        self.hero_anims: Dict[str, AnimationController] = {}
        for h in self.heroes:
            prefix = "art_sword" if (h.id == "art" and self.engine.progression.art_sword_unlocked) else h.id
            skin_id = self.engine.progression.get_equipped_skin(h.id)
            clips = self.engine.sprites.load_hero_clips(prefix, skin_id=skin_id)
            self.hero_anims[h.id] = AnimationController(clips, "idle")

    def on_enter(self) -> None:
        self.engine.audio.play_music("menu_theme")

    def _active_rows(self) -> List[str]:
        rows = ["mode", "hero1"]
        if self.cfg.is_coop:
            rows.append("hero2")
        rows.extend(["level", "start", "back"])
        return rows

    def _cycle_hero(self, attr: str, delta: int) -> None:
        ids = [h.id for h in self.heroes]
        cur = getattr(self.cfg, attr)
        idx = (ids.index(cur) + delta) % len(ids) if cur in ids else 0
        setattr(self.cfg, attr, ids[idx])

    def _launch_arena(self) -> None:
        from src.scenes.wave_arena_scene import WaveArenaScene

        self.engine.audio.play("ui_select")
        self.engine.set_scene(WaveArenaScene(self.engine, self.cfg))

    def _go_back(self) -> None:
        from src.scenes.main_menu import MainMenuScene

        self.engine.audio.play("ui_move")
        self.engine.set_scene(MainMenuScene(self.engine))

    def _row_rect(self, vis_idx: int) -> pygame.Rect:
        rows = self._active_rows()
        rkey = rows[vis_idx] if 0 <= vis_idx < len(rows) else ""
        y = 52 + vis_idx * 27
        if rkey == "start":
            return pygame.Rect(24, y + 6, 224, 27)
        if rkey == "back":
            return pygame.Rect(24, y + 12, 224, 20)
        return pygame.Rect(24, y, 224, 21)

    def update(self, dt: float) -> None:
        self.time += dt
        for anim in self.hero_anims.values():
            anim.update(dt)

        rows = self._active_rows()
        self.row_idx = max(0, min(len(rows) - 1, self.row_idx))
        k_sl = 1.0 - (2.718281828 ** (-14.0 * dt))
        for i in range(len(self._row_slides)):
            tgt = 1.0 if i == self.row_idx else 0.0
            self._row_slides[i] += (tgt - self._row_slides[i]) * k_sl
        cur_row = rows[self.row_idx]
        inp = self.engine.input

        if inp.pressed(pygame.K_UP, pygame.K_w):
            self.row_idx = (self.row_idx - 1) % len(rows)
            self.engine.audio.play("ui_move")
        elif inp.pressed(pygame.K_DOWN, pygame.K_s):
            self.row_idx = (self.row_idx + 1) % len(rows)
            self.engine.audio.play("ui_move")
        elif inp.pressed(pygame.K_LEFT, pygame.K_a):
            self._adjust_row(cur_row, -1)
        elif inp.pressed(pygame.K_RIGHT, pygame.K_d):
            self._adjust_row(cur_row, 1)
        elif inp.confirm_pressed:
            if cur_row == "start":
                self._launch_arena()
                return
            if cur_row == "back":
                self._go_back()
                return
            self._adjust_row(cur_row, 1)
        elif inp.back_pressed:
            self._go_back()
            return

        mx, my = inp.mouse_pos
        for i, rkey in enumerate(rows):
            rect = self._row_rect(i)
            if rect.collidepoint(mx, my):
                self.row_idx = i
                if inp.mouse_just_pressed(1):
                    if rkey == "start":
                        self._launch_arena()
                        return
                    if rkey == "back":
                        self._go_back()
                        return
                    delta = -1 if mx < rect.centerx else 1
                    self._adjust_row(rkey, delta)

    def _adjust_row(self, row_key: str, delta: int) -> None:
        if row_key == "mode":
            self.cfg.is_coop = not self.cfg.is_coop
            self.engine.audio.play("ui_move")
        elif row_key == "hero1":
            self._cycle_hero("hero1_id", delta)
            self.engine.audio.play("ui_move")
        elif row_key == "hero2":
            self._cycle_hero("hero2_id", delta)
            self.engine.audio.play("ui_move")
        elif row_key == "level":
            self.cfg.level_idx = (self.cfg.level_idx + delta) % len(ARENA_LEVELS)
            self.engine.audio.play("ui_move")

    def render(self, surface: pygame.Surface) -> None:
        surface.blit(self.bg_img, (0, 0))
        surface.blit(self._dim, (0, 0))

    def render_ui(self, ui_surface: pygame.Surface) -> None:
        fonts = self.engine.fonts
        prog = self.engine.progression
        lv_num, lv_name, lv_col = ARENA_LEVELS[self.cfg.level_idx % len(ARENA_LEVELS)]

        # Header banner
        hdr = pygame.Rect(16, 10, VIRTUAL_WIDTH - 32, 32)
        draw_panel(ui_surface, hdr, bg=(14, 16, 28), border=PALETTE["panel_gold"], accent_top=lv_col, alpha=238)
        fonts.draw_text(
            ui_surface,
            "БЕСКОНЕЧНАЯ АРЕНА ВОЛН",
            (VIRTUAL_WIDTH // 2, 20),
            color=PALETTE["text_gold"],
            size=11,
            bold=True,
            center=True,
        )
        fonts.draw_text(
            ui_surface,
            "Все злодеи кампании по нарастающей • Боссы каждые 5 волн",
            (VIRTUAL_WIDTH // 2, 33),
            color=(188, 210, 238),
            size=6,
            center=True,
        )

        # Left column: Interactive Setup Controls (with standout glowing CTA Start button!)
        rows = self._active_rows()
        hero_names = {h.id: h.name for h in self.heroes}
        for i, rkey in enumerate(rows):
            slide_dx = int(round(self._row_slides[i] * 5.0)) if i < len(self._row_slides) else 0
            rect = self._row_rect(i).move(slide_dx, 0)
            sel = i == self.row_idx
            if rkey == "start":
                pulse = 0.5 + 0.5 * __import__("math").sin(self.time * 6.5)
                bg_c = (46, 128, 72) if sel else (26, 78, 48)
                bdr_c = (255, int(218 + 34 * pulse), 92) if sel else (98, 232, 146)
                draw_panel(ui_surface, rect, bg=bg_c, border=bdr_c, accent_top=(255, 232, 118), alpha=248)
                fonts.draw_text(
                    ui_surface,
                    ">> НАЧАТЬ БИТВУ ВОЛН <<",
                    rect.center,
                    color=(255, 248, 186) if sel else (216, 255, 224),
                    size=9,
                    bold=True,
                    center=True,
                )
                continue
            if rkey == "mode":
                lbl = f"Режим: < {'2 Игрока (Кооп)' if self.cfg.is_coop else '1 Игрок (Соло)'} >"
            elif rkey == "hero1":
                lbl = f"Герой 1: < {hero_names.get(self.cfg.hero1_id, self.cfg.hero1_id)} >"
            elif rkey == "hero2":
                lbl = f"Герой 2: < {hero_names.get(self.cfg.hero2_id, self.cfg.hero2_id)} >"
            elif rkey == "level":
                short_lv = lv_name if len(lv_name) <= 21 else (lv_name[:20] + "...")
                lbl = f"Арена: < {short_lv} >"
            else:
                lbl = "Назад в меню"
            draw_menu_button(ui_surface, fonts, rect, lbl, selected=sel)

        # Right column: Live Hero Preview + Wave Records Board
        right = pygame.Rect(260, 50, VIRTUAL_WIDTH - 276, 198)
        draw_panel(ui_surface, right, bg=(14, 16, 28), border=PALETTE["panel_gold"], accent_top=lv_col, alpha=238)

        # Animated hero preview podium
        p1_frame = self.hero_anims[self.cfg.hero1_id].current_frame(facing=1)
        if p1_frame is not None:
            sc1 = pygame.transform.scale(p1_frame, (p1_frame.get_width() * 2, p1_frame.get_height() * 2))
            px1 = (right.centerx - 32 if self.cfg.is_coop else right.centerx) * 2
            ui_surface.blit(sc1, (px1 - sc1.get_width() // 2, (right.y + 8) * 2))
        if self.cfg.is_coop:
            p2_frame = self.hero_anims[self.cfg.hero2_id].current_frame(facing=-1)
            if p2_frame is not None:
                sc2 = pygame.transform.scale(p2_frame, (p2_frame.get_width() * 2, p2_frame.get_height() * 2))
                px2 = (right.centerx + 32) * 2
                ui_surface.blit(sc2, (px2 - sc2.get_width() // 2, (right.y + 8) * 2))

        # Arena tag
        fonts.draw_text(
            ui_surface,
            lv_name,
            (right.centerx, right.y + 80),
            color=lv_col,
            size=8,
            bold=True,
            center=True,
        )

        # Wave High-Score Table
        rec_box = pygame.Rect(right.x + 10, right.y + 94, right.w - 20, 94)
        draw_panel(ui_surface, rec_box, bg=(10, 12, 22), border=(62, 76, 108), accent_top=PALETTE["text_gold"], alpha=236)
        fonts.draw_text(
            ui_surface,
            "ТАБЛИЦА РЕКОРДОВ ВОЛН",
            (rec_box.centerx, rec_box.y + 10),
            color=PALETTE["text_gold"],
            size=7,
            bold=True,
            center=True,
        )

        lv_best = prog.arena_best_by_level.get(lv_num, 0)
        rec_rows = [
            ("Рекорд (1 Игрок):", f"{prog.arena_best_wave_1p} волн", (122, 248, 172)),
            ("Рекорд (2 Игрока):", f"{prog.arena_best_wave_2p} волн", (112, 232, 255)),
            ("На этой арене:", f"{lv_best} волн", PALETTE["text_gold"]),
        ]
        ry = rec_box.y + 26
        for rlbl, rval, rcol in rec_rows:
            fonts.draw_text(ui_surface, rlbl, (rec_box.x + 8, ry), color=PALETTE["text_light"], size=7)
            fonts.draw_text(ui_surface, rval, (rec_box.right - 8, ry), color=rcol, size=7, bold=True, right=True)
            ry += 17

        fonts.draw_text(
            ui_surface,
            "Все герои в Арене на макс. уровне с полным арсеналом!",
            (rec_box.centerx, rec_box.bottom - 10),
            color=PALETTE["text_muted"],
            size=5,
            center=True,
        )

        fonts.draw_text(
            ui_surface,
            "W/S — выбор • A/D — сменить • Enter/A — в бой • Esc — назад",
            (VIRTUAL_WIDTH // 2, VIRTUAL_HEIGHT - 10),
            color=PALETTE["text_muted"],
            size=6,
            center=True,
        )
