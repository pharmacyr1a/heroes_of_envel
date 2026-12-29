"""Combat Polish, Epic Boss Intro Title Cards, Surface Footsteps & Squad Tactics AI (v0.26.0).

Four focused systems designed to elevate feel & presentation without altering core balance:
  1. `BossIntroOverlay`: Hollow-Knight / Cuphead-style epic title banner with cinema letterbox bars,
     dramatic audio impact (`boss_intro.wav`), screen-shake & colored accent lines when a boss appears!
  2. `EnemySquadTactics`: Smart cooperative squad behaviors (flanking around the hero, shield-bearer
     covering ranged/unshielded allies, staggered attack windows so crowds feel readable & fair, and
     aerial pressure flushing balcony campers) with subtle visual tactical link arcs!
  3. `render_player_slash_arcs`: Crisp 3-stage melee combo slash arcs, midair crescent swings,
     and downward pogo-strike crescents tinted with each hero's signature accent color!
  4. `SurfaceFootstepAudio`: Rhythmic, low-volume spatial footsteps matched to 5 ground surfaces
     (`step_stone`, `step_snow`, `step_grass`, `step_water`, `step_metal`).
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Dict, List, Optional, Sequence, Set, Tuple

import pygame

from src.core.settings import PALETTE, UI_SCALE, VIRTUAL_HEIGHT, VIRTUAL_WIDTH
from src.data.heroes import HERO_MAP

RGB = Tuple[int, int, int]

# Catalog of all campaign bosses -> (Display Name, Subtitle, Accent Color)
BOSS_INTRO_CATALOG: Dict[str, Tuple[str, str, RGB]] = {
    "ShadowLizard": ("САЛАМАНДРА", "Оборотень из теней", (88, 242, 168)),
    "HecatoncheirBoss": ("ГЕКАТОНХЕЙР", "Сторукий гигант замка", (246, 118, 72)),
    "HecatoncheirFistBoss": ("ГЕКАТОНХЕЙР", "Сокрушитель двора • 500 HP", (255, 134, 68)),
    "KarkinosBoss": ("КАРКИНОС", "Каменный страж квартала", (242, 166, 78)),
    "PiggyBankBoss": ("КОПИЛКА-БОСС", "Золотой страж моста", (255, 214, 78)),
    "VellEnemy": ("ВЕЛЛ", "Охотница лесного племени", (255, 224, 96)),
    "GlitchStalkerBoss": ("ГЛИТЧ-СТАЛКЕР", "Аномалия Редактора уровней", (214, 78, 255)),
    "MourgarthBoss": ("МОРГАРТ", "Повелитель Энвелла", (98, 224, 255)),
    "MourgarthArmedBoss": ("ВООРУЖЁННЫЙ МОРГАРТ", "Похититель сил героев", (248, 78, 96)),
    "TVMonsterBoss": ("ТВ-МОНСТР", "Помехи Башни связи", (86, 244, 248)),
    "ScorpionBoss": ("БИРЮЗОВЫЙ СКОРПИОН", "Хранитель кристальных глубин", (68, 246, 228)),
    "TrashMonsterBoss": ("МУСОРОМОНСТР", "Стальной титан свалки", (255, 166, 68)),
    "MorgartRobotCrimson": ("АЛЫЙ СТРАЖ МОРГАРТА", "Элитный гвардеец ×3", (246, 68, 82)),
    "FinalMourgarthBoss": ("ФИНАЛЬНЫЙ МОРГАРТ", "Абсолютная форма • Ночной Петербург", (118, 226, 255)),
}


class BossIntroOverlay:
    """Plays an epic, non-blocking Hollow-Knight-style boss title card once per boss encounter."""

    DURATION = 2.05

    def __init__(self) -> None:
        self._shown_bosses: Set[str] = set()
        self.active = False
        self.timer = 0.0
        self.title = ""
        self.subtitle = ""
        self.accent: RGB = PALETTE["text_gold"]

    def check_and_trigger(
        self,
        enemies: Sequence,
        director,
        audio,
        camera,
    ) -> bool:
        """Detects newly arrived living bosses and triggers their dramatic intro card once."""
        candidates = list(enemies)
        for attr in ("boss", "hecatoncheir", "karkinos", "piggy", "mourgarth", "stalker", "scorpion", "tv_monster"):
            obj = getattr(director, attr, None)
            if obj is not None:
                candidates.append(obj)

        for obj in candidates:
            if not getattr(obj, "alive", True):
                continue
            cname = type(obj).__name__
            if cname in BOSS_INTRO_CATALOG and cname not in self._shown_bosses:
                self._shown_bosses.add(cname)
                self.title, self.subtitle, self.accent = BOSS_INTRO_CATALOG[cname]
                self.active = True
                self.timer = self.DURATION
                if audio is not None:
                    audio.play("boss_intro", 0.85)
                if camera is not None:
                    camera.add_shake(4.5, 0.28)
                return True
        return False

    def update(self, dt: float) -> None:
        if not self.active:
            return
        self.timer -= dt
        if self.timer <= 0.0:
            self.timer = 0.0
            self.active = False

    def render_ui(self, ui_surface: pygame.Surface, fonts) -> None:
        if not self.active:
            return
        elapsed = self.DURATION - self.timer
        # Smooth slide-in (0..0.28s), hold, smooth slide-out (1.65..2.05s)
        if elapsed < 0.28:
            t = elapsed / 0.28
            ease = 1.0 - (1.0 - t) ** 3
        elif self.timer < 0.40:
            t = max(0.0, self.timer / 0.40)
            ease = t * t
        else:
            ease = 1.0

        # Cinema top & bottom letterbox bars (gentle 14px height so HUD & combat stay readable!)
        bar_h = int(14 * ease * UI_SCALE)
        if bar_h > 0:
            bar = pygame.Surface((VIRTUAL_WIDTH * UI_SCALE, bar_h), pygame.SRCALPHA)
            bar.fill((6, 8, 16, int(198 * ease)))
            ui_surface.blit(bar, (0, 0))
            ui_surface.blit(bar, (0, VIRTUAL_HEIGHT * UI_SCALE - bar_h))

        # Dramatic floating boss plate in lower-third (cleanly below center combat sightlines!)
        plate_w = int(290 * ease)
        if plate_w < 24:
            return
        cy = VIRTUAL_HEIGHT - 54
        plate = pygame.Surface((plate_w * UI_SCALE, 38 * UI_SCALE), pygame.SRCALPHA)
        plate.fill((10, 12, 22, int(208 * ease)))
        px = (VIRTUAL_WIDTH - plate_w) // 2
        ui_surface.blit(plate, (px * UI_SCALE, (cy - 19) * UI_SCALE))

        # Accent horizontal ornament lines framing the boss title
        line_y1 = (cy - 19) * UI_SCALE
        line_y2 = (cy + 19) * UI_SCALE
        pygame.draw.line(ui_surface, self.accent, (px * UI_SCALE, line_y1), ((px + plate_w) * UI_SCALE, line_y1), max(2, UI_SCALE))
        pygame.draw.line(ui_surface, self.accent, (px * UI_SCALE, line_y2), ((px + plate_w) * UI_SCALE, line_y2), max(1, UI_SCALE))

        if ease > 0.42:
            fonts.draw_text(
                ui_surface,
                self.title,
                (VIRTUAL_WIDTH // 2, cy - 6),
                color=self.accent,
                size=12,
                bold=True,
                center=True,
            )
            fonts.draw_text(
                ui_surface,
                self.subtitle,
                (VIRTUAL_WIDTH // 2, cy + 9),
                color=PALETTE["text_light"],
                size=7,
                center=True,
            )


@dataclass
class TacticalLinkVFX:
    x1: float
    y1: float
    x2: float
    y2: float
    color: RGB
    life: float


class EnemySquadTactics:
    """Lightweight cooperative squad AI giving groups of enemies real team tactics WITHOUT ever
    cancelling their attacks, freezing shields, or launching enemies blindly into pits!

    - Aggressive Pinching: when 2+ grounded enemies crowd one side of the hero, one surges quickly
      along the ground (with a 2.4s cooldown) to pressure from close range instead of stalling.
    - Shield Cover Assist: when a shielded robot screens an ally behind it, the rear ally's ranged
      cooldown accelerates while the front shield robot keeps advancing and attacking normally.
    - Aerial Spread: flyers & bees fan out horizontally so they attack from multiple angles.
    """

    def __init__(self) -> None:
        self._tick = 0.0
        self._flank_cd = 0.0
        self.links: List[TacticalLinkVFX] = []

    def update(self, dt: float, enemies: Sequence, players: Sequence, world_width: float) -> None:
        # Decay visual tactical arcs
        self.links = [lk for lk in self.links if (lk.life - dt) > 0.0]
        for lk in self.links:
            lk.life -= dt
        if self._flank_cd > 0.0:
            self._flank_cd = max(0.0, self._flank_cd - dt)

        self._tick += dt
        if self._tick < 0.22:
            return
        self._tick = 0.0

        living_p = [p for p in players if getattr(p, "alive", False) and not getattr(p, "is_invisible", False)]
        if not living_p:
            return
        target = living_p[0]
        tx, ty = target.box.centerx, target.box.centery

        living_e = [e for e in enemies if getattr(e, "alive", False)]
        if len(living_e) < 2:
            return

        # 1. Ground Flanking & Shield-Cover Support (NEVER cancels active windup/strike or forces permanent guard!)
        ground_squad = [
            e for e in living_e
            if type(e).__name__ in ("MorgartRobot", "MorgartRobotPlus", "TrainingDummy", "RoboRat", "ZombieVeggie", "CentipedeEnemy")
        ]
        if len(ground_squad) >= 2:
            left_side = [e for e in ground_squad if e.box.centerx < tx]
            right_side = [e for e in ground_squad if e.box.centerx >= tx]
            crowded = left_side if len(left_side) >= 2 and len(right_side) == 0 else (right_side if len(right_side) >= 2 and len(left_side) == 0 else [])
            if crowded and self._flank_cd <= 0.0:
                flanker = crowded[-1]
                # Only surge along the ground when safely idle/chasing (never interrupt windup/attack or hop into pits!)
                if (
                    getattr(flanker, "on_ground", False)
                    and getattr(flanker, "state", "chase") not in ("windup", "strike", "attack")
                    and 28.0 < abs(flanker.box.centerx - tx) < 120.0
                ):
                    dir_to_p = 1.0 if flanker.box.centerx < tx else -1.0
                    flanker.vx = dir_to_p * max(abs(getattr(flanker, "vx", 0.0)), 128.0)
                    if hasattr(flanker, "attack_cooldown") and flanker.attack_cooldown > 0.15:
                        flanker.attack_cooldown = max(0.15, float(flanker.attack_cooldown) - 0.18)
                    self._flank_cd = 2.4
                    self.links.append(
                        TacticalLinkVFX(
                            crowded[0].box.centerx,
                            crowded[0].box.centery - 8,
                            flanker.box.centerx,
                            flanker.box.centery - 8,
                            (255, 206, 86),
                            0.38,
                        )
                    )

            # Shield-bearer covering an ally behind it: rear ally readies fire faster while front unit stays aggressive!
            shield_units = [e for e in ground_squad if getattr(e, "has_shield", False)]
            if shield_units and len(ground_squad) >= 2:
                sh = shield_units[0]
                for ally in ground_squad:
                    if ally is sh:
                        continue
                    dist = abs(ally.box.centerx - sh.box.centerx)
                    if 16.0 < dist < 96.0:
                        if (tx < sh.box.centerx < ally.box.centerx) or (ally.box.centerx < sh.box.centerx < tx):
                            if hasattr(ally, "fireball_cd") and ally.fireball_cd > 0.35:
                                ally.fireball_cd = max(0.35, ally.fireball_cd - 0.35)
                            self.links.append(
                                TacticalLinkVFX(
                                    sh.box.centerx,
                                    sh.box.centery - 6,
                                    ally.box.centerx,
                                    ally.box.centery - 6,
                                    (86, 236, 255),
                                    0.35,
                                )
                            )
                            break

        # 3. Aerial Pressure: spread flyers & bees cleanly around elevated heroes instead of stacking!
        flyers = [
            e for e in living_e
            if type(e).__name__ in ("FlyingMorgartRobot", "CyberBeeEnemy", "PossessedCitizenEnemy")
        ]
        if len(flyers) >= 2:
            for idx, fl in enumerate(flyers):
                for jdx in range(idx + 1, len(flyers)):
                    other = flyers[jdx]
                    dx = fl.x - other.x
                    dy = fl.y - other.y
                    if dx * dx + dy * dy < 28.0 * 28.0:
                        push = 24.0 if dx >= 0 else -24.0
                        fl.x = max(20.0, min(world_width - 36.0, fl.x + push * 0.25))
                        other.x = max(20.0, min(world_width - 36.0, other.x - push * 0.25))

    def render(self, surface: pygame.Surface, cx: int, cy: int) -> None:
        """Draws subtle golden/cyan tactical coordination arcs between cooperating enemies."""
        for lk in self.links:
            x1, y1 = int(lk.x1 - cx), int(lk.y1 - cy)
            x2, y2 = int(lk.x2 - cx), int(lk.y2 - cy)
            if max(x1, x2) < -20 or min(x1, x2) > VIRTUAL_WIDTH + 20:
                continue
            mid_x = (x1 + x2) // 2
            mid_y = min(y1, y2) - 10
            pygame.draw.lines(surface, lk.color, False, [(x1, y1), (mid_x, mid_y), (x2, y2)], 1)
            pygame.draw.circle(surface, lk.color, (mid_x, mid_y), 2)


def render_player_slash_arcs(surface: pygame.Surface, player, cx: int, cy: int) -> None:
    """Renders crisp, responsive visual combo arcs (3-hit chain, midair swing & downward pogo crescent)."""
    t = float(getattr(player, "last_strike_vfx_timer", 0.0))
    if t <= 0.0 or not getattr(player, "alive", False):
        return
    style = getattr(player, "last_strike_style", "")
    facing = int(getattr(player, "last_strike_facing", 1))
    hero_cfg = HERO_MAP.get(getattr(player, "hero_id", "art"))
    default_acc = hero_cfg.accent_color if hero_cfg is not None else (255, 224, 108)
    acc = getattr(player, "skin_accent_color", None) or default_acc
    white = (255, 250, 236)

    px = int(player.box.centerx - cx)
    py = int(player.box.centery - cy)
    alpha = max(60, min(235, int((t / 0.22) * 235)))

    arc_s = pygame.Surface((76, 66), pygame.SRCALPHA)
    ox, oy = 38, 33

    if style == "pogo_down":
        # Wide downward crescent underneath the hero's boots!
        rect = pygame.Rect(ox - 20, oy + 4, 40, 22)
        pygame.draw.arc(arc_s, (*acc, alpha), rect, math.pi * 1.08, math.pi * 1.92, 4)
        pygame.draw.arc(arc_s, (*white, alpha), rect.inflate(-4, -4), math.pi * 1.15, math.pi * 1.85, 2)
    elif style.endswith("_3"):
        # Combo Step 3 FINISHER: dramatic double sweeping arc + golden spark!
        r_out = pygame.Rect(ox - 6 if facing > 0 else ox - 32, oy - 22, 38, 44)
        a0, a1 = (-1.15, 1.15) if facing > 0 else (math.pi - 1.15, math.pi + 1.15)
        pygame.draw.arc(arc_s, (*acc, alpha), r_out, a0, a1, 5)
        pygame.draw.arc(arc_s, (*white, alpha), r_out.inflate(-6, -6), a0, a1, 3)
        pygame.draw.arc(arc_s, (255, 228, 108, alpha), r_out.inflate(4, 4), a0 + 0.15, a1 - 0.15, 2)
    elif style.endswith("_2"):
        # Combo Step 2: upward rising reverse slash!
        r_mid = pygame.Rect(ox - 4 if facing > 0 else ox - 28, oy - 18, 32, 36)
        a0, a1 = (-0.55, 1.25) if facing > 0 else (math.pi - 1.25, math.pi + 0.55)
        pygame.draw.arc(arc_s, (*acc, alpha), r_mid, a0, a1, 4)
        pygame.draw.arc(arc_s, (*white, alpha), r_mid.inflate(-5, -5), a0 + 0.1, a1 - 0.1, 2)
    else:
        # Combo Step 1 / Air 1: snappy forward slash arc!
        r_sm = pygame.Rect(ox - 2 if facing > 0 else ox - 26, oy - 14, 28, 28)
        a0, a1 = (-1.15, 0.55) if facing > 0 else (math.pi - 0.55, math.pi + 1.15)
        pygame.draw.arc(arc_s, (*acc, alpha), r_sm, a0, a1, 3)
        pygame.draw.arc(arc_s, (*white, alpha), r_sm.inflate(-4, -4), a0 + 0.1, a1 - 0.1, 2)

    surface.blit(arc_s, (px - ox, py - oy))


class SurfaceFootstepAudio:
    """Plays subtle, biome-matched surface footsteps when grounded heroes walk or sprint."""

    def __init__(self) -> None:
        self._accum: Dict[int, float] = {}
        self._prev_x: Dict[int, float] = {}

    @staticmethod
    def sfx_for_theme(eff_theme: str) -> str:
        if eff_theme in ("alpine",):
            return "step_snow"
        if eff_theme in ("farm", "forest", "village"):
            return "step_grass"
        if eff_theme in ("sewers", "petersburg", "final_spb", "ravine"):
            return "step_water"
        if eff_theme in ("tower", "editor", "mothership", "lair", "junk", "junk_night", "mine"):
            return "step_metal"
        return "step_stone"

    def update(self, eff_theme: str, players: Sequence, audio, listener_x: float) -> None:
        sfx = self.sfx_for_theme(eff_theme)
        for pl in players:
            if not getattr(pl, "alive", False):
                continue
            pid = id(pl)
            px = float(pl.x)
            prev = self._prev_x.get(pid, px)
            self._prev_x[pid] = px
            if not getattr(pl, "on_ground", False) or getattr(pl, "is_climbing", False):
                continue
            moved = abs(px - prev)
            if moved <= 0.05:
                continue
            stride = 26.0 if getattr(pl, "is_sprinting", False) else 32.0
            acc = self._accum.get(pid, 0.0) + moved
            if acc >= stride:
                acc = 0.0
                vol = 0.24 if getattr(pl, "is_sprinting", False) else 0.18
                audio.play_spatial(sfx, pl.box.centerx, listener_x, volume_scale=vol)
            self._accum[pid] = acc
