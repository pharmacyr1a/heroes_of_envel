"""Training Dummy monster AI with multi-hitbox anatomy (head / back / front) for Vic."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Optional

from src.data.enemies import EnemyConfig, TRAINING_DUMMY_ENHANCED, TRAINING_DUMMY_STATIC
from src.entities.actor import Actor, Box


@dataclass
class DamageResult:
    hp_damage: int
    shield_damage: int
    hit_zone: str  # "head" | "back" | "front"
    was_weak_spot: bool
    blocked_by_shield: bool
    shield_broke: bool
    killed: bool
    melted_slow: bool = False


class TrainingDummy(Actor):
    """Straw-and-iron training monster with static/enhanced phases and 3 distinct hitboxes."""

    WEAK_SPOT_ROTATION = ("head", "back")

    def __init__(self, x: float, y: float, enhanced: bool = False, initial_weak_zone: str = "head") -> None:
        cfg: EnemyConfig = TRAINING_DUMMY_ENHANCED if enhanced else TRAINING_DUMMY_STATIC
        super().__init__(x=x, y=y, w=20.0, h=34.0, max_hp=cfg.max_hp)
        self.config = cfg
        self.enhanced = enhanced
        self.facing = -1  # Faces left toward approaching player by default

        self.max_shield_hp = cfg.shield_hp
        self.shield_hp = cfg.shield_hp
        self.is_guarding = False

        # Multi-hitbox weak spot (only ONE anatomical zone is vulnerable at a time!)
        self.weak_spot_zone = initial_weak_zone if initial_weak_zone in self.WEAK_SPOT_ROTATION else "head"
        self.weak_spot_timer = 5.5

        # State machine: static | draw_sword | chase | windup | strike | guard | hurt | death
        self.state = "draw_sword" if enhanced else "static"
        self.state_timer = 0.72 if enhanced else 0.0
        self.attack_cd = 0.8
        self.guard_cd = 2.6
        self.strike_dealt = False
        self.pending_sfx: list[str] = []

    def hitboxes(self) -> Dict[str, Box]:
        """Splits the dummy into 3 real body hitboxes: head (requires jump), back (flank), front."""
        head = Box(self.x + 2.0, self.y, self.w - 4.0, 11.0)
        if self.facing >= 0:
            back = Box(self.x, self.y + 11.0, self.w * 0.48, self.h - 14.0)
            front = Box(self.x + self.w * 0.48, self.y + 11.0, self.w * 0.52, self.h - 11.0)
        else:
            front = Box(self.x, self.y + 11.0, self.w * 0.52, self.h - 11.0)
            back = Box(self.x + self.w * 0.52, self.y + 11.0, self.w * 0.48, self.h - 14.0)
        return {"head": head, "back": back, "front": front}

    def weak_spot_box(self) -> Box:
        """Returns the bounding box of the currently active vulnerable zone."""
        return self.hitboxes()[self.weak_spot_zone]

    def rotate_weak_spot(self) -> None:
        idx = self.WEAK_SPOT_ROTATION.index(self.weak_spot_zone)
        self.weak_spot_zone = self.WEAK_SPOT_ROTATION[(idx + 1) % len(self.WEAK_SPOT_ROTATION)]
        self.weak_spot_timer = 5.5

    def resolve_hit_zone(
        self,
        hit_box: Box,
        attacker_x: Optional[float] = None,
        prefer_weak: bool = False,
    ) -> str:
        """Determines which anatomical hitbox was struck ('head', 'back', or 'front')."""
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
        if attacker_x is not None:
            return "back" if is_behind else "front"
        # Fallback when attacker_x isn't supplied: check pure box overlap
        if hit_box.intersects(zones["back"]) and not hit_box.intersects(zones["front"]):
            return "back"
        return "front"

    def can_attack_now(self) -> bool:
        """Cannot attack while guarding with its shield."""
        if not self.alive or not self.config.can_attack:
            return False
        if self.is_guarding or self.state in ("static", "draw_sword", "guard", "death"):
            return False
        return self.attack_cd <= 0.0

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
        elif slow_factor is not None:
            self.apply_slow(multiplier=slow_factor, duration=slow_duration)

        # Shield protects frontal & head attacks while guarding (flanking behind bypasses shield!)
        if self.is_guarding and self.shield_hp > 0 and zone != "back":
            absorbed = min(self.shield_hp, base_damage)
            self.shield_hp -= absorbed
            overflow = base_damage - absorbed
            broke = self.shield_hp <= 0
            if broke:
                self.shield_hp = 0
                self.is_guarding = False
                self.state = "chase"
                self.state_timer = 0.0
                self.pending_sfx.append("shield_break")
            else:
                self.pending_sfx.append("shield_block")

            self.hit_flash_timer = 0.10
            if overflow <= 0:
                return DamageResult(0, absorbed, zone, False, True, broke, False, melted)
            base_damage = overflow
        else:
            absorbed = 0
            broke = False

        # Weak-spot x2 multiplier applies ONLY for Vic AND ONLY when striking the active weak hitbox!
        hit_weak_spot = attacker_can_crit_weak_spot and (zone == self.weak_spot_zone)
        final_dmg = base_damage + 5 if hit_weak_spot else base_damage

        self.hp = max(0, self.hp - final_dmg)
        self.hit_flash_timer = 0.14
        self.hurt_timer = 0.14
        self.pending_sfx.append("crit" if hit_weak_spot else "hit")

        if hit_weak_spot and self.hp > 0:
            # Shift weak spot to another body zone after a crit so Vic keeps moving & jumping!
            self.rotate_weak_spot()

        killed = self.hp <= 0
        if killed:
            self.alive = False
            self.is_guarding = False
            self.state = "death"
            self.vx = 0.0
        elif self.enhanced and self.state == "chase" and self.shield_hp > 0 and self.guard_cd <= 0.6:
            self._enter_guard()

        return DamageResult(
            hp_damage=final_dmg,
            shield_damage=absorbed,
            hit_zone=zone,
            was_weak_spot=hit_weak_spot,
            blocked_by_shield=absorbed > 0 and final_dmg == 0,
            shield_broke=broke,
            killed=killed,
            melted_slow=melted,
        )

    def _enter_guard(self) -> None:
        if self.shield_hp <= 0 or not self.config.can_guard:
            return
        self.is_guarding = True
        self.state = "guard"
        self.state_timer = 1.65
        self.guard_cd = 4.2
        self.vx = 0.0

    def update_ai(
        self,
        dt: float,
        target_box: Box,
        solids: list[Box],
        platforms: list[Box],
        world_width: float,
        frozen: bool = False,
    ) -> Optional[Box]:
        """Updates dummy AI. Returns an active enemy melee hitbox on the strike frame, else None."""
        self.update_status_timers(dt)
        eff_dt = dt * self.speed_scale()

        if not self.alive:
            self.vx = 0.0
            self.move_and_collide(dt, solids, platforms, world_width)
            return None

        if frozen or not self.enhanced:
            self.vx = 0.0
            self.move_and_collide(dt, solids, platforms, world_width)
            return None

        # Periodically shift weak spot on enhanced dummies so combat stays dynamic
        self.weak_spot_timer -= dt
        if self.weak_spot_timer <= 0.0:
            self.rotate_weak_spot()

        if self.attack_cd > 0.0:
            self.attack_cd = max(0.0, self.attack_cd - eff_dt)
        if self.guard_cd > 0.0:
            self.guard_cd = max(0.0, self.guard_cd - dt)

        dx = target_box.centerx - self.box.centerx
        dist = abs(dx)
        # Only turn to face player during chase/draw_sword (not mid-swing/guard, so Vic can flank!)
        if self.state in ("chase", "draw_sword") and abs(dx) > 4:
            self.facing = 1 if dx >= 0 else -1

        melee_hitbox: Optional[Box] = None

        if self.state == "draw_sword":
            self.vx = 0.0
            self.state_timer -= dt
            if self.state_timer <= 0.0:
                self.state = "chase"
        elif self.state == "guard":
            self.vx = 0.0
            self.is_guarding = self.shield_hp > 0
            self.state_timer -= dt
            if self.state_timer <= 0.0 or self.shield_hp <= 0:
                self.is_guarding = False
                self.state = "chase"
        elif self.state == "windup":
            self.vx = 0.0
            self.state_timer -= eff_dt
            if self.state_timer <= 0.0:
                self.state = "strike"
                self.state_timer = 0.24
                self.strike_dealt = False
                self.pending_sfx.append("melee")
        elif self.state == "strike":
            self.vx = 0.0
            if not self.strike_dealt:
                self.strike_dealt = True
                # Full vertical sword arc starting from body center -> hits jumping heroes right in front/above!
                hx = self.x + self.w * 0.35 if self.facing >= 0 else self.x - self.config.attack_range
                melee_hitbox = Box(hx, self.y - 26, float(self.config.attack_range) + self.w * 0.65, self.h + 24)
            self.state_timer -= eff_dt
            if self.state_timer <= 0.0:
                self.state = "chase"
                self.attack_cd = self.config.attack_cooldown
        else:
            self.is_guarding = False
            if self.shield_hp > 0 and self.guard_cd <= 0.0 and dist < 95:
                self._enter_guard()
            elif dist <= self.config.attack_range + 4 and abs(target_box.centery - self.box.centery) < 78:
                self.vx = 0.0
                if self.can_attack_now():
                    self.state = "windup"
                    self.state_timer = self.config.attack_windup
            else:
                self.vx = self.facing * self.config.move_speed * self.speed_scale()

        self.move_and_collide(dt, solids, platforms, world_width)
        return melee_hitbox

    @property
    def anim_key(self) -> str:
        no_shield = self.shield_hp <= 0
        if not self.alive:
            return "death"
        if self.state == "static":
            return "static"
        if self.state == "draw_sword":
            return "draw"
        if self.state == "guard":
            return "guard"
        if self.state in ("windup", "strike"):
            return "attack_noshield" if no_shield else "attack"
        if self.hurt_timer > 0.0:
            return "hurt"
        return "walk_noshield" if no_shield else "walk"
