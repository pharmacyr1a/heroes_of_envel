"""Level 24 (Showdown) specialized combat entities:
- ShowdownMissile: dodgeable (25 HP AoE explosion!) & cutscene unavoidable barrage missiles fired by Mourgarth's Mothership!
- AllyMorgartRobot: Salamander's 2 red-orange Morgart Robots (50 HP, 25 shield, 10 melee dmg, NO fireballs) —
  actively jump-slash Mourgarth's Flying Robots AND rush in to strike Hecatoncheir's slammed fists (and can be hit back!).
- HecatoncheirFistBoss: Colossal 500 HP giant robot from Level 4 slamming the courtyard platform with giant 50 HP fists —
  players (and Salamander's allies!) MUST attack its slammed giant fists to deal damage!"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import List, Optional, Tuple

from src.entities.actor import Actor, Box
from src.entities.enemy import DamageResult
from src.entities.sewer_enemies import EnemyAttackHit


@dataclass
class ShowdownMissile:
    """Rocket launched from Mourgarth's hovering Mothership during Level 24 Showdown!"""

    x: float
    y: float
    vx: float
    vy: float
    target_x: float
    target_y: float
    damage: int = 25
    unavoidable: bool = False
    alive: bool = True
    exploded: bool = False
    explosion_timer: float = 0.0

    @property
    def box(self) -> Box:
        return Box(self.x - 9.0, self.y - 5.0, 18.0, 10.0)


