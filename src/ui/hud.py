"""Minimalist Icon-Driven 32-bit HD HUD for Heroes of Envel.

Zero control-hint walls, zero hand-holding objective boxes — crisp icons, clean numbers,
white trailing damage bar, and pure visual combat feedback!
"""

from __future__ import annotations

import pygame

from src.core.fonts import FontBank
from src.core.progression import format_level_time
from src.core.settings import PALETTE, UI_SCALE, VIRTUAL_HEIGHT, VIRTUAL_WIDTH
from src.entities.abilities import (
    ArtShieldAbility,
    KiraCrossbowAbility,
    LenaGuitarAbility,
    PhilMagicAbility,
    VicWeakSpotAbility,
)
from src.entities.player import Player
from src.ui.widgets import draw_panel, scale_rect


# ---------------------------------------------------------------------------
# Crisp 2x-HD Minimal Vector Icons (zero per-frame allocations -> 60 FPS!)
# ---------------------------------------------------------------------------
def _icon_coin(surf: pygame.Surface, vx: int, vy: int) -> None:
    x, y = vx * UI_SCALE, vy * UI_SCALE
    pygame.draw.circle(surf, (176, 122, 22), (x, y), 7)
    pygame.draw.circle(surf, (255, 218, 76), (x, y), 5)
    pygame.draw.circle(surf, (255, 246, 182), (x - 1, y - 1), 2)


def _icon_sword(surf: pygame.Surface, vx: int, vy: int, active: bool = False) -> None:
    x, y = vx * UI_SCALE, vy * UI_SCALE
    col = (255, 236, 152) if active else (210, 218, 232)
    pygame.draw.line(surf, col, (x - 6, y + 6), (x + 6, y - 6), 3)
    pygame.draw.line(surf, (242, 186, 68), (x - 6, y + 1), (x - 1, y + 6), 2)


def _icon_shield(surf: pygame.Surface, vx: int, vy: int, active: bool = False, dual: bool = False) -> None:
    x, y = vx * UI_SCALE, vy * UI_SCALE
    col = PALETTE["shield_art"] if active else (168, 86, 84)
    pts = [(x, y - 7), (x + 6, y - 4), (x + 5, y + 3), (x, y + 7), (x - 5, y + 3), (x - 6, y - 4)]
    pygame.draw.polygon(surf, col, pts)
    pygame.draw.polygon(surf, (255, 222, 168) if active else (220, 148, 138), pts, 2)
    if dual:
        pygame.draw.line(surf, (255, 244, 192), (x, y - 5), (x, y + 5), 2)


def _icon_bolt(surf: pygame.Surface, vx: int, vy: int, col: tuple[int, int, int]) -> None:
    x, y = vx * UI_SCALE, vy * UI_SCALE
    pygame.draw.line(surf, col, (x - 7, y), (x + 5, y), 2)
    pygame.draw.polygon(surf, (246, 226, 255), [(x + 8, y), (x + 2, y - 4), (x + 2, y + 4)])
    pygame.draw.line(surf, (218, 164, 248), (x - 7, y - 3), (x - 4, y), 2)
    pygame.draw.line(surf, (218, 164, 248), (x - 7, y + 3), (x - 4, y), 2)


def _icon_hood(surf: pygame.Surface, vx: int, vy: int, col: tuple[int, int, int], filled: bool = False) -> None:
    x, y = vx * UI_SCALE, vy * UI_SCALE
    pts = [(x, y - 7), (x + 7, y + 2), (x + 4, y + 6), (x - 4, y + 6), (x - 7, y + 2)]
    if filled:
        pygame.draw.polygon(surf, col, pts)
        pygame.draw.circle(surf, (18, 22, 34), (x, y + 1), 3)
    else:
        pygame.draw.polygon(surf, col, pts, 2)


def _icon_fire(surf: pygame.Surface, vx: int, vy: int) -> None:
    x, y = vx * UI_SCALE, vy * UI_SCALE
    pygame.draw.polygon(surf, (246, 112, 36), [(x, y - 7), (x + 5, y), (x + 3, y + 6), (x - 3, y + 6), (x - 5, y)])
    pygame.draw.polygon(surf, (255, 224, 96), [(x, y - 3), (x + 3, y + 2), (x, y + 5), (x - 3, y + 2)])


