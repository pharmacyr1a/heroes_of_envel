"""Universal 2-Player Co-op Manager for ALL existing (1..20) and future (21..50+) campaign levels!

Rules enforced automatically across every level:
1. Regular enemies spawn in 2x quantity (each newly spawned normal mob gets a cloned partner nearby).
2. Bosses become 2x stronger across ALL parameters (2x HP, 2x Shield, 2x attack & projectile damage).
3. Level continues as long as AT LEAST ONE player is alive — if one falls, the survivor can finish!
4. Clean right-side icon-driven HUD panel for Player 2 (zero clutter, zero boss-bar overlap).
"""

from __future__ import annotations

import copy
from dataclasses import is_dataclass, replace
from typing import Dict, List, Optional, Set

import pygame

from src.core.fonts import FontBank
from src.core.settings import PALETTE, UI_SCALE, VIRTUAL_WIDTH
from src.entities.abilities import (
    ArtShieldAbility,
    KiraCrossbowAbility,
    LenaGuitarAbility,
    PhilMagicAbility,
    VicWeakSpotAbility,
)
from src.entities.player import Player
from src.ui.hud import (
    _draw_slot_pill,
    _icon_bolt,
    _icon_clock,
    _icon_energy,
    _icon_fire,
    _icon_haste,
    _icon_hood,
    _icon_ice,
    _icon_shield,
    _icon_sword,
    _icon_visor,
    _icon_wing,
    _icon_wrench,
)
from src.ui.widgets import draw_panel, scale_rect

# Named boss classes that scale 2x in ALL stats instead of cloning!
# Any future class whose name ends with "Boss" is also auto-detected as a boss!
_EXPLICIT_BOSS_CLASS_NAMES = frozenset(
    {
        "ShadowLizard",
        "HecatoncheirBoss",
        "KarkinosBoss",
        "PiggyBankBoss",
        "VellEnemy",
        "CarnivorousTreeEnemy",
        "GlitchStalkerBoss",
        "MourgarthBoss",
        "MourgarthArmedBoss",
        "TvMonsterBoss",
        "ScorpionBoss",
        "TrashMonsterBoss",
        "MorgartRobotCrimson",
        "HecatoncheirFistBoss",
        "FinalMourgarthBoss",
    }
)


# Unique non-boss story characters that must NEVER be cloned or stat-multiplied in 2P Co-op!
_UNIQUE_STORY_ENEMY_NAMES = frozenset({"ChupacabraThiefEnemy"})


def is_boss_enemy(enemy) -> bool:
    """Returns True if `enemy` is a Boss (2x all stats in Co-op), False for regular mobs (2x count!)."""
    cname = type(enemy).__name__
    if cname in _EXPLICIT_BOSS_CLASS_NAMES or "Boss" in cname:
        return True
    return False


def _scale_boss_in_place(boss) -> None:
    """Doubles HP, Shield, and melee/special config stats of any Boss cleanly & idempotently."""
    if hasattr(boss, "max_hp") and boss.max_hp > 0:
        boss.max_hp = int(boss.max_hp * 2)
        boss.hp = int(boss.hp * 2)
    if hasattr(boss, "max_shield_hp") and getattr(boss, "max_shield_hp", 0) > 0:
        boss.max_shield_hp = int(boss.max_shield_hp * 2)
        boss.shield_hp = int(boss.shield_hp * 2)
    cfg = getattr(boss, "config", None)
    if cfg is not None and is_dataclass(cfg):
        try:
            updates = {}
            if hasattr(cfg, "max_hp"):
                updates["max_hp"] = int(cfg.max_hp * 2)
            if hasattr(cfg, "max_shield_hp"):
                updates["max_shield_hp"] = int(cfg.max_shield_hp * 2)
            if hasattr(cfg, "melee_damage"):
                updates["melee_damage"] = int(cfg.melee_damage * 2)
            if updates:
                boss.config = replace(cfg, **updates)
        except Exception:
            pass
    # Also double common boss special-attack damage attributes when present
    for attr in ("slam_damage", "whip_damage", "sit_damage", "beam_damage", "shockwave_damage", "arrow_damage", "fireball_damage", "melee_damage"):
        val = getattr(boss, attr, None)
        if isinstance(val, (int, float)) and val > 0:
            try:
                setattr(boss, attr, type(val)(val * 2))
            except Exception:
                pass


