"""1v1 Local PvP Arena Scene — fights directly inside REAL existing Heroes of Envel levels (1..20)!

Reuses GameplayScene's authentic world rendering, terrain, parallax, Art's sculpted tower shields,
Kira's animated hood & neon style, Art's double-jump disc, sprint dust/afterimages, and full
Combat Visuals 2.0 (3-phase crescent slashes, directional hit sparks, impact stars, anime kill cuts,
ghost HP trails, combo badges, directional camera kick, and screen-edge flashes)!
"""

from __future__ import annotations

import math
from typing import Dict, List, Optional, Tuple

import pygame

from src.core.animation import AnimationClip, AnimationController
from src.core.input_manager import PlayerInput
from src.core.settings import PALETTE, SPRITES_DIR, UI_SCALE, VIRTUAL_HEIGHT, VIRTUAL_WIDTH
from src.data.skins import get_skin
from src.entities.abilities import (
    ArtShieldAbility,
    KiraCrossbowAbility,
    LenaGuitarAbility,
    PhilMagicAbility,
    VicWeakSpotAbility,
)
from src.entities.actor import Box
from src.entities.forest_enemies import CreepBoltFetcher, StuckBolt
from src.entities.player import Player
from src.entities.projectile import Projectile
from src.scenes.base import Scene
from src.scenes.gameplay import GameplayScene
from src.scenes.pvp_setup import PvPMatchConfig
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
from src.world.director import (
    EdgeOfMapDirector,
    FuelMineDirector,
    HiddenVillageDirector,
    LevelEditorDirector,
    MothershipDirector,
)