def _icon_ice(surf: pygame.Surface, vx: int, vy: int) -> None:
    x, y = vx * UI_SCALE, vy * UI_SCALE
    col = PALETTE["ice_blue"]
    pygame.draw.line(surf, col, (x, y - 6), (x, y + 6), 2)
    pygame.draw.line(surf, col, (x - 6, y), (x + 6, y), 2)
    pygame.draw.line(surf, (218, 248, 255), (x - 4, y - 4), (x + 4, y + 4), 2)
    pygame.draw.line(surf, (218, 248, 255), (x - 4, y + 4), (x + 4, y - 4), 2)


def _icon_energy(surf: pygame.Surface, vx: int, vy: int) -> None:
    x, y = vx * UI_SCALE, vy * UI_SCALE
    pts = [(x + 2, y - 7), (x - 4, y), (x + 1, y), (x - 2, y + 7), (x + 5, y - 1), (x, y - 1)]
    pygame.draw.polygon(surf, (92, 238, 255), pts)
    pygame.draw.polygon(surf, (255, 242, 132), pts, 1)


def _icon_clock(surf: pygame.Surface, vx: int, vy: int) -> None:
    x, y = vx * UI_SCALE, vy * UI_SCALE
    pygame.draw.circle(surf, (252, 214, 78), (x, y), 6, 2)
    pygame.draw.line(surf, (255, 248, 198), (x, y), (x, y - 4), 2)
    pygame.draw.line(surf, (255, 248, 198), (x, y), (x + 3, y + 1), 2)


def _icon_haste(surf: pygame.Surface, vx: int, vy: int, active: bool = False) -> None:
    x, y = vx * UI_SCALE, vy * UI_SCALE
    col = (255, 244, 134) if active else (136, 232, 255)
    pygame.draw.polygon(surf, col, [(x - 5, y - 4), (x, y), (x - 5, y + 4)])
    pygame.draw.polygon(surf, col, [(x + 1, y - 4), (x + 6, y), (x + 1, y + 4)])


def _icon_visor(surf: pygame.Surface, vx: int, vy: int) -> None:
    x, y = vx * UI_SCALE, vy * UI_SCALE
    col = PALETTE["vic_green"]
    pygame.draw.circle(surf, col, (x, y), 5, 2)
    pygame.draw.line(surf, (226, 255, 168), (x - 7, y), (x - 3, y), 2)
    pygame.draw.line(surf, (226, 255, 168), (x + 3, y), (x + 7, y), 2)
    pygame.draw.line(surf, (226, 255, 168), (x, y - 7), (x, y - 3), 2)
    pygame.draw.line(surf, (226, 255, 168), (x, y + 3), (x, y + 7), 2)


def _icon_wrench(surf: pygame.Surface, vx: int, vy: int) -> None:
    x, y = vx * UI_SCALE, vy * UI_SCALE
    pygame.draw.line(surf, (186, 236, 212), (x - 5, y + 5), (x + 4, y - 4), 3)
    pygame.draw.circle(surf, (124, 244, 186), (x + 4, y - 4), 4, 2)


def _icon_wing(surf: pygame.Surface, vx: int, vy: int, active: bool = False) -> None:
    x, y = vx * UI_SCALE, vy * UI_SCALE
    col = (156, 255, 224) if active else (82, 218, 178)
    pygame.draw.polygon(surf, col, [(x - 6, y + 4), (x - 2, y - 5), (x + 7, y - 3), (x + 3, y + 3)])


def _draw_slot_pill(
    surf: pygame.Surface,
    vx: int,
    vy: int,
    vw: int,
    vh: int,
    selected: bool = False,
    accent: tuple[int, int, int] = (242, 206, 118),
    dim: bool = False,
) -> None:
    r = scale_rect(pygame.Rect(vx, vy, vw, vh))
    bg = (30, 32, 46) if selected else ((16, 16, 24) if dim else (20, 22, 34))
    pygame.draw.rect(surf, bg, r)
    bcol = accent if selected else ((44, 48, 62) if dim else (64, 70, 92))
    pygame.draw.rect(surf, bcol, r, 2 if selected else 1)


