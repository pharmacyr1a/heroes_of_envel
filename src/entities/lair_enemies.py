"""Level 14 (Moukgarth's lair) Bosses & Empowered Enemies:
- MourgarthArmedBoss (500 HP): Revived 4-armed Mourgarth wielding ALL 4 heroes' weapons:
  1. Kira's Mini-Crossbow: infinite ammo, low delay, straight flight, 10 HP per bolt!
  2. Art's Energy Shield: 50 HP frontal shield (no attacks while it is raised).
  3. Phil's Magic Staff: unlimited Fireballs (10 HP), Freezeballs (10 HP + 5s slow), and Timeballs (10 HP + 2.5s freeze!), respecting cooldown!
  4. Mourgarth-head Wand: rarely he leaps and lands with a quake that shakes heroes off Floor 2 / 1.5 down to Floor 1.
  v0.14.1: exactly ONE action at a time (windup -> attack -> rest), never combined.
- MorgartRobotPlus: 2x empowered white porcelain Morgart Robot (100 HP, 50 HP shield, 20 dmg, 2x speed, climbs platforms & attacks with shield!).
"""

from __future__ import annotations

import math
import random
from typing import Dict, List, Optional

from src.data.enemies import MORGART_ROBOT_CRIMSON_CFG, MORGART_ROBOT_PLUS_CFG, MOURGARTH_ARMED_CFG
from src.entities.actor import Actor, Box
from src.entities.enemy import DamageResult
from src.entities.projectile import Projectile
from src.entities.robot_enemy import MorgartRobot
from src.entities.sewer_enemies import EnemyAttackHit


