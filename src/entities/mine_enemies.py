"""Level 16 (Fuel mine) enemies & NPCs:
- ScorpionBoss (250 HP): Turquoise Crystal Scorpion — 25 HP claw/paw strikes, tail Turquoise Beam (25 HP + pulls the hero
  toward the scorpion & slows 50% for 2.5s), and spits 5 Centipedes (10x weaker: 25 HP / 2.5 dmg).
- CentipedeEnemy: small crawling minion (25 HP, 2.5 dmg).
- MinerActor: underground village residents (3 unique + typical variants).
"""

from __future__ import annotations

import math
import random
from dataclasses import dataclass
from typing import Dict, List, Optional

from src.data.enemies import CENTIPEDE_CFG, SCORPION_CFG
from src.entities.actor import Actor, Box
from src.entities.enemy import DamageResult
from src.entities.sewer_enemies import EnemyAttackHit


class CentipedeEnemy(Actor):
    """10x weaker minion spat out by the Scorpion (25 HP, 2.5 damage)."""

    sprite_kind = "centipede"
    is_robot: bool = False

    def __init__(self, x: float, y: float, plat_min_x: float = 128.0, plat_max_x: float = 872.0) -> None:
        self.config = CENTIPEDE_CFG
        super().__init__(x=x, y=y, w=30.0, h=12.0, max_hp=self.config.max_hp)
        self.plat_min_x = float(plat_min_x)
        self.plat_max_x = float(plat_max_x)
        self.facing = -1
        self.max_shield_hp = 0
        self.shield_hp = 0
        self.is_guarding = False
        self.state = "chase"
        self.state_timer = 0.0
        self.attack_cd = 0.6
        self.strike_dealt = False
        self.death_timer = 0.0
        self.death_total = 1.95
        self._death_burst_cd = 0.0
        self.death_burst_events: list[tuple[float, float, bool]] = []
        self.anim_time = 0.0
        self.pending_sfx: list[str] = []

    @property
    def anim_key(self) -> str:
        return "walk"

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
        if not self.alive:
            return DamageResult(0, 0, "body", False, False, False, False)
        melted = False
        if clears_slow and self.is_slowed:
            self.clear_slow()
            melted = True
        elif slow_factor is not None and slow_factor < 1.0 and slow_duration > 0.0:
            self.apply_slow(multiplier=slow_factor, duration=slow_duration)
        self.hp = max(0, self.hp - base_damage)
        self.hit_flash_timer = 0.12
        self.hurt_timer = 0.10
        self.pending_sfx.append("hit")
        killed = self.hp <= 0
        if killed:
            self.alive = False
            self.death_timer = 0.34
            self.vx = 0.0
        return DamageResult(base_damage, 0, "body", False, False, False, killed, melted)

    def force_die(self) -> None:
        if self.alive:
            self.hp = 0
            self.alive = False
            self.death_timer = 0.34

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
        if not self.alive:
            self.death_timer = max(0.0, self.death_timer - dt)
            self.vx = 0.0
            self.move_and_collide(dt, solids, platforms, world_width)
            return None
        if self.is_time_frozen:
            return None

        eff_dt = dt * self.speed_scale()
        if self.attack_cd > 0.0:
            self.attack_cd = max(0.0, self.attack_cd - eff_dt)

        dx = target_box.centerx - self.box.centerx
        dist = abs(dx)
        if self.state == "chase" and abs(dx) > 4.0:
            self.facing = 1 if dx > 0 else -1

        atk: Optional[EnemyAttackHit] = None
        if self.state == "windup":
            self.vx = 0.0
            self.state_timer -= eff_dt
            if self.state_timer <= 0.0:
                self.state = "strike"
                self.state_timer = 0.18
                self.strike_dealt = False
        elif self.state == "strike":
            self.vx = 0.0
            if not self.strike_dealt:
                self.strike_dealt = True
                hx = self.x + self.w * 0.4 if self.facing >= 0 else self.x - 14.0
                # Tall strike band so jumping in place can't dodge it!
                atk = EnemyAttackHit(
                    box=Box(hx, self.y - 26.0, 14.0 + self.w * 0.6, self.h + 28.0),
                    damage=self.config.melee_damage,
                    attacker_x=self.box.centerx,
                )
            self.state_timer -= eff_dt
            if self.state_timer <= 0.0:
                self.state = "chase"
                self.attack_cd = self.config.attack_cooldown
        else:
            if dist <= self.config.attack_range + 14.0 and abs(target_box.centery - self.box.centery) < 60.0 and self.attack_cd <= 0.0:
                self.state = "windup"
                self.state_timer = self.config.attack_windup
                self.vx = 0.0
            else:
                self.vx = self.facing * self.config.move_speed * self.speed_scale() if dist > 10.0 else 0.0
        self.move_and_collide(dt, solids, platforms, world_width)
        # Keep centipedes cleanly on the suspended cavern mine platform!
        if self.x < self.plat_min_x:
            self.x = self.plat_min_x
            self.facing = 1
        elif self.x + self.w > self.plat_max_x:
            self.x = self.plat_max_x - self.w
            self.facing = -1
        return atk


