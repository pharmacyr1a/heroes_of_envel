"""Level 25 (Final — Grand Finale of Part 1) combat entities:
- PossessedCitizenEnemy: 25 unique everyday Petersburg citizens floating in mid-air with eerie glowing blue eyes
  under Mourgarth's mind control (25 HP, 5 dmg each). Defeating them frees them from the spell!
- FinalMourgarthBoss: The ultimate unified 500 HP FLYING Mourgarth combining BOTH Mourgarths in ONE final form:
  * Mourgarth I: Classic 4-armed diving melee strikes (50 HP) + rare guitar levitation wave (2.5s, 25s CD)
  * Mourgarth II: Hero weapons cycled cleanly one at a time — Kira's Crossbow (5 HP bolts), Art's Shield (50 HP,
    attacks freely while shielded!), Phil's Staff (Fireball / Freezeball / 2.5s Timeball), and Mourgarth-Head Scepter quake!
  * Permanently dies at 0 HP — NO resurrection!"""

from __future__ import annotations

import math
import random
from dataclasses import dataclass
from typing import List, Optional, Tuple

from src.entities.actor import Actor, Box
from src.entities.enemy import DamageResult
from src.entities.projectile import Projectile
from src.entities.sewer_enemies import EnemyAttackHit


# 25 distinct everyday Petersburg citizen palettes (coats, scarves, hair, hats)
_COAT_PALETTES = (
    (46, 54, 68), (68, 48, 42), (42, 62, 54), (74, 62, 48), (52, 46, 66),
    (36, 44, 52), (82, 52, 56), (48, 58, 74), (62, 56, 44), (38, 52, 58),
    (76, 68, 58), (56, 42, 48), (44, 48, 56), (66, 58, 72), (52, 64, 58),
)
_SCARF_PALETTES = (
    (168, 58, 52), (186, 148, 62), (62, 138, 148), (146, 86, 138),
    (82, 134, 86), (178, 102, 58), (126, 142, 168), (182, 168, 136),
)
_HAIR_PALETTES = (
    (38, 30, 26), (92, 62, 36), (156, 118, 62), (118, 52, 34),
    (68, 66, 72), (24, 22, 28), (132, 98, 64), (172, 168, 164),
)


