"""Level 4 (Castle) enemies: Flying Shieldless Morgart Robot (aerial dive!) & Giant Boss Hecatoncheir."""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Dict, Optional

from src.data.enemies import FLYING_ROBOT_CFG, HECATONCHEIR_CFG
from src.entities.actor import Actor, Box
from src.entities.enemy import DamageResult
from src.entities.projectile import Projectile
from src.entities.sewer_enemies import EnemyAttackHit


class FlyingMorgartRobot(Actor):
    """Shieldless airborne Morgart robot that hovers high, dives down for an UNBLOCKABLE aerial strike
    (hit_side_override='top', bypassing Art's dual side shields!), pauses briefly at ground height so
    the hero can hit it, then ascends back up."""

    sprite_kind = "flyer"
    is_robot: bool = True

    def __init__(
        self,
        x: float,
        hover_y: float = 98.0,
        initial_dive_cd: float = 1.4,
        initial_weak_zone: str = "head",
        infinite_fireballs: bool = False,
        fireball_cooldown: float = 5.0,
    ) -> None:
        self.config = FLYING_ROBOT_CFG
        super().__init__(x=x, y=hover_y, w=24.0, h=30.0, max_hp=self.config.max_hp)
        self.hover_y = hover_y
        self.max_shield_hp = 0
        self.shield_hp = 0
        self.is_guarding = False
        self.infinite_fireballs = bool(infinite_fireballs)
        self.fireball_cooldown = float(fireball_cooldown)
        self.fireball_cd = 2.0 + (x % 3.0)
        self.fired_projectiles: list[Projectile] = []

        self.state = "hover"  # hover | telegraph | dive | low_recover | ascend | dead
        self.state_timer = initial_dive_cd
        self.dive_target_x = x
        self.dive_hit_done = False
        self.ground_y = 224.0
        self.weak_spot_zone = initial_weak_zone
        self.anim_key = "hover"
        self.pending_sfx: list[str] = []
        self._bob_phase = x * 0.03

    def hitboxes(self) -> Dict[str, Box]:
        head_h = self.h * 0.44
        body_y = self.y + head_h
        body_h = self.h - head_h
        half_w = self.w * 0.5
        return {
            "head": Box(self.x + 2, self.y, self.w - 4, head_h),
            "back": Box(self.x if self.facing >= 0 else self.x + half_w, body_y, half_w, body_h),
            "front": Box(self.x + half_w if self.facing >= 0 else self.x, body_y, half_w, body_h),
        }

    def weak_spot_box(self) -> Box:
        return self.hitboxes().get(self.weak_spot_zone, self.hitboxes()["head"])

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
            return DamageResult(0, 0, "front", False, False, False, False)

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
        self.hurt_timer = 0.14
        self.pending_sfx.append("crit" if is_weak else "hit")
        if is_weak and self.hp > 0:
            self.weak_spot_zone = "back" if self.weak_spot_zone == "head" else "head"

        killed = self.hp <= 0
        if killed:
            self.alive = False
            self.state = "dead"
            self.anim_key = "death"
            self.pending_sfx.append("shield_break")
        return DamageResult(
            hp_damage=dmg,
            shield_damage=0,
            hit_zone=self.weak_spot_zone if is_weak else "front",
            was_weak_spot=is_weak,
            blocked_by_shield=False,
            shield_broke=False,
            killed=killed,
            melted_slow=melted,
        )

    def update_ai(
        self,
        dt: float,
        player_box: Box,
        solids: list[Box],
        platforms: list[Box],
        world_width: float,
    ) -> Optional[EnemyAttackHit]:
        self.update_status_timers(dt)
        self._bob_phase += dt * 4.2
        if not self.alive:
            self.anim_key = "death"
            return None

        spd = self.config.move_speed * self.speed_scale()
        dx = player_box.centerx - self.box.centerx
        if abs(dx) > 4:
            self.facing = 1 if dx > 0 else -1

        attack_hit: Optional[EnemyAttackHit] = None

        if self.state == "hover":
            # Drift over toward player's general horizontal area while staying high above melee reach
            desired_x = player_box.centerx + (math.sin(self._bob_phase * 0.45) * 65.0)
            step_x = desired_x - self.box.centerx
            if abs(step_x) > 8.0:
                self.x += math.copysign(min(abs(step_x), spd * dt), step_x)
            target_y = self.hover_y + math.sin(self._bob_phase) * 7.0
            self.y += (target_y - self.y) * min(1.0, dt * 6.0)
            self.state_timer -= dt * self.speed_scale()
            self.anim_key = "hover"
            # Level 24 Showdown: Flying Morgart Robots ALSO fire aimed fireballs on 5s cooldown!
            if self.infinite_fireballs:
                self.fireball_cd = max(0.0, self.fireball_cd - dt * self.speed_scale())
                if self.fireball_cd <= 0.0 and 50.0 <= abs(dx) <= 340.0:
                    self.fireball_cd = self.fireball_cooldown
                    tx = player_box.centerx - self.box.centerx
                    ty = player_box.centery - self.box.centery
                    mag = max(1.0, math.hypot(tx, ty))
                    fspd = 215.0
                    self.fired_projectiles.append(
                        Projectile(
                            kind="fireball",
                            x=self.box.centerx - 5.0,
                            y=self.box.centery - 5.0,
                            vx=(tx / mag) * fspd,
                            vy=(ty / mag) * fspd,
                            damage=15,
                            owner_id="robot",
                            w=11.0,
                            h=11.0,
                            max_range=420.0,
                        )
                    )
                    self.pending_sfx.append("fireball")
            if self.state_timer <= 0.0 and abs(dx) < 170.0:
                self.state = "telegraph"
                self.state_timer = self.config.attack_windup
                self.dive_target_x = player_box.centerx
                # Lock dive floor to the NEAREST solid or platform beneath the player (falls back to ground_y),
                # so the robot lands RIGHT on the player's balcony instead of passing straight through it!
                best_y: Optional[float] = None
                for s in list(solids) + list(platforms):
                    if s.w >= 24.0 and s.x <= player_box.centerx <= s.x + s.w and s.y >= player_box.bottom - 8.0:
                        if best_y is None or float(s.y) < best_y:
                            best_y = float(s.y)
                self.dive_floor_y = best_y if best_y is not None else max(float(player_box.bottom), float(self.ground_y))
                self.dive_hit_done = False
                self.pending_sfx.append("robot_dive")

        elif self.state == "telegraph":
            # Hover right above dive target and lock on
            self.dive_target_x += (player_box.centerx - self.dive_target_x) * min(1.0, dt * 5.0)
            self.x += (self.dive_target_x - self.w * 0.5 - self.x) * min(1.0, dt * 7.0)
            self.y -= 18.0 * dt
            self.state_timer -= dt * self.speed_scale()
            self.anim_key = "dive"
            if self.state_timer <= 0.0:
                self.state = "dive"
                self.state_timer = 0.65

        elif self.state == "dive":
            # Plunge straight to the locked surface/platform beneath the player for a crisp AERIAL ('top') strike!
            floor_y = float(getattr(self, "dive_floor_y", self.ground_y))
            low_y = floor_y - self.h
            self.x += (self.dive_target_x - self.w * 0.5 - self.x) * min(1.0, dt * 8.0)
            self.y += 295.0 * self.speed_scale() * dt
            self.anim_key = "dive"
            if not self.dive_hit_done and (self.y >= low_y - 20.0 or self.box.intersects(player_box)):
                self.dive_hit_done = True
                # Aerial downward strike hitbox (unblockable by Art's side shields -> hit_side_override='top'!)
                atk_box = Box(self.x - 4, self.y + 4, self.w + 8, self.h + 10)
                attack_hit = EnemyAttackHit(
                    box=atk_box,
                    damage=self.config.melee_damage,
                    attacker_x=self.box.centerx,
                    hit_side_override="top",
                )
            if self.y >= low_y:
                self.y = low_y
                self.state = "low_recover"
                self.state_timer = 1.05  # Generous punish window where player can hit it!

        elif self.state == "low_recover":
            # Hover right at ground level in melee range before ascending!
            floor_y = float(getattr(self, "dive_floor_y", self.ground_y))
            self.y = (floor_y - self.h) + math.sin(self._bob_phase * 1.4) * 2.0
            self.state_timer -= dt * self.speed_scale()
            self.anim_key = "hover"
            if self.state_timer <= 0.0:
                self.state = "ascend"

        elif self.state == "ascend":
            self.y -= 155.0 * self.speed_scale() * dt
            self.anim_key = "hover"
            if self.y <= self.hover_y:
                self.y = self.hover_y
                self.state = "hover"
                self.state_timer = self.config.attack_cooldown

        self.x = max(122.0, min(world_width - self.w - 30.0, self.x))
        if self.hurt_timer > 0.0:
            self.anim_key = "hurt"
        return attack_hit


