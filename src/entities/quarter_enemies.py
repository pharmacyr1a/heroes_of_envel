"""Level 5 (The Living Quarter) actors: Creep winged pet/key-bearer & Boss Karkinos (200 HP, 40 HP claw, x2 claw weak spot!)."""

from __future__ import annotations

import math
from typing import Dict, Optional

from src.data.enemies import KARKINOS_CFG
from src.entities.actor import Actor, Box
from src.entities.enemy import DamageResult
from src.entities.sewer_enemies import EnemyAttackHit


class CreepActor:
    """Cute purple winged creature (Creep) that flies in carrying the Golden Key!
    If hero is Kira -> stays perched on her shoulder as a pet; otherwise flies away into the sky!"""

    def __init__(self, start_x: float, start_y: float) -> None:
        self.x = start_x
        self.y = start_y
        self.facing = -1
        self.state = "idle"  # idle | entering | deliver | leaving | pet | gone
        self.carrying_key = True
        self.timer = 0.0
        self.time = 0.0

    @property
    def visible(self) -> bool:
        return self.state in ("entering", "deliver", "leaving")

    def launch_delivery(self, hero_x: float, hero_y: float) -> None:
        self.x = hero_x + 150.0
        self.y = hero_y - 108.0
        self.carrying_key = True
        self.state = "entering"
        self.timer = 0.0

    def update(self, dt: float, hero_box: Box, is_kira: bool) -> bool:
        """Returns True on the exact frame Creep delivers the Golden Key to the hero."""
        self.time += dt
        if self.state == "entering":
            tx = hero_box.centerx + 22.0
            ty = hero_box.y - 8.0
            dx = tx - self.x
            dy = ty - self.y
            dist = math.hypot(dx, dy)
            self.facing = -1 if dx < 0 else 1
            # Graceful, slower glide so the player can enjoy Creep's flapping aqua wings!
            spd = 66.0
            if dist <= 10.0:
                self.x, self.y = tx, ty
                self.carrying_key = False
                if is_kira:
                    # Seamlessly perch on Kira's shoulder immediately (no duplicate flying sprite!)
                    self.state = "pet"
                else:
                    self.state = "deliver"
                    self.timer = 0.75
                return True
            self.x += (dx / max(1.0, dist)) * spd * dt
            self.y += (dy / max(1.0, dist)) * spd * dt + math.sin(self.time * 7.5) * 26.0 * dt
            return False

        if self.state == "deliver":
            self.timer -= dt
            self.y += math.sin(self.time * 8.0) * 16.0 * dt
            if self.timer <= 0.0:
                if is_kira:
                    self.state = "pet"
                else:
                    self.state = "leaving"
            return False

        if self.state == "leaving":
            self.facing = 1
            self.x += 52.0 * dt
            self.y -= 48.0 * dt + math.sin(self.time * 8.0) * 14.0 * dt
            if self.y < -48.0:
                self.state = "gone"
        return False