class AllyMorgartRobot(Actor):
    """Salamander's loyal red-orange Morgart Robot (exact classic Morgart Robot stats: 50 HP, 25 shield,
    10 melee dmg, NO fireballs!) — actively fights Mourgarth's Flying Robots via jump-slashes AND rushes in
    to strike the Giant Fist Boss's vulnerable fists while also taking damage from enemy attacks & boss slams!"""

    sprite_kind = "ally_robot"
    is_robot: bool = True

    def __init__(self, x: float, y: float) -> None:
        super().__init__(x=x, y=y, w=24.0, h=42.0, max_hp=50)
        self.max_shield_hp = 25
        self.shield_hp = 25
        self.facing = -1
        self.move_speed = 104.0
        self.melee_damage = 10
        self.attack_cd = 0.35
        self.attack_anim_timer = 0.0
        self.jump_cd = 0.4
        self.hurt_invuln_timer = 0.0
        self.state = "chase"
        self.anim_key = "walk"
        self.hit_events: List[Tuple[float, float]] = []
        self.pending_sfx: List[str] = []

    def take_damage_ally(self, dmg: int, attacker_x: Optional[float] = None) -> bool:
        if not self.alive or self.hurt_invuln_timer > 0.0:
            return False
        self.hurt_invuln_timer = 0.38
        rem = int(dmg)
        if self.shield_hp > 0:
            ab = min(self.shield_hp, rem)
            self.shield_hp -= ab
            rem -= ab
            if self.shield_hp == 0:
                self.pending_sfx.append("shield_break")
            else:
                self.pending_sfx.append("shield_block")
        if rem > 0:
            self.hp = max(0, self.hp - rem)
            self.hit_flash_timer = 0.16
            self.pending_sfx.append("hit")
        if attacker_x is not None:
            push_dir = 1.0 if self.box.centerx >= attacker_x else -1.0
            self.vx = push_dir * 130.0
            if self.on_ground:
                self.vy = -120.0
                self.on_ground = False
        if self.hp <= 0:
            self.alive = False
            self.state = "death"
            self.anim_key = "death"
            self.pending_sfx.append("shield_break")
        return True

    def update_ally(
        self,
        dt: float,
        hostiles: List,
        solids: List[Box],
        platforms: List[Box],
        world_width: float,
    ) -> None:
        self.update_status_timers(dt)
        self.hit_events.clear()
        if self.hurt_invuln_timer > 0.0:
            self.hurt_invuln_timer = max(0.0, self.hurt_invuln_timer - dt)
        if self.attack_anim_timer > 0.0:
            self.attack_anim_timer = max(0.0, self.attack_anim_timer - dt)
        if not self.alive:
            self.vx = 0.0
            self.anim_key = "death"
            return

        self.attack_cd = max(0.0, self.attack_cd - dt)
        self.jump_cd = max(0.0, self.jump_cd - dt)

        living_hostiles = [e for e in hostiles if getattr(e, "alive", False)]
        if not living_hostiles:
            self.vx = 0.0
            self.anim_key = "walk" if abs(self.vx) > 4.0 else "idle"
            self.move_and_collide(dt, solids, platforms, world_width)
            return

        # 1. Special cooperative boss-fight AI: target HecatoncheirFistBoss's slammed/vulnerable fists!
        fist_boss = next((e for e in living_hostiles if isinstance(e, HecatoncheirFistBoss)), None)
        if fist_boss is not None:
            vuln_fists = [f for f in fist_boss.fists if f.is_vulnerable]
            if vuln_fists:
                f_tgt = min(vuln_fists, key=lambda f: abs(f.box.centerx - self.box.centerx))
                dx = f_tgt.box.centerx - self.box.centerx
                dy = f_tgt.box.centery - self.box.centery
                if abs(dx) > 4.0:
                    self.facing = 1 if dx > 0 else -1
                if abs(dx) <= 58.0 and abs(dy) <= 56.0:
                    self.vx = 0.0
                    if self.attack_cd <= 0.0:
                        self.attack_cd = 0.72
                        self.attack_anim_timer = 0.28
                        self.anim_key = "attack"
                        res = fist_boss.take_hit(
                            base_damage=self.melee_damage,
                            hit_box=f_tgt.box,
                            attacker_can_crit_weak_spot=False,
                            attacker_x=self.box.centerx,
                        )
                        if res.hp_damage > 0:
                            self.hit_events.append((f_tgt.box.centerx, f_tgt.box.centery))
                        self.pending_sfx.append("melee")
                    elif self.attack_anim_timer <= 0.0:
                        self.anim_key = "idle"
                else:
                    self.vx = self.facing * self.move_speed
                    self.anim_key = "walk"
            else:
                # Anticipate the next slamming fist — move into flanking position near the boss without crowding inside it!
                aim_fists = [f for f in fist_boss.fists if f.state == "aim"]
                if aim_fists:
                    desired_x = aim_fists[0].target_x + (72.0 if self.box.centerx >= aim_fists[0].target_x else -56.0)
                else:
                    desired_x = fist_boss.box.centerx + (-115.0 if self.box.centerx < fist_boss.box.centerx else 115.0)
                dx = desired_x - self.box.centerx
                if abs(dx) > 14.0:
                    self.facing = 1 if dx > 0 else -1
                    self.vx = self.facing * (self.move_speed * 0.85)
                    self.anim_key = "walk"
                else:
                    self.vx = 0.0
                    self.facing = 1 if fist_boss.box.centerx > self.box.centerx else -1
                    self.anim_key = "idle"

            self.move_and_collide(dt, solids, platforms, world_width)
            self.x = max(72.0, min(world_width - self.w - 72.0, self.x))
            return

        # 2. Combat AI against Mourgarth's Flying / Ground Robots: actively chase, jump-slash airborne flyers & duel!
        tgt = min(living_hostiles, key=lambda e: abs(e.box.centerx - self.box.centerx) + abs(e.box.centery - self.box.centery) * 0.35)
        dx = tgt.box.centerx - self.box.centerx
        dy = tgt.box.centery - self.box.centery
        dist = math.hypot(dx, dy)
        if abs(dx) > 4.0:
            self.facing = 1 if dx > 0 else -1

        # Leap upward to intercept airborne Flying Morgart Robots so melee strikes genuinely land!
        if self.on_ground and self.jump_cd <= 0.0 and dy < -20.0 and abs(dx) <= 105.0:
            self.vy = -345.0
            self.on_ground = False
            self.jump_cd = 0.95
            self.pending_sfx.append("jump")

        # Melee strike (both grounded & mid-air jump-slash!)
        if dist <= 62.0 and self.attack_cd <= 0.0:
            self.attack_cd = 0.82
            self.attack_anim_timer = 0.28
            self.anim_key = "attack"
            res = tgt.take_hit(
                base_damage=self.melee_damage,
                hit_box=tgt.box,
                attacker_can_crit_weak_spot=False,
                attacker_x=self.box.centerx,
            )
            if res.hp_damage > 0 or res.shield_damage > 0:
                self.hit_events.append((tgt.box.centerx, tgt.box.centery))
            self.pending_sfx.append("melee")
        elif abs(dx) > 22.0:
            self.vx = self.facing * self.move_speed
            if self.attack_anim_timer <= 0.0:
                self.anim_key = "walk"
        else:
            self.vx = 0.0
            if self.attack_anim_timer <= 0.0:
                self.anim_key = "idle"

        self.move_and_collide(dt, solids, platforms, world_width)
        self.x = max(72.0, min(world_width - self.w - 72.0, self.x))


