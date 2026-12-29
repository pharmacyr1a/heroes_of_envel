"""Level 17 (The edge of the map) boss:
- TrashMonsterBoss (500 HP): slow giant mechanical scrap monster with twin shoulder spotlights,
  round cockpit head-cabin, wheel-legs charge (pushes & deals 25 HP to everyone in path!),
  left machine-gun fireball claw (25 HP per shot, exactly 25 fireballs per level, blocked by island covers!),
  and right magnetic scoop-claw (pulls Art's sword-blaster, Phil's staff, or Lena's guitar; Vic's gloves & goggles are immune!).
  On defeat it collapses into scrap pieces, leaving its round cockpit cabin for Chupacabra to emerge!
"""

from __future__ import annotations

import math
import random
from dataclasses import dataclass
from typing import List, Optional

from src.data.enemies import TRASH_MONSTER_CFG
from src.entities.actor import Actor, Box
from src.entities.enemy import DamageResult
from src.entities.sewer_enemies import EnemyAttackHit


@dataclass
class TrashFireball:
    """Machine-gun fireball fired from Trash Monster's left claw (25 HP, blocked by island covers!)."""

    x: float
    y: float
    vx: float
    vy: float = 0.0
    damage: int = 35
    w: float = 12.0
    h: float = 8.0
    alive: bool = True
    life: float = 2.6

    @property
    def box(self) -> Box:
        return Box(self.x, self.y, self.w, self.h)


