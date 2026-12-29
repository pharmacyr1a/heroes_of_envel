"""Reusable Morgart Robot Soldier (50 HP + 25 HP energy shield, fast close melee 10 dmg)."""

from __future__ import annotations

import math
from typing import Dict, Optional

from src.core.settings import GRAVITY
from src.data.enemies import MORGART_ROBOT_CFG
from src.entities.actor import Actor, Box
from src.entities.enemy import DamageResult
from src.entities.projectile import Projectile
from src.entities.sewer_enemies import EnemyAttackHit, _platform_across_gap, _supporting_platform


class MorgartRobot(Actor):
    """Core recurring enemy across Envel levels:
    50 HP, 25 HP cyan shield (cannot attack while guarding), medium speed,
    below-average reach, faster-than-average melee dealing 10 HP.
    """

    WEAK_SPOT_ROTATION = ("head", "back")
    is_robot: bool = True

    def __init__(
        self,
        x: float,
        y: float,
        initial_weak_zone: str = "head",
        fireballs_left: int = 0,
        infinite_fireballs: bool = False,
        fireball_cooldown: float = 2.6,
    ) -> None:
        super().__init__(x=x, y=y, w=24.0, h=42.0, max_hp=MORGART_ROBOT_CFG.max_hp)
        self.config = MORGART_ROBOT_CFG
        self.sprite_kind = "robot"
        self.max_shield_hp = self.config.shield_hp
        self.shield_hp = self.config.shield_hp
        self.is_guarding = False
        self.fireballs_left = max(0, int(fireballs_left))
        self.infinite_fireballs = bool(infinite_fireballs)
        self.fireball_cooldown = float(fireball_cooldown)
        self.fireball_cd = 1.6
        self.fired_projectiles: list[Projectile] = []

        self.weak_spot_zone = initial_weak_zone if initial_weak_zone in self.WEAK_SPOT_ROTATION else "head"
        self.weak_spot_timer = 5.0

        # States: chase | windup | strike | death (guarding shield runs concurrently so robot CAN attack with shield up!)
        self.state = "chase"
        self.state_timer = 0.0
        self.attack_cd = 0.6
        self.guard_cd = 2.8
        self.guard_timer = 0.0
        self.jump_cd = 0.0
        self.strike_dealt = False
        self.pending_sfx: list[str] = []
        self._jump = {"active": False, "dir": 1, "vx": 0.0}

    def hitboxes(self) -> Dict[str, Box]:
        head = Box(self.x + 3.0, self.y, self.w - 6.0, 14.0)
        if self.facing >= 0:
            back = Box(self.x, self.y + 14.0, self.w * 0.48, self.h - 14.0)
            front = Box(self.x + self.w * 0.48, self.y + 14.0, self.w * 0.52, self.h - 14.0)
        else:
            front = Box(self.x, self.y + 14.0, self.w * 0.52, self.h - 14.0)
            back = Box(self.x + self.w * 0.52, self.y + 14.0, self.w * 0.48, self.h - 14.0)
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

    def can_attack_now(self) -> bool:
        """v0.13.1: Morgart Robots CAN attack even while their shield is open (unlike Art!)."""
        if not self.alive or self.state == "death":
            return False
        return self.attack_cd <= 0.0

    def _enter_guard(self) -> None:
        if self.shield_hp <= 0:
            return
        self.is_guarding = True
        self.guard_timer = 2.0
        self.guard_cd = 4.4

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
        is_behind = False
        if attacker_x is not None:
            is_behind = (attacker_x < self.box.centerx and self.facing > 0) or (
                attacker_x > self.box.centerx and self.facing < 0
            )
        melted = False
        if clears_slow:
            melted = self.clear_slow()
        elif slow_factor is not None:
            self.apply_slow(multiplier=slow_factor, duration=slow_duration)

        # Raised 25 HP cyan energy shield absorbs frontal strikes only; ANY strike from behind bypasses it!
        if self.is_guarding and self.shield_hp > 0 and not is_behind and zone != "back":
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
            self.is_guarding = False
            self.state = "death"
            self.vx = 0.0
        elif self.state == "chase" and self.shield_hp > 0 and self.guard_cd <= 0.7:
            self._enter_guard()

        return DamageResult(final_dmg, absorbed, zone, hit_weak_spot, absorbed > 0 and final_dmg == 0, broke, killed, melted)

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
        if self.fireball_cd > 0.0:
            self.fireball_cd = max(0.0, self.fireball_cd - eff_dt)
        if self.guard_cd > 0.0:
            self.guard_cd = max(0.0, self.guard_cd - dt)
        if self.jump_cd > 0.0:
            self.jump_cd = max(0.0, self.jump_cd - dt)
        if self.is_guarding:
            self.guard_timer -= dt
            if self.guard_timer <= 0.0 or self.shield_hp <= 0:
                self.is_guarding = False
                self.guard_timer = 0.0

        if self.state == "idle":
            self.state = "chase"
        dx = target_box.centerx - self.box.centerx
        dist = abs(dx)
        if self.state not in ("windup", "strike") and abs(dx) > 4:
            self.facing = 1 if dx >= 0 else -1

        hit: Optional[EnemyAttackHit] = None

        if self._jump["active"]:
            if self.on_ground and self.vy >= 0.0:
                self._jump["active"] = False
            else:
                self.vx = self._jump["dir"] * self._jump["vx"]
                self.facing = self._jump["dir"]
                self.move_and_collide(dt, solids, platforms, world_width)
                return None

        if self.state == "fire_windup":
            self.vx = 0.0
            self.facing = 1 if dx >= 0 else -1
            self.state_timer -= eff_dt
            if self.state_timer <= 0.0:
                self.state = "chase"
                if self.infinite_fireballs or self.fireballs_left > 0:
                    if not self.infinite_fireballs:
                        self.fireballs_left -= 1
                    self.fireball_cd = self.fireball_cooldown
                    self.attack_cd = 0.7
                    sx = self.x + (self.w + 2.0 if self.facing >= 0 else -14.0)
                    sy = self.y + 12.0
                    self.fired_projectiles.append(
                        Projectile(
                            kind="fireball",
                            x=sx,
                            y=sy,
                            vx=self.facing * 225.0,
                            vy=0.0,
                            damage=15,
                            owner_id="morgart_robot",
                            w=14.0,
                            h=14.0,
                            max_range=460.0,
                            clears_slow=True,
                        )
                    )
                    self.pending_sfx.append("fireball")
        elif self.state == "windup":
            self.vx = 0.0
            self.state_timer -= eff_dt
            if self.state_timer <= 0.0:
                self.state = "strike"
                self.state_timer = 0.20
                self.strike_dealt = False
                self.pending_sfx.append("melee")
        elif self.state == "strike":
            self.vx = 0.0
            if not self.strike_dealt:
                self.strike_dealt = True
                # Overhead energy-blade slash starting from torso covers jumping players in front/above!
                hx = self.x + self.w * 0.35 if self.facing >= 0 else self.x - self.config.attack_range
                hit = EnemyAttackHit(
                    box=Box(hx, self.y - 24, float(self.config.attack_range) + self.w * 0.65, self.h + 22),
                    damage=self.config.melee_damage,  # 10 HP
                    attacker_x=self.box.centerx,
                )
            self.state_timer -= eff_dt
            if self.state_timer <= 0.0:
                self.state = "chase"
                self.attack_cd = self.config.attack_cooldown
        else:
            if self.shield_hp > 0 and not self.is_guarding and self.guard_cd <= 0.0 and dist < 110:
                self._enter_guard()

            # v0.13.4: Smart multi-tier platform climbing (Floor 1 -> Floor 1.5 -> Floor 2)!
            # Never try to jump straight from Floor 1 to Floor 2 (78px > single jump height ~58px);
            # always route through a reachable intermediate platform (12..56px above feet) first!
            climbing_up = False
            if self.on_ground and platforms and target_box.bottom < self.box.bottom - 20.0:
                climbable = [
                    p for p in platforms
                    if 12.0 <= (self.box.bottom - p.top) <= 56.0
                ]
                if climbable:
                    climbing_up = True
                    # Choose the best reachable step-up platform (preferring one close to us & toward the player)
                    best_p = min(
                        climbable,
                        key=lambda p: abs(p.centerx - self.box.centerx) + 0.45 * abs(p.centerx - target_box.centerx),
                    )
                    # Horizontal distance from robot center to the nearest edge of best_p
                    if self.box.centerx < best_p.left:
                        edge_dist = best_p.left - self.box.centerx
                        land_x = best_p.left + min(24.0, best_p.w * 0.4)
                    elif self.box.centerx > best_p.right:
                        edge_dist = self.box.centerx - best_p.right
                        land_x = best_p.right - min(24.0, best_p.w * 0.4)
                    else:
                        edge_dist = 0.0
                        land_x = self.box.centerx

                    # Allow slightly wider horizontal leap when jumping across a gap from a 1.5 ledge to Floor 2
                    on_elevated = any(
                        abs(self.box.bottom - p.top) <= 3.0 and self.box.right > p.left + 2 and self.box.left < p.right - 2
                        for p in platforms
                    )
                    max_launch_gap = 64.0 if on_elevated else 32.0

                    if self.jump_cd <= 0.0 and edge_dist <= max_launch_gap:
                        # Exact ballistic arc onto best_p!
                        vy0 = -305.0
                        rise_h = self.box.bottom - best_p.top
                        peak_h = (vy0 * vy0) / (2.0 * GRAVITY)
                        t_up = -vy0 / GRAVITY
                        t_down = math.sqrt(max(0.01, 2.0 * max(1.0, peak_h - rise_h) / GRAVITY))
                        t_flight = t_up + t_down
                        dx_land = land_x - self.box.centerx
                        jdir = 1 if dx_land >= 0 else -1
                        jvx = max(0.0, min(168.0, abs(dx_land) / max(0.25, t_flight)))
                        self.vy = vy0
                        self.on_ground = False
                        self.vx = jdir * jvx
                        if abs(dx_land) > 4.0:
                            self.facing = jdir
                        self._jump = {"active": True, "dir": jdir, "vx": jvx}
                        self.jump_cd = 0.55
                        self.pending_sfx.append("jump")
                    else:
                        # Navigate purposefully toward the Floor 1.5 / next step-up ledge!
                        to_p = land_x - self.box.centerx
                        self.facing = 1 if to_p >= 0 else -1
                        stride = 0.88 if self.is_guarding else 1.10
                        self.vx = self.facing * self.config.move_speed * stride * self.speed_scale()

            if not climbing_up:
                # Level 19 / Level 22: Morgart Robots equipped with finite or infinite Fireballs!
                if (
                    (self.infinite_fireballs or self.fireballs_left > 0)
                    and self.fireball_cd <= 0.0
                    and self.on_ground
                    and 92.0 <= dist <= 310.0
                    and abs(target_box.centery - self.box.centery) <= 58.0
                ):
                    self.vx = 0.0
                    self.facing = 1 if dx >= 0 else -1
                    self.state = "fire_windup"
                    self.state_timer = 0.45
                else:
                    # Only stop to swing if target is actually within vertical strike reach (never swing at Floor 2 from Floor 1!)
                    in_vert_reach = (target_box.bottom > self.y - 24.0) and (target_box.top < self.box.bottom + 14.0)
                    if dist <= self.config.attack_range + 4 and in_vert_reach:
                        self.vx = 0.0
                        if self.can_attack_now():
                            self.state = "windup"
                            self.state_timer = self.config.attack_windup
                    else:
                        # Slightly slower stride while shield is raised, still advancing & attacking freely!
                        stride = 0.72 if self.is_guarding else 1.0
                        self.vx = self.facing * self.config.move_speed * stride * self.speed_scale()

        # Smart platform jumping across gaps (Level 5 Living Quarter!) & ledge safety so it never falls!
        if self.on_ground and abs(self.vx) > 1.0:
            cur = _supporting_platform(self, solids)
            if cur is not None:
                step_dir = 1 if self.vx > 0 else -1
                at_edge = (step_dir > 0 and self.x + self.w >= cur.right - 6.0) or (
                    step_dir < 0 and self.x <= cur.left + 6.0
                )
                if at_edge:
                    landing = _platform_across_gap(cur, step_dir, solids, max_gap=105.0)
                    player_across = (step_dir > 0 and target_box.centerx > cur.right + 4.0) or (
                        step_dir < 0 and target_box.centerx < cur.left - 4.0
                    )
                    if landing is not None and player_across:
                        # Exact ballistic arc targeting a safe landing spot on the next platform!
                        dy = landing.top - cur.top
                        vy0 = -305.0 if dy < -8.0 else -284.0
                        disc = max(1.0, vy0 * vy0 + 2.0 * GRAVITY * dy)
                        t_flight = (-vy0 + math.sqrt(disc)) / GRAVITY
                        inset = min(34.0, landing.w * 0.45)
                        target_cx = (landing.left + inset) if step_dir > 0 else (landing.right - inset)
                        jump_vx = max(90.0, min(210.0, abs(target_cx - self.box.centerx) / max(0.25, t_flight)))
                        self.vy = vy0
                        self.on_ground = False
                        self.vx = step_dir * jump_vx
                        self.facing = step_dir
                        self._jump = {"active": True, "dir": step_dir, "vx": jump_vx}
                        self.pending_sfx.append("jump")
                    else:
                        self.vx = 0.0

        self.move_and_collide(dt, solids, platforms, world_width)
        return hit

    @property
    def anim_key(self) -> str:
        no_shield = self.shield_hp <= 0
        if not self.alive:
            return "death"
        if self.state in ("windup", "strike", "fire_windup"):
            return "attack_noshield" if no_shield else "attack"
        if self.is_guarding and not no_shield:
            return "guard"
        if self.hurt_timer > 0.0:
            return "hurt"
        return "walk_noshield" if no_shield else "walk"