def _clone_regular_mob(mob, world_width: float):
    """Creates a clean sibling copy of a regular enemy offset slightly along X for 2x Co-op waves."""
    try:
        clone = copy.deepcopy(mob)
    except Exception:
        return None
    offset = 24.0 if (mob.x + mob.w + 32.0 < world_width) else -24.0
    clone.x = max(24.0, min(world_width - getattr(clone, "w", 20.0) - 24.0, mob.x + offset))
    if hasattr(clone, "pending_sfx") and isinstance(clone.pending_sfx, list):
        clone.pending_sfx = []
    if hasattr(clone, "fired_projectiles") and isinstance(clone.fired_projectiles, list):
        clone.fired_projectiles = []
    # Slightly stagger AI cooldowns so twin mobs feel natural instead of moving pixel-on-pixel!
    for cd_attr in ("attack_cd", "stinger_cd", "shoot_cd", "guard_cd", "fire_cd"):
        v = getattr(clone, cd_attr, None)
        if isinstance(v, (int, float)):
            try:
                setattr(clone, cd_attr, float(v) + 0.32)
            except Exception:
                pass
    return clone


class CoopManager:
    """Tracks enemy 2x scaling (2x normal mobs, 2x boss stats) and P2 visual state for any level."""

    def __init__(self) -> None:
        self.scaled_ids: Set[int] = set()
        self.boss_ids: Set[int] = set()
        self.p2_hp_trail: float = -1.0
        self.p2_hp_trail_hold: float = 0.0
        self.p2_swing_phase: int = 0
        self.p2_swing_reset: float = 0.0
        self.p2_lunge_vis: float = 0.0
        self.p2_sprint_dust_t: float = 0.0
        self.p2_sprint_ghost_t: float = 0.0
        self.p2_dj_pad_timer: float = 0.0
        self.p2_dj_pad_pos: Optional[tuple[float, float]] = None

    def sync_enemies(self, director, world_width: float) -> None:
        """Automatically scales any newly spawned boss (x2 stats) and duplicates any new regular mob (x2 count)!"""
        # 1. Special standalone boss pointer (e.g. CastleDirector.boss Hecatoncheir!)
        solo_boss = getattr(director, "boss", None)
        if solo_boss is not None and id(solo_boss) not in self.scaled_ids:
            self.scaled_ids.add(id(solo_boss))
            self.boss_ids.add(id(solo_boss))
            _scale_boss_in_place(solo_boss)

        # 2. All enemies inside director.enemies (works for ALL 20 current & future 21-50+ levels!)
        enemies: List = getattr(director, "enemies", [])
        if not enemies:
            return
        new_clones = []
        for enemy in list(enemies):
            eid = id(enemy)
            if eid in self.scaled_ids:
                continue
            self.scaled_ids.add(eid)
            if type(enemy).__name__ in _UNIQUE_STORY_ENEMY_NAMES or getattr(enemy, "is_illusion_clone", False):
                continue
            if is_boss_enemy(enemy):
                self.boss_ids.add(eid)
                _scale_boss_in_place(enemy)
            else:
                clone = _clone_regular_mob(enemy, world_width)
                if clone is not None:
                    self.scaled_ids.add(id(clone))
                    new_clones.append(clone)
        if new_clones:
            enemies.extend(new_clones)

    def scale_incoming_boss_damage(self, enemy, raw_damage: float | int) -> float | int:
        """Ensures attacks from scaled bosses deal 2x damage even if hardcoded inside update_ai()."""
        if enemy is None or id(enemy) not in self.boss_ids:
            return raw_damage
        # If the boss uses config.melee_damage (already doubled in _scale_boss_in_place), avoid double-multiplying!
        cfg = getattr(enemy, "config", None)
        if cfg is not None and raw_damage == getattr(cfg, "melee_damage", -1):
            return raw_damage
        return raw_damage * 2

    def update(self, dt: float) -> None:
        if self.p2_hp_trail_hold > 0.0:
            self.p2_hp_trail_hold = max(0.0, self.p2_hp_trail_hold - dt)
        if self.p2_swing_reset > 0.0:
            self.p2_swing_reset = max(0.0, self.p2_swing_reset - dt)
            if self.p2_swing_reset <= 0.0:
                self.p2_swing_phase = 0
        if abs(self.p2_lunge_vis) > 0.05:
            self.p2_lunge_vis *= max(0.0, 1.0 - dt * 18.0)
        else:
            self.p2_lunge_vis = 0.0
        if self.p2_dj_pad_timer > 0.0:
            self.p2_dj_pad_timer = max(0.0, self.p2_dj_pad_timer - dt)

    def render_p2_hud(self, ui_surface: pygame.Surface, fonts: FontBank, p2: Player) -> None:
        """Compact icon-driven HUD panel for Player 2 tucked neatly at top-right (zero clutter!)."""
        pw = 158
        px = VIRTUAL_WIDTH - pw - 6
        panel = pygame.Rect(px, 6, pw, 44)
        bdr = (255, 186, 72) if p2.alive else PALETTE["danger"]
        draw_panel(ui_surface, panel, bg=(12, 14, 22), border=bdr, accent_top=p2.config.accent_color, alpha=214)

        lbl = f"P2 {p2.config.name} • {p2.hero_level}"
        fonts.draw_text(ui_surface, lbl, (px + 6, 9), color=p2.config.accent_color, size=8, bold=True)
        if not p2.alive:
            fonts.draw_text(ui_surface, "НОКАУТ", (panel.right - 6, 9), color=PALETTE["danger"], size=7, bold=True, right=True)

        if self.p2_hp_trail < 0.0 or self.p2_hp_trail < p2.hp:
            self.p2_hp_trail = float(p2.hp)
        elif self.p2_hp_trail > p2.hp and self.p2_hp_trail_hold <= 0.0:
            self.p2_hp_trail = max(float(p2.hp), self.p2_hp_trail - max(0.6, p2.max_hp * 0.012))

        hp_r = scale_rect(pygame.Rect(px + 6, 21, pw - 48, 6))
        pygame.draw.rect(ui_surface, PALETTE["hp_red_dark"], hp_r)
        tw = int(hp_r.w * max(0.0, min(1.0, self.p2_hp_trail / max(1, p2.max_hp))))
        fw = int(hp_r.w * max(0.0, p2.hp / max(1, p2.max_hp)))
        if tw > fw:
            pygame.draw.rect(ui_surface, (255, 232, 176), (hp_r.x + fw, hp_r.y, tw - fw, hp_r.h))
        if fw > 0:
            pygame.draw.rect(ui_surface, PALETTE["hp_red"], (hp_r.x, hp_r.y, fw, hp_r.h))
        pygame.draw.rect(ui_surface, PALETTE["panel_border"], hp_r, 2)
        fonts.draw_text(ui_surface, f"{p2.hp}/{p2.max_hp}", (panel.right - 6, 19), color=PALETTE["text_light"], size=7, bold=True, right=True)

        ab = p2.ability
        y0, yc, ax = 31, 37, px + 6
        if isinstance(ab, ArtShieldAbility):
            _draw_slot_pill(ui_surface, ax, y0, 38, 12, selected=ab.active, accent=PALETTE["shield_art"])
            _icon_shield(ui_surface, ax + 7, yc, active=ab.active, dual=ab.dual_sides)
            fonts.draw_text(ui_surface, f"{int(ab.hp + 0.5) if ab.hp > 0 else 0}", (ax + 24, yc), color=PALETTE["text_light"], size=7, bold=True, center=True)
            if ab.blaster_unlocked:
                _draw_slot_pill(ui_surface, ax + 42, y0, 34, 12, selected=ab.blaster_mode, accent=PALETTE["fire_orange"])
                _icon_fire(ui_surface, ax + 50, yc)
                fonts.draw_text(ui_surface, f"{ab.blaster_ammo}", (ax + 65, yc), color=PALETTE["text_light"], size=7, bold=True, center=True)
        elif isinstance(ab, KiraCrossbowAbility):
            _draw_slot_pill(ui_surface, ax, y0, 60, 12, accent=PALETTE["kira_purple"])
            _icon_bolt(ui_surface, ax + 8, yc, PALETTE["kira_purple"])
            fonts.draw_text(ui_surface, f"{ab.left_ammo}+{ab.right_ammo}", (ax + 37, yc), color=PALETTE["text_light"], size=7, bold=True, center=True)
            if p2.kira_stealth_unlocked:
                _draw_slot_pill(ui_surface, ax + 64, y0, 22, 12, selected=p2.is_invisible, accent=(132, 242, 255))
                _icon_hood(ui_surface, ax + 75, yc, (132, 242, 255) if p2.is_invisible else (146, 122, 178), filled=p2.is_invisible)
        elif isinstance(ab, PhilMagicAbility):
            sx = ax
            slots = [("fireball", ab.fireball_ammo, ab.fireball_cd, PALETTE["fire_orange"], _icon_fire)]
            if ab.freezeball_unlocked:
                slots.append(("freezeball", ab.freezeball_ammo, ab.freezeball_cd, PALETTE["ice_blue"], _icon_ice))
            if ab.energyball_unlocked:
                slots.append(("energyball", ab.energyball_ammo, ab.energyball_cd, (92, 238, 255), _icon_energy))
            if ab.timeball_unlocked:
                slots.append(("timeball", ab.timeball_ammo, ab.timeball_cd, (252, 214, 78), _icon_clock))
            for key, ammo, cd, acol, fn in slots:
                _draw_slot_pill(ui_surface, sx, y0, 26, 12, selected=(ab.selected_spell == key), accent=acol, dim=(ammo <= 0))
                fn(ui_surface, sx + 7, yc)
                fonts.draw_text(ui_surface, f"{int(cd + 0.9)}" if cd > 0.05 else f"{ammo}", (sx + 18, yc), color=PALETTE["text_light"], size=7, bold=True, center=True)
                sx += 28
            if ab.haste_unlocked:
                _draw_slot_pill(ui_surface, sx, y0, 24, 12, selected=(ab.haste_timer > 0), accent=(255, 236, 112))
                _icon_haste(ui_surface, sx + 7, yc, active=(ab.haste_timer > 0))
                fonts.draw_text(ui_surface, f"{ab.haste_uses}", (sx + 17, yc), color=PALETTE["text_light"], size=7, bold=True, center=True)
        elif isinstance(ab, LenaGuitarAbility):
            _draw_slot_pill(ui_surface, ax, y0, 32, 12, accent=(252, 214, 78))
            _icon_clock(ui_surface, ax + 8, yc)
            fonts.draw_text(ui_surface, f"{ab.timeball_ammo}", (ax + 22, yc), color=PALETTE["text_light"], size=7, bold=True, center=True)
            _draw_slot_pill(ui_surface, ax + 36, y0, 22, 12, selected=p2.is_flying, accent=(82, 242, 198))
            _icon_wing(ui_surface, ax + 47, yc, active=p2.is_flying)
        elif isinstance(ab, VicWeakSpotAbility):
            _draw_slot_pill(ui_surface, ax, y0, 32, 12, accent=PALETTE["vic_green"])
            _icon_visor(ui_surface, ax + 8, yc)
            fonts.draw_text(ui_surface, "+5", (ax + 22, yc), color=PALETTE["vic_green"], size=7, bold=True, center=True)
            if ab.fireball_unlocked:
                _draw_slot_pill(ui_surface, ax + 36, y0, 32, 12, accent=PALETTE["fire_orange"])
                _icon_fire(ui_surface, ax + 44, yc)
                fonts.draw_text(ui_surface, f"{ab.fireball_ammo}", (ax + 57, yc), color=PALETTE["text_light"], size=7, bold=True, center=True)
            if p2.can_repair:
                _draw_slot_pill(ui_surface, ax + 72, y0, 20, 12, accent=(124, 244, 186))
                _icon_wrench(ui_surface, ax + 82, yc)
        elif p2.masha_can_fly:
            _draw_slot_pill(ui_surface, ax, y0, 24, 12, selected=p2.is_flying, accent=(82, 242, 198))
            _icon_wing(ui_surface, ax + 12, yc, active=p2.is_flying)
        else:
            _draw_slot_pill(ui_surface, ax, y0, 30, 12, accent=p2.config.accent_color)
            _icon_sword(ui_surface, ax + 8, yc)
            fonts.draw_text(ui_surface, f"{p2.melee_damage}", (ax + 20, yc), color=PALETTE["text_light"], size=7, bold=True, center=True)