class HUD:
    def __init__(self) -> None:
        self.banner_text = ""
        self.banner_timer = 0.0
        self.reward_text = ""
        self.reward_timer = 0.0
        self.bark_text = ""
        self.bark_timer = 0.0
        self.levelup_title = ""
        self.levelup_details = ""
        self.levelup_accent = (242, 206, 118)
        self.levelup_timer = 0.0
        self.levelup_duration = 3.8
        self.ach_title = ""
        self.ach_subtitle = ""
        self.ach_accent = (248, 212, 86)
        self.ach_timer = 0.0
        self.ach_duration = 3.4
        # Pure-visual Combat Feel 2.0 HUD state (white ghost HP trail + combo style badge!)
        self._hp_trail: float = -1.0
        self._hp_trail_hold: float = 0.0
        self._combo_count: int = 0
        self._combo_timer: float = 0.0
        self._combo_max_timer: float = 3.4
        self._combo_pop: float = 0.0
        self._combo_accent: tuple[int, int, int] = (248, 212, 86)
        self._display_coins: float = -1.0
        self._coin_pop: float = 0.0
        self.banner_duration: float = 1.35
        self.bark_duration: float = 1.6
        self.reward_duration: float = 2.6
        self._lu_glow = pygame.Surface((VIRTUAL_WIDTH * UI_SCALE, 84 * UI_SCALE))
        self._lu_glow.fill((255, 214, 96))

    def show_banner(self, text: str, duration: float = 1.35) -> None:
        if text:
            self.banner_text = text
            self.banner_duration = max(0.3, duration)
            self.banner_timer = duration

    def show_reward(self, text: str, duration: float = 2.6) -> None:
        if text:
            self.reward_text = text
            self.reward_duration = max(0.3, duration)
            self.reward_timer = duration

    def show_bark(self, text: str, duration: float = 1.6) -> None:
        """Minimal, brief world bark (only shown when non-empty)."""
        if text:
            self.bark_text = text
            self.bark_duration = max(0.3, duration)
            self.bark_timer = duration

    def notify_coin_pickup(self) -> None:
        """Triggers a subtle cheerful bounce on the HUD coin icon."""
        self._coin_pop = 1.0

    def show_level_up(self, hero_name: str, new_level: int, details: str, accent_color: tuple[int, int, int]) -> None:
        """Compact ceremonial Level-Up banner."""
        self.levelup_title = f"{hero_name.upper()}  •  УРОВЕНЬ {new_level}!"
        clean = details
        for prefix in ("УРОВЕНЬ 2! ", "УРОВЕНЬ 3! ", "УРОВЕНЬ 4! "):
            if clean.startswith(prefix):
                clean = clean[len(prefix) :]
                break
        self.levelup_details = clean
        self.levelup_accent = accent_color
        self.levelup_duration = 3.8
        self.levelup_timer = self.levelup_duration

    def show_achievement_toast(
        self,
        title: str,
        subtitle: str,
        accent: tuple[int, int, int] = (248, 212, 86),
        duration: float = 3.4,
    ) -> None:
        self.ach_title = title
        self.ach_subtitle = subtitle
        self.ach_accent = accent
        self.ach_duration = duration
        self.ach_timer = duration

    def register_combo_hit(self, accent: tuple[int, int, int] | None = None) -> None:
        """Pure visual hit-streak badge counter (zero gameplay damage modification!)."""
        self._combo_count += 1
        self._combo_timer = self._combo_max_timer
        self._combo_pop = 1.0
        if accent is not None:
            self._combo_accent = accent

    def reset_combo(self) -> None:
        self._combo_count = 0
        self._combo_timer = 0.0
        self._combo_pop = 0.0

    def update(self, dt: float) -> None:
        if self.banner_timer > 0.0:
            self.banner_timer = max(0.0, self.banner_timer - dt)
        if self.reward_timer > 0.0:
            self.reward_timer = max(0.0, self.reward_timer - dt)
        if self.bark_timer > 0.0:
            self.bark_timer = max(0.0, self.bark_timer - dt)
        if self.levelup_timer > 0.0:
            self.levelup_timer = max(0.0, self.levelup_timer - dt)
        if self.ach_timer > 0.0:
            self.ach_timer = max(0.0, self.ach_timer - dt)
        if self._hp_trail_hold > 0.0:
            self._hp_trail_hold = max(0.0, self._hp_trail_hold - dt)
        if self._combo_timer > 0.0:
            self._combo_timer = max(0.0, self._combo_timer - dt)
            if self._combo_timer <= 0.0:
                self._combo_count = 0
        if self._combo_pop > 0.0:
            self._combo_pop = max(0.0, self._combo_pop - dt * 5.2)
        if self._coin_pop > 0.0:
            self._coin_pop = max(0.0, self._coin_pop - dt * 6.0)

    def _render_ability_icons(self, ui_surface: pygame.Surface, fonts: FontBank, player: Player) -> None:
        """Compact icon+number ability strip inside Hero Panel (replaces verbose text lines!)."""
        ab = player.ability
        y0 = 33
        yc = 39

        if isinstance(ab, ArtShieldAbility):
            sh_disp = 0 if ab.hp <= 0 else max(1, int(ab.hp + 0.5))
            _draw_slot_pill(ui_surface, 10, y0, 44, 13, selected=ab.active, accent=PALETTE["shield_art"], dim=(ab.hp <= 0))
            _icon_shield(ui_surface, 17, yc, active=ab.active, dual=ab.dual_sides)
            fonts.draw_text(
                ui_surface,
                f"{sh_disp}",
                (38, yc),
                color=PALETTE["text_gold"] if ab.active else PALETTE["text_light"],
                size=8,
                bold=True,
                center=True,
            )
            if ab.blaster_unlocked:
                p_acc = getattr(player, "skin_accent_color", player.config.accent_color)
                _draw_slot_pill(ui_surface, 58, y0, 26, 13, selected=(not ab.blaster_mode), accent=p_acc)
                _icon_sword(ui_surface, 71, yc, active=(not ab.blaster_mode))
                _draw_slot_pill(
                    ui_surface,
                    88,
                    y0,
                    38,
                    13,
                    selected=ab.blaster_mode,
                    accent=PALETTE["fire_orange"],
                    dim=(ab.blaster_ammo <= 0),
                )
                _icon_fire(ui_surface, 96, yc)
                fonts.draw_text(
                    ui_surface,
                    f"{ab.blaster_ammo}",
                    (114, yc),
                    color=PALETTE["fire_orange"] if ab.blaster_mode else PALETTE["text_light"],
                    size=8,
                    bold=True,
                    center=True,
                )
            elif player.can_double_jump:
                _draw_slot_pill(ui_surface, 58, y0, 28, 13, selected=False, accent=(255, 214, 92))
                fonts.draw_text(ui_surface, "2×", (72, yc), color=(255, 224, 112), size=8, bold=True, center=True)

        elif isinstance(ab, KiraCrossbowAbility):
            _draw_slot_pill(ui_surface, 10, y0, 68, 13, selected=False, accent=PALETTE["kira_purple"], dim=(ab.total_ammo <= 0))
            _icon_bolt(ui_surface, 19, yc, PALETTE["kira_purple"])
            fonts.draw_text(ui_surface, f"{ab.left_ammo}+{ab.right_ammo}", (44, yc), color=PALETTE["text_light"], size=8, bold=True, center=True)
            fonts.draw_text(ui_surface, f"×{ab.damage}", (67, yc), color=(216, 168, 255), size=7, bold=True, center=True)
            if player.kira_stealth_unlocked:
                invis = player.is_invisible
                rev = player.kira_hood_on and player.stealth_revealed_timer > 0.0
                hcol = (132, 242, 255) if invis else ((255, 118, 134) if rev else (142, 118, 178))
                _draw_slot_pill(ui_surface, 82, y0, 42 if rev else 24, 13, selected=invis, accent=hcol)
                _icon_hood(ui_surface, 94, yc, hcol, filled=invis)
                if rev:
                    fonts.draw_text(ui_surface, f"{player.stealth_revealed_timer:.1f}", (112, yc), color=(255, 136, 152), size=7, bold=True, center=True)

        elif isinstance(ab, PhilMagicAbility):
            sx = 10
            slots = [
                ("fireball", ab.fireball_ammo, ab.fireball_cd, PALETTE["fire_orange"], _icon_fire),
            ]
            if ab.freezeball_unlocked:
                slots.append(("freezeball", ab.freezeball_ammo, ab.freezeball_cd, PALETTE["ice_blue"], _icon_ice))
            if ab.energyball_unlocked:
                slots.append(("energyball", ab.energyball_ammo, ab.energyball_cd, (92, 238, 255), _icon_energy))
            if ab.timeball_unlocked:
                slots.append(("timeball", ab.timeball_ammo, ab.timeball_cd, (252, 214, 78), _icon_clock))
            for key, ammo, cd, acol, icon_fn in slots:
                sel = ab.selected_spell == key
                _draw_slot_pill(ui_surface, sx, y0, 29, 13, selected=sel, accent=acol, dim=(ammo <= 0))
                icon_fn(ui_surface, sx + 8, yc)
                txt = f"{int(cd + 0.9)}" if cd > 0.05 else f"{ammo}"
                tcol = (255, 154, 134) if cd > 0.05 else (acol if sel else PALETTE["text_light"])
                fonts.draw_text(ui_surface, txt, (sx + 21, yc), color=tcol, size=8, bold=True, center=True)
                sx += 31
            if ab.haste_unlocked:
                h_on = ab.haste_timer > 0.0
                _draw_slot_pill(ui_surface, sx, y0, 26, 13, selected=h_on, accent=(255, 236, 112), dim=(ab.haste_uses <= 0 and not h_on))
                _icon_haste(ui_surface, sx + 8, yc, active=h_on)
                ht = f"{int(ab.haste_timer + 0.9)}" if h_on else f"{ab.haste_uses}"
                fonts.draw_text(ui_surface, ht, (sx + 20, yc), color=(255, 242, 134) if h_on else PALETTE["text_light"], size=8, bold=True, center=True)

        elif isinstance(ab, LenaGuitarAbility):
            _draw_slot_pill(ui_surface, 10, y0, 34, 13, selected=(ab.timeball_cd <= 0.0 and ab.timeball_ammo > 0), accent=(252, 214, 78), dim=(ab.timeball_ammo <= 0))
            _icon_clock(ui_surface, 18, yc)
            txt = f"{int(ab.timeball_cd + 0.9)}" if ab.timeball_cd > 0.05 else f"{ab.timeball_ammo}"
            fonts.draw_text(ui_surface, txt, (33, yc), color=(252, 224, 112), size=8, bold=True, center=True)
            _draw_slot_pill(ui_surface, 48, y0, 24, 13, selected=player.is_flying, accent=(82, 242, 198))
            _icon_wing(ui_surface, 60, yc, active=player.is_flying)

        elif isinstance(ab, VicWeakSpotAbility):
            _draw_slot_pill(ui_surface, 10, y0, 36, 13, selected=False, accent=PALETTE["vic_green"])
            _icon_visor(ui_surface, 18, yc)
            fonts.draw_text(ui_surface, "+5", (34, yc), color=PALETTE["vic_green"], size=8, bold=True, center=True)
            nx = 50
            if ab.fireball_unlocked:
                _draw_slot_pill(ui_surface, nx, y0, 44, 13, selected=(ab.fireball_cd <= 0.0 and ab.fireball_ammo > 0), accent=PALETTE["fire_orange"], dim=(ab.fireball_ammo <= 0))
                _icon_fire(ui_surface, nx + 8, yc)
                txt = f"{int(ab.fireball_cd + 0.9)}с" if ab.fireball_cd > 0.05 else f"{ab.fireball_ammo}"
                fonts.draw_text(ui_surface, txt, (nx + 23, yc), color=PALETTE["text_light"], size=8, bold=True, center=True)
                fonts.draw_text(ui_surface, f"×{ab.fireball_damage}", (nx + 37, yc), color=(255, 198, 112), size=6, bold=True, center=True)
                nx += 48
            if player.can_repair:
                _draw_slot_pill(ui_surface, nx, y0, 22, 13, selected=False, accent=(124, 244, 186))
                _icon_wrench(ui_surface, nx + 11, yc)

        else:
            if player.masha_can_fly:
                _draw_slot_pill(ui_surface, 10, y0, 26, 13, selected=player.is_flying, accent=(82, 242, 198))
                _icon_wing(ui_surface, 23, yc, active=player.is_flying)
            else:
                p_acc = getattr(player, "skin_accent_color", player.config.accent_color)
                _draw_slot_pill(ui_surface, 10, y0, 34, 13, selected=False, accent=p_acc)
                _icon_sword(ui_surface, 18, yc)
                fonts.draw_text(ui_surface, f"{player.melee_damage}", (32, yc), color=PALETTE["text_light"], size=8, bold=True, center=True)

    def render(
        self,
        ui_surface: pygame.Surface,
        fonts: FontBank,
        player: Player,
        objective: str = "",
        coins: int = 0,
        difficulty_label: str = "",
        remaining_coins: int = 0,
        level_timer: float | None = None,
    ) -> None:
        # Compact Left Hero Status Panel (clean icons + crisp numbers!)
        panel_w = 176 if isinstance(player.ability, PhilMagicAbility) and player.ability.haste_unlocked else 166
        panel = pygame.Rect(6, 6, panel_w, 46)
        p_acc = getattr(player, "skin_accent_color", player.config.accent_color)
        draw_panel(ui_surface, panel, bg=(12, 14, 22), border=PALETTE["panel_border"], accent_top=p_acc, alpha=214)

        fonts.draw_text(ui_surface, f"{player.config.name} • {player.hero_level}", (11, 9), color=p_acc, size=9, bold=True)
        if player.has_reward_sword and not player.is_weapon_disarmed:
            _icon_sword(ui_surface, 62, 14, active=True)

        # Smooth rolling coin counter + cheerful micro-bounce on pickup!
        if self._display_coins < 0.0 or abs(coins - self._display_coins) > 400:
            self._display_coins = float(coins)
        elif self._display_coins < coins:
            self._display_coins = min(float(coins), self._display_coins + max(1.0, (coins - self._display_coins) * 0.22))
        elif self._display_coins > coins:
            self._display_coins = max(float(coins), self._display_coins - max(1.0, (self._display_coins - coins) * 0.22))
        shown_coins = int(round(self._display_coins))
        coin_dy = -int(round(self._coin_pop * 2.5))
        fonts.draw_text(ui_surface, f"{shown_coins}", (panel.right - 6, 9 + coin_dy // 2), color=(255, 242, 148) if self._coin_pop > 0.2 else (255, 222, 88), size=8, bold=True, right=True)
        _icon_coin(ui_surface, panel.right - 28 - (6 if shown_coins >= 100 else 0), 13 + coin_dy)

        # HP Bar with white-gold trailing damage ghost bar
        if self._hp_trail < 0.0 or self._hp_trail < player.hp:
            self._hp_trail = float(player.hp)
        elif self._hp_trail > player.hp and self._hp_trail_hold <= 0.0:
            self._hp_trail = max(float(player.hp), self._hp_trail - max(0.6, player.max_hp * 0.012))
        hp_w = panel_w - 58
        hp_r = scale_rect(pygame.Rect(11, 22, hp_w, 7))
        pygame.draw.rect(ui_surface, PALETTE["hp_red_dark"], hp_r)
        trail_w = int(hp_r.w * max(0.0, min(1.0, self._hp_trail / max(1, player.max_hp))))
        fill_w = int(hp_r.w * max(0.0, player.hp / max(1, player.max_hp)))
        if trail_w > fill_w:
            pygame.draw.rect(ui_surface, (255, 232, 176), (hp_r.x + fill_w, hp_r.y, trail_w - fill_w, hp_r.h))
        if fill_w > 0:
            pygame.draw.rect(ui_surface, PALETTE["hp_red"], (hp_r.x, hp_r.y, fill_w, hp_r.h))
            pygame.draw.line(ui_surface, (242, 114, 108), (hp_r.x, hp_r.y), (hp_r.x + fill_w - 1, hp_r.y), 2)
        pygame.draw.rect(ui_surface, PALETTE["panel_border"], hp_r, 2)
        fonts.draw_text(ui_surface, f"{player.hp}/{player.max_hp}", (panel.right - 6, 20), color=PALETTE["text_light"], size=7, bold=True, right=True)

        # Icon-Driven Ability Row
        self._render_ability_icons(ui_surface, fonts, player)

        # Miniature Speedrun Level Timer Pill (top-center, ultra-compact, zero overlap!)
        if level_timer is not None:
            tw_p = 56
            tr = pygame.Rect((VIRTUAL_WIDTH - tw_p) // 2, 6, tw_p, 15)
            draw_panel(ui_surface, tr, bg=(12, 14, 22), border=(84, 96, 126), alpha=206)
            _icon_clock(ui_surface, tr.x + 8, tr.centery)
            fonts.draw_text(
                ui_surface,
                format_level_time(level_timer),
                (tr.right - 5, tr.y + 3),
                color=(236, 240, 250),
                size=7,
                bold=True,
                right=True,
            )

        # Top-Right: ZERO hand-holding objective wall! Only tiny difficulty badge or uncollected coin icon when needed!
        rx = VIRTUAL_WIDTH - 6
        if remaining_coins > 0:
            cr = pygame.Rect(rx - 44, 6, 44, 18)
            draw_panel(ui_surface, cr, bg=(18, 16, 12), border=(255, 218, 76), alpha=224)
            _icon_coin(ui_surface, cr.x + 11, cr.centery)
            fonts.draw_text(ui_surface, f"{remaining_coins}", (cr.right - 6, cr.y + 4), color=(255, 226, 92), size=8, bold=True, right=True)
            rx -= 48
        if difficulty_label:
            short_d = "МИР" if "МИРН" in difficulty_label else ("×1.5" if "1.5" in difficulty_label else "×2")
            dcol = (118, 246, 178) if short_d == "МИР" else ((255, 198, 78) if short_d == "×1.5" else PALETTE["danger"])
            dr = pygame.Rect(rx - 32, 6, 32, 18)
            draw_panel(ui_surface, dr, bg=(14, 15, 23), border=dcol, alpha=216)
            fonts.draw_text(ui_surface, short_d, dr.center, color=dcol, size=8, bold=True, center=True)

        # Pure-visual Hit-Streak / Combo Style Badge (left side below Hero Panel — compact & iconic!)
        if self._combo_count >= 2 and self._combo_timer > 0.0:
            c = self._combo_count
            if c >= 14:
                grade, gcol = "SS!", (255, 112, 236)
            elif c >= 10:
                grade, gcol = "S", (255, 198, 62)
            elif c >= 7:
                grade, gcol = "A", (255, 124, 66)
            elif c >= 5:
                grade, gcol = "B", (92, 244, 168)
            elif c >= 3:
                grade, gcol = "C", (96, 228, 255)
            else:
                grade, gcol = "D", (214, 218, 232)
            pop_px = int(self._combo_pop * 4.0)
            fade_k = min(1.0, self._combo_timer / 0.45)
            crect = pygame.Rect(6 + pop_px, 56 - pop_px // 2, 74, 20)
            draw_panel(ui_surface, crect, bg=(14, 14, 24), border=gcol, accent_top=gcol, alpha=int(218 * fade_k))
            fonts.draw_text(ui_surface, grade, (crect.x + 8, crect.y + 2), color=gcol, size=11, bold=True)
            fonts.draw_text(ui_surface, f"×{c}", (crect.right - 7, crect.y + 4), color=PALETTE["text_light"], size=9, bold=True, right=True)
            tbar = scale_rect(pygame.Rect(crect.x + 6, crect.bottom - 4, crect.w - 12, 2))
            pygame.draw.rect(ui_surface, (36, 36, 48), tbar)
            tw_c = int(tbar.w * max(0.0, self._combo_timer / max(0.001, self._combo_max_timer)))
            if tw_c > 0:
                pygame.draw.rect(ui_surface, gcol, (tbar.x, tbar.y, tw_c, tbar.h))

        # Grand Ceremonial Level-Up Banner
        if self.levelup_timer > 0.0:
            elapsed = self.levelup_duration - self.levelup_timer
            fade_in = min(1.0, elapsed / 0.25)
            fade_out = min(1.0, self.levelup_timer / 0.55)
            alpha_k = fade_in * fade_out
            slide_y = int((1.0 - fade_in) * -16)

            self._lu_glow.set_alpha(int(34 * alpha_k))
            ui_surface.blit(self._lu_glow, (0, (52 + slide_y) * UI_SCALE))

            lw, lh = 310, 44
            lrect = pygame.Rect((VIRTUAL_WIDTH - lw) // 2, 60 + slide_y, lw, lh)
            draw_panel(
                ui_surface,
                lrect,
                bg=(20, 14, 28),
                border=PALETTE["panel_gold"],
                accent_top=self.levelup_accent,
                alpha=int(240 * alpha_k),
            )
            inner = scale_rect(lrect.inflate(-6, -6))
            pygame.draw.rect(ui_surface, (246, 208, 108), inner, 1)
            sweep_p = (elapsed * 0.85) % 1.4
            if sweep_p < 1.0:
                sx = inner.x + int(inner.w * sweep_p)
                pygame.draw.line(ui_surface, (255, 246, 198), (sx, inner.y + 2), (max(inner.x, sx - 18), inner.bottom - 2), 3)

            fonts.draw_text(
                ui_surface,
                self.levelup_title,
                (lrect.centerx, lrect.y + 13),
                color=(255, 234, 134),
                size=11,
                bold=True,
                center=True,
            )
            fonts.draw_text(
                ui_surface,
                self.levelup_details,
                (lrect.centerx, lrect.y + 30),
                color=(232, 248, 224),
                size=8,
                bold=True,
                center=True,
            )
            return

        # Subtle, brief Title / Bark slot with smooth ease-out slide-in & fade-out!
        next_y = 62
        if self.banner_timer > 0.0:
            el = max(0.0, self.banner_duration - self.banner_timer)
            fi = min(1.0, el / 0.18)
            fo = min(1.0, self.banner_timer / 0.30)
            ease = (1.0 - (1.0 - fi) ** 3) * fo
            slide = int((1.0 - (1.0 - fi) ** 3) * -8)
            bw = 216
            brect = pygame.Rect((VIRTUAL_WIDTH - bw) // 2, next_y + slide, bw, 18)
            draw_panel(ui_surface, brect, bg=(16, 14, 24), border=PALETTE["panel_gold"], alpha=int(216 * ease))
            fonts.draw_text(ui_surface, self.banner_text, brect.center, color=PALETTE["text_gold"], size=8, bold=True, center=True)
            next_y += 21
        elif self.bark_timer > 0.0:
            el = max(0.0, self.bark_duration - self.bark_timer)
            fi = min(1.0, el / 0.15)
            fo = min(1.0, self.bark_timer / 0.25)
            ease = (1.0 - (1.0 - fi) ** 3) * fo
            slide = int((1.0 - (1.0 - fi) ** 3) * -6)
            br = pygame.Rect(VIRTUAL_WIDTH // 2 - 120, next_y + slide, 240, 17)
            draw_panel(ui_surface, br, bg=(14, 16, 26), border=(84, 94, 118), alpha=int(214 * ease))
            fonts.draw_text(ui_surface, self.bark_text, br.center, color=(232, 236, 246), size=8, bold=True, center=True)
            next_y += 20

        if self.reward_timer > 0.0:
            el = max(0.0, self.reward_duration - self.reward_timer)
            fi = min(1.0, el / 0.18)
            fo = min(1.0, self.reward_timer / 0.30)
            ease = (1.0 - (1.0 - fi) ** 3) * fo
            slide = int((1.0 - (1.0 - fi) ** 3) * -7)
            rw = 236
            rrect = pygame.Rect((VIRTUAL_WIDTH - rw) // 2, next_y + slide, rw, 18)
            draw_panel(ui_surface, rrect, bg=(18, 30, 24), border=PALETTE["vic_green"], alpha=int(224 * ease))
            fonts.draw_text(ui_surface, self.reward_text, rrect.center, color=(208, 255, 196), size=8, bold=True, center=True)

        # Achievement / Mini-Camera Discovery Sliding Toast (top-right)
        if self.ach_timer > 0.0:
            el = self.ach_duration - self.ach_timer
            slide_in = min(1.0, el / 0.24)
            slide_out = min(1.0, self.ach_timer / 0.40)
            ease = slide_in * slide_out
            aw, ah = 196, 30
            ax = VIRTUAL_WIDTH - 6 - int(aw * ease)
            ay = 28
            arect = pygame.Rect(ax, ay, aw, ah)
            draw_panel(ui_surface, arect, bg=(16, 18, 30), border=self.ach_accent, accent_top=self.ach_accent, alpha=int(238 * ease))
            fonts.draw_text(ui_surface, self.ach_title, (arect.x + 8, arect.y + 5), color=self.ach_accent, size=8, bold=True)
            fonts.draw_text(ui_surface, self.ach_subtitle, (arect.x + 8, arect.y + 17), color=PALETTE["text_light"], size=7)