class ScorpionBoss(Actor):
    """250 HP Turquoise Crystal Scorpion: emerges from the crystal cluster, then claws / beams / spits centipedes!"""

    sprite_kind = "scorpion"
    is_robot: bool = False
    BODY_W = 72.0
    BODY_H = 42.0

    def __init__(
        self,
        x: float,
        ground_y: float,
        plat_min_x: float = 130.0,
        plat_max_x: float = 868.0,
    ) -> None:
        self.config = SCORPION_CFG
        self.ground_y = float(ground_y)
        self.plat_min_x = float(plat_min_x)
        self.plat_max_x = float(plat_max_x)
        super().__init__(x=x, y=ground_y - self.BODY_H, w=self.BODY_W, h=self.BODY_H, max_hp=self.config.max_hp)
        self.max_shield_hp = 0
        self.shield_hp = 0
        self.is_guarding = False
        self.facing = -1
        self.state = "emerge"  # emerge | idle | paw_windup | paw_strike | beam_windup | beam_fire | spit | dying
        self.state_timer = 1.15
        self.emerge_total = 1.15
        self.paw_cd = 0.65
        self.beam_cd = 2.0
        self.spit_cd = 4.2
        self.minions_alive = 0
        self.pending_spawns: List[CentipedeEnemy] = []
        self.spit_spawned = 0
        self.beam_origin = (0.0, 0.0)
        self.beam_target = (0.0, 0.0)
        self.beam_locked = False
        self.beam_connected = False
        self.beam_checked = False
        self.death_timer = 0.0
        self.death_total = 1.95
        self._death_burst_cd = 0.0
        self.death_burst_events: list[tuple[float, float, bool]] = []
        self.anim_time = 0.0
        self.pending_sfx: list[str] = []
        self._rng = random.Random(1616)

    @property
    def anim_key(self) -> str:
        if self.state in ("paw_windup", "paw_strike"):
            return "attack"
        if self.state in ("beam_windup", "beam_fire"):
            return "beam"
        if self.state == "spit":
            return "spit"
        return "idle"

    @property
    def emerge_fraction(self) -> float:
        """1.0 = fully hidden inside crystals, 0.0 = fully emerged."""
        if self.state != "emerge":
            return 0.0
        return max(0.0, min(1.0, self.state_timer / self.emerge_total))

    def mouth_pos(self) -> tuple[float, float]:
        return (self.box.centerx + self.facing * 52.0, self.box.bottom - 38.0)

    def _tail_origin(self) -> tuple[float, float]:
        return (self.box.centerx, self.box.bottom - 75.0)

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
        if not self.alive or self.state in ("emerge", "dying"):
            return DamageResult(0, 0, "body", False, False, False, False)
        melted = False
        if clears_slow and self.is_slowed:
            self.clear_slow()
            melted = True
        elif slow_factor is not None and slow_factor < 1.0 and slow_duration > 0.0:
            self.apply_slow(multiplier=slow_factor, duration=slow_duration)
        self.hp = max(0, self.hp - base_damage)
        self.hit_flash_timer = 0.12
        self.hurt_timer = 0.08
        self.pending_sfx.append("hit")
        killed = self.hp <= 0
        if killed:
            self.alive = False
            self.state = "dying"
            self.death_timer = self.death_total
            self._death_burst_cd = 0.0
            self.pending_sfx.append("boss_explode")
        return DamageResult(base_damage, 0, "body", False, False, False, killed, melted)

    def _beam_hits(self, target_box: Box) -> bool:
        ox, oy = self.beam_origin
        tx, ty = self.beam_target
        dx, dy = tx - ox, ty - oy
        length = max(1.0, math.hypot(dx, dy))
        ux, uy = dx / length, dy / length
        l, r_, t, b = target_box.left - 3.0, target_box.right + 3.0, target_box.top - 3.0, target_box.bottom + 3.0
        steps = int(340.0 / 6.0)
        for i in range(steps):
            px = ox + ux * i * 6.0
            py = oy + uy * i * 6.0
            if l <= px <= r_ and t <= py <= b:
                return True
        return False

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
        self.beam_connected = False
        self.death_burst_events.clear()
        if self.state == "dying":
            prev_t = self.death_timer
            self.death_timer = max(0.0, self.death_timer - dt)
            self._death_burst_cd -= dt
            if self._death_burst_cd <= 0.0 and self.death_timer > 0.15:
                self._death_burst_cd = 0.19
                bx = self.box.centerx + self._rng.uniform(-34.0, 34.0)
                by = self.box.bottom - self._rng.uniform(12.0, 52.0)
                self.death_burst_events.append((bx, by, False))
                self.pending_sfx.append("pickaxe_clink")
            if prev_t > 0.18 >= self.death_timer:
                # Grand final crystal shatter nova!
                self.death_burst_events.append((self.box.centerx, self.box.centery - 6.0, True))
                self.pending_sfx.append("crystal_chime")
                self.pending_sfx.append("boss_explode")
            return None
        if not self.alive:
            return None
        if self.is_time_frozen:
            return None
        eff_dt = dt * self.speed_scale()

        dx = target_box.centerx - self.box.centerx
        dist = abs(dx)
        facing_locked = self.state in ("paw_strike", "beam_fire")
        if abs(dx) > 8.0 and not facing_locked:
            self.facing = 1 if dx > 0 else -1

        if self.state == "emerge":
            self.state_timer -= dt
            if self.state_timer <= 0.0:
                self.state = "idle"
                self.pending_sfx.append("karkinos_roar")
            return None

        self.paw_cd = max(0.0, self.paw_cd - eff_dt)
        self.beam_cd = max(0.0, self.beam_cd - eff_dt)
        self.spit_cd = max(0.0, self.spit_cd - eff_dt)

        atk: Optional[EnemyAttackHit] = None
        if self.state == "paw_windup":
            self.vx = 0.0
            self.state_timer -= eff_dt
            if self.state_timer <= 0.0:
                self.state = "paw_strike"
                self.state_timer = 0.24
                self.pending_sfx.append("karkinos_slam")
                hx = self.box.right - 10.0 if self.facing >= 0 else self.box.left - 58.0
                # Wide & tall claw cleave covering both ground and jump height!
                atk = EnemyAttackHit(
                    box=Box(hx, self.y - 34.0, 68.0, self.h + 40.0),
                    damage=self.config.melee_damage,  # 35 HP
                    attacker_x=self.box.centerx,
                )
        elif self.state == "paw_strike":
            self.vx = 0.0
            self.state_timer -= eff_dt
            if self.state_timer <= 0.0:
                self.state = "idle"
                self.paw_cd = self.config.attack_cooldown
        elif self.state == "beam_windup":
            self.vx = 0.0
            self.state_timer -= eff_dt
            self.beam_origin = self._tail_origin()
            if self.state_timer > 0.16:
                # Tracks hero cleanly until final 0.16s lock!
                self.beam_target = (target_box.centerx, target_box.centery)
            else:
                self.beam_locked = True
            if self.state_timer <= 0.0:
                self.state = "beam_fire"
                self.state_timer = 0.44
                self.beam_checked = False
                self.pending_sfx.append("scorpion_beam")
        elif self.state == "beam_fire":
            self.vx = 0.0
            self.state_timer -= eff_dt
            # Check beam collision every active frame until it lands once!
            if not self.beam_checked and self._beam_hits(target_box):
                self.beam_checked = True
                self.beam_connected = True
                atk = EnemyAttackHit(
                    box=Box(target_box.x, target_box.y, target_box.w, target_box.h),
                    damage=self.config.melee_damage,  # 35 HP + pull + 2.5s slow!
                    attacker_x=self.box.centerx,
                    hit_side_override="top",
                )
            if self.state_timer <= 0.0:
                self.state = "idle"
                self.beam_cd = 4.2
        elif self.state == "spit":
            self.vx = 0.0
            self.state_timer -= eff_dt
            total = 1.10
            elapsed = total - self.state_timer
            want = int(max(0.0, (elapsed - 0.24) / 0.13)) + 1 if elapsed >= 0.24 else 0
            while self.spit_spawned < min(5, want):
                mx, my = self.mouth_pos()
                c = CentipedeEnemy(mx - 15.0, my, plat_min_x=self.plat_min_x, plat_max_x=self.plat_max_x)
                c.facing = self.facing
                c.vy = -70.0
                c.vx = self.facing * 98.0
                self.pending_spawns.append(c)
                self.spit_spawned += 1
                self.pending_sfx.append("scorpion_spit")
            if self.state_timer <= 0.0:
                self.state = "idle"
                self.spit_cd = 8.5
        else:
            # Aggressive boss AI: close distance quickly, cleave with paws, snipe with beam, spit centipedes!
            if dist <= self.config.attack_range and self.paw_cd <= 0.0:
                self.state = "paw_windup"
                self.state_timer = self.config.attack_windup
                self.vx = 0.0
            elif self.beam_cd <= 0.0 and 62.0 <= dist <= 380.0:
                self.state = "beam_windup"
                self.state_timer = 0.65
                self.beam_locked = False
                self.beam_origin = self._tail_origin()
                self.beam_target = (target_box.centerx, target_box.centery)
                self.vx = 0.0
                self.pending_sfx.append("tv_remote")
            elif self.spit_cd <= 0.0 and self.minions_alive <= 2:
                self.state = "spit"
                self.state_timer = 1.10
                self.spit_spawned = 0
                self.vx = 0.0
            elif dist > 52.0:
                self.vx = self.facing * self.config.move_speed * self.speed_scale()
            else:
                self.vx = 0.0
        self.move_and_collide(dt, solids, platforms, world_width)
        # Keep Scorpion firmly grounded on the suspended cavern platform (never falls off!)
        if self.x < self.plat_min_x:
            self.x = self.plat_min_x
        elif self.x + self.w > self.plat_max_x:
            self.x = self.plat_max_x - self.w
        if self.y + self.h > self.ground_y:
            self.y = self.ground_y - self.h
            self.vy = 0.0
            self.on_ground = True
        return atk