class PossessedCitizenEnemy(Actor):
    """One of 25 mind-controlled floating Petersburg citizens (25 HP, 5 dmg, glowing bright-blue eyes!).
    Each citizen has a distinct appearance (coat, scarf, hair, hat/beanie/long coat)."""

    sprite_kind = "possessed_citizen"
    is_robot: bool = False

    def __init__(self, x: float, y: float, variant_id: int = 0) -> None:
        rng = random.Random(25000 + variant_id * 37)
        h_var = 40.0 + rng.choice((-2.0, 0.0, 2.0, 4.0))
        super().__init__(x=x, y=y, w=22.0, h=h_var, max_hp=25)
        self.variant_id = int(variant_id)
        self.coat_color = _COAT_PALETTES[variant_id % len(_COAT_PALETTES)]
        self.pants_color = rng.choice(((26, 30, 40), (38, 36, 48), (44, 38, 34), (24, 36, 46), (34, 34, 38)))
        self.scarf_color = _SCARF_PALETTES[(variant_id * 3 + 1) % len(_SCARF_PALETTES)]
        self.hair_color = _HAIR_PALETTES[(variant_id * 5 + 2) % len(_HAIR_PALETTES)]
        self.skin_color = rng.choice(((228, 194, 168), (218, 182, 154), (236, 206, 182)))
        # 8 truly distinct, memorable St. Petersburg citizen archetypes so every floating person is fun to watch!
        self.archetype = (
            "babushka",
            "artist",
            "musician",
            "student",
            "janitor",
            "umbrella_lady",
            "businessman",
            "skater",
        )[variant_id % 8]
        self.outfit_style = ("long_coat", "jacket", "trench", "hoodie")[variant_id % 4]
        self.hat_style = ("none", "beanie", "beret", "cap", "ushanka")[variant_id % 5]
        self.hair_style = ("short", "long", "ponytail", "curly", "bob")[variant_id % 5]
        self.long_hair = self.hair_style in ("long", "ponytail")
        self.has_scarf = (variant_id % 3 != 2) or self.archetype in ("artist", "umbrella_lady")
        self.has_glasses = (variant_id % 4 == 1) or self.archetype in ("artist", "businessman")
        self.has_beard = (self.archetype == "janitor") or (variant_id % 7 == 3 and not self.long_hair)
        self.has_bag = (variant_id % 5 in (2, 4))

        self.max_shield_hp = 0
        self.shield_hp = 0
        self.is_guarding = False
        self.melee_damage = 5
        self.facing = -1
        self.hover_phase = rng.uniform(0.0, math.tau)
        self.prefer_y = rng.uniform(62.0, 152.0)
        self.state = "hover"  # hover | windup | strike | freed
        self.state_timer = 0.0
        self.attack_cd = rng.uniform(0.8, 1.8)
        self.strike_dealt = False
        self.freed_timer = 0.0
        self.pending_sfx: List[str] = []

    def weak_spot_box(self) -> Box:
        return Box(self.x + 2.0, self.y, self.w - 4.0, 12.0)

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

        was_crit = attacker_can_crit_weak_spot and hit_box.intersects(self.weak_spot_box())
        dmg = int(base_damage) + (5 if was_crit else 0)
        self.hp = max(0, self.hp - dmg)
        self.hit_flash_timer = 0.14
        if attacker_x is not None:
            push = 1.0 if self.box.centerx >= attacker_x else -1.0
            self.vx = push * 110.0
            self.vy = -35.0
        killed = self.hp <= 0
        if killed:
            self.alive = False
            self.state = "freed"
            self.freed_timer = 0.55
            self.pending_sfx.append("crystal_chime")
        else:
            self.pending_sfx.append("crit" if was_crit else "hit")

        return DamageResult(
            hp_damage=dmg,
            shield_damage=0,
            hit_zone="head" if was_crit else "body",
            was_weak_spot=was_crit,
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
        siblings: Optional[List["PossessedCitizenEnemy"]] = None,
    ) -> Optional[EnemyAttackHit]:
        self.update_status_timers(dt)
        if not self.alive:
            if self.freed_timer > 0.0:
                self.freed_timer = max(0.0, self.freed_timer - dt)
                self.y += 42.0 * dt
            return None

        if self.is_time_frozen:
            self.vx *= max(0.0, 1.0 - dt * 10.0)
            self.vy *= max(0.0, 1.0 - dt * 10.0)
            return None

        eff_dt = dt * self.speed_scale()
        self.hover_phase += eff_dt * 3.4
        self.attack_cd = max(0.0, self.attack_cd - eff_dt)

        dx = target_box.centerx - self.box.centerx
        dy = (target_box.centery - 6.0) - self.box.centery
        dist = math.hypot(dx, dy)
        if abs(dx) > 4.0:
            self.facing = 1 if dx > 0 else -1

        if self.state == "windup":
            self.state_timer -= eff_dt
            self.vx *= max(0.0, 1.0 - eff_dt * 6.0)
            self.vy *= max(0.0, 1.0 - eff_dt * 6.0)
            if self.state_timer <= 0.0:
                self.state = "strike"
                self.state_timer = 0.24
                self.strike_dealt = False
                mag = max(1.0, dist)
                self.vx = (dx / mag) * 145.0
                self.vy = (dy / mag) * 145.0
            self.x = max(24.0, min(world_width - self.w - 24.0, self.x + self.vx * eff_dt))
            self.y = max(32.0, min(182.0, self.y + self.vy * eff_dt))
            return None

        if self.state == "strike":
            self.state_timer -= eff_dt
            self.x = max(24.0, min(world_width - self.w - 24.0, self.x + self.vx * eff_dt))
            self.y = max(32.0, min(182.0, self.y + self.vy * eff_dt))
            atk: Optional[EnemyAttackHit] = None
            if not self.strike_dealt and self.box.intersects(Box(target_box.x - 6, target_box.y - 6, target_box.w + 12, target_box.h + 12)):
                self.strike_dealt = True
                atk = EnemyAttackHit(
                    box=Box(self.x - 6.0, self.y - 4.0, self.w + 12.0, self.h + 8.0),
                    damage=self.melee_damage,
                    attacker_x=self.box.centerx,
                )
                self.pending_sfx.append("melee")
            if self.state_timer <= 0.0:
                self.state = "hover"
                self.attack_cd = 1.45
            return atk

        # Eerie floating pursuit with gentle sibling separation so citizens fan out cleanly around the hero!
        sep_x, sep_y = 0.0, 0.0
        if siblings:
            for sib in siblings:
                if sib is self or not sib.alive:
                    continue
                sdx = self.box.centerx - sib.box.centerx
                sdy = self.box.centery - sib.box.centery
                sdist = math.hypot(sdx, sdy)
                if 0.1 < sdist < 38.0:
                    push = (38.0 - sdist) / 38.0
                    sep_x += (sdx / sdist) * push * 68.0
                    sep_y += (sdy / sdist) * push * 58.0

        spd = 72.0
        mag = max(1.0, dist)
        desired_vx = (dx / mag) * spd + sep_x
        desired_vy = (dy / mag) * (spd * 0.85) + math.sin(self.hover_phase) * 24.0 + sep_y
        self.vx += (desired_vx - self.vx) * min(1.0, eff_dt * 3.8)
        self.vy += (desired_vy - self.vy) * min(1.0, eff_dt * 3.8)
        self.x = max(24.0, min(world_width - self.w - 24.0, self.x + self.vx * eff_dt))
        self.y = max(32.0, min(182.0, self.y + self.vy * eff_dt))

        if dist <= 54.0 and self.attack_cd <= 0.0:
            self.state = "windup"
            self.state_timer = 0.42
        return None


