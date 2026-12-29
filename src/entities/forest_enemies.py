"""Level 8 (Forest glade) entities + Kira's Creep arrow-retrieval helper:
- StuckBolt & CreepBoltFetcher: missed Kira bolts stick into the floor; Creep flies off her shoulder to fetch +1 bolt!
- VellEnemy (100 HP): ultra-agile archer exclusively on Tier 2 (tree crowns), shoots 10 HP arrows (unblockable by Art's shield when shot downward!), sends '...' and flees right on defeat!
- CarnivorousTreeEnemy (50 HP): Avatar-style crimson-bulbed trap plant that grabs hero on BOTH tiers, roots them, and drains 10 HP/sec until defeated!
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Dict, List, Optional

from src.data.enemies import CARNIVOROUS_TREE_CFG, VELL_ARCHER_CFG
from src.entities.actor import Actor, Box
from src.entities.enemy import DamageResult
from src.entities.projectile import Projectile
from src.entities.sewer_enemies import EnemyAttackHit


@dataclass
class StuckBolt:
    """A missed Kira crossbow bolt embedded in the ground/platform, ready for Creep to retrieve!"""

    x: float
    y: float
    facing: int = 1
    life: float = 28.0
    claimed: bool = False


class CreepBoltFetcher:
    """Flies off Kira's shoulder to pick up stuck missed bolts and return +1 ammo to her crossbow!
    Flight speed is exactly HALF of Art's sprint speed with Speed Boots (112 * 1.10 * 1.58 / 2 = 97.328 px/s)."""

    FETCH_SPEED: float = 112.0 * 1.10 * 1.58 * 0.5  # 97.328 px/s

    def __init__(self) -> None:
        self.state = "shoulder"  # shoulder | to_bolt | returning
        self.x = 0.0
        self.y = 0.0
        self.facing = 1
        self.target_bolt: Optional[StuckBolt] = None
        self.carrying_bolt = False
        self.pending_sfx: list[str] = []

    @property
    def is_flying(self) -> bool:
        return self.state != "shoulder"

    def update(self, dt: float, player_box: Box, player_facing: int, has_pet: bool, stuck_bolts: List[StuckBolt]) -> bool:
        """Updates Creep fetcher. Returns True on the exact frame Creep delivers +1 bolt back to Kira!"""
        if not has_pet:
            self.state = "shoulder"
            self.carrying_bolt = False
            self.target_bolt = None
            return False

        shoulder_x = player_box.centerx - player_facing * 9.0
        shoulder_y = player_box.top - 4.0

        if self.state == "shoulder":
            self.x = shoulder_x
            self.y = shoulder_y
            self.facing = player_facing
            # Find nearest unclaimed stuck bolt within generous range
            best = None
            best_d = 420.0
            for b in stuck_bolts:
                if b.claimed:
                    continue
                d = math.hypot(b.x - shoulder_x, b.y - shoulder_y)
                if d < best_d:
                    best = b
                    best_d = d
            if best is not None:
                best.claimed = True
                self.target_bolt = best
                self.state = "to_bolt"
                self.pending_sfx.append("creep_chirp")
            return False

        if self.state == "to_bolt":
            if self.target_bolt is None or self.target_bolt not in stuck_bolts:
                self.state = "returning"
                self.carrying_bolt = False
                return False
            tx, ty = self.target_bolt.x, self.target_bolt.y - 4.0
            dx, dy = tx - self.x, ty - self.y
            dist = math.hypot(dx, dy)
            if abs(dx) > 2.0:
                self.facing = 1 if dx >= 0 else -1
            if dist <= 10.0:
                if self.target_bolt in stuck_bolts:
                    stuck_bolts.remove(self.target_bolt)
                self.target_bolt = None
                self.carrying_bolt = True
                self.state = "returning"
                self.pending_sfx.append("pickup")
            else:
                spd = self.FETCH_SPEED
                self.x += (dx / dist) * spd * dt
                self.y += (dy / dist) * spd * dt
            return False

        # state == "returning"
        dx, dy = shoulder_x - self.x, shoulder_y - self.y
        dist = math.hypot(dx, dy)
        if abs(dx) > 2.0:
            self.facing = 1 if dx >= 0 else -1
        if dist <= 14.0:
            delivered = self.carrying_bolt
            self.carrying_bolt = False
            self.state = "shoulder"
            self.x = shoulder_x
            self.y = shoulder_y
            if delivered:
                self.pending_sfx.append("creep_chirp")
            return delivered
        spd = self.FETCH_SPEED
        self.x += (dx / dist) * spd * dt
        self.y += (dy / dist) * spd * dt
        return False


