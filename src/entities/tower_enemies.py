"""Level 15 (Communication tower) entities:
- TvCube: CRT television cube platform (supports Fire Video burn 1 HP/0.2s, Delete for 12.5s, Trap glass glow!).
- TvMonsterBoss (250 HP): Holographic CRT glitch entity emerging from TV cubes!
  * 25 HP melee punch (single or double hand — always 25 HP!).
  * 100% IMMUNE to ALL projectiles (bolts, fireballs, freezeballs, energyballs, timeballs, blaster!).
  * Teleports abruptly between any arena TV cubes.
  * Remote Control abilities:
    1. Fire Video on TV cubes (1 or several, usually targeting the hero's cube -> 1 HP per 0.2s!).
    2. Trap Hero inside the TV cube they stand on for 5.0 seconds!
    3. Delete any TV cube (usually targeting the hero's cube!) for 12.5 seconds!
  * Defeat: crawls back into a TV cube!
"""

from __future__ import annotations

import random
from dataclasses import dataclass
from typing import Dict, List, Optional

from src.data.enemies import TV_MONSTER_CFG
from src.entities.actor import Actor, Box
from src.entities.enemy import DamageResult
from src.entities.sewer_enemies import EnemyAttackHit


@dataclass
class TvCube:
    """Floating or clustered CRT television cube acting as a solid platform in Level 15."""

    cube_id: int
    x: float
    y: float
    w: float
    h: float
    is_arena: bool = False
    is_spawn: bool = False
    is_anchor: bool = False  # True on spawn/hidden safety cube so arena always has at least one cube!
    fire_timer: float = 0.0
    deleted_timer: float = 0.0
    delete_warn_timer: float = 0.0  # v0.15.1: 1.5s flashing pre-delete warning before cube vanishes!
    trap_flash: float = 0.0
    static_phase: float = 0.0

    @property
    def box(self) -> Box:
        return Box(self.x, self.y, self.w, self.h)

    @property
    def is_active(self) -> bool:
        return self.deleted_timer <= 0.0

    @property
    def is_burning(self) -> bool:
        return self.deleted_timer <= 0.0 and self.fire_timer > 0.0

    def update(self, dt: float) -> None:
        self.static_phase += dt * 4.5
        if self.fire_timer > 0.0:
            self.fire_timer = max(0.0, self.fire_timer - dt)
        if self.deleted_timer > 0.0:
            self.deleted_timer = max(0.0, self.deleted_timer - dt)
        if self.delete_warn_timer > 0.0:
            self.delete_warn_timer = max(0.0, self.delete_warn_timer - dt)
        if self.trap_flash > 0.0:
            self.trap_flash = max(0.0, self.trap_flash - dt)


