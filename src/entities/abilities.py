"""Pluggable hero abilities for Level 1, Level 1 rewards, and Level 2 upgrades."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from src.entities.projectile import Projectile


class BaseAbility:
    def update(self, dt: float) -> None:
        pass

    def blocks_attack(self) -> bool:
        return False

    def hud_status(self) -> str:
        return ""


@dataclass
class ArtShieldAbility(BaseAbility):
    """Art Lv.1: 25 HP frontal shield. Lv.2: Dual shields (front + back) sharing 25 HP.
    Lv.3: Sword Blaster mode (10 fireballs x 10 HP per level, toggled via wheel/Q, same cd as melee)!"""

    max_hp: int = 25
    hp: int = 25
    active: bool = False
    dual_sides: bool = False  # True at Lv.2 -> covers both front and back (only aerial attacks bypass)
    blaster_unlocked: bool = False
    max_blaster_ammo: int = 10
    blaster_ammo: int = 0
    blaster_mode: bool = False  # False = melee sword, True = sword blaster fireball!
    blaster_damage: int = 10
    blaster_speed: float = 240.0
    blaster_cooldown: float = 0.24

    def upgrade_to_level2(self) -> None:
        self.dual_sides = True
        # Shared 25 HP pool (NOT doubled!), restore to full 25 on level-up celebration
        self.hp = self.max_hp

    def upgrade_to_level3(self) -> None:
        self.dual_sides = True
        self.blaster_unlocked = True
        self.max_blaster_ammo = 10
        self.blaster_ammo = 10

    def toggle_blaster_mode(self) -> bool:
        if self.blaster_unlocked:
            self.blaster_mode = not self.blaster_mode
        return self.blaster_mode

    def can_fire_blaster(self) -> bool:
        return self.blaster_unlocked and self.blaster_mode and self.blaster_ammo > 0 and not self.blocks_attack()

    def fire_blaster(self, origin_x: float, origin_y: float, facing: int) -> Optional[Projectile]:
        if not self.can_fire_blaster():
            return None
        self.blaster_ammo -= 1
        return Projectile(
            kind="fireball",
            x=origin_x,
            y=origin_y,
            vx=facing * self.blaster_speed,
            damage=self.blaster_damage,  # 10 HP!
            owner_id="art",
            w=14.0,
            h=14.0,
            max_range=360.0,
            clears_slow=True,
        )

    def set_active(self, want_active: bool) -> None:
        self.active = bool(want_active and self.hp > 0)

    def blocks_attack(self) -> bool:
        """v0.14.0: Art CAN now use his sword and blaster even while his shield is active!"""
        return False

    def blocks_side(self, hit_side: str) -> bool:
        if not self.active or self.hp <= 0:
            return False
        if self.dual_sides:
            return hit_side in ("front", "back")  # Aerial ("top") remains unguarded for future updates
        return hit_side == "front"

    def absorb_damage(self, amount: float | int) -> tuple[float, float, bool]:
        if not self.active or self.hp <= 0 or amount <= 0:
            return (0.0, float(amount), False)
        amt = float(amount)
        absorbed = min(float(self.hp), amt)
        rem_hp = max(0.0, float(self.hp) - absorbed)
        self.hp = int(rem_hp) if rem_hp == int(rem_hp) else rem_hp  # exact float while HUD formats int!
        overflow = amt - absorbed
        broke = self.hp <= 0
        if broke:
            self.hp = 0
            self.active = False
        return (absorbed, overflow, broke)

    def hud_status(self) -> str:
        mode = "2 ЩИТА" if self.dual_sides else "Щит"
        state = "ВКЛ" if self.active else "выкл"
        sh_disp = 0 if self.hp <= 0 else max(1, int(self.hp + 0.5))
        if self.blaster_unlocked:
            atk_m = f"[Бластер {self.blaster_ammo}/{self.max_blaster_ammo}]" if self.blaster_mode else f"Меч | Бластер {self.blaster_ammo}/{self.max_blaster_ammo}"
            return f"{mode} {sh_disp}/25 • {atk_m}"
        return f"{mode}: {sh_disp}/{self.max_hp} ({state})"


@dataclass
class KiraCrossbowAbility(BaseAbility):
    """Kira keeps 5+5 bolts (10 total) on ALL levels; upgrading boosts bolt QUALITY (+5 damage per tier):
    Lv.1: 5+5 bolts @ 5 dmg -> Lv.2: 5+5 @ 10 dmg -> Lv.3/4: 5+5 @ 15 dmg!"""

    left_ammo: int = 5
    right_ammo: int = 5
    max_left_ammo: int = 5
    max_right_ammo: int = 5
    fire_cooldown: float = 0.22
    damage: int = 5
    bolt_speed: float = 285.0
    cooldown_timer: float = 0.0
    use_left_next: bool = True

    def upgrade_to_level2(self) -> None:
        """Kira Lv.2: keeps 5+5 bolts (refilled), boosts bolt damage 5 -> 10!"""
        self.damage = max(self.damage, 10)
        self.left_ammo = self.max_left_ammo
        self.right_ammo = self.max_right_ammo

    def upgrade_to_level3(self) -> None:
        """Kira Lv.3: keeps 5+5 bolts (refilled), boosts bolt damage 10 -> 15!"""
        self.damage = max(self.damage, 15)
        self.left_ammo = self.max_left_ammo
        self.right_ammo = self.max_right_ammo

    def upgrade_to_level4(self) -> None:
        """Kira Lv.4 (v0.18.0): keeps 5+5 bolts @ 15 dmg and unlocks Unlimited Hood Invisibility ([Ctrl]) from Level 18+!"""
        self.damage = max(self.damage, 15)

    def return_bolt(self) -> bool:
        """Creep retrieves a missed bolt stuck in the ground and returns +1 bolt to Kira!"""
        if self.left_ammo < self.max_left_ammo and self.left_ammo <= self.right_ammo:
            self.left_ammo += 1
            return True
        if self.right_ammo < self.max_right_ammo:
            self.right_ammo += 1
            return True
        if self.left_ammo < self.max_left_ammo:
            self.left_ammo += 1
            return True
        return False

    @property
    def total_ammo(self) -> int:
        return self.left_ammo + self.right_ammo

    def update(self, dt: float) -> None:
        if self.cooldown_timer > 0.0:
            self.cooldown_timer = max(0.0, self.cooldown_timer - dt)

    def can_fire(self) -> bool:
        return self.cooldown_timer <= 0.0 and self.total_ammo > 0

    def fire(self, origin_x: float, origin_y: float, facing: int) -> Optional[Projectile]:
        if not self.can_fire():
            return None
        if self.use_left_next and self.left_ammo > 0:
            self.left_ammo -= 1
            y_offset = -2
            self.use_left_next = False
        elif self.right_ammo > 0:
            self.right_ammo -= 1
            y_offset = 2
            self.use_left_next = True
        elif self.left_ammo > 0:
            self.left_ammo -= 1
            y_offset = -2
        else:
            return None

        self.cooldown_timer = self.fire_cooldown
        return Projectile(
            kind="bolt",
            x=origin_x,
            y=origin_y + y_offset,
            vx=facing * self.bolt_speed,
            damage=self.damage,
            owner_id="kira",
            w=10.0,
            h=5.0,
            max_range=218.0,
            drop_after=155.0,
            drop_gravity=720.0,
        )

    def hud_status(self) -> str:
        return f"Арбалеты: {self.left_ammo}+{self.right_ammo} ({self.damage} ур.)"


@dataclass
class PhilMagicAbility(BaseAbility):
    """Phil Lv.1: 2 Fireballs (10s cd) + 1 Freezeball (no cd, 5s slow).
    Lv.2: 4 Fireballs (5s cd) + 4 Freezeballs (5s cd), refills all charges!
    """

    damage: int = 5
    fireball_cooldown: float = 10.0
    freezeball_cooldown: float = 0.0  # 0s at Lv.1 (1 use), 5s at Lv.2 (4 uses)
    projectile_speed: float = 195.0
    max_fireballs: int = 2
    max_freezeballs: int = 1
    fireball_ammo: int = 2
    fireball_cd: float = 0.0

    freezeball_unlocked: bool = False
    freezeball_ammo: int = 0
    freezeball_cd: float = 0.0
    energyball_unlocked: bool = False
    max_energyballs: int = 2
    energyball_ammo: int = 0
    energyball_cd: float = 0.0
    energyball_cooldown: float = 5.0
    timeball_unlocked: bool = False
    max_timeballs: int = 2
    timeball_ammo: int = 0
    timeball_cd: float = 0.0
    timeball_cooldown: float = 5.0
    haste_unlocked: bool = False
    max_haste_uses: int = 1
    haste_uses: int = 0
    haste_timer: float = 0.0
    haste_duration: float = 5.0
    selected_spell: str = "fireball"

    def update(self, dt: float) -> None:
        if self.fireball_cd > 0.0:
            self.fireball_cd = max(0.0, self.fireball_cd - dt)
        if self.freezeball_cd > 0.0:
            self.freezeball_cd = max(0.0, self.freezeball_cd - dt)
        if self.energyball_cd > 0.0:
            self.energyball_cd = max(0.0, self.energyball_cd - dt)
        if self.timeball_cd > 0.0:
            self.timeball_cd = max(0.0, self.timeball_cd - dt)
        if self.haste_timer > 0.0:
            self.haste_timer = max(0.0, self.haste_timer - dt)

    def unlock_freezeball(self) -> None:
        if not self.freezeball_unlocked:
            self.freezeball_unlocked = True
            self.freezeball_ammo = self.max_freezeballs
            self.selected_spell = "freezeball"

    def upgrade_to_level2(self, base_damage: int = 10) -> None:
        """Lv.2 Phil: 4 Fireballs & 4 Freezeballs (all charges refilled!), 5s cd on BOTH, damage = base melee (10)."""
        self.damage = base_damage
        self.freezeball_unlocked = True
        self.max_fireballs = 4
        self.max_freezeballs = 4
        self.fireball_ammo = 4
        self.freezeball_ammo = 4
        self.fireball_cooldown = 5.0
        self.freezeball_cooldown = 5.0
        self.fireball_cd = 0.0
        self.freezeball_cd = 0.0

    def upgrade_to_level3(self, base_damage: int = 15) -> None:
        """Lv.3 Phil: unlocks 2 Energyballs (same properties as fire/freeze, x2 damage vs robots!), damage = base melee (15)."""
        self.damage = base_damage
        self.freezeball_unlocked = True
        self.energyball_unlocked = True
        self.max_energyballs = 2
        self.energyball_ammo = 2
        self.energyball_cooldown = 5.0
        self.energyball_cd = 0.0
        self.selected_spell = "energyball"

    def upgrade_to_level4(self, base_damage: int = 20) -> None:
        """Lv.4 Phil (v0.14.0): unlocks 2 Timeballs (freezes ANY enemy for 2.5s!) + [C] 2x speed Haste (2 uses x 5s)!"""
        self.damage = base_damage
        self.freezeball_unlocked = True
        self.energyball_unlocked = True
        self.timeball_unlocked = True
        self.max_timeballs = 2
        self.timeball_ammo = 2
        self.timeball_cooldown = 5.0
        self.timeball_cd = 0.0
        self.haste_unlocked = True
        self.max_haste_uses = 1
        self.haste_uses = 1
        self.haste_timer = 0.0
        self.selected_spell = "timeball"

    def activate_haste(self) -> bool:
        """Triggers Phil Lv.4 2x speed boost for 5.0 seconds (2 uses per level on [C])."""
        if not self.haste_unlocked or self.haste_uses <= 0 or self.haste_timer > 0.0:
            return False
        self.haste_uses -= 1
        self.haste_timer = self.haste_duration
        return True

    def apply_shop_upgrade(self) -> None:
        """Shop upgrade (100 coins): +1 Fireball and +1 Freezeball per level!"""
        self.max_fireballs += 1
        self.fireball_ammo += 1
        if self.freezeball_unlocked:
            self.max_freezeballs += 1
            self.freezeball_ammo += 1
        else:
            self.max_freezeballs += 1

    def toggle_spell(self, step: int = 1) -> str:
        spells = ["fireball"]
        if self.freezeball_unlocked:
            spells.append("freezeball")
        if self.energyball_unlocked:
            spells.append("energyball")
        if self.timeball_unlocked:
            spells.append("timeball")
        if len(spells) > 1:
            cur = spells.index(self.selected_spell) if self.selected_spell in spells else 0
            delta = -1 if step < 0 else 1
            self.selected_spell = spells[(cur + delta) % len(spells)]
        return self.selected_spell

    def can_cast(self) -> bool:
        if self.selected_spell == "timeball":
            return self.timeball_unlocked and self.timeball_ammo > 0 and self.timeball_cd <= 0.0
        if self.selected_spell == "energyball":
            return self.energyball_unlocked and self.energyball_ammo > 0 and self.energyball_cd <= 0.0
        if self.selected_spell == "freezeball":
            return self.freezeball_unlocked and self.freezeball_ammo > 0 and self.freezeball_cd <= 0.0
        return self.fireball_ammo > 0 and self.fireball_cd <= 0.0

    def cast(self, origin_x: float, origin_y: float, facing: int, damage_override: Optional[int] = None) -> Optional[Projectile]:
        if not self.can_cast():
            return None
        dmg = damage_override if damage_override is not None else self.damage
        if self.selected_spell == "timeball":
            self.timeball_ammo -= 1
            self.timeball_cd = self.timeball_cooldown
            return Projectile(
                kind="timeball",
                x=origin_x,
                y=origin_y,
                vx=facing * self.projectile_speed,
                damage=dmg,
                owner_id="phil",
                w=14.0,
                h=14.0,
                max_range=360.0,
                time_freeze_duration=2.5,
            )
        if self.selected_spell == "energyball":
            self.energyball_ammo -= 1
            self.energyball_cd = self.energyball_cooldown
            return Projectile(
                kind="energyball",
                x=origin_x,
                y=origin_y,
                vx=facing * self.projectile_speed,
                damage=dmg,
                owner_id="phil",
                w=14.0,
                h=14.0,
                max_range=350.0,
                robot_damage_mult=2.0,
            )
        if self.selected_spell == "freezeball":
            self.freezeball_ammo -= 1
            self.freezeball_cd = self.freezeball_cooldown
            return Projectile(
                kind="freezeball",
                x=origin_x,
                y=origin_y,
                vx=facing * self.projectile_speed,
                damage=dmg,
                owner_id="phil",
                w=14.0,
                h=14.0,
                max_range=340.0,
                slow_factor=0.5,
                slow_duration=5.0,
            )
        self.fireball_ammo -= 1
        self.fireball_cd = self.fireball_cooldown
        return Projectile(
            kind="fireball",
            x=origin_x,
            y=origin_y,
            vx=facing * self.projectile_speed,
            damage=dmg,
            owner_id="phil",
            w=14.0,
            h=14.0,
            max_range=340.0,
            clears_slow=True,
        )

    def hud_status(self) -> str:
        fb_cd = f"({self.fireball_cd:.1f}с)" if self.fireball_cd > 0 else ""
        if not self.freezeball_unlocked and not self.energyball_unlocked:
            return f"Фаерболл: {self.fireball_ammo}/{self.max_fireballs}{fb_cd}"
        ib_cd = f"({self.freezeball_cd:.1f}с)" if self.freezeball_cd > 0 else ""
        mf, ef = ("[", "]") if self.selected_spell == "fireball" else ("", "")
        mi, ei = ("[", "]") if self.selected_spell == "freezeball" else ("", "")
        parts = [f"{mf}Огонь:{self.fireball_ammo}/{self.max_fireballs}{fb_cd}{ef}"]
        if self.freezeball_unlocked:
            parts.append(f"{mi}Лёд:{self.freezeball_ammo}/{self.max_freezeballs}{ib_cd}{ei}")
        if self.energyball_unlocked:
            eb_cd = f"({self.energyball_cd:.1f}с)" if self.energyball_cd > 0 else ""
            me, ee = ("[", "]") if self.selected_spell == "energyball" else ("", "")
            parts.append(f"{me}Эн:{self.energyball_ammo}{eb_cd}{ee}")
        if self.timeball_unlocked:
            tb_cd = f"({self.timeball_cd:.1f}с)" if self.timeball_cd > 0 else ""
            mt, et = ("[", "]") if self.selected_spell == "timeball" else ("", "")
            parts.append(f"{mt}Тайм:{self.timeball_ammo}{tb_cd}{et}")
        if self.haste_unlocked:
            ht = f"x2:{self.haste_timer:.1f}с" if self.haste_timer > 0 else f"C:{self.haste_uses}"
            parts.append(ht)
        return " | ".join(parts)


@dataclass
class VicWeakSpotAbility(BaseAbility):
    """Vic Lv.1: Sees weak spots (+5 bonus dmg!). Lv.2: 1 Fireball (10 dmg, scales with hero level -> 15 Lv.3 -> 20 Lv.4, +5 weak spot!).
    Lv.3: +1 Fireball (2 max) with 5s cooldown between shots! Shop: +1 Fireball per level!"""

    bonus_damage: int = 5
    fireball_unlocked: bool = False
    max_fireballs: int = 1
    fireball_ammo: int = 0
    fireball_damage: int = 10
    fireball_cooldown: float = 5.0
    fireball_cd: float = 0.0
    projectile_speed: float = 200.0

    def update(self, dt: float) -> None:
        if self.fireball_cd > 0.0:
            self.fireball_cd = max(0.0, self.fireball_cd - dt)

    def upgrade_to_level2(self, base_damage: int = 10) -> None:
        self.fireball_unlocked = True
        self.fireball_damage = max(self.fireball_damage, base_damage)
        self.max_fireballs = max(self.max_fireballs, 1)
        self.fireball_ammo = max(self.fireball_ammo, 1)
        self.fireball_cooldown = 5.0

    def upgrade_to_level3(self, refill_all: bool = False, base_damage: int = 15) -> None:
        """Lv.3 Vic: +1 Fireball (2 total) with 5s cooldown; fireball damage scales to 15!"""
        self.fireball_unlocked = True
        self.fireball_damage = max(self.fireball_damage, base_damage)
        self.max_fireballs = max(self.max_fireballs, 2)
        self.fireball_cooldown = 5.0
        self.fireball_cd = 0.0
        if refill_all:
            self.fireball_ammo = self.max_fireballs
        else:
            self.fireball_ammo = min(self.max_fireballs, self.fireball_ammo + 1)

    def upgrade_to_level4(self, base_damage: int = 20) -> None:
        """Lv.4 Vic: fireball damage scales with level to 20 (+5 weak spot = 25)!"""
        self.fireball_unlocked = True
        self.fireball_damage = max(self.fireball_damage, base_damage)

    def apply_shop_upgrade(self) -> None:
        """Shop upgrade (100 coins): +1 Fireball per level!"""
        self.fireball_unlocked = True
        self.max_fireballs += 1
        self.fireball_ammo += 1

    def can_cast(self) -> bool:
        return self.fireball_unlocked and self.fireball_ammo > 0 and self.fireball_cd <= 0.0

    def cast(self, origin_x: float, origin_y: float, facing: int, damage_override: Optional[int] = None) -> Optional[Projectile]:
        if not self.can_cast():
            return None
        self.fireball_ammo -= 1
        self.fireball_cd = self.fireball_cooldown
        dmg = damage_override if damage_override is not None else self.fireball_damage
        return Projectile(
            kind="fireball",
            x=origin_x,
            y=origin_y,
            vx=facing * self.projectile_speed,
            damage=dmg,
            owner_id="vic",
            w=14.0,
            h=14.0,
            max_range=340.0,
            clears_slow=True,
        )

    def hud_status(self) -> str:
        if self.fireball_unlocked:
            cd = f" ({self.fireball_cd:.1f}с)" if self.fireball_cd > 0.0 else ""
            return f"Визор (+5) | Огонь ({self.fireball_damage}): {self.fireball_ammo}/{self.max_fireballs}{cd}"
        return "Визор: слабые места (+5)"


@dataclass
class LenaGuitarAbility(BaseAbility):
    """Lena Lv.3 (replaces Masha from Level 15+): 2 Timeballs from her electric guitar
    (exact same freeze properties as Phil's Timeball: 2.5s complete time-stop, 5s cooldown)!"""

    damage: int = 15
    max_timeballs: int = 2
    timeball_ammo: int = 2
    timeball_cooldown: float = 5.0
    timeball_cd: float = 0.0
    projectile_speed: float = 195.0

    def update(self, dt: float) -> None:
        if self.timeball_cd > 0.0:
            self.timeball_cd = max(0.0, self.timeball_cd - dt)

    def can_cast(self) -> bool:
        return self.timeball_ammo > 0 and self.timeball_cd <= 0.0

    def cast(self, origin_x: float, origin_y: float, facing: int, damage_override: Optional[int] = None) -> Optional[Projectile]:
        if not self.can_cast():
            return None
        self.timeball_ammo -= 1
        self.timeball_cd = self.timeball_cooldown
        dmg = damage_override if damage_override is not None else self.damage
        return Projectile(
            kind="timeball",
            x=origin_x,
            y=origin_y,
            vx=facing * self.projectile_speed,
            damage=dmg,
            owner_id="lena",
            w=14.0,
            h=14.0,
            max_range=360.0,
            time_freeze_duration=2.5,
        )

    def hud_status(self) -> str:
        cd = f" ({self.timeball_cd:.1f}с)" if self.timeball_cd > 0.0 else ""
        return f"Таймболл: {self.timeball_ammo}/{self.max_timeballs}{cd} • Полёт (2×Space)"