class TrashMonsterBoss(Actor):
    """500 HP Junk Island Scrap Boss piloted by Chupacabra inside its round cockpit head!"""

    sprite_kind = "trash_monster"
    is_robot: bool = True  # Mechanical scrap monster (Phil Energyball deals x2!)
    BODY_W = 72.0
    BODY_H = 82.0

    def __init__(
        self,
        x: float,
        ground_y: float,
        plat_min_x: float = 152.0,
        plat_max_x: float = 1218.0,
    ) -> None:
        self.config = TRASH_MONSTER_CFG
        self.ground_y = float(ground_y)
        self.plat_min_x = float(plat_min_x)
        self.plat_max_x = float(plat_max_x)
        super().__init__(x=x, y=ground_y - self.BODY_H, w=self.BODY_W, h=self.BODY_H, max_hp=self.config.max_hp)
        self.max_shield_hp = 0
        self.shield_hp = 0
        self.is_guarding = False
        self.facing = -1

        # States: idle | melee_windup | melee_strike | charge_windup | wheel_charge |
        #         fire_windup | fire_burst | magnet_windup | magnet_pull | collapsing | collapsed
        self.state = "idle"
        self.state_timer = 0.0
        self.melee_cd = 1.4
        self.charge_cd = 5.0
        self.fire_cd = 2.4
        self.magnet_cd = 6.8

        # Left claw machine-gun: EXACTLY 25 fireballs for the entire level!
        self.max_fireballs = 25
        self.fireballs_left = 25
        self._burst_shots_left = 0
        self._burst_shot_cd = 0.0
        self.pending_fireballs: List[TrashFireball] = []

        # Wheel-charge state
        self.charge_dir = -1
        self.charge_hit_player = False

        # Right magnetic claw state (pulls hero's weapon for the rest of the fight; Vic immune!)
        self.magnet_triggered = False
        self.stolen_weapon_hero: str = ""  # "", "art", "phil", "lena"

        # Collapse & explosion animation upon reaching 0 HP
        self.death_timer = 0.0
        self.death_total = 2.1
        self._death_burst_cd = 0.0
        self.death_burst_events: List[tuple[float, float, bool]] = []
        self.anim_time = 0.0
        self.pending_sfx: List[str] = []
        self._rng = random.Random(1717)

    @property
    def anim_key(self) -> str:
        if self.state in ("charge_windup", "wheel_charge"):
            return "charge"
        if self.state in ("fire_windup", "fire_burst"):
            return "fire"
        if self.state in ("magnet_windup", "magnet_pull"):
            return "magnet"
        if self.state in ("melee_windup", "melee_strike"):
            return "melee"
        if abs(self.vx) > 4.0:
            return "walk"
        return "idle"

    def left_claw_muzzle(self) -> tuple[float, float]:
        return (self.box.centerx + self.facing * 44.0, self.box.bottom - 48.0)

    def right_claw_magnet_pos(self) -> tuple[float, float]:
        return (self.box.centerx + self.facing * 36.0, self.box.bottom - 38.0)

    def weak_spot_box(self) -> Box:
        """Glowing orange eyes / cockpit sphere at top-center of Trash Monster for Vic's Weak Spot!"""
        return Box(self.x + 14.0, self.y + 8.0, self.w - 28.0, 26.0)

    def take_hit(
        self,
        base_damage: int,
        hit_box: Box,
        attacker_can_crit_weak_spot: bool = False,
        attacker_x: Optional[float] = None,
        slow_factor: Optional[float] = None,
        slow_duration: float = 5.0,
        clears_slow: bool = False,
    ) -> DamageResult:
        if not self.alive or self.state in ("collapsing", "collapsed"):
            return DamageResult(0, 0, "body", False, False, False, False)
        melted = False
        if clears_slow and self.is_slowed:
            self.clear_slow()
            melted = True
        elif slow_factor is not None and slow_factor < 1.0 and slow_duration > 0.0:
            self.apply_slow(multiplier=slow_factor, duration=slow_duration)

        is_weak = attacker_can_crit_weak_spot and hit_box.intersects(self.weak_spot_box())
        dmg = base_damage + (5 if is_weak else 0)
        self.hp = max(0, self.hp - dmg)
        self.hit_flash_timer = 0.11
        self.hurt_timer = 0.06
        self.pending_sfx.append("hit")

        killed = self.hp <= 0
        if killed:
            self.alive = False
            self.state = "collapsing"
            self.death_timer = self.death_total
            self._death_burst_cd = 0.0
            self.vx = 0.0
            self.pending_sfx.append("trash_crash")
            self.pending_sfx.append("boss_explode")
        return DamageResult(dmg, 0, "weak_spot" if is_weak else "body", is_weak, False, False, killed, melted)

    def update_ai(
        self,
        dt: float,
        target_box: Box,
        solids: list[Box],
        platforms: list[Box],
        world_width: float,
    ) -> Optional[EnemyAttackHit]:
        self.update_status_timers(dt)
        self.anim_time += dt
        self.magnet_triggered = False
        self.death_burst_events.clear()

        if self.state == "collapsing":
            prev_t = self.death_timer
            self.death_timer = max(0.0, self.death_timer - dt)
            self._death_burst_cd -= dt
            if self._death_burst_cd <= 0.0 and self.death_timer > 0.2:
                self._death_burst_cd = 0.20
                bx = self.box.centerx + self._rng.uniform(-42.0, 42.0)
                by = self.box.bottom - self._rng.uniform(14.0, 76.0)
                self.death_burst_events.append((bx, by, False))
                self.pending_sfx.append("trash_crash")
            if prev_t > 0.16 >= self.death_timer:
                self.death_burst_events.append((self.box.centerx, self.box.centery, True))
                self.pending_sfx.append("boss_explode")
            if self.death_timer <= 0.0:
                self.state = "collapsed"
            return None

        if not self.alive:
            return None
        if self.is_time_frozen:
            return None

        eff_dt = dt * self.speed_scale()
        dx = target_box.centerx - self.box.centerx
        dist = abs(dx)
        if abs(dx) > 10.0 and self.state not in ("wheel_charge", "melee_strike", "fire_burst"):
            self.facing = 1 if dx > 0 else -1

        self.melee_cd = max(0.0, self.melee_cd - eff_dt)
        self.charge_cd = max(0.0, self.charge_cd - eff_dt)
        self.fire_cd = max(0.0, self.fire_cd - eff_dt)
        self.magnet_cd = max(0.0, self.magnet_cd - eff_dt)

        atk: Optional[EnemyAttackHit] = None

        if self.state == "melee_windup":
            self.vx = 0.0
            self.state_timer -= eff_dt
            if self.state_timer <= 0.0:
                self.state = "melee_strike"
                self.state_timer = 0.30
                self.pending_sfx.append("karkinos_slam")
                hx = self.box.right - 8.0 if self.facing >= 0 else self.box.left - 52.0
                atk = EnemyAttackHit(
                    box=Box(hx, self.y - 16.0, 60.0, self.h + 22.0),
                    damage=self.config.melee_damage,  # 25 HP
                    attacker_x=self.box.centerx,
                )
        elif self.state == "melee_strike":
            self.vx = 0.0
            self.state_timer -= eff_dt
            if self.state_timer <= 0.0:
                self.state = "idle"
                self.melee_cd = self.config.attack_cooldown
        elif self.state == "charge_windup":
            self.vx = 0.0
            self.state_timer -= eff_dt
            if self.state_timer <= 0.0:
                self.state = "wheel_charge"
                self.state_timer = 1.55
                self.charge_dir = self.facing
                self.charge_hit_player = False
                self.pending_sfx.append("wheel_rev")
        elif self.state == "wheel_charge":
            self.state_timer -= eff_dt
            self.vx = self.charge_dir * 188.0 * self.speed_scale()
            # Ram hitbox pushes back & deals 25 HP to anyone in its path!
            ram_box = Box(self.x - 6.0, self.y + 10.0, self.w + 12.0, self.h - 6.0)
            if not self.charge_hit_player and ram_box.intersects(target_box):
                self.charge_hit_player = True
                atk = EnemyAttackHit(
                    box=ram_box,
                    damage=self.config.melee_damage,
                    attacker_x=self.box.centerx,
                )
            hit_edge = (self.charge_dir < 0 and self.x <= self.plat_min_x + 6.0) or (
                self.charge_dir > 0 and self.x + self.w >= self.plat_max_x - 6.0
            )
            if self.state_timer <= 0.0 or hit_edge:
                self.vx = 0.0
                self.state = "idle"
                self.charge_cd = 6.2
                if hit_edge:
                    self.pending_sfx.append("trash_crash")
        elif self.state == "fire_windup":
            self.vx = 0.0
            self.state_timer -= eff_dt
            if self.state_timer <= 0.0:
                self.state = "fire_burst"
                self._burst_shots_left = min(self.fireballs_left, 4)
                self._burst_shot_cd = 0.0
        elif self.state == "fire_burst":
            self.vx = 0.0
            self._burst_shot_cd -= eff_dt
            if self._burst_shots_left > 0 and self._burst_shot_cd <= 0.0 and self.fireballs_left > 0:
                self._burst_shots_left -= 1
                self.fireballs_left -= 1
                self._burst_shot_cd = 0.19  # Machine-gun burst cadence!
                mx, my = self.left_claw_muzzle()
                # Slight aim variation at hero torso height so covers reliably block shots!
                aim_y = max(self.ground_y - 44.0, min(self.ground_y - 16.0, target_box.centery))
                dy = aim_y - my
                dist_f = max(40.0, abs(target_box.centerx - mx))
                spd = 235.0
                vy = max(-55.0, min(55.0, (dy / dist_f) * spd * 0.45))
                self.pending_fireballs.append(
                    TrashFireball(x=mx - 6.0, y=my - 4.0, vx=self.facing * spd, vy=vy, damage=self.config.melee_damage)
                )
                self.pending_sfx.append("trash_fire")
            if self._burst_shots_left <= 0 or self.fireballs_left <= 0:
                self.state = "idle"
                self.fire_cd = 4.0
        elif self.state == "magnet_windup":
            self.vx = 0.0
            self.state_timer -= eff_dt
            if self.state_timer <= 0.0:
                self.state = "magnet_pull"
                self.state_timer = 0.65
                self.magnet_triggered = True
                self.pending_sfx.append("magnet_pull")
        elif self.state == "magnet_pull":
            self.vx = 0.0
            self.state_timer -= eff_dt
            if self.state_timer <= 0.0:
                self.state = "idle"
                self.magnet_cd = 9.5
        else:
            # Slow heavy mechanical boss cadence!
            if dist <= self.config.attack_range and self.melee_cd <= 0.0:
                self.state = "melee_windup"
                self.state_timer = self.config.attack_windup
                self.vx = 0.0
            elif self.magnet_cd <= 0.0 and not self.stolen_weapon_hero and 70.0 <= dist <= 320.0:
                self.state = "magnet_windup"
                self.state_timer = 0.72
                self.vx = 0.0
                self.pending_sfx.append("tv_remote")
            elif self.fire_cd <= 0.0 and self.fireballs_left > 0 and 90.0 <= dist <= 440.0:
                self.state = "fire_windup"
                self.state_timer = 0.62
                self.vx = 0.0
                self.pending_sfx.append("wheel_rev")
            elif self.charge_cd <= 0.0 and 110.0 <= dist <= 460.0:
                self.state = "charge_windup"
                self.state_timer = 0.78
                self.vx = 0.0
                self.pending_sfx.append("wheel_rev")
            elif dist > 62.0:
                self.vx = self.facing * self.config.move_speed * self.speed_scale()
            else:
                self.vx = 0.0

        self.move_and_collide(dt, solids, platforms, world_width)
        if self.x < self.plat_min_x:
            self.x = self.plat_min_x
        elif self.x + self.w > self.plat_max_x:
            self.x = self.plat_max_x - self.w
        if self.y + self.h > self.ground_y:
            self.y = self.ground_y - self.h
            self.vy = 0.0
            self.on_ground = True
        return atk