class FinalMourgarthBoss(Actor):
    """Grand Finale Boss (Level 25: Final):
    - 500 HP (1000 HP in 2P Co-op), FLIES smoothly across the overcast night Petersburg courtyard!
    - Unifies BOTH Mourgarths into ONE definitive final enemy:
      1) Classic 4-armed Mourgarth: diving 4-arm 50 HP strike + rare unavoidable 2.5s Guitar Wave (25s CD)
      2) Armed Mourgarth: Art's 50 HP Shield (attacks freely while shielded!), Kira's Crossbow (5 HP bolts),
         Phil's Staff (Fireball / Freezeball / 2.5s Timeball), and Mourgarth-Head Scepter quake jump!
    - Cycles cleanly ONE weapon/attack at a time (fair & readable, while still using his 50 HP shield!).
    - Permanently defeated at 0 HP — NO resurrection!"""

    sprite_kind = "mourgarth_final"
    is_robot: bool = False

    def __init__(
        self,
        x: float,
        ground_y: float = 212.0,
        min_x: float = 92.0,
        max_x: float = 1280.0,
    ) -> None:
        self.ground_y = float(ground_y)
        self.min_x = float(min_x)
        self.max_x = float(max_x)
        super().__init__(x=x, y=68.0, w=56.0, h=74.0, max_hp=500)
        self.max_shield_hp = 50
        self.shield_hp = 0
        self.is_guarding = False
        self.facing = -1
        self.melee_damage = 50

        # Active weapon/mode: "four_arms" | "crossbow" | "staff" | "scepter" (NO guitar levitation!)
        self.active_weapon = "four_arms"
        self.state = "hover"  # hover | dive_windup | dive_strike | ranged_windup | scepter_slam | cutscene | dead
        self.state_timer = 0.0
        self.attack_cd = 1.95
        self.shield_cd = 10.0
        self.guitar_wave_triggered = False
        self.quake_triggered = False
        self.strike_dealt = False
        self.attack_cycle_idx = 0
        self.staff_spell_idx = 0  # 0=fireball, 1=freezeball, 2=timeball
        self.hover_phase = 0.0
        self.target_hover_x = x
        self.target_hover_y = 66.0
        self.fired_projectiles: List[Projectile] = []
        self.pending_sfx: List[str] = []

    def weak_spot_box(self) -> Box:
        return Box(self.x + 12.0, self.y + 4.0, self.w - 24.0, 26.0)

    def four_arm_hitbox(self) -> Box:
        """Exact 4-arm 50 HP melee sweep hitbox (mirrored by facing, used for BOTH telegraph lines & damage!)."""
        hx = self.box.right - 8.0 if self.facing >= 0 else self.box.left - 44.0
        return Box(hx, self.y + 2.0, 52.0, self.h + 4.0)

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
        if not self.alive or self.state == "cutscene":
            return DamageResult(0, 0, "body", False, False, False, False)

        melted = False
        if clears_slow and self.is_slowed:
            self.clear_slow()
            melted = True
        elif slow_factor is not None and slow_factor < 1.0 and slow_duration > 0.0:
            self.apply_slow(multiplier=slow_factor, duration=slow_duration)

        was_crit = attacker_can_crit_weak_spot and hit_box.intersects(self.weak_spot_box())
        dmg = int(base_damage) + (5 if was_crit else 0)
        sh_dmg = 0
        sh_broke = False
        hp_dmg = 0

        if self.shield_hp > 0:
            sh_dmg = min(self.shield_hp, dmg)
            self.shield_hp -= sh_dmg
            rem = dmg - sh_dmg
            if self.shield_hp == 0:
                sh_broke = True
                self.is_guarding = False
                self.pending_sfx.append("shield_break")
            else:
                self.pending_sfx.append("shield_block")
            if rem > 0:
                hp_dmg = rem
                self.hp = max(0, self.hp - hp_dmg)
                self.hit_flash_timer = 0.14
        else:
            hp_dmg = dmg
            self.hp = max(0, self.hp - hp_dmg)
            self.hit_flash_timer = 0.14
            self.pending_sfx.append("crit" if was_crit else "hit")

        killed = self.hp <= 0
        if killed:
            self.alive = False
            self.state = "dead"
            self.shield_hp = 0
            self.is_guarding = False
            self.pending_sfx.append("boss_explode")

        return DamageResult(
            hp_damage=hp_dmg,
            shield_damage=sh_dmg,
            hit_zone="head" if was_crit else "body",
            was_weak_spot=was_crit,
            blocked_by_shield=(sh_dmg > 0 and hp_dmg == 0),
            shield_broke=sh_broke,
            killed=killed,
            melted_slow=melted,
        )

    def _fire_crossbow_volley(self, target_box: Box) -> None:
        """Kira's Lv.4 Crossbow (exact Lv.4 hero bolt damage: 15 HP each!) — fair 2-bolt aimed volley!"""
        sx = self.box.centerx + self.facing * 20.0
        sy = self.y + 30.0
        dx = target_box.centerx - sx
        dy = target_box.centery - sy
        base_ang = math.atan2(dy, dx)
        for spread in (-0.07, 0.07):
            ang = base_ang + spread
            spd = 210.0
            self.fired_projectiles.append(
                Projectile(
                    kind="bolt",
                    x=sx,
                    y=sy,
                    vx=math.cos(ang) * spd,
                    vy=math.sin(ang) * spd,
                    damage=15,
                    owner_id="mourgarth",
                    w=12.0,
                    h=5.0,
                    max_range=480.0,
                )
            )
        self.pending_sfx.append("crossbow")

    def _fire_staff_orb(self, target_box: Box) -> None:
        """Phil's Lv.4 Staff (exact Lv.4 hero spell damage: 20 HP for Fireball, Freezeball & Timeball!)."""
        sx = self.box.centerx + self.facing * 22.0
        sy = self.y + 24.0
        dx = target_box.centerx - sx
        dy = target_box.centery - sy
        mag = max(1.0, math.hypot(dx, dy))
        kind_idx = self.staff_spell_idx % 3
        self.staff_spell_idx += 1
        if kind_idx == 0:
            self.fired_projectiles.append(
                Projectile(
                    kind="fireball",
                    x=sx, y=sy, vx=(dx / mag) * 195.0, vy=(dy / mag) * 195.0,
                    damage=20, owner_id="mourgarth", w=12.0, h=12.0, max_range=480.0,
                    clears_slow=True,
                )
            )
            self.pending_sfx.append("fireball")
        elif kind_idx == 1:
            self.fired_projectiles.append(
                Projectile(
                    kind="freezeball",
                    x=sx, y=sy, vx=(dx / mag) * 185.0, vy=(dy / mag) * 185.0,
                    damage=20, owner_id="mourgarth", w=12.0, h=12.0, max_range=480.0,
                    slow_factor=0.5, slow_duration=3.5,
                )
            )
            self.pending_sfx.append("freezeball")
        else:
            self.fired_projectiles.append(
                Projectile(
                    kind="timeball",
                    x=sx, y=sy, vx=(dx / mag) * 180.0, vy=(dy / mag) * 180.0,
                    damage=20, owner_id="mourgarth", w=12.0, h=12.0, max_range=480.0,
                    time_freeze_duration=2.5,
                )
            )
            self.pending_sfx.append("time_freeze")

    def update_ai(
        self,
        dt: float,
        target_box: Box,
        solids: List[Box],
        platforms: List[Box],
        world_width: float,
    ) -> Optional[EnemyAttackHit]:
        self.update_status_timers(dt)
        self.guitar_wave_triggered = False
        self.quake_triggered = False
        if not self.alive or self.state == "cutscene":
            return None
        if self.is_time_frozen:
            return None

        eff_dt = dt * self.speed_scale()
        enraged = self.hp < (self.max_hp * 0.5)
        self.hover_phase += eff_dt * 2.8
        self.attack_cd = max(0.0, self.attack_cd - eff_dt)
        self.shield_cd = max(0.0, self.shield_cd - eff_dt)

        dx = target_box.centerx - self.box.centerx
        if abs(dx) > 8.0 and self.state in ("hover", "ranged_windup"):
            self.facing = 1 if dx > 0 else -1

        # Art's 50 HP Shield can be activated periodically (fair 18s CD; Mourgarth attacks freely while shielded!)
        if self.shield_hp <= 0 and self.shield_cd <= 0.0 and self.state == "hover":
            self.shield_hp = self.max_shield_hp
            self.is_guarding = True
            self.shield_cd = 18.0 if not enraged else 15.0
            self.pending_sfx.append("shield_block")

        # 1. Classic 4-Armed Dive Strike (FULL 50 HP damage, clear 0.92s windup with locked final 0.36s telegraph!)
        if self.state == "dive_windup":
            self.state_timer -= eff_dt
            # First half glides into strike range; final 0.36s LOCKS position so the player can read the white floor lines & dodge!
            if self.state_timer > 0.36:
                tx = max(self.min_x, min(self.max_x - self.w, target_box.centerx - self.facing * 46.0 - self.w * 0.5))
                ty = min(self.ground_y - self.h, max(54.0, target_box.bottom - self.h + 2.0))
                self.x += (tx - self.x) * min(1.0, eff_dt * 4.2)
                self.y += (ty - self.y) * min(1.0, eff_dt * 4.4)
            if self.state_timer <= 0.0:
                self.state = "dive_strike"
                self.state_timer = 0.38
                self.strike_dealt = False
                self.pending_sfx.append("melee")
            return None

        if self.state == "dive_strike":
            self.state_timer -= eff_dt
            atk: Optional[EnemyAttackHit] = None
            if not self.strike_dealt:
                self.strike_dealt = True
                atk = EnemyAttackHit(
                    box=self.four_arm_hitbox(),
                    damage=self.melee_damage,
                    attacker_x=self.box.centerx,
                )
            if self.state_timer <= 0.0:
                self.state = "hover"
                self.attack_cd = 1.85 if enraged else 2.20
            return atk

        # 2. Ranged Hero Weapon (Kira Crossbow OR Phil Staff — ONE at a time!)
        if self.state == "ranged_windup":
            self.state_timer -= eff_dt
            hover_y = min(self.ground_y - self.h - 10.0, max(78.0, target_box.bottom - self.h - 14.0))
            self.y += (hover_y + math.sin(self.hover_phase) * 6.0 - self.y) * min(1.0, eff_dt * 3.0)
            if self.state_timer <= 0.0:
                if self.active_weapon == "crossbow":
                    self._fire_crossbow_volley(target_box)
                else:
                    self._fire_staff_orb(target_box)
                self.state = "hover"
                self.attack_cd = 1.85 if enraged else 2.20
            return None

        # 3. Mourgarth-Head Scepter Quake Drop (shakes courtyard & knocks hero off high balconies!)
        if self.state == "scepter_slam":
            self.state_timer -= eff_dt
            if self.state_timer > 0.38:
                self.y += (56.0 - self.y) * min(1.0, eff_dt * 4.5)
            else:
                self.y = min(self.ground_y - self.h, self.y + 390.0 * eff_dt)
                if self.y >= self.ground_y - self.h - 2.0 and not self.strike_dealt:
                    self.strike_dealt = True
                    self.quake_triggered = True
                    self.pending_sfx.append("karkinos_slam")
            if self.state_timer <= 0.0:
                self.state = "hover"
                self.attack_cd = 2.10 if enraged else 2.50
            return None

        # Default state: Calm, dignified levitation near the player's floor (1st OR 2nd floor balconies — never zipping wildly across the whole map!)
        flank_offset = 96.0 if (self.attack_cycle_idx % 2 == 0) else -96.0
        desired_x = max(self.min_x, min(self.max_x - self.w, target_box.centerx + flank_offset - self.w * 0.5))
        # Tracks player elevation smoothly so Mourgarth hovers just above ground OR right up to 2nd-floor balconies!
        base_y = min(self.ground_y - self.h - 8.0, max(76.0, target_box.bottom - self.h - 16.0))
        desired_y = base_y + math.sin(self.hover_phase) * 10.0
        self.x += (desired_x - self.x) * min(1.0, eff_dt * 1.45)
        self.y += (desired_y - self.y) * min(1.0, eff_dt * 2.1)

        if self.attack_cd <= 0.0:
            # Clean readable rotation across 50 HP 4-arm strike + all Level 14 weapons (NO guitar levitation!)
            pattern = ("four_arms", "crossbow", "staff", "four_arms", "scepter", "staff", "crossbow")
            choice = pattern[self.attack_cycle_idx % len(pattern)]
            self.attack_cycle_idx += 1
            self.active_weapon = choice
            if choice == "four_arms":
                self.state = "dive_windup"
                self.state_timer = 0.84 if enraged else 0.96
                self.pending_sfx.append("karkinos_roar")
            elif choice in ("crossbow", "staff"):
                self.state = "ranged_windup"
                self.state_timer = 0.58 if enraged else 0.70
            else:
                self.state = "scepter_slam"
                self.state_timer = 0.90
                self.strike_dealt = False
                self.pending_sfx.append("karkinos_roar")

        return None
