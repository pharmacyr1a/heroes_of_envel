"""Level 6 (The shop) enemy: fast, jumping, rapid-biting 25 HP purple Zombie-Vegetable!"""

from __future__ import annotations

import random
from typing import Dict, Optional

from src.data.enemies import ZOMBIE_VEGGIE_CFG
from src.entities.actor import Actor, Box
from src.entities.enemy import DamageResult
from src.entities.sewer_enemies import EnemyAttackHit


class ZombieVeggie(Actor):
    """Very fast 25 HP purple zombie-pumpkin that runs, leaps aggressively, and deals
    rapid 5 HP close bites/strikes with a short attack cooldown!"""

    WEAK_SPOT_ROTATION = ("head", "back")

    def __init__(self, x: float, y: float, initial_weak_zone: str = "head", seed: int = 0) -> None:
        super().__init__(x=x, y=y, w=22.0, h=24.0, max_hp=ZOMBIE_VEGGIE_CFG.max_hp)
        self.config = ZOMBIE_VEGGIE_CFG
        self.sprite_kind = "veggie"
        self.max_shield_hp = 0
        self.shield_hp = 0
        self.is_guarding = False

        self.weak_spot_zone = initial_weak_zone if initial_weak_zone in self.WEAK_SPOT_ROTATION else "head"
        self.weak_spot_timer = 4.5

        # States: chase | windup | strike | death
        self.state = "chase"
        self.state_timer = 0.0
        self.attack_cd = 0.25
        self.strike_dealt = False
        rng = random.Random(seed + int(x * 7))
        self.hop_cd = rng.uniform(0.7, 1.8)
        self.speed_jitter = rng.uniform(0.92, 1.08)
        self.pending_sfx: list[str] = []

    def hitboxes(self) -> Dict[str, Box]:
        head = Box(self.x + 2.0, self.y, self.w - 4.0, 10.0)
        if self.facing >= 0:
            back = Box(self.x, self.y + 10.0, self.w * 0.5, self.h - 10.0)
            front = Box(self.x + self.w * 0.5, self.y + 10.0, self.w * 0.5, self.h - 10.0)
        else:
            front = Box(self.x, self.y + 10.0, self.w * 0.5, self.h - 10.0)
            back = Box(self.x + self.w * 0.5, self.y + 10.0, self.w * 0.5, self.h - 10.0)
        return {"head": head, "back": back, "front": front}

    def weak_spot_box(self) -> Box:
        return self.hitboxes()[self.weak_spot_zone]

    def rotate_weak_spot(self) -> None:
        idx = self.WEAK_SPOT_ROTATION.index(self.weak_spot_zone)
        self.weak_spot_zone = self.WEAK_SPOT_ROTATION[(idx + 1) % len(self.WEAK_SPOT_ROTATION)]
        self.weak_spot_timer = 4.5

    def resolve_hit_zone(
        self,
        hit_box: Box,
        attacker_x: Optional[float] = None,
        prefer_weak: bool = False,
    ) -> str:
        zones = self.hitboxes()
        hit_head = hit_box.intersects(zones["head"])
        is_behind = False
        if attacker_x is not None:
            is_behind = (attacker_x < self.box.centerx and self.facing > 0) or (
                attacker_x > self.box.centerx and self.facing < 0
            )
        if prefer_weak and self.weak_spot_zone == "back" and is_behind:
            return "back"
        if hit_head:
            return "head"
        return "back" if is_behind else "front"

    def take_hit(
        self,
        base_damage: int,
        hit_box: Box,
        attacker_can_crit_weak_spot: bool,
        attacker_x: Optional[float] = None,
        slow_factor: Optional[float] = None,
        slow_duration: float = 5.0,
        clears_slow: bool = False,
    ) -> DamageResult:
        if not self.alive:
            return DamageResult(0, 0, "front", False, False, False, False, False)

        zone = self.resolve_hit_zone(hit_box, attacker_x=attacker_x, prefer_weak=attacker_can_crit_weak_spot)
        melted = False
        if clears_slow:
            melted = self.clear_slow()
        elif slow_factor is not None and slow_factor < 1.0 and slow_duration > 0.0:
            self.apply_slow(multiplier=slow_factor, duration=slow_duration)

        hit_weak_spot = attacker_can_crit_weak_spot and (zone == self.weak_spot_zone)
        final_dmg = base_damage + 5 if hit_weak_spot else base_damage
        self.hp = max(0, self.hp - final_dmg)
        self.hit_flash_timer = 0.12
        self.hurt_timer = 0.10
        self.pending_sfx.append("crit" if hit_weak_spot else "hit")

        if hit_weak_spot and self.hp > 0:
            self.rotate_weak_spot()

        killed = self.hp <= 0
        if killed:
            self.alive = False
            self.state = "death"
            self.vx = 0.0
        return DamageResult(final_dmg, 0, zone, hit_weak_spot, False, False, killed, melted)

    def update_ai(
        self,
        dt: float,
        target_box: Box,
        solids: list[Box],
        platforms: list[Box],
        world_width: float,
        frozen: bool = False,
    ) -> Optional[EnemyAttackHit]:
        self.update_status_timers(dt)
        eff_dt = dt * self.speed_scale()

        if not self.alive or frozen:
            self.vx = 0.0
            self.move_and_collide(dt, solids, platforms, world_width)
            return None

        self.weak_spot_timer -= dt
        if self.weak_spot_timer <= 0.0:
            self.rotate_weak_spot()

        if self.attack_cd > 0.0:
            self.attack_cd = max(0.0, self.attack_cd - eff_dt)
        if self.hop_cd > 0.0:
            self.hop_cd = max(0.0, self.hop_cd - eff_dt)

        dx = target_box.centerx - self.box.centerx
        dist = abs(dx)
        if self.state == "chase" and abs(dx) > 4:
            self.facing = 1 if dx >= 0 else -1

        hit: Optional[EnemyAttackHit] = None

        if self.state == "windup":
            self.vx = 0.0
            self.state_timer -= eff_dt
            if self.state_timer <= 0.0:
                self.state = "strike"
                self.state_timer = 0.14
                self.strike_dealt = False
                self.pending_sfx.append("veggie_bite")
        elif self.state == "strike":
            self.vx = self.facing * 55.0 * self.speed_scale()
            if not self.strike_dealt:
                self.strike_dealt = True
                if self.on_ground and target_box.bottom < self.y + 6.0:
                    self.vy = -195.0
                    self.on_ground = False
                hx = self.x if self.facing >= 0 else self.x - self.config.attack_range
                hit = EnemyAttackHit(
                    box=Box(hx, self.y - 28, self.w + float(self.config.attack_range), self.h + 28),
                    damage=self.config.melee_damage,  # 5 HP!
                    attacker_x=self.box.centerx,
                )
            self.state_timer -= eff_dt
            if self.state_timer <= 0.0:
                self.state = "chase"
                self.attack_cd = self.config.attack_cooldown
        else:
            if dist <= self.config.attack_range + 4 and abs(target_box.centery - self.box.centery) < 76:
                self.vx = 0.0
                if self.attack_cd <= 0.0:
                    self.state = "windup"
                    self.state_timer = self.config.attack_windup
            else:
                self.vx = self.facing * self.config.move_speed * self.speed_jitter * self.speed_scale()
                # Energetic zombie-veggie pounce hops while rushing the hero!
                if self.on_ground and self.hop_cd <= 0.0 and dist < 240.0:
                    self.vy = -238.0
                    self.on_ground = False
                    self.hop_cd = 1.15

        self.move_and_collide(dt, solids, platforms, world_width)
        return hit

    @property
    def anim_key(self) -> str:
        if not self.alive:
            return "death"
        if self.state in ("windup", "strike"):
            return "attack"
        if self.hurt_timer > 0.0:
            return "hurt"
        if not self.on_ground:
            return "jump"
        return "run"