@dataclass
class GorgeObstacle:
    """Scrolling alpine gorge stone obstacle during the Jetpack Chase (static or moving!)."""

    x: float
    y: float
    w: float
    h: float
    index: int
    has_camera: bool = False  # Hidden Mini-Camera mounted on one of the first 5 obstacles!
    kind: str = "pillar"      # "pillar" | "moving"
    vy: float = 0.0
    y_min: float = 20.0
    y_max: float = 180.0
    smashed_by_boss: bool = False
    near_miss_done: bool = False

    def update_motion(self, dt: float) -> None:
        if self.vy != 0.0:
            self.y += self.vy * dt
            if self.y <= self.y_min:
                self.y = self.y_min
                self.vy = abs(self.vy)
            elif self.y >= self.y_max:
                self.y = self.y_max
                self.vy = -abs(self.vy)

    @property
    def box(self) -> Box:
        # Forgiving 3px inset so grazing a corner pixel never causes an unfair death
        return Box(self.x + 3.0, self.y + 3.0, max(4.0, self.w - 6.0), max(4.0, self.h - 6.0))


class HecatoncheirBoss:
    """Massive muscular Morgart boss (150 HP).
    Assembles from the 3 defeated flying robots' remains, then pursues the hero during
    the Jetpack Chase moving up & down (immune to obstacles, deals no damage; takes 10 HP per jetpack shot)."""

    def __init__(self, x: float, y: float) -> None:
        self.config = HECATONCHEIR_CFG
        self.x = x
        self.y = y
        self.w = 88.0
        self.h = 84.0
        self.max_hp = self.config.max_hp  # 150 HP
        self.hp = self.max_hp
        self.alive = True
        self.facing = -1  # Faces left toward player in courtyard, faces right during chase
        self.hit_flash_timer = 0.0
        self.hurt_timer = 0.0
        self.anim_key = "idle"
        self.time = 0.0
        self.vy = 0.0
        self.tilt_deg = 0.0
        self.recoil_x = 0.0
        self.surge_cd = 2.0
        self.surge_timer = 0.0
        self.pending_sfx: list[str] = []

    @property
    def box(self) -> Box:
        return Box(self.x, self.y, self.w, self.h)

    def update_courtyard(self, dt: float) -> None:
        self.time += dt
        if self.hit_flash_timer > 0.0:
            self.hit_flash_timer = max(0.0, self.hit_flash_timer - dt)
        self.anim_key = "idle"

    @property
    def is_enraged(self) -> bool:
        return self.hp <= (self.max_hp // 2)

    def update_chase(self, dt: float) -> None:
        """Lively, aggressive aerial pursuit on the RIGHT side behind the leftward-flying player:
        snappy vertical weaving, periodic thrust surges forward, hit recoil, and dynamic body tilt!"""
        self.time += dt
        self.facing = -1
        if self.hit_flash_timer > 0.0:
            self.hit_flash_timer = max(0.0, self.hit_flash_timer - dt)
        if self.hurt_timer > 0.0:
            self.hurt_timer = max(0.0, self.hurt_timer - dt)
        if self.recoil_x > 0.0:
            self.recoil_x = max(0.0, self.recoil_x - dt * 52.0)

        # Periodic aggressive boost surges (lunges closer toward the hero, roaring!)
        rage_spd = 1.48 if self.is_enraged else 1.15
        if self.surge_timer > 0.0:
            self.surge_timer = max(0.0, self.surge_timer - dt)
        else:
            self.surge_cd -= dt * (1.35 if self.is_enraged else 1.0)
            if self.surge_cd <= 0.0:
                self.surge_timer = 0.85
                self.surge_cd = 2.35
                self.pending_sfx.append("robot_dive")

        # Lively multi-harmonic vertical darting so the boss feels dynamic & menacing!
        prev_y = self.y
        target_y = (
            92.0
            + math.sin(self.time * 2.45 * rage_spd) * 66.0
            + math.cos(self.time * 1.35 * rage_spd) * 24.0
            + math.sin(self.time * 4.9 * rage_spd) * 7.0
        )
        target_y = max(14.0, min(172.0, target_y))
        self.y += (target_y - self.y) * min(1.0, dt * 8.5)
        self.vy = (self.y - prev_y) / max(0.001, dt)
        self.tilt_deg = max(-11.0, min(11.0, -self.vy * 0.055))

        surge_pull = 28.0 * math.sin((self.surge_timer / 0.85) * math.pi) if self.surge_timer > 0.0 else 0.0
        base_x = 342.0 if self.is_enraged else 360.0
        self.x = base_x - surge_pull - math.sin(self.time * 3.6 * rage_spd) * 14.0 + self.recoil_x
        self.anim_key = "hurt" if self.hurt_timer > 0.0 else "chase"

    def take_jetpack_hit(self, damage: int = 10) -> bool:
        """Returns True if boss was defeated."""
        if not self.alive:
            return False
        self.hp = max(0, self.hp - damage)
        self.hit_flash_timer = 0.14
        self.hurt_timer = 0.18
        self.recoil_x = min(18.0, self.recoil_x + 11.0)
        self.pending_sfx.append("hit")
        if self.hp <= 0:
            self.alive = False
            self.pending_sfx.append("boss_explode")
            return True
        return False