class KarkinosBoss(Actor):
    """Giant living medieval gatehouse crab boss (200 HP).
    - Huge articulated stone claw deals 40 HP per hit (dodgeable overhead slam + duckable high sweep!).
    - Hitting the CLAW deals x2 damage for EVERY hero!
    - Upon defeat (HP <= 0), collapses and plunges downward into the abyss!"""

    sprite_kind = "karkinos"

    def __init__(self, x: float, ground_y: float = 204.0) -> None:
        self.config = KARKINOS_CFG
        super().__init__(x=x, y=ground_y - 104.0, w=96.0, h=104.0, max_hp=self.config.max_hp)
        self.ground_y = ground_y
        self.facing = -1
        self.max_shield_hp = 0
        self.shield_hp = 0
        self.is_guarding = False
        self.weak_spot_zone = "claw"

        # Claw state & geometry (extends cleanly leftward in front of Karkinos's body!)
        self.claw_w = 68.0
        self.claw_h = 34.0
        self.claw_rest_x = x - 72.0
        self.claw_rest_y = ground_y - 54.0
        self.claw_x = self.claw_rest_x
        self.claw_y = self.claw_rest_y
        self.claw_snapping = False

        # State machine:
        # awaken -> idle -> slam_windup -> slam_strike -> claw_stuck -> idle
        #                -> sweep_windup -> sweep_strike -> claw_low -> idle
        # falling -> fallen (falls into the abyss on defeat!)
        self.state = "awaken"
        self.state_timer = 0.85
        self._attack_index = 0
        self.target_slam_x = x - 110.0
        self.strike_dealt = False
        self.fall_vy = 0.0
        self.anim_key = "body"
        self.pending_sfx: list[str] = ["karkinos_roar"]
        self.time = 0.0

        # Periodic close-range molten shockwave every 2.0s (50 HP) so hugging the body is deadly!
        self.shockwave_interval = 2.0
        self.shockwave_timer = self.shockwave_interval
        self.shockwave_warn_time = 0.45
        self.shockwave_margin = 44.0
        self.shockwave_damage = 50
        self.shockwave_hit: Optional[EnemyAttackHit] = None

    @property
    def claw_box(self) -> Box:
        return Box(self.claw_x, self.claw_y, self.claw_w, self.claw_h)

    @property
    def shockwave_box(self) -> Box:
        return Box(
            self.x - self.shockwave_margin,
            self.y + 8.0,
            self.w + self.shockwave_margin * 2.0,
            self.h + 8.0,
        )

    @property
    def shockwave_charging(self) -> bool:
        return (
            self.alive
            and self.state not in ("awaken", "falling", "fallen")
            and self.shockwave_timer <= self.shockwave_warn_time
        )

    @property
    def fallen_into_abyss(self) -> bool:
        return self.state == "fallen"

    def hitboxes(self) -> Dict[str, Box]:
        return {
            "claw": self.claw_box,
            "body": self.box,
        }

    def weak_spot_box(self) -> Box:
        return self.claw_box if self.weak_spot_zone == "claw" else self.box

    def intersects_attack(self, hit_box: Box) -> bool:
        return self.alive and (hit_box.intersects(self.claw_box) or hit_box.intersects(self.box))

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
        if not self.alive or self.state in ("falling", "fallen"):
            return DamageResult(0, 0, "body", False, False, False, False)

        melted = False
        if clears_slow and self.is_slowed:
            self.clear_slow()
            melted = True
        elif slow_factor is not None and slow_factor < 1.0 and slow_duration > 0.0:
            self.apply_slow(multiplier=slow_factor, duration=slow_duration)

        # Hitting the giant CLAW deals normal (1x) damage; Vic still gets his +5 bonus on his active weak spot!
        hit_claw = hit_box.intersects(self.claw_box)
        zone = "claw" if hit_claw else "body"
        vic_bonus = attacker_can_crit_weak_spot and (zone == self.weak_spot_zone)
        dmg = base_damage + (5 if vic_bonus else 0)
        self.hp = max(0, self.hp - dmg)
        self.hit_flash_timer = 0.14
        self.hurt_timer = 0.14
        self.pending_sfx.append("crit" if vic_bonus else "hit")
        if vic_bonus and self.hp > 0:
            self.weak_spot_zone = "body" if self.weak_spot_zone == "claw" else "claw"

        killed = self.hp <= 0
        if killed:
            self.alive = False
            self.state = "falling"
            self.fall_vy = -75.0  # Dramatic upward jolt before plunging into the abyss!
            self.pending_sfx.append("karkinos_roar")
            self.pending_sfx.append("boss_explode")
        return DamageResult(
            hp_damage=dmg,
            shield_damage=0,
            hit_zone=zone,
            was_weak_spot=vic_bonus,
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
        self.time += dt
        self.shockwave_hit = None

        # Dramatic plunge into the misty abyss upon defeat!
        if self.state == "falling":
            self.fall_vy += 420.0 * dt
            self.y += self.fall_vy * dt
            self.claw_y += self.fall_vy * dt
            if self.y > 330.0:
                self.state = "fallen"
            return None
        if self.state == "fallen":
            return None

        spd_k = self.speed_scale()
        self.state_timer -= dt * spd_k
        attack_hit: Optional[EnemyAttackHit] = None

        # Every 2.0s while awake, emit a 40 HP molten seismic shockwave around Karkinos's body!
        if self.state != "awaken":
            self.shockwave_timer -= dt * spd_k
            if self.shockwave_timer <= 0.0:
                self.shockwave_timer += self.shockwave_interval
                self.pending_sfx.append("karkinos_slam")
                self.shockwave_hit = EnemyAttackHit(
                    box=self.shockwave_box,
                    damage=self.shockwave_damage,  # 40 HP!
                    attacker_x=self.box.centerx,
                )

        if self.state == "awaken":
            # Shakes awake, raises claw threateningly!
            self.claw_x = self.claw_rest_x + math.sin(self.time * 18.0) * 3.0
            self.claw_y = self.claw_rest_y - 12.0
            if self.state_timer <= 0.0:
                self.state = "idle"
                self.state_timer = 0.95

        elif self.state == "idle":
            self.claw_snapping = False
            tx = self.claw_rest_x + math.sin(self.time * 3.2) * 8.0
            ty = self.claw_rest_y + math.cos(self.time * 2.8) * 6.0
            self.claw_x += (tx - self.claw_x) * min(1.0, dt * 6.0)
            self.claw_y += (ty - self.claw_y) * min(1.0, dt * 6.0)
            if self.state_timer <= 0.0:
                self._attack_index += 1
                self.strike_dealt = False
                if self._attack_index % 2 == 1:
                    self.state = "slam_windup"
                    self.state_timer = self.config.attack_windup
                    self.target_slam_x = max(self.x - 240.0, min(self.x - 70.0, player_box.centerx - self.claw_w * 0.5))
                else:
                    self.state = "sweep_windup"
                    self.state_timer = self.config.attack_windup

        elif self.state == "slam_windup":
            # Claw hoists HIGH overhead above target_slam_x (tracks player early, locks in final 0.25s so dodgeable!)
            if self.state_timer > 0.26:
                desired = max(self.x - 240.0, min(self.x - 70.0, player_box.centerx - self.claw_w * 0.5))
                self.target_slam_x += (desired - self.target_slam_x) * min(1.0, dt * 7.5)
            self.claw_x += (self.target_slam_x - self.claw_x) * min(1.0, dt * 9.0)
            self.claw_y += ((self.ground_y - 118.0) - self.claw_y) * min(1.0, dt * 9.0)
            self.claw_snapping = False
            if self.state_timer <= 0.0:
                self.state = "slam_strike"
                self.state_timer = 0.26

        elif self.state == "slam_strike":
            # Crashes straight down to the stone floor for 40 HP!
            floor_claw_y = self.ground_y - self.claw_h + 2.0
            self.claw_y = min(floor_claw_y, self.claw_y + 520.0 * spd_k * dt)
            self.claw_snapping = True
            if not self.strike_dealt and self.claw_y >= floor_claw_y - 24.0:
                self.strike_dealt = True
                self.pending_sfx.append("karkinos_slam")
                atk_box = Box(self.claw_x + 4.0, floor_claw_y - 4.0, self.claw_w - 8.0, self.claw_h + 6.0)
                attack_hit = EnemyAttackHit(
                    box=atk_box,
                    damage=self.config.melee_damage,  # 40 HP!
                    attacker_x=self.claw_x + self.claw_w * 0.5,
                    hit_side_override="top",
                )
            if self.claw_y >= floor_claw_y:
                self.claw_y = floor_claw_y
                self.state = "claw_stuck"
                self.state_timer = 1.40  # Big golden x2 punish window right on the ground!

        elif self.state == "claw_stuck":
            # Claw embedded on the floor — hero can rush in and hammer the claw for x2 damage!
            self.claw_y = self.ground_y - self.claw_h + 2.0
            self.claw_snapping = False
            if self.state_timer <= 0.0:
                self.state = "claw_return"
                self.state_timer = 0.65
                self.strike_dealt = False
                self.pending_sfx.append("karkinos_slam")

        elif self.state == "sweep_windup":
            # Pulls back right at head/chest height — player can CROUCH (S) underneath or jump over!
            sweep_y = self.ground_y - 46.0
            self.claw_x += ((self.x - 36.0) - self.claw_x) * min(1.0, dt * 8.0)
            self.claw_y += (sweep_y - self.claw_y) * min(1.0, dt * 8.0)
            self.claw_snapping = False
            if self.state_timer <= 0.0:
                self.state = "sweep_strike"
                self.state_timer = 0.42
                self.pending_sfx.append("karkinos_slam")

        elif self.state == "sweep_strike":
            # High horizontal claw sweep across the arena (crouching player h=19 sits safely BELOW sweep_bottom!)
            self.claw_x -= 390.0 * spd_k * dt
            self.claw_y = self.ground_y - 48.0  # Bottom of hitbox is ground_y - 24 -> crouching hero (top = ground_y - 19) ducks cleanly!
            self.claw_snapping = True
            if not self.strike_dealt:
                atk_box = Box(self.claw_x + 4.0, self.claw_y + 4.0, self.claw_w - 8.0, 20.0)
                if atk_box.intersects(player_box):
                    self.strike_dealt = True
                    attack_hit = EnemyAttackHit(
                        box=atk_box,
                        damage=self.config.melee_damage,  # 40 HP!
                        attacker_x=self.box.centerx,
                    )
            if self.state_timer <= 0.0 or self.claw_x <= self.x - 260.0:
                self.state = "claw_low"
                self.state_timer = 1.25  # Drops low after sweep for another x2 punish window!

        elif self.state == "claw_low":
            target_y = self.ground_y - self.claw_h + 2.0
            self.claw_y += (target_y - self.claw_y) * min(1.0, dt * 10.0)
            self.claw_snapping = False
            if self.state_timer <= 0.0:
                self.state = "claw_return"
                self.state_timer = 0.65
                self.strike_dealt = False
                self.pending_sfx.append("karkinos_slam")

        elif self.state == "claw_return":
            # Rapidly yanks the snapping claw back at CHEST height — hits standing heroes for 40 HP,
            # while CROUCHING heroes (S, top = ground_y - 19) duck safely underneath (hitbox bottom = ground_y - 24)!
            self.claw_snapping = True
            self.claw_y = self.ground_y - 48.0
            if self.claw_x < self.claw_rest_x:
                self.claw_x = min(self.claw_rest_x, self.claw_x + 360.0 * spd_k * dt)
            else:
                self.claw_x = max(self.claw_rest_x, self.claw_x - 360.0 * spd_k * dt)
            if not self.strike_dealt:
                atk_box = Box(self.claw_x + 4.0, self.claw_y + 4.0, self.claw_w - 8.0, 20.0)
                if atk_box.intersects(player_box):
                    self.strike_dealt = True
                    attack_hit = EnemyAttackHit(
                        box=atk_box,
                        damage=self.config.melee_damage,  # 40 HP!
                        attacker_x=self.claw_x + self.claw_w * 0.5,
                    )
            if abs(self.claw_x - self.claw_rest_x) <= 4.0 or self.state_timer <= 0.0:
                self.claw_snapping = False
                self.state = "idle"
                self.state_timer = self.config.attack_cooldown

        return attack_hit
