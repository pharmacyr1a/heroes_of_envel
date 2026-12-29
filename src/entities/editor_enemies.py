"""Level 12 (Level editor) Boss: GlitchStalkerBoss (250 HP) — eerie orange-haired neon-visor puppet
hanging on 4 arching black mechanical spider-tentacles with glowing crimson circuit lines!
- Tentacle Lash: sweeps its tentacles dealing 25 HP with medium cooldown (1.15s).
- Petrifying Eye Bullets: fires glowing neon-magenta bolts from its visor that PETRIFY the hero for 2.5s!
- Supports Vic's weak-spot system (head / crimson rune-cube +5 bonus damage).
"""

from __future__ import annotations

import math
from typing import Dict, List, Optional

from src.data.enemies import GLITCH_STALKER_CFG
from src.entities.actor import Actor, Box
from src.entities.enemy import DamageResult
from src.entities.projectile import Projectile
from src.entities.sewer_enemies import EnemyAttackHit


class GlitchStalkerBoss(Actor):
    """250 HP Petrifying Tentacle Boss guarding the deep withered forest before the Level Editor!"""

    sprite_kind = "stalker"
    is_robot: bool = True

    def __init__(self, x: float, ground_y: float = 212.0) -> None:
        self.config = GLITCH_STALKER_CFG
        self.ground_y = float(ground_y)
        self.w = 54.0
        self.h = 92.0
        super().__init__(x=x, y=self.ground_y - self.h - 4.0, w=self.w, h=self.h, max_hp=self.config.max_hp)
        self.max_shield_hp = 0
        self.shield_hp = 0
        self.is_guarding = False
        self.facing = -1

        # States: stalk | tentacle_windup | tentacle_strike | eye_windup | eye_fire | dead
        self.state = "stalk"
        self.state_timer = 0.0
        self.attack_cd = 1.0
        self.eye_cd = 2.8
        self.strike_dealt = False
        self.attack_side = -1  # -1 left, +1 right
        self.hover_phase = 0.0

        self.weak_spot_zone = "head"  # "head" (visor) | "core" (floating crimson cube)
        self.weak_spot_timer = 5.0
        self.anim_key = "body"
        self.pending_sfx: list[str] = []
        self.fired_projectiles: List[Projectile] = []

    def hitboxes(self) -> Dict[str, Box]:
        return {
            "core": Box(self.x + 14.0, self.y - 4.0, self.w - 28.0, 22.0),
            "head": Box(self.x + 10.0, self.y + 18.0, self.w - 20.0, 26.0),
            "body": Box(self.x + 6.0, self.y + 42.0, self.w - 12.0, self.h - 42.0),
        }

    def weak_spot_box(self) -> Box:
        return self.hitboxes().get(self.weak_spot_zone, self.hitboxes()["head"])

    def tentacle_hitbox(self) -> Box:
        """Sweeping 25 HP red-circuit tentacle lash hitbox covering BOTH attack_side AND directly underneath the boss!"""
        reach = float(self.config.attack_range)
        if self.attack_side < 0:
            return Box(self.x - reach + 12.0, self.ground_y - 58.0, reach + self.w - 12.0, 58.0)
        return Box(self.x, self.ground_y - 58.0, reach + self.w - 12.0, 58.0)

    def intersects_attack(self, hit_box: Box) -> bool:
        if not self.alive:
            return False
        if hit_box.intersects(self.box):
            return True
        if self.state in ("tentacle_windup", "tentacle_strike") and hit_box.intersects(self.tentacle_hitbox()):
            return True
        return False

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
        self.hurt_timer = 0.10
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

    def _fire_petrify_bullet(self, target_box: Box) -> None:
        ox = self.box.centerx + self.facing * 12.0
        oy = self.y + 30.0
        dx = target_box.centerx - ox
        dy = (target_box.centery - 2.0) - oy
        dist = max(1.0, math.hypot(dx, dy))
        spd = 235.0
        self.fired_projectiles.append(
            Projectile(
                kind="petrify_bolt",
                x=ox - 7.0,
                y=oy - 4.0,
                vx=(dx / dist) * spd,
                vy=(dy / dist) * spd,
                damage=0,  # Petrifying eye bullet turns hero to stone for 2.5s (no instant unfair extra HP burst!)
                owner_id="glitch_stalker",
                w=14.0,
                h=8.0,
                max_range=420.0,
                petrify_duration=2.5,
            )
        )
        self.pending_sfx.append("eye_shoot")

    def update_ai(
        self,
        dt: float,
        target_box: Box,
        solids: list[Box],
        platforms: list[Box],
        world_width: float,
    ) -> Optional[EnemyAttackHit]:
        self.update_status_timers(dt)
        self.hover_phase += dt * 3.4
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
        if self.eye_cd > 0.0:
            self.eye_cd = max(0.0, self.eye_cd - eff_dt)

        dx = target_box.centerx - self.box.centerx
        dist = abs(dx)
        if abs(dx) > 6.0 and self.state == "stalk":
            self.facing = 1 if dx > 0 else -1

        # Eerie puppet bob hovering on its 4 arching crimson-circuit spider legs
        self.y = (self.ground_y - self.h - 6.0) + math.sin(self.hover_phase) * 4.5
        hit: Optional[EnemyAttackHit] = None

        if self.state == "stalk":
            self.anim_key = "body"
            # Maintain eerie mid-close distance so hero can dodge & counterattack cleanly
            if dist > 62.0:
                step = (1 if dx > 0 else -1) * self.config.move_speed * self.speed_scale() * dt
                self.x = max(72.0, min(world_width - self.w - 72.0, self.x + step))

            # Priority 1: Petrifying eye-visor shot at any range (including right underneath!)
            if self.eye_cd <= 0.0 and dist <= 340.0:
                self.state = "eye_windup"
                self.state_timer = 0.56
                self.facing = 1 if dx >= 0 else -1
            # Priority 2: 25 HP Red-Circuit Tentacle Lash covering side AND directly underneath the monster!
            elif self.attack_cd <= 0.0 and dist <= self.config.attack_range + 22.0:
                self.state = "tentacle_windup"
                self.state_timer = self.config.attack_windup
                self.attack_side = 1 if dx >= 0 else -1
                self.facing = self.attack_side
                self.strike_dealt = False

        elif self.state == "tentacle_windup":
            self.anim_key = "attack"
            self.state_timer -= eff_dt
            if self.state_timer <= 0.0:
                self.state = "tentacle_strike"
                self.state_timer = 0.24
                self.strike_dealt = False
                self.pending_sfx.append("melee")

        elif self.state == "tentacle_strike":
            self.anim_key = "attack"
            if not self.strike_dealt:
                self.strike_dealt = True
                hit = EnemyAttackHit(
                    box=self.tentacle_hitbox(),
                    damage=self.config.melee_damage,  # 25 HP!
                    attacker_x=self.box.centerx,
                )
            self.state_timer -= eff_dt
            if self.state_timer <= 0.0:
                self.state = "stalk"
                self.attack_cd = self.config.attack_cooldown  # 1.15s medium delay

        elif self.state == "eye_windup":
            self.anim_key = "attack"
            self.facing = 1 if dx >= 0 else -1
            self.state_timer -= eff_dt
            if self.state_timer <= 0.0:
                self._fire_petrify_bullet(target_box)
                self.state = "stalk"
                self.eye_cd = 3.8
                self.attack_cd = max(self.attack_cd, 0.75)

        return hit
