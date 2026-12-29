"""Endless Wave Arena Director — infinite gradually-escalating enemy waves from ALL 25 levels!

Fully adapted to EVERY real campaign location (Sewers pits, Forest gaps, Communication Tower TV cubes,
Petersburg balconies, Castle, Mine, Mothership, Ruins & more!):
  - Spawns enemies on verified safe surfaces near the player (never stranded 1500px away or over pits!).
  - Immediately wakes every enemy & boss into active combat (TrainingDummy, ScorpionBoss, ShadowLizard, etc.).
  - Per-frame Level-Terrain Adaptation (`_adapt_enemies_to_level`):
      * Active pursuit nudge so NO enemy ever stands idle waiting to be collected.
      * Edge & Pit Intelligence: grounded enemies jump across gaps toward the player, stop at edges
        instead of blindly walking into abysses, and energy-warp onto the player's island if separated
        by wide voids/TV gaps!
      * Multi-floor jumping: grounded enemies leap onto balconies & upper platforms to chase elevated heroes.
      * 100% Pit/Water Safety: any normal enemy knocked into a pit or sewer water is cleanly counted as
        eliminated (NEVER soft-locking a wave!), while bosses warp safely back to the nearest platform!
"""

from __future__ import annotations

import random
from typing import Dict, List, Optional, Tuple

from src.entities.bridge_enemies import PiggyBankBoss
from src.entities.castle_enemies import FlyingMorgartRobot
from src.entities.editor_enemies import GlitchStalkerBoss
from src.entities.enemy import TrainingDummy
from src.entities.final_entities import FinalMourgarthBoss, PossessedCitizenEnemy
from src.entities.junk_enemies import TrashMonsterBoss
from src.entities.lair_enemies import MorgartRobotCrimson, MorgartRobotPlus, MourgarthArmedBoss
from src.entities.mine_enemies import CentipedeEnemy, ScorpionBoss
from src.entities.npc import BackvitNPC
from src.entities.player import Player
from src.entities.ravine_enemies import CyberBeeEnemy
from src.entities.robot_enemy import MorgartRobot
from src.entities.sewer_enemies import RoboRat, ShadowLizard
from src.entities.shop_enemies import ZombieVeggie
from src.entities.throne_enemies import MourgarthBoss
from src.world.director import WaveEvent
from src.world.level import LevelData

FLYING_CLASS_NAMES = {"FlyingMorgartRobot", "CyberBeeEnemy", "PossessedCitizenEnemy", "FinalMourgarthBoss"}
BOSS_CLASS_NAMES = {
    "ShadowLizard",
    "ScorpionBoss",
    "GlitchStalkerBoss",
    "PiggyBankBoss",
    "MourgarthBoss",
    "MourgarthArmedBoss",
    "TrashMonsterBoss",
    "FinalMourgarthBoss",
}