class MourgarthArmedBoss(Actor):
    """500 HP Revived Mourgarth wielding Kira's Crossbow, Art's 50 HP Shield, Phil's Staff (incl. Timeballs!)
    and his own Mourgarth-head Wand (rare quake leap). Uses one weapon at a time."""

    sprite_kind = "mourgarth_armed"
    is_robot: bool = False

    def __init__(self, x: float, ground_y: float = 212.0) -> None:
        self.config = MOURGARTH_ARMED_CFG
        self.ground_y = float(ground_y)
        self.w = 56.0
        self.h = 104.0
        super().__init__(x=x, y=self.ground_y - self.h, w=self.w, h=self.h, max_hp=self.config.max_hp)
        self.max_shield_hp = self.config.shield_hp  # 50 HP Art shield!
        self.shield_hp = self.max_shield_hp
        self.is_guarding = False
        self.guard_timer = 0.0
        self.guard_cd = 2.4
        self.facing = -1

        self.active_weapon = "crossbow"  # "crossbow" | "staff" | "shield" | "wand"
        self.state = "stalk"  # "stalk" | "cutscene" | "dead"
        self.action: Optional[str] = None  # None (resting) | "crossbow" | "staff" | "shield" | "jump"
        self.action_timer = 0.0
        self.rest_timer = 1.2
        self.crossbow_burst_left = 0
        self.staff_cd = 2.6  # Respects Phil's 5.0s spell cooldown after casting!
        self.staff_spell_idx = 0  # Cycles: fireball -> freezeball -> timeball!
        self.jump_cd = 8.0  # Rare quake leap
        self.airborne = False
        self.jump_vy = 0.0
        self.jump_height = 0.0
        self.quake_pending = False
        self.anim_key = "idle"
        self.anim_time = 0.0
        self._rng = random.Random(14014)

        self.weak_spot_zone = "head"
        self.weak_spot_timer = 5.0
        self.pending_sfx: list[str] = []
        self.fired_projectiles: List[Projectile] = []

    def hitboxes(self) -> Dict[str, Box]:
        return {
            "head": Box(self.x + 12.0, self.y + 4.0, self.w - 24.0, 26.0),
            "core": Box(self.x + 10.0, self.y + 30.0, self.w - 20.0, 34.0),
            "legs": Box(self.x + 10.0, self.y + 64.0, self.w - 20.0, self.h - 64.0),
        }

    def weak_spot_box(self) -> Box:
        return self.hitboxes().get(self.weak_spot_zone, self.hitboxes()["head"])

    def intersects_attack(self, hit_box: Box) -> bool:
        return self.alive and hit_box.intersects(self.box)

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

        is_behind = False
        if attacker_x is not None:
            is_behind = (attacker_x < self.box.centerx and self.facing > 0) or (
                attacker_x > self.box.centerx and self.facing < 0
            )

        melted = False
        if clears_slow and self.is_slowed:
            self.clear_slow()
            melted = True
        elif slow_factor is not None and slow_factor < 1.0 and slow_duration > 0.0:
            self.apply_slow(multiplier=slow_factor, duration=slow_duration)

        # Art's 50 HP frontal Energy Shield absorbs frontal strikes (even while Mourgarth keeps attacking!)
        absorbed = 0
        broke = False
        if self.is_guarding and self.shield_hp > 0 and not is_behind:
            absorbed = min(self.shield_hp, base_damage)
            self.shield_hp -= absorbed
            overflow = base_damage - absorbed
            broke = self.shield_hp <= 0
            if broke:
                self.shield_hp = 0
                self.is_guarding = False
                self.pending_sfx.append("shield_break")
            else:
                self.pending_sfx.append("shield_block")
            self.hit_flash_timer = 0.10
            if overflow <= 0:
                return DamageResult(0, absorbed, "shield", False, True, broke, False, melted)
            base_damage = overflow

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
            self.is_guarding = False
            self.state = "dead"
        return DamageResult(
            hp_damage=dmg,
            shield_damage=absorbed,
            hit_zone=self.weak_spot_zone if is_weak else "body",
            was_weak_spot=is_weak,
            blocked_by_shield=(absorbed > 0 and dmg == 0),
            shield_broke=broke,
            killed=killed,
            melted_slow=melted,
        )

    def _fire_crossbow_bolt(self, target_box: Box) -> None:
        """Kira's Mini-Crossbow matched to Lv.1 hero damage on Level 14: 5 HP per bolt!"""
        ox = self.box.centerx + self.facing * 20.0
        oy = max(self.y + 18.0, min(self.ground_y - 14.0, target_box.centery))
        self.fired_projectiles.append(
            Projectile(
                kind="bolt",
                x=ox - 5.0,
                y=oy - 2.5,
                vx=self.facing * 268.0,
                vy=0.0,
                damage=5,
                owner_id="mourgarth_armed",
                w=10.0,
                h=5.0,
                max_range=420.0,
            )
        )
        self.pending_sfx.append("crossbow")

    def _fire_phil_staff_spell(self, target_box: Box) -> None:
        """Phil's Magic Staff matched to Lv.1 hero damage on Level 14: 5 HP per Fireball / Freezeball / Timeball!"""
        ox = self.box.centerx + self.facing * 22.0
        oy = self.y + 34.0
        dx = target_box.centerx - ox
        dy = target_box.centery - oy
        dist = max(1.0, math.hypot(dx, dy))
        spd = 195.0
        spell = ("fireball", "freezeball", "timeball")[self.staff_spell_idx % 3]
        self.staff_spell_idx += 1
        if spell == "fireball":
            self.fired_projectiles.append(
                Projectile(
                    kind="fireball",
                    x=ox - 7.0,
                    y=oy - 7.0,
                    vx=(dx / dist) * spd,
                    vy=(dy / dist) * spd,
                    damage=5,
                    owner_id="mourgarth_armed",
                    w=14.0,
                    h=14.0,
                    max_range=420.0,
                    clears_slow=True,
                )
            )
            self.pending_sfx.append("fireball")
        elif spell == "freezeball":
            self.fired_projectiles.append(
                Projectile(
                    kind="freezeball",
                    x=ox - 7.0,
                    y=oy - 7.0,
                    vx=(dx / dist) * spd,
                    vy=(dy / dist) * spd,
                    damage=5,
                    owner_id="mourgarth_armed",
                    w=14.0,
                    h=14.0,
                    max_range=420.0,
                    slow_factor=0.5,
                    slow_duration=5.0,
                )
            )
            self.pending_sfx.append("freezeball")
        else:
            self.fired_projectiles.append(
                Projectile(
                    kind="timeball",
                    x=ox - 7.0,
                    y=oy - 7.0,
                    vx=(dx / dist) * spd,
                    vy=(dy / dist) * spd,
                    damage=5,
                    owner_id="mourgarth_armed",
                    w=14.0,
                    h=14.0,
                    max_range=420.0,
                    time_freeze_duration=2.5,
                )
            )
            self.pending_sfx.append("time_freeze")

    def _choose_next_action(self, dist: float) -> None:
        """Picks exactly ONE weapon action — Mourgarth never combines attacks (v0.14.1)."""
        if self.jump_cd <= 0.0 and self._rng.random() < 0.55:
            self.action = "jump"
            self.active_weapon = "wand"
            self.action_timer = 0.55  # Readable windup: crouches & raises the Mourgarth-head wand
            return
        if self.staff_cd <= 0.0 and dist <= 400.0:
            self.action = "staff"
            self.active_weapon = "staff"
            self.action_timer = 0.40
            return
        if dist <= 410.0:
            self.action = "crossbow"
            self.active_weapon = "crossbow"
            self.action_timer = 0.32
            self.crossbow_burst_left = 3
            return
        self.rest_timer = 0.3  # Too far: keep walking closer

    def _end_action(self, rest: float) -> None:
        self.action = None
        self.rest_timer = rest
        self.anim_key = "idle"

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
        if not self.alive or self.state == "cutscene":
            return None
        if self.is_time_frozen:
            return None

        eff_dt = dt * self.speed_scale()
        self.weak_spot_timer -= dt
        if self.weak_spot_timer <= 0.0:
            self.weak_spot_timer = 5.0
            self.weak_spot_zone = "core" if self.weak_spot_zone == "head" else "head"

        # Art's 50 HP Energy Shield runs independently — Mourgarth uses 1 weapon at a time, WITH shield allowed!
        if self.is_guarding:
            self.guard_timer -= dt
            if self.guard_timer <= 0.0 or self.shield_hp <= 0:
                self.is_guarding = False
                self.guard_cd = 3.6
        elif self.shield_hp > 0:
            self.guard_cd -= dt
            if self.guard_cd <= 0.0:
                self.is_guarding = True
                self.guard_timer = 3.0

        if self.staff_cd > 0.0:
            self.staff_cd = max(0.0, self.staff_cd - eff_dt)
        if self.jump_cd > 0.0 and self.action != "jump":
            self.jump_cd = max(0.0, self.jump_cd - eff_dt)

        dx = target_box.centerx - self.box.centerx
        dist = abs(dx)
        if abs(dx) > 6.0 and self.action not in ("jump", "shield"):
            self.facing = 1 if dx > 0 else -1

        # --- Airborne leap (wand) -> lands with a floor-shaking quake! ---
        if self.action == "jump" and self.airborne:
            self.jump_vy += 900.0 * eff_dt
            self.jump_height -= self.jump_vy * eff_dt
            self.x += self.facing * 70.0 * eff_dt
            self.x = max(56.0, min(world_width - self.w - 56.0, self.x))
            if self.jump_height <= 0.0:
                self.jump_height = 0.0
                self.airborne = False
                self.quake_pending = True
                self.pending_sfx.append("karkinos_slam")
                self.jump_cd = self._rng.uniform(10.0, 14.0)  # Rare!
                self._end_action(1.5)
            self.y = self.ground_y - self.h - self.jump_height
            return None
        self.y = self.ground_y - self.h

        # --- Resting between actions: only repositions, never attacks ---
        if self.action is None:
            desired_dist = 150.0
            if dist > desired_dist + 22.0:
                self.x += self.facing * self.config.move_speed * self.speed_scale() * dt
            elif dist < desired_dist - 36.0:
                self.x -= self.facing * self.config.move_speed * 0.65 * self.speed_scale() * dt
            self.x = max(56.0, min(world_width - self.w - 56.0, self.x))
            self.anim_key = "idle"
            self.rest_timer -= eff_dt
            if self.rest_timer <= 0.0:
                self._choose_next_action(dist)
            return None

        self.action_timer -= eff_dt

        if self.action == "shield":
            # Art's shield: blocks frontal hits, but Mourgarth does NOT attack while holding it
            self.anim_key = "idle"
            if self.action_timer <= 0.0 or self.shield_hp <= 0:
                self.is_guarding = False
                self.guard_cd = 6.0
                self._end_action(0.7)
            return None

        self.anim_key = "attack"
        if self.action_timer > 0.0:
            return None  # Windup — readable tell before every attack

        if self.action == "staff":
            self._fire_phil_staff_spell(target_box)
            self.staff_cd = 5.0  # Preserves Phil's 5s spell cooldown!
            self._end_action(1.5)
        elif self.action == "crossbow":
            self._fire_crossbow_bolt(target_box)
            self.crossbow_burst_left -= 1
            if self.crossbow_burst_left > 0:
                self.action_timer = 0.24
            else:
                self._end_action(1.5)
        elif self.action == "jump":
            self.airborne = True
            self.jump_vy = -330.0
            self.jump_height = 0.0
            self.pending_sfx.append("jump")
        return None