class VellEnemy(Actor):
    """Agile 100 HP Forest Archer inhabiting ONLY Tier 2 (upper tree crowns):
    - Rapidly dashes & leaps along the upper tree canopies (never drops to Floor 1!).
    - Fires aimed 10 HP energy arrows — including downward shots to Floor 1 that Art CANNOT shield!
    - On 0 HP: does NOT die — pauses briefly, sends '...' to chat, and flees swiftly to the right!
    """

    WEAK_SPOT_ROTATION = ("head", "back")
    is_robot: bool = False

    def __init__(
        self,
        x: float,
        crown_y: float,
        patrol_min_x: float = 480.0,
        patrol_max_x: float = 1180.0,
        engaged: bool = True,
    ) -> None:
        self.crown_y = crown_y
        super().__init__(x=x, y=crown_y - 34.0, w=20.0, h=34.0, max_hp=VELL_ARCHER_CFG.max_hp)
        self.config = VELL_ARCHER_CFG
        self.sprite_kind = "vell"
        self.facing = -1
        self.max_shield_hp = 0
        self.shield_hp = 0
        self.is_guarding = False
        self.patrol_min_x = patrol_min_x
        self.patrol_max_x = patrol_max_x
        self.engaged = engaged

        self.weak_spot_zone = "head"
        self.weak_spot_timer = 4.5

        # States: reposition | shoot_windup | shoot_release | ellipsis_pause | flee | fled
        self.state = "reposition"
        self.state_timer = 0.5
        self.shoot_cd = 1.1
        self.reposition_target_x = x
        self.defeated = False
        self.ellipsis_triggered = False
        self.fled_done = False
        self.pending_sfx: list[str] = []
        self.fired_projectiles: List[Projectile] = []

    def hitboxes(self) -> Dict[str, Box]:
        head = Box(self.x + 2.0, self.y, self.w - 4.0, 14.0)
        if self.facing >= 0:
            back = Box(self.x, self.y + 14.0, self.w * 0.5, self.h - 14.0)
            front = Box(self.x + self.w * 0.5, self.y + 14.0, self.w * 0.5, self.h - 14.0)
        else:
            front = Box(self.x, self.y + 14.0, self.w * 0.5, self.h - 14.0)
            back = Box(self.x + self.w * 0.5, self.y + 14.0, self.w * 0.5, self.h - 14.0)
        return {"head": head, "back": back, "front": front}

    def weak_spot_box(self) -> Box:
        return self.hitboxes()[self.weak_spot_zone]

    def rotate_weak_spot(self) -> None:
        idx = self.WEAK_SPOT_ROTATION.index(self.weak_spot_zone)
        self.weak_spot_zone = self.WEAK_SPOT_ROTATION[(idx + 1) % len(self.WEAK_SPOT_ROTATION)]
        self.weak_spot_timer = 4.5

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
        if not self.alive or self.defeated:
            return DamageResult(0, 0, "front", False, False, False, False, False)
        self.engaged = True

        zones = self.hitboxes()
        hit_head = hit_box.intersects(zones["head"])
        is_behind = False
        if attacker_x is not None:
            is_behind = (attacker_x < self.box.centerx and self.facing > 0) or (
                attacker_x > self.box.centerx and self.facing < 0
            )
        # Smart weak-spot priority so jump-flanking from behind cleanly awards "back" when back is weak!
        if attacker_can_crit_weak_spot and self.weak_spot_zone == "back" and is_behind:
            zone = "back"
        elif hit_head:
            zone = "head"
        elif is_behind:
            zone = "back"
        else:
            zone = "front"

        melted = False
        if clears_slow:
            melted = self.clear_slow()
        elif slow_factor is not None and slow_factor < 1.0 and slow_duration > 0.0:
            self.apply_slow(multiplier=slow_factor, duration=slow_duration)

        hit_weak = attacker_can_crit_weak_spot and (zone == self.weak_spot_zone)
        final_dmg = base_damage + 5 if hit_weak else base_damage
        self.hp = max(0, self.hp - final_dmg)
        self.hit_flash_timer = 0.12
        self.hurt_timer = 0.08
        self.pending_sfx.append("crit" if hit_weak else "hit")

        if hit_weak and self.hp > 0:
            self.rotate_weak_spot()

        # Agile dodge-dash away after taking a hit!
        if self.hp > 0 and self.state == "reposition":
            away = 1 if (attacker_x is not None and attacker_x < self.box.centerx) else -1
            self.reposition_target_x = max(self.patrol_min_x, min(self.patrol_max_x, self.x + away * 120.0))

        killed = self.hp <= 0
        if killed:
            # Does NOT collapse — silently sends '...' and flees rapidly right across the treetops!
            self.defeated = True
            self.state = "ellipsis_pause"
            self.state_timer = 0.35
            self.vx = 0.0
            self.ellipsis_triggered = True
        return DamageResult(final_dmg, 0, zone, hit_weak, False, False, killed, melted)

    def start_fleeing(self) -> None:
        self.state = "flee"
        self.facing = 1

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
        self.fired_projectiles.clear()

        if self.state == "fled":
            return None

        if self.state == "ellipsis_pause":
            self.vx = 0.0
            self.y = self.crown_y - self.h
            return None

        if self.state == "flee":
            self.facing = 1
            self.x += 275.0 * dt
            # Graceful agile treetop hops as she sprints off to the right!
            self.y = self.crown_y - self.h - abs(math.sin(self.x * 0.045)) * 12.0
            if self.x >= self.patrol_max_x + 280.0:
                self.state = "fled"
                self.fled_done = True
                self.alive = False
            return None

        if frozen or not self.alive:
            return None

        if not self.engaged:
            # Waiting quietly deeper in the canopies while the player explores & learns vine climbing!
            self.vx = 0.0
            self.y = self.crown_y - self.h
            self.facing = -1
            return None

        self.weak_spot_timer -= dt
        if self.weak_spot_timer <= 0.0:
            self.rotate_weak_spot()
        if self.shoot_cd > 0.0:
            self.shoot_cd = max(0.0, self.shoot_cd - eff_dt)

        # Align Vell cleanly onto whichever Tier-2 canopy she is standing above (Crown 2/4 at y=108, Crown 1/3/5 at y=114)
        for plat in platforms:
            if plat.left <= self.box.centerx <= plat.right:
                self.crown_y = plat.top
                break

        dx = target_box.centerx - self.box.centerx

        # Keep Vell firmly on Tier 2 (upper canopy crowns) at all times!
        if self.state == "reposition":
            self.facing = 1 if dx >= 0 else -1
            # Pick a smart treetop perch ~110..175px away from the player
            if abs(self.x - self.reposition_target_x) < 12.0:
                if abs(dx) < 85.0:
                    side = 1 if dx < 0 else -1
                    self.reposition_target_x = max(self.patrol_min_x, min(self.patrol_max_x, self.x + side * 145.0))
                elif abs(dx) > 220.0:
                    self.reposition_target_x = max(self.patrol_min_x, min(self.patrol_max_x, target_box.centerx + (125.0 if dx < 0 else -125.0)))

            move_d = self.reposition_target_x - self.x
            if abs(move_d) > 8.0:
                step_dir = 1 if move_d > 0 else -1
                self.facing = step_dir
                self.x += step_dir * self.config.move_speed * eff_dt
                self.x = max(self.patrol_min_x, min(self.patrol_max_x, self.x))
                self.y = self.crown_y - self.h - abs(math.sin(self.x * 0.07)) * 5.0
            else:
                self.y = self.crown_y - self.h

            if self.shoot_cd <= 0.0 and abs(dx) <= 320.0:
                self.state = "shoot_windup"
                self.state_timer = self.config.attack_windup
                self.vx = 0.0
                self.facing = 1 if dx >= 0 else -1

        elif self.state == "shoot_windup":
            self.y = self.crown_y - self.h
            self.state_timer -= eff_dt
            if self.state_timer <= 0.0:
                self.state = "shoot_release"
                self.state_timer = 0.22
                # Fire an aimed 10 HP energy arrow directly at the player (straight OR downward from Tier 2!)
                ox = self.box.centerx + self.facing * 10.0
                oy = self.box.centery - 2.0
                adx = target_box.centerx - ox
                ady = target_box.centery - oy
                dist = max(1.0, math.hypot(adx, ady))
                spd = 235.0
                vx = (adx / dist) * spd
                vy = (ady / dist) * spd
                # Shots fired downward from Tier 2 toward a lower hero bypass Art's shield ("top")!
                shooting_down = (target_box.centery - self.box.centery) > 26.0
                self.fired_projectiles.append(
                    Projectile(
                        kind="vell_arrow",
                        x=ox,
                        y=oy,
                        vx=vx,
                        vy=vy,
                        damage=10,
                        owner_id="vell",
                        w=12.0,
                        h=6.0,
                        max_range=420.0,
                        hit_side_override="top" if shooting_down else None,
                    )
                )
                self.pending_sfx.append("vell_bow")

        elif self.state == "shoot_release":
            self.y = self.crown_y - self.h
            self.state_timer -= eff_dt
            if self.state_timer <= 0.0:
                self.state = "reposition"
                self.shoot_cd = self.config.attack_cooldown
                # Agile reposition hop after every shot!
                side = -1 if self.x > (self.patrol_min_x + self.patrol_max_x) * 0.5 else 1
                self.reposition_target_x = max(self.patrol_min_x, min(self.patrol_max_x, self.x + side * 130.0))

        return None

    @property
    def anim_key(self) -> str:
        if not self.engaged and not self.defeated:
            return "idle"
        if self.state == "flee":
            return "flee"
        if self.state in ("shoot_windup", "shoot_release"):
            return "shoot"
        if self.state == "reposition" and abs(self.reposition_target_x - self.x) > 10.0:
            return "run"
        return "idle"