class TvMonsterBoss(Actor):
    """250 HP Holographic TV-Monster Boss — immune to ALL projectiles, teleports & controls TV cubes with a remote!"""

    sprite_kind = "tv_monster"
    is_robot: bool = False
    immune_to_projectiles: bool = True

    def __init__(self, cubes: List[TvCube], start_cube_idx: int = 0) -> None:
        self.config = TV_MONSTER_CFG
        self.cubes = cubes
        self.arena_cubes: List[TvCube] = [c for c in cubes if c.is_arena] or list(cubes)
        self.current_cube: TvCube = self.arena_cubes[min(start_cube_idx, len(self.arena_cubes) - 1)]
        self.w = 34.0
        self.h = 62.0
        super().__init__(
            x=self.current_cube.box.centerx - self.w * 0.5,
            y=self.current_cube.y - self.h + 4.0,
            w=self.w,
            h=self.h,
            max_hp=self.config.max_hp,
        )
        self.facing = -1
        self.state = "idle"  # "idle" | "melee_windup" | "melee_strike" | "remote_windup" | "teleport_out" | "teleport_in" | "crawl_back" | "gone"
        self.state_timer = 0.85
        self.remote_kind = ""  # "fire" | "trap" | "delete"
        self.double_hand_anim = False
        self.melee_cd = 0.85
        self.teleport_cd = 1.15
        self.remote_cd = 2.4
        self.trap_cd = 0.0  # v0.15.2: dedicated 10.0s cooldown on TV-cube trap!
        self.pending_delete_cube: Optional[TvCube] = None
        self.remote_beam_target: Optional[tuple[float, float]] = None
        self.remote_beam_timer = 0.0
        self.crawl_done = False
        self.anim_key = "idle"
        self.anim_time = 0.0
        self.weak_spot_zone = "head"
        self.weak_spot_timer = 4.5
        self.pending_sfx: list[str] = []
        self._pending_hit: Optional[EnemyAttackHit] = None
        self._rng = random.Random(15015)

    def _snap_to_cube(self, cube: TvCube) -> None:
        self.current_cube = cube
        self.x = cube.box.centerx - self.w * 0.5
        self.y = cube.y - self.h + 4.0

    def hitboxes(self) -> Dict[str, Box]:
        return {
            "head": Box(self.x + 6.0, self.y + 4.0, self.w - 12.0, 22.0),
            "core": Box(self.x + 4.0, self.y + 26.0, self.w - 8.0, 24.0),
            "base": Box(self.x + 2.0, self.y + 50.0, self.w - 4.0, 12.0),
        }

    def weak_spot_box(self) -> Box:
        return self.hitboxes().get(self.weak_spot_zone, self.hitboxes()["head"])

    def intersects_attack(self, hit_box: Box) -> bool:
        if not self.alive or self.state in ("teleport_out", "crawl_back", "gone"):
            return False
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
        is_projectile: bool = False,
    ) -> DamageResult:
        if not self.alive or self.state in ("crawl_back", "gone"):
            return DamageResult(0, 0, "body", False, False, False, False)

        # 100% IMMUNE to ALL projectiles (arrows, bolts, fireballs, freezeballs, energyballs, timeballs, blaster)!
        if is_projectile:
            self.pending_sfx.append("tv_immune")
            return DamageResult(0, 0, "immune", False, True, False, False)

        if clears_slow and self.is_slowed:
            self.clear_slow()
        elif slow_factor is not None and slow_factor < 1.0 and slow_duration > 0.0:
            self.apply_slow(multiplier=slow_factor, duration=slow_duration)

        is_weak = attacker_can_crit_weak_spot and hit_box.intersects(self.weak_spot_box())
        dmg = base_damage + 5 if is_weak else base_damage
        self.hp = max(0, self.hp - dmg)
        self.hit_flash_timer = 0.14
        self.hurt_timer = 0.08
        self.pending_sfx.append("crit" if is_weak else "hit")
        if is_weak and self.hp > 0:
            self.weak_spot_zone = "core" if self.weak_spot_zone == "head" else "head"

        killed = self.hp <= 0
        if killed:
            self.alive = False
            self.state = "crawl_back"
            self.state_timer = 1.15
            self.anim_key = "crawl"
            self.pending_sfx.append("tv_teleport")
        return DamageResult(
            hp_damage=dmg,
            shield_damage=0,
            hit_zone=self.weak_spot_zone if is_weak else "body",
            was_weak_spot=is_weak,
            blocked_by_shield=False,
            shield_broke=False,
            killed=killed,
        )

    def _find_player_cube(self, player_box: Box) -> Optional[TvCube]:
        best: Optional[TvCube] = None
        best_dist = 9999.0
        for c in self.cubes:
            if not c.is_active:
                continue
            on_x = c.x - 10.0 <= player_box.centerx <= c.x + c.w + 10.0
            on_y = abs(player_box.bottom - c.y) <= 22.0
            if on_x and on_y:
                return c
            d = abs(player_box.centerx - c.box.centerx) + abs(player_box.bottom - c.y)
            if d < best_dist:
                best_dist = d
                best = c
        return best

    def _pick_teleport_cube(self, player_box: Box) -> TvCube:
        """v0.15.1: Chases the player across ALL active TV cubes in the tower!"""
        alive_cubes = [c for c in self.cubes if c.is_active]
        if not alive_cubes:
            return self.current_cube
        candidates = [c for c in alive_cubes if c is not self.current_cube] or alive_cubes
        # Sort by closeness to the player so TV-Monster relentlessly pursues them up/down & across TVs!
        ranked = sorted(
            candidates,
            key=lambda c: abs(c.box.centerx - player_box.centerx) + abs(c.y - player_box.bottom) * 1.15,
        )
        top_chase = ranked[: min(2, len(ranked))]
        if self._rng.random() < 0.88:
            return self._rng.choice(top_chase)
        return self._rng.choice(ranked[: min(4, len(ranked))])

    def _trigger_remote_effect(self, player, player_cube: Optional[TvCube]) -> str:
        """Executes the chosen TV-Remote power! Returns a short Russian status event tag."""
        kind = self.remote_kind
        alive_cubes = [c for c in self.cubes if c.is_active]
        target_cube = player_cube or (self._rng.choice(alive_cubes) if alive_cubes else self.current_cube)
        self.remote_beam_target = (target_cube.box.centerx, target_cube.y + target_cube.h * 0.4)
        self.remote_beam_timer = 0.45

        if kind == "fire":
            # Usually ignites the player's cube + 1-2 extra nearby cubes with blazing fire video (1 HP / 0.2s)!
            target_cube.fire_timer = 5.5
            extra = [
                c for c in alive_cubes
                if c is not target_cube and abs(c.box.centerx - target_cube.box.centerx) <= 260.0 and abs(c.y - target_cube.y) <= 120.0
            ]
            self._rng.shuffle(extra)
            for ec in extra[: self._rng.randint(1, 2)]:
                ec.fire_timer = 5.5
            self.pending_sfx.append("tv_fire")
            return "fire"

        if kind == "trap":
            # v0.15.3: Locks player inside the TV cube for 3.5 seconds (10.0s cooldown)!
            target_cube.trap_flash = 3.5
            self.trap_cd = 10.0
            if player is not None and player.alive:
                player.apply_tv_trap(3.5)
            return "trap"

        if kind == "delete":
            # Deletes the pre-warned cube (never an anchor or the last active cube!) for 12.5 seconds!
            del_cube = self.pending_delete_cube if (self.pending_delete_cube is not None and self.pending_delete_cube.is_active) else target_cube
            self.pending_delete_cube = None
            del_cube.delete_warn_timer = 0.0
            if len(alive_cubes) > 1 and not del_cube.is_anchor:
                del_cube.deleted_timer = 12.5
                del_cube.fire_timer = 0.0
                if del_cube is self.current_cube:
                    repl = self._pick_teleport_cube(player.box if player is not None else del_cube.box)
                    self._snap_to_cube(repl)
            self.pending_sfx.append("tv_delete")
            return "delete"

        return ""

    def update_ai(self, dt: float, player, solids: list[Box], platforms: list[Box], world_width: float) -> Optional[EnemyAttackHit]:
        self.update_status_timers(dt)
        self.anim_time += dt
        if self.remote_beam_timer > 0.0:
            self.remote_beam_timer = max(0.0, self.remote_beam_timer - dt)

        if self.state == "crawl_back":
            self.state_timer -= dt
            self.anim_key = "crawl"
            if self.state_timer <= 0.0:
                self.state = "gone"
                self.crawl_done = True
            return None
        if not self.alive or self.state == "gone":
            return None

        target_box = player.box
        dx = target_box.centerx - self.box.centerx
        dy = target_box.centery - self.box.centery
        dist = (dx * dx + dy * dy) ** 0.5
        if abs(dx) > 6.0:
            self.facing = 1 if dx > 0 else -1

        self.weak_spot_timer -= dt
        if self.weak_spot_timer <= 0.0:
            self.weak_spot_timer = 4.5
            self.weak_spot_zone = "core" if self.weak_spot_zone == "head" else "head"

        # If current cube got deleted under the boss, snap to a surviving cube
        if not self.current_cube.is_active:
            alive_cubes = [c for c in self.cubes if c.is_active]
            if alive_cubes:
                self._snap_to_cube(alive_cubes[0])

        eff_dt = dt * self.speed_scale()
        self.melee_cd = max(0.0, self.melee_cd - eff_dt)
        # Recharge teleport even faster whenever the player runs far away!
        tp_rate = 1.65 if dist > 115.0 else 1.0
        self.teleport_cd = max(0.0, self.teleport_cd - eff_dt * tp_rate)
        self.remote_cd = max(0.0, self.remote_cd - eff_dt)
        self.trap_cd = max(0.0, self.trap_cd - eff_dt)

        if self.state == "teleport_out":
            self.anim_key = "teleport"
            self.state_timer -= dt
            if self.state_timer <= 0.0:
                nxt = self._pick_teleport_cube(target_box)
                self._snap_to_cube(nxt)
                self.state = "teleport_in"
                self.state_timer = 0.16
                self.pending_sfx.append("tv_teleport")
            return None

        if self.state == "teleport_in":
            self.anim_key = "teleport"
            self.state_timer -= dt
            if self.state_timer <= 0.0:
                self.state = "idle"
                self.state_timer = 0.20
                self.anim_key = "idle"
            return None

        if self.state == "melee_windup":
            self.anim_key = "attack"
            self.state_timer -= eff_dt
            if self.state_timer <= 0.0:
                self.state = "melee_strike"
                self.state_timer = 0.22
                # Single or double-hand strike — ALWAYS deals 25 HP (never doubled)!
                hx = self.x - 16.0 if self.double_hand_anim else (self.x + self.w * 0.4 if self.facing >= 0 else self.x - 24.0)
                hw = self.w + 32.0 if self.double_hand_anim else self.w * 0.6 + 24.0
                return EnemyAttackHit(
                    box=Box(hx, self.y + 10.0, hw, self.h - 14.0),
                    damage=self.config.melee_damage,  # 25 HP!
                    attacker_x=self.box.centerx,
                )
            return None

        if self.state == "melee_strike":
            self.anim_key = "attack"
            self.state_timer -= eff_dt
            if self.state_timer <= 0.0:
                self.state = "idle"
                self.melee_cd = self.config.attack_cooldown
                self.anim_key = "idle"
            return None

        if self.state == "remote_windup":
            self.anim_key = "remote"
            self.state_timer -= eff_dt
            if self.state_timer <= 0.0:
                p_cube = self._find_player_cube(target_box)
                self._trigger_remote_effect(player, p_cube)
                self.state = "idle"
                self.remote_cd = self._rng.uniform(3.8, 5.2)
                self.anim_key = "idle"
            return None

        # --- Idle decision ---
        self.anim_key = "idle"
        if self.melee_cd <= 0.0 and dist <= 68.0:
            self.double_hand_anim = self._rng.random() < 0.45
            self.state = "melee_windup"
            self.state_timer = self.config.attack_windup
            self.anim_key = "attack"
            return None

        # v0.15.1: Prioritize frequent chase-teleports across TVs whenever player moves out of melee reach!
        if dist > 78.0 and self.teleport_cd <= 0.0:
            self.state = "teleport_out"
            self.state_timer = 0.16
            self.teleport_cd = self._rng.uniform(1.05, 1.55)
            self.pending_sfx.append("tv_teleport")
            return None

        if self.remote_cd <= 0.0:
            # Choose between Fire Video, Delete Cube (12.5s), and TV Trap (2.5s, 10.0s cooldown)!
            r = self._rng.random()
            if self.trap_cd <= 0.0 and r >= 0.78:
                self.remote_kind = "trap"
            elif r < 0.56:
                self.remote_kind = "fire"
            else:
                self.remote_kind = "delete"
            self.state = "remote_windup"
            if self.remote_kind == "delete":
                # v0.15.1: Generous 1.55s flashing warning on the targeted TV cube before it disappears!
                self.state_timer = 1.55
                p_cube = self._find_player_cube(target_box)
                if p_cube is not None and not p_cube.is_anchor:
                    self.pending_delete_cube = p_cube
                    p_cube.delete_warn_timer = 1.55
                    self.remote_beam_target = (p_cube.box.centerx, p_cube.y + p_cube.h * 0.4)
                    self.remote_beam_timer = 1.55
            else:
                self.state_timer = 0.55
            self.anim_key = "remote"
            self.pending_sfx.append("tv_remote")
            return None

        if self.teleport_cd <= 0.0:
            self.state = "teleport_out"
            self.state_timer = 0.16
            self.teleport_cd = self._rng.uniform(1.05, 1.55)
            self.pending_sfx.append("tv_teleport")
            return None

        return None
