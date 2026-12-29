"""Level 2 (Sewers) enemies: fast latching Robo-Rat and tongue-whipping Shadow Lizard."""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Dict, Optional, Tuple

from src.core.settings import GRAVITY
from src.data.enemies import ROBO_RAT_CFG, SHADOW_LIZARD_CFG
from src.entities.actor import Actor, Box
from src.entities.enemy import DamageResult


@dataclass
class EnemyAttackHit:
    box: Box
    damage: int
    attacker_x: float
    is_latch_bite: bool = False
    is_tongue: bool = False
    hit_side_override: Optional[str] = None


def _floor_platforms(solids: list[Box]) -> list[Box]:
    """Returns walkable floor/platform solids (excluding full-height side boundary walls)."""
    return [s for s in solids if s.top > 40]


def _supporting_platform(actor: Actor, solids: list[Box]) -> Optional[Box]:
    """Finds the platform currently supporting the actor's feet."""
    feet_y = actor.y + actor.h
    best: Optional[Box] = None
    for s in _floor_platforms(solids):
        if abs(s.top - feet_y) <= 6.0 and actor.x + actor.w > s.left + 1 and actor.x < s.right - 1:
            best = s
            break
    return best


def _platform_across_gap(cur_plat: Box, direction: int, solids: list[Box], max_gap: float = 95.0) -> Optional[Box]:
    """Finds a landing platform across a gap in the given horizontal direction."""
    best: Optional[Box] = None
    best_dist = max_gap + 1.0
    for s in _floor_platforms(solids):
        if s is cur_plat:
            continue
        if direction > 0 and s.left >= cur_plat.right - 2:
            gap = s.left - cur_plat.right
            if 0 <= gap < best_dist:
                best_dist = gap
                best = s
        elif direction < 0 and s.right <= cur_plat.left + 2:
            gap = cur_plat.left - s.right
            if 0 <= gap < best_dist:
                best_dist = gap
                best = s
    return best


def _smart_platform_chase(
    actor: Actor,
    desired_vx: float,
    target_box: Box,
    solids: list[Box],
    jump_state: dict,
) -> float:
    """Keeps Sewer enemies smart: stops safely at ledges or commits to a clean arc jump across gaps."""
    if jump_state["active"]:
        if actor.on_ground and actor.vy >= 0:
            jump_state["active"] = False
        else:
            # Stay committed horizontally until landing cleanly on the next platform!
            return jump_state["dir"] * jump_state["vx"]

    if not actor.on_ground or abs(desired_vx) < 1.0:
        return desired_vx

    cur = _supporting_platform(actor, solids)
    if cur is None:
        return desired_vx

    direction = 1 if desired_vx > 0 else -1
    at_edge = (direction > 0 and actor.x + actor.w >= cur.right - 6.0) or (
        direction < 0 and actor.x <= cur.left + 6.0
    )
    if not at_edge:
        return desired_vx

    # Check if there is a reachable platform across the gap AND the player is over there!
    landing = _platform_across_gap(cur, direction, solids)
    player_across = (direction > 0 and target_box.centerx > cur.right + 4.0) or (
        direction < 0 and target_box.centerx < cur.left - 4.0
    )
    if landing is not None and player_across:
        gap_w = (landing.left - cur.right) if direction > 0 else (cur.left - landing.right)
        # Committed arc jump sized to reliably clear the gap even when chilled!
        jump_vx = max(124.0, (gap_w + actor.w + 26.0) / 0.62)
        actor.vy = -278.0
        actor.on_ground = False
        jump_state["active"] = True
        jump_state["dir"] = direction
        jump_state["vx"] = jump_vx
        return direction * jump_vx

    # Otherwise brake safely at the platform edge — never walk into the sewer water!
    return 0.0


