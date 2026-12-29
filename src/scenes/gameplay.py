"""Unified Gameplay Scene for Level 1 (Training Ground), Level 2 (Sewers), and Level 3 (Farm)."""

from __future__ import annotations

import math
import random
from typing import Dict, List, Optional

import pygame

from src.core.animation import AnimationClip, AnimationController
from src.core.progression import ACHIEVEMENTS, SHOP_ITEMS, TOTAL_WORLD_LEVELS, format_level_time
from src.core.settings import DIFFICULTY_MAP, PALETTE, SPRITES_DIR, TILES_DIR, UI_SCALE, VIRTUAL_HEIGHT, VIRTUAL_WIDTH
from src.data.heroes import HERO_MAP
from src.data.skins import get_skin
from src.entities.abilities import ArtShieldAbility, KiraCrossbowAbility, PhilMagicAbility
from src.entities.actor import Box
from src.entities.bridge_enemies import PiggyBankBoss
from src.entities.castle_enemies import FlyingMorgartRobot, HecatoncheirBoss
from src.entities.coin_drop import CoinDrop, spawn_coin_fountain
from src.entities.editor_enemies import GlitchStalkerBoss
from src.entities.forest_enemies import CarnivorousTreeEnemy, CreepBoltFetcher, StuckBolt, VellEnemy
from src.entities.junk_enemies import TrashMonsterBoss
from src.entities.lair_enemies import MorgartRobotCrimson, MorgartRobotPlus, MourgarthArmedBoss, knock_off_upper_floors
from src.entities.mine_enemies import CentipedeEnemy, ChupacabraThiefEnemy, ScorpionBoss
from src.entities.npc import BackvitNPC
from src.entities.player import Player
from src.entities.projectile import Projectile
from src.entities.quarter_enemies import KarkinosBoss
from src.entities.ravine_enemies import CyberBeeEnemy, RavinePillar
from src.entities.robot_enemy import MorgartRobot
from src.entities.sewer_enemies import EnemyAttackHit, RoboRat, ShadowLizard
from src.entities.shop_enemies import ZombieVeggie
from src.entities.final_entities import FinalMourgarthBoss, PossessedCitizenEnemy
from src.entities.showdown_entities import HecatoncheirFistBoss
from src.entities.throne_enemies import CrawlingCable, MourgarthBoss
from src.entities.tower_enemies import TvCube, TvMonsterBoss
from src.entities.void_entities import VoidPlatform
from src.scenes.base import Scene
from src.ui.dialogue_box import DialogueBox
from src.ui.hud import HUD
from src.ui.widgets import draw_menu_button, draw_panel
from src.world.camera import Camera
from src.world.coop_manager import CoopManager
from src.world.director import (
    BridgeDirector,
    CastleDirector,
    ComebackMorgarthDirector,
    CommunicationTowerDirector,
    EdgeOfMapDirector,
    FarmDirector,
    FilhdorDirector,
    FinalDirector,
    ForestGladeDirector,
    FuelMineDirector,
    HiddenVillageDirector,
    LevelEditorDirector,
    LivingQuarterDirector,
    MothershipDirector,
    MourgarthLairDirector,
    PetersburgDirector,
    RavineDirector,
    RuinsDirector,
    SalamanderPalaceDirector,
    SewersDirector,
    ShopDirector,
    ShowdownDirector,
    ThroneRoomDirector,
    TrainingGroundDirector,
    UnknownLocationDirector,
    WaveEvent,
)
from src.world.combat_vfx import (
    CombatScreenFX,
    render_crescent_slash,
    render_enemy_telegraph,
    render_impact_sparks_and_stars,
)
from src.world.level import create_level_by_number
from src.world.level_storytelling import render_level_storytelling
from src.world.combat_polish import (
    BossIntroOverlay,
    EnemySquadTactics,
    SurfaceFootstepAudio,
    render_player_slash_arcs,
)
from src.world.parallax_fx import ParallaxDepthFX
from src.world.visual_juice import LevelVisualJuice
from src.world.wave_arena_director import WaveArenaDirector
from src.world.particles import Particle, ParticleSystem


class GameplayScene(Scene):
    def __init__(
        self,
        engine,
        hero_id: str,
        level_num: int = 1,
        shop_monsters: bool = True,
        difficulty: str = "easy",
        hero2_id: Optional[str] = None,
        wave_arena: bool = False,
        wave_arena_config=None,
    ) -> None:
        super().__init__(engine)
        self.hero_id = hero_id
        self.hero2_id = hero2_id if hero2_id else None
        self.level_num = level_num
        self.wave_arena = bool(wave_arena)
        self.wave_arena_config = wave_arena_config
        self._arena_new_record = False
        self.difficulty = "peaceful" if (not shop_monsters and difficulty == "easy") else difficulty
        if self.difficulty not in DIFFICULTY_MAP:
            self.difficulty = "easy"
        self.engine.progression.last_difficulty = self.difficulty
        self.shop_monsters = self.difficulty != "peaceful"
        self.level = create_level_by_number(level_num)

        spawn_x = float((self.level.shop_interior_x or 438) + 24) if (level_num == 6 and not self.shop_monsters) else self.level.spawn_x
        spawn_y = self.level.spawn_y if self.level.spawn_y is not None else ((198.0 - 30.0) if level_num == 2 else (self.level.ground_y - 30.0))
        self.player, self.initial_hero_level = self._build_hero_actor(hero_id, spawn_x, spawn_y)
        self.is_replay = self.engine.progression.is_level_replayed(level_num, hero_id)

        self.coop = CoopManager()
        self.player2: Optional[Player] = None
        self.initial_hero2_level = 1
        self.player2_anim: Optional[AnimationController] = None
        self.creep_fetcher2: Optional[CreepBoltFetcher] = None
        self._p2_chase_vy = 0.0
        self._p2_chase_tilt = 14.0
        self._p2_jet_cd = 0.45
        self._p2_chase_recoil = 0.0
        self._p2_run_dust_timer = 0.0
        self._p2_shield_spark_timer = 0.0
        self._p1_ko_announced = False
        self._p2_ko_announced = False
        if self.hero2_id is not None:
            p2_x = max(22.0, min(float(self.level.width) - 42.0, spawn_x - 22.0))
            if abs(p2_x - spawn_x) < 12.0:
                p2_x = min(float(self.level.width) - 42.0, spawn_x + 22.0)
            self.player2, self.initial_hero2_level = self._build_hero_actor(self.hero2_id, p2_x, spawn_y)
            self.creep_fetcher2 = CreepBoltFetcher()

        self.backvit = BackvitNPC(self.level.backvit_x, self.level.ground_y - 38.0, visible=(not self.wave_arena and level_num in (1, 6, 7, 11, 20)))
        if self.wave_arena:
            # Max-out heroes with full Part I arsenal for Endless Wave Arena fun!
            for ap in (self.player, self.player2):
                if ap is None:
                    continue
                if ap.hero_id not in ("masha", "lena"):
                    if ap.hero_level < 2:
                        ap.level_up_to_2(play_celebration=False)
                    if ap.hero_level < 3:
                        ap.level_up_to_3(play_celebration=False)
                    if ap.hero_level < 4:
                        ap.level_up_to_4(play_celebration=False)
                if ap.hero_id in ("art", "phil"):
                    ap.grant_level0_reward()
                if ap.hero_id == "kira":
                    ap.kira_stealth_unlocked = True
                    ap.kira_creep_flight_unlocked = True
                ap.apply_shop_upgrades({"art_speed", "kira_style", "phil_extra_spells", "vic_extra_fireball"})
                ap.hp = ap.max_hp
            self.director = WaveArenaDirector(
                self.level,
                self.player,
                self.backvit,
                is_coop=(self.player2 is not None),
                player2=self.player2,
            )
        elif level_num == 25:
            self.director = FinalDirector(
                self.level,
                self.player,
                self.backvit,
                peaceful=(self.difficulty == "peaceful"),
            )
        elif level_num == 24:
            self.director = ShowdownDirector(
                self.level,
                self.player,
                self.backvit,
                peaceful=(self.difficulty == "peaceful"),
            )
        elif level_num == 23:
            self.director = SalamanderPalaceDirector(
                self.level,
                self.player,
                self.backvit,
                peaceful=(self.difficulty == "peaceful"),
            )
        elif level_num == 22:
            self.director = RuinsDirector(
                self.level,
                self.player,
                self.backvit,
                peaceful=(self.difficulty == "peaceful"),
            )
        elif level_num == 21:
            self.director = FilhdorDirector(
                self.level,
                self.player,
                self.backvit,
                peaceful=(self.difficulty == "peaceful"),
            )
        elif level_num == 20:
            if hero_id == "vic":
                self.player.can_repair = True
            self.director = MothershipDirector(
                self.level,
                self.player,
                self.backvit,
                peaceful=(self.difficulty == "peaceful"),
            )
        elif level_num == 19:
            self.director = ComebackMorgarthDirector(
                self.level,
                self.player,
                self.backvit,
                peaceful=(self.difficulty == "peaceful"),
            )
        elif level_num == 18:
            self.director = PetersburgDirector(
                self.level,
                self.player,
                self.backvit,
                peaceful=(self.difficulty == "peaceful"),
            )
        elif level_num == 17:
            self.director = EdgeOfMapDirector(
                self.level,
                self.player,
                self.backvit,
                peaceful=(self.difficulty == "peaceful"),
            )
        elif level_num == 16:
            self.director = FuelMineDirector(
                self.level,
                self.player,
                self.backvit,
                peaceful=(self.difficulty == "peaceful"),
            )
        elif level_num == 15:
            self.director = CommunicationTowerDirector(
                self.level,
                self.player,
                self.backvit,
                peaceful=(self.difficulty == "peaceful"),
            )
        elif level_num == 14:
            self.director = MourgarthLairDirector(
                self.level,
                self.player,
                self.backvit,
                peaceful=(self.difficulty == "peaceful"),
            )
        elif level_num == 13:
            self.director = ThroneRoomDirector(
                self.level,
                self.player,
                self.backvit,
                peaceful=(self.difficulty == "peaceful"),
            )
        elif level_num == 12:
            self.director = LevelEditorDirector(
                self.level,
                self.player,
                self.backvit,
                peaceful=(self.difficulty == "peaceful"),
            )
        elif level_num == 11:
            self.director = HiddenVillageDirector(
                self.level,
                self.player,
                self.backvit,
                peaceful=(self.difficulty == "peaceful"),
            )
        elif level_num == 10:
            self.director = UnknownLocationDirector(
                self.level,
                self.player,
                self.backvit,
                peaceful=(self.difficulty == "peaceful"),
            )
        elif level_num == 9:
            self.director = RavineDirector(self.level, self.player, self.backvit)
        elif level_num == 8:
            self.director = ForestGladeDirector(self.level, self.player, self.backvit)
        elif level_num == 7:
            self.director = BridgeDirector(self.level, self.player, self.backvit)
        elif level_num == 6:
            self.director = ShopDirector(self.level, self.player, self.backvit, with_monsters=self.shop_monsters)
        elif level_num == 5:
            self.director = LivingQuarterDirector(self.level, self.player, self.backvit)
        elif level_num == 4:
            self.director = CastleDirector(self.level, self.player, self.backvit)
        elif level_num == 3:
            self.director = FarmDirector(self.level, self.player, self.backvit)
        elif level_num == 2:
            self.director = SewersDirector(self.level, self.player, self.backvit)
        else:
            self.director = TrainingGroundDirector(self.level, self.player, self.backvit)

        # Expose Player 2 to ALL 20+ directors so P2 can repair pipes, pick fruits, open gates, use portals, carts, etc.!
        self.director.player2 = self.player2
        self._p2_standing_pillar: Optional[RavinePillar] = None
        self._p2_standing_void_plat: Optional[VoidPlatform] = None

        self.camera = Camera(self.level.width, self.level.height)
        self.camera.shake_scale = self.engine.config.screen_shake
        self.camera.snap_to(self.player.x, self.player.y)
        self.particles = ParticleSystem()
        self.hud = HUD()

        self.backvit_portrait = self.engine.sprites.load_image(SPRITES_DIR / "backvit_portrait.png")
        self.lizard_portrait = self.engine.sprites.load_image(SPRITES_DIR / "lizard_portrait.png")
        self.farmer_portrait = self.engine.sprites.load_image(SPRITES_DIR / "farmer_portrait.png")
        self.vell_portrait = self.engine.sprites.load_image(SPRITES_DIR / "vell_portrait.png")
        self.vell_unmasked_portrait = self.engine.sprites.load_image(SPRITES_DIR / "vell_unmasked_portrait.png")
        self.chupa_portrait = self.engine.sprites.load_image(SPRITES_DIR / "chupa_portrait.png")
        self.king_portrait = self.engine.sprites.load_image(SPRITES_DIR / "king_portrait.png")
        self.dialogue = DialogueBox(portrait=self.backvit_portrait)

        self.projectiles: List[Projectile] = []
        self.enemy_projectiles: List[Projectile] = []
        self.stuck_bolts: List[StuckBolt] = []
        self.creep_fetcher = CreepBoltFetcher()
        self.time = 0.0
        self.level_timer = 0.0
        self.complete_is_new_record = False
        self.complete_best_time: Optional[float] = None
        self.hitstop = 0.0
        self.paused = False
        self.pause_idx = 0
        self.defeat_idx = 0
        self.level_complete = False
        self.complete_idx = 0
        self.shop_item_map = {item["id"]: item for item in SHOP_ITEMS}

        self._run_dust_timer = 0.0
        self._sprint_dust_timer = 0.0
        self._sprint_ghost_timer = 0.0
        self._ember_timer = 0.0
        self._shield_spark_timer = 0.0
        self._repair_sfx_timer = 0.0
        self._hut_facade_alpha = 255.0
        self._shop_facade_alpha = 255.0
        self._castle_facade_alpha = 255.0
        self._bridge_sfx_timer = 0.0
        self._lu_spark_timer = 0.0
        self._lu_ring_stage = 0
        self._chimney_smoke_timer = 0.0
        self._jetpack_shoot_cd = 0.0
        self._chase_vy = 0.0
        self._chase_tilt = 14.0
        self._chase_hover_t = 0.0
        self._chase_ghost_timer = 0.0
        self._chase_recoil = 0.0
        self._lightning_flash = 0.0
        self._lightning_cd = 2.4
        self._boss_explode_timer = 0.0
        self._prev_enemy_states: Dict[int, str] = {}
        self._dialogue_was_active = False
        self._defeat_sfx_played = False
        self._art_had_sword_before_theft = False
        self._art_had_blaster_before_theft = False
        # Pure-visual Combat Feel 2.0 trackers (zero balance/input changes!)
        self.combat_fx = CombatScreenFX()
        self._swing_phase = 0
        self._swing_reset_timer = 0.0
        self._player_lunge_vis = 0.0
        self._enemy_recoil: Dict[int, float] = {}
        self._enemy_hp_trail: Dict[int, float] = {}
        self._damage_flash = 0.0
        self._crit_flash = 0.0
        self._spotlight_timer = 0.0
        self._spotlight_pos: tuple[float, float] = (VIRTUAL_WIDTH * 0.5, VIRTUAL_HEIGHT * 0.5)
        self._speedline_strength = 0.0
        self._pvp_actors_cb = None
        self._void_objects: list[tuple[str, float, float, float, float, float]] = []
        self._void_lasers: list[tuple[float, float, float, float, tuple[int, int, int], float]] = []
        # Hidden Mini-Camera cursor discovery system (v0.13.0 Achievements!)
        self._camera_screen_rect: pygame.Rect | None = None
        self._cam_find_anim = 0.0
        self._cam_find_pos = (0.0, 0.0)
        self._camera_click_consumed = False
        self._death_recorded = False
        self._defeat_cause: str = ""  # "pit" (water/abyss/jetpack crash) vs "combat" (enemy -> amber crystallization!)
        self._p1_pit_death: bool = False
        self._p2_pit_death: bool = False
        self._p1_amber_progress: float = 0.0
        self._p2_amber_progress: float = 0.0
        self._amber_death_active: bool = False
        self._amber_death_done: bool = False
        self._amber_death_timer: float = 0.0
        self._amber_lock_burst: bool = False
        self.complete_show_defeat_title = False
        self.choice_prompt: tuple[str, str, str] | None = None
        self.choice_idx = 0
        self._fuel_sfx_timer = 0.0

        self._load_visuals()

    def _build_hero_actor(self, hero_id: str, spawn_x: float, spawn_y: float) -> tuple[Player, int]:
        """Builds a hero actor with exact progression, rewards, shop upgrades, Kira stealth & Creep pet rules."""
        actor = Player(hero_id, spawn_x, spawn_y)
        actor.damage_taken_mult = DIFFICULTY_MAP[self.difficulty][1]
        prog = self.engine.progression
        # Story-accurate gear rollback on early levels (just like hero_level!):
        # - Level 1 (Training Ground): Art enters WITHOUT Bakvit's sword and Phil WITHOUT Freezeball
        #   (they earn them on Level 1; Wave Arena always grants full arsenal separately!).
        if prog.has_reward(hero_id) and (self.wave_arena or self.level_num >= 2):
            actor.grant_level0_reward()
        start_lvl = prog.get_level_start_hero_level(self.level_num, hero_id)
        if start_lvl >= 2:
            actor.level_up_to_2(play_celebration=False)
        if start_lvl >= 3:
            actor.level_up_to_3(play_celebration=False)
        if start_lvl >= 4:
            actor.level_up_to_4(play_celebration=False)
        actor.apply_shop_upgrades(prog.shop_upgrades)
        if hero_id == "kira" and self.level_num >= 18 and actor.hero_level >= 4:
            actor.kira_stealth_unlocked = True
        if hero_id == "kira" and self.level_num >= 24:
            actor.kira_creep_mount_unlocked = True
        # Permanent shoulder Creep pet on Kira — STRICTLY Levels 6..17!
        # (Levels 1..4: Kira has NOT met Creep yet; Level 5: Creep flies in with Golden Key;
        #  Level 17 end: kidnapped; Levels 18..20: missing; Level 21+: Creep has grown to player size!)
        if (
            hero_id == "kira"
            and 6 <= self.level_num <= 17
            and prog.kira_creep_visible
            and (
                prog.kira_creep_pet
                or prog.unlocked_level >= 6
                or 5 in prog.completed_levels
            )
        ):
            actor.has_creep_pet = True
        if self.level_num == 20 and hero_id == "vic":
            actor.can_repair = True
        skin_id = prog.get_equipped_skin(hero_id)
        setattr(actor, "skin_accent_color", get_skin(hero_id, skin_id).accent_color)
        return actor, start_lvl

    def _living_players(self) -> List[Player]:
        out = []
        if self.player.alive:
            out.append(self.player)
        if self.player2 is not None and self.player2.alive:
            out.append(self.player2)
        return out

    def _any_player_alive(self) -> bool:
        return self.player.alive or (self.player2 is not None and self.player2.alive)

    def _record_active_bestiary_encounters(self) -> None:
        cls_map = {
            "TrainingDummy": "dummy",
            "RoboRat": "rat",
            "ShadowLizard": "lizard",
            "MorgartRobot": "robot",
            "FlyingMorgartRobot": "flyer",
            "HecatoncheirBoss": "hecatoncheir",
            "HecatoncheirFistBoss": "hecatoncheir",
            "KarkinosBoss": "karkinos",
            "ZombieVeggie": "veggie",
            "PiggyBankBoss": "piggy",
            "VellEnemy": "vell",
            "CarnivorousTreeEnemy": "tree",
            "CyberBeeEnemy": "bee",
            "ChupacabraThiefEnemy": "chupa",
            "GlitchStalkerBoss": "stalker",
            "CrawlingCable": "cable",
            "MourgarthBoss": "mourgarth",
            "MorgartRobotPlus": "robot_plus",
            "MourgarthArmedBoss": "mourgarth_armed",
            "TVMonsterBoss": "tv_monster",
            "ScorpionBoss": "scorpion",
            "CentipedeEnemy": "centipede",
            "TrashMonsterBoss": "trash_monster",
            "MorgartRobotCrimson": "robot_crimson",
            "PossessedCitizenEnemy": "possessed_citizen",
            "FinalMourgarthBoss": "final_mourgarth",
        }
        prog = self.engine.progression
        for enemy in self.director.enemies:
            bid = cls_map.get(type(enemy).__name__)
            if bid and bid not in prog.encountered_enemies:
                prog.record_enemy_encounter(bid)
        # Also catch special boss references stored outside director.enemies (e.g. Castle Giant / Karkinos / Piggy)
        for attr in ("boss", "hecatoncheir", "karkinos", "piggy", "mourgarth", "stalker", "scorpion", "tv_monster"):
            obj = getattr(self.director, attr, None)
            if obj is not None:
                bid = cls_map.get(type(obj).__name__)
                if bid and bid not in prog.encountered_enemies:
                    prog.record_enemy_encounter(bid)

    def _sync_director_active_player(self) -> None:
        """Keeps all level directors seamlessly following the living survivor if P1 falls in 2P Co-op!"""
        if self.player2 is None:
            return
        if self.player.alive:
            if getattr(self.director, "player", None) is not self.player:
                self.director.player = self.player
        elif self.player2.alive:
            if getattr(self.director, "player", None) is not self.player2:
                self.director.player = self.player2

    def _nearest_living_player(self, x: float) -> Player:
        """Returns the nearest visible living player to X (or nearest living if all invisible / solo)."""
        living = self._living_players()
        if not living:
            return self.player
        visible = [p for p in living if not p.is_invisible]
        pool = visible if visible else living
        return min(pool, key=lambda p: abs(p.box.centerx - x))

    def _sync_coop_enemies(self, world_w: float) -> None:
        if self.player2 is not None and self.difficulty != "peaceful":
            self.coop.sync_enemies(self.director, world_w)

    def _load_visuals(self) -> None:
        sp = self.engine.sprites
        self.sky = sp.load_tile("parallax_sky.png").convert()
        self.mountains = sp.load_tile("parallax_mountains.png")
        self.pines = sp.load_tile("parallax_pines.png")
        self.ground_tile = sp.load_tile("alpine_ground.png").convert()

        # Sewers assets
        self.sewer_bg = sp.load_tile("sewer_bg.png").convert()
        self.sewer_tile = sp.load_tile("sewer_stone.png").convert()
        self.exit_pipe_img = sp.load_tile("sewer_pipe_exit.png")
        self.burst_pipe_frames, _ = sp.load_strip(TILES_DIR / "sewer_burst_pipe.png", 44, 46)

        # Light Fantasy Farm assets (detailed valley + walk-in 3-layer medieval wooden hut!)
        self.farm_sky = sp.load_tile("farm_sky.png").convert()
        self.farm_valley = sp.load_tile("farm_valley.png")
        self.farm_windmill_frames, _ = sp.load_strip(TILES_DIR / "farm_windmill.png", 76, 92)
        self.farm_windmill_tower = sp.load_tile("farm_windmill_tower.png")
        self.farm_grass = sp.load_tile("farm_grass.png").convert()
        self.farm_corn = sp.load_tile("farm_corn_wall.png")
        self.farm_hut_interior = sp.load_tile("farm_hut_interior.png")
        self.farm_hut_exterior = sp.load_tile("farm_hut_exterior.png").copy()  # per-scene copy for smooth alpha fade
        self.farm_hut_roof = sp.load_tile("farm_hut_roof.png")
        self.farm_crate_frames, _ = sp.load_strip(TILES_DIR / "farm_crate.png", 32, 26)
        self.farm_fruit_frames, _ = sp.load_strip(TILES_DIR / "farm_fruit.png", 16, 16)
        self.farm_fruit_held = sp.load_tile("farm_fruit_held.png")

        # Pre-baked Level-Up celestial beam surfaces (zero per-frame allocations -> 60 FPS!)
        self._lu_beam_outer = pygame.Surface((46, VIRTUAL_HEIGHT), pygame.SRCALPHA)
        self._lu_beam_outer.fill((255, 212, 84, 92))
        self._lu_beam_mid = pygame.Surface((24, VIRTUAL_HEIGHT), pygame.SRCALPHA)
        self._lu_beam_mid.fill((255, 236, 146, 145))
        self._lu_beam_core = pygame.Surface((10, VIRTUAL_HEIGHT), pygame.SRCALPHA)
        self._lu_beam_core.fill((255, 254, 236, 195))

        self.pipe_img = sp.load_tile("modern_pipe.png")
        self.pipe_img_flip = pygame.transform.flip(self.pipe_img, True, False)
        self.torch_frames, _ = sp.load_strip(TILES_DIR / "torch.png", 12, 24)
        self.cam_frames_r, self.cam_frames_l = sp.load_strip(TILES_DIR / "hidden_camera.png", 10, 8)

        # Pre-baked glow & overlay surfaces (locked 60 FPS)
        self._torch_glows = []
        for rad in (16, 18, 20):
            g = pygame.Surface((48, 48), pygame.SRCALPHA)
            pygame.draw.circle(g, (238, 124, 46, 32), (24, 24), rad)
            self._torch_glows.append(g)
        self._fire_glow = pygame.Surface((28, 28), pygame.SRCALPHA)
        pygame.draw.circle(self._fire_glow, (248, 124, 38, 72), (14, 14), 12)
        self._ice_glow = pygame.Surface((28, 28), pygame.SRCALPHA)
        pygame.draw.circle(self._ice_glow, (96, 214, 255, 76), (14, 14), 12)
        self._energy_glow = pygame.Surface((28, 28), pygame.SRCALPHA)
        pygame.draw.circle(self._energy_glow, (92, 238, 255, 72), (14, 14), 12)
        pygame.draw.circle(self._energy_glow, (255, 234, 112, 64), (14, 14), 8)
        # Pre-baked radiant crimson-gold aura for Art's imposing energy tower-shields (60 FPS!)
        self._art_shield_glow = pygame.Surface((28, 54), pygame.SRCALPHA)
        pygame.draw.ellipse(self._art_shield_glow, (238, 56, 52, 58), (0, 0, 28, 54))
        pygame.draw.ellipse(self._art_shield_glow, (255, 168, 72, 74), (5, 5, 18, 44))
        self._pause_dim = pygame.Surface((VIRTUAL_WIDTH * UI_SCALE, VIRTUAL_HEIGHT * UI_SCALE))
        self._pause_dim.fill((6, 6, 12))
        self._pause_dim.set_alpha(178)
        self._defeat_dim = pygame.Surface((VIRTUAL_WIDTH * UI_SCALE, VIRTUAL_HEIGHT * UI_SCALE))
        self._defeat_dim.fill((22, 6, 10))
        self._defeat_dim.set_alpha(188)

        self.bolt_r, self.bolt_l = sp.load_strip(SPRITES_DIR / "proj_bolt.png", 12, 5)
        self.fire_r, self.fire_l = sp.load_strip(SPRITES_DIR / "proj_fireball.png", 16, 16)
        self.ice_r, self.ice_l = sp.load_strip(SPRITES_DIR / "proj_freezeball.png", 16, 16)
        self.energy_r, self.energy_l = sp.load_strip(SPRITES_DIR / "proj_energyball.png", 16, 16)
        self.timeball_r, self.timeball_l = sp.load_strip(SPRITES_DIR / "proj_timeball.png", 16, 16)
        self.jet_bolt_r, self.jet_bolt_l = sp.load_strip(SPRITES_DIR / "proj_jet_bolt.png", 14, 7)
        self.jetpack_pickup_frames, _ = sp.load_strip(TILES_DIR / "jetpack_pickup.png", 28, 32)
        self.jetpack_worn_r, self.jetpack_worn_l = sp.load_strip(SPRITES_DIR / "jetpack_worn.png", 20, 28)
        self.blocked_pipe_img = sp.load_tile("blocked_pipe.png")
        self.gorge_pillar_img = sp.load_tile("gorge_pillar.png")

        # Level 5: The Living Quarter assets (Light+Dark Fantasy mix, Creep pet, Stone Gate & Boss Karkinos!)
        self.quarter_sky = sp.load_tile("quarter_sky.png").convert()
        self.quarter_towers = sp.load_tile("quarter_towers.png")
        self.quarter_stone = sp.load_tile("quarter_stone.png").convert()
        self.quarter_gate_img = sp.load_tile("quarter_gate.png")
        self.golden_key_img = sp.load_tile("golden_key.png")
        self.creep_fly_r, self.creep_fly_l = sp.load_strip(SPRITES_DIR / "creep_fly.png", 36, 34)
        self.creep_pet_r, self.creep_pet_l = sp.load_strip(SPRITES_DIR / "creep_pet.png", 22, 22)
        self.karkinos_body_frames, _ = sp.load_strip(SPRITES_DIR / "karkinos_body.png", 128, 118)
        self.karkinos_claw_frames, _ = sp.load_strip(SPRITES_DIR / "karkinos_claw.png", 76, 48)
        # Pre-baked flash/frost variants for Karkinos (zero per-frame Surface.copy -> locked 60 FPS!)
        self.karkinos_body_flash = []
        self.karkinos_body_frost = []
        for f in self.karkinos_body_frames:
            fl = f.copy()
            fl.fill((255, 255, 255, 0), special_flags=pygame.BLEND_RGBA_ADD)
            self.karkinos_body_flash.append(fl)
            fr = f.copy()
            fr.fill((55, 130, 195, 0), special_flags=pygame.BLEND_RGBA_ADD)
            self.karkinos_body_frost.append(fr)
        self.karkinos_claw_flash = []
        for f in self.karkinos_claw_frames:
            fl = f.copy()
            fl.fill((255, 255, 255, 0), special_flags=pygame.BLEND_RGBA_ADD)
            self.karkinos_claw_flash.append(fl)

        # Level 6: The Shop assets (brighter alpine sky + huge 3-layer seamless walk-in medieval Shop + display stands & item icons!)
        self.shop_sky = sp.load_tile("shop_sky.png").convert()
        self.shop_interior = sp.load_tile("shop_interior.png")
        self.shop_exterior = sp.load_tile("shop_exterior.png").copy()  # per-scene copy for smooth alpha fade
        self.shop_roof = sp.load_tile("shop_roof.png")
        self.shop_pedestal = sp.load_tile("shop_pedestal.png")
        self.shop_pedestal_empty = sp.load_tile("shop_pedestal_empty.png")
        self.shop_item_icons: Dict[str, pygame.Surface] = {
            "art_speed": sp.load_tile("shop_icon_art_speed.png"),
            "kira_style": sp.load_tile("shop_icon_kira_style.png"),
            "phil_extra_spells": sp.load_tile("shop_icon_phil_extra_spells.png"),
            "vic_extra_fireball": sp.load_tile("shop_icon_vic_extra_fireball.png"),
        }
        self.coin_icon = sp.load_tile("coin_icon.png")

        # Level 7: The Bridge assets (Forest Toll Gate, Forest Edge, Boss PiggyBank w/ pre-baked flash/frost -> 60 FPS!)
        self.bridge_gate_frames, _ = sp.load_strip(TILES_DIR / "bridge_gate.png", 64, 112)
        self.bridge_forest_edge = sp.load_tile("bridge_forest_edge.png")
        self.piggy_body_frames, _ = sp.load_strip(SPRITES_DIR / "piggy_body.png", 116, 76)
        self.piggy_body_flash = []
        self.piggy_body_frost = []
        for f in self.piggy_body_frames:
            fl = f.copy()
            fl.fill((255, 255, 255, 0), special_flags=pygame.BLEND_RGBA_ADD)
            self.piggy_body_flash.append(fl)
            fr = f.copy()
            fr.fill((55, 130, 195, 0), special_flags=pygame.BLEND_RGBA_ADD)
            self.piggy_body_frost.append(fr)

        # Level 8: Forest Glade (Avatar-style mythical Pandora forest!)
        self.forest_sky = sp.load_tile("forest_sky.png").convert()
        self.forest_trunks = sp.load_tile("forest_trunks.png")
        self.forest_stone = sp.load_tile("forest_stone.png").convert()
        self.forest_canopy = sp.load_tile("forest_canopy.png")
        self.vell_arrow_img = sp.load_image(SPRITES_DIR / "proj_vell_arrow.png")
        self.bee_stinger_img = sp.load_image(SPRITES_DIR / "proj_stinger.png")

        # Level 10: Unknown location (Surreal Cosmic Out-of-Bounds Void + Chupacabra!)
        self.void_sky = sp.load_tile("void_sky.png").convert()
        self.void_platform = sp.load_tile("void_platform.png").convert()
        self.void_piano = sp.load_image(SPRITES_DIR / "void_piano.png")
        self.void_cube = sp.load_image(SPRITES_DIR / "void_cube.png")
        self.void_weapon = sp.load_image(SPRITES_DIR / "void_weapon.png")
        self.void_rock = sp.load_image(SPRITES_DIR / "void_rock.png")
        self.chupa_anim = AnimationController(
            self._load_enemy_lib("chupa", 48, 48, {"idle": (5.0, True), "run": (12.0, True), "apologize": (5.0, True)}),
            "idle",
        )
        # Pre-generate deterministic floating surreal cosmic junk (grand pianos, cubes, weapons, rocks, squares) & lasers!
        vrng = random.Random(1010)
        kinds = ("piano", "cube", "weapon", "rock", "square", "cube", "rock", "piano", "weapon", "square")
        self._void_objects = []
        for i in range(44):
            kind = kinds[i % len(kinds)]
            wx = 20.0 + i * 62.0 + vrng.uniform(-16.0, 16.0)
            wy = vrng.uniform(14.0, 178.0)
            par = vrng.uniform(0.28, 0.72)
            amp = vrng.uniform(4.0, 11.0)
            ph = vrng.uniform(0.0, math.tau)
            self._void_objects.append((kind, wx, wy, par, amp, ph))
        lcols = ((255, 64, 188), (64, 244, 255), (255, 214, 72), (168, 84, 255), (72, 255, 168))
        self._void_lasers = []
        for i in range(18):
            lx0 = 40.0 + i * 145.0 + vrng.uniform(-30.0, 30.0)
            ly0 = vrng.uniform(-10.0, 60.0)
            lx1 = lx0 + vrng.uniform(-120.0, 150.0)
            ly1 = vrng.uniform(170.0, 275.0)
            self._void_lasers.append((lx0, ly0, lx1, ly1, lcols[i % len(lcols)], vrng.uniform(0.0, math.tau)))

        # Level 11: The hidden village (Withered Forest <-> Avatar Treehouse Village, Villagers, King & Butterfly!)
        self.withered_sky = sp.load_tile("withered_sky.png").convert()
        self.withered_trunks = sp.load_tile("withered_trunks.png")
        self.withered_stone = sp.load_tile("withered_stone.png").convert()
        self.withered_canopy = sp.load_tile("withered_canopy.png")
        self.withered_flora_frames, _ = sp.load_strip(TILES_DIR / "withered_flora.png", 40, 36)
        self.stone_portal_frames, _ = sp.load_strip(TILES_DIR / "stone_portal.png", 76, 92)
        self.village_sky = sp.load_tile("village_sky.png").convert()
        self.village_bg_trees = sp.load_tile("village_bg_trees.png")
        self.village_house = sp.load_tile("village_house.png")
        self.village_house_b = sp.load_tile("village_house_b.png")
        self.village_castle_int = sp.load_tile("village_castle_int.png")
        self.village_castle_ext = sp.load_tile("village_castle_ext.png").copy()
        self.villager_male_r, self.villager_male_l = sp.load_strip(SPRITES_DIR / "villager_male.png", 44, 52)
        self.villager_female_r, self.villager_female_l = sp.load_strip(SPRITES_DIR / "villager_female.png", 44, 52)
        self.king_r, self.king_l = sp.load_strip(SPRITES_DIR / "king_idle.png", 52, 58)
        self.vell_butterfly_r, self.vell_butterfly_l = sp.load_strip(SPRITES_DIR / "vell_butterfly.png", 24, 20)
        self.forest_pearl_frames, _ = sp.load_strip(SPRITES_DIR / "forest_pearl.png", 16, 16)
        self.feast_plate = sp.load_image(SPRITES_DIR / "feast_plate.png")
        self._portal_flash_surf = pygame.Surface((VIRTUAL_WIDTH, VIRTUAL_HEIGHT))
        self._portal_flash_surf.fill((128, 250, 255))

        # Level 12: Level editor (Petrifying Tentacle Boss + Level-10-style Cosmic Editor Room!)
        self.stalker_body_r, self.stalker_body_l = sp.load_strip(SPRITES_DIR / "stalker_body.png", 96, 112)
        self.stalker_atk_r, self.stalker_atk_l = sp.load_strip(SPRITES_DIR / "stalker_attack.png", 96, 112)
        self.stalker_flash_r = []
        self.stalker_flash_l = []
        for fr, fl in zip(self.stalker_body_r, self.stalker_body_l):
            sfr = fr.copy()
            sfr.fill((255, 255, 255, 0), special_flags=pygame.BLEND_RGBA_ADD)
            self.stalker_flash_r.append(sfr)
            sfl = fl.copy()
            sfl.fill((255, 255, 255, 0), special_flags=pygame.BLEND_RGBA_ADD)
            self.stalker_flash_l.append(sfl)
        self.petrify_bolt_r, self.petrify_bolt_l = sp.load_strip(SPRITES_DIR / "proj_petrify.png", 16, 10)
        self.editor_sky = sp.load_tile("editor_sky.png").convert()
        self.editor_floor = sp.load_tile("editor_floor.png").convert()
        self.editor_console = sp.load_tile("editor_console.png")

        # Level 13: Throne room (Mourgarth 4-armed boss, immortal floor plug-cables, 2-floor dark tech chamber!)
        self.mourgarth_idle_r, self.mourgarth_idle_l = sp.load_strip(SPRITES_DIR / "mourgarth_idle.png", 96, 118)
        self.mourgarth_atk_r, self.mourgarth_atk_l = sp.load_strip(SPRITES_DIR / "mourgarth_attack.png", 96, 118)
        self.mourgarth_flash_r = []
        self.mourgarth_flash_l = []
        for fr, fl in zip(self.mourgarth_idle_r, self.mourgarth_idle_l):
            mfr = fr.copy()
            mfr.fill((255, 255, 255, 0), special_flags=pygame.BLEND_RGBA_ADD)
            self.mourgarth_flash_r.append(mfr)
            mfl = fl.copy()
            mfl.fill((255, 255, 255, 0), special_flags=pygame.BLEND_RGBA_ADD)
            self.mourgarth_flash_l.append(mfl)
        self.cable_head_r, self.cable_head_l = sp.load_strip(SPRITES_DIR / "cable_head.png", 28, 16)
        self.throne_bg = sp.load_tile("throne_bg.png").convert()
        self.throne_floor = sp.load_tile("throne_floor.png").convert()
        self.throne_catwalk = sp.load_tile("throne_catwalk.png")
        self.throne_seat = sp.load_tile("throne_seat.png")
        self.throne_console = sp.load_tile("throne_console.png")
        # Build crisp Mourgarth dialogue portrait directly from his head/shoulders sprite!
        self.mourgarth_portrait = pygame.Surface((44, 44), pygame.SRCALPHA)
        self.mourgarth_portrait.fill((10, 18, 28, 255))
        pygame.draw.rect(self.mourgarth_portrait, (54, 224, 218), (0, 0, 44, 44), 2)
        crop_m = self.mourgarth_idle_r[0].subsurface(pygame.Rect(22, 2, 48, 48))
        self.mourgarth_portrait.blit(pygame.transform.scale(crop_m, (40, 40)), (2, 2))

        # Level 14: Moukgarth's lair (4-Weapon Mourgarth, older dilapidated vault, amber crystal prison!)
        self.mourgarth_armed_idle_r, self.mourgarth_armed_idle_l = sp.load_strip(SPRITES_DIR / "mourgarth_armed_idle.png", 96, 118)
        self.mourgarth_armed_atk_r, self.mourgarth_armed_atk_l = sp.load_strip(SPRITES_DIR / "mourgarth_armed_attack.png", 96, 118)
        self.mourgarth_armed_flash_r = []
        self.mourgarth_armed_flash_l = []
        for fr, fl in zip(self.mourgarth_armed_idle_r, self.mourgarth_armed_idle_l):
            mfr = fr.copy()
            mfr.fill((255, 255, 255, 0), special_flags=pygame.BLEND_RGBA_ADD)
            self.mourgarth_armed_flash_r.append(mfr)
            mfl = fl.copy()
            mfl.fill((255, 255, 255, 0), special_flags=pygame.BLEND_RGBA_ADD)
            self.mourgarth_armed_flash_l.append(mfl)
        self.lair_old_bg = sp.load_tile("lair_old_bg.png").convert()
        self.lair_old_floor = sp.load_tile("lair_old_floor.png").convert()
        self.lair_old_catwalk = sp.load_tile("lair_old_catwalk.png")
        self.amber_crystal_img = sp.load_image(SPRITES_DIR / "amber_crystal.png")

        # Level 15: Communication tower (CRT TV-cube shaft + Holographic TV-Monster Boss!)
        self.tower_bg = sp.load_tile("tower_bg.png").convert()
        self.tv_idle_r, self.tv_idle_l = sp.load_strip(SPRITES_DIR / "tv_monster_idle.png", 72, 84)
        self.tv_atk_r, self.tv_atk_l = sp.load_strip(SPRITES_DIR / "tv_monster_attack.png", 72, 84)
        self.tv_remote_r, self.tv_remote_l = sp.load_strip(SPRITES_DIR / "tv_monster_remote.png", 72, 84)
        self.tv_tp_r, self.tv_tp_l = sp.load_strip(SPRITES_DIR / "tv_monster_teleport.png", 72, 84)
        self.tv_crawl_r, self.tv_crawl_l = sp.load_strip(SPRITES_DIR / "tv_monster_crawl.png", 72, 84)
        self.tv_flash_r = []
        self.tv_flash_l = []
        for fr, fl in zip(self.tv_idle_r, self.tv_idle_l):
            mfr = fr.copy()
            mfr.fill((255, 255, 255, 0), special_flags=pygame.BLEND_RGBA_ADD)
            self.tv_flash_r.append(mfr)
            mfl = fl.copy()
            mfl.fill((255, 255, 255, 0), special_flags=pygame.BLEND_RGBA_ADD)
            self.tv_flash_l.append(mfl)

        # Level 16: Fuel mine (Turquoise Crystal Scorpion, Centipedes, Miners, Minecart, Crashed Hover-Aircraft!)
        self.scorp_idle_r, self.scorp_idle_l = sp.load_strip(SPRITES_DIR / "scorpion_idle.png", 112, 88)
        self.scorp_atk_r, self.scorp_atk_l = sp.load_strip(SPRITES_DIR / "scorpion_attack.png", 112, 88)
        self.scorp_beam_r, self.scorp_beam_l = sp.load_strip(SPRITES_DIR / "scorpion_beam.png", 112, 88)
        self.scorp_spit_r, self.scorp_spit_l = sp.load_strip(SPRITES_DIR / "scorpion_spit.png", 112, 88)
        self.scorp_flash_r = []
        self.scorp_flash_l = []
        for fr, fl in zip(self.scorp_idle_r, self.scorp_idle_l):
            sfr = fr.copy()
            sfr.fill((255, 255, 255, 0), special_flags=pygame.BLEND_RGBA_ADD)
            self.scorp_flash_r.append(sfr)
            sfl = fl.copy()
            sfl.fill((255, 255, 255, 0), special_flags=pygame.BLEND_RGBA_ADD)
            self.scorp_flash_l.append(sfl)
        self.centi_r, self.centi_l = sp.load_strip(SPRITES_DIR / "centipede_walk.png", 36, 16)
        self.miner_strips: Dict[str, Dict[str, tuple[List[pygame.Surface], List[pygame.Surface]]]] = {}
        for mk in ("mira", "brom", "zik", "elder", "typical"):
            self.miner_strips[mk] = {
                "idle": sp.load_strip(SPRITES_DIR / f"miner_{mk}.png", 44, 56),
                "walk": sp.load_strip(SPRITES_DIR / f"miner_{mk}_walk.png", 44, 56),
                "mine": sp.load_strip(SPRITES_DIR / f"miner_{mk}_mine.png", 44, 56),
            }
        def _make_miner_portrait(mk: str, border_col: tuple[int, int, int]) -> pygame.Surface:
            p = pygame.Surface((44, 44), pygame.SRCALPHA)
            p.fill((16, 28, 36, 255))
            pygame.draw.rect(p, border_col, (0, 0, 44, 44), 2)
            crop = self.miner_strips[mk]["idle"][0][0].subsurface(pygame.Rect(8, 2, 28, 28))
            p.blit(pygame.transform.scale(crop, (40, 40)), (2, 2))
            return p

        self.miner_portrait = _make_miner_portrait("mira", (188, 128, 248))
        self.miner_brom_portrait = _make_miner_portrait("brom", (104, 198, 255))
        self.miner_zik_portrait = _make_miner_portrait("zik", (246, 186, 98))
        self.minecart_frames, self.minecart_frames_l = sp.load_strip(SPRITES_DIR / "minecart.png", 48, 28)
        self.aircraft_frames, self.aircraft_frames_l = sp.load_strip(SPRITES_DIR / "fuel_aircraft.png", 72, 40)
        self.mine_cave_bg = sp.load_tile("mine_cave_bg.png").convert()
        self.mine_shaft_mid = sp.load_tile("mine_shaft_mid.png")
        self.mine_platform_tile = sp.load_tile("mine_platform_tile.png")
        self.mine_village_bg = sp.load_tile("mine_village_bg.png").convert()
        self.mine_hut = sp.load_tile("mine_hut.png")
        self.mine_hut_tall = sp.load_tile("mine_hut_tall.png")
        self.mine_crystal_vein = sp.load_tile("mine_crystal_vein.png")
        # Level 21: 4K Filhdor stately medieval village tiles!
        self.filhdor_village_bg = sp.load_tile("filhdor_village_bg.png").convert()
        self.filhdor_hut = sp.load_tile("filhdor_hut.png")
        self.filhdor_hut_tall = sp.load_tile("filhdor_hut_tall.png")
        self.filhdor_fountain = sp.load_tile("filhdor_fountain.png")
        self.filhdor_cobble_tile = sp.load_tile("filhdor_cobble_tile.png")
        self.creep_grown_r, self.creep_grown_l = sp.load_strip(SPRITES_DIR / "creep_grown.png", 64, 56)
        # Level 22: The Ruins (Nano Banana 3 ancient cliff ruins backdrop + carved stone tiles + Lena NPC/portrait!)
        self.nb_ruins_bg = (
            sp.load_tile("nb_ruins_bg.png").convert()
            if (TILES_DIR / "nb_ruins_bg.png").exists()
            else self.nb_junk_night_far
        )
        # Level 25: Final — Nano Banana 3 overcast nighttime St. Petersburg courtyard-well (дом-колодец)!
        self.nb_final_spb_bg = (
            pygame.transform.smoothscale(sp.load_tile("nb_final_spb_bg.png").convert(), (640, VIRTUAL_HEIGHT))
            if (TILES_DIR / "nb_final_spb_bg.png").exists()
            else None
        )
        self.ruins_tile = sp.load_tile("ruins_tile.png").convert()
        self.ruins_plat_tile = sp.load_tile("ruins_plat_tile.png")
        self.ruins_pillar = sp.load_tile("ruins_pillar.png")
        self.ruins_arch = sp.load_tile("ruins_arch.png")
        self.ruins_brazier = sp.load_tile("ruins_brazier.png")
        lena_idle_clip = sp.load_hero_clips("lena")["idle"]
        self.lena_npc_r = lena_idle_clip.frames_right
        self.lena_npc_l = lena_idle_clip.frames_left
        self.lena_portrait = pygame.Surface((44, 44), pygame.SRCALPHA)
        self.lena_portrait.fill((22, 34, 28, 255))
        pygame.draw.rect(self.lena_portrait, (74, 232, 138), (0, 0, 44, 44), 2)
        ln0 = self.lena_npc_r[0]
        lw, lh = ln0.get_size()
        cw = min(28, lw)
        ch = min(28, lh)
        crop_ln = ln0.subsurface(pygame.Rect(max(0, (lw - cw) // 2), 0, cw, ch))
        self.lena_portrait.blit(pygame.transform.scale(crop_ln, (40, 40)), (2, 2))
        self._dj_pad_pos: Optional[tuple[float, float]] = None
        self._dj_pad_timer: float = 0.0

        # Level 17: The edge of the map (500 HP Trash Monster Boss, Broken Cabin, Scrap Covers & Ocean Island!)
        self.trash_strips: Dict[str, tuple[List[pygame.Surface], List[pygame.Surface]]] = {}
        for tk in ("idle", "walk", "charge", "fire", "magnet", "melee"):
            self.trash_strips[tk] = sp.load_strip(SPRITES_DIR / f"trash_{tk}.png", 112, 108)
        self.trash_flash_r, self.trash_flash_l = [], []
        for fr, fl in zip(self.trash_strips["idle"][0], self.trash_strips["idle"][1]):
            tfr = fr.copy()
            tfr.fill((255, 255, 255, 0), special_flags=pygame.BLEND_RGBA_ADD)
            self.trash_flash_r.append(tfr)
            tfl = fl.copy()
            tfl.fill((255, 255, 255, 0), special_flags=pygame.BLEND_RGBA_ADD)
            self.trash_flash_l.append(tfl)
        self.trash_cabin_frames, _ = sp.load_strip(SPRITES_DIR / "trash_cabin_broken.png", 60, 52)
        self.trash_fire_r, self.trash_fire_l = sp.load_strip(SPRITES_DIR / "proj_trash_fire.png", 14, 10)
        self.junk_cover_imgs = [sp.load_tile(f"junk_cover_{i}.png") for i in range(3)]
        self.junk_island_bg = sp.load_tile("junk_island_bg.png").convert()
        self.junk_mound_bg = sp.load_tile("junk_mound_bg.png")
        self.junk_island_tile = sp.load_tile("junk_island_tile.png")

        # Level 18: Petersburg (Historic Saint Petersburg courtyard, facades, vaulted arch, поребрик, streetlamps & courtyard cat!)
        self.spb_skyline = sp.load_tile("spb_skyline.png").convert()
        self.spb_facades = sp.load_tile("spb_facades.png")
        self.spb_archway = sp.load_tile("spb_archway.png")
        self.spb_ground_tile = sp.load_tile("spb_ground_tile.png").convert()
        self.spb_lamp = sp.load_tile("spb_lamp.png")
        self.spb_cat_r, self.spb_cat_l = sp.load_strip(SPRITES_DIR / "spb_cat.png", 20, 16)
        self._spb_lamp_glow = pygame.Surface((64, 64), pygame.SRCALPHA)
        pygame.draw.circle(self._spb_lamp_glow, (255, 212, 132, 34), (32, 32), 30)
        pygame.draw.circle(self._spb_lamp_glow, (255, 228, 164, 58), (32, 32), 16)
        spb_rng = random.Random(1703)
        self._spb_rain = [
            (spb_rng.uniform(0.0, float(VIRTUAL_WIDTH)), spb_rng.uniform(0.0, float(VIRTUAL_HEIGHT)), spb_rng.uniform(145.0, 215.0), spb_rng.randint(5, 9))
            for _ in range(54)
        ]

        # v0.19.0: Physical animated coins + Level 19 Comeback Morgarth (Nighttime Scrap Island & Flying Dropship!)
        self.coin_drops: List[CoinDrop] = []
        self._pending_level_complete_ev: Optional[WaveEvent] = None
        self._victory_celebrate_timer: float = 0.0
        self._victory_celebrate_ev: Optional[WaveEvent] = None
        self.coin_spin_frames, _ = sp.load_strip(SPRITES_DIR / "coin_spin.png", 10, 10)
        self.coin_big_frames, _ = sp.load_strip(SPRITES_DIR / "coin_big_spin.png", 14, 14)
        self.morgart_dropship_frames, _ = sp.load_strip(SPRITES_DIR / "morgart_dropship.png", 108, 56)
        self.junk_night_bg = sp.load_tile("junk_night_bg.png").convert()
        self.junk_night_mound = sp.load_tile("junk_night_mound.png")
        self.junk_night_tile = sp.load_tile("junk_night_tile.png")
        self.junk_night_cover_imgs = [sp.load_tile(f"junk_night_cover_{i}.png") for i in range(3)]

        # 2.5D Parallax Depth Engine (all 19 levels: mid haze, volumetric rays, z-near foreground & vignette!)
        self.parallax_fx = ParallaxDepthFX()
        self.visual_juice = LevelVisualJuice(self.level)
        self.boss_intro = BossIntroOverlay()
        self.squad_tactics = EnemySquadTactics()
        self.footsteps = SurfaceFootstepAudio()
        self.nb_forest_far = sp.load_tile("nb_forest_far.png").convert() if (TILES_DIR / "nb_forest_far.png").exists() else None
        self.nb_throne_far = sp.load_tile("nb_throne_far.png").convert() if (TILES_DIR / "nb_throne_far.png").exists() else None
        self.nb_junk_night_far = sp.load_tile("nb_junk_night_far.png").convert() if (TILES_DIR / "nb_junk_night_far.png").exists() else None

        # Level 20: Mothership (Exoskeleton, Giant Mothership, Rocket Barrage, Cargo Hold & Freed Tribe!)
        self.exo_broken_img = sp.load_image(SPRITES_DIR / "exo_broken.png")
        self.exo_vic_fly_frames, _ = sp.load_strip(SPRITES_DIR / "exo_vic_fly.png", 58, 52)
        self.mothership_hull_frames, _ = sp.load_strip(SPRITES_DIR / "mothership_hull.png", 220, 130)
        self.rocket_frames, _ = sp.load_strip(SPRITES_DIR / "rocket_missile.png", 20, 8)
        self.mothership_floor = sp.load_tile("mothership_floor.png").convert()
        self.mothership_crate = sp.load_tile("mothership_crate.png")
        self.nb_mothership_sky = (
            sp.load_tile("nb_mothership_sky.png").convert()
            if (TILES_DIR / "nb_mothership_sky.png").exists()
            else self.junk_night_bg
        )
        self.nb_mothership_hold = (
            sp.load_tile("nb_mothership_hold.png").convert()
            if (TILES_DIR / "nb_mothership_hold.png").exists()
            else sp.load_tile("mothership_bg_fallback.png").convert()
        )

        self._p1_skin: str = self.engine.progression.get_equipped_skin(self.hero_id)
        self._p2_skin: str = (
            self.engine.progression.get_equipped_skin(self.hero2_id)
            if self.hero2_id is not None
            else "default"
        )
        self._skin_fx_timer: float = 0.0
        self._p2_skin_fx_timer: float = 0.0
        self._vic_charge_timer: float = 0.0
        self._p2_vic_charge_timer: float = 0.0
        self.hero_clip_sets: Dict[str, Dict[str, AnimationClip]] = {}
        for hid in [h for h in (self.hero_id, self.hero2_id) if h is not None]:
            skin_id = self.engine.progression.get_equipped_skin(hid)
            if hid not in self.hero_clip_sets:
                self.hero_clip_sets[hid] = sp.load_hero_clips(hid, skin_id=skin_id)
            if hid == "art" and "art_sword" not in self.hero_clip_sets:
                self.hero_clip_sets["art_sword"] = sp.load_hero_clips("art_sword", skin_id=skin_id)
            elif hid == "phil" and "phil_ice" not in self.hero_clip_sets:
                self.hero_clip_sets["phil_ice"] = sp.load_hero_clips("phil_ice", skin_id=skin_id)
                self.hero_clip_sets["phil_energy"] = sp.load_hero_clips("phil_energy", skin_id=skin_id)
                self.hero_clip_sets["phil_time"] = sp.load_hero_clips("phil_time", skin_id=skin_id)
                self.hero_clip_sets["phil_unarmed"] = sp.load_hero_clips("phil_unarmed", skin_id=skin_id)
            elif hid == "lena" and "lena_unarmed" not in self.hero_clip_sets:
                self.hero_clip_sets["lena_unarmed"] = sp.load_hero_clips("lena_unarmed", skin_id=skin_id)
        self.player_anim = AnimationController(self.hero_clip_sets[self.hero_id], "idle")
        if self.hero2_id is not None:
            self.player2_anim = AnimationController(self.hero_clip_sets[self.hero2_id], "idle")

        def _build_skin_portrait(hid: str) -> pygame.Surface:
            sk_id = self.engine.progression.get_equipped_skin(hid)
            sk_obj = get_skin(hid, sk_id)
            p_surf = pygame.Surface((44, 44), pygame.SRCALPHA)
            p_surf.fill((18, 20, 32, 255))
            pygame.draw.rect(p_surf, sk_obj.accent_color, (0, 0, 44, 44), 2)
            pref_h = "art_sword" if (hid == "art" and self.engine.progression.art_sword_unlocked) else hid
            clips_h = self.hero_clip_sets.get(hid) or sp.load_hero_clips(pref_h, skin_id=sk_id)
            idle_clip = clips_h.get("idle") if clips_h else None
            _hf = idle_clip.frames_right[0] if (idle_clip and idle_clip.frames_right) else None
            if _hf is not None:
                _bb = _hf.get_bounding_rect()
                if _bb.width > 0 and _bb.height > 0:
                    _head_h = max(14, min(_hf.get_height() - _bb.top, int(_bb.height * 0.48)))
                    _h_bb = _hf.subsurface(pygame.Rect(0, _bb.top, _hf.get_width(), _head_h)).get_bounding_rect()
                    _cx_h = _h_bb.centerx if _h_bb.width > 0 else _bb.centerx
                    _top_h = max(0, _bb.top - 2)
                    _cw = max(28, min(_hf.get_width(), _h_bb.width + 6))
                else:
                    _cx_h = _hf.get_width() // 2
                    _top_h = 4
                    _cw = min(28, _hf.get_width())
                _ch = min(_cw, _hf.get_height() - _top_h)
                _rx = max(0, min(_hf.get_width() - _cw, _cx_h - _cw // 2))
                _crop_h = _hf.subsurface(pygame.Rect(_rx, _top_h, max(1, _cw), max(1, _ch)))
                p_surf.blit(pygame.transform.scale(_crop_h, (40, 40)), (2, 2))
            return p_surf

        self._hero_skin_portraits = {hid: _build_skin_portrait(hid) for hid in ("art", "kira", "phil", "vic", "masha", "lena")}
        self.hero_portrait = self._hero_skin_portraits.get(self.hero_id, _build_skin_portrait(self.hero_id))
        # Always match Lena's dialogue portrait to Lena's equipped Wardrobe skin (e.g. Salamander / Alpine / Swamp)!
        self.lena_portrait = self._hero_skin_portraits["lena"]
        self.dialogue.set_speaker_portraits(
            {
                "Мира:": self.miner_portrait,
                "Бром:": self.miner_brom_portrait,
                "Зик:": self.miner_zik_portrait,
                "Герой:": self.hero_portrait,
                "Арт:": self._hero_skin_portraits["art"],
                "Кира:": self._hero_skin_portraits["kira"],
                "Филл:": self._hero_skin_portraits["phil"],
                "Фил:": self._hero_skin_portraits["phil"],
                "Вик:": self._hero_skin_portraits["vic"],
                "Маша:": self._hero_skin_portraits["masha"],
                "Баквит:": self.backvit_portrait,
                "Моргарт:": self.mourgarth_portrait,
                "Ящерица:": self.lizard_portrait,
                "Саламандра:": self.lizard_portrait,
                "Фермер:": self.farmer_portrait,
                "Чупакабр:": self.chupa_portrait,
                "Король:": self.king_portrait,
                "Лена:": self.lena_portrait,
            }
        )

        b_clips: Dict[str, AnimationClip] = {}
        for key, fps, loop in (("idle", 5.0, True), ("talk", 9.0, True), ("appear", 8.0, False)):
            r, l = sp.load_strip(SPRITES_DIR / f"backvit_{key}.png", 36, 44)
            b_clips[key] = AnimationClip(r, l, fps=fps, loop=loop)
        self.backvit_anim = AnimationController(b_clips, "idle")

        # Farmer NPC animations
        f_idle_r, f_idle_l = sp.load_strip(SPRITES_DIR / "farmer_idle.png", 44, 52)
        f_cap_r, f_cap_l = sp.load_strip(SPRITES_DIR / "farmer_captured.png", 44, 52)
        self.farmer_anim = AnimationController(
            {"idle": AnimationClip(f_idle_r, f_idle_l, 4.5, True), "captured": AnimationClip(f_cap_r, f_cap_l, 5.0, True)},
            "idle",
        )

        # Captive / Unmasked Vell NPC animations (Level 8 rescue!)
        vc_r, vc_l = sp.load_strip(SPRITES_DIR / "vell_captured.png", 56, 64)
        vu_r, vu_l = sp.load_strip(SPRITES_DIR / "vell_unmasked.png", 56, 64)
        self.vell_captive_anim = AnimationController(
            {"captured": AnimationClip(vc_r, vc_l, 4.0, True), "unmasked": AnimationClip(vu_r, vu_l, 4.5, True)},
            "captured",
        )
        ct_r, ct_l = sp.load_strip(SPRITES_DIR / "carnivorous_tree.png", 64, 86)
        ctd_r, ctd_l = sp.load_strip(SPRITES_DIR / "carnivorous_tree_dormant.png", 64, 86)
        self.forest_flora_frames = ctd_r

        # Enemy clip libraries (TrainingDummy, RoboRat, ShadowLizard, MorgartRobot, Vell, CarnivorousTree)
        self.enemy_clip_libs: Dict[str, Dict[str, AnimationClip]] = {
            "dummy": self._load_enemy_lib(
                "dummy",
                44,
                46,
                {
                    "static": (2.5, True),
                    "draw": (6.5, False),
                    "walk": (8.0, True),
                    "walk_noshield": (8.0, True),
                    "attack": (9.0, False),
                    "attack_noshield": (9.0, False),
                    "guard": (4.5, True),
                    "hurt": (10.0, False),
                    "death": (6.0, False),
                },
            ),
            "rat": self._load_enemy_lib(
                "rat",
                48,
                34,
                {"run": (14.0, True), "attack": (12.0, False), "latch": (10.0, True), "hurt": (10.0, False), "death": (6.0, False)},
            ),
            "lizard": self._load_enemy_lib(
                "lizard",
                64,
                48,
                {
                    "idle": (6.0, True),
                    "walk": (10.0, True),
                    "bite": (11.0, False),
                    "tongue": (10.0, False),
                    "collapse": (7.0, False),
                    "getup": (7.0, False),
                    "flee": (13.0, True),
                    "hurt": (10.0, False),
                },
            ),
            "robot": self._load_enemy_lib(
                "robot",
                60,
                56,
                {
                    "walk": (9.0, True),
                    "walk_noshield": (9.0, True),
                    "attack": (12.0, False),
                    "attack_noshield": (12.0, False),
                    "guard": (4.0, True),
                    "hurt": (10.0, False),
                    "death": (6.0, False),
                },
            ),
            "robot_plus": self._load_enemy_lib(
                "robot_plus",
                60,
                56,
                {
                    "walk": (11.0, True),
                    "walk_noshield": (11.0, True),
                    "attack": (14.0, False),
                    "attack_noshield": (14.0, False),
                    "guard": (5.0, True),
                    "hurt": (10.0, False),
                    "death": (6.0, False),
                },
            ),
            "robot_crimson": self._load_crimson_robot_lib(),
            "flyer": self._load_enemy_lib(
                "flyer",
                56,
                52,
                {"hover": (8.0, True), "dive": (12.0, True), "hurt": (10.0, False), "death": (6.0, False)},
            ),
            "veggie": self._load_enemy_lib(
                "veggie",
                36,
                34,
                {"run": (14.0, True), "jump": (8.0, True), "attack": (14.0, False), "hurt": (10.0, False), "death": (7.0, False)},
            ),
            "vell": self._load_enemy_lib(
                "vell",
                56,
                64,
                {"idle": (5.0, True), "run": (12.0, True), "shoot": (9.0, False), "flee": (15.0, True)},
            ),
            "tree": {
                "dormant": AnimationClip(ctd_r, ctd_l, fps=2.4, loop=True),
                "idle": AnimationClip(ct_r, ct_l, fps=5.0, loop=True),
            },
            "bee": self._load_enemy_lib("bee", 32, 32, {"fly": (16.0, True), "attack": (14.0, False)}),
        }
        self.boss_anim = AnimationController(
            self._load_enemy_lib("hecatoncheir", 112, 104, {"idle": (5.0, True), "chase": (9.0, True), "hurt": (10.0, False)}),
            "idle",
        )
        self.enemy_anims: Dict[int, AnimationController] = {}

    def _load_enemy_lib(self, prefix: str, fw: int, fh: int, spec: dict[str, tuple[float, bool]]) -> Dict[str, AnimationClip]:
        clips: Dict[str, AnimationClip] = {}
        for key, (fps, loop) in spec.items():
            path = SPRITES_DIR / f"{prefix}_{key}.png"
            if path.exists():
                r, l = self.engine.sprites.load_strip(path, fw, fh)
                clips[key] = AnimationClip(r, l, fps=fps, loop=loop)
        return clips

    def _load_crimson_robot_lib(self) -> Dict[str, AnimationClip]:
        """Loads Level 18 Crimson Morgart Robot++ 44x46 sprite strips mapped cleanly to every MorgartRobot anim_key."""
        sp = self.engine.sprites
        ir, il = sp.load_strip(SPRITES_DIR / "robot_crimson_idle.png", 44, 46)
        rr, rl = sp.load_strip(SPRITES_DIR / "robot_crimson_run.png", 44, 46)
        ar, al = sp.load_strip(SPRITES_DIR / "robot_crimson_attack.png", 44, 46)
        gr, gl = sp.load_strip(SPRITES_DIR / "robot_crimson_guard.png", 44, 46)
        dr, dl = sp.load_strip(SPRITES_DIR / "robot_crimson_death.png", 44, 46)
        return {
            "idle": AnimationClip(ir, il, fps=6.0, loop=True),
            "walk": AnimationClip(rr, rl, fps=12.0, loop=True),
            "walk_noshield": AnimationClip(rr, rl, fps=12.0, loop=True),
            "attack": AnimationClip(ar, al, fps=15.0, loop=False),
            "attack_noshield": AnimationClip(ar, al, fps=15.0, loop=False),
            "guard": AnimationClip(gr, gl, fps=6.0, loop=True),
            "hurt": AnimationClip(ir, il, fps=10.0, loop=False),
            "death": AnimationClip(dr, dl, fps=6.0, loop=False),
        }

    def on_enter(self) -> None:
        self.engine.audio.play_music(self.level.music_track)
        ev = self.director.start_level()
        if self.difficulty == "peaceful":
            self._configure_peaceful_mode()
            ev = WaveEvent(banner_text=f"{self.level.name.upper()} — МИРНЫЙ РЕЖИМ")
        self._sync_coop_enemies(float(self.level.width))
        self._apply_wave_event(ev)

    def _configure_peaceful_mode(self) -> None:
        """v0.9.3 Peaceful Difficulty: removes all enemies cleanly so the player can explore any completed level in peace!"""
        self.director.enemies = []
        if isinstance(self.director, TrainingGroundDirector):
            self.director.stage = "go_to_pipe"
            self.director.exit_pipe_active = True
        elif isinstance(self.director, SewersDirector):
            self.director.stage = "repair"
            self.director.enemies = []
        elif isinstance(self.director, FarmDirector):
            self.director.stage = "harvest"
            self.director.robot1_done = True
            self.director.robot2_done = True
        elif isinstance(self.director, CastleDirector):
            self.director.stage = "escape"
            self.director.boss = None
        elif isinstance(self.director, LivingQuarterDirector):
            self.director.stage = "gate_locked"
            self.director.has_gate_key = True
        elif isinstance(self.director, BridgeDirector):
            self.director.stage = "cross_bridge"
            self.director.gate_open = True
            self.director.camera_dropped = True
        elif isinstance(self.director, ForestGladeDirector):
            self.director.stage = "walk_exit"
            self.director.vell = None
            self.director.tree = None
            self.director.vell_captive_state = "unmasked"
        elif isinstance(self.director, RavineDirector):
            self.director.stage = "pillars"
            self.director.enemies = []

    def _apply_wave_event(self, ev: WaveEvent) -> None:
        if ev.dialogue_lines:
            if ev.dialogue_speaker == "lizard":
                portrait = self.lizard_portrait
            elif ev.dialogue_speaker == "farmer":
                portrait = self.farmer_portrait
            elif ev.dialogue_speaker == "vell_masked":
                portrait = self.vell_portrait
            elif ev.dialogue_speaker == "vell_unmasked":
                portrait = self.vell_unmasked_portrait
            elif ev.dialogue_speaker == "chupa":
                portrait = self.chupa_portrait
            elif ev.dialogue_speaker == "king":
                portrait = self.king_portrait
            elif ev.dialogue_speaker == "mourgarth":
                portrait = self.mourgarth_portrait
            elif ev.dialogue_speaker == "miner":
                portrait = self.miner_portrait
            elif ev.dialogue_speaker == "lena":
                portrait = self.lena_portrait
            else:
                portrait = self.backvit_portrait
            self.dialogue.start(ev.dialogue_lines, portrait=portrait)
        if ev.banner_text:
            b_txt = ev.banner_text
            if ev.bonus_coins > 0 and not (self.wave_arena or self.engine.progression.should_drop_campaign_coins()):
                b_txt = b_txt.replace(" (+101 МОН.)", "").replace(" ВЫПАЛА 101 МОНЕТА!", "")
            self.hud.show_banner(b_txt)
        elif ev.bark_text and not ev.dialogue_lines:
            # Show brief hint only when no banner/dialogue is already active (keeps screen clean & uncluttered!)
            self.hud.show_bark(ev.bark_text, 2.0)
        if ev.reward_text:
            self.hud.show_reward(ev.reward_text)
            self.engine.progression.unlock_hero_reward(self.hero_id)
        if ev.level_up_text:
            self.engine.progression.set_hero_level(self.hero_id, self.player.hero_level)
            self.hud.show_level_up(
                self.player.config.name,
                self.player.hero_level,
                ev.level_up_text,
                self._actor_accent(self.player),
            )
            self.hitstop = 0.14
            self.camera.add_shake(4.8, 0.36)
            self._lu_ring_stage = 0
            self._lu_spark_timer = 0.0
            self.particles.emit_level_up_celebration(
                self.player.box.centerx,
                self.player.box.centery,
                self._actor_accent(self.player),
            )
            self._spawn_player_afterimage((255, 224, 96))
            self.particles.emit_text(self.player.box.centerx, self.player.y - 18, "НОВЫЙ УРОВЕНЬ!", (255, 236, 126), big=True)
        if ev.heal_amount > 0:
            self.particles.emit_ring(self.player.box.centerx, self.player.box.centery, PALETTE["vic_green"], max_radius=24.0, duration=0.30)
            self.particles.emit_burst(self.player.box.centerx, self.player.box.centery, (132, 248, 138), count=16, speed=80.0, gravity=-25.0)
            self.particles.emit_text(self.player.box.centerx, self.player.y - 12, f"+{ev.heal_amount} HP", PALETTE["vic_green"], big=True)
            self.engine.audio.play("pickup")
        if ev.bonus_coins > 0 and (self.wave_arena or self.engine.progression.should_drop_campaign_coins()):
            # v0.19.0: Bonus coins (e.g. 101 coins from Piggy Bank Boss!) erupt physically onto the ground to collect!
            sx, sy = self.player.box.centerx, self.player.box.centery - 10.0
            if isinstance(self.director, BridgeDirector) and self.director.piggy is not None:
                sx, sy = self.director.piggy.box.centerx, self.director.piggy.box.centery
                if self.level.bridge_gate_box is not None and not self.director.gate_open:
                    sx = min(sx, float(self.level.bridge_gate_box.left) - 42.0)
            self._spawn_coins(sx, sy, ev.bonus_coins, spread_x=135.0)
            self.engine.audio.play("shop_buy")
            self.particles.emit_ring(sx, sy, (255, 224, 92), max_radius=48.0, duration=0.45, width=3)
            self.particles.emit_burst(sx, sy, (255, 218, 72), count=32, speed=145.0, gravity=75.0)
            self.particles.emit_text(sx, sy - 24, f"+{ev.bonus_coins} МОНЕТ!", (255, 232, 102), big=True)
        if ev.choice_prompt is not None:
            self.choice_prompt = ev.choice_prompt
            self.choice_idx = 0
        if ev.force_defeat:
            self.player.hp = 0
            self.player.alive = False
            if self.player2 is not None:
                self.player2.hp = 0
                self.player2.alive = False
            self._on_player_death()
            return
        if ev.mark_level_completed:
            self.engine.progression.complete_level(self.level.level_num, hero_id=self.hero_id, initial_hero_level=self.initial_hero_level)
        if ev.open_level_complete:
            # v0.19.0: Level completes ONLY once all reachable dropped coins are picked up (abyss-lost coins never block!)
            if self.coin_drops and not ev.masha_amber_defeat_title:
                self._pending_level_complete_ev = ev
                rem_val = sum(c.value for c in self.coin_drops)
                self.hud.show_banner(f"СОБЕРИ ВСЕ МОНЕТЫ! (ОСТАЛОСЬ: {rem_val})", 2.4)
            else:
                self._start_victory_celebration(ev)
        elif ev.play_victory_sfx:
            self.engine.audio.play("victory")
            if self.backvit.visible:
                self.particles.emit_ring(self.backvit.box.centerx, self.backvit.box.centery, PALETTE["text_gold"], max_radius=36.0, duration=0.42)
                self.particles.emit_burst(self.backvit.box.centerx, self.backvit.box.centery, (246, 204, 102), count=22, speed=110.0, gravity=35.0)

    def _actor_skin(self, actor: Optional[Player]) -> str:
        if actor is None or actor is self.player:
            return self._p1_skin
        if self.player2 is not None and actor is self.player2:
            return self._p2_skin
        return self.engine.progression.get_equipped_skin(actor.hero_id)

    def _actor_accent(self, actor: Optional[Player] = None) -> tuple[int, int, int]:
        """Returns the active skin's accent color (e.g. Burgundy for Burgundy Vic, Blue for Blue Art!)."""
        pl = actor if actor is not None else self.player
        cached = getattr(pl, "skin_accent_color", None)
        if cached is not None:
            return cached
        sk = self._actor_skin(pl)
        return get_skin(pl.hero_id, sk).accent_color

    def _spawn_actor_afterimage(
        self,
        actor: Player,
        tint: tuple[int, int, int],
        alpha: int = 120,
        duration: float = 0.18,
    ) -> None:
        anim = self.player_anim if actor is self.player else self.player2_anim
        if anim is None:
            return
        frame = anim.current_frame(facing=actor.facing)
        if frame is None:
            return
        ghost = frame.copy()
        ghost.fill((*tint, 0), special_flags=pygame.BLEND_RGBA_ADD)
        ghost.set_alpha(alpha)
        px = actor.box.centerx - ghost.get_width() // 2
        py = actor.box.bottom - ghost.get_height() + 4
        self.particles.emit_afterimage(px, py, ghost, duration=duration)

    def _emit_hero_skin_run_fx(self, actor: Player, dt: float, is_p2: bool = False) -> None:
        """Purely visual running/idle skin VFX for Art, Kira, Phil & Vic (supports both P1 and P2!)."""
        skin = self._actor_skin(actor)
        if is_p2:
            if self._p2_vic_charge_timer > 0.0:
                self._p2_vic_charge_timer = max(0.0, self._p2_vic_charge_timer - dt)
        else:
            if self._vic_charge_timer > 0.0:
                self._vic_charge_timer = max(0.0, self._vic_charge_timer - dt)

        # Corrupted Vic: noticeable light smoke constantly rising from his cyber backpack!
        if actor.hero_id == "vic" and skin == "vic_corrupted":
            interval = 0.12 if abs(actor.vx) > 20.0 else 0.18
            if is_p2:
                self._p2_skin_fx_timer += dt
                ready = self._p2_skin_fx_timer >= interval
                if ready:
                    self._p2_skin_fx_timer = 0.0
            else:
                self._skin_fx_timer += dt
                ready = self._skin_fx_timer >= interval
                if ready:
                    self._skin_fx_timer = 0.0
            if ready:
                f = actor.facing
                for _ in range(2):
                    self.particles.particles.append(
                        Particle(
                            x=actor.box.centerx - f * 7.0 + random.uniform(-2.0, 2.0),
                            y=actor.box.centery - 6.0 + random.uniform(-1.5, 1.5),
                            vx=-f * random.uniform(6.0, 16.0) + random.uniform(-4.0, 4.0),
                            vy=random.uniform(-26.0, -12.0),
                            color=random.choice(((148, 156, 174), (194, 202, 218), (96, 102, 118))),
                            size=2,
                            life=random.uniform(0.38, 0.62),
                            max_life=0.62,
                            gravity=-14.0,
                        )
                    )
            return

        if not actor.on_ground or abs(actor.vx) <= 12.0:
            return
        if actor.hero_id == "art" and skin == "art_school":
            interval = 0.055 if actor.is_sprinting else 0.085
            if is_p2:
                self._p2_skin_fx_timer += dt
                if self._p2_skin_fx_timer < interval:
                    return
                self._p2_skin_fx_timer = 0.0
            else:
                self._skin_fx_timer += dt
                if self._skin_fx_timer < interval:
                    return
                self._skin_fx_timer = 0.0
            f = actor.facing
            for _ in range(2):
                cx = actor.box.centerx - f * 5.0 + random.uniform(-2.0, 2.0)
                cy = actor.box.centery + random.uniform(-4.0, 6.0)
                col = random.choice(((198, 42, 58), (54, 78, 128), (156, 178, 172)))
                self.particles.particles.append(
                    Particle(
                        x=cx,
                        y=cy,
                        vx=-f * random.uniform(18.0, 38.0),
                        vy=random.uniform(-16.0, 8.0),
                        color=col,
                        size=2,
                        life=random.uniform(0.22, 0.36),
                        max_life=0.36,
                        gravity=20.0,
                    )
                )
        elif actor.hero_id == "kira" and skin == "kira_school":
            # School Kira: visible bouncing ponytail motion wisps while running!
            interval = 0.065 if actor.is_sprinting else 0.105
            if is_p2:
                self._p2_skin_fx_timer += dt
                if self._p2_skin_fx_timer < interval:
                    return
                self._p2_skin_fx_timer = 0.0
            else:
                self._skin_fx_timer += dt
                if self._skin_fx_timer < interval:
                    return
                self._skin_fx_timer = 0.0
            f = actor.facing
            hx = actor.box.centerx - f * 8.0
            hy = actor.box.bottom - 38.0
            for _ in range(2):
                self.particles.particles.append(
                    Particle(
                        x=hx + random.uniform(-2.0, 2.0),
                        y=hy + random.uniform(-3.0, 3.0),
                        vx=-f * random.uniform(14.0, 30.0),
                        vy=random.uniform(-18.0, 12.0),
                        color=random.choice(((168, 78, 218), (48, 42, 66))),
                        size=2,
                        life=random.uniform(0.18, 0.28),
                        max_life=0.28,
                        gravity=22.0,
                    )
                )
        elif actor.hero_id == "kira" and skin == "kira_corrupted":
            # Corrupted Kira: crisp semi-transparent twin afterimage trail dissolving into square pixels!
            interval = 0.065 if actor.is_sprinting else 0.095
            if is_p2:
                self._p2_skin_fx_timer += dt
                if self._p2_skin_fx_timer < interval:
                    return
                self._p2_skin_fx_timer = 0.0
            else:
                self._skin_fx_timer += dt
                if self._skin_fx_timer < interval:
                    return
                self._skin_fx_timer = 0.0
            self._spawn_actor_afterimage(actor, (54, 232, 252), alpha=132, duration=0.26)
            f = actor.facing
            pix_cols = ((72, 248, 255), (22, 28, 46), (206, 255, 255), (44, 186, 238))
            for _ in range(8):
                px = actor.box.centerx - f * random.uniform(2.0, 12.0) + random.uniform(-6.0, 6.0)
                py = actor.box.centery + random.uniform(-16.0, 14.0)
                self.particles.particles.append(
                    Particle(
                        x=px,
                        y=py,
                        vx=-f * random.uniform(10.0, 30.0) + random.uniform(-10.0, 10.0),
                        vy=random.uniform(-16.0, 14.0),
                        color=random.choice(pix_cols),
                        size=3 if random.random() < 0.35 else 2,
                        life=random.uniform(0.24, 0.42),
                        max_life=0.42,
                        gravity=0.0,
                    )
                )
        elif actor.hero_id == "phil" and skin == "phil_legendary":
            # Legendary Phil (Archmage Alchemist): clear shimmering stardust trail on every walk/run!
            interval = 0.055 if actor.is_sprinting else 0.085
            if is_p2:
                self._p2_skin_fx_timer += dt
                if self._p2_skin_fx_timer < interval:
                    return
                self._p2_skin_fx_timer = 0.0
            else:
                self._skin_fx_timer += dt
                if self._skin_fx_timer < interval:
                    return
                self._skin_fx_timer = 0.0
            f = actor.facing
            star_cols = ((255, 240, 142), (242, 248, 255), (212, 182, 255), (255, 222, 92))
            for si in range(3):
                px = actor.box.centerx - f * random.uniform(3.0, 11.0) + random.uniform(-4.0, 4.0)
                py = actor.box.bottom - random.uniform(2.0, 22.0)
                self.particles.particles.append(
                    Particle(
                        x=px,
                        y=py,
                        vx=-f * random.uniform(6.0, 18.0) + random.uniform(-5.0, 5.0),
                        vy=random.uniform(-16.0, -3.0),
                        color=random.choice(star_cols),
                        size=2 if si == 0 else 1,
                        life=random.uniform(0.45, 0.72),
                        max_life=0.72,
                        gravity=-6.0,
                    )
                )

    def _emit_phil_spell_vfx(self, actor: Player, proj: Projectile) -> None:
        """Applies Phil & Vic per-skin spell/shot VFX."""
        skin = self._actor_skin(actor) if actor.hero_id in ("phil", "vic") else "default"
        setattr(proj, "skin_id", skin)
        px, py = proj.x + 6, proj.y + 7

        # ---- Vic's 5 custom shot VFX ----
        if actor.hero_id == "vic":
            f = actor.facing
            if skin == "vic_burgundy":
                # Burgundy Vic: brighter, richer crimson flash on shot!
                self.camera.add_shake(2.2, 0.13)
                self.particles.emit_ring(px, py, (255, 58, 72), max_radius=28.0, duration=0.26, width=3)
                self.particles.emit_impact_star(px, py, (255, 74, 86), (255, 224, 218), radius=20.0, duration=0.16)
                self.particles.emit_burst(px, py, (246, 54, 68), count=18, speed=106.0, gravity=-15.0, size=2, life=0.28)
                return
            elif skin == "vic_school":
                # School Vic: fluttering tiny papers + golden sparks + glowing charge indicator bar!
                self.camera.add_shake(1.8, 0.10)
                self.particles.emit_ring(px, py, (252, 218, 86), max_radius=20.0, duration=0.22)
                self.particles.emit_burst(px, py, (255, 226, 92), count=14, speed=96.0, gravity=18.0, size=2, life=0.28)
                self.particles.emit_paper_scraps(px, py, f, count=7)
                if actor is self.player:
                    self._vic_charge_timer = 1.25
                else:
                    self._p2_vic_charge_timer = 1.25
                return
            elif skin == "vic_corrupted":
                # Corrupted Vic: crisp red laser tracer along the shot vector!
                self.camera.add_shake(2.0, 0.12)
                self.particles.emit_laser_tracer(px - f * 4, py, px + f * 96, py, color=(255, 46, 68), duration=0.24)
                self.particles.emit_ring(px, py, (255, 54, 72), max_radius=20.0, duration=0.22, width=2)
                self.particles.emit_burst(px, py, (255, 76, 88), count=12, speed=98.0, gravity=0.0, size=2, life=0.24)
                return
            elif skin == "vic_alpine":
                # Alpine Vic: tiny brass/steel gears showering from his gauntlet!
                self.camera.add_shake(1.8, 0.10)
                self.particles.emit_ring(px, py, (148, 228, 255), max_radius=19.0, duration=0.20)
                self.particles.emit_burst(px, py, (255, 198, 96), count=12, speed=86.0, gravity=-12.0, size=2)
                self.particles.emit_gears(px, py, f, ground_y=float(actor.box.bottom), count=6)
                return
            elif skin == "vic_legendary":
                # Legendary Vic (Steampunk Spec-Ops): neat little cloud of white steam puffing out of the barrel!
                self.camera.add_shake(2.0, 0.11)
                self.particles.emit_ring(px, py, (242, 188, 86), max_radius=20.0, duration=0.22)
                for si in range(12):
                    sc = (244, 248, 252) if si % 2 == 0 else (206, 216, 228)
                    self.particles.particles.append(
                        Particle(
                            x=px + f * random.uniform(0.0, 9.0) + random.uniform(-3.0, 3.0),
                            y=py + random.uniform(-4.0, 4.0),
                            vx=f * random.uniform(14.0, 44.0) + random.uniform(-8.0, 8.0),
                            vy=random.uniform(-32.0, -8.0),
                            color=sc,
                            size=4 if si < 4 else (3 if si < 8 else 2),
                            life=random.uniform(0.42, 0.68),
                            max_life=0.68,
                            gravity=-18.0,
                        )
                    )
                return

        if actor.hero_id == "phil" and skin == "phil_red":
            # Red Phil: crimson crystalline sparks replacing ordinary magical cast sparks!
            self.camera.add_shake(1.8, 0.10)
            self.particles.emit_ring(px, py, (236, 52, 62), max_radius=22.0, duration=0.24, width=2)
            self.particles.emit_impact_star(px, py, (242, 58, 66), (255, 214, 208), radius=15.0, duration=0.14)
            self.particles.emit_burst(px, py, (242, 58, 66), count=16, speed=98.0, gravity=-10.0, size=2, life=0.30)
            self.particles.emit_burst(px, py, (255, 178, 172), count=10, speed=78.0, gravity=-14.0, size=2, life=0.26)
            return

        # Standard spell ring/burst (still runs for default / school / corrupted / alpine / legendary)
        if proj.kind == "fireball":
            self.camera.add_shake(1.8, 0.10)
            self.particles.emit_ring(px, py, PALETTE["fire_orange"], max_radius=18.0, duration=0.20)
            self.particles.emit_burst(px, py, (255, 186, 72), count=14, speed=85.0, gravity=-20.0)
        elif proj.kind == "freezeball":
            self.camera.add_shake(1.8, 0.10)
            self.particles.emit_ring(px, py, PALETTE["ice_blue"], max_radius=20.0, duration=0.22)
            self.particles.emit_burst(px, py, (206, 246, 255), count=14, speed=85.0, gravity=10.0)
        elif proj.kind == "energyball":
            self.camera.add_shake(2.2, 0.12)
            self.particles.emit_ring(px, py, (92, 238, 255), max_radius=22.0, duration=0.24, width=2)
            self.particles.emit_burst(px, py, (255, 238, 112), count=16, speed=95.0, gravity=-10.0)
        elif proj.kind == "timeball":
            self.camera.add_shake(2.4, 0.14)
            self.particles.emit_ring(px, py, (252, 214, 78), max_radius=24.0, duration=0.28, width=2)
            self.particles.emit_burst(px, py, (86, 242, 255), count=16, speed=92.0, gravity=0.0)

        if actor.hero_id != "phil":
            return

        if skin == "phil_school":
            # Retro arcade error [X] & pixel heart icons popping clearly around Phil's casting hands!
            hx = actor.box.centerx + actor.facing * 11
            hy = actor.box.centery - 6
            self.particles.emit_arcade_icons(hx, hy, count=4)
        elif skin == "phil_corrupted":
            # Static digital noise + vivid green & violet sparks!
            noise_cols = ((24, 28, 42), (186, 194, 210), (246, 250, 255), (72, 248, 124), (198, 86, 255))
            for ni in range(22):
                c_n = (72, 248, 124) if ni % 4 == 0 else ((198, 86, 255) if ni % 4 == 1 else random.choice(noise_cols))
                self.particles.particles.append(
                    Particle(
                        x=px + random.uniform(-12.0, 12.0),
                        y=py + random.uniform(-12.0, 12.0),
                        vx=random.uniform(-65.0, 65.0),
                        vy=random.uniform(-54.0, 54.0),
                        color=c_n,
                        size=2 if ni % 2 == 0 else 1,
                        life=random.uniform(0.22, 0.38),
                        max_life=0.38,
                        gravity=0.0,
                    )
                )
        elif skin == "phil_alpine":
            # Visible alpine snowy breeze drifting smoothly in the shot direction!
            f = actor.facing
            for bi in range(16):
                bc = (242, 248, 255) if bi % 2 == 0 else (172, 224, 255)
                self.particles.particles.append(
                    Particle(
                        x=actor.box.centerx + f * random.uniform(4.0, 18.0),
                        y=actor.box.centery + random.uniform(-13.0, 10.0),
                        vx=f * random.uniform(62.0, 122.0),
                        vy=random.uniform(-12.0, 14.0),
                        color=bc,
                        size=2 if bi < 6 else 1,
                        life=random.uniform(0.36, 0.62),
                        max_life=0.62,
                        gravity=8.0,
                    )
                )

    def _emit_kira_bolt_vfx(self, actor: Player, proj: Projectile) -> None:
        """Applies Kira's per-skin shot VFX (yellow sparks, alpine smoke + SFX, corrupted glitch, legendary pale feathers)."""
        skin = self._actor_skin(actor)
        setattr(proj, "skin_id", skin)
        if skin == "kira_yellow":
            self.particles.emit_burst(proj.x, proj.y + 2, (255, 222, 68), count=11, speed=74.0, gravity=0.0, size=2, life=0.28)
            self.particles.emit_burst(proj.x, proj.y + 2, (255, 248, 174), count=6, speed=52.0, gravity=-8.0, size=1, life=0.24)
        elif skin == "kira_alpine":
            for idx_s in range(len(actor.pending_sfx) - 1, -1, -1):
                if actor.pending_sfx[idx_s] == "crossbow":
                    actor.pending_sfx[idx_s] = "crossbow_alpine"
                    break
            self.particles.emit_ring(proj.x, proj.y + 2, (224, 236, 248), max_radius=12.0, duration=0.18, width=1)
            for si in range(9):
                sc = (240, 246, 252) if si % 2 == 0 else (196, 210, 226)
                self.particles.particles.append(
                    Particle(
                        x=proj.x + random.uniform(-2.0, 4.0),
                        y=proj.y + 2 + random.uniform(-3.0, 3.0),
                        vx=actor.facing * random.uniform(10.0, 34.0) + random.uniform(-6.0, 6.0),
                        vy=random.uniform(-26.0, -6.0),
                        color=sc,
                        size=3 if si < 4 else 2,
                        life=random.uniform(0.38, 0.58),
                        max_life=0.58,
                        gravity=-18.0,
                    )
                )
        elif skin == "kira_corrupted":
            self.particles.emit_burst(proj.x, proj.y + 2, (68, 246, 255), count=9, speed=72.0, gravity=0.0, size=2, life=0.24)
        elif skin == "kira_legendary":
            self.particles.emit_feathers(proj.x, proj.y + 2, actor.facing, count=5)
            self.particles.emit_burst(proj.x, proj.y + 2, (226, 255, 238), count=7, speed=58.0, gravity=0.0, size=2, life=0.22)
        else:
            self.particles.emit_burst(proj.x, proj.y + 2, PALETTE["kira_purple"], count=6, speed=60.0, gravity=0.0, size=1, life=0.18)

    def _spawn_coins(self, x: float, y: float, total_value: int = 1, spread_x: float = 68.0) -> None:
        # Post-finale coin economy: once all 25 levels are cleared AND Part I finale was watched,
        # campaign levels stop dropping coins — coins are earned exclusively in Endless Wave Arena!
        if not self.wave_arena and not self.engine.progression.should_drop_campaign_coins():
            return
        drops = spawn_coin_fountain(x, y, total_value=total_value, spread_x=spread_x)
        if drops:
            self.coin_drops.extend(drops)
            self.particles.emit_burst(x, y, (255, 224, 78), count=min(18, 4 + total_value), speed=90.0, gravity=110.0, size=1, life=0.35)

    def _start_victory_celebration(self, ev: WaveEvent) -> None:
        """Cinematic 1.65s victory celebration beat before opening the Level Complete overlay
        (stops the speedrun timer immediately so celebration never hurts the player's record!)."""
        if self._victory_celebrate_ev is not None or self.level_complete:
            return
        self._victory_celebrate_ev = ev
        if ev.masha_amber_defeat_title:
            self._victory_celebrate_timer = 0.85
            return
        self._victory_celebrate_timer = 1.65
        self.engine.audio.play("victory")
        if not ev.banner_text:
            self.hud.show_banner("ПОБЕДА!", 1.8)
        for lp in self._living_players():
            self.particles.emit_ring(lp.box.centerx, lp.box.centery, PALETTE["text_gold"], max_radius=44.0, duration=0.46, width=2)
            self.particles.emit_burst(lp.box.centerx, lp.box.centery, (255, 226, 98), count=22, speed=120.0, gravity=45.0, size=2, life=0.55)
            self.particles.emit_burst(lp.box.centerx, lp.box.centery, self._actor_accent(lp), count=14, speed=105.0, gravity=40.0, size=2, life=0.48)

    def _finalize_level_complete(self, ev: WaveEvent) -> None:
        self.engine.progression.complete_level(self.level.level_num, hero_id=self.hero_id, initial_hero_level=self.initial_hero_level)
        if self.hero2_id is not None and self.hero2_id != self.hero_id:
            self.engine.progression.complete_level(self.level.level_num, hero_id=self.hero2_id, initial_hero_level=self.initial_hero2_level)
        if not self._death_recorded and self._any_player_alive():
            unlocked_achs = self.engine.progression.record_flawless_level_clear(self.level.level_num)
            self._announce_achievements(unlocked_achs)
        self.complete_is_new_record, self.complete_best_time = self.engine.progression.record_best_time(
            self.level.level_num,
            self.level_timer,
        )
        self.complete_show_defeat_title = bool(ev.masha_amber_defeat_title)
        self.engine.audio.play("defeat" if self.complete_show_defeat_title else "level_complete")
        self.level_complete = True
        opts = self._complete_options()
        self.complete_idx = next((i for i, (_, _, dis) in enumerate(opts) if not dis), 0)

    def _announce_achievements(self, unlocked_ids: list[str]) -> None:
        if not unlocked_ids:
            return
        ach_map = {a["id"]: a for a in ACHIEVEMENTS}
        for aid in unlocked_ids:
            info = ach_map.get(aid)
            title = info["title"] if info else aid
            self.engine.audio.play("achievement_unlock", 0.95)
            self.hud.show_achievement_toast("ДОСТИЖЕНИЕ ПОЛУЧЕНО!", title, accent=(255, 218, 72), duration=4.5)

    def _on_player_death(self) -> None:
        if not self._death_recorded:
            self._death_recorded = True
            if self.wave_arena and isinstance(self.director, WaveArenaDirector):
                self._arena_new_record = self.engine.progression.record_wave_arena(
                    self.director.waves_cleared,
                    is_coop=(self.player2 is not None),
                    level_num=self.level_num,
                )
            else:
                self.engine.progression.record_player_death()
        if not self._defeat_sfx_played:
            self._defeat_sfx_played = True
            self.engine.audio.play("defeat")

    def _compute_camera_screen_rect(self) -> pygame.Rect | None:
        """Returns the current virtual-screen Rect of this level's hidden mini-camera if visible right now."""
        if isinstance(self.director, CastleDirector) and self.director.chase_active:
            for ob in self.director.obstacles:
                if ob.has_camera:
                    ox, oy, ow, oh = int(ob.x), int(ob.y), int(ob.w), int(ob.h)
                    cam_y = max(12, min(VIRTUAL_HEIGHT - 16, oy + oh - 12 if oy < 60 else oy + 6))
                    return pygame.Rect(ox + ow - 4, cam_y, 10, 8)
            return None

        cam_egg = self.level.hidden_camera
        if self.level.theme == "bridge":
            show_cam = isinstance(self.director, BridgeDirector) and self.director.camera_dropped
        elif self.level.theme == "void":
            show_cam = isinstance(self.director, UnknownLocationDirector) and self.director.in_void
        elif self.level.theme == "village":
            show_cam = isinstance(self.director, HiddenVillageDirector) and self.director.zone == "village"
        elif self.level.theme == "editor":
            show_cam = isinstance(self.director, LevelEditorDirector) and self.director.zone == "editor"
        elif self.level.theme == "mine":
            if isinstance(self.director, FilhdorDirector):
                show_cam = self.director.zone == "village"
            else:
                show_cam = isinstance(self.director, FuelMineDirector) and self.director.zone == "cavern"
        elif self.level.theme == "mothership":
            show_cam = isinstance(self.director, MothershipDirector) and self.director.zone == "mothership"
        else:
            show_cam = True
        if not show_cam:
            return None
        ex = int(cam_egg.x - self.camera.render_x)
        ey = int(cam_egg.y - self.camera.render_y)
        if -16 <= ex <= VIRTUAL_WIDTH + 16 and -16 <= ey <= VIRTUAL_HEIGHT + 16:
            return pygame.Rect(ex, ey, 10, 8)
        return None

    def _try_click_hidden_camera(self) -> bool:
        """Handles clicking the hidden mini-camera with the mouse cursor OR pressing R3 on gamepad!"""
        inp = self.engine.input
        mouse_click = inp.mouse_just_pressed(1)
        gp_click = inp.camera_click_pressed
        if not mouse_click and not gp_click:
            return False
        rect = self._camera_screen_rect or self._compute_camera_screen_rect()
        if rect is None:
            return False
        if gp_click:
            # Gamepad R3 finds the camera whenever it's visible on screen!
            if not (0 <= rect.centerx <= VIRTUAL_WIDTH and 0 <= rect.centery <= VIRTUAL_HEIGHT):
                return False
        else:
            hit_rect = rect.inflate(16, 16)
            if not hit_rect.collidepoint(inp.mouse_pos):
                return False

        newly_found, unlocked_achs = self.engine.progression.find_camera(self.level_num)
        self._cam_find_anim = 1.45
        self._cam_find_pos = (float(rect.centerx), float(rect.centery))
        self.engine.audio.play("camera_find", 0.9)
        wx = rect.centerx + self.camera.render_x
        wy = rect.centery + self.camera.render_y
        self.particles.emit_ring(wx, wy, (255, 226, 94), max_radius=30.0, duration=0.42, width=2)
        self.particles.emit_ring(wx, wy, (74, 242, 255), max_radius=18.0, duration=0.30, width=2)
        self.particles.emit_burst(wx, wy, (255, 230, 106), count=18, speed=96.0, gravity=40.0)
        cnt = len(self.engine.progression.found_cameras)
        if newly_found:
            self.hud.show_achievement_toast(
                "МИНИ-КАМЕРА НАЙДЕНА!",
                f"Собрано мини-камер: {cnt} / {TOTAL_WORLD_LEVELS}",
                accent=(74, 238, 252),
                duration=3.6,
            )
        else:
            self.hud.show_achievement_toast(
                "МИНИ-КАМЕРА УЖЕ НАЙДЕНА",
                f"Всего найдено: {cnt} / {TOTAL_WORLD_LEVELS}",
                accent=(212, 224, 240),
                duration=2.4,
            )
        self._announce_achievements(unlocked_achs)
        return True

    def _flush_sfx(self, sfx_list: list[str], world_x: Optional[float] = None) -> None:
        if world_x is not None:
            lx = self.player.box.centerx
            for name in sfx_list:
                self.engine.audio.play_spatial(name, world_x, lx)
        else:
            for name in sfx_list:
                self.engine.audio.play(name)
        sfx_list.clear()

    def _get_enemy_anim(self, enemy) -> AnimationController:
        eid = id(enemy)
        kind = getattr(enemy, "sprite_kind", "dummy")
        clips = self.enemy_clip_libs[kind]
        anim = self.enemy_anims.get(eid)
        if anim is None or anim.clips is not clips:
            anim = AnimationController(clips, enemy.anim_key)
            self.enemy_anims[eid] = anim
        return anim

    def _spawn_player_afterimage(self, tint: tuple[int, int, int]) -> None:
        frame = self.player_anim.current_frame(facing=self.player.facing)
        if frame is None:
            return
        ghost = frame.copy()
        ghost.fill((*tint, 0), special_flags=pygame.BLEND_RGBA_ADD)
        ghost.set_alpha(125)
        px = self.player.box.centerx - ghost.get_width() // 2
        py = self.player.box.bottom - ghost.get_height() + 4
        self.particles.emit_afterimage(px, py, ghost, duration=0.18)

    # ------------------------------------------------------------------
    # OVERLAY MENUS (Pause, Defeat, Level Complete)
    # ------------------------------------------------------------------

    def _complete_options(self) -> list[tuple[str, str, bool]]:
        """Uniform, clean 4-button Level Complete menu across ALL 25 levels (always clickable, never missing 'Продолжить'!)."""
        from src.core.progression import required_heroes_for_level

        prog = self.engine.progression
        missing = prog.missing_heroes_for_level(self.level_num)
        all_cleared = len(missing) == 0

        if self.level_num == 25:
            opts: list[tuple[str, str, bool]] = [
                (
                    "★ ЭПИЛОГ — ЧАСТЬ I ЗАВЕРШЕНА ★" if all_cleared else "★ СМОТРЕТЬ ФИНАЛ ЧАСТИ I ★",
                    "part1_ending",
                    False,
                ),
            ]
            if not all_cleared:
                opts.append((f"Сменить героя — Финал (ост. {len(missing)})", "switch_same_level", False))
            else:
                opts.append(("Повторить уровень", "replay", False))
            opts.append(("Карта уровней", "map", False))
            opts.append(("Главное меню", "menu", False))
            return opts

        next_names = {
            2: "Sewers",
            3: "Farm",
            4: "Castle",
            5: "Living quarter",
            6: "The shop",
            7: "The bridge",
            8: "Forest glade",
            9: "The ravine",
            10: "Unknown location",
            11: "Hidden village",
            12: "Level editor",
            13: "Throne room",
            14: "Moukgarth's lair",
            15: "Comm. tower",
            16: "Fuel mine",
            17: "Edge of the map",
            18: "Petersburg",
            19: "Comeback Morgarth",
            20: "Mothership",
            21: "4K Filhdor",
            22: "The Ruins",
            23: "Salamander's Palace",
            24: "Showdown",
            25: "Final",
        }

        if not all_cleared:
            return [
                (f"Сменить героя — Ур. {self.level_num} (ост. {len(missing)})", "switch_same_level", False),
                ("Повторить уровень", "replay", False),
                ("Карта уровней", "map", False),
                ("Главное меню", "menu", False),
            ]

        nxt_n = min(25, self.level_num + 1)
        nxt_name = next_names.get(nxt_n, "")
        nxt_allowed = required_heroes_for_level(nxt_n)
        hero_blocked = (self.hero_id not in nxt_allowed) or (
            self.hero2_id is not None and self.hero2_id not in nxt_allowed
        )
        if hero_blocked:
            # Current hero isn't playable on next level -> primary "Продолжить" opens hero picker directly for next level!
            btn1 = (f"Продолжить — Ур. {nxt_n} (выбор героя)", f"next_{nxt_n}_switch", False)
            btn2 = ("Остаться в магазине" if self.level_num == 6 else "Повторить уровень", "stay_shop" if self.level_num == 6 else "replay", False)
        else:
            btn1 = (f"Продолжить — Ур. {nxt_n} ({nxt_name})", f"next_{nxt_n}_same", False)
            if self.level_num == 6:
                btn2 = ("Остаться в магазине", "stay_shop", False)
            else:
                btn2 = (f"Сменить героя — Ур. {nxt_n}", f"next_{nxt_n}_switch", False)
        return [
            btn1,
            btn2,
            ("Карта уровней", "map", False),
            ("Главное меню", "menu", False),
        ]

    def _handle_complete_menu(self) -> None:
        inp = self.engine.input
        opts = self._complete_options()
        if inp.pressed(pygame.K_UP, pygame.K_w):
            self.complete_idx = (self.complete_idx - 1) % len(opts)
            self.engine.audio.play("ui_move")
        elif inp.pressed(pygame.K_DOWN, pygame.K_s):
            self.complete_idx = (self.complete_idx + 1) % len(opts)
            self.engine.audio.play("ui_move")
        elif inp.confirm_pressed:
            _, action, disabled = opts[self.complete_idx]
            if disabled:
                self.engine.audio.play("shield_block", 0.6)
            else:
                self._run_complete_action(action)

        for i, (_, action, disabled) in enumerate(opts):
            r = pygame.Rect(VIRTUAL_WIDTH // 2 - 122, 102 + i * 26, 244, 21)
            if r.collidepoint(inp.mouse_pos):
                self.complete_idx = i
                if inp.mouse_just_pressed(1):
                    if disabled:
                        self.engine.audio.play("shield_block", 0.6)
                    else:
                        self._run_complete_action(action)

    def _run_complete_action(self, action: str) -> None:
        self.engine.audio.play("ui_select")
        if action.startswith("next_") and action.endswith("_same"):
            nxt_lvl = int(action.split("_")[1])
            self.engine.set_scene(
                GameplayScene(
                    self.engine,
                    self.hero_id,
                    level_num=nxt_lvl,
                    shop_monsters=(self.difficulty != "peaceful"),
                    difficulty=self.difficulty,
                    hero2_id=self.hero2_id,
                )
            )
        elif action.startswith("next_") and action.endswith("_switch"):
            from src.scenes.hero_select import HeroSelectScene

            nxt_lvl = int(action.split("_")[1])
            self.engine.set_scene(HeroSelectScene(self.engine, target_level=nxt_lvl, carry_difficulty=self.difficulty))
        elif action == "switch_same_level":
            from src.scenes.hero_select import HeroSelectScene

            self.engine.set_scene(HeroSelectScene(self.engine, target_level=self.level_num, carry_difficulty=self.difficulty))
        elif action == "stay_shop":
            self.level_complete = False
        elif action == "replay":
            self.engine.set_scene(
                GameplayScene(
                    self.engine,
                    self.hero_id,
                    level_num=self.level_num,
                    shop_monsters=self.shop_monsters,
                    difficulty=self.difficulty,
                    hero2_id=self.hero2_id,
                )
            )
        elif action == "part1_ending":
            from src.scenes.part_one_ending import PartOneEndingScene

            self.engine.set_scene(
                PartOneEndingScene(
                    self.engine,
                    hero_id=self.hero_id,
                    lena_amber_ending=self.complete_show_defeat_title,
                )
            )
        elif action == "map":
            from src.scenes.world_map import WorldMapScene

            self.engine.set_scene(WorldMapScene(self.engine, focus_level=min(TOTAL_WORLD_LEVELS, self.engine.progression.unlocked_level)))
        else:
            from src.scenes.main_menu import MainMenuScene

            self.engine.set_scene(MainMenuScene(self.engine))

    def _handle_pause_menu(self) -> None:
        inp = self.engine.input
        options = 4
        if inp.back_pressed:
            self.paused = False
            return
        if inp.pressed(pygame.K_UP, pygame.K_w):
            self.pause_idx = (self.pause_idx - 1) % options
            self.engine.audio.play("ui_move")
        elif inp.pressed(pygame.K_DOWN, pygame.K_s):
            self.pause_idx = (self.pause_idx + 1) % options
            self.engine.audio.play("ui_move")
        elif inp.confirm_pressed:
            self._run_pause_action(self.pause_idx)

        for i in range(options):
            r = pygame.Rect(VIRTUAL_WIDTH // 2 - 84, 92 + i * 26, 168, 21)
            if r.collidepoint(inp.mouse_pos):
                self.pause_idx = i
                if inp.mouse_just_pressed(1):
                    self._run_pause_action(i)

    def _run_pause_action(self, idx: int) -> None:
        self.engine.audio.play("ui_select")
        if idx == 0:
            self.paused = False
        elif idx == 1:
            self.engine.set_scene(
                GameplayScene(
                    self.engine,
                    self.hero_id,
                    level_num=self.level_num,
                    shop_monsters=self.shop_monsters,
                    difficulty=self.difficulty,
                    hero2_id=self.hero2_id,
                )
            )
        elif idx == 2:
            from src.scenes.world_map import WorldMapScene

            self.engine.set_scene(WorldMapScene(self.engine, focus_level=self.level_num))
        elif idx == 3:
            from src.scenes.main_menu import MainMenuScene

            self.engine.set_scene(MainMenuScene(self.engine))

    def _handle_defeat_menu(self) -> None:
        inp = self.engine.input
        n_opts = 3 if self.wave_arena else 2
        if inp.pressed(pygame.K_UP, pygame.K_w):
            self.defeat_idx = (self.defeat_idx - 1) % n_opts
            self.engine.audio.play("ui_move")
        elif inp.pressed(pygame.K_DOWN, pygame.K_s):
            self.defeat_idx = (self.defeat_idx + 1) % n_opts
            self.engine.audio.play("ui_move")
        elif inp.confirm_pressed:
            self._run_defeat_action(self.defeat_idx)
        base_y = 136 if self.wave_arena else 128
        for i in range(n_opts):
            r = pygame.Rect(VIRTUAL_WIDTH // 2 - 84, base_y + i * 25, 168, 21)
            if r.collidepoint(inp.mouse_pos):
                self.defeat_idx = i
                if inp.mouse_just_pressed(1):
                    self._run_defeat_action(i)

    def _run_defeat_action(self, idx: int) -> None:
        self.engine.audio.play("ui_select")
        if idx == 0:
            self.engine.set_scene(
                GameplayScene(
                    self.engine,
                    self.hero_id,
                    level_num=self.level_num,
                    shop_monsters=self.shop_monsters,
                    difficulty=self.difficulty,
                    hero2_id=self.hero2_id,
                    wave_arena=self.wave_arena,
                    wave_arena_config=self.wave_arena_config,
                )
            )
        elif self.wave_arena and idx == 1:
            from src.scenes.wave_arena_setup import WaveArenaSetupScene

            self.engine.set_scene(WaveArenaSetupScene(self.engine, prev_config=self.wave_arena_config))
        else:
            from src.scenes.main_menu import MainMenuScene

            self.engine.set_scene(MainMenuScene(self.engine))

    def _interact_shop_stand(self, stand) -> None:
        """Handles direct in-world purchase right at a Shop display pedestal (no dull menu!)."""
        sx = stand.centerx
        sy = stand.y - 8.0
        if stand.item_id is None:
            self.engine.audio.play("ui_move", 0.55)
            self.particles.emit_text(sx, sy, "Скоро новинки!", PALETTE["text_gold"])
            return
        item = self.shop_item_map.get(stand.item_id)
        if item is None:
            return
        uid = item["id"]
        cost = int(item["cost"])
        prog = self.engine.progression
        if prog.has_upgrade(uid):
            self.engine.audio.play("ui_move", 0.55)
            self.particles.emit_text(sx, sy, "Уже куплено!", PALETTE["vic_green"])
            return
        if prog.buy_upgrade(uid, cost=cost):
            self.engine.audio.play("shop_buy")
            self.player.apply_shop_upgrades(prog.shop_upgrades)
            if self.player2 is not None:
                self.player2.apply_shop_upgrades(prog.shop_upgrades)
            hero_cfg = HERO_MAP.get(item["hero_id"])
            accent = hero_cfg.accent_color if hero_cfg is not None else PALETTE["text_gold"]
            self.camera.add_shake(2.6, 0.16)
            self.particles.emit_ring(sx, sy + 2.0, PALETTE["text_gold"], max_radius=30.0, duration=0.34, width=2)
            self.particles.emit_ring(sx, sy + 2.0, accent, max_radius=22.0, duration=0.26, width=2)
            self.particles.emit_burst(sx, sy + 2.0, (255, 224, 96), count=22, speed=110.0, gravity=45.0)
            self.particles.emit_text(sx, sy - 6.0, "КУПЛЕНО!", PALETTE["vic_green"], big=True)
            self.hud.show_banner(f"КУПЛЕНО: {item['name']}", 2.2)
        else:
            self.engine.audio.play("shield_block", 0.6)
            need = cost - prog.coins
            self.particles.emit_text(sx, sy, f"Нужно ещё {need} мон.", PALETTE["danger"])

    # ------------------------------------------------------------------
    # MAIN UPDATE LOOP
    # ------------------------------------------------------------------

    def update(self, dt: float) -> None:
        inp = self.engine.input

        if self.level_complete:
            self.particles.update(dt)
            self._handle_complete_menu()
            return

        if not self._any_player_alive():
            self.time += dt
            self.player_anim.play("death")
            self.player_anim.update(dt)
            if self.player2_anim is not None:
                self.player2_anim.play("death")
                self.player2_anim.update(dt)
            self.particles.update(dt)

            # Pit / water / airborne jetpack deaths end immediately; enemy/combat deaths collapse & crystallize in amber first!
            if self._defeat_cause != "pit" and not self._amber_death_done:
                self._update_amber_death_sequence(dt)
                return

            self._on_player_death()
            self._handle_defeat_menu()
            return

        # Co-op Survival Rule: if one hero falls while partner lives, keep going & hand director focus to survivor!
        if self.player2 is not None:
            self.coop.update(dt)
            if not self.player.alive:
                if not self._p1_ko_announced:
                    self._p1_ko_announced = True
                    self.camera.add_shake(4.0, 0.22)
                    self.particles.emit_ring(self.player.box.centerx, self.player.box.centery, (255, 186, 52) if not self._p1_pit_death else PALETTE["danger"], max_radius=30.0, duration=0.32, width=2)
                    self.particles.emit_text(self.player.box.centerx, self.player.y - 14, "P1 В ЯНТАРЕ!" if not self._p1_pit_death else "P1 В НОКАУТЕ!", (255, 204, 72) if not self._p1_pit_death else PALETTE["danger"], big=True)
                if not self._p1_pit_death:
                    self._settle_fallen_hero(self.player, dt)
                    if self._p1_amber_progress < 1.0:
                        self._p1_amber_progress = min(1.0, self._p1_amber_progress + dt * 0.65)
                        if random.random() < 0.35:
                            self.particles.emit_ember(self.player.box.centerx + random.uniform(-14, 14), self.player.box.bottom - random.uniform(2, 26), random.choice(((255, 188, 42), (255, 224, 96), (232, 126, 24))))
            if not self.player2.alive:
                if not self._p2_ko_announced:
                    self._p2_ko_announced = True
                    self.camera.add_shake(4.0, 0.22)
                    self.particles.emit_ring(self.player2.box.centerx, self.player2.box.centery, (255, 186, 52) if not self._p2_pit_death else PALETTE["danger"], max_radius=30.0, duration=0.32, width=2)
                    self.particles.emit_text(self.player2.box.centerx, self.player2.y - 14, "P2 В ЯНТАРЕ!" if not self._p2_pit_death else "P2 В НОКАУТЕ!", (255, 204, 72) if not self._p2_pit_death else PALETTE["danger"], big=True)
                if not self._p2_pit_death:
                    self._settle_fallen_hero(self.player2, dt)
                    if self._p2_amber_progress < 1.0:
                        self._p2_amber_progress = min(1.0, self._p2_amber_progress + dt * 0.65)
                        if random.random() < 0.35:
                            self.particles.emit_ember(self.player2.box.centerx + random.uniform(-14, 14), self.player2.box.bottom - random.uniform(2, 26), random.choice(((255, 188, 42), (255, 224, 96), (232, 126, 24))))
            self._sync_director_active_player()

        if self.paused:
            self._handle_pause_menu()
            return

        if self.choice_prompt is not None:
            self.time += dt
            self.particles.update(dt)
            if inp.pressed(pygame.K_UP, pygame.K_w):
                self.choice_idx = (self.choice_idx - 1) % 2
                self.engine.audio.play("ui_move")
            elif inp.pressed(pygame.K_DOWN, pygame.K_s):
                self.choice_idx = (self.choice_idx + 1) % 2
                self.engine.audio.play("ui_move")
            elif inp.confirm_pressed:
                chosen = self.choice_idx
                self.choice_prompt = None
                self.engine.audio.play("ui_select")
                if hasattr(self.director, "on_choice_selected"):
                    ev_c = self.director.on_choice_selected(chosen)
                    self._apply_wave_event(ev_c)
                return
            for i in range(2):
                r = pygame.Rect(VIRTUAL_WIDTH // 2 - 156, 114 + i * 32, 312, 25)
                if r.collidepoint(inp.mouse_pos):
                    self.choice_idx = i
                    if inp.mouse_just_pressed(1):
                        self.choice_prompt = None
                        self.engine.audio.play("ui_select")
                        if hasattr(self.director, "on_choice_selected"):
                            ev_c = self.director.on_choice_selected(i)
                            self._apply_wave_event(ev_c)
                        return
            return

        if inp.pause_pressed or (self.dialogue.active and inp.back_pressed):
            if self.dialogue.active:
                self.dialogue.advance(self.engine.audio)
            else:
                self.paused = True
                self.pause_idx = 0
                self.engine.audio.play("ui_move")
            return

        self.time += dt
        if self._victory_celebrate_ev is None:
            self.level_timer += dt
        self.hud.update(dt)
        if self._victory_celebrate_ev is not None:
            self._victory_celebrate_timer -= dt
            if not self._victory_celebrate_ev.masha_amber_defeat_title and random.random() < 0.65:
                for lp in self._living_players():
                    col_v = (255, 228, 102) if random.random() < 0.6 else self._actor_accent(lp)
                    self.particles.emit_ember(lp.box.centerx + random.uniform(-18, 18), lp.box.bottom - random.uniform(0, 26), col_v)
            if self._victory_celebrate_timer <= 0.0:
                ev_fin = self._victory_celebrate_ev
                self._victory_celebrate_ev = None
                self._finalize_level_complete(ev_fin)
                return
        # Pure-visual Combat Feel 2.0 decay timers (smooth even during hitstop!)
        if self._damage_flash > 0.0:
            self._damage_flash = max(0.0, self._damage_flash - dt * 3.6)
        if self._crit_flash > 0.0:
            self._crit_flash = max(0.0, self._crit_flash - dt * 4.4)
        if self._spotlight_timer > 0.0:
            self._spotlight_timer = max(0.0, self._spotlight_timer - dt)
        # Anime speedlines smoothly ramp up during hero sprints or finishers
        sl_tgt = 0.72 if (self.player.alive and self.player.is_sprinting and abs(self.player.vx) > 95.0) else 0.0
        if self._spotlight_timer > 0.0:
            sl_tgt = max(sl_tgt, 0.95)
        self._speedline_strength += (sl_tgt - self._speedline_strength) * min(1.0, dt * 9.0)
        if self._swing_reset_timer > 0.0:
            self._swing_reset_timer = max(0.0, self._swing_reset_timer - dt)
            if self._swing_reset_timer <= 0.0:
                self._swing_phase = 0
        if abs(self._player_lunge_vis) > 0.05:
            self._player_lunge_vis *= max(0.0, 1.0 - dt * 18.0)
        else:
            self._player_lunge_vis = 0.0
        if self._enemy_recoil:
            r_decay = max(0.0, 1.0 - dt * 16.0)
            for k_id in list(self._enemy_recoil.keys()):
                nv = self._enemy_recoil[k_id] * r_decay
                if abs(nv) < 0.12:
                    del self._enemy_recoil[k_id]
                else:
                    self._enemy_recoil[k_id] = nv
        if self._cam_find_anim > 0.0:
            self._cam_find_anim = max(0.0, self._cam_find_anim - dt)
        self._camera_click_consumed = self._try_click_hidden_camera()
        self.level.hidden_camera.update(dt)
        if isinstance(self.director, FinalDirector):
            fd = self.director
            for ex_x, ex_y in fd.explosion_events:
                self.camera.add_shake(5.5, 0.25)
                self.particles.emit_ring(ex_x, ex_y, (118, 224, 255), max_radius=40.0, duration=0.32, width=3)
                self.particles.emit_burst(ex_x, ex_y, (255, 118, 52), count=18, speed=155.0, gravity=95.0, size=2, life=0.40)
            if fd.stage == "lena_beam" and random.random() < 0.7:
                lp_l = fd._lena_player()
                self.particles.emit_burst(lp_l.box.centerx + random.uniform(-10, 10), lp_l.box.centery + random.uniform(-12, 12), (255, 174, 42), count=2, speed=75.0, gravity=110.0, size=2, life=0.30)
            if fd.stage == "boss_final_death" and random.random() < 0.85:
                self.particles.emit_burst(fd.death_x + random.uniform(-24, 24), fd.death_y + random.uniform(-24, 24), (168, 232, 255) if random.random() < 0.5 else (255, 212, 92), count=3, speed=85.0, gravity=-40.0, size=2, life=0.48)
        if isinstance(self.director, ShowdownDirector):
            sd = self.director
            if sd.snap_camera_requested:
                sd.snap_camera_requested = False
                self.camera.snap_to(self.player.x, self.player.y)
            if sd.stage == "palace_rumble":
                self.camera.add_shake(2.6, 0.08)
            for ex_x, ex_y in sd.explosion_events:
                self.camera.add_shake(4.8, 0.22)
                self.particles.emit_ring(ex_x, ex_y, (255, 168, 56), max_radius=36.0, duration=0.30, width=3)
                self.particles.emit_burst(ex_x, ex_y, (255, 96, 42), count=18, speed=150.0, gravity=110.0, size=2, life=0.38)
            for ah_x, ah_y in sd.ally_hit_events:
                self.particles.emit_ring(ah_x, ah_y, (255, 128, 48), max_radius=20.0, duration=0.20, width=2)
                self.particles.emit_burst(ah_x, ah_y, (255, 192, 72), count=10, speed=115.0, gravity=140.0, size=2, life=0.26)
            if sd.stage == "vell_jump" and sd.vell_state == "heal_beam" and sd.vic_amber_progress > 0.05 and random.random() < 0.72:
                vic_pl = sd._vic_player()
                self.particles.emit_burst(
                    vic_pl.box.centerx + random.uniform(-12, 12),
                    vic_pl.box.centery + random.uniform(-14, 14),
                    (255, 188, 52) if random.random() < 0.65 else (112, 250, 236),
                    count=3,
                    speed=115.0,
                    gravity=220.0,
                    size=2,
                    life=0.38,
                )
            if sd.stage == "vell_butterfly" and random.random() < 0.85:
                self.particles.emit_burst(sd.vell_x, sd.vell_y, (255, 232, 92), count=3, speed=46.0, gravity=-35.0, size=2, life=0.45)
        # Level 24+: Wingbeat wind gusts under Grown Winged Creep whenever Kira flies astride!
        for pl_fl in self._living_players():
            if pl_fl.kira_creep_just_flapped:
                wx = pl_fl.box.centerx - pl_fl.facing * 8.0
                wy = pl_fl.box.bottom + 8.0
                self.particles.emit_burst(wx, wy, (168, 248, 255), count=6, speed=78.0, gravity=90.0, size=1, life=0.26)
                self.particles.emit_burst(wx, wy, (220, 236, 255), count=4, speed=56.0, gravity=65.0, size=2, life=0.22)
        if isinstance(self.director, (ComebackMorgarthDirector, RuinsDirector)) and self.director.stage == "dropship_arrive":
            if random.random() < 0.45:
                self.particles.emit_ember(self.director.dropship_x + random.uniform(-34, 34), self.director.dropship_y + 24, (64, 244, 232))
        if isinstance(self.director, RuinsDirector) and self.director.stage == "lena_transform":
            if random.random() < 0.85:
                self.particles.emit_burst(
                    self.director.lena_x + random.uniform(-14, 14),
                    self.director.lena_y + random.uniform(0, 26),
                    (74, 244, 132) if random.random() < 0.5 else (246, 72, 92),
                    count=3,
                    speed=110.0,
                    gravity=-40.0,
                    size=2,
                    life=0.32,
                )
            self.camera.add_shake(2.2, 0.08)
        if isinstance(self.director, MothershipDirector):
            md = self.director
            m_inter_held = inp.interact_held or (inp.get_p2_input().interact_held if self.player2 is not None else False)
            if md.stage == "repair_exo" and md.is_near_exo() and m_inter_held:
                if random.random() < 0.55:
                    self.particles.emit_burst(md.exo_x + 29 + random.uniform(-14, 14), md.exo_y + 24, PALETTE["vic_green"], count=3, speed=68.0, gravity=120.0, size=1, life=0.25)
                    self.particles.emit_burst(md.exo_x + 29, md.exo_y + 20, (255, 224, 92), count=2, speed=76.0, gravity=130.0, size=1, life=0.22)
            elif md.stage == "takeoff":
                self.particles.emit_burst(md.exo_x + 29, md.exo_y + 44, (255, 168, 52), count=4, speed=85.0, gravity=160.0, size=2, life=0.26)
                self.particles.emit_dust(md.exo_x + 29, self.level.ground_y - 2, count=3, spread=52.0)
            elif md.zone == "mothership" and md.stage != "ship_flyout" and random.random() < 0.25:
                # Subtle smoke wisps rising from the crashed exoskeleton in the warehouse
                self.particles.emit_burst(md.exo_x + 26 + random.uniform(-8, 8), md.exo_y + 12, (132, 140, 156), count=1, speed=18.0, gravity=-26.0, size=2, life=0.55)
            if md.stage == "vell_butterfly" and random.random() < 0.5:
                self.particles.emit_ember(md.vell_x + random.uniform(-8, 8), md.vell_y + random.uniform(-8, 8), (255, 232, 92))
            elif md.stage == "ship_flyout" and random.random() < 0.45:
                self.particles.emit_ember(random.uniform(140.0, 440.0), random.uniform(80.0, 195.0), (255, 232, 92))

        self.particles.update(dt)
        eff_upd_theme = self.level.theme
        if isinstance(self.director, FuelMineDirector):
            if self.director.zone == "scrap":
                eff_upd_theme = "junk"
            elif self.director.zone == "surface":
                eff_upd_theme = "alpine"
        self.visual_juice.update(
            dt,
            eff_upd_theme,
            self._living_players(),
            self.director.enemies,
            self.projectiles,
            cam_x=float(self.camera.x),
        )
        self.boss_intro.check_and_trigger(self.director.enemies, self.director, self.engine.audio, self.camera)
        self.boss_intro.update(dt)
        self.squad_tactics.update(dt, self.director.enemies, self._living_players(), float(self.level.width))
        self.footsteps.update(eff_upd_theme, self._living_players(), self.engine.audio, self.player.box.centerx)

        # Level-up golden sparkle aura while celebrating + electric bee-venom static while stinger-slowed!
        if self.player.level_up_vfx_timer > 0.0 and random.random() < 0.45:
            self.particles.emit_ember(self.player.box.centerx + random.uniform(-12, 12), self.player.box.bottom - 2, (255, 224, 108))
        if self.player.stinger_slow_percent > 0.0 and random.random() < 0.35:
            self.particles.emit_ember(self.player.box.centerx + random.uniform(-10, 10), self.player.box.centery + random.uniform(-10, 10), (255, 232, 74))

        # Ambient theme particles
        self._ember_timer += dt
        if self._ember_timer >= 0.14:
            self._ember_timer = 0.0
            if self.level.theme == "alpine":
                for t in self.level.torches:
                    if random.random() < 0.35:
                        self.particles.emit_ember(t.x + 6, t.y + 5)
                if self.director.exit_pipe_active and self.level.exit_pipe is not None:
                    ep = self.level.exit_pipe
                    self.particles.emit_ember(ep.centerx + random.uniform(-12, 12), ep.top + 2, (74, 232, 118))
            elif self.level.theme == "sewers":
                if self.level.water_y is not None:
                    bx = random.uniform(max(40.0, self.camera.x), min(self.level.width - 40.0, self.camera.x + VIRTUAL_WIDTH))
                    self.particles.emit_ember(bx, self.level.water_y - 1, (76, 242, 118))
                if isinstance(self.director, SewersDirector) and not self.director.pipe_repaired and self.level.burst_pipe:
                    bp = self.level.burst_pipe
                    self.particles.emit_burst(bp.centerx, bp.centery, (94, 246, 134), count=3, speed=68.0, gravity=160.0, size=2, life=0.28)
            elif self.level.theme == "farm":
                # Golden meadow pollen / sun motes
                px = random.uniform(max(96.0, self.camera.x), min(self.level.width - 30.0, self.camera.x + VIRTUAL_WIDTH))
                self.particles.emit_ember(px, random.uniform(135.0, 215.0), (255, 236, 146))
            elif self.level.theme == "quarter":
                # Medieval torch sparks + twilight golden-violet motes drifting from the chasm!
                for t in self.level.torches:
                    if random.random() < 0.38:
                        self.particles.emit_ember(t.x + 6, t.y + 5, (255, 198, 92))
                px = random.uniform(max(24.0, self.camera.x), min(self.level.width - 24.0, self.camera.x + VIRTUAL_WIDTH))
                mcol = (255, 224, 138) if random.random() < 0.55 else (174, 136, 232)
                self.particles.emit_ember(px, random.uniform(180.0, 255.0), mcol)
            elif self.level.theme in ("shop", "bridge"):
                for t in self.level.torches:
                    if random.random() < 0.35:
                        self.particles.emit_ember(t.x + 6, t.y + 5, (255, 206, 98))
                px = random.uniform(max(40.0, self.camera.x), min(self.level.width - 30.0, self.camera.x + VIRTUAL_WIDTH))
                self.particles.emit_ember(px, random.uniform(140.0, 215.0), (255, 238, 168))
            elif self.level.theme in ("forest", "ravine"):
                # Floating Pandora bioluminescent spirit spores & ravine updraft motes!
                px = random.uniform(max(24.0, self.camera.x), min(self.level.width - 24.0, self.camera.x + VIRTUAL_WIDTH))
                scol = random.choice(((86, 248, 238), (232, 118, 212), (255, 238, 138)))
                self.particles.emit_ember(px, random.uniform(55.0, 225.0), scol)
                if isinstance(self.director, RavineDirector):
                    # Rising mist sparkles from the ravine chasm & subtle colored rune motes off visible pillars!
                    self.particles.emit_ember(px, random.uniform(228.0, 260.0), (88, 238, 255))
                    rune_cols = {"green": (96, 255, 162), "blue": (118, 226, 255), "red": (255, 108, 118)}
                    for p in self.director.pillars:
                        if p.solid_active and self.camera.x - 16 <= p.x <= self.camera.x + VIRTUAL_WIDTH + 16:
                            if p.state == "shaking":
                                self.particles.emit_burst(p.x + random.uniform(4, p.w - 4), p.y + p.h, (118, 226, 255), count=2, speed=36.0, gravity=210.0, size=2, life=0.30)
                            elif random.random() < 0.14:
                                self.particles.emit_ember(p.x + p.w * 0.5 + random.uniform(-8, 8), p.y - 2, rune_cols[p.mark])
            elif self.level.theme == "void" and isinstance(self.director, UnknownLocationDirector):
                px = random.uniform(max(24.0, self.camera.x), min(self.level.width - 24.0, self.camera.x + VIRTUAL_WIDTH))
                if not self.director.in_void:
                    scol = random.choice(((86, 248, 238), (232, 118, 212), (255, 238, 138)))
                    self.particles.emit_ember(px, random.uniform(55.0, 210.0), scol)
                else:
                    vcol = random.choice(((64, 244, 255), (255, 72, 196), (255, 224, 92), (168, 112, 255)))
                    self.particles.emit_ember(px, random.uniform(22.0, 248.0), vcol)
                    for vp in self.director.void_platforms:
                        if vp.state == "shaking" and self.camera.x - 16 <= vp.x <= self.camera.x + VIRTUAL_WIDTH + 16:
                            self.particles.emit_burst(vp.x + random.uniform(4, vp.w - 4), vp.y + vp.h, (255, 86, 206), count=2, speed=42.0, gravity=200.0, size=2, life=0.28)
            elif self.level.theme == "village" and isinstance(self.director, HiddenVillageDirector):
                w_lim = self.director.active_world_width()
                px = random.uniform(max(24.0, self.camera.x), min(w_lim - 24.0, self.camera.x + VIRTUAL_WIDTH))
                if self.director.zone == "forest":
                    # Drifting grey ash & dark violet Morgart infection spores!
                    acol = random.choice(((112, 108, 122), (86, 56, 104), (92, 92, 98)))
                    self.particles.emit_ember(px, random.uniform(45.0, 210.0), acol)
                    if self.director.portal_opened and self.level.portal_forest_box is not None:
                        pb = self.level.portal_forest_box
                        self.particles.emit_ember(pb.centerx + random.uniform(-14, 14), pb.bottom - random.uniform(6, 54), (96, 250, 255))
                else:
                    # Vivid Avatar canopy village bioluminescent pollen & warm lantern sparks!
                    vcol = random.choice(((96, 250, 242), (242, 118, 232), (255, 228, 112)))
                    self.particles.emit_ember(px, random.uniform(35.0, 225.0), vcol)
            elif self.level.theme == "editor" and isinstance(self.director, LevelEditorDirector):
                w_lim = self.director.active_world_width()
                px = random.uniform(max(24.0, self.camera.x), min(w_lim - 24.0, self.camera.x + VIRTUAL_WIDTH))
                if self.director.zone == "forest":
                    acol = random.choice(((112, 108, 122), (146, 44, 96), (92, 92, 98)))
                    self.particles.emit_ember(px, random.uniform(45.0, 210.0), acol)
                else:
                    vcol = random.choice(((64, 244, 255), (255, 72, 196), (255, 224, 92), (168, 112, 255)))
                    self.particles.emit_ember(px, random.uniform(22.0, 212.0), vcol)

        if self.hitstop > 0.0:
            if not self.engine.config.combat_fx:
                self.hitstop = 0.0
            else:
                self.hitstop = max(0.0, self.hitstop - dt)
            return

        # Seamless walk-in hut facade reveal (opens when EITHER P1 or P2 enters the hut!)
        if self.level.theme == "farm" and self.level.house_interior_x is not None:
            farm_outro = isinstance(self.director, FarmDirector) and self.director.stage == "farmer_outro"
            inside_hut = any(lp.box.centerx >= (self.level.house_interior_x - 12) for lp in self._living_players()) or farm_outro
            target_alpha = 0.0 if inside_hut else 255.0
            if self._hut_facade_alpha > target_alpha:
                self._hut_facade_alpha = max(target_alpha, self._hut_facade_alpha - 920.0 * dt)
            elif self._hut_facade_alpha < target_alpha:
                self._hut_facade_alpha = min(target_alpha, self._hut_facade_alpha + 920.0 * dt)
            self._chimney_smoke_timer += dt
            if self._chimney_smoke_timer >= 0.34 and self.level.house_x is not None:
                self._chimney_smoke_timer = 0.0
                self.particles.emit_ember(self.level.house_x + 191, self.level.ground_y - 128, (226, 224, 218))

        # Seamless walk-in medieval Shop facade reveal on Level 6 & Level 7 (opens when P1 or P2 enters!)
        if self.level.theme in ("shop", "bridge") and self.level.shop_interior_x is not None:
            shop_outro = isinstance(self.director, ShopDirector) and self.director.stage == "cleared_dialogue"
            inside_shop = any(lp.box.centerx <= (self.level.shop_interior_x + 12) for lp in self._living_players()) or shop_outro
            target_alpha = 0.0 if inside_shop else 255.0
            if self._shop_facade_alpha > target_alpha:
                self._shop_facade_alpha = max(target_alpha, self._shop_facade_alpha - 920.0 * dt)
            elif self._shop_facade_alpha < target_alpha:
                self._shop_facade_alpha = min(target_alpha, self._shop_facade_alpha + 920.0 * dt)
            self._chimney_smoke_timer += dt
            if self._chimney_smoke_timer >= 0.36 and self.level.shop_x is not None:
                self._chimney_smoke_timer = 0.0
                self.particles.emit_ember(self.level.shop_x + 62, self.level.ground_y - 150, (228, 226, 220))

        # Dialogue lock (handles Backvit, Lizard, and Farmer!)
        if self.level.theme == "village" and isinstance(self.director, HiddenVillageDirector) and self.director.zone == "village":
            cx_castle = self.level.village_castle_x or 1660
            inside_castle = any(lp.box.centerx >= cx_castle - 6 for lp in self._living_players()) or (self.director.stage in ("feast_eat", "pearl_dialogue"))
            target_ca = 0.0 if inside_castle else 255.0
            self._castle_facade_alpha += (target_ca - self._castle_facade_alpha) * min(1.0, dt * 8.5)
            if abs(self._castle_facade_alpha - target_ca) < 2.0:
                self._castle_facade_alpha = target_ca

        if self.dialogue.active:
            self._dialogue_was_active = True
            self.dialogue.update(dt, self.engine.audio)
            self.engine.audio.set_music_ducking(0.62)
            self.backvit.talking = self.backvit.visible and not self.dialogue.line_complete
            p2_dlg = inp.get_p2_input() if self.player2 is not None else None
            if (
                inp.confirm_pressed
                or inp.interact_pressed
                or inp.mouse_just_pressed(1)
                or (p2_dlg is not None and (p2_dlg.confirm_pressed or p2_dlg.interact_pressed))
            ):
                self.dialogue.advance(self.engine.audio)
            if isinstance(self.director, CastleDirector) and self.director.chase_active:
                # Hover calmly on the jetpack during Backvit's post-boss dialogue instead of dropping with gravity!
                if self.player.alive:
                    self.player.facing = -1
                    self.player.anim_state = "sprint"
                    self.player.y = max(36.0, min(VIRTUAL_HEIGHT - 64.0, self.player.y + math.sin(self.time * 4.0) * 14.0 * dt))
                if self.player2 is not None and self.player2.alive:
                    self.player2.x = 246.0 if self.player.alive else 224.0
                    self.player2.facing = -1
                    self.player2.anim_state = "sprint"
                    self.player2.y = max(36.0, min(VIRTUAL_HEIGHT - 64.0, self.player2.y + math.sin(self.time * 4.0 + 1.0) * 14.0 * dt))
                self._sync_anims(dt)
                return
            d_solids = self.director.active_solids() if isinstance(self.director, (HiddenVillageDirector, LevelEditorDirector, FuelMineDirector)) else self.level.solids
            d_plats = self.director.active_platforms() if isinstance(self.director, HiddenVillageDirector) else self.level.platforms
            d_w = self.director.active_world_width() if isinstance(self.director, (HiddenVillageDirector, LevelEditorDirector, FuelMineDirector)) else self.level.width
            if self.player.alive:
                self.player.update_player(dt, 0, False, d_solids, d_plats, d_w, frozen_for_dialogue=True)
            if self.player2 is not None and self.player2.alive:
                self.player2.update_player(dt, 0, False, d_solids, d_plats, d_w, frozen_for_dialogue=True)
            self.backvit.update(dt, self._nearest_living_player(self.backvit.box.centerx).box)
            self._sync_anims(dt)
            if isinstance(self.director, FarmDirector) and self.director.stage == "farmer_outro" and self.level.farmer_x is not None:
                act_p = self.director.player
                cam_focus_x = (act_p.box.centerx + self.level.farmer_x) * 0.5
                self.camera.update(dt, cam_focus_x, act_p.box.centery, 1)
            else:
                act_p = self.director.player
                self.camera.update(dt, act_p.box.centerx, act_p.box.centery, act_p.facing)
            return

        if self._dialogue_was_active:
            self._dialogue_was_active = False
            ev_post = self.director.on_dialogue_finished()
            self._apply_wave_event(ev_post)
            if self.level_complete:
                return

        self.engine.audio.set_music_ducking(1.0)
        self.backvit.talking = False

        # In 2P Co-op split controls cleanly via get_p1_input() / get_p2_input(); solo keeps exact `inp`!
        p1_in = inp.get_p1_input() if self.player2 is not None else inp
        p2_in = inp.get_p2_input() if self.player2 is not None else None
        any_interact_pressed = p1_in.interact_pressed or (p2_in.interact_pressed if p2_in is not None else False)
        any_interact_held = p1_in.interact_held or (p2_in.interact_held if p2_in is not None else False)

        if self.player.alive and p1_in.switch_spell_pressed:
            self.player.switch_spell(step=p1_in.switch_spell_dir or 1)
            rcol = PALETTE["fire_orange"] if self.hero_id == "art" else PALETTE["ice_blue"]
            self.particles.emit_ring(self.player.box.centerx, self.player.box.centery, rcol, max_radius=18.0, duration=0.22)

        # Kira Hood toggle ([Ctrl]): cosmetic on L1-L17; true Invisibility Stealth on L18+ (Lv.4)!
        if self.player.alive and p1_in.hood_toggle_pressed and self.player.toggle_kira_hood():
            self._flush_sfx(self.player.pending_sfx)
            if self.player.kira_stealth_unlocked:
                if self.player.kira_hood_on:
                    self.particles.emit_ring(self.player.box.centerx, self.player.box.centery, (132, 232, 255), max_radius=26.0, duration=0.28, width=2)
                    self.particles.emit_burst(self.player.box.centerx, self.player.box.centery, PALETTE["kira_purple"], count=16, speed=78.0, gravity=-20.0, size=1, life=0.32)
                    self.particles.emit_text(self.player.box.centerx, self.player.y - 14, "НЕВИДИМОСТЬ!", (152, 238, 255), big=True)
                else:
                    self.particles.emit_burst(self.player.box.centerx, self.player.y + 4, PALETTE["kira_purple"], count=10, speed=58.0, gravity=-15.0, size=1, life=0.26)
                    self.particles.emit_text(self.player.box.centerx, self.player.y - 12, "ВИДИМА", (212, 184, 248))
            else:
                self.particles.emit_burst(self.player.box.centerx, self.player.y + 4, PALETTE["kira_purple"], count=10, speed=58.0, gravity=-15.0, size=1, life=0.26)
        if self.player.alive and p1_in.neon_toggle_pressed and self.player.toggle_kira_neon():
            self.particles.emit_ring(self.player.box.centerx, self.player.box.centery, (112, 255, 84), max_radius=22.0, duration=0.24, width=2)
            if self.player.kira_creep_mounting:
                self.particles.emit_text(self.player.box.centerx, self.player.y - 16, "ПОЛЁТ НА КРИПЕ!", (132, 255, 232), big=True)
        # Level 24 ONLY: Vic activates 2x Exoskeleton on [E] after Vell's sacrifice!
        if self.player.alive and p1_in.interact_pressed and self.player.activate_vic_exoskeleton():
            self.camera.add_shake(5.0, 0.28)
            self.particles.emit_ring(self.player.box.centerx, self.player.box.centery, (112, 255, 148), max_radius=46.0, duration=0.38, width=3)
            self.particles.emit_burst(self.player.box.centerx, self.player.box.centery, (255, 226, 92), count=24, speed=145.0)
            self.particles.emit_text(self.player.box.centerx, self.player.y - 22, "ЭКЗОСКЕЛЕТ ×2!", (132, 255, 168), big=True)
        if self.player.alive and p1_in.neon_toggle_pressed and self.player.try_phil_haste():
            self.camera.add_shake(2.4, 0.14)
            self.particles.emit_ring(self.player.box.centerx, self.player.box.centery, (252, 218, 76), max_radius=30.0, duration=0.30, width=2)
            self.particles.emit_burst(self.player.box.centerx, self.player.box.centery, (92, 244, 255), count=18, speed=115.0)
            self.particles.emit_text(self.player.box.centerx, self.player.y - 14, "УСКОРЕНИЕ x2 (5с)!", (252, 224, 96), big=True)

        # Level 6 & 7 In-World Shop interaction [E]: buy directly from pedestals on the map, or exit via Backvit!
        if isinstance(self.director, (ShopDirector, BridgeDirector)) and any_interact_pressed:
            near_stand = self.director.nearest_shop_stand()
            if near_stand is not None:
                self._interact_shop_stand(near_stand)
            elif self.director.is_near_counter():
                from src.scenes.world_map import WorldMapScene

                self.engine.audio.play("ui_select")
                self.engine.set_scene(WorldMapScene(self.engine, focus_level=self.level_num))
                return
            elif isinstance(self.director, BridgeDirector) and self.director.stage == "pay_gate" and self.director.is_near_toll_gate():
                opened, missing = self.director.try_pay_toll(self.engine.progression)
                self._flush_sfx(self.player.pending_sfx)
                gb = self.level.bridge_gate_box
                if opened and gb is not None:
                    self.camera.add_shake(3.4, 0.22)
                    self.particles.emit_ring(gb.centerx, gb.centery, (255, 224, 92), max_radius=46.0, duration=0.42, width=3)
                    self.particles.emit_burst(gb.centerx, gb.centery, (255, 218, 84), count=28, speed=130.0)
                    self.particles.emit_text(gb.centerx, gb.top + 28, "ВОРОТА ОТКРЫТЫ!", PALETTE["vic_green"], big=True)
                    self.hud.show_banner("МОСТ В ЛЕС ОТКРЫТ!", 2.2)
                elif missing > 0 and gb is not None:
                    self.engine.audio.play("shield_block", 0.6)
                    self.particles.emit_text(gb.centerx, gb.top + 28, f"Нужно ещё {missing} мон.", PALETTE["danger"])

        # Level 4 Jetpack Chase Mode: W/S vertical flight, dodge obstacles, shoot backward at Hecatoncheir (10 dmg)!
        if isinstance(self.director, CastleDirector) and self.director.chase_active:
            self._update_jetpack_chase(dt)
            return

        # Level 20 Mothership Aerial Flight & Unavoidable Rocket Barrage Mode!
        if isinstance(self.director, MothershipDirector) and self.director.is_flying_mode:
            self._update_mothership_flight(dt)
            return

        if self.backvit.visible and any_interact_pressed and any(self.backvit.is_player_near(lp.box) for lp in self._living_players()):
            if isinstance(self.director, TrainingGroundDirector) and self.director.stage == "go_to_pipe":
                if self.director.spawn_sparring_dummy():
                    self.hud.show_banner("СПАРРИНГ: ИСПЫТАЙ НАГРАДУ!", 2.0)
                    self.engine.audio.play("ui_select")
                else:
                    self.hud.show_bark("Баквит: Прыгай в широкую трубу справа, когда будешь готов!", 2.4)
            elif isinstance(self.director, LevelEditorDirector):
                self.hud.show_bark("Баквит: Это Редактор уровней — здесь создаётся весь наш мир!", 2.4)
            elif isinstance(self.director, TrainingGroundDirector):
                self.hud.show_bark("Баквит: Тренировочный монстр ждёт впереди!", 2.2)
            else:
                self.hud.show_bark("Баквит: Держись, герой — приключение продолжается!", 2.2)

        is_repairing = isinstance(self.director, SewersDirector) and self.director.stage == "repair" and any_interact_held and self.director.is_near_burst_pipe()
        if is_repairing and self.level.burst_pipe is not None:
            self._repair_sfx_timer += dt
            if self._repair_sfx_timer >= 0.30:
                self._repair_sfx_timer = 0.0
                self.engine.audio.play("pipe_repair", 0.65)
                self.particles.emit_burst(self.level.burst_pipe.centerx, self.level.burst_pipe.centery, (246, 206, 98), count=7, speed=75.0)
        is_repairing_bridge = (
            isinstance(self.director, HiddenVillageDirector)
            and self.director.stage == "repair_bridge"
            and any_interact_held
            and self.director.is_near_broken_bridge()
            and (self.player.can_repair or (self.player2 is not None and self.player2.can_repair) or self.difficulty == "peaceful")
        )
        if is_repairing_bridge and self.level.forest_bridge is not None:
            self._bridge_sfx_timer += dt
            if self._bridge_sfx_timer >= 0.28:
                self._bridge_sfx_timer = 0.0
                self.engine.audio.play("bridge_repair", 0.72)
                fb = self.level.forest_bridge
                rx = fb.x0 + fb.width * fb.repair_progress
                self.particles.emit_ring(rx, fb.y, PALETTE["vic_green"], max_radius=18.0, duration=0.22, width=2)
                self.particles.emit_burst(rx, fb.y, (255, 224, 96), count=10, speed=85.0, gravity=110.0)

        latched_rats = [e for e in self.director.enemies if isinstance(e, RoboRat) and e.is_latched]
        grabbing_trees = [e for e in self.director.enemies if isinstance(e, CarnivorousTreeEnemy) and e.is_grabbing]
        rooted_by_rat = len(latched_rats) > 0
        rooted_by_tree = len(grabbing_trees) > 0
        rooted = rooted_by_rat or rooted_by_tree

        new_proj = (
            self.player.try_ability_action(held=p1_in.ability_held, just_pressed=p1_in.ability_pressed)
            if self.player.alive
            else None
        )
        if new_proj is not None:
            setattr(new_proj, "owner_player", self.player)
            self.projectiles.append(new_proj)
            if new_proj.kind == "bolt":
                self._emit_kira_bolt_vfx(self.player, new_proj)
            elif new_proj.kind in ("fireball", "freezeball", "energyball", "timeball"):
                self._emit_phil_spell_vfx(self.player, new_proj)

        if self.player.is_shield_active:
            self._shield_spark_timer += dt
            if self._shield_spark_timer >= 0.09:
                self._shield_spark_timer = 0.0
                sx = self.player.box.centerx + self.player.facing * 17
                self.particles.emit_ember(sx, self.player.box.centery + random.uniform(-16, 12), PALETTE["shield_art"])
                if isinstance(self.player.ability, ArtShieldAbility) and self.player.ability.dual_sides:
                    bx = self.player.box.centerx - self.player.facing * 17
                    self.particles.emit_ember(bx, self.player.box.centery + random.uniform(-16, 12), (255, 198, 96))

        if self.player.alive and p1_in.melee_pressed and not self._camera_click_consumed:
            # Lv.3 Art Sword Blaster mode: LMB/J shoots 10 HP fireball sharing melee cooldown (falls back to bare-handed melee when disarmed!)
            if isinstance(self.player.ability, ArtShieldAbility) and self.player.ability.blaster_mode and not self.player.is_weapon_disarmed:
                if self.player.ability.blaster_ammo > 0:
                    bproj = self.player.try_art_blaster()
                    if bproj is not None:
                        setattr(bproj, "owner_player", self.player)
                        self.projectiles.append(bproj)
                        self.camera.add_shake(1.8, 0.10)
                        self.particles.emit_ring(bproj.x + 6, bproj.y + 7, PALETTE["fire_orange"], max_radius=18.0, duration=0.20)
                        self.particles.emit_burst(bproj.x + 6, bproj.y + 7, (255, 194, 78), count=12, speed=85.0, gravity=-15.0)
                    elif self.player.is_shield_active:
                        self.particles.emit_text(self.player.box.centerx, self.player.y - 6, "ЩИТ ВКЛ!", PALETTE["shield_art"])
                else:
                    # Auto-return to sword melee once all 10 blaster fireballs are spent!
                    self.player.ability.blaster_mode = False
                    strike = self.player.try_melee(down_held=inp.held(pygame.K_s, pygame.K_DOWN))
                    if strike is not None:
                        self._emit_melee_vfx(strike)
                        self._resolve_melee_strike(strike)
            else:
                strike = self.player.try_melee(down_held=inp.held(pygame.K_s, pygame.K_DOWN))
                if strike is not None:
                    self._emit_melee_vfx(strike)
                    self._resolve_melee_strike(strike)
                elif self.player.is_shield_active:
                    self.particles.emit_text(self.player.box.centerx, self.player.y - 6, "ЩИТ ВКЛ!", PALETTE["shield_art"])

        is_feasting = isinstance(self.director, HiddenVillageDirector) and self.director.stage == "feast_eat"
        is_ascending = isinstance(self.director, UnknownLocationDirector) and self.director.stage == "ascend"
        is_lair_cutscene = (
            isinstance(self.director, MourgarthLairDirector)
            and self.director.stage in (
                "masha_beam",
                "masha_amber",
                "hecatoncheir_slam",
                "floor_fall",
            )
        ) or (isinstance(self.director, ShowdownDirector) and self.director.is_cutscene_locked) or (isinstance(self.director, FinalDirector) and self.director.is_cutscene_locked)
        is_mine_cutscene = isinstance(self.director, FuelMineDirector) and self.director.stage in (
            "scrap_takeoff",
            "surface_arrive",
            "ride_to_cavern",
            "ride_to_village",
            "ride_to_surface",
            "village_mining",
            "takeoff_outro",
        )
        is_junk_cutscene = isinstance(self.director, EdgeOfMapDirector) and self.director.stage in (
            "fly_in",
            "chupa_emerge",
            "chupa_grab",
            "chupa_flee",
        )
        is_refueling = (
            isinstance(self.director, FuelMineDirector)
            and self.director.stage == "refuel_aircraft"
            and any_interact_held
            and self.director.is_near_aircraft()
            and self.director.fuel >= 100
        )
        if is_refueling and self.level.aircraft_box is not None:
            self._fuel_sfx_timer += dt
            if self._fuel_sfx_timer >= 0.28:
                self._fuel_sfx_timer = 0.0
                self.engine.audio.play("fuel_fill", 0.72)
                ab = self.level.aircraft_box
                self.particles.emit_burst(ab.centerx + 16, ab.centery, (76, 244, 234), count=8, speed=72.0, gravity=-40.0)
        p1_repair_lock = p1_in.interact_held and (is_repairing or is_repairing_bridge or is_refueling)
        lock_ctrl = rooted or p1_repair_lock or is_feasting or is_ascending or is_lair_cutscene or is_mine_cutscene or is_junk_cutscene
        move_x = 0 if (lock_ctrl or not self.player.alive) else p1_in.move_x
        move_y = 0 if (lock_ctrl or not self.player.alive) else p1_in.move_y
        jump_now = False if (lock_ctrl or not self.player.alive) else p1_in.jump_pressed
        sprint_now = False if (lock_ctrl or not self.player.alive) else p1_in.sprint_held
        crouch_now = False if (lock_ctrl or not self.player.alive) else p1_in.crouch_held
        if isinstance(self.director, UnknownLocationDirector) and self.director.stage in ("glitch_fall", "void_land", "steal_dash"):
            move_x = 0
            move_y = 0
            jump_now = False
            sprint_now = False
            crouch_now = False
        if rooted and self.player.alive and p1_in.move_x != 0:
            self.player.facing = 1 if p1_in.move_x > 0 else -1

        was_grounded = self.player.on_ground
        was_sprinting = self.player.is_sprinting
        prev_vy = self.player.vy
        prev_vx = self.player.vx
        prev_facing = self.player.facing
        eff_solids = self.level.solids
        eff_platforms = self.level.platforms
        eff_vines = self.level.vines
        eff_world_w = self.level.width
        if isinstance(self.director, RavineDirector):
            # Ride smoothly with whichever moving Ravine Pillar the player is standing on!
            sp_cur = self.director.standing_pillar
            if sp_cur is not None and sp_cur.solid_active and self.player.on_ground and not jump_now:
                self.player.x = max(14.0, min(self.level.width - self.player.w - 14.0, self.player.x + sp_cur.dx))
                self.player.y = sp_cur.y - self.player.h
            eff_platforms = list(self.level.platforms) + self.director.active_pillar_boxes()
        elif isinstance(self.director, UnknownLocationDirector):
            if not self.director.in_void:
                eff_solids = self.director.fall_walls if self.director.stage == "glitch_fall" else self.director.forest_solids
                eff_platforms = []
            else:
                vp_cur = self.director.standing_platform
                if vp_cur is not None and vp_cur.solid_active and self.player.on_ground and not jump_now:
                    self.player.x = max(14.0, min(self.level.width - self.player.w - 14.0, self.player.x + vp_cur.dx))
                    self.player.y = vp_cur.y - self.player.h
                eff_platforms = list(self.level.platforms) + self.director.active_platform_boxes()
        elif isinstance(self.director, HiddenVillageDirector):
            eff_solids = self.director.active_solids()
            eff_platforms = self.director.active_platforms()
            eff_vines = self.director.active_vines()
            eff_world_w = self.director.active_world_width()
            self.camera.world_width = eff_world_w
        elif isinstance(self.director, LevelEditorDirector):
            eff_solids = self.director.active_solids()
            eff_platforms = []
            eff_vines = []
            eff_world_w = self.director.active_world_width()
            self.camera.world_width = eff_world_w
        elif isinstance(self.director, CommunicationTowerDirector):
            eff_platforms = self.director.active_platforms()
            eff_vines = []
        elif isinstance(self.director, FuelMineDirector):
            eff_solids = self.director.active_solids()
            eff_platforms = []
            eff_vines = []
            eff_world_w = self.director.active_world_width()
            self.camera.world_width = eff_world_w

        if is_ascending:
            # Level 10 Ending: hero gently levitates upward out of the Cosmic Void with glowing sparkles!
            if random.random() < 0.65:
                self.particles.emit_ember(self.player.box.centerx + random.uniform(-14, 14), self.player.box.bottom, random.choice(((96, 248, 255), (255, 224, 96), (238, 112, 248))))
        elif isinstance(self.director, MourgarthLairDirector) and self.director.stage == "floor_fall":
            # Smooth fall through the shattered floor into the older lower vault!
            if random.random() < 0.7:
                self.particles.emit_burst(self.player.box.centerx + random.uniform(-18, 18), self.player.box.bottom, (112, 134, 146), count=2, speed=70.0, gravity=180.0, size=2, life=0.30)
        elif isinstance(self.director, FuelMineDirector) and self.director.stage in ("takeoff_outro", "scrap_takeoff", "surface_arrive"):
            if random.random() < 0.85:
                tail_off = 4 if self.director.stage == "surface_arrive" else 66
                self.particles.emit_ember(self.director.aircraft_x + tail_off, self.director.aircraft_y + 24, (76, 248, 240))
                self.particles.emit_ember(self.director.aircraft_x + tail_off, self.director.aircraft_y + 30, (255, 224, 112))
        elif isinstance(self.director, EdgeOfMapDirector) and self.director.is_flying_in:
            if random.random() < 0.85:
                self.particles.emit_ember(self.director.aircraft_x + 4, self.director.aircraft_y + 24, (76, 248, 240))
                self.particles.emit_ember(self.director.aircraft_x + 12, self.director.aircraft_y + 30, (255, 224, 112))
        elif isinstance(self.director, FuelMineDirector) and self.director.is_riding:
            # Riding minecart smoothly along glowing turquoise rails (wheel sparks during departure)!
            if not self.director.ride_panorama_active and random.random() < 0.75:
                self.particles.emit_ember(self.director.cart_x + 12, self.director.cart_y + 24, (76, 244, 234))
                self.particles.emit_ember(self.director.cart_x + 34, self.director.cart_y + 24, (255, 224, 112))
        else:
            if self.player.alive:
                self.player.update_player(
                    dt,
                    move_x,
                    jump_now,
                    eff_solids,
                    eff_platforms,
                    eff_world_w,
                    sprint_held=sprint_now,
                    crouch_held=crouch_now,
                    move_y=move_y,
                    vines=eff_vines,
                )
        # Update Player 2 (independent controls, combat, abilities, Creep & auto-leash) in 2P Co-op!
        if self.player2 is not None and p2_in is not None:
            p2_repair_lock = p2_in.interact_held and (is_repairing or is_repairing_bridge or is_refueling)
            p2_cutscene_lock = (
                p2_repair_lock
                or is_feasting
                or is_ascending
                or is_lair_cutscene
                or is_mine_cutscene
                or is_junk_cutscene
                or (isinstance(self.director, UnknownLocationDirector) and self.director.stage in ("glitch_fall", "void_land", "steal_dash"))
            )
            # Ride moving Ravine Pillars / Void Platforms smoothly for Player 2 too!
            if isinstance(self.director, RavineDirector) and self._p2_standing_pillar is not None:
                sp2 = self._p2_standing_pillar
                if sp2.solid_active and self.player2.on_ground and not p2_in.jump_pressed:
                    self.player2.x = max(14.0, min(self.level.width - self.player2.w - 14.0, self.player2.x + sp2.dx))
                    self.player2.y = sp2.y - self.player2.h
            elif isinstance(self.director, UnknownLocationDirector) and self.director.in_void and self._p2_standing_void_plat is not None:
                vp2 = self._p2_standing_void_plat
                if vp2.solid_active and self.player2.on_ground and not p2_in.jump_pressed:
                    self.player2.x = max(14.0, min(self.level.width - self.player2.w - 14.0, self.player2.x + vp2.dx))
                    self.player2.y = vp2.y - self.player2.h
            self._update_player2(dt, p2_in, eff_solids, eff_platforms, eff_vines, eff_world_w, p2_cutscene_lock)
        # Level 10: Detect stepping onto any of the 22 moving collapsing cosmic platforms (P1 & P2)!
        if isinstance(self.director, UnknownLocationDirector) and self.director.in_void:
            landed_vp: Optional[VoidPlatform] = None
            if self.player.alive and self.player.on_ground:
                for vp in self.director.void_platforms:
                    if not vp.solid_active:
                        continue
                    if (
                        abs(self.player.box.bottom - vp.y) <= 5.5
                        and self.player.box.right > vp.x + 2.0
                        and self.player.box.left < vp.x + vp.w - 2.0
                    ):
                        landed_vp = vp
                        break
            self.director.standing_platform = landed_vp
            landed_vp2: Optional[VoidPlatform] = None
            if self.player2 is not None and self.player2.alive and self.player2.on_ground:
                for vp in self.director.void_platforms:
                    if not vp.solid_active:
                        continue
                    if (
                        abs(self.player2.box.bottom - vp.y) <= 5.5
                        and self.player2.box.right > vp.x + 2.0
                        and self.player2.box.left < vp.x + vp.w - 2.0
                    ):
                        landed_vp2 = vp
                        break
            self._p2_standing_void_plat = landed_vp2
            for step_vp in (landed_vp, landed_vp2):
                if step_vp is not None:
                    vpev = self.director.on_platform_stepped(step_vp)
                    if vpev == "collapse_start":
                        self.camera.add_shake(2.2, 0.14)
                        self.particles.emit_ring(step_vp.x + step_vp.w * 0.5, step_vp.y + 4, (255, 86, 206), max_radius=24.0, duration=0.26, width=2)
                        self.particles.emit_burst(step_vp.x + step_vp.w * 0.5, step_vp.y + 6, (96, 238, 255), count=14, speed=82.0, gravity=160.0)
        # Level 9: Detect stepping onto any of the 24 chaotically moving colored ravine pillars (P1 & P2)!
        if isinstance(self.director, RavineDirector):
            landed_p: Optional[RavinePillar] = None
            if self.player.alive and self.player.on_ground:
                for p in self.director.pillars:
                    if not p.solid_active:
                        continue
                    if (
                        abs(self.player.box.bottom - p.y) <= 5.5
                        and self.player.box.right > p.x + 2.0
                        and self.player.box.left < p.x + p.w - 2.0
                    ):
                        landed_p = p
                        break
            self.director.standing_pillar = landed_p
            landed_p2: Optional[RavinePillar] = None
            if self.player2 is not None and self.player2.alive and self.player2.on_ground:
                for p in self.director.pillars:
                    if not p.solid_active:
                        continue
                    if (
                        abs(self.player2.box.bottom - p.y) <= 5.5
                        and self.player2.box.right > p.x + 2.0
                        and self.player2.box.left < p.x + p.w - 2.0
                    ):
                        landed_p2 = p
                        break
            self._p2_standing_pillar = landed_p2
            for step_p in (landed_p, landed_p2):
                if step_p is None:
                    continue
                pev = self.director.on_pillar_stepped(step_p)
                if pev == "green_save":
                    self.particles.emit_ring(step_p.x + step_p.w * 0.5, step_p.y, (72, 248, 146), max_radius=28.0, duration=0.34, width=2)
                    self.particles.emit_ring(step_p.x + step_p.w * 0.5, step_p.y, (186, 255, 214), max_radius=16.0, duration=0.24, width=1)
                    self.particles.emit_burst(step_p.x + step_p.w * 0.5, step_p.y, (132, 255, 182), count=14, speed=72.0, gravity=-25.0)
                elif pev == "blue_start":
                    self.camera.add_shake(2.2, 0.16)
                    self.particles.emit_ring(step_p.x + step_p.w * 0.5, step_p.y + 4, (92, 212, 255), max_radius=24.0, duration=0.28, width=2)
                    self.particles.emit_burst(step_p.x + step_p.w * 0.5, step_p.y + 6, (118, 226, 255), count=14, speed=76.0, gravity=160.0)
                elif pev == "red_swarm":
                    self.camera.add_shake(4.8, 0.28)
                    self.particles.emit_ring(step_p.x + step_p.w * 0.5, step_p.y, (255, 68, 86), max_radius=42.0, duration=0.38, width=3)
                    self.particles.emit_ring(step_p.x + step_p.w * 0.5, step_p.y, (255, 224, 62), max_radius=26.0, duration=0.28, width=2)
                    self.particles.emit_burst(step_p.x + step_p.w * 0.5, step_p.y, (255, 224, 62), count=24, speed=125.0)
                    for nb in self.director.enemies[-10:]:
                        if isinstance(nb, CyberBeeEnemy):
                            self.particles.emit_ring(nb.box.centerx, nb.box.centery, (255, 234, 72), max_radius=14.0, duration=0.22, width=1)
        # On Castle: keep player safely on the courtyard ledge until they put on the Jetpack!
        if (
            isinstance(self.director, CastleDirector)
            and not self.director.has_jetpack
            and self.level.cliff_x is not None
            and self.player.x < self.level.cliff_x + 2.0
        ):
            self.player.x = self.level.cliff_x + 2.0
        # On Level 7 Bridge: closed 100-coin Toll Gate blocks passage until paid!
        if (
            isinstance(self.director, BridgeDirector)
            and not self.director.gate_open
            and self.level.bridge_gate_box is not None
            and self.player.x + self.player.w > self.level.bridge_gate_box.left
        ):
            self.player.x = self.level.bridge_gate_box.left - self.player.w
        self._flush_sfx(self.player.pending_sfx)

        # Ongoing Level-Up celestial sparkles & secondary shockwave rings!
        if self.player.level_up_vfx_timer > 0.0:
            self._lu_spark_timer += dt
            if self._lu_spark_timer >= 0.055:
                self._lu_spark_timer = 0.0
                sx = self.player.box.centerx + random.uniform(-18, 18)
                sy = self.player.box.bottom - random.uniform(2, 26)
                scol = random.choice(((255, 244, 168), (255, 206, 74), self._actor_accent(self.player)))
                self.particles.emit_ember(sx, sy, scol)
            if self._lu_ring_stage == 0 and self.player.level_up_vfx_timer <= 2.05:
                self._lu_ring_stage = 1
                self.particles.emit_ring(self.player.box.centerx, self.player.box.centery, self._actor_accent(self.player), max_radius=46.0, duration=0.42, width=2)
                self._spawn_player_afterimage((255, 236, 134))
            elif self._lu_ring_stage == 1 and self.player.level_up_vfx_timer <= 1.35:
                self._lu_ring_stage = 2
                self.particles.emit_ring(self.player.box.centerx, self.player.box.centery, (255, 232, 124), max_radius=50.0, duration=0.45, width=2)

        # Instant knockout if player falls into Sewer water OR abyss! (In Co-op, level continues if partner lives!)
        if self.level.water_y is not None and self.player.alive and self.player.y + self.player.h > self.level.water_y + 2:
            self.particles.emit_burst(self.player.box.centerx, self.level.water_y, (72, 242, 118), count=22, speed=115.0)
            self.particles.emit_ring(self.player.box.centerx, self.level.water_y, (92, 246, 128), max_radius=28.0, duration=0.30)
            self.particles.emit_text(self.player.box.centerx, self.level.water_y - 18, "УПАЛ В КАНАЛИЗАЦИЮ!", PALETTE["danger"], big=True)
            self.player.hp = 0
            self.player.alive = False
            self._p1_pit_death = True
            self.camera.add_shake(4.5, 0.25)
            if not self._any_player_alive():
                self._defeat_cause = "pit"
                self._on_player_death()
                return
        skip_abyss = (isinstance(self.director, UnknownLocationDirector) and self.director.stage in ("glitch_fall", "ascend")) or (
            isinstance(self.director, EdgeOfMapDirector) and self.director.is_flying_in
        )
        eff_abyss_y = self.level.abyss_y
        if isinstance(self.director, FuelMineDirector):
            eff_abyss_y = self.director.cavern_abyss_y if (self.director.zone == "cavern" and not self.director.is_riding) else None
        if not skip_abyss and eff_abyss_y is not None and self.player.alive and self.player.y > eff_abyss_y:
            self.particles.emit_text(self.player.box.centerx, VIRTUAL_HEIGHT - 44, "УПАЛ В ПРОПАСТЬ!", PALETTE["danger"], big=True)
            self.player.hp = 0
            self.player.alive = False
            self._p1_pit_death = True
            self.camera.add_shake(4.5, 0.25)
            if not self._any_player_alive():
                self._defeat_cause = "pit"
                self._on_player_death()
                return
        if self.player2 is not None and self.player2.alive:
            if self.level.water_y is not None and self.player2.y + self.player2.h > self.level.water_y + 2:
                self.particles.emit_burst(self.player2.box.centerx, self.level.water_y, (72, 242, 118), count=20, speed=115.0)
                self.particles.emit_text(self.player2.box.centerx, self.level.water_y - 18, "P2 УПАЛ В ВОДУ!", PALETTE["danger"], big=True)
                self.player2.hp = 0
                self.player2.alive = False
                self._p2_pit_death = True
                self.camera.add_shake(4.0, 0.22)
                if not self._any_player_alive():
                    self._defeat_cause = "pit"
                    self._on_player_death()
                    return
            elif not skip_abyss and eff_abyss_y is not None and self.player2.y > eff_abyss_y:
                self.particles.emit_text(self.player2.box.centerx, VIRTUAL_HEIGHT - 44, "P2 В ПРОПАСТЬ!", PALETTE["danger"], big=True)
                self.player2.hp = 0
                self.player2.alive = False
                self._p2_pit_death = True
                self.camera.add_shake(4.0, 0.22)
                if not self._any_player_alive():
                    self._defeat_cause = "pit"
                    self._on_player_death()
                    return

        # Art Lv.4 Grounded Double-Jump crimson-gold air-kick pad, sparks & afterimage!
        if self._dj_pad_timer > 0.0:
            self._dj_pad_timer = max(0.0, self._dj_pad_timer - dt)
        if self.player.just_double_jumped:
            self._dj_pad_pos = (self.player.box.centerx, self.player.box.bottom + 1.0)
            self._dj_pad_timer = 0.34
            self.particles.emit_ring(self.player.box.centerx, self.player.box.bottom, (255, 224, 108), max_radius=17.0, duration=0.22, width=2)
            self.particles.emit_burst(self.player.box.centerx, self.player.box.bottom - 1, (255, 216, 98), count=10, speed=76.0, gravity=160.0, size=2, life=0.28)
            self._spawn_player_afterimage((255, 206, 76))
        elif self.player.double_jump_anim_timer > 0.0 and random.random() < 0.45:
            self.particles.emit_ember(self.player.box.centerx + random.uniform(-6, 6), self.player.box.bottom, (255, 216, 98))

        if was_grounded and not self.player.on_ground and self.player.vy < 0:
            self.particles.emit_dust(self.player.box.centerx, self.player.box.bottom - 1, count=7, spread=42.0)
            self._spawn_player_afterimage(self._actor_accent(self.player))
        elif not was_grounded and self.player.on_ground:
            self.camera.add_landing_nod(prev_vy)
            self.particles.emit_surface_landing(self.player.box.centerx, self.player.box.bottom - 1, prev_vy, self.level.theme)
        elif self.player.on_ground and prev_facing != self.player.facing and abs(prev_vx) > 68.0:
            self.particles.emit_skid_turn(self.player.box.centerx, self.player.box.bottom - 1, prev_facing, self.level.theme)
        elif self.player.on_ground and self.player.is_sprinting:
            acc_p1 = self._actor_accent(self.player)
            if not was_sprinting:
                self.engine.audio.play("sprint_dash", 0.75)
                self.particles.emit_sprint_dust(
                    self.player.box.centerx,
                    self.player.box.bottom - 1,
                    self.player.facing,
                    theme=self.level.theme,
                    accent=acc_p1,
                )
                self.particles.emit_ring(self.player.box.centerx - self.player.facing * 6, self.player.box.bottom - 5, acc_p1, max_radius=14.0, duration=0.18, width=1)
                self._spawn_player_afterimage(acc_p1)
            self._sprint_dust_timer += dt
            self._sprint_ghost_timer += dt
            if self._sprint_dust_timer >= 0.065:
                self._sprint_dust_timer = 0.0
                self.particles.emit_sprint_dust(
                    self.player.box.centerx,
                    self.player.box.bottom - 1,
                    self.player.facing,
                    theme=self.level.theme,
                    accent=acc_p1,
                )
            if self._sprint_ghost_timer >= 0.10:
                self._sprint_ghost_timer = 0.0
                self._spawn_player_afterimage(acc_p1)
        elif self.player.on_ground and abs(self.player.vx) > 20.0:
            self._run_dust_timer += dt
            if self._run_dust_timer >= 0.16:
                self._run_dust_timer = 0.0
                self.particles.emit_dust(self.player.box.centerx - self.player.facing * 4, self.player.box.bottom - 1, count=2, spread=16.0)
        self._emit_hero_skin_run_fx(self.player, dt, is_p2=False)
        if self.player2 is not None and self.player2.alive:
            self._emit_hero_skin_run_fx(self.player2, dt, is_p2=True)

        # Projectiles (supports Vic Lv.2 Fireball weak-spot x2 = 20 dmg AND Fireball melting Freezeball slow!)
        for proj in self.projectiles:
            prev_bottom = proj.y + proj.h
            proj.update(dt)
            if proj.kind == "bolt":
                bsk = getattr(proj, "skin_id", "default")
                bcol = (
                    (255, 224, 78)
                    if bsk == "kira_yellow"
                    else (72, 246, 255)
                    if bsk == "kira_corrupted"
                    else (216, 232, 246)
                    if bsk == "kira_alpine"
                    else (168, 252, 212)
                    if bsk == "kira_legendary"
                    else (206, 134, 255)
                )
                self.particles.emit_burst(proj.x + 2, proj.y + 2, bcol, count=1, speed=18.0, gravity=0.0, size=1, life=0.16)
            elif proj.kind in ("fireball", "freezeball", "energyball", "timeball"):
                psk = getattr(proj, "skin_id", "default")
                if psk == "phil_red":
                    # Red Phil: crimson-crystalline sparks replacing standard magic trail!
                    self.particles.emit_burst(proj.x + 6, proj.y + 7, (242, 58, 66), count=2, speed=38.0, gravity=-14.0, size=2, life=0.22)
                    if random.random() < 0.55:
                        self.particles.emit_burst(proj.x + 6, proj.y + 6, (255, 198, 190), count=1, speed=26.0, gravity=-8.0, size=1, life=0.18)
                elif psk == "vic_burgundy":
                    self.particles.emit_burst(proj.x + 6, proj.y + 7, (255, 62, 74), count=2, speed=42.0, gravity=-20.0, size=2, life=0.22)
                    if random.random() < 0.6:
                        self.particles.emit_ember(proj.x + 6, proj.y + 6, (255, 198, 186))
                elif psk == "vic_corrupted":
                    self.particles.emit_burst(proj.x + 6, proj.y + 7, (255, 48, 68), count=2, speed=26.0, gravity=0.0, size=1, life=0.18)
                    if random.random() < 0.55:
                        self.particles.emit_laser_tracer(proj.x - proj.facing * 8, proj.y + 7, proj.x + 6, proj.y + 7, (255, 56, 74), duration=0.10)
                else:
                    if proj.kind == "fireball":
                        self.particles.emit_burst(proj.x + 6, proj.y + 7, PALETTE["fire_orange"], count=2, speed=36.0, gravity=-24.0, size=2, life=0.22)
                        if random.random() < 0.55:
                            self.particles.emit_ember(proj.x + 6, proj.y + 6, (255, 224, 96))
                    elif proj.kind == "freezeball":
                        self.particles.emit_burst(proj.x + 6, proj.y + 7, PALETTE["ice_blue"], count=2, speed=30.0, gravity=14.0, size=2, life=0.28)
                        if random.random() < 0.45:
                            self.particles.emit_burst(proj.x + 6, proj.y + 6, (232, 250, 255), count=1, speed=22.0, gravity=18.0, size=1, life=0.24)
                    elif proj.kind == "energyball":
                        self.particles.emit_burst(proj.x + 6, proj.y + 7, (92, 238, 255), count=2, speed=44.0, gravity=0.0, size=2, life=0.22)
                        self.particles.emit_burst(proj.x + 6, proj.y + 7, (255, 238, 112), count=1, speed=38.0, gravity=-12.0, size=1, life=0.18)
                    elif proj.kind == "timeball":
                        self.particles.emit_burst(proj.x + 6, proj.y + 7, (252, 214, 78), count=2, speed=34.0, gravity=0.0, size=2, life=0.26)
                        if random.random() < 0.25:
                            self.particles.emit_ring(proj.x + 6, proj.y + 7, (255, 232, 126), max_radius=9.0, duration=0.18, width=1)
                    if psk == "phil_corrupted":
                        # Corrupted Phil: subtle digital static noise + green & violet sparks along spell flight!
                        ccol = random.choice(((72, 248, 124), (198, 86, 255), (228, 234, 244), (28, 32, 46)))
                        self.particles.emit_burst(proj.x + 6, proj.y + 7, ccol, count=2, speed=38.0, gravity=0.0, size=1, life=0.18)

            hit_any = False
            for enemy in self.director.enemies:
                hit_ok = (
                    enemy.intersects_attack(proj.box)
                    if isinstance(enemy, (KarkinosBoss, PiggyBankBoss, CarnivorousTreeEnemy, GlitchStalkerBoss, MourgarthBoss, MourgarthArmedBoss, TvMonsterBoss, HecatoncheirFistBoss))
                    else (enemy.alive and proj.box.intersects(enemy.box))
                )
                if hit_ok:
                    proj_owner: Player = getattr(proj, "owner_player", self.player)
                    # Level 22 Salamander Illusion Clone: projectiles pass RIGHT THROUGH while the clone instantly evaporates!
                    if isinstance(enemy, ShadowLizard) and enemy.is_illusion_clone:
                        enemy.take_hit(
                            base_damage=proj.damage,
                            hit_box=proj.box,
                            attacker_can_crit_weak_spot=False,
                            attacker_x=proj.x - proj.facing * 20.0,
                        )
                        self._flush_sfx(enemy.pending_sfx, world_x=enemy.box.centerx)
                        self.particles.emit_ring(enemy.box.centerx, enemy.box.centery, (132, 244, 168), max_radius=20.0, duration=0.22, width=2)
                        self.particles.emit_burst(enemy.box.centerx, enemy.box.centery, (168, 224, 186), count=10, speed=85.0, gravity=-25.0, size=2, life=0.28)
                        continue
                    if isinstance(enemy, TvMonsterBoss):
                        res = enemy.take_hit(
                            base_damage=proj.damage,
                            hit_box=proj.box,
                            attacker_can_crit_weak_spot=proj_owner.can_see_weak_spots,
                            attacker_x=proj.x - proj.facing * 20.0,
                            is_projectile=True,
                        )
                        self._flush_sfx(enemy.pending_sfx)
                        self.particles.emit_ring(proj.x + 6, proj.y + 7, (112, 248, 255), max_radius=16.0, duration=0.22, width=2)
                        self.particles.emit_text(enemy.box.centerx, enemy.y - 10, "ИММУН!", (132, 248, 255), big=True)
                        proj.alive = False
                        hit_any = True
                        break
                    is_robo_bonus = proj.robot_damage_mult > 1.0 and getattr(enemy, "is_robot", False)
                    eff_dmg = int(round(proj.damage * proj.robot_damage_mult)) if is_robo_bonus else proj.damage
                    res = enemy.take_hit(
                        base_damage=eff_dmg,
                        hit_box=proj.box,
                        attacker_can_crit_weak_spot=proj_owner.can_see_weak_spots,
                        attacker_x=proj.x - proj.facing * 20.0,
                        slow_factor=proj.slow_factor,
                        slow_duration=proj.slow_duration,
                        clears_slow=proj.clears_slow,
                    )
                    if proj.time_freeze_duration > 0.0 and enemy.alive:
                        enemy.apply_time_freeze(proj.time_freeze_duration)
                        self.engine.audio.play("time_freeze", 0.85)
                        self.particles.emit_ring(enemy.box.centerx, enemy.box.centery, (252, 218, 76), max_radius=32.0, duration=0.36, width=2)
                        self.particles.emit_text(enemy.box.centerx, enemy.y - 16, "ВРЕМЯ СТОП!", (252, 224, 96), big=True)
                    self._emit_projectile_impact(proj)
                    self._on_enemy_hit_feedback(enemy, res, proj.kind == "freezeball", attacker=proj_owner)
                    if is_robo_bonus and res.hp_damage > 0:
                        self.particles.emit_text(enemy.box.centerx, enemy.y - 26, "РОБО ×2!", (112, 246, 255), big=True)
                    proj.alive = False
                    hit_any = True
                    break
            if hit_any:
                continue

            hit_surface = False
            for solid in eff_solids:
                if proj.box.intersects(solid):
                    hit_surface = True
                    break
            if not hit_surface and proj.kind == "bolt" and proj.vy > 0.0:
                for plat in eff_platforms:
                    if proj.box.right > plat.left and proj.box.left < plat.right:
                        if prev_bottom <= plat.top + 4.0 and proj.y + proj.h >= plat.top:
                            proj.y = plat.top - proj.h
                            hit_surface = True
                            break

            if hit_surface:
                if proj.kind == "bolt":
                    self._stick_missed_bolt(proj)
                self._emit_projectile_impact(proj)
                proj.alive = False
                continue

            # Missed Kira bolt reaching max range drops & embeds into the floor at screen edge for Creep to retrieve!
            if not proj.alive and proj.kind == "bolt":
                self._stick_missed_bolt(proj)
        self.projectiles = [p for p in self.projectiles if p.alive]

        # Update stuck Kira bolts & Creep flying off Kira's shoulder to fetch missed arrows!
        for sb in self.stuck_bolts:
            sb.life -= dt
        self.stuck_bolts = [sb for sb in self.stuck_bolts if sb.life > 0.0]
        if self.hero_id == "kira" and self.player.alive:
            delivered = self.creep_fetcher.update(dt, self.player.box, self.player.facing, self.player.has_creep_pet, self.stuck_bolts)
            self._flush_sfx(self.creep_fetcher.pending_sfx)
            if delivered and isinstance(self.player.ability, KiraCrossbowAbility):
                if self.player.ability.return_bolt():
                    self.particles.emit_burst(self.player.box.centerx, self.player.y - 4, PALETTE["kira_purple"], count=8, speed=62.0, gravity=-15.0)
                    self.particles.emit_text(self.player.box.centerx, self.player.y - 16, "+1 стрела", (134, 246, 224))
        if self.player2 is not None and self.hero2_id == "kira" and self.player2.alive and self.creep_fetcher2 is not None:
            delivered2 = self.creep_fetcher2.update(dt, self.player2.box, self.player2.facing, self.player2.has_creep_pet, self.stuck_bolts)
            self._flush_sfx(self.creep_fetcher2.pending_sfx)
            if delivered2 and isinstance(self.player2.ability, KiraCrossbowAbility):
                if self.player2.ability.return_bolt():
                    self.particles.emit_burst(self.player2.box.centerx, self.player2.y - 4, PALETTE["kira_purple"], count=8, speed=62.0, gravity=-15.0)
                    self.particles.emit_text(self.player2.box.centerx, self.player2.y - 16, "+1 стрела", (134, 246, 224))

        # Update Enemy Projectiles (checks ALL living non-invisible players in Co-op!)
        for ep in self.enemy_projectiles:
            ep.update(dt)
            if random.random() < 0.65:
                self.particles.emit_burst(ep.x + 4, ep.y + 2, (255, 228, 96), count=1, speed=18.0, gravity=0.0, size=1, life=0.14)
            hit_p: Optional[Player] = None
            for lp in self._living_players():
                if not lp.is_invisible and ep.box.intersects(lp.box):
                    hit_p = lp
                    break
            if hit_p is not None:
                if ep.petrify_duration > 0.0:
                    _, blocked = hit_p.take_damage(
                        max(1, ep.damage),
                        attacker_x=ep.x,
                        hit_box=ep.box,
                        hit_side_override=ep.hit_side_override,
                    ) if hit_p.is_shield_active else (0, False)
                    if blocked:
                        self._flush_sfx(hit_p.pending_sfx)
                        self.camera.add_shake(2.0, 0.10)
                        self.particles.emit_ring(hit_p.box.centerx, hit_p.box.centery, PALETTE["shield_art"], max_radius=18.0, duration=0.22)
                        self.particles.emit_text(hit_p.box.centerx, hit_p.y - 8, "БЛОК", PALETTE["shield_art"], big=True)
                    else:
                        hit_p.apply_petrify(ep.petrify_duration)
                        self._flush_sfx(hit_p.pending_sfx)
                        self.camera.add_shake(3.8, 0.22)
                        self.particles.emit_ring(hit_p.box.centerx, hit_p.box.centery, (255, 64, 158), max_radius=28.0, duration=0.30, width=2)
                        self.particles.emit_burst(hit_p.box.centerx, hit_p.box.centery, (164, 168, 178), count=18, speed=95.0, gravity=140.0)
                        self.particles.emit_text(hit_p.box.centerx, hit_p.y - 14, "ОКАМЕНЕНИЕ!", (206, 212, 224), big=True)
                    ep.alive = False
                    continue
                lost, blocked = hit_p.take_damage(
                    ep.damage,
                    attacker_x=ep.x,
                    hit_box=ep.box,
                    hit_side_override=ep.hit_side_override,
                )
                self._flush_sfx(hit_p.pending_sfx)
                if blocked:
                    self.camera.add_shake(2.0, 0.10)
                    b_dir = 1.0 if ep.x >= hit_p.box.centerx else -1.0
                    self.camera.add_kick(-b_dir * 2.4, 0.0)
                    self.particles.emit_hit_sparks(hit_p.box.centerx + b_dir * 7, hit_p.box.centery, b_dir, PALETTE["shield_art"], (255, 238, 162), count=8, speed=150.0)
                    self.particles.emit_impact_star(hit_p.box.centerx + b_dir * 7, hit_p.box.centery, PALETTE["shield_art"], radius=13.0, duration=0.14)
                    self.particles.emit_ring(hit_p.box.centerx, hit_p.box.centery, PALETTE["shield_art"], max_radius=18.0, duration=0.22)
                    self.particles.emit_text(hit_p.box.centerx, hit_p.y - 8, "БЛОК", PALETTE["shield_art"], big=True)
                elif lost > 0:
                    self._damage_flash = max(self._damage_flash, 0.72)
                    if hit_p is self.player:
                        self.hud._hp_trail_hold = 0.22
                        self.hud.reset_combo()
                    else:
                        self.coop.p2_hp_trail_hold = 0.22
                    h_dir = 1.0 if hit_p.box.centerx >= ep.x else -1.0
                    self.camera.add_kick(h_dir * 3.8, 1.2)
                    self.particles.emit_hit_sparks(hit_p.box.centerx, hit_p.box.centery, h_dir, PALETTE["hp_red"], (255, 212, 134), count=7, speed=145.0)
                    if ep.kind == "bee_stinger":
                        hit_p.apply_stinger_slow(percent=0.01, duration=2.0)
                        self.particles.emit_burst(hit_p.box.centerx, hit_p.box.centery, (248, 232, 62), count=6, speed=68.0)
                        pct = int(round(hit_p.stinger_slow_percent * 100))
                        self.particles.emit_text(hit_p.box.centerx, hit_p.y - 10, f"-{lost} (-{pct}%)", (255, 232, 86))
                    else:
                        self.camera.add_shake(3.0, 0.14)
                        self.particles.emit_burst(hit_p.box.centerx, hit_p.box.centery, (255, 214, 72), count=10, speed=90.0)
                        lbl = f"СВЕРХУ -{lost}!" if ep.hit_side_override == "top" else f"-{lost}"
                        self.particles.emit_text(hit_p.box.centerx, hit_p.y - 10, lbl, PALETTE["danger"], big=True)
                        if ep.time_freeze_duration > 0.0 and hit_p.alive:
                            hit_p.apply_time_freeze(ep.time_freeze_duration)
                            self.engine.audio.play("time_freeze", 0.85)
                            self.particles.emit_ring(hit_p.box.centerx, hit_p.box.centery, (252, 218, 76), max_radius=28.0, duration=0.32, width=2)
                            self.particles.emit_text(hit_p.box.centerx, hit_p.y - 18, "ВРЕМЯ СТОП!", (252, 224, 96), big=True)
                        if ep.slow_factor is not None and ep.slow_factor < 1.0 and hit_p.alive:
                            hit_p.apply_slow(ep.slow_factor, ep.slow_duration)
                            self.particles.emit_ring(hit_p.box.centerx, hit_p.box.centery, PALETTE["ice_blue"], max_radius=22.0, duration=0.24)
                        elif ep.clears_slow and hit_p.is_slowed:
                            hit_p.clear_slow()
                ep.alive = False
                continue
            for solid in self.level.solids:
                if ep.box.intersects(solid):
                    ep.alive = False
                    break
            if ep.alive and isinstance(self.director, ShowdownDirector):
                for ally in self.director.allies:
                    if ally.alive and ep.box.intersects(ally.box):
                        if ally.take_damage_ally(ep.damage, attacker_x=ep.x):
                            self.particles.emit_burst(ep.x + 5, ep.y + 5, (255, 138, 48), count=9, speed=88.0)
                        ep.alive = False
                        break
            if ep.alive and self.level.junk_covers:
                for cov in self.level.junk_covers:
                    if ep.box.intersects(cov):
                        # On Level 17 (junk covers), barricades block shots ONLY when a hero is actively crouching ([S]) behind them!
                        sheltered = any(
                            lp.is_crouching and abs(lp.box.centerx - cov.centerx) <= cov.w * 0.5 + 26.0
                            for lp in self._living_players()
                        )
                        if sheltered:
                            ep.alive = False
                            self.particles.emit_burst(ep.x + 6, ep.y + 5, (255, 168, 52), count=8, speed=78.0)
                            break
        self.enemy_projectiles = [ep for ep in self.enemy_projectiles if ep.alive]

        if isinstance(self.director, WaveArenaDirector) and self.director.warp_vfx_events:
            for wx_v, wy_v in self.director.warp_vfx_events:
                self.particles.emit_ring(wx_v, wy_v, (112, 238, 255), max_radius=22.0, duration=0.26, width=2)
                self.particles.emit_burst(wx_v, wy_v, (186, 128, 255), count=10, speed=78.0, gravity=0.0, size=2, life=0.28)
            self.director.warp_vfx_events.clear()

        # Record any active enemies in the Bestiary (cheap O(1) set lookup; saves only on first-ever encounter!)
        self._record_active_bestiary_encounters()

        # Enemies AI (in 2P Co-op, each enemy tracks the nearest visible living player & bosses deal 2x damage!)
        can_latch_more = not rooted_by_rat
        all_living_invisible = all(lp.is_invisible for lp in self._living_players()) if self._living_players() else False
        for enemy in self.director.enemies:
            eid = id(enemy)
            prev_st = self._prev_enemy_states.get(eid)
            tgt_p = self._nearest_living_player(enemy.box.centerx)

            # v0.18.1 Kira Lv.4 Stealth Hood (Level 18+): if ALL living heroes are invisible, enemies scan nearby ground!
            if all_living_invisible and enemy.alive:
                if hasattr(enemy, "is_guarding"):
                    enemy.is_guarding = False
                if hasattr(enemy, "hit_flash_timer") and enemy.hit_flash_timer > 0.0:
                    enemy.hit_flash_timer = max(0.0, enemy.hit_flash_timer - dt)
                if hasattr(enemy, "hurt_timer") and enemy.hurt_timer > 0.0:
                    enemy.hurt_timer = max(0.0, enemy.hurt_timer - dt)
                if hasattr(enemy, "slow_timer") and enemy.slow_timer > 0.0:
                    enemy.slow_timer = max(0.0, enemy.slow_timer - dt)
                if hasattr(enemy, "time_freeze_timer") and enemy.time_freeze_timer > 0.0:
                    enemy.time_freeze_timer = max(0.0, enemy.time_freeze_timer - dt)
                if hasattr(enemy, "state") and enemy.state in ("windup", "strike", "guard"):
                    enemy.state = "chase"
                # Gentle confused patrol around the enemy's current anchor (never runs off to the edge of the map!)
                anchor_x = getattr(enemy, "_stealth_anchor_x", None)
                if anchor_x is None:
                    enemy._stealth_anchor_x = float(enemy.x)
                    enemy._stealth_patrol_t = 0.0
                    anchor_x = float(enemy.x)
                enemy._stealth_patrol_t = getattr(enemy, "_stealth_patrol_t", 0.0) + dt
                phase = enemy._stealth_patrol_t % 4.4
                if phase < 1.2:
                    enemy.vx = 0.0
                    enemy.facing = 1 if int(enemy._stealth_patrol_t * 1.4) % 2 == 0 else -1
                elif phase < 2.2:
                    if enemy.x < min(eff_world_w - enemy.w - 36.0, anchor_x + 80.0):
                        enemy.facing = 1
                        enemy.vx = 46.0
                    else:
                        enemy.vx = 0.0
                elif phase < 3.4:
                    enemy.vx = 0.0
                    enemy.facing = -1 if int(enemy._stealth_patrol_t * 1.4) % 2 == 0 else 1
                else:
                    if enemy.x > max(36.0, anchor_x - 80.0):
                        enemy.facing = -1
                        enemy.vx = -46.0
                    else:
                        enemy.vx = 0.0
                if hasattr(enemy, "move_and_collide") and hasattr(enemy, "vy"):
                    enemy.vy = min(560.0, enemy.vy + 760.0 * dt)
                    enemy.move_and_collide(dt, eff_solids, eff_platforms, eff_world_w)
                self._prev_enemy_states[eid] = getattr(enemy, "state", "idle")
                continue
            elif hasattr(enemy, "_stealth_anchor_x"):
                # Kira is visible again — clear stealth patrol anchor so the enemy snaps straight back to pursuit!
                enemy._stealth_anchor_x = None

            if isinstance(enemy, RoboRat):
                atk = enemy.update_ai(dt, tgt_p.box, self.level.solids, self.level.platforms, self.level.width, can_latch_more=can_latch_more)
            elif isinstance(enemy, ShadowLizard):
                atk = enemy.update_ai(dt, tgt_p.box, self.level.solids, self.level.platforms, self.level.width)
                if prev_st == "drop" and enemy.state == "chase":
                    self.camera.add_shake(5.0, 0.28)
                    self.particles.emit_ring(enemy.box.centerx, enemy.box.bottom - 2, (92, 246, 128), max_radius=36.0, duration=0.32, width=3)
                    self.particles.emit_dust(enemy.box.centerx, enemy.box.bottom - 1, count=14, spread=72.0)
            elif isinstance(enemy, MorgartRobot):
                atk = enemy.update_ai(dt, tgt_p.box, eff_solids, eff_platforms, eff_world_w)
                if getattr(enemy, "fired_projectiles", None):
                    for fp in enemy.fired_projectiles:
                        self.particles.emit_ring(fp.x + 7, fp.y + 6, PALETTE["fire_orange"], max_radius=16.0, duration=0.22, width=2)
                    self.enemy_projectiles.extend(enemy.fired_projectiles)
                    enemy.fired_projectiles.clear()
            elif isinstance(enemy, ZombieVeggie):
                atk = enemy.update_ai(dt, tgt_p.box, self.level.solids, self.level.platforms, self.level.width)
            elif isinstance(enemy, FlyingMorgartRobot):
                atk = enemy.update_ai(dt, tgt_p.box, self.level.solids, self.level.platforms, self.level.width)
                if enemy.fired_projectiles:
                    self.enemy_projectiles.extend(enemy.fired_projectiles)
                    enemy.fired_projectiles.clear()
            elif isinstance(enemy, PossessedCitizenEnemy):
                cit_sibs = [e for e in self.director.enemies if isinstance(e, PossessedCitizenEnemy) and e.alive]
                atk = enemy.update_ai(dt, tgt_p.box, eff_solids, eff_platforms, eff_world_w, siblings=cit_sibs)
                self._flush_sfx(enemy.pending_sfx)
            elif isinstance(enemy, FinalMourgarthBoss):
                atk = enemy.update_ai(dt, tgt_p.box, eff_solids, eff_platforms, eff_world_w)
                self._flush_sfx(enemy.pending_sfx)
                if prev_st == "dive_windup" and enemy.state == "dive_strike":
                    hb_f = enemy.four_arm_hitbox()
                    self.camera.add_shake(5.4, 0.24)
                    self.particles.emit_ring(hb_f.centerx, enemy.box.centery, (238, 248, 255), max_radius=44.0, duration=0.28, width=3)
                    self.particles.emit_burst(hb_f.centerx, enemy.box.centery, (255, 86, 62), count=18, speed=135.0)
                if enemy.fired_projectiles:
                    for fp in enemy.fired_projectiles:
                        fp.damage = int(self.coop.scale_incoming_boss_damage(enemy, fp.damage))
                    self.enemy_projectiles.extend(enemy.fired_projectiles)
                    enemy.fired_projectiles.clear()
                if enemy.quake_triggered:
                    self.camera.add_shake(7.6, 0.42)
                    self.particles.emit_ring(enemy.box.centerx, enemy.box.bottom - 4, (132, 232, 255), max_radius=62.0, duration=0.38, width=3)
                    self.particles.emit_dust(enemy.box.centerx, enemy.box.bottom - 2, count=22, spread=96.0)
                    for lp_q in self._living_players():
                        if lp_q.y + lp_q.h < self.level.ground_y - 16.0:
                            lp_q.on_ground = False
                            lp_q.y += 16.0
                            lp_q.vy = max(lp_q.vy, 165.0)
                if enemy.guitar_wave_triggered:
                    self.camera.add_shake(5.8, 0.35)
                    self.particles.emit_ring(enemy.box.centerx, enemy.box.centery, (82, 246, 198), max_radius=120.0, duration=0.45, width=3)
                    for lp_g in self._living_players():
                        lp_g.apply_guitar_levitate(duration=2.5, lift_height=56.0)
                        self.particles.emit_text(lp_g.box.centerx, lp_g.y - 18, "ВОЛНА МОРГАРТА!", (98, 248, 212), big=True)
            elif isinstance(enemy, HecatoncheirFistBoss):
                atk = enemy.update_ai(dt, tgt_p.box, eff_solids, eff_platforms, eff_world_w)
                self._flush_sfx(enemy.pending_sfx)
                if enemy.just_slammed_pos is not None:
                    sx_f, sy_f = enemy.just_slammed_pos
                    self.camera.add_shake(7.2, 0.34)
                    self.particles.emit_ring(sx_f, sy_f - 6, (255, 96, 62), max_radius=54.0, duration=0.34, width=3)
                    self.particles.emit_burst(sx_f, sy_f - 4, (198, 176, 142), count=22, speed=165.0, gravity=260.0, size=2, life=0.42)
                # Giant fists can also smash Salamander's ally robots if they get caught in the slam!
                if atk is not None and isinstance(self.director, ShowdownDirector):
                    for ally in self.director.allies:
                        if ally.alive and atk.box.intersects(ally.box):
                            if ally.take_damage_ally(atk.damage, attacker_x=atk.attacker_x):
                                self.particles.emit_burst(ally.box.centerx, ally.box.centery, (255, 128, 48), count=14, speed=135.0, gravity=180.0, size=2, life=0.32)
            elif isinstance(enemy, VellEnemy):
                atk = enemy.update_ai(dt, tgt_p.box, self.level.solids, self.level.platforms, self.level.width)
                if enemy.fired_projectiles:
                    for fp in enemy.fired_projectiles:
                        fp.damage = int(self.coop.scale_incoming_boss_damage(enemy, fp.damage))
                    self.enemy_projectiles.extend(enemy.fired_projectiles)
                    enemy.fired_projectiles.clear()
            elif isinstance(enemy, CyberBeeEnemy):
                bee_siblings = [e for e in self.director.enemies if isinstance(e, CyberBeeEnemy) and e.alive]
                atk = enemy.update_ai(dt, tgt_p.box, self.level.solids, self.level.platforms, self.level.width, siblings=bee_siblings)
                if enemy.alive and random.random() < 0.16:
                    self.particles.emit_burst(enemy.box.centerx, enemy.box.centery - 3, (252, 238, 92), count=1, speed=22.0, gravity=0.0, size=1, life=0.16)
                elif not enemy.alive and enemy.death_timer > 0.0 and random.random() < 0.65:
                    self.particles.emit_burst(enemy.box.centerx, enemy.box.centery, (255, 236, 78), count=2, speed=55.0, gravity=80.0, size=1, life=0.18)
                if enemy.fired_projectiles:
                    for fp in enemy.fired_projectiles:
                        self.particles.emit_ring(fp.x, fp.y, (255, 236, 72), max_radius=10.0, duration=0.16, width=1)
                    self.enemy_projectiles.extend(enemy.fired_projectiles)
                    enemy.fired_projectiles.clear()
            elif isinstance(enemy, CarnivorousTreeEnemy):
                atk = enemy.update_ai(dt, tgt_p.box, self.level.solids, self.level.platforms, self.level.width)
                if prev_st == "lurk" and enemy.state == "grabbing":
                    # Dramatic ambush burst when the disguised Pandora plant snaps open!
                    self.camera.add_shake(4.8, 0.25)
                    self.particles.emit_ring(enemy.box.centerx, enemy.y + 24, (226, 62, 108), max_radius=34.0, duration=0.28, width=3)
                    self.particles.emit_burst(enemy.box.centerx, enemy.y + 24, (112, 236, 126), count=18, speed=115.0)
                    self.particles.emit_burst(enemy.box.centerx, enemy.y + 24, (255, 214, 72), count=10, speed=90.0)
            elif isinstance(enemy, PiggyBankBoss):
                atk = enemy.update_ai(dt, tgt_p.box, self.level.solids, self.level.platforms, self.level.width)
                if prev_st == "slam_drop" and enemy.state == "slam_sit":
                    self.camera.add_shake(6.2, 0.30)
                    self.particles.emit_ring(enemy.box.centerx, self.level.ground_y - 4, (255, 198, 62), max_radius=58.0, duration=0.34, width=3)
                    self.particles.emit_burst(enemy.box.centerx, self.level.ground_y - 4, (255, 152, 48), count=22, speed=145.0, gravity=110.0)
                    self.particles.emit_dust(enemy.box.centerx, self.level.ground_y - 2, count=16, spread=95.0)
                elif prev_st == "whip_windup" and enemy.state == "whip_strike":
                    wh = enemy.whip_hitbox()
                    self.camera.add_shake(3.8, 0.18)
                    self.particles.emit_ring(wh.centerx, self.level.ground_y - 8, (182, 86, 238), max_radius=32.0, duration=0.24, width=2)
                    self.particles.emit_dust(wh.centerx, self.level.ground_y - 2, count=10, spread=64.0)
            elif isinstance(enemy, GlitchStalkerBoss):
                atk = enemy.update_ai(dt, tgt_p.box, eff_solids, eff_platforms, eff_world_w)
                if enemy.fired_projectiles:
                    for fp in enemy.fired_projectiles:
                        fp.damage = int(self.coop.scale_incoming_boss_damage(enemy, fp.damage))
                        self.particles.emit_ring(fp.x + 6, fp.y + 4, (255, 52, 148), max_radius=16.0, duration=0.20, width=2)
                    self.enemy_projectiles.extend(enemy.fired_projectiles)
                    enemy.fired_projectiles.clear()
                if prev_st == "tentacle_windup" and enemy.state == "tentacle_strike":
                    th = enemy.tentacle_hitbox()
                    self.camera.add_shake(4.4, 0.20)
                    self.particles.emit_ring(th.centerx, self.level.ground_y - 10, (252, 42, 74), max_radius=34.0, duration=0.26, width=2)
                    self.particles.emit_burst(th.centerx, self.level.ground_y - 8, (255, 76, 118), count=14, speed=110.0)
            elif isinstance(enemy, MourgarthBoss):
                atk = enemy.update_ai(dt, tgt_p.box, eff_solids, eff_platforms, eff_world_w)
                if prev_st == "arm_windup" and enemy.state == "arm_strike":
                    hb = enemy.four_arm_hitbox()
                    self.camera.add_shake(5.2, 0.24)
                    self.particles.emit_ring(hb.centerx, enemy.box.centery, (54, 242, 232), max_radius=44.0, duration=0.28, width=3)
                    self.particles.emit_burst(hb.centerx, enemy.box.centery, (255, 86, 62), count=18, speed=135.0)
                if enemy.guitar_wave_fired:
                    enemy.guitar_wave_fired = False
                    self.camera.add_shake(6.2, 0.38)
                    self.particles.emit_ring(enemy.box.centerx, enemy.box.centery, (74, 244, 142), max_radius=120.0, duration=0.55, width=3)
                    self.particles.emit_ring(enemy.box.centerx, enemy.box.centery, (255, 224, 92), max_radius=82.0, duration=0.45, width=2)
                    self.particles.emit_burst(enemy.box.centerx, enemy.box.centery, (88, 252, 156), count=20, speed=145.0)
                    for lp in self._living_players():
                        lp.apply_guitar_levitate(duration=2.5, lift_height=56.0)
                        self.particles.emit_ring(lp.box.centerx, lp.box.centery, (74, 244, 142), max_radius=32.0, duration=0.35, width=2)
                        self.particles.emit_text(lp.box.centerx, lp.y - 20, "ВОЛНА ГИТАРЫ (2.5с)!", (112, 255, 168), big=True)
            elif isinstance(enemy, MourgarthArmedBoss):
                atk = enemy.update_ai(dt, tgt_p.box, eff_solids, eff_platforms, eff_world_w)
                if enemy.fired_projectiles:
                    for fp in enemy.fired_projectiles:
                        fp.damage = int(self.coop.scale_incoming_boss_damage(enemy, fp.damage))
                    self.enemy_projectiles.extend(enemy.fired_projectiles)
                    enemy.fired_projectiles.clear()
                if enemy.quake_pending:
                    # Mourgarth lands his wand-leap: whole hall shakes, heroes on Floor 2 / 1.5 fall to Floor 1!
                    enemy.quake_pending = False
                    gy_q = float(self.level.ground_y)
                    self.camera.add_shake(8.0, 0.55)
                    self.particles.emit_ring(enemy.box.centerx, gy_q - 4, (54, 242, 232), max_radius=90.0, duration=0.45, width=3)
                    self.particles.emit_ring(enemy.box.centerx, gy_q - 4, (255, 214, 120), max_radius=60.0, duration=0.34, width=2)
                    self.particles.emit_dust(enemy.box.centerx, gy_q - 2, count=22, spread=150.0)
                    for plat in self.level.platforms:
                        for _ in range(3):
                            self.particles.emit_burst(random.uniform(plat.left, plat.right), plat.bottom, (150, 158, 176), count=1, speed=30.0, gravity=260.0, size=1, life=0.6)
                    self.particles.emit_text(enemy.box.centerx, enemy.y - 14, "ЗЕМЛЕТРЯСЕНИЕ!", (120, 248, 236), big=True)
                    for lp in self._living_players():
                        if knock_off_upper_floors(lp, gy_q):
                            self.particles.emit_text(lp.box.centerx, lp.y - 12, "СБИТ С НОГ!", (255, 198, 96), big=True)
                            if lp is self.player:
                                self._spawn_player_afterimage((120, 248, 236))
            elif isinstance(enemy, TvMonsterBoss):
                atk = enemy.update_ai(dt, tgt_p, eff_solids, eff_platforms, eff_world_w)
                self._flush_sfx(enemy.pending_sfx)
                if prev_st == "teleport_out" and enemy.state == "teleport_in":
                    self.particles.emit_burst(enemy.box.centerx, enemy.box.centery, (96, 248, 255), count=14, speed=110.0, gravity=0.0)
                    self.particles.emit_ring(enemy.box.centerx, enemy.box.centery, (132, 252, 255), max_radius=34.0, duration=0.28, width=2)
                elif prev_st != "remote_windup" and enemy.state == "remote_windup" and enemy.remote_kind == "delete" and enemy.pending_delete_cube is not None:
                    wc = enemy.pending_delete_cube
                    self.particles.emit_text(wc.box.centerx, wc.y - 12, "КУБ ИСЧЕЗНЕТ!", (255, 86, 148), big=True)
                elif prev_st == "remote_windup" and enemy.state == "idle":
                    r_msg = {"fire": "ОГОНЬ НА ТВ!", "trap": "В ЛОВУШКЕ ТВ (3.5с)!", "delete": "КУБ УДАЛЁН (12.5с)!"}.get(enemy.remote_kind, "")
                    if r_msg:
                        self.camera.add_shake(3.4, 0.20)
                        self.particles.emit_text(self.player.box.centerx, self.player.y - 18, r_msg, (255, 198, 86), big=True)
            elif isinstance(enemy, ScorpionBoss):
                atk = enemy.update_ai(dt, tgt_p.box, eff_solids, eff_platforms, eff_world_w)
                self._flush_sfx(enemy.pending_sfx)
            elif isinstance(enemy, ChupacabraThiefEnemy):
                atk = enemy.update_ai(dt, tgt_p.box, eff_solids, eff_platforms, eff_world_w)
                self._flush_sfx(enemy.pending_sfx)
            elif isinstance(enemy, TrashMonsterBoss):
                atk = enemy.update_ai(dt, tgt_p.box, eff_solids, eff_platforms, eff_world_w)
                self._flush_sfx(enemy.pending_sfx)
                if enemy.magnet_triggered and tgt_p.alive:
                    # Right magnetic scoop-claw permanently steals Art's sword-blaster, Phil's staff, or Lena's guitar (Vic IMMUNE!)
                    if tgt_p.apply_weapon_magnet():
                        enemy.stolen_weapon_hero = tgt_p.hero_id
                        self.camera.add_shake(4.0, 0.22)
                        mx, my = enemy.right_claw_magnet_pos()
                        self.particles.emit_ring(mx, my, (112, 212, 255), max_radius=32.0, duration=0.34, width=2)
                        self.particles.emit_burst(tgt_p.box.centerx, tgt_p.box.centery, (132, 198, 255), count=14, speed=110.0)
                        w_label = {"art": "МЕЧ-БЛАСТЕР", "phil": "ПОСОХ", "lena": "ГИТАРА"}.get(tgt_p.hero_id, "ОРУЖИЕ")
                        self.particles.emit_text(tgt_p.box.centerx, tgt_p.y - 22, f"МАГНИТ! {w_label} ПРИТЯНУТ!", (132, 224, 255), big=True)
                    else:
                        # Vic's gloves & goggles cannot be magnetized!
                        self.particles.emit_ring(tgt_p.box.centerx, tgt_p.box.centery, PALETTE["vic_green"], max_radius=22.0, duration=0.28, width=2)
                        self.particles.emit_text(tgt_p.box.centerx, tgt_p.y - 22, "ПЕРЧАТКИ И ОЧКИ НЕ ПРИТЯНУТЬ!", PALETTE["vic_green"], big=True)
                if enemy.death_burst_events:
                    for bx, by, is_final in enemy.death_burst_events:
                        if is_final:
                            self.particles.emit_burst(bx, by, (255, 168, 52), count=38, speed=150.0, gravity=160.0, size=3, life=0.65)
                            self.particles.emit_burst(bx, by, (148, 134, 122), count=24, speed=130.0, gravity=210.0, size=3, life=0.60)
                            self.particles.emit_ring(bx, by, (255, 212, 92), max_radius=66.0, duration=0.50, width=3)
                            self.camera.add_shake(6.8, 0.38)
                        else:
                            self.particles.emit_burst(bx, by, (255, 146, 48), count=14, speed=110.0, gravity=170.0, size=2, life=0.40)
                            self.particles.emit_ring(bx, by, (255, 224, 112), max_radius=24.0, duration=0.26, width=2)
                            self.camera.add_shake(2.8, 0.14)
            elif isinstance(enemy, CentipedeEnemy):
                atk = enemy.update_ai(dt, tgt_p.box, eff_solids, eff_platforms, eff_world_w)
                self._flush_sfx(enemy.pending_sfx)
            elif isinstance(enemy, KarkinosBoss):
                atk = enemy.update_ai(dt, tgt_p.box, self.level.solids, self.level.platforms, self.level.width)
                if enemy.shockwave_charging and random.random() < 0.65:
                    swb = enemy.shockwave_box
                    self.particles.emit_ember(random.uniform(swb.left, swb.right), self.level.ground_y - 3, (255, 168, 52))
                if enemy.shockwave_hit is not None:
                    scx, scy = enemy.box.centerx, self.level.ground_y - 12.0
                    self.camera.add_shake(5.6, 0.28)
                    self.particles.emit_ring(scx, scy, (255, 186, 54), max_radius=74.0, duration=0.36, width=3)
                    self.particles.emit_ring(scx, scy, (238, 62, 46), max_radius=54.0, duration=0.28, width=3)
                    self.particles.emit_burst(scx, scy, (255, 148, 44), count=24, speed=155.0, gravity=110.0)
                    self.particles.emit_dust(scx, self.level.ground_y - 2, count=14, spread=95.0)
                    self.particles.emit_text(scx, enemy.y - 10, "УДАРНАЯ ВОЛНА!", (255, 198, 72), big=True)
                    sw_dmg = self.coop.scale_incoming_boss_damage(enemy, enemy.shockwave_hit.damage)
                    for lp in self._living_players():
                        if enemy.shockwave_hit.box.intersects(lp.box):
                            sw_lost, sw_blk = lp.take_damage(
                                sw_dmg,
                                attacker_x=enemy.shockwave_hit.attacker_x,
                                hit_box=enemy.shockwave_hit.box,
                            )
                            self._flush_sfx(lp.pending_sfx)
                            if sw_blk:
                                self.particles.emit_ring(lp.box.centerx, lp.box.centery, PALETTE["shield_art"], max_radius=18.0, duration=0.22)
                                self.particles.emit_text(lp.box.centerx, lp.y - 8, "БЛОК", PALETTE["shield_art"], big=True)
                            elif sw_lost > 0:
                                self.particles.emit_burst(lp.box.centerx, lp.box.centery, PALETTE["hp_red"], count=14, speed=110.0)
                                self.particles.emit_text(lp.box.centerx, lp.y - 12, f"ВОЛНА -{sw_lost}!", PALETTE["danger"], big=True)
                                if lp.alive:
                                    lp.vy = -135.0
                if prev_st == "slam_strike" and enemy.state == "claw_stuck":
                    self.camera.add_shake(5.2, 0.26)
                    self.particles.emit_ring(enemy.claw_x + enemy.claw_w * 0.5, self.level.ground_y - 4, (255, 206, 72), max_radius=34.0, duration=0.30, width=3)
                    self.particles.emit_dust(enemy.claw_x + enemy.claw_w * 0.5, self.level.ground_y - 2, count=16, spread=78.0)
                elif enemy.state == "falling":
                    self.camera.add_shake(3.5, 0.12)
                    if random.random() < 0.75:
                        self.particles.emit_burst(enemy.box.centerx + random.uniform(-32, 32), enemy.box.centery, (255, 198, 62), count=5, speed=110.0)
                        self.particles.emit_burst(enemy.box.centerx + random.uniform(-32, 32), enemy.box.centery, (112, 116, 134), count=5, speed=95.0)
            else:
                raw_box = enemy.update_ai(dt, tgt_p.box, self.level.solids, self.level.platforms, self.level.width)
                atk = EnemyAttackHit(raw_box, enemy.config.melee_damage, enemy.box.centerx) if raw_box is not None else None
                if prev_st == "draw_sword" and enemy.state == "chase":
                    self.particles.emit_ring(enemy.box.centerx, enemy.y + 10, (246, 224, 152), max_radius=20.0, duration=0.24)
                    self.particles.emit_burst(enemy.box.centerx, enemy.y + 10, (255, 240, 186), count=10, speed=70.0, gravity=40.0)

            self._flush_sfx(enemy.pending_sfx, world_x=enemy.box.centerx)
            self._prev_enemy_states[eid] = enemy.state

            if enemy.alive and enemy.is_slowed and random.random() < 0.35:
                self.particles.emit_ember(enemy.box.centerx + random.uniform(-9, 9), enemy.box.centery + random.uniform(-10, 10), PALETTE["ice_blue"])

            if atk is not None:
                eff_atk_dmg = self.coop.scale_incoming_boss_damage(enemy, atk.damage)
                for lp in self._living_players():
                    if lp.is_invisible or not atk.box.intersects(lp.box):
                        continue
                    lost, blocked = lp.take_damage(
                        eff_atk_dmg,
                        attacker_x=atk.attacker_x,
                        hit_box=atk.box,
                        hit_side_override=atk.hit_side_override,
                    )
                    self._flush_sfx(lp.pending_sfx)
                    if blocked:
                        self.camera.add_shake(2.2, 0.12)
                        b_dir = 1.0 if atk.attacker_x >= lp.box.centerx else -1.0
                        self.camera.add_kick(-b_dir * 3.2, 0.0)
                        self.particles.emit_hit_sparks(lp.box.centerx + b_dir * 8, lp.box.centery, b_dir, PALETTE["shield_art"], (255, 240, 168), count=11, speed=170.0, thickness=2)
                        self.particles.emit_impact_star(lp.box.centerx + b_dir * 8, lp.box.centery, PALETTE["shield_art"], radius=15.0, duration=0.15)
                        self.particles.emit_hex_shield_ripple(lp.box.centerx + b_dir * 7, lp.box.centery, PALETTE["shield_art"], max_radius=22.0)
                        self.particles.emit_bouncing_sparks(lp.box.centerx + b_dir * 8, lp.box.centery, PALETTE["shield_art"], lp.box.bottom, count=7, speed=105.0)
                        self.particles.emit_text(lp.box.centerx, lp.y - 8, "БЛОК", PALETTE["shield_art"], big=True)
                    elif lost > 0:
                        if self.player2 is not None:
                            self.engine.input.rumble_player(1 if lp is self.player else 2, 0.55, 0.70, 120)
                        else:
                            self.engine.input.rumble(0.55, 0.70, 120)
                        self._damage_flash = max(self._damage_flash, 0.90 if eff_atk_dmg >= 15 else 0.72)
                        if lp is self.player:
                            self.hud._hp_trail_hold = 0.24
                            self.hud.reset_combo()
                        else:
                            self.coop.p2_hp_trail_hold = 0.24
                        h_dir = 1.0 if lp.box.centerx >= atk.attacker_x else -1.0
                        self.camera.add_kick(h_dir * (5.2 if eff_atk_dmg >= 20 else 3.4), 1.6)
                        self.camera.add_shake(3.0 if eff_atk_dmg >= 10 else 2.2, 0.14)
                        self.particles.emit_hit_sparks(lp.box.centerx, lp.box.centery, h_dir, PALETTE["hp_red"], (255, 214, 148), count=9, speed=165.0)
                        self.particles.emit_burst(lp.box.centerx, lp.box.centery, PALETTE["hp_red"], count=10, speed=85.0)
                        if atk.hit_side_override == "top":
                            self.particles.emit_text(lp.box.centerx, lp.y - 10, f"СВЕРХУ -{lost}!", PALETTE["danger"], big=True)
                        elif lp.is_shield_active and lp.last_hit_side == "back":
                            self.particles.emit_text(lp.box.centerx, lp.y - 10, f"В СПИНУ -{lost}!", PALETTE["danger"], big=True)
                        else:
                            self.particles.emit_text(lp.box.centerx, lp.y - 8, f"-{lost}", PALETTE["danger"], big=(eff_atk_dmg >= 10))
                        if isinstance(enemy, RoboRat) and atk.is_latch_bite and not enemy.is_latched and can_latch_more and lp is self.player:
                            enemy.latch_onto(lp.box)
                            can_latch_more = False
                            self.particles.emit_text(lp.box.centerx, lp.y - 18, "ВЦЕПИЛАСЬ!", PALETTE["danger"], big=True)
                        if isinstance(enemy, ScorpionBoss) and enemy.beam_connected and lp.alive:
                            pull_dir = 1.0 if enemy.box.centerx > lp.box.centerx else -1.0
                            min_px = float(self.director.cavern_plat_min_x + 12) if isinstance(self.director, FuelMineDirector) else 18.0
                            max_px = float(self.director.cavern_plat_max_x - lp.w - 12) if isinstance(self.director, FuelMineDirector) else (eff_world_w - lp.w - 18.0)
                            lp.x = max(min_px, min(max_px, lp.x + pull_dir * 72.0))
                            lp.apply_slow(0.5, 2.5)
                            self.camera.add_shake(4.6, 0.26)
                            self.particles.emit_ring(lp.box.centerx, lp.box.centery, (76, 244, 234), max_radius=30.0, duration=0.30, width=2)
                            self.particles.emit_text(lp.box.centerx, lp.y - 22, "ПРИТЯНУТ (-50% 2.5с)!", (118, 252, 244), big=True)
                        if isinstance(enemy, TrashMonsterBoss) and enemy.state == "wheel_charge" and lp.alive:
                            lp.x = max(148.0, min(1200.0, lp.x + enemy.charge_dir * 66.0))
                            lp.vy = -148.0
                            self.camera.add_shake(5.0, 0.24)
                            self.particles.emit_text(lp.box.centerx, lp.y - 22, "ТАРАН!", (255, 168, 52), big=True)

        # Magnetic debris assembly sparkles on Level 4 Castle!
        if isinstance(self.director, CastleDirector) and self.director.stage == "assembling":
            tx, ty = self.director.boss_origin
            if random.random() < 0.7:
                self.particles.emit_ember(tx + random.uniform(-24, 24), ty + random.uniform(-24, 24), (248, 134, 36))
                self.particles.emit_ember(tx + random.uniform(-28, 28), ty + random.uniform(-28, 28), (62, 236, 206))
            self.camera.add_shake(2.0, 0.08)

        ev = self.director.update(dt=dt, hold_interact=any_interact_held, interact_pressed=any_interact_pressed)
        if self.difficulty == "peaceful":
            # Peaceful mode: zero enemies ever spawn!
            self.director.enemies = []
            if isinstance(self.director, SewersDirector) and self.director.stage == "rats":
                self.director.stage = "backvit_outro"
                ev = WaveEvent(open_level_complete=True, banner_text="ТРУБА ПОЧИНЕНА! (МИРНЫЙ РЕЖИМ)")
            elif isinstance(self.director, LivingQuarterDirector) and self.director.stage == "boss":
                self.director.stage = "finished"
                ev = WaveEvent(open_level_complete=True, banner_text="ВОРОТА ОТКРЫТЫ! (МИРНЫЙ РЕЖИМ)")
        else:
            self._sync_coop_enemies(eff_world_w)
        self._flush_sfx(self.player.pending_sfx)
        if self.player2 is not None:
            self._flush_sfx(self.player2.pending_sfx)
        self._apply_wave_event(ev)

        # v0.19.0: Update physical dropped coins (bounces, golden sparkles, pickup by P1 or P2, and abyss loss!)
        if self.coin_drops:
            coin_abyss_y = float((self.level.abyss_y or self.level.height) + 12.0)
            coin_water_y = float(self.level.water_y) if self.level.water_y is not None else None
            coin_max_x = eff_world_w
            if (
                isinstance(self.director, BridgeDirector)
                and not self.director.gate_open
                and self.level.bridge_gate_box is not None
            ):
                coin_max_x = min(coin_max_x, float(self.level.bridge_gate_box.left))
            for coin in self.coin_drops:
                near_p = self._nearest_living_player(coin.centerx)
                picked = coin.update(
                    dt,
                    near_p.box,
                    eff_solids,
                    eff_platforms,
                    coin_max_x,
                    abyss_y=coin_abyss_y,
                    water_y=coin_water_y,
                )
                if not picked and self.player2 is not None and self.player2.alive and coin.box.intersects(self.player2.box):
                    coin.collected = True
                    picked = True
                if coin.just_bounced:
                    self.engine.audio.play_spatial("coin_bounce", coin.centerx, self.player.box.centerx, 0.34)
                    self.particles.emit_burst(coin.centerx, coin.y + coin.h, (255, 224, 86), count=3, speed=46.0, gravity=120.0, size=1, life=0.22)
                elif coin.is_magnetized and not coin.collected and random.random() < 0.55:
                    self.particles.emit_burst(coin.centerx, coin.centery, (255, 236, 122), count=1, speed=22.0, gravity=0.0, size=1, life=0.18)
                elif not coin.collected and not coin.lost_in_abyss and random.random() < 0.08:
                    self.particles.emit_burst(coin.centerx + random.uniform(-3, 3), coin.centery - 2, (255, 242, 148), count=1, speed=18.0, gravity=-14.0, size=1, life=0.24)
                if picked:
                    self.engine.progression.add_coins(coin.value)
                    self.hud.notify_coin_pickup()
                    self.engine.audio.play("coin", 0.48)
                    self.particles.emit_ring(near_p.box.centerx, near_p.box.centery, (255, 232, 108), max_radius=13.0, duration=0.18, width=1)
                    self.particles.emit_ring(coin.centerx, coin.centery, (255, 226, 92), max_radius=14.0 if not coin.big else 20.0, duration=0.20, width=1)
                    self.particles.emit_burst(coin.centerx, coin.centery, (255, 232, 108), count=6 if not coin.big else 10, speed=72.0, gravity=65.0, size=1, life=0.26)
                    self.particles.emit_text(coin.centerx, coin.y - 6, f"+{coin.value} мон.", (255, 226, 92))
                elif coin.lost_in_abyss:
                    self.particles.emit_burst(coin.centerx, min(self.level.height - 4, coin.y), (186, 206, 226), count=4, speed=45.0, gravity=90.0, size=1, life=0.24)
            self.coin_drops = [c for c in self.coin_drops if not c.collected and not c.lost_in_abyss]
        if self._pending_level_complete_ev is not None and not self.coin_drops:
            pend = self._pending_level_complete_ev
            self._pending_level_complete_ev = None
            self._start_victory_celebration(pend)
            return
        if isinstance(self.director, RavineDirector):
            for cp in self.director.collapsed_pillars:
                pcx, pcy = cp.x + cp.w * 0.5, cp.y + cp.h * 0.5
                self.camera.add_shake(3.4, 0.22)
                self.particles.emit_ring(pcx, pcy, (118, 226, 255), max_radius=32.0, duration=0.30, width=2)
                self.particles.emit_burst(pcx, pcy, (92, 128, 152), count=18, speed=115.0, gravity=220.0, size=2, life=0.45)
                self.particles.emit_burst(pcx, pcy, (132, 236, 255), count=10, speed=95.0, gravity=80.0, size=2, life=0.32)
            for rp in self.director.reformed_pillars:
                pcx, pcy = rp.x + rp.w * 0.5, rp.y + rp.h * 0.5
                self.particles.emit_ring(pcx, pcy, (118, 226, 255), max_radius=24.0, duration=0.28, width=2)
                self.particles.emit_burst(pcx, pcy, (176, 246, 255), count=12, speed=62.0, gravity=-30.0)
        if isinstance(self.director, UnknownLocationDirector):
            self._flush_sfx(self.director.chupa.pending_sfx)
            if self.director.music_switch_requested:
                self.director.music_switch_requested = False
                self.engine.audio.play_music("unknown_location_theme")
                self.camera.snap_to(self.player.x, self.player.y)
                self.camera.add_shake(5.5, 0.35)
                self.particles.emit_ring(self.player.box.centerx, self.player.box.centery, (64, 244, 255), max_radius=46.0, duration=0.40, width=3)
                self.particles.emit_burst(self.player.box.centerx, self.player.box.centery, (255, 72, 196), count=28, speed=150.0, gravity=40.0)
            if self.director.sword_stolen_event:
                self.director.sword_stolen_event = False
                self._art_had_sword_before_theft = self.player.has_reward_sword
                self.player.has_reward_sword = False
                if isinstance(self.player.ability, ArtShieldAbility):
                    self._art_had_blaster_before_theft = self.player.ability.blaster_unlocked
                    self.player.ability.blaster_unlocked = False
                    self.player.ability.blaster_mode = False
                self.camera.add_shake(4.5, 0.26)
                self.particles.emit_ring(self.player.box.centerx, self.player.box.centery, (255, 86, 62), max_radius=34.0, duration=0.32, width=2)
                self.particles.emit_burst(self.player.box.centerx, self.player.box.centery, (255, 212, 92), count=22, speed=120.0)
                self.particles.emit_text(self.player.box.centerx, self.player.y - 14, "МЕЧ УКРАДЕН!", PALETTE["danger"], big=True)
            if self.director.sword_returned_event:
                self.director.sword_returned_event = False
                if self._art_had_sword_before_theft:
                    self.player.has_reward_sword = True
                if isinstance(self.player.ability, ArtShieldAbility) and self._art_had_blaster_before_theft:
                    self.player.ability.blaster_unlocked = True
                self.camera.add_shake(4.2, 0.28)
                self.particles.emit_ring(self.player.box.centerx, self.player.box.centery, (255, 224, 96), max_radius=44.0, duration=0.42, width=3)
                self.particles.emit_burst(self.player.box.centerx, self.player.box.centery, (255, 192, 74), count=28, speed=130.0)
                self.particles.emit_text(self.player.box.centerx, self.player.y - 16, "МЕЧ ВОЗВРАЩЁН!", (255, 234, 118), big=True)
            for cp in self.director.collapsed_platforms:
                pcx, pcy = cp.x + cp.w * 0.5, cp.y + cp.h * 0.5
                self.camera.add_shake(3.2, 0.20)
                self.particles.emit_ring(pcx, pcy, (255, 78, 198), max_radius=30.0, duration=0.28, width=2)
                self.particles.emit_burst(pcx, pcy, (92, 68, 142), count=16, speed=120.0, gravity=210.0, size=2, life=0.42)
                self.particles.emit_burst(pcx, pcy, (82, 242, 255), count=10, speed=95.0, gravity=70.0, size=2, life=0.30)
            for rp in self.director.reformed_platforms:
                pcx, pcy = rp.x + rp.w * 0.5, rp.y + rp.h * 0.5
                self.particles.emit_ring(pcx, pcy, (82, 242, 255), max_radius=24.0, duration=0.26, width=2)
                self.particles.emit_burst(pcx, pcy, (255, 118, 226), count=10, speed=60.0, gravity=-25.0)
        if isinstance(self.director, HiddenVillageDirector):
            self._flush_sfx(self.director.vell.pending_sfx)
            if self.director.music_switch_to is not None:
                self.engine.audio.play_music(self.director.music_switch_to)
                self.director.music_switch_to = None
            if self.director.snap_camera_requested:
                self.director.snap_camera_requested = False
                self.camera.world_width = self.director.active_world_width()
                self.camera.snap_to(self.player.x, self.player.y)
            if self.director.butterfly_burst_event:
                self.director.butterfly_burst_event = False
                vx, vy = self.director.vell.box.centerx, self.director.vell.box.centery
                self.particles.emit_ring(vx, vy, (255, 228, 72), max_radius=32.0, duration=0.36, width=2)
                self.particles.emit_ring(vx, vy, (112, 248, 232), max_radius=22.0, duration=0.28, width=1)
                self.particles.emit_burst(vx, vy, (255, 236, 92), count=24, speed=110.0, gravity=-30.0)
            if self.director.vell.is_butterfly and self.director.vell.visible and random.random() < 0.65:
                self.particles.emit_ember(self.director.vell.box.centerx, self.director.vell.box.centery, (255, 232, 82))
            if self.director.pearl.active and random.random() < 0.32:
                self.particles.emit_ember(self.director.pearl.x, self.director.pearl.y, (104, 248, 252))
            if self.director.stage == "feast_eat":
                table_cx = float((self.level.village_castle_x or 1660) + 140)
                if random.random() < 0.45:
                    self.particles.emit_ember(table_cx + random.uniform(-24, 24), 178.0, random.choice(((255, 232, 134), (112, 248, 244), (255, 206, 98))))
                if self.director.feast_event_vfx == "toast":
                    self.director.feast_event_vfx = ""
                    self.particles.emit_ring(table_cx, 174.0, (255, 224, 96), max_radius=26.0, duration=0.36, width=2)
                    self.particles.emit_burst(table_cx, 174.0, (255, 236, 128), count=18, speed=85.0, gravity=-20.0)
                    self.particles.emit_text(table_cx, 148.0, "За принцессу Велл!", (255, 234, 134), big=True)
                elif self.director.feast_event_vfx == "eat":
                    self.director.feast_event_vfx = ""
                    self.particles.emit_burst(self.player.box.centerx + 12, self.player.y + 8, (255, 212, 92), count=14, speed=65.0, gravity=-15.0)
                    self.particles.emit_text(self.player.box.centerx + 12, self.player.y - 12, "Ммм, вкусно!", PALETTE["vic_green"], big=True)
                elif self.director.feast_event_vfx == "pearl_rise":
                    self.director.feast_event_vfx = ""
                    self.particles.emit_ring(table_cx, 162.0, (104, 250, 255), max_radius=36.0, duration=0.45, width=2)
                    self.particles.emit_ring(table_cx, 162.0, (255, 226, 108), max_radius=22.0, duration=0.34, width=2)
                    self.particles.emit_burst(table_cx, 162.0, (124, 252, 255), count=22, speed=95.0, gravity=-25.0)
                    self.particles.emit_text(table_cx, 138.0, "ЖЕМЧУЖИНА ЛЕСА!", (124, 252, 255), big=True)
        if isinstance(self.director, LevelEditorDirector):
            if self.director.music_switch_to is not None:
                self.engine.audio.play_music(self.director.music_switch_to)
                self.director.music_switch_to = None
            if self.director.snap_camera_requested:
                self.director.snap_camera_requested = False
                self.camera.world_width = self.director.active_world_width()
                self.camera.snap_to(self.player.x, self.player.y)
                self.camera.add_shake(4.5, 0.28)
                self.particles.emit_ring(self.player.box.centerx, self.player.box.centery, (96, 248, 255), max_radius=46.0, duration=0.42, width=3)
                self.particles.emit_burst(self.player.box.centerx, self.player.box.centery, (255, 76, 198), count=26, speed=130.0)
        if isinstance(self.director, LivingQuarterDirector) and self.director.unlocked_kira_pet:
            self.engine.progression.unlock_kira_creep_pet()
            if not self.engine.progression.kira_creep_visible:
                self.player.has_creep_pet = False
        if isinstance(self.director, MourgarthLairDirector):
            if self.director.snap_camera_requested:
                self.director.snap_camera_requested = False
                self.camera.snap_to(self.player.x, self.player.y)
                self.camera.add_shake(5.5, 0.34)
            if self.director.stage == "hecatoncheir_slam" and self.director.floor_shattered:
                self.camera.add_shake(5.0, 0.14)
        if isinstance(self.director, FuelMineDirector):
            if self.director.snap_camera_requested:
                self.director.snap_camera_requested = False
                self.particles.clear()
                self.camera.world_width = self.director.active_world_width()
                self.camera.snap_to(self.player.x, self.player.y)
                self.camera.add_shake(3.8, 0.22)
            if self.director.mining_spark_events:
                for sx, sy in self.director.mining_spark_events:
                    self.particles.emit_burst(sx, sy, (96, 250, 242), count=12, speed=102.0, gravity=160.0, size=2, life=0.38)
                    self.particles.emit_ring(sx, sy, (196, 255, 252), max_radius=16.0, duration=0.22, width=1)
                self.camera.add_shake(1.4, 0.09)
            if self.director.scorpion is not None and self.director.scorpion.death_burst_events:
                for bx, by, is_final in self.director.scorpion.death_burst_events:
                    if is_final:
                        self.particles.emit_burst(bx, by, (96, 252, 246), count=38, speed=145.0, gravity=130.0, size=3, life=0.65)
                        self.particles.emit_burst(bx, by, (236, 255, 255), count=18, speed=110.0, gravity=90.0, size=2, life=0.45)
                        self.particles.emit_ring(bx, by, (118, 255, 248), max_radius=62.0, duration=0.48, width=3)
                        self.particles.emit_ring(bx, by, (255, 232, 128), max_radius=38.0, duration=0.35, width=2)
                        self.camera.add_shake(6.2, 0.36)
                        self.director.phase_flash = 0.72
                    else:
                        self.particles.emit_burst(bx, by, (76, 244, 234), count=14, speed=105.0, gravity=150.0, size=2, life=0.42)
                        self.particles.emit_ring(bx, by, (186, 255, 252), max_radius=24.0, duration=0.26, width=2)
                        self.camera.add_shake(2.6, 0.14)
        if isinstance(self.director, EdgeOfMapDirector):
            # Cover barricade sparks when Trash Monster fireballs hit cover!
            for cx_h, cy_h in self.director.cover_hit_events:
                self.particles.emit_burst(cx_h, cy_h, (255, 168, 52), count=8, speed=88.0, gravity=160.0, size=2, life=0.28)
                self.particles.emit_ring(cx_h, cy_h, (255, 224, 112), max_radius=12.0, duration=0.18, width=1)
                self.engine.audio.play("shield_block", 0.42)
            # Active Trash Monster machine-gun fireballs: crouching ([S]) behind a junk_cover blocks damage; standing takes damage!
            boss_x = self.director.boss.box.centerx if self.director.boss is not None else 0.0
            for fb in self.director.boss_fireballs:
                if not fb.alive:
                    continue
                # First check if a CROUCHING player is sheltered behind a junk_cover intersecting this fireball
                blocked_by_cover = False
                for cov in self.level.junk_covers:
                    if fb.box.intersects(cov):
                        for lp in self._living_players():
                            if lp.is_crouching and (
                                abs(lp.box.centerx - cov.centerx) <= cov.w * 0.5 + 28.0
                                or (
                                    ((boss_x < cov.centerx < lp.box.centerx) or (lp.box.centerx < cov.centerx < boss_x))
                                    and abs(lp.box.centerx - cov.centerx) <= 68.0
                                )
                            ):
                                fb.alive = False
                                blocked_by_cover = True
                                self.particles.emit_burst(fb.x + fb.w * 0.5, fb.y + fb.h * 0.5, (255, 178, 56), count=12, speed=95.0)
                                self.particles.emit_ring(fb.x + fb.w * 0.5, fb.y + fb.h * 0.5, (255, 212, 92), max_radius=16.0, duration=0.20)
                                self.particles.emit_text(lp.box.centerx, lp.y - 10, "УКРЫТИЕ!", (122, 246, 178))
                                self.engine.audio.play("shield_block", 0.45)
                                break
                    if blocked_by_cover:
                        break
                if blocked_by_cover or not fb.alive:
                    continue
                for lp in self._living_players():
                    if not lp.is_invisible and fb.box.intersects(lp.box):
                        # Also check if lp is crouching directly behind/inside a cover barricade!
                        crouch_safe = lp.is_crouching and any(
                            abs(lp.box.centerx - cov.centerx) <= cov.w * 0.5 + 24.0
                            for cov in self.level.junk_covers
                        )
                        fb.alive = False
                        if crouch_safe:
                            self.particles.emit_burst(fb.x + fb.w * 0.5, fb.y + fb.h * 0.5, (255, 178, 56), count=12, speed=95.0)
                            self.particles.emit_text(lp.box.centerx, lp.y - 10, "УКРЫТИЕ!", (122, 246, 178))
                            self.engine.audio.play("shield_block", 0.45)
                            break
                        fb_dmg = self.coop.scale_incoming_boss_damage(self.director.boss, fb.damage)
                        lost, blk = lp.take_damage(fb_dmg, attacker_x=fb.x, hit_box=fb.box)
                        self._flush_sfx(lp.pending_sfx)
                        if blk:
                            self.particles.emit_ring(lp.box.centerx, lp.box.centery, PALETTE["shield_art"], max_radius=18.0, duration=0.22)
                            self.particles.emit_text(lp.box.centerx, lp.y - 8, "БЛОК", PALETTE["shield_art"], big=True)
                        elif lost > 0:
                            self.camera.add_shake(3.4, 0.16)
                            self.particles.emit_burst(lp.box.centerx, lp.box.centery, (255, 112, 36), count=14, speed=105.0)
                            self.particles.emit_text(lp.box.centerx, lp.y - 12, f"-{lost}", PALETTE["danger"], big=True)
                        break
        # Lena & Masha smooth aerodynamic flight trail (respects equipped skin accent color!)
        if self.player.is_flying:
            f_acc = self._actor_accent(self.player)
            if random.random() < 0.65:
                fcols = (f_acc, (min(255, f_acc[0] + 45), min(255, f_acc[1] + 45), min(255, f_acc[2] + 45)), (235, 250, 245))
                self.particles.emit_ember(self.player.box.centerx + random.uniform(-10, 10), self.player.box.bottom + 2, random.choice(fcols))
            if abs(self.player.vx) > 45.0 and random.random() < 0.25:
                self.particles.emit_ring(self.player.box.centerx - self.player.facing * 8, self.player.box.bottom - 2, f_acc, max_radius=12.0, duration=0.22, width=1)
            if abs(self.player.vx) > 70.0 and random.random() < 0.22:
                self._spawn_player_afterimage(f_acc)
        if self.player.vic_exo_active and abs(self.player.vx) > 55.0 and random.random() < 0.28:
            self._spawn_player_afterimage((112, 255, 148))
        if self.player.is_invisible and abs(self.player.vx) > 65.0 and random.random() < 0.22:
            self._spawn_player_afterimage((142, 228, 255))
        if isinstance(self.player.ability, PhilMagicAbility) and self.player.ability.haste_timer > 0.0 and random.random() < 0.45:
            self.particles.emit_ember(self.player.box.centerx, self.player.box.centery + random.uniform(-10, 10), (252, 218, 76))
            if abs(self.player.vx) > 20.0 and random.random() < 0.35:
                self._spawn_player_afterimage((252, 218, 76))

        self.backvit.update(dt, self._nearest_living_player(self.backvit.box.centerx).box)
        self._sync_anims(dt)
        if isinstance(self.director, CastleDirector) and self.director.stage == "assembling":
            self.camera.update(dt, self.director.boss_origin[0], self.director.player.box.centery, 1, on_ground=True, vx=0.0)
        elif isinstance(self.director, FuelMineDirector) and self.director.mining_camera_x is not None:
            self.camera.update(dt, self.director.mining_camera_x, self.director.player.box.centery, 0, on_ground=True, vx=0.0)
        elif self.player2 is not None:
            living = self._living_players()
            if len(living) == 2:
                cam_x = (living[0].box.centerx + living[1].box.centerx) * 0.5
                cam_y = (living[0].box.centery + living[1].box.centery) * 0.5
                any_gnd = living[0].on_ground or living[1].on_ground
                self.camera.update(dt, cam_x, cam_y, 0, on_ground=any_gnd, vx=0.0)
            elif len(living) == 1:
                self.camera.update(dt, living[0].box.centerx, living[0].box.centery, living[0].facing, on_ground=living[0].on_ground, vx=living[0].vx)
        else:
            self.camera.update(dt, self.player.box.centerx, self.player.box.centery, self.player.facing, on_ground=self.player.on_ground, vx=self.player.vx)

    def _update_player2(
        self,
        dt: float,
        p2_in,
        eff_solids,
        eff_platforms,
        eff_vines,
        eff_world_w: float,
        cutscene_lock: bool,
    ) -> None:
        """Full independent physics, combat, abilities, Creep & auto-leash for Player 2 in 2P Co-op!"""
        p2 = self.player2
        if p2 is None or not p2.alive:
            return
        if p2_in.switch_spell_pressed:
            p2.switch_spell(step=p2_in.switch_spell_dir or 1)
            rcol = PALETTE["fire_orange"] if p2.hero_id == "art" else PALETTE["ice_blue"]
            self.particles.emit_ring(p2.box.centerx, p2.box.centery, rcol, max_radius=18.0, duration=0.22)
        if p2_in.hood_toggle_pressed and p2.toggle_kira_hood():
            self._flush_sfx(p2.pending_sfx)
            if p2.kira_stealth_unlocked and p2.kira_hood_on:
                self.particles.emit_ring(p2.box.centerx, p2.box.centery, (132, 232, 255), max_radius=24.0, duration=0.26, width=2)
                self.particles.emit_text(p2.box.centerx, p2.y - 14, "НЕВИДИМОСТЬ!", (152, 238, 255), big=True)
        if p2_in.neon_toggle_pressed and p2.toggle_kira_neon():
            self.particles.emit_ring(p2.box.centerx, p2.box.centery, (112, 255, 84), max_radius=20.0, duration=0.22, width=2)
        if p2_in.interact_pressed and p2.activate_vic_exoskeleton():
            self.camera.add_shake(4.2, 0.22)
            self.particles.emit_ring(p2.box.centerx, p2.box.centery, (112, 255, 148), max_radius=42.0, duration=0.34, width=3)
            self.particles.emit_text(p2.box.centerx, p2.y - 20, "ЭКЗОСКЕЛЕТ ×2!", (132, 255, 168), big=True)
        if p2_in.neon_toggle_pressed and p2.try_phil_haste():
            self.particles.emit_ring(p2.box.centerx, p2.box.centery, (252, 218, 76), max_radius=28.0, duration=0.28, width=2)
            self.particles.emit_text(p2.box.centerx, p2.y - 14, "УСКОРЕНИЕ x2!", (252, 224, 96), big=True)

        if not cutscene_lock:
            new_proj = p2.try_ability_action(held=p2_in.ability_held, just_pressed=p2_in.ability_pressed)
            if new_proj is not None:
                setattr(new_proj, "owner_player", p2)
                self.projectiles.append(new_proj)
                if new_proj.kind == "bolt":
                    self._emit_kira_bolt_vfx(p2, new_proj)
                elif new_proj.kind in ("fireball", "freezeball", "energyball", "timeball"):
                    self._emit_phil_spell_vfx(p2, new_proj)

            if p2_in.melee_pressed:
                if isinstance(p2.ability, ArtShieldAbility) and p2.ability.blaster_mode and not p2.is_weapon_disarmed:
                    if p2.ability.blaster_ammo > 0:
                        bproj = p2.try_art_blaster()
                        if bproj is not None:
                            setattr(bproj, "owner_player", p2)
                            self.projectiles.append(bproj)
                            self.particles.emit_ring(bproj.x + 6, bproj.y + 7, PALETTE["fire_orange"], max_radius=18.0, duration=0.20)
                    else:
                        p2.ability.blaster_mode = False
                        st2 = p2.try_melee(down_held=p2_in.crouch_held)
                        if st2 is not None:
                            self._emit_melee_vfx(st2, attacker=p2)
                            self._resolve_melee_strike(st2, attacker=p2)
                else:
                    st2 = p2.try_melee(down_held=p2_in.crouch_held)
                    if st2 is not None:
                        self._emit_melee_vfx(st2, attacker=p2)
                        self._resolve_melee_strike(st2, attacker=p2)

        if p2.is_shield_active:
            self._p2_shield_spark_timer += dt
            if self._p2_shield_spark_timer >= 0.10:
                self._p2_shield_spark_timer = 0.0
                self.particles.emit_ember(p2.box.centerx + p2.facing * 17, p2.box.centery + random.uniform(-16, 12), PALETTE["shield_art"])

        was_g = p2.on_ground
        mx = 0 if cutscene_lock else p2_in.move_x
        my = 0 if cutscene_lock else p2_in.move_y
        jmp = False if cutscene_lock else p2_in.jump_pressed
        spr = False if cutscene_lock else p2_in.sprint_held
        crc = False if cutscene_lock else p2_in.crouch_held
        p2.update_player(dt, mx, jmp, eff_solids, eff_platforms, eff_world_w, sprint_held=spr, crouch_held=crc, move_y=my, vines=eff_vines)
        self._flush_sfx(p2.pending_sfx)

        # Keep P2 safely on Castle courtyard & behind Bridge Toll Gate just like P1!
        if isinstance(self.director, CastleDirector) and not self.director.has_jetpack and self.level.cliff_x is not None and p2.x < self.level.cliff_x + 2.0:
            p2.x = self.level.cliff_x + 2.0
        if isinstance(self.director, BridgeDirector) and not self.director.gate_open and self.level.bridge_gate_box is not None and p2.x + p2.w > self.level.bridge_gate_box.left:
            p2.x = self.level.bridge_gate_box.left - p2.w

        # Auto-teleport leash so P2 never gets stranded during portals, zone transitions, or camera scrolls!
        if self.player.alive and (abs(p2.x - self.player.x) > 390.0 or abs(p2.y - self.player.y) > 210.0):
            p2.x = max(18.0, min(eff_world_w - p2.w - 18.0, self.player.x - self.player.facing * 20.0))
            p2.y = self.player.y
            p2.vx = 0.0
            p2.vy = 0.0
            self.particles.emit_ring(p2.box.centerx, p2.box.centery, (96, 248, 255), max_radius=20.0, duration=0.22, width=2)

        if p2.just_double_jumped:
            self.coop.p2_dj_pad_pos = (p2.box.centerx, p2.box.bottom + 1.0)
            self.coop.p2_dj_pad_timer = 0.34
            self.particles.emit_burst(p2.box.centerx, p2.box.bottom - 1, (255, 216, 98), count=10, speed=76.0, gravity=160.0, size=2, life=0.28)
        if was_g and not p2.on_ground and p2.vy < 0:
            self.particles.emit_dust(p2.box.centerx, p2.box.bottom - 1, count=6, spread=38.0)
        elif not was_g and p2.on_ground:
            self.particles.emit_dust(p2.box.centerx, p2.box.bottom - 1, count=7, spread=44.0)
        elif p2.on_ground and abs(p2.vx) > 20.0:
            self._p2_run_dust_timer += dt
            if self._p2_run_dust_timer >= 0.16:
                self._p2_run_dust_timer = 0.0
                self.particles.emit_dust(p2.box.centerx - p2.facing * 4, p2.box.bottom - 1, count=2, spread=16.0)
        if p2.is_flying and random.random() < 0.45:
            self.particles.emit_ember(p2.box.centerx + random.uniform(-10, 10), p2.box.bottom, (82, 242, 198))

    def _update_mothership_flight(self, dt: float) -> None:
        """Level 20 Mothership Aerial Flight: W/S/A/D or P2 steer Vic's repaired exoskeleton through an escalating,
        inevitable missile barrage from Mourgarth's giant Mothership until crash-landing inside the warehouse!"""
        assert isinstance(self.director, MothershipDirector)
        inp = self.engine.input
        if self.player2 is not None:
            p1i, p2i = inp.get_p1_input(), inp.get_p2_input()
            fmx = p1i.move_x if p1i.move_x != 0 else p2i.move_x
            fmy = p1i.move_y if p1i.move_y != 0 else p2i.move_y
        else:
            fmx, fmy = inp.move_x, inp.move_y
        ev = self.director.update_flight(dt, fmx, fmy)
        self._flush_sfx(self.player.pending_sfx)
        self._apply_wave_event(ev)

        if self.director.stage == "crashing":
            self.camera.add_shake(6.2, 0.22)
            self.particles.emit_burst(self.director.fly_x, self.director.fly_y, (255, 138, 42), count=5, speed=105.0, gravity=90.0, size=2, life=0.32)
            self.particles.emit_burst(self.director.fly_x, self.director.fly_y, (124, 132, 148), count=3, speed=60.0, gravity=-20.0, size=2, life=0.45)
        elif self.director.zone == "mothership":
            # Just switched into the Mothership Warehouse -> snap camera cleanly!
            self.camera.snap_to(self.player.x, self.player.y)
            self.camera.add_shake(5.5, 0.30)
            self.particles.clear()
        self.particles.update(dt)
        self.hud.update(dt)
        self.camera.update(dt, self.player.box.centerx, self.player.box.centery)

    def _update_jetpack_chase(self, dt: float) -> None:
        """High-adrenaline side-scrolling Jetpack Chase: smooth vertical flight (W/S), afterimages,
        boss smashing through stone pillars, near-miss sparks, thunderstorm flashes, and rapid 10 HP fire!"""
        assert isinstance(self.director, CastleDirector)
        inp = self.engine.input
        self.camera.x = 0.0
        self.camera.y = 0.0
        if self.camera.shake_timer > 0.0:
            self.camera.shake_timer = max(0.0, self.camera.shake_timer - dt)
            if self.camera.shake_timer == 0.0:
                self.camera.shake_intensity = 0.0

        # Distant alpine thunderstorm lightning flashes
        if self._lightning_flash > 0.0:
            self._lightning_flash = max(0.0, self._lightning_flash - dt * 4.5)
        self._lightning_cd -= dt
        if self._lightning_cd <= 0.0:
            self._lightning_flash = 1.0
            self._lightning_cd = random.uniform(2.6, 5.2)

        # Smooth, aerodynamic vertical jetpack flight physics with W/S (flying RIGHT-TO-LEFT, facing=-1!)
        # Feels like true rocket-pack flight (like Kira on Creep & Lena/Masha), NEVER running in midair!
        self._chase_hover_t += dt * 5.2
        p1_in = inp.get_p1_input() if self.player2 is not None else inp
        p2_in = inp.get_p2_input() if self.player2 is not None else None
        if self.player.alive:
            target_vy = p1_in.move_y * 204.0
            self._chase_vy += (target_vy - self._chase_vy) * min(1.0, dt * 7.8)
            self.player.y = max(16.0, min(VIRTUAL_HEIGHT - 44.0, self.player.y + self._chase_vy * dt))
            self.player.facing = -1
            # True airborne posture: tucked flight pose ("jump") on climb/level flight, dive ("fall") on steep dive — NEVER "sprint"!
            self.player.anim_state = "fall" if self._chase_vy > 75.0 else "jump"
            target_tilt = 15.0 + max(-22.0, min(20.0, self._chase_vy * 0.11))
            self._chase_tilt += (target_tilt - self._chase_tilt) * min(1.0, dt * 9.0)
        if self.player2 is not None and self.player2.alive and p2_in is not None:
            tvy2 = p2_in.move_y * 204.0
            self._p2_chase_vy += (tvy2 - self._p2_chase_vy) * min(1.0, dt * 7.8)
            # Pin P2 cleanly on the 480px chase screen even if P1 died back on the Castle courtyard!
            self.player2.x = 246.0 if self.player.alive else 224.0
            self.player2.y = max(16.0, min(VIRTUAL_HEIGHT - 44.0, self.player2.y + self._p2_chase_vy * dt))
            self.player2.facing = -1
            self.player2.anim_state = "fall" if self._p2_chase_vy > 75.0 else "jump"
            target_tilt2 = 15.0 + max(-22.0, min(20.0, self._p2_chase_vy * 0.11))
            self._p2_chase_tilt += (target_tilt2 - self._p2_chase_tilt) * min(1.0, dt * 9.0)
            for _ in range(2):
                fc2 = random.choice(((255, 134, 38), (255, 224, 108), (88, 228, 255)))
                self.particles.particles.append(
                    Particle(
                        x=self.player2.x + self.player2.w + 4.0 + random.uniform(-2, 2),
                        y=self.player2.y + 22.0 + random.uniform(-2, 3),
                        vx=random.uniform(130.0, 210.0),
                        vy=random.uniform(18.0, 62.0) - self._p2_chase_vy * 0.15,
                        color=fc2,
                        size=random.choice((1, 2)),
                        life=random.uniform(0.16, 0.28),
                        max_life=0.28,
                        gravity=20.0,
                    )
                )
            if self._p2_chase_recoil > 0.0:
                self._p2_chase_recoil = max(0.0, self._p2_chase_recoil - dt * 28.0)
            if self._p2_jet_cd > 0.0:
                self._p2_jet_cd = max(0.0, self._p2_jet_cd - dt)
            if self._p2_jet_cd <= 0.0 and self.director.stage == "jetpack_chase":
                self._p2_jet_cd = 0.95
                self._p2_chase_recoil = 3.5
                self.engine.audio.play("jetpack_shoot", 0.65)
                self.projectiles.append(
                    Projectile(
                        kind="jet_bolt",
                        x=self.player2.x + self.player2.w + 4.0,
                        y=self.player2.y + 11.0,
                        vx=340.0,
                        damage=10,
                        owner_id=self.hero2_id or self.hero_id,
                        w=14.0,
                        h=7.0,
                        max_range=420.0,
                    )
                )

        if self._chase_recoil > 0.0:
            self._chase_recoil = max(0.0, self._chase_recoil - dt * 28.0)

            # Continuous blazing jetpack thruster plume trailing RIGHTWARD behind the leftward-flying hero (only if P1 is alive!)
        if self.player.alive:
            flame_count = 3 if p1_in.move_y < 0 else 2
            for _ in range(flame_count):
                fc = random.choice(((255, 134, 38), (255, 224, 108), (88, 228, 255), (255, 88, 36)))
                self.particles.particles.append(
                    Particle(
                        x=self.player.x + self.player.w + 4.0 + random.uniform(-2, 2),
                        y=self.player.y + 22.0 + random.uniform(-2, 3),
                        vx=random.uniform(130.0, 215.0),
                        vy=random.uniform(18.0, 62.0) - self._chase_vy * 0.15,
                        color=fc,
                        size=random.choice((1, 2)),
                        life=random.uniform(0.16, 0.30),
                        max_life=0.30,
                        gravity=20.0,
                    )
                )
            # Sleek hero afterimages during sharp climbing / diving maneuvers!
            self._chase_ghost_timer += dt
            if abs(self._chase_vy) > 95.0 and self._chase_ghost_timer >= 0.075:
                self._chase_ghost_timer = 0.0
                self._spawn_player_afterimage(self._actor_accent(self.player))

        # Automatic Jetpack Energy Cannon firing backward (RIGHTWARD) at Hecatoncheir (10 HP per hit, NO manual firing!)
        if self._jetpack_shoot_cd > 0.0:
            self._jetpack_shoot_cd = max(0.0, self._jetpack_shoot_cd - dt)
        if self._jetpack_shoot_cd <= 0.0 and self.director.stage == "jetpack_chase" and self.player.alive:
            self._jetpack_shoot_cd = 0.95
            self._chase_recoil = 3.5
            self.engine.audio.play("jetpack_shoot", 0.72)
            self.projectiles.append(
                Projectile(
                    kind="jet_bolt",
                    x=self.player.x + self.player.w + 4.0,
                    y=self.player.y + 11.0,
                    vx=340.0,
                    damage=10,
                    owner_id=self.hero_id,
                    w=14.0,
                    h=7.0,
                    max_range=420.0,
                )
            )
            self.particles.emit_ring(self.player.x + self.player.w + 8, self.player.y + 14, (112, 242, 255), max_radius=11.0, duration=0.14, width=1)
            self.particles.emit_burst(self.player.x + self.player.w + 6, self.player.y + 14, (146, 248, 255), count=7, speed=75.0, gravity=0.0, size=1, life=0.14)

        # Update jetpack bolts hitting Hecatoncheir!
        boss = self.director.boss
        if boss is not None and boss.alive:
            # Blazing boss thruster & rage electricity particles!
            if random.random() < (0.95 if boss.is_enraged else 0.65):
                bcol = (255, 76, 36) if boss.is_enraged else (255, 152, 46)
                self.particles.emit_ember(boss.x + random.uniform(22, 66), boss.y + boss.h - 4, bcol)
                if boss.is_enraged and random.random() < 0.45:
                    self.particles.emit_ember(boss.x + random.uniform(8, boss.w - 8), boss.y + random.uniform(8, boss.h - 14), (62, 246, 206))

        for proj in self.projectiles:
            proj.update(dt)
            if proj.kind == "jet_bolt":
                self.particles.emit_burst(proj.x, proj.y + 3, (96, 236, 255), count=2, speed=24.0, gravity=0.0, size=1, life=0.14)
                if boss is not None and boss.alive and proj.box.intersects(boss.box):
                    defeated = boss.take_jetpack_hit(proj.damage)
                    self._flush_sfx(boss.pending_sfx)
                    self.camera.add_shake(3.0, 0.13)
                    self.particles.emit_ring(proj.x + 12, proj.y + 3, (96, 238, 255), max_radius=22.0, duration=0.22, width=2)
                    self.particles.emit_burst(proj.x + 12, proj.y + 3, (255, 194, 88), count=16, speed=125.0)
                    self.particles.emit_text(boss.x + boss.w * 0.45, boss.y + 12, f"-{proj.damage}", (255, 232, 128), big=True)
                    if defeated:
                        if self.wave_arena or self.engine.progression.should_drop_campaign_coins():
                            self.engine.progression.add_coins(1)
                            self.engine.audio.play("coin", 0.5)
                        self.camera.add_shake(7.5, 0.60)
                        self.particles.emit_ring(boss.box.centerx, boss.box.centery, (255, 178, 62), max_radius=68.0, duration=0.55, width=3)
                        self.particles.emit_burst(boss.box.centerx, boss.box.centery, (255, 128, 38), count=44, speed=165.0)
                    proj.alive = False
        self.projectiles = [p for p in self.projectiles if p.alive]

        # Update Director (escalating speed, moving & static obstacles, boss vertical flight!)
        ev = self.director.update(dt=dt)
        self._sync_coop_enemies(float(self.level.width))
        self._flush_sfx(self.player.pending_sfx)
        if boss is not None:
            self._flush_sfx(boss.pending_sfx)
            # Lively Hecatoncheir roaring booster exhaust & crackling surge sparks during pursuit!
            if boss.alive and self.director.stage == "jetpack_chase":
                jet_cnt = 4 if (boss.surge_timer > 0.0 or boss.is_enraged) else 2
                for _ in range(jet_cnt):
                    jc = random.choice(((62, 244, 224), (255, 118, 42), (255, 222, 86)) if boss.is_enraged else ((62, 236, 214), (92, 186, 255), (255, 152, 58)))
                    self.particles.particles.append(
                        Particle(
                            x=boss.x + boss.w - 6.0 + random.uniform(-4, 6),
                            y=boss.box.centery + random.uniform(-22, 22),
                            vx=random.uniform(135.0, 230.0),
                            vy=random.uniform(-38.0, 38.0) - boss.vy * 0.12,
                            color=jc,
                            size=random.choice((2, 3)),
                            life=random.uniform(0.18, 0.34),
                            max_life=0.34,
                            gravity=10.0,
                        )
                    )
                if boss.surge_timer > 0.78:
                    self.camera.add_shake(2.8, 0.14)
                    self.particles.emit_ring(boss.box.centerx, boss.box.centery, (255, 112, 54), max_radius=54.0, duration=0.30, width=2)
        self._apply_wave_event(ev)

        if self.director.stage == "boss_dying" and boss is not None:
            self._boss_explode_timer += dt
            if self._boss_explode_timer >= 0.12:
                self._boss_explode_timer = 0.0
                ex = boss.x + random.uniform(10, boss.w - 10)
                ey = boss.y + random.uniform(10, boss.h - 10)
                self.particles.emit_ring(ex, ey, (255, 186, 62), max_radius=34.0, duration=0.28, width=2)
                self.particles.emit_burst(ex, ey, (62, 236, 206), count=16, speed=130.0)
                self.camera.add_shake(4.5, 0.14)

        # Check obstacle interactions:
        # 1. Hecatoncheir SMASHES straight through obstacles in a shower of stone rubble & cyan sparks!
        # 2. Player near-miss emits adrenaline sparks ("БЛИЗКО!"), direct hit kills player!
        if self.director.stage == "jetpack_chase":
            pbox = Box(self.player.x + 2, self.player.y + 4, self.player.w - 4, 22.0)
            near_box = Box(self.player.x - 6, self.player.y - 6, self.player.w + 12, 38.0)
            for ob in self.director.obstacles:
                if boss is not None and boss.alive and not ob.smashed_by_boss and ob.box.intersects(boss.box):
                    ob.smashed_by_boss = True
                    sx, sy = ob.x + ob.w * 0.5, max(24.0, min(VIRTUAL_HEIGHT - 24.0, boss.box.centery))
                    self.camera.add_shake(2.6, 0.11)
                    self.particles.emit_ring(sx, sy, (62, 246, 206), max_radius=26.0, duration=0.24, width=2)
                    self.particles.emit_burst(sx, sy, (112, 116, 138), count=18, speed=145.0, gravity=120.0, size=2, life=0.45)
                    self.particles.emit_burst(sx, sy, (255, 164, 54), count=10, speed=120.0, gravity=40.0, size=2, life=0.32)
                    continue

                for lp in self._living_players():
                    lpbox = Box(lp.x + 2, lp.y + 4, lp.w - 4, 22.0)
                    lnear = Box(lp.x - 6, lp.y - 6, lp.w + 12, 38.0)
                    if lpbox.intersects(ob.box):
                        lp.hp = 0
                        lp.alive = False
                        if lp is self.player:
                            self._p1_pit_death = True
                        else:
                            self._p2_pit_death = True
                        self.camera.add_shake(6.0, 0.32)
                        self.particles.emit_ring(lp.box.centerx, lp.box.centery, (255, 118, 52), max_radius=38.0, duration=0.35, width=3)
                        self.particles.emit_burst(lp.box.centerx, lp.box.centery, (255, 192, 74), count=32, speed=150.0)
                        self.particles.emit_text(lp.box.centerx, lp.y - 12, "СТОЛКНОВЕНИЕ!", PALETTE["danger"], big=True)
                        if not self._any_player_alive():
                            self._defeat_cause = "pit"
                            self._on_player_death()
                            break
                    elif not ob.near_miss_done and ob.x > lp.x + lp.w - 6 and lnear.intersects(ob.box):
                        ob.near_miss_done = True
                        self.camera.add_shake(1.4, 0.07)
                        self.particles.emit_burst(lp.box.centerx, lp.box.centery, (255, 232, 134), count=8, speed=80.0, gravity=0.0, size=1, life=0.24)
                        self.particles.emit_text(lp.box.centerx, lp.y - 10, "БЛИЗКО!", (148, 246, 255))

        self._sync_anims(dt)

    def _emit_melee_vfx(self, strike, attacker: Optional[Player] = None) -> None:
        """Pure-visual 3-phase alternating strike choreography (down -> up -> wide spin finisher) + hero signatures!"""
        actor = attacker if attacker is not None else self.player
        is_p2 = actor is self.player2
        if is_p2:
            phase = self.coop.p2_swing_phase
            self.coop.p2_swing_phase = (self.coop.p2_swing_phase + 1) % 3
            self.coop.p2_swing_reset = 0.85
        else:
            phase = self._swing_phase
            self._swing_phase = (self._swing_phase + 1) % 3
            self._swing_reset_timer = 0.85
        is_third = phase == 2
        style = "spin" if is_third else ("up" if phase == 1 else "down")
        if actor.hero_id in ("masha", "lena") and not is_third:
            style = "sonic"

        f = actor.facing
        if is_p2:
            self.coop.p2_lunge_vis = f * (4.4 if is_third else 2.8)
        else:
            self._player_lunge_vis = f * (4.4 if is_third else 2.8)
        sx = actor.box.centerx + f * (11 if is_third else 9)
        sy = strike.box.centery + (-2 if style == "up" else (1 if style == "down" else 0))

        actor_skin = self._actor_skin(actor)
        if strike.is_heavy_sword:
            if actor.hero_id == "art" and actor_skin == "art_blue":
                col, core = (72, 152, 244), (194, 236, 255)
                spark_c, ghost_c = (86, 174, 255), (72, 152, 244)
            elif actor.hero_id == "art" and actor_skin == "art_corrupted":
                col, core = (58, 224, 246), (214, 255, 255)
                spark_c, ghost_c = (68, 244, 255), (42, 188, 224)
            elif actor.hero_id == "art" and actor_skin == "art_alpine":
                col, core = (186, 228, 252), (255, 248, 224)
                spark_c, ghost_c = (212, 240, 255), (176, 218, 248)
            elif actor.hero_id == "art" and actor_skin == "art_legendary":
                col, core = (252, 206, 74), (255, 250, 208)
                spark_c, ghost_c = (255, 222, 102), (248, 198, 68)
            else:
                col, core = (242, 72, 46), (255, 226, 152)
                spark_c, ghost_c = (255, 134, 62), (240, 82, 54)
            rad = 24.0 if is_third else 21.0
            self.particles.emit_slash(sx, sy, f, col, core, radius=rad, heavy=True, style=style, combo_tier=phase)
            self.particles.emit_hit_sparks(sx + f * 6, sy, f, spark_c, core, count=6 if is_third else 3, speed=135.0, spread_rad=0.68)
            if not is_p2:
                self._spawn_player_afterimage(ghost_c)
        elif actor.hero_id == "kira":
            if actor_skin == "kira_yellow":
                col, core = (248, 212, 62), (255, 248, 186)
            elif actor_skin == "kira_corrupted":
                col, core = (64, 238, 252), (218, 255, 255)
            elif actor_skin == "kira_alpine":
                col, core = (166, 224, 255), (242, 250, 255)
            elif actor_skin == "kira_legendary":
                col, core = (78, 244, 166), (232, 255, 242)
            else:
                col, core = PALETTE["kira_purple"], (246, 214, 255)
            rad = 20.0 if is_third else 16.5
            self.particles.emit_slash(sx, sy, f, col, core, radius=rad, style=style, combo_tier=phase)
            if is_third:
                self.particles.emit_slash(sx + f * 2, sy - 2, f, (142, 236, 255), core, radius=16.0, style="up", combo_tier=phase)
                if not is_p2:
                    self._spawn_player_afterimage(col)
        elif actor.hero_id == "phil":
            if actor_skin == "phil_red":
                col, core = (242, 58, 66), (255, 214, 206)
            elif actor_skin == "phil_corrupted":
                col, core = (186, 78, 248), (92, 250, 148)
            elif actor_skin == "phil_legendary":
                col, core = (255, 224, 96), (242, 248, 255)
            elif "time" in actor.sprite_prefix:
                col, core = (252, 214, 78), (255, 250, 210)
            elif "energy" in actor.sprite_prefix:
                col, core = (92, 238, 255), (255, 238, 122)
            elif "ice" in actor.sprite_prefix:
                col, core = PALETTE["ice_blue"], (236, 252, 255)
            else:
                col, core = PALETTE["fire_orange"], (255, 244, 206)
            rad = 21.0 if is_third else 18.0
            self.particles.emit_slash(sx, sy, f, col, core, radius=rad, style=style, combo_tier=phase)
            self.particles.emit_hit_sparks(sx + f * 5, sy, f, col, core, count=5 if is_third else 3, speed=120.0, spread_rad=0.75)
            if is_third and not is_p2:
                self._spawn_player_afterimage(col)
        elif actor.hero_id == "vic":
            if actor_skin == "vic_burgundy":
                col, core = (224, 52, 64), (255, 206, 198)
            elif actor_skin == "vic_corrupted":
                col, core = (248, 56, 72), (255, 212, 218)
            elif actor_skin == "vic_alpine":
                col, core = (146, 224, 248), (242, 252, 255)
                self.particles.emit_gears(sx + f * 5, sy, f, ground_y=float(actor.box.bottom), count=4)
            elif actor_skin == "vic_legendary":
                col, core = (238, 178, 72), (244, 252, 246)
            else:
                col, core = PALETTE["vic_green"], (236, 255, 168)
            rad = 20.0 if is_third else 16.5
            self.particles.emit_slash(sx, sy, f, col, core, radius=rad, style=style, combo_tier=phase)
            self.particles.emit_hit_sparks(sx + f * 6, sy, f, col, core, count=5 if is_third else 2, speed=145.0, spread_rad=0.55)
            if is_third and not is_p2:
                self._spawn_player_afterimage(col)
        elif actor.hero_id in ("masha", "lena"):
            if actor_skin in ("masha_swamp", "lena_swamp"):
                # Swamp Masha & Swamp Lena: clear mossy-swamp flash on strike!
                col, core = (118, 152, 62), (196, 224, 128)
                rad = 21.0 if is_third else 17.5
                self.particles.emit_slash(sx, sy, f, col, core, radius=rad, style=style, combo_tier=phase)
                self.particles.emit_ring(sx + f * 8, sy, (118, 156, 62), max_radius=16.0, duration=0.20, width=2)
                self.particles.emit_burst(sx + f * 7, sy, (134, 174, 76), count=8, speed=58.0, gravity=0.0, size=2, life=0.22)
            elif actor_skin in ("masha_alpine", "lena_alpine"):
                # Alpine Masha & Alpine Lena: tiny musical notes bursting out on strike!
                col, core = (146, 228, 255), (236, 250, 255)
                rad = 21.0 if is_third else 17.5
                self.particles.emit_slash(sx, sy, f, col, core, radius=rad, style=style, combo_tier=phase)
                self.particles.emit_ring(sx + f * 8, sy, col, max_radius=18.0 if is_third else 13.0, duration=0.20, width=2 if is_third else 1)
                self.particles.emit_music_notes(sx + f * 6, sy - 2, f, count=5)
            elif actor_skin == "lena_salamander":
                # Salamander Lena: lizard tails, lizard paws, jagged green lightning & green motion blur!
                col, core = (62, 246, 108), (206, 255, 222)
                rad = 23.0 if is_third else 19.0
                self.particles.emit_slash(sx, sy, f, col, core, radius=rad, style=style, combo_tier=phase)
                self.particles.emit_salamander_strike(sx + f * 5, sy, f, ground_y=float(actor.box.bottom))
                # Motion-blur afterimage ghosts around Salamander on strike!
                self._spawn_actor_afterimage(actor, (54, 242, 102), alpha=96, duration=0.16)
                anim_s = self.player_anim if actor is self.player else self.player2_anim
                if anim_s is not None:
                    fr_s = anim_s.current_frame(facing=actor.facing)
                    if fr_s is not None:
                        blur_g = fr_s.copy()
                        blur_g.fill((42, 224, 96, 0), special_flags=pygame.BLEND_RGBA_ADD)
                        blur_g.set_alpha(72)
                        bx_s = actor.box.centerx - blur_g.get_width() // 2 - f * 5
                        by_s = actor.box.bottom - blur_g.get_height() + 4
                        self.particles.emit_afterimage(bx_s, by_s, blur_g, duration=0.14)
            else:
                col, core = (62, 232, 182), (220, 255, 242)
                rad = 21.0 if is_third else 17.5
                self.particles.emit_slash(sx, sy, f, col, core, radius=rad, style=style, combo_tier=phase)
                self.particles.emit_ring(sx + f * 8, sy, col, max_radius=18.0 if is_third else 13.0, duration=0.20, width=2 if is_third else 1)
            if is_third and not is_p2:
                self._spawn_player_afterimage(col)
        else:
            if actor.hero_id == "art" and actor_skin == "art_blue":
                col, core = (72, 152, 244), (194, 236, 255)
            elif actor.hero_id == "art" and actor_skin == "art_corrupted":
                col, core = (58, 224, 246), (214, 255, 255)
            elif actor.hero_id == "art" and actor_skin == "art_legendary":
                col, core = (252, 206, 74), (255, 250, 208)
            else:
                col, core = (246, 132, 58), (255, 232, 164)
            self.particles.emit_slash(sx, sy, f, col, core, radius=19.0 if is_third else 15.5, style=style, combo_tier=phase)
            if is_third and not is_p2:
                self._spawn_player_afterimage(col)
        # Corrupted Art pure-visual sword swing glitch-pixel trail (Mourgarth style)
        if actor.hero_id == "art" and actor_skin == "art_corrupted":
            glitch_cols = ((72, 248, 255), (26, 30, 48), (186, 252, 255), (42, 164, 224))
            trail_n = 11 if is_third else 7
            for gi in range(trail_n):
                ang = (-0.95 + 1.9 * (gi / max(1, trail_n - 1))) * (1.0 if style != "up" else -1.0)
                dist = random.uniform(8.0, 22.0 if strike.is_heavy_sword else 16.0)
                px = sx + math.cos(ang) * dist * f + random.uniform(-2.0, 2.0)
                py = sy + math.sin(ang) * dist + random.uniform(-2.0, 2.0)
                self.particles.particles.append(
                    Particle(
                        x=px,
                        y=py,
                        vx=f * random.uniform(12.0, 44.0) + random.uniform(-16.0, 16.0),
                        vy=random.uniform(-22.0, 22.0),
                        color=random.choice(glitch_cols),
                        size=2 if gi % 3 == 0 else 1,
                        life=random.uniform(0.16, 0.30),
                        max_life=0.30,
                        gravity=0.0,
                    )
                )

    def _emit_projectile_impact(self, proj: Projectile) -> None:
        cx, cy = proj.box.centerx, proj.box.centery
        psk = getattr(proj, "skin_id", "default")
        if psk == "phil_red":
            self.camera.add_shake(3.4, 0.16)
            self.particles.emit_ring(cx, cy, (242, 56, 64), max_radius=30.0, duration=0.28, width=3)
            self.particles.emit_burst(cx, cy, (236, 48, 56), count=22, speed=120.0, gravity=80.0, size=2)
            self.particles.emit_burst(cx, cy, (255, 198, 190), count=10, speed=78.0, gravity=-20.0, size=2)
            return
        if psk == "vic_burgundy":
            self.camera.add_shake(3.4, 0.16)
            self.particles.emit_ring(cx, cy, (255, 58, 72), max_radius=32.0, duration=0.28, width=3)
            self.particles.emit_burst(cx, cy, (242, 52, 66), count=22, speed=125.0, gravity=80.0, size=2)
            return
        if psk == "phil_corrupted":
            self.camera.add_shake(3.4, 0.16)
            self.particles.emit_ring(cx, cy, (192, 82, 255), max_radius=28.0, duration=0.26, width=2)
            self.particles.emit_burst(cx, cy, (72, 248, 124), count=14, speed=110.0, gravity=40.0, size=2)
            self.particles.emit_burst(cx, cy, (198, 86, 255), count=12, speed=105.0, gravity=40.0, size=2)
            return
        if proj.kind == "fireball":
            self.camera.add_shake(3.4, 0.16)
            self.particles.emit_ring(cx, cy, PALETTE["fire_orange"], max_radius=28.0, duration=0.28, width=3)
            self.particles.emit_burst(cx, cy, (255, 142, 44), count=20, speed=115.0, gravity=90.0)
            self.particles.emit_burst(cx, cy, (255, 230, 126), count=9, speed=70.0, gravity=-20.0)
        elif proj.kind == "freezeball":
            self.camera.add_shake(3.0, 0.16)
            self.particles.emit_ring(cx, cy, PALETTE["ice_blue"], max_radius=30.0, duration=0.30, width=3)
            self.particles.emit_burst(cx, cy, PALETTE["ice_blue"], count=20, speed=110.0, gravity=65.0)
            self.particles.emit_burst(cx, cy, (232, 252, 255), count=9, speed=75.0, gravity=20.0)
        elif proj.kind == "energyball":
            self.camera.add_shake(3.6, 0.18)
            self.particles.emit_ring(cx, cy, (92, 238, 255), max_radius=32.0, duration=0.28, width=3)
            self.particles.emit_ring(cx, cy, (255, 234, 112), max_radius=20.0, duration=0.22, width=2)
            self.particles.emit_burst(cx, cy, (92, 238, 255), count=18, speed=125.0, gravity=30.0)
            self.particles.emit_burst(cx, cy, (255, 240, 128), count=12, speed=95.0, gravity=-15.0)
        else:
            self.particles.emit_ring(cx, cy, PALETTE["kira_purple"], max_radius=12.0, duration=0.16, width=1)
            self.particles.emit_burst(cx, cy, (216, 146, 255), count=9, speed=80.0, gravity=80.0, size=1)

    def _stick_missed_bolt(self, proj: Projectile) -> None:
        """Embeds a missed Kira bolt into the floor/platform DIRECTLY below it.
        v0.9.3: If the bolt falls over a chasm/abyss with no ground below, it is lost for good (no teleporting onto rocks)!"""
        bx = max(24.0, min(self.level.width - 24.0, proj.x))
        surfaces = [s for s in list(self.level.solids) + list(self.level.platforms) if s.top > 40 and s.w >= 40]
        if isinstance(self.director, RavineDirector):
            surfaces.extend(self.director.active_pillar_boxes())
        best_y: Optional[float] = None
        for surf_box in surfaces:
            if surf_box.left <= bx <= surf_box.right and surf_box.top >= proj.y - 12.0:
                if best_y is None or surf_box.top < best_y:
                    best_y = surf_box.top
        if best_y is None:
            # Dropped over a pit/chasm -> lost forever!
            return
        self.stuck_bolts.append(StuckBolt(x=bx, y=best_y, facing=proj.facing))
        if len(self.stuck_bolts) > 12:
            self.stuck_bolts.pop(0)

    def _resolve_melee_strike(self, strike, attacker: Optional[Player] = None) -> None:
        actor = attacker if attacker is not None else self.player
        # v0.13.2: Striking a grabbing Throne Room CrawlingCable breaks the hero free in 2 hits (cable stays immortal!)
        if isinstance(self.director, ThroneRoomDirector):
            for cable in self.director.cables:
                if cable.holding_player:
                    freed = cable.register_break_hit(self.director.player)
                    self.particles.emit_burst(self.director.player.box.centerx, self.director.player.box.bottom - 6, (112, 242, 236), count=12, speed=110.0)
                    if freed:
                        self.engine.audio.play("shield_break", 0.75)
                        self.particles.emit_ring(self.director.player.box.centerx, self.director.player.box.bottom - 6, (108, 252, 242), max_radius=24.0, duration=0.26, width=2)
                        self.particles.emit_text(self.director.player.box.centerx, self.director.player.y - 14, "ВЫРВАЛСЯ!", (108, 252, 242), big=True)
                    else:
                        self.engine.audio.play("shield_block", 0.75)
                        self.particles.emit_text(
                            self.director.player.box.centerx,
                            self.director.player.y - 12,
                            f"ПРОВОД {cable.break_hits}/{cable.BREAK_HITS_REQUIRED}",
                            (255, 224, 112),
                        )
                    break

        pogo_bounced = False
        combo3_announced = False
        for enemy in self.director.enemies:
            if not enemy.alive:
                continue
            hit_latched = isinstance(enemy, RoboRat) and enemy.is_latched
            hit_ok = (
                enemy.intersects_attack(strike.box)
                if isinstance(enemy, (KarkinosBoss, PiggyBankBoss, CarnivorousTreeEnemy, GlitchStalkerBoss, MourgarthBoss, MourgarthArmedBoss, TvMonsterBoss, HecatoncheirFistBoss))
                else strike.box.intersects(enemy.box)
            )
            if hit_latched or hit_ok:
                res = enemy.take_hit(
                    base_damage=strike.damage,
                    hit_box=strike.box,
                    attacker_can_crit_weak_spot=strike.can_crit_weak_spot,
                    attacker_x=strike.attacker_x,
                )
                self._on_enemy_hit_feedback(enemy, res, chilled=False, attacker=actor)
                if getattr(strike, "is_pogo_down", False) and not pogo_bounced:
                    pogo_bounced = True
                    actor.trigger_pogo_bounce()
                    self.particles.emit_ring(actor.box.centerx, actor.box.bottom, PALETTE["text_gold"], max_radius=18.0, duration=0.22, width=2)
                if getattr(strike, "combo_step", 1) == 3 and not combo3_announced:
                    combo3_announced = True
                    self.camera.add_shake(2.4, 0.12)
                    self.particles.emit_ring(enemy.box.centerx, enemy.box.centery, self._actor_accent(actor), max_radius=24.0, duration=0.24, width=2)
                    self.particles.emit_text(actor.box.centerx, actor.y - 16, "КОМБО ×3!", PALETTE["text_gold"], big=True)

    def _on_enemy_hit_feedback(self, enemy, res, chilled: bool, attacker: Optional[Player] = None) -> None:
        actor = attacker if attacker is not None else self.player
        self._flush_sfx(enemy.pending_sfx, world_x=enemy.box.centerx)
        # v0.18.0 Kira Stealth Hood: landing ANY melee or bolt hit reveals Kira to enemies for 5.0 seconds!
        if (res.hp_damage > 0 or res.shield_damage > 0 or res.killed) and actor.kira_stealth_unlocked and actor.kira_hood_on:
            was_invis = actor.is_invisible
            actor.trigger_stealth_reveal(5.0)
            if was_invis:
                self.particles.emit_ring(actor.box.centerx, actor.box.centery, (255, 118, 138), max_radius=24.0, duration=0.26, width=2)
                self.particles.emit_text(actor.box.centerx, actor.y - 16, "ЗАМЕЧЕНА (5с)!", (255, 136, 152), big=True)
        if isinstance(enemy, HecatoncheirFistBoss) and res.hit_zone == "armor":
            self.particles.emit_text(actor.box.centerx, actor.y - 14, "БЕЙ ПО КУЛАКАМ!", (255, 198, 84), big=True)
            return
        if isinstance(enemy, KarkinosBoss) and res.hit_zone == "claw":
            cx, cy = enemy.claw_x + enemy.claw_w * 0.5, enemy.claw_y + enemy.claw_h * 0.5
        else:
            cx, cy = enemy.box.centerx, enemy.box.centery
        hit_dir = 1.0 if cx >= actor.box.centerx else -1.0
        if res.blocked_by_shield:
            self.camera.add_shake(1.8, 0.09)
            self.camera.add_kick(hit_dir * 2.2, 0.0)
            self._enemy_recoil[id(enemy)] = hit_dir * 3.0
            sc = (246, 56, 72) if isinstance(enemy, MorgartRobotCrimson) else ((62, 232, 204) if isinstance(enemy, MorgartRobot) else (236, 166, 78))
            self.particles.emit_hit_sparks(cx - hit_dir * 6, cy, -hit_dir, sc, (255, 248, 214), count=9, speed=160.0)
            self.particles.emit_impact_star(cx - hit_dir * 6, cy, sc, radius=13.0, duration=0.13)
            self.particles.emit_ring(cx, cy, sc, max_radius=16.0, duration=0.18)
            self.particles.emit_burst(cx, cy, sc, count=10, speed=90.0)
            self.particles.emit_text(cx, enemy.y - 8, f"ЩИТ -{res.shield_damage}", sc)
        if res.shield_broke:
            self.camera.add_shake(4.0, 0.22)
            self.camera.add_kick(hit_dir * 5.2, -1.2)
            self._crit_flash = max(self._crit_flash, 0.55)
            self.particles.emit_impact_star(cx, cy, (255, 212, 86), radius=24.0, duration=0.20, finisher=True)
            self.particles.emit_ring(cx, cy, (255, 196, 88), max_radius=32.0, duration=0.30, width=3)
            bc = (246, 56, 72) if isinstance(enemy, MorgartRobotCrimson) else ((62, 232, 204) if isinstance(enemy, MorgartRobot) else (204, 108, 48))
            self.particles.emit_hit_sparks(cx, cy, hit_dir, bc, (255, 240, 152), count=14, speed=210.0, thickness=2)
            self.particles.emit_burst(cx, cy, bc, count=22, speed=130.0)
            self.particles.emit_text(cx, enemy.y - 18, "ЩИТ СЛОМАН!", PALETTE["text_gold"], big=True)
        if res.hp_damage > 0:
            actor_skin = self._actor_skin(actor)
            accent_c = self._actor_accent(actor)
            self.hud.register_combo_hit(accent_c)
            if self.player2 is not None:
                self.engine.input.rumble_player(1 if actor is self.player else 2, 0.28 if not res.was_weak_spot else 0.55, 0.45 if not res.was_weak_spot else 0.75, 75 if not res.was_weak_spot else 115)
            else:
                self.engine.input.rumble(0.28 if not res.was_weak_spot else 0.55, 0.45 if not res.was_weak_spot else 0.75, 75 if not res.was_weak_spot else 115)
            self.hitstop = 0.048 if res.was_weak_spot else 0.030
            self.camera.add_shake(3.8 if res.was_weak_spot else 2.2, 0.14)
            self.camera.add_kick(hit_dir * (4.6 if res.was_weak_spot else 2.8), -0.8)
            self._enemy_recoil[id(enemy)] = hit_dir * (6.8 if res.was_weak_spot else 4.6)
            if res.was_weak_spot:
                self._crit_flash = max(self._crit_flash, 0.48)
                col, lbl = PALETTE["vic_green"], f"{res.hp_damage}! СЛАБОЕ +5"
                self._spawn_player_afterimage(col)
                self.particles.emit_hit_sparks(cx, cy, hit_dir, col, (255, 255, 236), count=13, speed=205.0, thickness=2)
                self.particles.emit_impact_star(cx, cy, col, radius=21.0, duration=0.18)
                self.particles.emit_ring(cx, cy - 4, col, max_radius=26.0, duration=0.26, width=3)
                self.particles.emit_burst(cx, cy - 4, (255, 232, 134) if col == PALETTE["text_gold"] else (226, 255, 146), count=16, speed=115.0)
                self.particles.emit_text(cx, cy - 16, lbl, col, big=True)
            else:
                if actor.hero_id == "art" and actor_skin == "art_blue":
                    spark_col, spark_core, burst_col = (72, 152, 244), (196, 238, 255), (104, 186, 255)
                elif actor.hero_id == "art" and actor_skin == "art_corrupted":
                    spark_col, spark_core, burst_col = (66, 242, 255), (218, 255, 255), (52, 198, 232)
                elif actor.hero_id == "art" and actor_skin == "art_legendary":
                    spark_col, spark_core, burst_col = (255, 214, 82), (255, 252, 216), (255, 224, 118)
                else:
                    spark_col, spark_core, burst_col = self._actor_accent(actor), (255, 248, 224), (194, 168, 108)
                self.particles.emit_hit_sparks(cx, cy, hit_dir, spark_col, spark_core, count=8, speed=170.0)
                self.particles.emit_impact_star(cx, cy, spark_col, radius=13.0, duration=0.13)
                self.particles.emit_burst(cx, cy, burst_col, count=10, speed=95.0)
                self.particles.emit_text(cx, cy - 12, f"-{res.hp_damage}", PALETTE["text_light"])
            # Legendary Art: clear radiant golden paladin flash expanding on combo 3x or higher!
            if actor.hero_id == "art" and actor_skin == "art_legendary" and self.hud._combo_count >= 3:
                self.particles.emit_ring(actor.box.centerx, actor.box.centery, (255, 226, 118), max_radius=44.0, duration=0.38, width=3)
                self.particles.emit_ring(cx, cy, (255, 246, 192), max_radius=28.0, duration=0.28, width=2)
                self.particles.emit_impact_star(actor.box.centerx, actor.box.centery, (255, 224, 98), (255, 252, 226), radius=22.0, duration=0.22)
                self.particles.emit_burst(actor.box.centerx, actor.box.centery, (255, 232, 128), count=16, speed=96.0, gravity=-18.0, size=2, life=0.46)
        if res.melted_slow:
            self.particles.emit_burst(cx, cy, (224, 232, 240), count=14, speed=85.0, gravity=-25.0)
            self.particles.emit_text(cx, enemy.y - 20, "РАСТАЯЛ!", PALETTE["fire_orange"], big=True)
        elif chilled:
            self.particles.emit_text(cx, enemy.y - 20, "ЛЁД -50% (5с)", PALETTE["ice_blue"], big=True)
        if res.killed:
            # Dramatic pure-visual finisher impact (anime slash line + twin energy rings + sparks!)
            self.engine.input.rumble(0.65, 0.85, 145)
            self.hitstop = max(self.hitstop, 0.062)
            self.camera.add_shake(4.4, 0.20)
            self.camera.add_kick(hit_dir * 5.4, -1.6)
            self._crit_flash = max(self._crit_flash, 0.42)
            kcol = (
                (255, 68, 86)
                if isinstance(enemy, MorgartRobotCrimson)
                else ((76, 246, 232) if getattr(enemy, "is_robot", False) else (255, 218, 92))
            )
            self.particles.emit_impact_star(cx, cy, kcol, (255, 255, 248), radius=26.0, duration=0.24, finisher=True)
            self.particles.emit_hit_sparks(cx, cy, hit_dir, kcol, (255, 252, 232), count=16, speed=230.0, spread_rad=1.35, thickness=2)
            self.particles.emit_bouncing_sparks(cx, cy, kcol, enemy.box.bottom, count=9, speed=125.0)
            self.particles.emit_ring(cx, cy, kcol, max_radius=34.0, duration=0.30, width=2)
            self.particles.emit_ring(cx, cy, (255, 250, 224), max_radius=20.0, duration=0.22, width=1)
            # Alpine Art: clear frosty-white & pale-gold flash + drifting alpine sparkles on enemy defeat!
            if actor.hero_id == "art" and self._actor_skin(actor) == "art_alpine":
                self.particles.emit_ring(cx, cy, (224, 246, 255), max_radius=38.0, duration=0.42, width=2)
                self.particles.emit_ring(cx, cy, (255, 238, 186), max_radius=24.0, duration=0.32, width=2)
                self.particles.emit_burst(cx, cy, (234, 248, 255), count=16, speed=76.0, gravity=20.0, size=2, life=0.72)
                self.particles.emit_burst(cx, cy, (255, 234, 162), count=10, speed=58.0, gravity=-12.0, size=2, life=0.64)
            # Dramatic brief spotlight on boss finishers (max_hp >= 150)
            if getattr(enemy, "max_hp", 0) >= 150:
                self._spotlight_timer = 0.22
                self._spotlight_pos = (cx, cy)
            self.director.on_enemy_killed(enemy)
            # v0.19.0: Physical coins pop out of defeated enemies! (PiggyBankBoss drops 101-coin fountain; Chupacabra flees; illusion clones vanish!)
            if not isinstance(enemy, (PiggyBankBoss, ChupacabraThiefEnemy)) and not getattr(enemy, "is_illusion_clone", False):
                self._spawn_coins(cx, cy, 1)
            if isinstance(enemy, CyberBeeEnemy):
                self.camera.add_shake(2.2, 0.10)
                self.particles.emit_ring(cx, cy, (255, 238, 76), max_radius=20.0, duration=0.22, width=2)
                self.particles.emit_burst(cx, cy, (255, 232, 72), count=12, speed=125.0, gravity=70.0, size=2, life=0.28)
                self.particles.emit_burst(cx, cy, (148, 76, 212), count=8, speed=95.0, gravity=95.0, size=1, life=0.24)
            else:
                self.camera.add_shake(4.2, 0.20)
                if isinstance(enemy, MorgartRobotCrimson):
                    dkind = "robot_crimson"
                elif getattr(enemy, "is_robot", False) or isinstance(enemy, (TrashMonsterBoss, TvMonsterBoss)) or enemy.__class__.__name__ == "TrainingDummy":
                    dkind = "robot"
                elif isinstance(enemy, (ScorpionBoss, CentipedeEnemy)):
                    dkind = "crystal"
                elif isinstance(enemy, ShadowLizard):
                    dkind = "lizard"
                elif isinstance(enemy, (MourgarthBoss, MourgarthArmedBoss, FinalMourgarthBoss, PossessedCitizenEnemy)):
                    dkind = "magic"
                else:
                    dkind = "generic"
                self.particles.emit_enemy_death_debris(cx, cy, dkind)

    def _sync_anims(self, dt: float) -> None:
        prefix = self.player.sprite_prefix
        clips = self.hero_clip_sets.get(prefix, self.hero_clip_sets[self.hero_id])
        if self.player_anim.clips is not clips:
            self.player_anim.set_clips(clips)
        self.player_anim.play("death" if not self.player.alive else self.player.anim_state)
        self.player_anim.update(dt)

        if self.player2 is not None and self.player2_anim is not None and self.hero2_id is not None:
            p2_pref = self.player2.sprite_prefix
            p2_clips = self.hero_clip_sets.get(p2_pref, self.hero_clip_sets[self.hero2_id])
            if self.player2_anim.clips is not p2_clips:
                self.player2_anim.set_clips(p2_clips)
            self.player2_anim.play("death" if not self.player2.alive else self.player2.anim_state)
            self.player2_anim.update(dt)

        self.backvit_anim.play(self.backvit.anim_key)
        self.backvit_anim.update(dt)

        if isinstance(self.director, FarmDirector):
            self.farmer_anim.play("captured" if self.director.farmer_captured else "idle")
            self.farmer_anim.update(dt)

        if isinstance(self.director, ForestGladeDirector) and self.director.vell_captive_state in ("captured", "unmasked"):
            self.vell_captive_anim.play(self.director.vell_captive_state)
            self.vell_captive_anim.update(dt)

        if isinstance(self.director, CastleDirector) and self.director.boss is not None:
            self.boss_anim.play(self.director.boss.anim_key)
            self.boss_anim.update(dt)

        if isinstance(self.director, (UnknownLocationDirector, EdgeOfMapDirector)) and self.director.chupa.visible:
            self.chupa_anim.play(self.director.chupa.anim_key)
            self.chupa_anim.update(dt)
        elif isinstance(self.director, FilhdorDirector) and self.director.chupa_thief is not None and self.director.chupa_thief.visible:
            self.chupa_anim.play(self.director.chupa_thief.anim_key)
            self.chupa_anim.update(dt)

        for enemy in self.director.enemies:
            if isinstance(enemy, (KarkinosBoss, PiggyBankBoss, GlitchStalkerBoss, MourgarthBoss, MourgarthArmedBoss, TvMonsterBoss, ScorpionBoss, CentipedeEnemy, TrashMonsterBoss, ChupacabraThiefEnemy, HecatoncheirFistBoss, PossessedCitizenEnemy, FinalMourgarthBoss)):
                continue
            anim = self._get_enemy_anim(enemy)
            anim.play(enemy.anim_key)
            anim.update(dt)

    # ------------------------------------------------------------------
    # PASS 1: 16-BIT PIXEL ART WORLD (480x270)
    # ------------------------------------------------------------------

    def render(self, surface: pygame.Surface) -> None:
        self._camera_screen_rect = None
        if isinstance(self.director, CastleDirector) and self.director.chase_active:
            self._render_jetpack_chase(surface)
            self._render_camera_discovery_anim(surface)
            return
        if isinstance(self.director, FuelMineDirector) and self.director.ride_panorama_active:
            self._render_minecart_panorama(surface)
            return
        if isinstance(self.director, MothershipDirector) and self.director.is_flying_mode:
            self._render_mothership_flight(surface)
            return
        cx = self.camera.render_x
        cy = self.camera.render_y

        if self.level.theme == "sewers":
            self._blit_tiled_x(surface, self.sewer_bg, int(-cx * 0.35), 0)
        elif self.level.theme == "farm":
            self._render_farm_backdrop(surface, cx, cy)
        elif self.level.theme == "quarter":
            surface.blit(self.quarter_sky, (0, 0))
            self._blit_tiled_x(surface, self.quarter_towers, int(-cx * 0.32), 70)
        elif self.level.theme in ("forest", "ravine"):
            self._render_forest_backdrop(surface, cx, cy)
            if isinstance(self.director, RavineDirector):
                self._render_ravine_pillars(surface, cx, cy)
        elif self.level.theme == "void" and isinstance(self.director, UnknownLocationDirector):
            if not self.director.in_void:
                self._render_forest_backdrop(surface, cx, cy)
            else:
                self._render_void_backdrop(surface, cx, cy)
                self._render_void_platforms(surface, cx, cy)
        elif self.level.theme == "village":
            if isinstance(self.director, HiddenVillageDirector):
                self._render_village_backdrop(surface, cx, cy)
            else:
                self._render_forest_backdrop(surface, cx, cy)
        elif self.level.theme == "editor" and isinstance(self.director, LevelEditorDirector):
            self._render_editor_backdrop(surface, cx, cy)
        elif self.level.theme == "throne":
            self._render_throne_backdrop(surface, cx, cy)
        elif self.level.theme == "lair":
            if isinstance(self.director, MourgarthLairDirector):
                self._render_lair_backdrop(surface, cx, cy)
            else:
                self._render_throne_backdrop(surface, cx, cy)
        elif self.level.theme == "tower":
            self._render_tower_backdrop(surface, cx, cy)
        elif self.level.theme == "mine":
            if isinstance(self.director, FuelMineDirector):
                self._render_mine_backdrop(surface, cx, cy)
            else:
                self._blit_tiled_x(surface, self.mine_cave_bg, int(-cx * 0.25), 0)
        elif self.level.theme == "junk":
            if isinstance(self.director, EdgeOfMapDirector):
                self._render_junk_backdrop(surface, cx, cy)
            else:
                self._render_junk_night_backdrop(surface, cx, cy)
        elif self.level.theme == "junk_night":
            self._render_junk_night_backdrop(surface, cx, cy)
        elif self.level.theme == "petersburg":
            self._render_petersburg_backdrop(surface, cx, cy)
        elif self.level.theme == "mothership":
            self._render_mothership_backdrop(surface, cx, cy)
        elif self.level.theme == "ruins":
            self._render_ruins_backdrop(surface, cx, cy)
        elif self.level.theme == "showdown":
            self._render_showdown_backdrop(surface, cx, cy)
        elif self.level.theme == "final_spb":
            self._render_final_spb_backdrop(surface, cx, cy)
        elif self.level.theme in ("shop", "bridge"):
            surface.blit(self.shop_sky, (0, 0))
            self._blit_tiled_x(surface, self.mountains, int(-cx * 0.18), 58)
            self._blit_tiled_x(surface, self.pines, int(-cx * 0.42), 118)
            self._render_structures(surface, cx, cy)
            self._render_banners(surface, cx, cy)
            # Grand Walk-In Medieval Shop INTERIOR + 6 In-World Display Pedestals (drawn behind actors & facade!)
            if self.level.shop_x is not None:
                shx = self.level.shop_x - cx
                if -470 <= shx <= VIRTUAL_WIDTH + 30:
                    surface.blit(self.shop_interior, (shx, self.level.ground_y - 156 - cy))
                self._render_shop_stands(surface, cx, cy)
            # Level 7 Forest Edge & Bridge Toll Gate on the FAR RIGHT!
            if self.level.theme == "bridge" and self.level.bridge_start_x is not None:
                fx = int(1640 - cx)
                if -240 <= fx <= VIRTUAL_WIDTH + 40:
                    surface.blit(self.bridge_forest_edge, (fx, self.level.ground_y - 148 - cy))
                if self.level.bridge_gate_box is not None:
                    gb = self.level.bridge_gate_box
                    gx = int(gb.x - cx)
                    if -80 <= gx <= VIRTUAL_WIDTH + 40:
                        g_idx = 1 if (isinstance(self.director, BridgeDirector) and self.director.gate_open) else 0
                        surface.blit(self.bridge_gate_frames[g_idx], (gx, int(gb.y - cy)))
        else:
            surface.blit(self.sky, (0, 0))
            self._blit_tiled_x(surface, self.mountains, int(-cx * 0.18), 58)
            self._blit_tiled_x(surface, self.pines, int(-cx * 0.42), 118)
            self._render_structures(surface, cx, cy)
            self._render_banners(surface, cx, cy)

        # Rare modern pipes
        for pipe in self.level.modern_pipes:
            img = self.pipe_img_flip if pipe.flip_x else self.pipe_img
            px = int(pipe.x - cx)
            if -48 <= px <= VIRTUAL_WIDTH + 48:
                surface.blit(img, (px, int(pipe.y - cy)))

        if self.level.exit_pipe is not None:
            ep = self.level.exit_pipe
            ex = int(ep.x - cx)
            if -64 <= ex <= VIRTUAL_WIDTH + 64:
                surface.blit(self.exit_pipe_img, (ex, int(ep.y - cy)))

        # Level 4 Castle Props: Blocked Sewer Pipe on right + Jetpack Pickup on left cliff + Magnetic Debris & Hecatoncheir Boss!
        if self.level.blocked_pipe is not None:
            bp = self.level.blocked_pipe
            bx = int(bp.x - cx)
            if -64 <= bx <= VIRTUAL_WIDTH + 64:
                surface.blit(self.blocked_pipe_img, (bx, int(bp.y - cy)))

        if isinstance(self.director, CastleDirector):
            if self.level.jetpack_pickup is not None and not self.director.has_jetpack:
                jp = self.level.jetpack_pickup
                jx = int(jp.x - cx)
                if -40 <= jx <= VIRTUAL_WIDTH + 40:
                    jframe = self.jetpack_pickup_frames[int(self.time * 4.0) % len(self.jetpack_pickup_frames)]
                    surface.blit(jframe, (jx, int(jp.y - cy)))
            # Magnetic remains flying together into Hecatoncheir!
            if self.director.stage == "assembling":
                tx, ty = int(self.director.boss_origin[0] - cx), int(self.director.boss_origin[1] - cy)
                rad = max(6, int(26 * (1.0 - self.director.assemble_timer / 1.45)))
                pygame.draw.circle(surface, (248, 126, 36), (tx, ty), rad + 4, 2)
                pygame.draw.circle(surface, (62, 236, 206), (tx, ty), max(3, rad // 2))
                for pt in self.director.debris_points:
                    dx, dy = int(pt[0] - cx), int(pt[1] - cy)
                    pygame.draw.line(surface, (62, 236, 206), (dx, dy), (tx, ty), 2)
                    pygame.draw.circle(surface, (216, 202, 168), (dx, dy), 5)
            # Giant Boss Hecatoncheir towering in the Castle courtyard!
            if self.director.boss is not None and self.director.boss.alive:
                bf = self.boss_anim.current_frame(facing=self.director.boss.facing, flash_white=self.director.boss.hit_flash_timer > 0.0)
                if bf is not None:
                    bx = int(self.director.boss.box.centerx - bf.get_width() // 2 - cx)
                    by = int(self.director.boss.box.bottom - bf.get_height() + 4 - cy)
                    surface.blit(bf, (bx, by))

        if self.level.burst_pipe is not None and isinstance(self.director, SewersDirector):
            bp = self.level.burst_pipe
            bx = int(bp.x - cx)
            if -64 <= bx <= VIRTUAL_WIDTH + 64:
                f_idx = 2 if self.director.pipe_repaired else (int(self.time * 10) % 2)
                surface.blit(self.burst_pipe_frames[f_idx], (bx, int(bp.y - cy)))

        # Level 3 Farm Props: Cornfield Wall, Walk-In Hut Interior (behind actors), Crate, Farmer, Purple Fruits!
        if self.level.theme == "farm" and isinstance(self.director, FarmDirector):
            # Tall lush cornfield acting as left boundary wall
            corn_x = -8 - cx
            if corn_x > -120:
                surface.blit(self.farm_corn, (corn_x, self.level.ground_y - 140 - cy))
            # Medieval Wooden Hut INTERIOR (always drawn behind Farmer, player & enemies!)
            if self.level.house_x is not None:
                hx = self.level.house_x - cx
                if -270 <= hx <= VIRTUAL_WIDTH + 30:
                    surface.blit(self.farm_hut_interior, (hx, self.level.ground_y - 132 - cy))
            # Wooden Harvest Crate right at the hut entrance!
            if self.level.crate_box is not None:
                cb = self.level.crate_box
                c_frame = self.farm_crate_frames[1 if self.director.deposited_fruits > 0 else 0]
                surface.blit(c_frame, (int(cb.x - cx), int(cb.y - cy)))
            # Farmer NPC inside his wooden hut
            if self.level.farmer_x is not None:
                ff = self.farmer_anim.current_frame(facing=-1 if self.player.x < self.level.farmer_x else 1)
                if ff is not None:
                    fx = int(self.level.farmer_x - ff.get_width() // 2 - cx)
                    fy = int(self.level.ground_y - ff.get_height() + 2 - cy)
                    pygame.draw.ellipse(surface, (42, 32, 22), (int(self.level.farmer_x - 10 - cx), int(self.level.ground_y - 3 - cy), 20, 5))
                    surface.blit(ff, (fx, fy))
            # Purple fruits scattered on the meadow
            fr_surf = self.farm_fruit_frames[int(self.time * 3.5) % len(self.farm_fruit_frames)]
            for fr in self.director.fruits:
                if not fr.collected:
                    fx = int(fr.x - cx)
                    if -20 <= fx <= VIRTUAL_WIDTH + 20:
                        bob = int(math.sin(self.time * 4.0 + fr.x * 0.05) * 2)
                        surface.blit(fr_surf, (fx, int(fr.y + bob - cy)))

        # Level 5 Living Quarter Props: Closed Stone Gate (before Karkinos awakens) + Flying Creep w/ Key!
        if isinstance(self.director, LivingQuarterDirector):
            if not self.director.gate_awakened and self.level.gate_box is not None:
                gb = self.level.gate_box
                gx = int(gb.x - cx)
                if -130 <= gx <= VIRTUAL_WIDTH + 30:
                    surface.blit(self.quarter_gate_img, (gx, int(gb.y - cy)))
            if self.director.creep.visible:
                cr = self.director.creep
                # creep_fly.png is drawn facing left, so _r faces left and _l faces right!
                c_frames = self.creep_fly_l if cr.facing >= 0 else self.creep_fly_r
                cf = c_frames[int(self.time * 7.0) % len(c_frames)]
                crx = int(cr.x - cf.get_width() // 2 - cx)
                cry = int(cr.y - cf.get_height() // 2 - cy)
                surface.blit(cf, (crx, cry))
                if cr.carrying_key:
                    kx_off = 20 if cr.facing >= 0 else 8
                    surface.blit(self.golden_key_img, (crx + kx_off, cry + 23))

        # Level 8 Forest Glade: Captive / Unmasked Vell NPC on the wide lower rescue glade!
        if isinstance(self.director, ForestGladeDirector) and self.director.vell_captive_state in ("captured", "unmasked"):
            if self.level.vell_captive_x is not None:
                vf = self.vell_captive_anim.current_frame(facing=-1 if self.player.x < self.level.vell_captive_x else 1)
                if vf is not None:
                    vx = int(self.level.vell_captive_x - vf.get_width() // 2 - cx)
                    vy = int(self.level.ground_y - vf.get_height() + 4 - cy)
                    if -64 <= vx <= VIRTUAL_WIDTH + 64:
                        pygame.draw.ellipse(surface, (14, 24, 34), (int(self.level.vell_captive_x - 10 - cx), int(self.level.ground_y - 3 - cy), 20, 5))
                        surface.blit(vf, (vx, vy))

        # Mandatory Hidden Mini-Camera Easter Egg (on Farm/Shop drawn atop roof eaves; on Bridge drops out of Piggy Bank!)
        # Ravine/Void/Tower/Final cameras sit behind railings or under platforms, so draw them AFTER terrain so they stay clearly visible!
        if self.level.theme not in ("farm", "shop", "ravine", "void", "tower", "final_spb"):
            self._render_hidden_camera_egg(surface, cx, cy)

        if not (isinstance(self.director, FuelMineDirector) and self.director.zone != "surface"):
            for torch in self.level.torches:
                tx, ty = int(torch.x - cx), int(torch.y - cy)
                if -32 <= tx <= VIRTUAL_WIDTH + 32:
                    frame = self.torch_frames[int((self.time * 8.0 + torch.phase) % len(self.torch_frames))]
                    surface.blit(frame, (tx, ty))
                    glow = self._torch_glows[int((self.time * 6.0 + torch.phase) % len(self._torch_glows))]
                    surface.blit(glow, (tx - 18, ty - 16))

        # 2.5D Mid-Plane Atmosphere (horizon depth haze + volumetric light shafts separating z-far from z-play!)
        eff_fx_theme = self.level.theme
        if isinstance(self.director, FuelMineDirector):
            if self.director.zone == "scrap":
                eff_fx_theme = "junk"
            elif self.director.zone == "surface":
                eff_fx_theme = "alpine"
        self.parallax_fx.render_mid_atmosphere(surface, eff_fx_theme, cx, cy, self.time)
        self._render_terrain(surface, cx, cy)
        in_special_transit = (
            (isinstance(self.director, FuelMineDirector) and self.director.zone == "shaft")
            or (isinstance(self.director, MothershipDirector) and self.director.zone == "flight")
        )
        if not in_special_transit:
            self.visual_juice.render_terrain_details(surface, eff_fx_theme, int(cx), int(cy), self.time)
            self.visual_juice.render_ground_life_and_decals(surface, eff_fx_theme, int(cx), int(cy), self.time)
        if self.level.theme in ("ravine", "void", "tower", "final_spb"):
            self._render_hidden_camera_egg(surface, cx, cy)
        self._render_after_terrain(surface, cx, cy)

    def _render_hidden_camera_egg(self, surface: pygame.Surface, cx: float, cy: float) -> None:
        cam_egg = self.level.hidden_camera
        if self.level.theme == "bridge":
            show_cam = isinstance(self.director, BridgeDirector) and self.director.camera_dropped
        elif self.level.theme == "void":
            show_cam = isinstance(self.director, UnknownLocationDirector) and self.director.in_void
        elif self.level.theme == "village":
            show_cam = isinstance(self.director, HiddenVillageDirector) and self.director.zone == "village"
        elif self.level.theme == "editor":
            show_cam = isinstance(self.director, LevelEditorDirector) and self.director.zone == "editor"
        elif self.level.theme == "mine":
            if isinstance(self.director, FilhdorDirector):
                show_cam = self.director.zone == "village"
            else:
                show_cam = isinstance(self.director, FuelMineDirector) and self.director.zone == "cavern"
        elif self.level.theme == "mothership":
            show_cam = isinstance(self.director, MothershipDirector) and self.director.zone == "mothership"
        else:
            show_cam = True
        if show_cam:
            ex = int(cam_egg.x - cx)
            ey = int(cam_egg.y - cy)
            if -16 <= ex <= VIRTUAL_WIDTH + 16:
                frames = self.cam_frames_r if cam_egg.facing >= 0 else self.cam_frames_l
                surface.blit(frames[1 if cam_egg.led_on else 0], (ex, ey))
                self._camera_screen_rect = pygame.Rect(ex, ey, 10, 8)

    def _render_after_terrain(self, surface: pygame.Surface, cx: float, cy: float) -> None:
        render_level_storytelling(surface, self.level, self.director, cx, cy, self.time)
        if self.level.theme == "quarter":
            # Banners on Level 5 are anchored directly to the edges of the small stone platforms!
            self._render_banners(surface, cx, cy)

        # Glowing green sewer water
        if self.level.water_y is not None:
            wy = self.level.water_y - cy
            pygame.draw.rect(surface, (16, 78, 38), (0, wy, VIRTUAL_WIDTH, VIRTUAL_HEIGHT - wy))
            pygame.draw.rect(surface, (28, 128, 56), (0, wy, VIRTUAL_WIDTH, 10))
            for wx in range(0, VIRTUAL_WIDTH, 8):
                rip = int(math.sin(self.time * 4.5 + (wx + cx) * 0.08) * 1.5)
                pygame.draw.line(surface, (96, 250, 128), (wx, wy + rip), (wx + 6, wy + rip), 1)

        if self.backvit.visible:
            bf = self.backvit_anim.current_frame(facing=self.backvit.facing)
            if bf is not None:
                bx = int(self.backvit.box.centerx - bf.get_width() // 2 - cx)
                by = int(self.backvit.box.bottom - bf.get_height() + 2 - cy)
                pygame.draw.ellipse(surface, (10, 10, 16), (int(self.backvit.x - cx), int(self.backvit.box.bottom - 3 - cy), 20, 5))
                surface.blit(bf, (bx, by))

        for enemy in self.director.enemies:
            if isinstance(enemy, ShadowLizard) and enemy.is_stealth_invisible:
                continue
            self._render_enemy(surface, enemy, cx, cy)
            render_enemy_telegraph(surface, enemy, cx, cy, self.time)

        if isinstance(self.director, UnknownLocationDirector) and self.director.chupa.visible:
            self._render_chupacabra(surface, cx, cy)
        if isinstance(self.director, HiddenVillageDirector):
            self._render_village_actors(surface, cx, cy)
        if isinstance(self.director, FuelMineDirector):
            self._render_mine_props(surface, cx, cy)
        if isinstance(self.director, EdgeOfMapDirector):
            self._render_junk_props(surface, cx, cy)
        if isinstance(self.director, MothershipDirector):
            self._render_mothership_actors(surface, cx, cy)
        if isinstance(self.director, RuinsDirector):
            self._render_ruins_actors(surface, cx, cy)
        if isinstance(self.director, ShowdownDirector):
            self._render_showdown_actors(surface, cx, cy)
        if isinstance(self.director, FinalDirector):
            self._render_final_actors(surface, cx, cy)

        for ai in self.particles.afterimages:
            alpha = int(130 * max(0.0, ai.life / ai.max_life))
            ai.surface.set_alpha(alpha)
            surface.blit(ai.surface, (int(ai.x - cx), int(ai.y - cy)))

        # Grand multi-layered celestial golden Level-Up light pillar & floor halo behind player!
        if self.player.level_up_vfx_timer > 0.0:
            t_lu = min(1.0, self.player.level_up_vfx_timer / 2.6)
            pulse = 0.85 + 0.15 * math.sin(self.time * 22.0)
            pcx = int(self.player.box.centerx - cx)
            pby = int(self.player.box.bottom - cy)
            # Outer golden beam + radiant inner beam + bright white core
            self._lu_beam_outer.set_alpha(int(120 * t_lu * pulse))
            surface.blit(self._lu_beam_outer, (pcx - 23, 0))
            self._lu_beam_mid.set_alpha(int(170 * t_lu * pulse))
            surface.blit(self._lu_beam_mid, (pcx - 12, 0))
            self._lu_beam_core.set_alpha(int(215 * t_lu))
            surface.blit(self._lu_beam_core, (pcx - 5, 0))
            # Radiant golden magic circle ellipse around hero's feet!
            rad_x = int(20 + 8 * math.sin(self.time * 12.0))
            pygame.draw.ellipse(surface, (255, 224, 96), (pcx - rad_x, pby - 5, rad_x * 2, 10), 2)
            pygame.draw.ellipse(surface, (255, 252, 214), (pcx - rad_x // 2, pby - 3, rad_x, 6), 1)

        # Crisp wind speed-lines streaming behind sprinting hero!
        if self.player.is_sprinting and self.player.alive:
            scx = int(self.player.box.centerx - cx)
            scy = int(self.player.box.centery - cy)
            f = self.player.facing
            for i in range(3):
                phase = ((self.time * 18.0 + i * 2.1) % 3.0)
                lx = scx - f * int(10 + phase * 10)
                ly = scy - 10 + i * 9
                llen = 10 + (i % 2) * 6
                col = (242, 246, 255) if i == 1 else self._actor_accent(self.player)
                pygame.draw.line(surface, col, (lx, ly), (lx - f * llen, ly), 1)

        # Player Hero (when riding the minecart / flying hover-aircraft / or in 1v1 PvP mode, hide single hero!)
        if self._pvp_actors_cb is not None:
            self._pvp_actors_cb(surface, cx, cy)
        hide_standing_hero = (
            self._pvp_actors_cb is not None
            or (
                isinstance(self.director, FuelMineDirector)
                and (
                    self.director.is_riding
                    or self.director.stage in ("takeoff_outro", "scrap_takeoff", "surface_arrive", "finished")
                )
            )
            or (isinstance(self.director, EdgeOfMapDirector) and self.director.is_flying_in)
            or (isinstance(self.director, MothershipDirector) and self.director.stage == "takeoff")
        )
        pf = None if hide_standing_hero else self.player_anim.current_frame(
            facing=self.player.facing,
            flash_white=self.player.hit_flash_timer > 0.0,
            frost_tint=self.player.is_slowed,
        )
        if pf is not None:
            px = int(self.player.box.centerx - pf.get_width() // 2 - cx + round(self._player_lunge_vis))
            py = int(self.player.box.bottom - pf.get_height() + 4 - cy)
            # Level 24+: Grown Winged Creep flying away smoothly right after Kira dismounts ([C])!
            if self.player.kira_creep_dismount_t > 0.0:
                d_frames = self.creep_grown_r if self.player.kira_creep_dismount_facing >= 0 else self.creep_grown_l
                df = d_frames[int(self.time * 13.0) % len(d_frames)].copy()
                df.set_alpha(max(0, int(255 * (self.player.kira_creep_dismount_t / 0.42))))
                surface.blit(df, (int(self.player.kira_creep_dismount_x - df.get_width() // 2 - cx), int(self.player.kira_creep_dismount_y - df.get_height() // 2 - cy)))
            # Level 24+: Grown Winged Creep swooping smoothly under Kira during vault-mount & aerodynamic wingbeat flight!
            creep_rider_bob = 0
            if self.player.kira_creep_mounting or self.player.kira_creep_mounted:
                gframes = self.creep_grown_r if self.player.facing >= 0 else self.creep_grown_l
                # Full 4-frame downstroke-upstroke wingbeat cycle driven by flight wingbeat clock!
                w_idx = int((self.player.kira_creep_wing_t / (math.pi * 2.0)) * 4.0) % len(gframes)
                gf_base = gframes[w_idx]
                tilt_deg = self.player.kira_creep_tilt if self.player.facing >= 0 else -self.player.kira_creep_tilt
                gf = pygame.transform.rotate(gf_base, tilt_deg) if abs(tilt_deg) > 0.8 else gf_base
                if self.player.kira_creep_mounting:
                    u = self.player.kira_creep_mount_t
                    ease = 1.0 - (1.0 - u) ** 2
                    off_x = int((1.0 - ease) * -56 * self.player.facing)
                    off_y = int((1.0 - ease) * 32)
                    # Smoothly settle Kira down into Creep's back saddle as mount finishes
                    py += int(ease * 12)
                else:
                    off_x = 0
                    creep_rider_bob = int(math.sin(self.player.kira_creep_wing_t) * 2.5)
                    off_y = creep_rider_bob
                    # Seat Kira snugly ON Creep's back (not standing upright on top of his horns!)
                    py += 12 + creep_rider_bob
                    px -= int(self.player.facing * 3)
                gx = int(self.player.box.centerx - gf.get_width() // 2 + off_x - cx)
                gy_cr = int(self.player.box.bottom - 18 + off_y - cy)
                surface.blit(gf, (gx, gy_cr))
                # Visible crisp airflow swooshes underneath Creep's wings on the power downstroke (frame 2)!
                if w_idx == 2:
                    wx_s = int(self.player.box.centerx - self.player.facing * 12 + off_x - cx)
                    wy_s = int(self.player.box.bottom + 14 + off_y - cy)
                    pygame.draw.arc(surface, (158, 248, 255), (wx_s - 18, wy_s - 6, 36, 14), math.pi + 0.35, 2 * math.pi - 0.35, 2)
                    pygame.draw.arc(surface, (230, 246, 255), (wx_s - 12, wy_s, 24, 10), math.pi + 0.45, 2 * math.pi - 0.45, 1)
            # Level 24 ONLY: Massive glowing combat Exoskeleton mech-rig around Vic (2x ALL stats!)
            if self.player.vic_exo_active:
                ex_cx = int(self.player.box.centerx - cx)
                ex_by = int(self.player.box.bottom - cy)
                pulse = 1 if int(self.time * 10.0) % 2 == 0 else 0
                # Heavy mech backplate & glowing emerald power reactor
                pygame.draw.rect(surface, (36, 48, 56), (ex_cx - 20, ex_by - 46, 40, 36), 0, border_radius=5)
                pygame.draw.rect(surface, (82, 246, 162), (ex_cx - 20, ex_by - 46, 40, 36), 2, border_radius=5)
                # Oversized armored shoulder pauldrons & twin hydraulic servo pylons
                for sgn in (-1, 1):
                    px_s = ex_cx + (15 if sgn > 0 else -27)
                    pygame.draw.rect(surface, (52, 66, 76), (px_s, ex_by - 48, 12, 16), 0, border_radius=3)
                    pygame.draw.rect(surface, (255, 206, 72), (px_s + 2, ex_by - 46, 8, 12), 1, border_radius=2)
                    pygame.draw.rect(surface, (112, 255, 192), (px_s + 4, ex_by - 34, 4, 14))
                    # Heavy hydraulic mech greaves / stompers
                    lx_s = ex_cx + (5 if sgn > 0 else -15)
                    pygame.draw.rect(surface, (44, 56, 66), (lx_s, ex_by - 12, 10, 12), 0, border_radius=2)
                    pygame.draw.rect(surface, (255, 198, 68), (lx_s, ex_by - 4, 10, 4))
                # Overhead roll-cage halo & pulsing energy core
                pygame.draw.arc(surface, (108, 255, 184), (ex_cx - 18, ex_by - 56, 36, 22), 0.15, math.pi - 0.15, 2)
                pygame.draw.circle(surface, (118, 255, 216), (ex_cx, ex_by - 28), 5 + pulse)
                pygame.draw.circle(surface, (255, 246, 182), (ex_cx, ex_by - 28), 2)
            if not self.player.is_climbing and self.player.double_jump_anim_timer <= 0.0 and not self.player.kira_creep_mounted:
                shadow_c = (44, 78, 36) if self.level.theme == "farm" else (10, 10, 16)
                pygame.draw.ellipse(surface, shadow_c, (int(self.player.x - 1 - cx), int(self.player.box.bottom - 3 - cy), 18, 5))

            carrying = (
                isinstance(self.director, FarmDirector)
                and self.director.carrying_fruit
                and (getattr(self.director, "fruit_carrier", self.player) in (None, self.player))
            )
            fruit_pos: Optional[tuple[int, int]] = None
            fruit_behind = False
            if carrying:
                flx, fly, fruit_behind = self._carried_fruit_anchor()
                sx_local = flx if self.player.facing >= 0 else (pf.get_width() - 1 - flx)
                fruit_pos = (px + sx_local - self.farm_fruit_held.get_width() // 2, py + fly - self.farm_fruit_held.get_height() // 2)
                if fruit_behind:
                    surface.blit(self.farm_fruit_held, fruit_pos)

            # Worn Jetpack on hero's back once equipped on Level 4 Castle!
            if isinstance(self.director, CastleDirector) and self.director.has_jetpack:
                jframes = self.jetpack_worn_r if self.player.facing >= 0 else self.jetpack_worn_l
                jf = jframes[int(self.time * 12.0) % len(jframes)]
                jx = int(self.player.box.centerx - self.player.facing * 12 - jf.get_width() // 2 - cx)
                jy = int(self.player.y + 4 - cy)
                surface.blit(jf, (jx, jy))

            # Grounded Art Lv.4 Double-Jump crimson-gold air-kick impulse disc underneath his takeoff point!
            if self._dj_pad_timer > 0.0 and self._dj_pad_pos is not None:
                dp = 1.0 - (self._dj_pad_timer / 0.34)
                dpx = int(self._dj_pad_pos[0] - cx)
                dpy = int(self._dj_pad_pos[1] - cy)
                rx = int(10 + 18 * dp)
                ry = max(2, int(4 + 3 * (1.0 - dp)))
                pygame.draw.ellipse(surface, (255, 210, 82), (dpx - rx, dpy - ry, rx * 2, ry * 2), 2)
                pygame.draw.ellipse(surface, self._actor_accent(self.player), (dpx - rx // 2, dpy - max(1, ry // 2), rx, max(2, ry)), 1)

            if self.player.is_climbing:
                self._render_climbing_hero(surface, pf, px, py, cx, cy)
            elif self.player.double_jump_anim_timer > 0.0 and self.player.alive:
                # Art Lv.4 Grounded athletic Double-Jump boost (upright vertical spring + subtle boot thruster glow, NO somersault!)
                p_dj = 1.0 - max(0.0, self.player.double_jump_anim_timer / 0.36)
                stretch = 1.0 + 0.11 * math.sin(p_dj * math.pi)
                sw_dj = max(1, int(pf.get_width() * (1.0 - 0.05 * math.sin(p_dj * math.pi))))
                sh_dj = max(1, int(pf.get_height() * stretch))
                boosted = pygame.transform.scale(pf, (sw_dj, sh_dj))
                bx_dj = int(self.player.box.centerx - sw_dj // 2 - cx)
                by_dj = int(self.player.box.bottom - sh_dj + 4 - cy)
                # Subtle golden-crimson air-thrust streaks under Art's boots
                fx_b = int(self.player.box.centerx - cx)
                fy_b = int(self.player.box.bottom - cy)
                jet_h = int(11 * (1.0 - p_dj))
                if jet_h > 2:
                    pygame.draw.line(surface, (255, 224, 118), (fx_b - 3, fy_b), (fx_b - 4, fy_b + jet_h), 2)
                    pygame.draw.line(surface, (255, 224, 118), (fx_b + 3, fy_b), (fx_b + 4, fy_b + jet_h), 2)
                    pygame.draw.line(surface, self._actor_accent(self.player), (fx_b, fy_b), (fx_b, fy_b + jet_h + 3), 1)
                surface.blit(boosted, (bx_dj, by_dj))
            else:
                pf_draw = pf
                px_draw, py_draw = px, py
                # Smooth aerodynamic tilt for Kira riding Creep AND Lena/Masha gliding in flight!
                if self.player.kira_creep_mounted and abs(self.player.kira_creep_tilt) > 1.2:
                    rt = self.player.kira_creep_tilt * 0.65 if self.player.facing >= 0 else -self.player.kira_creep_tilt * 0.65
                    pf_draw = pygame.transform.rotate(pf, rt)
                    px_draw = px + (pf.get_width() - pf_draw.get_width()) // 2
                    py_draw = py + (pf.get_height() - pf_draw.get_height()) // 2
                elif self.player.is_flying:
                    # Luminous levitation harmonic disc underneath Lena / Masha's boots!
                    lcx = int(self.player.box.centerx - cx)
                    lby = int(self.player.box.bottom + 2 - cy)
                    lcol = (72, 248, 198) if self.player.hero_id == "lena" else (255, 134, 204)
                    pulse_w = 13 + int(math.sin(self.player.flight_hover_t * 2.0) * 3)
                    pygame.draw.ellipse(surface, lcol, (lcx - pulse_w, lby - 3, pulse_w * 2, 6), 2)
                    pygame.draw.ellipse(surface, (232, 255, 248), (lcx - pulse_w // 2, lby - 1, pulse_w, 3), 1)
                    if abs(self.player.flight_tilt) > 1.0:
                        rt = self.player.flight_tilt * 0.72 if self.player.facing >= 0 else -self.player.flight_tilt * 0.72
                        pf_draw = pygame.transform.rotate(pf, rt)
                        px_draw = px + (pf.get_width() - pf_draw.get_width()) // 2
                        py_draw = py + (pf.get_height() - pf_draw.get_height()) // 2
                elif abs(self.player.squash_x - 1.0) > 0.025 or abs(self.player.squash_y - 1.0) > 0.025:
                    # Purely visual squash-and-stretch on jumps, landings & combo finishers anchored cleanly to boots!
                    sw_sq = max(4, int(round(pf.get_width() * self.player.squash_x)))
                    sh_sq = max(4, int(round(pf.get_height() * self.player.squash_y)))
                    pf_draw = pygame.transform.scale(pf, (sw_sq, sh_sq))
                    px_draw = px + (pf.get_width() - sw_sq) // 2
                    py_draw = py + (pf.get_height() - sh_sq)
                if self.player.is_invisible:
                    pf_ghost = pf_draw.copy()
                    pf_ghost.set_alpha(96)
                    surface.blit(pf_ghost, (px_draw, py_draw))
                    # Subtle translucent cyan-violet stealth shimmer aura around invisible Kira
                    scx_i = int(self.player.box.centerx - cx)
                    scy_i = int(self.player.box.centery - cy)
                    shimmer_r = 14 + int(math.sin(self.time * 7.5) * 2)
                    pygame.draw.ellipse(surface, (132, 224, 255), (scx_i - shimmer_r // 2, scy_i - 16, shimmer_r, 32), 1)
                else:
                    surface.blit(pf_draw, (px_draw, py_draw))
            render_player_slash_arcs(surface, self.player, int(cx), int(cy))
            if self.player2 is not None:
                render_player_slash_arcs(surface, self.player2, int(cx), int(cy))

            # Level 24 Showdown (Vic ONLY): Realistic multi-faceted translucent Amber Crystal encasing Vic!
            if (
                isinstance(self.director, ShowdownDirector)
                and self.director.vic_amber_progress > 0.02
                and self.player.hero_id == "vic"
            ):
                self._render_realistic_amber_crystal(
                    surface,
                    int(self.player.box.centerx - cx),
                    int(self.player.box.bottom - cy),
                    self.director.vic_amber_progress,
                    cracking=(self.director.stage == "vell_jump" and self.director.vell_state == "heal_beam"),
                )

            # Level 25 Final (Lena ONLY): Realistic multi-faceted Amber Crystal encasing Lena after Mourgarth's dying beam!
            if (
                isinstance(self.director, FinalDirector)
                and self.director.lena_amber_progress > 0.02
                and self.player.hero_id == "lena"
            ):
                self._render_realistic_amber_crystal(
                    surface,
                    int(self.player.box.centerx - cx),
                    int(self.player.box.bottom - cy),
                    self.director.lena_amber_progress,
                    cracking=False,
                )

            # Combat-death Amber Crystallization monolith around P1 when defeated by an enemy (not pit/water!)
            if not self.player.alive and not self._p1_pit_death and self._p1_amber_progress > 0.02:
                self._render_realistic_amber_crystal(
                    surface,
                    int(self.player.box.centerx - cx),
                    int(self.player.box.bottom - cy),
                    self._p1_amber_progress,
                    cracking=False,
                    collapsed=True,
                )

            # Level 15 TV-Cube Prison glass overlay around the trapped hero (5.0s!)
            if self.player.is_tv_trapped and self.player.alive:
                tx0 = int(self.player.x - 5 - cx)
                ty0 = int(self.player.y - 4 - cy)
                tw0 = int(self.player.w + 10)
                th0 = int(self.player.h + 8)
                tv_glass = pygame.Surface((tw0, th0), pygame.SRCALPHA)
                tv_glass.fill((58, 212, 228, 92))
                for sy_g in range(0, th0, 3):
                    pygame.draw.line(tv_glass, (212, 255, 255, 70), (0, sy_g), (tw0, sy_g), 1)
                surface.blit(tv_glass, (tx0, ty0))
                pygame.draw.rect(surface, (42, 72, 84), (tx0 - 2, ty0 - 2, tw0 + 4, th0 + 4), 2)
                pygame.draw.rect(surface, (118, 250, 255), (tx0, ty0, tw0, th0), 1)

            # Stone Petrification overlay whenever turned to stone by Level 12 boss's eye bullets (2.5s)!
            if self.player.is_petrified and self.player.alive:
                st_r = pygame.Rect(int(self.player.x - 2 - cx), int(self.player.y - 2 - cy), int(self.player.w + 4), int(self.player.h + 3))
                stone_box = pygame.Surface((st_r.w, st_r.h), pygame.SRCALPHA)
                stone_box.fill((128, 134, 144, 168))
                surface.blit(stone_box, st_r.topleft)
                pygame.draw.rect(surface, (186, 192, 202), st_r, 1)
                # Jagged rock-crust crack lines across the petrified hero statue
                pygame.draw.line(surface, (74, 78, 88), (st_r.left + 3, st_r.top + 6), (st_r.centerx + 2, st_r.centery), 1)
                pygame.draw.line(surface, (74, 78, 88), (st_r.centerx + 2, st_r.centery), (st_r.right - 3, st_r.bottom - 5), 1)
                pygame.draw.line(surface, (255, 64, 158), (st_r.left, st_r.top), (st_r.right, st_r.top), 1)

            # Level 13 Crawling Cable Leg-Snare metallic coils wrapping around hero's boots (0 damage, immobilized!)
            if self.player.is_cable_snared and self.player.alive:
                bx0 = int(self.player.x - 3 - cx)
                by0 = int(self.player.box.bottom - 12 - cy)
                bw_c = int(self.player.w + 6)
                for row_y in (by0, by0 + 4, by0 + 8):
                    pygame.draw.line(surface, (14, 22, 28), (bx0, row_y), (bx0 + bw_c, row_y), 3)
                    pygame.draw.line(surface, (76, 134, 152), (bx0 + 1, row_y - 1), (bx0 + bw_c - 1, row_y - 1), 1)
                # Glowing teal clamp nodes on left/right ankles
                pygame.draw.circle(surface, (58, 242, 222), (bx0 + 2, by0 + 4), 2)
                pygame.draw.circle(surface, (58, 242, 222), (bx0 + bw_c - 2, by0 + 4), 2)

            # Kira Hood (Shop cosmetic OR Level 18+ Stealth Invisibility Hood!) + Neon Lime ([C])!
            # When riding/mounting Creep, composite & rotate hood+neon WITH Kira so they NEVER detach in flight!
            if self.hero_id == "kira" and self.player.alive and (
                self.player.kira_style_unlocked
                or self.player.kira_stealth_unlocked
                or self.player.kira_hood_anim > 0.01
                or self.player.kira_neon_on
            ):
                if self.player.kira_creep_mounting or self.player.kira_creep_mounted:
                    self._render_kira_style_synced_on_creep(surface, self.player, self.player_anim, cx, cy, lunge_vis=self._player_lunge_vis)
                elif self.player.is_invisible:
                    hood_buf = pygame.Surface((VIRTUAL_WIDTH, VIRTUAL_HEIGHT), pygame.SRCALPHA)
                    self._render_kira_style(hood_buf, cx - round(self._player_lunge_vis), cy)
                    hood_buf.set_alpha(118)
                    surface.blit(hood_buf, (0, 0))
                else:
                    self._render_kira_style(surface, cx - round(self._player_lunge_vis), cy)

            # Imposing sculpted crimson-gold energy tower-shields for Art (Lv.1 front; Lv.2 colossal twin front+back!)
            if isinstance(self.player.ability, ArtShieldAbility) and self.player.ability.active:
                self._render_art_shields(surface, cx, cy, dual=self.player.ability.dual_sides)

            # Draw carried purple fruit directly in hero's single free (weaponless) hand!
            if carrying and fruit_pos is not None and not fruit_behind:
                surface.blit(self.farm_fruit_held, fruit_pos)

            # Kira's adorable winged shoulder pet CREEP (hidden while flying to fetch a bolt OR during Level 5 Creep key delivery!)
            l5_creep_flying = isinstance(self.director, LivingQuarterDirector) and self.director.creep.visible
            if self.player.has_creep_pet and self.player.alive and not self.creep_fetcher.is_flying and not l5_creep_flying:
                pframes = self.creep_pet_r if self.player.facing >= 0 else self.creep_pet_l
                pet_f = pframes[int(self.time * 6.5) % len(pframes)]
                crouch_off = 9 if self.player.is_crouching else 0
                pet_x = int(self.player.box.centerx - self.player.facing * 9 - pet_f.get_width() // 2 - cx)
                pet_y = int(self.player.y - 6 + crouch_off + math.sin(self.time * 6.0) * 1.5 - cy)
                if self.player.is_invisible:
                    pet_ghost = pet_f.copy()
                    pet_ghost.set_alpha(96)
                    surface.blit(pet_ghost, (pet_x, pet_y))
                else:
                    surface.blit(pet_f, (pet_x, pet_y))

            # Subtle blue P1 chevron floating cleanly above Player 1's head in 2P Co-op
            if self.player2 is not None and self.player.alive:
                mx1 = int(self.player.box.centerx - cx)
                my1 = int(self.player.y - 24 - cy)
                pygame.draw.polygon(surface, (86, 198, 255), [(mx1, my1 + 4), (mx1 - 3, my1), (mx1 + 3, my1)])

        # Player 2 full authentic rendering (same Art shields, Kira hood/neon, double-jump & Creep!)
        if self.player2 is not None and self.player2_anim is not None and not hide_standing_hero:
            p2 = self.player2
            pf2 = self.player2_anim.current_frame(
                facing=p2.facing,
                flash_white=p2.hit_flash_timer > 0.0,
                frost_tint=p2.is_slowed,
            )
            if pf2 is not None:
                px2 = int(p2.box.centerx - pf2.get_width() // 2 - cx + round(self.coop.p2_lunge_vis))
                py2 = int(p2.box.bottom - pf2.get_height() + 4 - cy)
                if not p2.is_climbing:
                    shadow_c = (44, 78, 36) if self.level.theme == "farm" else (10, 10, 16)
                    pygame.draw.ellipse(surface, shadow_c, (int(p2.x - 1 - cx), int(p2.box.bottom - 3 - cy), 18, 5))
                if self.coop.p2_dj_pad_timer > 0.0 and self.coop.p2_dj_pad_pos is not None:
                    dp2 = 1.0 - (self.coop.p2_dj_pad_timer / 0.34)
                    dpx2 = int(self.coop.p2_dj_pad_pos[0] - cx)
                    dpy2 = int(self.coop.p2_dj_pad_pos[1] - cy)
                    rx2 = int(10 + 18 * dp2)
                    ry2 = max(2, int(4 + 3 * (1.0 - dp2)))
                    pygame.draw.ellipse(surface, (255, 210, 82), (dpx2 - rx2, dpy2 - ry2, rx2 * 2, ry2 * 2), 2)
                if p2.is_invisible or not p2.alive:
                    g2 = pf2.copy()
                    g2.set_alpha(96 if p2.alive else (245 if (not self._p2_pit_death and self._p2_amber_progress > 0.02) else 115))
                    surface.blit(g2, (px2, py2))
                else:
                    surface.blit(pf2, (px2, py2))
                if not p2.alive and not self._p2_pit_death and self._p2_amber_progress > 0.02:
                    self._render_realistic_amber_crystal(
                        surface,
                        int(p2.box.centerx - cx),
                        int(p2.box.bottom - cy),
                        self._p2_amber_progress,
                        cracking=False,
                        collapsed=True,
                    )
                if p2.hero_id == "kira" and p2.alive and (p2.kira_style_unlocked or p2.kira_stealth_unlocked or p2.kira_hood_anim > 0.01 or p2.kira_neon_on):
                    if p2.kira_creep_mounting or p2.kira_creep_mounted:
                        self._render_kira_style_synced_on_creep(surface, p2, self.player2_anim, cx, cy, lunge_vis=self.coop.p2_lunge_vis)
                    elif p2.is_invisible:
                        hood_buf2 = pygame.Surface((VIRTUAL_WIDTH, VIRTUAL_HEIGHT), pygame.SRCALPHA)
                        self._render_kira_style(hood_buf2, cx - round(self.coop.p2_lunge_vis), cy, player=p2, anim=self.player2_anim)
                        hood_buf2.set_alpha(118)
                        surface.blit(hood_buf2, (0, 0))
                    else:
                        self._render_kira_style(surface, cx - round(self.coop.p2_lunge_vis), cy, player=p2, anim=self.player2_anim)
                if isinstance(p2.ability, ArtShieldAbility) and p2.ability.active and p2.alive:
                    self._render_art_shields(surface, cx, cy, dual=p2.ability.dual_sides, player=p2)
                l5_creep_flying2 = isinstance(self.director, LivingQuarterDirector) and self.director.creep.visible
                if p2.has_creep_pet and p2.alive and (self.creep_fetcher2 is None or not self.creep_fetcher2.is_flying) and not l5_creep_flying2:
                    pframes2 = self.creep_pet_r if p2.facing >= 0 else self.creep_pet_l
                    pet_f2 = pframes2[int(self.time * 6.5) % len(pframes2)]
                    crouch2 = 9 if p2.is_crouching else 0
                    pet_x2 = int(p2.box.centerx - p2.facing * 9 - pet_f2.get_width() // 2 - cx)
                    pet_y2 = int(p2.y - 6 + crouch2 + math.sin(self.time * 6.0) * 1.5 - cy)
                    surface.blit(pet_f2, (pet_x2, pet_y2))
                if p2.alive:
                    if (
                        isinstance(self.director, FarmDirector)
                        and self.director.carrying_fruit
                        and getattr(self.director, "fruit_carrier", None) is p2
                    ):
                        f2x = int(p2.box.centerx + p2.facing * 8 - self.farm_fruit_held.get_width() // 2 - cx)
                        f2y = int(p2.box.centery - 4 - self.farm_fruit_held.get_height() // 2 - cy)
                        surface.blit(self.farm_fruit_held, (f2x, f2y))
                    if isinstance(self.director, CastleDirector) and self.director.has_jetpack:
                        jf2w = (self.jetpack_worn_r if p2.facing >= 0 else self.jetpack_worn_l)[int(self.time * 12.0) % len(self.jetpack_worn_r)]
                        surface.blit(jf2w, (int(p2.box.centerx - p2.facing * 12 - jf2w.get_width() // 2 - cx), int(p2.y + 4 - cy)))
                    mx2 = int(p2.box.centerx - cx)
                    my2 = int(p2.y - 24 - cy)
                    pygame.draw.polygon(surface, (255, 196, 72), [(mx2, my2 + 4), (mx2 - 3, my2), (mx2 + 3, my2)])
            if self.creep_fetcher2 is not None and self.creep_fetcher2.is_flying:
                cf_f2 = self.creep_fly_l if self.creep_fetcher2.facing >= 0 else self.creep_fly_r
                cf2 = cf_f2[int(self.time * 10.0) % len(cf_f2)]
                surface.blit(cf2, (int(self.creep_fetcher2.x - cf2.get_width() // 2 - cx), int(self.creep_fetcher2.y - cf2.get_height() // 2 - cy)))

        # Missed Kira bolts embedded in the floor/platforms + Flying Creep retrieving them!
        for sb in self.stuck_bolts:
            sbx, sby = int(sb.x - cx), int(sb.y - cy)
            if -16 <= sbx <= VIRTUAL_WIDTH + 16:
                dx_b = -sb.facing * 6
                pygame.draw.line(surface, (118, 52, 168), (sbx, sby), (sbx + dx_b, sby - 7), 2)
                pygame.draw.line(surface, (236, 178, 255), (sbx + dx_b, sby - 7), (sbx + dx_b - sb.facing * 2, sby - 9), 2)
                if int(self.time * 8 + sb.x) % 2 == 0:
                    pygame.draw.circle(surface, (124, 246, 255), (sbx + dx_b, sby - 7), 1)
        if self.creep_fetcher.is_flying:
            cf_frames = self.creep_fly_l if self.creep_fetcher.facing >= 0 else self.creep_fly_r
            cf = cf_frames[int(self.time * 10.0) % len(cf_frames)]
            fx = int(self.creep_fetcher.x - cf.get_width() // 2 - cx)
            fy = int(self.creep_fetcher.y - cf.get_height() // 2 - cy)
            surface.blit(cf, (fx, fy))
            if self.creep_fetcher.carrying_bolt:
                bx_c = fx + (20 if self.creep_fetcher.facing >= 0 else 8)
                pygame.draw.line(surface, (198, 108, 255), (bx_c - 4, fy + 24), (bx_c + 5, fy + 24), 2)
                pygame.draw.circle(surface, (244, 212, 255), (bx_c + 4, fy + 24), 1)

        # Level 3 Walk-In Hut FOREGROUND layers: Fading Log Facade + Always-On Thatched Roof + Hidden Mini-Camera!
        if self.level.theme == "farm" and self.level.house_x is not None:
            hx = self.level.house_x - cx
            hy = self.level.ground_y - 132 - cy
            if -270 <= hx <= VIRTUAL_WIDTH + 30:
                if self._hut_facade_alpha > 4.0:
                    self.farm_hut_exterior.set_alpha(int(self._hut_facade_alpha))
                    surface.blit(self.farm_hut_exterior, (hx, hy))
                surface.blit(self.farm_hut_roof, (hx, hy))
            # Hidden Mini-Camera slyly tucked under the left thatched roof eaves!
            cam_egg = self.level.hidden_camera
            ex = int(cam_egg.x - cx)
            ey = int(cam_egg.y - cy)
            if -16 <= ex <= VIRTUAL_WIDTH + 16:
                frames = self.cam_frames_r if cam_egg.facing >= 0 else self.cam_frames_l
                surface.blit(frames[1 if cam_egg.led_on else 0], (ex, ey))
                self._camera_screen_rect = pygame.Rect(ex, ey, 10, 8)

        # Level 6 & 7 Walk-In Medieval Shop FOREGROUND layers: Fading Facade + Always-On Roof + Hidden Mini-Camera (L6)!
        if self.level.theme in ("shop", "bridge") and self.level.shop_x is not None:
            shx = self.level.shop_x - cx
            shy = self.level.ground_y - 156 - cy
            if -470 <= shx <= VIRTUAL_WIDTH + 30:
                if self._shop_facade_alpha > 4.0:
                    self.shop_exterior.set_alpha(int(self._shop_facade_alpha))
                    surface.blit(self.shop_exterior, (shx, shy))
                surface.blit(self.shop_roof, (shx, shy))
            if self.level.theme == "shop":
                cam_egg = self.level.hidden_camera
                ex = int(cam_egg.x - cx)
                ey = int(cam_egg.y - cy)
                if -16 <= ex <= VIRTUAL_WIDTH + 16:
                    frames = self.cam_frames_r if cam_egg.facing >= 0 else self.cam_frames_l
                    surface.blit(frames[1 if cam_egg.led_on else 0], (ex, ey))
                    self._camera_screen_rect = pygame.Rect(ex, ey, 10, 8)

        # Level 11 King's Walk-In Treehouse Castle FOREGROUND fading facade + Forest Pearl + Portal Flash!
        if self.level.theme == "village" and isinstance(self.director, HiddenVillageDirector):
            if self.director.zone == "village" and self.level.village_castle_x is not None:
                csx = self.level.village_castle_x - cx
                csy = 204 - 144 - cy
                if -290 <= csx <= VIRTUAL_WIDTH + 30 and self._castle_facade_alpha > 4.0:
                    self.village_castle_ext.set_alpha(int(self._castle_facade_alpha))
                    surface.blit(self.village_castle_ext, (csx, csy))
            if self.director.pearl.active:
                prl_f = self.forest_pearl_frames[int(self.time * 6.5) % len(self.forest_pearl_frames)]
                prx = int(self.director.pearl.x - prl_f.get_width() // 2 - cx)
                pry = int(self.director.pearl.y - prl_f.get_height() // 2 - cy)
                surface.blit(prl_f, (prx, pry))
            if self.director.portal_flash > 0.01:
                self._portal_flash_surf.set_alpha(int(215 * min(1.0, self.director.portal_flash)))
                surface.blit(self._portal_flash_surf, (0, 0))
        if isinstance(self.director, LevelEditorDirector) and self.director.teleport_flash > 0.01:
            self._portal_flash_surf.set_alpha(int(230 * min(1.0, self.director.teleport_flash)))
            surface.blit(self._portal_flash_surf, (0, 0))
        if isinstance(self.director, ThroneRoomDirector):
            self._render_throne_cables(surface, cx, cy)
            if self.director.phase_flash > 0.01:
                self._portal_flash_surf.set_alpha(int(145 * min(1.0, self.director.phase_flash)))
                surface.blit(self._portal_flash_surf, (0, 0))
        if isinstance(self.director, MourgarthLairDirector):
            self._render_lair_effects(surface, cx, cy)
            if self.director.phase_flash > 0.01:
                self._portal_flash_surf.set_alpha(int(160 * min(1.0, self.director.phase_flash)))
                surface.blit(self._portal_flash_surf, (0, 0))
        if isinstance(self.director, FuelMineDirector) and self.director.phase_flash > 0.01:
            self._portal_flash_surf.set_alpha(int(155 * min(1.0, self.director.phase_flash)))
            surface.blit(self._portal_flash_surf, (0, 0))
        if self.level.theme == "petersburg":
            # Authentic gentle Baltic drizzle over Saint Petersburg + tiny wet cobblestone splash rings!
            for rx0, ry0, rspd, rlen in self._spb_rain:
                rx = int((rx0 - self.time * 42.0 - cx * 0.45) % VIRTUAL_WIDTH)
                ry = int((ry0 + self.time * rspd) % (self.level.ground_y + 12))
                pygame.draw.line(surface, (186, 204, 220), (rx, ry), (rx - 2, ry + rlen), 1)
                if ry >= self.level.ground_y - 3:
                    pygame.draw.line(surface, (206, 222, 236), (rx - 3, self.level.ground_y - cy), (rx + 1, self.level.ground_y - cy), 1)
            if isinstance(self.director, PetersburgDirector) and self.director.phase_flash > 0.01:
                flash_r = pygame.Surface((VIRTUAL_WIDTH, VIRTUAL_HEIGHT))
                flash_r.fill((220, 44, 56))
                flash_r.set_alpha(int(120 * min(1.0, self.director.phase_flash)))
                surface.blit(flash_r, (0, 0))
        if isinstance(self.director, (ComebackMorgarthDirector, RuinsDirector)):
            if self.director.dropship_visible:
                ds_frames = self.morgart_dropship_frames
                df = ds_frames[int(self.time * 12.0) % len(ds_frames)]
                dx_s = int(self.director.dropship_x - df.get_width() // 2 - cx)
                dy_s = int(self.director.dropship_y + math.sin(self.time * 7.0) * 2.5 - cy)
                if self.director.dropship_beam > 0.02:
                    bw_b = int(34 * self.director.dropship_beam)
                    beam_s = pygame.Surface((max(2, bw_b * 2), max(4, self.level.ground_y - dy_s)), pygame.SRCALPHA)
                    beam_s.fill((62, 242, 232, int(92 * self.director.dropship_beam)))
                    surface.blit(beam_s, (int(self.director.dropship_x - cx) - bw_b, dy_s + 34))
                surface.blit(df, (dx_s, dy_s))
            if self.director.phase_flash > 0.01:
                self._portal_flash_surf.set_alpha(int(165 * min(1.0, self.director.phase_flash)))
                surface.blit(self._portal_flash_surf, (0, 0))
        # Emerald-gold sonic levitation vortex around any player lifted by Mourgarth's unavoidable guitar wave!
        for lp in self._living_players():
            if lp.is_guitar_levitated:
                lx = int(lp.box.centerx - cx)
                ly = int(lp.box.centery - cy)
                for k in range(3):
                    ry = ly - 10 + k * 10 + int(math.sin(self.time * 12.0 + k * 2.0) * 2)
                    rw = 14 + (k % 2) * 5
                    col = (84, 248, 152) if k % 2 == 0 else (255, 224, 92)
                    pygame.draw.ellipse(surface, col, (lx - rw, ry - 3, rw * 2, 6), 1)

        # v0.19.0: Render physical spinning dropped coins with subtle shadow & optional beacon if awaiting collection!
        for coin in self.coin_drops:
            c_sx = int(coin.centerx - cx)
            c_sy = int(coin.centery - cy)
            if -24 <= c_sx <= VIRTUAL_WIDTH + 24 and -24 <= c_sy <= VIRTUAL_HEIGHT + 24:
                frames = self.coin_big_frames if coin.big else self.coin_spin_frames
                cf = frames[int(coin.anim_time * 11.0) % len(frames)]
                bob_y = int(math.sin(coin.anim_time * 7.5) * 1.5) if coin.on_ground else 0
                if self._pending_level_complete_ev is not None:
                    # Subtle golden sky-beacon guiding player to any remaining coins before level ends!
                    pygame.draw.line(surface, (255, 224, 86), (c_sx, max(0, c_sy - 36)), (c_sx, c_sy - 6), 1)
                if coin.on_ground:
                    pygame.draw.ellipse(surface, (14, 14, 20), (c_sx - 5, int(coin.y + coin.h - 2 - cy), 10, 3))
                surface.blit(cf, (c_sx - cf.get_width() // 2, c_sy - cf.get_height() // 2 + bob_y))

        self._render_camera_discovery_anim(surface)

        for sl in self.particles.slashes:
            self._render_slash_arc(surface, sl, cx, cy)
        render_impact_sparks_and_stars(surface, self.particles, cx, cy)

        for proj in self.projectiles:
            sx, sy = int(proj.x - cx), int(proj.y - cy)
            if proj.kind == "bolt":
                base = self.bolt_r[0] if proj.facing >= 0 else self.bolt_l[0]
                if abs(proj.vy) > 10.0:
                    ang = math.degrees(math.atan2(-proj.vy, abs(proj.vx))) * (1.0 if proj.facing >= 0 else -1.0)
                    surf = pygame.transform.rotate(base, ang)
                else:
                    surf = base
            elif proj.kind == "fireball":
                frames = self.fire_r if proj.facing >= 0 else self.fire_l
                surf = frames[int(proj.anim_time * 14) % len(frames)]
                surface.blit(self._fire_glow, (sx - 6, sy - 6))
            elif proj.kind == "energyball":
                frames = self.energy_r if proj.facing >= 0 else self.energy_l
                surf = frames[int(proj.anim_time * 16) % len(frames)]
                surface.blit(self._energy_glow, (sx - 6, sy - 6))
            elif proj.kind == "timeball":
                frames = self.timeball_r if proj.facing >= 0 else self.timeball_l
                surf = frames[int(proj.anim_time * 12) % len(frames)]
                pygame.draw.circle(surface, (252, 214, 78), (sx + 8, sy + 8), 9, 1)
            else:
                frames = self.ice_r if proj.facing >= 0 else self.ice_l
                surf = frames[int(proj.anim_time * 14) % len(frames)]
                surface.blit(self._ice_glow, (sx - 6, sy - 6))
            surface.blit(surf, (sx, sy))

        # Enemy Projectiles (Vell arrows, Cyber-Bee stingers, Stalker petrify bolts & Mourgarth 4-weapon shots!)
        for ep in self.enemy_projectiles:
            ex, ey = int(ep.x - cx), int(ep.y - cy)
            if -24 <= ex <= VIRTUAL_WIDTH + 24 and -24 <= ey <= VIRTUAL_HEIGHT + 24:
                if ep.kind == "petrify_bolt":
                    pframes = self.petrify_bolt_r if ep.vx >= 0 else self.petrify_bolt_l
                    base_img = pframes[int(self.time * 12.0) % len(pframes)]
                    pygame.draw.circle(surface, (252, 42, 138), (ex + 7, ey + 4), 7, 1)
                    surface.blit(base_img, (ex, ey))
                elif ep.kind == "bolt":
                    base_img = self.bolt_r[0] if ep.vx >= 0 else self.bolt_l[0]
                    surface.blit(base_img, (ex, ey))
                elif ep.kind == "fireball":
                    frames = self.fire_r if ep.vx >= 0 else self.fire_l
                    surface.blit(self._fire_glow, (ex - 6, ey - 6))
                    surface.blit(frames[int(self.time * 14) % len(frames)], (ex, ey))
                elif ep.kind == "freezeball":
                    frames = self.ice_r if ep.vx >= 0 else self.ice_l
                    surface.blit(self._ice_glow, (ex - 6, ey - 6))
                    surface.blit(frames[int(self.time * 14) % len(frames)], (ex, ey))
                elif ep.kind == "timeball":
                    frames = self.timeball_r if ep.vx >= 0 else self.timeball_l
                    pygame.draw.circle(surface, (252, 214, 78), (ex + 8, ey + 8), 9, 1)
                    surface.blit(frames[int(self.time * 12) % len(frames)], (ex, ey))
                else:
                    ang = math.degrees(math.atan2(-ep.vy, ep.vx))
                    base_img = self.bee_stinger_img if ep.kind == "bee_stinger" else self.vell_arrow_img
                    rot = pygame.transform.rotate(base_img, ang)
                    surface.blit(rot, (ex + int(ep.w * 0.5) - rot.get_width() // 2, ey + int(ep.h * 0.5) - rot.get_height() // 2))

        # Zero-allocation crisp pixel shockwave rings (replaces per-frame SRCALPHA surfaces -> locked 60 FPS!)
        for r in self.particles.rings:
            rad = max(2, int(r.radius))
            k = min(1.0, max(0.25, r.life / max(0.001, r.max_life)))
            col = (int(r.color[0] * k), int(r.color[1] * k), int(r.color[2] * k))
            pygame.draw.circle(surface, col, (int(r.x - cx), int(r.y - cy)), rad, min(r.width, rad))

        for p in self.particles.particles:
            px, py = int(p.x - cx), int(p.y - cy)
            if 0 <= px < VIRTUAL_WIDTH and 0 <= py < VIRTUAL_HEIGHT:
                pygame.draw.rect(surface, p.color, (px, py, p.size, p.size))

        # Pale drifting feathers (Legendary Kira crossbow shot VFX — clear 5x3 silhouette!)
        for ft in self.particles.feathers:
            fx, fy = int(ft.x - cx), int(ft.y - cy)
            if -6 <= fx < VIRTUAL_WIDTH + 6 and -6 <= fy < VIRTUAL_HEIGHT + 6:
                sway = 1 if math.sin(ft.phase) >= 0.0 else -1
                dx = ft.tilt * 3 * sway
                pygame.draw.line(surface, (42, 68, 56), (fx - dx, fy - 1), (fx + dx, fy + 1), 3)
                pygame.draw.line(surface, (246, 252, 248), (fx - dx, fy - 1), (fx + dx, fy + 1), 2)
                surface.set_at((max(0, min(VIRTUAL_WIDTH - 1, fx)), max(0, min(VIRTUAL_HEIGHT - 1, fy))), (255, 255, 255))

        # Tiny floating pixel musical notes (Alpine Masha & Alpine Lena strikes — dark outline for readability!)
        for nt in self.particles.notes:
            nx, ny = int(nt.x - cx), int(nt.y - cy)
            if 5 <= nx < VIRTUAL_WIDTH - 5 and 6 <= ny < VIRTUAL_HEIGHT - 5:
                pygame.draw.rect(surface, (18, 22, 32), (nx - 3, ny - 1, 5, 4))
                pygame.draw.line(surface, (18, 22, 32), (nx, ny), (nx, ny - 6), 3)
                pygame.draw.rect(surface, nt.color, (nx - 2, ny, 3, 2))
                pygame.draw.line(surface, nt.color, (nx, ny), (nx, ny - 6), 1)
                pygame.draw.line(surface, nt.color, (nx, ny - 6), (nx + 4, ny - 4), 2)
                surface.set_at((nx - 1, ny), (255, 255, 255))

        # Lizard tails & 3-clawed lizard paws (Salamander Lena strikes!)
        for sd in self.particles.salamander_debris:
            dx_s, dy_s = int(sd.x - cx), int(sd.y - cy)
            if 5 <= dx_s < VIRTUAL_WIDTH - 5 and 5 <= dy_s < VIRTUAL_HEIGHT - 5:
                if sd.kind == "tail":
                    pygame.draw.line(surface, (18, 20, 30), (dx_s - 4, dy_s + 2), (dx_s, dy_s - 1), 3)
                    pygame.draw.line(surface, (18, 20, 30), (dx_s, dy_s - 1), (dx_s + 4, dy_s + 1), 3)
                    pygame.draw.line(surface, (62, 246, 108), (dx_s - 3, dy_s + 1), (dx_s + 3, dy_s), 1)
                else:
                    pygame.draw.rect(surface, (18, 20, 30), (dx_s - 2, dy_s - 2, 4, 4))
                    pygame.draw.line(surface, (148, 168, 92), (dx_s + 1, dy_s - 1), (dx_s + 4, dy_s - 4), 1)
                    pygame.draw.line(surface, (148, 168, 92), (dx_s + 1, dy_s), (dx_s + 4, dy_s), 1)
                    pygame.draw.line(surface, (148, 168, 92), (dx_s + 1, dy_s + 1), (dx_s + 4, dy_s + 3), 1)
                    surface.set_at((dx_s, dy_s), (62, 246, 108))

        # Jagged neon-green lightning bolts (Salamander Lena strikes!)
        for lg in self.particles.lightnings:
            pts_s = [(int(px_l - cx), int(py_l - cy)) for px_l, py_l in lg.points]
            if len(pts_s) >= 2:
                pygame.draw.lines(surface, (62, 246, 108), False, pts_s, 2)
                pygame.draw.lines(surface, (214, 255, 224), False, pts_s, 1)

        # Red laser tracers (Corrupted Vic shots!)
        for ls in self.particles.lasers:
            x1, y1 = int(ls.x1 - cx), int(ls.y1 - cy)
            x2, y2 = int(ls.x2 - cx), int(ls.y2 - cy)
            if max(x1, x2) >= -20 and min(x1, x2) <= VIRTUAL_WIDTH + 20:
                pygame.draw.line(surface, ls.color, (x1, y1), (x2, y2), 2)
                pygame.draw.line(surface, (255, 224, 228), (x1, y1), (x2, y2), 1)

        # Tiny fluttering paper notes (School Vic shots — clear 4x3 white notes w/ blue text lines!)
        for pp in self.particles.papers:
            ppx, ppy = int(pp.x - cx), int(pp.y - cy)
            if 3 <= ppx < VIRTUAL_WIDTH - 3 and 3 <= ppy < VIRTUAL_HEIGHT - 3:
                w_p = 4 if math.sin(pp.phase) >= 0.0 else 3
                pygame.draw.rect(surface, (42, 46, 56), (ppx - 2, ppy - 2, w_p + 2, 5))
                pygame.draw.rect(surface, (248, 246, 236), (ppx - 1, ppy - 1, w_p, 3))
                surface.set_at((ppx, ppy), (118, 152, 206))

        # Tiny tumbling brass/steel gears (Alpine Vic attacks — clear 5x5 toothed cogs!)
        for gr in self.particles.gears:
            gx, gy = int(gr.x - cx), int(gr.y - cy)
            if 3 <= gx < VIRTUAL_WIDTH - 3 and 3 <= gy < VIRTUAL_HEIGHT - 3:
                pygame.draw.rect(surface, (24, 20, 18), (gx - 2, gy - 2, 5, 5))
                pygame.draw.rect(surface, gr.color, (gx - 1, gy - 1, 3, 3))
                surface.set_at((gx, gy), (38, 32, 26))
                surface.set_at((gx - 2, gy), gr.color)
                surface.set_at((gx + 2, gy), gr.color)
                surface.set_at((gx, gy - 2), gr.color)
                surface.set_at((gx, gy + 2), gr.color)

        # School Vic glowing charge indicator bar cleanly above his head after firing!
        for act_c, chg_t in ((self.player, self._vic_charge_timer), (self.player2, self._p2_vic_charge_timer)):
            if act_c is not None and act_c.alive and chg_t > 0.0 and act_c.hero_id == "vic" and self._actor_skin(act_c) == "vic_school":
                bx = int(act_c.box.centerx - cx) - 8
                by = int(act_c.box.bottom - cy) - 56
                if 2 <= bx < VIRTUAL_WIDTH - 18 and 2 <= by < VIRTUAL_HEIGHT - 6:
                    pygame.draw.rect(surface, (18, 22, 28), (bx, by, 15, 5))
                    pygame.draw.rect(surface, (198, 216, 134), (bx, by, 15, 5), 1)
                    pygame.draw.rect(surface, (198, 216, 134), (bx + 15, by + 1, 2, 3))
                    prog_chg = 1.0 - (chg_t / 1.25)
                    seg_col = (98, 248, 126) if prog_chg > 0.65 else (255, 216, 68)
                    fill_w = max(2, int(11 * min(1.0, prog_chg + 0.18)))
                    pygame.draw.rect(surface, seg_col, (bx + 2, by + 1, fill_w, 3))

        # 8-bit retro arcade heart & error [X] icons (School Phil spell cast VFX — crisp 7x7 icons!)
        for ic in self.particles.arcade_icons:
            ix, iy = int(ic.x - cx), int(ic.y - cy)
            if 5 <= ix < VIRTUAL_WIDTH - 5 and 5 <= iy < VIRTUAL_HEIGHT - 5:
                if ic.kind == "heart":
                    hc = (252, 54, 96)
                    pygame.draw.rect(surface, (36, 12, 22), (ix - 4, iy - 3, 9, 7))
                    pygame.draw.rect(surface, hc, (ix - 3, iy - 2, 3, 2))
                    pygame.draw.rect(surface, hc, (ix + 1, iy - 2, 3, 2))
                    pygame.draw.rect(surface, hc, (ix - 2, iy, 5, 2))
                    pygame.draw.rect(surface, hc, (ix - 1, iy + 2, 3, 1))
                    surface.set_at((ix, iy + 3), hc)
                    surface.set_at((ix - 2, iy - 1), (255, 232, 238))
                else:
                    pygame.draw.rect(surface, (28, 14, 22), (ix - 4, iy - 4, 9, 9))
                    pygame.draw.rect(surface, (255, 214, 72), (ix - 4, iy - 4, 9, 9), 1)
                    pygame.draw.line(surface, (255, 62, 74), (ix - 2, iy - 2), (ix + 2, iy + 2), 2)
                    pygame.draw.line(surface, (255, 62, 74), (ix + 2, iy - 2), (ix - 2, iy + 2), 2)

        if self.level.theme == "alpine":
            for s in self.particles.snow:
                pygame.draw.rect(surface, (198, 212, 232), (int(s.x), int(s.y), s.size, s.size))

        # Level 10 Unknown location: Screen-wide RGB glitch-tear scanlines while falling THROUGH the textures!
        if isinstance(self.director, UnknownLocationDirector) and self.director.glitch_intensity > 0.01:
            gi = self.director.glitch_intensity
            grng = random.Random(int(self.time * 42.0))
            for _ in range(int(14 * gi) + 4):
                gy = grng.randint(0, VIRTUAL_HEIGHT - 8)
                gh = grng.randint(2, 9)
                gx = grng.randint(0, VIRTUAL_WIDTH - 40)
                gw = grng.randint(36, 190)
                gcol = grng.choice(((64, 248, 255), (255, 62, 196), (255, 232, 84), (20, 12, 34)))
                pygame.draw.rect(surface, gcol, (gx, gy, gw, gh), 0 if grng.random() < 0.45 else 1)

        # 2.5D Near-Lens Foreground (`z-near` gliding at 1.28x along outer margins) + subtle cinema vignette!
        eff_fx_theme = self.level.theme
        if isinstance(self.director, FuelMineDirector):
            if self.director.zone == "scrap":
                eff_fx_theme = "junk"
            elif self.director.zone == "surface":
                eff_fx_theme = "alpine"
        # Squad tactics visual coordination arcs + 2D Dynamic Lighting + Biome Color Grading!
        self.squad_tactics.render(surface, int(cx), int(cy))
        self.visual_juice.render_dynamic_lighting(
            surface,
            eff_fx_theme,
            int(cx),
            int(cy),
            self.time,
            self._living_players(),
            self.director.enemies,
            self.projectiles,
        )
        self.parallax_fx.render_near_foreground(surface, eff_fx_theme, cx, cy)

    def _render_jetpack_chase(self, surface: pygame.Surface) -> None:
        """High-octane RIGHT-TO-LEFT Alpine Gorge Jetpack Chase: hero flies LEFT, obstacles rush from LEFT,
        enraged Hecatoncheir pursues from behind on the RIGHT smashing pillars!"""
        assert isinstance(self.director, CastleDirector)
        sc = int(self.director.chase_scroll)
        sh = self.camera.shake_intensity
        sx_off = int(random.uniform(-sh, sh)) if self.camera.shake_timer > 0.0 else 0
        sy_off = int(random.uniform(-sh, sh)) if self.camera.shake_timer > 0.0 else 0

        # Dark-fantasy alpine sky + occasional thunderstorm lightning silhouette flash!
        surface.blit(self.sky, (0, 0))
        if self._lightning_flash > 0.1:
            lx = (180 + int(sc * 0.1)) % 360 + 50
            pygame.draw.line(surface, (206, 228, 255), (lx, 0), (lx - 14, 52), 2)
            pygame.draw.line(surface, (206, 228, 255), (lx - 14, 52), (lx + 10, 96), 2)
            pygame.draw.line(surface, (238, 248, 255), (lx + 10, 96), (lx - 8, 148), 1)

        # Parallax moves RIGHTWARD (+sc) to convey high-speed flight RIGHT-TO-LEFT!
        self._blit_tiled_x(surface, self.mountains, int(sc * 0.30) + sx_off // 2, 54 + sy_off // 2)
        self._blit_tiled_x(surface, self.pines, int(sc * 0.68) + sx_off, 140 + sy_off // 2)

        # Rocky gorge ceiling & misty abyss floor streaming rightward
        for rx in range(-24, VIRTUAL_WIDTH + 32, 24):
            tx = rx + (sc % 24)
            pygame.draw.polygon(surface, (24, 22, 34), [(tx, 0), (tx + 24, 0), (tx + 18, 9), (tx + 5, 6)])
            pygame.draw.polygon(surface, (16, 16, 26), [(tx, VIRTUAL_HEIGHT), (tx + 24, VIRTUAL_HEIGHT), (tx + 16, VIRTUAL_HEIGHT - 10), (tx + 4, VIRTUAL_HEIGHT - 7)])

        # Multi-depth turbo speed wind streaks rushing LEFT-TO-RIGHT past the leftward-flying hero!
        for i in range(18):
            spd_m = 3 if i % 3 == 0 else 2
            wx = ((sc * spd_m + i * 53) % (VIRTUAL_WIDTH + 70)) - 35
            wy = 16 + (i * 19) % (VIRTUAL_HEIGHT - 32)
            llen = 28 if spd_m == 3 else 16
            col = (156, 178, 218) if i % 4 == 0 else ((92, 194, 216) if i % 5 == 0 else (84, 96, 128))
            pygame.draw.line(surface, col, (wx, wy), (wx + llen, wy), 1)

        # Gorge Obstacles approaching from LEFT (with Hidden Mini-Camera on Obstacle #3 of first 5!)
        cam_frames = self.cam_frames_r
        for ob in self.director.obstacles:
            ox, oy, ow, oh = int(ob.x) + sx_off, int(ob.y) + sy_off, int(ob.w), int(ob.h)
            src_h = min(self.gorge_pillar_img.get_height(), max(8, oh))
            surface.blit(self.gorge_pillar_img, (ox, oy), pygame.Rect(0, 0, min(ow, self.gorge_pillar_img.get_width()), src_h))
            if ob.kind == "moving":
                pulse_c = (255, 138, 52) if int(self.time * 10) % 2 == 0 else (62, 242, 214)
                pygame.draw.rect(surface, pulse_c, (ox, oy, ow, oh), 2)
                pygame.draw.line(surface, pulse_c, (ox + 4, oy + oh // 2), (ox + ow - 5, oy + oh // 2), 1)
            else:
                pygame.draw.rect(surface, (28, 26, 40), (ox, oy, ow, oh), 1)
            if ob.has_camera:
                cam_y = max(12, min(VIRTUAL_HEIGHT - 16, oy + oh - 12 if oy < 60 else oy + 6))
                surface.blit(cam_frames[1 if self.level.hidden_camera.led_on else 0], (ox + ow - 4, cam_y))
                self._camera_screen_rect = pygame.Rect(ox + ow - 4, cam_y, 10, 8)

        # Giant Boss Hecatoncheir pursuing from behind on the RIGHT (facing LEFT!)
        boss = self.director.boss
        if boss is not None and (boss.alive or self.director.stage == "boss_dying"):
            bcx = int(boss.box.centerx) + sx_off
            bcy = int(boss.box.centery) + sy_off
            if boss.alive:
                # Lively surging energy aura & pulsing booster core!
                if boss.is_enraged or boss.surge_timer > 0.0:
                    rad = 48 + int(math.sin(self.time * 20.0) * 6)
                    pygame.draw.circle(surface, (238, 72, 34), (bcx, bcy), rad, 2)
                    pygame.draw.circle(surface, (62, 242, 206), (bcx, bcy), rad - 6, 1)
                # Roaring side jet exhaust cones behind Hecatoncheir!
                fl_len = (24 if boss.surge_timer > 0.0 else 14) + int(math.sin(self.time * 32.0) * 5)
                for jet_off in (-16, 14):
                    jy = bcy + jet_off
                    jx = bcx + 34
                    pygame.draw.polygon(surface, (62, 240, 224), [(jx, jy - 5), (jx + fl_len, jy), (jx, jy + 5)])
                    pygame.draw.polygon(surface, (255, 224, 118), [(jx, jy - 2), (jx + fl_len // 2, jy), (jx, jy + 2)])
            bf = self.boss_anim.current_frame(facing=-1, flash_white=boss.hit_flash_timer > 0.0)
            if bf is not None:
                if abs(boss.tilt_deg) > 1.0:
                    bf = pygame.transform.rotate(bf, boss.tilt_deg)
                surface.blit(bf, (bcx - bf.get_width() // 2, bcy - bf.get_height() // 2))

        # Hero afterimages during sharp climbs & dives!
        for ai in self.particles.afterimages:
            alpha = int(125 * min(1.0, max(0.0, ai.life / max(0.001, ai.max_life))))
            ai.surface.set_alpha(alpha)
            surface.blit(ai.surface, (int(ai.x) + sx_off, int(ai.y) + sy_off))

        # Flying Hero(es) facing LEFT with smooth composite aerodynamic banking (Hero + Jetpack + Thruster Plume tilt together!)
        def _blit_jetpack_flyer(pl, anim_ctrl, recoil_v: float, tilt_deg: float, phase_off: float) -> None:
            pf = anim_ctrl.current_frame(facing=-1, flash_white=pl.hit_flash_timer > 0.0)
            if pf is None:
                return
            rx = -int(recoil_v)
            bob = int(round(math.sin(self._chase_hover_t + phase_off) * 2.4))
            jf = self.jetpack_worn_l[int(self.time * 22.0 + phase_off) % len(self.jetpack_worn_l)]
            # Composite Hero + Jetpack + blazing dual rocket cone on one canvas so the whole body banks smoothly!
            comp = pygame.Surface((92, 84), pygame.SRCALPHA)
            cx_c, cy_c = 44, 44
            # Live flickering rocket flame cone trailing behind jetpack nozzles (RIGHT side!)
            fl_len = 18 + int(math.sin(self.time * 36.0 + phase_off) * 5) + (6 if self._chase_vy < -25.0 else 0)
            nz_x, nz_y = cx_c + 13, cy_c + 4
            pygame.draw.polygon(comp, (255, 118, 36, 215), [(nz_x, nz_y - 6), (nz_x + fl_len + 6, nz_y + 3), (nz_x, nz_y + 8)])
            pygame.draw.polygon(comp, (255, 224, 96, 240), [(nz_x, nz_y - 4), (nz_x + fl_len, nz_y + 2), (nz_x, nz_y + 5)])
            pygame.draw.polygon(comp, (148, 246, 255, 255), [(nz_x, nz_y - 2), (nz_x + max(6, fl_len // 2), nz_y + 1), (nz_x, nz_y + 3)])
            # Subtle slipstream wind ribbon arcing over the flying hero
            pygame.draw.arc(comp, (186, 232, 255, 128), (cx_c - 22, cy_c - 18, 44, 34), 0.3, math.pi * 0.92, 1)
            comp.blit(jf, (cx_c + 3, cy_c - 12))
            comp.blit(pf, (cx_c - pf.get_width() // 2, cy_c - pf.get_height() // 2))
            rot = pygame.transform.rotate(comp, tilt_deg)
            fx = int(pl.box.centerx + rx - rot.get_width() // 2) + sx_off
            fy = int(pl.box.centery + bob - rot.get_height() // 2) + sy_off
            surface.blit(rot, (fx, fy))

        if self.player.alive:
            _blit_jetpack_flyer(self.player, self.player_anim, self._chase_recoil, self._chase_tilt, 0.0)
        if self.player2 is not None and self.player2.alive and self.player2_anim is not None:
            _blit_jetpack_flyer(self.player2, self.player2_anim, self._p2_chase_recoil, self._p2_chase_tilt, 1.8)

        # Jetpack Energy Cannon Bolts flying RIGHTWARD into Hecatoncheir!
        for proj in self.projectiles:
            frames = self.jet_bolt_r if proj.kind == "jet_bolt" else self.bolt_r
            surf = frames[int(proj.anim_time * 18) % len(frames)]
            surface.blit(surf, (int(proj.x) + sx_off, int(proj.y) + sy_off))

        for r in self.particles.rings:
            rad = max(2, int(r.radius))
            k = min(1.0, max(0.25, r.life / max(0.001, r.max_life)))
            col = (int(r.color[0] * k), int(r.color[1] * k), int(r.color[2] * k))
            pygame.draw.circle(surface, col, (int(r.x) + sx_off, int(r.y) + sy_off), rad, min(r.width, rad))

        for p in self.particles.particles:
            px, py = int(p.x) + sx_off, int(p.y) + sy_off
            if 0 <= px < VIRTUAL_WIDTH and 0 <= py < VIRTUAL_HEIGHT:
                pygame.draw.rect(surface, p.color, (px, py, p.size, p.size))

        for s in self.particles.snow:
            pygame.draw.rect(surface, (198, 212, 232), (int(s.x), int(s.y), s.size, s.size))

    # ------------------------------------------------------------------
    # PASS 2: CRISP 32-BIT HD UI, PROGRESS BARS, DIALOGUE & OVERLAYS (960x540)
    # ------------------------------------------------------------------

    def render_ui(self, ui_surface: pygame.Surface) -> None:
        cx = self.camera.render_x
        cy = self.camera.render_y
        boss_y = 54 if self.player2 is not None else 31

        if self.director.exit_pipe_active and self.level.exit_pipe is not None:
            ep = self.level.exit_pipe
            ex = int(ep.centerx - cx)
            if 0 <= ex <= VIRTUAL_WIDTH:
                bob = int(math.sin(self.time * 5.0) * 3)
                self.engine.fonts.draw_text(ui_surface, "ПРЫГНИ В ТРУБУ!", (ex, int(ep.top - 16 + bob - cy)), color=(96, 250, 134), size=8, bold=True, center=True)

        if isinstance(self.director, SewersDirector) and not self.director.pipe_repaired and self.level.burst_pipe is not None:
            bp = self.level.burst_pipe
            bx, by = int(bp.centerx - cx), int(bp.top - 14 - cy)
            if self.director.is_near_burst_pipe():
                self.engine.fonts.draw_text(ui_surface, self.engine.input.interact_prompt, (bx, by - 8), color=(112, 255, 146), size=9, bold=True, center=True)
                bar_r = pygame.Rect((bx - 28) * UI_SCALE, (by + 2) * UI_SCALE, 56 * UI_SCALE, 5 * UI_SCALE)
                pygame.draw.rect(ui_surface, (18, 24, 22), bar_r)
                fw = int(bar_r.w * self.director.repair_progress)
                if fw > 0:
                    pygame.draw.rect(ui_surface, (76, 244, 124), (bar_r.x, bar_r.y, fw, bar_r.h))
                pygame.draw.rect(ui_surface, PALETTE["panel_gold"], bar_r, 2)

        # Level 4 Castle courtyard prompts & Jetpack Chase Boss HP Bar!
        if isinstance(self.director, CastleDirector):
            if self.director.chase_active:
                boss = self.director.boss
                if boss is not None and boss.alive:
                    # Dramatic Boss Health Bar neatly aligned beneath P2 HUD in Co-op (zero HUD overlap!)
                    bw = 224
                    bpanel = pygame.Rect(VIRTUAL_WIDTH - 230, boss_y, bw, 21)
                    draw_panel(ui_surface, bpanel, bg=(20, 12, 18), border=(246, 134, 48), alpha=234)
                    self.engine.fonts.draw_text(
                        ui_surface,
                        f"ГЕКАТОНХЕЙР  {boss.hp}/{boss.max_hp} HP",
                        (bpanel.centerx, bpanel.y + 4),
                        color=(255, 212, 118),
                        size=8,
                        bold=True,
                        center=True,
                    )
                    bar = pygame.Rect((bpanel.x + 8) * UI_SCALE, (bpanel.y + 13) * UI_SCALE, (bw - 16) * UI_SCALE, 5 * UI_SCALE)
                    pygame.draw.rect(ui_surface, (42, 18, 22), bar)
                    fw = int(bar.w * max(0.0, boss.hp / max(1, boss.max_hp)))
                    if fw > 0:
                        pygame.draw.rect(ui_surface, (242, 92, 42), (bar.x, bar.y, fw, bar.h))
                        pygame.draw.line(ui_surface, (255, 216, 118), (bar.x, bar.y), (bar.x + fw - 1, bar.y), 2)
                    pygame.draw.rect(ui_surface, PALETTE["panel_gold"], bar, 1)
                for ob in self.director.obstacles:
                    # Red danger warning marker on LEFT screen edge as fast/moving obstacles rush in from ahead!
                    if ob.x < 16:
                        wy = max(60, min(VIRTUAL_HEIGHT - 24, int(ob.y + ob.h * 0.5)))
                        warn_c = (255, 92, 62) if int(self.time * 14) % 2 == 0 else (255, 224, 108)
                        self.engine.fonts.draw_text(ui_surface, "<!>", (14, wy), color=warn_c, size=9, bold=True, center=True)
                for ft in self.particles.texts:
                    self.engine.fonts.draw_text(ui_surface, ft.text, (int(ft.x), int(ft.y)), color=ft.color, size=10 if ft.big else 8, bold=True, center=True)
                # Pre-baked screen-edge combat feedback (damage vignette, crit rim flash, low-HP heartbeat)
                fx_scale = 1.0 if self.engine.config.combat_fx else 0.30
                self.combat_fx.render(
                    ui_surface,
                    self._damage_flash * fx_scale,
                    self._crit_flash * fx_scale,
                    self.player.hp / max(1, self.player.max_hp),
                    self.time,
                )
                self.hud.render(
                    ui_surface,
                    self.engine.fonts,
                    self.player,
                    self.director.objective_text,
                    coins=self.engine.progression.coins,
                    level_timer=(self.level_timer if self.engine.config.show_timer else None),
                )
                if self.player2 is not None:
                    self.coop.render_p2_hud(ui_surface, self.engine.fonts, self.player2)
                self.dialogue.render(ui_surface, self.engine.fonts)
                if self.level_complete:
                    self._render_complete_overlay(ui_surface)
                elif self.paused:
                    self._render_pause_overlay(ui_surface)
                elif not self._any_player_alive():
                    self._render_defeat_overlay(ui_surface)
                return
            if self.level.blocked_pipe is not None and abs(self.player.box.centerx - self.level.blocked_pipe.centerx) < 55:
                bp = self.level.blocked_pipe
                self.engine.fonts.draw_text(ui_surface, "ТРУБА ЗАБЛОКИРОВАНА", (int(bp.centerx - cx), int(bp.top - 12 - cy)), color=PALETTE["danger"], size=8, bold=True, center=True)
            if self.director.stage == "escape":
                if not self.director.has_jetpack and self.level.jetpack_pickup is not None and self.director.is_near_jetpack():
                    jp = self.level.jetpack_pickup
                    self.engine.fonts.draw_text(ui_surface, f"{self.engine.input.interact_prompt} Ранец", (int(jp.centerx - cx), int(jp.top - 12 - cy)), color=(112, 242, 255), size=8, bold=True, center=True)

        # Level 5 Living Quarter prompts & dramatic red KARKINOS Boss Health Bar!
        if isinstance(self.director, LivingQuarterDirector):
            if self.director.stage == "gate_locked" and self.director.is_near_gate() and self.level.gate_box is not None:
                gb = self.level.gate_box
                self.engine.fonts.draw_text(ui_surface, self.engine.input.interact_prompt, (int(gb.left - 8 - cx), int(gb.top + 38 - cy)), color=PALETTE["text_gold"], size=9, bold=True, center=True)
            kark = self.director.karkinos
            if kark is not None and kark.alive:
                bw = 224
                bpanel = pygame.Rect(VIRTUAL_WIDTH - 230, boss_y, bw, 21)
                draw_panel(ui_surface, bpanel, bg=(28, 10, 12), border=(232, 62, 54), alpha=236)
                self.engine.fonts.draw_text(
                    ui_surface,
                    f"KARKINOS  {kark.hp}/{kark.max_hp} HP",
                    (bpanel.centerx, bpanel.y + 4),
                    color=(255, 242, 236),
                    size=8,
                    bold=True,
                    center=True,
                )
                bar = pygame.Rect((bpanel.x + 8) * UI_SCALE, (bpanel.y + 13) * UI_SCALE, (bw - 16) * UI_SCALE, 5 * UI_SCALE)
                pygame.draw.rect(ui_surface, (48, 12, 14), bar)
                fw = int(bar.w * max(0.0, kark.hp / max(1, kark.max_hp)))
                if fw > 0:
                    pygame.draw.rect(ui_surface, (218, 36, 34), (bar.x, bar.y, fw, bar.h))
                    pygame.draw.line(ui_surface, (255, 164, 118), (bar.x, bar.y), (bar.x + fw - 1, bar.y), 2)
                pygame.draw.rect(ui_surface, PALETTE["panel_gold"], bar, 1)

                # Claw attack warnings & x2 punish indicator!
                cl_cx = int(kark.claw_x + kark.claw_w * 0.5 - cx)
                cl_ty = int(kark.claw_y - 12 - cy)
                if kark.state == "slam_windup":
                    self.engine.fonts.draw_text(ui_surface, "КЛЕШНЯ!", (cl_cx, cl_ty), color=PALETTE["danger"], size=9, bold=True, center=True)
                elif kark.state == "sweep_windup":
                    self.engine.fonts.draw_text(ui_surface, "ВЗМАХ [S]", (cl_cx, cl_ty), color=PALETTE["danger"], size=9, bold=True, center=True)
                elif kark.state == "claw_return":
                    self.engine.fonts.draw_text(ui_surface, "ВОЗВРАТ [S]", (cl_cx, cl_ty), color=PALETTE["danger"], size=9, bold=True, center=True)
                if kark.shockwave_charging:
                    self.engine.fonts.draw_text(
                        ui_surface,
                        "ВОЛНА!",
                        (int(kark.box.centerx - cx), int(kark.y - 12 - cy)),
                        color=(255, 198, 72),
                        size=9,
                        bold=True,
                        center=True,
                    )

        # Farm pickup / deposit prompts!
        if isinstance(self.director, FarmDirector) and self.director.stage == "harvest" and not self.dialogue.active:
            nf = self.director.nearest_fruit()
            if nf is not None:
                self.engine.fonts.draw_text(ui_surface, self.engine.input.interact_prompt, (int(nf.x + 8 - cx), int(nf.y - 12 - cy)), color=(236, 174, 255), size=9, bold=True, center=True)
            elif self.director.carrying_fruit and self.director.is_near_crate() and self.level.crate_box is not None:
                cb = self.level.crate_box
                self.engine.fonts.draw_text(ui_surface, self.engine.input.interact_prompt, (int(cb.centerx - cx), int(cb.top - 12 - cy)), color=PALETTE["text_gold"], size=9, bold=True, center=True)
        if isinstance(self.director, FarmDirector) and self.director.farmer_captured and self.level.farmer_x is not None:
            self.engine.fonts.draw_text(ui_surface, "В ПЛЕНУ!", (int(self.level.farmer_x - cx), int(self.level.ground_y - 58 - cy)), color=(255, 168, 92), size=8, bold=True, center=True)

        if any(isinstance(e, RoboRat) and e.is_latched for e in self.director.enemies):
            self.engine.fonts.draw_text(ui_surface, "СХВАЧЕН! УБЕЙ КРЫСУ!", (int(self.player.box.centerx - cx), int(self.player.y - 18 - cy)), color=PALETTE["danger"], size=8, bold=True, center=True)

        # Level 8 & 11 Vine climb prompt (shows for P1 OR P2!)
        active_ui_vines = (
            self.director.active_vines() if isinstance(self.director, HiddenVillageDirector) else self.level.vines
        )
        if active_ui_vines and not self.dialogue.active:
            for lp in self._living_players():
                if lp.is_climbing:
                    continue
                for v in active_ui_vines:
                    if abs(lp.box.centerx - v.x) <= 20.0 and v.top_y - 34.0 <= lp.box.bottom <= v.bottom_y + 10.0:
                        vx_ui = int(v.x - cx)
                        vy_ui = int(lp.y - 14 - cy)
                        self.engine.fonts.draw_text(ui_surface, "[W/S] Лиана", (vx_ui, vy_ui), color=(112, 248, 224), size=7, bold=True, center=True)
                        break

        # Level 11 (The hidden village) contextual UI prompts & bridge repair progress bar!
        if isinstance(self.director, HiddenVillageDirector) and not self.dialogue.active:
            if self.director.stage == "portal_open" and self.director.is_near_forest_portal() and self.level.portal_forest_box is not None:
                pb = self.level.portal_forest_box
                self.engine.fonts.draw_text(ui_surface, "[E] Войти в портал", (int(pb.centerx - cx), int(pb.top - 10 - cy)), color=(112, 252, 255), size=8, bold=True, center=True)
            elif self.director.stage == "village_return" and self.director.is_near_village_portal() and self.level.portal_village_box is not None:
                pb = self.level.portal_village_box
                self.engine.fonts.draw_text(ui_surface, "[E] Вернуться в лес", (int(pb.centerx - cx), int(pb.top - 10 - cy)), color=(112, 252, 255), size=8, bold=True, center=True)
            elif self.director.stage == "feast_eat":
                self.engine.fonts.draw_text(ui_surface, "Королевский ужин...", (int(self.player.box.centerx - cx), int(self.player.y - 16 - cy)), color=(255, 228, 118), size=8, bold=True, center=True)
            elif self.director.stage == "repair_bridge" and self.director.is_near_broken_bridge() and self.level.forest_bridge is not None:
                fb = self.level.forest_bridge
                bx, by = int(fb.x0 - cx), int(fb.y - 26 - cy)
                self.engine.fonts.draw_text(ui_surface, "[Зажми E] Починить мост", (bx, by - 8), color=PALETTE["vic_green"], size=8, bold=True, center=True)
                bar_r = pygame.Rect((bx - 30) * UI_SCALE, (by + 2) * UI_SCALE, 60 * UI_SCALE, 5 * UI_SCALE)
                pygame.draw.rect(ui_surface, (18, 24, 22), bar_r)
                fw = int(bar_r.w * self.director.bridge_repair_progress)
                if fw > 0:
                    pygame.draw.rect(ui_surface, PALETTE["vic_green"], (bar_r.x, bar_r.y, fw, bar_r.h))
                pygame.draw.rect(ui_surface, PALETTE["panel_gold"], bar_r, 2)
            elif self.director.stage == "forest_exit":
                ex = int(2360 - cx)
                if 0 <= ex <= VIRTUAL_WIDTH + 20:
                    bob = int(math.sin(self.time * 5.0) * 2)
                    self.engine.fonts.draw_text(ui_surface, "ВГЛУБЬ ЛЕСА ->", (ex, int(self.level.ground_y - 44 + bob - cy)), color=(112, 248, 224), size=9, bold=True, center=True)

        if any(isinstance(e, CarnivorousTreeEnemy) and e.is_grabbing for e in self.director.enemies):
            self.engine.fonts.draw_text(ui_surface, "СХВАЧЕН ДЕРЕВОМ! БЕЙ ЕГО!", (int(self.player.box.centerx - cx), int(self.player.y - 20 - cy)), color=(255, 112, 138), size=8, bold=True, center=True)

        if isinstance(self.director, ForestGladeDirector):
            if self.director.stage == "walk_exit":
                ex = int(2415 - cx)
                if 0 <= ex <= VIRTUAL_WIDTH + 20:
                    bob = int(math.sin(self.time * 5.0) * 2)
                    self.engine.fonts.draw_text(ui_surface, "ВГЛУБЬ ЛЕСА ->", (ex, int(self.level.ground_y - 44 + bob - cy)), color=(112, 248, 224), size=9, bold=True, center=True)
            if self.director.vell_captive_state == "captured" and self.level.vell_captive_x is not None:
                self.engine.fonts.draw_text(ui_surface, "ВЕЛЛ В ПЛЕНУ!", (int(self.level.vell_captive_x - cx), int(self.level.ground_y - 58 - cy)), color=(164, 246, 255), size=8, bold=True, center=True)
            vell = self.director.vell
            if vell is not None and vell.alive and not vell.defeated and self.director.stage == "vell_fight":
                bw = 216
                bpanel = pygame.Rect(VIRTUAL_WIDTH - 222, boss_y, bw, 21)
                draw_panel(ui_surface, bpanel, bg=(14, 18, 32), border=(72, 232, 216), alpha=236)
                self.engine.fonts.draw_text(
                    ui_surface,
                    f"ВЕЛЛ  {vell.hp}/{vell.max_hp} HP",
                    (bpanel.centerx, bpanel.y + 4),
                    color=(172, 250, 244),
                    size=8,
                    bold=True,
                    center=True,
                )
                bar = pygame.Rect((bpanel.x + 8) * UI_SCALE, (bpanel.y + 13) * UI_SCALE, (bw - 16) * UI_SCALE, 5 * UI_SCALE)
                pygame.draw.rect(ui_surface, (24, 34, 52), bar)
                fw = int(bar.w * max(0.0, vell.hp / max(1, vell.max_hp)))
                if fw > 0:
                    pygame.draw.rect(ui_surface, (52, 218, 198), (bar.x, bar.y, fw, bar.h))
                    pygame.draw.line(ui_surface, (238, 255, 168), (bar.x, bar.y), (bar.x + fw - 1, bar.y), 2)
                pygame.draw.rect(ui_surface, PALETTE["panel_gold"], bar, 1)
                if vell.state == "shoot_windup":
                    self.engine.fonts.draw_text(ui_surface, "СТРЕЛА!", (int(vell.box.centerx - cx), int(vell.y - 16 - cy)), color=(255, 232, 108), size=8, bold=True, center=True)
                if self.player.can_see_weak_spots:
                    ws = vell.weak_spot_box()
                    tag = "ГОЛОВА +5" if vell.weak_spot_zone == "head" else "СПИНА +5"
                    self.engine.fonts.draw_text(ui_surface, tag, (int(ws.centerx - cx), int(vell.y - 26 - cy)), color=PALETTE["vic_green"], size=7, bold=True, center=True)

        # Level 6 & 7 In-World Shop price tags, floating item info card & Backvit cashier prompt!
        if isinstance(self.director, (ShopDirector, BridgeDirector)) and self._shop_facade_alpha < 140.0 and not self.dialogue.active:
            self._render_shop_world_ui(ui_surface, cx, cy)

        # Level 7 Bridge Toll Gate prompts & Epic PIGGY BANK BOSS Health Bar + attack telegraphs!
        if isinstance(self.director, BridgeDirector):
            gb = self.level.bridge_gate_box
            if gb is not None and not self.director.gate_open:
                gx = int(gb.centerx - cx)
                if -20 <= gx <= VIRTUAL_WIDTH + 20:
                    self.engine.fonts.draw_text(ui_surface, "100 МОНЕТ", (gx, int(gb.top - 10 - cy)), color=(255, 224, 92), size=8, bold=True, center=True)
                    if self.director.stage == "pay_gate" and self.director.is_near_toll_gate():
                        can_pay = self.engine.progression.coins >= self.director.TOLL_COST
                        lbl = "[E] Оплатить 100 монет" if can_pay else f"Нужно 100 монет ({self.engine.progression.coins}/100)"
                        self.engine.fonts.draw_text(ui_surface, lbl, (gx, int(gb.top + 32 - cy)), color=PALETTE["vic_green"] if can_pay else PALETTE["danger"], size=8, bold=True, center=True)
            elif self.director.stage == "cross_bridge" and gb is not None:
                gx = int(gb.right + 48 - cx)
                if 0 <= gx <= VIRTUAL_WIDTH:
                    self.engine.fonts.draw_text(ui_surface, "В ЛЕС ->", (gx, int(self.level.ground_y - 36 - cy)), color=(138, 255, 164), size=9, bold=True, center=True)

            pig = self.director.piggy
            if pig is not None and pig.alive:
                bw = 232
                bpanel = pygame.Rect(VIRTUAL_WIDTH - 238, boss_y, bw, 21)
                draw_panel(ui_surface, bpanel, bg=(24, 14, 30), border=(246, 198, 72), alpha=238)
                self.engine.fonts.draw_text(
                    ui_surface,
                    f"КОПИЛКА-МОНСТР  {pig.hp}/{pig.max_hp} HP",
                    (bpanel.centerx, bpanel.y + 4),
                    color=(255, 234, 138),
                    size=8,
                    bold=True,
                    center=True,
                )
                bar = pygame.Rect((bpanel.x + 8) * UI_SCALE, (bpanel.y + 13) * UI_SCALE, (bw - 16) * UI_SCALE, 5 * UI_SCALE)
                pygame.draw.rect(ui_surface, (42, 22, 48), bar)
                fw = int(bar.w * max(0.0, pig.hp / max(1, pig.max_hp)))
                if fw > 0:
                    pygame.draw.rect(ui_surface, (238, 152, 38), (bar.x, bar.y, fw, bar.h))
                    pygame.draw.line(ui_surface, (255, 236, 144), (bar.x, bar.y), (bar.x + fw - 1, bar.y), 2)
                pygame.draw.rect(ui_surface, PALETTE["panel_gold"], bar, 1)

                px_b = int(pig.box.centerx - cx)
                py_b = int(pig.y - 12 - cy)
                if pig.state == "slam_windup":
                    self.engine.fonts.draw_text(ui_surface, "СВЕРХУ! 50 HP", (px_b, py_b), color=PALETTE["danger"], size=9, bold=True, center=True)
                elif pig.state == "whip_windup":
                    wx_t = int(pig.whip_hitbox().centerx - cx)
                    self.engine.fonts.draw_text(ui_surface, "ЩУПАЛЬЦЕ! 25 HP", (wx_t, int(self.level.ground_y - 44 - cy)), color=(238, 138, 255), size=8, bold=True, center=True)

        # Level 10 Unknown location: Chupacabra overhead taunt / apology callout!
        if isinstance(self.director, UnknownLocationDirector) and self.director.chupa.visible and not self.dialogue.active:
            ch = self.director.chupa
            chx = int(ch.box.centerx - cx)
            chy = int(ch.y - 12 - cy)
            if -24 <= chx <= VIRTUAL_WIDTH + 24:
                if ch.state in ("chase", "cornered"):
                    tag = "МЕЧ МОЙ!" if ch.has_stolen_sword else "ДОГОНИ!"
                    self.engine.fonts.draw_text(ui_surface, tag, (chx, chy), color=(255, 112, 134), size=8, bold=True, center=True)
                elif ch.state == "flee_away":
                    self.engine.fonts.draw_text(ui_surface, "ПРОСТИ!!", (chx, chy), color=(112, 248, 224), size=8, bold=True, center=True)

        if self.backvit.visible and any(self.backvit.is_player_near(lp.box) for lp in self._living_players()) and not self.dialogue.active and not isinstance(self.director, (ShopDirector, BridgeDirector)):
            prompt = "[E] Спарринг" if self.director.exit_pipe_active else "[E] Баквит"
            self.engine.fonts.draw_text(ui_surface, prompt, (int(self.backvit.box.centerx - cx), int(self.backvit.y - 12 - cy)), color=PALETTE["text_gold"], size=8, bold=True, center=True)

        if self.player.is_petrified and self.player.alive:
            self.engine.fonts.draw_text(
                ui_surface,
                f"КАМЕНЬ ({self.player.petrified_timer:.1f}с)",
                (int(self.player.box.centerx - cx), int(self.player.y - 18 - cy)),
                color=(214, 220, 232),
                size=8,
                bold=True,
                center=True,
            )
        elif self.player.is_time_frozen and self.player.alive:
            self.engine.fonts.draw_text(
                ui_surface,
                f"ВРЕМЯ СТОП ({self.player.time_freeze_timer:.1f}с)",
                (int(self.player.box.centerx - cx), int(self.player.y - 18 - cy)),
                color=(252, 222, 86),
                size=8,
                bold=True,
                center=True,
            )
        elif self.player.is_guitar_levitated and self.player.alive:
            self.engine.fonts.draw_text(
                ui_surface,
                f"ЛЕВИТАЦИЯ ({self.player.guitar_levitate_timer:.1f}с)",
                (int(self.player.box.centerx - cx), int(self.player.y - 18 - cy)),
                color=(112, 255, 168),
                size=8,
                bold=True,
                center=True,
            )
        elif self.player.is_cable_snared and self.player.alive:
            hits_done = 0
            if isinstance(self.director, ThroneRoomDirector):
                for cb in self.director.cables:
                    if cb.holding_player:
                        hits_done = cb.break_hits
                        break
            self.engine.fonts.draw_text(
                ui_surface,
                f"СХВАЧЕН! Бей ({hits_done}/2)",
                (int(self.player.box.centerx - cx), int(self.player.y - 18 - cy)),
                color=(74, 242, 232),
                size=7,
                bold=True,
                center=True,
            )

        # Level 13 Boss Health Bar & 4-Arm Attack Telegraphs!
        if isinstance(self.director, ThroneRoomDirector):
            mb = self.director.mourgarth
            if mb is not None and mb.alive:
                bw = 236
                bpanel = pygame.Rect(VIRTUAL_WIDTH - 242, boss_y, bw, 22)
                b_border = (255, 76, 62) if mb.hp < 200 else ((74, 242, 228) if mb.hp < 300 else (164, 92, 226))
                draw_panel(ui_surface, bpanel, bg=(10, 16, 26), border=b_border, alpha=240)
                phase_tag = "Ф3" if mb.hp < 200 else ("Ф2" if mb.hp < 300 else "Ф1")
                self.engine.fonts.draw_text(
                    ui_surface,
                    f"МОРГАРТ ({phase_tag})  {mb.hp}/{mb.max_hp} HP",
                    (bpanel.centerx, bpanel.y + 4),
                    color=(172, 250, 246),
                    size=8,
                    bold=True,
                    center=True,
                )
                bar = pygame.Rect((bpanel.x + 8) * UI_SCALE, (bpanel.y + 14) * UI_SCALE, (bw - 16) * UI_SCALE, 5 * UI_SCALE)
                pygame.draw.rect(ui_surface, (16, 24, 36), bar)
                fw = int(bar.w * max(0.0, mb.hp / max(1, mb.max_hp)))
                if fw > 0:
                    fill_c = (242, 62, 58) if mb.hp < 200 else ((42, 212, 206) if mb.hp < 300 else (138, 62, 214))
                    pygame.draw.rect(ui_surface, fill_c, (bar.x, bar.y, fw, bar.h))
                    pygame.draw.line(ui_surface, (226, 252, 255), (bar.x, bar.y), (bar.x + fw - 1, bar.y), 2)
                pygame.draw.rect(ui_surface, PALETTE["panel_gold"], bar, 1)
                if mb.state == "arm_windup":
                    self.engine.fonts.draw_text(
                        ui_surface,
                        "4 РУКИ! 50 HP!",
                        (int(mb.box.centerx - cx), int(mb.y - 12 - cy)),
                        color=(255, 92, 74),
                        size=8,
                        bold=True,
                        center=True,
                    )

        # Level 12 Boss Health Bar & Attack Telegraphs!
        if isinstance(self.director, LevelEditorDirector):
            st = self.director.stalker
            if st is not None and st.alive:
                bw = 232
                bpanel = pygame.Rect(VIRTUAL_WIDTH - 238, boss_y, bw, 21)
                draw_panel(ui_surface, bpanel, bg=(26, 10, 22), border=(252, 42, 128), alpha=238)
                self.engine.fonts.draw_text(
                    ui_surface,
                    f"ОКАМЕНЯЮЩИЙ МОНСТР  {st.hp}/{st.max_hp} HP",
                    (bpanel.centerx, bpanel.y + 4),
                    color=(255, 206, 228),
                    size=8,
                    bold=True,
                    center=True,
                )
                bar = pygame.Rect((bpanel.x + 8) * UI_SCALE, (bpanel.y + 13) * UI_SCALE, (bw - 16) * UI_SCALE, 5 * UI_SCALE)
                pygame.draw.rect(ui_surface, (46, 14, 34), bar)
                fw = int(bar.w * max(0.0, st.hp / max(1, st.max_hp)))
                if fw > 0:
                    pygame.draw.rect(ui_surface, (242, 36, 118), (bar.x, bar.y, fw, bar.h))
                    pygame.draw.line(ui_surface, (255, 168, 214), (bar.x, bar.y), (bar.x + fw - 1, bar.y), 2)
                pygame.draw.rect(ui_surface, PALETTE["panel_gold"], bar, 1)
                sx_b = int(st.box.centerx - cx)
                sy_b = int(st.y - 14 - cy)
                if st.state == "tentacle_windup":
                    self.engine.fonts.draw_text(ui_surface, "ЩУПАЛЬЦА! 25 HP", (sx_b, sy_b), color=(255, 86, 98), size=8, bold=True, center=True)
                elif st.state == "eye_windup":
                    self.engine.fonts.draw_text(ui_surface, "ВЗГЛЯД! ОКАМЕНЕНИЕ!", (sx_b, sy_b), color=(255, 112, 208), size=8, bold=True, center=True)

        # Level 14 Boss Health & 50 HP Shield Bar (Mourgarth Armed with 4 Hero Weapons!)
        if isinstance(self.director, MourgarthLairDirector) and self.director.zone == "upper":
            ma = self.director.mourgarth
            if ma is not None and ma.alive:
                bw = 236
                bpanel = pygame.Rect(VIRTUAL_WIDTH - 242, boss_y, bw, 27)
                draw_panel(ui_surface, bpanel, bg=(18, 12, 28), border=(246, 92, 92), alpha=240)
                w_lbl = {"crossbow": "АРБАЛЕТ", "staff": "ПОСОХ", "shield": "ЩИТ", "wand": "ЖЕЗЛ"}.get(ma.active_weapon, "4 ОРУЖИЯ")
                sh_txt = f" • Щит {ma.shield_hp}/{ma.max_shield_hp}" if ma.shield_hp > 0 else ""
                self.engine.fonts.draw_text(
                    ui_surface,
                    f"МОРГАРТ ({w_lbl}){sh_txt}  {ma.hp}/{ma.max_hp}",
                    (bpanel.centerx, bpanel.y + 4),
                    color=(255, 214, 152),
                    size=7,
                    bold=True,
                    center=True,
                )
                bar = pygame.Rect((bpanel.x + 8) * UI_SCALE, (bpanel.y + 14) * UI_SCALE, (bw - 16) * UI_SCALE, 5 * UI_SCALE)
                pygame.draw.rect(ui_surface, (30, 14, 24), bar)
                fw = int(bar.w * max(0.0, ma.hp / max(1, ma.max_hp)))
                if fw > 0:
                    pygame.draw.rect(ui_surface, (232, 54, 78), (bar.x, bar.y, fw, bar.h))
                    pygame.draw.line(ui_surface, (255, 198, 134), (bar.x, bar.y), (bar.x + fw - 1, bar.y), 2)
                pygame.draw.rect(ui_surface, PALETTE["panel_gold"], bar, 1)
                if ma.shield_hp > 0:
                    sbar = pygame.Rect((bpanel.x + 8) * UI_SCALE, (bpanel.y + 21) * UI_SCALE, (bw - 16) * UI_SCALE, 3 * UI_SCALE)
                    pygame.draw.rect(ui_surface, (36, 18, 22), sbar)
                    sw = int(sbar.w * (ma.shield_hp / max(1, ma.max_shield_hp)))
                    if sw > 0:
                        pygame.draw.rect(ui_surface, PALETTE["shield_art"], (sbar.x, sbar.y, sw, sbar.h))

        # Level 15 Boss Health Bar (Holographic TV-Monster — immune to all projectiles!)
        if isinstance(self.director, CommunicationTowerDirector) and self.director.boss is not None and self.director.boss.alive:
            tvb = self.director.boss
            bw = 236
            bpanel = pygame.Rect(VIRTUAL_WIDTH - 242, boss_y, bw, 24)
            draw_panel(ui_surface, bpanel, bg=(12, 22, 30), border=(86, 238, 248), alpha=240)
            self.engine.fonts.draw_text(
                ui_surface,
                f"ТВ-МОНСТР (ИММУН. К СНАРЯДАМ)  {tvb.hp}/{tvb.max_hp}",
                (bpanel.centerx, bpanel.y + 4),
                color=(168, 252, 255),
                size=7,
                bold=True,
                center=True,
            )
            bar = pygame.Rect((bpanel.x + 8) * UI_SCALE, (bpanel.y + 14) * UI_SCALE, (bw - 16) * UI_SCALE, 5 * UI_SCALE)
            pygame.draw.rect(ui_surface, (16, 30, 38), bar)
            fw = int(bar.w * max(0.0, tvb.hp / max(1, tvb.max_hp)))
            if fw > 0:
                pygame.draw.rect(ui_surface, (58, 228, 238), (bar.x, bar.y, fw, bar.h))
                pygame.draw.line(ui_surface, (206, 255, 255), (bar.x, bar.y), (bar.x + fw - 1, bar.y), 2)
            pygame.draw.rect(ui_surface, PALETTE["panel_gold"], bar, 1)

        # Level 16 Fuel Mine prompts, Refuel bar, Panoramic Ride banner & Scorpion Boss HP Bar!
        if isinstance(self.director, FuelMineDirector):
            fm = self.director
            if fm.ride_panorama_active:
                bar_rect = pygame.Rect(68, VIRTUAL_HEIGHT - 42, VIRTUAL_WIDTH - 136, 22)
                draw_panel(ui_surface, bar_rect, bg=(10, 22, 28), border=(76, 244, 234), alpha=230)
                self.engine.fonts.draw_text(
                    ui_surface,
                    fm.ride_label,
                    (bar_rect.centerx, bar_rect.y + 4),
                    color=(172, 255, 248),
                    size=7,
                    bold=True,
                    center=True,
                )
                pb = pygame.Rect((bar_rect.x + 12) * UI_SCALE, (bar_rect.y + 14) * UI_SCALE, (bar_rect.w - 24) * UI_SCALE, 4 * UI_SCALE)
                pygame.draw.rect(ui_surface, (16, 36, 42), pb)
                pw = int(pb.w * max(0.0, min(1.0, fm.ride_panorama_t)))
                if pw > 0:
                    pygame.draw.rect(ui_surface, (72, 244, 236), (pb.x, pb.y, pw, pb.h))
                pygame.draw.rect(ui_surface, PALETTE["panel_gold"], pb, 1)
            else:
                if isinstance(fm, FilhdorDirector) and fm.is_near_scrap_aircraft():
                    self.engine.fonts.draw_text(
                        ui_surface,
                        f"{self.engine.input.interact_prompt} Сесть в транспорт",
                        (int(fm.scrap_aircraft_x + 36 - cx), int(fm.scrap_aircraft_y - 14 - cy)),
                        color=(96, 250, 240),
                        size=8,
                        bold=True,
                        center=True,
                    )
                if fm.zone == "surface" and self.level.aircraft_box is not None and fm.is_near_aircraft() and fm.stage in ("surface_explore", "refuel_aircraft"):
                    ab = self.level.aircraft_box
                    ax, ay = int(ab.centerx - cx), int(ab.top - 14 - cy)
                    if fm.fuel < 100:
                        self.engine.fonts.draw_text(ui_surface, "[E] Нужны 100 ед. топлива из шахты!", (ax, ay), color=(255, 198, 96), size=8, bold=True, center=True)
                    elif not fm.aircraft_fueled:
                        self.engine.fonts.draw_text(ui_surface, "[Зажми E] Заправить аппарат!", (ax, ay - 8), color=(96, 250, 240), size=8, bold=True, center=True)
                        bar_r = pygame.Rect((ax - 30) * UI_SCALE, (ay + 2) * UI_SCALE, 60 * UI_SCALE, 5 * UI_SCALE)
                        pygame.draw.rect(ui_surface, (14, 24, 28), bar_r)
                        fw = int(bar_r.w * fm.refuel_progress)
                        if fw > 0:
                            pygame.draw.rect(ui_surface, (76, 244, 234), (bar_r.x, bar_r.y, fw, bar_r.h))
                        pygame.draw.rect(ui_surface, PALETTE["panel_gold"], bar_r, 2)
                if fm.is_near_cart():
                    if fm.zone == "surface" and fm.stage == "surface_explore":
                        self.engine.fonts.draw_text(ui_surface, "[E] Спуститься в шахту", (int(fm.cart_x + 24 - cx), int(fm.cart_y - 14 - cy)), color=(96, 250, 240), size=8, bold=True, center=True)
                    elif fm.zone == "cavern" and fm.stage == "cavern_cleared":
                        self.engine.fonts.draw_text(ui_surface, "[E] Ехать в деревню шахтёров", (int(fm.cart_x + 24 - cx), int(fm.cart_y - 14 - cy)), color=(96, 250, 240), size=8, bold=True, center=True)
                    elif fm.zone == "village" and fm.stage == "village_return":
                        self.engine.fonts.draw_text(ui_surface, "[E] Подняться на поверхность", (int(fm.cart_x + 24 - cx), int(fm.cart_y - 14 - cy)), color=(96, 250, 240), size=8, bold=True, center=True)
                if fm.zone == "cavern" and fm.scorpion is not None and fm.scorpion.alive:
                    sc = fm.scorpion
                    bw = 236
                    bpanel = pygame.Rect(VIRTUAL_WIDTH - 242, boss_y, bw, 24)
                    draw_panel(ui_surface, bpanel, bg=(10, 24, 28), border=(76, 244, 234), alpha=240)
                    self.engine.fonts.draw_text(
                        ui_surface,
                        f"БИРЮЗОВЫЙ СКОРПИОН  {sc.hp}/{sc.max_hp}",
                        (bpanel.centerx, bpanel.y + 4),
                        color=(168, 255, 246),
                        size=7,
                        bold=True,
                        center=True,
                    )
                    bar = pygame.Rect((bpanel.x + 8) * UI_SCALE, (bpanel.y + 14) * UI_SCALE, (bw - 16) * UI_SCALE, 5 * UI_SCALE)
                    pygame.draw.rect(ui_surface, (14, 34, 38), bar)
                    fw = int(bar.w * max(0.0, sc.hp / max(1, sc.max_hp)))
                    if fw > 0:
                        pygame.draw.rect(ui_surface, (52, 224, 214), (bar.x, bar.y, fw, bar.h))
                        pygame.draw.line(ui_surface, (206, 255, 252), (bar.x, bar.y), (bar.x + fw - 1, bar.y), 2)
                    pygame.draw.rect(ui_surface, PALETTE["panel_gold"], bar, 1)
                if isinstance(fm, FilhdorDirector) and fm.zone == "village" and fm.chupa_thief is not None and fm.stage == "village_chupa_fight" and fm.chupa_thief.alive:
                    ch = fm.chupa_thief
                    bw = 216
                    bpanel = pygame.Rect(VIRTUAL_WIDTH - 222, boss_y, bw, 24)
                    draw_panel(ui_surface, bpanel, bg=(24, 14, 32), border=(216, 134, 252), alpha=240)
                    self.engine.fonts.draw_text(
                        ui_surface,
                        f"ЧУПАКАБРА (С КРИПОМ)  {ch.hp}/{ch.max_hp}",
                        (bpanel.centerx, bpanel.y + 4),
                        color=(244, 206, 255),
                        size=7,
                        bold=True,
                        center=True,
                    )
                    bar = pygame.Rect((bpanel.x + 8) * UI_SCALE, (bpanel.y + 14) * UI_SCALE, (bw - 16) * UI_SCALE, 5 * UI_SCALE)
                    pygame.draw.rect(ui_surface, (34, 18, 42), bar)
                    fw = int(bar.w * max(0.0, ch.hp / max(1, ch.max_hp)))
                    if fw > 0:
                        pygame.draw.rect(ui_surface, (198, 96, 244), (bar.x, bar.y, fw, bar.h))
                        pygame.draw.line(ui_surface, (252, 224, 255), (bar.x, bar.y), (bar.x + fw - 1, bar.y), 2)
                    pygame.draw.rect(ui_surface, PALETTE["panel_gold"], bar, 1)

        # Level 17: Trash Monster Boss HP Bar, Machine-gun ammo & Magnet Disarm indicator!
        if isinstance(self.director, EdgeOfMapDirector) and self.director.boss is not None and self.director.boss.alive:
            tm = self.director.boss
            bw = 248
            bpanel = pygame.Rect(VIRTUAL_WIDTH - 254, boss_y, bw, 28)
            draw_panel(ui_surface, bpanel, bg=(26, 16, 14), border=(242, 134, 52), alpha=242)
            self.engine.fonts.draw_text(
                ui_surface,
                f"МУСОРОМОНСТР  {tm.hp}/{tm.max_hp}  •  Огнемёт: {tm.fireballs_left}/25",
                (bpanel.centerx, bpanel.y + 4),
                color=(255, 214, 126),
                size=7,
                bold=True,
                center=True,
            )
            bar = pygame.Rect((bpanel.x + 8) * UI_SCALE, (bpanel.y + 15) * UI_SCALE, (bw - 16) * UI_SCALE, 6 * UI_SCALE)
            pygame.draw.rect(ui_surface, (42, 22, 18), bar)
            fw = int(bar.w * max(0.0, tm.hp / max(1, tm.max_hp)))
            if fw > 0:
                pygame.draw.rect(ui_surface, (232, 92, 36), (bar.x, bar.y, fw, bar.h))
                pygame.draw.line(ui_surface, (255, 214, 118), (bar.x, bar.y), (bar.x + fw - 1, bar.y), 2)
            pygame.draw.rect(ui_surface, PALETTE["panel_gold"], bar, 1)
            # Clear boss attack telegraphs above head!
            t_tx = int(tm.box.centerx - cx)
            t_ty = int(tm.y - 16 - cy)
            if tm.state == "charge_windup":
                self.engine.fonts.draw_text(ui_surface, "ТАРАН НА КОЛЁСАХ!", (t_tx, t_ty), color=(255, 168, 52), size=9, bold=True, center=True)
            elif tm.state == "fire_windup":
                self.engine.fonts.draw_text(ui_surface, "ОЧЕРЕДЬ! ЗА УКРЫТИЕ [S]!", (t_tx, t_ty), color=(255, 96, 52), size=9, bold=True, center=True)
            elif tm.state == "magnet_windup":
                self.engine.fonts.draw_text(ui_surface, "МАГНИТ ОРУЖИЯ!", (t_tx, t_ty), color=(112, 212, 255), size=9, bold=True, center=True)
            # Crisp crouch prompt when a standing hero steps behind a scrap barricade during the boss fight!
            for cov in self.level.junk_covers:
                if any(
                    not lp.is_crouching and abs(lp.box.centerx - cov.centerx) <= cov.w * 0.5 + 22.0
                    for lp in self._living_players()
                ):
                    self.engine.fonts.draw_text(
                        ui_surface,
                        "[S] Укрыться",
                        (int(cov.centerx - cx), int(cov.top - 10 - cy)),
                        color=(255, 224, 112),
                        size=7,
                        bold=True,
                        center=True,
                    )
            if self.player.is_weapon_disarmed:
                self.engine.fonts.draw_text(
                    ui_surface,
                    "ОРУЖИЕ ПРИТЯНУТО МАГНИТОМ!",
                    (VIRTUAL_WIDTH // 2, 78),
                    color=(132, 224, 255),
                    size=8,
                    bold=True,
                    center=True,
                )

        # Level 18 (Petersburg) & Level 20 (Mothership) — Elite 3x Crimson Morgart Robot++ Duel Header Bar!
        if isinstance(self.director, (PetersburgDirector, MothershipDirector)) and self.director.crimson_robot is not None and self.director.crimson_robot.alive:
            cr = self.director.crimson_robot
            bw = 250
            bpanel = pygame.Rect(VIRTUAL_WIDTH - 256, boss_y, bw, 32)
            draw_panel(ui_surface, bpanel, bg=(26, 14, 18), border=(242, 54, 68), alpha=242)
            sh_lbl = f" • Щит {cr.shield_hp}/{cr.max_shield_hp}" if cr.shield_hp > 0 else " • ЩИТ СЛОМАН"
            self.engine.fonts.draw_text(
                ui_surface,
                f"КРАСНЫЙ РОБОТ++  {cr.hp}/{cr.max_hp}{sh_lbl}",
                (bpanel.centerx, bpanel.y + 4),
                color=(255, 198, 202),
                size=7,
                bold=True,
                center=True,
            )
            bar = pygame.Rect((bpanel.x + 8) * UI_SCALE, (bpanel.y + 15) * UI_SCALE, (bw - 16) * UI_SCALE, 5 * UI_SCALE)
            pygame.draw.rect(ui_surface, (44, 16, 20), bar)
            fw = int(bar.w * max(0.0, cr.hp / max(1, cr.max_hp)))
            if fw > 0:
                pygame.draw.rect(ui_surface, (232, 42, 58), (bar.x, bar.y, fw, bar.h))
                pygame.draw.line(ui_surface, (255, 168, 174), (bar.x, bar.y), (bar.x + fw - 1, bar.y), 2)
            pygame.draw.rect(ui_surface, (242, 112, 122), bar, 1)
            if cr.shield_hp > 0:
                sbar = pygame.Rect((bpanel.x + 8) * UI_SCALE, (bpanel.y + 22) * UI_SCALE, (bw - 16) * UI_SCALE, 4 * UI_SCALE)
                pygame.draw.rect(ui_surface, (36, 14, 18), sbar)
                sw = int(sbar.w * max(0.0, cr.shield_hp / max(1, cr.max_shield_hp)))
                if sw > 0:
                    pygame.draw.rect(ui_surface, (255, 76, 86), (sbar.x, sbar.y, sw, sbar.h))
                pygame.draw.rect(ui_surface, (255, 188, 194), sbar, 1)

        # Level 19 & Level 22: Classic Level 13 Mourgarth Boss + 4 Fireball Robots Header Bar!
        if isinstance(self.director, (ComebackMorgarthDirector, RuinsDirector)) and self.director.mourgarth is not None and self.director.mourgarth.alive:
            mb = self.director.mourgarth
            alive_r = sum(1 for r in self.director.robots if r.alive)
            bw = 252
            bpanel = pygame.Rect(VIRTUAL_WIDTH - 258, boss_y, bw, 28)
            draw_panel(ui_surface, bpanel, bg=(18, 14, 28), border=(58, 242, 228), alpha=242)
            self.engine.fonts.draw_text(
                ui_surface,
                f"МОРГАРТ  {mb.hp}/{mb.max_hp}  •  Роботов: {alive_r}/4",
                (bpanel.centerx, bpanel.y + 4),
                color=(188, 252, 248),
                size=7,
                bold=True,
                center=True,
            )
            bar = pygame.Rect((bpanel.x + 8) * UI_SCALE, (bpanel.y + 15) * UI_SCALE, (bw - 16) * UI_SCALE, 6 * UI_SCALE)
            pygame.draw.rect(ui_surface, (36, 18, 32), bar)
            fw = int(bar.w * max(0.0, mb.hp / max(1, mb.max_hp)))
            if fw > 0:
                pygame.draw.rect(ui_surface, (226, 44, 72), (bar.x, bar.y, fw, bar.h))
                pygame.draw.line(ui_surface, (118, 248, 242), (bar.x, bar.y), (bar.x + fw - 1, bar.y), 2)
            pygame.draw.rect(ui_surface, (92, 232, 224), bar, 1)
        elif isinstance(self.director, RuinsDirector) and self.director.salamander is not None and self.director.salamander.alive and self.director.stage == "salamander_fight":
            sal = self.director.salamander
            bw = 228
            bpanel = pygame.Rect(VIRTUAL_WIDTH - 234, boss_y, bw, 24)
            draw_panel(ui_surface, bpanel, bg=(18, 28, 22), border=(84, 242, 138), alpha=240)
            self.engine.fonts.draw_text(
                ui_surface,
                f"САЛАМАНДРА (×3)  {sal.hp}/{sal.max_hp}",
                (bpanel.centerx, bpanel.y + 4),
                color=(172, 255, 186),
                size=7,
                bold=True,
                center=True,
            )
            bar = pygame.Rect((bpanel.x + 8) * UI_SCALE, (bpanel.y + 14) * UI_SCALE, (bw - 16) * UI_SCALE, 5 * UI_SCALE)
            pygame.draw.rect(ui_surface, (14, 34, 22), bar)
            fw = int(bar.w * max(0.0, sal.hp / max(1, sal.max_hp)))
            if fw > 0:
                pygame.draw.rect(ui_surface, (62, 224, 122), (bar.x, bar.y, fw, bar.h))
            pygame.draw.rect(ui_surface, PALETTE["panel_gold"], bar, 1)
        elif isinstance(self.director, SalamanderPalaceDirector) and self.director.salamander is not None and self.director.salamander.alive and self.director.stage == "boss_fight":
            sal = self.director.salamander
            bw = 248
            bpanel = pygame.Rect(VIRTUAL_WIDTH - 254, boss_y, bw, 28)
            draw_panel(ui_surface, bpanel, bg=(14, 26, 22), border=PALETTE["panel_gold"], accent_top=(76, 248, 152), alpha=244)
            self.engine.fonts.draw_text(
                ui_surface,
                f"БОСС: САЛАМАНДРА (×5)  {sal.hp}/{sal.max_hp} HP",
                (bpanel.centerx, bpanel.y + 5),
                color=(255, 232, 126),
                size=7,
                bold=True,
                center=True,
            )
            bar = pygame.Rect((bpanel.x + 8) * UI_SCALE, (bpanel.y + 16) * UI_SCALE, (bw - 16) * UI_SCALE, 6 * UI_SCALE)
            pygame.draw.rect(ui_surface, (12, 32, 22), bar)
            fw = int(bar.w * max(0.0, sal.hp / max(1, sal.max_hp)))
            if fw > 0:
                pygame.draw.rect(ui_surface, (52, 234, 134), (bar.x, bar.y, fw, bar.h))
                pygame.draw.line(ui_surface, (198, 255, 212), (bar.x, bar.y), (bar.x + fw - 1, bar.y), 2)
            pygame.draw.rect(ui_surface, PALETTE["panel_gold"], bar, 1)

        elif isinstance(self.director, FinalDirector) and self.director.mourgarth is not None and self.director.mourgarth.alive and self.director.stage == "boss_fight":
            fm = self.director.mourgarth
            bw = 266
            bpanel = pygame.Rect(VIRTUAL_WIDTH - 272, boss_y, bw, 32)
            draw_panel(ui_surface, bpanel, bg=(18, 14, 28), border=(112, 224, 255), accent_top=PALETTE["panel_gold"], alpha=244)
            sh_lbl = f" • Щит {fm.shield_hp}/{fm.max_shield_hp}" if fm.shield_hp > 0 else ""
            self.engine.fonts.draw_text(
                ui_surface,
                f"ФИНАЛЬНЫЙ БОСС: МОРГАРТ  {fm.hp}/{fm.max_hp}{sh_lbl}",
                (bpanel.centerx, bpanel.y + 4),
                color=(255, 228, 142),
                size=7,
                bold=True,
                center=True,
            )
            bar = pygame.Rect((bpanel.x + 8) * UI_SCALE, (bpanel.y + 15) * UI_SCALE, (bw - 16) * UI_SCALE, 5 * UI_SCALE)
            pygame.draw.rect(ui_surface, (30, 18, 36), bar)
            fw = int(bar.w * max(0.0, fm.hp / max(1, fm.max_hp)))
            if fw > 0:
                pygame.draw.rect(ui_surface, (196, 52, 118), (bar.x, bar.y, fw, bar.h))
                pygame.draw.line(ui_surface, (255, 198, 224), (bar.x, bar.y), (bar.x + fw - 1, bar.y), 2)
            pygame.draw.rect(ui_surface, PALETTE["panel_gold"], bar, 1)
            if fm.shield_hp > 0:
                sbar = pygame.Rect((bpanel.x + 8) * UI_SCALE, (bpanel.y + 22) * UI_SCALE, (bw - 16) * UI_SCALE, 4 * UI_SCALE)
                pygame.draw.rect(ui_surface, (16, 26, 38), sbar)
                sw = int(sbar.w * max(0.0, fm.shield_hp / max(1, fm.max_shield_hp)))
                if sw > 0:
                    pygame.draw.rect(ui_surface, (76, 224, 255), (sbar.x, sbar.y, sw, sbar.h))
                pygame.draw.rect(ui_surface, (196, 246, 255), sbar, 1)

        elif isinstance(self.director, ShowdownDirector) and self.director.fist_boss is not None and self.director.fist_boss.alive and self.director.stage == "fist_boss_fight":
            fb = self.director.fist_boss
            bw = 264
            bpanel = pygame.Rect(VIRTUAL_WIDTH - 270, boss_y, bw, 28)
            draw_panel(ui_surface, bpanel, bg=(24, 14, 18), border=(255, 92, 68), accent_top=PALETTE["panel_gold"], alpha=244)
            self.engine.fonts.draw_text(
                ui_surface,
                f"ГИГАНТСКИЙ РОБОТ  {fb.hp}/{fb.max_hp} HP  •  БЕЙ ПО КУЛАКАМ!",
                (bpanel.centerx, bpanel.y + 5),
                color=(255, 226, 138),
                size=7,
                bold=True,
                center=True,
            )
            bar = pygame.Rect((bpanel.x + 8) * UI_SCALE, (bpanel.y + 16) * UI_SCALE, (bw - 16) * UI_SCALE, 6 * UI_SCALE)
            pygame.draw.rect(ui_surface, (36, 16, 18), bar)
            fw = int(bar.w * max(0.0, fb.hp / max(1, fb.max_hp)))
            if fw > 0:
                pygame.draw.rect(ui_surface, (238, 66, 56), (bar.x, bar.y, fw, bar.h))
                pygame.draw.line(ui_surface, (255, 212, 126), (bar.x, bar.y), (bar.x + fw - 1, bar.y), 2)
            pygame.draw.rect(ui_surface, PALETTE["panel_gold"], bar, 1)
        if isinstance(self.director, ShowdownDirector) and self.player.vic_exo_unlocked and not self.player.vic_exo_active and self.player.alive:
            self.engine.fonts.draw_text(
                ui_surface,
                f"{self.engine.input.interact_prompt} Активировать Экзоскелет (×2)",
                (int(self.player.box.centerx - cx), int(self.player.y - 18 - cy)),
                color=(122, 255, 168),
                size=8,
                bold=True,
                center=True,
            )

        # Level 20 Mothership: Exoskeleton Repair [E] progress bar on the night scrap island!
        if isinstance(self.director, MothershipDirector) and self.director.stage == "repair_exo":
            md = self.director
            ex_s = int(md.exo_x + 29 - cx)
            ey_s = int(md.exo_y - 16 - cy)
            if -60 <= ex_s <= VIRTUAL_WIDTH + 60:
                if md.repair_progress > 0.0:
                    pb = pygame.Rect((ex_s - 28) * UI_SCALE, ey_s * UI_SCALE, 56 * UI_SCALE, 6 * UI_SCALE)
                    pygame.draw.rect(ui_surface, (18, 22, 28), pb)
                    pygame.draw.rect(ui_surface, PALETTE["vic_green"], (pb.x, pb.y, int(pb.w * md.repair_progress), pb.h))
                    pygame.draw.rect(ui_surface, (212, 255, 224), pb, 1)
                    self.engine.fonts.draw_text(ui_surface, f"ПОЧИНКА {int(md.repair_progress * 100)}%", (ex_s, ey_s - 10), color=PALETTE["vic_green"], size=8, bold=True, center=True)
                elif md.is_near_exo():
                    self.engine.fonts.draw_text(ui_surface, f"{self.engine.input.interact_prompt} Починить", (ex_s, ey_s - 4), color=PALETTE["vic_green"], size=8, bold=True, center=True)

        # Vic weak-spot "+5" UI marker on FinalMourgarthBoss (works for P1 OR P2 Vic!)
        any_vic_scanner = any(lp.can_see_weak_spots for lp in self._living_players())
        if any_vic_scanner:
            for enemy in self.director.enemies:
                if isinstance(enemy, FinalMourgarthBoss) and enemy.alive:
                    ws = enemy.weak_spot_box()
                    self.engine.fonts.draw_text(
                        ui_surface,
                        "+5",
                        (int(ws.centerx - cx), int(ws.top - 10 - cy)),
                        color=PALETTE["vic_green"],
                        size=8,
                        bold=True,
                        center=True,
                    )

        # Enemy overhead bars & telegraphs
        for enemy in self.director.enemies:
            if isinstance(enemy, (KarkinosBoss, PiggyBankBoss, VellEnemy, CyberBeeEnemy, GlitchStalkerBoss, MourgarthBoss, MourgarthArmedBoss, TvMonsterBoss, ScorpionBoss, TrashMonsterBoss, ChupacabraThiefEnemy, HecatoncheirFistBoss, FinalMourgarthBoss)):
                continue
            if isinstance(enemy, CarnivorousTreeEnemy) and not enemy.revealed:
                continue
            if isinstance(enemy, ShadowLizard) and (enemy.is_illusion_clone or enemy.enable_stealth_clones):
                continue
            if not enemy.alive or getattr(enemy, "state", "") in ("collapse", "getup", "taunt", "flee", "fled"):
                continue
            bx = int(enemy.box.centerx - cx)
            by = int(enemy.y - 11 - cy)
            hb = pygame.Rect((bx - 16) * UI_SCALE, by * UI_SCALE, 32 * UI_SCALE, 4 * UI_SCALE)
            pygame.draw.rect(ui_surface, (22, 16, 20), hb)
            eid = id(enemy)
            tr_hp = self._enemy_hp_trail.get(eid, float(enemy.hp))
            if tr_hp > enemy.hp:
                tr_hp = max(float(enemy.hp), tr_hp - max(0.55, enemy.max_hp * 0.015))
            else:
                tr_hp = float(enemy.hp)
            self._enemy_hp_trail[eid] = tr_hp
            tw_e = int(hb.w * (tr_hp / max(1, enemy.max_hp)))
            hw = int(hb.w * (enemy.hp / max(1, enemy.max_hp)))
            if tw_e > hw:
                pygame.draw.rect(ui_surface, (255, 232, 168), (hb.x + hw, hb.y, tw_e - hw, hb.h))
            if hw > 0:
                pygame.draw.rect(ui_surface, PALETTE["hp_red"], (hb.x, hb.y, hw, hb.h))
                pygame.draw.line(ui_surface, (255, 146, 134), (hb.x, hb.y), (hb.x + hw - 1, hb.y), 1)
            pygame.draw.rect(ui_surface, (14, 12, 20), hb, 2)

            if enemy.max_shield_hp > 0 and enemy.shield_hp > 0:
                sb = pygame.Rect((bx - 16) * UI_SCALE, (by - 5) * UI_SCALE, 32 * UI_SCALE, 3 * UI_SCALE)
                pygame.draw.rect(ui_surface, (22, 20, 16), sb)
                sw = int(sb.w * (enemy.shield_hp / enemy.max_shield_hp))
                if isinstance(enemy, MorgartRobotCrimson):
                    scol = (255, 68, 82) if enemy.is_guarding else (188, 42, 54)
                elif isinstance(enemy, MorgartRobot):
                    scol = (76, 244, 218) if enemy.is_guarding else (44, 152, 138)
                else:
                    scol = (246, 174, 72) if enemy.is_guarding else (146, 102, 56)
                pygame.draw.rect(ui_surface, scol, (sb.x, sb.y, sw, sb.h))

            if self.player.is_invisible and enemy.alive:
                self.engine.fonts.draw_text(ui_surface, "?", (bx, by - 20), color=(152, 238, 255), size=11, bold=True, center=True)
            elif enemy.state == "fire_windup":
                self.engine.fonts.draw_text(ui_surface, "!", (bx, by - 20), color=PALETTE["fire_orange"], size=11, bold=True, center=True)
            elif enemy.state in ("windup", "bite_windup", "tongue_windup", "telegraph"):
                self.engine.fonts.draw_text(ui_surface, "!", (bx, by - 20), color=PALETTE["danger"], size=11, bold=True, center=True)

            if (
                self.player.can_see_weak_spots
                and hasattr(enemy, "weak_spot_box")
                and not (getattr(enemy, "is_guarding", False) and getattr(enemy, "weak_spot_zone", "head") != "back")
            ):
                ws = enemy.weak_spot_box()
                self.engine.fonts.draw_text(ui_surface, "+5", (int(ws.centerx - cx), int(enemy.y - 22 - cy)), color=PALETTE["vic_green"], size=7, bold=True, center=True)

        for ft in self.particles.texts:
            self.engine.fonts.draw_text(ui_surface, ft.text, (int(ft.x - cx), int(ft.y - cy)), color=ft.color, size=10 if ft.big else 8, bold=True, center=True)

        diff_tags = {"peaceful": "МИРНАЯ", "medium": "СРЕДНЯЯ ×1.5", "hard": "СЛОЖНАЯ ×2"}
        rem_coins = sum(c.value for c in self.coin_drops) if (self._pending_level_complete_ev is not None and self.coin_drops) else 0
        # Pre-baked screen-edge combat feedback (damage vignette, crit rim flash, low-HP heartbeat, boss finisher spotlight)
        self.combat_fx.render_finisher_spotlight(
            ui_surface,
            min(1.0, self._spotlight_timer / 0.22) if self._spotlight_timer > 0.0 else 0.0,
            (int(self._spotlight_pos[0] - cx), int(self._spotlight_pos[1] - cy)),
        )
        fx_scale = 1.0 if self.engine.config.combat_fx else 0.30
        self.combat_fx.render(
            ui_surface,
            self._damage_flash * fx_scale,
            self._crit_flash * fx_scale,
            self.player.hp / max(1, self.player.max_hp),
            self.time,
        )
        self.hud.render(
            ui_surface,
            self.engine.fonts,
            self.player,
            "",
            coins=self.engine.progression.coins,
            difficulty_label=diff_tags.get(self.difficulty, ""),
            remaining_coins=rem_coins,
            level_timer=(self.level_timer if self.engine.config.show_timer else None),
        )
        if self.player2 is not None:
            self.coop.render_p2_hud(ui_surface, self.engine.fonts, self.player2)
        if self.wave_arena and isinstance(self.director, WaveArenaDirector):
            living_cnt = sum(1 for e in self.director.enemies if getattr(e, "alive", False))
            prog = self.engine.progression
            best_w = prog.arena_best_wave_2p if self.player2 is not None else prog.arena_best_wave_1p
            pill = pygame.Rect(VIRTUAL_WIDTH // 2 - 66, 23, 132, 15)
            draw_panel(ui_surface, pill, bg=(14, 16, 28), border=PALETTE["panel_gold"], alpha=224)
            w_txt = f"ВОЛНА {max(1, self.director.wave_num)} • Враги: {living_cnt} • Рек: {best_w}"
            self.engine.fonts.draw_text(ui_surface, w_txt, pill.center, color=PALETTE["text_gold"], size=6, bold=True, center=True)
        self.boss_intro.render_ui(ui_surface, self.engine.fonts)
        self.dialogue.render(ui_surface, self.engine.fonts)

        if self.choice_prompt is not None:
            self._render_choice_overlay(ui_surface)
        elif self.level_complete:
            self._render_complete_overlay(ui_surface)
        elif self.paused:
            self._render_pause_overlay(ui_surface)
        elif not self._any_player_alive() and (self._defeat_cause == "pit" or self._amber_death_done):
            self._render_defeat_overlay(ui_surface)
        elif self._amber_death_active and not self._amber_death_done:
            self._render_amber_death_vignette(ui_surface)

    def _carried_fruit_anchor(self) -> tuple[int, int, bool]:
        """Returns exact (local_x, local_y, draw_behind) in 56x64 sprite space for the hero's 1 free weaponless hand!"""
        pose = self.player_anim.state
        idx = self.player_anim.current_frame_index()
        bob = (
            (9 if idx == 0 else 10)
            if pose == "crouch"
            else (1 if idx in (2, 3) else 0)
            if pose == "idle"
            else (2 if idx % 2 else 1)
            if pose == "sprint"
            else (1 if idx % 2 else 0)
            if pose == "run"
            else 0
        )
        if self.hero_id == "phil":
            lean = 5 if pose == "sprint" else (2 if pose in ("run", "crouch") else (2 if pose in ("melee", "skill") and idx in (1, 2) else (-2 if pose == "hurt" else 0)))
            hx = 25 + lean
            sw = int(math.sin(idx * math.tau / 6.0) * 6) if pose == "sprint" else (int(math.sin(idx * 0.8) * 3) if pose == "run" else 0)
            # Phil holds his staff in his front hand -> carries fruit in his free back hand!
            return (hx - 9 + sw, 40 + bob, sw > 2)

        lean = 5 if pose == "sprint" else (2 if pose in ("run", "crouch") else (3 if pose == "melee" and idx in (1, 2) else (-2 if pose == "hurt" else 0)))
        hx = 26 + lean
        sw = int(math.sin(idx * math.tau / 6.0) * 7) if pose == "sprint" else (int(math.sin(idx * 0.8) * 4) if pose == "run" else 0)

        if self.hero_id == "art":
            # Art's sword is on his back -> carries fruit in his free front hand (or back hand while blocking/swinging!)
            if pose in ("melee", "skill"):
                return (hx - 9, 38 + bob, False)
            return (hx + 9 - sw, 38 + bob, False)

        if self.hero_id == "kira":
            # Kira holds her crossbow in her front hand -> carries fruit in her free back hand!
            return (hx - 8 + sw, 39 + bob, sw > 2)

        if self.hero_id == "masha":
            # Masha holds her electric guitar across her front -> free back hand!
            return (hx - 8 + sw, 38 + bob, sw > 2)

        # Vic's heavy bronze weapon-gauntlet is on his front arm -> carries fruit in his free red-gloved back hand!
        return (hx - 10 + sw, 40 + bob, sw > 3)

    def _render_farm_backdrop(self, surface: pygame.Surface, cx: int, cy: int) -> None:
        surface.blit(self.farm_sky, (0, 0))
        self._blit_tiled_x(surface, self.farm_valley, int(-cx * 0.22), 76)
        # Detailed medieval windmill firmly grounded on the green valley hill with TRUE 60 FPS continuous sail rotation!
        mill_x = int(298 - cx * 0.28)
        mill_y = 114
        surface.blit(self.farm_windmill_tower, (mill_x, mill_y))
        hub_x, hub_y = mill_x + 38, mill_y + 28
        base_ang = self.time * 1.15
        for b in range(4):
            ang = base_ang + b * (math.pi * 0.5)
            cos_a, sin_a = math.cos(ang), math.sin(ang)
            tx = hub_x + cos_a * 28.0
            ty = hub_y + sin_a * 28.0
            px = -sin_a * 6.0
            py = cos_a * 6.0
            mx = hub_x + cos_a * 8.0
            my = hub_y + sin_a * 8.0
            poly = [(int(mx), int(my)), (int(tx), int(ty)), (int(tx + px), int(ty + py)), (int(mx + px), int(my + py))]
            pygame.draw.polygon(surface, (242, 228, 192), poly)
            pygame.draw.polygon(surface, (118, 78, 44), poly, 1)
            pygame.draw.line(surface, (104, 66, 36), (hub_x, hub_y), (int(tx), int(ty)), 2)
            for frac in (0.45, 0.72):
                rx = hub_x + cos_a * (28.0 * frac)
                ry = hub_y + sin_a * (28.0 * frac)
                pygame.draw.line(surface, (126, 84, 48), (int(rx), int(ry)), (int(rx + px), int(ry + py)), 1)
        pygame.draw.circle(surface, (86, 54, 32), (hub_x, hub_y), 3)
        pygame.draw.circle(surface, (148, 102, 58), (hub_x, hub_y), 1)

    def _render_forest_backdrop(self, surface: pygame.Surface, cx: int, cy: int) -> None:
        """Avatar/Pandora-style mythical bioluminescent forest backdrop with giant sacred trunks,
        luminous Tier-2 tree-crown canopies, glowing willow tendrils, and climbable living vines!"""
        if self.nb_forest_far is not None:
            self._blit_tiled_x(surface, self.nb_forest_far, int(-cx * 0.14), 0)
        else:
            surface.blit(self.forest_sky, (0, 0))
        self._blit_tiled_x(surface, self.forest_trunks, int(-cx * 0.30), 14)

        # Glowing abyssal Pandora mist along the bottom chasm
        pygame.draw.rect(surface, (18, 36, 62), (0, VIRTUAL_HEIGHT - 24, VIRTUAL_WIDTH, 24))
        for mx in range(0, VIRTUAL_WIDTH, 24):
            wave = int(math.sin(self.time * 2.4 + (mx + cx) * 0.04) * 2)
            pygame.draw.line(surface, (52, 198, 214), (mx, VIRTUAL_HEIGHT - 22 + wave), (mx + 14, VIRTUAL_HEIGHT - 22 + wave), 1)

        # Giant mystical tree trunks supporting every Tier-2 canopy platform + lush bioluminescent crowns!
        for idx, plat in enumerate(self.level.platforms):
            px, py, pw, ph = int(plat.x - cx), int(plat.y - cy), int(plat.w), int(plat.h)
            if px + pw < -40 or px > VIRTUAL_WIDTH + 40:
                continue
            # Thick gnarled sacred trunk descending behind the platform into the misty abyss
            trunk_x = px + pw // 2 - 18
            pygame.draw.rect(surface, (34, 24, 52), (trunk_x, py + ph - 2, 36, VIRTUAL_HEIGHT - (py + ph) + 4))
            pygame.draw.rect(surface, (52, 38, 78), (trunk_x + 4, py + ph - 2, 8, VIRTUAL_HEIGHT - (py + ph) + 4))
            pygame.draw.rect(surface, (20, 14, 34), (trunk_x + 28, py + ph - 2, 8, VIRTUAL_HEIGHT - (py + ph) + 4))
            # Glowing turquoise sap veins curving up the trunk
            for sy in range(py + ph + 8, VIRTUAL_HEIGHT, 22):
                vx_off = int(math.sin(sy * 0.08 + idx) * 4)
                pygame.draw.line(surface, (62, 232, 226), (trunk_x + 14 + vx_off, sy), (trunk_x + 16 - vx_off, sy + 12), 1)
            # Sweeping dark-violet crown boughs supporting the canopy edges
            pygame.draw.line(surface, (44, 30, 68), (trunk_x + 10, py + ph + 28), (px + 14, py + ph), 5)
            pygame.draw.line(surface, (44, 30, 68), (trunk_x + 26, py + ph + 28), (px + pw - 14, py + ph), 5)

            # Tiled bioluminescent Tier-2 canopy ledge (forest_canopy.png is 32x24)
            for tx in range(0, pw, 32):
                w_seg = min(32, pw - tx)
                surface.blit(self.forest_canopy, (px + tx, py - 4), (0, 0, w_seg, 24))
            # Glowing cyan-magenta hanging Pandora willow tendrils beneath the canopy!
            for wx in range(px + 12, px + pw - 10, 26):
                tlen = 12 + ((wx + idx * 17) % 14)
                sway = int(math.sin(self.time * 2.8 + wx * 0.06) * 2)
                col = (92, 244, 238) if (wx // 26) % 2 == 0 else (238, 124, 248)
                pygame.draw.line(surface, col, (wx, py + ph + 4), (wx + sway, py + ph + 4 + tlen), 1)
                pygame.draw.circle(surface, (236, 255, 255), (wx + sway, py + ph + 4 + tlen), 1)

        # Living swaying climbable vines connecting Floor 1 and Floor 2!
        for v in self.level.vines:
            vx = int(v.x - cx)
            if vx < -24 or vx > VIRTUAL_WIDTH + 24:
                continue
            top_y = int(v.top_y - cy)
            bot_y = int(v.bottom_y - cy)
            is_active_vine = self.player.is_climbing and abs(self.player.climb_vine_x - v.x) < 4.0
            pts: list[tuple[int, int]] = []
            steps = 10
            for i in range(steps + 1):
                t = i / steps
                yy = int(top_y + (bot_y - top_y) * t)
                sway_amp = 1.5 if is_active_vine else 3.2
                sway = math.sin(self.time * 2.5 + v.phase + t * 2.8) * sway_amp * math.sin(t * math.pi)
                pts.append((int(vx + sway), yy))
            pygame.draw.lines(surface, (18, 46, 38), False, pts, 5)
            pygame.draw.lines(surface, (42, 152, 108), False, pts, 3)
            pygame.draw.lines(surface, (116, 248, 206), False, pts, 1)
            # Small luminous Pandora leaves & glowing cyan buds along the vine!
            for i in range(1, steps):
                lx, ly = pts[i]
                side = 1 if i % 2 == 0 else -1
                pygame.draw.ellipse(surface, (52, 212, 168), (lx + (1 if side > 0 else -7), ly - 2, 6, 3))
                if i % 3 == 0:
                    pygame.draw.circle(surface, (176, 255, 246), (lx + side * 4, ly), 1)

        # Harmless decorative Pandora flora plants (identical to dormant Trap Tree; excludes whichever spot became the Trap Tree!)
        flora_spots = (
            self.director.decoy_flora_spots
            if isinstance(self.director, ForestGladeDirector)
            else self.level.forest_flora_spots
        )
        if flora_spots:
            f_img = self.forest_flora_frames[int(self.time * 2.2) % len(self.forest_flora_frames)]
            fw, fh = f_img.get_width(), f_img.get_height()
            for fx_w, fy_w in flora_spots:
                sx = int(fx_w - fw // 2 - cx)
                sy = int(fy_w - fh + 2 - cy)
                if -72 <= sx <= VIRTUAL_WIDTH + 72:
                    surface.blit(f_img, (sx, sy))

    def _render_ravine_pillars(self, surface: pygame.Surface, cx: int, cy: int) -> None:
        """Draws the 24 narrow chaotically moving stone pillars over the misty ravine with unlabeled
        Green / Blue / Red glowing rune marks (zero spoilers — player discovers each color's behavior!)."""
        assert isinstance(self.director, RavineDirector)
        mark_colors = {
            "green": ((32, 168, 92), (96, 255, 162)),
            "blue": ((38, 126, 228), (118, 226, 255)),
            "red": ((196, 36, 54), (255, 108, 118)),
        }
        for p in self.director.pillars:
            jitter = int(math.sin(self.time * 55.0 + p.index) * 2) if p.state == "shaking" else 0
            px = int(p.x - cx) + jitter
            py = int(p.y + p.fall_offset - cy)
            pw = int(p.w)
            ph = int(p.h)
            if px + pw < -18 or px > VIRTUAL_WIDTH + 18 or py > VIRTUAL_HEIGHT + 24:
                continue

            # Tall narrow stone spire shaft plunging down into the glowing misty ravine!
            shaft_x = px + 6
            shaft_w = max(12, pw - 12)
            shaft_h = max(0, VIRTUAL_HEIGHT - (py + ph))
            if shaft_h > 0:
                pygame.draw.rect(surface, (28, 30, 48), (shaft_x, py + ph, shaft_w, shaft_h))
                pygame.draw.rect(surface, (46, 52, 76), (shaft_x + 2, py + ph, 4, shaft_h))
                pygame.draw.rect(surface, (16, 18, 30), (shaft_x + shaft_w - 3, py + ph, 3, shaft_h))

            # Mossy Pandora top platform cap
            for tx in range(0, pw, 32):
                surface.blit(self.forest_stone, (px + tx, py), (0, 0, min(32, pw - tx), min(32, ph)))
            pygame.draw.rect(surface, (18, 26, 38), (px, py, pw, ph), 1)

            # Mysterious glowing colored rune gem (Green / Blue / Red) inlaid into the pillar cap!
            c_dark, c_hi = mark_colors.get(p.mark, ((120, 120, 140), (220, 220, 240)))
            pulse = p.flash_timer > 0.0
            mcx = px + pw // 2
            mcy = py + ph // 2 + 1
            # Glowing top rim highlight in the pillar's mark color
            pygame.draw.line(surface, c_hi if pulse else c_dark, (px + 4, py + 1), (px + pw - 5, py + 1), 2)
            # Carved diamond crystal mark on the front face of the stone cap
            gem = [(mcx, mcy - 5), (mcx + 6, mcy), (mcx, mcy + 5), (mcx - 6, mcy)]
            pygame.draw.polygon(surface, c_dark, gem)
            pygame.draw.polygon(surface, c_hi, [(mcx, mcy - 3), (mcx + 4, mcy), (mcx, mcy + 3), (mcx - 4, mcy)])
            pygame.draw.polygon(surface, (18, 16, 26), gem, 1)
            if pulse:
                pygame.draw.circle(surface, c_hi, (mcx, mcy), 8, 1)

            # Fracturing glowing blue cracks while a Blue pillar is counting down its 1.0s collapse!
            if p.state == "shaking":
                pygame.draw.line(surface, (148, 242, 255), (px + 6, py + 2), (px + 14, py + ph - 2), 1)
                pygame.draw.line(surface, (148, 242, 255), (px + pw - 8, py + 2), (px + pw - 14, py + ph - 2), 1)
                # Pulsing fracture ring showing imminent collapse!
                prog = 1.0 - max(0.0, p.collapse_timer)
                pygame.draw.line(surface, (186, 250, 255), (px + 2, py + ph), (px + int((pw - 4) * prog), py + ph), 2)

        # Shimmering Pandora Finish Beacon on the Right Finish Slab (x=2360) so the goal shines across the ravine!
        if self.director.stage in ("pillars", "celebrate", "finished"):
            fx = int(2360 - cx)
            if -40 <= fx <= VIRTUAL_WIDTH + 40:
                pulse = 0.75 + 0.25 * math.sin(self.time * 6.0)
                self._lu_beam_mid.set_alpha(int(72 * pulse))
                surface.blit(self._lu_beam_mid, (fx - 12, 0))
                self._lu_beam_core.set_alpha(int(115 * pulse))
                surface.blit(self._lu_beam_core, (fx - 5, 0))
                gy = int(self.level.ground_y - cy)
                rad = int(14 + 4 * math.sin(self.time * 5.0))
                pygame.draw.ellipse(surface, (96, 250, 224), (fx - rad, gy - 4, rad * 2, 8), 1)

    def _render_void_backdrop(self, surface: pygame.Surface, cx: int, cy: int) -> None:
        """Level 10 (Unknown location): Surreal cosmic out-of-bounds void with deep space nebula,
        crossing neon lasers, floating grand pianos, glowing cubes, drifting weapons, rocks & squares!"""
        surface.blit(self.void_sky, (0, 0))

        # Distant pulsing cosmic grid horizon lines
        for gy in range(28, VIRTUAL_HEIGHT, 34):
            off = int(math.sin(self.time * 1.4 + gy * 0.05) * 4)
            pygame.draw.line(surface, (28, 18, 52), (0, gy + off), (VIRTUAL_WIDTH, gy + off), 1)

        # Crossing neon cosmic lasers!
        for lx0, ly0, lx1, ly1, lcol, ph in self._void_lasers:
            sx0 = int(lx0 - cx * 0.48)
            sx1 = int(lx1 - cx * 0.48)
            if max(sx0, sx1) < -20 or min(sx0, sx1) > VIRTUAL_WIDTH + 20:
                continue
            pulse = 0.55 + 0.45 * math.sin(self.time * 3.8 + ph)
            c_outer = (int(lcol[0] * 0.45 * pulse), int(lcol[1] * 0.45 * pulse), int(lcol[2] * 0.45 * pulse))
            c_core = (min(255, int(lcol[0] * pulse + 45)), min(255, int(lcol[1] * pulse + 45)), min(255, int(lcol[2] * pulse + 45)))
            pygame.draw.line(surface, c_outer, (sx0, int(ly0)), (sx1, int(ly1)), 3)
            pygame.draw.line(surface, c_core, (sx0, int(ly0)), (sx1, int(ly1)), 1)

        # Floating zero-G surreal out-of-bounds objects: grand pianos, cubes, weapons, jagged rocks, neon squares!
        for kind, wx, wy, par, amp, ph in self._void_objects:
            sx = int(wx - cx * par)
            sy = int(wy + math.sin(self.time * 1.7 + ph) * amp - cy * 0.35)
            if sx < -72 or sx > VIRTUAL_WIDTH + 72:
                continue
            if kind == "piano":
                surface.blit(self.void_piano, (sx, sy))
            elif kind == "cube":
                surface.blit(self.void_cube, (sx, sy))
            elif kind == "weapon":
                surface.blit(self.void_weapon, (sx, sy))
            elif kind == "rock":
                surface.blit(self.void_rock, (sx, sy))
            else:
                # Glowing floating wireframe geometric squares!
                sz = 12 + int((ph * 7) % 14)
                scol = (64, 244, 255) if int(ph * 10) % 2 == 0 else (255, 78, 198)
                pygame.draw.rect(surface, (22, 14, 42), (sx, sy, sz, sz))
                pygame.draw.rect(surface, scol, (sx, sy, sz, sz), 1)
                pygame.draw.rect(surface, (255, 224, 92), (sx + 3, sy + 3, sz - 6, sz - 6), 1)

    def _render_void_platforms(self, surface: pygame.Surface, cx: int, cy: int) -> None:
        """Draws the 22 narrow chaotically moving cosmic platforms (ALL collapse 0.85s after stepping on them!)."""
        assert isinstance(self.director, UnknownLocationDirector)
        for p in self.director.void_platforms:
            jitter = int(math.sin(self.time * 58.0 + p.index) * 2) if p.state == "shaking" else 0
            px = int(p.x - cx) + jitter
            py = int(p.y + p.fall_offset - cy)
            pw = int(p.w)
            ph = int(p.h)
            if px + pw < -18 or px > VIRTUAL_WIDTH + 18 or py > VIRTUAL_HEIGHT + 24:
                continue

            # Dangling glowing glitch data-strands beneath each floating cosmic block
            for dx_s in (6, pw // 2, pw - 7):
                slen = 12 + ((p.index * 11 + dx_s) % 16)
                sc = (255, 76, 198) if p.state == "shaking" else (64, 232, 255)
                pygame.draw.line(surface, sc, (px + dx_s, py + ph), (px + dx_s, py + ph + slen), 1)
                pygame.draw.rect(surface, (255, 228, 108), (px + dx_s - 1, py + ph + slen, 2, 2))

            # Fractured cosmic obsidian platform surface
            for tx in range(0, pw, 32):
                surface.blit(self.void_platform, (px + tx, py), (0, 0, min(32, pw - tx), min(24, ph)))
            rim = (255, 78, 198) if p.state == "shaking" else (78, 242, 255)
            pygame.draw.rect(surface, rim, (px, py, pw, ph), 1)
            pygame.draw.line(surface, (240, 252, 255), (px + 2, py + 1), (px + pw - 3, py + 1), 1)

            # Fracturing magenta-cyan glitch bar during 0.85s collapse countdown!
            if p.state == "shaking":
                pygame.draw.line(surface, (255, 92, 212), (px + 5, py + 2), (px + 13, py + ph - 2), 1)
                pygame.draw.line(surface, (92, 244, 255), (px + pw - 6, py + 2), (px + pw - 14, py + ph - 2), 1)
                prog = 1.0 - max(0.0, p.collapse_timer / max(0.01, p.collapse_duration))
                pygame.draw.line(surface, (255, 224, 96), (px + 2, py + ph), (px + int((pw - 4) * prog), py + ph), 2)

        # Finish cosmic beacon on the far-right platform!
        fx = int(2310 - cx)
        if -40 <= fx <= VIRTUAL_WIDTH + 40:
            pulse = 0.7 + 0.3 * math.sin(self.time * 6.5)
            self._lu_beam_mid.set_alpha(int(64 * pulse))
            surface.blit(self._lu_beam_mid, (fx - 12, 0))
            gy = int(self.level.ground_y - cy)
            rad = int(14 + 4 * math.sin(self.time * 5.2))
            pygame.draw.ellipse(surface, (255, 92, 212), (fx - rad, gy - 4, rad * 2, 8), 1)

    def _render_chupacabra(self, surface: pygame.Surface, cx: int, cy: int) -> None:
        """Draws Chupacabra — and visibly renders Art's stolen crimson-gold sword in his paw during the chase!"""
        assert isinstance(self.director, UnknownLocationDirector)
        ch = self.director.chupa
        cf = self.chupa_anim.current_frame(facing=ch.facing)
        if cf is None:
            return
        dx = int(ch.box.centerx - cf.get_width() // 2 - cx)
        dy = int(ch.box.bottom - cf.get_height() + 4 - cy)
        if -64 <= dx <= VIRTUAL_WIDTH + 64:
            pygame.draw.ellipse(surface, (16, 10, 28), (int(ch.x - cx), int(ch.box.bottom - 3 - cy), int(ch.w), 5))
            surface.blit(cf, (dx, dy))
            # If Chupacabra stole Art's sword, draw the gleaming crimson-gold sword clutched in his paw!
            if ch.has_stolen_sword:
                f = ch.facing
                hx = int(ch.box.centerx + f * 10 - cx)
                hy = int(ch.y + 18 - cy)
                tx = hx + f * 14
                ty = hy - 14
                pygame.draw.line(surface, (242, 68, 52), (hx, hy), (tx, ty), 3)
                pygame.draw.line(surface, (255, 232, 138), (hx + f, hy - 1), (tx, ty), 1)
                pygame.draw.line(surface, (246, 198, 72), (hx - 3, hy - 2), (hx + 3, hy + 2), 2)

    def _render_suspension_bridge(self, surface: pygame.Surface, bridge, cx: int, cy: int, withered: bool = False) -> None:
        """Draws a swaying hanging rope-and-plank suspension bridge (either intact, snapped & dangling,
        or actively repairing plank-by-plank under Vic Lv.4's Repair ability!)."""
        x0 = int(bridge.x0 - cx)
        x1 = int(bridge.x1 - cx)
        by = int(bridge.y - cy)
        if x1 < -24 or x0 > VIRTUAL_WIDTH + 24:
            return
        post_col = (54, 48, 56) if withered else (76, 52, 42)
        rope_col = (94, 88, 96) if withered else (188, 152, 86)
        plank_col = (68, 64, 72) if withered else (112, 76, 52)
        plank_hi = (98, 94, 102) if withered else (156, 114, 76)
        # Anchor posts with carved glowing Pandora totems on both sides of the bridge
        for px in (x0 - 3, x1 - 4):
            pygame.draw.rect(surface, post_col, (px, by - 26, 7, 30))
            pygame.draw.rect(surface, (112, 244, 224) if not withered else (88, 84, 96), (px + 1, by - 25, 5, 3))
            if not withered:
                pygame.draw.circle(surface, (255, 224, 112), (px + 3, by - 28), 3)

        if bridge.broken:
            # Snapped dangling rope bridge halves + glowing emerald planks appearing as Vic repairs!
            repaired_w = int(bridge.width * bridge.repair_progress)
            if repaired_w > 4:
                pygame.draw.line(surface, (112, 248, 168), (x0 + 2, by - 16), (x0 + repaired_w, by - 14), 2)
                for px in range(x0, x0 + repaired_w, 12):
                    pygame.draw.rect(surface, (96, 152, 112), (px, by, 10, 6))
                    pygame.draw.line(surface, (162, 255, 198), (px, by), (px + 9, by), 1)
            # Dangling broken left & right rope ends hanging down into the chasm!
            lx = x0 + max(18, repaired_w)
            pygame.draw.lines(surface, rope_col, False, [(x0 + 2, by - 16), (lx + 10, by + 6), (lx + 16, by + 34)], 2)
            pygame.draw.lines(surface, rope_col, False, [(x1 - 2, by - 16), (x1 - 24, by + 8), (x1 - 30, by + 38)], 2)
            return

        # Intact suspension bridge with gentle catenary handrail ropes, swaying warm lanterns & wooden slats!
        steps = max(4, int(bridge.width // 18))
        pts_top = []
        pts_mid = []
        for i in range(steps + 1):
            t = i / steps
            rx = int(x0 + (x1 - x0) * t)
            sag = int(math.sin(t * math.pi) * 7.0)
            pts_top.append((rx, by - 20 + sag))
            pts_mid.append((rx, by - 10 + sag // 2))
        pygame.draw.lines(surface, rope_col, False, pts_top, 2)
        pygame.draw.lines(surface, (142, 108, 62) if not withered else (76, 72, 82), False, pts_mid, 1)
        for i in range(1, steps):
            rx, ry = pts_top[i]
            pygame.draw.line(surface, rope_col, (rx, ry), (rx, by), 1)
            if not withered and i % 2 == 1:
                sway = int(math.sin(self.time * 3.2 + i) * 1.5)
                pygame.draw.line(surface, (236, 192, 78), (rx, ry), (rx + sway, ry + 5), 1)
                pygame.draw.circle(surface, (255, 224, 118), (rx + sway, ry + 6), 2)
        for px in range(x0, x1, 12):
            pw = min(10, x1 - px)
            pygame.draw.rect(surface, plank_col, (px, by, pw, 7))
            pygame.draw.line(surface, plank_hi, (px, by), (px + pw - 1, by), 1)
            pygame.draw.rect(surface, (24, 20, 30), (px, by, pw, 7), 1)

    def _render_village_backdrop(self, surface: pygame.Surface, cx: int, cy: int) -> None:
        """Level 11: Zone A (Dense overgrown WITHERED/INFECTED grey forest + giant glowing cyan stone portal)
        OR Zone B (Handcrafted luminous Avatar treehouse village with sculpted 2-story houses, bridges & Castle)!"""
        assert isinstance(self.director, HiddenVillageDirector)
        if self.director.zone == "forest":
            surface.blit(self.withered_sky, (0, 0))
            self._blit_tiled_x(surface, self.withered_trunks, int(-cx * 0.28), 8)
            # Giant Level-8/9-style Sacred Pandora Trees across Morgart's Withered Forest (same iconic trees, drained of life!)
            withered_trees = (
                (44, 96, 178), (274, 88, 194), (604, 94, 186), (906, 86, 198),
                (1630, 92, 188), (1920, 86, 202), (2220, 94, 196),
            )
            for idx_t, (tx_w, ty_w, tw_w) in enumerate(withered_trees):
                px = int(tx_w - cx)
                py = int(ty_w - cy)
                if px + tw_w < -40 or px > VIRTUAL_WIDTH + 40:
                    continue
                # Thick gnarled sacred trunk descending right behind the forest path (same geometry as Level 8!)
                trunk_x = px + tw_w // 2 - 18
                pygame.draw.rect(surface, (34, 32, 40), (trunk_x, py + 10, 36, VIRTUAL_HEIGHT - py))
                pygame.draw.rect(surface, (52, 50, 58), (trunk_x + 4, py + 10, 8, VIRTUAL_HEIGHT - py))
                pygame.draw.rect(surface, (20, 18, 26), (trunk_x + 28, py + 10, 8, VIRTUAL_HEIGHT - py))
                # Drained dark-violet Morgart infection veins snaking up the ancient trunk
                for sy in range(py + 18, VIRTUAL_HEIGHT, 22):
                    vx_off = int(math.sin(sy * 0.08 + idx_t) * 4)
                    pygame.draw.line(surface, (96, 54, 114), (trunk_x + 14 + vx_off, sy), (trunk_x + 16 - vx_off, sy + 12), 1)
                # Sweeping gnarled canopy boughs supporting the wide withered crown
                pygame.draw.line(surface, (42, 40, 48), (trunk_x + 10, py + 38), (px + 14, py + 10), 5)
                pygame.draw.line(surface, (42, 40, 48), (trunk_x + 26, py + 38), (px + tw_w - 14, py + 10), 5)
                # Wide tiled withered Pandora canopy crown (drained grey version of forest_canopy.png!)
                for tseg in range(0, tw_w, 32):
                    surface.blit(self.withered_canopy, (px + tseg, py - 4), (0, 0, min(32, tw_w - tseg), 24))
                # Long swaying dried grey willow tendrils drooping from the withered crown!
                for wx in range(px + 12, px + tw_w - 10, 22):
                    tlen = 16 + ((wx + idx_t * 17) % 18)
                    sway = int(math.sin(self.time * 1.9 + wx * 0.05) * 1.5)
                    col = (68, 66, 74) if (wx // 22) % 2 == 0 else (92, 56, 106)
                    pygame.draw.line(surface, col, (wx, py + 16), (wx + sway, py + 16 + tlen), 1)
                    pygame.draw.circle(surface, (108, 76, 118), (wx + sway, py + 16 + tlen), 1)
            # Sickly grey-violet mist at the bottom of the forest chasm
            pygame.draw.rect(surface, (24, 22, 30), (0, VIRTUAL_HEIGHT - 22, VIRTUAL_WIDTH, 22))
            # Dense withered/wilted undergrowth flora across BOTH west & east forest ground (life drained, NOT empty!)
            flora_spots = (
                (38, 0), (118, 1), (206, 2), (288, 3), (366, 0), (602, 2), (682, 1),
                (764, 3), (848, 0), (930, 2), (1016, 1), (1112, 3),
                (1618, 0), (1710, 2), (1798, 1), (1886, 3), (1978, 0), (2068, 2), (2164, 1), (2258, 3), (2364, 0),
            )
            gy = int(self.level.ground_y - cy)
            for fx_w, f_kind in flora_spots:
                sx = int(fx_w - cx)
                if -48 <= sx <= VIRTUAL_WIDTH + 48:
                    surface.blit(self.withered_flora_frames[f_kind % len(self.withered_flora_frames)], (sx, gy - 34))
            # Giant Stone Boulder Portal (closed dull grey -> BLAZING CYAN/TURQUOISE when Vell opens it!)
            pb = self.level.portal_forest_box
            if pb is not None:
                px = int(pb.x - cx)
                py = int(pb.y - cy)
                if -90 <= px <= VIRTUAL_WIDTH + 90:
                    if self.director.portal_opened:
                        rad = 48 + int(math.sin(self.time * 5.0) * 5)
                        pygame.draw.circle(surface, (36, 188, 214), (px + 38, py + 56), rad, 2)
                        pygame.draw.circle(surface, (112, 250, 255), (px + 38, py + 56), rad - 10, 1)
                    pf_img = self.stone_portal_frames[1 if self.director.portal_opened else 0]
                    surface.blit(pf_img, (px, py))
            # Broken / Repaired suspension bridge spanning the forest chasm!
            if self.level.forest_bridge is not None:
                self._render_suspension_bridge(surface, self.level.forest_bridge, cx, cy, withered=True)
            return

        # --- ZONE B: HANDCRAFTED LUMINOUS AVATAR TREEHOUSE VILLAGE OVER DANGEROUS ABYSS! ---
        surface.blit(self.village_sky, (0, 0))
        self._blit_tiled_x(surface, self.village_bg_trees, int(-cx * 0.26), 14)

        # Glowing turquoise abyssal cloud mist far beneath the treehouses
        pygame.draw.rect(surface, (16, 52, 74), (0, VIRTUAL_HEIGHT - 24, VIRTUAL_WIDTH, 24))
        for mx in range(0, VIRTUAL_WIDTH, 24):
            wave = int(math.sin(self.time * 2.4 + (mx + cx) * 0.04) * 2)
            pygame.draw.line(surface, (96, 248, 244), (mx, VIRTUAL_HEIGHT - 22 + wave), (mx + 14, VIRTUAL_HEIGHT - 22 + wave), 1)

        # Massive organic sacred banyan trunks & sweeping curved supporting boughs under every village deck!
        for idx, solid in enumerate(self.level.village_solids[:-2]):
            sx, sy, sw, sh = int(solid.x - cx), int(solid.y - cy), int(solid.w), int(solid.h)
            if sx + sw < -50 or sx > VIRTUAL_WIDTH + 50:
                continue
            mid_x = sx + sw // 2
            trunk_w = min(68, max(44, sw // 4))
            tx = mid_x - trunk_w // 2
            # Tapered living sacred trunk with bark highlight & glowing turquoise sap-veins
            pygame.draw.polygon(
                surface,
                (38, 28, 54),
                [(tx + 4, sy + sh - 2), (tx + trunk_w - 4, sy + sh - 2), (tx + trunk_w + 10, VIRTUAL_HEIGHT + 4), (tx - 10, VIRTUAL_HEIGHT + 4)],
            )
            pygame.draw.polygon(
                surface,
                (58, 44, 82),
                [(tx + 8, sy + sh - 2), (tx + trunk_w // 2, sy + sh - 2), (tx + trunk_w // 2 - 2, VIRTUAL_HEIGHT + 4), (tx - 4, VIRTUAL_HEIGHT + 4)],
            )
            for vy in range(sy + sh + 6, VIRTUAL_HEIGHT, 18):
                vx_s = int(math.sin(vy * 0.09 + idx) * 3)
                pygame.draw.line(surface, (82, 242, 236), (mid_x - 4 + vx_s, vy), (mid_x + 3 - vx_s, vy + 10), 1)
            # Sweeping curved organic support boughs cradling the outer edges of the treehouse deck!
            pygame.draw.line(surface, (46, 34, 62), (tx + 6, sy + sh + 34), (sx + 14, sy + sh - 2), 6)
            pygame.draw.line(surface, (46, 34, 62), (tx + trunk_w - 6, sy + sh + 34), (sx + sw - 14, sy + sh - 2), 6)
            pygame.draw.line(surface, (74, 54, 86), (tx + 8, sy + sh + 30), (sx + 16, sy + sh - 2), 2)
            pygame.draw.line(surface, (74, 54, 86), (tx + trunk_w - 8, sy + sh + 30), (sx + sw - 16, sy + sh - 2), 2)
            # Hanging glowing Pandora willow tendrils & warm village lanterns beneath each deck!
            for wx in range(sx + 14, sx + sw - 12, 26):
                tlen = 14 + ((wx + idx * 17) % 16)
                sway = int(math.sin(self.time * 2.4 + wx * 0.05) * 2)
                tcol = (96, 248, 240) if (wx // 26) % 2 == 0 else (238, 128, 248)
                pygame.draw.line(surface, tcol, (wx, sy + sh), (wx + sway, sy + sh + tlen), 1)
                pygame.draw.circle(surface, (255, 232, 138) if (wx // 26) % 3 == 0 else (228, 255, 255), (wx + sway, sy + sh + tlen), 2 if (wx // 26) % 3 == 0 else 1)

        # Return Stone Portal on the left village arrival deck (always blazing cyan!)
        vp = self.level.portal_village_box
        if vp is not None:
            vpx = int(vp.x - cx)
            if -90 <= vpx <= VIRTUAL_WIDTH + 90:
                surface.blit(self.stone_portal_frames[1], (vpx, int(vp.y - cy)))

        # Handcrafted Sculpted Pandora Treehouses (alternating jade & sapphire-teal variants, stacked 2-story!)
        for idx, house in enumerate(self.level.village_houses):
            hx = int(house.x - 10 - cx)
            hy = int(house.y - house.h + 5 - cy)
            if -140 <= hx <= VIRTUAL_WIDTH + 40:
                h_img = self.village_house if idx % 2 == 0 else self.village_house_b
                surface.blit(h_img, (hx, hy))

        # Sculpted woven-wood 2nd-story treehouse decks with solid vertical wooden support columns down to lower decks!
        for idx, plat in enumerate(self.level.village_platforms):
            px, py, pw, ph = int(plat.x - cx), int(plat.y - cy), int(plat.w), int(plat.h)
            if px + pw < -24 or px > VIRTUAL_WIDTH + 24:
                continue
            # Sturdy carved timber support pillars anchoring each 2nd-story deck cleanly onto the lower deck below!
            lower_y = int(204 - cy)
            col_h = max(0, lower_y - (py + ph))
            if col_h > 0:
                for col_x in (px + 10, px + pw - 16):
                    pygame.draw.rect(surface, (52, 34, 42), (col_x, py + ph, 6, col_h))
                    pygame.draw.rect(surface, (82, 54, 58), (col_x + 1, py + ph, 2, col_h))
                    pygame.draw.line(surface, (42, 138, 128), (col_x - 4, py + ph), (col_x, py + ph + 10), 2)
                    pygame.draw.line(surface, (42, 138, 128), (col_x + 9, py + ph), (col_x + 5, py + ph + 10), 2)
            # Layered warm timber deck planks + glowing emerald moss lip
            pygame.draw.rect(surface, (66, 42, 38), (px, py, pw, ph))
            pygame.draw.rect(surface, (98, 64, 52), (px + 2, py + 2, pw - 4, ph - 5))
            pygame.draw.line(surface, (116, 250, 234), (px + 2, py), (px + pw - 3, py), 2)
            for plank_x in range(px + 14, px + pw - 8, 16):
                pygame.draw.line(surface, (44, 28, 28), (plank_x, py + 2), (plank_x, py + ph - 2), 1)
            pygame.draw.rect(surface, (24, 18, 30), (px, py, pw, ph), 1)
            # Hanging glowing lanterns under each 2nd-story deck
            for lx in range(px + 34, px + pw - 26, 48):
                sway = int(math.sin(self.time * 2.8 + lx * 0.08) * 1.5)
                pygame.draw.line(surface, (236, 192, 78), (lx, py + ph), (lx + sway, py + ph + 8), 1)
                pygame.draw.circle(surface, (255, 226, 122), (lx + sway, py + ph + 9), 2)

        # Lantern-lit hanging suspension bridges connecting the village treehouse decks!
        for br in self.level.village_bridges:
            self._render_suspension_bridge(surface, br, cx, cy, withered=False)

        # Lush swaying curved climbable Pandora vines (identical quality to Level 8!)
        for v in self.level.village_vines:
            vx = int(v.x - cx)
            if vx < -24 or vx > VIRTUAL_WIDTH + 24:
                continue
            top_y, bot_y = int(v.top_y - cy), int(v.bottom_y - cy)
            is_active_vine = self.player.is_climbing and abs(self.player.climb_vine_x - v.x) < 4.0
            pts: list[tuple[int, int]] = []
            steps = 10
            for i in range(steps + 1):
                t = i / steps
                yy = int(top_y + (bot_y - top_y) * t)
                sway_amp = 1.4 if is_active_vine else 3.0
                sway = math.sin(self.time * 2.4 + v.phase + t * 2.8) * sway_amp * math.sin(t * math.pi)
                pts.append((int(vx + sway), yy))
            pygame.draw.lines(surface, (18, 46, 38), False, pts, 5)
            pygame.draw.lines(surface, (46, 166, 124), False, pts, 3)
            pygame.draw.lines(surface, (124, 250, 214), False, pts, 1)
            for i in range(1, steps):
                lx, ly = pts[i]
                side = 1 if i % 2 == 0 else -1
                pygame.draw.ellipse(surface, (58, 218, 174), (lx + (1 if side > 0 else -7), ly - 2, 6, 3))
                if i % 3 == 0:
                    pygame.draw.circle(surface, (255, 232, 134), (lx + side * 4, ly), 1)

        # King's Royal Walk-In Treehouse Castle INTERIOR (drawn behind actors & fading facade!)
        if self.level.village_castle_x is not None:
            csx = self.level.village_castle_x - cx
            csy = 204 - 144 - cy
            if -290 <= csx <= VIRTUAL_WIDTH + 30:
                surface.blit(self.village_castle_int, (csx, csy))
                if self.director.feast_served:
                    # Warm festive glow from chandelier & glowing banquet platters across the royal table!
                    pulse = 0.78 + 0.22 * math.sin(self.time * 7.0)
                    pygame.draw.circle(surface, (255, 224, 112), (csx + 140, csy + 38), int(14 * pulse), 1)
                    surface.blit(self.feast_plate, (csx + 114, csy + 108))
                    surface.blit(self.feast_plate, (csx + 142, csy + 108))
                    # Raised glowing turquoise nectar chalices clinking during Toast beat!
                    if self.director.stage == "feast_eat" and self.director.feast_beat == 1:
                        bob_c = int(math.sin(self.time * 12.0) * 2)
                        for ch_x in (csx + 124, csx + 154):
                            pygame.draw.rect(surface, (248, 206, 78), (ch_x, csy + 96 + bob_c, 4, 6))
                            pygame.draw.rect(surface, (112, 250, 255), (ch_x + 1, csy + 97 + bob_c, 2, 2))
                        pygame.draw.circle(surface, (255, 244, 148), (csx + 140, csy + 98 + bob_c), 5, 1)
                    # Radiant Forest Pearl rising dramatically above the banquet table right before the King gifts it!
                    if self.director.stage in ("feast_eat", "pearl_dialogue") and self.director.feast_beat >= 3 and not self.director.pearl.active:
                        prl_f = self.forest_pearl_frames[int(self.time * 8.0) % len(self.forest_pearl_frames)]
                        rise_y = csy + 92 + int(math.sin(self.time * 5.0) * 3)
                        pygame.draw.circle(surface, (104, 250, 255), (csx + 140, rise_y + 8), 11, 1)
                        pygame.draw.circle(surface, (255, 228, 112), (csx + 140, rise_y + 8), 15, 1)
                        surface.blit(prl_f, (csx + 132, rise_y))

    def _render_village_actors(self, surface: pygame.Surface, cx: int, cy: int) -> None:
        """Draws Level 11 NPCs: Vell (or her glowing yellow butterfly!), bow-wielding Avatar villagers, and the King!"""
        assert isinstance(self.director, HiddenVillageDirector)
        if self.director.zone == "forest":
            vl = self.director.vell
            if vl.visible:
                if vl.is_butterfly:
                    bframes = self.vell_butterfly_r if vl.facing >= 0 else self.vell_butterfly_l
                    bf = bframes[int(self.time * 16.0) % len(bframes)]
                    bx = int(vl.box.centerx - bf.get_width() // 2 - cx)
                    by = int(vl.box.centery - bf.get_height() // 2 - cy)
                    if -32 <= bx <= VIRTUAL_WIDTH + 32:
                        pygame.draw.circle(surface, (255, 224, 72), (int(vl.box.centerx - cx), int(vl.box.centery - cy)), 10, 1)
                        surface.blit(bf, (bx, by))
                else:
                    # Unmasked Vell standing by the stone portal or running up on the repaired bridge!
                    vc = self.vell_captive_anim.clips["unmasked"]
                    vframes = vc.frames_right if vl.facing >= 0 else vc.frames_left
                    vf = vframes[int(self.time * 4.5) % len(vframes)]
                    vx = int(vl.box.centerx - vf.get_width() // 2 - cx)
                    vy = int(vl.box.bottom - vf.get_height() + 4 - cy)
                    if -64 <= vx <= VIRTUAL_WIDTH + 64:
                        pygame.draw.ellipse(surface, (18, 16, 22), (int(vl.x - cx), int(vl.box.bottom - 3 - cy), 20, 5))
                        surface.blit(vf, (vx, vy))
            return

        # Zone B: Adult bow-wielding Avatar villagers + The Village King (Vell's father)!
        for idx, v in enumerate(self.director.villagers):
            frames = (self.villager_male_r if v.facing >= 0 else self.villager_male_l) if v.gender == "male" else (self.villager_female_r if v.facing >= 0 else self.villager_female_l)
            vf = frames[int(self.time * 5.0 + idx) % len(frames)]
            vx = int(v.x - vf.get_width() // 2 - cx)
            vy = int(v.y - vf.get_height() + 4 - cy)
            if -54 <= vx <= VIRTUAL_WIDTH + 54:
                pygame.draw.ellipse(surface, (18, 32, 42), (int(v.x - 9 - cx), int(v.y - 3 - cy), 18, 5))
                surface.blit(vf, (vx, vy))

        kg = self.director.king
        kframes = self.king_r if kg.facing >= 0 else self.king_l
        kf = kframes[int(self.time * 4.5) % len(kframes)]
        kx = int(kg.box.centerx - kf.get_width() // 2 - cx)
        ky = int(kg.box.bottom - kf.get_height() + 4 - cy)
        if -64 <= kx <= VIRTUAL_WIDTH + 64:
            pygame.draw.ellipse(surface, (20, 26, 42), (int(kg.x - cx), int(kg.box.bottom - 3 - cy), 26, 5))
            surface.blit(kf, (kx, ky))

    def _render_editor_backdrop(self, surface: pygame.Surface, cx: int, cy: int) -> None:
        """Level 12: Zone A (Morgart's giant-tree Withered Forest boss arena) OR
        Zone B (Large Level-10-style Cosmic Level Editor Room with floating objects, lasers & holographic Console)!"""
        assert isinstance(self.director, LevelEditorDirector)
        if self.director.zone == "forest":
            surface.blit(self.withered_sky, (0, 0))
            self._blit_tiled_x(surface, self.withered_trunks, int(-cx * 0.28), 8)
            withered_trees = ((44, 92, 186), (310, 86, 198), (620, 92, 194), (940, 86, 200), (1180, 94, 178))
            for idx_t, (tx_w, ty_w, tw_w) in enumerate(withered_trees):
                px, py = int(tx_w - cx), int(ty_w - cy)
                if px + tw_w < -40 or px > VIRTUAL_WIDTH + 40:
                    continue
                trunk_x = px + tw_w // 2 - 18
                pygame.draw.rect(surface, (34, 32, 40), (trunk_x, py + 10, 36, VIRTUAL_HEIGHT - py))
                pygame.draw.rect(surface, (52, 50, 58), (trunk_x + 4, py + 10, 8, VIRTUAL_HEIGHT - py))
                for sy in range(py + 18, VIRTUAL_HEIGHT, 22):
                    vx_off = int(math.sin(sy * 0.08 + idx_t) * 4)
                    pygame.draw.line(surface, (118, 44, 108), (trunk_x + 14 + vx_off, sy), (trunk_x + 16 - vx_off, sy + 12), 1)
                pygame.draw.line(surface, (42, 40, 48), (trunk_x + 10, py + 38), (px + 14, py + 10), 5)
                pygame.draw.line(surface, (42, 40, 48), (trunk_x + 26, py + 38), (px + tw_w - 14, py + 10), 5)
                for tseg in range(0, tw_w, 32):
                    surface.blit(self.withered_canopy, (px + tseg, py - 4), (0, 0, min(32, tw_w - tseg), 24))
                for wx in range(px + 12, px + tw_w - 10, 22):
                    tlen = 16 + ((wx + idx_t * 17) % 18)
                    sway = int(math.sin(self.time * 1.9 + wx * 0.05) * 1.5)
                    pygame.draw.line(surface, (74, 68, 82), (wx, py + 16), (wx + sway, py + 16 + tlen), 1)
            gy = int(self.level.ground_y - cy)
            for fx_w, fk in ((48, 0), (156, 2), (274, 1), (412, 3), (546, 0), (704, 2), (868, 1), (1030, 3), (1190, 0)):
                sx = int(fx_w - cx)
                if -48 <= sx <= VIRTUAL_WIDTH + 48:
                    surface.blit(self.withered_flora_frames[fk % len(self.withered_flora_frames)], (sx, gy - 34))
            return

        # --- ZONE B: LARGE LEVEL-10-STYLE COSMIC LEVEL EDITOR ROOM! ---
        surface.blit(self.editor_sky, (0, 0))
        # Crossing neon lasers + floating surreal cosmic objects (grand pianos, cubes, swords, rocks, squares!)
        for lx0, ly0, lx1, ly1, lcol, ph in self._void_lasers[:10]:
            sx0 = int((lx0 % 960) - cx * 0.55)
            sx1 = int((lx1 % 960) - cx * 0.55)
            if max(sx0, sx1) < -20 or min(sx0, sx1) > VIRTUAL_WIDTH + 20:
                continue
            pulse = 0.55 + 0.45 * math.sin(self.time * 3.6 + ph)
            c_core = (min(255, int(lcol[0] * pulse + 40)), min(255, int(lcol[1] * pulse + 40)), min(255, int(lcol[2] * pulse + 40)))
            pygame.draw.line(surface, c_core, (sx0, int(ly0)), (sx1, int(ly1)), 1)

        for kind, wx, wy, par, amp, ph in self._void_objects[:18]:
            sx = int((wx % 920) - cx * par)
            sy = int(min(148.0, wy) + math.sin(self.time * 1.6 + ph) * amp - cy * 0.3)
            if sx < -72 or sx > VIRTUAL_WIDTH + 72:
                continue
            if kind == "piano":
                surface.blit(self.void_piano, (sx, sy))
            elif kind == "cube":
                surface.blit(self.void_cube, (sx, sy))
            elif kind == "weapon":
                surface.blit(self.void_weapon, (sx, sy))
            elif kind == "rock":
                surface.blit(self.void_rock, (sx, sy))
            else:
                sz = 14
                scol = (64, 244, 255) if int(ph * 10) % 2 == 0 else (255, 78, 198)
                pygame.draw.rect(surface, (20, 14, 40), (sx, sy, sz, sz))
                pygame.draw.rect(surface, scol, (sx, sy, sz, sz), 1)

        # Towering glowing blueprint wireframe pillars framing the Level Editor room!
        for px_w in (140, 310, 620, 810):
            px = int(px_w - cx)
            if -40 <= px <= VIRTUAL_WIDTH + 40:
                pygame.draw.rect(surface, (18, 22, 46), (px, 16, 20, 196))
                pygame.draw.rect(surface, (64, 232, 255), (px, 16, 20, 196), 1)
                for py_g in range(32, 204, 24):
                    pygame.draw.line(surface, (255, 78, 198), (px + 2, py_g), (px + 18, py_g), 1)

        # Central Holographic LEVEL EDITOR Console + giant pulsing 3D axis gizmo!
        if self.level.editor_console_x is not None:
            ecx = int(self.level.editor_console_x - cx)
            ecy = int(212 - 74 - cy)
            if -100 <= ecx <= VIRTUAL_WIDTH + 100:
                surface.blit(self.editor_console, (ecx, ecy))
                # Pulsing holographic ring behind the Level Editor screen
                rad = 36 + int(math.sin(self.time * 4.2) * 4)
                pygame.draw.circle(surface, (76, 242, 255), (ecx + 42, ecy + 20), rad, 1)

    def _render_stalker_boss(self, surface: pygame.Surface, boss: GlitchStalkerBoss, cx: int, cy: int) -> None:
        """Draws GlitchStalkerBoss (Level 12) with 4 arching black mechanical spider-tentacles with
        glowing stepped crimson-red circuit patterns, faithful to the user's photo!"""
        bcx = int(boss.box.centerx - cx)
        bcy = int(boss.y + 38 - cy)
        gy = int(self.level.ground_y - cy)

        # 4 Arching Black Mechanical Tentacles with Glowing Stepped Crimson-Red Circuit Lines!
        tent_configs = ((-1, 76, 48), (-1, 44, 28), (1, 44, 28), (1, 76, 48))
        for idx, (side, spread_x, arch_h) in enumerate(tent_configs):
            is_lashing = boss.state in ("tentacle_windup", "tentacle_strike") and side == boss.attack_side
            extra_reach = (42 if boss.state == "tentacle_strike" else -14) if is_lashing else 0
            sway = int(math.sin(self.time * 4.5 + idx * 1.4) * 5)
            end_x = bcx + side * (spread_x + extra_reach) + sway
            end_y = (gy - 18 if is_lashing and boss.state == "tentacle_strike" else gy)
            ctrl_x = bcx + side * int((spread_x + extra_reach) * 0.65)
            ctrl_y = bcy - arch_h + (14 if is_lashing and boss.state == "tentacle_strike" else 0)
            pts = []
            for s in range(9):
                t = s / 8.0
                it = 1.0 - t
                px = int(it * it * bcx + 2 * it * t * ctrl_x + t * t * end_x)
                py = int(it * it * (bcy - 6) + 2 * it * t * ctrl_y + t * t * end_y)
                pts.append((px, py))
            pygame.draw.lines(surface, (18, 12, 22), False, pts, 7)
            pygame.draw.lines(surface, (36, 22, 34), False, pts, 4)
            # Glowing stepped crimson-red circuit pulse running along each arching tentacle!
            c_glow = (255, 84, 118) if is_lashing else (246, 36, 62)
            for s in range(len(pts) - 1):
                if (s + int(self.time * 8 + idx)) % 2 == 0 or is_lashing:
                    pygame.draw.line(surface, c_glow, pts[s], pts[s + 1], 2)

        # Telegraph lash danger sweep along the ground during tentacle_windup!
        if boss.state == "tentacle_windup":
            th = boss.tentacle_hitbox()
            pulse_c = (255, 52, 86) if int(self.time * 18) % 2 == 0 else (255, 192, 92)
            pygame.draw.rect(surface, pulse_c, (int(th.left - cx), gy - 4, int(th.w), 4))

        # Main Lanky Orange-Haired Neon-Visor Puppet Sprite!
        f_idx = int(self.time * 5.0) % len(self.stalker_body_r)
        if boss.hit_flash_timer > 0.0:
            bf = self.stalker_flash_r[f_idx] if boss.facing >= 0 else self.stalker_flash_l[f_idx]
        elif boss.state in ("eye_windup", "tentacle_windup", "tentacle_strike"):
            bf = self.stalker_atk_r[f_idx] if boss.facing >= 0 else self.stalker_atk_l[f_idx]
        else:
            bf = self.stalker_body_r[f_idx] if boss.facing >= 0 else self.stalker_body_l[f_idx]
        bx = int(boss.box.centerx - bf.get_width() // 2 - cx)
        by = int(boss.box.bottom - bf.get_height() + 6 - cy)
        pygame.draw.ellipse(surface, (14, 10, 20), (bcx - 24, gy - 4, 48, 7))
        surface.blit(bf, (bx, by))

        # Blazing neon-magenta charge ring over the visor right before shooting a petrifying bullet!
        if boss.state == "eye_windup":
            vy = int(boss.y + 30 - cy)
            rad = max(4, int(18 * (boss.state_timer / 0.56)))
            pygame.draw.circle(surface, (255, 42, 142), (bcx + boss.facing * 8, vy), rad, 2)
            pygame.draw.circle(surface, (255, 212, 242), (bcx + boss.facing * 8, vy), 4)

        # Vic's active weak-spot reticle on GlitchStalkerBoss (visor / floating crimson cube +5!)
        if self.player.can_see_weak_spots and boss.alive:
            ws = boss.weak_spot_box()
            wx, wy = int(ws.centerx - cx), int(ws.centery - cy)
            pulse = 6 + int(math.sin(self.time * 9.0) * 1.5)
            pygame.draw.circle(surface, PALETTE["vic_green"], (wx, wy), pulse, 1)
            pygame.draw.line(surface, (238, 255, 168), (wx - pulse - 2, wy), (wx - 2, wy))
            pygame.draw.line(surface, (238, 255, 168), (wx + 2, wy), (wx + pulse + 2, wy))
            pygame.draw.line(surface, (238, 255, 168), (wx, wy - pulse - 2), (wx, wy - 2))
            pygame.draw.line(surface, (238, 255, 168), (wx, wy + 2), (wx, wy + pulse + 2))

    def _render_throne_backdrop(self, surface: pygame.Surface, cx: int, cy: int) -> None:
        """Level 13 (Throne room): Dark 2-floor tech chamber with cables, blinking bulbs, pipes, levers & Mourgarth's throne!"""
        if self.nb_throne_far is not None:
            self._blit_tiled_x(surface, self.nb_throne_far, int(-cx * 0.25), 0)
        else:
            self._blit_tiled_x(surface, self.throne_bg, int(-cx * 0.35), 0)

        # Animated ceiling cables & blinking industrial indicator bulbs across the full 1060px hall!
        gy = int(self.level.ground_y - cy)
        for idx, wx in enumerate(range(60, self.level.width - 40, 120)):
            sx = int(wx - cx)
            if sx < -80 or sx > VIRTUAL_WIDTH + 80:
                continue
            # Vertical industrial steel conduits + cross-pipes connecting ceiling to 2nd floor
            pygame.draw.rect(surface, (16, 28, 40), (sx, 0, 10, gy))
            pygame.draw.line(surface, (52, 92, 112), (sx + 2, 0), (sx + 2, gy), 1)
            pygame.draw.rect(surface, (26, 44, 58), (sx - 2, 62, 14, 5))
            pygame.draw.rect(surface, (26, 44, 58), (sx - 2, 134, 14, 5))
            # Blinking status bulb (emerald/cyan/red/amber)
            blink_on = int(self.time * 3.0 + idx * 1.7) % 3 != 0
            b_col = ((46, 238, 152), (56, 224, 246), (246, 68, 72), (250, 198, 62))[idx % 4]
            if blink_on:
                pygame.draw.circle(surface, b_col, (sx + 5, 42 + (idx % 3) * 18), 3)
                pygame.draw.circle(surface, (226, 255, 248), (sx + 5, 42 + (idx % 3) * 18), 1)
            # Sweeping ceiling cable loop connecting neighboring conduits
            if wx + 120 < self.level.width:
                pts = []
                for s_i in range(9):
                    u = s_i / 8.0
                    px = int(sx + 5 + u * 120)
                    py = int(14 + math.sin(u * math.pi) * (24 + (idx % 2) * 14) + math.sin(self.time * 1.6 + idx) * 1.5)
                    pts.append((px, py))
                pygame.draw.lines(surface, (12, 22, 32), False, pts, 3)
                pygame.draw.lines(surface, (44, 82, 98), False, [(p[0], p[1] - 1) for p in pts], 1)

        # Colossal Mechanical Throne of Mourgarth centered in the back of the chamber!
        if self.level.throne_seat_x is not None:
            tx = int(self.level.throne_seat_x - cx)
            ty = int(self.level.ground_y - self.throne_seat.get_height() + 2 - cy)
            if -120 <= tx <= VIRTUAL_WIDTH + 60:
                surface.blit(self.throne_seat, (tx, ty))
                # Pulsing cyan-teal core aura on throne backrest
                pulse = 4 + int(math.sin(self.time * 4.5) * 2)
                pygame.draw.circle(surface, (48, 238, 228), (tx + 48, ty + 48), pulse, 1)

        # Industrial Control Consoles with levers & blinking buttons on both floors!
        for ci, (con_x, con_y) in enumerate(self.level.throne_consoles):
            scx = int(con_x - cx)
            scy = int(con_y - cy)
            if -64 <= scx <= VIRTUAL_WIDTH + 32:
                surface.blit(self.throne_console, (scx, scy))
                # Live animated blinking button LED on each console
                b_idx = int(self.time * 5.0 + ci * 2) % 4
                b_cols = ((255, 72, 82), (72, 255, 162), (255, 224, 78), (82, 238, 255))
                pygame.draw.rect(surface, b_cols[b_idx], (scx + 12 + b_idx * 6, scy + 34, 4, 4))

    def _render_throne_cables(self, surface: pygame.Surface, cx: int, cy: int) -> None:
        """Draws Phase 2 immortal ribbed metallic plug-cables slithering across the Throne Room floor!"""
        assert isinstance(self.director, ThroneRoomDirector)
        for cable in self.director.cables:
            if not cable.active:
                continue
            ax = int(cable.anchor_x - cx)
            ay = int(cable.ground_y - 4 - cy)
            hx = int(cable.head_x - cx)
            hy = int(cable.head_y - cy)
            # Procedural ribbed metallic segmented hose curving from anchor to 3-prong plug head!
            steps = 16
            pts = []
            for i in range(steps + 1):
                u = i / steps
                px = int(ax + (hx - ax) * u)
                wave = math.sin(u * math.pi * 2.5 - cable.wiggle) * (4.5 * math.sin(u * math.pi))
                py = int(ay + (hy - ay) * u - abs(wave))
                pts.append((px, py))
            if len(pts) >= 2:
                pygame.draw.lines(surface, (10, 16, 22), False, pts, 7)
                pygame.draw.lines(surface, (34, 54, 64), False, pts, 5)
                pygame.draw.lines(surface, (96, 146, 160), False, [(p[0], p[1] - 1) for p in pts], 1)
                # Ribbed hose rings every 2 segments (matching photo 2!)
                for p in pts[1:-1:2]:
                    pygame.draw.line(surface, (14, 22, 28), (p[0], p[1] - 3), (p[0], p[1] + 2), 1)
            # Heavy grooved 3-prong connector head sprite!
            frames = self.cable_head_r if cable.facing >= 0 else self.cable_head_l
            hf = frames[int(self.time * 6.0 + cable.phase) % len(frames)]
            surface.blit(hf, (hx - hf.get_width() // 2, hy - hf.get_height() // 2))

    def _render_mourgarth_boss(self, surface: pygame.Surface, boss: MourgarthBoss, cx: int, cy: int) -> None:
        """Draws towering 4-armed MourgarthBoss with dark-cyan/crimson energy aura & 4-arm sweep arcs!"""
        if not boss.alive:
            return
        bcx = int(boss.box.centerx - cx)
        gy = int(boss.ground_y - cy)

        # Telegraph warning floor/air glow during 4-arm windup & single active 4-arm sweep!
        if boss.state in ("arm_windup", "arm_strike"):
            hb = boss.four_arm_hitbox(high_sweep=True)
            sx0 = int(hb.left - cx)
            sy0 = int(hb.top - cy)
            if boss.state == "arm_windup":
                pulse = int(self.time * 18) % 2 == 0
                wcol = (255, 76, 62) if pulse else (58, 242, 232)
                pygame.draw.rect(surface, wcol, (sx0, gy - 6, int(hb.w), 5), 1)
                pygame.draw.line(surface, wcol, (bcx, int(boss.y + 38 - cy)), (sx0 + (0 if boss.attack_side < 0 else int(hb.w)), gy - 12), 1)
            else:
                # Blazing 4-arm slash trails across the whole hit zone!
                for k, y_off in enumerate((18, 42, 66, 86)):
                    ay = int(boss.y + y_off - cy)
                    col = (58, 246, 236) if k % 2 == 0 else (255, 84, 62)
                    x_end = sx0 if boss.attack_side < 0 else (sx0 + int(hb.w))
                    pygame.draw.line(surface, col, (bcx, ay), (x_end, ay + (-10 if k < 2 else 10)), 2)

        # Enraged cyan/crimson overlord aura below 300 HP / 200 HP!
        if boss.hp < 300:
            aura_c = (252, 62, 68) if boss.hp < 200 else (48, 238, 228)
            rad = 34 + int(math.sin(self.time * 10.0) * 4)
            pygame.draw.circle(surface, aura_c, (bcx, int(boss.box.centery - cy)), rad, 1)

        # Crisp 96x118 towering 4-armed Mourgarth sprite!
        if boss.hit_flash_timer > 0.0:
            frames = self.mourgarth_flash_r if boss.facing >= 0 else self.mourgarth_flash_l
        elif boss.anim_key == "attack":
            frames = self.mourgarth_atk_r if boss.facing >= 0 else self.mourgarth_atk_l
        else:
            frames = self.mourgarth_idle_r if boss.facing >= 0 else self.mourgarth_idle_l
        fps = 11.0 if boss.anim_key == "attack" else 5.5
        bf = frames[int(self.time * fps) % len(frames)]
        bx = bcx - bf.get_width() // 2
        by = int(boss.box.bottom - bf.get_height() + 4 - cy)
        pygame.draw.ellipse(surface, (8, 12, 20), (bcx - 24, gy - 4, 48, 7))
        surface.blit(bf, (bx, by))

        # Level 22 special: Masha's emerald guitar held in Mourgarth's hand + unavoidable arena-wide sonic wave!
        if boss.state in ("guitar_windup", "guitar_release"):
            gx = bcx + boss.facing * 20
            gy_g = int(boss.y + 48 - cy)
            # Guitar emerald body + golden neck + glowing strings
            pygame.draw.ellipse(surface, (42, 218, 128), (gx - 9, gy_g - 6, 18, 12))
            pygame.draw.ellipse(surface, (168, 255, 198), (gx - 6, gy_g - 4, 12, 8), 1)
            pygame.draw.line(surface, (246, 208, 92), (gx, gy_g), (gx + boss.facing * 20, gy_g - 14), 3)
            pygame.draw.line(surface, (255, 248, 202), (gx, gy_g), (gx + boss.facing * 20, gy_g - 14), 1)
            if boss.state == "guitar_windup":
                pr = 16 + int(math.sin(self.time * 22.0) * 6)
                pygame.draw.circle(surface, (88, 252, 156), (gx, gy_g), pr, 2)
        if boss.guitar_wave_active > 0.0:
            u = 1.0 - min(1.0, boss.guitar_wave_active / 0.90)
            rad1 = int(18 + u * 340)
            rad2 = int(8 + u * 260)
            pygame.draw.circle(surface, (82, 248, 148), (bcx, int(boss.box.centery - cy)), rad1, 3)
            pygame.draw.circle(surface, (255, 224, 96), (bcx, int(boss.box.centery - cy)), rad2, 2)

        # Vic's weak-spot reticle on Mourgarth (head / chest core +5 bonus damage!)
        if self.player.can_see_weak_spots and boss.alive:
            ws = boss.weak_spot_box()
            wx, wy = int(ws.centerx - cx), int(ws.centery - cy)
            pulse = 6 + int(math.sin(self.time * 9.0) * 1.5)
            pygame.draw.circle(surface, PALETTE["vic_green"], (wx, wy), pulse, 1)
            pygame.draw.line(surface, (238, 255, 168), (wx - pulse - 2, wy), (wx - 2, wy))
            pygame.draw.line(surface, (238, 255, 168), (wx + 2, wy), (wx + pulse + 2, wy))
            pygame.draw.line(surface, (238, 255, 168), (wx, wy - pulse - 2), (wx, wy - 2))
            pygame.draw.line(surface, (238, 255, 168), (wx, wy + 2), (wx, wy + pulse + 2))

    def _render_camera_discovery_anim(self, surface: pygame.Surface) -> None:
        """Juicy golden shutter-flash + starburst + rising camera badge animation when clicking a hidden mini-camera!"""
        if self._cam_find_anim <= 0.0:
            return
        t = 1.0 - (self._cam_find_anim / 1.45)  # 0.0 -> 1.0
        px = int(self._cam_find_pos[0])
        py = int(self._cam_find_pos[1])
        # Initial bright camera shutter flash ring + 8 golden rays!
        if t < 0.45:
            u = t / 0.45
            rad = int(6 + u * 26)
            pygame.draw.circle(surface, (255, 248, 196), (px, py), rad, 2)
            pygame.draw.circle(surface, (74, 242, 255), (px, py), max(2, rad - 5), 1)
            for k in range(8):
                ang = (k * math.pi / 4.0) + u * 0.9
                r0 = int(4 + u * 8)
                r1 = int(12 + u * 22)
                pygame.draw.line(
                    surface,
                    (255, 224, 92),
                    (int(px + math.cos(ang) * r0), int(py + math.sin(ang) * r0)),
                    (int(px + math.cos(ang) * r1), int(py + math.sin(ang) * r1)),
                    1,
                )
        # Rising golden-highlighted mini-camera icon popping upward!
        rise_y = int(py - 8 - t * 22)
        cam_f = self.cam_frames_r[1]
        pop = pygame.transform.scale(cam_f, (20, 16))
        pygame.draw.circle(surface, (255, 218, 72), (px, rise_y), 12, 1)
        surface.blit(pop, (px - 10, rise_y - 8))

    def _render_lair_backdrop(self, surface: pygame.Surface, cx: int, cy: int) -> None:
        """Level 14 (Moukgarth's lair): Zone A = Throne Chamber; Zone B = Older, dimmer, less alive lower vault!"""
        assert isinstance(self.director, MourgarthLairDirector)
        if self.director.zone == "upper":
            self._render_throne_backdrop(surface, cx, cy)
            return
        # Zone B: Older, less alive dilapidated lower chamber!
        self._blit_tiled_x(surface, self.lair_old_bg, int(-cx * 0.30), 0)
        gy = int(self.level.ground_y - cy)
        for idx, wx in enumerate(range(70, self.level.width - 40, 140)):
            sx = int(wx - cx)
            if sx < -70 or sx > VIRTUAL_WIDTH + 70:
                continue
            pygame.draw.rect(surface, (20, 20, 24), (sx, 0, 10, gy))
            pygame.draw.line(surface, (42, 38, 34), (sx + 2, 0), (sx + 2, gy), 1)
            # Rarely flickering dying dim amber bulb (much less alive than Level 13!)
            if idx % 3 == 0 and int(self.time * 6.0 + idx) % 5 == 0:
                pygame.draw.circle(surface, (152, 134, 58), (sx + 5, 48), 2)

    def _render_lair_effects(self, surface: pygame.Surface, cx: int, cy: int) -> None:
        """Draws Level 14 cutscenes: Masha unavoidable crimson mouth-beam + golden amber prison,
        OR Hecatoncheir plunging & smashing the steel floor with glowing cracks & tumbling debris!"""
        assert isinstance(self.director, MourgarthLairDirector)
        d = self.director

        # 1. Masha Branch: Unavoidable Red Mouth Beam from Mourgarth -> Golden Amber Crystal Prison!
        if d.stage == "masha_beam" and d.mourgarth is not None:
            mx = int(d.mourgarth.box.centerx + d.mourgarth.facing * 4 - cx)
            my = int(d.mourgarth.y + 22 - cy)
            px = int(self.player.box.centerx - cx)
            py = int(self.player.box.centery - cy)
            tx = int(mx + (px - mx) * min(1.0, d.red_beam_progress * 2.2))
            ty = int(my + (py - my) * min(1.0, d.red_beam_progress * 2.2))
            pygame.draw.line(surface, (186, 16, 32), (mx, my), (tx, ty), 10)
            pygame.draw.line(surface, (255, 44, 58), (mx, my), (tx, ty), 6)
            pygame.draw.line(surface, (255, 224, 198), (mx, my), (tx, ty), 2)
            pygame.draw.circle(surface, (255, 62, 62), (tx, ty), 8 + int(math.sin(self.time * 28) * 2))

        if d.masha_sealed_in_amber:
            ax = int(self.player.box.centerx - self.amber_crystal_img.get_width() // 2 - cx)
            ay = int(self.player.box.bottom - self.amber_crystal_img.get_height() + 4 - cy)
            surface.blit(self.amber_crystal_img, (ax, ay))

        # 2. Other Heroes Branch: Hecatoncheir plunging down & shattering the floor smoothly!
        if d.hecatoncheir_visible:
            hf = self.boss_anim.current_frame(facing=-1)
            if hf is not None:
                hx = int(d.hecatoncheir_x - hf.get_width() // 2 - cx)
                hy = int(d.hecatoncheir_y - cy)
                surface.blit(hf, (hx, hy))
            if d.floor_cracks > 0.0:
                gy = int(self.level.ground_y - cy)
                impact_x = int(d.hecatoncheir_x - cx)
                span = int(210 * d.floor_cracks)
                for k in range(-6, 7):
                    kx = impact_x + int(k * span / 6)
                    pygame.draw.line(surface, (255, 198, 72), (kx, gy), (kx + k * 4, gy + 16), 2)
                    pygame.draw.line(surface, (62, 242, 232), (kx + 2, gy + 2), (kx - k * 3, gy + 22), 1)

        # Tumbling shattered steel floor debris chunks!
        for ch in d.floor_chunks:
            rx, ry = int(ch[0] - cx), int(ch[1] - cy)
            rw, rh = int(ch[4]), int(ch[5])
            pygame.draw.rect(surface, (26, 44, 58), (rx, ry, rw, rh))
            pygame.draw.rect(surface, (76, 168, 184), (rx, ry, rw, rh), 1)

    def _render_mourgarth_armed_boss(self, surface: pygame.Surface, boss: MourgarthArmedBoss, cx: int, cy: int) -> None:
        """Draws Revived 4-Weapon Mourgarth (Crossbow, 50 HP Art Shield, Phil Staff, Mourgarth-head Wand) + Time-Freeze halo!"""
        if not boss.alive:
            return
        bcx = int(boss.box.centerx - cx)
        gy = int(boss.ground_y - cy)

        # Art's 50 HP blazing red-gold frontal energy shield barrier when guarding!
        if boss.is_guarding and boss.shield_hp > 0:
            sh_x = bcx + boss.facing * 28
            sh_y = int(boss.y + 18 - cy)
            sh_h = 74
            pts = [
                (sh_x, sh_y),
                (sh_x + boss.facing * 8, sh_y + 12),
                (sh_x + boss.facing * 10, sh_y + sh_h // 2),
                (sh_x + boss.facing * 6, sh_y + sh_h - 10),
                (sh_x, sh_y + sh_h),
            ]
            pygame.draw.polygon(surface, (226, 56, 52), pts)
            pygame.draw.polygon(surface, (255, 198, 86), pts, 2)

        # Crisp 96x118 4-Weapon Mourgarth sprite!
        if boss.hit_flash_timer > 0.0:
            frames = self.mourgarth_armed_flash_r if boss.facing >= 0 else self.mourgarth_armed_flash_l
        elif boss.anim_key == "attack":
            frames = self.mourgarth_armed_atk_r if boss.facing >= 0 else self.mourgarth_armed_atk_l
        else:
            frames = self.mourgarth_armed_idle_r if boss.facing >= 0 else self.mourgarth_armed_idle_l
        bf = frames[int(self.time * (10.0 if boss.anim_key == "attack" else 5.5)) % len(frames)]
        bx = bcx - bf.get_width() // 2
        by = int(boss.box.bottom - bf.get_height() + 4 - cy)
        # Shadow stays on the floor (shrinks while he is airborne during the wand-leap)
        sh_w = max(20, 48 - int(boss.jump_height * 0.25))
        pygame.draw.ellipse(surface, (8, 12, 20), (bcx - sh_w // 2, gy - 4, sh_w, 7))
        surface.blit(bf, (bx, by))

        # Wand-leap telegraph: the Mourgarth-head wand glows cyan during the windup
        if boss.action == "jump" and not boss.airborne:
            wx_local = 17 if boss.facing >= 0 else bf.get_width() - 1 - 17
            wcx, wcy = bx + wx_local, by + 41
            pr = 5 + int(abs(math.sin(self.time * 18.0)) * 4)
            pygame.draw.circle(surface, (54, 242, 232), (wcx, wcy), pr, 1)
            pygame.draw.circle(surface, (186, 255, 250), (wcx, wcy), 2)

        # Golden clockwork halo when frozen in time by Phil Lv.4's Timeball!
        if boss.is_time_frozen:
            pygame.draw.circle(surface, (252, 218, 76), (bcx, int(boss.box.centery - cy)), 38, 2)

        # Vic's weak-spot reticle (+5 bonus damage)
        if self.player.can_see_weak_spots and boss.alive:
            ws = boss.weak_spot_box()
            wx, wy = int(ws.centerx - cx), int(ws.centery - cy)
            pulse = 6 + int(math.sin(self.time * 9.0) * 1.5)
            pygame.draw.circle(surface, PALETTE["vic_green"], (wx, wy), pulse, 1)
            pygame.draw.line(surface, (238, 255, 168), (wx - pulse - 2, wy), (wx - 2, wy))
            pygame.draw.line(surface, (238, 255, 168), (wx + 2, wy), (wx + pulse + 2, wy))
            pygame.draw.line(surface, (238, 255, 168), (wx, wy - pulse - 2), (wx, wy - 2))
            pygame.draw.line(surface, (238, 255, 168), (wx, wy + 2), (wx, wy + pulse + 2))

    def _render_climbing_hero(
        self,
        surface: pygame.Surface,
        pf: pygame.Surface,
        px: int,
        py: int,
        cx: int,
        cy: int,
    ) -> None:
        """Realistic alternating hand-over-hand vine climbing animation synced with player.climb_phase!"""
        ph = self.player.climb_phase
        sway_x = int(math.sin(ph) * 2.0)
        bob_y = int(abs(math.cos(ph)) * 1.5)
        vx = int(self.player.climb_vine_x - cx)
        pcx = int(self.player.box.centerx - cx) + sway_x
        pby = int(self.player.box.bottom - cy) + bob_y

        # Slight torso tilt / rhythm shift of the crisp hero sprite centered tightly on the vine
        surface.blit(pf, (px + sway_x, py + bob_y))

        # Alternating reaching hands & bent climbing boots gripping the living vine!
        accent = self._actor_accent(self.player)
        arm_l_y = pby - 28 + int(math.sin(ph) * 6.0)
        arm_r_y = pby - 28 - int(math.sin(ph) * 6.0)
        foot_l_y = pby - 7 - int(math.sin(ph) * 4.5)
        foot_r_y = pby - 7 + int(math.sin(ph) * 4.5)

        # Shoulders -> alternating gripping forearms reaching onto the vine
        sh_y = pby - 23
        pygame.draw.line(surface, (20, 18, 28), (pcx - 5, sh_y), (vx - 1, arm_l_y), 4)
        pygame.draw.line(surface, accent, (pcx - 5, sh_y), (vx - 1, arm_l_y), 2)
        pygame.draw.circle(surface, (238, 224, 208), (vx - 1, arm_l_y), 2)

        pygame.draw.line(surface, (20, 18, 28), (pcx + 5, sh_y), (vx + 1, arm_r_y), 4)
        pygame.draw.line(surface, accent, (pcx + 5, sh_y), (vx + 1, arm_r_y), 2)
        pygame.draw.circle(surface, (238, 224, 208), (vx + 1, arm_r_y), 2)

        # Alternating climbing boots braced against the vine
        pygame.draw.circle(surface, (28, 24, 38), (vx - 3, foot_l_y), 2)
        pygame.draw.circle(surface, (28, 24, 38), (vx + 3, foot_r_y), 2)

    def _render_enemy(self, surface: pygame.Surface, enemy, cx: int, cy: int) -> None:
        if not getattr(enemy, "alive", True):
            # In Wave Arena, never render lingering corpses once their short death fade finishes!
            if isinstance(self.director, WaveArenaDirector):
                rem = self.director._dead_cleanup_t.get(id(enemy), 0.0)
                if rem <= 0.0:
                    return
            elif getattr(enemy, "death_timer", 0.0) <= 0.0 and getattr(enemy, "state", "") not in (
                "collapse",
                "getup",
                "taunt",
                "flee",
                "collapsing",
                "dying",
            ):
                return
        if isinstance(enemy, KarkinosBoss):
            self._render_karkinos(surface, enemy, cx, cy)
            return
        if isinstance(enemy, PiggyBankBoss):
            self._render_piggy_bank(surface, enemy, cx, cy)
            return
        if isinstance(enemy, GlitchStalkerBoss):
            self._render_stalker_boss(surface, enemy, cx, cy)
            return
        if isinstance(enemy, MourgarthBoss):
            self._render_mourgarth_boss(surface, enemy, cx, cy)
            return
        if isinstance(enemy, MourgarthArmedBoss):
            self._render_mourgarth_armed_boss(surface, enemy, cx, cy)
            return
        if isinstance(enemy, TvMonsterBoss):
            self._render_tv_monster_boss(surface, enemy, cx, cy)
            return
        if isinstance(enemy, ScorpionBoss):
            self._render_scorpion_boss(surface, enemy, cx, cy)
            return
        if isinstance(enemy, CentipedeEnemy):
            self._render_centipede(surface, enemy, cx, cy)
            return
        if isinstance(enemy, TrashMonsterBoss):
            self._render_trash_monster(surface, enemy, cx, cy)
            return
        if isinstance(enemy, ChupacabraThiefEnemy):
            self._render_filhdor_chupa(surface, enemy, cx, cy)
            return
        if isinstance(enemy, PossessedCitizenEnemy):
            self._render_possessed_citizen(surface, enemy, cx, cy)
            return
        if isinstance(enemy, FinalMourgarthBoss):
            self._render_final_mourgarth(surface, enemy, cx, cy)
            return
        if isinstance(enemy, HecatoncheirFistBoss):
            self._render_hecatoncheir_fist_boss(surface, enemy, cx, cy)
            return
        if isinstance(enemy, ShadowLizard) and enemy.is_stealth_invisible:
            return
        anim = self._get_enemy_anim(enemy)
        frame = anim.current_frame(
            facing=enemy.facing,
            flash_white=enemy.hit_flash_timer > 0.0,
            frost_tint=enemy.is_slowed,
        )
        if frame is not None:
            rec_x = int(round(self._enemy_recoil.get(id(enemy), 0.0)))
            dx = int(enemy.box.centerx - frame.get_width() // 2 - cx) + rec_x
            dy = int(enemy.box.bottom - frame.get_height() + 2 - cy)
            if enemy.alive and not isinstance(enemy, CyberBeeEnemy) and not (isinstance(enemy, CarnivorousTreeEnemy) and not enemy.revealed) and not (isinstance(enemy, ShadowLizard) and enemy.is_stealth_invisible):
                sh_c = (44, 78, 36) if self.level.theme == "farm" else (8, 10, 12)
                pygame.draw.ellipse(surface, sh_c, (int(enemy.x - cx), int(enemy.box.bottom - 3 - cy), int(enemy.w), 5))
            if isinstance(enemy, CyberBeeEnemy) and not enemy.alive:
                # Spinning crash-tumble fade during 0.24s death before bee vanishes cleanly!
                ang = (0.24 - enemy.death_timer) * 720.0 * enemy.facing
                rot = pygame.transform.rotate(frame, ang)
                rot.set_alpha(max(40, int(255 * (enemy.death_timer / 0.24))))
                surface.blit(rot, (int(enemy.box.centerx - rot.get_width() // 2 - cx), int(enemy.box.centery - rot.get_height() // 2 - cy)))
            else:
                surface.blit(frame, (dx, dy))
                if isinstance(enemy, CyberBeeEnemy) and enemy.alive and enemy.state == "windup":
                    # Bright crimson-yellow sting telegraph flash!
                    pygame.draw.circle(surface, (255, 236, 76), (int(enemy.box.centerx - cx), int(enemy.box.centery - cy)), 9, 1)

        if isinstance(enemy, ShadowLizard) and enemy.active_tongue_line is not None:
            (x0, y0), (x1, y1) = enemy.active_tongue_line
            p0, p1 = (int(x0 - cx), int(y0 - cy)), (int(x1 - cx), int(y1 - cy))
            pygame.draw.line(surface, (186, 22, 34), p0, p1, 4)
            pygame.draw.line(surface, (255, 68, 62), p0, p1, 2)
            pygame.draw.circle(surface, (255, 134, 114), p1, 3)

        # Carnivorous Trap Tree (Level 8): completely stealthy until revealed; then tall thorny tendrils + grabbing vines!
        if isinstance(enemy, CarnivorousTreeEnemy) and enemy.alive and enemy.revealed:
            tcx = int(enemy.box.centerx - cx)
            top_ty = int(enemy.top_y - cy)
            bulb_y = int(enemy.y + 18 - cy)
            # Upper thorny tendrils connecting bulb up through Tier-2 canopy so it visibly menaces BOTH tiers!
            for s in (-1, 1):
                mid_x = tcx + s * int(10 + math.sin(self.time * 3.4 + s) * 3)
                pygame.draw.lines(surface, (36, 98, 42), False, [(tcx + s * 6, bulb_y), (mid_x, (bulb_y + top_ty) // 2), (tcx + s * 14, top_ty)], 3)
                pygame.draw.lines(surface, (132, 236, 118), False, [(tcx + s * 6, bulb_y), (mid_x, (bulb_y + top_ty) // 2), (tcx + s * 14, top_ty)], 1)
            if enemy.is_grabbing and enemy.grab_target_pos is not None:
                gx = int(enemy.grab_target_pos[0] - cx)
                gy = int(enemy.grab_target_pos[1] - cy)
                for s in (-1, 1):
                    ctrl_x = (tcx + gx) // 2 + s * int(12 * math.sin(self.time * 9.0 + s))
                    ctrl_y = (bulb_y + gy) // 2 - 8
                    pts = [(tcx + s * 6, bulb_y), (ctrl_x, ctrl_y), (gx + s * 6, gy - 4), (gx - s * 7, gy + 5)]
                    pygame.draw.lines(surface, (26, 78, 34), False, pts, 5)
                    pygame.draw.lines(surface, (96, 224, 108), False, pts, 2)
                # Binding thorny coils wrapped around the trapped hero!
                pulse = (255, 226, 92) if int(self.time * 12) % 2 == 0 else (112, 246, 134)
                pygame.draw.ellipse(surface, (42, 138, 54), (gx - 12, gy - 12, 24, 24), 3)
                pygame.draw.ellipse(surface, pulse, (gx - 11, gy - 6, 22, 12), 1)

        if not enemy.alive or getattr(enemy, "state", "") in ("collapse", "getup", "taunt", "flee", "fled"):
            return
        if isinstance(enemy, CarnivorousTreeEnemy) and not enemy.revealed:
            return
        if isinstance(enemy, VellEnemy) and not enemy.engaged:
            return
        if isinstance(enemy, CyberBeeEnemy):
            return
        if isinstance(enemy, ShadowLizard) and enemy.is_stealth_invisible:
            return

        if self.player.can_see_weak_spots and not (enemy.is_guarding and enemy.weak_spot_zone != "back"):
            ws = enemy.weak_spot_box()
            wx, wy = int(ws.centerx - cx), int(ws.centery - cy)
            pulse = 5 + int(math.sin(self.time * 9.0) * 1.5)
            pygame.draw.circle(surface, PALETTE["vic_green"], (wx, wy), pulse, 1)
            pygame.draw.line(surface, (238, 255, 168), (wx - pulse - 2, wy), (wx - 2, wy))
            pygame.draw.line(surface, (238, 255, 168), (wx + 2, wy), (wx + pulse + 2, wy))
            pygame.draw.line(surface, (238, 255, 168), (wx, wy - pulse - 2), (wx, wy - 2))
            pygame.draw.line(surface, (238, 255, 168), (wx, wy + 2), (wx, wy + pulse + 2))

    def _render_slash_arc(self, surface: pygame.Surface, sl, cx: int, cy: int) -> None:
        render_crescent_slash(surface, sl, cx, cy)

    def _blit_tiled_x(self, surface: pygame.Surface, img: pygame.Surface, offset_x: int, y: int) -> None:
        w = img.get_width()
        start = offset_x % w - w
        x = start
        while x < VIRTUAL_WIDTH:
            surface.blit(img, (x, y))
            x += w

    def _render_structures(self, surface: pygame.Surface, cx: int, cy: int) -> None:
        for st in self.level.structures:
            sx, sy = st.x - cx, st.y - cy
            if sx + st.w < -20 or sx > VIRTUAL_WIDTH + 20:
                continue
            stone, stone_hi, outline = (30, 32, 44), (48, 52, 68), (16, 15, 24)
            if st.kind == "ruin_tower":
                pygame.draw.rect(surface, stone, (sx, sy, st.w, st.h))
                pygame.draw.rect(surface, outline, (sx, sy, st.w, st.h), 1)
                for bx in range(sx, sx + st.w - 6, 14):
                    pygame.draw.rect(surface, stone_hi, (bx, sy - 6, 9, 6))
                pygame.draw.rect(surface, (14, 12, 22), (sx + st.w // 2 - 4, sy + 20, 8, 18))
            elif st.kind == "arch":
                pygame.draw.rect(surface, stone, (sx, sy, 14, st.h))
                pygame.draw.rect(surface, stone, (sx + st.w - 14, sy, 14, st.h))
                pygame.draw.rect(surface, stone_hi, (sx - 2, sy, st.w + 4, 14))
                pygame.draw.rect(surface, outline, (sx - 2, sy, st.w + 4, 14), 1)
            elif st.kind == "pillar":
                pygame.draw.rect(surface, stone, (sx, sy, st.w, st.h))
                pygame.draw.rect(surface, stone_hi, (sx - 2, sy, st.w + 4, 6))
                pygame.draw.rect(surface, outline, (sx, sy, st.w, st.h), 1)
            elif st.kind == "wall_segment":
                pygame.draw.rect(surface, (26, 28, 40), (sx, sy, st.w, st.h))
                for bx in range(sx, sx + st.w - 8, 22):
                    pygame.draw.rect(surface, stone_hi, (bx, sy - 5, 14, 5))

    def _render_kira_style_synced_on_creep(
        self,
        surface: pygame.Surface,
        pl: Player,
        anim: AnimationController,
        cx: int,
        cy: int,
        lunge_vis: float = 0.0,
    ) -> None:
        """Renders Kira's hood & neon suit into a sprite-local 72x76 buffer, rotates it by the EXACT
        Creep-flight tilt angle, and blits it at Kira's exact saddle offset so hood & neon stay locked to her!"""
        pad_x, pad_y = 8, 6
        local_buf = pygame.Surface((56 + pad_x * 2, 64 + pad_y * 2), pygame.SRCALPHA)
        local_cx = int(pl.box.centerx - 28) - pad_x
        local_cy = int(pl.box.bottom - 60) - pad_y
        self._render_kira_style(local_buf, local_cx, local_cy, player=pl, anim=anim)

        px = int(pl.box.centerx - 28 - cx + round(lunge_vis))
        py = int(pl.box.bottom - 60 - cy)
        if pl.kira_creep_mounting:
            u = pl.kira_creep_mount_t
            ease = 1.0 - (1.0 - u) ** 2
            py += int(ease * 12)
        elif pl.kira_creep_mounted:
            creep_rider_bob = int(math.sin(pl.kira_creep_wing_t) * 2.5)
            py += 12 + creep_rider_bob
            px -= int(pl.facing * 3)

        draw_buf = local_buf
        dx = px - pad_x
        dy = py - pad_y
        if pl.kira_creep_mounted and abs(pl.kira_creep_tilt) > 1.2:
            rt = pl.kira_creep_tilt * 0.65 if pl.facing >= 0 else -pl.kira_creep_tilt * 0.65
            draw_buf = pygame.transform.rotate(local_buf, rt)
            dx = (px + 28) - draw_buf.get_width() // 2
            dy = (py + 32) - draw_buf.get_height() // 2
        if pl.is_invisible:
            draw_buf = draw_buf.copy()
            draw_buf.set_alpha(118)
        surface.blit(draw_buf, (dx, dy))

    def _render_kira_style(
        self,
        surface: pygame.Surface,
        cx: int,
        cy: int,
        player: Optional[Player] = None,
        anim: Optional[AnimationController] = None,
    ) -> None:
        """Draws Kira's Shop visual upgrade synced pixel-for-pixel with her 56x64 sprite pose:
        1) Folded hood resting at the back collar when down.
        2) Realistic 3-phase animation ([Ctrl]): Kira reaches behind her neck with her white-sleeved
           gloved hand, pulls a soft sculpted assassin hood over her head, and lowers her arm.
        3) True head lean & forward hood tilt during run, sprint (with wind flutter!), and crouch.
        4) Pulsing NEON LIME suit illumination ([C]) synced with every pose!"""
        pl = player if player is not None else self.player
        an = anim if anim is not None else self.player_anim
        f = pl.facing
        pose = an.state
        idx = an.current_frame_index()
        if pose == "death":
            return

        # Exact frame-accurate bob, lean, torso & head origin matching tools/hero_sprites.py (56x64)!
        bob = (
            (9 if idx == 0 else 10)
            if pose == "crouch"
            else (1 if idx in (2, 3) else 0)
            if pose == "idle"
            else (2 if idx % 2 else 1)
            if pose == "sprint"
            else (1 if idx % 2 else 0)
            if pose == "run"
            else 0
        )
        lean = (
            5
            if pose == "sprint"
            else (2 if pose in ("run", "crouch") else (3 if pose == "melee" and idx in (1, 2) else (-2 if pose == "hurt" else 0)))
        )
        cx_s = 26.0 + lean
        hx_s = cx_s - (4.0 if pose == "sprint" else 6.0)
        hy_s = 13.0 + bob + (1.0 if pose == "sprint" else 0.0)

        # Forward aerodynamic hood tilt & rear fabric wind-flutter synced with running / sprinting!
        tilt = 3.8 if pose == "sprint" else (1.8 if pose == "run" else (1.2 if pose == "crouch" else 0.0))
        wind = (2.5 + math.sin(self.time * 18.0) * 1.4) if pose == "sprint" else (
            (1.2 + math.sin(self.time * 12.0) * 0.8) if pose == "run" else 0.0
        )

        # Exact sprite-local (56x64) -> virtual screen (480x270) mapper
        px_s = float(int(pl.box.centerx - 28 - cx))
        py_s = float(int(pl.box.bottom - 60 - cy))

        def pt(sx: float, sy: float) -> tuple[int, int]:
            lx = sx if f >= 0 else (55.0 - sx)
            return (int(round(px_s + lx)), int(round(py_s + sy)))

        # Key anatomical anchors in sprite-local space
        sh_x, sh_y = cx_s - 2.0, 29.0 + bob
        rest_x, rest_y = cx_s - 5.0, 36.0 + bob
        neck_x, neck_y = cx_s - 6.0, 27.0 + bob
        arc_cx, arc_cy = hx_s - 9.0, hy_s - 12.0
        brow_x, brow_y = hx_s + 14.5 + tilt, hy_s + 0.5 + tilt * 0.35

        h = pl.kira_hood_anim
        neon_on = pl.kira_neon_on
        kskin = self._actor_skin(pl)
        pulse = (int(self.time * 10) % 2 == 0)
        neon = (118, 255, 86) if pulse else (72, 238, 96)
        neon_hi = (224, 255, 198)
        # Per-skin custom hood palette & sleeve color!
        if kskin == "kira_yellow":
            hood_main, hood_shade, hood_inner, hood_fold = (198, 154, 28), (138, 102, 18), (74, 52, 10), (242, 204, 64)
            hood_rim = neon if neon_on else (255, 238, 126)
            arm_sleeve, arm_glove, arm_cuff = (242, 240, 228), (44, 38, 28), (248, 214, 72)
            rim_w = 1
        elif kskin == "kira_school":
            hood_main, hood_shade, hood_inner, hood_fold = (96, 36, 122), (62, 20, 82), (34, 12, 48), (138, 62, 172)
            hood_rim = neon if neon_on else (228, 224, 234)
            arm_sleeve, arm_glove, arm_cuff = (228, 224, 232), (242, 198, 156), (168, 78, 214)
            rim_w = 1
        elif kskin == "kira_corrupted":
            hood_main, hood_shade, hood_inner, hood_fold = (20, 24, 38), (12, 14, 24), (6, 8, 14), (42, 52, 76)
            hood_rim = neon if neon_on else (68, 246, 255)
            arm_sleeve, arm_glove, arm_cuff = (36, 44, 62), (18, 22, 32), (72, 248, 255)
            rim_w = 1
        elif kskin == "kira_alpine":
            hood_main, hood_shade, hood_inner, hood_fold = (84, 58, 126), (52, 34, 86), (28, 18, 48), (118, 90, 166)
            hood_rim = neon if neon_on else (244, 248, 255)  # Fluffy snowy fur hood rim!
            arm_sleeve, arm_glove, arm_cuff = (104, 78, 148), (72, 52, 42), (242, 246, 254)
            rim_w = 2
        elif kskin == "kira_legendary":
            hood_main, hood_shade, hood_inner, hood_fold = (24, 52, 42), (14, 32, 26), (8, 18, 14), (44, 92, 72)
            hood_rim = neon if neon_on else (78, 246, 166)  # Forest assassin emerald rim!
            arm_sleeve, arm_glove, arm_cuff = (36, 38, 46), (24, 24, 30), (78, 248, 166)
            rim_w = 1
        else:
            hood_main, hood_shade, hood_inner, hood_fold = (42, 26, 66), (26, 16, 44), (16, 10, 28), (68, 42, 104)
            hood_rim = neon if neon_on else (138, 78, 198)
            arm_sleeve, arm_glove, arm_cuff = (232, 234, 242), (42, 34, 56), (62, 240, 134)
            rim_w = 1

        def _arc_pt(t: float) -> tuple[float, float]:
            u = 1.0 - t
            return (
                u * u * neck_x + 2.0 * u * t * arc_cx + t * t * brow_x,
                u * u * neck_y + 2.0 * u * t * arc_cy + t * t * brow_y,
            )

        pull_u = 0.0 if h <= 0.28 else (1.0 if h >= 0.80 else (h - 0.28) / 0.52)
        pull_s = pull_u * pull_u * (3.0 - 2.0 * pull_u)

        # 1. SOFT SCULPTED HOOD: draped behind collar when down -> pulled in arc -> fitted rounded hood tilting with head!
        if pull_s <= 0.02:
            # Soft layered hood folded behind Kira's collar & shoulders (flows slightly back while running!)
            folded = [
                pt(cx_s - 2.0, 27.0 + bob),
                pt(cx_s - 8.0 - wind * 0.5, 27.5 + bob),
                pt(cx_s - 10.5 - wind, 31.5 + bob),
                pt(cx_s - 7.5 - wind * 0.7, 34.5 + bob),
                pt(cx_s - 2.5, 32.0 + bob),
            ]
            pygame.draw.polygon(surface, hood_main, folded)
            pygame.draw.polygon(surface, hood_inner, folded, 1)
            pygame.draw.line(surface, hood_fold, pt(cx_s - 7.5 - wind * 0.5, 29.0 + bob), pt(cx_s - 4.0, 31.0 + bob), 1)
            pygame.draw.line(surface, hood_rim, folded[1], folded[2], 1)
            edge_x, edge_y = neck_x, neck_y
        else:
            edge_x, edge_y = _arc_pt(pull_s)

            # Target points of a true rounded medieval/assassin hood (tilts forward with head during run & sprint!)
            t_tail_lo = (hx_s - 6.5 - wind, hy_s + 11.0 - tilt * 0.15)
            t_tail_hi = (hx_s - 7.0 - wind * 0.8, hy_s + 3.5 - tilt * 0.2)
            t_nape = (hx_s - 4.5 + tilt * 0.25, hy_s - 3.5 + tilt * 0.1)
            t_crown_b = (hx_s + 1.5 + tilt * 0.65, hy_s - 7.0 + tilt * 0.15)
            t_crown_f = (hx_s + 8.5 + tilt * 0.95, hy_s - 6.5 + tilt * 0.25)
            t_brow_top = (hx_s + 13.0 + tilt, hy_s - 3.5 + tilt * 0.3)
            t_peak = (brow_x, brow_y)
            # Inner cutout curving cleanly around Kira's brow, temple & cheek (leaving eyes & face open!)
            t_cut_top = (hx_s + 10.5 + tilt * 0.75, hy_s + 1.5 + tilt * 0.25)
            t_cut_mid = (hx_s + 5.0 + tilt * 0.35, hy_s + 2.0 + tilt * 0.2)
            t_cut_cheek = (hx_s + 2.5 + tilt * 0.15, hy_s + 7.5)
            t_cut_jaw = (hx_s + 3.5, hy_s + 12.5)
            t_collar_f = (cx_s + 1.5, 28.0 + bob)
            t_collar_b = (cx_s - 6.5, 28.5 + bob)

            def _lerp_from_neck(target: tuple[float, float], k: float) -> tuple[float, float]:
                kk = min(1.0, max(0.0, k))
                return (neck_x + (target[0] - neck_x) * kk, neck_y + (target[1] - neck_y) * kk)

            p_tail_lo = _lerp_from_neck(t_tail_lo, pull_s * 1.1)
            p_tail_hi = _lerp_from_neck(t_tail_hi, pull_s * 1.1)
            p_nape = _lerp_from_neck(t_nape, pull_s * 1.05)
            p_crown_b = _lerp_from_neck(t_crown_b, pull_s)
            p_crown_f = _lerp_from_neck(t_crown_f, pull_s)
            p_brow_top = _lerp_from_neck(t_brow_top, pull_s)
            p_peak = (edge_x, edge_y) if pull_s < 0.95 else t_peak
            p_cut_top = _lerp_from_neck(t_cut_top, pull_s)
            p_cut_mid = _lerp_from_neck(t_cut_mid, pull_s)
            p_cut_cheek = _lerp_from_neck(t_cut_cheek, pull_s)
            p_cut_jaw = _lerp_from_neck(t_cut_jaw, pull_s)

            # Deep inner hood shadow lining beneath the cowl lip (gives instant 3D hood depth!)
            if pull_s > 0.55:
                inner_shadow = [
                    pt(*p_peak),
                    pt(p_cut_top[0] + 1.0, p_cut_top[1] + 1.5),
                    pt(p_cut_mid[0] + 1.5, p_cut_mid[1] + 2.0),
                    pt(p_cut_cheek[0] + 1.5, p_cut_cheek[1] + 1.0),
                    pt(*p_cut_jaw),
                    pt(p_cut_cheek[0] - 1.5, p_cut_cheek[1]),
                    pt(p_cut_mid[0] - 1.5, p_cut_mid[1] - 1.0),
                ]
                pygame.draw.polygon(surface, hood_inner, inner_shadow)

            # Main sculpted soft cowl body + shoulder cape drape
            outer_poly = [
                pt(*t_collar_f),
                pt(*t_collar_b),
                pt(*p_tail_lo),
                pt(*p_tail_hi),
                pt(*p_nape),
                pt(*p_crown_b),
                pt(*p_crown_f),
                pt(*p_brow_top),
                pt(*p_peak),
                pt(*p_cut_top),
                pt(*p_cut_mid),
                pt(*p_cut_cheek),
                pt(*p_cut_jaw),
            ]
            pygame.draw.polygon(surface, hood_main, outer_poly)

            # Rear fabric shadow drape & natural cloth fold creases across the side of the hood!
            if pull_s > 0.45:
                back_drape = [
                    pt(*t_collar_b),
                    pt(*p_tail_lo),
                    pt(*p_tail_hi),
                    pt(*p_nape),
                    pt(p_nape[0] + 4.0, p_nape[1] + 5.0),
                    pt(p_cut_cheek[0] - 2.0, p_cut_cheek[1] + 2.0),
                ]
                pygame.draw.polygon(surface, hood_shade, back_drape)
                # Subtle curved fabric highlight along the dome & draped side crease
                pygame.draw.line(surface, hood_fold, pt(p_nape[0] + 2.0, p_nape[1] + 1.0), pt(p_crown_f[0] - 1.0, p_crown_f[1] + 1.5), 1)
                pygame.draw.line(surface, hood_fold, pt(p_tail_hi[0] + 2.5, p_tail_hi[1] + 2.0), pt(p_cut_jaw[0] - 2.5, p_cut_jaw[1] - 1.0), 1)

            # Crisp dark pixel outline & front turned-cowl rim (skin-matched, wide fur on Alpine, or neon lime!)
            pygame.draw.polygon(surface, (18, 15, 26), outer_poly, 1)
            rim_pts = [pt(*p_crown_f), pt(*p_brow_top), pt(*p_peak), pt(*p_cut_top), pt(*p_cut_mid), pt(*p_cut_cheek), pt(*p_cut_jaw)]
            pygame.draw.lines(surface, hood_rim, False, rim_pts, rim_w)
            if neon_on:
                pygame.draw.lines(surface, neon, False, [pt(*p_nape), pt(*p_crown_b), pt(*p_crown_f)], 1)

        # 2. REALISTIC KIRA ARM & GLOVED HAND reaching behind neck, grabbing & pulling hood over head!
        if 0.01 < h < 0.99:
            if h <= 0.28:
                t = h / 0.28
                s = t * t * (3.0 - 2.0 * t)
                hand_x = rest_x + (neck_x - rest_x) * s
                hand_y = rest_y + (neck_y - rest_y) * s
                elbow_x = sh_x - (5.0 + 3.5 * s)
                elbow_y = sh_y + 4.0 - 2.0 * s
            elif h <= 0.80:
                hand_x, hand_y = edge_x, edge_y
                lift_arc = math.sin(pull_s * math.pi)
                elbow_x = sh_x - (9.5 - 4.0 * pull_s) - 2.5 * lift_arc
                elbow_y = sh_y - 3.0 - 11.0 * lift_arc - 5.0 * pull_s
            else:
                t = (h - 0.80) / 0.19
                s = t * t * (3.0 - 2.0 * t)
                hand_x = brow_x + (rest_x - brow_x) * s
                hand_y = brow_y + (rest_y - brow_y) * s
                elbow_x = sh_x - (2.5 + 4.0 * s)
                elbow_y = sh_y - 6.0 * (1.0 - s) + 3.0 * s

            p_sh = pt(sh_x, sh_y)
            p_el = pt(elbow_x, elbow_y)
            p_ha = pt(hand_x, hand_y)
            pygame.draw.line(surface, (18, 15, 26), p_sh, p_el, 4)
            pygame.draw.line(surface, (18, 15, 26), p_el, p_ha, 4)
            pygame.draw.line(surface, arm_sleeve, p_sh, p_el, 2)
            pygame.draw.line(surface, arm_sleeve, p_el, p_ha, 2)
            wx = hand_x + (elbow_x - hand_x) * 0.25
            wy = hand_y + (elbow_y - hand_y) * 0.25
            pygame.draw.circle(surface, neon if neon_on else arm_cuff, pt(wx, wy), 2)
            pygame.draw.circle(surface, (18, 15, 26), p_ha, 3)
            pygame.draw.circle(surface, arm_glove, p_ha, 2)

        # 3. Pulsing NEON LIME suit illumination ([C]) synced with chest gem, belt, cuffs & boots!
        if neon_on:
            gx, gy = cx_s + 1.0, 32.0 + bob
            pygame.draw.polygon(surface, neon, [pt(gx, gy - 3), pt(gx + 3, gy), pt(gx, gy + 3), pt(gx - 3, gy)])
            pygame.draw.line(surface, neon_hi, pt(gx, gy - 1), pt(gx, gy + 1), 1)
            pygame.draw.line(surface, neon, pt(cx_s - 4, 40 + bob), pt(cx_s + 4, 40 + bob), 1)
            pby = int(pl.box.bottom - cy)
            pcx = int(pl.box.centerx - cx)
            pygame.draw.line(surface, neon, (pcx - 6, pby - 4), (pcx - 1, pby - 4), 2)
            pygame.draw.line(surface, neon, (pcx + 2, pby - 4), (pcx + 7, pby - 4), 2)

    def _render_art_shields(self, surface: pygame.Surface, cx: int, cy: int, dual: bool, player: Optional[Player] = None) -> None:
        """Draws imposing, towering medieval-tech crimson & gold energy kite-shields around Art!"""
        pl = player if player is not None else self.player
        pcx = int(pl.box.centerx - cx)
        pby = int(pl.box.bottom - cy)
        pulse = int(math.sin(self.time * 14.0) * 1.5)
        sides = (pl.facing, -pl.facing) if dual else (pl.facing,)

        # When Lv.2 dual shields are active, link both colossal barriers with a subtle pulsing gold-red power arc!
        if dual:
            arc_col = (255, 186, 86) if int(self.time * 16) % 2 == 0 else (238, 76, 62)
            pygame.draw.line(surface, arc_col, (pcx - 16, pby - 18), (pcx + 16, pby - 18), 1)
            pygame.draw.line(surface, (255, 232, 168), (pcx - 14, pby - 28), (pcx + 14, pby - 28), 1)

        for sdir in sides:
            sx = pcx + sdir * 16
            top_y = pby - 42 - pulse
            bot_y = pby + 1
            mid_y = (top_y + bot_y) // 2

            # 1. Radiant crimson-orange outer energy aura (pre-baked -> 60 FPS!)
            surface.blit(self._art_shield_glow, (sx - 14, mid_y - 27))

            # 2. Sculpted towering curved gothic kite-shield hull (9px thick, convex outward!)
            outer_pts = [
                (sx - sdir * 2, top_y),
                (sx + sdir * 5, top_y + 6),
                (sx + sdir * 7, mid_y),
                (sx + sdir * 5, bot_y - 6),
                (sx - sdir * 2, bot_y),
                (sx - sdir * 4, bot_y - 8),
                (sx - sdir * 3, mid_y),
                (sx - sdir * 4, top_y + 8),
            ]
            pygame.draw.polygon(surface, (196, 36, 44), outer_pts)
            pygame.draw.polygon(surface, (255, 212, 118), outer_pts, 2)

            # 3. Inner blazing crimson-orange plasma core
            inner_pts = [
                (sx, top_y + 4),
                (sx + sdir * 4, top_y + 9),
                (sx + sdir * 5, mid_y),
                (sx + sdir * 4, bot_y - 9),
                (sx, bot_y - 4),
                (sx - sdir * 2, mid_y),
            ]
            pygame.draw.polygon(surface, (246, 86, 54), inner_pts)

            # 4. Crisp radiant white-gold spine & royal crest diamond right at center!
            pygame.draw.line(surface, (255, 248, 214), (sx + sdir * 1, top_y + 6), (sx + sdir * 1, bot_y - 6), 2)
            diamond = [
                (sx + sdir * 2, mid_y - 5),
                (sx + sdir * 6, mid_y),
                (sx + sdir * 2, mid_y + 5),
                (sx - sdir * 2, mid_y),
            ]
            pygame.draw.polygon(surface, (255, 232, 138), diamond)
            pygame.draw.polygon(surface, (255, 255, 246), [(sx + sdir * 2, mid_y - 2), (sx + sdir * 4, mid_y), (sx + sdir * 2, mid_y + 2), (sx, mid_y)])

            # 5. Subtle horizontal energy ribs across the shield face
            for ry in (top_y + 12, bot_y - 12):
                pygame.draw.line(surface, (255, 224, 132), (sx - sdir * 2, ry), (sx + sdir * 4, ry), 1)

    def _render_banners(self, surface: pygame.Surface, cx: int, cy: int) -> None:
        for b in self.level.banners:
            bx, by = int(b.x - cx), int(b.y - cy)
            if -24 <= bx <= VIRTUAL_WIDTH + 24:
                sway = int(math.sin(self.time * 2.6 + b.x * 0.02) * 2)
                pygame.draw.rect(surface, (82, 72, 60), (bx - 2, by, 14, 2))
                pts = [(bx, by + 2), (bx + 10, by + 2), (bx + 10 + sway, by + b.length), (bx + 5 + sway, by + b.length - 5), (bx + sway, by + b.length)]
                pygame.draw.polygon(surface, b.color, pts)
                pygame.draw.polygon(surface, (18, 14, 22), pts, 1)

    def _render_piggy_bank(self, surface: pygame.Surface, boss: PiggyBankBoss, cx: int, cy: int) -> None:
        """Renders Giant Black-and-Gold Piggy Bank Boss with 4 writhing dark-violet tentacles,
        side whip sweeps (25 HP) and under-belly sit-slam telegraphs (50 HP)!"""
        if not boss.alive:
            return
        gy = int(self.level.ground_y - cy)
        bcx = int(boss.box.centerx - cx)
        bcy = int(boss.box.centery - cy)

        if boss.state == "whip_windup":
            wh = boss.whip_hitbox()
            pulse = (232, 92, 255) if int(self.time * 16) % 2 == 0 else (255, 214, 92)
            pygame.draw.rect(surface, pulse, (int(wh.left - cx), gy - 4, int(wh.w), 5))
        elif boss.state == "slam_windup":
            sb = boss.slam_hitbox()
            pulse = (255, 68, 48) if int(self.time * 18) % 2 == 0 else (255, 212, 72)
            pygame.draw.rect(surface, pulse, (int(sb.left - cx), gy - 5, int(sb.w), 6))

        tent_dark = (24, 14, 38)
        tent_mid = (58, 30, 86)
        tent_hi = (108, 56, 152)
        splay = 22.0 if boss.state in ("slam_drop", "slam_sit") else 0.0
        for side in (-1, 1):
            for idx_t, (ox, reach_x, phase) in enumerate(((26, 46, 0.0), (38, 72, 1.8))):
                ax = boss.box.centerx + side * ox
                ay = boss.box.bottom - 10.0
                is_whipping = (boss.state in ("whip_windup", "whip_strike") and side == boss.attack_side and idx_t == 1)
                if is_whipping:
                    if boss.state == "whip_windup":
                        wp = boss.whip_progress / 0.45
                        ex = ax + side * (48.0 + 18.0 * wp)
                        ey = boss.y - 18.0 - 16.0 * wp
                        mx = (ax + ex) * 0.5 + side * 12.0
                        my = ay - 28.0
                    else:
                        wp = min(1.0, (boss.whip_progress - 0.45) / 0.55)
                        ex = ax + side * (boss.whip_reach + 6.0)
                        ey = (boss.y - 26.0) + (boss.ground_y - (boss.y - 26.0) - 4.0) * wp
                        mx = (ax + ex) * 0.5
                        my = min(ey - 10.0, ay + 10.0)
                else:
                    sway = math.sin(self.time * 4.2 + phase + side) * 8.0
                    ex = boss.box.centerx + side * (reach_x + splay) + sway
                    ey = boss.ground_y - 2.0
                    mx = ax + side * (22.0 + splay * 0.6) + sway * 0.5
                    my = (ay + ey) * 0.5 - 12.0 + math.cos(self.time * 3.6 + phase) * 5.0

                pts = []
                for k in range(7):
                    t = k / 6.0
                    u = 1.0 - t
                    px_t = u * u * ax + 2 * u * t * mx + t * t * ex
                    py_t = u * u * ay + 2 * u * t * my + t * t * ey
                    pts.append((int(px_t - cx), int(py_t - cy)))
                for k in range(len(pts) - 1):
                    w_seg = max(3, 9 - k)
                    pygame.draw.line(surface, tent_dark, pts[k], pts[k + 1], w_seg + 2)
                    pygame.draw.line(surface, tent_mid, pts[k], pts[k + 1], w_seg)
                    pygame.draw.line(surface, tent_hi, pts[k], pts[k + 1], max(1, w_seg - 4))
                if is_whipping:
                    pygame.draw.circle(surface, (255, 212, 92), pts[-1], 4)

        sh_w = int(boss.w + (16 if boss.state in ("slam_drop", "slam_sit") else 0))
        pygame.draw.ellipse(surface, (14, 10, 22), (bcx - sh_w // 2, gy - 4, sh_w, 8))

        f_idx = int(self.time * 5.5) % len(self.piggy_body_frames)
        if boss.hit_flash_timer > 0.0:
            bf = self.piggy_body_flash[f_idx]
        elif boss.is_slowed:
            bf = self.piggy_body_frost[f_idx]
        else:
            bf = self.piggy_body_frames[f_idx]
        shake_x = int(math.sin(self.time * 48.0) * 2.5) if boss.state == "slam_windup" else 0
        surface.blit(bf, (bcx - bf.get_width() // 2 + shake_x, bcy - bf.get_height() // 2))

        if self.player.can_see_weak_spots:
            ws = boss.weak_spot_box()
            wx, wy = int(ws.centerx - cx), int(ws.centery - cy)
            pulse = 6 + int(math.sin(self.time * 9.0) * 1.5)
            pygame.draw.circle(surface, PALETTE["vic_green"], (wx, wy), pulse, 1)

    def _render_karkinos(self, surface: pygame.Surface, boss: KarkinosBoss, cx: int, cy: int) -> None:
        """Renders Giant Living-Gate Boss Karkinos: molten-cracked stone shell + articulated giant claw!"""
        if boss.fallen_into_abyss:
            return
        # Floor danger highlight under slamming claw!
        if boss.state == "slam_windup":
            dx = int(boss.target_slam_x - cx)
            gy = int(self.level.ground_y - cy)
            pulse = (255, 76, 54) if int(self.time * 16) % 2 == 0 else (255, 206, 72)
            pygame.draw.rect(surface, pulse, (dx + 4, gy - 4, int(boss.claw_w - 8), 5))

        # Molten seismic aura telegraph around Karkinos's body right before its 2s 40 HP shockwave!
        if boss.shockwave_charging:
            swb = boss.shockwave_box
            gy = int(self.level.ground_y - cy)
            prog = 1.0 - max(0.0, boss.shockwave_timer / max(0.01, boss.shockwave_warn_time))
            pulse = (255, 92, 48) if int(self.time * 20) % 2 == 0 else (255, 218, 84)
            pygame.draw.rect(surface, pulse, (int(swb.left - cx), gy - 4, int(swb.w), 5))
            ring_r = int(24 + prog * 46)
            pygame.draw.circle(surface, pulse, (int(boss.box.centerx - cx), gy - 14), ring_r, 2)

        # Body sprite (pre-baked flash/frost variants -> zero per-frame allocations!)
        f_idx = int(self.time * 4.5) % len(self.karkinos_body_frames)
        if boss.hit_flash_timer > 0.0:
            bf = self.karkinos_body_flash[f_idx]
        elif boss.is_slowed:
            bf = self.karkinos_body_frost[f_idx]
        else:
            bf = self.karkinos_body_frames[f_idx]
        bx = int(boss.box.centerx - bf.get_width() // 2 - cx)
        by = int(boss.box.bottom - bf.get_height() + 4 - cy)
        surface.blit(bf, (bx, by))

        # Articulated Giant Stone Arm Cable + Giant Pincer Claw (x2 WEAK POINT!)
        arm_start = (int(boss.x + 22 - cx), int(boss.y + 52 - cy))
        arm_end = (int(boss.claw_x + boss.claw_w - 6 - cx), int(boss.claw_y + boss.claw_h * 0.5 - cy))
        pygame.draw.line(surface, (42, 44, 56), arm_start, arm_end, 10)
        pygame.draw.line(surface, (96, 100, 114), arm_start, arm_end, 6)
        pygame.draw.line(surface, (255, 198, 54), arm_start, arm_end, 2)

        cl_idx = 1 if boss.claw_snapping else 0
        cf = self.karkinos_claw_flash[cl_idx] if boss.hit_flash_timer > 0.0 else self.karkinos_claw_frames[cl_idx]
        clx = int(boss.claw_x - 4 - cx)
        cly = int(boss.claw_y - 7 - cy)
        surface.blit(cf, (clx, cly))
        # Subtle pulsing golden outline on stuck/vulnerable claw; fiery danger glow during claw_return!
        if boss.state in ("claw_stuck", "claw_low"):
            gc = (255, 224, 96) if int(self.time * 10) % 2 == 0 else (246, 146, 44)
            pygame.draw.rect(surface, gc, (int(boss.claw_x - cx), int(boss.claw_y - cy), int(boss.claw_w), int(boss.claw_h)), 1)
        elif boss.state == "claw_return":
            pygame.draw.rect(surface, (255, 76, 48), (int(boss.claw_x - cx), int(boss.claw_y - cy), int(boss.claw_w), int(boss.claw_h)), 2)

        # Vic's active weak-spot reticle on Karkinos (claw OR body +5 bonus!)
        if self.player.can_see_weak_spots and boss.alive:
            ws = boss.weak_spot_box()
            wx, wy = int(ws.centerx - cx), int(ws.centery - cy)
            pulse = 6 + int(math.sin(self.time * 9.0) * 1.5)
            pygame.draw.circle(surface, PALETTE["vic_green"], (wx, wy), pulse, 1)
            pygame.draw.line(surface, (238, 255, 168), (wx - pulse - 2, wy), (wx - 2, wy))
            pygame.draw.line(surface, (238, 255, 168), (wx + 2, wy), (wx + pulse + 2, wy))
            pygame.draw.line(surface, (238, 255, 168), (wx, wy - pulse - 2), (wx, wy - 2))
            pygame.draw.line(surface, (238, 255, 168), (wx, wy + 2), (wx, wy + pulse + 2))

    def _render_tower_backdrop(self, surface: pygame.Surface, cx: int, cy: int) -> None:
        self._blit_tiled_x(surface, self.tower_bg, int(-cx * 0.25), int(-cy * 0.15))
        # Subtle drifting CRT signal dust particles!
        for i in range(14):
            dx = (i * 47 + int(self.time * 14)) % VIRTUAL_WIDTH
            dy = (i * 31 + int(math.sin(self.time * 1.8 + i) * 18)) % VIRTUAL_HEIGHT
            col = (118, 248, 255) if i % 2 == 0 else (168, 128, 255)
            surface.set_at((dx, dy), col)

    def _render_tv_cubes(self, surface: pygame.Surface, cx: int, cy: int) -> None:
        if not isinstance(self.director, (CommunicationTowerDirector, WaveArenaDirector)):
            return
        if not self.level.tv_cubes:
            return
        for c in self.director.cubes:
            rx, ry, rw, rh = int(c.x - cx), int(c.y - cy), int(c.w), int(c.h)
            if rx + rw < -16 or rx > VIRTUAL_WIDTH + 16 or ry + rh < -24 or ry > VIRTUAL_HEIGHT + 24:
                continue
            if not c.is_active:
                # Deleted TV cube: flickering cyan wireframe outline & tiny respawn shimmer!
                if int(self.time * 10) % 2 == 0:
                    pygame.draw.rect(surface, (68, 198, 212), (rx, ry, rw, rh), 1)
                else:
                    pygame.draw.rect(surface, (36, 98, 118), (rx + 2, ry + 2, rw - 4, rh - 4), 1)
                continue
            # Hanging communication wire above non-arena floating TV cubes
            if not c.is_arena:
                pygame.draw.line(surface, (28, 52, 66), (rx + rw // 2, max(0, ry - 60)), (rx + rw // 2, ry), 2)
            # TV-cube outer casing (3D retro CRT monitor bevel!)
            casing = (52, 108, 118) if c.is_arena else (44, 86, 98)
            if c.is_spawn:
                casing = (62, 128, 134)
            pygame.draw.rect(surface, (22, 42, 52), (rx, ry, rw, rh))
            pygame.draw.rect(surface, casing, (rx + 1, ry + 1, rw - 2, rh - 2))
            pygame.draw.rect(surface, (112, 198, 206), (rx, ry, rw, 2))
            pygame.draw.rect(surface, (14, 24, 34), (rx, ry, rw, rh), 1)

            # Inner CRT Glass Screen: Static OR Blazing Fire Video OR Trap Flash!
            sx, sy, sw, sh = rx + 5, ry + 5, max(8, rw - 10), max(8, rh - 10)
            if c.is_burning:
                # Blazing Fire Video playing on screen + dancing flames above top edge!
                pygame.draw.rect(surface, (168, 42, 16), (sx, sy, sw, sh))
                for fx in range(sx + 2, sx + sw - 2, 5):
                    fh = 5 + int(abs(math.sin(self.time * 16.0 + fx)) * (sh - 5))
                    pygame.draw.rect(surface, (252, 148, 32), (fx, sy + sh - fh, 4, fh))
                    pygame.draw.rect(surface, (255, 232, 92), (fx + 1, sy + sh - max(2, fh // 2), 2, max(2, fh // 2)))
                for tx in range(rx + 6, rx + rw - 6, 8):
                    fl_h = 5 + int(abs(math.sin(self.time * 18.0 + tx * 0.4)) * 7)
                    pygame.draw.polygon(surface, (255, 132, 28), [(tx - 3, ry), (tx, ry - fl_h), (tx + 3, ry)])
                    pygame.draw.polygon(surface, (255, 236, 108), [(tx - 1, ry), (tx, ry - max(2, fl_h - 3)), (tx + 1, ry)])
            elif c.delete_warn_timer > 0.0:
                # Flashing magenta-red CRT glitch warning before the cube vanishes!
                flash_on = int(self.time * 16.0) % 2 == 0
                pygame.draw.rect(surface, (154, 28, 68) if flash_on else (58, 22, 46), (sx, sy, sw, sh))
                for wx_s in range(sx, sx + sw, 8):
                    pygame.draw.line(surface, (255, 92, 152) if flash_on else (255, 198, 92), (wx_s, sy + sh - 1), (min(sx + sw - 1, wx_s + 5), sy), 2)
                pygame.draw.rect(surface, (255, 76, 138) if flash_on else (255, 224, 102), (rx - 1, ry - 1, rw + 2, rh + 2), 2)
            elif c.trap_flash > 0.0:
                pygame.draw.rect(surface, (82, 224, 248), (sx, sy, sw, sh))
                pygame.draw.rect(surface, (224, 255, 255), (sx, sy, sw, sh), 1)
            else:
                pygame.draw.rect(surface, (36, 68, 82), (sx, sy, sw, sh))
                # Soft glowing static scanline + glass sheen!
                scan_y = sy + int((self.time * 24.0 + c.static_phase * 5.0) % max(1, sh))
                pygame.draw.line(surface, (92, 186, 198), (sx, scan_y), (sx + sw - 1, scan_y), 1)
                if int(self.time * 12 + c.cube_id) % 5 == 0:
                    gx = sx + (c.cube_id * 11 + int(self.time * 30)) % max(1, sw - 4)
                    pygame.draw.rect(surface, (162, 242, 248), (gx, sy + 2, 4, 2))
                pygame.draw.line(surface, (132, 214, 222), (sx + 2, sy + 2), (sx + min(12, sw - 3), sy + 2), 1)
            # Tiny status LED on TV bezel
            led_c = (255, 76, 48) if c.is_burning else (96, 255, 168)
            pygame.draw.circle(surface, led_c, (rx + rw - 3, ry + rh - 3), 1)

    def _render_tv_monster_boss(self, surface: pygame.Surface, boss: TvMonsterBoss, cx: int, cy: int) -> None:
        if boss.state == "gone":
            return
        bcx = int(boss.box.centerx - cx)
        bby = int(boss.box.bottom - cy)
        if boss.hit_flash_timer > 0.0:
            frames = self.tv_flash_r if boss.facing >= 0 else self.tv_flash_l
        elif boss.anim_key == "crawl":
            frames = self.tv_crawl_r if boss.facing >= 0 else self.tv_crawl_l
        elif boss.anim_key == "teleport":
            frames = self.tv_tp_r if boss.facing >= 0 else self.tv_tp_l
        elif boss.anim_key == "remote":
            frames = self.tv_remote_r if boss.facing >= 0 else self.tv_remote_l
        elif boss.anim_key == "attack":
            frames = self.tv_atk_r if boss.facing >= 0 else self.tv_atk_l
        else:
            frames = self.tv_idle_r if boss.facing >= 0 else self.tv_idle_l
        fps = 8.0 if boss.anim_key in ("attack", "teleport") else (4.0 if boss.anim_key == "crawl" else 5.5)
        f_idx = min(len(frames) - 1, int(boss.anim_time * fps)) if boss.anim_key == "crawl" else (int(self.time * fps) % len(frames))
        bf = frames[f_idx]
        surface.blit(bf, (bcx - bf.get_width() // 2, bby - bf.get_height() + 8))

        # Glowing remote-control targeting beam when firing remote ability!
        if boss.remote_beam_timer > 0.0 and boss.remote_beam_target is not None:
            tx, ty = int(boss.remote_beam_target[0] - cx), int(boss.remote_beam_target[1] - cy)
            bcol = (255, 118, 48) if boss.remote_kind == "fire" else ((255, 68, 128) if boss.remote_kind == "delete" else (96, 248, 255))
            pygame.draw.line(surface, bcol, (bcx + boss.facing * 20, int(boss.y + 22 - cy)), (tx, ty), 2)
            pygame.draw.circle(surface, (255, 255, 255), (tx, ty), 4, 1)

        # Vic's weak-spot reticle (+5 melee damage!)
        if self.player.can_see_weak_spots and boss.alive:
            ws = boss.weak_spot_box()
            wx, wy = int(ws.centerx - cx), int(ws.centery - cy)
            pulse = 6 + int(math.sin(self.time * 9.0) * 1.5)
            pygame.draw.circle(surface, PALETTE["vic_green"], (wx, wy), pulse, 1)
            pygame.draw.line(surface, (238, 255, 168), (wx - pulse - 2, wy), (wx - 2, wy))
            pygame.draw.line(surface, (238, 255, 168), (wx + 2, wy), (wx + pulse + 2, wy))
            pygame.draw.line(surface, (238, 255, 168), (wx, wy - pulse - 2), (wx, wy - 2))
            pygame.draw.line(surface, (238, 255, 168), (wx, wy + 2), (wx, wy + pulse + 2))

    def _draw_turquoise_rail(
        self,
        surface: pygame.Surface,
        x0: float,
        y0: float,
        x1: float,
        y1: float,
        trestle_bottom: Optional[int] = None,
    ) -> None:
        """Draws real 16-bit glowing turquoise mine rails with wooden railway sleepers and optional trestle piers."""
        dx = x1 - x0
        dy = y1 - y0
        length = max(1.0, math.hypot(dx, dy))
        # Optional wooden trestle support columns descending into chasm
        if trestle_bottom is not None:
            pier_step = 42
            n_piers = max(1, int(length // pier_step))
            prev_pt: Optional[tuple[int, int]] = None
            for i in range(n_piers + 1):
                t = i / max(1, n_piers)
                px = int(x0 + dx * t)
                py = int(y0 + dy * t)
                if -24 <= px <= VIRTUAL_WIDTH + 24 and py < trestle_bottom:
                    pygame.draw.rect(surface, (46, 32, 24), (px - 3, py + 2, 6, trestle_bottom - py))
                    pygame.draw.line(surface, (82, 58, 42), (px - 2, py + 2), (px - 2, trestle_bottom), 1)
                    if prev_pt is not None and abs(px - prev_pt[0]) <= 56:
                        # Cross-bracing X timbers between piers
                        mid_y = min(trestle_bottom - 4, max(py, prev_pt[1]) + 28)
                        pygame.draw.line(surface, (64, 44, 32), (prev_pt[0], prev_pt[1] + 5), (px, mid_y), 2)
                        pygame.draw.line(surface, (64, 44, 32), (px, py + 5), (prev_pt[0], mid_y), 2)
                    prev_pt = (px, py)
        # Wooden rail bed + sleepers
        pygame.draw.line(surface, (54, 38, 28), (int(x0), int(y0 + 3)), (int(x1), int(y1 + 3)), 4)
        n_ties = max(2, int(length // 12))
        for i in range(n_ties + 1):
            t = i / n_ties
            tx = int(x0 + dx * t)
            ty = int(y0 + dy * t)
            if -8 <= tx <= VIRTUAL_WIDTH + 8:
                pygame.draw.rect(surface, (94, 68, 48), (tx - 2, ty + 1, 5, 4))
                pygame.draw.rect(surface, (36, 24, 18), (tx - 2, ty + 4, 5, 1))
        # Double glowing turquoise rails!
        pygame.draw.line(surface, (20, 128, 134), (int(x0), int(y0 + 1)), (int(x1), int(y1 + 1)), 4)
        pygame.draw.line(surface, (52, 228, 224), (int(x0), int(y0)), (int(x1), int(y1)), 3)
        pygame.draw.line(surface, (198, 255, 252), (int(x0), int(y0 - 1)), (int(x1), int(y1 - 1)), 1)

    def _draw_minecart_with_rider(
        self,
        surface: pygame.Surface,
        sx: float,
        sy: float,
        angle: float = 0.0,
        moving: bool = False,
        facing: int = 1,
        with_hero: bool = False,
        with_fuel: bool = False,
    ) -> None:
        """Draws the animated 48x28 spoked-wheel minecart with the hero's head & shoulders clearly visible inside!"""
        frames = self.minecart_frames if facing >= 0 else self.minecart_frames_l
        f_idx = int(self.time * 14.0) % len(frames) if moving else 0
        cart = frames[f_idx]
        comp = pygame.Surface((64, 70), pygame.SRCALPHA)
        cx_loc, cy_loc = 8, 36
        if with_hero:
            hf = self.player_anim.current_frame(facing=facing)
            if hf is not None:
                # Crop from the actual visible top of the hero's head so FULL head, eyes, face & shoulders clearly show above the cart rim!
                bb = hf.get_bounding_rect()
                top_y = bb.top if bb.height > 0 else 0
                vis_h = min(hf.get_height() - top_y, 26)
                upper = hf.subsurface(pygame.Rect(0, top_y, hf.get_width(), max(1, vis_h)))
                comp.blit(upper, (cx_loc + 24 - hf.get_width() // 2, cy_loc - 21))
        if with_fuel:
            # Pile of glowing turquoise crystal chunks stacked beside the hero in the cart!
            for ox, oy, ch in ((8, 3, 11), (14, 1, 13), (34, 2, 12), (40, 4, 10)):
                px_c = cx_loc + ox
                py_c = cy_loc + oy + 7
                pygame.draw.polygon(comp, (42, 206, 204), [(px_c - 4, py_c), (px_c, py_c - ch), (px_c + 4, py_c)])
                pygame.draw.polygon(comp, (186, 255, 252), [(px_c - 2, py_c - 2), (px_c, py_c - ch + 2), (px_c + 1, py_c - 3)])
        # Cart body & spinning wheels drawn IN FRONT of rider's waist!
        comp.blit(cart, (cx_loc, cy_loc))
        if abs(angle) > 0.5:
            rot = pygame.transform.rotate(comp, angle)
            surface.blit(rot, (int(sx + 24 - rot.get_width() // 2), int(sy + 4 - rot.get_height() // 2)))
        else:
            surface.blit(comp, (int(sx - cx_loc), int(sy - cy_loc)))

    def _render_minecart_panorama(self, surface: pygame.Surface) -> None:
        """Full-screen multi-layer Panoramic Crystal Mine Shaft Ride (downhill to cavern/village, UPHILL back to surface!)."""
        assert isinstance(self.director, FuelMineDirector)
        fm = self.director
        t = fm.ride_panorama_t
        d = fm.ride_dir  # +1 downhill (left-top -> right-bottom), -1 UPHILL (right-bottom -> left-top!)

        # Layer 1: Deep rocky crystal cavern background scrolling smoothly (slower scenic pace!)
        scroll_far = int(t * 290.0 * d)
        self._blit_tiled_x(surface, self.mine_cave_bg, -scroll_far, 0)

        # Glowing turquoise chasm mist rising from the mine depths below
        mist = pygame.Surface((VIRTUAL_WIDTH, 66), pygame.SRCALPHA)
        for yy in range(66):
            a = int(105 * (yy / 66.0) ** 1.4)
            pygame.draw.line(mist, (28, 168, 174, a), (0, yy), (VIRTUAL_WIDTH, yy))
        surface.blit(mist, (0, VIRTUAL_HEIGHT - 66))

        # Layer 2: Timber mine shaft frames, hanging lanterns & glowing crystal pockets
        scroll_mid = int(t * 510.0 * d)
        self._blit_tiled_x(surface, self.mine_shaft_mid, -scroll_mid, 0)

        # Layer 3: Sweeping panoramic glowing turquoise rail trestle across the crystal gorge!
        # Same sloped shaft rail (high on left y=108, low on right y=210):
        #   - Going DOWN (d=+1): cart rides left -> right (DOWNHILL from y~144 to y~176!)
        #   - Going UP   (d=-1): cart rides right -> left (UPHILL   from y~176 UP to y~144!)
        y_left, y_right = 108.0, 210.0
        slope_deg = -11.5

        # Distant second background track silhouette across the deep chasm
        bg_y0, bg_y1 = 76, 134
        pygame.draw.line(surface, (18, 86, 94), (0, bg_y0), (VIRTUAL_WIDTH, bg_y1), 2)
        for bx in range(-((scroll_far // 2) % 52), VIRTUAL_WIDTH + 52, 52):
            bt = bx / float(VIRTUAL_WIDTH)
            by = int(bg_y0 + (bg_y1 - bg_y0) * bt)
            pygame.draw.line(surface, (24, 34, 42), (bx, by), (bx, VIRTUAL_HEIGHT), 2)

        # Main foreground sloping turquoise rail track with scrolling wooden trestle piers!
        pier_phase = (int(t * 680.0 * d)) % 48
        for px in range(-pier_phase, VIRTUAL_WIDTH + 60, 48):
            pt = max(0.0, min(1.0, px / float(VIRTUAL_WIDTH)))
            py = int(y_left + (y_right - y_left) * pt)
            pygame.draw.rect(surface, (46, 32, 24), (px - 3, py + 3, 7, VIRTUAL_HEIGHT - py))
            pygame.draw.line(surface, (84, 58, 42), (px - 2, py + 3), (px - 2, VIRTUAL_HEIGHT), 1)
            nx = px + 48
            ny = int(y_left + (y_right - y_left) * min(1.0, nx / float(VIRTUAL_WIDTH)))
            pygame.draw.line(surface, (62, 44, 32), (px, py + 8), (nx, ny + 38), 2)
            pygame.draw.line(surface, (62, 44, 32), (nx, ny + 8), (px, py + 38), 2)
        self._draw_turquoise_rail(surface, -16, y_left - 3, VIRTUAL_WIDTH + 16, y_right + 3)

        # Animated Minecart with Hero clearly visible inside riding downhill (d=+1) OR genuinely UPHILL (d=-1)!
        cart_sx = (176.0 + 108.0 * t) if d > 0 else (296.0 - 116.0 * t)
        rail_y_at_cart = y_left + (y_right - y_left) * ((cart_sx + 24.0) / float(VIRTUAL_WIDTH))
        bounce = math.sin(self.time * 28.0) * 1.2
        cart_sy = rail_y_at_cart - 25.0 + bounce

        # Warm headlamp light cone projecting forward along the slope (down-right on descent, UP-LEFT on ascent!)
        cone = pygame.Surface((VIRTUAL_WIDTH, VIRTUAL_HEIGHT), pygame.SRCALPHA)
        lamp_x = int(cart_sx + (44 if d > 0 else 4))
        lamp_y = int(cart_sy + 14)
        far_x = lamp_x + (135 if d > 0 else -135)
        far_y = lamp_y + (28 if d > 0 else -28)
        pygame.draw.polygon(cone, (168, 255, 248, 42), [(lamp_x, lamp_y), (far_x, far_y - 24), (far_x, far_y + 24)])
        surface.blit(cone, (0, 0))

        self._draw_minecart_with_rider(
            surface,
            cart_sx,
            cart_sy,
            angle=slope_deg,
            moving=True,
            facing=d,
            with_hero=True,
            with_fuel=(fm.fuel >= 100 or d < 0),
        )

        # Flying rail sparks streaming behind the spinning steel wheels!
        for i in range(10):
            sp_phase = (self.time * 8.0 + i * 0.37) % 1.0
            wx = int(cart_sx + (12 if d > 0 else 36) - d * (6 + sp_phase * 52))
            wy = int(rail_y_at_cart - 2 - (sp_phase * 12) * d + math.sin(i * 2.7 + self.time * 18) * 3)
            col = (188, 255, 252) if i % 2 == 0 else (255, 224, 112)
            pygame.draw.rect(surface, col, (wx, wy, 2 if sp_phase < 0.5 else 1, 2 if sp_phase < 0.5 else 1))

        # Layer 5: Foreground dark rock beams & glowing crystal clusters zipping past
        fg_scroll = int(t * 920.0 * d) % 210
        for fx in range(-fg_scroll, VIRTUAL_WIDTH + 210, 210):
            pygame.draw.rect(surface, (10, 16, 22), (fx, 0, 18, 48))
            pygame.draw.line(surface, (42, 162, 164), (fx + 17, 0), (fx + 17, 46), 1)
            pygame.draw.line(surface, (36, 48, 56), (fx + 9, 46), (fx + 9, 58), 1)
            pygame.draw.circle(surface, (255, 226, 128), (fx + 9, 60), 3)
            pygame.draw.polygon(surface, (8, 24, 30), [(fx + 64, VIRTUAL_HEIGHT), (fx + 74, VIRTUAL_HEIGHT - 28), (fx + 86, VIRTUAL_HEIGHT)])
            pygame.draw.polygon(surface, (48, 214, 210), [(fx + 71, VIRTUAL_HEIGHT), (fx + 75, VIRTUAL_HEIGHT - 22), (fx + 79, VIRTUAL_HEIGHT)])

    def _render_mine_backdrop(self, surface: pygame.Surface, cx: int, cy: int) -> None:
        if not isinstance(self.director, FuelMineDirector):
            return
        fm = self.director
        if fm.zone == "scrap":
            # Level 21 Start: Daytime Scrap Island over the ocean where the hover-aircraft was left!
            self._blit_tiled_x(surface, self.junk_island_bg, int(-cx * 0.16), 0)
            for mx_m in (120, 420, 740, 1000):
                sx_m = int(mx_m - cx * 0.48)
                if -140 <= sx_m <= VIRTUAL_WIDTH + 60:
                    surface.blit(self.junk_mound_bg, (sx_m, fm.active_ground_y() - self.junk_mound_bg.get_height() + 4 - cy))
            return
        if fm.zone == "surface":
            # Brighter Alpine Castle surface (like Level 4 Castle, lighter sky!)
            surface.blit(self.shop_sky, (0, 0))
            self._blit_tiled_x(surface, self.mountains, int(-cx * 0.18), 58)
            self._blit_tiled_x(surface, self.pines, int(-cx * 0.42), 118)
            self._render_structures(surface, cx, cy)
            self._render_banners(surface, cx, cy)
            # Open carved stone & timber Mine Shaft Portal on the right (NO solid wall blocking rails!)
            mx = int(952 - cx)
            gy = self.level.ground_y - cy
            if -210 <= mx <= VIRTUAL_WIDTH + 40:
                # Rocky hillside mound embracing the mine tunnel
                pygame.draw.polygon(surface, (38, 48, 56), [(mx - 12, gy), (mx + 14, gy - 98), (mx + 200, gy - 118), (mx + 200, gy + 50), (mx - 12, gy + 50)])
                pygame.draw.polygon(surface, (52, 64, 74), [(mx - 6, gy), (mx + 18, gy - 92), (mx + 76, gy - 96), (mx + 64, gy)])
                # Deep dark open mine tunnel interior sloping downwards!
                pygame.draw.polygon(surface, (6, 12, 18), [(mx + 12, gy + 44), (mx + 12, gy - 68), (mx + 195, gy - 68), (mx + 195, gy + 44)])
                # Soft glowing turquoise crystals seated on rocky shelves inside the dark tunnel
                t_glow = pygame.Surface((32, 32), pygame.SRCALPHA)
                pygame.draw.circle(t_glow, (38, 198, 194, 48), (16, 16), 14)
                pygame.draw.circle(t_glow, (96, 248, 240, 68), (16, 16), 7)
                for i in range(3):
                    gx_in = mx + 52 + i * 44
                    gy_in = gy - 20 + i * 10
                    surface.blit(t_glow, (gx_in - 16, gy_in - 16))
                    # Textured basalt rock outcrop beneath each crystal cluster
                    pygame.draw.polygon(
                        surface,
                        (24, 34, 44),
                        [(gx_in - 9, gy_in + 12), (gx_in - 6, gy_in + 6), (gx_in + 6, gy_in + 5), (gx_in + 10, gy_in + 12)],
                    )
                    pygame.draw.line(surface, (46, 62, 76), (gx_in - 6, gy_in + 6), (gx_in + 6, gy_in + 5), 1)
                    pygame.draw.polygon(surface, (36, 186, 184), [(gx_in - 5, gy_in + 7), (gx_in - 2, gy_in - 2), (gx_in, gy_in + 7)])
                    pygame.draw.polygon(surface, (64, 232, 224), [(gx_in - 2, gy_in + 7), (gx_in + 1, gy_in - 7), (gx_in + 4, gy_in + 7)])
                    pygame.draw.line(surface, (186, 255, 252), (gx_in + 1, gy_in - 6), (gx_in + 1, gy_in + 5), 1)
                # Sturdy wooden mine entrance beams + header sign
                pygame.draw.rect(surface, (82, 56, 38), (mx + 4, gy - 78, 12, 82))
                pygame.draw.rect(surface, (112, 80, 54), (mx + 6, gy - 76, 4, 78))
                pygame.draw.rect(surface, (96, 68, 46), (mx - 2, gy - 84, 198, 12))
                pygame.draw.rect(surface, (128, 94, 66), (mx, gy - 82, 194, 4))
                # Hanging warm entrance lantern + crystal ore clusters bedded in dark rock sockets above the beam
                pygame.draw.line(surface, (36, 32, 34), (mx + 24, gy - 72), (mx + 24, gy - 60), 1)
                pygame.draw.circle(surface, (255, 228, 124), (mx + 24, gy - 58), 4)
                for crx in (mx + 38, mx + 82, mx + 128):
                    pygame.draw.polygon(surface, (30, 40, 48), [(crx - 9, gy - 84), (crx - 6, gy - 89), (crx + 7, gy - 89), (crx + 10, gy - 84)])
                    pygame.draw.polygon(surface, (42, 198, 196), [(crx - 6, gy - 85), (crx - 3, gy - 94), (crx, gy - 85)])
                    pygame.draw.polygon(surface, (76, 242, 232), [(crx - 2, gy - 85), (crx + 1, gy - 97), (crx + 5, gy - 85)])
                    pygame.draw.line(surface, (196, 255, 252), (crx + 1, gy - 96), (crx + 1, gy - 86), 1)
        elif fm.zone == "cavern":
            # Deep multi-layered Crystal Mine Cavern over a glowing chasm!
            self._blit_tiled_x(surface, self.mine_cave_bg, int(-cx * 0.24), 0)
            self._blit_tiled_x(surface, self.mine_shaft_mid, int(-cx * 0.52), 0)
            # Glowing turquoise mist rising from the chasm beneath the suspended platform
            mist = pygame.Surface((VIRTUAL_WIDTH, 58), pygame.SRCALPHA)
            for yy in range(58):
                a = int(115 * (yy / 58.0) ** 1.4)
                pygame.draw.line(mist, (24, 162, 168, a), (0, yy), (VIRTUAL_WIDTH, yy))
            surface.blit(mist, (0, VIRTUAL_HEIGHT - 58))
            # Giant glowing turquoise crystal cluster on the right side of the suspended platform (boss lair!)
            vx = int(688 - cx)
            gy = fm.cavern_ground_y - cy
            if -100 <= vx <= VIRTUAL_WIDTH + 60:
                surface.blit(self.mine_crystal_vein, (vx, gy - self.mine_crystal_vein.get_height() + 4))
                surface.blit(self.mine_crystal_vein, (vx + 46, gy - self.mine_crystal_vein.get_height() + 14))
        else:
            if fm.prosperous_village:
                # Level 21: 4K Filhdor — Flourished, stately, manicured medieval town!
                self._blit_tiled_x(surface, self.filhdor_village_bg, int(-cx * 0.25), 0)
                gy = fm.village_ground_y - cy
                village_houses = (
                    (226, False),
                    (404, True),
                    (580, False),
                    (762, True),
                    (960, False),
                    (1148, True),
                    (1332, False),
                    (1510, True),
                )
                # Sturdy carved oak sky-bridges with golden lanterns linking upper galleries!
                for bx0, bx1, by_b in ((508, 768, gy - 62), (866, 1154, gy - 66), (1252, 1516, gy - 62)):
                    sx0, sx1 = int(bx0 - cx), int(bx1 - cx)
                    if sx1 >= -20 and sx0 <= VIRTUAL_WIDTH + 20:
                        pygame.draw.rect(surface, (82, 54, 34), (sx0, by_b, sx1 - sx0, 5))
                        pygame.draw.line(surface, (148, 104, 62), (sx0, by_b), (sx1, by_b), 1)
                        pygame.draw.line(surface, (238, 198, 92), (sx0, by_b - 9), (sx1, by_b - 9), 1)
                        for rx_p in range(sx0 + 10, sx1 - 6, 18):
                            pygame.draw.line(surface, (96, 66, 42), (rx_p, by_b - 9), (rx_p, by_b), 2)
                            if (rx_p // 18) % 2 == 0:
                                pygame.draw.circle(surface, (255, 228, 126), (rx_p, by_b + 7), 2)

                # Stately 1-story & 2-story stone-and-half-timber medieval manors!
                for idx_h, (hx, is_tall) in enumerate(village_houses):
                    sx = int(hx - cx)
                    img = self.filhdor_hut_tall if is_tall else self.filhdor_hut
                    if -140 <= sx <= VIRTUAL_WIDTH + 40:
                        surface.blit(img, (sx, gy - img.get_height() + 2))
                        # Manicured stone planter box with blooming flowers beside each manor!
                        pl_x = sx - 20
                        pygame.draw.rect(surface, (118, 124, 138), (pl_x, gy - 10, 18, 10))
                        pygame.draw.rect(surface, (164, 170, 184), (pl_x - 1, gy - 11, 20, 2))
                        pygame.draw.rect(surface, (46, 154, 84), (pl_x + 1, gy - 14, 16, 4))
                        for fx_o, fc_o in ((3, (246, 78, 92)), (8, (255, 224, 108)), (13, (86, 242, 236))):
                            pygame.draw.rect(surface, fc_o, (pl_x + fx_o, gy - 15, 2, 2))
                        # Wrought-iron medieval lamppost every second house!
                        if idx_h % 2 == 1:
                            lp_x = sx - 26
                            pygame.draw.rect(surface, (36, 42, 54), (lp_x - 1, gy - 44, 3, 44))
                            pygame.draw.rect(surface, (238, 198, 92), (lp_x - 3, gy - 48, 7, 6))
                            pygame.draw.circle(surface, (255, 244, 178), (lp_x, gy - 45), 3)

                # Ornate Central Turquoise Crystal Town Fountain on the grand plaza!
                fx_fn = int(892 - cx)
                if -70 <= fx_fn <= VIRTUAL_WIDTH + 40:
                    surface.blit(self.filhdor_fountain, (fx_fn, gy - self.filhdor_fountain.get_height() + 2))
                    # Animated sparkling water mist above the fountain spire!
                    sp_bob = int(math.sin(self.time * 9.0) * 2)
                    pygame.draw.circle(surface, (198, 255, 252), (fx_fn + 28, gy - 38 + sp_bob), 2)
                    pygame.draw.circle(surface, (96, 248, 242), (fx_fn + 22, gy - 32 - sp_bob), 1)
                    pygame.draw.circle(surface, (96, 248, 242), (fx_fn + 34, gy - 32 + sp_bob), 1)

                # Festive royal-blue & golden triangular banner garlands across the stately rooftops!
                garland_pts = [(int(hx + (57 if is_tall else 61) - cx), gy - (112 if is_tall else 84)) for hx, is_tall in village_houses]
                for i in range(len(garland_pts) - 1):
                    p0, p1 = garland_pts[i], garland_pts[i + 1]
                    if max(p0[0], p1[0]) < -20 or min(p0[0], p1[0]) > VIRTUAL_WIDTH + 20:
                        continue
                    segs = 8
                    pts = []
                    for s in range(segs + 1):
                        st = s / segs
                        gx_g = int(p0[0] + (p1[0] - p0[0]) * st)
                        gy_g = int(p0[1] + (p1[1] - p0[1]) * st + math.sin(st * math.pi) * 12)
                        pts.append((gx_g, gy_g))
                    pygame.draw.lines(surface, (216, 178, 76), False, pts, 1)
                    for s in range(1, segs):
                        lx, ly = pts[s]
                        if -10 <= lx <= VIRTUAL_WIDTH + 10:
                            pcol = (64, 148, 224) if s % 2 == 0 else (246, 206, 92)
                            pygame.draw.polygon(surface, pcol, [(lx - 3, ly + 1), (lx + 3, ly + 1), (lx, ly + 7)])
                            if s % 2 == 1:
                                pygame.draw.circle(surface, (124, 252, 246), (lx, ly + 2), 2)
            else:
                # Large, slightly weathered Underground Miner Village (Level 16)
                self._blit_tiled_x(surface, self.mine_village_bg, int(-cx * 0.25), 0)
                gy = fm.village_ground_y - cy
                # 8 Mixed 1-story & 2-story weathered stone-and-timber miner houses stretching across the village!
                village_houses = (
                    (230, False),
                    (406, True),
                    (582, False),
                    (764, True),
                    (960, False),
                    (1148, True),
                    (1332, False),
                    (1510, True),
                )
                # Elevated weathered wooden rope-bridges linking upper balconies of adjacent tall houses!
                for bx0, bx1, by_b in ((502, 774, gy - 54), (860, 1158, gy - 58), (1244, 1520, gy - 54)):
                    sx0, sx1 = int(bx0 - cx), int(bx1 - cx)
                    if sx1 >= -20 and sx0 <= VIRTUAL_WIDTH + 20:
                        steps_b = 10
                        pts_rope = []
                        for s in range(steps_b + 1):
                            st = s / steps_b
                            px_b = int(sx0 + (sx1 - sx0) * st)
                            py_b = int(by_b + math.sin(st * math.pi) * 9)
                            pts_rope.append((px_b, py_b))
                        pygame.draw.lines(surface, (68, 52, 40), False, pts_rope, 2)
                        pygame.draw.lines(surface, (88, 66, 48), False, [(p[0], p[1] - 9) for p in pts_rope], 1)
                        for p in pts_rope[1:-1:2]:
                            pygame.draw.line(surface, (58, 42, 32), (p[0], p[1] - 9), (p[0], p[1]), 1)

                for idx_h, (hx, is_tall) in enumerate(village_houses):
                    sx = int(hx - cx)
                    img = self.mine_hut_tall if is_tall else self.mine_hut
                    if -140 <= sx <= VIRTUAL_WIDTH + 40:
                        surface.blit(img, (sx, gy - img.get_height() + 2))
                        # Subtle weathered timber crates/barrels beside houses
                        if idx_h % 2 == 0:
                            pygame.draw.rect(surface, (66, 46, 32), (sx - 16, gy - 14, 14, 14))
                            pygame.draw.rect(surface, (38, 26, 18), (sx - 16, gy - 14, 14, 14), 1)
                            pygame.draw.line(surface, (88, 62, 42), (sx - 15, gy - 13), (sx - 3, gy - 1), 1)
                        # Gentle chimney smoke wisps
                        chim_x = sx + (80 if is_tall else 92)
                        sy_sm = gy - img.get_height() - 4 - int((self.time * 11 + idx_h * 9) % 18)
                        pygame.draw.circle(surface, (108, 122, 132), (chim_x + int(math.sin(self.time * 1.8 + idx_h) * 3), sy_sm), 3)

                # Draped swaying lantern garlands across all village rooftops!
                garland_pts = [(int(hx + (53 if is_tall else 58) - cx), gy - (104 if is_tall else 76)) for hx, is_tall in village_houses]
                for i in range(len(garland_pts) - 1):
                    p0, p1 = garland_pts[i], garland_pts[i + 1]
                    if max(p0[0], p1[0]) < -20 or min(p0[0], p1[0]) > VIRTUAL_WIDTH + 20:
                        continue
                    segs = 8
                    pts = []
                    for s in range(segs + 1):
                        st = s / segs
                        gx_g = int(p0[0] + (p1[0] - p0[0]) * st)
                        gy_g = int(p0[1] + (p1[1] - p0[1]) * st + math.sin(st * math.pi) * 14)
                        pts.append((gx_g, gy_g))
                    pygame.draw.lines(surface, (48, 38, 34), False, pts, 1)
                    for s in range(1, segs, 2):
                        lx, ly = pts[s]
                        if -10 <= lx <= VIRTUAL_WIDTH + 10:
                            lcol = (248, 212, 112) if (s + i) % 3 != 0 else (86, 240, 232)
                            pygame.draw.circle(surface, lcol, (lx, ly + 3), 3)
                            pygame.draw.circle(surface, (255, 252, 232), (lx, ly + 3), 1)

            # Right-side Sloped Mine Shaft Descent & Deep Turquoise Crystal Mining Pit (x=1760..2240)!
            shx = int(fm.village_shaft_start_x - cx)
            pit_y = int(fm.village_ground_y + fm.village_shaft_depth - cy)
            if shx <= VIRTUAL_WIDTH + 120:
                # Dark rock cavern mouth & descending timber-framed shaft gallery
                pygame.draw.polygon(
                    surface,
                    (12, 20, 28),
                    [(shx - 10, gy - 94), (shx + 500, gy - 94), (shx + 500, VIRTUAL_HEIGHT), (shx - 10, VIRTUAL_HEIGHT)],
                )
                # Overhead timber mine shaft supports + hanging warm work lamps along the mining pit!
                for tx in range(shx, shx + 440, 68):
                    if -30 <= tx <= VIRTUAL_WIDTH + 30:
                        pygame.draw.rect(surface, (62, 42, 30), (tx, gy - 90, 9, 130))
                        pygame.draw.rect(surface, (84, 58, 40), (tx + 1, gy - 90, 3, 128))
                        pygame.draw.line(surface, (44, 34, 28), (tx + 34, gy - 82), (tx + 34, gy - 68), 1)
                        pygame.draw.circle(surface, (255, 224, 120), (tx + 34, gy - 66), 3)
                pygame.draw.rect(surface, (74, 50, 36), (shx - 8, gy - 94, 480, 12))
                # Massive glowing Turquoise Crystal Ore Vein at the bottom of the mining pit!
                vx = int(fm.village_vein_x - 30 - cx)
                if -140 <= vx <= VIRTUAL_WIDTH + 80:
                    surface.blit(self.mine_crystal_vein, (vx, pit_y - self.mine_crystal_vein.get_height() + 4))
                    surface.blit(self.mine_crystal_vein, (vx + 52, pit_y - self.mine_crystal_vein.get_height() + 6))
                    surface.blit(self.mine_crystal_vein, (vx + 96, pit_y - self.mine_crystal_vein.get_height() + 12))

    def _render_mine_props(self, surface: pygame.Surface, cx: int, cy: int) -> None:
        if not isinstance(self.director, FuelMineDirector):
            return
        fm = self.director
        gy = fm.active_ground_y() - cy

        if fm.zone == "scrap":
            # Level 21 Scrap Island: parked Hover-Aircraft (or lifting off & flying LEFT across the ocean!)
            if fm.stage == "scrap_takeoff":
                self._draw_aircraft_with_pilot(
                    surface,
                    fm.aircraft_x - cx,
                    fm.aircraft_y - cy,
                    facing=-1,
                    flying=True,
                    with_hero=True,
                )
            elif isinstance(fm, FilhdorDirector):
                ax, ay = int(fm.scrap_aircraft_x - cx), int(fm.scrap_aircraft_y - cy)
                if -90 <= ax <= VIRTUAL_WIDTH + 30:
                    surface.blit(self.aircraft_frames_l[1 + (int(self.time * 6) % 2)], (ax, ay))
            # Familiar scrap barricades scattered on the island background!
            for idx_c, cx_c in enumerate((490, 690, 880)):
                sx_c = int(cx_c - cx)
                if -50 <= sx_c <= VIRTUAL_WIDTH + 20:
                    surface.blit(self.junk_cover_imgs[idx_c % len(self.junk_cover_imgs)], (sx_c, gy - 34))
            return
        if fm.zone == "surface":
            # Crashed / Arriving / Fueled Morgart Hover-Aircraft on the left!
            # Once takeoff_outro completes (stage == "finished"), NEVER re-spawn a duplicate parked craft on the ground!
            if fm.stage in ("takeoff_outro", "surface_arrive"):
                self._draw_aircraft_with_pilot(
                    surface,
                    fm.aircraft_x - cx,
                    fm.aircraft_y - cy,
                    facing=1 if fm.stage == "surface_arrive" else -1,
                    flying=True,
                    with_hero=True,
                )
            elif self.level.aircraft_box is not None and fm.stage != "finished":
                ab = self.level.aircraft_box
                ax, ay = int(ab.x - cx), int(ab.y - cy)
                if -90 <= ax <= VIRTUAL_WIDTH + 30:
                    a_idx = (1 + (int(self.time * 10) % 2)) if fm.aircraft_fueled else 0
                    surface.blit(self.aircraft_frames[a_idx], (ax, ay))
            # Real glowing turquoise rails: flat boarding track -> sloping smoothly INTO the dark open mine shaft!
            self._draw_turquoise_rail(surface, 836 - cx, gy - 2, 956 - cx, gy - 2)
            self._draw_turquoise_rail(surface, 956 - cx, gy - 2, 1142 - cx, gy + 32)
            # Animated Minecart (hero sits cleanly inside when departing!)
            self._draw_minecart_with_rider(
                surface,
                fm.cart_x - cx,
                fm.cart_y - cy,
                angle=fm.cart_angle,
                moving=fm.is_riding,
                facing=1,
                with_hero=fm.is_riding,
                with_fuel=(fm.fuel >= 100),
            )
        elif fm.zone == "cavern":
            # Incoming upper-left turquoise rail trestle arriving onto the suspended platform!
            self._draw_turquoise_rail(surface, -16 - cx, gy - 54, 126 - cx, gy - 2, trestle_bottom=VIRTUAL_HEIGHT)
            self._draw_turquoise_rail(surface, 126 - cx, gy - 2, 198 - cx, gy - 2)
            # Outgoing right turquoise rail trestle descending into the deeper mine shaft!
            self._draw_turquoise_rail(surface, 796 - cx, gy - 2, 880 - cx, gy - 2)
            self._draw_turquoise_rail(surface, 880 - cx, gy - 2, 1018 - cx, gy + 44, trestle_bottom=VIRTUAL_HEIGHT)
            # Animated Minecart parked at Stop 1 (or right station once cleared / departing!)
            self._draw_minecart_with_rider(
                surface,
                fm.cart_x - cx,
                fm.cart_y - cy,
                angle=fm.cart_angle,
                moving=fm.is_riding,
                facing=1,
                with_hero=fm.is_riding,
                with_fuel=False,
            )
        else:
            # Village incoming turquoise rail ramp on left + wooden minecart station!
            self._draw_turquoise_rail(surface, -16 - cx, gy - 50, 112 - cx, gy - 2, trestle_bottom=gy + 20)
            self._draw_turquoise_rail(surface, 112 - cx, gy - 2, 188 - cx, gy - 2)
            self._draw_minecart_with_rider(
                surface,
                fm.cart_x - cx,
                fm.cart_y - cy,
                angle=fm.cart_angle,
                moving=fm.is_riding,
                facing=-1 if fm.is_riding else 1,
                with_hero=fm.is_riding,
                with_fuel=(fm.fuel >= 100),
            )
            # All 11 Full-Head Underground Miners (44x56 sprites with idle, walk, shaft descent & pickaxe mining animations!)
            for m in fm.miners:
                if not m.visible:
                    continue
                strip_set = self.miner_strips.get(m.kind, self.miner_strips["typical"])
                anim_key = m.state if m.state in strip_set else "idle"
                frames_r, frames_l = strip_set[anim_key]
                fps = 9.5 if anim_key == "mine" else (8.5 if anim_key == "walk" else 3.2)
                fr = (frames_r if m.facing >= 0 else frames_l)[int(self.time * fps + m.phase) % len(frames_r)]
                mx = int(m.x - fr.get_width() // 2 - cx)
                my = int(fm.village_ground_y + m.y_offset - fr.get_height() + 4 - cy)
                foot_gy = int(fm.village_ground_y + m.y_offset - cy)
                if -56 <= mx <= VIRTUAL_WIDTH + 56:
                    pygame.draw.ellipse(surface, (12, 18, 24), (int(m.x - 10 - cx), foot_gy - 3, 20, 4))
                    surface.blit(fr, (mx, my))
                    if m.carrying:
                        # Glowing turquoise crystal ore bundle carried in miner's hands!
                        ox_c = int(m.x + m.facing * 8 - cx)
                        oy_c = my + 32
                        pygame.draw.polygon(surface, (42, 212, 208), [(ox_c - 6, oy_c), (ox_c - 2, oy_c - 10), (ox_c + 2, oy_c - 12), (ox_c + 6, oy_c)])
                        pygame.draw.polygon(surface, (196, 255, 252), [(ox_c - 2, oy_c - 2), (ox_c + 1, oy_c - 10), (ox_c + 3, oy_c - 3)])
            # Level 21 (4K Filhdor — Kira): render Chupacabra outside active combat + POWERFUL FLYING Grown Creep!
            if isinstance(fm, FilhdorDirector):
                if fm.chupa_thief is not None and fm.chupa_thief.visible and fm.chupa_thief not in fm.enemies:
                    self._render_filhdor_chupa(surface, fm.chupa_thief, cx, cy)
                if fm.grown_creep_visible:
                    # Emit wind-gust particles on every powerful wing downstroke ("whoosh, whoosh, whoosh!")
                    if fm.grown_creep_flap_events:
                        for fx_w, fy_w in fm.grown_creep_flap_events:
                            self.particles.emit_burst(fx_w, fy_w, (162, 246, 242), count=5, speed=52.0, gravity=45.0, size=2, life=0.24)
                            if abs(fx_w - self.camera.render_x - VIRTUAL_WIDTH * 0.5) < 260:
                                self.engine.audio.play("sprint_dash", 0.16)
                        fm.grown_creep_flap_events.clear()
                    gframes = self.creep_grown_r if fm.grown_creep_facing >= 0 else self.creep_grown_l
                    gf = gframes[int(self.time * 9.5) % len(gframes)]
                    gx = int(fm.grown_creep_x - gf.get_width() // 2 - cx)
                    gy_c = int(fm.grown_creep_y - gf.get_height() // 2 - cy)
                    if -72 <= gx <= VIRTUAL_WIDTH + 72:
                        # Ground shadow far below his flying height so flight depth reads immediately!
                        alt = max(0.0, fm.village_ground_y - (fm.grown_creep_y + 24.0))
                        sh_w = max(12, int(28 - alt * 0.25))
                        pygame.draw.ellipse(surface, (14, 12, 24), (int(fm.grown_creep_x - sh_w // 2 - cx), int(fm.village_ground_y - 3 - cy), sh_w, 5))
                        if fm.creep_return_active:
                            pygame.draw.circle(surface, (76, 248, 236), (int(fm.grown_creep_x - cx), int(fm.grown_creep_y - cy)), 26, 1)
                        surface.blit(gf, (gx, gy_c))

    def _render_filhdor_chupa(self, surface: pygame.Surface, ch: ChupacabraThiefEnemy, cx: int, cy: int) -> None:
        """Draws the ultra-nimble 25 HP Chupacabra in 4K Filhdor village (Grown Creep stands player-sized nearby!)."""
        if not ch.visible:
            return
        cf = self.chupa_anim.current_frame(
            facing=ch.facing,
            flash_white=ch.hit_flash_timer > 0.0,
            frost_tint=ch.is_slowed,
        )
        if cf is None:
            return
        hop = int(abs(math.sin(ch.hop_phase)) * 3.0) if ch.on_ground and ch.state in ("taunt", "evade") else 0
        dx = int(ch.box.centerx - cf.get_width() // 2 - cx)
        dy = int(ch.box.bottom - cf.get_height() + 4 - hop - cy)
        if -64 <= dx <= VIRTUAL_WIDTH + 64:
            pygame.draw.ellipse(surface, (16, 10, 28), (int(ch.x - cx), int(ch.ground_y - 3 - cy), int(ch.w), 5))
            surface.blit(cf, (dx, dy))

    def _render_scorpion_boss(self, surface: pygame.Surface, boss: ScorpionBoss, cx: int, cy: int) -> None:
        if not boss.alive and boss.death_timer <= 0.0:
            return
        dying = boss.state == "dying"
        if dying:
            # Rapid turquoise-white shatter flash during victory death sequence!
            flash_on = int(self.time * 22.0) % 2 == 0
            frames = (self.scorp_flash_r if boss.facing >= 0 else self.scorp_flash_l) if flash_on else (self.scorp_idle_r if boss.facing >= 0 else self.scorp_idle_l)
        elif boss.hit_flash_timer > 0.0:
            frames = self.scorp_flash_r if boss.facing >= 0 else self.scorp_flash_l
        elif boss.anim_key == "attack":
            frames = self.scorp_atk_r if boss.facing >= 0 else self.scorp_atk_l
        elif boss.anim_key == "beam":
            frames = self.scorp_beam_r if boss.facing >= 0 else self.scorp_beam_l
        elif boss.anim_key == "spit":
            frames = self.scorp_spit_r if boss.facing >= 0 else self.scorp_spit_l
        else:
            frames = self.scorp_idle_r if boss.facing >= 0 else self.scorp_idle_l
        bf = frames[int(self.time * 7.5) % len(frames)]
        emerge_off = int(boss.emerge_fraction * 56)
        shake_x = 0
        shake_y = 0
        sink_y = 0
        if dying:
            dp = 1.0 - max(0.0, boss.death_timer / max(0.01, boss.death_total))
            shake_x = int(math.sin(self.time * 68.0) * (4.0 * (1.0 - dp * 0.4)))
            shake_y = int(math.cos(self.time * 54.0) * 2.0)
            if dp > 0.62:
                fade_p = (dp - 0.62) / 0.38
                sink_y = int(fade_p * 26)
                bf = bf.copy()
                bf.set_alpha(max(0, int(255 * (1.0 - fade_p))))
        bx = int(boss.box.centerx - bf.get_width() // 2 - cx) + shake_x
        by = int(boss.box.bottom - bf.get_height() + 4 + emerge_off + sink_y - cy) + shake_y
        pygame.draw.ellipse(surface, (8, 20, 26), (int(boss.x - 8 - cx), int(boss.ground_y - 4 - cy), int(boss.w + 16), 8))
        surface.blit(bf, (bx, by))
        if dying:
            # Bright glowing crystal fracture cracks spreading across the defeated Scorpion!
            dp = 1.0 - max(0.0, boss.death_timer / max(0.01, boss.death_total))
            scx = int(boss.box.centerx - cx) + shake_x
            scy = int(boss.box.centery - 6 + sink_y - cy) + shake_y
            rad = int(12 + 24 * dp)
            for a_deg in (20, 95, 165, 240, 315):
                ar = math.radians(a_deg)
                x1 = scx + int(math.cos(ar) * rad)
                y1 = scy + int(math.sin(ar) * rad * 0.7)
                pygame.draw.line(surface, (196, 255, 252), (scx, scy), (x1, y1), 2)
                pygame.draw.line(surface, (76, 244, 234), (scx, scy), (x1 + 3, y1 - 2), 1)

        # Turquoise tail beam telegraph & firing laser!
        if boss.state in ("beam_windup", "beam_fire"):
            ox, oy = int(boss.beam_origin[0] - cx), int(boss.beam_origin[1] - cy)
            tx, ty = int(boss.beam_target[0] - cx), int(boss.beam_target[1] - cy)
            dx, dy = tx - ox, ty - oy
            dist = max(1.0, math.hypot(dx, dy))
            ex, ey = int(ox + dx / dist * 340.0), int(oy + dy / dist * 340.0)
            if boss.state == "beam_windup":
                col = (255, 224, 96) if boss.beam_locked else (76, 242, 232)
                pygame.draw.line(surface, col, (ox, oy), (ex, ey), 1)
                pygame.draw.circle(surface, col, (ox, oy), 5, 1)
            else:
                pygame.draw.line(surface, (42, 214, 218), (ox, oy), (ex, ey), 9)
                pygame.draw.line(surface, (118, 252, 246), (ox, oy), (ex, ey), 5)
                pygame.draw.line(surface, (238, 255, 255), (ox, oy), (ex, ey), 2)

        if boss.is_time_frozen:
            pygame.draw.circle(surface, (252, 218, 76), (int(boss.box.centerx - cx), int(boss.box.centery - cy)), 38, 2)

    def _render_centipede(self, surface: pygame.Surface, enemy: CentipedeEnemy, cx: int, cy: int) -> None:
        if not enemy.alive and enemy.death_timer <= 0.0:
            return
        frames = self.centi_r if enemy.facing >= 0 else self.centi_l
        cf = frames[int(self.time * 10.0) % len(frames)]
        ex = int(enemy.box.centerx - cf.get_width() // 2 - cx)
        ey = int(enemy.box.bottom - cf.get_height() + 2 - cy)
        surface.blit(cf, (ex, ey))

    def _draw_aircraft_with_pilot(
        self,
        surface: pygame.Surface,
        sx: float,
        sy: float,
        facing: int = 1,
        flying: bool = True,
        with_hero: bool = True,
    ) -> None:
        """Draws the fueled turquoise hover-aircraft with the hero visibly seated in the open cockpit!"""
        frames = self.aircraft_frames if facing >= 0 else self.aircraft_frames_l
        a_idx = (1 + (int(self.time * 12) % 2)) if flying else 0
        ship = frames[a_idx]
        if with_hero:
            hf = self.player_anim.current_frame(facing=facing)
            if hf is not None:
                bb = hf.get_bounding_rect()
                top_y = bb.top if bb.height > 0 else 0
                vis_h = min(hf.get_height() - top_y, 24)
                upper = hf.subsurface(pygame.Rect(0, top_y, hf.get_width(), max(1, vis_h)))
                surface.blit(upper, (int(sx + 36 - hf.get_width() // 2), int(sy - 10)))
        surface.blit(ship, (int(sx), int(sy)))
        if flying:
            # Glowing turquoise engine exhaust jet behind the craft
            ex = int(sx + (4 if facing >= 0 else 68))
            ey = int(sy + 22)
            jet = 10 + int(math.sin(self.time * 32.0) * 4)
            pygame.draw.line(surface, (62, 238, 236), (ex, ey), (ex - facing * jet, ey), 4)
            pygame.draw.line(surface, (216, 255, 252), (ex, ey), (ex - facing * (jet - 3), ey), 2)

    def _render_junk_backdrop(self, surface: pygame.Surface, cx: int, cy: int) -> None:
        """Level 17: Sunny cloudy sky, shimmering ocean waves, giant central Scrap & Treasure Mountain!"""
        if not isinstance(self.director, EdgeOfMapDirector):
            return
        self._blit_tiled_x(surface, self.junk_island_bg, int(-cx * 0.16), 0)
        # Animated shimmering ocean wave crests along the bottom sea surface!
        sea_y = 216 - cy
        for wx in range(-(cx % 28), VIRTUAL_WIDTH + 28, 28):
            wob = int(math.sin(self.time * 3.8 + (wx + cx) * 0.04) * 2.0)
            pygame.draw.line(surface, (116, 212, 246), (wx, sea_y + 18 + wob), (wx + 16, sea_y + 18 + wob), 1)
            pygame.draw.line(surface, (82, 186, 232), (wx + 8, sea_y + 32 - wob), (wx + 20, sea_y + 32 - wob), 1)
        # Giant Scrap, Metal & Treasure Mountain piled high in the CENTER of the island!
        mx0 = int(430 - cx)
        gy = self.level.ground_y - cy
        if -500 <= mx0 <= VIRTUAL_WIDTH + 60:
            surface.blit(self.junk_mound_bg, (mx0, gy - self.junk_mound_bg.get_height() + 6))
        mx1 = int(790 - cx)
        if -500 <= mx1 <= VIRTUAL_WIDTH + 60:
            surface.blit(self.junk_mound_bg, (mx1, gy - self.junk_mound_bg.get_height() + 14))

    def _render_junk_props(self, surface: pygame.Surface, cx: int, cy: int) -> None:
        """Draws Level 17 hover-aircraft, 5 Scrap & Treasure cover barricades, Trash Monster fireballs,
        broken round head-cabin, and Chupacabra emerging from inside!"""
        if not isinstance(self.director, EdgeOfMapDirector):
            return
        ed = self.director
        # 1. Hover-aircraft (mid-flight during fly_in, parked neatly on left shore afterwards!)
        self._draw_aircraft_with_pilot(
            surface,
            ed.aircraft_x - cx,
            ed.aircraft_y - cy,
            facing=1,
            flying=ed.is_flying_in,
            with_hero=ed.is_flying_in,
        )
        # 2. 5 Scrap & Treasure Cover Barricades across the island (block Trash Monster fireballs!)
        for idx_c, cov in enumerate(self.level.junk_covers):
            img = self.junk_cover_imgs[idx_c % len(self.junk_cover_imgs)]
            sx = int(cov.x - cx)
            sy = int(cov.bottom - img.get_height() + 2 - cy)
            if -50 <= sx <= VIRTUAL_WIDTH + 50:
                surface.blit(img, (sx, sy))
        # 3. Broken Round Cockpit Cabin left behind after Trash Monster collapses!
        if ed.cabin_visible:
            cf = self.trash_cabin_frames[1 if ed.cabin_open else 0]
            cx_c = int(ed.cabin_x - cf.get_width() // 2 - cx)
            cy_c = int(ed.cabin_y - cf.get_height() + 3 - cy)
            if -70 <= cx_c <= VIRTUAL_WIDTH + 70:
                surface.blit(cf, (cx_c, cy_c))
        # 4. Chupacabra emerging from the round head-cabin, snatching Creep (Kira), & fleeing right!
        if ed.chupa.visible:
            ch = ed.chupa
            chf = self.chupa_anim.current_frame(facing=ch.facing)
            if chf is not None:
                dx = int(ch.box.centerx - chf.get_width() // 2 - cx)
                dy = int(ch.box.bottom - chf.get_height() + 4 - cy)
                if -60 <= dx <= VIRTUAL_WIDTH + 60:
                    surface.blit(chf, (dx, dy))
                    if ed.chupa_has_creep:
                        # Captured Creep fluttering helplessly in Chupacabra's clutches as he runs away!
                        cf = self.creep_fly_r[int(self.time * 16.0) % len(self.creep_fly_r)]
                        bob_c = int(math.sin(self.time * 24.0) * 2.5)
                        surface.blit(cf, (int(ch.box.centerx + ch.facing * 8 - cf.get_width() // 2 - cx), int(ch.y - 6 + bob_c - cy)))
        # 5. Active Machine-Gun Fireballs fired by Trash Monster's left claw!
        for fb in ed.boss_fireballs:
            if not fb.alive:
                continue
            frames = self.trash_fire_r if fb.vx >= 0 else self.trash_fire_l
            ff = frames[int(self.time * 14.0) % len(frames)]
            fx = int(fb.x - cx)
            fy = int(fb.y - cy)
            if -20 <= fx <= VIRTUAL_WIDTH + 20:
                surface.blit(ff, (fx, fy))

    def _render_trash_monster(self, surface: pygame.Surface, boss: TrashMonsterBoss, cx: int, cy: int) -> None:
        if boss.state == "collapsed":
            return
        collapsing = boss.state == "collapsing"
        if collapsing:
            flash_on = int(self.time * 22.0) % 2 == 0
            frames = (self.trash_flash_r if boss.facing >= 0 else self.trash_flash_l) if flash_on else self.trash_strips["idle"][0 if boss.facing >= 0 else 1]
        elif boss.hit_flash_timer > 0.0:
            frames = self.trash_flash_r if boss.facing >= 0 else self.trash_flash_l
        else:
            strip = self.trash_strips.get(boss.anim_key, self.trash_strips["idle"])
            frames = strip[0 if boss.facing >= 0 else 1]
        bf = frames[int(self.time * (12.0 if boss.state == "wheel_charge" else 7.5)) % len(frames)]
        shake_x, shake_y, sink_y = 0, 0, 0
        if collapsing:
            dp = 1.0 - max(0.0, boss.death_timer / max(0.01, boss.death_total))
            shake_x = int(math.sin(self.time * 66.0) * 4.5)
            shake_y = int(math.cos(self.time * 52.0) * 2.5)
            if dp > 0.55:
                fp = (dp - 0.55) / 0.45
                sink_y = int(fp * 28)
                bf = bf.copy()
                bf.set_alpha(max(0, int(255 * (1.0 - fp))))
        bx = int(boss.box.centerx - bf.get_width() // 2 - cx) + shake_x
        by = int(boss.box.bottom - bf.get_height() + 4 + sink_y - cy) + shake_y
        pygame.draw.ellipse(surface, (28, 22, 18), (int(boss.x - 10 - cx), int(boss.ground_y - 5 - cy), int(boss.w + 20), 9))
        surface.blit(bf, (bx, by))

        # Electric blue-violet magnetic pull beam from right scoop-claw toward the hero!
        if boss.state in ("magnet_windup", "magnet_pull") and self.player.alive:
            mx, my = boss.right_claw_magnet_pos()
            p0 = (int(mx - cx), int(my - cy))
            p1 = (int(self.player.box.centerx - cx), int(self.player.box.centery - cy))
            col = (112, 214, 255) if boss.state == "magnet_pull" else (168, 136, 255)
            w_l = 4 if boss.state == "magnet_pull" else 2
            pygame.draw.line(surface, col, p0, p1, w_l)
            # Concentric magnetic pull rings traveling from hero into the claw!
            for i_r in range(3):
                u = ((self.time * 3.0 + i_r * 0.33) % 1.0)
                rx = int(p1[0] + (p0[0] - p1[0]) * u)
                ry = int(p1[1] + (p0[1] - p1[1]) * u)
                pygame.draw.circle(surface, (196, 242, 255), (rx, ry), 4 + int((1.0 - u) * 5), 1)

        # Draw the magnetized hero weapon visibly stuck to Trash Monster's right claw!
        if boss.stolen_weapon_hero:
            mx, my = boss.right_claw_magnet_pos()
            wx, wy = int(mx - cx), int(my - cy)
            if boss.stolen_weapon_hero == "art":
                # Art's crimson-gold sword stuck to the magnet!
                pygame.draw.line(surface, (242, 68, 52), (wx - 8, wy + 8), (wx + 10, wy - 10), 3)
                pygame.draw.line(surface, (255, 226, 118), (wx - 7, wy + 7), (wx + 10, wy - 10), 1)
            elif boss.stolen_weapon_hero == "phil":
                # Phil's circular bronze staff stuck to the magnet!
                pygame.draw.line(surface, (164, 118, 68), (wx - 8, wy + 10), (wx + 8, wy - 10), 2)
                pygame.draw.circle(surface, (238, 108, 42), (wx + 8, wy - 10), 4, 1)
            elif boss.stolen_weapon_hero == "lena":
                # Lena's glowing green electric guitar stuck to the magnet!
                pygame.draw.line(surface, (76, 232, 168), (wx - 8, wy + 6), (wx + 10, wy - 6), 3)
                pygame.draw.circle(surface, (76, 232, 168), (wx - 6, wy + 5), 4)
            pygame.draw.circle(surface, (112, 214, 255), (wx, wy), 10 + int(math.sin(self.time * 16) * 2), 1)

        if boss.is_time_frozen:
            pygame.draw.circle(surface, (252, 218, 76), (int(boss.box.centerx - cx), int(boss.box.centery - cy)), 44, 2)

    def _render_mothership_flight(self, surface: pygame.Surface) -> None:
        """Level 20 Aerial Flight Scene: Vic flies his repaired Chupacabra exoskeleton through starlit clouds
        while Mourgarth's giant Mothership unleashes an overwhelming storm of fast fiery rockets!"""
        assert isinstance(self.director, MothershipDirector)
        md = self.director
        sc = int(md.fly_scroll)
        sh = self.camera.shake_intensity
        sx_off = int(random.uniform(-sh, sh)) if self.camera.shake_timer > 0.0 else 0
        sy_off = int(random.uniform(-sh, sh)) if self.camera.shake_timer > 0.0 else 0

        # Plane 1 (z-far): Nano Banana 16-bit high-altitude starry night sky & moonlit clouds scrolling left!
        ox = int((-sc * 0.45) % VIRTUAL_WIDTH)
        surface.blit(self.nb_mothership_sky, (ox - VIRTUAL_WIDTH + sx_off // 2, sy_off // 2))
        surface.blit(self.nb_mothership_sky, (ox + sx_off // 2, sy_off // 2))

        # High-speed atmospheric wind streaks
        for i in range(14):
            wx = int(((-sc * 2.2) + i * 47) % (VIRTUAL_WIDTH + 60)) - 30
            wy = 22 + (i * 19) % 210
            pygame.draw.line(surface, (164, 198, 236), (wx, wy), (wx + 24, wy), 1)

        # Colossal Flying Mothership hovering menacingly on the right!
        hf = self.mothership_hull_frames[int(self.time * 10.0) % len(self.mothership_hull_frames)]
        surface.blit(hf, (int(md.ship_x + sx_off), int(md.ship_y + sy_off)))

        # Dense swarm of fast fiery rockets streaking from the Mothership toward Vic!
        rf = self.rocket_frames[int(self.time * 16.0) % len(self.rocket_frames)]
        for r in md.rockets:
            rx, ry = int(r.x + sx_off), int(r.y + sy_off)
            pygame.draw.line(surface, (255, 196, 86), (rx + 18, ry + 4), (rx + 32, ry + 4), 1)
            surface.blit(rf, (rx, ry))

        # Vic's repaired flying exoskeleton (or tumbling smoking wreck during crash!)
        ef = self.exo_vic_fly_frames[int(self.time * 12.0) % len(self.exo_vic_fly_frames)]
        if md.stage == "crashing":
            ef = pygame.transform.rotate(ef, -32.0 - (1.25 - md.stage_timer) * 40.0)
        surface.blit(ef, (int(md.fly_x - ef.get_width() // 2 + sx_off), int(md.fly_y - ef.get_height() // 2 + sy_off)))

        for p in self.particles.particles:
            px, py = int(p.x), int(p.y)
            if 0 <= px < VIRTUAL_WIDTH and 0 <= py < VIRTUAL_HEIGHT:
                pygame.draw.rect(surface, p.color, (px, py, p.size, p.size))

        if md.crash_flash > 0.02:
            fl = pygame.Surface((VIRTUAL_WIDTH, VIRTUAL_HEIGHT))
            fl.fill((255, 198, 128))
            fl.set_alpha(int(210 * min(1.0, md.crash_flash)))
            surface.blit(fl, (0, 0))
        self.parallax_fx.render_near_foreground(surface, "mothership", float(sc), 0.0)

    def _render_mothership_backdrop(self, surface: pygame.Surface, cx: int, cy: int) -> None:
        """Level 20 Mothership backdrop: Night Scrap Island during repair -> Nano Banana Sci-Fi Cargo Hold inside ship!"""
        is_story = isinstance(self.director, MothershipDirector)
        if is_story and self.director.zone == "scrap":
            self._render_junk_night_backdrop(surface, cx, cy)
            return
        # Inside Mourgarth's giant Mothership Cargo Warehouse & Combat Bay!
        self._blit_tiled_x(surface, self.nb_mothership_hold, int(-cx * 0.35), 0)
        # Moving starlit clouds streaking past the upper panoramic viewport windows (speeds up during triumphant flyout!)
        sky_spd = self.director.ship_flight_speed if is_story else 28.0
        for i in range(12):
            sx = int((-self.time * sky_spd + i * 52) % VIRTUAL_WIDTH)
            sy = 46 + (i * 11) % 36
            pygame.draw.line(surface, (186, 218, 255), (sx, sy), (sx + (14 if sky_spd > 60 else 4), sy), 1)
        # Warehouse sci-fi cargo crates along the hold
        if is_story:
            for crx, cry in self.director.warehouse_crates:
                kx = int(crx - cx)
                ky = int(cry - cy)
                if -42 <= kx <= VIRTUAL_WIDTH + 42:
                    surface.blit(self.mothership_crate, (kx, ky))

    def _render_final_spb_backdrop(self, surface: pygame.Surface, cx: int, cy: int) -> None:
        """Level 25 (Final): Original 16-bit overcast nighttime St. Petersburg courtyard-well (дом-колодец)
        with classic facades, arched windows, rainpipes, hanging wires, dim lamps, drizzle,
        and the intricate central Mourgarth Throne forged from pipes, cables, gears & CRT screens!"""
        dawn = self.director.dawn_progress if isinstance(self.director, FinalDirector) else 0.0
        gy = int(self.level.ground_y - cy)

        # 1. Original overcast moody Petersburg night sky (softly warming to golden dawn on Mourgarth's final death!)
        sky_top = (int(12 + 48 * dawn), int(16 + 44 * dawn), int(26 + 38 * dawn))
        sky_bot = (int(28 + 82 * dawn), int(34 + 62 * dawn), int(48 + 30 * dawn))
        for y in range(0, min(VIRTUAL_HEIGHT, gy + 4), 4):
            t = y / max(1, gy)
            col = (
                int(sky_top[0] + (sky_bot[0] - sky_top[0]) * t),
                int(sky_top[1] + (sky_bot[1] - sky_top[1]) * t),
                int(sky_top[2] + (sky_bot[2] - sky_top[2]) * t),
            )
            pygame.draw.rect(surface, col, (0, y, VIRTUAL_WIDTH, 4))

        cloud_col = (int(34 + 54 * dawn), int(42 + 44 * dawn), int(58 + 26 * dawn))
        for ci in range(8):
            clx = int((ci * 96 - cx * 0.14 + self.time * 4.0) % (VIRTUAL_WIDTH + 140)) - 70
            cly = 16 + (ci % 3) * 14
            pygame.draw.ellipse(surface, cloud_col, (clx, cly, 118, 28))

        # 2. Classic 16-bit St. Petersburg courtyard-well (дом-колодец) tenement facades
        facade_specs = (
            (0, 260, (38, 42, 52), (52, 56, 68)),
            (260, 220, (46, 44, 52), (62, 58, 68)),
            (480, 480, (32, 36, 46), (44, 48, 60)),
            (960, 220, (46, 44, 52), (62, 58, 68)),
            (1180, 260, (38, 42, 52), (52, 56, 68)),
        )
        for fx0, fw, wall_c, trim_c in facade_specs:
            sx = int(fx0 - cx)
            if sx + fw < -20 or sx > VIRTUAL_WIDTH + 20:
                continue
            wall_top = 26 if fx0 in (0, 1180) else (40 if fx0 in (260, 960) else 52)
            pygame.draw.rect(surface, wall_c, (sx, wall_top, fw, gy - wall_top))
            pygame.draw.rect(surface, trim_c, (sx, wall_top, fw, 6))
            pygame.draw.line(surface, (18, 20, 28), (sx, wall_top + 6), (sx + fw, wall_top + 6), 1)
            for row_y in (wall_top + 48, wall_top + 98):
                if row_y < gy - 16:
                    pygame.draw.line(surface, trim_c, (sx, row_y), (sx + fw, row_y), 2)
            for wx_off in range(22, fw - 26, 44):
                wx = sx + wx_off
                if -24 <= wx <= VIRTUAL_WIDTH + 24:
                    for wy_idx, wy in enumerate((wall_top + 14, wall_top + 60, wall_top + 112)):
                        if wy + 26 > gy - 12:
                            continue
                        lit = ((fx0 + wx_off + wy_idx * 17) % 7 == 0)
                        wcol = (142, 126, 78) if (lit and wy_idx != 1) else ((52, 92, 118) if lit else (18, 22, 30))
                        pygame.draw.rect(surface, (24, 28, 36), (wx - 2, wy - 2, 22, 30), 0, border_radius=3)
                        pygame.draw.rect(surface, wcol, (wx, wy, 18, 26), 0, border_radius=2)
                        pygame.draw.line(surface, (26, 30, 38), (wx + 9, wy), (wx + 9, wy + 26), 1)
                        pygame.draw.line(surface, (26, 30, 38), (wx, wy + 12), (wx + 18, wy + 12), 1)
                        pygame.draw.line(surface, trim_c, (wx - 3, wy + 27), (wx + 21, wy + 27), 2)
            for dp_off in (8, fw - 12):
                dpx = sx + dp_off
                if -8 <= dpx <= VIRTUAL_WIDTH + 8:
                    pygame.draw.rect(surface, (26, 30, 38), (dpx, wall_top + 4, 5, gy - wall_top - 4))
                    pygame.draw.line(surface, (74, 82, 96), (dpx + 1, wall_top + 4), (dpx + 1, gy), 1)

        # Hanging courtyard wires sagging across the well
        for wire_y, sag in ((46, 16), (78, 12)):
            pts = []
            for k in range(13):
                wx_w = k * 120 - cx
                wy_w = wire_y + int(math.sin((k / 12.0) * math.pi) * sag)
                pts.append((wx_w, wy_w))
            pygame.draw.lines(surface, (16, 18, 26), False, pts, 1)

        # Dim wrought-iron Petersburg streetlamps with misty pools
        for lx_w in (160, 440, 1000, 1280):
            lx = int(lx_w - cx)
            if -40 <= lx <= VIRTUAL_WIDTH + 40:
                pygame.draw.rect(surface, (18, 20, 28), (lx, gy - 68, 4, 68))
                pygame.draw.rect(surface, (28, 32, 42), (lx - 4, gy - 72, 12, 8), 1)
                pygame.draw.circle(surface, (198, 212, 232), (lx + 2, gy - 68), 3)
                halo = pygame.Surface((48, 48), pygame.SRCALPHA)
                pygame.draw.circle(halo, (148, 188, 224, 34), (24, 24), 22)
                surface.blit(halo, (lx - 22, gy - 92))

        # 3. CENTERPIECE: Intricate Colossal Mourgarth Throne forged from tangled pipes, cables, valves, gears & glitching CRT screens!
        tx = int(720 - cx)
        if -180 <= tx <= VIRTUAL_WIDTH + 180:
            # Grounded dark cast shadow & sprawling cable-root web across the cobblestones
            pygame.draw.ellipse(surface, (10, 12, 18), (tx - 92, gy - 6, 184, 14))
            for k in range(-6, 7):
                c_end_x = tx + k * 22
                sag_x = tx + k * 12
                sag_y = gy - 16 - (abs(k) % 3) * 6
                pts_c = [(tx + k * 6, gy - 54), (sag_x, sag_y), (c_end_x, gy + 1)]
                pygame.draw.lines(surface, (16, 18, 26), False, pts_c, 4)
                pygame.draw.lines(surface, (44, 52, 66) if k % 2 else (64, 184, 224), False, pts_c, 1)

            # Rear jagged halo of rusted copper/iron pipes, bent conduits, rebar spikes & salvaged gear wheels
            pipe_specs = (
                (-56, 86, 9, (64, 52, 46)),
                (-42, 112, 11, (48, 56, 68)),
                (-26, 134, 13, (74, 56, 46)),
                (-10, 148, 14, (42, 48, 60)),
                (8, 152, 15, (56, 64, 78)),
                (26, 132, 13, (74, 54, 44)),
                (42, 108, 11, (48, 56, 68)),
                (56, 82, 9, (64, 52, 46)),
            )
            for px_o, ph, pw, pcol in pipe_specs:
                px_l = tx + px_o - pw // 2
                pygame.draw.rect(surface, pcol, (px_l, gy - ph, pw, ph))
                pygame.draw.rect(surface, (16, 18, 24), (px_l, gy - ph, pw, ph), 1)
                # Metallic specular ridge + bolted pipe collar flanges!
                hi_c = (min(255, pcol[0] + 42), min(255, pcol[1] + 42), min(255, pcol[2] + 42))
                pygame.draw.line(surface, hi_c, (px_l + 2, gy - ph + 2), (px_l + 2, gy - 2), 1)
                for fy in (gy - ph + 16, gy - ph // 2):
                    if fy < gy - 14:
                        pygame.draw.rect(surface, (28, 32, 42), (px_l - 2, fy, pw + 4, 4))
                        pygame.draw.line(surface, (124, 138, 158), (px_l - 1, fy), (px_l + pw + 1, fy), 1)
                # Open bevelled pipe mouth at top
                pygame.draw.ellipse(surface, (18, 20, 28), (px_l, gy - ph - 2, pw, 5))
                pygame.draw.ellipse(surface, hi_c, (px_l, gy - ph - 2, pw, 5), 1)

            # Salvaged industrial gear wheel & red-rust valve wheel welded behind the backrest
            for gx_o, gy_o, gr, gcol in ((-48, 72, 11, (98, 64, 42)), (46, 76, 10, (78, 86, 102))):
                pygame.draw.circle(surface, gcol, (tx + gx_o, gy - gy_o), gr, 3)
                pygame.draw.circle(surface, (20, 22, 30), (tx + gx_o, gy - gy_o), gr - 3, 1)
                for spk in range(4):
                    ang = spk * (math.pi / 4.0) + self.time * 0.4
                    pygame.draw.line(surface, gcol, (tx + gx_o - int(math.cos(ang) * gr), gy - gy_o - int(math.sin(ang) * gr)), (tx + gx_o + int(math.cos(ang) * gr), gy - gy_o + int(math.sin(ang) * gr)), 2)

            # Welded CRT monitors / broken TV screens flickering with eerie blue static & scanlines!
            tv_specs = ((-44, 64, 22, 16), (24, 70, 22, 16), (-15, 118, 30, 18))
            for mx_o, my_o, mw, mh in tv_specs:
                tx_m, ty_m = tx + mx_o, gy - my_o
                pygame.draw.rect(surface, (26, 30, 38), (tx_m, ty_m, mw, mh), 0, border_radius=2)
                pygame.draw.rect(surface, (78, 92, 112), (tx_m, ty_m, mw, mh), 1, border_radius=2)
                scr_c = (48, 178, 224) if int(self.time * 7.0 + mx_o) % 3 != 0 else (94, 232, 255)
                pygame.draw.rect(surface, scr_c, (tx_m + 3, ty_m + 3, mw - 6, mh - 6))
                for sly in range(ty_m + 4, ty_m + mh - 3, 3):
                    pygame.draw.line(surface, (22, 68, 96), (tx_m + 3, sly), (tx_m + mw - 4, sly), 1)
                # Static glitch pixel bar
                gy_gl = ty_m + 4 + (int(self.time * 24.0 + mx_o) % max(2, mh - 8))
                pygame.draw.line(surface, (214, 252, 255), (tx_m + 4, gy_gl), (tx_m + mw - 5, gy_gl), 1)

            # Tiered iron-scrap dais, heavy bolted throne seat & glowing blue power-core cables
            pygame.draw.polygon(surface, (26, 30, 40), [(tx - 72, gy), (tx - 58, gy - 18), (tx + 58, gy - 18), (tx + 72, gy)])
            pygame.draw.polygon(surface, (16, 18, 26), [(tx - 72, gy), (tx - 58, gy - 18), (tx + 58, gy - 18), (tx + 72, gy)], 1)
            pygame.draw.line(surface, (82, 212, 248), (tx - 56, gy - 18), (tx + 56, gy - 18), 2)
            # Seat & sculpted jagged iron armrests with glowing cyan conduit ribs
            pygame.draw.rect(surface, (36, 42, 54), (tx - 38, gy - 50, 76, 34), 0, border_radius=4)
            pygame.draw.rect(surface, (16, 20, 28), (tx - 38, gy - 50, 76, 34), 2, border_radius=4)
            pygame.draw.rect(surface, (52, 60, 76), (tx - 50, gy - 62, 16, 44), 0, border_radius=3)
            pygame.draw.rect(surface, (52, 60, 76), (tx + 34, gy - 62, 16, 44), 0, border_radius=3)
            pygame.draw.rect(surface, (20, 24, 34), (tx - 50, gy - 62, 16, 44), 1, border_radius=3)
            pygame.draw.rect(surface, (20, 24, 34), (tx + 34, gy - 62, 16, 44), 1, border_radius=3)
            pygame.draw.line(surface, (76, 224, 255), (tx - 42, gy - 58), (tx - 42, gy - 22), 2)
            pygame.draw.line(surface, (76, 224, 255), (tx + 42, gy - 58), (tx + 42, gy - 22), 2)
            # Pulsing core node embedded in throne dais
            core_r = 5 + int(math.sin(self.time * 6.0) * 1.5)
            pygame.draw.circle(surface, (62, 214, 255), (tx, gy - 9), core_r)
            pygame.draw.circle(surface, (218, 252, 255), (tx, gy - 9), max(2, core_r - 3))

        # 3. Fine slanted night Petersburg drizzle (clears away into golden dawn!)
        if dawn < 0.75:
            for ri in range(32):
                rx_r = int((ri * 37 + self.time * 42.0 - cx * 0.5) % (VIRTUAL_WIDTH + 40)) - 20
                ry_r = int((ri * 53 + self.time * 240.0) % max(40, gy))
                pygame.draw.line(surface, (124, 152, 184), (rx_r, ry_r), (rx_r - 3, ry_r + 9), 1)

    def _render_final_actors(self, surface: pygame.Surface, cx: int, cy: int) -> None:
        """Draws Level 25 Final story actors:
        - Mourgarth seated atop the pipe-and-cable Throne with glowing blue mind-control tethers to the 25 citizens
        - Mourgarth's dying unavoidable Red Mouth Beam at Lena
        - Mourgarth's permanent final dissolution (NO resurrection!)"""
        assert isinstance(self.director, FinalDirector)
        fd = self.director
        gy = int(self.level.ground_y - cy)

        # 1. Mourgarth seated majestically atop the central Pipe & Cable Throne!
        if fd.mourgarth_seated:
            tx = int(fd.throne_x - cx)
            ty = gy - 78
            if -80 <= tx <= VIRTUAL_WIDTH + 80:
                # Blue puppeteering threads streaming from Mourgarth's hands to active floating citizens!
                for e in fd.enemies:
                    if isinstance(e, PossessedCitizenEnemy) and e.alive:
                        ex_c = int(e.box.centerx - cx)
                        ey_c = int(e.y + 6 - cy)
                        if -40 <= ex_c <= VIRTUAL_WIDTH + 40:
                            pygame.draw.line(surface, (62, 204, 255), (tx, ty + 16), (ex_c, ey_c), 1)
                mf = self.mourgarth_idle_l[int(self.time * 4.0) % len(self.mourgarth_idle_l)]
                surface.blit(mf, (tx - mf.get_width() // 2, gy - 48 - mf.get_height() + 26))
                # Glowing blue mind-control crown aura
                pygame.draw.circle(surface, (76, 224, 255), (tx, ty + 6), 24 + int(math.sin(self.time * 4.5) * 3), 1)

        # 2. Dying Mourgarth silhouette during Lena Red Beam OR Permanent Final Death!
        if fd.stage in ("lena_beam", "boss_final_death") and fd.death_alpha > 0.02:
            m_src = self.mourgarth_armed_atk_l if fd.stage == "lena_beam" else self.mourgarth_armed_flash_l
            mf = m_src[int(self.time * 10.0) % len(m_src)].copy()
            if int(self.time * 24.0) % 2 == 0:
                mf.fill((120, 180, 255), special_flags=pygame.BLEND_RGB_ADD)
            mf.set_alpha(max(0, int(255 * fd.death_alpha)))
            mx_d = int(fd.death_x - mf.get_width() // 2 - cx)
            my_d = int(fd.death_y - mf.get_height() // 2 - cy)
            surface.blit(mf, (mx_d, my_d))

        # 3. Lena Branch: Dying Mourgarth fires unavoidable Red Mouth Beam straight into Lena!
        if fd.stage == "lena_beam":
            lena_pl = fd._lena_player()
            mx = int(fd.death_x - cx)
            my = int(fd.death_y - 34 - cy)
            lx = int(lena_pl.box.centerx - cx)
            ly = int(lena_pl.box.centery - cy)
            p_b = min(1.0, fd.red_beam_progress * 2.4)
            bx = int(mx + (lx - mx) * p_b)
            by_b = int(my + (ly - my) * p_b)
            pygame.draw.line(surface, (186, 14, 30), (mx, my), (bx, by_b), 11)
            pygame.draw.line(surface, (255, 42, 58), (mx, my), (bx, by_b), 6)
            pygame.draw.line(surface, (255, 224, 198), (mx, my), (bx, by_b), 2)
            pygame.draw.circle(surface, (255, 62, 62), (bx, by_b), 8 + int(math.sin(self.time * 28.0) * 2))

        if fd.phase_flash > 0.01:
            self._portal_flash_surf.set_alpha(int(175 * min(1.0, fd.phase_flash)))
            surface.blit(self._portal_flash_surf, (0, 0))

    def _render_possessed_citizen(self, surface: pygame.Surface, cit: PossessedCitizenEnemy, cx: int, cy: int) -> None:
        """Draws one of 25 rich, personality-packed player-sized St. Petersburg citizens floating in mid-air:
        8 memorable archetypes (babushka w/ string-bag, artist w/ beret & canvas tube, musician w/ guitar,
        student w/ headphones & backpack, janitor in high-vis vest, lady w/ Petersburg umbrella,
        businessman w/ briefcase & tie, skater w/ skateboard) — ALL with eerie glowing blue eyes!"""
        sx = int(cit.box.centerx - cx)
        sy = int(cit.y - cy)
        if sx < -44 or sx > VIRTUAL_WIDTH + 44:
            return
        alpha = 255 if cit.alive else max(0, int(255 * (cit.freed_timer / 0.55)))
        if alpha <= 0:
            return

        buf = pygame.Surface((56, 58), pygame.SRCALPHA)
        ox = 28
        oy = 8
        f = 1 if cit.facing >= 0 else -1
        arch = getattr(cit, "archetype", "artist")
        sway = int(math.sin(cit.hover_phase * 1.6) * 2)

        # 0. Telekinetic cyan-blue levitation aura & hand-charge rings
        if cit.alive:
            aura_r = 15 + int(math.sin(cit.hover_phase * 2.0) * 2)
            pygame.draw.ellipse(buf, (56, 206, 255, 48), (ox - aura_r, oy + 4, aura_r * 2, 44))
            if cit.state == "windup":
                pygame.draw.circle(buf, (162, 248, 255, 220), (ox, oy + 20), 19, 1)

        # Archetype-specific BACK props (drawn behind body: guitar, skateboard, backpack, artist tube!)
        if arch == "musician":
            # Acoustic guitar slung diagonally across the musician's back!
            pygame.draw.line(buf, (168, 108, 48), (ox - 10 * f, oy + 8), (ox + 10 * f, oy + 32), 3)
            pygame.draw.ellipse(buf, (192, 122, 46), (ox - 12 * f - 5, oy + 20, 12, 14))
            pygame.draw.circle(buf, (42, 24, 14), (ox - 12 * f + 1, oy + 27), 2)
        elif arch == "skater":
            # Colorful skateboard strapped across back!
            pygame.draw.line(buf, (238, 76, 98), (ox - 11 * f, oy + 10), (ox + 10 * f, oy + 34), 4)
            pygame.draw.circle(buf, (242, 236, 92), (ox - 8 * f, oy + 14), 2)
            pygame.draw.circle(buf, (242, 236, 92), (ox + 7 * f, oy + 30), 2)
        elif arch == "student":
            # Bright chunky student backpack!
            pygame.draw.rect(buf, (214, 78, 62), (ox - 10 * f - 4, oy + 15, 9, 14), 0, border_radius=2)
            pygame.draw.rect(buf, (246, 208, 84), (ox - 10 * f - 3, oy + 21, 7, 5), 0, border_radius=1)
        elif arch == "artist":
            # Rolled drafting/painting tube slung across back!
            pygame.draw.line(buf, (196, 178, 138), (ox - 11 * f, oy + 7), (ox + 9 * f, oy + 29), 4)
            pygame.draw.line(buf, (42, 34, 28), (ox - 11 * f, oy + 7), (ox + 9 * f, oy + 29), 1)

        coat = (242, 248, 255) if cit.hit_flash_timer > 0.0 else cit.coat_color
        if arch == "janitor" and cit.hit_flash_timer <= 0.0:
            coat = (232, 118, 28)  # Iconic high-visibility orange Petersburg street-worker vest!
        elif arch == "businessman" and cit.hit_flash_timer <= 0.0:
            coat = (32, 38, 52)
        elif arch == "umbrella_lady" and cit.hit_flash_timer <= 0.0:
            coat = (138, 42, 68)
        coat_hi = (min(255, coat[0] + 32), min(255, coat[1] + 32), min(255, coat[2] + 32))
        coat_lo = (max(0, coat[0] - 26), max(0, coat[1] - 26), max(0, coat[2] - 26))
        pants = getattr(cit, "pants_color", (28, 32, 42))

        # 1. Animated dangling legs + boots/sneakers/heels
        pygame.draw.rect(buf, pants, (ox - 5, oy + 29, 4, 12))
        pygame.draw.rect(buf, pants, (ox + 1, oy + 29, 4, 12))
        shoe_c = (236, 240, 248) if arch in ("student", "skater") else (18, 20, 26)
        pygame.draw.rect(buf, shoe_c, (ox - 6 + sway // 2, oy + 39, 6, 4), 0, border_radius=1)
        pygame.draw.rect(buf, shoe_c, (ox + 1 + sway // 2, oy + 39, 6, 4), 0, border_radius=1)

        # 2. Distinct archetype torso & silhouette!
        if arch in ("babushka", "umbrella_lady"):
            # Flared skirt / elegant A-line Petersburg coat silhouette!
            skirt_poly = [(ox - 7, oy + 14), (ox + 7, oy + 14), (ox + 11 + sway // 2, oy + 35), (ox - 11 + sway // 2, oy + 35)]
            pygame.draw.polygon(buf, coat, skirt_poly)
            pygame.draw.polygon(buf, (16, 18, 26), skirt_poly, 1)
            if arch == "babushka":
                # Warm patterned shawl across shoulders
                pygame.draw.polygon(buf, (186, 72, 82), [(ox - 9, oy + 14), (ox + 9, oy + 14), (ox, oy + 25)])
                pygame.draw.line(buf, (242, 208, 108), (ox - 7, oy + 16), (ox, oy + 23), 1)
                pygame.draw.line(buf, (242, 208, 108), (ox + 7, oy + 16), (ox, oy + 23), 1)
            else:
                # Waist belt & fur collar on elegant coat
                pygame.draw.rect(buf, (28, 22, 28), (ox - 8, oy + 23, 16, 2))
                pygame.draw.ellipse(buf, (218, 204, 188), (ox - 8, oy + 12, 16, 5))
        else:
            torso_h = 20 if arch in ("artist", "businessman") else 16
            pygame.draw.rect(buf, coat, (ox - 8, oy + 14, 16, torso_h), 0, border_radius=2)
            pygame.draw.rect(buf, coat_hi, (ox - 7, oy + 15, 5, torso_h - 3))
            pygame.draw.rect(buf, (16, 18, 26), (ox - 8, oy + 14, 16, torso_h), 1, border_radius=2)
            if arch == "janitor":
                # Reflective silver-lime high-vis stripes on worker vest!
                pygame.draw.line(buf, (218, 248, 132), (ox - 7, oy + 21), (ox + 7, oy + 21), 2)
                pygame.draw.line(buf, (218, 248, 132), (ox - 7, oy + 26), (ox + 7, oy + 26), 2)
            elif arch == "businessman":
                # Crisp white dress shirt V-neck & red/gold necktie!
                pygame.draw.polygon(buf, (238, 242, 248), [(ox - 4, oy + 14), (ox + 4, oy + 14), (ox, oy + 23)])
                pygame.draw.line(buf, (198, 42, 52), (ox, oy + 15), (ox, oy + 25), 2)
            elif arch == "musician":
                # Rock leather jacket diagonal silver zipper & lapel studs
                pygame.draw.line(buf, (196, 206, 224), (ox - 4, oy + 15), (ox + 4, oy + 28), 1)
                pygame.draw.rect(buf, (224, 232, 242), (ox - 6, oy + 16, 2, 2))
                pygame.draw.rect(buf, (224, 232, 242), (ox + 4, oy + 16, 2, 2))
            elif arch in ("student", "skater"):
                # Hoodie kangaroo pocket & bright sporty chest stripe
                pygame.draw.rect(buf, coat_lo, (ox - 5, oy + 23, 10, 5), 0, border_radius=1)
                pygame.draw.line(buf, cit.scarf_color, (ox - 7, oy + 19), (ox + 7, oy + 19), 2)

        # 3. Levitating outstretched arms + hands + iconic HAND-HELD PROPS!
        arm_dy = -5 if cit.state in ("windup", "strike") else int(math.sin(cit.hover_phase) * 2)
        lx_h, ly_h = ox - 15, oy + 22 + arm_dy
        rx_h, ry_h = ox + 15, oy + 22 + arm_dy
        pygame.draw.line(buf, coat, (ox - 8, oy + 16), (lx_h, ly_h), 4)
        pygame.draw.line(buf, coat, (ox + 8, oy + 16), (rx_h, ry_h), 4)
        pygame.draw.circle(buf, cit.skin_color, (lx_h, ly_h), 2)
        pygame.draw.circle(buf, cit.skin_color, (rx_h, ry_h), 2)
        if cit.state == "windup":
            pygame.draw.circle(buf, (112, 246, 255), (lx_h, ly_h), 4, 1)
            pygame.draw.circle(buf, (112, 246, 255), (rx_h, ry_h), 4, 1)

        if arch == "babushka":
            # Hanging Soviet/Petersburg string shopping bag (авоська) with oranges & baguette!
            bx_h = rx_h if f > 0 else lx_h
            by_h = ry_h if f > 0 else ly_h
            pygame.draw.ellipse(buf, (198, 186, 152), (bx_h - 4, by_h + 2, 9, 10), 1)
            pygame.draw.circle(buf, (242, 138, 36), (bx_h - 1, by_h + 7), 2)
            pygame.draw.circle(buf, (238, 198, 72), (bx_h + 2, by_h + 8), 2)
        elif arch == "businessman":
            # Leather briefcase swinging from hand!
            bx_h = rx_h if f > 0 else lx_h
            by_h = ry_h if f > 0 else ly_h
            pygame.draw.rect(buf, (62, 42, 28), (bx_h - 5, by_h + 2, 11, 8), 0, border_radius=1)
            pygame.draw.rect(buf, (196, 172, 92), (bx_h - 1, by_h + 4, 3, 2))
        elif arch == "umbrella_lady":
            # Classic open dark-burgundy/navy Petersburg umbrella floating above her!
            ux, uy = (rx_h if f > 0 else lx_h), (ry_h if f > 0 else ly_h)
            pygame.draw.line(buf, (42, 34, 32), (ux, uy + 2), (ux, uy - 22), 2)
            pygame.draw.arc(buf, (38, 62, 96), (ux - 11, uy - 27, 22, 14), 0.0, math.pi, 4)
            pygame.draw.arc(buf, (112, 148, 192), (ux - 11, uy - 27, 22, 14), 0.0, math.pi, 1)

        # 4. Fluttering Petersburg scarf
        if cit.has_scarf and arch not in ("businessman", "janitor"):
            pygame.draw.rect(buf, cit.scarf_color, (ox - 7, oy + 13, 14, 4), 0, border_radius=1)
            tail_dx = -f * (6 + int(math.sin(cit.hover_phase * 2.4) * 3))
            pygame.draw.line(buf, cit.scarf_color, (ox - 4 * f, oy + 16), (ox - 4 * f + tail_dx, oy + 24), 3)

        # 5. Detailed head, varied hairstyles, beards & iconic headwear!
        pygame.draw.rect(buf, cit.skin_color, (ox - 6, oy + 3, 12, 11), 0, border_radius=3)
        pygame.draw.rect(buf, (28, 24, 24), (ox - 6, oy + 3, 12, 11), 1, border_radius=3)
        hst = getattr(cit, "hair_style", "short")
        if hst == "long" or arch == "umbrella_lady":
            pygame.draw.rect(buf, cit.hair_color, (ox - 7, oy + 2, 14, 5), 0, border_radius=2)
            pygame.draw.rect(buf, cit.hair_color, (ox - 7, oy + 5, 3, 11))
            pygame.draw.rect(buf, cit.hair_color, (ox + 4, oy + 5, 3, 11))
        elif hst == "ponytail":
            pygame.draw.rect(buf, cit.hair_color, (ox - 6, oy + 2, 12, 4))
            pygame.draw.ellipse(buf, cit.hair_color, (ox - 9 * f - 2, oy + 4, 5, 9))
        elif hst == "curly":
            for cx_h in (-5, -2, 1, 4):
                pygame.draw.circle(buf, cit.hair_color, (ox + cx_h, oy + 3), 3)
        else:
            pygame.draw.rect(buf, cit.hair_color, (ox - 6, oy + 2, 12, 4), 0, border_radius=1)

        if getattr(cit, "has_beard", False):
            pygame.draw.rect(buf, cit.hair_color, (ox - 5, oy + 11, 10, 4), 0, border_radius=2)

        # Archetype headwear (kerchief / beret / headphones / ushanka / wide-brim hat / backward cap!)
        if arch == "babushka":
            pygame.draw.polygon(buf, (186, 62, 74), [(ox - 7, oy + 13), (ox - 7, oy + 2), (ox, oy - 1), (ox + 7, oy + 2), (ox + 7, oy + 13), (ox + 5, oy + 5), (ox - 5, oy + 5)])
        elif arch == "artist":
            pygame.draw.ellipse(buf, (118, 34, 52), (ox - 9, oy - 1, 18, 6))
            pygame.draw.line(buf, (78, 22, 34), (ox, oy - 2), (ox + 2, oy - 4), 2)
        elif arch == "student":
            # Over-ear headphones!
            pygame.draw.arc(buf, (44, 52, 68), (ox - 7, oy - 1, 14, 12), 0.1, math.pi - 0.1, 2)
            pygame.draw.rect(buf, (76, 224, 212), (ox - 8, oy + 5, 3, 6), 0, border_radius=1)
            pygame.draw.rect(buf, (76, 224, 212), (ox + 5, oy + 5, 3, 6), 0, border_radius=1)
        elif arch == "janitor":
            # Fur ushanka earflap hat!
            pygame.draw.rect(buf, (72, 58, 46), (ox - 7, oy, 14, 5), 0, border_radius=1)
            pygame.draw.rect(buf, (58, 46, 36), (ox - 8, oy + 4, 3, 7))
            pygame.draw.rect(buf, (58, 46, 36), (ox + 5, oy + 4, 3, 7))
        elif arch == "umbrella_lady":
            # Elegant wide-brim Petersburg hat with ribbon!
            pygame.draw.line(buf, (72, 32, 48), (ox - 10, oy + 3), (ox + 10, oy + 3), 2)
            pygame.draw.rect(buf, (96, 38, 58), (ox - 5, oy - 2, 10, 5), 0, border_radius=2)
            pygame.draw.line(buf, (238, 198, 92), (ox - 5, oy + 2), (ox + 5, oy + 2), 1)
        elif arch == "skater":
            # Backward sporty cap!
            pygame.draw.rect(buf, (48, 118, 186), (ox - 6, oy + 1, 12, 4))
            pygame.draw.line(buf, (32, 84, 142), (ox, oy + 4), (ox - 9 * f, oy + 4), 2)
        elif arch == "musician":
            # Red headband / beanie!
            pygame.draw.rect(buf, (186, 44, 54), (ox - 6, oy + 2, 12, 3))

        if getattr(cit, "has_glasses", False):
            pygame.draw.rect(buf, (38, 42, 52), (ox - 5, oy + 6, 4, 4), 1)
            pygame.draw.rect(buf, (38, 42, 52), (ox + 1, oy + 6, 4, 4), 1)

        # 6. SIGNATURE: Completely glowing bright BLUE eyes while possessed! (normal dark eyes once freed!)
        eye_col = (72, 238, 255) if cit.alive else (32, 36, 48)
        ex1 = ox - 4 if cit.facing <= 0 else ox - 2
        ex2 = ox + 1 if cit.facing <= 0 else ox + 3
        pygame.draw.rect(buf, eye_col, (ex1, oy + 7, 3, 2))
        pygame.draw.rect(buf, eye_col, (ex2, oy + 7, 3, 2))
        if cit.alive:
            pygame.draw.circle(buf, (182, 252, 255, 185), (ex1 + 1, oy + 8), 2)
            pygame.draw.circle(buf, (182, 252, 255, 185), (ex2 + 1, oy + 8), 2)

        # Gentle aerodynamic tilt matching horizontal drift velocity!
        tilt = max(-8.0, min(8.0, -cit.vx * 0.08))
        if abs(tilt) > 1.2:
            buf = pygame.transform.rotate(buf, tilt)
        if alpha < 255:
            buf.set_alpha(alpha)
        surface.blit(buf, (sx - buf.get_width() // 2, sy - oy))

    def _render_final_mourgarth(self, surface: pygame.Surface, boss: FinalMourgarthBoss, cx: int, cy: int) -> None:
        """Draws the Unified 500 HP FLYING Final Mourgarth with crystal-clear Level-13-style WHITE floor/air
        telegraph lines & 4-arm 50 HP slash streaks + active hero weapon + Art's 50 HP Shield!"""
        if not boss.alive:
            return
        bx = int(boss.box.centerx - cx)
        by = int(boss.box.centery - cy)
        gy = int(boss.ground_y - cy)
        if bx < -90 or bx > VIRTUAL_WIDTH + 90:
            return

        # 0. UNMISSABLE LEVEL-13-STYLE TELEGRAPH & 4-ARM 50 HP SWEEP LINES!
        if boss.state in ("dive_windup", "dive_strike"):
            hb = boss.four_arm_hitbox()
            sx0 = int(hb.left - cx)
            sy0 = int(hb.top - cy)
            sw = int(hb.w)
            sh = int(hb.h)
            if boss.state == "dive_windup":
                pulse = int(self.time * 18.0) % 2 == 0
                wcol = (255, 255, 255) if pulse else (255, 86, 72)
                c_line = (242, 250, 255) if pulse else (76, 238, 255)
                # Bright pulsing WHITE danger strip on the ground AND at Mourgarth's strike elevation!
                floor_y_ind = min(gy - 5, int(hb.bottom - cy) - 4)
                pygame.draw.rect(surface, wcol, (sx0, gy - 6, sw, 5), 2)
                pygame.draw.rect(surface, c_line, (sx0, floor_y_ind, sw, 4), 1)
                # 4 converging white warning lines from Mourgarth's 4 arms straight across the 50 HP danger zone!
                x_tip = sx0 + sw if boss.facing >= 0 else sx0
                for y_arm in (14, 30, 48, 64):
                    ay = int(boss.y + y_arm - cy)
                    pygame.draw.line(surface, wcol, (bx, ay), (x_tip, ay), 1)
                # Subtle danger fill inside the 50 HP sweep zone
                warn_s = pygame.Surface((max(4, sw), max(4, sh)), pygame.SRCALPHA)
                warn_s.fill((255, 255, 255, 36 if pulse else 18))
                surface.blit(warn_s, (sx0, sy0))
            else:
                # Blazing 4-arm WHITE + CYAN + CRIMSON slash streaks across the entire 50 HP hit zone!
                x_end = sx0 + sw if boss.facing >= 0 else sx0
                for k, y_off in enumerate((12, 28, 46, 62)):
                    ay = int(boss.y + y_off - cy)
                    col_o = (255, 255, 255) if k % 2 == 0 else (255, 82, 68)
                    pygame.draw.line(surface, col_o, (bx, ay), (x_end, ay + (-8 if k < 2 else 8)), 3)
                    pygame.draw.line(surface, (112, 246, 255), (bx, ay), (x_end, ay + (-8 if k < 2 else 8)), 1)

        # 1. Ominous flying energy wings / levitation plume beneath Mourgarth!
        aura_r = 26 + int(math.sin(self.time * 7.0) * 4)
        aura_s = pygame.Surface((88, 96), pygame.SRCALPHA)
        pygame.draw.ellipse(aura_s, (124, 42, 168, 62), (44 - aura_r, 12, aura_r * 2, 72))
        pygame.draw.ellipse(aura_s, (72, 224, 255, 84), (24, 72, 40, 14))
        surface.blit(aura_s, (bx - 44, by - 48))

        # 2. Core Mourgarth 4-armed + 4-weapon pixel-art sprite (real 96x118 Mourgarth strip!)
        if boss.hit_flash_timer > 0.0:
            m_frames = self.mourgarth_armed_flash_r if boss.facing >= 0 else self.mourgarth_armed_flash_l
        elif boss.state in ("dive_windup", "dive_strike", "ranged_windup", "scepter_slam"):
            m_frames = self.mourgarth_armed_atk_r if boss.facing >= 0 else self.mourgarth_armed_atk_l
        else:
            m_frames = self.mourgarth_armed_idle_r if boss.facing >= 0 else self.mourgarth_armed_idle_l
        mf = m_frames[int(self.time * 8.0) % len(m_frames)]
        surface.blit(mf, (bx - mf.get_width() // 2, int(boss.box.bottom - mf.get_height() + 18 - cy)))

        # 3. Active weapon indicator glow (1 weapon at a time — Crossbow / Staff / Scepter / 4-Arm Dive!)
        wx_w = bx + boss.facing * 26
        wy_w = by - 4
        if boss.active_weapon == "crossbow":
            pygame.draw.line(surface, PALETTE["kira_purple"], (wx_w - 6, wy_w), (wx_w + 8, wy_w), 3)
            pygame.draw.line(surface, (238, 178, 255), (wx_w, wy_w - 6), (wx_w, wy_w + 6), 2)
        elif boss.active_weapon == "staff":
            pygame.draw.line(surface, (112, 86, 52), (wx_w, wy_w - 14), (wx_w, wy_w + 18), 3)
            orb_c = ((255, 118, 42), (88, 212, 255), (255, 224, 78))[boss.staff_spell_idx % 3]
            pygame.draw.circle(surface, orb_c, (wx_w, wy_w - 16), 5)
        elif boss.active_weapon == "scepter":
            pygame.draw.line(surface, (92, 54, 128), (wx_w, wy_w - 16), (wx_w, wy_w + 18), 3)
            pygame.draw.circle(surface, (238, 72, 92), (wx_w, wy_w - 18), 6)
            pygame.draw.circle(surface, (255, 224, 132), (wx_w, wy_w - 18), 2)

        # 4. Art's 50 HP Energy Shield (Mourgarth continues attacking freely while shielded!)
        if boss.shield_hp > 0:
            sh_x = int((boss.box.right + 4 if boss.facing >= 0 else boss.box.left - 10) - cx)
            sh_y = int(boss.y + 8 - cy)
            pygame.draw.rect(surface, (76, 214, 255), (sh_x, sh_y, 6, 52), 0, border_radius=2)
            pygame.draw.rect(surface, (224, 252, 255), (sh_x + 1, sh_y + 2, 4, 48), 1)

        # 5. Vic's Weak-Spot Scanner Reticle (+5 crit target!) on Final Mourgarth (works for P1 & P2 Vic!)
        if any(lp.can_see_weak_spots for lp in self._living_players()) and boss.alive:
            ws = boss.weak_spot_box()
            wx, wy = int(ws.centerx - cx), int(ws.centery - cy)
            pulse = 7 + int(math.sin(self.time * 9.0) * 1.5)
            pygame.draw.rect(surface, PALETTE["vic_green"], (int(ws.left - cx), int(ws.top - cy), int(ws.w), int(ws.h)), 1)
            pygame.draw.circle(surface, PALETTE["vic_green"], (wx, wy), pulse, 1)
            pygame.draw.line(surface, (238, 255, 168), (wx - pulse - 3, wy), (wx - 2, wy))
            pygame.draw.line(surface, (238, 255, 168), (wx + 2, wy), (wx + pulse + 3, wy))
            pygame.draw.line(surface, (238, 255, 168), (wx, wy - pulse - 3), (wx, wy - 2))
            pygame.draw.line(surface, (238, 255, 168), (wx, wy + 2), (wx, wy + pulse + 3))

    def _render_showdown_backdrop(self, surface: pygame.Surface, cx: int, cy: int) -> None:
        """Level 24: Showdown — Zone A = Salamander's Palace (shaking throne hall); Zone B = Stormy Castle Courtyard!"""
        if isinstance(self.director, ShowdownDirector) and self.director.zone == "palace":
            self._render_throne_backdrop(surface, cx, cy)
            return
        ox = int((-cx * 0.20) % VIRTUAL_WIDTH)
        surface.blit(self.nb_mothership_sky, (ox - VIRTUAL_WIDTH, 0))
        surface.blit(self.nb_mothership_sky, (ox, 0))
        gy = int(self.level.ground_y - cy)
        for sx0 in range(-60, self.level.width + 120, 170):
            tx = int(sx0 - cx * 0.52)
            if -120 <= tx <= VIRTUAL_WIDTH + 120:
                pygame.draw.rect(surface, (16, 20, 32), (tx, 46, 56, gy - 46))
                pygame.draw.polygon(surface, (22, 26, 42), [(tx - 6, 46), (tx + 28, 12), (tx + 62, 46)])
                pygame.draw.line(surface, (52, 168, 178), (tx + 28, 22), (tx + 28, gy - 12), 1)
        for px0 in range(90, self.level.width - 40, 185):
            px = px0 - cx
            if -80 <= px <= VIRTUAL_WIDTH + 80:
                pygame.draw.rect(surface, (24, 30, 44), (px, 0, 10, gy))
                pygame.draw.line(surface, (62, 224, 218), (px + 4, 0), (px + 4, gy), 1)
                pts = [(px + 10 + k * 29, 42 + int(math.sin(k / 6.0 * math.pi) * 22)) for k in range(7)]
                pygame.draw.lines(surface, (18, 22, 34), False, pts, 2)
                lamp_c = (74, 246, 236) if int(self.time * 4.0 + px0) % 2 == 0 else (238, 72, 82)
                pygame.draw.circle(surface, lamp_c, (px + 5, gy - 26), 3)

    def _render_showdown_actors(self, surface: pygame.Surface, cx: int, cy: int) -> None:
        """Renders all Level 24 Showdown set-pieces: falling palace stones, Salamander ally (unless Lena!),
        hovering Mothership, 2 red-orange Ally Robots, explosive missiles, Vic's amber + Vell's sacrifice & butterfly!"""
        assert isinstance(self.director, ShowdownDirector)
        sd = self.director
        gy = int(self.level.ground_y - cy)

        for dx_r, dy_r, _, sz in sd.debris:
            sx = int(dx_r - cx)
            sy = int(dy_r - cy)
            if -8 <= sx <= VIRTUAL_WIDTH + 8:
                pygame.draw.rect(surface, (124, 132, 148), (sx, sy, int(sz), int(sz)))

        if sd.salamander_npc_visible:
            l_lib = self.enemy_clip_libs["lizard"]
            l_clip = l_lib.get("idle") or next(iter(l_lib.values()))
            lframes = l_clip.frames_right if sd.salamander_npc_facing >= 0 else l_clip.frames_left
            lf = lframes[int(self.time * 5.0) % len(lframes)]
            sx = int(sd.salamander_npc_x - lf.get_width() // 2 - cx)
            sy = int(self.level.ground_y - lf.get_height() + 2 - cy)
            if -48 <= sx <= VIRTUAL_WIDTH + 48:
                pygame.draw.ellipse(surface, (10, 14, 20), (int(sd.salamander_npc_x - 14 - cx), gy - 3, 28, 5))
                surface.blit(lf, (sx, sy))

        if sd.ship_visible:
            mf = self.mothership_hull_frames[int(self.time * 8.0) % len(self.mothership_hull_frames)]
            mx = int(sd.ship_x - mf.get_width() // 2 - cx)
            my = int(sd.ship_y + math.sin(self.time * 2.6) * 5.0 - cy)
            surface.blit(mf, (mx, my))

        r_lib = self.enemy_clip_libs["robot"]
        r_fallback = r_lib.get("walk") or r_lib.get("idle") or next(iter(r_lib.values()))
        for ally in sd.allies:
            if not ally.alive:
                continue
            r_clip = r_lib.get(ally.anim_key) or r_fallback
            r_frames = r_clip.frames_right if ally.facing >= 0 else r_clip.frames_left
            rf = r_frames[int(self.time * 8.0) % len(r_frames)].copy()
            if ally.hit_flash_timer > 0.0:
                rf.fill((220, 220, 220), special_flags=pygame.BLEND_RGB_ADD)
            else:
                rf.fill((178, 56, 10), special_flags=pygame.BLEND_RGB_ADD)
            ax = int(ally.box.centerx - rf.get_width() // 2 - cx)
            ay = int(ally.box.bottom - rf.get_height() + 2 - cy)
            if -48 <= ax <= VIRTUAL_WIDTH + 48:
                pygame.draw.ellipse(surface, (28, 12, 8), (int(ally.x - cx), gy - 3, int(ally.w), 5))
                surface.blit(rf, (ax, ay))
                # Red-orange energy shield (25 HP)
                if ally.shield_hp > 0:
                    sh_x = int((ally.box.right + 2 if ally.facing >= 0 else ally.box.left - 7) - cx)
                    pygame.draw.rect(surface, (255, 118, 42), (sh_x, int(ally.y + 8 - cy), 5, 24))
                    pygame.draw.rect(surface, (255, 224, 132), (sh_x + 1, int(ally.y + 10 - cy), 3, 20), 1)
                # Crisp melee energy blade slash arc when ally strikes enemy robots or boss fists!
                if ally.attack_anim_timer > 0.0:
                    sl_x = int((ally.box.right + 6 if ally.facing >= 0 else ally.box.left - 24) - cx)
                    sl_y = int(ally.y + 4 - cy)
                    a0 = -0.9 if ally.facing >= 0 else math.pi - 0.9
                    a1 = 0.9 if ally.facing >= 0 else math.pi + 0.9
                    pygame.draw.arc(surface, (255, 112, 36), (sl_x, sl_y, 20, 28), a0, a1, 3)
                    pygame.draw.arc(surface, (255, 236, 148), (sl_x + 2, sl_y + 2, 16, 24), a0, a1, 1)
                # Compact ally HP + shield bar so player sees them fighting & taking real hits!
                bx_a = int(ally.box.centerx - 12 - cx)
                by_a = int(ally.y - 8 - cy)
                pygame.draw.rect(surface, (18, 14, 22), (bx_a - 1, by_a - 1, 26, 5))
                hp_w = max(0, int(24 * (ally.hp / max(1, ally.max_hp))))
                pygame.draw.rect(surface, (255, 126, 46), (bx_a, by_a, hp_w, 3))
                if ally.shield_hp > 0:
                    sh_w = max(1, int(24 * (ally.shield_hp / max(1, ally.max_shield_hp))))
                    pygame.draw.rect(surface, (255, 228, 112), (bx_a, by_a - 2, sh_w, 2))

        for m in sd.missiles:
            if m.exploded:
                rad = int(12 + (0.36 - m.explosion_timer) * 78)
                pygame.draw.circle(surface, (255, 118, 42), (int(m.x - cx), int(m.y - cy)), rad, 3)
                pygame.draw.circle(surface, (255, 236, 132), (int(m.x - cx), int(m.y - cy)), max(3, rad // 2), 2)
            else:
                if not m.unavoidable:
                    tx_m = int(m.target_x - cx)
                    pygame.draw.ellipse(surface, (255, 62, 62), (tx_m - 14, gy - 4, 28, 7), 2)
                rf = self.rocket_frames[int(self.time * 16.0) % len(self.rocket_frames)]
                surface.blit(rf, (int(m.x - rf.get_width() // 2 - cx), int(m.y - rf.get_height() // 2 - cy)))

        if sd.vell_visible:
            vx_v = int(sd.vell_x - cx)
            vy_v = int(sd.vell_y - cy)
            if sd.vell_state == "butterfly":
                bf = self.vell_butterfly_r[int(self.time * 16.0) % len(self.vell_butterfly_r)].copy()
                bf.set_alpha(max(0, int(255 * sd.vell_alpha)))
                surface.blit(bf, (vx_v - bf.get_width() // 2, vy_v - bf.get_height() // 2))
            else:
                vc = self.vell_captive_anim.clips["unmasked"]
                vframes = vc.frames_left
                vf = vframes[int(self.time * 6.0) % len(vframes)]
                dy_v = 8 if sd.vell_state == "kneel" else 0
                surface.blit(vf, (vx_v - vf.get_width() // 2, vy_v - vf.get_height() + 34 + dy_v))
                if sd.vell_state == "heal_beam":
                    vic_pl = sd._vic_player()
                    p0 = (vx_v, vy_v + 12)
                    p1 = (int(vic_pl.box.centerx - cx), int(vic_pl.box.centery - cy))
                    pygame.draw.line(surface, (76, 250, 234), p0, p1, 6)
                    pygame.draw.line(surface, (255, 242, 152), p0, p1, 2)

        if sd.phase_flash > 0.01:
            self._portal_flash_surf.set_alpha(int(175 * min(1.0, sd.phase_flash)))
            surface.blit(self._portal_flash_surf, (0, 0))

    def _settle_fallen_hero(self, actor: Player, dt: float) -> None:
        """Lets a hero defeated mid-air or in flight collapse smoothly onto solid ground before amber encasement!"""
        actor.is_flying = False
        actor.kira_creep_mounted = False
        actor.kira_creep_mounting = False
        actor.vx *= max(0.0, 1.0 - dt * 10.0)
        if not actor.on_ground:
            actor.vy = min(460.0, actor.vy + 860.0 * dt)
            solids = self.director.active_solids() if hasattr(self.director, "active_solids") else self.level.solids
            plats = self.director.active_platforms() if hasattr(self.director, "active_platforms") else self.level.platforms
            ww = self.director.active_world_width() if hasattr(self.director, "active_world_width") else self.level.width
            actor.move_and_collide(dt, solids, plats, ww)
            if actor.on_ground:
                self.particles.emit_dust(actor.box.centerx, actor.box.bottom - 1, count=9, spread=46.0)
                self.camera.add_shake(2.2, 0.12)

    def _update_amber_death_sequence(self, dt: float) -> None:
        """Canonical Heroes of Envel defeat sequence: fallen hero collapses to the ground,
        slowly crystallizes into glowing translucent amber (like Lena & Masha), then ends the level!"""
        if not self._amber_death_active:
            self._amber_death_active = True
            self._amber_death_timer = 0.0
            self._amber_lock_burst = False
            self._defeat_cause = "combat"
            self.camera.add_shake(4.2, 0.24)
            focus = self.player if not self._p1_pit_death else (self.player2 or self.player)
            self.particles.emit_ring(focus.box.centerx, focus.box.centery, (255, 192, 54), max_radius=34.0, duration=0.38, width=2)
            self.particles.emit_text(focus.box.centerx, focus.y - 16, "ЗАТОЧЕНИЕ В ЯНТАРЬ...", (255, 212, 82), big=True)
            self.engine.audio.play("time_freeze", 0.72)

        self._amber_death_timer += dt
        t = self._amber_death_timer

        # Settle fallen non-pit hero(es) smoothly onto the floor
        if not self._p1_pit_death:
            self._settle_fallen_hero(self.player, dt)
        if self.player2 is not None and not self._p2_pit_death:
            self._settle_fallen_hero(self.player2, dt)

        # If hero fell off an edge into pit/water while dying, end cleanly as pit defeat!
        eff_abyss = self.level.abyss_y
        if not self._p1_pit_death:
            if (self.level.water_y is not None and self.player.y + self.player.h > self.level.water_y + 4) or (eff_abyss is not None and self.player.y > eff_abyss):
                self._p1_pit_death = True
                if self.player2 is None or self._p2_pit_death:
                    self._defeat_cause = "pit"
                    self._amber_death_active = False
                    self._amber_death_done = True
                    self._on_player_death()
                    return

        # Smooth camera centering on the fallen hero
        focus = self.player if not self._p1_pit_death else (self.player2 or self.player)
        self.camera.update(dt, focus.box.centerx, focus.box.centery, facing=focus.facing, on_ground=True, vx=0.0)

        # Phase 1 (0.0..0.42s): collapse; Phase 2 (0.42..2.28s): translucent amber crystal growth (0 -> 1); Phase 3 (2.28..2.95s): solid lock hold!
        if t >= 0.42:
            u = min(1.0, (t - 0.42) / 1.86)
            eased = u * u * (3.0 - 2.0 * u)
            if not self._p1_pit_death:
                self._p1_amber_progress = max(self._p1_amber_progress, eased)
            if self.player2 is not None and not self._p2_pit_death:
                self._p2_amber_progress = max(self._p2_amber_progress, eased)

            if u < 1.0 and random.random() < 0.72:
                for pl, is_pit in ((self.player, self._p1_pit_death), (self.player2, self._p2_pit_death)):
                    if pl is not None and not is_pit:
                        self.particles.emit_ember(
                            pl.box.centerx + random.uniform(-18, 18),
                            pl.box.bottom - random.uniform(2, 34 * max(0.25, eased)),
                            random.choice(((255, 198, 52), (255, 232, 118), (228, 118, 22))),
                        )
            if u >= 1.0 and not self._amber_lock_burst:
                self._amber_lock_burst = True
                self.camera.add_shake(2.8, 0.18)
                self.engine.audio.play("freezeball", 0.65)
                for pl, is_pit in ((self.player, self._p1_pit_death), (self.player2, self._p2_pit_death)):
                    if pl is not None and not is_pit:
                        self.particles.emit_ring(pl.box.centerx, pl.box.bottom - 16, (255, 224, 96), max_radius=40.0, duration=0.45, width=2)
                        self.particles.emit_burst(pl.box.centerx, pl.box.bottom - 16, (255, 206, 72), count=18, speed=78.0, gravity=-18.0, size=2, life=0.52)

        if t >= 2.95:
            self._amber_death_done = True
            self._on_player_death()

    def _render_amber_death_vignette(self, ui_surface: pygame.Surface) -> None:
        """Soft multi-step translucent honey-amber screen-edge glow while hero is crystallizing into amber."""
        p = max(self._p1_amber_progress, self._p2_amber_progress)
        if p <= 0.04:
            return
        w, h = ui_surface.get_size()
        vig = pygame.Surface((w, h), pygame.SRCALPHA)
        steps = 6
        step_px = 5 * UI_SCALE
        for i in range(steps):
            a = int((46 * p) * ((steps - i) / steps) ** 1.6)
            if a <= 0:
                continue
            off = i * step_px
            pygame.draw.rect(vig, (214, 112, 16, a), (off, off, w - off * 2, h - off * 2), step_px)
        ui_surface.blit(vig, (0, 0))

    def _render_realistic_amber_crystal(
        self,
        surface: pygame.Surface,
        cx_s: int,
        bottom_y: int,
        progress: float,
        cracking: bool = False,
        collapsed: bool = False,
    ) -> None:
        """Draws a realistic, multi-faceted translucent amber crystal monolith slowly encasing a hero
        (layered honey-amber depth, side crystal shards, specular glass streaks, trapped air bubbles & glow cracks!)."""
        p = max(0.0, min(1.0, float(progress)))
        if p <= 0.02:
            return
        w_buf, h_buf = (78, 66) if collapsed else (68, 72)
        buf = pygame.Surface((w_buf, h_buf), pygame.SRCALPHA)
        ox = w_buf // 2
        by = h_buf - 6

        # 1. Warm ambient amber glow aura around hero's feet & crystal core
        h_target = 42 if collapsed else 54
        w_scale = 1.22 if collapsed else 1.0
        glow_r = int((18 if collapsed else 16) + 14 * p)
        pygame.draw.ellipse(buf, (255, 168, 36, int(56 * p)), (ox - glow_r, by - int(h_target * p) - 6, glow_r * 2, int(h_target * p) + 12))

        # 2. Main irregular faceted amber monolith growing organically from base upward
        h_max = int(h_target * p)
        if h_max < 5:
            return
        # Faceted asymmetrical crystal silhouette (wide resinous base -> angular facets -> jagged top spire)
        def _pt(dx: float, frac_y: float) -> tuple[int, int]:
            return (int(ox + dx * w_scale * (0.55 + 0.45 * p)), int(by - h_max * frac_y))

        outer_poly = [
            _pt(-22, 0.00),
            _pt(-24, 0.18),
            _pt(-19, 0.48),
            _pt(-16, 0.78),
            _pt(-6, 0.96),
            _pt(3, 1.00),
            _pt(14, 0.84),
            _pt(20, 0.56),
            _pt(23, 0.24),
            _pt(20, 0.00),
        ]
        # Side crystal spurs emerging from the frozen resin pool at Vic's boots
        left_shard = [_pt(-24, 0.0), _pt(-30, 0.14), _pt(-25, 0.34), _pt(-18, 0.18), _pt(-18, 0.0)]
        right_shard = [_pt(19, 0.0), _pt(28, 0.12), _pt(26, 0.36), _pt(18, 0.24), _pt(16, 0.0)]

        # Deep honey-amber outer crystal shell (semi-transparent so Vic remains clearly visible inside!)
        pygame.draw.polygon(buf, (186, 86, 12, int(138 * p)), left_shard)
        pygame.draw.polygon(buf, (186, 86, 12, int(138 * p)), right_shard)
        pygame.draw.polygon(buf, (214, 108, 16, int(146 * p)), outer_poly)

        # Brighter golden-amber translucent inner core facet
        inner_poly = [
            _pt(-16, 0.05),
            _pt(-17, 0.34),
            _pt(-12, 0.72),
            _pt(1, 0.90),
            _pt(12, 0.72),
            _pt(16, 0.36),
            _pt(14, 0.05),
        ]
        pygame.draw.polygon(buf, (252, 174, 34, int(118 * p)), inner_poly)

        # Crisp light-catching internal crystal facets (gives genuine 3D gemstone geometry!)
        facet_top = [_pt(-12, 0.72), _pt(-6, 0.96), _pt(3, 1.00), _pt(12, 0.72), _pt(0, 0.62)]
        facet_left = [_pt(-24, 0.18), _pt(-19, 0.48), _pt(-12, 0.72), _pt(-14, 0.36), _pt(-16, 0.05)]
        facet_right = [_pt(12, 0.72), _pt(20, 0.56), _pt(23, 0.24), _pt(14, 0.05), _pt(13, 0.42)]
        pygame.draw.polygon(buf, (255, 224, 102, int(92 * p)), facet_top)
        pygame.draw.polygon(buf, (255, 206, 74, int(68 * p)), facet_left)
        pygame.draw.polygon(buf, (148, 56, 8, int(86 * p)), facet_right)

        # Glossy diagonal specular glass highlights & tiny trapped air bubbles inside the amber!
        if h_max >= 18:
            pygame.draw.line(buf, (255, 250, 214, int(215 * p)), _pt(-11, 0.78), _pt(-4, 0.48), 2)
            pygame.draw.line(buf, (255, 246, 194, int(175 * p)), _pt(-14, 0.54), _pt(-9, 0.32), 1)
            pygame.draw.line(buf, (255, 236, 162, int(145 * p)), _pt(8, 0.76), _pt(13, 0.54), 1)
            for bx_b, by_f, br in ((-9, 0.24, 2), (7, 0.38, 2), (-4, 0.62, 1), (10, 0.18, 1)):
                if p >= by_f:
                    bpt = _pt(bx_b, by_f)
                    pygame.draw.circle(buf, (255, 242, 176, int(175 * p)), bpt, br)

        # Sculpted crystal rim outlines (dark honey shadow right/bottom, bright gold rim top/left)
        pygame.draw.polygon(buf, (124, 48, 8, int(215 * p)), outer_poly, 1)
        pygame.draw.polygon(buf, (124, 48, 8, int(195 * p)), left_shard, 1)
        pygame.draw.polygon(buf, (124, 48, 8, int(195 * p)), right_shard, 1)
        pygame.draw.lines(buf, (255, 238, 152, int(225 * p)), False, outer_poly[1:7], 1)

        # Glowing cyan-gold fracture cracks spiderwebbing across the amber as Vell channels her life beam!
        if cracking:
            c_col = (118, 255, 238, 240)
            w_col = (255, 255, 240, 230)
            crack_paths = [
                [_pt(0, 0.54), _pt(-8, 0.68), _pt(-14, 0.76)],
                [_pt(0, 0.54), _pt(9, 0.64), _pt(15, 0.78)],
                [_pt(0, 0.54), _pt(-5, 0.34), _pt(-15, 0.20)],
                [_pt(0, 0.54), _pt(7, 0.30), _pt(16, 0.16)],
                [_pt(0, 0.54), _pt(2, 0.88)],
            ]
            for path in crack_paths:
                pygame.draw.lines(buf, c_col, False, path, 2)
                pygame.draw.lines(buf, w_col, False, path, 1)

        surface.blit(buf, (cx_s - ox, bottom_y - by))

    def _render_hecatoncheir_fist_boss(self, surface: pygame.Surface, boss: HecatoncheirFistBoss, cx: int, cy: int) -> None:
        """Draws the Colossal 500 HP Giant Robot from Level 4 (using the real Hecatoncheir pixel-art sprite!)
        with its two massive hydraulic slamming 50 HP giant fists!"""
        if not boss.alive:
            return
        bcx = int(boss.box.centerx - cx)
        gy = int(boss.ground_y - cy)
        by = int(boss.y - cy) + 12

        # Real Level 4 Hecatoncheir pixel-art hull scaled cleanly (156x146) so its menacing visor stays clearly visible!
        h_lib = self.boss_anim.clips
        trim_col = (242, 68, 62) if boss.hp < boss.max_hp * 0.5 else (68, 226, 220)
        if h_lib:
            h_key = "hurt" if boss.hit_flash_timer > 0.0 else "idle"
            h_clip = h_lib.get(h_key) or next(iter(h_lib.values()))
            h_frames = h_clip.frames_left
            hf = h_frames[int(self.time * 6.0) % len(h_frames)]
            scaled = pygame.transform.scale(hf, (156, 146))
            if boss.hit_flash_timer > 0.0:
                scaled = scaled.copy()
                scaled.fill((120, 120, 120), special_flags=pygame.BLEND_RGB_ADD)
            surface.blit(scaled, (bcx - 78, gy - 148 + int(math.sin(self.time * 3.0) * 2.5)))
        else:
            body_col = (196, 208, 224) if boss.hit_flash_timer > 0.0 else (38, 44, 62)
            pygame.draw.rect(surface, body_col, (bcx - 52, by + 16, 104, 140), 0, border_radius=8)

        # Articulated hydraulic piston arms + colossal 50 HP slamming fists!
        for idx, f in enumerate(boss.fists):
            sh_x = bcx + (-58 if idx == 0 else 58)
            sh_y = gy - 98
            fcx = int(f.box.centerx - cx)
            fcy = int(f.box.centery - cy)
            # Shoulder pivot joint
            pygame.draw.circle(surface, (28, 34, 48), (sh_x, sh_y), 11)
            pygame.draw.circle(surface, trim_col, (sh_x, sh_y), 6, 2)
            # Segmented armored arm boom
            pygame.draw.line(surface, (24, 30, 44), (sh_x, sh_y), (fcx, fcy), 16)
            pygame.draw.line(surface, (74, 86, 110), (sh_x, sh_y), (fcx, fcy), 8)
            pygame.draw.line(surface, trim_col, (sh_x, sh_y), (fcx, fcy), 2)

            if f.state == "aim":
                tx_f = int(f.target_x - cx)
                pulse_c = (255, 62, 58) if int(self.time * 18.0) % 2 == 0 else (255, 214, 82)
                pygame.draw.rect(surface, pulse_c, (tx_f - 4, gy - 7, int(f.w) + 8, 7), 2)
                pygame.draw.line(surface, pulse_c, (fcx, fcy + 20), (tx_f + int(f.w) // 2, gy - 7), 1)

            fx = int(f.x - cx)
            fy = int(f.y - cy)
            fw, fh = int(f.w), int(f.h)
            fcol = (244, 248, 255) if f.hit_flash > 0.0 else ((68, 82, 106) if f.is_vulnerable else (46, 54, 72))
            pygame.draw.rect(surface, fcol, (fx, fy, fw, fh), 0, border_radius=6)
            # Upper armored wrist guard + glowing weak-spot core when slammed/pinned!
            pygame.draw.rect(surface, (34, 42, 58), (fx + 4, fy + 3, fw - 8, 10), 0, border_radius=3)
            if f.is_vulnerable:
                core_c = (112, 255, 168) if int(self.time * 12.0) % 2 == 0 else (255, 236, 122)
                pygame.draw.circle(surface, core_c, (fcx, fy + fh // 2 - 2), 7)
                pygame.draw.circle(surface, (255, 255, 255), (fcx, fy + fh // 2 - 2), 3)
            rim = (118, 255, 168) if f.state == "pinned" else ((255, 92, 68) if f.state in ("aim", "slam") else (106, 118, 146))
            pygame.draw.rect(surface, rim, (fx, fy, fw, fh), 2, border_radius=6)
            for ki in range(4):
                kx = fx + 4 + ki * 12
                pygame.draw.rect(surface, (96, 108, 132), (kx, fy + fh - 12, 10, 9))
                pygame.draw.rect(surface, (18, 22, 32), (kx, fy + fh - 12, 10, 9), 1)

    def _render_ruins_backdrop(self, surface: pygame.Surface, cx: int, cy: int) -> None:
        """Level 22: The Ruins — Breathtaking Nano Banana 3 twilight canyon ruins + layered broken arches & braziers!"""
        if self.nb_ruins_bg is not None:
            ox = int((-cx * 0.22) % VIRTUAL_WIDTH)
            surface.blit(self.nb_ruins_bg, (ox - VIRTUAL_WIDTH, 0))
            surface.blit(self.nb_ruins_bg, (ox, 0))
        else:
            surface.fill((26, 20, 36))
        gy = int(self.level.ground_y - cy)
        # Grounded mid-plane ancient temple arches, crumbled columns & flickering amber fire braziers
        for ax in (136, 460, 890, 1216):
            sx = ax - cx
            if -90 <= sx <= VIRTUAL_WIDTH + 90:
                surface.blit(self.ruins_arch, (sx, gy - 82))
        for px in (254, 650, 790, 1084):
            sx = px - cx
            if -40 <= sx <= VIRTUAL_WIDTH + 40:
                surface.blit(self.ruins_pillar, (sx, gy - 90))
        # Flickering braziers flanking the central ruins altar platform
        for bx, by_base in ((542, 126), (904, 126), (144, self.level.ground_y), (1302, self.level.ground_y)):
            sx = bx - cx
            sy = by_base - 25 - cy
            if -24 <= sx <= VIRTUAL_WIDTH + 24:
                surface.blit(self.ruins_brazier, (sx, sy))
                fl_h = 6 + int(math.sin(self.time * 14.0 + bx) * 2.5)
                pygame.draw.polygon(surface, (255, 146, 44), [(sx + 4, sy + 6), (sx + 9, sy + 6 - fl_h), (sx + 14, sy + 6)])
                pygame.draw.polygon(surface, (255, 236, 138), [(sx + 6, sy + 6), (sx + 9, sy + 6 - max(3, fl_h - 3)), (sx + 12, sy + 6)])

    def _render_ruins_actors(self, surface: pygame.Surface, cx: int, cy: int) -> None:
        """Draws Level 22 story actors: Lena waiting on the central platform -> furious transformation aura,
        and Mourgarth rising & flying away at the end of the level!"""
        assert isinstance(self.director, RuinsDirector)
        rd = self.director
        if rd.lena_visible:
            frames = self.lena_npc_r if rd.lena_facing >= 0 else self.lena_npc_l
            lf = frames[int(self.time * 5.0) % len(frames)]
            lx = int(rd.lena_x - lf.get_width() // 2 - cx)
            ly = int(126 - lf.get_height() + 2 - cy)
            if -48 <= lx <= VIRTUAL_WIDTH + 48:
                pygame.draw.ellipse(surface, (14, 12, 22), (int(rd.lena_x - 10 - cx), int(126 - 3 - cy), 20, 4))
                if rd.stage == "lena_transform":
                    # Pulsing emerald-crimson metamorphosis vortex!
                    p = rd.transform_progress
                    rad = int(10 + p * 28)
                    pygame.draw.circle(surface, (74, 246, 132), (int(rd.lena_x - cx), int(rd.lena_y + 14 - cy)), rad, 2)
                    pygame.draw.circle(surface, (255, 76, 92), (int(rd.lena_x - cx), int(rd.lena_y + 14 - cy)), max(3, rad - 7), 1)
                    jitter = int(math.sin(self.time * 48.0) * 3.0)
                    surface.blit(lf, (lx + jitter, ly))
                else:
                    surface.blit(lf, (lx, ly))
                    if rd.lena_angry:
                        pygame.draw.circle(surface, (255, 72, 86), (int(rd.lena_x - cx), int(rd.lena_y - 4 - cy)), 4, 1)
        if rd.mourgarth_outro_visible:
            bf = self.mourgarth_idle_l[int(self.time * 6.0) % len(self.mourgarth_idle_l)]
            mx = int(rd.mourgarth_outro_x - bf.get_width() // 2 - cx)
            my = int(rd.mourgarth_outro_y + math.sin(self.time * 8.0) * 3.0 - cy)
            if -96 <= mx <= VIRTUAL_WIDTH + 96 and -120 <= my <= VIRTUAL_HEIGHT + 96:
                # Dark-cyan levitation aura beneath Mourgarth as he floats & flies away!
                pygame.draw.ellipse(surface, (58, 242, 232), (int(rd.mourgarth_outro_x - 22 - cx), my + bf.get_height() - 10, 44, 8), 2)
                surface.blit(bf, (mx, my))

    def _render_mothership_actors(self, surface: pygame.Surface, cx: int, cy: int) -> None:
        """Draws Level 20 story actors: broken/taking-off exoskeleton, Avatar King, yellow butterfly -> fainted/awake Vell,
        and the freed tribe fluttering as glowing yellow butterflies across the warehouse!"""
        assert isinstance(self.director, MothershipDirector)
        md = self.director
        gy = int(self.level.ground_y - cy)

        # 1. Exoskeleton (on scrap island or smoking crashed inside Mothership warehouse!)
        if md.zone in ("scrap", "mothership"):
            ex_s = int(md.exo_x - cx)
            ey_s = int(md.exo_y - cy)
            if -70 <= ex_s <= VIRTUAL_WIDTH + 70:
                if md.stage == "takeoff":
                    ef = self.exo_vic_fly_frames[int(self.time * 12.0) % len(self.exo_vic_fly_frames)]
                    ef_up = pygame.transform.rotate(ef, 78.0)
                    surface.blit(ef_up, (ex_s, ey_s))
                else:
                    surface.blit(self.exo_broken_img, (ex_s, ey_s))

        # 2. Avatar Tribe King in the Mothership warehouse & accompanying Vic!
        if md.zone == "mothership" and md.king_visible:
            kframes = self.king_r if md.king_facing >= 0 else self.king_l
            kf = kframes[int(self.time * 4.5) % len(kframes)]
            kx = int(md.king_x - kf.get_width() // 2 - cx)
            ky = int(self.level.ground_y - kf.get_height() + 4 - cy)
            if -64 <= kx <= VIRTUAL_WIDTH + 64:
                pygame.draw.ellipse(surface, (10, 12, 20), (int(md.king_x - 12 - cx), gy - 3, 24, 5))
                surface.blit(kf, (kx, ky))

        # 3. Vell rescue sequence: yellow butterfly -> transforms into Vell & faints -> wakes up & stands!
        if md.zone == "mothership" and md.vell_state != "hidden":
            vx = int(md.vell_x - cx)
            vy = int(md.vell_y - cy)
            if -72 <= vx <= VIRTUAL_WIDTH + 72:
                if md.vell_state == "butterfly":
                    bf = self.vell_butterfly_r[int(self.time * 14.0) % len(self.vell_butterfly_r)]
                    pygame.draw.circle(surface, (255, 232, 92), (vx, vy), 13 + int(math.sin(self.time * 10) * 2), 1)
                    surface.blit(bf, (vx - bf.get_width() // 2, vy - bf.get_height() // 2))
                elif md.vell_state == "fainted":
                    self.vell_captive_anim.play("unmasked")
                    vf = self.vell_captive_anim.current_frame(facing=1)
                    if vf is not None:
                        fainted = pygame.transform.rotate(vf, -86.0)
                        pygame.draw.ellipse(surface, (10, 12, 20), (vx - 22, gy - 4, 44, 6))
                        surface.blit(fainted, (vx - fainted.get_width() // 2, gy - fainted.get_height() + 10))
                    # Gentle dizzy golden stars above fainted Vell
                    for k in range(3):
                        ang = self.time * 4.5 + k * 2.1
                        sx_z = vx + int(math.cos(ang) * 14)
                        sy_z = gy - 22 + int(math.sin(ang) * 4)
                        surface.fill((255, 232, 108), (sx_z, sy_z, 2, 2))
                else:
                    # Awake & standing / visibly walking with striding legs behind Vic back to warehouse!
                    self.vell_captive_anim.play("unmasked")
                    vf = self.vell_captive_anim.current_frame(facing=md.vell_facing)
                    if vf is not None:
                        is_walking = (md.stage == "return_warehouse") and abs(md.vell_x - (self.player.x - 36.0)) > 8.0
                        bob = int(abs(math.sin(self.time * 11.0)) * -2.5) if is_walking else 0
                        pygame.draw.ellipse(surface, (10, 12, 20), (vx - 11, gy - 3, 22, 5))
                        base_x = vx - vf.get_width() // 2
                        base_y = int(self.level.ground_y - vf.get_height() + 4 - cy) + bob
                        if is_walking:
                            # Split upper body + animated alternating striding legs so Vell visibly walks!
                            split_y = max(1, vf.get_height() - 16)
                            upper = vf.subsurface(pygame.Rect(0, 0, vf.get_width(), split_y))
                            surface.blit(upper, (base_x, base_y))
                            stride = math.sin(self.time * 12.0)
                            lx_off = int(round(stride * 3.5))
                            rx_off = -lx_off
                            hip_y = base_y + split_y
                            # Left & right animated boots/legs matching Vell's teal/dark outfit
                            pygame.draw.line(surface, (28, 34, 48), (vx - 3, hip_y), (vx - 3 + lx_off, gy - 2), 4)
                            pygame.draw.line(surface, (52, 62, 82), (vx + 3, hip_y), (vx + 3 + rx_off, gy - 2), 4)
                            pygame.draw.rect(surface, (24, 28, 40), (vx - 5 + lx_off, gy - 3, 5, 3))
                            pygame.draw.rect(surface, (24, 28, 40), (vx + 1 + rx_off, gy - 3, 5, 3))
                        else:
                            surface.blit(vf, (base_x, base_y))

        # 4. Freed Avatar Villagers fluttering as glowing yellow butterflies in the warehouse!
        if md.zone == "mothership" and md.tribe_butterflies:
            for bx0, by0, ph, rad in md.tribe_butterflies:
                bx = int(bx0 + math.cos(ph) * rad - cx)
                by = int(by0 + math.sin(ph * 1.4) * (rad * 0.55) - cy)
                if -24 <= bx <= VIRTUAL_WIDTH + 24:
                    bf_set = self.vell_butterfly_r if math.sin(ph) >= 0 else self.vell_butterfly_l
                    bf = bf_set[int(self.time * 13.0 + ph * 3.0) % len(bf_set)]
                    surface.blit(bf, (bx - bf.get_width() // 2, by - bf.get_height() // 2))

        if md.phase_flash > 0.01:
            self._portal_flash_surf.set_alpha(int(175 * min(1.0, md.phase_flash)))
            surface.blit(self._portal_flash_surf, (0, 0))

    def _render_junk_night_backdrop(self, surface: pygame.Surface, cx: int, cy: int) -> None:
        """Level 19: Comeback Morgarth — The exact Level 17 Scrap & Treasure Island plunged into starlit NIGHT!"""
        if self.nb_junk_night_far is not None:
            self._blit_tiled_x(surface, self.nb_junk_night_far, int(-cx * 0.14), 0)
        else:
            surface.blit(self.junk_night_bg, (0, 0))
        self._blit_tiled_x(surface, self.junk_night_mound, int(-cx * 0.42), self.level.ground_y - 148 - cy)
        # Subtle twinkling fireflies / nocturnal embers drifting across the dark scrap heaps
        for i in range(10):
            fx = int((i * 158 + self.time * (9 + (i % 3) * 4) - cx * 0.72) % (VIRTUAL_WIDTH + 20)) - 10
            fy = int(124 + math.sin(self.time * 2.4 + i * 1.7) * 32 - cy)
            col = (96, 238, 242) if i % 3 == 0 else (238, 196, 86)
            surface.fill(col, (fx, fy, 2, 2))
        # Nighttime solid cover barricades on the island (same 5 positions as Level 17!)
        for idx, cov in enumerate(self.level.junk_covers):
            kx = int(cov.x - cx)
            ky = int(cov.y - cy)
            if -48 <= kx <= VIRTUAL_WIDTH + 48:
                surface.blit(self.junk_night_cover_imgs[idx % len(self.junk_night_cover_imgs)], (kx, ky))

    def _render_petersburg_backdrop(self, surface: pygame.Surface, cx: int, cy: int) -> None:
        """Level 18: Petersburg — Authentic historic Saint Petersburg courtyard (двор-колодец),
        neoclassical доходные дома (ochre, mint, terracotta, cream), St. Isaac's dome & Admiralty spire,
        iconic vaulted courtyard archway, overhead tram wires, cast-iron streetlamps & ginger courtyard cat!"""
        gy = self.level.ground_y - cy
        # 1. Silver-blue Baltic sky + iconic Saint Petersburg skyline (St. Isaac's dome + Admiralty/Peter-Paul spire!)
        self._blit_tiled_x(surface, self.spb_skyline, int(-cx * 0.12), 0)

        # 2. Historic Saint Petersburg narrow street & courtyard facades (доходные дома with white cornices, balconies & drainpipes!)
        self._blit_tiled_x(surface, self.spb_facades, int(-cx * 0.85), gy - 204)

        # 3. Iconic Vaulted Petersburg Courtyard Archway (арка двора-колодца) centered at world x=468!
        ax = int(468 - cx)
        if -140 <= ax <= VIRTUAL_WIDTH + 30:
            surface.blit(self.spb_archway, (ax, gy - 144))
            # Warm golden hanging arch lantern glow
            surface.blit(self._spb_lamp_glow, (ax + 58 - 32, gy - 144 + 44 - 32))

        # 4. Overhead Petersburg catenary tram/trolleybus power wires gently sagging across the narrow street!
        for wx0 in range(0, self.level.width, 260):
            sx0 = int(wx0 - cx)
            sx1 = int(wx0 + 260 - cx)
            if sx1 >= -20 and sx0 <= VIRTUAL_WIDTH + 20:
                pts_top = []
                pts_bot = []
                for step in range(9):
                    u = step / 8.0
                    px_w = int(sx0 + (sx1 - sx0) * u)
                    sag = int(math.sin(u * math.pi) * 14.0)
                    pts_top.append((px_w, 34 - cy + sag))
                    pts_bot.append((px_w, 42 - cy + int(sag * 0.7)))
                pygame.draw.lines(surface, (42, 48, 58), False, pts_top, 1)
                pygame.draw.lines(surface, (52, 58, 68), False, pts_bot, 1)

        # 5. Classic green-slat wrought-iron Petersburg courtyard bench (x=238) + Ginger Courtyard Cat (x=286)!
        bx = int(238 - cx)
        if -60 <= bx <= VIRTUAL_WIDTH + 40:
            # Wrought-iron bench legs & green wooden slats
            pygame.draw.rect(surface, (28, 32, 38), (bx + 3, gy - 12, 3, 12))
            pygame.draw.rect(surface, (28, 32, 38), (bx + 36, gy - 12, 3, 12))
            pygame.draw.rect(surface, (36, 92, 68), (bx, gy - 18, 42, 4))
            pygame.draw.rect(surface, (48, 114, 84), (bx, gy - 13, 42, 3))
            pygame.draw.rect(surface, (28, 72, 52), (bx, gy - 8, 42, 3))
            pygame.draw.rect(surface, (20, 24, 30), (bx, gy - 18, 42, 4), 1)
            # Cozy ginger tabby Petersburg cat sitting on the поребрик next to the bench flicking its tail!
            cat_frames = self.spb_cat_r
            cf = cat_frames[int(self.time * 2.2) % len(cat_frames)]
            surface.blit(cf, (bx + 48, gy - 15))

        # 6. Ornate black cast-iron Petersburg streetlamps with soft warm amber halos!
        for lx_w in (92, 376, 654, 926):
            lx = int(lx_w - cx)
            if -40 <= lx <= VIRTUAL_WIDTH + 40:
                surface.blit(self._spb_lamp_glow, (lx + 12 - 32, gy - 68 + 12 - 32))
                surface.blit(self.spb_lamp, (lx, gy - 68))

    def _render_terrain(self, surface: pygame.Surface, cx: int, cy: int) -> None:
        if self.level.theme == "final_spb":
            gy = self.level.ground_y - cy
            # Rich textured Petersburg cobblestone courtyard ground (multi-tone granite pavers, speckles, cracks,
            # rain grates, mossy seams & glowing blue/amber puddles — zero flat boring blocks!)
            pygame.draw.rect(surface, (18, 22, 30), (0, gy, VIRTUAL_WIDTH, VIRTUAL_HEIGHT - gy))
            pygame.draw.line(surface, (108, 122, 144), (0, gy), (VIRTUAL_WIDTH, gy), 2)
            pygame.draw.line(surface, (48, 56, 70), (0, gy + 2), (VIRTUAL_WIDTH, gy + 2), 1)
            stone_tones = ((44, 48, 58), (36, 42, 52), (52, 54, 62), (32, 36, 46), (48, 46, 54))
            start_x = (cx // 24) * 24
            for wx in range(start_x - 24, cx + VIRTUAL_WIDTH + 24, 24):
                sx = wx - cx
                idx = (wx // 24)
                # Top curbstone row with chiseled bevel, stone speckles & occasional rain-drain grate
                c_top = stone_tones[idx % len(stone_tones)]
                pygame.draw.rect(surface, c_top, (sx, gy + 3, 22, 9))
                pygame.draw.line(surface, (c_top[0] + 24, c_top[1] + 26, c_top[2] + 30), (sx + 1, gy + 3), (sx + 20, gy + 3), 1)
                pygame.draw.rect(surface, (14, 16, 22), (sx, gy + 3, 22, 9), 1)
                # Granite speckles & pebble flecks inside each stone!
                pygame.draw.rect(surface, (c_top[0] + 32, c_top[1] + 34, c_top[2] + 36), (sx + 4 + (idx * 5) % 12, gy + 6, 2, 1))
                pygame.draw.rect(surface, (20, 24, 32), (sx + 10 + (idx * 7) % 8, gy + 8, 2, 2))
                if idx % 7 == 2:
                    # Cast-iron Petersburg courtyard storm drain grate
                    pygame.draw.rect(surface, (22, 26, 34), (sx + 3, gy + 4, 16, 7))
                    for gbar in range(sx + 5, sx + 18, 3):
                        pygame.draw.line(surface, (68, 76, 90), (gbar, gy + 4), (gbar, gy + 10), 1)
                elif idx % 5 == 0:
                    # Shimmering cyan/amber rain puddle glint
                    p_col = (78, 198, 236) if idx % 10 == 0 else (182, 148, 86)
                    pygame.draw.line(surface, p_col, (sx + 4, gy + 4), (sx + 17, gy + 4), 1)
                elif idx % 6 == 4:
                    # Tiny dark-green damp moss tuft in cobblestone crack
                    pygame.draw.rect(surface, (46, 78, 54), (sx + 1, gy + 2, 4, 2))
                # Second & third staggered cobblestone rows with speckles & cracks
                for r_i, (ry, rh, x_sh) in enumerate(((gy + 14, 10, -10), (gy + 26, 12, -2), (gy + 40, 18, -14))):
                    if ry >= VIRTUAL_HEIGHT:
                        continue
                    c_r = stone_tones[(idx + r_i * 2 + 1) % len(stone_tones)]
                    rx = sx + x_sh
                    pygame.draw.rect(surface, c_r, (rx, ry, 22, rh))
                    pygame.draw.rect(surface, (12, 14, 20), (rx, ry, 22, rh), 1)
                    pygame.draw.rect(surface, (c_r[0] + 22, c_r[1] + 24, c_r[2] + 28), (rx + 3 + ((idx + r_i) * 5) % 13, ry + 3, 2, 1))
                    pygame.draw.rect(surface, (16, 18, 26), (rx + 7 + ((idx + r_i) * 9) % 10, ry + min(rh - 3, 6), 2, 1))
                    if (idx + r_i) % 4 == 1:
                        pygame.draw.line(surface, (18, 22, 30), (rx + 6, ry + 2), (rx + 12, ry + min(rh - 2, 7)), 1)

            # 4 Richly Textured Petersburg Wrought-Iron & Carved-Granite Balconies (plus subtle steel foothold highlights on Mourgarth's Throne!)
            for p_idx, plat in enumerate(self.level.platforms):
                px, py, pw, ph = int(plat.x - cx), int(plat.y - cy), int(plat.w), int(plat.h)
                if px + pw < -16 or px > VIRTUAL_WIDTH + 16:
                    continue
                if 600 <= plat.x <= 840:
                    # Physical jumpable footholds integrated directly onto Mourgarth's Pipe & Cable Throne!
                    pygame.draw.line(surface, (118, 224, 248), (px + 3, py), (px + pw - 4, py), 2)
                    pygame.draw.line(surface, (28, 36, 52), (px + 2, py + 2), (px + pw - 3, py + 2), 1)
                    continue
                # Carved scrolled stone support corbels underneath balcony slab
                for br_x in (px + 12, px + pw // 2 - 4, px + pw - 20):
                    pygame.draw.polygon(surface, (52, 56, 68), [(br_x, py + ph), (br_x + 10, py + ph), (br_x + 3, py + ph + 12), (br_x, py + ph + 8)])
                    pygame.draw.line(surface, (96, 106, 122), (br_x + 1, py + ph + 1), (br_x + 8, py + ph + 1), 1)
                    pygame.draw.polygon(surface, (16, 18, 26), [(br_x, py + ph), (br_x + 10, py + ph), (br_x + 3, py + ph + 12), (br_x, py + ph + 8)], 1)
                # Segmented weathered granite balcony deck with speckles, cracks & cyan damp highlights!
                pygame.draw.rect(surface, (52, 56, 68), (px, py, pw, ph))
                for sx_b in range(px + 2, px + pw - 16, 20):
                    b_col = (58, 62, 74) if ((sx_b - px) // 20) % 2 == 0 else (46, 52, 64)
                    pygame.draw.rect(surface, b_col, (sx_b, py + 2, 18, ph - 4))
                    pygame.draw.rect(surface, (86, 94, 110), (sx_b + 4, py + 4, 2, 1))
                    pygame.draw.rect(surface, (28, 32, 42), (sx_b + 11, py + 7, 2, 2))
                pygame.draw.line(surface, (148, 162, 184), (px, py), (px + pw - 1, py), 2)
                pygame.draw.line(surface, (76, 186, 224), (px + 8, py), (px + 34, py), 1)
                pygame.draw.rect(surface, (16, 18, 26), (px, py, pw, ph), 1)
                # Ornate Petersburg cast-iron railing with scroll rings & rust accents
                pygame.draw.line(surface, (26, 30, 40), (px + 2, py - 13), (px + pw - 3, py - 13), 2)
                pygame.draw.line(surface, (96, 108, 126), (px + 2, py - 13), (px + pw - 3, py - 13), 1)
                for rx in range(px + 6, px + pw - 4, 12):
                    pygame.draw.line(surface, (22, 26, 36), (rx, py - 13), (rx, py), 2)
                    pygame.draw.line(surface, (62, 70, 86), (rx, py - 12), (rx, py - 1), 1)
                    if (rx - px) % 24 == 6 and rx + 10 < px + pw:
                        pygame.draw.circle(surface, (52, 60, 78), (rx + 6, py - 6), 4, 1)
                        pygame.draw.circle(surface, (96, 72, 54), (rx + 6, py - 6), 1)
            return

        if self.level.theme == "showdown":
            gy = self.level.ground_y - cy
            start_tile = max(0, (cx // 32) * 32)
            for wx in range(start_tile, min(self.level.width + 32, cx + VIRTUAL_WIDTH + 32), 32):
                surface.blit(self.mothership_floor, (wx - cx, gy))
                surface.blit(self.mothership_floor, (wx - cx, gy + 32))
            if (isinstance(self.director, ShowdownDirector) and self.director.zone == "courtyard") or isinstance(self.director, WaveArenaDirector):
                for plat in self.level.platforms:
                    px, py, pw, ph = int(plat.x - cx), int(plat.y - cy), int(plat.w), int(plat.h)
                    if px + pw < -16 or px > VIRTUAL_WIDTH + 16:
                        continue
                    pygame.draw.rect(surface, (30, 38, 52), (px, py, pw, ph))
                    pygame.draw.line(surface, (76, 236, 228), (px, py), (px + pw - 1, py), 2)
                    pygame.draw.rect(surface, (14, 18, 28), (px, py, pw, ph), 1)
            return

        if self.level.theme == "ruins":
            gy = self.level.ground_y - cy
            start_tile = max(0, (cx // 32) * 32)
            # Ground ancient stonework floor
            for wx in range(start_tile, min(self.level.width + 32, cx + VIRTUAL_WIDTH + 32), 32):
                surface.blit(self.ruins_tile, (wx - cx, gy))
                surface.blit(self.ruins_tile, (wx - cx, gy + 32))
            # Towering jagged cliff walls framing left & right edges of the ruins!
            for cliff_x0, cliff_w, is_left in ((0, 62, True), (self.level.width - 62, 62, False)):
                sx0 = cliff_x0 - cx
                if sx0 + cliff_w < -24 or sx0 > VIRTUAL_WIDTH + 24:
                    continue
                for ty in range(0, self.level.ground_y, 32):
                    for tx in range(cliff_x0, cliff_x0 + cliff_w, 32):
                        surface.blit(self.ruins_tile, (tx - cx, ty - cy))
                # Jagged rock overhang rim facing the canyon
                rim_x = sx0 + cliff_w if is_left else sx0
                pts = []
                for y_r in range(0, gy + 12, 18):
                    jag = (10 if (y_r // 18) % 2 == 0 else -4) * (1 if is_left else -1)
                    pts.append((rim_x + jag, y_r))
                if len(pts) >= 2:
                    poly = [(sx0 if is_left else sx0 + cliff_w, 0), *pts, (sx0 if is_left else sx0 + cliff_w, gy)]
                    pygame.draw.polygon(surface, (36, 32, 44), poly)
                    pygame.draw.lines(surface, (118, 108, 122), False, pts, 2)
            # Carved ancient stepping platforms + central medium ruins platform
            for plat in self.level.platforms:
                px, py, pw, ph = int(plat.x - cx), int(plat.y - cy), int(plat.w), int(plat.h)
                if px + pw < -16 or px > VIRTUAL_WIDTH + 16:
                    continue
                # For the wide central ruins platform, draw weathered stone support pillars underneath!
                if pw >= 260:
                    for sup_x in (px + 28, px + pw // 2 - 13, px + pw - 54):
                        surface.blit(self.ruins_pillar, (sup_x, py + ph - 6))
                for ox in range(0, pw, 32):
                    seg = min(32, pw - ox)
                    if seg == 32:
                        surface.blit(self.ruins_plat_tile, (px + ox, py))
                    else:
                        surface.blit(self.ruins_plat_tile, (px + ox, py), (0, 0, seg, min(14, ph)))
                pygame.draw.line(surface, (162, 148, 156), (px, py + 1), (px + pw - 1, py + 1), 1)
            return

        if self.level.theme == "mothership":
            is_story_ms = isinstance(self.director, MothershipDirector)
            gy = self.level.ground_y - cy
            tile = self.junk_night_tile if (is_story_ms and self.director.zone == "scrap") else self.mothership_floor
            start_tile = max(0, (cx // 32) * 32)
            for wx in range(start_tile, min(self.level.width + 32, cx + VIRTUAL_WIDTH + 32), 32):
                surface.blit(tile, (wx - cx, gy))
                surface.blit(tile, (wx - cx, gy + 32))
            if (not is_story_ms) or self.director.zone == "mothership":
                for plat in self.level.platforms:
                    px, py, pw, ph = int(plat.x - cx), int(plat.y - cy), int(plat.w), int(plat.h)
                    if px + pw < -12 or px > VIRTUAL_WIDTH + 12:
                        continue
                    pygame.draw.rect(surface, (34, 44, 62), (px, py, pw, ph))
                    pygame.draw.line(surface, (68, 242, 232), (px + 1, py + 1), (px + pw - 2, py + 1), 1)
                    pygame.draw.rect(surface, (14, 18, 28), (px, py, pw, ph), 1)
            return
        if self.level.theme == "petersburg":
            # Pale granite ПОРЕБРИК & wet dark Petersburg cobblestones + warm shimmering streetlamp reflections!
            gy = self.level.ground_y - cy
            start_tile = max(0, (cx // 32) * 32)
            for wx in range(start_tile, min(self.level.width + 32, cx + VIRTUAL_WIDTH + 32), 32):
                sx = wx - cx
                surface.blit(self.spb_ground_tile, (sx, gy))
                surface.blit(self.spb_ground_tile, (sx, gy + 32))
            # Subtle warm wet-cobblestone puddle reflections directly beneath the cast-iron streetlamps & arch lantern!
            for lx_w in (104, 388, 526, 666, 938):
                lx = int(lx_w - cx)
                if -40 <= lx <= VIRTUAL_WIDTH + 40:
                    wobble = int(math.sin(self.time * 4.5 + lx_w * 0.05) * 2)
                    pygame.draw.ellipse(surface, (148, 128, 92), (lx - 18 + wobble, gy + 11, 36, 5), 1)
                    pygame.draw.line(surface, (218, 186, 124), (lx - 10 + wobble, gy + 13), (lx + 10 + wobble, gy + 13), 1)
            # Ornate cast-iron Petersburg entrance canopies (2nd-tier tactical elevation ledges for Art & Kira!)
            for plat in self.level.platforms:
                px, py, pw, ph = int(plat.x - cx), int(plat.y - cy), int(plat.w), int(plat.h)
                if px + pw < -12 or px > VIRTUAL_WIDTH + 12:
                    continue
                pygame.draw.rect(surface, (30, 36, 44), (px, py, pw, ph))
                pygame.draw.line(surface, (116, 132, 148), (px + 1, py + 1), (px + pw - 2, py + 1), 1)
                pygame.draw.line(surface, (24, 28, 36), (px + 4, py + ph), (px + 14, py + ph + 10), 2)
                pygame.draw.line(surface, (24, 28, 36), (px + pw - 4, py + ph), (px + pw - 14, py + ph + 10), 2)
                pygame.draw.rect(surface, (16, 18, 24), (px, py, pw, ph), 1)
            return
        if self.level.theme == "junk_night":
            # Nighttime Scrap & Treasure Island terrain (exact Level 17 geometry, dark moonlit palette!)
            for solid in self.level.solids:
                rx, ry, rw, rh = int(solid.x - cx), int(solid.y - cy), int(solid.w), int(solid.h)
                if rx + rw < -16 or rx > VIRTUAL_WIDTH + 16:
                    continue
                for ty in range(0, rh, 32):
                    for tx in range(0, rw, 32):
                        surface.blit(
                            self.junk_night_tile,
                            (rx + tx, ry + ty),
                            (0, 0, min(32, rw - tx), min(32, rh - ty)),
                        )
                pygame.draw.rect(surface, (16, 18, 28), (rx, ry, rw, rh), 1)
                pygame.draw.line(surface, (112, 136, 178), (rx + 1, ry + 1), (rx + rw - 2, ry + 1), 1)
            for plat in self.level.platforms:
                px, py, pw, ph = int(plat.x - cx), int(plat.y - cy), int(plat.w), int(plat.h)
                if px + pw < -12 or px > VIRTUAL_WIDTH + 12:
                    continue
                pygame.draw.rect(surface, (36, 40, 56), (px, py, pw, ph))
                pygame.draw.rect(surface, (66, 78, 104), (px, py, pw, 3))
                for rvx in range(px + 8, px + pw - 6, 16):
                    pygame.draw.rect(surface, (132, 162, 206), (rvx, py + 5, 2, 2))
                pygame.draw.rect(surface, (14, 16, 26), (px, py, pw, ph), 1)
            return
        if self.level.theme == "junk":
            # Main Scrap Island + 4 adjoining sea islets & elevated scrap platforms!
            for solid in self.level.solids:
                rx, ry, rw, rh = int(solid.x - cx), int(solid.y - cy), int(solid.w), int(solid.h)
                if rx + rw < -16 or rx > VIRTUAL_WIDTH + 16:
                    continue
                for ty in range(0, rh, 32):
                    for tx in range(0, rw, 32):
                        surface.blit(
                            self.junk_island_tile,
                            (rx + tx, ry + ty),
                            (0, 0, min(32, rw - tx), min(32, rh - ty)),
                        )
                pygame.draw.rect(surface, (36, 28, 22), (rx, ry, rw, rh), 1)
                pygame.draw.line(surface, (226, 198, 134), (rx + 1, ry + 1), (rx + rw - 2, ry + 1), 1)
            for plat in self.level.platforms:
                px, py, pw, ph = int(plat.x - cx), int(plat.y - cy), int(plat.w), int(plat.h)
                if px + pw < -12 or px > VIRTUAL_WIDTH + 12:
                    continue
                pygame.draw.rect(surface, (118, 66, 38), (px, py, pw, ph))
                pygame.draw.rect(surface, (168, 102, 56), (px, py, pw, 3))
                for rvx in range(px + 8, px + pw - 6, 16):
                    pygame.draw.rect(surface, (206, 212, 218), (rvx, py + 5, 2, 2))
                pygame.draw.rect(surface, (32, 22, 18), (px, py, pw, ph), 1)
            return
        if self.level.theme == "mine" and not isinstance(self.director, FuelMineDirector):
            # Wave Arena Fuel Mine terrain: solid crystal-mine timber & stone floor!
            gy = self.level.ground_y - cy
            start_tile = max(0, (cx // 32) * 32)
            for wx in range(start_tile, min(self.level.width + 32, cx + VIRTUAL_WIDTH + 32), 32):
                surface.blit(self.mine_platform_tile, (wx - cx, gy))
                surface.blit(self.mine_platform_tile, (wx - cx, gy + 24))
                surface.blit(self.mine_platform_tile, (wx - cx, gy + 48))
            pygame.draw.line(surface, (96, 250, 242), (0, gy + 1), (VIRTUAL_WIDTH, gy + 1), 1)
            return
        if self.level.theme == "mine" and isinstance(self.director, FuelMineDirector):
            fm = self.director
            gy = fm.active_ground_y() - cy
            if fm.zone == "scrap":
                start_tile = max(0, (cx // 32) * 32)
                for wx in range(start_tile, cx + VIRTUAL_WIDTH + 32, 32):
                    surface.blit(self.junk_island_tile, (wx - cx, gy))
                    surface.blit(self.junk_island_tile, (wx - cx, gy + 32))
                return
            if fm.zone == "surface":
                # Solid alpine castle ground up to the mine tunnel mouth (open shaft cavity beyond x=964!)
                start_tile = max(0, (cx // 32) * 32)
                for wx in range(start_tile, min(972, cx + VIRTUAL_WIDTH + 32), 32):
                    w_clip = min(32, 972 - wx)
                    surface.blit(self.ground_tile, (wx - cx, gy), (0, 0, w_clip, 32))
                    surface.blit(self.ground_tile, (wx - cx, gy + 32), (0, 0, w_clip, 32))
            elif fm.zone == "cavern":
                # SUSPENDED MINE PLATFORM (x=120..880, y=204) supported by tall timber trestle piers over the chasm!
                px0 = int(fm.cavern_plat_min_x - cx)
                px1 = int(fm.cavern_plat_max_x - cx)
                # Heavy wooden trestle piers descending into the glowing turquoise abyss!
                for wx in range(fm.cavern_plat_min_x + 18, fm.cavern_plat_max_x, 96):
                    sx = int(wx - cx)
                    if -24 <= sx <= VIRTUAL_WIDTH + 24:
                        pygame.draw.rect(surface, (44, 30, 22), (sx - 5, gy + 20, 10, VIRTUAL_HEIGHT - gy))
                        pygame.draw.line(surface, (82, 56, 40), (sx - 3, gy + 20), (sx - 3, VIRTUAL_HEIGHT), 2)
                        # Diagonal support struts + hanging cyan lantern beneath the deck
                        pygame.draw.line(surface, (62, 42, 30), (sx - 5, gy + 34), (sx - 22, gy + 18), 3)
                        pygame.draw.line(surface, (62, 42, 30), (sx + 5, gy + 34), (sx + 22, gy + 18), 3)
                        pygame.draw.circle(surface, (76, 244, 236), (sx, gy + 28), 3)
                # Tiled iron-bolted wooden & carved-stone platform deck (`mine_platform_tile.png`)
                for wx in range(fm.cavern_plat_min_x, fm.cavern_plat_max_x, 32):
                    sx = int(wx - cx)
                    w_clip = min(32, fm.cavern_plat_max_x - wx)
                    if -32 <= sx <= VIRTUAL_WIDTH + 32:
                        surface.blit(self.mine_platform_tile, (sx, gy), (0, 0, w_clip, 24))
                # Glowing turquoise safety trim & dark outline along the suspended platform edges
                pygame.draw.rect(surface, (14, 22, 28), (px0, gy, px1 - px0, 24), 1)
                pygame.draw.line(surface, (96, 250, 242), (px0 + 1, gy + 1), (px1 - 1, gy + 1), 1)
            else:
                # Village cobblestone street up to the mining shaft entrance (x=1780), then a sloped wooden ramp descending into the crystal mining pit!
                shaft_x0 = int(fm.village_shaft_start_x)
                shaft_x1 = int(fm.village_shaft_bottom_x)
                pit_gy = int(fm.village_ground_y + fm.village_shaft_depth - cy)
                start_tile = max(0, (cx // 32) * 32)
                v_tile = self.filhdor_cobble_tile if fm.prosperous_village else self.mine_platform_tile
                for wx in range(start_tile, min(shaft_x0 + 16, cx + VIRTUAL_WIDTH + 32), 32):
                    w_clip = min(32, max(0, shaft_x0 - wx))
                    if w_clip > 0:
                        surface.blit(v_tile, (wx - cx, gy), (0, 0, w_clip, 32))
                        surface.blit(v_tile, (wx - cx, gy + 32), (0, 0, w_clip, 32))
                # Sloped wooden stairs / ramp descending from village street (shaft_x0, gy) into the crystal pit (shaft_x1, pit_gy)!
                rx0, rx1 = shaft_x0 - cx, shaft_x1 - cx
                if rx1 >= -40 and rx0 <= VIRTUAL_WIDTH + 40:
                    pygame.draw.polygon(
                        surface,
                        (32, 42, 50),
                        [(rx0, gy), (rx1, pit_gy), (rx1, VIRTUAL_HEIGHT), (rx0, VIRTUAL_HEIGHT)],
                    )
                    # Wooden stair treads & side handrail along the descending shaft ramp
                    steps_r = 10
                    for s in range(steps_r):
                        u0 = s / steps_r
                        u1 = (s + 1) / steps_r
                        sx0_r = int(rx0 + (rx1 - rx0) * u0)
                        sy0_r = int(gy + (pit_gy - gy) * u0)
                        sx1_r = int(rx0 + (rx1 - rx0) * u1)
                        sy1_r = int(gy + (pit_gy - gy) * u1)
                        pygame.draw.rect(surface, (92, 64, 42), (sx0_r, sy0_r, max(4, sx1_r - sx0_r + 2), 5))
                        pygame.draw.line(surface, (132, 94, 62), (sx0_r, sy0_r), (sx1_r, sy0_r), 1)
                    pygame.draw.line(surface, (74, 52, 36), (rx0, gy - 16), (rx1, pit_gy - 16), 2)
                # Lower crystal mining pit floor (shaft_x1..village_width)
                for wx in range(max(shaft_x1, start_tile), cx + VIRTUAL_WIDTH + 32, 32):
                    surface.blit(self.mine_platform_tile, (wx - cx, pit_gy))
                    surface.blit(self.mine_platform_tile, (wx - cx, pit_gy + 32))
            return
        if self.level.theme == "tower":
            self._render_tv_cubes(surface, cx, cy)
            return
        if self.level.theme == "sewers":
            for idx, solid in enumerate(self.level.solids):
                rx, ry, rw, rh = int(solid.x - cx), int(solid.y - cy), int(solid.w), int(solid.h)
                if rx + rw < -8 or rx > VIRTUAL_WIDTH + 8:
                    continue
                if idx < 3:
                    for ty in range(0, rh, 32):
                        for tx in range(0, rw, 32):
                            surface.blit(self.sewer_tile, (rx + tx, ry + ty), (0, 0, min(32, rw - tx), min(32, rh - ty)))
                    pygame.draw.rect(surface, (14, 20, 18), (rx, ry, rw, rh), 1)
                else:
                    pygame.draw.rect(surface, (20, 26, 24), (rx, ry, rw, rh))
                    pygame.draw.rect(surface, (12, 16, 14), (rx, ry, rw, rh), 1)
            return

        if self.level.theme == "quarter":
            # Render 5 small medieval stone platforms + 1 huge gothic viaduct plaza with carved arches!
            for solid in self.level.solids[:-1]:
                rx, ry, rw, rh = int(solid.x - cx), int(solid.y - cy), int(solid.w), int(solid.h)
                if rx + rw < -16 or rx > VIRTUAL_WIDTH + 16:
                    continue
                pier_h = max(0, VIRTUAL_HEIGHT - (ry + rh))
                if pier_h > 0:
                    # Gothic stone bridge piers & corbel arch haunches descending into the misty abyss!
                    pier_step = 76 if rw > 140 else max(40, rw - 24)
                    px_list = list(range(rx + 8, rx + rw - 16, pier_step))
                    if rw <= 140:
                        px_list = [rx + 6, rx + rw - 20]
                    for px_p in px_list:
                        pw = 14
                        pygame.draw.rect(surface, (46, 42, 58), (px_p, ry + rh, pw, pier_h))
                        pygame.draw.rect(surface, (74, 68, 86), (px_p, ry + rh, 3, pier_h))
                        pygame.draw.rect(surface, (26, 24, 36), (px_p + pw - 3, ry + rh, 3, pier_h))
                        # Carved gothic stone corbel cap & arch spandrels
                        pygame.draw.rect(surface, (86, 78, 94), (px_p - 3, ry + rh, pw + 6, 4))
                        pygame.draw.polygon(surface, (46, 42, 58), [(px_p - 10, ry + rh + 4), (px_p, ry + rh + 4), (px_p, ry + rh + 14)])
                        pygame.draw.polygon(surface, (46, 42, 58), [(px_p + pw + 10, ry + rh + 4), (px_p + pw, ry + rh + 4), (px_p + pw, ry + rh + 14)])
                for ty in range(0, rh, 32):
                    for tx in range(0, rw, 32):
                        surface.blit(self.quarter_stone, (rx + tx, ry + ty), (0, 0, min(32, rw - tx), min(32, rh - ty)))
                pygame.draw.rect(surface, (28, 24, 38), (rx, ry, rw, rh), 1)
            return

        if self.level.theme in ("forest", "ravine"):
            # Wild mossy Pandora stone platforms/slabs over the chasm (solids[:-2] excludes invisible side walls!)
            for idx, solid in enumerate(self.level.solids[:-2]):
                rx, ry, rw, rh = int(solid.x - cx), int(solid.y - cy), int(solid.w), int(solid.h)
                if rx + rw < -16 or rx > VIRTUAL_WIDTH + 16:
                    continue
                pier_h = max(0, VIRTUAL_HEIGHT - (ry + rh))
                if pier_h > 0:
                    # Jagged dark mossy rock formations + hanging luminous roots descending into the chasm
                    pygame.draw.polygon(
                        surface,
                        (24, 28, 44),
                        [(rx + 6, ry + rh), (rx + rw - 6, ry + rh), (rx + rw - 16, ry + rh + pier_h), (rx + 16, ry + rh + pier_h)],
                    )
                    for rt_x in range(rx + 14, rx + rw - 10, 32):
                        rlen = 14 + ((rt_x + idx * 13) % 18)
                        rc = (64, 236, 218) if (rt_x // 32) % 2 == 0 else (188, 108, 236)
                        pygame.draw.line(surface, (36, 54, 62), (rt_x, ry + rh), (rt_x + 2, ry + rh + rlen), 2)
                        pygame.draw.circle(surface, rc, (rt_x + 2, ry + rh + rlen), 1)
                for ty in range(0, rh, 32):
                    for tx in range(0, rw, 32):
                        surface.blit(self.forest_stone, (rx + tx, ry + ty), (0, 0, min(32, rw - tx), min(32, rh - ty)))
                pygame.draw.rect(surface, (20, 32, 42), (rx, ry, rw, rh), 1)
                # Glowing bioluminescent moss highlights along the top lip
                for mx in range(rx + 6, rx + rw - 6, 18):
                    pygame.draw.line(surface, (82, 248, 224), (mx, ry), (mx + 6, ry), 1)
            return

        if self.level.theme == "void" and isinstance(self.director, UnknownLocationDirector):
            if not self.director.in_void:
                # Phase 1: Familiar Pandora forest floor — fracturing into neon RGB glitch slices during glitch_fall!
                solid = self.director.forest_solids[0]
                rx, ry, rw, rh = int(solid.x - cx), int(solid.y - cy), int(solid.w), int(solid.h)
                if self.director.stage == "glitch_fall":
                    for tx in range(0, rw, 28):
                        drop = int((1.15 - self.director.fall_timer) * 45.0 * ((tx // 28) % 3 + 1))
                        gcol = (64, 248, 255) if (tx // 28) % 2 == 0 else (255, 72, 198)
                        pygame.draw.rect(surface, (24, 14, 42), (rx + tx, ry + drop, 24, rh))
                        pygame.draw.rect(surface, gcol, (rx + tx, ry + drop, 24, rh), 1)
                else:
                    for ty in range(0, rh, 32):
                        for tx in range(0, rw, 32):
                            surface.blit(self.forest_stone, (rx + tx, ry + ty), (0, 0, min(32, rw - tx), min(32, rh - ty)))
                    pygame.draw.rect(surface, (20, 32, 42), (rx, ry, rw, rh), 1)
                    # Subtle flickering texture-glitch shimmer right near the fall zone (x=290..448)
                    gx0 = int(292 - cx)
                    if -80 <= gx0 <= VIRTUAL_WIDTH + 20 and int(self.time * 12) % 3 == 0:
                        pygame.draw.line(surface, (64, 248, 255), (gx0, ry + 1), (gx0 + 52, ry + 1), 1)
                        pygame.draw.line(surface, (255, 72, 198), (gx0 + 18, ry + 4), (gx0 + 78, ry + 4), 1)
            else:
                # Phase 2: Wild cosmic-obsidian landing & finish platforms floating in outer space!
                for idx, solid in enumerate(self.level.solids[:-2]):
                    rx, ry, rw, rh = int(solid.x - cx), int(solid.y - cy), int(solid.w), int(solid.h)
                    if rx + rw < -16 or rx > VIRTUAL_WIDTH + 16:
                        continue
                    # Wild jagged underside rock/obsidian silhouette floating in zero-G space
                    pygame.draw.polygon(
                        surface,
                        (26, 16, 48),
                        [
                            (rx + 6, ry + rh),
                            (rx + rw - 6, ry + rh),
                            (rx + rw - 24, ry + rh + 22),
                            (rx + rw // 2, ry + rh + 32),
                            (rx + 26, ry + rh + 18),
                        ],
                    )
                    pygame.draw.polygon(
                        surface,
                        (124, 72, 188),
                        [
                            (rx + 6, ry + rh),
                            (rx + rw - 6, ry + rh),
                            (rx + rw - 24, ry + rh + 22),
                            (rx + rw // 2, ry + rh + 32),
                            (rx + 26, ry + rh + 18),
                        ],
                        1,
                    )
                    for ty in range(0, rh, 24):
                        for tx in range(0, rw, 32):
                            surface.blit(self.void_platform, (rx + tx, ry + ty), (0, 0, min(32, rw - tx), min(24, rh - ty)))
                    pygame.draw.rect(surface, (76, 242, 255), (rx, ry, rw, rh), 1)
                    for gx in range(rx + 8, rx + rw - 10, 22):
                        col = (255, 86, 206) if (gx // 22) % 2 == 0 else (76, 242, 255)
                        pygame.draw.line(surface, col, (gx, ry + 1), (gx + 10, ry + 1), 1)
            return

        if self.level.theme == "village":
            is_forest_zone = isinstance(self.director, HiddenVillageDirector) and self.director.zone == "forest"
            if is_forest_zone or not isinstance(self.director, HiddenVillageDirector):
                for solid in self.level.solids[:-2]:
                    rx, ry, rw, rh = int(solid.x - cx), int(solid.y - cy), int(solid.w), int(solid.h)
                    if rx + rw < -16 or rx > VIRTUAL_WIDTH + 16:
                        continue
                    t_img = self.withered_stone if is_forest_zone else self.forest_stone
                    for ty in range(0, rh, 32):
                        for tx in range(0, rw, 32):
                            surface.blit(t_img, (rx + tx, ry + ty), (0, 0, min(32, rw - tx), min(32, rh - ty)))
                    pygame.draw.rect(surface, (24, 22, 28) if is_forest_zone else (20, 42, 52), (rx, ry, rw, rh), 1)
            else:
                for solid in self.level.village_solids[:-2]:
                    rx, ry, rw, rh = int(solid.x - cx), int(solid.y - cy), int(solid.w), int(solid.h)
                    if rx + rw < -16 or rx > VIRTUAL_WIDTH + 16:
                        continue
                    for ty in range(0, rh, 32):
                        for tx in range(0, rw, 32):
                            surface.blit(self.forest_stone, (rx + tx, ry + ty), (0, 0, min(32, rw - tx), min(32, rh - ty)))
                    pygame.draw.rect(surface, (20, 42, 52), (rx, ry, rw, rh), 1)
                    for mx in range(rx + 6, rx + rw - 6, 18):
                        pygame.draw.line(surface, (108, 252, 238), (mx, ry), (mx + 8, ry), 1)
            return

        if self.level.theme == "editor":
            is_forest_ed = isinstance(self.director, LevelEditorDirector) and self.director.zone == "forest"
            tile = self.withered_stone if is_forest_ed else self.editor_floor
            th = tile.get_height()
            ed_solids = self.director.active_solids()[:-2] if isinstance(self.director, LevelEditorDirector) else self.level.solids[:-2]
            for solid in ed_solids:
                rx, ry, rw, rh = int(solid.x - cx), int(solid.y - cy), int(solid.w), int(solid.h)
                if rx + rw < -16 or rx > VIRTUAL_WIDTH + 16:
                    continue
                for ty in range(0, rh, th):
                    for tx in range(0, rw, 32):
                        surface.blit(tile, (rx + tx, ry + ty), (0, 0, min(32, rw - tx), min(th, rh - ty)))
                rim = (24, 22, 28) if is_forest_ed else (76, 242, 255)
                pygame.draw.rect(surface, rim, (rx, ry, rw, rh), 1)
            return

        if self.level.theme in ("throne", "lair"):
            is_old = isinstance(self.director, MourgarthLairDirector) and self.director.zone == "lower"
            is_falling = isinstance(self.director, MourgarthLairDirector) and self.director.stage == "floor_fall"
            fl_tile = self.lair_old_floor if is_old else self.throne_floor
            cw_tile = self.lair_old_catwalk if is_old else self.throne_catwalk
            # Heavy steel 1st floor (hidden while shattering/falling down into lower vault!)
            if not is_falling:
                gy = int(self.level.ground_y - cy)
                start_t = max(0, (cx // 32) * 32)
                for wx in range(start_t, min(self.level.width + 32, cx + VIRTUAL_WIDTH + 32), 32):
                    surface.blit(fl_tile, (wx - cx, gy))
                    surface.blit(fl_tile, (wx - cx, gy + 24))
                    surface.blit(fl_tile, (wx - cx, gy + 48))
            # 2nd-floor industrial metal catwalks & stepping ledges!
            for plat in self.level.platforms:
                px = int(plat.x - cx)
                py = int(plat.y - cy)
                pw = int(plat.w)
                if px + pw < -16 or px > VIRTUAL_WIDTH + 16:
                    continue
                for tx in range(0, pw, 32):
                    surface.blit(cw_tile, (px + tx, py), (0, 0, min(32, pw - tx), 14))
                rail_c = (48, 44, 42) if is_old else (46, 86, 102)
                pygame.draw.line(surface, rail_c, (px, py - 10), (px + pw, py - 10), 1)
                for post_x in range(px + 2, px + pw, 36):
                    pygame.draw.line(surface, rail_c, (post_x, py - 10), (post_x, py), 1)
            return

        tile_img = self.farm_grass if self.level.theme == "farm" else self.ground_tile
        gy = self.level.ground_y - cy
        min_ground_x = int(self.level.cliff_x) if self.level.cliff_x is not None else 0
        max_ground_x = int(self.level.bridge_start_x) if (self.level.theme == "bridge" and self.level.bridge_start_x is not None) else (cx + VIRTUAL_WIDTH + 32)
        start_tile = max(min_ground_x, (cx // 32) * 32)
        for wx in range(start_tile, min(max_ground_x, cx + VIRTUAL_WIDTH + 32), 32):
            surface.blit(tile_img, (wx - cx, gy))
            surface.blit(tile_img, (wx - cx, gy + 32))

        # Safety fallback: ALWAYS render any level.platforms so NO arena platform can ever be invisible!
        for plat in self.level.platforms:
            px, py, pw, ph = int(plat.x - cx), int(plat.y - cy), int(plat.w), int(plat.h)
            if px + pw < -16 or px > VIRTUAL_WIDTH + 16:
                continue
            pygame.draw.rect(surface, (52, 58, 74), (px, py, pw, ph))
            pygame.draw.line(surface, (148, 166, 194), (px, py), (px + pw - 1, py), 2)
            pygame.draw.rect(surface, (18, 20, 30), (px, py, pw, ph), 1)

        # Level 7 Wooden & Stone Forest Bridge deck + railing spanning x >= bridge_start_x over the alpine gorge!
        if self.level.theme == "bridge" and self.level.bridge_start_x is not None:
            bx0 = int(self.level.bridge_start_x - cx)
            bx1 = int(self.level.width - cx)
            if bx1 >= -16 and bx0 <= VIRTUAL_WIDTH + 16:
                vx0, vx1 = max(-8, bx0), min(VIRTUAL_WIDTH + 8, bx1)
                pygame.draw.rect(surface, (16, 20, 32), (vx0, gy, vx1 - vx0, VIRTUAL_HEIGHT - gy))
                for px_b in range(self.level.bridge_start_x + 12, self.level.width, 72):
                    sx_p = px_b - cx
                    if -16 <= sx_p <= VIRTUAL_WIDTH + 16:
                        pygame.draw.rect(surface, (62, 58, 72), (sx_p, gy + 8, 14, VIRTUAL_HEIGHT - gy))
                        pygame.draw.rect(surface, (96, 92, 108), (sx_p + 2, gy + 8, 3, VIRTUAL_HEIGHT - gy))
                pygame.draw.rect(surface, (108, 72, 44), (vx0, gy, vx1 - vx0, 10))
                pygame.draw.line(surface, (152, 106, 66), (vx0, gy), (vx1, gy), 2)
                pygame.draw.line(surface, (46, 30, 20), (vx0, gy + 10), (vx1, gy + 10), 2)
                pygame.draw.line(surface, (98, 66, 42), (vx0, gy - 14), (vx1, gy - 14), 2)
                for px_post in range(self.level.bridge_start_x + 4, self.level.width, 28):
                    sx_p = px_post - cx
                    if -8 <= sx_p <= VIRTUAL_WIDTH + 8:
                        pygame.draw.rect(surface, (76, 48, 30), (sx_p, gy - 16, 4, 16))
                        pygame.draw.line(surface, (52, 34, 22), (sx_p, gy), (sx_p, gy + 9), 1)

        if self.level.theme in ("alpine", "shop", "bridge"):
            draw_solids = self.level.solids[2:] if self.level.theme in ("shop", "bridge") else self.level.solids[1:]
            for solid in draw_solids:
                rx, ry = int(solid.x - cx), int(solid.y - cy)
                if rx + solid.w >= -8 and rx <= VIRTUAL_WIDTH + 8:
                    pygame.draw.rect(surface, (38, 40, 54), (rx, ry, int(solid.w), int(solid.h)))
                    pygame.draw.rect(surface, (182, 194, 214), (rx, ry, int(solid.w), 3))
                    pygame.draw.rect(surface, (18, 16, 26), (rx, ry, int(solid.w), int(solid.h)), 1)

    def _render_shop_stands(self, surface: pygame.Surface, cx: int, cy: int) -> None:
        """Draws the 6 in-world medieval Shop pedestals with bobbing pixel-art item icons & empty expansion slots!"""
        if not self.level.shop_stands:
            return
        prog = self.engine.progression
        near_stand = self.director.nearest_shop_stand() if isinstance(self.director, (ShopDirector, BridgeDirector)) else None
        for idx, st in enumerate(self.level.shop_stands):
            sx = int(st.x - cx)
            sy = int(st.y - cy)
            if sx < -44 or sx > VIRTUAL_WIDTH + 44:
                continue
            is_near = st is near_stand
            if st.item_id is None:
                surface.blit(self.shop_pedestal_empty, (sx, sy))
                if is_near:
                    pygame.draw.rect(surface, (186, 174, 152), (sx + 1, sy + 2, 32, 30), 1)
                continue

            surface.blit(self.shop_pedestal, (sx, sy))
            item = self.shop_item_map.get(st.item_id)
            hero_cfg = HERO_MAP.get(item["hero_id"]) if item is not None else None
            accent = hero_cfg.accent_color if hero_cfg is not None else PALETTE["text_gold"]
            owned = prog.has_upgrade(st.item_id)

            if is_near:
                hi_col = PALETTE["vic_green"] if owned else PALETTE["text_gold"]
                pygame.draw.rect(surface, hi_col, (sx + 1, sy + 2, 32, 30), 1)

            if not owned:
                bob = int(math.sin(self.time * 3.8 + idx * 1.1) * 2)
                ic = self.shop_item_icons.get(st.item_id)
                # Soft glowing pedestal halo behind the floating upgrade icon
                pygame.draw.circle(surface, accent, (sx + 17, sy - 14 + bob), 10 if is_near else 8, 1)
                if ic is not None:
                    surface.blit(ic, (sx + 7, sy - 24 + bob))
            else:
                # Crisp emerald checkmark above the velvet cushion once purchased!
                pygame.draw.line(surface, PALETTE["vic_green"], (sx + 12, sy - 6), (sx + 16, sy - 2), 2)
                pygame.draw.line(surface, PALETTE["vic_green"], (sx + 16, sy - 2), (sx + 23, sy - 10), 2)

    def _render_shop_world_ui(self, ui_surface: pygame.Surface, cx: int, cy: int) -> None:
        """Crisp 32-bit HD price plaques directly on each in-world pedestal + hover card above the active stand!"""
        assert isinstance(self.director, (ShopDirector, BridgeDirector))
        prog = self.engine.progression
        near_stand = self.director.nearest_shop_stand()

        # 1. Price tags & status plaques directly on all 6 stands inside the Shop
        for st in self.level.shop_stands:
            scx = int(st.centerx - cx)
            if scx < -20 or scx > VIRTUAL_WIDTH + 20:
                continue
            tag_y = int(st.y + 18 - cy)
            if st.item_id is None:
                self.engine.fonts.draw_text(ui_surface, "ПУСТО", (scx, tag_y), color=(158, 148, 142), size=6, bold=True, center=True)
            elif prog.has_upgrade(st.item_id):
                self.engine.fonts.draw_text(ui_surface, "КУПЛ.", (scx, tag_y), color=PALETTE["vic_green"], size=6, bold=True, center=True)
            else:
                cost = int(self.shop_item_map[st.item_id]["cost"])
                can_buy = prog.coins >= cost
                pcol = (255, 224, 92) if can_buy else (238, 118, 98)
                self.engine.fonts.draw_text(ui_surface, f"{cost}", (scx, tag_y), color=pcol, size=7, bold=True, center=True)

        # 2. Clean floating info card above whichever display stand the player is standing at!
        if near_stand is not None:
            card_w = 224
            card_h = 40 if near_stand.item_id is not None else 28
            card_x = max(8, min(VIRTUAL_WIDTH - card_w - 8, int(near_stand.centerx - cx - card_w // 2)))
            card_y = int(near_stand.y - 74 - cy)
            if near_stand.item_id is None:
                box = pygame.Rect(card_x, card_y + 10, card_w, card_h)
                draw_panel(ui_surface, box, bg=(22, 18, 28), border=(146, 136, 128), alpha=232)
                self.engine.fonts.draw_text(ui_surface, "СВОБОДНАЯ ВИТРИНА", (box.centerx, box.y + 8), color=PALETTE["text_gold"], size=8, bold=True, center=True)
                self.engine.fonts.draw_text(ui_surface, "Скоро появятся новые товары!", (box.centerx, box.y + 19), color=PALETTE["text_muted"], size=7, center=True)
            else:
                item = self.shop_item_map[near_stand.item_id]
                hero_cfg = HERO_MAP.get(item["hero_id"])
                accent = hero_cfg.accent_color if hero_cfg is not None else PALETTE["text_gold"]
                owned = prog.has_upgrade(item["id"])
                cost = int(item["cost"])
                can_buy = prog.coins >= cost
                box = pygame.Rect(card_x, card_y, card_w, card_h)
                draw_panel(ui_surface, box, bg=(18, 14, 24), border=PALETTE["vic_green"] if owned else PALETTE["panel_gold"], accent_top=accent, alpha=238)
                self.engine.fonts.draw_text(ui_surface, item["name"], (box.centerx, box.y + 8), color=accent, size=8, bold=True, center=True)
                self.engine.fonts.draw_text(ui_surface, item["desc"], (box.centerx, box.y + 19), color=PALETTE["text_light"], size=6, center=True)
                if owned:
                    self.engine.fonts.draw_text(ui_surface, "УЖЕ КУПЛЕНО", (box.centerx, box.y + 31), color=PALETTE["vic_green"], size=7, bold=True, center=True)
                elif can_buy:
                    self.engine.fonts.draw_text(ui_surface, f"[E] Купить за {cost} монет", (box.centerx, box.y + 31), color=(255, 228, 102), size=7, bold=True, center=True)
                else:
                    self.engine.fonts.draw_text(ui_surface, f"Цена: {cost} мон. (не хватает {cost - prog.coins})", (box.centerx, box.y + 31), color=PALETTE["danger"], size=7, bold=True, center=True)
        elif self.director.is_near_counter() and self.level.shop_counter_box is not None:
            cb = self.level.shop_counter_box
            self.engine.fonts.draw_text(ui_surface, "[E] Карта уровней", (int(cb.centerx - cx), int(cb.top - 16 - cy)), color=PALETTE["text_gold"], size=8, bold=True, center=True)

    def _render_complete_overlay(self, ui_surface: pygame.Surface) -> None:
        ui_surface.blit(self._pause_dim, (0, 0))
        opts = self._complete_options()
        h = 74 + len(opts) * 26
        box = pygame.Rect(VIRTUAL_WIDTH // 2 - 142, 46, 284, h)
        is_amber_defeat = self.complete_show_defeat_title
        draw_panel(
            ui_surface,
            box,
            bg=PALETTE["panel_dark"],
            border=PALETTE["danger"] if is_amber_defeat else PALETTE["panel_gold"],
            accent_top=PALETTE["danger"] if is_amber_defeat else PALETTE["vic_green"],
        )

        prog = self.engine.progression
        missing = prog.missing_heroes_for_level(self.level_num)
        if is_amber_defeat:
            title = "ПОРАЖЕНИЕ"
            title_col = PALETTE["danger"]
            if self.level_num == 25:
                sub = "Моргарт заточил Лену в янтарь... (Финал засчитан!)"
            else:
                sub = "Моргарт заточил Машу в янтарь... (Уровень 14 засчитан!)"
            sub_col = (255, 186, 98)
        else:
            title = f"УРОВЕНЬ {self.level.level_num} ПРОЙДЕН!"
            title_col = PALETTE["text_gold"]
            if missing:
                rem_names = ", ".join(HERO_MAP[h_id].name for h_id in missing if h_id in HERO_MAP)
                sub = f"Чтобы открыть дальше, пройди ещё за: {rem_names}"
                sub_col = (255, 212, 118)
            else:
                subs = {
                    1: "Все герои прошли Training Ground -> Sewers открыт!",
                    2: "Все герои прошли Sewers -> Farm открыт!",
                    3: "Все герои прошли Farm -> Castle открыт!",
                    4: "Все герои прошли Castle -> Living quarter открыт!",
                    5: "Все герои прошли Living quarter -> The shop открыт!",
                    6: "Все герои спасли Магазин -> Мост в лес открыт справа!",
                    7: "Все герои одолели Копилку и вышли на Мост в лес!",
                    8: "Все герои прошли Forest glade — путь в ущелье открыт!",
                    9: "Все герои преодолели The ravine — впереди Unknown location!",
                    10: "Все герои выбрались из Unknown location — путь в The hidden village открыт!",
                    11: "Вик спас путь через Скрытую деревню и получил 4 уровень (Починка)!",
                    12: "Баквит открыл путь из Редактора уровней прямо в замок Моргарта!",
                    13: "Моргарт возродился с 4 оружиями героев -> Moukgarth's lair открыт!",
                    14: "Логово Моргарта пройдено! Баквит предупредил о новой встрече!",
                    15: "Башня связи пройдена! Кира получила 4 уровень (20+20 стрел)!",
                    16: "Аппарат заправлен бирюзовым топливом — пора лететь через море!",
                    25: "Моргарт пал навсегда! Первая часть пройдена — смотри финал!",
                }
                sub = subs.get(self.level_num, "Все доступные герои прошли уровень!")
                sub_col = PALETTE["vic_green"]

        self.engine.fonts.draw_text(ui_surface, title, (VIRTUAL_WIDTH // 2, 58), color=title_col, size=13, bold=True, center=True)
        time_line = f"Время: {format_level_time(self.level_timer)}"
        if self.complete_is_new_record:
            time_line += "  ★ НОВЫЙ РЕКОРД!"
        elif self.complete_best_time is not None:
            time_line += f"  •  Рекорд: {format_level_time(self.complete_best_time)}"
        self.engine.fonts.draw_text(
            ui_surface,
            time_line,
            (VIRTUAL_WIDTH // 2, 73),
            color=(126, 250, 174) if self.complete_is_new_record else (218, 228, 246),
            size=7,
            bold=True,
            center=True,
        )
        self.engine.fonts.draw_text(ui_surface, sub, (VIRTUAL_WIDTH // 2, 85), color=sub_col, size=7, bold=True, center=True)

        for i, (label, _, disabled) in enumerate(opts):
            r = pygame.Rect(VIRTUAL_WIDTH // 2 - 122, 102 + i * 26, 244, 21)
            draw_menu_button(ui_surface, self.engine.fonts, r, label, selected=(i == self.complete_idx), disabled=disabled)

    def _render_choice_overlay(self, ui_surface: pygame.Surface) -> None:
        if self.choice_prompt is None:
            return
        title, opt0, opt1 = self.choice_prompt
        ui_surface.blit(self._pause_dim, (0, 0))
        box = pygame.Rect(VIRTUAL_WIDTH // 2 - 172, 74, 344, 118)
        draw_panel(ui_surface, box, bg=PALETTE["panel_dark"], border=(76, 242, 232), accent_top=(76, 242, 232))
        self.engine.fonts.draw_text(ui_surface, title, (VIRTUAL_WIDTH // 2, 92), color=PALETTE["text_gold"], size=10, bold=True, center=True)
        for i, label in enumerate((opt0, opt1)):
            r = pygame.Rect(VIRTUAL_WIDTH // 2 - 156, 114 + i * 32, 312, 25)
            draw_menu_button(ui_surface, self.engine.fonts, r, label, selected=(i == self.choice_idx))

    def _render_pause_overlay(self, ui_surface: pygame.Surface) -> None:
        ui_surface.blit(self._pause_dim, (0, 0))
        box = pygame.Rect(VIRTUAL_WIDTH // 2 - 104, 48, 208, 152)
        draw_panel(ui_surface, box, bg=PALETTE["panel_dark"], border=PALETTE["panel_gold"], accent_top=(156, 36, 44))
        self.engine.fonts.draw_text(ui_surface, "ПАУЗА", (VIRTUAL_WIDTH // 2, 64), color=PALETTE["text_gold"], size=14, bold=True, center=True)
        labels = ["Продолжить", "Начать заново", "Карта уровней", "Главное меню"]
        for i, label in enumerate(labels):
            r = pygame.Rect(VIRTUAL_WIDTH // 2 - 84, 82 + i * 26, 168, 21)
            draw_menu_button(ui_surface, self.engine.fonts, r, label, selected=(i == self.pause_idx))
        # Clean, intuitive controls cheat-sheet ONLY inside Pause screen (keeps gameplay HUD 100% clean!)
        if self.engine.input.gamepad_connected:
            c1 = "A Прыжок/ОК  •  X Удар  •  RT/B Навык  •  LT Бег  •  Y Действие"
            c2 = "LB/Прав.стик Магия  •  LB Капюшон  •  RB Ускор/Неон  •  Select/R3 Камера"
        else:
            c1 = "A/D Шаг  •  Shift Бег  •  Space Прыжок  •  J/ЛКМ Удар  •  K/ПКМ Навык"
            c2 = "Q/Колесо Магия  •  E Действие  •  Ctrl Капюшон  •  C Ускор/Неон"
        self.engine.fonts.draw_text(ui_surface, c1, (VIRTUAL_WIDTH // 2, 218), color=(226, 232, 244), size=7, bold=True, center=True)
        self.engine.fonts.draw_text(ui_surface, c2, (VIRTUAL_WIDTH // 2, 232), color=PALETTE["text_muted"], size=6, center=True)

    def _render_defeat_overlay(self, ui_surface: pygame.Surface) -> None:
        ui_surface.blit(self._defeat_dim, (0, 0))
        if self.wave_arena and isinstance(self.director, WaveArenaDirector):
            box = pygame.Rect(VIRTUAL_WIDTH // 2 - 122, 62, 244, 158)
            draw_panel(ui_surface, box, bg=PALETTE["panel_dark"], border=PALETTE["panel_gold"], accent_top=PALETTE["text_gold"])
            self.engine.fonts.draw_text(ui_surface, "АРЕНА ВОЛН ЗАВЕРШЕНА", (VIRTUAL_WIDTH // 2, 78), color=PALETTE["text_gold"], size=11, bold=True, center=True)
            rec_tag = "  ★ НОВЫЙ РЕКОРД!" if self._arena_new_record else ""
            self.engine.fonts.draw_text(
                ui_surface,
                f"Пройдено волн: {self.director.waves_cleared}{rec_tag}",
                (VIRTUAL_WIDTH // 2, 98),
                color=(122, 248, 172) if self._arena_new_record else PALETTE["text_light"],
                size=8,
                bold=True,
                center=True,
            )
            prog = self.engine.progression
            best_w = prog.arena_best_wave_2p if self.player2 is not None else prog.arena_best_wave_1p
            self.engine.fonts.draw_text(
                ui_surface,
                f"Побеждено врагов: {self.director.total_kills}  •  Рекорд: {best_w} волн",
                (VIRTUAL_WIDTH // 2, 114),
                color=(188, 212, 238),
                size=7,
                center=True,
            )
            for i, label in enumerate(("Попробовать снова", "Сменить арену / героев", "Главное меню")):
                r = pygame.Rect(VIRTUAL_WIDTH // 2 - 84, 136 + i * 25, 168, 21)
                draw_menu_button(ui_surface, self.engine.fonts, r, label, selected=(i == self.defeat_idx))
            return
        box = pygame.Rect(VIRTUAL_WIDTH // 2 - 112, 82, 224, 118)
        is_amber_defeat = (self._defeat_cause == "combat")
        bdr_c = (242, 168, 42) if is_amber_defeat else PALETTE["danger"]
        draw_panel(ui_surface, box, bg=PALETTE["panel_dark"], border=bdr_c, accent_top=bdr_c)
        self.engine.fonts.draw_text(
            ui_surface,
            "ЗАТОЧЁН В ЯНТАРЬ" if is_amber_defeat else "ПОРАЖЕНИЕ",
            (VIRTUAL_WIDTH // 2, 100),
            color=(255, 214, 86) if is_amber_defeat else PALETTE["danger"],
            size=12 if is_amber_defeat else 14,
            bold=True,
            center=True,
        )
        if is_amber_defeat:
            self.engine.fonts.draw_text(
                ui_surface,
                "Герой повержен и застыл в янтаре",
                (VIRTUAL_WIDTH // 2, 116),
                color=(224, 194, 136),
                size=6,
                center=True,
            )
        for i, label in enumerate(("Попробовать снова", "Главное меню")):
            r = pygame.Rect(VIRTUAL_WIDTH // 2 - 84, 128 + i * 25, 168, 21)
            draw_menu_button(ui_surface, self.engine.fonts, r, label, selected=(i == self.defeat_idx))