@dataclass
class MinerActor:
    """Underground village resident (kind: mira | brom | zik | elder | typical) with lively daily routines."""

    kind: str
    name: str
    x: float
    home_x: float
    mine_x: float = 2050.0
    y_offset: float = 0.0
    facing: int = -1
    state: str = "idle"  # idle | walk | mine | hidden
    carrying: bool = False
    phase: float = 0.0
    goes_to_mine: bool = True
    # Living village ambient behavior
    patrol_min: float = 0.0
    patrol_max: float = 0.0
    idle_role: str = "patrol"  # patrol | haul | tinker | chat
    act_timer: float = 1.2
    walk_speed: float = 30.0

    def __post_init__(self) -> None:
        if self.patrol_min == 0.0 and self.patrol_max == 0.0:
            self.patrol_min = self.home_x - 75.0
            self.patrol_max = self.home_x + 75.0

    @property
    def visible(self) -> bool:
        return self.state != "hidden"


class ChupacabraThiefEnemy(Actor):
    """Level 21 (4K Filhdor — Kira only!) ultra-nimble 25 HP Chupacabra holding kidnapped Creep!
    - Extremely fast & agile: sprints away from Kira, performs agile dodges and high acrobatic vaults
      right over Kira's head when cornered or approached closely!
    - CANNOT attack or deal damage to Kira (0 melee/contact damage, always returns None from update_ai).
    - Upon reaching 0 HP: surrenders Creep back to Kira and flees off-screen!
    """

    sprite_kind = "chupacabra"
    is_robot: bool = False
    BODY_W = 24.0
    BODY_H = 34.0

    def __init__(
        self,
        x: float,
        ground_y: float,
        min_x: float = 220.0,
        max_x: float = 1520.0,
    ) -> None:
        self.ground_y = float(ground_y)
        self.min_x = float(min_x)
        self.max_x = float(max_x)
        super().__init__(x=x, y=ground_y - self.BODY_H, w=self.BODY_W, h=self.BODY_H, max_hp=25)
        self.max_shield_hp = 0
        self.shield_hp = 0
        self.is_guarding = False
        self.facing = -1
        # States: taunt | evade | flee | gone
        self.state = "taunt"
        self.has_creep = True
        self.run_speed = 242.0
        self.vault_cd = 0.0
        self.hop_cd = 0.45
        self.evade_boost = 0.0
        self.zig_timer = 0.0
        self.zig_dir = 1
        self.hit_flash_timer = 0.0
        self.hurt_timer = 0.0
        self.hop_phase = 0.0
        self.pending_sfx: List[str] = []

    @property
    def visible(self) -> bool:
        return self.state != "gone"

    @property
    def anim_key(self) -> str:
        if self.state in ("evade", "flee"):
            return "run"
        return "taunt"

    def take_hit(
        self,
        base_damage: int,
        hit_box: Box,
        attacker_can_crit_weak_spot: bool = False,
        attacker_x: float | None = None,
        slow_factor: float | None = None,
        slow_duration: float = 0.0,
        clears_slow: bool = False,
    ) -> DamageResult:
        if not self.alive or self.state != "evade":
            return DamageResult(0, 0, "body", False, False, False, False)
        dmg = max(1, int(base_damage))
        self.hp = max(0, self.hp - dmg)
        self.hit_flash_timer = 0.14
        self.hurt_timer = 0.12
        self.evade_boost = 0.42
        # React with a panicked juke away from the hit!
        if attacker_x is not None:
            away = 1 if self.box.centerx >= attacker_x else -1
            self.facing = away
            self.vx = away * (self.run_speed + 75.0)
            if self.on_ground:
                self.vy = -195.0
                self.on_ground = False
        melted = False
        if clears_slow and self.slow_timer > 0.0:
            self.clear_slow()
            melted = True
        elif slow_factor is not None and slow_duration > 0.0:
            self.apply_slow(slow_factor, slow_duration)
        killed = self.hp <= 0
        if killed:
            self.alive = False
            self.has_creep = False
            self.state = "flee"
            self.facing = 1
            self.vx = 0.0
            self.vy = -140.0
            self.pending_sfx.append("chupa_steal")
        else:
            self.pending_sfx.append("hit")
        return DamageResult(dmg, 0, "body", False, False, False, killed, melted)

    def update_ai(
        self,
        dt: float,
        target_box: Box,
        solids: List[Box],
        platforms: List[Box],
        world_width: float,
    ) -> Optional[EnemyAttackHit]:
        """Ultra-agile evasion AI: dashes, hops, and vaults over Kira — NEVER attacks or deals damage!"""
        self.update_status_timers(dt)
        if self.hit_flash_timer > 0.0:
            self.hit_flash_timer = max(0.0, self.hit_flash_timer - dt)
        if self.hurt_timer > 0.0:
            self.hurt_timer = max(0.0, self.hurt_timer - dt)
        if self.evade_boost > 0.0:
            self.evade_boost = max(0.0, self.evade_boost - dt)
        if self.vault_cd > 0.0:
            self.vault_cd = max(0.0, self.vault_cd - dt)
        if self.hop_cd > 0.0:
            self.hop_cd = max(0.0, self.hop_cd - dt)
        self.hop_phase += dt * 11.0

        if not self.alive or self.state != "evade":
            return None

        if self.is_time_frozen:
            self.vx = 0.0
            return None

        spd = (self.run_speed + (84.0 if self.evade_boost > 0.0 else 0.0)) * self.speed_scale()
        dx = self.box.centerx - target_box.centerx
        dist = abs(dx)
        away_dir = 1 if dx >= 0.0 else -1

        near_left_wall = self.x <= self.min_x + 76.0
        near_right_wall = self.x + self.w >= self.max_x - 76.0
        cornered = (away_dir < 0 and near_left_wall) or (away_dir > 0 and near_right_wall)

        if self.on_ground:
            if (cornered or dist < 86.0) and self.vault_cd <= 0.0:
                # High acrobatic vault straight over Kira's head into open plaza space!
                vault_dir = -away_dir if cornered else (-away_dir if dist < 56.0 else away_dir)
                self.facing = vault_dir
                self.vx = vault_dir * (spd * 1.18)
                self.vy = -318.0
                self.on_ground = False
                self.vault_cd = 0.78
                self.pending_sfx.append("jump")
            else:
                # Sprint wildly away from Kira with playful agile hops!
                if dist < 290.0:
                    self.facing = away_dir
                    self.vx = away_dir * spd
                else:
                    # Keep dancing agilely around the plaza even at mid-long range so bolts aren't trivial!
                    self.zig_timer -= dt
                    if self.zig_timer <= 0.0:
                        self.zig_timer = 0.42
                        self.zig_dir = -self.zig_dir
                    self.facing = self.zig_dir
                    self.vx = self.zig_dir * (spd * 0.78)
                if self.hop_cd <= 0.0:
                    self.vy = -172.0
                    self.on_ground = False
                    self.hop_cd = 0.52

        self.move_and_collide(dt, solids, platforms, world_width)
        if self.x < self.min_x:
            self.x = self.min_x
            if self.vx < 0:
                self.vx = abs(self.vx)
                self.facing = 1
        elif self.x + self.w > self.max_x:
            self.x = self.max_x - self.w
            if self.vx > 0:
                self.vx = -abs(self.vx)
                self.facing = -1
        if self.y + self.h > self.ground_y:
            self.y = self.ground_y - self.h
            self.vy = 0.0
            self.on_ground = True
        return None  # Chupacabra CANNOT attack or hurt Kira!

    def update_flee(self, dt: float) -> None:
        """Runs frantically off the right side of the village after surrendering Creep."""
        if self.state != "flee":
            return
        self.facing = 1
        self.x += 335.0 * dt
        self.hop_phase += dt * 16.0
        if self.y + self.h < self.ground_y or self.vy < 0.0:
            self.vy += 880.0 * dt
            self.y += self.vy * dt
            if self.y + self.h >= self.ground_y:
                self.y = self.ground_y - self.h
                self.vy = -120.0
        if self.x > self.max_x + 420.0:
            self.state = "gone"
