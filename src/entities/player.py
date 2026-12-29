"""Player actor combining HeroConfig, abilities, melee combat, and Level 0 rewards."""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Optional

from src.data.heroes import HERO_MAP, HeroConfig
from src.entities.abilities import (
    ArtShieldAbility,
    BaseAbility,
    KiraCrossbowAbility,
    LenaGuitarAbility,
    PhilMagicAbility,
    VicWeakSpotAbility,
)
from src.entities.actor import Actor, Box
from src.entities.projectile import Projectile


@dataclass
class MeleeStrike:
    box: Box
    damage: int
    owner_id: str
    attacker_x: float
    can_crit_weak_spot: bool
    is_heavy_sword: bool = False
    combo_step: int = 1
    is_air_strike: bool = False
    is_pogo_down: bool = False


class Player(Actor):
    """Playable hero controller decoupled from rendering."""

    def __init__(self, hero_id: str, x: float, y: float) -> None:
        self.config: HeroConfig = HERO_MAP[hero_id]
        super().__init__(x=x, y=y, w=16.0, h=30.0, max_hp=self.config.max_hp)

        self.hero_level = 3 if hero_id == "lena" else 1
        self.base_melee_damage = self.config.melee_damage
        self.can_repair = False
        self.melee_cooldown = self.config.melee_cooldown
        self.melee_range = self.config.melee_range
        self.melee_cd_timer = 0.0
        self.melee_anim_timer = 0.0
        self.combo_step = 0
        self.combo_window_timer = 0.0
        self.last_strike_style = ""
        self.last_strike_vfx_timer = 0.0
        self.last_strike_facing = 1
        self.squash_x = 1.0
        self.squash_y = 1.0
        self._was_on_ground_vis = True
        self.skill_anim_timer = 0.0
        self.level_up_vfx_timer = 0.0
        self.is_sprinting = False
        self.sprint_time = 0.0
        self.is_crouching = False
        self._stand_h = 30.0
        self._crouch_h = 19.0
        self.is_climbing = False
        self.climb_vine_x = 0.0
        self.climb_vine_top = 0.0
        self.climb_vine_bottom = 0.0
        self.climb_phase = 0.0
        self._climb_sfx_timer = 0.0

        # Rewards unlocked after Level 1, pets (Kira's Creep!) & Shop upgrades!
        self.has_reward_sword = False
        self.reward_granted = False
        self.has_creep_pet = False
        self.speed_bonus_mult = 1.0
        self.damage_taken_mult = 1.0  # 0.0 Peaceful, 1.0 Easy, 1.5 Medium (exact float!), 2.0 Hard
        self.petrified_timer = 0.0  # Level 12 boss eye bullets turn hero to stone for 2.5s!
        self.tv_trapped_timer = 0.0  # Level 15 TV-Monster traps hero inside a TV cube for 5.0s!
        self.guitar_levitate_timer = 0.0  # Level 22 Mourgarth guitar wave lifts hero into the air & immobilizes for 2.5s!
        self.guitar_levitate_target_y = 110.0
        self.guitar_levitate_phase = 0.0
        self.cable_snared_timer = 0.0  # Level 13 immortal floor cables grab hero's legs (0 damage, no movement!)
        self.cable_snare_immune_timer = 0.0
        self.weapon_disarmed = False  # Level 17 Trash Monster right magnetic claw steals Art/Phil/Lena weapon permanently for the fight (Vic immune!)
        self.masha_can_fly = (hero_id == "lena")  # Masha Lv.2 & Lena Lv.3: double-tap Space flight!
        self.is_flying = False
        self._fly_tap_timer = 0.0
        self.flight_hover_t = 0.0
        self.flight_tilt = 0.0
        self.can_double_jump = False  # Unlocked at Art Lv.4 (Level 16 Fuel mine)!
        self._double_jump_used = False
        self.double_jump_anim_timer = 0.0
        self.just_double_jumped = False
        self.kira_style_unlocked = False
        self.kira_stealth_unlocked = False  # v0.18.0: Kira Lv.4 hood grants invisibility starting from Level 18+!
        self.stealth_revealed_timer = 0.0   # Attacking while invisible reveals Kira to enemies for 5.0 seconds!
        self.kira_hood_on = False
        self.kira_hood_anim = 0.0  # 0.0 (down) -> 1.0 (fully pulled up with animation!)
        self.kira_neon_on = False
        # Level 24+: Kira mounts & flies astride Grown Winged Creep on [C] with smooth aerodynamic wingbeat flight!
        self.kira_creep_mount_unlocked = False
        self.kira_creep_mounting = False
        self.kira_creep_mount_t = 0.0
        self.kira_creep_mount_start_y = 0.0
        self.kira_creep_mounted = False
        self.kira_creep_wing_t = 0.0
        self.kira_creep_wing_prev = 0.0
        self.kira_creep_just_flapped = False
        self.kira_creep_tilt = 0.0
        self.kira_creep_dismount_t = 0.0
        self.kira_creep_dismount_x = 0.0
        self.kira_creep_dismount_y = 0.0
        self.kira_creep_dismount_facing = 1
        # Level 24 ONLY (after Vell's sacrifice): Vic activates powerful 2x Exoskeleton on [E]!
        self.vic_exo_unlocked = False
        self.vic_exo_active = False
        self.vic_exo_flash = 0.0
        self._applied_shop_upgrades: set[str] = set()

        # Assign hero-specific Lv.1 ability
        self.ability: BaseAbility = self._create_ability(hero_id)
        self.anim_state = "idle"
        self.last_hit_side = "front"
        self.pending_sfx: list[str] = []

    def hitboxes(self) -> dict[str, Box]:
        """Splits player into directional 'front' and 'back' hitboxes that mirror on turn."""
        half_w = self.w * 0.5
        if self.facing >= 0:
            return {
                "back": Box(self.x, self.y, half_w, self.h),
                "front": Box(self.x + half_w, self.y, half_w, self.h),
            }
        return {
            "front": Box(self.x, self.y, half_w, self.h),
            "back": Box(self.x + half_w, self.y, half_w, self.h),
        }

    def resolve_hit_side(self, attacker_x: Optional[float] = None, hit_box: Optional[Box] = None) -> str:
        """Determines whether an incoming attack hit the player's 'front' or 'back'."""
        if attacker_x is not None:
            is_in_front = (attacker_x >= self.box.centerx and self.facing >= 0) or (
                attacker_x <= self.box.centerx and self.facing < 0
            )
            return "front" if is_in_front else "back"
        if hit_box is not None:
            zones = self.hitboxes()
            if hit_box.intersects(zones["back"]) and not hit_box.intersects(zones["front"]):
                return "back"
        return "front"

    @staticmethod
    def _create_ability(hero_id: str) -> BaseAbility:
        if hero_id == "art":
            return ArtShieldAbility(max_hp=25, hp=25)
        if hero_id == "kira":
            return KiraCrossbowAbility(left_ammo=5, right_ammo=5)
        if hero_id == "phil":
            return PhilMagicAbility(fireball_ammo=2)
        if hero_id == "vic":
            return VicWeakSpotAbility(bonus_damage=5)
        if hero_id == "lena":
            return LenaGuitarAbility(damage=15, max_timeballs=2, timeball_ammo=2)
        return BaseAbility()

    @property
    def hero_id(self) -> str:
        return self.config.id

    @property
    def melee_damage(self) -> int:
        if self.is_weapon_disarmed:
            # Weapon stolen by magnet: Art loses his +5 sword bonus (fights with bare hands at base_melee_damage)!
            return self.base_melee_damage
        # Sword adds flat +5 melee damage (so Lv.1 Art+Sword=10, Lv.2 Art+Sword=15!)
        return self.base_melee_damage + (5 if self.has_reward_sword else 0)

    @property
    def is_weapon_disarmed(self) -> bool:
        return self.weapon_disarmed

    def apply_weapon_magnet(self) -> bool:
        """Level 17 Trash Monster magnet claw: steals Art's sword-blaster, Phil's staff, or Lena's guitar
        for the rest of the battle (does NOT return!). Art's energy shield & bare-handed melee (-5 dmg) STILL work!
        Vic's gloves & goggles are IMMUNE (returns False)."""
        if self.hero_id == "vic" or not self.alive:
            return False
        self.weapon_disarmed = True
        if isinstance(self.ability, ArtShieldAbility):
            self.ability.blaster_mode = False
        self.pending_sfx.append("magnet_pull")
        return True

    def restore_weapon(self) -> None:
        self.weapon_disarmed = False

    def heal(self, amount: float | int) -> int:
        """Heals player up to max_hp using exact fractional _hp. Returns rounded HP restored."""
        if not self.alive or amount <= 0:
            return 0
        before = self._hp
        self._hp = min(float(self.max_hp), self._hp + float(amount))
        return int(round(self._hp - before))

    def level_up_to_2(self, play_celebration: bool = True) -> str:
        """Upgrades hero from Level 1 -> Level 2 with +20 HP, +5 base melee, and class upgrade."""
        if self.hero_level >= 2:
            return ""
        self.hero_level = 2
        self.max_hp += 20
        self.hp = min(self.max_hp, self.hp + 20)
        self.base_melee_damage += 5
        if play_celebration:
            self.level_up_vfx_timer = 2.6
            self.pending_sfx.append("level_up")

        if isinstance(self.ability, ArtShieldAbility):
            self.ability.upgrade_to_level2()
            return "УРОВЕНЬ 2! +20 HP, +5 урона, ДВОЙНОЙ ЩИТ (с 2 сторон)"
        if isinstance(self.ability, KiraCrossbowAbility):
            self.ability.upgrade_to_level2()
            return "УРОВЕНЬ 2! +20 HP, +5 урона, стрелы усилены до 10 урона (5+5)"
        if isinstance(self.ability, PhilMagicAbility):
            self.ability.upgrade_to_level2(self.base_melee_damage)
            return "УРОВЕНЬ 2! +20 HP, +5 урона, 4 Огня и 4 Льда (10 ур., кд 5с)"
        if isinstance(self.ability, VicWeakSpotAbility):
            self.ability.upgrade_to_level2(self.base_melee_damage)
            return "УРОВЕНЬ 2! +20 HP, +5 урона, Фаерболл (10 / 15 в слабое место)"
        if self.hero_id == "masha":
            self.masha_can_fly = True
            return "УРОВЕНЬ 2! +20 HP, +5 урона, ПОЛЁТ (двойной Пробел)!"
        return "УРОВЕНЬ 2! +20 HP, +5 урона"

    def level_up_to_3(self, play_celebration: bool = True) -> str:
        """Upgrades hero to Level 3 (+20 HP, +5 base melee, Vic +1 Fireball OR Art Sword Blaster!)."""
        if self.hero_level >= 3:
            return ""
        if self.hero_level < 2:
            self.level_up_to_2(play_celebration=False)
        self.hero_level = 3
        self.max_hp += 20
        self.hp = min(self.max_hp, self.hp + 20)
        self.base_melee_damage += 5
        if play_celebration:
            self.level_up_vfx_timer = 2.6
            self.pending_sfx.append("level_up")

        if isinstance(self.ability, ArtShieldAbility):
            self.ability.upgrade_to_level3()
            return "УРОВЕНЬ 3! +20 HP, +5 урона, МЕЧ-БЛАСТЕР (10 фаерболлов по 10 HP)"
        if isinstance(self.ability, KiraCrossbowAbility):
            self.ability.upgrade_to_level3()
            return "УРОВЕНЬ 3! +20 HP, +5 урона, стрелы усилены до 15 урона (5+5)"
        if isinstance(self.ability, PhilMagicAbility):
            self.ability.upgrade_to_level3(self.base_melee_damage)
            return "УРОВЕНЬ 3! +20 HP, +5 урона, 2 ЭНЕРГОБОЛЛА (×2 урон роботам!)"
        if isinstance(self.ability, VicWeakSpotAbility):
            self.ability.upgrade_to_level3(refill_all=not play_celebration, base_damage=self.base_melee_damage)
            return "УРОВЕНЬ 3! +20 HP, +5 урона, +1 Фаерболл (2 шт., 15 ур., кд 5с)"
        return "УРОВЕНЬ 3! +20 HP, +5 урона"

    def level_up_to_4(self, play_celebration: bool = True) -> str:
        """Upgrades Vic (Repair), Phil (2 Timeballs 2.5s freeze + [C] 2x Speed Haste), OR Kira (+5 bolts each!) to Level 4!"""
        if self.hero_level >= 4:
            return ""
        if self.hero_level < 3:
            self.level_up_to_3(play_celebration=False)
        self.hero_level = 4
        self.max_hp += 20
        self.hp = min(self.max_hp, self.hp + 20)
        self.base_melee_damage += 5
        if play_celebration:
            self.level_up_vfx_timer = 2.6
            self.pending_sfx.append("level_up")
        if isinstance(self.ability, PhilMagicAbility):
            self.ability.upgrade_to_level4(self.base_melee_damage)
            return "УРОВЕНЬ 4! +20 HP, +5 урона, 2 ТАЙМБОЛЛА (2,5с) и УСКОРЕНИЕ x2 [C]"
        if isinstance(self.ability, ArtShieldAbility):
            self.can_double_jump = True
            return "УРОВЕНЬ 4! +20 HP, +5 урона, ДВОЙНОЙ ПРЫЖОК!"
        if isinstance(self.ability, KiraCrossbowAbility):
            self.ability.upgrade_to_level4()
            return "УРОВЕНЬ 4! +20 HP, +5 урона, КАПЮШОН-НЕВИДИМКА ([Ctrl] с 18 ур.)!"
        if isinstance(self.ability, VicWeakSpotAbility):
            self.ability.upgrade_to_level4(self.base_melee_damage)
        self.can_repair = True
        return "УРОВЕНЬ 4! +20 HP, +5 урона, Фаерболл 20 ур. и ПОЧИНКА ВЕЩЕЙ"

    def try_phil_haste(self) -> bool:
        """Activates Phil Lv.4 2x speed boost for 5.0 seconds on [C] (2 uses per level)."""
        if not self.alive or self.is_petrified or self.is_time_frozen or self.is_guitar_levitated:
            return False
        if isinstance(self.ability, PhilMagicAbility) and self.ability.activate_haste():
            self.pending_sfx.append("time_haste")
            return True
        return False

    def apply_shop_upgrades(self, upgrades: set[str]) -> None:
        """Applies purchased Shop upgrades idempotently to this hero instance."""
        if self.hero_id == "art" and "art_speed" in upgrades and "art_speed" not in self._applied_shop_upgrades:
            self._applied_shop_upgrades.add("art_speed")
            self.speed_bonus_mult = 1.10
        if self.hero_id == "kira" and "kira_style" in upgrades and "kira_style" not in self._applied_shop_upgrades:
            self._applied_shop_upgrades.add("kira_style")
            self.kira_style_unlocked = True
        if self.hero_id == "phil" and "phil_extra_spells" in upgrades and "phil_extra_spells" not in self._applied_shop_upgrades:
            self._applied_shop_upgrades.add("phil_extra_spells")
            if isinstance(self.ability, PhilMagicAbility):
                self.ability.apply_shop_upgrade()
        if self.hero_id == "vic" and "vic_extra_fireball" in upgrades and "vic_extra_fireball" not in self._applied_shop_upgrades:
            self._applied_shop_upgrades.add("vic_extra_fireball")
            if isinstance(self.ability, VicWeakSpotAbility):
                self.ability.apply_shop_upgrade()

    def toggle_kira_hood(self) -> bool:
        if self.hero_id == "kira" and (self.kira_style_unlocked or self.kira_stealth_unlocked):
            self.kira_hood_on = not self.kira_hood_on
            self.pending_sfx.append("stealth_cloak" if self.kira_stealth_unlocked else "ui_move")
            return True
        return False

    @property
    def is_invisible(self) -> bool:
        """True when Kira (Lv.4, Level 18+) has her stealth hood raised and hasn't been spotted for 5s!"""
        return (
            self.hero_id == "kira"
            and self.alive
            and self.kira_stealth_unlocked
            and self.kira_hood_on
            and self.stealth_revealed_timer <= 0.0
        )

    def trigger_stealth_reveal(self, duration: float = 5.0) -> bool:
        """Attacking an enemy while wearing the stealth hood reveals Kira to enemies for 5.0s!"""
        if self.hero_id == "kira" and self.kira_stealth_unlocked and self.kira_hood_on:
            self.stealth_revealed_timer = max(self.stealth_revealed_timer, float(duration))
            return True
        return False

    def toggle_kira_neon(self) -> bool:
        if self.hero_id != "kira":
            return False
        if self.kira_creep_mount_unlocked:
            if self.kira_creep_mounted or self.kira_creep_mounting:
                self.kira_creep_dismount_t = 0.42
                self.kira_creep_dismount_x = self.box.centerx
                self.kira_creep_dismount_y = self.box.bottom - 10.0
                self.kira_creep_dismount_facing = self.facing
                self.kira_creep_mounted = False
                self.kira_creep_mounting = False
                self.kira_creep_mount_t = 0.0
                self.kira_creep_tilt = 0.0
                self.vy = -95.0
                if self.kira_style_unlocked:
                    self.kira_neon_on = False
                self.pending_sfx.append("jump")
                return True
            # Start smooth animated vault onto Grown Winged Creep + activate neon!
            self.kira_creep_dismount_t = 0.0
            self.kira_creep_mounting = True
            self.kira_creep_mount_t = 0.0
            self.kira_creep_mount_start_y = self.y
            self.kira_creep_wing_t = 0.0
            self.kira_creep_wing_prev = 0.0
            self.kira_creep_tilt = 0.0
            self.vx = 0.0
            self.vy = 0.0
            self._set_crouching(False)
            if self.kira_style_unlocked:
                self.kira_neon_on = True
            self.pending_sfx.append("jump")
            return True
        if self.kira_style_unlocked:
            self.kira_neon_on = not self.kira_neon_on
            self.pending_sfx.append("ui_select")
            return True
        return False

    def activate_vic_exoskeleton(self) -> bool:
        """Level 24 ONLY (after Vell's sacrifice): activates Vic's massive Exoskeleton (2x ALL stats!)."""
        if self.hero_id != "vic" or not self.vic_exo_unlocked or self.vic_exo_active or not self.alive:
            return False
        self.vic_exo_active = True
        self.vic_exo_flash = 0.90
        self.max_hp = int(self.max_hp * 2)
        self._hp = float(self.max_hp)
        self.hp = self.max_hp
        self.base_melee_damage = int(self.base_melee_damage * 2)
        self.speed_bonus_mult *= 1.55
        self.melee_cooldown = max(0.18, self.melee_cooldown * 0.55)
        self.melee_range = int(round(self.melee_range * 1.45))
        if isinstance(self.ability, VicWeakSpotAbility):
            self.ability.max_fireballs = max(2, self.ability.max_fireballs * 2)
            self.ability.fireball_ammo = self.ability.max_fireballs
            self.ability.fireball_damage = self.base_melee_damage
        self.pending_sfx.append("level_up")
        return True

    @property
    def can_see_weak_spots(self) -> bool:
        return isinstance(self.ability, VicWeakSpotAbility)

    @property
    def is_shield_active(self) -> bool:
        return isinstance(self.ability, ArtShieldAbility) and self.ability.active

    @property
    def sprite_prefix(self) -> str:
        if self.hero_id == "art" and self.has_reward_sword and not self.is_weapon_disarmed:
            return "art_sword"
        if self.hero_id == "phil":
            if self.is_weapon_disarmed:
                return "phil_unarmed"
            if isinstance(self.ability, PhilMagicAbility):
                if self.ability.selected_spell == "freezeball":
                    return "phil_ice"
                if self.ability.selected_spell == "energyball":
                    return "phil_energy"
                if self.ability.selected_spell == "timeball":
                    return "phil_time"
        if self.hero_id == "lena" and self.is_weapon_disarmed:
            return "lena_unarmed"
        return self.hero_id

    @property
    def is_petrified(self) -> bool:
        return self.petrified_timer > 0.0

    @property
    def is_tv_trapped(self) -> bool:
        return self.tv_trapped_timer > 0.0

    @property
    def is_guitar_levitated(self) -> bool:
        return self.guitar_levitate_timer > 0.0

    def apply_guitar_levitate(self, duration: float = 2.5, lift_height: float = 56.0) -> None:
        """Level 22 Mourgarth unavoidable guitar shockwave: lifts hero upward & locks movement for 2.5s!"""
        if not self.alive or duration <= 0.0:
            return
        self.guitar_levitate_timer = max(self.guitar_levitate_timer, float(duration))
        self.guitar_levitate_target_y = max(36.0, self.y - float(lift_height))
        self.guitar_levitate_phase = 0.0
        self.vx = 0.0
        self.vy = 0.0
        self.on_ground = False
        self.is_sprinting = False
        self._set_crouching(False)
        if isinstance(self.ability, ArtShieldAbility):
            self.ability.set_active(False)

    def apply_tv_trap(self, duration: float = 3.5) -> None:
        """TV-Monster remote locks hero inside a TV cube for 3.5 seconds!"""
        if not self.alive or duration <= 0.0:
            return
        self.tv_trapped_timer = max(self.tv_trapped_timer, float(duration))
        self.vx = 0.0
        self.vy = 0.0
        self.is_sprinting = False
        self.is_flying = False
        if isinstance(self.ability, ArtShieldAbility):
            self.ability.set_active(False)
        self.pending_sfx.append("tv_trap")

    @property
    def is_cable_snared(self) -> bool:
        return self.cable_snared_timer > 0.0

    def apply_cable_snare(self, duration: float = 2.0) -> None:
        """Immortal Throne Room floor cable grabs hero's legs: immobilizes movement (0 damage!)."""
        if not self.alive or duration <= 0.0 or self.cable_snare_immune_timer > 0.0:
            return
        self.cable_snared_timer = max(self.cable_snared_timer, float(duration))
        self.vx = 0.0
        self.is_sprinting = False
        self.pending_sfx.append("cable_snare")

    def apply_petrify(self, duration: float = 2.5) -> None:
        if not self.alive or duration <= 0.0:
            return
        self.petrified_timer = max(self.petrified_timer, float(duration))
        self.vx = 0.0
        self.is_sprinting = False
        self.is_climbing = False
        if isinstance(self.ability, ArtShieldAbility):
            self.ability.set_active(False)
        self.pending_sfx.append("petrify_hit")

    def can_attack(self) -> bool:
        if not self.alive or self.is_petrified or self.is_time_frozen or self.is_tv_trapped or self.is_guitar_levitated:
            return False
        if self.ability.blocks_attack():
            return False
        return self.melee_cd_timer <= 0.0

    def try_melee(self, down_held: bool = False) -> Optional[MeleeStrike]:
        if not self.can_attack():
            return None
        self.melee_cd_timer = self.melee_cooldown
        self.melee_anim_timer = 0.24
        use_sword = self.has_reward_sword and not self.is_weapon_disarmed

        # 3-hit rhythmic combo chain (1 -> 2 -> 3 Finisher) within 0.58s window!
        if self.combo_window_timer > 0.0:
            self.combo_step = (self.combo_step % 3) + 1
        else:
            self.combo_step = 1
        self.combo_window_timer = 0.58
        self.last_strike_facing = self.facing

        in_air = (not self.on_ground) and (not self.is_climbing) and (not self.is_flying)
        if in_air and down_held:
            # Hollow-Knight style downward POGO air strike!
            self.last_strike_style = "pogo_down"
            self.last_strike_vfx_timer = 0.20
            self.squash_x, self.squash_y = 0.88, 1.16
            if self.vy > 45.0:
                self.vy = 45.0
            self.pending_sfx.append("combo_finisher" if use_sword else "melee")
            hb_x = self.x - 6.0
            hb_w = self.w + 12.0
            hb_y = self.y + self.h - 4.0
            hb_h = 18.0
            return MeleeStrike(
                box=Box(hb_x, hb_y, hb_w, hb_h),
                damage=self.melee_damage,
                owner_id=self.hero_id,
                attacker_x=self.box.centerx,
                can_crit_weak_spot=self.can_see_weak_spots,
                is_heavy_sword=use_sword,
                combo_step=self.combo_step,
                is_air_strike=True,
                is_pogo_down=True,
            )

        extra_reach = 0.0
        if in_air:
            self.last_strike_style = f"air_{self.combo_step}"
            self.last_strike_vfx_timer = 0.20
            self.squash_x, self.squash_y = 1.12, 0.90
            # Brief aerodynamic hang-time on midair swings for responsive air combat!
            if self.vy > 0.0:
                self.vy *= 0.30
            extra_reach = 3.0
        else:
            self.last_strike_style = f"combo_{self.combo_step}"
            self.last_strike_vfx_timer = 0.22 if self.combo_step == 3 else 0.17
            if self.combo_step == 2:
                extra_reach = 3.0
                self.squash_x, self.squash_y = 1.12, 0.92
            elif self.combo_step == 3:
                extra_reach = 6.0
                self.squash_x, self.squash_y = 1.20, 0.86
                self.melee_anim_timer = 0.28
            else:
                self.squash_x, self.squash_y = 1.09, 0.94

        if self.combo_step == 3:
            self.pending_sfx.append("combo_finisher")
        else:
            self.pending_sfx.append("sword_heavy" if use_sword else "melee")

        # Cover full player torso + forward melee reach so enemies standing completely flush
        # / overlapping the hero's body are ALWAYS struck reliably!
        reach = float(self.melee_range) + extra_reach
        hb_x = self.x if self.facing >= 0 else self.x - reach
        hb_w = self.w + reach
        # Focused arm-height strike band (11px tall, slightly taller on air/finisher arcs)
        hb_y = self.y + (8.0 if (in_air or self.combo_step == 3) else 11.0)
        hb_h = 14.0 if (in_air or self.combo_step == 3) else 11.0
        return MeleeStrike(
            box=Box(hb_x, hb_y, hb_w, hb_h),
            damage=self.melee_damage,
            owner_id=self.hero_id,
            attacker_x=self.box.centerx,
            can_crit_weak_spot=self.can_see_weak_spots,
            is_heavy_sword=use_sword,
            combo_step=self.combo_step,
            is_air_strike=in_air,
            is_pogo_down=False,
        )

    def trigger_pogo_bounce(self) -> None:
        """Crisp upward bounce when landing a downward air pogo-strike on an enemy!"""
        self.vy = -225.0
        self.on_ground = False
        self.squash_x, self.squash_y = 0.82, 1.22
        self.pending_sfx.append("combo_finisher")

    def try_ability_action(self, held: bool, just_pressed: bool) -> Optional[Projectile]:
        if not self.alive or self.is_petrified or self.is_time_frozen or self.is_tv_trapped or self.is_guitar_levitated:
            return None

        if isinstance(self.ability, ArtShieldAbility):
            # Art's energy shield STILL works even after Trash Monster pulls his sword-blaster!
            self.ability.set_active(held)
            return None

        if self.is_weapon_disarmed:
            return None

        if isinstance(self.ability, KiraCrossbowAbility):
            if (just_pressed or held) and self.ability.can_fire():
                ox = self.x + self.w + 2 if self.facing >= 0 else self.x - 10
                oy = self.y + 12
                proj = self.ability.fire(ox, oy, self.facing)
                if proj is not None:
                    self.skill_anim_timer = 0.18
                    self.pending_sfx.append("crossbow")
                return proj
            return None

        if isinstance(self.ability, PhilMagicAbility):
            if just_pressed and self.ability.can_cast():
                ox = self.x + self.w + 2 if self.facing >= 0 else self.x - 14
                oy = self.y + 7
                proj = self.ability.cast(ox, oy, self.facing, damage_override=self.base_melee_damage)
                if proj is not None:
                    self.skill_anim_timer = 0.30
                    sfx_n = "energyball" if proj.kind == "energyball" else ("freezeball" if proj.kind == "freezeball" else "fireball")
                    self.pending_sfx.append(sfx_n)
                return proj
            return None

        if isinstance(self.ability, VicWeakSpotAbility):
            if just_pressed and self.ability.can_cast():
                ox = self.x + self.w + 2 if self.facing >= 0 else self.x - 14
                oy = self.y + 7
                proj = self.ability.cast(ox, oy, self.facing, damage_override=self.base_melee_damage)
                if proj is not None:
                    self.skill_anim_timer = 0.30
                    self.pending_sfx.append("fireball")
                return proj
            return None

        if isinstance(self.ability, LenaGuitarAbility):
            if just_pressed and self.ability.can_cast():
                ox = self.x + self.w + 2 if self.facing >= 0 else self.x - 14
                oy = self.y + 8
                proj = self.ability.cast(ox, oy, self.facing, damage_override=self.base_melee_damage)
                if proj is not None:
                    self.skill_anim_timer = 0.32
                    self.pending_sfx.append("time_freeze")
                return proj
            return None

        return None

    def try_art_blaster(self) -> Optional[Projectile]:
        """Lv.3 Art Sword Blaster: fires a rapid 10 HP fireball when blaster_mode is active!"""
        if not self.can_attack() or self.is_weapon_disarmed:
            return None
        if isinstance(self.ability, ArtShieldAbility) and self.ability.can_fire_blaster():
            self.melee_cd_timer = self.ability.blaster_cooldown
            self.melee_anim_timer = 0.16
            ox = self.x + self.w + 2 if self.facing >= 0 else self.x - 14
            oy = self.y + 8
            proj = self.ability.fire_blaster(ox, oy, self.facing)
            if proj is not None:
                self.pending_sfx.append("fireball")
            return proj
        return None

    def switch_spell(self, step: int = 1) -> None:
        if isinstance(self.ability, PhilMagicAbility) and (
            self.ability.freezeball_unlocked
            or self.ability.energyball_unlocked
            or self.ability.timeball_unlocked
        ):
            self.ability.toggle_spell(step=step)
            self.pending_sfx.append("ui_move")
        elif isinstance(self.ability, ArtShieldAbility) and self.ability.blaster_unlocked:
            self.ability.toggle_blaster_mode()
            self.pending_sfx.append("ui_move")

    def grant_level0_reward(self) -> str:
        """Applies Backvit's Level 1 completion gift (Art Sword = +5 melee; Phil Freezeball)."""
        if self.reward_granted:
            return ""
        self.reward_granted = True
        if self.hero_id == "art":
            self.has_reward_sword = True
            return "Получен Меч Баквита (+5 к базовой атаке)"
        if self.hero_id == "phil" and isinstance(self.ability, PhilMagicAbility):
            self.ability.unlock_freezeball()
            return "Получен Фризболл (1 заряд, -50% на 5с)"
        return ""

    def take_damage(
        self,
        amount: float | int,
        attacker_x: Optional[float] = None,
        hit_box: Optional[Box] = None,
        hit_side_override: Optional[str] = None,
    ) -> tuple[int, bool]:
        """Returns (rounded_display_hp_lost, blocked_by_shield).
        Applies difficulty damage multiplier (`damage_taken_mult`) and tracks EXACT fractional `_hp`
        in the engine while HUD displays rounded integer `self.hp`!"""
        scaled = float(amount) * self.damage_taken_mult
        if not self.alive or scaled <= 0.0:
            return (0, False)

        hit_side = hit_side_override if hit_side_override is not None else self.resolve_hit_side(attacker_x=attacker_x, hit_box=hit_box)
        self.last_hit_side = hit_side

        if isinstance(self.ability, ArtShieldAbility) and self.ability.blocks_side(hit_side):
            absorbed, overflow, broke = self.ability.absorb_damage(scaled)
            if broke:
                self.pending_sfx.append("shield_break")
            elif absorbed > 0.0:
                self.pending_sfx.append("shield_block")
            if overflow <= 0.0:
                self.hit_flash_timer = 0.08
                return (0, True)
            scaled = overflow

        self._hp = max(0.0, self._hp - scaled)
        self.hit_flash_timer = 0.14
        self.hurt_timer = 0.18
        self.pending_sfx.append("hit")
        if self._hp <= 0.0:
            self._hp = 0.0
            self.alive = False
        disp_lost = max(1, int(scaled + 0.5))
        return (disp_lost, False)

    def _set_crouching(self, crouch: bool) -> None:
        if crouch and not self.is_crouching:
            self.y += self._stand_h - self._crouch_h
            self.h = self._crouch_h
            self.is_crouching = True
        elif not crouch and self.is_crouching:
            self.y -= self._stand_h - self._crouch_h
            self.h = self._stand_h
            self.is_crouching = False

    def update_player(
        self,
        dt: float,
        move_x: int,
        jump_pressed: bool,
        solids: list[Box],
        platforms: list[Box],
        world_width: float,
        frozen_for_dialogue: bool = False,
        sprint_held: bool = False,
        crouch_held: bool = False,
        move_y: int = 0,
        vines: Optional[list] = None,
    ) -> None:
        self.update_status_timers(dt)
        self.ability.update(dt)
        if self.melee_cd_timer > 0.0:
            self.melee_cd_timer = max(0.0, self.melee_cd_timer - dt)
        if self.melee_anim_timer > 0.0:
            self.melee_anim_timer = max(0.0, self.melee_anim_timer - dt)
        if self.combo_window_timer > 0.0:
            self.combo_window_timer = max(0.0, self.combo_window_timer - dt)
            if self.combo_window_timer <= 0.0:
                self.combo_step = 0
        if self.last_strike_vfx_timer > 0.0:
            self.last_strike_vfx_timer = max(0.0, self.last_strike_vfx_timer - dt)
        # Smooth visual squash & stretch spring recovery (purely visual animation juice!)
        self.squash_x += (1.0 - self.squash_x) * min(1.0, dt * 14.0)
        self.squash_y += (1.0 - self.squash_y) * min(1.0, dt * 14.0)
        if self.on_ground and not self._was_on_ground_vis:
            self.squash_x, self.squash_y = 1.22, 0.80
        elif (not self.on_ground) and self._was_on_ground_vis and self.vy < -40.0:
            self.squash_x, self.squash_y = 0.84, 1.18
        self._was_on_ground_vis = self.on_ground
        if self.skill_anim_timer > 0.0:
            self.skill_anim_timer = max(0.0, self.skill_anim_timer - dt)
        if self.level_up_vfx_timer > 0.0:
            self.level_up_vfx_timer = max(0.0, self.level_up_vfx_timer - dt)
        if self.petrified_timer > 0.0:
            self.petrified_timer = max(0.0, self.petrified_timer - dt)
        if self.tv_trapped_timer > 0.0:
            self.tv_trapped_timer = max(0.0, self.tv_trapped_timer - dt)
        if self.guitar_levitate_timer > 0.0:
            self.guitar_levitate_timer = max(0.0, self.guitar_levitate_timer - dt)
            self.guitar_levitate_phase += dt * 7.0
        if self.stealth_revealed_timer > 0.0:
            self.stealth_revealed_timer = max(0.0, self.stealth_revealed_timer - dt)
        if self.cable_snared_timer > 0.0:
            self.cable_snared_timer = max(0.0, self.cable_snared_timer - dt)
            if self.cable_snared_timer <= 0.0:
                self.cable_snare_immune_timer = 2.4
        elif self.cable_snare_immune_timer > 0.0:
            self.cable_snare_immune_timer = max(0.0, self.cable_snare_immune_timer - dt)
        # Smooth hand-pulled hood animation (~0.46s so reaching behind + pulling over head reads clearly!)
        target_hood = 1.0 if self.kira_hood_on else 0.0
        if self.kira_hood_anim < target_hood:
            self.kira_hood_anim = min(1.0, self.kira_hood_anim + dt * 2.15)
        elif self.kira_hood_anim > target_hood:
            self.kira_hood_anim = max(0.0, self.kira_hood_anim - dt * 2.15)

        if self._fly_tap_timer > 0.0:
            self._fly_tap_timer = max(0.0, self._fly_tap_timer - dt)
        if self.is_flying:
            self.flight_hover_t += dt * 5.8
        else:
            self.flight_tilt *= max(0.0, 1.0 - dt * 10.0)
        if self.double_jump_anim_timer > 0.0:
            self.double_jump_anim_timer = max(0.0, self.double_jump_anim_timer - dt)
        if self.vic_exo_flash > 0.0:
            self.vic_exo_flash = max(0.0, self.vic_exo_flash - dt * 1.5)
        self.kira_creep_just_flapped = False
        if self.kira_creep_dismount_t > 0.0:
            self.kira_creep_dismount_t = max(0.0, self.kira_creep_dismount_t - dt)
            self.kira_creep_dismount_x -= self.kira_creep_dismount_facing * 135.0 * dt
            self.kira_creep_dismount_y -= 115.0 * dt
        if self.kira_creep_mounted or self.kira_creep_mounting:
            self.kira_creep_wing_prev = self.kira_creep_wing_t
            wing_rate = 11.5 if (self.kira_creep_mounting or self.vy < -25.0) else (8.8 if abs(self.vx) > 25.0 else 7.4)
            self.kira_creep_wing_t += dt * wing_rate
            # Detect powerful downward wingbeat (crossing 2*pi*k + 1.2) -> wind gust burst + gentle lift pulse!
            prev_cycle = int((self.kira_creep_wing_prev + 0.5) / (math.pi * 2.0))
            curr_cycle = int((self.kira_creep_wing_t + 0.5) / (math.pi * 2.0))
            if curr_cycle > prev_cycle:
                self.kira_creep_just_flapped = True
        self.just_double_jumped = False

        if not self.alive:
            self._set_crouching(False)
            self.is_climbing = False
            self.is_flying = False
            self.vx = 0.0
            self.is_sprinting = False
            self.sprint_time = 0.0
            self.move_and_collide(dt, solids, platforms, world_width)
            self.anim_state = "death"
            return

        if self.guitar_levitate_timer > 0.0:
            # Lifted helplessly into the air by Mourgarth's unavoidable guitar wave for 5.0 seconds!
            self._set_crouching(False)
            self.is_climbing = False
            self.is_flying = False
            self.vx = 0.0
            self.vy = 0.0
            self.on_ground = False
            self.is_sprinting = False
            self.sprint_time = 0.0
            if isinstance(self.ability, ArtShieldAbility):
                self.ability.set_active(False)
            bob = math.sin(self.guitar_levitate_phase) * 3.5
            desired_y = self.guitar_levitate_target_y + bob
            self.y += (desired_y - self.y) * min(1.0, dt * 6.5)
            self.anim_state = "fall"
            return

        if frozen_for_dialogue or self.is_petrified or self.is_time_frozen or self.tv_trapped_timer > 0.0:
            self._set_crouching(False)
            self.is_climbing = False
            self.is_flying = False
            self.vx = 0.0
            self.is_sprinting = False
            self.sprint_time = 0.0
            if isinstance(self.ability, ArtShieldAbility):
                self.ability.set_active(False)
            if self.tv_trapped_timer <= 0.0:
                self.move_and_collide(dt, solids, platforms, world_width)
            else:
                self.vy = 0.0
            self.anim_state = "idle"
            return

        # Realistic Vine Climbing (Level 8 Forest Glade: climb UP with W or DOWN with S between tiers!)
        just_grabbed_vine = False
        if vines and not self.is_climbing and move_y != 0 and not self.is_shield_active:
            for v in vines:
                near_x = abs(self.box.centerx - v.x) <= 16.0
                if not near_x:
                    continue
                can_grab_up = move_y < 0 and (v.top_y - 12.0 <= self.y + self.h <= v.bottom_y + 10.0) and (self.y + self.h > v.top_y + 6.0)
                can_grab_down = move_y > 0 and (v.top_y - 8.0 <= self.y + self.h <= v.bottom_y - 12.0)
                if can_grab_up or can_grab_down:
                    self._set_crouching(False)
                    self.is_climbing = True
                    just_grabbed_vine = True
                    self.climb_vine_x = v.x
                    self.climb_vine_top = v.top_y
                    self.climb_vine_bottom = v.bottom_y
                    self.vx = 0.0
                    self.vy = 0.0
                    self.on_ground = False
                    if can_grab_down and self.y + self.h <= v.top_y + 6.0:
                        self.y = v.top_y - self.h + 10.0
                    break

        if self.is_climbing:
            self._set_crouching(False)
            self.is_sprinting = False
            self.sprint_time = 0.0
            target_x = self.climb_vine_x - self.w * 0.5
            self.x += (target_x - self.x) * min(1.0, dt * 16.0)
            self.vx = 0.0
            # Only SPACE (jump without holding W up) leaps off the vine; holding W climbs up cleanly!
            if jump_pressed and not just_grabbed_vine and move_y >= 0:
                self.is_climbing = False
                self.vy = self.config.jump_velocity * 0.88
                self.vx = move_x * self.config.move_speed
                if move_x != 0:
                    self.facing = 1 if move_x > 0 else -1
                self.pending_sfx.append("jump")
            else:
                climb_spd = 78.0 * self.speed_bonus_mult
                self.vy = move_y * climb_spd
                self.y += self.vy * dt
                if move_y != 0:
                    self.climb_phase += dt * 7.8
                    self._climb_sfx_timer += dt
                    if self._climb_sfx_timer >= 0.28:
                        self._climb_sfx_timer = 0.0
                        self.pending_sfx.append("vine_climb")
                # Step smoothly onto upper tree crown once reaching top!
                if self.y + self.h <= self.climb_vine_top + 2.0 and move_y < 0:
                    self.y = self.climb_vine_top - self.h
                    self.vy = 0.0
                    self.on_ground = True
                    self.is_climbing = False
                # Step smoothly onto lower stone platform once reaching bottom!
                elif self.y + self.h >= self.climb_vine_bottom and move_y > 0:
                    self.y = self.climb_vine_bottom - self.h
                    self.vy = 0.0
                    self.on_ground = True
                    self.is_climbing = False
                # Allow stepping sideways off the vine near top crown or bottom platform!
                elif move_x != 0 and (
                    abs((self.y + self.h) - self.climb_vine_top) <= 14.0
                    or abs((self.y + self.h) - self.climb_vine_bottom) <= 14.0
                ):
                    self.is_climbing = False
                    self.facing = 1 if move_x > 0 else -1
                self.anim_state = "idle"
                return

        wants_crouch = (
            crouch_held
            and self.on_ground
            and not jump_pressed
            and self.melee_anim_timer <= 0.0
            and self.skill_anim_timer <= 0.0
            and not self.is_shield_active
        )
        self._set_crouching(wants_crouch)

        if self.is_cable_snared:
            self._set_crouching(False)
            self.vx = 0.0
            self.is_sprinting = False
            self.sprint_time = 0.0
            if move_x != 0:
                self.facing = 1 if move_x > 0 else -1
            self.move_and_collide(dt, solids, platforms, world_width)
            if self.hurt_timer > 0.0:
                self.anim_state = "hurt"
            elif self.melee_anim_timer > 0.0:
                self.anim_state = "melee"
            elif self.is_shield_active or self.skill_anim_timer > 0.0:
                self.anim_state = "skill"
            else:
                self.anim_state = "idle"
            return

        # Masha Lv.2 Double-Tap Space Flight!
        # Level 24+: Kira smooth animated vault-mount & aerodynamic wingbeat flight astride Grown Winged Creep!
        if self.kira_creep_mounting:
            self._set_crouching(False)
            self.kira_creep_mount_t = min(1.0, self.kira_creep_mount_t + dt / 0.46)
            u = self.kira_creep_mount_t
            # Smooth springy vault arc onto Creep's back as Creep swoops in underneath!
            ease = 1.0 - (1.0 - u) ** 2
            self.y = max(24.0, self.kira_creep_mount_start_y - math.sin(ease * math.pi * 0.72) * 34.0)
            self.vx = 0.0
            self.vy = 0.0
            self.on_ground = False
            self.anim_state = "jump" if u < 0.72 else "crouch"
            if self.kira_creep_mount_t >= 1.0:
                self.kira_creep_mounting = False
                self.kira_creep_mounted = True
                self.vy = -38.0
                self.pending_sfx.append("sprint_dash")
            return

        if self.kira_creep_mounted:
            self._set_crouching(False)
            max_fly = self.config.move_speed * 1.42 * self.speed_bonus_mult * self.speed_scale()
            # Smooth aerodynamic inertia (gliding acceleration & soft deceleration — NOT walking in air!)
            target_vx = move_x * max_fly
            accel_x = 5.4 if move_x != 0 else 2.8
            self.vx += (target_vx - self.vx) * min(1.0, dt * accel_x)
            if move_x != 0:
                self.facing = 1 if move_x > 0 else -1

            if move_y < 0 or jump_pressed:
                target_vy = -132.0
                accel_y = 5.8
            elif move_y > 0 or crouch_held:
                target_vy = 138.0
                accel_y = 6.2
            else:
                # Natural buoyant hover synchronized with Creep's powerful wingbeats!
                target_vy = math.sin(self.kira_creep_wing_t) * 24.0
                accel_y = 4.2
            self.vy += (target_vy - self.vy) * min(1.0, dt * accel_y)
            if self.kira_creep_just_flapped and move_y <= 0 and not crouch_held:
                self.vy -= 18.0

            # Smooth pitch/bank tilt (-10°..+10°) matching flight direction
            target_tilt = (-self.vy / 140.0) * 8.5 + (self.vx / max(1.0, max_fly)) * (-4.5 * self.facing)
            target_tilt = max(-11.0, min(11.0, target_tilt))
            self.kira_creep_tilt += (target_tilt - self.kira_creep_tilt) * min(1.0, dt * 7.5)

            self.x = max(14.0, min(world_width - self.w - 14.0, self.x + self.vx * dt))
            self.y = max(16.0, min(198.0 - self.h, self.y + self.vy * dt))
            self.on_ground = False
            if self.hurt_timer > 0.0:
                self.anim_state = "hurt"
            elif self.melee_anim_timer > 0.0:
                self.anim_state = "melee"
            elif self.skill_anim_timer > 0.0:
                self.anim_state = "skill"
            else:
                # Seated rider posture on Creep's back (never running legs in mid-air!)
                self.anim_state = "crouch"
            return

        if self.masha_can_fly and not self.is_cable_snared:
            if jump_pressed:
                if self.is_flying:
                    if self._fly_tap_timer > 0.0:
                        self.is_flying = False
                        self._fly_tap_timer = 0.0
                    else:
                        self._fly_tap_timer = 0.35
                elif not self.on_ground:
                    # Second tap of Space while airborne -> activate smooth free Flight!
                    self.is_flying = True
                    self._set_crouching(False)
                    self.vy = -30.0
                    self._fly_tap_timer = 0.0
                    self.pending_sfx.append("masha_fly")
                else:
                    self._fly_tap_timer = 0.40

            if self.is_flying:
                self._set_crouching(False)
                max_fly = self.config.move_speed * 1.32 * self.speed_bonus_mult * self.speed_scale()
                # Smooth aerodynamic flight inertia for Lena & Masha (gliding acceleration & soft drift!)
                target_vx = move_x * max_fly
                accel_x = 5.4 if move_x != 0 else 2.8
                self.vx += (target_vx - self.vx) * min(1.0, dt * accel_x)
                if move_x != 0:
                    self.facing = 1 if move_x > 0 else -1

                if move_y < 0 or jump_pressed:
                    target_vy = -128.0
                    accel_y = 5.8
                elif move_y > 0 or crouch_held:
                    target_vy = 132.0
                    accel_y = 6.0
                else:
                    # Gentle buoyant levitation hover wave when coasting!
                    target_vy = math.sin(self.flight_hover_t) * 20.0
                    accel_y = 4.2
                self.vy += (target_vy - self.vy) * min(1.0, dt * accel_y)

                # Smooth aerodynamic pitch/bank tilt (-12°..+12°) matching flight velocity
                target_tilt = (-self.vy / 150.0) * 6.5 + (self.vx / max(1.0, max_fly)) * (-9.5 * self.facing)
                target_tilt = max(-12.0, min(12.0, target_tilt))
                self.flight_tilt += (target_tilt - self.flight_tilt) * min(1.0, dt * 7.5)

                # Apply flight motion without gravity, colliding cleanly with walls/ceilings/floor!
                self.x = max(14.0, min(world_width - self.w - 14.0, self.x + self.vx * dt))
                self.y = max(14.0, self.y + self.vy * dt)
                my_box = self.box
                for solid in solids:
                    if my_box.intersects(solid):
                        if self.vy > 0:
                            self.y = solid.top - self.h
                            self.vy = 0.0
                            self.on_ground = True
                            self.is_flying = False
                            self.flight_tilt = 0.0
                        elif self.vy < 0:
                            self.y = solid.bottom
                            self.vy = 0.0
                        my_box = self.box
                if self.hurt_timer > 0.0:
                    self.anim_state = "hurt"
                elif self.melee_anim_timer > 0.0:
                    self.anim_state = "melee"
                elif self.skill_anim_timer > 0.0:
                    self.anim_state = "skill"
                else:
                    self.anim_state = "jump"
                return

        if self.is_crouching:
            self.vx = 0.0
            self.is_sprinting = False
            self.sprint_time = 0.0
            if move_x != 0:
                self.facing = 1 if move_x > 0 else -1
        else:
            haste_mult = 2.0 if (isinstance(self.ability, PhilMagicAbility) and self.ability.haste_timer > 0.0) else 1.0
            speed = self.config.move_speed * self.speed_bonus_mult * self.speed_scale() * haste_mult
            self.is_sprinting = bool(sprint_held and move_x != 0 and not self.is_shield_active)
            if self.is_shield_active:
                speed *= 0.65
            elif self.is_sprinting:
                speed *= 1.58
                self.sprint_time += dt
            else:
                self.sprint_time = 0.0

            self.vx = move_x * speed
            if move_x != 0:
                self.facing = 1 if move_x > 0 else -1

        if self.on_ground:
            self._double_jump_used = False
            self.double_jump_anim_timer = 0.0

        if jump_pressed and self.on_ground:
            self._set_crouching(False)
            self.vy = self.config.jump_velocity * (1.04 if self.is_sprinting else 1.0)
            self.on_ground = False
            self.pending_sfx.append("jump")
        elif jump_pressed and not self.on_ground and self.can_double_jump and not self._double_jump_used:
            self._set_crouching(False)
            self.vy = self.config.jump_velocity * 0.96
            self._double_jump_used = True
            self.double_jump_anim_timer = 0.36
            self.just_double_jumped = True
            self.pending_sfx.append("double_jump")

        self.move_and_collide(dt, solids, platforms, world_width)

        # Resolve animation state cleanly
        if self.hurt_timer > 0.0:
            self.anim_state = "hurt"
        elif self.melee_anim_timer > 0.0:
            self.anim_state = "melee"
        elif self.is_shield_active or self.skill_anim_timer > 0.0:
            self.anim_state = "skill"
        elif not self.on_ground:
            self.anim_state = "jump" if self.vy < 0 else "fall"
        elif self.is_crouching:
            self.anim_state = "crouch"
        elif abs(self.vx) > 5.0:
            self.anim_state = "sprint" if self.is_sprinting else "run"
        else:
            self.anim_state = "idle"