def knock_off_upper_floors(player, ground_y: float) -> bool:
    """Mourgarth's landing quake: heroes standing on Floor 2 / Floor 1.5 lose footing and drop to Floor 1.
    Flying heroes (Masha) and heroes already on the ground floor are unaffected."""
    if not player.alive or getattr(player, "is_flying", False):
        return False
    if not player.on_ground or player.box.bottom >= ground_y - 4.0:
        return False
    player.drop_through_timer = 0.8
    player.on_ground = False
    player.vy = -70.0
    return True


class MorgartRobotPlus(MorgartRobot):
    """2x Empowered White Porcelain Morgart Robot (100 HP, 50 HP shield, 20 HP melee, 2x speed!).
    Can climb 2nd-floor platforms and attack even with its shield open!"""

    def __init__(self, x: float, y: float, initial_weak_zone: str = "head") -> None:
        super().__init__(x=x, y=y, initial_weak_zone=initial_weak_zone)
        self.config = MORGART_ROBOT_PLUS_CFG
        self.sprite_kind = "robot_plus"
        self.max_hp = self.config.max_hp  # 100 HP!
        self.hp = self.max_hp
        self.max_shield_hp = self.config.shield_hp  # 50 HP!
        self.shield_hp = self.max_shield_hp
        self.attack_cd = 0.40
        self.guard_cd = 2.0


class MorgartRobotCrimson(MorgartRobot):
    """4x Empowered Elite Crimson Morgart Robot++ (Level 18: Petersburg — 2x stronger than L14 Robot+!):
    200 HP, 100 HP blazing red shield, 40 HP melee damage, swift speed, attacks even with shield open!"""

    def __init__(self, x: float, y: float, initial_weak_zone: str = "head") -> None:
        super().__init__(x=x, y=y, initial_weak_zone=initial_weak_zone)
        self.config = MORGART_ROBOT_CRIMSON_CFG
        self.sprite_kind = "robot_crimson"
        self.max_hp = self.config.max_hp          # 200 HP!
        self.hp = self.max_hp
        self.max_shield_hp = self.config.shield_hp  # 100 HP crimson shield!
        self.shield_hp = self.max_shield_hp
        self.attack_cd = 0.36
        self.guard_cd = 1.8

    @property
    def anim_key(self) -> str:
        if not self.alive:
            return "death"
        if self.state in ("windup", "strike"):
            return "attack"
        if self.is_guarding and self.shield_hp > 0:
            return "guard"
        if self.hurt_timer > 0.0:
            return "hurt"
        if abs(self.vx) < 1.5:
            return "idle"
        return "walk"