class CarnivorousTreeEnemy(Actor):
    """50 HP Avatar-style crimson-bulbed trap plant spanning BOTH floors:
    - Grabs the player with glowing vines on either Floor 1 (stone) OR Floor 2 (tree crowns)!
    - Roots the player in place and deals 10 HP/sec until defeated (50 HP)!
    """

    WEAK_SPOT_ROTATION = ("head", "front")
    is_robot: bool = False

    def __init__(self, x: float, ground_y: float = 212.0, top_y: float = 104.0) -> None:
        self.ground_y = ground_y
        self.top_y = top_y
        super().__init__(x=x, y=ground_y - 78.0, w=40.0, h=78.0, max_hp=CARNIVOROUS_TREE_CFG.max_hp)
        self.config = CARNIVOROUS_TREE_CFG
        self.sprite_kind = "tree"
        self.facing = -1
        self.max_shield_hp = 0
        self.shield_hp = 0
        self.is_guarding = False

        self.weak_spot_zone = "head"
        self.weak_spot_timer = 5.0
        self.state = "lurk"  # lurk | grabbing | death
        self.revealed = False  # Disguised as calm Pandora flora until it ambushes the hero!
        self.is_grabbing = False
        self.grab_target_pos: Optional[tuple[float, float]] = None
        self.drain_timer = 0.0
        self.pending_sfx: list[str] = []

    def hitboxes(self) -> Dict[str, Box]:
        head = Box(self.x + 2.0, self.y, self.w - 4.0, 34.0)
        front = Box(self.x + 4.0, self.y + 34.0, self.w - 8.0, self.h - 34.0)
        return {"head": head, "front": front}

    def weak_spot_box(self) -> Box:
        return self.hitboxes()[self.weak_spot_zone]

    def rotate_weak_spot(self) -> None:
        idx = self.WEAK_SPOT_ROTATION.index(self.weak_spot_zone)
        self.weak_spot_zone = self.WEAK_SPOT_ROTATION[(idx + 1) % len(self.WEAK_SPOT_ROTATION)]
        self.weak_spot_timer = 5.0

    def intersects_attack(self, attack_box: Box) -> bool:
        """Hittable from BOTH floors once revealed (or directly while grabbed); when dormant only hits the low bush!"""
        if not self.alive:
            return False
        if self.is_grabbing:
            return True
        if not self.revealed:
            dormant_box = Box(self.x + 6.0, self.ground_y - 38.0, self.w - 12.0, 38.0)
            return attack_box.intersects(dormant_box)
        full_col = Box(self.x - 10.0, self.top_y - 24.0, self.w + 20.0, (self.ground_y - self.top_y) + 28.0)
        return attack_box.intersects(self.box) or attack_box.intersects(full_col)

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
            return DamageResult(0, 0, "front", False, False, False, False, False)
        self.revealed = True

        zones = self.hitboxes()
        zone = "head" if hit_box.intersects(zones["head"]) else "front"
        melted = False
        if clears_slow:
            melted = self.clear_slow()
        elif slow_factor is not None and slow_factor < 1.0 and slow_duration > 0.0:
            self.apply_slow(multiplier=slow_factor, duration=slow_duration)

        hit_weak = attacker_can_crit_weak_spot and (zone == self.weak_spot_zone)
        final_dmg = base_damage + 5 if hit_weak else base_damage
        self.hp = max(0, self.hp - final_dmg)
        self.hit_flash_timer = 0.12
        self.hurt_timer = 0.08
        self.pending_sfx.append("crit" if hit_weak else "hit")

        if hit_weak and self.hp > 0:
            self.rotate_weak_spot()

        killed = self.hp <= 0
        if killed:
            self.alive = False
            self.is_grabbing = False
            self.state = "death"
            self.pending_sfx.append("shield_break")
        return DamageResult(final_dmg, 0, zone, hit_weak, False, False, killed, melted)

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
        if not self.alive or frozen:
            self.is_grabbing = False
            return None

        self.weak_spot_timer -= dt
        if self.weak_spot_timer <= 0.0:
            self.rotate_weak_spot()

        # Trigger surprise ambush on EITHER Floor 1 (lower stone) OR Floor 2 (upper tree canopy)!
        if not self.is_grabbing:
            if abs(target_box.centerx - self.box.centerx) <= 52.0 and target_box.bottom >= self.top_y - 30.0:
                self.revealed = True
                self.is_grabbing = True
                self.state = "grabbing"
                self.drain_timer = 0.85  # Brief reaction window before first 10 HP squeeze!
                self.grab_target_pos = (target_box.centerx, target_box.centery)
                self.pending_sfx.append("tree_grab")
            return None

        self.grab_target_pos = (target_box.centerx, target_box.centery)
        self.drain_timer -= dt * self.speed_scale()
        if self.drain_timer <= 0.0:
            self.drain_timer = 1.0  # Exact 25 HP per second!
            self.pending_sfx.append("tree_grab")
            return EnemyAttackHit(
                box=Box(target_box.x - 4, target_box.y - 4, target_box.w + 8, target_box.h + 8),
                damage=self.config.melee_damage,
                attacker_x=self.box.centerx,
                hit_side_override="top",
            )
        return None

    @property
    def anim_key(self) -> str:
        return "idle" if self.revealed else "dormant"
