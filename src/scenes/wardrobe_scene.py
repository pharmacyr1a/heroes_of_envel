"""Hero Fitting Room / Wardrobe Scene — click any hero on the Main Menu to inspect their
encyclopedia bio, preview & buy skins for coins, and switch between story-unlocked heroes!

Story visibility rules:
  - Base 4 heroes (Art, Kira, Phil, Vic) are always visible.
  - Masha appears ONLY once Level 4 has been reached/completed.
  - Lena appears ONLY once Level 15 has been reached/completed.
Internal skin tier numbers are NEVER displayed in the UI.
"""

from __future__ import annotations

import math
import random
from typing import Dict, List, Optional

import pygame

from src.core.animation import AnimationController
from src.core.settings import PALETTE, UI_SCALE, VIRTUAL_HEIGHT, VIRTUAL_WIDTH
from src.data.skins import (
    HERO_WARDROBE_BIOS,
    HeroSkin,
    get_skins_for_hero,
    is_skin_unlocked,
    wardrobe_visible_heroes,
)
from src.scenes.base import Scene
from src.ui.widgets import draw_menu_button, draw_panel


class WardrobeScene(Scene):
    """Cozy Envel fitting room with live animated skin preview, hero lore bio, and skin shop."""

    _PREVIEW_POSES = (("idle", "Стойка"), ("run", "Бег"), ("melee", "Удар"))

    def __init__(self, engine, initial_hero_id: str = "art") -> None:
        super().__init__(engine)
        self.heroes = wardrobe_visible_heroes(self.engine.progression)
        self.hero_idx = 0
        for i, h in enumerate(self.heroes):
            if h.id == initial_hero_id:
                self.hero_idx = i
                break

        self.skin_idx = 0
        self.pose_idx = 0
        self.time = 0.0
        self.notice = ""
        self.notice_timer = 0.0
        self.notice_color = PALETTE["vic_green"]

        self._anim_cache: Dict[tuple[str, str], AnimationController] = {}
        self._scaled_cache: Dict[int, pygame.Surface] = {}
        self._row_slides: List[float] = [0.0] * 8

        # Ambient floating golden fitting-room dust motes
        rng = random.Random(7701)
        self._motes = [
            [rng.uniform(22.0, 178.0), rng.uniform(36.0, 176.0), rng.uniform(6.0, 14.0), rng.uniform(0.0, math.tau)]
            for _ in range(16)
        ]

        # Pre-baked warm spotlight cone over the pedestal (zero per-frame allocations!)
        self._spotlight = pygame.Surface((160, 152), pygame.SRCALPHA)
        pygame.draw.polygon(self._spotlight, (255, 232, 168, 22), [(60, 0), (100, 0), (154, 148), (6, 148)])
        pygame.draw.polygon(self._spotlight, (164, 244, 242, 16), [(68, 0), (92, 0), (132, 148), (28, 148)])

        self._sync_skin_idx_to_equipped()

    def on_enter(self) -> None:
        self.engine.audio.play_music("menu_theme")

    def _current_hero(self):
        return self.heroes[self.hero_idx % len(self.heroes)]

    def _current_skins(self) -> tuple[HeroSkin, ...]:
        return get_skins_for_hero(self._current_hero().id)

    def _sync_skin_idx_to_equipped(self) -> None:
        hero = self._current_hero()
        eq = self.engine.progression.get_equipped_skin(hero.id)
        skins = self._current_skins()
        self.skin_idx = 0
        for i, sk in enumerate(skins):
            if sk.skin_id == eq:
                self.skin_idx = i
                break

    def _get_preview_anim(self, hero_id: str, skin_id: str) -> AnimationController:
        key = (hero_id, skin_id)
        anim = self._anim_cache.get(key)
        if anim is None:
            prefix = hero_id
            if hero_id == "art" and self.engine.progression.art_sword_unlocked:
                prefix = "art_sword"
            clips = self.engine.sprites.load_hero_clips(prefix, skin_id=skin_id)
            anim = AnimationController(clips, "idle")
            self._anim_cache[key] = anim
        return anim

    def _switch_hero(self, delta: int) -> None:
        if len(self.heroes) <= 1:
            return
        self.hero_idx = (self.hero_idx + delta) % len(self.heroes)
        self._sync_skin_idx_to_equipped()
        self.engine.audio.play("ui_move")

    def _set_notice(self, text: str, color: tuple[int, int, int] = PALETTE["vic_green"]) -> None:
        self.notice = text
        self.notice_color = color
        self.notice_timer = 2.0

    def _activate_selected_skin(self) -> None:
        prog = self.engine.progression
        hero = self._current_hero()
        skins = self._current_skins()
        sk = skins[self.skin_idx % len(skins)]

        unlocked, reason = is_skin_unlocked(sk, prog)
        if not unlocked:
            self.engine.audio.play("shield_block", 0.65)
            self._set_notice(f"Закрыто: {reason}", PALETTE["danger"])
            return

        if prog.is_skin_owned(sk.skin_id):
            if prog.get_equipped_skin(hero.id) == sk.skin_id:
                self.engine.audio.play("ui_move", 0.6)
                self._set_notice(f"Уже надет: {sk.name}", PALETTE["text_gold"])
            else:
                prog.equip_skin(hero.id, sk.skin_id)
                self.engine.audio.play("ui_select")
                self._set_notice(f"Надет скин: {sk.name}", PALETTE["vic_green"])
            return

        if prog.coins < sk.price:
            self.engine.audio.play("shield_block", 0.65)
            need = sk.price - prog.coins
            self._set_notice(f"Не хватает ещё {need} монет!", PALETTE["danger"])
            return

        if prog.buy_skin(hero.id, sk.skin_id, sk.price):
            self.engine.audio.play("level_up", 0.8)
            self._set_notice(f"Куплен и надет: {sk.name}!", PALETTE["text_gold"])

    def _go_back(self) -> None:
        from src.scenes.main_menu import MainMenuScene

        self.engine.audio.play("ui_move")
        self.engine.set_scene(MainMenuScene(self.engine))

    # ---- Layout geometry (480x270 virtual coordinates) ----
    def _layout(self) -> dict:
        skins = self._current_skins()
        return {
            "prev_hero": pygame.Rect(18, 10, 22, 18),
            "next_hero": pygame.Rect(160, 10, 22, 18),
            "pedestal_box": pygame.Rect(18, 34, 164, 134),
            "pose_btn": pygame.Rect(40, 148, 120, 15),
            "bio_box": pygame.Rect(18, 174, 164, 84),
            "skin_rows": [pygame.Rect(194, 38 + i * 22, 268, 19) for i in range(len(skins))],
            "detail_box": pygame.Rect(194, 174, 268, 52),
            "action_btn": pygame.Rect(194, 232, 166, 24),
            "back_btn": pygame.Rect(366, 232, 96, 24),
        }

    def update(self, dt: float) -> None:
        self.time += dt
        if self.notice_timer > 0.0:
            self.notice_timer = max(0.0, self.notice_timer - dt)

        for m in self._motes:
            m[1] -= m[2] * dt
            m[0] += math.sin(self.time * 1.9 + m[3]) * 5.0 * dt
            if m[1] < 36.0:
                m[1] = 166.0

        hero = self._current_hero()
        skins = self._current_skins()
        self.skin_idx = max(0, min(len(skins) - 1, self.skin_idx))
        sk = skins[self.skin_idx]
        anim = self._get_preview_anim(hero.id, sk.skin_id)
        pose_key = self._PREVIEW_POSES[self.pose_idx][0]
        anim.play(pose_key)
        anim.update(dt)
        if pose_key == "melee" and anim.finished:
            anim.time = 0.0
            anim.finished = False

        k_sl = 1.0 - math.exp(-14.0 * dt)
        for i in range(len(self._row_slides)):
            tgt = 1.0 if i == self.skin_idx else 0.0
            self._row_slides[i] += (tgt - self._row_slides[i]) * k_sl

        inp = self.engine.input
        if inp.back_pressed:
            self._go_back()
            return
        if inp.pressed(pygame.K_LEFT, pygame.K_a, pygame.K_q) or inp.gp_pressed("lb"):
            self._switch_hero(-1)
            return
        if inp.pressed(pygame.K_RIGHT, pygame.K_d, pygame.K_e) or inp.gp_pressed("rb"):
            self._switch_hero(1)
            return
        if inp.pressed(pygame.K_UP, pygame.K_w):
            self.skin_idx = (self.skin_idx - 1) % len(skins)
            self.engine.audio.play("ui_move", 0.6)
        elif inp.pressed(pygame.K_DOWN, pygame.K_s):
            self.skin_idx = (self.skin_idx + 1) % len(skins)
            self.engine.audio.play("ui_move", 0.6)
        elif inp.pressed(pygame.K_SPACE):
            self.pose_idx = (self.pose_idx + 1) % len(self._PREVIEW_POSES)
            self.engine.audio.play("ui_move", 0.5)
        elif inp.pressed(pygame.K_RETURN) or inp.gp_pressed("a"):
            self._activate_selected_skin()
            return

        if inp.mouse_wheel_y != 0 and len(skins) > 1:
            self.skin_idx = (self.skin_idx - (1 if inp.mouse_wheel_y > 0 else -1)) % len(skins)
            self.engine.audio.play("ui_move", 0.5)

        mx, my = inp.mouse_pos
        lay = self._layout()
        if inp.mouse_just_pressed(1):
            if lay["prev_hero"].collidepoint(mx, my):
                self._switch_hero(-1)
                return
            if lay["next_hero"].collidepoint(mx, my):
                self._switch_hero(1)
                return
            if lay["pose_btn"].collidepoint(mx, my) or lay["pedestal_box"].collidepoint(mx, my):
                self.pose_idx = (self.pose_idx + 1) % len(self._PREVIEW_POSES)
                self.engine.audio.play("ui_move", 0.5)
                return
            if lay["action_btn"].collidepoint(mx, my):
                self._activate_selected_skin()
                return
            if lay["back_btn"].collidepoint(mx, my):
                self._go_back()
                return
            for i, r in enumerate(lay["skin_rows"]):
                if r.collidepoint(mx, my):
                    if self.skin_idx == i:
                        self._activate_selected_skin()
                    else:
                        self.skin_idx = i
                        self.engine.audio.play("ui_move", 0.6)
                    return

    def render(self, surface: pygame.Surface) -> None:
        # Cozy Envel Fitting Room / Armory interior backdrop!
        surface.fill((16, 17, 28))
        # Subtle wood-panel wainscoting & stone chamber walls
        pygame.draw.rect(surface, (22, 24, 38), (0, 0, VIRTUAL_WIDTH, 170))
        for wx in range(0, VIRTUAL_WIDTH, 48):
            pygame.draw.line(surface, (14, 16, 26), (wx, 0), (wx, 170), 1)
        # Warm hardwood fitting-room floor
        pygame.draw.rect(surface, (38, 27, 22), (0, 170, VIRTUAL_WIDTH, VIRTUAL_HEIGHT - 170))
        pygame.draw.line(surface, (74, 54, 40), (0, 170), (VIRTUAL_WIDTH, 170), 2)
        for fy in range(184, VIRTUAL_HEIGHT, 16):
            pygame.draw.line(surface, (28, 20, 16), (0, fy), (VIRTUAL_WIDTH, fy), 1)

        # Tall arched golden-framed mirror & wardrobe silhouettes behind pedestal (left chamber)
        pygame.draw.rect(surface, (28, 34, 52), (56, 40, 88, 108))
        pygame.draw.rect(surface, (46, 58, 84), (60, 44, 80, 100))
        # Diagonal mirror glass glint
        pygame.draw.line(surface, (92, 126, 166), (66, 62), (96, 46), 2)
        pygame.draw.line(surface, (74, 102, 142), (66, 76), (112, 48), 1)
        pygame.draw.rect(surface, (176, 138, 62), (56, 40, 88, 108), 2)

        # Overhead warm spotlight cone illuminating the hero pedestal
        surface.blit(self._spotlight, (20, 26))

        # Wooden & gilded circular fitting pedestal
        pygame.draw.ellipse(surface, (20, 16, 26), (52, 132, 96, 18))
        pygame.draw.ellipse(surface, (68, 48, 34), (54, 129, 92, 16))
        pygame.draw.ellipse(surface, (228, 184, 78), (54, 129, 92, 16), 1)

        # Ambient floating dust motes in the spotlight beam
        for mx_m, my_m, _, ph_m in self._motes:
            col = (255, 238, 168) if math.sin(self.time * 4.0 + ph_m) > 0.0 else (128, 232, 236)
            surface.set_at((int(mx_m), int(my_m)), col)

    def render_ui(self, ui_surface: pygame.Surface) -> None:
        fonts = self.engine.fonts
        prog = self.engine.progression
        hero = self._current_hero()
        skins = self._current_skins()
        sk = skins[self.skin_idx]
        lay = self._layout()
        mpos = self.engine.input.mouse_pos

        # Top Hero Switcher Bar (left) + Room Title & Coins (right)
        for btn_key, glyph in (("prev_hero", "<"), ("next_hero", ">")):
            br = lay[btn_key]
            hov = br.collidepoint(mpos)
            draw_panel(ui_surface, br, bg=(34, 24, 42) if hov else (12, 15, 24), border=PALETTE["panel_gold"] if hov else (54, 62, 82), alpha=236)
            fonts.draw_text(ui_surface, glyph, br.center, color=PALETTE["text_gold"] if hov else (228, 232, 242), size=9, bold=True, center=True)
        fonts.draw_text(
            ui_surface,
            f"{hero.name} ({self.hero_idx + 1}/{len(self.heroes)})",
            (100, 19),
            color=sk.accent_color,
            size=10,
            bold=True,
            center=True,
        )
        fonts.draw_text(
            ui_surface,
            "ПРИМЕРОЧНАЯ ЭНВЕЛЛА",
            (284, 18),
            color=PALETTE["text_gold"],
            size=11,
            bold=True,
            center=True,
        )
        # Coin balance pill (top-right)
        coin_r = pygame.Rect(386, 10, 76, 18)
        draw_panel(ui_surface, coin_r, bg=(22, 18, 12), border=(248, 206, 76), alpha=236)
        fonts.draw_text(
            ui_surface,
            f"Монет: {prog.coins}",
            coin_r.center,
            color=(255, 226, 98),
            size=7,
            bold=True,
            center=True,
        )

        # Left Top: Live Animated Hero Preview on Pedestal (crisp 3x pixel zoom!)
        anim = self._get_preview_anim(hero.id, sk.skin_id)
        frame = anim.current_frame(facing=1)
        if frame is not None:
            fkey = id(frame)
            big = self._scaled_cache.get(fkey)
            if big is None:
                if len(self._scaled_cache) > 128:
                    self._scaled_cache.clear()
                big = pygame.transform.scale(frame, (frame.get_width() * 3, frame.get_height() * 3))
                self._scaled_cache[fkey] = big
            px = 100 * UI_SCALE - big.get_width() // 2
            py = 142 * UI_SCALE - big.get_height()
            ui_surface.blit(big, (px, py))

        # Preview pose toggle button (centered cleanly under the pedestal)
        pose_lbl = f"[Space] {self._PREVIEW_POSES[self.pose_idx][1]}"
        pr = lay["pose_btn"]
        p_hov = pr.collidepoint(mpos)
        draw_panel(ui_surface, pr, bg=(34, 24, 42) if p_hov else (12, 15, 24), border=PALETTE["panel_gold"] if p_hov else (54, 62, 82), alpha=228)
        fonts.draw_text(ui_surface, pose_lbl, pr.center, color=PALETTE["text_gold"] if p_hov else (220, 226, 240), size=7, bold=p_hov, center=True)

        # Left Bottom: Encyclopedia-style Hero Bio & Stats Card (just like Bestiary!)
        bio_r = lay["bio_box"]
        draw_panel(ui_surface, bio_r, bg=(14, 16, 28), border=hero.accent_color, accent_top=hero.accent_color, alpha=236)
        hlvl = prog.get_hero_level(hero.id)
        fonts.draw_text(ui_surface, f"{hero.name} — {hero.title}", (bio_r.x + 7, bio_r.y + 6), color=hero.accent_color, size=7, bold=True)
        fonts.draw_text(
            ui_surface,
            f"Ур.{hlvl} • HP {hero.max_hp} • Урон {hero.melee_damage}",
            (bio_r.x + 7, bio_r.y + 18),
            color=PALETTE["text_gold"],
            size=6,
            bold=True,
        )
        bio_txt = HERO_WARDROBE_BIOS.get(hero.id, hero.description)
        wrapped_bio = fonts.wrap_text(bio_txt, bio_r.w - 14, size=6)
        by = bio_r.y + 30
        for line in wrapped_bio[:4]:
            fonts.draw_text(ui_surface, line, (bio_r.x + 7, by), color=(210, 218, 234), size=6)
            by += 11

        # Right Top: Skin List (NO internal numbering!)
        eq_id = prog.get_equipped_skin(hero.id)
        for i, (skin_item, base_r) in enumerate(zip(skins, lay["skin_rows"])):
            sel = i == self.skin_idx
            sl_dx = int(round(self._row_slides[i] * 4.0)) if i < len(self._row_slides) else 0
            r = base_r.move(sl_dx, 0)
            unlocked, _ = is_skin_unlocked(skin_item, prog)
            owned = prog.is_skin_owned(skin_item.skin_id)
            equipped = eq_id == skin_item.skin_id

            bg = (30, 26, 44) if sel else ((18, 28, 24) if equipped else (14, 16, 26))
            bdr = PALETTE["panel_gold"] if sel else (PALETTE["vic_green"] if equipped else (62, 70, 94))
            draw_panel(ui_surface, r, bg=bg, border=bdr, alpha=236)

            # Swatch dot in skin's signature accent color
            dot_c = skin_item.accent_color if unlocked else (90, 96, 114)
            pygame.draw.circle(ui_surface, dot_c, ((r.x + 9) * UI_SCALE, r.centery * UI_SCALE), 4 * UI_SCALE)
            fonts.draw_text(
                ui_surface,
                skin_item.name,
                (r.x + 18, r.y + 4),
                color=PALETTE["text_gold"] if sel else (PALETTE["text_light"] if unlocked else PALETTE["text_muted"]),
                size=8,
                bold=sel or equipped,
            )

            if equipped:
                tag, tcol = "НАДЕТ", PALETTE["vic_green"]
            elif owned:
                tag, tcol = "КУПЛЕН", (112, 232, 255)
            elif not unlocked:
                tag, tcol = "ЗАКРЫТО", (224, 108, 116)
            else:
                tag = f"{skin_item.price} мон."
                tcol = (255, 224, 92) if prog.coins >= skin_item.price else (232, 128, 118)
            fonts.draw_text(ui_surface, tag, (r.right - 8, r.y + 5), color=tcol, size=7, bold=True, right=True)

        # Right Middle: Selected Skin Effect & Unlock Details
        det_r = lay["detail_box"]
        unlocked_cur, lock_reason = is_skin_unlocked(sk, prog)
        owned_cur = prog.is_skin_owned(sk.skin_id)
        equipped_cur = eq_id == sk.skin_id
        draw_panel(ui_surface, det_r, bg=(14, 16, 28), border=sk.accent_color if unlocked_cur else (96, 72, 84), accent_top=sk.accent_color, alpha=238)
        fonts.draw_text(ui_surface, sk.name, (det_r.x + 8, det_r.y + 6), color=sk.accent_color, size=8, bold=True)
        eff_lines = fonts.wrap_text(sk.effect_desc, det_r.w - 16, size=6)
        ey = det_r.y + 19
        for el in eff_lines[:2]:
            fonts.draw_text(ui_surface, el, (det_r.x + 8, ey), color=PALETTE["text_light"], size=6)
            ey += 10
        if not unlocked_cur:
            fonts.draw_text(ui_surface, f"Условие: {lock_reason}", (det_r.x + 8, det_r.bottom - 12), color=(255, 134, 134), size=6, bold=True)
        elif not prog.should_drop_campaign_coins():
            fonts.draw_text(ui_surface, "Фарм монет после финала — в Арене волн!", (det_r.x + 8, det_r.bottom - 12), color=(148, 224, 248), size=6)

        # Bottom CTA Button + Back Button
        act_r = lay["action_btn"]
        if equipped_cur:
            draw_panel(ui_surface, act_r, bg=(22, 48, 32), border=PALETTE["vic_green"], alpha=236)
            fonts.draw_text(ui_surface, "НАДЕТ СЕЙЧАС", act_r.center, color=PALETTE["vic_green"], size=8, bold=True, center=True)
        elif owned_cur:
            hov = act_r.collidepoint(mpos)
            draw_panel(ui_surface, act_r, bg=(34, 96, 62) if hov else (24, 68, 46), border=PALETTE["text_gold"] if hov else PALETTE["vic_green"], alpha=244)
            fonts.draw_text(ui_surface, "НАДЕТЬ СКИН [Enter]", act_r.center, color=(236, 255, 238), size=8, bold=True, center=True)
        elif not unlocked_cur:
            draw_panel(ui_surface, act_r, bg=(24, 20, 28), border=(84, 72, 92), alpha=220)
            fonts.draw_text(ui_surface, "СКИН ЗАКРЫТ", act_r.center, color=(154, 140, 162), size=8, bold=True, center=True)
        else:
            can_buy = prog.coins >= sk.price
            hov = act_r.collidepoint(mpos)
            bg_c = (118, 86, 24) if (can_buy and hov) else ((76, 56, 18) if can_buy else (36, 22, 26))
            bdr_c = PALETTE["text_gold"] if can_buy else (142, 74, 78)
            draw_panel(ui_surface, act_r, bg=bg_c, border=bdr_c, alpha=244)
            fonts.draw_text(
                ui_surface,
                f"КУПИТЬ ЗА {sk.price} МОН.",
                act_r.center,
                color=(255, 242, 166) if can_buy else (216, 134, 134),
                size=8,
                bold=True,
                center=True,
            )

        br_back = lay["back_btn"]
        b_hov = br_back.collidepoint(mpos)
        draw_panel(ui_surface, br_back, bg=(34, 24, 42) if b_hov else (12, 15, 24), border=PALETTE["panel_gold"] if b_hov else (54, 62, 82), alpha=228)
        fonts.draw_text(ui_surface, "Назад [Esc]", br_back.center, color=PALETTE["text_gold"] if b_hov else (228, 232, 242), size=7, bold=b_hov, center=True)

        if self.notice_timer > 0.0:
            fonts.draw_text(
                ui_surface,
                self.notice,
                (VIRTUAL_WIDTH // 2, VIRTUAL_HEIGHT - 8),
                color=self.notice_color,
                size=7,
                bold=True,
                center=True,
            )
