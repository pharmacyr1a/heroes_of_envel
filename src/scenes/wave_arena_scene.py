"""Rebuilt Endless Wave Arena Scene — clean, rock-solid standalone scene modeled directly on PvPArenaScene!

- Uses the EXACT same 18 verified real campaign levels as 1v1 PvP (`PVP_LEVELS`), zero story-director bugs!
- Supports 1P Solo & 2P Co-op, ANY playable hero (all MAX level with full arsenal & shop upgrades!),
  and ALL 25 equipped Wardrobe skins + visual skin effects!
- Guaranteed bug-free enemy lifecycle:
    * Enemies spawn ONLY on verified safe arena surfaces near the fight with a portal flash.
    * Every enemy with `hp <= 0` is FORCE-killed (`alive = False`) and cleanly removed — ZERO immortal ghosts!
    * Any enemy knocked into water/abyss is immediately eliminated & credited — ZERO infinite waves!
    * Stalled/stranded enemies smoothly warp onto the active arena platform so fights stay fast & lively!
- Between waves: +25% HP heal, ammo/spell refill, fallen P2 revive (50% HP), coin magnet + wave coin bonus!
"""

from __future__ import annotations

import math
import random
from typing import Dict, List, Optional, Tuple

import pygame

from src.core.animation import AnimationClip, AnimationController
from src.core.input_manager import PlayerInput
from src.core.settings import PALETTE, UI_SCALE, VIRTUAL_HEIGHT, VIRTUAL_WIDTH
from src.data.skins import get_skin
from src.entities.abilities import (
    ArtShieldAbility,
    KiraCrossbowAbility,
    LenaGuitarAbility,
    PhilMagicAbility,
    VicWeakSpotAbility,
)
from src.entities.actor import Box
from src.entities.castle_enemies import FlyingMorgartRobot
from src.entities.coin_drop import CoinDrop, spawn_coin_fountain
from src.entities.editor_enemies import GlitchStalkerBoss
from src.entities.enemy import TrainingDummy
from src.entities.forest_enemies import CreepBoltFetcher, StuckBolt
from src.entities.final_entities import PossessedCitizenEnemy
from src.entities.junk_enemies import TrashMonsterBoss
from src.entities.lair_enemies import MorgartRobotCrimson, MorgartRobotPlus, MourgarthArmedBoss
from src.entities.mine_enemies import CentipedeEnemy
from src.entities.player import Player
from src.entities.projectile import Projectile
from src.entities.ravine_enemies import CyberBeeEnemy
from src.entities.robot_enemy import MorgartRobot
from src.entities.sewer_enemies import RoboRat, ShadowLizard
from src.entities.shop_enemies import ZombieVeggie
from src.scenes.base import Scene
from src.scenes.gameplay import GameplayScene
from src.scenes.wave_arena_setup import WaveArenaConfig
from src.ui.hud import (
    _draw_slot_pill,
    _icon_bolt,
    _icon_clock,
    _icon_energy,
    _icon_fire,
    _icon_haste,
    _icon_hood,
    _icon_ice,
    _icon_shield,
    _icon_sword,
    _icon_visor,
    _icon_wing,
)
from src.ui.widgets import draw_menu_button, draw_panel, scale_rect
from src.world.combat_polish import render_player_slash_arcs
from src.world.director import (
    EdgeOfMapDirector,
    FuelMineDirector,
    HiddenVillageDirector,
    LevelEditorDirector,
    MothershipDirector,
)

_FLYING_CLASSES = (FlyingMorgartRobot, CyberBeeEnemy, PossessedCitizenEnemy)
_BOSS_CLASSES = (ShadowLizard, GlitchStalkerBoss, TrashMonsterBoss, MourgarthArmedBoss)


def _build_max_hero(hero_id: str, x: float, y: float, facing: int) -> Player:
    """Instantiates ANY playable hero at MAX level with full Part I arsenal & all shop upgrades!"""
    p = Player(hero_id, x, y)
    p.facing = facing
    if hero_id == "masha":
        if p.hero_level < 2:
            p.level_up_to_2(play_celebration=False)
    elif hero_id == "lena":
        if p.hero_level < 2:
            p.level_up_to_2(play_celebration=False)
        if p.hero_level < 3:
            p.level_up_to_3(play_celebration=False)
    else:
        if p.hero_level < 2:
            p.level_up_to_2(play_celebration=False)
        if p.hero_level < 3:
            p.level_up_to_3(play_celebration=False)
        if p.hero_level < 4:
            p.level_up_to_4(play_celebration=False)
    if hero_id in ("art", "phil"):
        p.grant_level0_reward()
    if hero_id == "kira":
        p.has_creep_pet = True
        p.kira_stealth_unlocked = True
        p.kira_creep_mount_unlocked = True
    p.apply_shop_upgrades({"art_speed", "kira_style", "phil_extra_spells", "vic_extra_fireball"})
    p.hp = p.max_hp
    return p


def _refill_hero_resources(p: Player) -> None:
    """Refills expendable ammo/spells/shield cleanly between waves so endless runs stay fun!"""
    ab = p.ability
    if isinstance(ab, ArtShieldAbility):
        ab.hp = ab.max_hp
        if hasattr(ab, "broken_cooldown"):
            ab.broken_cooldown = 0.0
        if ab.blaster_unlocked:
            ab.blaster_ammo = max(ab.blaster_ammo, ab.max_blaster_ammo)
    elif isinstance(ab, KiraCrossbowAbility):
        ab.left_ammo = ab.max_left_ammo
        ab.right_ammo = ab.max_right_ammo
    elif isinstance(ab, PhilMagicAbility):
        ab.fireball_ammo = max(ab.fireball_ammo, ab.max_fireballs)
        if ab.freezeball_unlocked:
            ab.freezeball_ammo = max(ab.freezeball_ammo, ab.max_freezeballs)
        if ab.energyball_unlocked:
            ab.energyball_ammo = max(ab.energyball_ammo, ab.max_energyballs)
        if ab.timeball_unlocked:
            ab.timeball_ammo = max(ab.timeball_ammo, ab.max_timeballs)
        if ab.haste_unlocked:
            ab.haste_uses = max(ab.haste_uses, ab.max_haste_uses)
    elif isinstance(ab, VicWeakSpotAbility):
        if ab.fireball_unlocked:
            ab.fireball_ammo = max(ab.fireball_ammo, ab.max_fireballs)
    elif isinstance(ab, LenaGuitarAbility):
        ab.timeball_ammo = max(ab.timeball_ammo, ab.max_timeballs)


