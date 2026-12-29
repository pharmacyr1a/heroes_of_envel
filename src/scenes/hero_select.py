"""Hero Selection Scene: 5 characters with redrawn animated sprites and crisp HD text."""

from __future__ import annotations

from typing import Dict, List

import pygame

from src.core.animation import AnimationController
from src.core.settings import DIFFICULTIES, PALETTE, TILES_DIR, UI_SCALE, VIRTUAL_HEIGHT, VIRTUAL_WIDTH
from src.data.heroes import HEROES
from src.scenes.base import Scene
from src.ui.widgets import draw_menu_button, draw_panel


class HeroSelectScene(Scene):
    def __init__(self, engine, target_level: int = 1, carry_difficulty: str | None = None) -> None:
        super().__init__(engine)
        self.target_level = target_level
        self.carry_difficulty = carry_difficulty
        # v0.14.0 / v0.15.0 / v0.21.1 / v0.22.0:
        # - Levels 1..3: NEVER show Masha or Lena (only 4 core heroes).
        # - Levels 4..14: Reveal Masha (hide Lena).
        # - Levels 15..22 & Level 24 (Showdown): Show Lena (hide Masha).
        # - Level 23: Only 4 core hero slots remain!
        # - Levels 24 & 25 (Showdown & Final): ALL 5 heroes including Lena!
        if target_level in (24, 25) or (15 <= target_level <= 22):
            self.visible_heroes = tuple(h for h in HEROES if h.id != "masha")
        elif target_level >= 23:
            self.visible_heroes = tuple(h for h in HEROES if h.id not in ("masha", "lena"))
        else:
            reveal_masha = (target_level >= 4)
            self.visible_heroes = tuple(h for h in HEROES if h.id != "lena" and (h.id != "masha" or reveal_masha))
        self.selected = 0
        for idx, h in enumerate(self.visible_heroes):
            if target_level == 11 and h.id == "vic":
                self.selected = idx
                break
            if h.id == self.engine.progression.last_hero_id:
                self.selected = idx
                break
        self.notice_text = ""
        self.notice_timer = 0.0
        # 2-Player Co-op mode toggle (persisted in-session on engine so next levels stay Co-op!)
        self.coop_mode: bool = bool(getattr(self.engine, "coop_mode", False))
        self.coop_stage: int = 1  # 1 = P1 picking hero, 2 = P2 picking hero
        self.p1_hero_id: str = ""
        # Unified Difficulty Selector modal for any already-completed level (Peaceful / Easy / Medium / Hard)!
        self.difficulty_prompt = False
        pref_diff = carry_difficulty or getattr(self.engine.progression, "last_difficulty", "easy")
        self.difficulty_idx = next((i for i, (dk, _, _) in enumerate(DIFFICULTIES) if dk == pref_diff), 1)
        self._pending_hero_id = ""
        self._pending_hero2_id: str | None = None
        nb_bg = TILES_DIR / "nb_menu_bg.png"
        self.nb_bg = self.engine.sprites.load_tile("nb_menu_bg.png").convert() if nb_bg.exists() else None
        self._bg_scrim = pygame.Surface((VIRTUAL_WIDTH, VIRTUAL_HEIGHT))
        self._bg_scrim.fill((10, 12, 22))
        self._bg_scrim.set_alpha(188)
        self.anims: Dict[str, AnimationController] = {}
        self._scaled_frames: Dict[tuple[int, bool], pygame.Surface] = {}
        self._card_lifts: List[float] = [1.0 if i == self.selected else 0.0 for i in range(len(self.visible_heroes))]
        self._time: float = 0.0
        for hero in self.visible_heroes:
            if hero.playable:
                prefix = hero.id
                if hero.id == "art" and self.engine.progression.art_sword_unlocked:
                    prefix = "art_sword"
                skin_id = self.engine.progression.get_equipped_skin(hero.id)
                self.anims[hero.id] = AnimationController(
                    self.engine.sprites.load_hero_clips(prefix, skin_id=skin_id),
                    "idle",
                )

    def on_enter(self) -> None:
        self.engine.audio.play_music("menu_theme")

    def _card_rects(self) -> List[pygame.Rect]:
        n = len(self.visible_heroes)
        card_w = 72 if n >= 6 else (82 if n == 5 else 92)
        card_h = 114
        gap = 6 if n >= 6 else (8 if n == 5 else 12)
        total_w = n * card_w + (n - 1) * gap
        start_x = (VIRTUAL_WIDTH - total_w) // 2
        return [pygame.Rect(start_x + i * (card_w + gap), 40, card_w, card_h) for i in range(n)]

    def _is_hero_allowed(self, hero) -> bool:
        if not hero.playable:
            return False
        # Story rule: Vic is unavailable on Level 2 (Sewers)!
        if self.target_level == 2 and hero.id == "vic":
            return False
        # Story rule: Level 11 (The hidden village) is EXCLUSIVE to Vic!
        if self.target_level == 11 and hero.id != "vic":
            return False
        # Story rule: Level 16 (Fuel mine) is EXCLUSIVE to Art and Phil!
        if self.target_level == 16 and hero.id not in ("art", "phil"):
            return False
        # Story rule: Level 18 (Petersburg) — EXCLUSIVELY Kira and Art!
        if self.target_level == 18 and hero.id not in ("art", "kira"):
            return False
        # Story rule: Level 19 (Comeback Morgarth) — EXCLUSIVELY Lena and Art!
        if self.target_level == 19 and hero.id not in ("art", "lena"):
            return False
        # Story rule: Level 20 (Mothership) — EXCLUSIVELY Vic!
        if self.target_level == 20 and hero.id != "vic":
            return False
        # Story rule: Level 21 (4K Filhdor) — EXCLUSIVELY Kira and Phil!
        if self.target_level == 21 and hero.id not in ("kira", "phil"):
            return False
        # Story rule: Level 22 (The Ruins) — ALL heroes EXCEPT Lena!
        if self.target_level == 22 and hero.id == "lena":
            return False
        # Story rule: Level 23 (Salamander's Palace) — EXCLUSIVELY Art!
        if self.target_level == 23 and hero.id != "art":
            return False
        # Story rule: Lena is playable on Levels 15..21 and returns as an ally on Levels 24 (Showdown) & 25 (Final)!
        if hero.id == "lena" and not (15 <= self.target_level <= 21 or self.target_level in (24, 25)):
            return False
        # Story rule: Masha is ONLY available on Level 4 (Castle) for now!
        if hero.allowed_levels and self.target_level not in hero.allowed_levels:
            return False
        return True

    def _is_hero_allowed_for_slot(self, hero, slot: int) -> bool:
        """In 2P Co-op on 1-hero story levels (L11/L20/L23), P1 must pick the story hero while P2 may pick ANY visible playable hero!"""
        if slot == 2 and self.coop_mode and self.target_level in (11, 20, 23):
            return bool(hero.playable)
        return self._is_hero_allowed(hero)

    def _toggle_coop_mode(self) -> None:
        self.coop_mode = not self.coop_mode
        self.engine.coop_mode = self.coop_mode
        self.coop_stage = 1
        self.p1_hero_id = ""
        self.engine.audio.play("ui_select")

    def _launch_level(self, hero_id: str, difficulty: str = "easy", hero2_id: str | None = None) -> None:
        from src.scenes.gameplay import GameplayScene

        self.engine.progression.last_hero_id = hero_id
        self.engine.progression.last_difficulty = difficulty
        self.engine.progression.save()
        self.engine.audio.play("ui_select")
        self.engine.set_scene(
            GameplayScene(
                self.engine,
                hero_id,
                level_num=self.target_level,
                shop_monsters=(difficulty != "peaceful"),
                difficulty=difficulty,
                hero2_id=hero2_id,
            )
        )

    def _confirm(self) -> None:
        hero = self.visible_heroes[self.selected]
        slot = self.coop_stage if self.coop_mode else 1
        if not self._is_hero_allowed_for_slot(hero, slot):
            self.engine.audio.play("shield_block", 0.6)
            if hero.id == "masha":
                self.notice_text = "Маша доступна на 4 (Castle) и 14 (Moukgarth's lair) уровнях!"
            elif hero.id == "lena":
                self.notice_text = "Лена доступна с 15 уровня (Communication tower)!"
            elif self.target_level == 11:
                self.notice_text = "На 11 уровне Игрок 1 должен выбрать Вика!"
            elif self.target_level == 16:
                self.notice_text = "На 16 уровне (Fuel mine) доступны только Арт и Филл!"
            elif self.target_level == 18:
                self.notice_text = "На 18 уровне (Petersburg) доступны только Кира и Арт!"
            elif self.target_level == 19:
                self.notice_text = "На 19 уровне (Comeback Morgarth) доступны только Лена и Арт!"
            elif self.target_level == 20:
                self.notice_text = "На 20 уровне Игрок 1 должен выбрать Вика!"
            elif self.target_level == 21:
                self.notice_text = "На 21 уровне (4K Filhdor) доступны только Кира и Филл!"
            elif self.target_level == 22 and hero.id == "lena":
                self.notice_text = "На 22 уровне (The Ruins) Лена недоступна!"
            elif self.target_level == 23:
                self.notice_text = "На 23 уровне (Salamander's Palace) доступен только Арт!"
            else:
                self.notice_text = f"Персонаж недоступен на {self.target_level} уровне!"
            self.notice_timer = 2.2
            return

        if self.coop_mode and self.coop_stage == 1:
            self.p1_hero_id = hero.id
            self.coop_stage = 2
            # Auto-highlight next allowed hero for P2!
            for off in range(1, len(self.visible_heroes) + 1):
                cand_i = (self.selected + off) % len(self.visible_heroes)
                if self._is_hero_allowed_for_slot(self.visible_heroes[cand_i], 2):
                    self.selected = cand_i
                    break
            self.engine.audio.play("ui_select")
            return

        p1_id = self.p1_hero_id if self.coop_mode else hero.id
        p2_id = hero.id if self.coop_mode else None

        # For any already-completed level, open the 4-tier Difficulty Selector (pre-selecting current difficulty)!
        prog = self.engine.progression
        if prog.can_choose_difficulty(self.target_level):
            self.difficulty_prompt = True
            pref_diff = self.carry_difficulty or getattr(prog, "last_difficulty", "easy")
            self.difficulty_idx = next((i for i, (dk, _, _) in enumerate(DIFFICULTIES) if dk == pref_diff), 1)
            self._pending_hero_id = p1_id
            self._pending_hero2_id = p2_id
            self.engine.audio.play("ui_move")
            return
        self._launch_level(p1_id, difficulty=self.carry_difficulty or "easy", hero2_id=p2_id)

    def _go_back(self) -> None:
        from src.scenes.world_map import WorldMapScene

        self.engine.audio.play("ui_move")
        self.engine.set_scene(WorldMapScene(self.engine, focus_level=self.target_level))

    def update(self, dt: float) -> None:
        self._time += dt
        for anim in self.anims.values():
            anim.update(dt)
        k_lift = 1.0 - (2.718281828 ** (-14.0 * dt))
        for i in range(len(self._card_lifts)):
            tgt = 1.0 if i == self.selected else 0.0
            self._card_lifts[i] += (tgt - self._card_lifts[i]) * k_lift
        if self.notice_timer > 0.0:
            self.notice_timer = max(0.0, self.notice_timer - dt)

        inp = self.engine.input
        if self.difficulty_prompt:
            if inp.back_pressed:
                self.difficulty_prompt = False
                self.engine.audio.play("ui_move")
                return
            if inp.pressed(pygame.K_UP, pygame.K_w):
                self.difficulty_idx = (self.difficulty_idx - 1) % len(DIFFICULTIES)
                self.engine.audio.play("ui_move")
            elif inp.pressed(pygame.K_DOWN, pygame.K_s):
                self.difficulty_idx = (self.difficulty_idx + 1) % len(DIFFICULTIES)
                self.engine.audio.play("ui_move")
            elif inp.confirm_pressed:
                self._launch_level(self._pending_hero_id, difficulty=DIFFICULTIES[self.difficulty_idx][0], hero2_id=self._pending_hero2_id)
            for i, (dkey, _, _) in enumerate(DIFFICULTIES):
                r = pygame.Rect(VIRTUAL_WIDTH // 2 - 126, 98 + i * 26, 252, 21)
                if r.collidepoint(inp.mouse_pos):
                    self.difficulty_idx = i
                    if inp.mouse_just_pressed(1):
                        self._launch_level(self._pending_hero_id, difficulty=dkey, hero2_id=self._pending_hero2_id)
            return

        # 1P / 2P Co-op toggle pill (top-right: click, [2]/[Tab], or Gamepad RB!)
        coop_btn = pygame.Rect(VIRTUAL_WIDTH - 104, 8, 96, 18)
        if (
            inp.pressed(pygame.K_2, pygame.K_TAB)
            or inp.neon_toggle_pressed
            or (coop_btn.collidepoint(inp.mouse_pos) and inp.mouse_just_pressed(1))
        ):
            self._toggle_coop_mode()
            return

        if inp.back_pressed:
            if self.coop_mode and self.coop_stage == 2:
                self.coop_stage = 1
                self.p1_hero_id = ""
                self.engine.audio.play("ui_move")
                return
            self._go_back()
            return
        # Kira character setting: toggle Creep shoulder pet ON/OFF via [T] or clicking the toggle pill!
        hero_cur = self.visible_heroes[self.selected]
        if hero_cur.id == "kira":
            toggle_rect = pygame.Rect(VIRTUAL_WIDTH - 196, 168, 162, 17)
            if inp.pressed(pygame.K_t) or inp.interact_pressed or (toggle_rect.collidepoint(inp.mouse_pos) and inp.mouse_just_pressed(1)):
                vis = self.engine.progression.toggle_kira_creep_visible()
                self.engine.audio.play("ui_move")
                self.notice_text = f"Крип на плече Киры: {'ВКЛ' if vis else 'ВЫКЛ'}"
                self.notice_timer = 1.6
                return

        if inp.pressed(pygame.K_LEFT, pygame.K_a):
            self.selected = (self.selected - 1) % len(self.visible_heroes)
            self.engine.audio.play("ui_move")
        elif inp.pressed(pygame.K_RIGHT, pygame.K_d):
            self.selected = (self.selected + 1) % len(self.visible_heroes)
            self.engine.audio.play("ui_move")
        elif inp.confirm_pressed:
            self._confirm()

        for idx, rect in enumerate(self._card_rects()):
            if rect.collidepoint(inp.mouse_pos):
                if self.selected != idx:
                    self.selected = idx
                    self.engine.audio.play("ui_move", 0.5)
                if inp.mouse_just_pressed(1):
                    self._confirm()

    def render(self, surface: pygame.Surface) -> None:
        if self.nb_bg is not None:
            surface.blit(self.nb_bg, (-16, -9))
            surface.blit(self._bg_scrim, (0, 0))
        else:
            surface.fill(PALETTE["bg_night"])

    def render_ui(self, ui_surface: pygame.Surface) -> None:
        lvl_names = {
            1: "TRAINING GROUND (УРОВЕНЬ 1)",
            2: "SEWERS (УРОВЕНЬ 2)",
            3: "FARM (УРОВЕНЬ 3)",
            4: "CASTLE (УРОВЕНЬ 4)",
            5: "THE LIVING QUARTER (УРОВЕНЬ 5)",
            6: "THE SHOP (УРОВЕНЬ 6)",
            7: "THE BRIDGE (УРОВЕНЬ 7)",
            8: "FOREST GLADE (УРОВЕНЬ 8)",
            9: "THE RAVINE (УРОВЕНЬ 9)",
            10: "UNKNOWN LOCATION (УРОВЕНЬ 10)",
            11: "THE HIDDEN VILLAGE (УРОВЕНЬ 11)",
            12: "LEVEL EDITOR (УРОВЕНЬ 12)",
            13: "THRONE ROOM (УРОВЕНЬ 13)",
            14: "MOUKGARTH'S LAIR (УРОВЕНЬ 14)",
            15: "COMMUNICATION TOWER (УРОВЕНЬ 15)",
            16: "FUEL MINE (УРОВЕНЬ 16)",
            17: "THE EDGE OF THE MAP (УРОВЕНЬ 17)",
            18: "PETERSBURG (УРОВЕНЬ 18)",
            19: "COMEBACK MORGARTH (УРОВЕНЬ 19)",
            20: "MOTHERSHIP (УРОВЕНЬ 20)",
        }
        lvl_title = lvl_names.get(self.target_level, f"УРОВЕНЬ {self.target_level}")
        if self.coop_mode:
            hdr = f"КООП 2P: ИГРОК {self.coop_stage} — {lvl_title}"
            hcol = (92, 188, 255) if self.coop_stage == 1 else (255, 198, 76)
        else:
            hdr = f"ВЫБЕРИТЕ ГЕРОЯ — {lvl_title}"
            hcol = PALETTE["text_gold"]
        self.engine.fonts.draw_text(
            ui_surface,
            hdr,
            (VIRTUAL_WIDTH // 2 - 34, 16),
            color=hcol,
            size=11 if self.coop_mode else 12,
            bold=True,
            center=True,
        )
        # 1P / 2P Co-op Mode Toggle Button (top-right)
        coop_btn = pygame.Rect(VIRTUAL_WIDTH - 104, 8, 96, 18)
        c_bg = (22, 54, 42) if self.coop_mode else (20, 22, 34)
        c_bdr = PALETTE["vic_green"] if self.coop_mode else PALETTE["panel_border"]
        draw_panel(ui_surface, coop_btn, bg=c_bg, border=c_bdr, alpha=236)
        self.engine.fonts.draw_text(
            ui_surface,
            "2 ИГРОКА (КООП)" if self.coop_mode else "1 ИГРОК  [2]",
            coop_btn.center,
            color=PALETTE["vic_green"] if self.coop_mode else PALETTE["text_light"],
            size=7,
            bold=True,
            center=True,
        )
        sub_hint = (
            f"P1: {self.engine.input.p1_device_label()}  •  P2: {self.engine.input.p2_device_label()}  •  Монстры ×2, Боссы ×2"
            if self.coop_mode
            else "A/D или клик — выбор  |  Enter — начать  |  [2] — вдвоём"
        )
        self.engine.fonts.draw_text(
            ui_surface,
            sub_hint,
            (VIRTUAL_WIDTH // 2, 30),
            color=(172, 232, 206) if self.coop_mode else PALETTE["text_muted"],
            size=7,
            center=True,
        )

        # Visible Hero Cards with smooth elastic lift on the selected hero!
        cur_slot = self.coop_stage if self.coop_mode else 1
        for idx, (hero, base_rect) in enumerate(zip(self.visible_heroes, self._card_rects())):
            is_sel = idx == self.selected
            lift_px = int(round(self._card_lifts[idx] * 5.0))
            rect = base_rect.move(0, -lift_px)
            allowed = self._is_hero_allowed_for_slot(hero, cur_slot)
            border = hero.accent_color if (is_sel and allowed) else (PALETTE["danger"] if (is_sel and not allowed) else PALETTE["panel_border"])
            bg = (30, 26, 42) if is_sel else PALETTE["panel_dark"]
            draw_panel(ui_surface, rect, bg=bg, border=border, accent_top=hero.accent_color if allowed else (90, 86, 102))
            if self.coop_mode and self.coop_stage == 2 and hero.id == self.p1_hero_id:
                self.engine.fonts.draw_text(ui_surface, "P1", (rect.x + 5, rect.y + 16), color=(92, 188, 255), size=8, bold=True)

            if hero.playable:
                frame = self.anims[hero.id].current_frame(facing=1)
                if frame is not None:
                    fkey = (id(frame), allowed)
                    scaled = self._scaled_frames.get(fkey)
                    if scaled is None:
                        th = 148
                        tw = int(frame.get_width() * (th / frame.get_height()))
                        scaled = pygame.transform.scale(frame, (tw, th))
                        if not allowed:
                            scaled = scaled.copy()
                            scaled.set_alpha(95)
                        self._scaled_frames[fkey] = scaled
                    ui_surface.blit(scaled, (rect.centerx * UI_SCALE - scaled.get_width() // 2, (rect.y + 6) * UI_SCALE))
                hlvl = self.engine.progression.get_hero_level(hero.id)
                if allowed:
                    self.engine.fonts.draw_text(ui_surface, f"Ур.{hlvl}", (rect.right - 4, rect.y + 5), color=PALETTE["text_gold"], size=7, bold=True, right=True)
                    cleared_here = hero.id in self.engine.progression.completed_heroes_for_level(self.target_level)
                    if cleared_here:
                        self.engine.fonts.draw_text(ui_surface, "OK", (rect.x + 5, rect.y + 5), color=PALETTE["vic_green"], size=7, bold=True)
                else:
                    self.engine.fonts.draw_text(ui_surface, "НЕДОСТУПЕН", (rect.centerx, rect.y + 52), color=PALETTE["danger"], size=7, bold=True, center=True)

            self.engine.fonts.draw_text(ui_surface, hero.name, (rect.centerx, rect.bottom - 24), color=hero.accent_color, size=10, bold=True, center=True)
            self.engine.fonts.draw_text(ui_surface, hero.title, (rect.centerx, rect.bottom - 11), color=PALETTE["text_muted"], size=7, center=True)

        # Selected Hero Info Box
        hero = self.visible_heroes[self.selected]
        info_rect = pygame.Rect(24, 162, VIRTUAL_WIDTH - 48, 90)
        draw_panel(ui_surface, info_rect, bg=PALETTE["panel_dark"], border=hero.accent_color, accent_top=hero.accent_color)

        self.engine.fonts.draw_text(
            ui_surface,
            f"{hero.name} — {hero.title}",
            (info_rect.x + 10, info_rect.y + 7),
            color=hero.accent_color,
            size=11,
            bold=True,
        )
        # Character settings toggle for Kira's permanent Creep shoulder pet!
        if hero.id == "kira":
            vis = self.engine.progression.kira_creep_visible
            trect = pygame.Rect(VIRTUAL_WIDTH - 196, 168, 162, 17)
            draw_panel(ui_surface, trect, bg=(28, 22, 40), border=PALETTE["vic_green"] if vis else PALETTE["panel_border"])
            self.engine.fonts.draw_text(
                ui_surface,
                f"[T] Крип на плече: {'ВКЛ' if vis else 'ВЫКЛ'}",
                trect.center,
                color=PALETTE["vic_green"] if vis else PALETTE["text_muted"],
                size=7,
                bold=True,
                center=True,
            )
        stats = f"HP: {hero.max_hp}   |   Ближняя атака: {hero.melee_damage} урона (средняя перезарядка)" if hero.playable else "Статус: появится в будущих версиях"
        self.engine.fonts.draw_text(ui_surface, stats, (info_rect.x + 10, info_rect.y + 23), color=PALETTE["text_light"], size=9)
        ab_lvl = 3 if hero.id == "lena" else 1
        ab_lines = self.engine.fonts.wrap_text(
            f"Способность (ур. {ab_lvl}): {hero.ability_name} — {hero.ability_summary}",
            info_rect.w - 20,
            size=8,
            bold=True,
        )
        y_cur = info_rect.y + 37
        for aline in ab_lines[:2]:
            self.engine.fonts.draw_text(ui_surface, aline, (info_rect.x + 10, y_cur), color=PALETTE["text_gold"], size=8, bold=True)
            y_cur += 12
        wrapped = self.engine.fonts.wrap_text(hero.description, info_rect.w - 20, size=8)
        for line in wrapped[:2]:
            self.engine.fonts.draw_text(ui_surface, line, (info_rect.x + 10, y_cur + 2), color=PALETTE["text_muted"], size=8)
            y_cur += 12

        if self.difficulty_prompt:
            prog = self.engine.progression
            is_rep = prog.is_level_replayed(self.target_level, self._pending_hero_id)
            box = pygame.Rect(VIRTUAL_WIDTH // 2 - 142, 54, 284, 158)
            draw_panel(ui_surface, box, bg=PALETTE["panel_dark"], border=PALETTE["panel_gold"], accent_top=PALETTE["text_gold"], alpha=248)
            self.engine.fonts.draw_text(ui_surface, "ВЫБЕРИТЕ СЛОЖНОСТЬ", (VIRTUAL_WIDTH // 2, 68), color=PALETTE["text_gold"], size=11, bold=True, center=True)
            if is_rep:
                rlvl = prog.get_replay_hero_level(self.target_level, self._pending_hero_id)
                sub_t = f"Повторное прохождение: старт на Ур.{rlvl} (как в 1-й раз)"
            else:
                sub_t = "Уровень уже пройден — выбери сложность захода"
            self.engine.fonts.draw_text(ui_surface, sub_t, (VIRTUAL_WIDTH // 2, 84), color=PALETTE["text_muted"], size=7, center=True)
            diff_labels = (
                "Мирная (без врагов)",
                "Лёгкая (обычная, урон ×1)",
                "Средняя (урон врагов +50%)",
                "Сложная (урон врагов ×2)",
            )
            for i, label in enumerate(diff_labels):
                r = pygame.Rect(VIRTUAL_WIDTH // 2 - 126, 98 + i * 26, 252, 21)
                draw_menu_button(ui_surface, self.engine.fonts, r, label, selected=(i == self.difficulty_idx))

        if self.notice_timer > 0.0:
            self.engine.fonts.draw_text(
                ui_surface,
                self.notice_text,
                (VIRTUAL_WIDTH // 2, VIRTUAL_HEIGHT - 10),
                color=PALETTE["danger"],
                size=9,
                bold=True,
                center=True,
            )