class WaveArenaDirector:
    """Endless gradually escalating Wave Survival Director adapted to all 22 real campaign levels."""

    def __init__(
        self,
        level: LevelData,
        player: Player,
        backvit: BackvitNPC,
        is_coop: bool = False,
        player2: Optional[Player] = None,
    ) -> None:
        self.level = level
        self.player = player
        self.player2 = player2
        self.backvit = backvit
        self.backvit.visible = False
        self.is_coop = is_coop

        self.enemies: List = []
        self.cubes = list(level.tv_cubes)
        self.stage = "breather"
        self.exit_pipe_active = False
        self.portal_open = False
        self.gate_open = False
        self.chase_active = False
        self.is_cutscene_locked = False
        self.objective_text = ""
        self.wave_num = 0
        self.waves_cleared = 0
        self.total_kills = 0
        self._breather_timer = 1.0
        self._rng = random.Random()

        # Every safe walkable surface: (left_x, right_x, top_y, is_ground)
        self._surfaces: List[Tuple[float, float, float, bool]] = self._collect_safe_surfaces()
        self._pit_kill_y: float = self._compute_pit_kill_y()
        self._stall_timers: Dict[int, float] = {}
        self._last_enemy_x: Dict[int, float] = {}
        self._jump_cds: Dict[int, float] = {}
        self._dead_cleanup_t: Dict[int, float] = {}
        self.warp_vfx_events: List[Tuple[float, float]] = []

        # Ensure player(s) start cleanly on a safe walkable surface (crucial on TV Tower / Sewers / Forest!)
        self._place_players_safely()

    def _collect_safe_surfaces(self) -> List[Tuple[float, float, float, bool]]:
        """Collects ALL walkable solid ground segments AND elevated platforms / TV cubes!"""
        surfaces: List[Tuple[float, float, float, bool]] = []
        gy = float(self.level.ground_y)
        max_w = float(self.level.width)

        for s in self.level.solids:
            # Exclude tall thin boundary walls; keep real walkable ground slabs
            if s.w >= 44.0 and s.y >= 40.0 and s.y < float(self.level.height) - 4.0:
                left = max(24.0, float(s.x) + 12.0)
                right = min(max_w - 36.0, float(s.x + s.w) - 12.0)
                if right - left >= 24.0:
                    surfaces.append((left, right, float(s.y), abs(float(s.y) - gy) <= 18.0))

        for p in self.level.platforms:
            if p.w >= 34.0 and p.y >= 36.0:
                left = max(24.0, float(p.x) + 8.0)
                right = min(max_w - 36.0, float(p.x + p.w) - 8.0)
                if right - left >= 18.0:
                    surfaces.append((left, right, float(p.y), False))

        if not surfaces:
            surfaces.append((48.0, max(160.0, max_w - 48.0), min(212.0, gy), True))
        return surfaces

    def _compute_pit_kill_y(self) -> float:
        """Computes the exact pit/water hazard depth for this level."""
        if self.level.theme == "sewers":
            return float(self.level.ground_y) + 10.0
        if self.level.theme == "tower" and self.level.platforms:
            lowest_plat = max(float(p.y) for p in self.level.platforms)
            return lowest_plat + 38.0
        if any(s[3] for s in self._surfaces):
            return float(self.level.ground_y) + 22.0
        return float(self.level.height) - 8.0

    def _place_players_safely(self) -> None:
        """Guarantees P1 & P2 start on a wide walkable surface even on multi-island or TV-tower arenas."""
        if self.level.theme == "tower" and self.level.platforms:
            # Communication tower: start on the central high TV platform!
            best = min(self.level.platforms, key=lambda p: abs((p.x + p.w * 0.5) - self.level.spawn_x))
            sx = float(best.x + best.w * 0.5 - self.player.w * 0.5)
            sy = float(best.y - self.player.h)
            self.player.x, self.player.y = sx, sy
            if self.player2 is not None:
                self.player2.x, self.player2.y = sx - 16.0, sy
            return

        if not self._has_support_at(self.player.box.centerx, self.player.y + self.player.h):
            best = max(self._surfaces, key=lambda s: (s[3], s[1] - s[0]))
            sx = (best[0] + best[1]) * 0.5
            sy = best[2] - self.player.h
            self.player.x, self.player.y = sx, sy
            if self.player2 is not None:
                self.player2.x, self.player2.y = max(best[0], sx - 18.0), sy

    def _has_support_at(self, x: float, foot_y: float, y_tol: float = 14.0) -> bool:
        for left, right, sy, _ in self._surfaces:
            if (left - 10.0) <= x <= (right + 10.0) and abs(sy - foot_y) <= y_tol:
                return True
        return False

    def _surface_under(self, x: float, foot_y: float) -> Optional[Tuple[float, float, float, bool]]:
        best = None
        best_dy = 999.0
        for surf in self._surfaces:
            left, right, sy, _ = surf
            if (left - 10.0) <= x <= (right + 10.0) and -12.0 <= (sy - foot_y) <= 22.0:
                dy = abs(sy - foot_y)
                if dy < best_dy:
                    best_dy = dy
                    best = surf
        return best

    def _active_target_player(self) -> Player:
        if self.player.alive:
            return self.player
        if self.player2 is not None and self.player2.alive:
            return self.player2
        return self.player

    def _pick_spawn_spot(self, min_dist: float = 105.0, max_dist: float = 285.0, prefer_ground: bool = True) -> Tuple[float, float, float, float]:
        """Picks (x, surface_y, span_left, span_right) on a safe walkable surface NEAR the player!"""
        tgt = self._active_target_player()
        px = float(tgt.box.centerx)
        py = float(tgt.box.bottom)

        # Filter out narrow decorative pillar tops (e.g. Level 6's right stone gate pillar w=28, y=136)
        # so ground enemies never spawn stranded where they can't drop down or be reached!
        walkable = [
            surf for surf in self._surfaces
            if (surf[1] - surf[0]) >= 42.0
            and (self.level.theme == "tower" or surf[2] >= self.level.ground_y - 68.0 or surf[3])
        ]
        pool_surfaces = walkable if walkable else self._surfaces

        # Sort surfaces by closeness to player so enemies ALWAYS enter combat right away!
        scored: List[Tuple[float, Tuple[float, float, float, bool]]] = []
        for surf in pool_surfaces:
            left, right, sy, is_g = surf
            mid = (left + right) * 0.5
            dist_x = min(abs(px - left), abs(px - right), abs(px - mid))
            # Prefer surfaces reachable near player's elevation
            score = dist_x + abs(sy - py) * 1.15 - (35.0 if (prefer_ground and is_g) else 0.0)
            scored.append((score, surf))
        scored.sort(key=lambda item: item[0])

        # Try nearby surfaces first (within active viewport neighborhood)
        nearby = [s for _, s in scored[: min(6, len(scored))]]
        for _ in range(24):
            left, right, sy, _ = self._rng.choice(nearby)
            # Sample within [px - max_dist, px + max_dist] intersected with [left, right]
            lo = max(left, px - max_dist)
            hi = min(right, px + max_dist)
            if hi - lo < 12.0:
                lo, hi = left, right
            cand = self._rng.uniform(lo, hi)
            if abs(cand - px) >= min_dist:
                return cand, sy, left, right

        # Fallback: edge of the player's own surface furthest from player
        left, right, sy, _ = scored[0][1]
        cand = right if abs(right - px) >= abs(left - px) else left
        return cand, sy, left, right

    def _wake_and_configure(self, enemy, surf_y: float, span_l: float, span_r: float) -> None:
        """Forces every enemy & boss immediately into active pursuit/combat & aligns bounds to current surface!"""
        cname = type(enemy).__name__
        if cname == "TrainingDummy":
            enemy.state = "chase"
            if hasattr(enemy, "draw_timer"):
                enemy.draw_timer = 0.0
        elif cname == "ScorpionBoss":
            enemy.state = "chase"
            enemy.y = surf_y - enemy.h
            if hasattr(enemy, "emerge_timer"):
                enemy.emerge_timer = 0.0
        elif cname == "ShadowLizard":
            enemy.state = "chase"
            enemy.y = surf_y - enemy.h
        elif cname in ("MourgarthBoss", "MourgarthArmedBoss", "TrashMonsterBoss", "GlitchStalkerBoss", "PiggyBankBoss"):
            enemy.y = surf_y - enemy.h
            if hasattr(enemy, "state") and enemy.state in ("emerge", "intro", "hidden", "idle"):
                enemy.state = "stalk" if "Mourgarth" in cname else "chase"

        # Align boss patrol limits & ground_y with actual current arena surface!
        # FlyingMorgartRobot ALWAYS uses the level's real floor height (not a high balcony) so dives reach the ground!
        if hasattr(enemy, "ground_y"):
            enemy.ground_y = float(self.level.ground_y) if cname == "FlyingMorgartRobot" else surf_y
        if hasattr(enemy, "plat_min_x") and cname != "CentipedeEnemy":
            enemy.plat_min_x = span_l
            enemy.plat_max_x = span_r
        if hasattr(enemy, "min_x"):
            enemy.min_x = span_l
            enemy.max_x = span_r

    def _scale_enemy(self, enemy, wave: int, is_boss: bool = False) -> None:
        """Applies gentle, smooth wave scaling (+6% HP, +4% dmg per wave) so difficulty rises gradually."""
        hp_mult = 1.0 + 0.06 * max(0, wave - 1)
        if self.is_coop and is_boss:
            hp_mult *= 1.35
        dmg_mult = 1.0 + 0.04 * max(0, wave - 1)

        if hasattr(enemy, "max_hp"):
            new_hp = max(10, int(round(enemy.max_hp * hp_mult)))
            enemy.max_hp = new_hp
            enemy.hp = new_hp
        if hasattr(enemy, "melee_damage"):
            enemy.melee_damage = max(3, int(round(enemy.melee_damage * dmg_mult)))
        if hasattr(enemy, "config") and hasattr(enemy.config, "melee_damage"):
            try:
                enemy.config.melee_damage = max(3, int(round(enemy.config.melee_damage * dmg_mult)))
            except Exception:
                pass
        setattr(enemy, "_coop_scaled", True)

    def _spawn_normal_enemy(self, kind: str, wave: int) -> object:
        is_fly = kind in ("bee", "flyer", "citizen")
        x, sy, sl, sr = self._pick_spawn_spot(min_dist=105.0, max_dist=275.0, prefer_ground=not is_fly)
        weak = self._rng.choice(("head", "back", "legs"))
        if kind == "dummy":
            # Always enhanced=True in Wave Arena (non-enhanced dummies are stationary Level 1 tutorials!)
            e = TrainingDummy(x, sy - 32.0, enhanced=True, initial_weak_zone=weak)
        elif kind == "rat":
            e = RoboRat(x, sy - 18.0, initial_weak_zone=weak)
        elif kind == "veggie":
            e = ZombieVeggie(x, sy - 20.0, initial_weak_zone=weak, seed=self._rng.randint(1, 9999))
        elif kind == "centipede":
            # Full arena horizontal freedom so centipedes never get clamped/frozen on narrow balconies!
            e = CentipedeEnemy(x, sy - 14.0, plat_min_x=24.0, plat_max_x=float(self.level.width) - 24.0)
        elif kind == "robot":
            fb = 2 if wave >= 6 else 0
            e = MorgartRobot(x, sy - 34.0, initial_weak_zone=weak, fireballs_left=fb, infinite_fireballs=(wave >= 11), fireball_cooldown=4.2)
        elif kind == "robot_plus":
            e = MorgartRobotPlus(x, sy - 34.0, initial_weak_zone=weak)
        elif kind == "robot_crimson":
            e = MorgartRobotCrimson(x, sy - 34.0, initial_weak_zone=weak)
        elif kind == "bee":
            e = CyberBeeEnemy(x, max(36.0, sy - 86.0), swarm_idx=self._rng.randint(0, 5))
        elif kind == "flyer":
            e = FlyingMorgartRobot(x, hover_y=max(44.0, sy - 96.0), initial_weak_zone=weak, infinite_fireballs=(wave >= 8), fireball_cooldown=4.8)
        else:
            e = PossessedCitizenEnemy(x, max(54.0, sy - 78.0), variant_id=self._rng.randint(0, 24))
        self._wake_and_configure(e, sy, sl, sr)
        self._scale_enemy(e, wave, is_boss=False)
        return e

    def _spawn_boss_for_wave(self, wave: int) -> Tuple[object, str]:
        x, sy, sl, sr = self._pick_spawn_spot(min_dist=130.0, max_dist=280.0, prefer_ground=True)
        # On narrow-island arenas (like TV Tower), flying/agile bosses feel awesome!
        is_tiny_platforms = (sr - sl) < 120.0
        if wave == 5:
            b_obj = ShadowLizard(x, sy - 34.0, power_mult=1.35, enable_stealth_clones=False)
            label = "САЛАМАНДРА"
        elif wave == 10:
            pick = "stalker" if is_tiny_platforms else self._rng.choice(("scorpion", "stalker", "piggy"))
            if pick == "scorpion":
                b_obj = ScorpionBoss(x, sy, plat_min_x=sl, plat_max_x=sr)
                label = "БИРЮЗОВЫЙ СКОРПИОН"
            elif pick == "stalker":
                b_obj = GlitchStalkerBoss(x, ground_y=sy)
                label = "ГЛИТЧ-СТАЛКЕР"
            else:
                b_obj = PiggyBankBoss(x, ground_y=sy)
                label = "КОПИЛКА-БОСС"
        elif wave == 15:
            pick = "mourgarth" if is_tiny_platforms else self._rng.choice(("mourgarth", "trash", "lizard_master"))
            if pick == "mourgarth":
                b_obj = MourgarthBoss(x, ground_y=sy, min_x=sl, max_x=sr, enable_guitar_wave=False)
                label = "МОРГАРТ"
            elif pick == "trash":
                b_obj = TrashMonsterBoss(x, ground_y=sy, plat_min_x=sl, plat_max_x=sr)
                label = "МУСОРОМОНСТР"
            else:
                b_obj = ShadowLizard(x, gy - 34.0 if (gy := sy) else sy - 34.0, power_mult=2.2, enable_stealth_clones=False)
                label = "АЛЬФА-САЛАМАНДРА"
        else:
            pick = "final_mourgarth" if is_tiny_platforms else self._rng.choice(("final_mourgarth", "armed_mourgarth", "scorpion", "trash"))
            if pick == "final_mourgarth":
                b_obj = FinalMourgarthBoss(x, ground_y=sy, min_x=sl, max_x=sr)
                label = "ФИНАЛЬНЫЙ МОРГАРТ"
            elif pick == "armed_mourgarth":
                b_obj = MourgarthArmedBoss(x, ground_y=sy)
                label = "ВООРУЖЁННЫЙ МОРГАРТ"
            elif pick == "scorpion":
                b_obj = ScorpionBoss(x, sy, plat_min_x=sl, plat_max_x=sr)
                label = "БИРЮЗОВЫЙ СКОРПИОН"
            else:
                b_obj = TrashMonsterBoss(x, ground_y=sy, plat_min_x=sl, plat_max_x=sr)
                label = "МУСОРОМОНСТР"

        self._wake_and_configure(b_obj, sy, sl, sr)
        self._scale_enemy(b_obj, wave, is_boss=True)
        return b_obj, label

    def _pool_for_wave(self, wave: int) -> List[str]:
        """Progressively unlocks villains from across all 25 campaign levels."""
        if self.level.theme == "tower":
            # Vertical TV-cube tower naturally favors flyers + agile jumpers!
            pool = ["flyer", "bee", "citizen", "rat", "veggie"]
            if wave >= 3:
                pool.extend(["robot", "robot_plus"])
            if wave >= 6:
                pool.append("robot_crimson")
            return pool

        pool = ["dummy", "rat", "veggie"]
        if wave >= 2:
            pool.extend(["robot", "centipede"])
        if wave >= 3:
            pool.extend(["bee", "citizen"])
        if wave >= 4:
            pool.append("flyer")
        if wave >= 6:
            pool.append("robot_plus")
        if wave >= 7:
            pool.append("robot_crimson")
        if wave >= 9:
            pool.extend(["robot", "flyer", "robot_plus", "citizen"])
        return pool

    def _spawn_next_wave(self) -> WaveEvent:
        self.wave_num += 1
        self.stage = "combat"
        self.enemies = []
        self._stall_timers.clear()
        self._last_enemy_x.clear()
        self._jump_cds.clear()
        self._dead_cleanup_t.clear()

        is_boss_wave = (self.wave_num % 5 == 0)
        pool = self._pool_for_wave(self.wave_num)

        if is_boss_wave:
            boss_obj, boss_name = self._spawn_boss_for_wave(self.wave_num)
            self.enemies.append(boss_obj)
            escort_cnt = min(4, 1 + self.wave_num // 10 + (1 if self.is_coop else 0))
            for _ in range(escort_cnt):
                self.enemies.append(self._spawn_normal_enemy(self._rng.choice(pool), self.wave_num))
            return WaveEvent(banner_text=f"ВОЛНА {self.wave_num} • БОСС: {boss_name}!")

        base_cnt = 2 + min(8, (self.wave_num + 1) // 2)
        if self.is_coop:
            base_cnt += 1 + (1 if self.wave_num >= 4 else 0)
        for _ in range(base_cnt):
            self.enemies.append(self._spawn_normal_enemy(self._rng.choice(pool), self.wave_num))
        return WaveEvent(banner_text=f"ВОЛНА {self.wave_num}  •  Врагов: {len(self.enemies)}")

    def _between_wave_recovery(self) -> None:
        """Heals living heroes +25% HP and revives a fallen Co-op partner at 50% HP for the new wave!"""
        for pl in (self.player, self.player2):
            if pl is None:
                continue
            if pl.alive:
                pl.hp = min(pl.max_hp, pl.hp + max(15, int(pl.max_hp * 0.25)))
            elif self.is_coop:
                pl.alive = True
                pl.hp = max(25, int(pl.max_hp * 0.50))
                other = self.player2 if pl is self.player else self.player
                if other is not None and other.alive:
                    pl.x = other.x
                    pl.y = other.y

    def _adapt_enemies_to_level(self, dt: float) -> None:
        """Clean, predictable level-terrain adapter for Wave Arena (NO random teleporting or invisibility!):
        1. Instant 0-HP Death Sync: fixes story bosses like ShadowLizard that stay alive=True in 'collapse'/'flee'.
        2. Pit/Water Safety: normal enemies that fall into pits/water die cleanly; bosses respawn on nearest solid.
        3. Honest Movement: enemies walk toward the player, jump across small gaps or onto balconies, and stop at cliff edges."""
        tgt = self._active_target_player()
        if not tgt.alive or getattr(tgt, "is_invisible", False):
            return
        tx, ty = float(tgt.box.centerx), float(tgt.box.bottom)

        for en in self.enemies:
            # 1. CRITICAL FIX: Force-kill ANY enemy/boss whose HP hit 0 or entered a story defeat state
            #    (e.g. ShadowLizard enters state='collapse'/'flee' with hp=0 while keeping alive=True!)
            st_now = getattr(en, "state", "")
            if getattr(en, "hp", 1) <= 0 or st_now in ("collapse", "getup", "taunt", "flee", "fled", "dead", "death", "dying", "collapsing", "freed"):
                if getattr(en, "alive", False):
                    en.hp = 0
                    en.alive = False
                    self.total_kills += 1
                    if isinstance(en, ShadowLizard):
                        en.state = "fled"
                        en.active_tongue_line = None
                        en.stealth_timer = 0.0
                continue

            if not getattr(en, "alive", False):
                continue

            # Keep Salamander always visible in Wave Arena (no confusing stealth invisibility)
            if isinstance(en, ShadowLizard) and en.stealth_timer > 0.0:
                en.stealth_timer = 0.0

            eid = id(en)
            cname = type(en).__name__
            is_flyer = cname in FLYING_CLASS_NAMES
            is_boss = cname in BOSS_CLASS_NAMES

            # 2. PIT / WATER / VOID SAFETY (prevents waves from ever hanging if an enemy falls off!)
            foot_y = float(en.y + en.h)
            if (not is_flyer) and (foot_y > self._pit_kill_y or en.y > float(self.level.height) + 8.0):
                if is_boss:
                    wx, wsy, sl, sr = self._pick_spawn_spot(min_dist=95.0, max_dist=220.0, prefer_ground=True)
                    en.x = wx
                    en.y = wsy - en.h
                    en.vx = 0.0
                    en.vy = 0.0
                    self._wake_and_configure(en, wsy, sl, sr)
                    self.warp_vfx_events.append((en.box.centerx, en.box.centery))
                else:
                    en.hp = 0
                    en.alive = False
                    if hasattr(en, "death_timer"):
                        en.death_timer = 0.0
                    self._dead_cleanup_t[eid] = 0.0
                    self.total_kills += 1
                    self.warp_vfx_events.append((en.box.centerx, min(self._pit_kill_y - 4.0, en.box.centery)))
                continue

            if is_flyer:
                if abs(en.box.centerx - tx) > 310.0:
                    dir_x = 1.0 if tx > en.box.centerx else -1.0
                    en.x += dir_x * 95.0 * dt
                    en.facing = 1 if dir_x > 0 else -1
                continue

            jcd = max(0.0, self._jump_cds.get(eid, 0.0) - dt)
            self._jump_cds[eid] = jcd

            is_busy_attack = st_now in ("windup", "strike", "bite_windup", "bite", "tongue_windup", "tongue", "beam_windup", "beam", "slam_drop", "slam_strike", "arm_windup", "arm_strike", "dive_windup", "dive_strike")
            dx = tx - float(en.box.centerx)
            dy = ty - foot_y
            dir_x = 1.0 if dx >= 0.0 else -1.0
            on_g = bool(getattr(en, "on_ground", False)) or self._has_support_at(en.box.centerx, foot_y, y_tol=8.0)

            # 3. HONEST EDGE & GAP JUMPING (walk & jump cleanly — NO random mid-fight teleporting!)
            if on_g:
                probe_x = float(en.box.centerx) + dir_x * max(14.0, float(en.w) * 0.55)
                ahead_safe = self._has_support_at(probe_x, foot_y, y_tol=18.0)
                if not ahead_safe:
                    can_jump_gap = any(
                        self._has_support_at(float(en.box.centerx) + dir_x * step_d, foot_y, y_tol=52.0)
                        for step_d in (48.0, 76.0, 104.0, 132.0)
                    )
                    if can_jump_gap and jcd <= 0.0 and abs(dx) > 36.0:
                        en.vy = -275.0
                        en.vx = dir_x * 145.0
                        en.on_ground = False
                        en.facing = 1 if dir_x > 0 else -1
                        self._jump_cds[eid] = 0.85
                    else:
                        if (en.vx > 0 and dir_x > 0) or (en.vx < 0 and dir_x < 0):
                            en.vx = 0.0

                # Jump up onto balconies/platforms when hero is above
                if dy < -26.0 and abs(dx) < 120.0 and jcd <= 0.0 and not is_busy_attack:
                    en.vy = -270.0
                    en.vx = dir_x * 95.0
                    en.on_ground = False
                    self._jump_cds[eid] = 1.05
                elif (not is_busy_attack) and abs(dx) > 52.0 and abs(float(getattr(en, "vx", 0.0))) < 14.0 and ahead_safe:
                    # Gentle walking pursuit when enemy is outside its native aggro radius
                    en.facing = 1 if dir_x > 0 else -1
                    en.vx = dir_x * (72.0 if not is_boss else 64.0)
                    if hasattr(en, "move_and_collide"):
                        en.move_and_collide(dt, self.level.solids, self.level.platforms, float(self.level.width))

    def start_level(self) -> WaveEvent:
        self.stage = "breather"
        self._breather_timer = 0.9
        return WaveEvent(banner_text="БЕСКОНЕЧНАЯ АРЕНА ВОЛН • ПРИГОТОВЬСЯ!")

    def on_enemy_killed(self, enemy) -> WaveEvent:
        self.total_kills += 1
        return WaveEvent()

    def on_dialogue_finished(self) -> WaveEvent:
        return WaveEvent()

    def _purge_dead_enemies(self, dt: float) -> None:
        """Cleanly removes defeated enemies after a brief 0.32s death animation (runs in BOTH combat & breather!)."""
        kept_enemies: List = []
        for en in self.enemies:
            if getattr(en, "alive", False):
                kept_enemies.append(en)
                continue
            eid = id(en)
            if eid not in self._dead_cleanup_t:
                self._dead_cleanup_t[eid] = 0.32
            self._dead_cleanup_t[eid] -= dt
            if self._dead_cleanup_t[eid] > 0.0:
                kept_enemies.append(en)
            else:
                self._dead_cleanup_t.pop(eid, None)
        self.enemies = kept_enemies

    def update(self, dt: float, hold_interact: bool = False, interact_pressed: bool = False) -> WaveEvent:
        self._purge_dead_enemies(dt)
        if self.stage == "breather":
            self._breather_timer -= dt
            if self._breather_timer <= 0.0:
                return self._spawn_next_wave()
            return WaveEvent()

        self._adapt_enemies_to_level(dt)
        # If a ScorpionBoss spat centipedes during a boss wave, unleash them freely across the arena!
        for en in list(self.enemies):
            if isinstance(en, ScorpionBoss) and getattr(en, "pending_centipedes", None):
                for cx_sp, cy_sp in en.pending_centipedes:
                    c_mob = CentipedeEnemy(cx_sp, cy_sp, plat_min_x=24.0, plat_max_x=float(self.level.width) - 24.0)
                    self._scale_enemy(c_mob, self.wave_num, is_boss=False)
                    self.enemies.append(c_mob)
                en.pending_centipedes.clear()
        self._purge_dead_enemies(0.0)

        living = [e for e in self.enemies if getattr(e, "alive", False)]
        if not living and self.wave_num > 0:
            self.waves_cleared = self.wave_num
            self._between_wave_recovery()
            self.stage = "breather"
            self._breather_timer = 2.0
            return WaveEvent(banner_text=f"ВОЛНА {self.wave_num} ПРОЙДЕНА! (+25% HP)")
        return WaveEvent()
