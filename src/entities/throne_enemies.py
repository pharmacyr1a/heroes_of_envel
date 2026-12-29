"""Level 13 (Throne room) Boss & Hazards:
- MourgarthBoss (500 HP): colossal 4-armed jester overlord dealing 50 HP per strike with ALL 4 arms!
  * Covers both horizontal reach, directly underneath him (zero blind spot), AND high reach up to 2nd floor!
  * Phase 2 (< 300 HP): Immortal floor CrawlingCables emerge and crawl along the floor!
  * Phase 3 (< 200 HP): 4 MorgartRobots join the fight simultaneously!
  * Supports Vic's weak-spot system (head / core +5 bonus damage).
- CrawlingCable (Immortal — NO HP!): ribbed dark-metal floor hose with 3-prong plug head.
  * Crawls along the 1st-floor ground hunting the player's legs.
  * Grabs the player's legs and immobilizes them (ZERO damage!) until released; immortal & not required to kill!
"""

from __future__ import annotations

import math
import random
from typing import Dict, List, Optional

from src.data.enemies import MOURGARTH_CFG
from src.entities.actor import Actor, Box
from src.entities.enemy import DamageResult
from src.entities.sewer_enemies import EnemyAttackHit


class MourgarthBoss(Actor):
    """500 HP 4-Armed Dark-Tech Jester Overlord reigning over Level 13 (Throne room)."""

    sprite_kind = "mourgarth"
    is_robot: bool = False

    def __init__(
        self,
        x: float,
        ground_y: float = 212.0,
        min_x: float = 56.0,
        max_x: Optional[float] = None,
        enable_guitar_wave: bool = False,
    ) -> None:
        self.config = MOURGARTH_CFG
        self.ground_y = float(ground_y)
        self.min_x = float(min_x)
        self.max_x = float(max_x) if max_x is not None else None
        self.w = 56.0
        self.h = 104.0
        super().__init__(x=x, y=self.ground_y - self.h, w=self.w, h=self.h, max_hp=self.config.max_hp)
        self.max_shield_hp = 0
        self.shield_hp = 0
        self.is_guarding = False
        self.facing = -1

        # States: intro | stalk | arm_windup | arm_strike | guitar_windup | guitar_release | dead
        self.state = "stalk"
        self.state_timer = 0.0
        self.attack_cd = 1.05
        self.strike_dealt = False
        self.attack_side = -1
        self.anim_time = 0.0
        self.anim_key = "idle"
        self.phase2_triggered = False  # < 300 HP -> immortal crawling floor cables!
        self.phase3_triggered = False  # < 200 HP -> 4 Morgart Robots!

        # Level 22 (The Ruins): random unavoidable Masha-guitar wave lifting hero & locking movement for 5.0s!
        self.enable_guitar_wave = bool(enable_guitar_wave)
        self._guitar_rng = random.Random(2209)
        self.guitar_cd = self._guitar_rng.uniform(6.0, 9.5) if self.enable_guitar_wave else 9999.0
        self.guitar_wave_fired = False
        self.guitar_wave_active = 0.0

        self.weak_spot_zone = "head"
        self.weak_spot_timer = 5.0
        self.pending_sfx: list[str] = []

    def hitboxes(self) -> Dict[str, Box]:
        return {
            "head": Box(self.x + 12.0, self.y + 4.0, self.w - 24.0, 26.0),
            "core": Box(self.x + 10.0, self.y + 30.0, self.w - 20.0, 34.0),
            "legs": Box(self.x + 10.0, self.y + 64.0, self.w - 20.0, self.h - 64.0),
        }

    def weak_spot_box(self) -> Box:
        return self.hitboxes().get(self.weak_spot_zone, self.hitboxes()["head"])

    def four_arm_hitbox(self, high_sweep: bool = False) -> Box:
        """Sweeping 4-arm hitbox dealing 50 HP.
        Covers front reach, directly underneath Mourgarth (no blind spot), AND high 2nd-floor catwalk reach!"""
        reach = float(self.config.attack_range)
        top_y = self.ground_y - (112.0 if high_sweep else 96.0)
        h = self.ground_y - top_y
        if self.attack_side < 0:
            return Box(self.x - reach + 10.0, top_y, reach + self.w - 10.0, h)
        return Box(self.x, top_y, reach + self.w - 10.0, h)

    def intersects_attack(self, hit_box: Box) -> bool:
        if not self.alive:
            return False
        return hit_box.intersects(self.box)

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

        is_weak = attacker_can_crit_weak_spot and hit_box.intersects(self.weak_spot_box())
        dmg = base_damage + 5 if is_weak else base_damage
        self.hp = max(0, self.hp - dmg)
        self.hit_flash_timer = 0.14
        self.hurt_timer = 0.08
        self.pending_sfx.append("crit" if is_weak else "hit")
        if is_weak and self.hp > 0:
            self.weak_spot_zone = "core" if self.weak_spot_zone == "head" else "head"

        killed = self.hp <= 0
        if killed:
            self.alive = False
            self.state = "dead"
            self.pending_sfx.append("boss_explode")
        return DamageResult(
            hp_damage=dmg,
            shield_damage=0,
            hit_zone=self.weak_spot_zone if is_weak else "body",
            was_weak_spot=is_weak,
            blocked_by_shield=False,
            shield_broke=False,
            killed=killed,
            melted_slow=melted,
        )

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
            self.state = "dead"
            return None

        eff_dt = dt * self.speed_scale()
        self.weak_spot_timer -= dt
        if self.weak_spot_timer <= 0.0:
            self.weak_spot_timer = 5.0
            self.weak_spot_zone = "core" if self.weak_spot_zone == "head" else "head"

        if self.attack_cd > 0.0:
            self.attack_cd = max(0.0, self.attack_cd - eff_dt)
        if self.enable_guitar_wave and self.guitar_cd > 0.0 and self.state == "stalk":
            self.guitar_cd = max(0.0, self.guitar_cd - eff_dt)
        if self.guitar_wave_active > 0.0:
            self.guitar_wave_active = max(0.0, self.guitar_wave_active - dt)

        self.y = self.ground_y - self.h
        dx = target_box.centerx - self.box.centerx
        dist = abs(dx)
        player_high = target_box.bottom < self.ground_y - 42.0
        hit: Optional[EnemyAttackHit] = None

        if self.state == "stalk":
            self.anim_key = "idle"
            if abs(dx) > 6.0:
                self.facing = 1 if dx > 0 else -1
            # Level 22: Randomly pull out Masha's emerald guitar and unleash an unavoidable levitation shockwave!
            if self.enable_guitar_wave and self.guitar_cd <= 0.0:
                self.state = "guitar_windup"
                self.state_timer = 0.72
                self.facing = 1 if dx >= 0 else -1
                self.pending_sfx.append("guitar_drain")
                return None
            # Stalk swiftly toward player; move even faster once below 300 HP!
            spd = self.config.move_speed * (1.16 if self.hp < 300 else 1.0)
            if dist > 48.0:
                step = (1 if dx > 0 else -1) * spd * self.speed_scale() * dt
                hi_x = self.max_x if self.max_x is not None else (world_width - self.w - 56.0)
                self.x = max(self.min_x, min(hi_x, self.x + step))

            if self.attack_cd <= 0.0 and dist <= self.config.attack_range + 16.0:
                self.state = "arm_windup"
                self.state_timer = self.config.attack_windup
                self.attack_side = 1 if dx >= 0 else -1
                self.facing = self.attack_side
                self.strike_dealt = False

        elif self.state == "guitar_windup":
            self.anim_key = "attack"
            self.state_timer -= eff_dt
            if self.state_timer <= 0.0:
                self.state = "guitar_release"
                self.state_timer = 0.55
                self.guitar_wave_fired = True
                self.guitar_wave_active = 0.90
                self.guitar_cd = 25.0
                self.pending_sfx.append("karkinos_roar")

        elif self.state == "guitar_release":
            self.anim_key = "attack"
            self.state_timer -= eff_dt
            if self.state_timer <= 0.0:
                self.state = "stalk"
                self.attack_cd = 1.25

        elif self.state == "arm_windup":
            self.anim_key = "attack"
            self.state_timer -= eff_dt
            if self.state_timer <= 0.0:
                self.state = "arm_strike"
                self.state_timer = 0.28
                self.strike_dealt = False
                self.pending_sfx.append("melee")

        elif self.state == "arm_strike":
            self.anim_key = "attack"
            if not self.strike_dealt:
                self.strike_dealt = True
                # Single powerful 4-arm sweep dealing 50 HP (no double 100 HP burst!)
                hit = EnemyAttackHit(
                    box=self.four_arm_hitbox(high_sweep=player_high),
                    damage=self.config.melee_damage,
                    attacker_x=self.box.centerx,
                )
            self.state_timer -= eff_dt
            if self.state_timer <= 0.0:
                self.state = "stalk"
                self.attack_cd = self.config.attack_cooldown  # 1.70s recovery pause!

        return hit