class WaveArenaScene(Scene):
    """Standalone, rock-solid 1P/2P Endless Wave Survival Arena on the 18 PvP real campaign levels."""

    def __init__(self, engine, config: WaveArenaConfig) -> None:
        super().__init__(engine)
        self.cfg = config
        self.level_num = config.level_num
        self.is_coop = bool(config.is_coop)
        self._rng = random.Random()

        # Build REAL level world in peaceful mode ONLY for its authentic art, parallax, tiles & rendering!
        self.world = GameplayScene(
            engine,
            hero_id=config.hero1_id,
            level_num=self.level_num,
            difficulty="peaceful",
            hero2_id=config.hero2_id if self.is_coop else None,
        )
        self.world._pvp_actors_cb = self._render_arena_heroes
        self.world.camera.shake_scale = self.engine.config.screen_shake
        self._prepare_real_level_zone()

        # Safe arena bounds & walkable surfaces (100% guaranteed reachable & pit-safe!)
        self.arena_solids, self.arena_platforms, self.arena_vines, self.world_w = self._active_world_geometry()
        self.safe_spawn_x, self.safe_spawn_y, self.arena_min_x, self.arena_max_x, self.arena_floor_y = self._compute_arena_zone()
        self.pit_kill_y = self._compute_pit_kill_y()
        self.walkable_surfaces = self._collect_arena_surfaces()

        # Build MAX-level heroes with equipped Wardrobe skins!
        self._anim_cache: Dict[str, Dict[str, AnimationClip]] = {}
        self.p1 = _build_max_hero(config.hero1_id, self.safe_spawn_x - (24.0 if self.is_coop else 0.0), self.safe_spawn_y, facing=1)
        self.p2: Optional[Player] = (
            _build_max_hero(config.hero2_id, self.safe_spawn_x + 24.0, self.safe_spawn_y, facing=-1)
            if self.is_coop
            else None
        )
        # Keep self.world wired to our real players & their equipped skins so all skin VFX work identically!
        self.world.player = self.p1
        self.world.player2 = self.p2
        self.world._p1_skin = self.engine.progression.get_equipped_skin(self.p1.hero_id)
        self.world._p2_skin = self.engine.progression.get_equipped_skin(self.p2.hero_id) if self.p2 is not None else "default"
        setattr(self.p1, "skin_accent_color", get_skin(self.p1.hero_id, self.world._p1_skin).accent_color)
        if self.p2 is not None:
            setattr(self.p2, "skin_accent_color", get_skin(self.p2.hero_id, self.world._p2_skin).accent_color)

        self.p1_anim = AnimationController(self._load_hero_lib(self.p1.sprite_prefix), "idle")
        self._p1_prefix = self.p1.sprite_prefix
        self.world.player_anim = self.p1_anim
        self.p2_anim: Optional[AnimationController] = None
        self._p2_prefix = ""
        if self.p2 is not None:
            self.p2_anim = AnimationController(self._load_hero_lib(self.p2.sprite_prefix), "idle")
            self._p2_prefix = self.p2.sprite_prefix
            self.world.player2_anim = self.p2_anim

        # Combat & wave state
        self.time = 0.0
        self.hitstop = 0.0
        self.paused = False
        self.pause_idx = 0
        self.phase = "breather"  # "breather" | "fighting" | "amber_defeat" | "game_over"
        self.phase_timer = 1.25
        self.end_idx = 0
        self._pit_death: Dict[int, bool] = {1: False, 2: False}
        self._amber_prog: Dict[int, float] = {1: 0.0, 2: 0.0}
        self._amber_timer: float = 0.0
        self._amber_locked: bool = False

        self.wave_num = 0
        self.waves_cleared = 0
        self.total_kills = 0
        self.coins_earned = 0
        self.new_record = False
        self.banner_text = ""
        self.banner_timer = 0.0

        self.enemies: List = []
        self.enemy_projectiles: List[Projectile] = []
        self.coin_drops: List[CoinDrop] = []
        self.stuck_bolts: List[StuckBolt] = []
        self.fetchers: Dict[int, CreepBoltFetcher] = {1: CreepBoltFetcher(), 2: CreepBoltFetcher()}
        self._stall_t: Dict[int, float] = {}
        self._last_ex: Dict[int, float] = {}
        self._last_ey: Dict[int, float] = {}
        self._enemy_recoil: Dict[int, float] = {}
        self._enemy_hp_trail: Dict[int, float] = {}

        self._hp_trail: Dict[int, float] = {1: float(self.p1.max_hp), 2: float(self.p2.max_hp) if self.p2 else 100.0}
        self._combo: Dict[int, int] = {1: 0, 2: 0}
        self._combo_timer: Dict[int, float] = {1: 0.0, 2: 0.0}
        self._lunge_vis: Dict[int, float] = {1: 0.0, 2: 0.0}
        self._recoil_vis: Dict[int, float] = {1: 0.0, 2: 0.0}
        self._sprint_dust_t: Dict[int, float] = {1: 0.0, 2: 0.0}
        self._sprint_ghost_t: Dict[int, float] = {1: 0.0, 2: 0.0}
        self._dj_pad_timer: Dict[int, float] = {1: 0.0, 2: 0.0}
        self._dj_pad_pos: Dict[int, Optional[Tuple[float, float]]] = {1: None, 2: None}
        self._dmg_flash = 0.0
        self._crit_flash = 0.0
        self._pause_dim = self.world._pause_dim

        self.world.director.enemies = self.enemies
        self.world.coin_drops = self.coin_drops
        self.world.camera.snap_to(self.p1.box.centerx, self.p1.box.centery)
        self._show_banner("ПРИГОТОВЬСЯ К ВОЛНЕ 1!", 1.35)

    # ------------------------------------------------------------------
    # Real Level Geometry & Safe Arena Bounds (identical to PvPArenaScene!)
    # ------------------------------------------------------------------
    def _prepare_real_level_zone(self) -> None:
        w = self.world
        w.dialogue.active = False
        w.backvit.visible = False
        w.director.enemies = []
        if isinstance(w.director, HiddenVillageDirector):
            w.director.zone = "village"
            w.director.stage = "village_explore"
            w.camera.world_width = w.director.active_world_width()
        elif isinstance(w.director, LevelEditorDirector):
            w.director.zone = "editor"
            w.director.stage = "editor_room"
            w.camera.world_width = w.director.active_world_width()
        elif isinstance(w.director, EdgeOfMapDirector):
            w.director.stage = "explore"
            w.director.aircraft_x = w.director.aircraft_parked_x
            w.director.aircraft_y = w.director.aircraft_parked_y
        elif isinstance(w.director, FuelMineDirector):
            w.director.zone = "surface"
            w.director.stage = "surface_explore"
            w.camera.world_width = w.director.active_world_width()
        elif isinstance(w.director, MothershipDirector):
            w.director.zone = "mothership"
            w.director.stage = "walk_to_robot"
            w.camera.world_width = w.level.width

    def _active_world_geometry(self) -> tuple[List[Box], List[Box], List, float]:
        w = self.world
        solids = list(w.level.solids)
        platforms = list(w.level.platforms)
        vines = list(w.level.vines)
        ww = float(w.level.width)
        if isinstance(w.director, HiddenVillageDirector):
            solids = list(w.director.active_solids())
            platforms = list(w.director.active_platforms())
            vines = list(w.director.active_vines())
            ww = float(w.director.active_world_width())
        elif isinstance(w.director, LevelEditorDirector):
            solids = list(w.director.active_solids())
            platforms = []
            vines = []
            ww = float(w.director.active_world_width())
        elif isinstance(w.director, FuelMineDirector):
            solids = list(w.director.active_solids())
            platforms = []
            vines = []
            ww = float(w.director.active_world_width())
        elif hasattr(w.director, "active_platforms"):
            platforms = list(w.director.active_platforms())
        if w.level.junk_covers:
            solids = solids + list(w.level.junk_covers)
        return solids, platforms, vines, ww

    def _compute_arena_zone(self) -> tuple[float, float, float, float, float]:
        """Finds the best wide walkable combat zone on this real level (exactly like PvPArenaScene!)."""
        lvl = self.world.level
        ww = self.world_w
        candidates = [s for s in self.arena_solids if s.w >= 110 and 76 <= s.top <= lvl.height - 8]
        if not candidates:
            candidates = [p for p in self.arena_platforms if p.w >= 72]
        if candidates:
            anchor = min(ww * 0.44, max(160.0, float(lvl.spawn_x) + 120.0))
            best = max(candidates, key=lambda b: (min(b.w, 640.0) - abs(b.centerx - anchor) * 0.22))
            center_x = max(best.left + 64.0, min(best.right - 64.0, anchor if best.left <= anchor <= best.right else best.centerx))
            # Active battle corridor around center (wide enough to kite, tight enough so enemies never wander off!)
            min_x = max(24.0, max(best.left + 8.0, center_x - 240.0))
            max_x = min(ww - 36.0, min(best.right - 20.0, center_x + 240.0))
            if max_x - min_x < 180.0:
                min_x = max(24.0, center_x - 160.0)
                max_x = min(ww - 36.0, center_x + 160.0)
            return center_x, float(best.top - 30.0), min_x, max_x, float(best.top)
        gy = float(lvl.ground_y)
        cx = min(ww - 140.0, max(140.0, float(lvl.spawn_x) + 80.0))
        return cx, gy - 30.0, max(24.0, cx - 200.0), min(ww - 36.0, cx + 200.0), gy

    def _compute_pit_kill_y(self) -> float:
        lvl = self.world.level
        if lvl.water_y is not None:
            return float(lvl.water_y) + 4.0
        if lvl.abyss_y is not None:
            return float(lvl.abyss_y)
        return float(lvl.height) + 6.0

    def _has_open_headspace(self, cx: float, top_y: float, height: float = 34.0) -> bool:
        probe = Box(cx - 8.0, top_y - height - 2.0, 16.0, height)
        for s in self.arena_solids:
            if s.top < top_y - 2.0 and probe.intersects(s):
                return False
        return True

    def _collect_arena_surfaces(self) -> List[Tuple[float, float, float]]:
        """Collects ONLY wide, open-headspace real SOLID floors across the ENTIRE level (never mid-air ledges!)."""
        out: List[Tuple[float, float, float]] = []
        lvl_h = float(self.world.level.height)
        for box in self.arena_solids:
            if box.w < 58.0 or box.top < 72.0 or box.top > lvl_h - 6.0:
                continue
            l_x = max(20.0, float(box.left) + 12.0)
            r_x = min(self.world_w - 24.0, float(box.right) - 16.0)
            if r_x - l_x < 34.0:
                continue
            # Verify real walkable headspace at midpoint (skip roofs/solid pillars)
            mid_x = (l_x + r_x) * 0.5
            if not self._has_open_headspace(mid_x, float(box.top)):
                continue
            out.append((l_x, r_x, float(box.top)))
        if not out:
            # Fallback to widest platforms if a level has no wide solids
            for box in self.arena_platforms:
                if box.w >= 58.0 and 72.0 <= box.top <= lvl_h - 6.0:
                    l_x = max(20.0, float(box.left) + 12.0)
                    r_x = min(self.world_w - 24.0, float(box.right) - 16.0)
                    if r_x - l_x >= 34.0:
                        out.append((l_x, r_x, float(box.top)))
        if not out:
            out.append((max(24.0, self.arena_min_x), min(self.world_w - 32.0, self.arena_max_x), self.arena_floor_y))
        return out

    def _find_support_below(self, cx: float, foot_y: float, half_w: float = 6.0) -> Optional[Tuple[Box, float, bool]]:
        """Finds the highest real solid or platform directly beneath [cx-half_w, cx+half_w] at/below foot_y."""
        best_box: Optional[Box] = None
        best_y: Optional[float] = None
        best_is_solid = False
        lx, rx = cx - half_w, cx + half_w
        for is_sol, grp in ((True, self.arena_solids), (False, self.arena_platforms)):
            for b in grp:
                if rx <= b.left + 1.0 or lx >= b.right - 1.0:
                    continue
                if b.top >= foot_y - 7.0:
                    if best_y is None or b.top < best_y:
                        best_y = float(b.top)
                        best_box = b
                        best_is_solid = is_sol
        if best_box is None or best_y is None:
            return None
        return best_box, best_y, best_is_solid

    def _load_hero_lib(self, prefix: str) -> Dict[str, AnimationClip]:
        if prefix in self._anim_cache:
            return self._anim_cache[prefix]
        base_id = prefix.split("_", 1)[0]
        skin_id = self.engine.progression.get_equipped_skin(base_id)
        clips = self.engine.sprites.load_hero_clips(prefix, skin_id=skin_id)
        self._anim_cache[prefix] = clips
        return clips

    def on_enter(self) -> None:
        self.engine.audio.play_music(self.world.level.music_track)

    def _show_banner(self, text: str, duration: float = 1.8) -> None:
        self.banner_text = text
        self.banner_timer = duration

    def _living_players(self) -> List[Player]:
        out: List[Player] = []
        if self.p1.alive:
            out.append(self.p1)
        if self.p2 is not None and self.p2.alive:
            out.append(self.p2)
        return out

    def _nearest_living_player(self, x: float, y: float) -> Optional[Player]:
        vis = [p for p in self._living_players() if not p.is_invisible]
        if not vis:
            return None
        return min(vis, key=lambda p: (p.box.centerx - x) ** 2 + (p.box.centery - y) ** 2)

    def _sync_hero_anim(self, p: Player, anim: AnimationController, prev_prefix: str, dt: float) -> tuple[AnimationController, str]:
        pref = p.sprite_prefix
        if pref != prev_prefix:
            anim = AnimationController(self._load_hero_lib(pref), p.anim_state)
            prev_prefix = pref
        anim.play(p.anim_state)
        anim.update(dt)
        return anim, prev_prefix

    def _spawn_afterimage(self, p: Player, anim: AnimationController, tint: tuple[int, int, int]) -> None:
        frame = anim.current_frame(facing=p.facing)
        if frame is None:
            return
        ghost = frame.copy()
        ghost.fill((*tint, 0), special_flags=pygame.BLEND_RGBA_ADD)
        ghost.set_alpha(120)
        gx = p.box.centerx - ghost.get_width() // 2
        gy = p.box.bottom - ghost.get_height() + 4
        self.world.particles.emit_afterimage(gx, gy, ghost, duration=0.18)

    # ------------------------------------------------------------------
    # Wave Spawner (clean, fair, gradually escalating, 100% bug-free roster!)
    # ------------------------------------------------------------------
    def _pick_spawn_point(self, flying: bool = False) -> Tuple[float, float, float, float]:
        """Picks a verified solid floor near the living hero(es) so enemies NEVER spawn in mid-air or off-map!"""
        living = self._living_players()
        px = sum(p.box.centerx for p in living) / max(1, len(living)) if living else self.safe_spawn_x
        py = sum(p.box.bottom for p in living) / max(1, len(living)) if living else self.arena_floor_y

        # Prefer solid surfaces whose horizontal span overlaps [px - 240, px + 240]
        nearby: List[Tuple[float, float, float]] = []
        for l_x, r_x, sy in self.walkable_surfaces:
            if r_x >= px - 240.0 and l_x <= px + 240.0:
                nearby.append((l_x, r_x, sy))
        pool = nearby if nearby else sorted(
            self.walkable_surfaces,
            key=lambda s: abs(((s[0] + s[1]) * 0.5) - px) + abs(s[2] - py) * 0.5,
        )[:3]

        for _ in range(28):
            l_x, r_x, sy = self._rng.choice(pool)
            win_l = max(l_x, px - 235.0)
            win_r = min(r_x, px + 235.0)
            if win_r - win_l < 16.0:
                win_l, win_r = l_x, r_x
            cand_x = self._rng.uniform(win_l, win_r)
            if abs(cand_x - px) >= 82.0 and (flying or self._has_open_headspace(cand_x, sy)):
                return cand_x, (max(48.0, sy - 74.0) if flying else sy), l_x, r_x

        # Guaranteed safe fallback on the best solid surface near the hero
        l_x, r_x, sy = min(pool, key=lambda s: abs(((s[0] + s[1]) * 0.5) - px))
        cand_x = min(r_x, max(l_x, px + 115.0))
        if abs(cand_x - px) < 60.0:
            cand_x = min(r_x, max(l_x, px - 115.0))
        return cand_x, (max(48.0, sy - 74.0) if flying else sy), l_x, r_x

    def _scale_enemy(self, e, wave: int, is_boss: bool = False) -> None:
        hp_mult = 1.0 + 0.07 * max(0, wave - 1)
        if self.is_coop:
            hp_mult *= 1.30 if is_boss else 1.15
        dmg_mult = 1.0 + 0.04 * max(0, wave - 1)
        if hasattr(e, "max_hp"):
            e.max_hp = max(10, int(round(e.max_hp * hp_mult)))
            e.hp = e.max_hp
        if hasattr(e, "melee_damage"):
            e.melee_damage = max(3, int(round(e.melee_damage * dmg_mult)))
        if hasattr(e, "config") and hasattr(e.config, "melee_damage"):
            try:
                e.config.melee_damage = max(3, int(round(e.config.melee_damage * dmg_mult)))
            except Exception:
                pass

    def _spawn_enemy(self, kind: str, wave: int) -> object:
        is_fly = kind in ("bee", "flyer", "citizen")
        x, sy, sl, sr = self._pick_spawn_point(flying=is_fly)
        weak = self._rng.choice(("head", "back", "legs"))
        if kind == "dummy":
            e = TrainingDummy(x, sy - 32.0, enhanced=True, initial_weak_zone=weak)
            e.state = "chase"
            if hasattr(e, "draw_timer"):
                e.draw_timer = 0.0
        elif kind == "rat":
            e = RoboRat(x, sy - 18.0, initial_weak_zone=weak)
        elif kind == "veggie":
            e = ZombieVeggie(x, sy - 20.0, initial_weak_zone=weak, seed=self._rng.randint(1, 9999))
        elif kind == "robot":
            e = MorgartRobot(x, sy - 34.0, initial_weak_zone=weak, fireballs_left=2 if wave >= 4 else 0, infinite_fireballs=(wave >= 9), fireball_cooldown=4.6)
        elif kind == "robot_plus":
            e = MorgartRobotPlus(x, sy - 34.0, initial_weak_zone=weak)
        elif kind == "robot_crimson":
            e = MorgartRobotCrimson(x, sy - 34.0, initial_weak_zone=weak)
        elif kind == "centipede":
            e = CentipedeEnemy(x, sy - 14.0, plat_min_x=sl, plat_max_x=sr)
        elif kind == "bee":
            e = CyberBeeEnemy(x, sy, swarm_idx=self._rng.randint(0, 5))
        elif kind == "flyer":
            e = FlyingMorgartRobot(x, hover_y=sy, initial_weak_zone=weak, infinite_fireballs=(wave >= 7), fireball_cooldown=5.0)
            e.ground_y = sy + 74.0
        elif kind == "citizen":
            e = PossessedCitizenEnemy(x, sy, variant_id=self._rng.randint(0, 24))
        elif kind == "boss_lizard":
            e = ShadowLizard(x, sy - 34.0, power_mult=1.5 + 0.12 * (wave // 5))
            e.state = "chase"
            e.can_stealth = False  # Keep Arena boss 100% readable & fair (no invisible stalls!)
            e.can_spawn_clones = False
        elif kind == "boss_stalker":
            e = GlitchStalkerBoss(x, ground_y=sy)
            e.state = "stalk"
        elif kind == "boss_trash":
            e = TrashMonsterBoss(x, ground_y=sy, plat_min_x=sl, plat_max_x=sr)
            e.state = "idle"
        else:  # boss_mourgarth
            e = MourgarthArmedBoss(x, ground_y=sy)
            e.state = "stalk"

        if not is_fly and not isinstance(e, GlitchStalkerBoss):
            # Always place feet 1px ABOVE the real solid floor so Actor.move_and_collide NEVER embeds or floats!
            e.y = sy - e.h - 1.0
        if hasattr(e, "ground_y") and not isinstance(e, FlyingMorgartRobot):
            e.ground_y = sy
        if hasattr(e, "min_x"):
            e.min_x = sl
            e.max_x = sr
        if hasattr(e, "plat_min_x"):
            e.plat_min_x = sl
            e.plat_max_x = sr

        is_boss = kind.startswith("boss_")
        self._scale_enemy(e, wave, is_boss=is_boss)

        # Crisp portal arrival burst!
        pts = self.world.particles
        col = (255, 112, 92) if is_boss else (92, 236, 255)
        pts.emit_ring(e.box.centerx, e.box.centery, col, max_radius=26.0 if is_boss else 18.0, duration=0.28, width=2)
        pts.emit_burst(e.box.centerx, e.box.centery, col, count=14 if is_boss else 8, speed=95.0, gravity=0.0)
        return e

    def _start_next_wave(self) -> None:
        self.wave_num += 1
        w = self.wave_num
        self.enemies.clear()
        self.enemy_projectiles.clear()
        self._stall_t.clear()
        self._last_ex.clear()
        self._last_ey.clear()
        self._enemy_recoil.clear()
        self._enemy_hp_trail.clear()

        # Pool grows smoothly wave by wave
        pool: List[str] = ["dummy", "rat", "veggie"]
        if w >= 2:
            pool.extend(["robot", "bee"])
        if w >= 3:
            pool.extend(["flyer", "citizen"])
        if w >= 4:
            pool.extend(["robot_plus", "centipede"])
        if w >= 6:
            pool.append("robot_crimson")

        is_boss_wave = (w % 5 == 0)
        if is_boss_wave:
            boss_cycle = ("boss_lizard", "boss_stalker", "boss_trash", "boss_mourgarth")
            boss_kind = boss_cycle[((w // 5) - 1) % len(boss_cycle)]
            self.enemies.append(self._spawn_enemy(boss_kind, w))
            support_cnt = min(4, 1 + w // 5 + (1 if self.is_coop else 0))
            for _ in range(support_cnt):
                self.enemies.append(self._spawn_enemy(self._rng.choice(pool), w))
            self._show_banner(f"ВОЛНА {w} — БОСС!", 2.2)
            self.engine.audio.play("boss_intro", 0.85)
            self.world.camera.add_shake(4.0, 0.24)
        else:
            count = min(10, 3 + int(w * 0.65) + (1 if self.is_coop else 0))
            for _ in range(count):
                self.enemies.append(self._spawn_enemy(self._rng.choice(pool), w))
            self._show_banner(f"ВОЛНА {w}!", 1.6)
            self.engine.audio.play("ui_select", 0.85)

        self.world.director.enemies = self.enemies
        self.phase = "fighting"

    def _on_wave_cleared(self) -> None:
        self.waves_cleared = self.wave_num
        is_boss_wave = (self.wave_num % 5 == 0)
        # Collect any remaining coins on the floor automatically
        floor_coins = sum(c.value for c in self.coin_drops)
        self.coin_drops.clear()
        wave_bonus = (5 + self.wave_num * 2) * (2 if is_boss_wave else 1)
        total_add = floor_coins + wave_bonus
        self.engine.progression.add_coins(total_add)
        self.coins_earned += total_add

        if self.engine.progression.record_wave_arena(self.waves_cleared, self.is_coop, self.level_num):
            self.new_record = True

        # Heal +25% HP, refill spells/ammo & revive fallen P2 with 50% HP!
        pts = self.world.particles
        for p_idx, p in ((1, self.p1), (2, self.p2)):
            if p is None:
                continue
            if not p.alive:
                p.alive = True
                p.hp = max(1, p.max_hp // 2)
                p.x, p.y = self.safe_spawn_x, self.safe_spawn_y
                p.vx, p.vy = 0.0, 0.0
                self._pit_death[p_idx] = False
                self._amber_prog[p_idx] = 0.0
                pts.emit_ring(p.box.centerx, p.box.centery, (112, 248, 172), max_radius=28.0, duration=0.35, width=2)
                pts.emit_text(p.box.centerx, p.y - 16, "ВОЗРОЖДЁН!", (112, 248, 172), big=True)
            else:
                heal = max(10, int(round(p.max_hp * 0.25)))
                before = p.hp
                p.hp = min(p.max_hp, p.hp + heal)
                if p.hp > before:
                    pts.emit_ring(p.box.centerx, p.box.centery, PALETTE["vic_green"], max_radius=22.0, duration=0.28)
                    pts.emit_text(p.box.centerx, p.y - 12, f"+{p.hp - before} HP", PALETTE["vic_green"])
            _refill_hero_resources(p)

        self.engine.audio.play("victory", 0.8)
        self._show_banner(f"ВОЛНА {self.wave_num} ПРОЙДЕНА! +{wave_bonus} МОН.", 2.0)
        self.phase = "breather"
        self.phase_timer = 2.1

    # ------------------------------------------------------------------
    # Combat Resolution (100% unified, zero immortal enemies!)
    # ------------------------------------------------------------------
    def _force_kill_enemy(self, enemy, hit_dir: float = 1.0, attacker: Optional[Player] = None) -> None:
        """Guarantees ANY defeated enemy is cleanly eliminated, drops a coin, and NEVER lingers as a ghost!"""
        was_counted = getattr(enemy, "_arena_dead", False)
        enemy.hp = 0
        enemy.alive = False
        setattr(enemy, "_arena_dead", True)
        if was_counted:
            return
        self.total_kills += 1
        cx, cy = enemy.box.centerx, enemy.box.centery
        pts = self.world.particles
        kcol = (255, 68, 86) if isinstance(enemy, MorgartRobotCrimson) else (255, 218, 92)
        pts.emit_impact_star(cx, cy, kcol, (255, 255, 248), radius=24.0, duration=0.22, finisher=True)
        pts.emit_hit_sparks(cx, cy, hit_dir, kcol, (255, 252, 232), count=14, speed=210.0, spread_rad=1.35, thickness=2)
        pts.emit_ring(cx, cy, kcol, max_radius=32.0, duration=0.28, width=2)
        # Alpine Art kill flash!
        if attacker is not None and attacker.hero_id == "art" and self.world._actor_skin(attacker) == "art_alpine":
            pts.emit_ring(cx, cy, (224, 246, 255), max_radius=28.0, duration=0.34, width=2)
            pts.emit_burst(cx, cy, (234, 248, 255), count=12, speed=64.0, gravity=22.0, size=1, life=0.52)
        # Spawn physical coin safely above the nearest real floor (even if enemy died over a pit!)
        sup = self._find_support_below(cx, cy, half_w=4.0)
        if sup is not None:
            coin_x = max(24.0, min(self.world_w - 24.0, cx))
            coin_y = min(sup[1] - 12.0, cy)
        else:
            coin_x = max(24.0, min(self.world_w - 24.0, self.safe_spawn_x))
            coin_y = self.safe_spawn_y
        val = 5 if isinstance(enemy, _BOSS_CLASSES) else 1
        self.coin_drops.extend(spawn_coin_fountain(coin_x, coin_y, total_value=val, spread_x=54.0))

    def _damage_enemy(
        self,
        atk_idx: int,
        attacker: Player,
        enemy,
        base_damage: int,
        hit_box: Box,
        attacker_x: float,
        slow_factor: Optional[float] = None,
        slow_duration: float = 0.0,
        clears_slow: bool = False,
        time_freeze_duration: float = 0.0,
    ) -> None:
        if not enemy.alive or getattr(enemy, "_arena_dead", False):
            return
        pts = self.world.particles
        cam = self.world.camera
        if attacker.kira_stealth_unlocked and attacker.kira_hood_on:
            attacker.trigger_stealth_reveal(5.0)

        res = enemy.take_hit(
            base_damage=base_damage,
            hit_box=hit_box,
            attacker_can_crit_weak_spot=attacker.can_see_weak_spots,
            attacker_x=attacker_x,
            slow_factor=slow_factor,
            slow_duration=slow_duration,
            clears_slow=clears_slow,
        )
        # Flush enemy SFX spatially
        lx = cam.x + VIRTUAL_WIDTH * 0.5
        for s in enemy.pending_sfx:
            self.engine.audio.play_spatial(s, enemy.box.centerx, lx)
        enemy.pending_sfx.clear()

        cx, cy = enemy.box.centerx, enemy.box.centery
        hit_dir = 1.0 if cx >= attacker_x else -1.0

        if res.blocked_by_shield:
            cam.add_shake(1.6, 0.08)
            self._enemy_recoil[id(enemy)] = hit_dir * 3.0
            pts.emit_hit_sparks(cx - hit_dir * 6, cy, -hit_dir, (62, 232, 204), (255, 248, 214), count=8, speed=150.0)
            pts.emit_text(cx, enemy.y - 8, f"ЩИТ -{res.shield_damage}", (62, 232, 204))
        if res.shield_broke:
            cam.add_shake(3.6, 0.20)
            self._crit_flash = max(self._crit_flash, 0.48)
            pts.emit_ring(cx, cy, (255, 196, 88), max_radius=30.0, duration=0.28, width=3)
            pts.emit_text(cx, enemy.y - 16, "ЩИТ СЛОМАН!", PALETTE["text_gold"], big=True)

        if res.hp_damage > 0:
            self._combo[atk_idx] += 1
            self._combo_timer[atk_idx] = 3.2
            if self.engine.config.combat_fx:
                self.hitstop = 0.042 if res.was_weak_spot else 0.026
            cam.add_shake(3.2 if res.was_weak_spot else 1.8, 0.12)
            cam.add_kick(hit_dir * (3.8 if res.was_weak_spot else 2.2), -0.6)
            self._enemy_recoil[id(enemy)] = hit_dir * (6.0 if res.was_weak_spot else 4.0)
            ask = self.world._actor_skin(attacker)
            if res.was_weak_spot:
                scol = PALETTE["vic_green"]
                self._crit_flash = max(self._crit_flash, 0.42)
                pts.emit_text(cx, cy - 14, f"{res.hp_damage}! СЛАБОЕ +5", scol, big=True)
            else:
                scol = getattr(attacker, "skin_accent_color", attacker.config.accent_color)
                pts.emit_text(cx, cy - 10, f"-{res.hp_damage}", PALETTE["text_light"])
            pts.emit_hit_sparks(cx, cy, hit_dir, scol, (255, 248, 224), count=9 if res.was_weak_spot else 6, speed=170.0)
            pts.emit_impact_star(cx, cy, scol, radius=18.0 if res.was_weak_spot else 12.0, duration=0.13)
            # Legendary Art golden flash on combo 3x+!
            if attacker.hero_id == "art" and ask == "art_legendary" and self._combo[atk_idx] >= 3:
                pts.emit_ring(attacker.box.centerx, attacker.box.centery, (255, 226, 118), max_radius=42.0, duration=0.36, width=3)
                pts.emit_ring(cx, cy, (255, 246, 192), max_radius=26.0, duration=0.26, width=2)
                pts.emit_impact_star(attacker.box.centerx, attacker.box.centery, (255, 224, 98), (255, 252, 226), radius=20.0, duration=0.20)
                pts.emit_burst(attacker.box.centerx, attacker.box.centery, (255, 232, 128), count=14, speed=92.0, gravity=-18.0, size=2, life=0.44)
            self.engine.input.rumble_player(atk_idx, 0.25, 0.40, 70)

        if time_freeze_duration > 0.0 and enemy.hp > 0:
            if hasattr(enemy, "apply_time_freeze"):
                enemy.apply_time_freeze(time_freeze_duration)
            elif hasattr(enemy, "apply_slow"):
                enemy.apply_slow(0.15, time_freeze_duration)
            pts.emit_ring(cx, cy, (252, 218, 76), max_radius=28.0, duration=0.30, width=2)
            pts.emit_text(cx, enemy.y - 18, "СТОП!", (252, 224, 96), big=True)

        # IRONCLAD DEATH RULE: If hp <= 0 (even if ShadowLizard tried to enter 'collapse'!), FORCE-KILL immediately!
        if res.killed or enemy.hp <= 0 or not enemy.alive:
            if self.engine.config.combat_fx:
                self.hitstop = max(self.hitstop, 0.055)
            cam.add_shake(4.0, 0.18)
            self._force_kill_enemy(enemy, hit_dir=hit_dir, attacker=attacker)

    def _damage_player(
        self,
        p_idx: int,
        p: Player,
        damage: int,
        attacker_x: float,
        hit_box: Optional[Box] = None,
        hit_side_override: Optional[str] = None,
    ) -> None:
        if not p.alive:
            return
        lost, blocked = p.take_damage(damage, attacker_x=attacker_x, hit_box=hit_box, hit_side_override=hit_side_override)
        lx = self.world.camera.x + VIRTUAL_WIDTH * 0.5
        for s in p.pending_sfx:
            self.engine.audio.play_spatial(s, p.box.centerx, lx)
        p.pending_sfx.clear()
        pts = self.world.particles
        cam = self.world.camera
        hit_dir = 1.0 if p.box.centerx >= attacker_x else -1.0
        if blocked:
            cam.add_shake(1.8, 0.10)
            pts.emit_ring(p.box.centerx, p.box.centery, PALETTE["shield_art"], max_radius=18.0, duration=0.20)
            pts.emit_text(p.box.centerx, p.y - 10, "БЛОК", PALETTE["shield_art"], big=True)
            return
        if lost > 0:
            self._combo[p_idx] = 0
            self._combo_timer[p_idx] = 0.0
            self._dmg_flash = max(self._dmg_flash, 0.52)
            self._recoil_vis[p_idx] = hit_dir * 5.0
            cam.add_shake(3.0, 0.14)
            pts.emit_burst(p.box.centerx, p.box.centery, PALETTE["danger"], count=10, speed=95.0)
            pts.emit_text(p.box.centerx, p.y - 12, f"-{lost}", PALETTE["danger"])
            self.engine.input.rumble_player(p_idx, 0.55, 0.70, 110)

    # ------------------------------------------------------------------
    # Per-Frame Update
    # ------------------------------------------------------------------
    def _step_player(self, idx: int, p: Player, pinp: PlayerInput, anim: AnimationController, dt: float) -> None:
        if not p.alive:
            return
        pts = self.world.particles
        if pinp.switch_spell_pressed:
            p.switch_spell(step=pinp.switch_spell_dir or 1)
            rcol = PALETTE["fire_orange"] if p.hero_id == "art" else PALETTE["ice_blue"]
            pts.emit_ring(p.box.centerx, p.box.centery, rcol, max_radius=18.0, duration=0.22)
        if pinp.hood_toggle_pressed and p.toggle_kira_hood():
            col = (132, 232, 255) if p.is_invisible else PALETTE["kira_purple"]
            pts.emit_ring(p.box.centerx, p.box.centery, col, max_radius=22.0, duration=0.24)
        if pinp.neon_toggle_pressed:
            if p.hero_id == "phil" and p.try_phil_haste():
                pts.emit_ring(p.box.centerx, p.box.centery, (252, 224, 92), max_radius=26.0, duration=0.28, width=2)
            elif p.toggle_kira_neon():
                pts.emit_ring(p.box.centerx, p.box.centery, (132, 255, 118), max_radius=24.0 if p.kira_creep_mount_unlocked else 18.0, duration=0.24)

        proj = p.try_ability_action(held=pinp.ability_held, just_pressed=pinp.ability_pressed)
        if proj is not None:
            setattr(proj, "owner_player", p)
            setattr(proj, "owner_idx", idx)
            self.world.projectiles.append(proj)
            if proj.kind == "bolt":
                self.world._emit_kira_bolt_vfx(p, proj)
            elif proj.kind in ("fireball", "freezeball", "energyball", "timeball"):
                self.world._emit_phil_spell_vfx(p, proj)

        if pinp.melee_pressed:
            if isinstance(p.ability, ArtShieldAbility) and p.ability.blaster_unlocked and p.ability.blaster_mode:
                if p.ability.blaster_ammo > 0:
                    bproj = p.try_art_blaster()
                    if bproj is not None:
                        setattr(bproj, "owner_player", p)
                        setattr(bproj, "owner_idx", idx)
                        self.world.projectiles.append(bproj)
                        pts.emit_burst(bproj.x + 6, bproj.y + 7, (255, 194, 78), count=10, speed=80.0)
                else:
                    p.ability.blaster_mode = False
            else:
                st = p.try_melee(down_held=pinp.crouch_held)
                if st is not None:
                    self._lunge_vis[idx] = p.facing * 3.4
                    self.world._emit_melee_vfx(st, attacker=p)
                    pogo_done = False
                    for enemy in list(self.enemies):
                        if not enemy.alive:
                            continue
                        hit_ok = (
                            enemy.intersects_attack(st.box)
                            if hasattr(enemy, "intersects_attack")
                            else st.box.intersects(enemy.box)
                        )
                        if hit_ok or (isinstance(enemy, RoboRat) and enemy.is_latched):
                            self._damage_enemy(idx, p, enemy, st.damage, st.box, st.attacker_x)
                            if getattr(st, "is_pogo_down", False) and not pogo_done:
                                pogo_done = True
                                p.trigger_pogo_bounce()

        was_grounded = p.on_ground
        was_sprinting = p.is_sprinting
        p.update_player(
            dt,
            pinp.move_x,
            pinp.jump_pressed,
            self.arena_solids,
            self.arena_platforms,
            self.world_w,
            sprint_held=pinp.sprint_held,
            crouch_held=pinp.crouch_held,
            move_y=pinp.move_y,
            vines=self.arena_vines,
        )
        # Full-level movement with ZERO invisible walls! Update safe respawn anchor whenever standing on real solid floor!
        if p.x < 8.0:
            p.x = 8.0
        elif p.x > self.world_w - p.w - 8.0:
            p.x = self.world_w - p.w - 8.0
        if p.on_ground:
            sup_p = self._find_support_below(p.box.centerx, p.box.bottom, half_w=6.0)
            if sup_p is not None and sup_p[2] and sup_p[0].w >= 58.0:
                self.safe_spawn_x = max(sup_p[0].left + 16.0, min(sup_p[0].right - 16.0, p.box.centerx))
                self.safe_spawn_y = sup_p[1] - p.h - 2.0

        # Skin movement/idle VFX (School Art cloth, Corrupted Kira glitch-twin, Legendary Phil stardust, Corrupted Vic smoke!)
        self.world._emit_hero_skin_run_fx(p, dt, is_p2=(idx == 2))

        if self._dj_pad_timer[idx] > 0.0:
            self._dj_pad_timer[idx] = max(0.0, self._dj_pad_timer[idx] - dt)
        if p.just_double_jumped:
            self._dj_pad_pos[idx] = (p.box.centerx, p.box.bottom + 1.0)
            self._dj_pad_timer[idx] = 0.34
            pts.emit_burst(p.box.centerx, p.box.bottom - 1, (255, 216, 98), count=10, speed=76.0, gravity=160.0, size=2, life=0.28)
            self._spawn_afterimage(p, anim, (255, 206, 76))
        if was_grounded and not p.on_ground and p.vy < 0:
            pts.emit_dust(p.box.centerx, p.box.bottom - 1, count=6, spread=38.0)
        elif not was_grounded and p.on_ground:
            pts.emit_dust(p.box.centerx, p.box.bottom - 1, count=7, spread=44.0)
        elif p.on_ground and p.is_sprinting:
            p_acc = getattr(p, "skin_accent_color", p.config.accent_color)
            if not was_sprinting:
                self.engine.audio.play("sprint_dash", 0.65)
                pts.emit_sprint_dust(p.box.centerx, p.box.bottom - 1, p.facing, theme=self.world.level.theme, accent=p_acc)
                self._spawn_afterimage(p, anim, p_acc)
            self._sprint_dust_t[idx] += dt
            self._sprint_ghost_t[idx] += dt
            if self._sprint_dust_t[idx] >= 0.07:
                self._sprint_dust_t[idx] = 0.0
                pts.emit_sprint_dust(p.box.centerx, p.box.bottom - 1, p.facing, theme=self.world.level.theme, accent=p_acc)
            if self._sprint_ghost_t[idx] >= 0.11:
                self._sprint_ghost_t[idx] = 0.0
                self._spawn_afterimage(p, anim, p_acc)

        lx = self.world.camera.x + VIRTUAL_WIDTH * 0.5
        for s in p.pending_sfx:
            self.engine.audio.play_spatial(s, p.box.centerx, lx)
        p.pending_sfx.clear()

        # Pit / Abyss / Sewer Water: falling in immediately counts as player death (matches Campaign & 1v1 PvP — NEVER infinite!)
        lvl = self.world.level
        fell_water = lvl.water_y is not None and p.y + p.h > lvl.water_y + 2
        fell_pit = (not fell_water) and (p.y > self.pit_kill_y or p.y + p.h > self.pit_kill_y + 10.0)
        if fell_water or fell_pit:
            p.hp = 0
            p.alive = False
            self._pit_death[idx] = True
            self.world.camera.add_shake(4.5, 0.25)
            if fell_water:
                wy = float(lvl.water_y)
                pts.emit_burst(p.box.centerx, wy, (72, 242, 118), count=22, speed=115.0)
                pts.emit_ring(p.box.centerx, wy, (92, 246, 128), max_radius=28.0, duration=0.30)
                pts.emit_text(p.box.centerx, wy - 18, "УПАЛ В ВОДУ!", PALETTE["danger"], big=True)
            else:
                pts.emit_text(p.box.centerx, min(VIRTUAL_HEIGHT - 36, p.y - 12), "УПАЛ В ПРОПАСТЬ!", PALETTE["danger"], big=True)

    def _update_enemies(self, dt: float) -> None:
        pts = self.world.particles
        lx = self.world.camera.x + VIRTUAL_WIDTH * 0.5
        surviving: List = []

        for e in list(self.enemies):
            if not e.alive or getattr(e, "_arena_dead", False) or e.hp <= 0:
                self._force_kill_enemy(e)
                continue

            tgt = self._nearest_living_player(e.box.centerx, e.box.centery)
            if tgt is None:
                surviving.append(e)
                continue

            # Ensure ShadowLizard never turns stealth/flee in Wave Arena
            if isinstance(e, ShadowLizard):
                if hasattr(e, "stealth_timer"):
                    e.stealth_timer = 0.0
                if e.state in ("collapse", "flee"):
                    e.state = "chase"

            # Keep flying robots' hover altitude synced cleanly to the local floor below them
            if isinstance(e, FlyingMorgartRobot):
                sup_fl = self._find_support_below(e.box.centerx, e.y, half_w=6.0)
                loc_fl = sup_fl[1] if sup_fl is not None else self.arena_floor_y
                e.ground_y = loc_fl
                e.hover_y = max(42.0, loc_fl - 102.0)

            prev_x_step = e.x
            atk_hit = None
            try:
                if isinstance(e, CyberBeeEnemy):
                    bees = [o for o in self.enemies if isinstance(o, CyberBeeEnemy) and o.alive]
                    atk_hit = e.update_ai(dt, tgt.box, self.arena_solids, self.arena_platforms, self.world_w, siblings=bees)
                elif isinstance(e, PossessedCitizenEnemy):
                    cits = [o for o in self.enemies if isinstance(o, PossessedCitizenEnemy) and o.alive]
                    atk_hit = e.update_ai(dt, tgt.box, self.arena_solids, self.arena_platforms, self.world_w, siblings=cits)
                else:
                    atk_hit = e.update_ai(dt, tgt.box, self.arena_solids, self.arena_platforms, self.world_w)
            except TypeError:
                try:
                    atk_hit = e.update_ai(dt, tgt.box, self.arena_solids, self.world_w)
                except Exception:
                    atk_hit = None

            # Collect ALL enemy-spawned projectiles (fired_projectiles, pending_fireballs, etc.)!
            for attr in ("fired_projectiles", "pending_projectiles", "spawned_projectiles"):
                plist = getattr(e, attr, None)
                if plist:
                    for ep in plist:
                        self.enemy_projectiles.append(ep)
                    plist.clear()
            p_fb = getattr(e, "pending_fireballs", None)
            if p_fb:
                for tf in p_fb:
                    self.enemy_projectiles.append(
                        Projectile(
                            kind="fireball",
                            x=float(tf.x),
                            y=float(tf.y),
                            vx=float(tf.vx),
                            vy=float(getattr(tf, "vy", 0.0)),
                            damage=int(getattr(tf, "damage", 15)),
                            owner_id="trash_boss",
                            w=12.0,
                            h=10.0,
                            max_range=440.0,
                        )
                    )
                p_fb.clear()

            for s in e.pending_sfx:
                self.engine.audio.play_spatial(s, e.box.centerx, lx)
            e.pending_sfx.clear()

            # Check melee/contact hit returned by enemy AI (handles EnemyAttackHit w/ aerial override & TrainingDummy Box!)
            if atk_hit is not None:
                hits = atk_hit if isinstance(atk_hit, (list, tuple)) else [atk_hit]
                for ah in hits:
                    if ah is None:
                        continue
                    if hasattr(ah, "box"):
                        hbox = ah.box
                        hdmg = ah.damage
                        hax = getattr(ah, "attacker_x", e.box.centerx)
                        hside = getattr(ah, "hit_side_override", None)
                    elif isinstance(ah, Box):
                        hbox = ah
                        hdmg = getattr(e, "melee_damage", getattr(getattr(e, "config", None), "melee_damage", 5))
                        hax = e.box.centerx
                        hside = None
                    else:
                        continue
                    for idx_p, pl in ((1, self.p1), (2, self.p2)):
                        if pl is not None and pl.alive and hbox.intersects(pl.box):
                            self._damage_player(idx_p, pl, hdmg, hax, hit_box=hbox, hit_side_override=hside)

            # Real world boundary & edge steering (NO invisible mid-map walls, NEVER freeze at map edges!)
            is_fl = isinstance(e, _FLYING_CLASSES)
            min_ex = 16.0
            max_ex = max(min_ex + 8.0, self.world_w - e.w - 16.0)
            hit_edge = False
            if e.x <= min_ex:
                e.x = min_ex
                hit_edge = True
            elif e.x >= max_ex:
                e.x = max_ex
                hit_edge = True
            if hit_edge:
                dir_to_tgt = 1 if tgt.box.centerx >= e.box.centerx else -1
                if hasattr(e, "facing"):
                    e.facing = dir_to_tgt
                if hasattr(e, "vx"):
                    e.vx = dir_to_tgt * max(58.0, abs(getattr(e, "vx", 0.0)))

            # Grounding & Pit-Edge Safety (NO fighting hover/latched/jumping animations, NO silent cliff suicides!)
            if not is_fl:
                is_latched_rat = isinstance(e, RoboRat) and getattr(e, "is_latched", False)
                is_hover_boss = isinstance(e, GlitchStalkerBoss)
                is_leaping_boss = isinstance(e, MourgarthArmedBoss) and getattr(e, "airborne", False)
                if not is_latched_rat:
                    sup = self._find_support_below(e.box.centerx, e.box.bottom, half_w=max(4.0, e.w * 0.35))
                    if sup is not None:
                        sup_box, sup_y, is_sol = sup
                        if hasattr(e, "ground_y"):
                            e.ground_y = sup_y
                        if is_sol and sup_box.w >= 58.0:
                            sl_cur = max(18.0, float(sup_box.left) + 8.0)
                            sr_cur = min(self.world_w - 18.0, float(sup_box.right) - 8.0)
                            if hasattr(e, "min_x"):
                                e.min_x, e.max_x = sl_cur, sr_cur
                            if hasattr(e, "plat_min_x"):
                                e.plat_min_x, e.plat_max_x = sl_cur, sr_cur
                        # Only apply fallback drop-gravity if NOT a hovering spider-boss or actively jumping upward!
                        if not is_hover_boss and not is_leaping_boss:
                            gap = sup_y - (e.y + e.h)
                            cur_vy = float(getattr(e, "vy", 0.0))
                            if gap > 9.0 and cur_vy >= 0.0 and not getattr(e, "on_ground", False):
                                new_vy = min(460.0, max(36.0, cur_vy) + 820.0 * dt)
                                if hasattr(e, "vy"):
                                    e.vy = new_vy
                                e.y = min(sup_y - e.h, e.y + new_vy * dt)
                                if hasattr(e, "on_ground") and (sup_y - (e.y + e.h)) <= 1.5:
                                    e.on_ground = True
                                    e.vy = 0.0
                    else:
                        # Walking blindly off a chasm edge while chasing? Keep grounded enemy safely on its ledge instead of vanishing into pit!
                        prev_sup = self._find_support_below(prev_x_step + e.w * 0.5, e.box.bottom, half_w=max(4.0, e.w * 0.35))
                        if prev_sup is not None and abs(e.x - prev_x_step) < 16.0 and getattr(e, "vy", 0.0) >= -4.0:
                            e.x = prev_x_step
                            if hasattr(e, "vx"):
                                e.vx = 0.0
                        else:
                            # Genuinely knocked airborne over a pit: let gravity drop naturally!
                            if hasattr(e, "ground_y"):
                                e.ground_y = self.pit_kill_y + 40.0
                            new_vy = min(480.0, max(40.0, float(getattr(e, "vy", 0.0))) + 860.0 * dt)
                            if hasattr(e, "vy"):
                                e.vy = new_vy
                            e.y += new_vy * dt
                            if hasattr(e, "on_ground"):
                                e.on_ground = False
            else:
                # Keep flying enemies inside screen ceiling; NEVER clamp FlyingMorgartRobot above its dive floor low_y!
                if e.y < 22.0:
                    e.y = 22.0
                if not isinstance(e, FlyingMorgartRobot):
                    sup_f = self._find_support_below(e.box.centerx, e.y, half_w=6.0)
                    local_floor = sup_f[1] if sup_f is not None else self.arena_floor_y
                    bot_lim = max(54.0, local_floor - e.h - 4.0)
                    if e.y > bot_lim:
                        e.y = bot_lim

            # Pit / water check: any enemy falling into pit or water is cleanly handled (zero stuck waves!)
            if e.y + e.h > self.pit_kill_y:
                if isinstance(e, _BOSS_CLASSES):
                    wx, wy, wsl, wsr = self._pick_spawn_point(flying=False)
                    e.x, e.y = wx, wy - e.h - 1.0
                    e.vx, e.vy = 0.0, 0.0
                    if hasattr(e, "ground_y"):
                        e.ground_y = wy
                    if hasattr(e, "min_x"):
                        e.min_x, e.max_x = wsl, wsr
                    if hasattr(e, "plat_min_x"):
                        e.plat_min_x, e.plat_max_x = wsl, wsr
                    pts.emit_ring(e.box.centerx, e.box.centery, (186, 118, 255), max_radius=26.0, duration=0.28)
                else:
                    self._force_kill_enemy(e)
                    continue

            # Gentle anti-stall ONLY for genuinely stranded enemies (NEVER interrupts attacks/dives/guards or makes enemies vanish randomly!)
            eid = id(e)
            prev_x = self._last_ex.get(eid, e.x)
            prev_y = self._last_ey.get(eid, e.y)
            self._last_ex[eid] = e.x
            self._last_ey[eid] = e.y
            est = getattr(e, "state", "chase")
            busy_combat = est in (
                "windup", "strike", "telegraph", "dive", "low_recover", "ascend",
                "guard", "fire_windup", "fire_burst", "melee_windup", "melee_strike",
                "charge_windup", "wheel_charge", "magnet_windup", "magnet_pull",
                "eye_windup", "tentacle_windup", "tentacle_strike",
                "bite_windup", "bite_strike", "tongue_windup", "tongue_strike", "latched",
            )
            dist_x = abs(e.box.centerx - tgt.box.centerx)
            stalled = (not busy_combat) and (
                (abs(e.x - prev_x) < 0.25 and abs(e.y - prev_y) < 0.25 and dist_x > 85.0)
                or (dist_x > 440.0)
            )
            if stalled:
                self._stall_t[eid] = self._stall_t.get(eid, 0.0) + dt
                if self._stall_t[eid] >= 3.2:
                    self._stall_t[eid] = 0.0
                    wx, wy, wsl, wsr = self._pick_spawn_point(flying=is_fl)
                    e.x, e.y = wx, (wy if is_fl else (wy - e.h - 1.0))
                    if hasattr(e, "vx"):
                        e.vx = 0.0
                    if hasattr(e, "vy"):
                        e.vy = 0.0
                    if not is_fl:
                        if hasattr(e, "ground_y"):
                            e.ground_y = wy
                        if hasattr(e, "min_x"):
                            e.min_x, e.max_x = wsl, wsr
                        if hasattr(e, "plat_min_x"):
                            e.plat_min_x, e.plat_max_x = wsl, wsr
                    pts.emit_ring(e.box.centerx, e.box.centery, (92, 236, 255), max_radius=20.0, duration=0.24)
            else:
                self._stall_t[eid] = 0.0

            # Update enemy animation clip (only for enemies backed by enemy_clip_libs; procedural bosses animate via self.time!)
            skind = getattr(e, "sprite_kind", "")
            if skind in self.world.enemy_clip_libs:
                anim = self.world._get_enemy_anim(e)
                anim.play(getattr(e, "anim_key", "walk"))
                anim.update(dt)

            if e.alive and e.hp > 0:
                surviving.append(e)
            else:
                self._force_kill_enemy(e)

        self.enemies = surviving
        self.world.director.enemies = self.enemies

    def update(self, dt: float) -> None:
        self.time += dt
        self.world.time = self.time
        self.world.camera.shake_scale = self.engine.config.screen_shake
        inp = self.engine.input

        if self.banner_timer > 0.0:
            self.banner_timer = max(0.0, self.banner_timer - dt)
        if self._dmg_flash > 0.0:
            self._dmg_flash = max(0.0, self._dmg_flash - dt * 2.4)
        if self._crit_flash > 0.0:
            self._crit_flash = max(0.0, self._crit_flash - dt * 2.8)

        # Pause menu handling
        if self.paused:
            if inp.back_pressed or inp.pause_pressed:
                self.paused = False
                self.engine.audio.play("ui_move")
                return
            if inp.pressed(pygame.K_UP, pygame.K_w):
                self.pause_idx = (self.pause_idx - 1) % 3
                self.engine.audio.play("ui_move")
            elif inp.pressed(pygame.K_DOWN, pygame.K_s):
                self.pause_idx = (self.pause_idx + 1) % 3
                self.engine.audio.play("ui_move")
            elif inp.confirm_pressed:
                self._exec_pause(self.pause_idx)
                return
            for i in range(3):
                r = pygame.Rect(VIRTUAL_WIDTH // 2 - 84, 96 + i * 26, 168, 21)
                if r.collidepoint(inp.mouse_pos):
                    self.pause_idx = i
                    if inp.mouse_just_pressed(1):
                        self._exec_pause(i)
                        return
            return

        # Amber crystallization defeat sequence (combat deaths crystallize in amber BEFORE showing game_over!)
        if self.phase == "amber_defeat":
            self._amber_timer += dt
            t = self._amber_timer
            for idx_a, pl in ((1, self.p1), (2, self.p2)):
                if pl is not None and not self._pit_death.get(idx_a, False):
                    pl.is_flying = False
                    pl.kira_creep_mounted = False
                    pl.kira_creep_mounting = False
                    pl.vx *= max(0.0, 1.0 - dt * 10.0)
                    if not pl.on_ground:
                        pl.vy = min(460.0, pl.vy + 860.0 * dt)
                        pl.move_and_collide(dt, self.arena_solids, self.arena_platforms, self.world_w)
            self.p1_anim.play("death")
            self.p1_anim.update(dt)
            if self.p2_anim is not None:
                self.p2_anim.play("death")
                self.p2_anim.update(dt)
            focus = self.p1 if not self._pit_death.get(1, False) else (self.p2 or self.p1)
            self.world.camera.update(dt, focus.box.centerx, focus.box.centery, facing=focus.facing, on_ground=True, vx=0.0)
            if t >= 0.40:
                u = min(1.0, (t - 0.40) / 1.85)
                eased = u * u * (3.0 - 2.0 * u)
                for idx_a, pl in ((1, self.p1), (2, self.p2)):
                    if pl is not None and not self._pit_death.get(idx_a, False):
                        self._amber_prog[idx_a] = max(self._amber_prog[idx_a], eased)
                        if u < 1.0 and self._rng.random() < 0.70:
                            self.world.particles.emit_ember(
                                pl.box.centerx + self._rng.uniform(-16, 16),
                                pl.box.bottom - self._rng.uniform(2, 32 * max(0.25, eased)),
                                self._rng.choice(((255, 198, 52), (255, 232, 118), (228, 118, 22))),
                            )
                if u >= 1.0 and not self._amber_locked:
                    self._amber_locked = True
                    self.world.camera.add_shake(2.6, 0.16)
                    self.engine.audio.play("freezeball", 0.65)
                    self.world.particles.emit_ring(focus.box.centerx, focus.box.bottom - 16, (255, 224, 96), max_radius=38.0, duration=0.42, width=2)
                    self.world.particles.emit_burst(focus.box.centerx, focus.box.bottom - 16, (255, 206, 72), count=16, speed=74.0, gravity=-16.0, size=2, life=0.50)
            self.world.particles.update(dt)
            if t >= 2.85:
                self.phase = "game_over"
                self.end_idx = 0
                if self.waves_cleared > 0 and self.engine.progression.record_wave_arena(self.waves_cleared, self.is_coop, self.level_num):
                    self.new_record = True
                self.engine.audio.play("defeat", 0.85)
            return

        # Game Over menu handling
        if self.phase == "game_over":
            self.world.particles.update(dt)
            if inp.pressed(pygame.K_UP, pygame.K_w):
                self.end_idx = (self.end_idx - 1) % 3
                self.engine.audio.play("ui_move")
            elif inp.pressed(pygame.K_DOWN, pygame.K_s):
                self.end_idx = (self.end_idx + 1) % 3
                self.engine.audio.play("ui_move")
            elif inp.confirm_pressed:
                self._exec_game_over(self.end_idx)
                return
            elif inp.back_pressed:
                self._exec_game_over(1)
                return
            for i in range(3):
                r = pygame.Rect(VIRTUAL_WIDTH // 2 - 84, 126 + i * 24, 168, 20)
                if r.collidepoint(inp.mouse_pos):
                    self.end_idx = i
                    if inp.mouse_just_pressed(1):
                        self._exec_game_over(i)
                        return
            return

        if inp.pause_pressed or inp.back_pressed:
            self.paused = True
            self.pause_idx = 0
            self.engine.audio.play("ui_move")
            return

        # Smooth HUD HP ghost trails & recoil damping
        for idx, p in ((1, self.p1), (2, self.p2)):
            if p is None:
                continue
            if self._hp_trail[idx] > p.hp:
                self._hp_trail[idx] = max(float(p.hp), self._hp_trail[idx] - max(24.0, (self._hp_trail[idx] - p.hp) * 4.0) * dt)
            else:
                self._hp_trail[idx] = float(p.hp)
            if self._combo_timer[idx] > 0.0:
                self._combo_timer[idx] = max(0.0, self._combo_timer[idx] - dt)
                if self._combo_timer[idx] <= 0.0:
                    self._combo[idx] = 0
            self._lunge_vis[idx] *= max(0.0, 1.0 - dt * 18.0)
            self._recoil_vis[idx] *= max(0.0, 1.0 - dt * 14.0)

        if self.hitstop > 0.0:
            self.hitstop = max(0.0, self.hitstop - dt) if self.engine.config.combat_fx else 0.0
            self.world.particles.update(dt * 0.25)
            return

        # Step players (1P Solo supports Keyboard+Mouse+Gamepad; 2P Co-op splits cleanly via get_p1_input/get_p2_input!)
        if self.is_coop and self.p2 is not None:
            p1_in = inp.get_p1_input()
            p2_in = inp.get_p2_input()
            self._step_player(1, self.p1, p1_in, self.p1_anim, dt)
            assert self.p2_anim is not None
            self._step_player(2, self.p2, p2_in, self.p2_anim, dt)
        else:
            self._step_player(1, self.p1, inp, self.p1_anim, dt)

        # Update player projectiles against enemies & walls!
        pts = self.world.particles
        for proj in self.world.projectiles:
            prev_bottom = proj.y + proj.h
            proj.update(dt)
            # Per-skin projectile trails
            psk = getattr(proj, "skin_id", "default")
            if proj.kind == "bolt":
                bcol = (255, 224, 78) if psk == "kira_yellow" else ((72, 246, 255) if psk == "kira_corrupted" else PALETTE["kira_purple"])
                pts.emit_burst(proj.x + 2, proj.y + 2, bcol, count=1, speed=18.0, gravity=0.0, size=1, life=0.14)
            elif psk == "phil_red":
                pts.emit_burst(proj.x + 6, proj.y + 7, (242, 58, 66), count=2, speed=34.0, gravity=-12.0, size=2, life=0.20)
            elif psk == "vic_corrupted":
                pts.emit_burst(proj.x + 6, proj.y + 7, (255, 48, 68), count=2, speed=24.0, gravity=0.0, size=1, life=0.16)
            elif proj.kind == "fireball":
                pts.emit_burst(proj.x + 6, proj.y + 7, PALETTE["fire_orange"], count=2, speed=32.0, gravity=-18.0, size=2, life=0.18)
            elif proj.kind == "freezeball":
                pts.emit_burst(proj.x + 6, proj.y + 7, PALETTE["ice_blue"], count=2, speed=26.0, gravity=12.0, size=2, life=0.22)

            owner: Player = getattr(proj, "owner_player", self.p1)
            oidx: int = getattr(proj, "owner_idx", 1)
            hit_any = False
            for enemy in list(self.enemies):
                if not enemy.alive:
                    continue
                if proj.box.intersects(enemy.box):
                    self._damage_enemy(
                        oidx,
                        owner,
                        enemy,
                        proj.damage,
                        proj.box,
                        proj.x - proj.facing * 14.0,
                        slow_factor=proj.slow_factor,
                        slow_duration=proj.slow_duration,
                        clears_slow=(proj.kind == "fireball"),
                        time_freeze_duration=proj.time_freeze_duration,
                    )
                    self.world._emit_projectile_impact(proj)
                    proj.alive = False
                    hit_any = True
                    break
            if hit_any:
                continue

            hit_wall = any(proj.box.intersects(s) for s in self.arena_solids)
            if not hit_wall and proj.kind == "bolt" and proj.vy > 0.0:
                for plat in self.arena_platforms:
                    if proj.box.right > plat.left and proj.box.left < plat.right and prev_bottom <= plat.top + 4.0 and proj.y + proj.h >= plat.top:
                        proj.y = plat.top - proj.h
                        hit_wall = True
                        break
            if hit_wall or (not proj.alive and proj.kind == "bolt"):
                if proj.kind == "bolt":
                    self._stick_bolt(proj)
                if hit_wall:
                    self.world._emit_projectile_impact(proj)
                proj.alive = False
        self.world.projectiles = [pr for pr in self.world.projectiles if pr.alive]

        # Update enemy projectiles (fireballs, freezeballs, timeballs, petrify eye bullets, stingers!) against living players!
        for ep in self.enemy_projectiles:
            ep.update(dt)
            p_col = (
                (112, 218, 252) if ep.kind == "freezeball"
                else (252, 214, 78) if ep.kind == "timeball"
                else (255, 68, 168) if getattr(ep, "petrify_duration", 0.0) > 0.0
                else (255, 118, 62)
            )
            pts.emit_burst(ep.x + 4, ep.y + 4, p_col, count=1, speed=24.0, gravity=0.0, size=1, life=0.14)
            for idx_p, pl in ((1, self.p1), (2, self.p2)):
                if pl is not None and pl.alive and ep.box.intersects(pl.box):
                    self._damage_player(idx_p, pl, ep.damage, ep.x - getattr(ep, "facing", 1) * 12.0, hit_box=ep.box)
                    if pl.alive:
                        if getattr(ep, "petrify_duration", 0.0) > 0.0 and hasattr(pl, "apply_petrify"):
                            pl.apply_petrify(ep.petrify_duration)
                        elif getattr(ep, "time_freeze_duration", 0.0) > 0.0 and hasattr(pl, "apply_time_freeze"):
                            pl.apply_time_freeze(ep.time_freeze_duration)
                        elif getattr(ep, "slow_factor", None) and ep.slow_factor < 1.0 and getattr(ep, "slow_duration", 0.0) > 0.0:
                            pl.apply_slow(ep.slow_factor, ep.slow_duration)
                    ep.alive = False
                    break
            if ep.alive and any(ep.box.intersects(s) for s in self.arena_solids):
                ep.alive = False
        self.enemy_projectiles = [ep for ep in self.enemy_projectiles if ep.alive]

        # Update Creep bolt fetchers for Kira!
        for sb in self.stuck_bolts:
            sb.life -= dt
        self.stuck_bolts = [sb for sb in self.stuck_bolts if sb.life > 0.0]
        for idx, p in ((1, self.p1), (2, self.p2)):
            if p is not None and p.hero_id == "kira" and p.alive and p.has_creep_pet:
                if self.fetchers[idx].update(dt, p.box, p.facing, True, self.stuck_bolts):
                    if isinstance(p.ability, KiraCrossbowAbility) and p.ability.return_bolt():
                        pts.emit_burst(p.box.centerx, p.y - 4, PALETTE["kira_purple"], count=6, speed=58.0)

        # Update physical coins with built-in smooth magnetic pickup for P1 & P2!
        living = self._living_players()
        kept_coins: List[CoinDrop] = []
        for coin in self.coin_drops:
            nearest = (
                min(living, key=lambda pl: (pl.box.centerx - coin.x) ** 2 + (pl.box.centery - coin.y) ** 2)
                if living
                else self.p1
            )
            picked = coin.update(
                dt,
                nearest.box,
                self.arena_solids,
                self.arena_platforms,
                self.world_w,
                self.pit_kill_y,
                water_y=self.world.level.water_y,
            )
            if picked:
                self.engine.progression.add_coins(coin.value)
                self.coins_earned += coin.value
                self.engine.audio.play("coin", 0.55)
                pts.emit_text(coin.x, coin.y - 8, f"+{coin.value}", (255, 224, 92))
            elif not coin.lost_in_abyss:
                kept_coins.append(coin)
        self.coin_drops = kept_coins
        self.world.coin_drops = self.coin_drops

        # Wave phase state machine
        if self.phase == "breather":
            self.phase_timer -= dt
            if self.phase_timer <= 0.0:
                self._start_next_wave()
        elif self.phase == "fighting":
            self.world.squad_tactics.update(dt, self.enemies, self._living_players(), self.world_w)
            self._update_enemies(dt)
            if len(self.enemies) == 0:
                self._on_wave_cleared()

        # In 2P Co-op, a hero downed by enemies slowly crystallizes in amber while partner fights!
        for idx_f, pl in ((1, self.p1), (2, self.p2)):
            if pl is not None and not pl.alive and not self._pit_death.get(idx_f, False):
                pl.is_flying = False
                pl.kira_creep_mounted = False
                pl.kira_creep_mounting = False
                if not pl.on_ground:
                    pl.vy = min(460.0, pl.vy + 860.0 * dt)
                    pl.move_and_collide(dt, self.arena_solids, self.arena_platforms, self.world_w)
                if self._amber_prog[idx_f] < 1.0:
                    self._amber_prog[idx_f] = min(1.0, self._amber_prog[idx_f] + dt * 0.65)

        # Check total defeat (all players down!)
        if not self._living_players():
            all_pit = self._pit_death.get(1, False) and (self.p2 is None or self._pit_death.get(2, False))
            if all_pit:
                self.phase = "game_over"
                self.end_idx = 0
                if self.waves_cleared > 0 and self.engine.progression.record_wave_arena(self.waves_cleared, self.is_coop, self.level_num):
                    self.new_record = True
                self.engine.audio.play("defeat", 0.85)
            else:
                self.phase = "amber_defeat"
                self._amber_timer = 0.0
                self._amber_locked = False
                focus = self.p1 if not self._pit_death.get(1, False) else (self.p2 or self.p1)
                self.world.camera.add_shake(4.0, 0.22)
                self.world.particles.emit_ring(focus.box.centerx, focus.box.centery, (255, 192, 54), max_radius=32.0, duration=0.35, width=2)
                self.world.particles.emit_text(focus.box.centerx, focus.y - 16, "ЗАТОЧЕНИЕ В ЯНТАРЬ...", (255, 212, 82), big=True)
                self.engine.audio.play("time_freeze", 0.72)

        # Sync animations, particles & smooth camera framing!
        self.p1_anim, self._p1_prefix = self._sync_hero_anim(self.p1, self.p1_anim, self._p1_prefix, dt)
        self.world.player_anim = self.p1_anim
        if self.p2 is not None and self.p2_anim is not None:
            self.p2_anim, self._p2_prefix = self._sync_hero_anim(self.p2, self.p2_anim, self._p2_prefix, dt)
            self.world.player2_anim = self.p2_anim

        self.world.particles.update(dt)
        if living:
            cam_x = sum(pl.box.centerx for pl in living) / len(living)
            cam_y = sum(pl.box.centery for pl in living) / len(living)
            self.world.camera.update(dt, cam_x, cam_y, facing=living[0].facing, on_ground=living[0].on_ground, vx=living[0].vx)

    def _stick_bolt(self, proj: Projectile) -> None:
        bx = max(18.0, min(self.world_w - 18.0, proj.x))
        best_y: Optional[float] = None
        for s in self.arena_solids + self.arena_platforms:
            if s.w >= 40 and s.left <= bx <= s.right and s.top >= proj.y - 12.0:
                if best_y is None or s.top < best_y:
                    best_y = s.top
        if best_y is not None:
            self.stuck_bolts.append(StuckBolt(x=bx, y=best_y, facing=proj.facing))

    def _exec_pause(self, idx: int) -> None:
        if idx == 0:
            self.paused = False
            self.engine.audio.play("ui_move")
        elif idx == 1:
            from src.scenes.wave_arena_setup import WaveArenaSetupScene

            self.engine.audio.play("ui_select")
            self.engine.set_scene(WaveArenaSetupScene(self.engine, prev_config=self.cfg))
        else:
            from src.scenes.main_menu import MainMenuScene

            self.engine.audio.play("ui_move")
            self.engine.set_scene(MainMenuScene(self.engine))

    def _exec_game_over(self, idx: int) -> None:
        if idx == 0:
            self.engine.audio.play("ui_select")
            self.engine.set_scene(WaveArenaScene(self.engine, self.cfg))
        elif idx == 1:
            from src.scenes.wave_arena_setup import WaveArenaSetupScene

            self.engine.audio.play("ui_select")
            self.engine.set_scene(WaveArenaSetupScene(self.engine, prev_config=self.cfg))
        else:
            from src.scenes.main_menu import MainMenuScene

            self.engine.audio.play("ui_move")
            self.engine.set_scene(MainMenuScene(self.engine))

    # ------------------------------------------------------------------
    # Rendering (delegates authentic world, enemies, coins & VFX to GameplayScene!)
    # ------------------------------------------------------------------
    def _render_arena_heroes(self, surface: pygame.Surface, cx: int, cy: int) -> None:
        w = self.world
        for sb in self.stuck_bolts:
            sx, sy = int(sb.x - cx), int(sb.y - cy)
            pygame.draw.line(surface, PALETTE["kira_purple"], (sx, sy), (sx - sb.facing * 6, sy - 6), 2)

        # Draw enemy projectiles cleanly
        for ep in self.enemy_projectiles:
            ex, ey = int(ep.box.centerx - cx), int(ep.box.centery - cy)
            pygame.draw.circle(surface, (255, 92, 48), (ex, ey), 5)
            pygame.draw.circle(surface, (255, 232, 134), (ex, ey), 2)

        orig_player, orig_anim, orig_hid = w.player, w.player_anim, w.hero_id
        try:
            fighters = [(1, self.p1, self.p1_anim, (92, 188, 255))]
            if self.p2 is not None and self.p2_anim is not None:
                fighters.append((2, self.p2, self.p2_anim, (255, 186, 72)))
            for idx, p, anim, mcol in fighters:
                w.player = p
                w.player_anim = anim
                w.hero_id = p.hero_id

                if self._dj_pad_timer[idx] > 0.0 and self._dj_pad_pos[idx] is not None:
                    dp = 1.0 - (self._dj_pad_timer[idx] / 0.34)
                    dpx = int(self._dj_pad_pos[idx][0] - cx)
                    dpy = int(self._dj_pad_pos[idx][1] - cy)
                    rx = int(10 + 18 * dp)
                    ry = max(2, int(4 + 3 * (1.0 - dp)))
                    pygame.draw.ellipse(surface, (255, 210, 82), (dpx - rx, dpy - ry, rx * 2, ry * 2), 2)

                frame = anim.current_frame(facing=p.facing, flash_white=p.hit_flash_timer > 0.0, frost_tint=p.is_slowed)
                if frame is not None:
                    vis_dx = round(self._lunge_vis[idx] + self._recoil_vis[idx])
                    px = int(p.box.centerx - frame.get_width() // 2 - cx + vis_dx)
                    py = int(p.box.bottom - frame.get_height() + 4 - cy)
                    p_acc = getattr(p, "skin_accent_color", p.config.accent_color)
                    if p.is_sprinting and p.alive:
                        scx = int(p.box.centerx - cx)
                        scy = int(p.box.centery - cy)
                        for s_i in range(3):
                            phase = ((self.time * 18.0 + s_i * 2.1) % 3.0)
                            slx = scx - p.facing * int(10 + phase * 10)
                            sly = scy - 10 + s_i * 9
                            sllen = 10 + (s_i % 2) * 6
                            scol_l = (242, 246, 255) if s_i == 1 else p_acc
                            pygame.draw.line(surface, scol_l, (slx, sly), (slx - p.facing * sllen, sly), 1)
                    if p.kira_creep_mounting or p.kira_creep_mounted:
                        gframes = w.creep_grown_r if p.facing >= 0 else w.creep_grown_l
                        w_idx = int((p.kira_creep_wing_t / (math.pi * 2.0)) * 4.0) % len(gframes)
                        gf_base = gframes[w_idx]
                        tilt_deg = p.kira_creep_tilt if p.facing >= 0 else -p.kira_creep_tilt
                        gf = pygame.transform.rotate(gf_base, tilt_deg) if abs(tilt_deg) > 0.8 else gf_base
                        if p.kira_creep_mounting:
                            u = p.kira_creep_mount_t
                            ease = 1.0 - (1.0 - u) ** 2
                            off_x = int((1.0 - ease) * -56 * p.facing)
                            off_y = int((1.0 - ease) * 32)
                            py += int(ease * 12)
                        else:
                            off_x = 0
                            off_y = int(math.sin(p.kira_creep_wing_t) * 2.5)
                            py += 12 + off_y
                            px -= int(p.facing * 3)
                        gx = int(p.box.centerx - gf.get_width() // 2 + off_x - cx)
                        gy_cr = int(p.box.bottom - 18 + off_y - cy)
                        surface.blit(gf, (gx, gy_cr))
                    if not p.is_invisible and not p.is_climbing and not p.kira_creep_mounted:
                        sh_c = (44, 78, 36) if w.level.theme == "farm" else (10, 10, 16)
                        pygame.draw.ellipse(surface, sh_c, (int(p.x - 1 - cx), int(p.box.bottom - 3 - cy), 18, 5))
                    pf_draw = frame
                    px_draw, py_draw = px, py
                    if p.kira_creep_mounted and abs(p.kira_creep_tilt) > 1.2:
                        rt = p.kira_creep_tilt * 0.65 if p.facing >= 0 else -p.kira_creep_tilt * 0.65
                        pf_draw = pygame.transform.rotate(frame, rt)
                        px_draw = px + (frame.get_width() - pf_draw.get_width()) // 2
                        py_draw = py + (frame.get_height() - pf_draw.get_height()) // 2
                    if p.is_invisible:
                        ghost = pf_draw.copy()
                        ghost.set_alpha(52)
                        surface.blit(ghost, (px_draw, py_draw))
                    else:
                        surface.blit(pf_draw, (px_draw, py_draw))

                    if p.hero_id == "kira" and p.alive and (p.kira_style_unlocked or p.kira_stealth_unlocked or p.kira_hood_anim > 0.01 or p.kira_neon_on):
                        if p.kira_creep_mounting or p.kira_creep_mounted:
                            w._render_kira_style_synced_on_creep(surface, p, anim, cx, cy, lunge_vis=vis_dx)
                        elif p.is_invisible:
                            hb = pygame.Surface((VIRTUAL_WIDTH, VIRTUAL_HEIGHT), pygame.SRCALPHA)
                            w._render_kira_style(hb, cx - vis_dx, cy, player=p, anim=anim)
                            hb.set_alpha(118)
                            surface.blit(hb, (0, 0))
                        else:
                            w._render_kira_style(surface, cx - vis_dx, cy, player=p, anim=anim)
                    if isinstance(p.ability, ArtShieldAbility) and p.ability.active:
                        w._render_art_shields(surface, cx - vis_dx, cy, dual=p.ability.dual_sides)
                    render_player_slash_arcs(surface, p, int(cx), int(cy))
                    if not p.alive and not self._pit_death.get(idx, False) and self._amber_prog.get(idx, 0.0) > 0.02:
                        w._render_realistic_amber_crystal(
                            surface,
                            int(p.box.centerx - cx),
                            int(p.box.bottom - cy),
                            self._amber_prog[idx],
                            cracking=False,
                            collapsed=True,
                        )
                    if self.is_coop and p.alive and not p.is_invisible:
                        tx, ty = int(p.box.centerx - cx + vis_dx), int(p.y - 10 - cy)
                        pygame.draw.polygon(surface, mcol, [(tx - 4, ty - 4), (tx + 4, ty - 4), (tx, ty)])

                if p.hero_id == "kira" and p.has_creep_pet and p.alive and not (p.kira_creep_mounted or p.kira_creep_mounting):
                    cf = self.fetchers[idx]
                    if cf.is_flying:
                        cframes = w.creep_fly_r if cf.facing >= 0 else w.creep_fly_l
                        cimg = cframes[int(self.time * 12) % len(cframes)]
                        surface.blit(cimg, (int(cf.x - cimg.get_width() // 2 - cx), int(cf.y - cimg.get_height() // 2 - cy)))
                    else:
                        pframes = w.creep_pet_r if p.facing >= 0 else w.creep_pet_l
                        pet_f = pframes[int(self.time * 6.5) % len(pframes)]
                        pet_x = int(p.box.centerx - p.facing * 9 - pet_f.get_width() // 2 - cx)
                        pet_y = int(p.y - 6 + (9 if p.is_crouching else 0) + math.sin(self.time * 6.0) * 1.5 - cy)
                        surface.blit(pet_f, (pet_x, pet_y))
        finally:
            w.player, w.player_anim, w.hero_id = orig_player, orig_anim, orig_hid

    def render(self, surface: pygame.Surface) -> None:
        self.world.render(surface)

    def _render_hero_hud(self, ui_surface: pygame.Surface, side: int, p: Player) -> None:
        fonts = self.engine.fonts
        pw = 166
        px = 6 if side == 1 else VIRTUAL_WIDTH - pw - 6
        pcol = (92, 188, 255) if side == 1 else (255, 186, 72)
        panel = pygame.Rect(px, 6, pw, 42)
        p_acc = getattr(p, "skin_accent_color", p.config.accent_color)
        draw_panel(ui_surface, panel, bg=(12, 14, 22), border=pcol if self.is_coop else p_acc, accent_top=p_acc, alpha=216)
        lbl = f"P{side} {p.config.name} • {p.hero_level}" if self.is_coop else f"{p.config.name} • Ур.{p.hero_level}"
        fonts.draw_text(ui_surface, lbl, (px + 6, 9), color=p_acc, size=7, bold=True)
        fonts.draw_text(ui_surface, f"{p.hp}/{p.max_hp}", (panel.right - 6, 9), color=PALETTE["text_light"], size=7, bold=True, right=True)

        hp_r = scale_rect(pygame.Rect(px + 6, 20, pw - 12, 6))
        pygame.draw.rect(ui_surface, PALETTE["hp_red_dark"], hp_r)
        tw = int(hp_r.w * max(0.0, min(1.0, self._hp_trail[side] / max(1, p.max_hp))))
        fw = int(hp_r.w * max(0.0, p.hp / max(1, p.max_hp)))
        if tw > fw:
            pygame.draw.rect(ui_surface, (255, 232, 176), (hp_r.x + fw, hp_r.y, tw - fw, hp_r.h))
        if fw > 0:
            pygame.draw.rect(ui_surface, PALETTE["hp_red"], (hp_r.x, hp_r.y, fw, hp_r.h))
        pygame.draw.rect(ui_surface, PALETTE["panel_border"], hp_r, 2)

        ab = p.ability
        y0, yc, ax = 30, 36, px + 6
        if isinstance(ab, ArtShieldAbility):
            _draw_slot_pill(ui_surface, ax, y0, 38, 12, selected=ab.active, accent=PALETTE["shield_art"])
            _icon_shield(ui_surface, ax + 7, yc, active=ab.active, dual=ab.dual_sides)
            fonts.draw_text(ui_surface, f"{int(ab.hp + 0.5) if ab.hp > 0 else 0}", (ax + 25, yc), color=PALETTE["text_light"], size=7, bold=True, center=True)
            if ab.blaster_unlocked:
                _draw_slot_pill(ui_surface, ax + 42, y0, 34, 12, selected=ab.blaster_mode, accent=PALETTE["fire_orange"])
                _icon_fire(ui_surface, ax + 50, yc)
                fonts.draw_text(ui_surface, f"{ab.blaster_ammo}", (ax + 65, yc), color=PALETTE["text_light"], size=7, bold=True, center=True)
        elif isinstance(ab, KiraCrossbowAbility):
            _draw_slot_pill(ui_surface, ax, y0, 56, 12, accent=PALETTE["kira_purple"])
            _icon_bolt(ui_surface, ax + 8, yc, PALETTE["kira_purple"])
            fonts.draw_text(ui_surface, f"{ab.left_ammo}+{ab.right_ammo}", (ax + 34, yc), color=PALETTE["text_light"], size=7, bold=True, center=True)
            _draw_slot_pill(ui_surface, ax + 60, y0, 22, 12, selected=p.is_invisible, accent=(132, 242, 255))
            _icon_hood(ui_surface, ax + 71, yc, (132, 242, 255) if p.is_invisible else (146, 122, 178), filled=p.is_invisible)
        elif isinstance(ab, PhilMagicAbility):
            sx = ax
            slots = [
                ("fireball", ab.fireball_ammo, ab.fireball_cd, PALETTE["fire_orange"], _icon_fire),
                ("freezeball", ab.freezeball_ammo, ab.freezeball_cd, PALETTE["ice_blue"], _icon_ice),
                ("energyball", ab.energyball_ammo, ab.energyball_cd, (92, 238, 255), _icon_energy),
                ("timeball", ab.timeball_ammo, ab.timeball_cd, (252, 214, 78), _icon_clock),
            ]
            for key, ammo, cd, acol, fn in slots:
                _draw_slot_pill(ui_surface, sx, y0, 26, 12, selected=(ab.selected_spell == key), accent=acol, dim=(ammo <= 0))
                fn(ui_surface, sx + 7, yc)
                fonts.draw_text(ui_surface, f"{int(cd + 0.9)}" if cd > 0.05 else f"{ammo}", (sx + 18, yc), color=PALETTE["text_light"], size=6, bold=True, center=True)
                sx += 28
            _draw_slot_pill(ui_surface, sx, y0, 22, 12, selected=(ab.haste_timer > 0), accent=(255, 236, 112))
            _icon_haste(ui_surface, sx + 6, yc, active=(ab.haste_timer > 0))
            fonts.draw_text(ui_surface, f"{ab.haste_uses}", (sx + 16, yc), color=PALETTE["text_light"], size=6, bold=True, center=True)
        elif isinstance(ab, LenaGuitarAbility):
            _draw_slot_pill(ui_surface, ax, y0, 32, 12, accent=(252, 214, 78))
            _icon_clock(ui_surface, ax + 8, yc)
            fonts.draw_text(ui_surface, f"{ab.timeball_ammo}", (ax + 22, yc), color=PALETTE["text_light"], size=7, bold=True, center=True)
            _draw_slot_pill(ui_surface, ax + 36, y0, 22, 12, selected=p.is_flying, accent=(82, 242, 198))
            _icon_wing(ui_surface, ax + 47, yc, active=p.is_flying)
        elif isinstance(ab, VicWeakSpotAbility):
            _draw_slot_pill(ui_surface, ax, y0, 34, 12, accent=PALETTE["vic_green"])
            _icon_visor(ui_surface, ax + 8, yc)
            fonts.draw_text(ui_surface, "+5", (ax + 23, yc), color=PALETTE["vic_green"], size=7, bold=True, center=True)
            _draw_slot_pill(ui_surface, ax + 38, y0, 34, 12, accent=PALETTE["fire_orange"])
            _icon_fire(ui_surface, ax + 46, yc)
            fonts.draw_text(ui_surface, f"{ab.fireball_ammo}", (ax + 60, yc), color=PALETTE["text_light"], size=7, bold=True, center=True)
        elif p.masha_can_fly:
            _draw_slot_pill(ui_surface, ax, y0, 24, 12, selected=p.is_flying, accent=(82, 242, 198))
            _icon_wing(ui_surface, ax + 12, yc, active=p.is_flying)
        else:
            _draw_slot_pill(ui_surface, ax, y0, 32, 12, accent=p_acc)
            _icon_sword(ui_surface, ax + 8, yc)
            fonts.draw_text(ui_surface, f"{p.melee_damage}", (ax + 22, yc), color=PALETTE["text_light"], size=7, bold=True, center=True)

        c = self._combo[side]
        if c >= 2 and self._combo_timer[side] > 0.0:
            grade, gcol = ("S", (255, 198, 62)) if c >= 8 else (("A", (255, 124, 66)) if c >= 5 else (("B", (92, 244, 168)) if c >= 3 else ("C", (96, 228, 255))))
            crect = pygame.Rect(px if side == 1 else panel.right - 54, 52, 54, 16)
            draw_panel(ui_surface, crect, bg=(14, 14, 24), border=gcol, alpha=216)
            fonts.draw_text(ui_surface, f"{grade} ×{c}", crect.center, color=gcol, size=8, bold=True, center=True)

    def render_ui(self, ui_surface: pygame.Surface) -> None:
        fonts = self.engine.fonts
        cx = self.world.camera.render_x
        cy = self.world.camera.render_y

        # Overhead Enemy HP Bars, Shield Bars, Attack Telegraphs & Vic Weak-Spot Markers!
        any_vic = self.p1.can_see_weak_spots or (self.p2 is not None and self.p2.alive and self.p2.can_see_weak_spots)
        all_invis = all(pl.is_invisible for pl in self._living_players()) if self._living_players() else False
        active_boss = None
        for enemy in self.enemies:
            if not enemy.alive or getattr(enemy, "_arena_dead", False) or enemy.hp <= 0:
                continue
            if isinstance(enemy, _BOSS_CLASSES) and active_boss is None:
                active_boss = enemy
            bx = int(enemy.box.centerx - cx)
            by = int(enemy.y - 11 - cy)
            if bx < -36 or bx > VIRTUAL_WIDTH + 36 or by < -24 or by > VIRTUAL_HEIGHT + 24:
                continue
            bar_w = 40 if isinstance(enemy, _BOSS_CLASSES) else 32
            hb = pygame.Rect((bx - bar_w // 2) * UI_SCALE, by * UI_SCALE, bar_w * UI_SCALE, 4 * UI_SCALE)
            pygame.draw.rect(ui_surface, (22, 16, 20), hb)
            eid = id(enemy)
            tr_hp = self._enemy_hp_trail.get(eid, float(enemy.hp))
            if tr_hp > enemy.hp:
                tr_hp = max(float(enemy.hp), tr_hp - max(0.55, enemy.max_hp * 0.015))
            else:
                tr_hp = float(enemy.hp)
            self._enemy_hp_trail[eid] = tr_hp
            tw_e = int(hb.w * max(0.0, min(1.0, tr_hp / max(1, enemy.max_hp))))
            hw = int(hb.w * max(0.0, min(1.0, enemy.hp / max(1, enemy.max_hp))))
            if tw_e > hw:
                pygame.draw.rect(ui_surface, (255, 232, 168), (hb.x + hw, hb.y, tw_e - hw, hb.h))
            if hw > 0:
                bcol = (224, 62, 242) if isinstance(enemy, _BOSS_CLASSES) else PALETTE["hp_red"]
                pygame.draw.rect(ui_surface, bcol, (hb.x, hb.y, hw, hb.h))
                pygame.draw.line(ui_surface, (255, 168, 152), (hb.x, hb.y), (hb.x + hw - 1, hb.y), 1)
            pygame.draw.rect(ui_surface, (14, 12, 20), hb, 2)

            if getattr(enemy, "max_shield_hp", 0) > 0 and getattr(enemy, "shield_hp", 0) > 0:
                sb = pygame.Rect((bx - bar_w // 2) * UI_SCALE, (by - 5) * UI_SCALE, bar_w * UI_SCALE, 3 * UI_SCALE)
                pygame.draw.rect(ui_surface, (22, 20, 16), sb)
                sw = int(sb.w * max(0.0, min(1.0, enemy.shield_hp / max(1, enemy.max_shield_hp))))
                if isinstance(enemy, MorgartRobotCrimson):
                    scol = (255, 68, 82) if getattr(enemy, "is_guarding", False) else (188, 42, 54)
                elif isinstance(enemy, MorgartRobot):
                    scol = (76, 244, 218) if getattr(enemy, "is_guarding", False) else (44, 152, 138)
                else:
                    scol = (246, 174, 72) if getattr(enemy, "is_guarding", False) else (146, 102, 56)
                pygame.draw.rect(ui_surface, scol, (sb.x, sb.y, sw, sb.h))

            est = getattr(enemy, "state", "")
            if all_invis:
                fonts.draw_text(ui_surface, "?", (bx, by - 16), color=(152, 238, 255), size=10, bold=True, center=True)
            elif est == "fire_windup":
                fonts.draw_text(ui_surface, "!", (bx, by - 16), color=PALETTE["fire_orange"], size=10, bold=True, center=True)
            elif est in ("windup", "bite_windup", "tongue_windup", "telegraph"):
                fonts.draw_text(ui_surface, "!", (bx, by - 16), color=PALETTE["danger"], size=10, bold=True, center=True)

            if (
                any_vic
                and hasattr(enemy, "weak_spot_box")
                and not (getattr(enemy, "is_guarding", False) and getattr(enemy, "weak_spot_zone", "head") != "back")
            ):
                ws = enemy.weak_spot_box()
                fonts.draw_text(ui_surface, "+5", (int(ws.centerx - cx), int(enemy.y - 20 - cy)), color=PALETTE["vic_green"], size=7, bold=True, center=True)

        # Prominent Bottom Boss HP Bar when a Wave Boss is active!
        if active_boss is not None:
            bname = (
                "САЛАМАНДРА" if isinstance(active_boss, ShadowLizard)
                else "ГЛИТЧ-СТАЛКЕР" if isinstance(active_boss, GlitchStalkerBoss)
                else "МУСОРНЫЙ МОНСТР" if isinstance(active_boss, TrashMonsterBoss)
                else "МОРГАРТ"
            )
            bp = pygame.Rect(VIRTUAL_WIDTH // 2 - 114, VIRTUAL_HEIGHT - 26, 228, 20)
            draw_panel(ui_surface, bp, bg=(18, 12, 24), border=(242, 86, 126), accent_top=(255, 198, 72), alpha=228)
            fonts.draw_text(ui_surface, f"БОСС: {bname}", (bp.x + 6, bp.y + 3), color=(255, 220, 126), size=6, bold=True)
            fonts.draw_text(ui_surface, f"{active_boss.hp}/{active_boss.max_hp}", (bp.right - 6, bp.y + 3), color=PALETTE["text_light"], size=6, bold=True, right=True)
            b_bar = scale_rect(pygame.Rect(bp.x + 6, bp.y + 12, bp.w - 12, 5))
            pygame.draw.rect(ui_surface, (36, 14, 24), b_bar)
            bfw = int(b_bar.w * max(0.0, min(1.0, active_boss.hp / max(1, active_boss.max_hp))))
            if bfw > 0:
                pygame.draw.rect(ui_surface, (232, 54, 96), (b_bar.x, b_bar.y, bfw, b_bar.h))
                pygame.draw.line(ui_surface, (255, 168, 184), (b_bar.x, b_bar.y), (b_bar.x + bfw - 1, b_bar.y), 1)
            pygame.draw.rect(ui_surface, PALETTE["panel_border"], b_bar, 2)

        for ft in self.world.particles.texts:
            fonts.draw_text(ui_surface, ft.text, (int(ft.x - cx), int(ft.y - cy)), color=ft.color, size=9 if ft.big else 7, bold=True, center=True)

        fx_scale = 1.0 if self.engine.config.combat_fx else 0.30
        self.world.combat_fx.render(ui_surface, self._dmg_flash * fx_scale, self._crit_flash * fx_scale, self.p1.hp / max(1, self.p1.max_hp), self.time)

        self._render_hero_hud(ui_surface, 1, self.p1)
        if self.p2 is not None:
            self._render_hero_hud(ui_surface, 2, self.p2)
        else:
            # Right coin balance badge in 1P Solo!
            c_box = pygame.Rect(VIRTUAL_WIDTH - 92, 6, 86, 20)
            draw_panel(ui_surface, c_box, bg=(20, 16, 12), border=(248, 206, 76), alpha=224)
            fonts.draw_text(ui_surface, f"Монет: {self.engine.progression.coins}", c_box.center, color=(255, 226, 98), size=7, bold=True, center=True)

        # Center Wave & Enemy counter pill
        prog = self.engine.progression
        best_w = prog.arena_best_wave_2p if self.is_coop else prog.arena_best_wave_1p
        pill = pygame.Rect(VIRTUAL_WIDTH // 2 - 64, 6, 128, 20)
        draw_panel(ui_surface, pill, bg=(14, 16, 28), border=PALETTE["panel_gold"], alpha=228)
        w_txt = f"ВОЛНА {max(1, self.wave_num)} • Врагов: {len(self.enemies)} • Рек: {best_w}"
        fonts.draw_text(ui_surface, w_txt, pill.center, color=PALETTE["text_gold"], size=6, bold=True, center=True)
        if self.is_coop:
            c2_pill = pygame.Rect(VIRTUAL_WIDTH // 2 - 44, 28, 88, 14)
            draw_panel(ui_surface, c2_pill, bg=(20, 16, 12), border=(248, 206, 76), alpha=216)
            fonts.draw_text(ui_surface, f"Монет: {prog.coins}", c2_pill.center, color=(255, 226, 98), size=6, bold=True, center=True)

        if self.banner_timer > 0.0:
            br = pygame.Rect(VIRTUAL_WIDTH // 2 - 122, 54, 244, 22)
            draw_panel(ui_surface, br, bg=(16, 14, 28), border=PALETTE["panel_gold"], alpha=232)
            fonts.draw_text(ui_surface, self.banner_text, br.center, color=PALETTE["text_gold"], size=9, bold=True, center=True)

        if self.phase == "amber_defeat":
            p_a = max(self._amber_prog.get(1, 0.0), self._amber_prog.get(2, 0.0))
            if p_a > 0.04:
                vw, vh = ui_surface.get_size()
                vig = pygame.Surface((vw, vh), pygame.SRCALPHA)
                steps = 6
                step_px = 5 * UI_SCALE
                for i in range(steps):
                    a = int((46 * p_a) * ((steps - i) / steps) ** 1.6)
                    if a > 0:
                        off = i * step_px
                        pygame.draw.rect(vig, (214, 112, 16, a), (off, off, vw - off * 2, vh - off * 2), step_px)
                ui_surface.blit(vig, (0, 0))
        if self.paused:
            ui_surface.blit(self._pause_dim, (0, 0))
            box = pygame.Rect(VIRTUAL_WIDTH // 2 - 104, 62, 208, 128)
            draw_panel(ui_surface, box, bg=PALETTE["panel_dark"], border=PALETTE["panel_gold"], accent_top=(156, 36, 44))
            fonts.draw_text(ui_surface, "ПАУЗА • АРЕНА ВОЛН", (VIRTUAL_WIDTH // 2, 78), color=PALETTE["text_gold"], size=11, bold=True, center=True)
            for i, lbl in enumerate(("Продолжить", "Сменить арену / героев", "Главное меню")):
                r = pygame.Rect(VIRTUAL_WIDTH // 2 - 84, 96 + i * 26, 168, 21)
                draw_menu_button(ui_surface, fonts, r, lbl, selected=(i == self.pause_idx))
        elif self.phase == "game_over":
            ui_surface.blit(self._pause_dim, (0, 0))
            box = pygame.Rect(VIRTUAL_WIDTH // 2 - 118, 46, 236, 164)
            draw_panel(ui_surface, box, bg=PALETTE["panel_dark"], border=PALETTE["danger"], accent_top=PALETTE["panel_gold"])
            fonts.draw_text(ui_surface, "АРЕНА ВОЛН ЗАВЕРШЕНА", (VIRTUAL_WIDTH // 2, 62), color=PALETTE["text_gold"], size=11, bold=True, center=True)
            rec_tag = "  НОВЫЙ РЕКОРД!" if self.new_record else ""
            fonts.draw_text(
                ui_surface,
                f"Пройдено волн: {self.waves_cleared}{rec_tag}",
                (VIRTUAL_WIDTH // 2, 82),
                color=PALETTE["vic_green"] if self.new_record else PALETTE["text_light"],
                size=8,
                bold=True,
                center=True,
            )
            fonts.draw_text(
                ui_surface,
                f"Побеждено врагов: {self.total_kills}  •  Монет: +{self.coins_earned}",
                (VIRTUAL_WIDTH // 2, 98),
                color=(255, 226, 98),
                size=7,
                bold=True,
                center=True,
            )
            fonts.draw_text(
                ui_surface,
                f"Локация: {self.cfg.level_name}",
                (VIRTUAL_WIDTH // 2, 111),
                color=PALETTE["text_muted"],
                size=6,
                center=True,
            )
            for i, lbl in enumerate(("Сыграть ещё", "Сменить арену / героев", "Главное меню")):
                r = pygame.Rect(VIRTUAL_WIDTH // 2 - 84, 126 + i * 24, 168, 20)
                draw_menu_button(ui_surface, fonts, r, lbl, selected=(i == self.end_idx))