class RoboRat(Actor):
    """Fast 10 HP gear-wheel robo-rat: 5 dmg close bite, can latch onto player (5 dmg/sec + root)."""

    WEAK_SPOT_ROTATION = ("head", "back")
    is_robot: bool = True

    def __init__(self, x: float, y: float, initial_weak_zone: str = "head") -> None:
        super().__init__(x=x, y=y, w=24.0, h=22.0, max_hp=ROBO_RAT_CFG.max_hp)
        self.config = ROBO_RAT_CFG
        self.sprite_kind = "rat"
        self.max_shield_hp = 0
        self.shield_hp = 0
        self.is_guarding = False

        self.weak_spot_zone = initial_weak_zone if initial_weak_zone in self.WEAK_SPOT_ROTATION else "head"
        self.weak_spot_timer = 5.0

        # States: chase | windup | strike | latched | death
        self.state = "chase"
        self.state_timer = 0.0
        self.attack_cd = 0.55
        self.latch_cd = 2.4
        self.latch_dps_timer = 0.0
        self.latched_side = 1  # side of player rat clings to
        self.strike_dealt = False
        self._jump_state = {"active": False, "dir": 1, "vx": 0.0}
        self.pending_sfx: list[str] = []

    @property
    def is_latched(self) -> bool:
        return self.alive and self.state == "latched"

    def hitboxes(self) -> Dict[str, Box]:
        head = Box(self.x + 2.0, self.y, self.w - 4.0, 9.0)
        if self.facing >= 0:
            back = Box(self.x, self.y + 9.0, self.w * 0.5, self.h - 9.0)
            front = Box(self.x + self.w * 0.5, self.y + 9.0, self.w * 0.5, self.h - 9.0)
        else:
            front = Box(self.x, self.y + 9.0, self.w * 0.5, self.h - 9.0)
            back = Box(self.x + self.w * 0.5, self.y + 9.0, self.w * 0.5, self.h - 9.0)
        return {"head": head, "back": back, "front": front}

    def weak_spot_box(self) -> Box:
        return self.hitboxes()[self.weak_spot_zone]

    def rotate_weak_spot(self) -> None:
        idx = self.WEAK_SPOT_ROTATION.index(self.weak_spot_zone)
        self.weak_spot_zone = self.WEAK_SPOT_ROTATION[(idx + 1) % len(self.WEAK_SPOT_ROTATION)]
        self.weak_spot_timer = 5.0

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
        elif slow_factor is not None:
            self.apply_slow(multiplier=slow_factor, duration=slow_duration)

        hit_weak_spot = attacker_can_crit_weak_spot and (zone == self.weak_spot_zone)
        final_dmg = base_damage + 5 if hit_weak_spot else base_damage
        self.hp = max(0, self.hp - final_dmg)
        self.hit_flash_timer = 0.14
        self.hurt_timer = 0.12
        self.pending_sfx.append("crit" if hit_weak_spot else "hit")

        if hit_weak_spot and self.hp > 0:
            self.rotate_weak_spot()

        killed = self.hp <= 0
        if killed:
            self.alive = False
            self.state = "death"
            self.vx = 0.0
        return DamageResult(final_dmg, 0, zone, hit_weak_spot, False, False, killed, melted)

    def latch_onto(self, player_box: Box) -> None:
        self.state = "latched"
        self.latched_side = 1 if self.box.centerx >= player_box.centerx else -1
        self.latch_dps_timer = 0.65  # First 5-HP tick soon after latching, then every 1.0s
        self.vx = 0.0
        self.vy = 0.0
        self.pending_sfx.append("rat_bite")

    def update_ai(
        self,
        dt: float,
        target_box: Box,
        solids: list[Box],
        platforms: list[Box],
        world_width: float,
        frozen: bool = False,
        can_latch_more: bool = True,
    ) -> Optional[EnemyAttackHit]:
        self.update_status_timers(dt)
        eff_dt = dt * self.speed_scale()

        if not self.alive:
            self.vx = 0.0
            self.move_and_collide(dt, solids, platforms, world_width)
            return None

        if frozen:
            self.vx = 0.0
            self.move_and_collide(dt, solids, platforms, world_width)
            return None

        self.weak_spot_timer -= dt
        if self.weak_spot_timer <= 0.0:
            self.rotate_weak_spot()

        # Latched onto player: clings tightly, roots player, deals 5 HP/sec until killed!
        if self.state == "latched":
            self.x = target_box.centerx + (4.0 if self.latched_side > 0 else -self.w - 4.0)
            self.y = target_box.bottom - self.h
            self.facing = -self.latched_side
            self.latch_dps_timer -= eff_dt
            if self.latch_dps_timer <= 0.0:
                self.latch_dps_timer += 1.0  # 5 HP per second!
                self.pending_sfx.append("rat_bite")
                return EnemyAttackHit(
                    box=target_box,
                    damage=5,
                    attacker_x=self.box.centerx,
                    is_latch_bite=True,
                )
            return None

        if self.attack_cd > 0.0:
            self.attack_cd = max(0.0, self.attack_cd - eff_dt)
        if self.latch_cd > 0.0:
            self.latch_cd = max(0.0, self.latch_cd - dt)

        dx = target_box.centerx - self.box.centerx
        dist = abs(dx)
        if self.state == "chase" and abs(dx) > 3:
            self.facing = 1 if dx >= 0 else -1

        hit: Optional[EnemyAttackHit] = None

        if self.state == "windup":
            self.vx = 0.0
            self.state_timer -= eff_dt
            if self.state_timer <= 0.0:
                self.state = "strike"
                self.state_timer = 0.18
                self.strike_dealt = False
                self.pending_sfx.append("rat_bite")
        elif self.state == "strike":
            self.vx = 0.0
            if not self.strike_dealt:
                self.strike_dealt = True
                # Pounce upward if player tries to jump-cheese right above the rat!
                if self.on_ground and target_box.bottom < self.y + 6.0:
                    self.vy = -190.0
                    self.on_ground = False
                hx = self.x if self.facing >= 0 else self.x - self.config.attack_range
                hit = EnemyAttackHit(
                    box=Box(hx, self.y - 30, self.w + float(self.config.attack_range), self.h + 30),
                    damage=self.config.melee_damage,
                    attacker_x=self.box.centerx,
                    is_latch_bite=(can_latch_more and self.latch_cd <= 0.0),
                )
                if hit.is_latch_bite:
                    self.latch_cd = 5.0
            self.state_timer -= eff_dt
            if self.state_timer <= 0.0:
                self.state = "chase"
                self.attack_cd = self.config.attack_cooldown
        else:
            # Fast chase + smart gap-jumping across sewer platforms!
            if dist <= self.config.attack_range + 4 and abs(target_box.centery - self.box.centery) < 74:
                self.vx = 0.0
                if self.attack_cd <= 0.0:
                    self.state = "windup"
                    self.state_timer = self.config.attack_windup
            else:
                desired_vx = self.facing * self.config.move_speed * self.speed_scale()
                self.vx = _smart_platform_chase(self, desired_vx, target_box, solids, self._jump_state)

        self.move_and_collide(dt, solids, platforms, world_width)
        return hit

    def _gap_ahead(self, solids: list[Box]) -> bool:
        probe_x = self.x + self.w + 6 if self.facing > 0 else self.x - 6
        probe = Box(probe_x, self.y + self.h + 2, 4, 8)
        return not any(probe.intersects(s) for s in solids)

    @property
    def anim_key(self) -> str:
        if not self.alive:
            return "death"
        if self.state == "latched":
            return "latch"
        if self.state in ("windup", "strike"):
            return "attack"
        if self.hurt_timer > 0.0:
            return "hurt"
        return "run"