@dataclass
class GiantFist:
    """One colossal mechanical fist belonging to HecatoncheirFistBoss (50 HP slam; vulnerable while pinned!)."""

    side: str  # "left" | "right"
    x: float
    y: float
    home_x: float
    home_y: float
    w: float = 54.0
    h: float = 42.0
    # States: idle | aim | slam | pinned | retract
    state: str = "idle"
    timer: float = 0.0
    target_x: float = 640.0
    slammed_this_strike: bool = False
    hit_flash: float = 0.0

    @property
    def box(self) -> Box:
        return Box(self.x, self.y, self.w, self.h)

    @property
    def is_vulnerable(self) -> bool:
        return self.state in ("pinned", "retract", "slam")


class HecatoncheirFistBoss(Actor):
    """Level 24 Showdown Climax Boss: Colossal 500 HP Giant Robot from Level 4!
    - Towers over the castle courtyard with TWO giant mechanical fists.
    - Slams the courtyard platform with massive fists dealing 50 HP (100 HP in 2P Co-op!).
    - Players (and Salamander's ally robots!) MUST strike the giant fists while they slam / stay pinned on the platform!"""

    sprite_kind = "hecatoncheir_fist"
    is_robot: bool = True

    def __init__(
        self,
        center_x: float = 820.0,
        ground_y: float = 212.0,
        min_x: float = 240.0,
        max_x: float = 1320.0,
    ) -> None:
        self.ground_y = float(ground_y)
        self.min_x = float(min_x)
        self.max_x = float(max_x)
        super().__init__(x=center_x - 64.0, y=ground_y - 168.0, w=128.0, h=168.0, max_hp=500)
        self.max_shield_hp = 0
        self.shield_hp = 0
        self.is_guarding = False
        self.facing = -1
        self.melee_damage = 50
        self.slam_damage = 50
        self.anim_time = 0.0
        self.state = "active"
        self.next_hand = "left"
        # Give player (and Vic activating Exoskeleton!) breathing room before the very first fist slam
        self.slam_cd = 2.25
        self.left_fist = GiantFist(
            side="left",
            x=center_x - 120.0,
            y=ground_y - 122.0,
            home_x=center_x - 120.0,
            home_y=ground_y - 122.0,
        )
        self.right_fist = GiantFist(
            side="right",
            x=center_x + 66.0,
            y=ground_y - 122.0,
            home_x=center_x + 66.0,
            home_y=ground_y - 122.0,
        )
        self.just_slammed_pos: Optional[tuple[float, float]] = None
        self.body_blocked_hint: bool = False
        self.pending_sfx: List[str] = []

    @property
    def fists(self) -> tuple[GiantFist, GiantFist]:
        return (self.left_fist, self.right_fist)

    def weak_spot_box(self) -> Box:
        for f in self.fists:
            if f.is_vulnerable:
                return f.box
        return self.left_fist.box

    def intersects_attack(self, hit_box: Box) -> bool:
        if not self.alive:
            return False
        for f in self.fists:
            if f.is_vulnerable and hit_box.intersects(f.box):
                return True
        # Also detect hits against body so we can show "БЕЙ ПО КУЛАКАМ!" feedback without dealing damage!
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

        hit_fist: Optional[GiantFist] = None
        for f in self.fists:
            if f.is_vulnerable and hit_box.intersects(f.box):
                hit_fist = f
                break

        if hit_fist is None:
            # Struck high armored chassis instead of slammed fists -> 0 dmg!
            self.body_blocked_hint = True
            self.pending_sfx.append("shield_block")
            return DamageResult(0, 0, "armor", False, False, False, False)

        melted = False
        if clears_slow and self.is_slowed:
            self.clear_slow()
            melted = True
        elif slow_factor is not None and slow_factor < 1.0 and slow_duration > 0.0:
            self.apply_slow(multiplier=slow_factor, duration=slow_duration)

        dmg = int(base_damage) + (5 if attacker_can_crit_weak_spot else 0)
        self.hp = max(0, self.hp - dmg)
        self.hit_flash_timer = 0.14
        hit_fist.hit_flash = 0.18
        self.pending_sfx.append("crit" if attacker_can_crit_weak_spot else "hit")

        killed = self.hp <= 0
        if killed:
            self.alive = False
            self.state = "dead"
            self.pending_sfx.append("boss_explode")
        return DamageResult(
            hp_damage=dmg,
            shield_damage=0,
            hit_zone="fist",
            was_weak_spot=attacker_can_crit_weak_spot,
            blocked_by_shield=False,
            shield_broke=False,
            killed=killed,
            melted_slow=melted,
        )

    def update_ai(
        self,
        dt: float,
        target_box: Box,
        solids: List[Box],
        platforms: List[Box],
        world_width: float,
    ) -> Optional[EnemyAttackHit]:
        self.update_status_timers(dt)
        self.anim_time += dt
        self.just_slammed_pos = None
        self.body_blocked_hint = False
        if not self.alive:
            return None

        eff_dt = dt * self.speed_scale()
        enraged = self.hp < (self.max_hp * 0.5)
        atk: Optional[EnemyAttackHit] = None

        # Subtle colossal chassis tracking toward arena center / player vicinity
        desired_cx = max(460.0, min(1060.0, target_box.centerx + 110.0))
        self.x += (desired_cx - self.w * 0.5 - self.x) * min(1.0, eff_dt * 0.58)
        cx = self.box.centerx
        self.left_fist.home_x = cx - 118.0
        self.right_fist.home_x = cx + 64.0

        any_active = any(f.state != "idle" for f in self.fists)
        if not any_active:
            self.slam_cd = max(0.0, self.slam_cd - eff_dt)
            if self.slam_cd <= 0.0:
                hand = self.left_fist if self.next_hand == "left" else self.right_fist
                self.next_hand = "right" if self.next_hand == "left" else "left"
                hand.state = "aim"
                hand.timer = 0.85 if enraged else 1.05
                hand.target_x = max(self.min_x, min(self.max_x - hand.w, target_box.centerx - hand.w * 0.5))
                hand.slammed_this_strike = False
                self.pending_sfx.append("karkinos_roar")

        for idx, f in enumerate(self.fists):
            if f.hit_flash > 0.0:
                f.hit_flash = max(0.0, f.hit_flash - dt)

            if f.state == "idle":
                bob = math.sin(self.anim_time * 3.0 + idx * 2.1) * 7.0
                f.x += (f.home_x - f.x) * min(1.0, eff_dt * 4.8)
                f.y += (f.home_y + bob - f.y) * min(1.0, eff_dt * 4.8)
            elif f.state == "aim":
                # Track player horizontally until final 0.28s lock, rising ominously overhead!
                if f.timer > 0.28:
                    f.target_x = max(self.min_x, min(self.max_x - f.w, target_box.centerx - f.w * 0.5))
                f.x += (f.target_x - f.x) * min(1.0, eff_dt * 6.8)
                f.y += ((self.ground_y - 148.0) - f.y) * min(1.0, eff_dt * 6.0)
                f.timer -= eff_dt
                if f.timer <= 0.0:
                    f.state = "slam"
            elif f.state == "slam":
                # Colossal fist rockets straight downward onto the platform!
                f.y += (550.0 if enraged else 470.0) * eff_dt
                if f.y + f.h >= self.ground_y:
                    f.y = self.ground_y - f.h
                    f.state = "pinned"
                    f.timer = 2.05 if enraged else 2.35
                    self.just_slammed_pos = (f.box.centerx, self.ground_y)
                    self.pending_sfx.append("karkinos_slam")
                    if not f.slammed_this_strike:
                        f.slammed_this_strike = True
                        atk = EnemyAttackHit(
                            box=Box(f.x - 10.0, f.y - 6.0, f.w + 20.0, f.h + 10.0),
                            damage=self.slam_damage,
                            attacker_x=f.box.centerx,
                            hit_side_override="top",
                        )
            elif f.state == "pinned":
                # Giant fist stays embedded on the platform — prime window for heroes & ally robots to pummel it!
                f.y = self.ground_y - f.h
                f.timer -= eff_dt
                if f.timer <= 0.0:
                    f.state = "retract"
            elif f.state == "retract":
                f.y -= 160.0 * eff_dt
                f.x += (f.home_x - f.x) * min(1.0, eff_dt * 3.4)
                if f.y <= f.home_y + 4.0:
                    f.y = f.home_y
                    f.state = "idle"
                    self.slam_cd = 1.05 if enraged else 1.40

        return atk