class CrawlingCable:
    """Immortal crawling metallic plug-pipe (NO HP, deals ZERO damage!).
    v0.13.3:
    - Slithers CHAOTICALLY & spread out across the Throne Room floor (anti-clump repulsion + roaming/flanking/lunges).
    - Once it grabs the hero's legs, it holds FOREVER until the player hits it 2 times (still immortal & 0 damage!)."""

    BREAK_HITS_REQUIRED = 2

    def __init__(
        self,
        anchor_x: float,
        ground_y: float = 212.0,
        speed: float = 84.0,
        phase: float = 0.0,
        zone_min: float = 40.0,
        zone_max: float = 1020.0,
    ) -> None:
        self.anchor_x = float(anchor_x)
        self.ground_y = float(ground_y)
        self.head_x = float(anchor_x)
        self.head_y = float(ground_y - 10.0)
        self.speed = float(speed)
        self.phase = float(phase)
        self.zone_min = float(zone_min)
        self.zone_max = float(zone_max)
        self.facing = 1 if anchor_x < 500 else -1
        self.active = True
        self.holding_player = False
        self.break_hits = 0
        self.hit_flash_timer = 0.0
        self.recoil_timer = 0.0
        self.wiggle = phase
        self._rng = random.Random(int(anchor_x * 13 + phase * 100) + 1303)
        self._mode = "roam"  # "roam" | "flank" | "lunge"
        self._mode_timer = self._rng.uniform(0.6, 1.5)
        self._target_x = self._rng.uniform(self.zone_min, self.zone_max)
        self._speed_mult = 1.0

    @property
    def snare_box(self) -> Box:
        return Box(self.head_x - 13.0, self.ground_y - 20.0, 26.0, 20.0)

    def register_break_hit(self, player) -> bool:
        """Called when the player hits a grabbing cable. Releases the hero ONLY on the 2nd hit (cable stays immortal!).
        Returns True if the player broke free on this hit."""
        if not self.active or not self.holding_player:
            return False
        self.break_hits += 1
        self.hit_flash_timer = 0.14
        if self.break_hits >= self.BREAK_HITS_REQUIRED:
            self.holding_player = False
            self.break_hits = 0
            self.recoil_timer = 2.0
            player.cable_snared_timer = 0.0
            player.cable_snare_immune_timer = 2.4
            return True
        return False

    def _pick_next_chaotic_goal(self, player_x: float, world_width: float) -> None:
        roll = self._rng.random()
        if roll < 0.42:
            # Roam chaotically to a random spot inside its own spread-out territory!
            self._mode = "roam"
            self._target_x = self._rng.uniform(self.zone_min, self.zone_max)
            self._speed_mult = self._rng.uniform(0.72, 1.18)
            self._mode_timer = self._rng.uniform(1.1, 2.2)
        elif roll < 0.74:
            # Flank wide to one side of the player instead of clumping directly on top of them!
            self._mode = "flank"
            flank_side = -1 if self._rng.random() < 0.5 else 1
            off = flank_side * self._rng.uniform(95.0, 185.0)
            self._target_x = max(36.0, min(world_width - 36.0, player_x + off))
            self._speed_mult = self._rng.uniform(0.85, 1.25)
            self._mode_timer = self._rng.uniform(1.0, 1.9)
        else:
            # Sudden unpredictable ambush lunge toward the player's boots!
            self._mode = "lunge"
            self._target_x = max(36.0, min(world_width - 36.0, player_x + self._rng.uniform(-22.0, 22.0)))
            self._speed_mult = self._rng.uniform(1.12, 1.42)
            self._mode_timer = self._rng.uniform(0.85, 1.45)

    def update(
        self,
        dt: float,
        player,
        world_width: float,
        sibling_cables: Optional[List["CrawlingCable"]] = None,
    ) -> bool:
        """Returns True on the exact frame this cable clamps onto the player's legs (0 damage, holds until 2 hits!)."""
        self.wiggle += dt * 5.6
        if self.hit_flash_timer > 0.0:
            self.hit_flash_timer = max(0.0, self.hit_flash_timer - dt)
        if not self.active:
            return False

        if self.holding_player:
            # v0.13.3: Holds FOREVER until the player breaks free with 2 hits (or dies)!
            if not player.alive or not player.is_cable_snared:
                self.holding_player = False
                self.break_hits = 0
                self.recoil_timer = 1.8
                return False
            player.cable_snared_timer = max(player.cable_snared_timer, 9999.0)
            self.head_x = player.box.centerx
            self.head_y = self.ground_y - 10.0
            return False

        if self.recoil_timer > 0.0:
            self.recoil_timer = max(0.0, self.recoil_timer - dt)
            # Recoil back toward its own home territory after releasing player
            home_x = 0.5 * (self.zone_min + self.zone_max)
            dx_a = home_x - self.head_x
            if abs(dx_a) > 12.0:
                self.head_x += (1 if dx_a > 0 else -1) * self.speed * 0.82 * dt
            self.head_y = self.ground_y - 10.0 + math.sin(self.wiggle) * 1.8
            return False

        # Chaotic roaming/flanking/lunging timer
        self._mode_timer -= dt
        if self._mode_timer <= 0.0 or abs(self._target_x - self.head_x) < 12.0:
            self._pick_next_chaotic_goal(player.box.centerx, world_width)

        target_x = self._target_x
        if self._mode == "lunge":
            target_x = max(36.0, min(world_width - 36.0, player.box.centerx))

        dx = target_x - self.head_x
        vx = 0.0
        if abs(dx) > 4.0:
            vx = (1 if dx > 0 else -1) * self.speed * self._speed_mult

        # Anti-clump repulsion so the 3 cables spread across the hall instead of bunching together!
        if sibling_cables:
            for other in sibling_cables:
                if other is self or not other.active or other.holding_player:
                    continue
                sep = self.head_x - other.head_x
                if abs(sep) < 150.0:
                    push_dir = 1.0 if sep >= 0.0 else -1.0
                    if abs(sep) < 1.0:
                        push_dir = 1.0 if self.anchor_x >= other.anchor_x else -1.0
                    vx += push_dir * self.speed * 1.15 * (1.0 - abs(sep) / 150.0)

        if abs(vx) > 2.0:
            self.facing = 1 if vx > 0 else -1
        self.head_x = max(24.0, min(world_width - 24.0, self.head_x + vx * dt))
        self.head_y = self.ground_y - 10.0 + math.sin(self.wiggle) * 2.2

        # Grab hero's legs if they are down near the 1st floor & not currently snared/immune!
        if (
            player.alive
            and not player.is_cable_snared
            and player.cable_snare_immune_timer <= 0.0
            and self.snare_box.intersects(player.box)
        ):
            # Infinite hold until broken by 2 melee hits!
            player.apply_cable_snare(9999.0)
            self.holding_player = True
            self.break_hits = 0
            return True
        return False