class ShadowLizard(Actor):
    """25 HP Sewer mini-boss: drops from ceiling, 10 dmg close strike, 10 dmg long red whip-tongue,
    collapses at 0 HP -> gets right back up -> speaks -> flees!
    """

    WEAK_SPOT_ROTATION = ("head", "back")
    is_robot: bool = False

    def __init__(
        self,
        x: float,
        y: float,
        power_mult: float = 1.0,
        enable_stealth_clones: bool = False,
        is_illusion_clone: bool = False,
    ) -> None:
        from dataclasses import replace

        pm = max(1.0, float(power_mult))
        cfg = (
            SHADOW_LIZARD_CFG
            if pm <= 1.01
            else replace(
                SHADOW_LIZARD_CFG,
                max_hp=int(round(SHADOW_LIZARD_CFG.max_hp * pm)),
                move_speed=SHADOW_LIZARD_CFG.move_speed * pm,
                melee_damage=int(round(SHADOW_LIZARD_CFG.melee_damage * pm)),
                attack_cooldown=max(0.38, SHADOW_LIZARD_CFG.attack_cooldown / pm),
                attack_windup=max(0.20, SHADOW_LIZARD_CFG.attack_windup / pm),
            )
        )
        super().__init__(x=x, y=y, w=32.0, h=36.0, max_hp=cfg.max_hp)
        self.config = cfg
        self.power_mult = pm
        self.enable_stealth_clones = bool(enable_stealth_clones) and not bool(is_illusion_clone)
        self.is_illusion_clone = bool(is_illusion_clone)
        self.stealth_timer = 0.0
        self.stealth_cd = 2.6 if self.enable_stealth_clones else 9999.0
        self.clone_cd = 3.2 if self.enable_stealth_clones else 9999.0
        self.pending_clones: list[ShadowLizard] = []
        self._clone_rng = __import__("random").Random(2219 + int(x))
        self.sprite_kind = "lizard"
        self.max_shield_hp = 0
        self.shield_hp = 0
        self.is_guarding = False
        self.facing = -1

        self.weak_spot_zone = "head"
        self.weak_spot_timer = 5.5

        # States: drop | chase | bite_windup | bite_strike | tongue_windup | tongue_strike
        #         | collapse | getup | taunt | flee | fled
        self.state = "chase" if self.is_illusion_clone else "drop"
        self.state_timer = 0.0
        self.attack_cd = 0.9 / pm
        self.tongue_cd = 2.4 / pm
        self.jump_cd = 0.0
        self.tongue_range = int(round(98 * min(1.45, pm)))  # Longer whip-tongue when empowered!
        self.strike_dealt = False
        self.active_tongue_line: Optional[Tuple[Tuple[float, float], Tuple[float, float]]] = None
        self.taunt_triggered = False
        self.fled_done = False
        self._jump_state = {"active": False, "dir": 1, "vx": 0.0}
        self.pending_sfx: list[str] = []

    def hitboxes(self) -> Dict[str, Box]:
        head = Box(self.x + 4.0, self.y, self.w - 8.0, 12.0)
        if self.facing >= 0:
            back = Box(self.x, self.y + 12.0, self.w * 0.48, self.h - 12.0)
            front = Box(self.x + self.w * 0.48, self.y + 12.0, self.w * 0.52, self.h - 12.0)
        else:
            front = Box(self.x, self.y + 12.0, self.w * 0.52, self.h - 12.0)
            back = Box(self.x + self.w * 0.52, self.y + 12.0, self.w * 0.48, self.h - 12.0)
        return {"head": head, "back": back, "front": front}

    def weak_spot_box(self) -> Box:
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

    @property
    def is_stealth_invisible(self) -> bool:
        return self.stealth_timer > 0.0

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
        if not self.alive or self.state in ("collapse", "getup", "taunt", "flee", "fled"):
            return DamageResult(0, 0, "front", False, False, False, False, False)

        # Level 22 Illusion Clone: evaporates instantaneously on ANY hit!
        if self.is_illusion_clone:
            self.hp = 0
            self.alive = False
            self.state = "fled"
            self.active_tongue_line = None
            self.pending_sfx.append("hit")
            return DamageResult(0, 0, "front", False, False, False, True, False)

        # Getting hit breaks Salamander's stealth (just like Kira!)
        self.stealth_timer = 0.0

        zone = self.resolve_hit_zone(hit_box, attacker_x=attacker_x, prefer_weak=attacker_can_crit_weak_spot)
        melted = False
        if clears_slow:
            melted = self.clear_slow()
        elif slow_factor is not None:
            self.apply_slow(multiplier=slow_factor, duration=slow_duration)

        hit_weak_spot = attacker_can_crit_weak_spot and (zone == self.weak_spot_zone)
        final_dmg = base_damage + 5 if hit_weak_spot else base_damage
        self.hp = max(0, self.hp - final_dmg)
        self.hit_flash_timer = 0.14
        self.hurt_timer = 0.12
        self.pending_sfx.append("crit" if hit_weak_spot else "hit")

        if hit_weak_spot and self.hp > 0:
            self.rotate_weak_spot()

        defeated_now = self.hp <= 0
        if defeated_now:
            # Does NOT disappear! Collapses -> immediately gets up -> speaks -> flees!
            self.state = "collapse"
            self.state_timer = 0.72
            self.vx = 0.0
            self.active_tongue_line = None
            self.clear_slow()
        return DamageResult(final_dmg, 0, zone, hit_weak_spot, False, False, defeated_now, melted)

    def start_flee(self) -> None:
        self.state = "flee"
        self.facing = 1
        self.vy = -210.0
        self.on_ground = False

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
        self.active_tongue_line = None

        if self.state == "fled":
            self.alive = False
            return None

        # Scripted defeat sequence: collapse -> immediately get up -> taunt -> flee!
        if self.state == "collapse":
            self.vx = 0.0
            self.move_and_collide(dt, solids, platforms, world_width)
            self.state_timer -= dt
            if self.state_timer <= 0.0:
                self.state = "getup"
                self.state_timer = 0.55
            return None

        if self.state == "getup":
            self.vx = 0.0
            self.facing = 1 if target_box.centerx >= self.box.centerx else -1
            self.move_and_collide(dt, solids, platforms, world_width)
            self.state_timer -= dt
            if self.state_timer <= 0.0:
                self.state = "taunt"
                self.taunt_triggered = True
            return None

        if self.state == "taunt":
            self.vx = 0.0
            self.move_and_collide(dt, solids, platforms, world_width)
            return None

        if self.state == "flee":
            self.vx = 230.0
            self.x += self.vx * dt
            self.vy += 680.0 * dt
            self.y += self.vy * dt
            if self.y > 165.0:
                self.y = 165.0
                self.vy = -195.0
            if self.x > world_width + 30:
                self.state = "fled"
                self.fled_done = True
                self.alive = False
            return None

        if frozen:
            self.vx = 0.0
            self.move_and_collide(dt, solids, platforms, world_width)
            return None

        if self.state == "drop":
            self.vx = 0.0
            self.move_and_collide(dt, solids, platforms, world_width)
            if self.on_ground:
                self.state = "chase"
                self.pending_sfx.append("lizard_drop")
            return None

        self.weak_spot_timer -= dt
        if self.weak_spot_timer <= 0.0:
            self.rotate_weak_spot()

        if self.attack_cd > 0.0:
            self.attack_cd = max(0.0, self.attack_cd - eff_dt)
        if self.tongue_cd > 0.0:
            self.tongue_cd = max(0.0, self.tongue_cd - eff_dt)
        if self.jump_cd > 0.0:
            self.jump_cd = max(0.0, self.jump_cd - dt)
        if self.stealth_timer > 0.0:
            self.stealth_timer = max(0.0, self.stealth_timer - dt)
        if self.enable_stealth_clones:
            if self.stealth_cd > 0.0 and self.stealth_timer <= 0.0:
                self.stealth_cd = max(0.0, self.stealth_cd - dt)
            if self.clone_cd > 0.0:
                self.clone_cd = max(0.0, self.clone_cd - dt)
            # Trigger Kira-style invisibility!
            if self.stealth_cd <= 0.0 and self.state == "chase":
                self.stealth_timer = 3.4
                self.stealth_cd = 7.8
                self.pending_sfx.append("jump")
            # Summon a swarm of identical illusion clones (visually indistinguishable, 0 dmg, vanish on hit!)
            if self.clone_cd <= 0.0 and self.state == "chase":
                self.clone_cd = 9.2
                self.stealth_timer = max(self.stealth_timer, 2.8)
                offsets = (-145.0, -78.0, -28.0, 56.0, 128.0)
                for ox in offsets:
                    cx = max(86.0, min(world_width - 118.0, self.x + ox))
                    cl = ShadowLizard(cx, self.y, power_mult=self.power_mult, is_illusion_clone=True)
                    cl.facing = 1 if target_box.centerx >= cl.box.centerx else -1
                    cl.vy = -120.0
                    cl.on_ground = False
                    cl.attack_cd = self._clone_rng.uniform(0.3, 1.0)
                    cl.tongue_cd = self._clone_rng.uniform(0.8, 2.2)
                    self.pending_clones.append(cl)
                self.pending_sfx.append("karkinos_roar")

        dx = target_box.centerx - self.box.centerx
        dist = abs(dx)
        if self.state == "chase" and abs(dx) > 4:
            self.facing = 1 if dx >= 0 else -1

        hit: Optional[EnemyAttackHit] = None

        if self.state == "bite_windup":
            self.vx = 0.0
            self.state_timer -= eff_dt
            if self.state_timer <= 0.0:
                self.state = "bite_strike"
                self.state_timer = 0.22
                self.strike_dealt = False
                self.pending_sfx.append("melee")
        elif self.state == "bite_strike":
            self.vx = 0.0
            if not self.strike_dealt:
                self.strike_dealt = True
                self.stealth_timer = 0.0  # Attacking breaks stealth (just like Kira!)
                if not self.is_illusion_clone:
                    hx = self.x + self.w * 0.3 if self.facing >= 0 else self.x - self.config.attack_range
                    hit = EnemyAttackHit(
                        box=Box(hx, self.y - 28, float(self.config.attack_range) + self.w * 0.7, self.h + 26),
                        damage=self.config.melee_damage,
                        attacker_x=self.box.centerx,
                    )
            self.state_timer -= eff_dt
            if self.state_timer <= 0.0:
                self.state = "chase"
                self.attack_cd = self.config.attack_cooldown
        elif self.state == "tongue_windup":
            self.vx = 0.0
            self.state_timer -= eff_dt
            if self.state_timer <= 0.0:
                self.state = "tongue_strike"
                self.state_timer = 0.26
                self.strike_dealt = False
                self.pending_sfx.append("tongue_whip")
        elif self.state == "tongue_strike":
            self.vx = 0.0
            mouth_x = self.x + self.w - 2 if self.facing >= 0 else self.x + 2
            mouth_y = self.y + 12.0
            tip_x = mouth_x + self.facing * self.tongue_range
            aim_y = max(mouth_y - 36.0, min(mouth_y + 12.0, target_box.centery))
            self.active_tongue_line = ((mouth_x, mouth_y), (tip_x, aim_y))
            if not self.strike_dealt:
                self.strike_dealt = True
                self.stealth_timer = 0.0  # Attacking breaks stealth (just like Kira!)
                if not self.is_illusion_clone:
                    tx = mouth_x if self.facing >= 0 else tip_x
                    top_y = min(mouth_y, aim_y) - 8.0
                    hit_h = abs(aim_y - mouth_y) + 16.0
                    hit = EnemyAttackHit(
                        box=Box(tx, top_y, float(self.tongue_range), hit_h),
                        damage=self.config.melee_damage,  # Scales cleanly with power_mult!
                        attacker_x=self.box.centerx,
                        is_tongue=True,
                    )
            self.state_timer -= eff_dt
            if self.state_timer <= 0.0:
                self.state = "chase"
                self.tongue_cd = 3.2
                self.attack_cd = 0.85
        else:
            # Multi-floor navigation (Levels 14 & 22): climb up via stepping platforms & drop down cleanly!
            navigating_tiers = False
            on_elevated = any(
                abs(self.box.bottom - p.top) <= 4.0 and self.box.right > p.left + 2 and self.box.left < p.right - 2
                for p in platforms
            )
            has_solid_below = any(
                s.top > self.box.bottom + 8.0 and s.left <= self.box.centerx <= s.right
                for s in solids
            )

            if platforms and not self.on_ground and self._jump_state.get("active"):
                # Keep forward momentum mid-leap onto target platform!
                navigating_tiers = True
                self.vx = self._jump_state["dir"] * self._jump_state["vx"]
                self.facing = self._jump_state["dir"]
            elif self.on_ground:
                self._jump_state["active"] = False
                if platforms and target_box.bottom < self.box.bottom - 18.0:
                    # Target is ABOVE -> route via nearest reachable step-up platform (10..66px higher)!
                    climbable = [
                        p for p in platforms
                        if 10.0 <= (self.box.bottom - p.top) <= 66.0
                    ]
                    if climbable:
                        navigating_tiers = True
                        best_p = min(
                            climbable,
                            key=lambda p: abs(p.centerx - self.box.centerx) + 0.45 * abs(p.centerx - target_box.centerx),
                        )
                        if self.box.centerx < best_p.left:
                            edge_dist = best_p.left - self.box.centerx
                            land_x = best_p.left + min(24.0, best_p.w * 0.45)
                        elif self.box.centerx > best_p.right:
                            edge_dist = self.box.centerx - best_p.right
                            land_x = best_p.right - min(24.0, best_p.w * 0.45)
                        else:
                            edge_dist = 0.0
                            land_x = self.box.centerx

                        max_launch_gap = 72.0 if on_elevated else 42.0
                        if self.jump_cd <= 0.0 and edge_dist <= max_launch_gap:
                            vy0 = -325.0
                            rise_h = self.box.bottom - best_p.top
                            peak_h = (vy0 * vy0) / (2.0 * GRAVITY)
                            t_up = -vy0 / GRAVITY
                            t_down = math.sqrt(max(0.01, 2.0 * max(1.0, peak_h - rise_h) / GRAVITY))
                            t_flight = t_up + t_down
                            dx_land = land_x - self.box.centerx
                            jdir = 1 if dx_land >= 0 else -1
                            jvx = max(0.0, min(220.0, abs(dx_land) / max(0.24, t_flight)))
                            self.vy = vy0
                            self.on_ground = False
                            self.vx = jdir * jvx
                            if abs(dx_land) > 4.0:
                                self.facing = jdir
                            self.jump_cd = 0.42
                            self._jump_state = {"active": True, "dir": jdir, "vx": jvx}
                        else:
                            # Sprint purposefully toward the step-up platform without oscillating under the player!
                            move_dir = 1 if land_x >= self.box.centerx else -1
                            self.facing = move_dir
                            self.vx = move_dir * self.config.move_speed * self.speed_scale()
                elif platforms and on_elevated and target_box.bottom > self.box.bottom + 20.0 and has_solid_below:
                    # Target is BELOW on Floor 1 while Salamander is on an elevated platform -> drop right down!
                    navigating_tiers = True
                    self.y += 4.5
                    self.vy = 55.0
                    self.on_ground = False
                    drop_dir = 1 if dx >= 0 else -1
                    self.facing = drop_dir
                    self.vx = drop_dir * min(160.0, self.config.move_speed * 0.65 * self.speed_scale())

            if not navigating_tiers:
                # Attack only when vertically reachable on the same tier (never spin/whiff beneath another floor!)
                vert_diff = abs(target_box.centery - self.box.centery)
                same_tier = vert_diff < (44.0 if platforms else 78.0)
                if 36 <= dist <= self.tongue_range and same_tier and self.tongue_cd <= 0.0:
                    self.vx = 0.0
                    self.state = "tongue_windup"
                    self.state_timer = 0.48
                elif dist <= self.config.attack_range + 6 and same_tier:
                    self.vx = 0.0
                    if self.attack_cd <= 0.0:
                        self.state = "bite_windup"
                        self.state_timer = self.config.attack_windup
                else:
                    desired_vx = self.facing * self.config.move_speed * self.speed_scale()
                    if platforms:
                        # On multi-tier arenas with solid ground beneath, chase directly across platforms & floor!
                        self.vx = desired_vx
                    else:
                        self.vx = _smart_platform_chase(self, desired_vx, target_box, solids, self._jump_state)

        self.move_and_collide(dt, solids, platforms, world_width)
        return hit

    def _gap_ahead(self, solids: list[Box]) -> bool:
        probe_x = self.x + self.w + 8 if self.facing > 0 else self.x - 8
        probe = Box(probe_x, self.y + self.h + 2, 4, 8)
        return not any(probe.intersects(s) for s in solids)

    @property
    def anim_key(self) -> str:
        if self.state == "collapse":
            return "collapse"
        if self.state == "getup":
            return "getup"
        if self.state == "flee":
            return "flee"
        if self.state in ("tongue_windup", "tongue_strike"):
            return "tongue"
        if self.state in ("bite_windup", "bite_strike"):
            return "bite"
        if self.hurt_timer > 0.0:
            return "hurt"
        if self.state == "taunt" or abs(self.vx) < 4.0:
            return "idle"
        return "walk"
