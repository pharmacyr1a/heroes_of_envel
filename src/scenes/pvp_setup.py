"""1v1 Local PvP Arena Setup Scene — pick ANY hero, ANY level (1-4), ANY gear, and ANY existing game level (1-20)!

Zero custom box arenas: fights take place directly inside the REAL existing levels of Heroes of Envel!
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Tuple

import pygame

from src.core.animation import AnimationClip, AnimationController
from src.core.settings import PALETTE, SPRITES_DIR, TILES_DIR, VIRTUAL_HEIGHT, VIRTUAL_WIDTH
from src.data.heroes import PLAYABLE_HEROES
from src.entities.player import Player
from src.scenes.base import Scene
from src.ui.widgets import draw_menu_button, draw_panel


@dataclass
class FighterBuild:
    """Complete fighter configuration chosen on the 1v1 Setup screen."""

    hero_id: str = "art"
    level: int = 4
    story_gear: bool = True    # Art Sword (+5), Phil Freezeball, Kira Creep fetch
    shop_gear: bool = True     # Shop upgrade (+10% speed / Hood+Neon / +1 spell / +1 fireball)
    kira_stealth: bool = True  # Kira Lv.4 Invisibility Hood toggle

    def max_level(self) -> int:
        if self.hero_id == "masha":
            return 2
        if self.hero_id == "lena":
            return 3
        return 4

    def min_level(self) -> int:
        return 3 if self.hero_id == "lena" else 1

    def clamp_level(self) -> None:
        self.level = max(self.min_level(), min(self.max_level(), self.level))

    def build_player(self, x: float, y: float, facing: int) -> Player:
        """Instantiates a real Player actor with exact chosen level, gear, and abilities!"""
        self.clamp_level()
        p = Player(self.hero_id, x, y)
        p.facing = facing
        if self.level >= 2 and p.hero_level < 2:
            p.level_up_to_2(play_celebration=False)
        if self.level >= 3 and p.hero_level < 3:
            p.level_up_to_3(play_celebration=False)
        if self.level >= 4 and p.hero_level < 4:
            p.level_up_to_4(play_celebration=False)
        if self.story_gear:
            if self.hero_id in ("art", "phil"):
                p.grant_level0_reward()
            elif self.hero_id == "kira":
                p.has_creep_pet = True
        if self.shop_gear:
            shop_key = {
                "art": "art_speed",
                "kira": "kira_style",
                "phil": "phil_extra_spells",
                "vic": "vic_extra_fireball",
            }.get(self.hero_id)
            if shop_key:
                p.apply_shop_upgrades({shop_key})
        if self.hero_id == "kira" and self.level >= 4 and self.kira_stealth:
            p.kira_stealth_unlocked = True
        p.hp = p.max_hp
        return p


# All real existing levels of Heroes of Envel selectable directly as 1v1 arenas!
PVP_LEVELS: tuple[Tuple[int, str, Tuple[int, int, int]], ...] = (
    (1, "1. Training Ground", (162, 198, 242)),
    (2, "2. Sewers", (88, 232, 134)),
    (3, "3. Farm", (156, 224, 108)),
    (4, "4. Castle", (196, 152, 232)),
    (5, "5. The living quarter", (218, 138, 228)),
    (6, "6. The shop", (255, 214, 108)),
    (7, "7. The bridge", (246, 198, 92)),
    (8, "8. Forest glade", (96, 244, 212)),
    (11, "11. The hidden village", (88, 246, 236)),
    (12, "12. Level editor", (184, 128, 255)),
    (13, "13. Throne room", (76, 236, 224)),
    (14, "14. Moukgarth's lair", (242, 92, 102)),
    (15, "15. Communication tower", (96, 236, 248)),
    (16, "16. Fuel mine", (74, 244, 238)),
    (17, "17. The edge of the map", (242, 168, 72)),
    (18, "18. Petersburg", (214, 182, 118)),
    (19, "19. Comeback Morgarth", (228, 126, 86)),
    (20, "20. Mothership", (246, 82, 92)),
)

ROUND_CHOICES: tuple[int, ...] = (1, 2, 3)


@dataclass
class PvPMatchConfig:
    p1: FighterBuild
    p2: FighterBuild
    level_idx: int = 15  # Defaults to 18. Petersburg!
    rounds_to_win: int = 2

    @property
    def level_num(self) -> int:
        return PVP_LEVELS[self.level_idx % len(PVP_LEVELS)][0]


class PvPSetupScene(Scene):
    """Dual-player 1v1 Fighter & Real-Level selector."""

    def __init__(self, engine, prev_config: PvPMatchConfig | None = None) -> None:
        super().__init__(engine)
        self.heroes = list(PLAYABLE_HEROES)
        if prev_config is not None:
            self.p1 = FighterBuild(**prev_config.p1.__dict__)
            self.p2 = FighterBuild(**prev_config.p2.__dict__)
            self.level_idx = prev_config.level_idx % len(PVP_LEVELS)
            self.round_idx = ROUND_CHOICES.index(prev_config.rounds_to_win) if prev_config.rounds_to_win in ROUND_CHOICES else 1
        else:
            self.p1 = FighterBuild(hero_id="art", level=4, story_gear=True, shop_gear=True)
            self.p2 = FighterBuild(hero_id="kira", level=4, story_gear=True, shop_gear=True, kira_stealth=True)
            self.level_idx = 15  # 18. Petersburg
            self.round_idx = 1   # Best of 3

        self.p1_row = 0
        self.p2_row = 0
        self.p1_ready = False
        self.p2_ready = False
        self.time = 0.0

        self.bg_img = self._try_bg("nb_menu_bg.png") or self.engine.sprites.load_tile("sky_alps.png")
        self.hero_anims: Dict[str, AnimationController] = {}
        for h in self.heroes:
            skin_id = self.engine.progression.get_equipped_skin(h.id)
            clips = self.engine.sprites.load_hero_clips(h.id, skin_id=skin_id)
            self.hero_anims[h.id] = AnimationController(clips, "idle")

    def _try_bg(self, name: str):
        p = TILES_DIR / name
        if p.exists():
            return pygame.transform.smoothscale(pygame.image.load(str(p)).convert(), (VIRTUAL_WIDTH, VIRTUAL_HEIGHT))
        return None

    def on_enter(self) -> None:
        self.engine.audio.play_music("menu_theme")

    def _cycle_hero(self, build: FighterBuild, delta: int) -> None:
        ids = [h.id for h in self.heroes]
        idx = ids.index(build.hero_id) if build.hero_id in ids else 0
        build.hero_id = ids[(idx + delta) % len(ids)]
        build.clamp_level()

    def _story_label(self, build: FighterBuild) -> str:
        if build.hero_id == "art":
            return f"Меч +5: {'ВКЛ' if build.story_gear else 'ВЫКЛ'}"
        if build.hero_id == "phil":
            return f"Фризболл: {'ВКЛ' if build.story_gear else 'ВЫКЛ'}"
        if build.hero_id == "kira":
            return f"Крип: {'ВКЛ' if build.story_gear else 'ВЫКЛ'}"
        if build.hero_id == "vic":
            return "Визор +5: ВКЛ"
        return "Базовый набор"

    def _shop_label(self, build: FighterBuild) -> str:
        if build.hero_id == "art":
            return f"Сапоги +10%: {'ВКЛ' if build.shop_gear else 'ВЫКЛ'}"
        if build.hero_id == "kira":
            if build.level >= 4:
                return f"Стиль+Инвиз: {'ВКЛ' if build.kira_stealth else 'ВЫКЛ'}"
            return f"Капюшон/Неон: {'ВКЛ' if build.shop_gear else 'ВЫКЛ'}"
        if build.hero_id == "phil":
            return f"+1 Шар (Маг.): {'ВКЛ' if build.shop_gear else 'ВЫКЛ'}"
        if build.hero_id == "vic":
            return f"+1 Огонь (Маг.): {'ВКЛ' if build.shop_gear else 'ВЫКЛ'}"
        return "Магазин: —"

    def _adjust_player(self, build: FighterBuild, row: int, delta: int) -> None:
        if row == 0:
            self._cycle_hero(build, delta)
        elif row == 1:
            span = build.max_level() - build.min_level() + 1
            if span > 1:
                build.level = build.min_level() + ((build.level - build.min_level() + delta) % span)
        elif row == 2:
            build.story_gear = not build.story_gear
        elif row == 3:
            if build.hero_id == "kira" and build.level >= 4:
                build.kira_stealth = not build.kira_stealth
                build.shop_gear = build.kira_stealth
            else:
                build.shop_gear = not build.shop_gear
        self.engine.audio.play("ui_move")

    def _start_match(self) -> None:
        from src.scenes.pvp_arena import PvPArenaScene

        self.engine.audio.play("ui_select")
        cfg = PvPMatchConfig(
            p1=self.p1,
            p2=self.p2,
            level_idx=self.level_idx,
            rounds_to_win=ROUND_CHOICES[self.round_idx],
        )
        self.engine.set_scene(PvPArenaScene(self.engine, cfg))

    def _go_back(self) -> None:
        from src.scenes.main_menu import MainMenuScene

        self.engine.audio.play("ui_move")
        self.engine.set_scene(MainMenuScene(self.engine))

    def _card_row_rects(self, side: int) -> List[pygame.Rect]:
        cx = 12 if side == 1 else VIRTUAL_WIDTH - 196
        w = 184
        return [pygame.Rect(cx + 8, 92 + i * 21, w - 16, 18) for i in range(5)]

    def _bottom_rects(self) -> dict[str, pygame.Rect]:
        return {
            "arena_l": pygame.Rect(12, 212, 20, 20),
            "arena_mid": pygame.Rect(34, 212, 168, 20),
            "arena_r": pygame.Rect(204, 212, 20, 20),
            "rounds": pygame.Rect(232, 212, 92, 20),
            "fight": pygame.Rect(332, 208, 136, 26),
            "back": pygame.Rect(12, 240, 74, 20),
        }

    def update(self, dt: float) -> None:
        self.time += dt
        for ctrl in self.hero_anims.values():
            ctrl.update(dt)

        inp = self.engine.input
        p1i = inp.get_p1_input()
        p2i = inp.get_p2_input()

        if pygame.K_ESCAPE in inp.keys_pressed:
            self._go_back()
            return

        if p1i.nav_up:
            self.p1_row = (self.p1_row - 1) % 5
            self.engine.audio.play("ui_move")
        elif p1i.nav_down:
            self.p1_row = (self.p1_row + 1) % 5
            self.engine.audio.play("ui_move")
        elif p1i.nav_left:
            self.p1_ready = False
            self._adjust_player(self.p1, self.p1_row, -1)
        elif p1i.nav_right:
            self.p1_ready = False
            self._adjust_player(self.p1, self.p1_row, 1)
        elif p1i.confirm_pressed and self.p1_row == 4:
            self.p1_ready = not self.p1_ready
            self.engine.audio.play("ui_select")
        elif p1i.confirm_pressed and self.p1_row in (2, 3):
            self._adjust_player(self.p1, self.p1_row, 1)

        if p2i.nav_up:
            self.p2_row = (self.p2_row - 1) % 5
            self.engine.audio.play("ui_move")
        elif p2i.nav_down:
            self.p2_row = (self.p2_row + 1) % 5
            self.engine.audio.play("ui_move")
        elif p2i.nav_left:
            self.p2_ready = False
            self._adjust_player(self.p2, self.p2_row, -1)
        elif p2i.nav_right:
            self.p2_ready = False
            self._adjust_player(self.p2, self.p2_row, 1)
        elif p2i.confirm_pressed:
            if self.p2_row == 4:
                self.p2_ready = not self.p2_ready
                self.engine.audio.play("ui_select")
            else:
                self._adjust_player(self.p2, self.p2_row, 1)
        elif p2i.back_pressed:
            if self.p2_ready:
                self.p2_ready = False
                self.engine.audio.play("ui_move")
            else:
                self._go_back()
                return

        if p1i.switch_spell_pressed or p2i.switch_spell_pressed:
            self.level_idx = (self.level_idx + 1) % len(PVP_LEVELS)
            self.engine.audio.play("ui_move")
        if p2i.neon_toggle_pressed or (pygame.K_r in inp.keys_pressed):
            self.round_idx = (self.round_idx + 1) % len(ROUND_CHOICES)
            self.engine.audio.play("ui_move")

        if self.p1_ready and self.p2_ready:
            self._start_match()
            return

        mx, my = inp.mouse_pos
        if inp.mouse_just_pressed(1):
            for side, build in ((1, self.p1), (2, self.p2)):
                for r_i, rect in enumerate(self._card_row_rects(side)):
                    if rect.collidepoint(mx, my):
                        if side == 1:
                            self.p1_row = r_i
                        else:
                            self.p2_row = r_i
                        if r_i == 4:
                            if side == 1:
                                self.p1_ready = not self.p1_ready
                            else:
                                self.p2_ready = not self.p2_ready
                            self.engine.audio.play("ui_select")
                        else:
                            delta = -1 if mx < rect.centerx else 1
                            self._adjust_player(build, r_i, delta)
                        return

            brects = self._bottom_rects()
            if brects["arena_l"].collidepoint(mx, my):
                self.level_idx = (self.level_idx - 1) % len(PVP_LEVELS)
                self.engine.audio.play("ui_move")
            elif brects["arena_r"].collidepoint(mx, my) or brects["arena_mid"].collidepoint(mx, my):
                self.level_idx = (self.level_idx + 1) % len(PVP_LEVELS)
                self.engine.audio.play("ui_move")
            elif brects["rounds"].collidepoint(mx, my):
                self.round_idx = (self.round_idx + 1) % len(ROUND_CHOICES)
                self.engine.audio.play("ui_move")
            elif brects["fight"].collidepoint(mx, my):
                self._start_match()
            elif brects["back"].collidepoint(mx, my):
                self._go_back()

    def render(self, surface: pygame.Surface) -> None:
        surface.blit(self.bg_img, (0, 0))
        dim = pygame.Surface((VIRTUAL_WIDTH, VIRTUAL_HEIGHT), pygame.SRCALPHA)
        dim.fill((8, 10, 18, 152))
        surface.blit(dim, (0, 0))

    def render_ui(self, ui_surface: pygame.Surface) -> None:
        fonts = self.engine.fonts
        inp = self.engine.input
        mx, my = inp.mouse_pos

        fonts.draw_text(ui_surface, "1 НА 1  •  АРЕНА", (VIRTUAL_WIDTH // 2, 12), color=PALETTE["text_gold"], size=13, bold=True, center=True)
        fonts.draw_text(ui_surface, "VS", (VIRTUAL_WIDTH // 2, 64), color=(255, 112, 86), size=16, bold=True, center=True)

        for side, build, sel_row, ready, dev_lbl, pcol in (
            (1, self.p1, self.p1_row, self.p1_ready, inp.p1_device_label(), (92, 188, 255)),
            (2, self.p2, self.p2_row, self.p2_ready, inp.p2_device_label(), (255, 186, 72)),
        ):
            cx = 12 if side == 1 else VIRTUAL_WIDTH - 196
            card = pygame.Rect(cx, 26, 184, 174)
            draw_panel(ui_surface, card, bg=(14, 16, 26), border=PALETTE["vic_green"] if ready else pcol, accent_top=pcol, alpha=216)
            fonts.draw_text(ui_surface, f"ИГРОК {side}", (cx + 8, 31), color=pcol, size=9, bold=True)
            fonts.draw_text(ui_surface, dev_lbl, (card.right - 8, 32), color=PALETTE["text_muted"], size=6, right=True)

            anim = self.hero_anims[build.hero_id]
            frame = anim.current_frame(facing=(1 if side == 1 else -1))
            if frame is not None:
                big = pygame.transform.scale(frame, (frame.get_width() * 2, frame.get_height() * 2))
                hx = card.centerx * 2 - big.get_width() // 2
                hy = 26 * 2
                pygame.draw.ellipse(ui_surface, (8, 10, 18), (card.centerx * 2 - 26, 84 * 2, 52, 9))
                ui_surface.blit(big, (hx, hy))

            hcfg = next(h for h in self.heroes if h.id == build.hero_id)
            row_texts = [
                f"<  {hcfg.name}  >",
                f"<  Уровень {build.level}  >",
                self._story_label(build),
                self._shop_label(build),
                "ГОТОВ!" if ready else "Нажми «ГОТОВ»",
            ]
            for r_i, rect in enumerate(self._card_row_rects(side)):
                is_sel = (r_i == sel_row) or rect.collidepoint(mx, my)
                if r_i == 4 and ready:
                    draw_panel(ui_surface, rect, bg=(24, 62, 38), border=PALETTE["vic_green"], alpha=240)
                    fonts.draw_text(ui_surface, row_texts[r_i], rect.center, color=PALETTE["vic_green"], size=8, bold=True, center=True)
                else:
                    draw_menu_button(ui_surface, fonts, rect, row_texts[r_i], selected=is_sel)

        _, lvl_name, lvl_col = PVP_LEVELS[self.level_idx]
        brects = self._bottom_rects()
        draw_menu_button(ui_surface, fonts, brects["arena_l"], "<", selected=brects["arena_l"].collidepoint(mx, my))
        draw_panel(ui_surface, brects["arena_mid"], bg=(16, 18, 28), border=lvl_col, alpha=228)
        fonts.draw_text(ui_surface, lvl_name, brects["arena_mid"].center, color=lvl_col, size=8, bold=True, center=True)
        draw_menu_button(ui_surface, fonts, brects["arena_r"], ">", selected=brects["arena_r"].collidepoint(mx, my))

        rw = ROUND_CHOICES[self.round_idx]
        draw_menu_button(ui_surface, fonts, brects["rounds"], f"До {rw} побед", selected=brects["rounds"].collidepoint(mx, my))

        f_hov = brects["fight"].collidepoint(mx, my)
        draw_panel(ui_surface, brects["fight"], bg=(82, 24, 28) if f_hov else (56, 18, 24), border=PALETTE["panel_gold"], accent_top=(255, 198, 72), alpha=242)
        fonts.draw_text(ui_surface, "В БОЙ!", brects["fight"].center, color=(255, 232, 118), size=11, bold=True, center=True)

        draw_menu_button(ui_surface, fonts, brects["back"], "Назад", selected=brects["back"].collidepoint(mx, my))
        fonts.draw_text(
            ui_surface,
            "Q/LB — локация  •  R/RB — раунды  •  Клик «В БОЙ!» или оба «ГОТОВ»",
            (VIRTUAL_WIDTH // 2 + 36, 250),
            color=PALETTE["text_muted"],
            size=6,
            center=True,
        )