class PvPArenaScene(Scene):
    """Authentic 1v1 PvP battle running inside any real existing level of Heroes of Envel."""

    def __init__(self, engine, config: PvPMatchConfig) -> None:
        super().__init__(engine)
        self.config = config
        self.level_num = config.level_num
        self.rounds_to_win = config.rounds_to_win
        self.p1_wins = 0
        self.p2_wins = 0
        self.round_num = 1

        # Build the REAL existing GameplayScene world in peaceful mode (zero NPC enemies, 100% real art & terrain!)
        self.world = GameplayScene(engine, hero_id=config.p1.hero_id, level_num=self.level_num, difficulty="peaceful")
        self.world._pvp_actors_cb = self._render_pvp_fighters
        self._prepare_real_level_zone()

        self.time = 0.0
        self.hitstop = 0.0
        self.phase = "countdown"
        self.phase_timer = 1.45
        self.round_winner = 0
        self.match_winner = 0
        self.paused = False
        self.pause_idx = 0
        self.end_idx = 0

        self.stuck_bolts: List[StuckBolt] = []
        self.fetchers: Dict[int, CreepBoltFetcher] = {1: CreepBoltFetcher(), 2: CreepBoltFetcher()}
        self._swing_phase: Dict[int, int] = {1: 0, 2: 0}
        self._swing_reset: Dict[int, float] = {1: 0.0, 2: 0.0}
        self._lunge_vis: Dict[int, float] = {1: 0.0, 2: 0.0}
        self._recoil_vis: Dict[int, float] = {1: 0.0, 2: 0.0}
        self._hp_trail: Dict[int, float] = {1: 100.0, 2: 100.0}
        self._combo: Dict[int, int] = {1: 0, 2: 0}
        self._combo_timer: Dict[int, float] = {1: 0.0, 2: 0.0}
        self._sprint_dust_t: Dict[int, float] = {1: 0.0, 2: 0.0}
        self._sprint_ghost_t: Dict[int, float] = {1: 0.0, 2: 0.0}
        self._dj_pad_timer: Dict[int, float] = {1: 0.0, 2: 0.0}
        self._dj_pad_pos: Dict[int, Optional[Tuple[float, float]]] = {1: None, 2: None}
        self._crit_flash = 0.0
        self._dmg_flash = 0.0
        self._pause_dim = self.world._pause_dim

        self._anim_cache: Dict[str, Dict[str, AnimationClip]] = {}
        self.p1: Player
        self.p2: Player
        self.p1_anim: AnimationController
        self.p2_anim: AnimationController
        self._p1_prefix = ""
        self._p2_prefix = ""
        self._start_round()

    def _prepare_real_level_zone(self) -> None:
        """Puts multi-zone story levels directly into their most iconic playable combat zone (no cutscenes/NPCs)."""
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

    def _compute_safe_spawns(self) -> tuple[Tuple[float, float], Tuple[float, float]]:
        """Finds a wide, safe facing pair of spawn positions on the real level's floor/platform!"""
        solids, platforms, _, ww = self._active_world_geometry()
        lvl = self.world.level
        # Pick the widest walkable floor/platform near the center of the level
        candidates = [s for s in solids if s.w >= 140 and s.top >= 80 and s.top <= lvl.height - 8]
        if not candidates:
            candidates = [p for p in platforms if p.w >= 80]
        if candidates:
            # Prefer a wide floor close to spawn_x or center
            anchor = min(ww * 0.42, max(180.0, float(lvl.spawn_x) + 120.0))
            best = max(candidates, key=lambda b: (min(b.w, 600.0) - abs(b.centerx - anchor) * 0.25))
            mid = max(best.left + 86.0, min(best.right - 86.0, anchor if best.left <= anchor <= best.right else best.centerx))
            span = min(76.0, max(36.0, (best.w - 40.0) * 0.35))
            x1 = max(best.left + 12.0, mid - span)
            x2 = min(best.right - 28.0, mid + span)
            sy = float(best.top - 30.0)
            return (x1, sy), (x2, sy)
        sy = float(lvl.ground_y - 30.0)
        return (120.0, sy), (280.0, sy)

    def _load_hero_lib(self, prefix: str) -> Dict[str, AnimationClip]:
        if prefix in self._anim_cache:
            return self._anim_cache[prefix]
        base_id = prefix.split("_", 1)[0]
        skin_id = self.engine.progression.get_equipped_skin(base_id)
        clips = self.engine.sprites.load_hero_clips(prefix, skin_id=skin_id)
        self._anim_cache[prefix] = clips
        return clips

    def _start_round(self) -> None:
        (x1, y1), (x2, y2) = self._compute_safe_spawns()
        self.p1 = self.config.p1.build_player(x1, y1, facing=1)
        self.p2 = self.config.p2.build_player(x2, y2, facing=-1)
        setattr(self.p1, "skin_accent_color", get_skin(self.p1.hero_id, self.engine.progression.get_equipped_skin(self.p1.hero_id)).accent_color)
        setattr(self.p2, "skin_accent_color", get_skin(self.p2.hero_id, self.engine.progression.get_equipped_skin(self.p2.hero_id)).accent_color)
        self.world._p1_skin = self.engine.progression.get_equipped_skin(self.p1.hero_id)
        self.world._p2_skin = self.engine.progression.get_equipped_skin(self.p2.hero_id)
        self.p1_anim = AnimationController(self._load_hero_lib(self.p1.sprite_prefix), "idle")
        self.p2_anim = AnimationController(self._load_hero_lib(self.p2.sprite_prefix), "idle")
        self._p1_prefix = self.p1.sprite_prefix
        self._p2_prefix = self.p2.sprite_prefix
        self._hp_trail = {1: float(self.p1.max_hp), 2: float(self.p2.max_hp)}
        self._swing_phase = {1: 0, 2: 0}
        self._swing_reset = {1: 0.0, 2: 0.0}
        self._lunge_vis = {1: 0.0, 2: 0.0}
        self._recoil_vis = {1: 0.0, 2: 0.0}
        self._combo = {1: 0, 2: 0}
        self._combo_timer = {1: 0.0, 2: 0.0}
        self._dj_pad_timer = {1: 0.0, 2: 0.0}
        self._dj_pad_pos = {1: None, 2: None}
        self.world.projectiles.clear()
        self.world.particles.clear()
        self.stuck_bolts.clear()
        self.fetchers = {1: CreepBoltFetcher(), 2: CreepBoltFetcher()}
        mid_x = (self.p1.box.centerx + self.p2.box.centerx) * 0.5
        mid_y = (self.p1.box.centery + self.p2.box.centery) * 0.5
        self.world.camera.snap_to(mid_x, mid_y)
        self.phase = "countdown"
        self.phase_timer = 1.45
        self.round_winner = 0
        self.hitstop = 0.0

    def on_enter(self) -> None:
        self.engine.audio.play_music(self.world.level.music_track)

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
        ghost.fill((*tint, 0), special_flags=pygame.BLEND_RGBA_MULT)
        gx = p.box.centerx - ghost.get_width() // 2
        gy = p.box.bottom - ghost.get_height() + 4
        self.world.particles.emit_afterimage(gx, gy, ghost, duration=0.16)

    def _emit_melee_vfx(self, idx: int, p: Player, anim: AnimationController, strike) -> None:
        """100% identical Combat Visuals 2.0 3-phase alternating crescent slash & hero VFX!"""
        ph = self._swing_phase[idx]
        self._swing_phase[idx] = (ph + 1) % 3
        self._swing_reset[idx] = 0.85
        is_third = ph == 2
        style = "spin" if is_third else ("up" if ph == 1 else "down")
        if p.hero_id in ("masha", "lena") and not is_third:
            style = "sonic"
        f = p.facing
        self._lunge_vis[idx] = f * (4.4 if is_third else 2.8)
        sx = p.box.centerx + f * (11 if is_third else 9)
        sy = strike.box.centery + (-2 if style == "up" else (1 if style == "down" else 0))
        pts = self.world.particles

        if strike.is_heavy_sword:
            col, core = (242, 72, 46), (255, 226, 152)
            pts.emit_slash(sx, sy, f, col, core, radius=24.0 if is_third else 21.0, heavy=True, style=style, combo_tier=ph)
            pts.emit_hit_sparks(sx + f * 6, sy, f, (255, 134, 62), core, count=6 if is_third else 3, speed=135.0, spread_rad=0.68)
            self._spawn_afterimage(p, anim, (240, 82, 54))
        elif p.hero_id == "kira":
            col, core = PALETTE["kira_purple"], (246, 214, 255)
            pts.emit_slash(sx, sy, f, col, core, radius=20.0 if is_third else 16.5, style=style, combo_tier=ph)
            if is_third:
                pts.emit_slash(sx + f * 2, sy - 2, f, (142, 236, 255), core, radius=16.0, style="up", combo_tier=ph)
                self._spawn_afterimage(p, anim, col)
        elif p.hero_id == "phil":
            if "time" in p.sprite_prefix:
                col, core = (252, 214, 78), (255, 250, 210)
            elif "energy" in p.sprite_prefix:
                col, core = (92, 238, 255), (255, 238, 122)
            elif "ice" in p.sprite_prefix:
                col, core = PALETTE["ice_blue"], (236, 252, 255)
            else:
                col, core = PALETTE["fire_orange"], (255, 244, 206)
            pts.emit_slash(sx, sy, f, col, core, radius=21.0 if is_third else 18.0, style=style, combo_tier=ph)
            pts.emit_hit_sparks(sx + f * 5, sy, f, col, core, count=5 if is_third else 3, speed=120.0, spread_rad=0.75)
            if is_third:
                self._spawn_afterimage(p, anim, col)
        elif p.hero_id == "vic":
            col, core = PALETTE["vic_green"], (236, 255, 168)
            pts.emit_slash(sx, sy, f, col, core, radius=20.0 if is_third else 16.5, style=style, combo_tier=ph)
            pts.emit_hit_sparks(sx + f * 6, sy, f, col, core, count=5 if is_third else 2, speed=145.0, spread_rad=0.55)
            if is_third:
                self._spawn_afterimage(p, anim, col)
        elif p.hero_id in ("masha", "lena"):
            col, core = (62, 232, 182), (220, 255, 242)
            pts.emit_slash(sx, sy, f, col, core, radius=21.0 if is_third else 17.5, style=style, combo_tier=ph)
            pts.emit_ring(sx + f * 8, sy, col, max_radius=18.0 if is_third else 13.0, duration=0.20, width=2 if is_third else 1)
            if is_third:
                self._spawn_afterimage(p, anim, col)
        else:
            col, core = (246, 132, 58), (255, 232, 164)
            pts.emit_slash(sx, sy, f, col, core, radius=19.0 if is_third else 15.5, style=style, combo_tier=ph)
            if is_third:
                self._spawn_afterimage(p, anim, col)

    def _apply_hit_on_player(
        self,
        atk_idx: int,
        attacker: Player,
        def_idx: int,
        defender: Player,
        base_damage: int,
        hit_box: Box,
        attacker_x: float,
        slow_factor: Optional[float] = None,
        slow_duration: float = 0.0,
        clears_slow: bool = False,
        time_freeze_duration: float = 0.0,
    ) -> None:
        if not defender.alive:
            return
        pts = self.world.particles
        cam = self.world.camera
        if attacker.kira_stealth_unlocked and attacker.kira_hood_on:
            attacker.trigger_stealth_reveal(5.0)

        was_weak = False
        dmg = base_damage
        if attacker.can_see_weak_spots:
            head_box = Box(defender.x, defender.y, defender.w, defender.h * 0.38)
            hit_side = defender.resolve_hit_side(attacker_x=attacker_x, hit_box=hit_box)
            if hit_box.intersects(head_box) or hit_side == "back":
                dmg += 5
                was_weak = True

        lost, blocked = defender.take_damage(dmg, attacker_x=attacker_x, hit_box=hit_box)
        listener_x = cam.x + VIRTUAL_WIDTH * 0.5
        for s in defender.pending_sfx:
            self.engine.audio.play_spatial(s, defender.box.centerx, listener_x)
        defender.pending_sfx.clear()

        hit_dir = 1.0 if defender.box.centerx >= attacker_x else -1.0
        cx, cy = defender.box.centerx, defender.box.centery

        if blocked:
            cam.add_shake(2.2, 0.12)
            cam.add_kick(hit_dir * 3.0, 0.0)
            self._recoil_vis[def_idx] = hit_dir * 3.2
            pts.emit_hit_sparks(cx - hit_dir * 8, cy, -hit_dir, PALETTE["shield_art"], (255, 240, 168), count=11, speed=170.0, thickness=2)
            pts.emit_impact_star(cx - hit_dir * 8, cy, PALETTE["shield_art"], radius=15.0, duration=0.15)
            pts.emit_ring(cx, cy, PALETTE["shield_art"], max_radius=18.0, duration=0.22)
            pts.emit_burst(cx, cy, PALETTE["shield_art"], count=10, speed=90.0)
            pts.emit_text(cx, defender.y - 10, "БЛОК", PALETTE["shield_art"], big=True)
            self.engine.input.rumble_player(def_idx, 0.35, 0.45, 75)
            return

        if lost > 0:
            self._combo[atk_idx] += 1
            self._combo_timer[atk_idx] = 3.2
            self._combo[def_idx] = 0
            self._combo_timer[def_idx] = 0.0
            self.hitstop = 0.052 if was_weak else 0.032
            cam.add_shake(4.0 if was_weak else 2.4, 0.15)
            cam.add_kick(hit_dir * (4.8 if was_weak else 3.0), -0.9)
            self._recoil_vis[def_idx] = hit_dir * (6.8 if was_weak else 4.6)
            self._dmg_flash = max(self._dmg_flash, 0.55)
            if was_weak:
                self._crit_flash = max(self._crit_flash, 0.52)
            atk_acc = getattr(attacker, "skin_accent_color", attacker.config.accent_color)
            scol = PALETTE["vic_green"] if was_weak else atk_acc
            pts.emit_hit_sparks(cx, cy, hit_dir, scol, (255, 250, 224), count=13 if was_weak else 8, speed=190.0, thickness=2 if was_weak else 1)
            pts.emit_impact_star(cx, cy, scol, radius=21.0 if was_weak else 14.0, duration=0.17)
            pts.emit_burst(cx, cy, (226, 255, 146) if was_weak else (194, 168, 108), count=12, speed=105.0)
            pts.emit_text(cx, defender.y - 12, f"-{lost}!" if was_weak else f"-{lost}", scol if was_weak else PALETTE["danger"], big=was_weak)
            self.engine.input.rumble_player(atk_idx, 0.30, 0.50, 75)
            self.engine.input.rumble_player(def_idx, 0.55, 0.70, 110)

            if time_freeze_duration > 0.0 and defender.alive:
                defender.apply_time_freeze(time_freeze_duration)
                self.engine.audio.play("time_freeze", 0.85)
                pts.emit_ring(cx, cy, (252, 218, 76), max_radius=30.0, duration=0.34, width=2)
                pts.emit_text(cx, defender.y - 20, "СТОП!", (252, 224, 96), big=True)
            if clears_slow and defender.is_slowed:
                defender.clear_slow()
                pts.emit_burst(cx, cy, (224, 232, 240), count=10, speed=75.0)
            elif slow_factor is not None and slow_factor < 1.0 and defender.alive:
                defender.apply_slow(slow_factor, slow_duration)
                pts.emit_ring(cx, cy, PALETTE["ice_blue"], max_radius=22.0, duration=0.26)

            if not defender.alive:
                self.hitstop = 0.085
                cam.add_shake(6.2, 0.28)
                cam.add_kick(hit_dir * 5.6, -1.6)
                self._crit_flash = 0.78
                atk_acc = getattr(attacker, "skin_accent_color", attacker.config.accent_color)
                pts.emit_impact_star(cx, cy, atk_acc, (255, 255, 248), radius=30.0, duration=0.28, finisher=True)
                pts.emit_hit_sparks(cx, cy, hit_dir, atk_acc, (255, 252, 232), count=20, speed=240.0, spread_rad=1.5, thickness=2)
                pts.emit_ring(cx, cy, (255, 224, 96), max_radius=42.0, duration=0.36, width=3)
                self.engine.input.rumble_player(atk_idx, 0.7, 0.9, 180)
                self.engine.input.rumble_player(def_idx, 0.8, 0.9, 200)

    def _step_fighter(
        self,
        idx: int,
        p: Player,
        opp_idx: int,
        opp: Player,
        pinp: PlayerInput,
        anim: AnimationController,
        solids: List[Box],
        platforms: List[Box],
        vines: List,
        ww: float,
        dt: float,
    ) -> None:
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
                pts.emit_ring(p.box.centerx, p.box.centery, (132, 255, 118), max_radius=18.0, duration=0.20)

        proj = p.try_ability_action(held=pinp.ability_held, just_pressed=pinp.ability_pressed)
        if proj is not None:
            proj.owner_id = f"p{idx}"
            self.world.projectiles.append(proj)

        if pinp.melee_pressed:
            if isinstance(p.ability, ArtShieldAbility) and p.ability.blaster_unlocked and p.ability.blaster_mode:
                bproj = p.try_art_blaster()
                if bproj is not None:
                    bproj.owner_id = f"p{idx}"
                    self.world.projectiles.append(bproj)
                    pts.emit_burst(bproj.x + 6, bproj.y + 7, (255, 194, 78), count=10, speed=80.0)
                else:
                    p.ability.blaster_mode = False
                    st = p.try_melee()
                    if st is not None:
                        self._emit_melee_vfx(idx, p, anim, st)
                        if st.box.intersects(opp.box):
                            self._apply_hit_on_player(idx, p, opp_idx, opp, st.damage, st.box, st.attacker_x)
            else:
                st = p.try_melee()
                if st is not None:
                    self._emit_melee_vfx(idx, p, anim, st)
                    if st.box.intersects(opp.box):
                        self._apply_hit_on_player(idx, p, opp_idx, opp, st.damage, st.box, st.attacker_x)

        was_grounded = p.on_ground
        was_sprinting = p.is_sprinting
        p.update_player(
            dt,
            pinp.move_x,
            pinp.jump_pressed,
            solids,
            platforms,
            ww,
            sprint_held=pinp.sprint_held,
            crouch_held=pinp.crouch_held,
            move_y=pinp.move_y,
            vines=vines,
        )
        # Keep both fighters within a lively 410px leash so camera ALWAYS frames both cleanly on wide levels!
        max_sep = 410.0
        if opp.alive and abs(p.x - opp.x) > max_sep:
            p.x = opp.x + max_sep if p.x > opp.x else opp.x - max_sep

        # Authentic movement polish: double-jump air-kick pad, landing dust, sprint dust & afterimages!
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

        listener_x = self.world.camera.x + VIRTUAL_WIDTH * 0.5
        for s in p.pending_sfx:
            self.engine.audio.play_spatial(s, p.box.centerx, listener_x)
        p.pending_sfx.clear()

        # Real level hazards: Sewer toxic water & abyss falls knock out the fighter for the round!
        lvl = self.world.level
        if lvl.water_y is not None and p.y + p.h > lvl.water_y + 2 and p.alive:
            p.hp = 0
            p.alive = False
            pts.emit_burst(p.box.centerx, lvl.water_y, (72, 242, 118), count=20, speed=110.0)
            pts.emit_text(p.box.centerx, lvl.water_y - 16, "АУТ!", PALETTE["danger"], big=True)
        elif lvl.abyss_y is not None and p.y > lvl.abyss_y and p.alive:
            p.hp = 0
            p.alive = False
            pts.emit_text(p.box.centerx, VIRTUAL_HEIGHT - 36, "АУТ!", PALETTE["danger"], big=True)

    def _check_round_end(self) -> None:
        if self.p1.alive and self.p2.alive:
            return
        if not self.p1.alive and not self.p2.alive:
            self.round_winner = 0
        elif self.p1.alive:
            self.round_winner = 1
            self.p1_wins += 1
        else:
            self.round_winner = 2
            self.p2_wins += 1

        if self.p1_wins >= self.rounds_to_win:
            self.match_winner = 1
            self.phase = "match_end"
            self.end_idx = 0
            self.engine.audio.play("level_up", 0.9)
        elif self.p2_wins >= self.rounds_to_win:
            self.match_winner = 2
            self.phase = "match_end"
            self.end_idx = 0
            self.engine.audio.play("level_up", 0.9)
        else:
            self.phase = "round_end"
            self.phase_timer = 1.9
            self.engine.audio.play("ui_select", 0.9)

    def _open_setup(self) -> None:
        from src.scenes.pvp_setup import PvPSetupScene

        self.engine.audio.play("ui_move")
        self.engine.set_scene(PvPSetupScene(self.engine, prev_config=self.config))

    def _open_menu(self) -> None:
        from src.scenes.main_menu import MainMenuScene

        self.engine.audio.play("ui_move")
        self.engine.set_scene(MainMenuScene(self.engine))

    def update(self, dt: float) -> None:
        self.time += dt
        self.world.time = self.time
        inp = self.engine.input

        if self.paused:
            if inp.back_pressed:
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
                if self.pause_idx == 0:
                    self.paused = False
                elif self.pause_idx == 1:
                    self._open_setup()
                else:
                    self._open_menu()
                return
            for i in range(3):
                r = pygame.Rect(VIRTUAL_WIDTH // 2 - 84, 96 + i * 26, 168, 21)
                if r.collidepoint(inp.mouse_pos):
                    self.pause_idx = i
                    if inp.mouse_just_pressed(1):
                        if i == 0:
                            self.paused = False
                        elif i == 1:
                            self._open_setup()
                        else:
                            self._open_menu()
                        return
            return

        if self.phase == "match_end":
            self.world.particles.update(dt)
            mid_x = (self.p1.box.centerx + self.p2.box.centerx) * 0.5
            mid_y = (self.p1.box.centery + self.p2.box.centery) * 0.5
            self.world.camera.update(dt, mid_x, mid_y, 0)
            if inp.pressed(pygame.K_UP, pygame.K_w):
                self.end_idx = (self.end_idx - 1) % 3
                self.engine.audio.play("ui_move")
            elif inp.pressed(pygame.K_DOWN, pygame.K_s):
                self.end_idx = (self.end_idx + 1) % 3
                self.engine.audio.play("ui_move")
            elif inp.confirm_pressed:
                if self.end_idx == 0:
                    self.p1_wins = self.p2_wins = 0
                    self.round_num = 1
                    self._start_round()
                elif self.end_idx == 1:
                    self._open_setup()
                else:
                    self._open_menu()
                return
            for i in range(3):
                r = pygame.Rect(VIRTUAL_WIDTH // 2 - 84, 114 + i * 26, 168, 21)
                if r.collidepoint(inp.mouse_pos):
                    self.end_idx = i
                    if inp.mouse_just_pressed(1):
                        if i == 0:
                            self.p1_wins = self.p2_wins = 0
                            self.round_num = 1
                            self._start_round()
                        elif i == 1:
                            self._open_setup()
                        else:
                            self._open_menu()
                        return
            return

        if inp.pause_pressed:
            self.paused = True
            self.pause_idx = 0
            self.engine.audio.play("ui_move")
            return

        if self._dmg_flash > 0.0:
            self._dmg_flash = max(0.0, self._dmg_flash - dt * 3.8)
        if self._crit_flash > 0.0:
            self._crit_flash = max(0.0, self._crit_flash - dt * 4.2)
        for i in (1, 2):
            if self._swing_reset[i] > 0.0:
                self._swing_reset[i] = max(0.0, self._swing_reset[i] - dt)
                if self._swing_reset[i] <= 0.0:
                    self._swing_phase[i] = 0
            if self._combo_timer[i] > 0.0:
                self._combo_timer[i] = max(0.0, self._combo_timer[i] - dt)
                if self._combo_timer[i] <= 0.0:
                    self._combo[i] = 0
            self._lunge_vis[i] *= max(0.0, 1.0 - dt * 18.0)
            self._recoil_vis[i] *= max(0.0, 1.0 - dt * 16.0)
            cur_hp = float(self.p1.hp if i == 1 else self.p2.hp)
            if self._hp_trail[i] > cur_hp:
                self._hp_trail[i] = max(cur_hp, self._hp_trail[i] - 42.0 * dt)
            else:
                self._hp_trail[i] = cur_hp

        self.world.particles.update(dt)
        mid_x = (self.p1.box.centerx + self.p2.box.centerx) * 0.5
        mid_y = (self.p1.box.centery + self.p2.box.centery) * 0.5
        self.world.camera.update(dt, mid_x, mid_y, 0)

        if self.hitstop > 0.0:
            self.hitstop = max(0.0, self.hitstop - dt)
            return

        if self.phase == "countdown":
            self.phase_timer -= dt
            self.p1_anim, self._p1_prefix = self._sync_hero_anim(self.p1, self.p1_anim, self._p1_prefix, dt)
            self.p2_anim, self._p2_prefix = self._sync_hero_anim(self.p2, self.p2_anim, self._p2_prefix, dt)
            if self.phase_timer <= 0.0:
                self.phase = "fight"
                self.engine.audio.play("ui_select", 0.9)
            return

        if self.phase == "round_end":
            self.phase_timer -= dt
            self.p1_anim, self._p1_prefix = self._sync_hero_anim(self.p1, self.p1_anim, self._p1_prefix, dt)
            self.p2_anim, self._p2_prefix = self._sync_hero_anim(self.p2, self.p2_anim, self._p2_prefix, dt)
            if self.phase_timer <= 0.0:
                self.round_num += 1
                self._start_round()
            return

        solids, platforms, vines, ww = self._active_world_geometry()
        p1i = inp.get_p1_input()
        p2i = inp.get_p2_input()
        self._step_fighter(1, self.p1, 2, self.p2, p1i, self.p1_anim, solids, platforms, vines, ww, dt)
        self._step_fighter(2, self.p2, 1, self.p1, p2i, self.p2_anim, solids, platforms, vines, ww, dt)

        # Update projectiles inside self.world.projectiles (so GameplayScene renders them with full glows!)
        pts = self.world.particles
        for proj in self.world.projectiles:
            prev_bottom = proj.y + proj.h
            proj.update(dt)
            if proj.kind == "bolt":
                pts.emit_burst(proj.x + 2, proj.y + 2, (192, 118, 255), count=1, speed=12.0, gravity=0.0, size=1, life=0.14)
            elif proj.kind == "fireball":
                pts.emit_burst(proj.x + 6, proj.y + 7, PALETTE["fire_orange"], count=2, speed=32.0, gravity=-18.0, size=2, life=0.22)
            elif proj.kind == "freezeball":
                pts.emit_burst(proj.x + 6, proj.y + 7, PALETTE["ice_blue"], count=2, speed=30.0, gravity=12.0, size=2, life=0.26)
            elif proj.kind == "energyball":
                pts.emit_burst(proj.x + 6, proj.y + 7, (92, 238, 255), count=2, speed=42.0, gravity=0.0, size=2, life=0.22)
            elif proj.kind == "timeball":
                pts.emit_burst(proj.x + 6, proj.y + 7, (252, 214, 78), count=2, speed=34.0, gravity=0.0, size=2, life=0.24)

            atk_idx = 1 if proj.owner_id == "p1" else 2
            attacker = self.p1 if atk_idx == 1 else self.p2
            def_idx = 2 if atk_idx == 1 else 1
            defender = self.p2 if atk_idx == 1 else self.p1

            if defender.alive and proj.box.intersects(defender.box):
                self._apply_hit_on_player(
                    atk_idx,
                    attacker,
                    def_idx,
                    defender,
                    proj.damage,
                    proj.box,
                    proj.x - proj.facing * 20.0,
                    slow_factor=proj.slow_factor,
                    slow_duration=proj.slow_duration,
                    clears_slow=proj.clears_slow,
                    time_freeze_duration=proj.time_freeze_duration,
                )
                self.world._emit_projectile_impact(proj)
                proj.alive = False
                continue

            hit_wall = any(proj.box.intersects(s) for s in solids)
            if not hit_wall and proj.kind == "bolt" and proj.vy > 0.0:
                for plat in platforms:
                    if proj.box.right > plat.left and proj.box.left < plat.right and prev_bottom <= plat.top + 4.0 and proj.y + proj.h >= plat.top:
                        proj.y = plat.top - proj.h
                        hit_wall = True
                        break
            if hit_wall or (not proj.alive and proj.kind == "bolt"):
                if proj.kind == "bolt":
                    self._stick_bolt(proj, solids, platforms, ww)
                if hit_wall:
                    self.world._emit_projectile_impact(proj)
                proj.alive = False
        self.world.projectiles = [pr for pr in self.world.projectiles if pr.alive]

        for sb in self.stuck_bolts:
            sb.life -= dt
        self.stuck_bolts = [sb for sb in self.stuck_bolts if sb.life > 0.0]
        for idx, p in ((1, self.p1), (2, self.p2)):
            if p.hero_id == "kira" and p.alive and p.has_creep_pet:
                if self.fetchers[idx].update(dt, p.box, p.facing, True, self.stuck_bolts):
                    if isinstance(p.ability, KiraCrossbowAbility) and p.ability.return_bolt():
                        pts.emit_burst(p.box.centerx, p.y - 4, PALETTE["kira_purple"], count=6, speed=58.0)

        self.p1_anim, self._p1_prefix = self._sync_hero_anim(self.p1, self.p1_anim, self._p1_prefix, dt)
        self.p2_anim, self._p2_prefix = self._sync_hero_anim(self.p2, self.p2_anim, self._p2_prefix, dt)
        self._check_round_end()

    def _stick_bolt(self, proj: Projectile, solids: List[Box], platforms: List[Box], ww: float) -> None:
        bx = max(18.0, min(ww - 18.0, proj.x))
        best_y: Optional[float] = None
        for s in solids + platforms:
            if s.w >= 40 and s.left <= bx <= s.right and s.top >= proj.y - 12.0:
                if best_y is None or s.top < best_y:
                    best_y = s.top
        if best_y is not None:
            self.stuck_bolts.append(StuckBolt(x=bx, y=best_y, facing=proj.facing))

    # ------------------------------------------------------------------
    # Authentic GameplayScene Fighter & World Rendering!
    # ------------------------------------------------------------------
    def _render_pvp_fighters(self, surface: pygame.Surface, cx: int, cy: int) -> None:
        """Draws BOTH fighters using GameplayScene's REAL Art shields, Kira hood/neon, double jump, and Creep!"""
        w = self.world
        for sb in self.stuck_bolts:
            sx, sy = int(sb.x - cx), int(sb.y - cy)
            pygame.draw.line(surface, PALETTE["kira_purple"], (sx, sy), (sx - sb.facing * 6, sy - 6), 2)

        orig_player, orig_anim, orig_hid = w.player, w.player_anim, w.hero_id
        try:
            for idx, p, anim, opp, mcol in (
                (1, self.p1, self.p1_anim, self.p2, (92, 188, 255)),
                (2, self.p2, self.p2_anim, self.p1, (255, 186, 72)),
            ):
                w.player = p
                w.player_anim = anim
                w.hero_id = p.hero_id

                # Art Lv.4 Grounded Double-Jump crimson-gold air-kick pad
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
                    if not p.is_invisible and not p.is_climbing:
                        sh_c = (44, 78, 36) if w.level.theme == "farm" else (10, 10, 16)
                        pygame.draw.ellipse(surface, sh_c, (int(p.x - 1 - cx), int(p.box.bottom - 3 - cy), 18, 5))

                    if p.double_jump_anim_timer > 0.0 and p.alive:
                        p_dj = 1.0 - max(0.0, p.double_jump_anim_timer / 0.36)
                        sw_dj = max(1, int(frame.get_width() * (1.0 - 0.05 * math.sin(p_dj * math.pi))))
                        sh_dj = max(1, int(frame.get_height() * (1.0 + 0.11 * math.sin(p_dj * math.pi))))
                        boosted = pygame.transform.scale(frame, (sw_dj, sh_dj))
                        surface.blit(boosted, (int(p.box.centerx - sw_dj // 2 - cx + vis_dx), int(p.box.bottom - sh_dj + 4 - cy)))
                    elif p.is_invisible:
                        ghost = frame.copy()
                        ghost.set_alpha(52)
                        surface.blit(ghost, (px, py))
                    else:
                        surface.blit(frame, (px, py))

                    # REAL Kira Hood & Neon Lime suit rendering from GameplayScene!
                    if p.hero_id == "kira" and p.alive and (p.kira_style_unlocked or p.kira_stealth_unlocked or p.kira_hood_anim > 0.01 or p.kira_neon_on):
                        if p.is_invisible:
                            hb = pygame.Surface((VIRTUAL_WIDTH, VIRTUAL_HEIGHT), pygame.SRCALPHA)
                            w._render_kira_style(hb, cx - vis_dx, cy)
                            hb.set_alpha(64)
                            surface.blit(hb, (0, 0))
                        else:
                            w._render_kira_style(surface, cx - vis_dx, cy)

                    # REAL sculpted towering crimson-gold Art Shields from GameplayScene!
                    if isinstance(p.ability, ArtShieldAbility) and p.ability.active:
                        w._render_art_shields(surface, cx - vis_dx, cy, dual=p.ability.dual_sides)

                    # Subtle P1/P2 marker triangle above head
                    if not p.is_invisible:
                        tx, ty = int(p.box.centerx - cx + vis_dx), int(p.y - 10 - cy)
                        pygame.draw.polygon(surface, mcol, [(tx - 4, ty - 4), (tx + 4, ty - 4), (tx, ty)])
                    if p.is_time_frozen:
                        pygame.draw.circle(surface, (252, 214, 78), (int(p.box.centerx - cx), int(p.box.centery - cy)), 18, 2)
                    if opp.can_see_weak_spots and p.alive and not p.is_invisible:
                        wx, wy = int(p.box.centerx - cx), int(p.y + 5 - cy)
                        pygame.draw.circle(surface, PALETTE["vic_green"], (wx, wy), 5, 1)

                # Real Creep shoulder pet & fetcher for Kira!
                if p.hero_id == "kira" and p.has_creep_pet and p.alive:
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
        # Delegate ENTIRE real level background, terrain, storytelling, parallax, slashes, sparks & projectiles to GameplayScene!
        self.world.render(surface)

    def _render_fighter_hud(self, ui_surface: pygame.Surface, side: int, p: Player, wins: int) -> None:
        fonts = self.engine.fonts
        pw = 180
        px = 6 if side == 1 else VIRTUAL_WIDTH - pw - 6
        pcol = (92, 188, 255) if side == 1 else (255, 186, 72)
        panel = pygame.Rect(px, 6, pw, 44)
        p_acc = getattr(p, "skin_accent_color", p.config.accent_color)
        draw_panel(ui_surface, panel, bg=(12, 14, 22), border=pcol, accent_top=p_acc, alpha=216)

        fonts.draw_text(ui_surface, f"P{side} {p.config.name} • {p.hero_level}", (px + 6, 9), color=p_acc, size=8, bold=True)
        for s_i in range(self.rounds_to_win):
            sx = (panel.right - 10 - s_i * 11) * UI_SCALE
            sy = 14 * UI_SCALE
            won = s_i < wins
            pygame.draw.circle(ui_surface, (255, 218, 72) if won else (42, 46, 62), (sx, sy), 6)
            if won:
                pygame.draw.circle(ui_surface, (255, 250, 200), (sx, sy), 2)

        hp_r = scale_rect(pygame.Rect(px + 6, 21, pw - 50, 7))
        pygame.draw.rect(ui_surface, PALETTE["hp_red_dark"], hp_r)
        tw = int(hp_r.w * max(0.0, min(1.0, self._hp_trail[side] / max(1, p.max_hp))))
        fw = int(hp_r.w * max(0.0, p.hp / max(1, p.max_hp)))
        if tw > fw:
            pygame.draw.rect(ui_surface, (255, 232, 176), (hp_r.x + fw, hp_r.y, tw - fw, hp_r.h))
        if fw > 0:
            pygame.draw.rect(ui_surface, PALETTE["hp_red"], (hp_r.x, hp_r.y, fw, hp_r.h))
        pygame.draw.rect(ui_surface, PALETTE["panel_border"], hp_r, 2)
        fonts.draw_text(ui_surface, f"{p.hp}/{p.max_hp}", (panel.right - 6, 19), color=PALETTE["text_light"], size=7, bold=True, right=True)

        ab = p.ability
        y0, yc = 32, 38
        ax = px + 6
        if isinstance(ab, ArtShieldAbility):
            _draw_slot_pill(ui_surface, ax, y0, 40, 12, selected=ab.active, accent=PALETTE["shield_art"])
            _icon_shield(ui_surface, ax + 7, yc, active=ab.active, dual=ab.dual_sides)
            fonts.draw_text(ui_surface, f"{int(ab.hp + 0.5) if ab.hp > 0 else 0}", (ax + 26, yc), color=PALETTE["text_light"], size=7, bold=True, center=True)
            if ab.blaster_unlocked:
                _draw_slot_pill(ui_surface, ax + 44, y0, 36, 12, selected=ab.blaster_mode, accent=PALETTE["fire_orange"])
                _icon_fire(ui_surface, ax + 52, yc)
                fonts.draw_text(ui_surface, f"{ab.blaster_ammo}", (ax + 68, yc), color=PALETTE["text_light"], size=7, bold=True, center=True)
        elif isinstance(ab, KiraCrossbowAbility):
            _draw_slot_pill(ui_surface, ax, y0, 62, 12, accent=PALETTE["kira_purple"])
            _icon_bolt(ui_surface, ax + 8, yc, PALETTE["kira_purple"])
            fonts.draw_text(ui_surface, f"{ab.left_ammo}+{ab.right_ammo}", (ax + 38, yc), color=PALETTE["text_light"], size=7, bold=True, center=True)
            if p.kira_stealth_unlocked:
                _draw_slot_pill(ui_surface, ax + 66, y0, 22, 12, selected=p.is_invisible, accent=(132, 242, 255))
                _icon_hood(ui_surface, ax + 77, yc, (132, 242, 255) if p.is_invisible else (146, 122, 178), filled=p.is_invisible)
        elif isinstance(ab, PhilMagicAbility):
            sx = ax
            slots = [("fireball", ab.fireball_ammo, ab.fireball_cd, PALETTE["fire_orange"], _icon_fire)]
            if ab.freezeball_unlocked:
                slots.append(("freezeball", ab.freezeball_ammo, ab.freezeball_cd, PALETTE["ice_blue"], _icon_ice))
            if ab.energyball_unlocked:
                slots.append(("energyball", ab.energyball_ammo, ab.energyball_cd, (92, 238, 255), _icon_energy))
            if ab.timeball_unlocked:
                slots.append(("timeball", ab.timeball_ammo, ab.timeball_cd, (252, 214, 78), _icon_clock))
            for key, ammo, cd, acol, fn in slots:
                _draw_slot_pill(ui_surface, sx, y0, 27, 12, selected=(ab.selected_spell == key), accent=acol, dim=(ammo <= 0))
                fn(ui_surface, sx + 7, yc)
                fonts.draw_text(ui_surface, f"{int(cd + 0.9)}" if cd > 0.05 else f"{ammo}", (sx + 19, yc), color=PALETTE["text_light"], size=7, bold=True, center=True)
                sx += 29
            if ab.haste_unlocked:
                _draw_slot_pill(ui_surface, sx, y0, 24, 12, selected=(ab.haste_timer > 0), accent=(255, 236, 112))
                _icon_haste(ui_surface, sx + 7, yc, active=(ab.haste_timer > 0))
                fonts.draw_text(ui_surface, f"{ab.haste_uses}", (sx + 18, yc), color=PALETTE["text_light"], size=7, bold=True, center=True)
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
            if ab.fireball_unlocked:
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

        # Compact visual Combo Style Badge beneath each fighter's panel!
        c = self._combo[side]
        if c >= 2 and self._combo_timer[side] > 0.0:
            grade, gcol = ("S", (255, 198, 62)) if c >= 8 else (("A", (255, 124, 66)) if c >= 5 else (("B", (92, 244, 168)) if c >= 3 else ("C", (96, 228, 255))))
            crect = pygame.Rect(px if side == 1 else panel.right - 56, 54, 56, 17)
            draw_panel(ui_surface, crect, bg=(14, 14, 24), border=gcol, alpha=216)
            fonts.draw_text(ui_surface, f"{grade} ×{c}", crect.center, color=gcol, size=8, bold=True, center=True)

    def render_ui(self, ui_surface: pygame.Surface) -> None:
        fonts = self.engine.fonts
        cx = self.world.camera.render_x
        cy = self.world.camera.render_y
        for ft in self.world.particles.texts:
            fonts.draw_text(ui_surface, ft.text, (int(ft.x - cx), int(ft.y - cy)), color=ft.color, size=10 if ft.big else 8, bold=True, center=True)

        self.world.combat_fx.render(ui_surface, self._dmg_flash, self._crit_flash, 1.0, self.time)
        self._render_fighter_hud(ui_surface, 1, self.p1, self.p1_wins)
        self._render_fighter_hud(ui_surface, 2, self.p2, self.p2_wins)

        fonts.draw_text(ui_surface, f"РАУНД {self.round_num}", (VIRTUAL_WIDTH // 2, 14), color=PALETTE["text_gold"], size=8, bold=True, center=True)

        if self.phase == "countdown":
            num = "БОЙ!" if self.phase_timer <= 0.35 else f"{int(self.phase_timer / 0.42) + 1}"
            fonts.draw_text(ui_surface, num, (VIRTUAL_WIDTH // 2, 118), color=(255, 224, 96), size=24, bold=True, center=True)
        elif self.phase == "round_end":
            msg = "НИЧЬЯ!" if self.round_winner == 0 else f"РАУНД ЗА ИГРОКОМ {self.round_winner}!"
            col = (92, 188, 255) if self.round_winner == 1 else ((255, 186, 72) if self.round_winner == 2 else PALETTE["text_light"])
            fonts.draw_text(ui_surface, msg, (VIRTUAL_WIDTH // 2, 114), color=col, size=15, bold=True, center=True)

        if self.paused:
            ui_surface.blit(self._pause_dim, (0, 0))
            box = pygame.Rect(VIRTUAL_WIDTH // 2 - 104, 62, 208, 128)
            draw_panel(ui_surface, box, bg=PALETTE["panel_dark"], border=PALETTE["panel_gold"], accent_top=(156, 36, 44))
            fonts.draw_text(ui_surface, "ПАУЗА", (VIRTUAL_WIDTH // 2, 78), color=PALETTE["text_gold"], size=13, bold=True, center=True)
            for i, lbl in enumerate(("Продолжить", "Сменить героев", "Главное меню")):
                r = pygame.Rect(VIRTUAL_WIDTH // 2 - 84, 96 + i * 26, 168, 21)
                draw_menu_button(ui_surface, fonts, r, lbl, selected=(i == self.pause_idx))
        elif self.phase == "match_end":
            ui_surface.blit(self._pause_dim, (0, 0))
            box = pygame.Rect(VIRTUAL_WIDTH // 2 - 114, 60, 228, 144)
            wcol = (92, 188, 255) if self.match_winner == 1 else (255, 186, 72)
            draw_panel(ui_surface, box, bg=PALETTE["panel_dark"], border=PALETTE["panel_gold"], accent_top=wcol)
            wp = self.p1 if self.match_winner == 1 else self.p2
            fonts.draw_text(
                ui_surface,
                f"ПОБЕДИЛ ИГРОК {self.match_winner} ({wp.config.name})!",
                (VIRTUAL_WIDTH // 2, 78),
                color=wcol,
                size=11,
                bold=True,
                center=True,
            )
            fonts.draw_text(ui_surface, f"Счёт: {self.p1_wins} : {self.p2_wins}", (VIRTUAL_WIDTH // 2, 96), color=PALETTE["text_light"], size=9, bold=True, center=True)
            for i, lbl in enumerate(("Реванш", "Сменить героев", "Главное меню")):
                r = pygame.Rect(VIRTUAL_WIDTH // 2 - 84, 114 + i * 26, 168, 21)
                draw_menu_button(ui_surface, fonts, r, lbl, selected=(i == self.end_idx))
