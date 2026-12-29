"""Level 7 (The bridge) Boss: PiggyBankBoss (250 HP, 25 HP side tentacle whips, 50 HP under-belly sit crush!)."""

from __future__ import annotations

import math
from typing import Dict, Optional

from src.data.enemies import PIGGY_BANK_CFG
from src.entities.actor import Actor, Box
from src.entities.enemy import DamageResult
from src.entities.sewer_enemies import EnemyAttackHit


class PiggyBankBoss(Actor):
    """Black-and-gold toothed Piggy Bank monster hovering on 4 dark-violet tentacles:
    - 250 HP.
    - Side tentacle whip attacks dealing 25 HP to the left or right of its body (does NOT reach directly underneath!).
    - If the hero stands directly underneath its belly where tentacles don't reach, it telegraphs and
      SLAMS/SITS straight down onto the player for a crushing 50 HP!
    - On defeat: bursts into +100 coins and drops the level's Hidden Mini-Camera!
    """

    WEAK_SPOT_ROTATION = ("front", "left_tentacle", "head", "right_tentacle")
    is_robot: bool = False
    SHOP_WALL_X: float = 468.0           # Right exterior edge of Backvit's Shop (boss stops flush here!)
    SHOP_THRESHOLD_MIN_X: float = 398.0  # Threshold reach: hits heroes in doorway, NEVER deep inside the Shop!

    def __init__(self, x: float, ground_y: float = 224.0) -> None:
        self.ground_y = ground_y
        self.hover_y = ground_y - 94.0  # Bottom of 58px body sits 36px above ground -> hero (30px) fits underneath, jump hits body!
        super().__init__(x=x, y=self.hover_y, w=84.0, h=58.0, max_hp=PIGGY_BANK_CFG.max_hp)
        self.config = PIGGY_BANK_CFG
        self.sprite_kind = "piggy"
        self.facing = -1
        self.max_shield_hp = 0
        self.shield_hp = 0
        self.is_guarding = False

        self.weak_spot_zone = "front"
        self.weak_spot_timer = 5.0

        # States: hover | whip_windup | whip_strike | slam_windup | slam_drop | slam_sit | slam_rise | death
        self.state = "hover"
        self.state_timer = 0.75
        self.attack_cd = 0.85
        self.slam_cd = 0.0
        self.attack_side = -1  # -1 = left tentacle whip, +1 = right tentacle whip
        self.strike_dealt = False
        self.time = 0.0
        self.whip_reach = 96.0
        self.whip_progress = 0.0  # 0..1 animation factor for active tentacle whip rendering
        self.pending_sfx: list[str] = []

    def hitboxes(self) -> Dict[str, Box]:
        head = Box(self.x + 12.0, self.y, self.w - 24.0, 22.0)
        front = Box(self.x + 6.0, self.y + 22.0, self.w - 12.0, self.h - 22.0)
        t_boxes = self.tentacle_boxes()
        return {
            "head": head,
            "front": front,
            "left_tentacle": t_boxes[0],
            "right_tentacle": t_boxes[1],
        }

    def tentacle_boxes(self) -> list[Box]:
        """Ground-reachable hitboxes for the left & right supporting tentacles (and active whipping tentacle!)."""
        top_y = self.box.bottom - 12.0
        h_leg = max(14.0, self.ground_y - top_y)
        splay = 18.0 if self.state in ("slam_drop", "slam_sit") else 0.0
        cx = self.box.centerx
        boxes = [
            Box(cx - 76.0 - splay, top_y, 54.0 + splay, h_leg),  # Left pair of tentacles
            Box(cx + 22.0, top_y, 54.0 + splay, h_leg),          # Right pair of tentacles
        ]
        if self.state == "whip_strike":
            boxes.append(self.whip_hitbox())
        return boxes

    def intersects_attack(self, attack_box: Box) -> bool:
        """True if melee strike or projectile hits the armored chest body OR any tentacle!"""
        if not self.alive:
            return False
        if attack_box.intersects(self.box):
            return True
        return any(attack_box.intersects(tb) for tb in self.tentacle_boxes())

    def weak_spot_box(self) -> Box:
        return self.hitboxes()[self.weak_spot_zone]

    def rotate_weak_spot(self) -> None:
        idx = self.WEAK_SPOT_ROTATION.index(self.weak_spot_zone)
        self.weak_spot_zone = self.WEAK_SPOT_ROTATION[(idx + 1) % len(self.WEAK_SPOT_ROTATION)]
        self.weak_spot_timer = 5.0

    def is_player_underneath(self, target_box: Box) -> bool:
        """True when player stands right under the Piggy Bank's body where side tentacles can't reach."""
        return abs(target_box.centerx - self.box.centerx) <= (self.w * 0.5 + 4.0)

    def whip_hitbox(self) -> Box:
        """Side tentacle sweep zone (excludes under-belly AND stops at Shop doorway threshold so deep interior is safe!)."""
        if self.attack_side < 0:
            left = max(self.SHOP_THRESHOLD_MIN_X, self.x - self.whip_reach)
            right = self.x - 6.0
            return Box(left, self.ground_y - 46.0, max(12.0, right - left), 46.0)
        return Box(self.x + self.w + 6.0, self.ground_y - 46.0, self.whip_reach - 6.0, 46.0)

    def slam_hitbox(self) -> Box:
        """Crushing 50 HP under-belly sit-slam zone."""
        return Box(self.x - 6.0, self.ground_y - 48.0, self.w + 12.0, 48.0)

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

        # Hits directly on the Piggy Bank's body (NOT tentacles) deal x2 damage for ALL heroes!
        # Ground hits into the tentacles deal normal x1 damage — EXCEPT for Vic when his weak spot rotates onto that tentacle (x2)!
        hit_body = hit_box.intersects(self.box)
        zones = self.hitboxes()
        if hit_body:
            zone = "head" if hit_box.intersects(zones["head"]) else "body"
        else:
            if hit_box.intersects(zones["left_tentacle"]) and not hit_box.intersects(zones["right_tentacle"]):
                tent_zone = "left_tentacle"
            elif hit_box.intersects(zones["right_tentacle"]) and not hit_box.intersects(zones["left_tentacle"]):
                tent_zone = "right_tentacle"
            else:
                tent_zone = "left_tentacle" if hit_box.centerx < self.box.centerx else "right_tentacle"
            zone = "tentacle"

        melted = False
        if clears_slow:
            melted = self.clear_slow()
        elif slow_factor is not None and slow_factor < 1.0 and slow_duration > 0.0:
            self.apply_slow(multiplier=slow_factor, duration=slow_duration)

        # Normal 1x damage on both body and tentacles (2x body multiplier removed); Vic still gets +5 on his active weak spot!
        vic_bonus = attacker_can_crit_weak_spot and hit_box.intersects(zones[self.weak_spot_zone])
        final_dmg = base_damage + (5 if vic_bonus else 0)
        is_crit = vic_bonus
        if vic_bonus and self.weak_spot_zone in ("left_tentacle", "right_tentacle"):
            zone = "tentacle_weak"

        self.hp = max(0, self.hp - final_dmg)
        self.hit_flash_timer = 0.12
        self.hurt_timer = 0.08
        self.pending_sfx.append("crit" if is_crit else "hit")

        if vic_bonus and self.hp > 0:
            self.rotate_weak_spot()

        killed = self.hp <= 0
        if killed:
            self.alive = False
            self.state = "death"
            self.vx = 0.0
            self.vy = 0.0
            self.pending_sfx.append("boss_explode")

        return DamageResult(final_dmg, 0, zone, is_crit, False, False, killed, melted)

    def update_ai(
        self,
        dt: float,
        target_box: Box,
        solids: list[Box],
        platforms: list[Box],
        world_width: float,
        frozen: bool = False,
        min_x: float = SHOP_WALL_X,
        max_x: float = 1410.0,
    ) -> Optional[EnemyAttackHit]:
        self.update_status_timers(dt)
        self.time += dt
        eff_dt = dt * self.speed_scale()

        if not self.alive or frozen:
            return None

        self.weak_spot_timer -= dt
        if self.weak_spot_timer <= 0.0:
            self.rotate_weak_spot()
        if self.attack_cd > 0.0:
            self.attack_cd = max(0.0, self.attack_cd - eff_dt)
        if self.slam_cd > 0.0:
            self.slam_cd = max(0.0, self.slam_cd - eff_dt)

        dx = target_box.centerx - self.box.centerx
        hit: Optional[EnemyAttackHit] = None

        if self.state == "hover":
            self.whip_progress = 0.0
            # Float smoothly on tentacles while stalking the hero across the street before the bridge!
            bob = math.sin(self.time * 3.6) * 4.5
            self.y += ((self.hover_y + bob) - self.y) * min(1.0, dt * 8.0)

            underneath = self.is_player_underneath(target_box)
            deep_in_shop = target_box.right < self.SHOP_THRESHOLD_MIN_X
            if underneath and self.slam_cd <= 0.0:
                # Hero hid under the belly where tentacles can't reach -> SIT CRUSH for 50 HP!
                self.state = "slam_windup"
                self.state_timer = 0.40
                self.strike_dealt = False
                self.vx = 0.0
            elif not underneath and not deep_in_shop and abs(dx) <= self.whip_reach + self.w * 0.45 and self.attack_cd <= 0.0:
                self.attack_side = -1 if dx < 0 else 1
                self.facing = self.attack_side
                self.state = "whip_windup"
                self.state_timer = 0.42
                self.strike_dealt = False
                self.vx = 0.0
            else:
                # Nimble & agile stalking right up to the Shop entrance wall (min_x=468), turning crisply!
                if abs(dx) > 10.0:
                    self.facing = 1 if dx > 0 else -1
                    self.x += self.facing * self.config.move_speed * eff_dt
                    self.x = max(min_x, min(max_x, self.x))

        elif self.state == "whip_windup":
            self.state_timer -= eff_dt
            self.whip_progress = max(0.0, 1.0 - self.state_timer / 0.42) * 0.45
            # Agile turn tracking during early windup so Piggy Bank responds snappily to flanking!
            if self.state_timer > 0.18 and abs(dx) > 16.0:
                self.attack_side = -1 if dx < 0 else 1
                self.facing = self.attack_side
            self.y += ((self.hover_y - 4.0) - self.y) * min(1.0, dt * 12.0)
            if self.state_timer <= 0.0:
                self.state = "whip_strike"
                self.state_timer = 0.22
                self.strike_dealt = False
                self.pending_sfx.append("piggy_whip")

        elif self.state == "whip_strike":
            self.state_timer -= eff_dt
            self.whip_progress = 0.45 + min(1.0, (0.22 - max(0.0, self.state_timer)) / 0.12) * 0.55
            if not self.strike_dealt:
                self.strike_dealt = True
                hit = EnemyAttackHit(
                    box=self.whip_hitbox(),
                    damage=25,  # 25 HP side tentacle whip!
                    attacker_x=self.box.centerx,
                )
            if self.state_timer <= 0.0:
                self.state = "hover"
                self.attack_cd = 0.82
                self.whip_progress = 0.0

        elif self.state == "slam_windup":
            # Rise slightly higher & shudder to warn player right underneath!
            self.state_timer -= eff_dt
            target_y = self.hover_y - 16.0
            self.y += (target_y - self.y) * min(1.0, dt * 12.0)
            if self.state_timer <= 0.0:
                self.state = "slam_drop"
                self.state_timer = 0.14
                self.strike_dealt = False

        elif self.state == "slam_drop":
            # Plummet straight down onto the ground to sit on the hero for 50 HP!
            sit_y = self.ground_y - self.h
            self.y = min(sit_y, self.y + 590.0 * dt)
            if self.y >= sit_y - 1.0:
                self.y = sit_y
                if not self.strike_dealt:
                    self.strike_dealt = True
                    self.pending_sfx.append("piggy_slam")
                    hit = EnemyAttackHit(
                        box=self.slam_hitbox(),
                        damage=50,  # 50 HP crushing sit-slam!
                        attacker_x=self.box.centerx,
                        hit_side_override="top",
                    )
                self.state = "slam_sit"
                self.state_timer = 0.72

        elif self.state == "slam_sit":
            # Sitting heavy on the ground briefly (vulnerable melee punish window!)
            self.y = self.ground_y - self.h
            self.state_timer -= eff_dt
            if self.state_timer <= 0.0:
                self.state = "slam_rise"

        elif self.state == "slam_rise":
            self.y -= 130.0 * eff_dt
            if self.y <= self.hover_y:
                self.y = self.hover_y
                self.state = "hover"
                self.slam_cd = 1.35
                self.attack_cd = 0.65

        return hit

    @property
    def anim_key(self) -> str:
        return "idle"
