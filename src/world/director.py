"""Level encounter directors for Level 1 (Training Ground), Level 2 (Sewers), and Level 3 (Farm)."""

from __future__ import annotations

import math
import random
from dataclasses import dataclass, field
from typing import List, Optional

from src.data.dialogues import (
    BRIDGE_GATE_BARK,
    BRIDGE_PIGGY_BARK,
    BRIDGE_WIN_BARK,
    CASTLE_BACKVIT_WIN_DIALOGUE,
    CASTLE_BOSS_DIALOGUE,
    CASTLE_FLYERS_BARK,
    CASTLE_JETPACK_BARK,
    CHUPA_APOLOGY_ART_DIALOGUE,
    CHUPA_APOLOGY_OTHER_DIALOGUE,
    CHUPA_STEAL_ART_DIALOGUE,
    CHUPA_TAUNT_OTHER_DIALOGUE,
    EDITOR_BACKVIT_DIALOGUE,
    EDITOR_BOSS_BARK,
    EDITOR_FOREST_BARK,
    EDITOR_ROOM_BARK,
    EDITOR_WARP_CASTLE_DIALOGUE,
    FARM_AMBUSH1_BARK,
    FARM_AMBUSH2_BARK,
    FARM_BACKVIT_BOSS_DIALOGUE,
    FARM_INTRO_DIALOGUE,
    FARM_VICTORY_DIALOGUE,
    FILHDOR_CHUPA_DEFEATED,
    FILHDOR_CHUPA_INTRO,
    FILHDOR_VILLAGE_GREET,
    FILHDOR_VILLAGE_MINED,
    FINAL_INTRO_MOURGARTH,
    FINAL_LENA_AMBER_OUTRO,
    FINAL_MOURGARTH_RISES,
    FINAL_VICTORY_OUTRO,
    FOREST_INTRO_BARK,
    FOREST_RESCUE_BARK,
    FOREST_TREE_BARK,
    INTRO_DIALOGUE,
    JUNK_BOSS_BARK,
    JUNK_CHUPA_ULTIMATUM_DIALOGUE,
    JUNK_INTRO_BARK,
    LAIR_BACKVIT_ENDING_DIALOGUE,
    LAIR_INTRO_BARK,
    LAIR_MASHA_AMBER_DIALOGUE,
    LAIR_SALAMANDER_ESCAPE_DIALOGUE,
    MINE_INTRO_BARK,
    MINE_NO_FUEL_BARK,
    MINE_SCORPION_BARK,
    MINE_VILLAGE_GREET_DIALOGUE,
    MINE_VILLAGE_MINED_DIALOGUE,
    MINE_VILLAGE_NO_KILL_DIALOGUE,
    MINE_VILLAGE_REMEMBERED_DIALOGUE,
    PALACE_SALAMANDER_OUTRO,
    SHOWDOWN_ALLIES_SALAMANDER,
    SHOWDOWN_RUMBLE_LENA,
    SHOWDOWN_RUMBLE_SALAMANDER,
    SHOWDOWN_VELL_SACRIFICE,
    SHOWDOWN_VIC_EXO_READY,
    TOWER_BACKVIT_SEA_DIALOGUE,
    TOWER_BOSS_BARK,
    TOWER_INTRO_BARK,
    LIZARD_DEFEAT_DIALOGUE,
    QUARTER_BACKVIT_SHOP_DIALOGUE,
    QUARTER_CREEP_KIRA_BARK,
    QUARTER_CREEP_OTHER_BARK,
    QUARTER_INTRO_BARK,
    QUARTER_KARKINOS_BARK,
    RAVINE_INTRO_BARK,
    RAVINE_PILLARS_BARK,
    RUINS_LENA_INTRO,
    RUINS_MOURGARTH_OUTRO,
    SEWERS_BACKVIT_END_DIALOGUE,
    SEWERS_INTRO_BARK,
    SEWERS_LIZARD_BARK,
    SEWERS_RATS_BARK,
    SHOP_CLEARED_DIALOGUE,
    SHOP_SHOCK_DIALOGUE,
    MOTHERSHIP_BACKVIT_REPAIR,
    MOTHERSHIP_KING_GREET,
    MOTHERSHIP_TRIBE_ESCAPE,
    MOTHERSHIP_VELL_MORSE,
    SPB_AMBUSH_BARK,
    SPB_BACKVIT_OUTRO,
    SPB_INTRO_BARK,
    COMEBACK_AMBUSH_BARK,
    COMEBACK_INTRO_BARK,
    COMEBACK_MOURGARTH_OUTRO,
    THRONE_MOURGARTH_INTRO,
    THRONE_MOURGARTH_REVIVE_DIALOGUE,
    THRONE_PHASE2_BARK,
    THRONE_PHASE3_BARK,
    THRONE_WIN_BARK,
    VELL_ELLIPSIS_DIALOGUE,
    VELL_MORSE_DIALOGUE,
    VICTORY_DIALOGUES,
    VILLAGE_BACKVIT_INTRO,
    VILLAGE_BRIDGE_BARK,
    VILLAGE_EXPLORE_BARK,
    VILLAGE_KING_FEAST_PEARL,
    VILLAGE_KING_GREET,
    VILLAGE_PEARL_BARK,
    VILLAGE_PORTAL_BARK,
    VILLAGE_VELL_MORSE_WARNING,
    VOID_FOREST_BARK,
    WAVE2_BARK,
    WAVE3_BARK,
)
from src.entities.actor import Box
from src.entities.bridge_enemies import PiggyBankBoss
from src.entities.castle_enemies import FlyingMorgartRobot, GorgeObstacle, HecatoncheirBoss
from src.entities.editor_enemies import GlitchStalkerBoss
from src.entities.enemy import TrainingDummy
from src.entities.final_entities import FinalMourgarthBoss, PossessedCitizenEnemy
from src.entities.forest_enemies import CarnivorousTreeEnemy, VellEnemy
from src.entities.lair_enemies import MorgartRobotCrimson, MorgartRobotPlus, MourgarthArmedBoss
from src.entities.junk_enemies import TrashFireball, TrashMonsterBoss
from src.entities.mine_enemies import CentipedeEnemy, ChupacabraThiefEnemy, MinerActor, ScorpionBoss
from src.entities.npc import BackvitNPC
from src.entities.player import Player
from src.entities.quarter_enemies import CreepActor, KarkinosBoss
from src.entities.ravine_enemies import CyberBeeEnemy, RavinePillar
from src.entities.robot_enemy import MorgartRobot
from src.entities.sewer_enemies import RoboRat, ShadowLizard
from src.entities.shop_enemies import ZombieVeggie
from src.entities.showdown_entities import AllyMorgartRobot, HecatoncheirFistBoss, ShowdownMissile
from src.entities.throne_enemies import CrawlingCable, MourgarthBoss
from src.entities.tower_enemies import TvCube, TvMonsterBoss
from src.entities.village_entities import ForestPearlOrb, VellVillageActor, VillageKingNPC, VillageVillager
from src.entities.void_entities import ChupacabraActor, VoidPlatform
from src.world.level import LevelData


@dataclass
class WaveEvent:
    dialogue_lines: List[str] = field(default_factory=list)
    dialogue_speaker: str = "backvit"  # "backvit" | "lizard" | "farmer"
    bark_text: str = ""
    banner_text: str = ""
    reward_text: str = ""
    level_up_text: str = ""
    heal_amount: int = 0
    bonus_coins: int = 0
    play_victory_sfx: bool = False
    open_level_complete: bool = False
    masha_amber_defeat_title: bool = False
    mark_level_completed: bool = False
    start_bridge_seamlessly: bool = False
    choice_prompt: Optional[tuple[str, str, str]] = None
    force_defeat: bool = False


def _director_players(director) -> List[Player]:
    """Returns all living players (P1 and P2 in 2P Co-op) so EITHER player can interact, pick up & trigger!"""
    out: List[Player] = []
    p1 = getattr(director, "player", None)
    if p1 is not None and p1.alive:
        out.append(p1)
    p2 = getattr(director, "player2", None)
    if p2 is not None and p2.alive and p2 is not p1:
        out.append(p2)
    return out or ([p1] if p1 is not None else [])


def _sync_p2_beside_p1(director, dx: float = -22.0) -> None:
    """Places Player 2 cleanly beside Player 1 on portals, zone switches, floor collapses & teleports."""
    p1 = getattr(director, "player", None)
    p2 = getattr(director, "player2", None)
    if p1 is None or p2 is None or p2 is p1 or not p2.alive:
        return
    p2.x = max(18.0, p1.x + dx)
    p2.y = p1.y
    p2.vx = 0.0
    p2.vy = 0.0
    p2.facing = p1.facing


class TrainingGroundDirector:
    """Drives Level 1: wave1 -> wave2 -> wave3 -> Backvit sewer briefing + wide pipe exit."""

    def __init__(self, level: LevelData, player: Player, backvit: BackvitNPC) -> None:
        self.level = level
        self.player = player
        self.backvit = backvit
        self.stage = "intro"
        self.enemies: List = []
        self.last_static_pos = (level.dummy_x, level.ground_y - 34.0)
        self.exit_pipe_active = False

    def start_level(self) -> WaveEvent:
        self.stage = "wave1"
        self.enemies = [TrainingDummy(self.level.dummy_x, self.level.ground_y - 34.0, enhanced=False)]
        return WaveEvent(dialogue_lines=list(INTRO_DIALOGUE), banner_text="TRAINING GROUND")

    def on_enemy_killed(self, enemy) -> None:
        if isinstance(enemy, TrainingDummy) and not enemy.enhanced:
            self.last_static_pos = (enemy.x, enemy.y)

    def on_dialogue_finished(self) -> WaveEvent:
        if self.stage == "backvit_shop_outro":
            self.stage = "finished"
            return WaveEvent(open_level_complete=True)
        return WaveEvent()

    def update(self, dt: float = 0.0, hold_interact: bool = False, interact_pressed: bool = False) -> WaveEvent:
        living = [e for e in self.enemies if e.alive]
        if living:
            return WaveEvent()

        if self.stage == "wave1":
            self.stage = "wave2"
            sx, sy = self.last_static_pos
            self.enemies = [TrainingDummy(sx, sy, enhanced=True)]
            return WaveEvent(bark_text=WAVE2_BARK, banner_text="ОН ДОСТАЛ МЕЧ!")

        if self.stage == "wave2":
            self.stage = "wave3"
            center = max(210.0, min(self.level.width - 210.0, self.player.x))
            left_x = max(70.0, center - 110.0)
            right_x = min(self.level.width - 90.0, center + 110.0)
            y = self.level.ground_y - 34.0
            self.enemies = [
                TrainingDummy(left_x, y, enhanced=True, initial_weak_zone="head"),
                TrainingDummy(right_x, y, enhanced=True, initial_weak_zone="back"),
            ]
            return WaveEvent(bark_text=WAVE3_BARK, banner_text="ВОЛНА 3: 2 МАНЕКЕНА")

        if self.stage == "wave3":
            self.stage = "wave4"
            center = max(250.0, min(self.level.width - 250.0, self.player.x))
            y = self.level.ground_y - 34.0
            spots = (
                max(64.0, center - 170.0),
                max(105.0, center - 95.0),
                min(self.level.width - 125.0, center + 95.0),
                min(self.level.width - 80.0, center + 170.0),
            )
            self.enemies = [
                TrainingDummy(sx, y, enhanced=True, initial_weak_zone=("head" if i % 2 == 0 else "back"))
                for i, sx in enumerate(spots)
            ]
            return WaveEvent(bark_text="Теперь попробуй справиться сразу с четырьмя!", banner_text="ФИНАЛ: 4 МАНЕКЕНА!")

        if self.stage == "wave4":
            self.stage = "go_to_pipe"
            self.exit_pipe_active = True
            if self.level.exit_pipe is not None:
                self.backvit.x = self.level.exit_pipe.left - 34.0
                self.backvit.y = self.level.ground_y - self.backvit.h
                self.backvit.visible = True
                self.backvit.appear_timer = 0.55
            else:
                self.backvit.teleport_near(self.player.x, self.level.ground_y, self.level.width)
            reward = self.player.grant_level0_reward()
            lines = list(VICTORY_DIALOGUES.get(self.player.hero_id, VICTORY_DIALOGUES["kira"]))
            return WaveEvent(
                dialogue_lines=lines,
                banner_text="ИСПЫТАНИЕ ПРОЙДЕНО! К ТРУБЕ >>",
                reward_text=reward,
                play_victory_sfx=True,
            )

        if self.stage == "go_to_pipe" and self.level.exit_pipe is not None:
            pipe = self.level.exit_pipe
            for pl in _director_players(self):
                pbox = pl.box
                if (
                    pbox.right > pipe.left + 6
                    and pbox.left < pipe.right - 6
                    and pbox.bottom >= pipe.top - 4
                    and pbox.top <= pipe.top + 14
                    and pl.vy >= -20.0
                ):
                    self.stage = "finished"
                    return WaveEvent(open_level_complete=True)

        return WaveEvent()

    def spawn_sparring_dummy(self) -> bool:
        if self.stage != "go_to_pipe":
            return False
        if any(e.alive for e in self.enemies):
            return False
        spawn_x = max(90.0, self.player.x - 110.0)
        self.enemies = [TrainingDummy(spawn_x, self.level.ground_y - 34.0, enhanced=True)]
        return True

    @property
    def objective_text(self) -> str:
        if self.stage == "wave1":
            return "Манекен (1/1)"
        if self.stage == "wave2":
            return "Усиленный манекен (1/1)"
        if self.stage == "wave3":
            alive_count = sum(1 for e in self.enemies if e.alive)
            return f"Манекены ({alive_count}/2)"
        if self.stage == "wave4":
            alive_count = sum(1 for e in self.enemies if e.alive)
            return f"Манекены ({alive_count}/4)"
        if self.stage == "go_to_pipe":
            return "Труба справа >>"
        return "Уровень пройден"


class SewersDirector:
    """Drives Level 2 (Sewers):
    Hold E to repair pipe -> 4 Robo-Rats -> Shadow Lizard -> collapse/taunt/flee
    -> Backvit appears and tells hero about Farm harvest for level-up -> Level 2 Complete menu!
    """

    def __init__(self, level: LevelData, player: Player, backvit: Optional[BackvitNPC] = None) -> None:
        self.level = level
        self.player = player
        self.backvit = backvit
        self.stage = "repair"  # repair | rats | lizard | lizard_taunt | lizard_flee | backvit_outro | finished
        self.enemies: List = []
        self.pipe_repaired = False
        self.repair_progress = 0.0
        self.repair_duration = 1.8
        self.lizard: Optional[ShadowLizard] = None
        self.exit_pipe_active = False

    def start_level(self) -> WaveEvent:
        self.stage = "repair"
        self.enemies = []
        return WaveEvent(bark_text=SEWERS_INTRO_BARK, banner_text="SEWERS")

    def on_enemy_killed(self, enemy) -> None:
        pass

    def is_near_burst_pipe(self) -> bool:
        if self.level.burst_pipe is None or self.pipe_repaired:
            return False
        pb = self.level.burst_pipe
        return any(
            abs(pl.box.centerx - pb.centerx) <= 44.0 and abs(pl.box.bottom - pb.bottom) <= 28.0
            for pl in _director_players(self)
        )

    def on_dialogue_finished(self) -> WaveEvent:
        if self.stage == "lizard_taunt" and self.lizard is not None:
            self.stage = "lizard_flee"
            self.lizard.start_flee()
            return WaveEvent()
        if self.stage == "backvit_outro":
            self.stage = "finished"
            return WaveEvent(open_level_complete=True)
        return WaveEvent()

    def update(self, dt: float = 0.0, hold_interact: bool = False, interact_pressed: bool = False) -> WaveEvent:
        if self.stage == "repair":
            if hold_interact and self.is_near_burst_pipe():
                self.repair_progress = min(1.0, self.repair_progress + dt / self.repair_duration)
                if self.repair_progress >= 1.0:
                    self.pipe_repaired = True
                    self.stage = "rats"
                    self.enemies = [
                        RoboRat(95.0, 174.0, initial_weak_zone="head"),
                        RoboRat(280.0, 170.0, initial_weak_zone="back"),
                        RoboRat(575.0, 170.0, initial_weak_zone="head"),
                        RoboRat(740.0, 174.0, initial_weak_zone="back"),
                    ]
                    return WaveEvent(bark_text=SEWERS_RATS_BARK, banner_text="ЗАСАДА: 4 РОБО-КРЫСЫ!")
            else:
                self.repair_progress = max(0.0, self.repair_progress - dt * 0.6)
            return WaveEvent()

        if self.stage == "rats":
            if self.level.water_y is not None:
                for e in self.enemies:
                    if e.alive and e.y + e.h >= self.level.water_y:
                        e.alive = False
                        e.hp = 0
            if not any(e.alive for e in self.enemies):
                self.stage = "rats2"
                self.enemies = [
                    RoboRat(110.0, 174.0, initial_weak_zone="back"),
                    RoboRat(300.0, 170.0, initial_weak_zone="head"),
                    RoboRat(560.0, 170.0, initial_weak_zone="back"),
                    RoboRat(725.0, 174.0, initial_weak_zone="head"),
                ]
                return WaveEvent(bark_text="Из труб выбежала ещё одна стая!", banner_text="ВОЛНА 2: ЕЩЁ 4 РОБО-КРЫСЫ!")
            return WaveEvent()

        if self.stage == "rats2":
            if self.level.water_y is not None:
                for e in self.enemies:
                    if e.alive and e.y + e.h >= self.level.water_y:
                        e.alive = False
                        e.hp = 0
            if not any(e.alive for e in self.enemies):
                self.stage = "lizard"
                drop_x = max(275.0, min(585.0, self.player.x + (64.0 if self.player.x < 440 else -64.0)))
                self.lizard = ShadowLizard(drop_x, -28.0)
                self.enemies = [self.lizard]
                return WaveEvent(bark_text=SEWERS_LIZARD_BARK, banner_text="БОЛЬШАЯ ЯЩЕРИЦА!")
            return WaveEvent()

        if self.stage == "lizard" and self.lizard is not None:
            # v0.9.3: If the Shadow Lizard ever falls into the toxic sewer water, count it as a player victory!
            if self.level.water_y is not None and self.lizard.y + self.lizard.h >= self.level.water_y:
                self.lizard.alive = False
                self.lizard.hp = 0
                self.lizard.fled_done = True
                self.enemies = []
                self.stage = "backvit_outro"
                if self.backvit is not None:
                    bx = max(270.0, min(590.0, self.player.x + (54.0 if self.player.x < 460 else -54.0)))
                    self.backvit.x = bx
                    self.backvit.y = 194.0 - self.backvit.h
                    self.backvit.visible = True
                    self.backvit.appear_timer = 0.55
                return WaveEvent(
                    dialogue_lines=list(SEWERS_BACKVIT_END_DIALOGUE),
                    dialogue_speaker="backvit",
                    banner_text="ЯЩЕРИЦА УПАЛА В ВОДУ — ПОБЕДА!",
                )
            if self.lizard.taunt_triggered:
                self.lizard.taunt_triggered = False
                self.stage = "lizard_taunt"
                return WaveEvent(dialogue_lines=list(LIZARD_DEFEAT_DIALOGUE), dialogue_speaker="lizard")
            return WaveEvent()

        if self.stage == "lizard_flee" and self.lizard is not None:
            if self.lizard.fled_done:
                # Backvit arrives at the end of Level 2 to direct the hero to the Farm!
                self.stage = "backvit_outro"
                if self.backvit is not None:
                    bx = max(270.0, min(590.0, self.player.x + (54.0 if self.player.x < 460 else -54.0)))
                    self.backvit.x = bx
                    self.backvit.y = 194.0 - self.backvit.h
                    self.backvit.visible = True
                    self.backvit.appear_timer = 0.55
                return WaveEvent(
                    dialogue_lines=list(SEWERS_BACKVIT_END_DIALOGUE),
                    dialogue_speaker="backvit",
                    banner_text="БАКВИТ ВЕРНУЛСЯ!",
                )
            return WaveEvent()

        return WaveEvent()

    def spawn_sparring_dummy(self) -> bool:
        return False

    @property
    def objective_text(self) -> str:
        if self.stage == "repair":
            pct = int(self.repair_progress * 100)
            return f"Починка трубы ({pct}%)" if pct > 0 else "Труба [зажать E]"
        if self.stage in ("rats", "rats2"):
            alive_count = sum(1 for e in self.enemies if e.alive)
            return f"Робо-крысы ({alive_count}/4)"
        if self.stage in ("lizard", "lizard_taunt", "lizard_flee"):
            return "Большая ящерица"
        return "Баквит"


@dataclass
class FarmFruit:
    x: float
    y: float
    collected: bool = False


class FarmDirector:
    """Drives Level 3 (Farm):
    Collect purple fruits [E] & place in crate [E]:
    - After 2 fruits -> 1 Morgart Robot (Phil -> Lv.2! Others -> no mid-level heal)
    - After 3rd fruit -> 2 Morgart Robots capture Farmer (Art/Kira/Vic -> Lv.2! Phil -> nothing extra)
    - After all 5 fruits -> Farmer warns about Morgart -> Level 3 Complete!
    """

    def __init__(self, level: LevelData, player: Player, backvit: Optional[BackvitNPC] = None) -> None:
        self.level = level
        self.player = player
        self.backvit = backvit
        self.stage = "harvest"  # harvest | robot1 | robot2 | farmer_outro | backvit_boss_outro | finished
        self.enemies: List = []
        self.exit_pipe_active = False

        self.fruits: List[FarmFruit] = [FarmFruit(fx, level.ground_y - 16.0) for fx in level.fruit_positions]
        self.total_fruits = len(self.fruits)
        self.carrying_fruit = False
        self.fruit_carrier: Optional[Player] = None
        self._last_fruit_picker: Optional[Player] = None
        self.deposited_fruits = 0
        self.farmer_captured = False
        self._ambush1_done = False
        self._ambush2_done = False

    def start_level(self) -> WaveEvent:
        self.stage = "harvest"
        return WaveEvent(
            dialogue_lines=list(FARM_INTRO_DIALOGUE),
            dialogue_speaker="farmer",
            banner_text="FARM",
        )

    def on_enemy_killed(self, enemy) -> None:
        pass

    def on_dialogue_finished(self) -> WaveEvent:
        if self.stage == "farmer_outro":
            # Backvit arrives at the end of Level 3 to announce it's time to face the Boss!
            self.stage = "backvit_boss_outro"
            if self.backvit is not None:
                bx = max(140.0, min(self.level.width - 120.0, self.player.x - 42.0))
                self.backvit.x = bx
                self.backvit.y = self.level.ground_y - self.backvit.h
                self.backvit.visible = True
                self.backvit.appear_timer = 0.55
            return WaveEvent(
                dialogue_lines=list(FARM_BACKVIT_BOSS_DIALOGUE),
                dialogue_speaker="backvit",
                banner_text="БАКВИТ ПРИШЁЛ!",
            )
        if self.stage == "backvit_boss_outro":
            self.stage = "finished"
            return WaveEvent(open_level_complete=True)
        return WaveEvent()

    def nearest_fruit(self) -> Optional[FarmFruit]:
        if self.carrying_fruit:
            return None
        best_f: Optional[FarmFruit] = None
        best_d = 26.0
        best_p: Optional[Player] = None
        for pl in _director_players(self):
            for f in self.fruits:
                if not f.collected:
                    d = abs(pl.box.centerx - (f.x + 8.0))
                    if d <= best_d:
                        best_d = d
                        best_f = f
                        best_p = pl
        self._last_fruit_picker = best_p
        return best_f

    def is_near_crate(self) -> bool:
        if self.level.crate_box is None:
            return False
        if self.carrying_fruit and self.fruit_carrier is not None and self.fruit_carrier.alive:
            return abs(self.fruit_carrier.box.centerx - self.level.crate_box.centerx) <= 38.0
        return any(abs(pl.box.centerx - self.level.crate_box.centerx) <= 38.0 for pl in _director_players(self))

    def update(self, dt: float = 0.0, hold_interact: bool = False, interact_pressed: bool = False) -> WaveEvent:
        # Combat Wave 1: 1 Morgart Robot
        if self.stage == "robot1":
            if not any(e.alive for e in self.enemies):
                self.stage = "harvest"
                if self.player.hero_id == "phil":
                    msg = self.player.level_up_to_2(play_celebration=True)
                    return WaveEvent(
                        banner_text="ФИЛЛ ДОСТИГ 2 УРОВНЯ!",
                        level_up_text=msg,
                        bark_text="",
                    )
                return WaveEvent(
                    banner_text="РОБОТ ПОВЕРЖЕН!",
                    bark_text="",
                )
            return WaveEvent()

        # Combat Wave 2: 2 Morgart Robots holding the Farmer captive!
        if self.stage == "robot2":
            if not any(e.alive for e in self.enemies):
                self.stage = "harvest"
                self.farmer_captured = False
                if self.player.hero_id != "phil":
                    msg = self.player.level_up_to_2(play_celebration=True)
                    return WaveEvent(
                        banner_text=f"{self.player.config.name.upper()} — УРОВЕНЬ 2!",
                        level_up_text=msg,
                        bark_text="",
                    )
                return WaveEvent(
                    banner_text="ФЕРМЕР ОСВОБОЖДЁН!",
                    bark_text="",
                )
            return WaveEvent()

        # Harvesting phase: pick up fruit [E] and deposit in crate [E] (works for BOTH P1 & P2!)
        if self.stage == "harvest" and interact_pressed:
            if not self.carrying_fruit:
                fruit = self.nearest_fruit()
                if fruit is not None:
                    fruit.collected = True
                    self.carrying_fruit = True
                    self.fruit_carrier = self._last_fruit_picker or self.player
                    self.player.pending_sfx.append("pickup")
            elif self.is_near_crate():
                self.carrying_fruit = False
                self.fruit_carrier = None
                self.deposited_fruits += 1
                self.player.pending_sfx.append("pickup")

                # Trigger Ambush 1 after 2 fruits deposited: 2 Morgart Robots!
                if self.deposited_fruits >= 2 and not self._ambush1_done:
                    self._ambush1_done = True
                    self.stage = "robot1"
                    self.enemies = [
                        MorgartRobot(124.0, self.level.ground_y - 42.0, initial_weak_zone="head"),
                        MorgartRobot(740.0, self.level.ground_y - 42.0, initial_weak_zone="back"),
                    ]
                    return WaveEvent(bark_text=FARM_AMBUSH1_BARK, banner_text="ВНИМАНИЕ: 2 РОБОТА МОРГАРТА!")

                # Trigger Ambush 2 after 1 more fruit (3rd fruit)! 2 Robots capture Farmer!
                if self.deposited_fruits >= 3 and not self._ambush2_done:
                    self._ambush2_done = True
                    self.stage = "robot2"
                    self.farmer_captured = True
                    self.enemies = [
                        MorgartRobot(160.0, self.level.ground_y - 42.0, initial_weak_zone="head"),
                        MorgartRobot(750.0, self.level.ground_y - 42.0, initial_weak_zone="back"),
                    ]
                    return WaveEvent(bark_text=FARM_AMBUSH2_BARK, banner_text="ФЕРМЕР В ПЛЕНУ: 2 РОБОТА!")

                # All fruits collected & deposited -> Farmer reveals Morgart!
                if self.deposited_fruits >= self.total_fruits:
                    self.stage = "farmer_outro"
                    return WaveEvent(
                        dialogue_lines=list(FARM_VICTORY_DIALOGUE),
                        dialogue_speaker="farmer",
                        banner_text="УРОЖАЙ СОБРАН!",
                    )

        return WaveEvent()

    def spawn_sparring_dummy(self) -> bool:
        return False

    @property
    def objective_text(self) -> str:
        if self.stage == "robot1":
            left = sum(1 for e in self.enemies if e.alive)
            return f"Роботы ({left}/2)"
        if self.stage == "robot2":
            left = sum(1 for e in self.enemies if e.alive)
            return f"Роботы ({left}/2)"
        if self.stage == "harvest":
            return f"Фрукты: {self.deposited_fruits}/{self.total_fruits}"
        if self.stage == "backvit_boss_outro":
            return "Баквит"
        return "Фермер"


class CastleDirector:
    """Drives Level 4 (Castle):
    1. 3 Flying Shieldless Morgart Robots (aerial dive strikes bypassing Art's shields!)
    2. Magnetic remains assembly -> Giant Boss Hecatoncheir (150 HP) + Backvit escape warning
    3. Run left to cliff, equip Jetpack [E], jump into abyss!
    4. Side-scrolling Jetpack Chase: dodge obstacles (W/S, Hidden Camera on Obstacle #3 of first 5!),
       shoot backward at Hecatoncheir (10 dmg/shot, 150 HP total, boss doesn't attack) -> Victory!
    """

    def __init__(self, level: LevelData, player: Player, backvit: Optional[BackvitNPC] = None) -> None:
        self.level = level
        self.player = player
        self.backvit = backvit
        self.stage = "flyers"  # flyers | assembling | boss_dialogue | escape | jetpack_chase | boss_dying | finished
        self.enemies: List = []
        self.exit_pipe_active = False

        # Assembly & Boss state
        self.boss: Optional[HecatoncheirBoss] = None
        self.debris_points: List[list[float]] = []  # [x, y] pulling magnetically toward boss_origin
        self.boss_origin = (760.0, 146.0)
        self.assemble_timer = 0.0
        self.has_jetpack = False

        # Jetpack Chase state (high-adrenaline escalating speed & dynamic obstacles!)
        self.chase_active = False
        self.chase_scroll = 0.0
        self.chase_speed = 182.0
        self.obstacles: List[GorgeObstacle] = []
        self._obstacle_spawn_timer = 0.75
        self._obstacle_counter = 0
        self._boss_dying_timer = 0.0
        self._enrage_announced = False

    def start_level(self) -> WaveEvent:
        self.stage = "flyers"
        self.enemies = [
            FlyingMorgartRobot(360.0, hover_y=92.0, initial_dive_cd=0.9, initial_weak_zone="head"),
            FlyingMorgartRobot(670.0, hover_y=84.0, initial_dive_cd=2.0, initial_weak_zone="head"),
            FlyingMorgartRobot(890.0, hover_y=96.0, initial_dive_cd=3.1, initial_weak_zone="head"),
        ]
        return WaveEvent(
            bark_text=CASTLE_FLYERS_BARK,
            banner_text="CASTLE",
        )

    def on_enemy_killed(self, enemy) -> None:
        # Record remains location for magnetic boss assembly!
        if isinstance(enemy, FlyingMorgartRobot):
            self.debris_points.append([enemy.box.centerx, enemy.box.centery])

    def on_dialogue_finished(self) -> WaveEvent:
        if self.stage == "boss_dialogue":
            self.stage = "escape"
            return WaveEvent(bark_text="")
        if self.stage == "backvit_gate_outro":
            self.stage = "finished"
            return WaveEvent(open_level_complete=True)
        return WaveEvent()

    def is_near_jetpack(self) -> bool:
        if self.has_jetpack or self.level.jetpack_pickup is None:
            return False
        return any(abs(pl.box.centerx - self.level.jetpack_pickup.centerx) <= 34.0 for pl in _director_players(self))

    def _spawn_chase_obstacle(self) -> None:
        """Spawns fast, dangerous yet fair gorge obstacles from the LEFT (ahead of hero flying right-to-left!).
        Obstacle #3 (guaranteed among the first 5!) mounts the Hidden Mini-Camera easter egg!"""
        self._obstacle_counter += 1
        idx = self._obstacle_counter
        enraged = self.boss is not None and self.boss.is_enraged
        pattern = (idx - 1) % 6
        has_cam = (idx == 3)
        sx = -44.0
        gap = 78.0 if enraged else 86.0  # Tighter, more thrilling gaps when Hecatoncheir rages!

        if pattern == 0:
            # Tall lower ruin spire (fly high over it!)
            self.obstacles.append(GorgeObstacle(sx, 128.0, 32.0, 148.0, idx, has_camera=has_cam))
        elif pattern == 1:
            # Deep hanging castle stalactite pillar (dive low underneath!)
            self.obstacles.append(GorgeObstacle(sx, -10.0, 32.0, 146.0, idx, has_camera=has_cam))
        elif pattern == 2:
            # Split castle archway — Obstacle #3 carries the Hidden Mini-Camera on lower pillar!
            top_h = 98.0
            self.obstacles.append(GorgeObstacle(sx, -14.0, 32.0, top_h, idx, has_camera=False))
            self.obstacles.append(GorgeObstacle(sx, top_h - 14.0 + gap, 32.0, 130.0, idx, has_camera=has_cam))
        elif pattern == 3:
            # MOVING floating rune stone block bobbing briskly up and down!
            spd = 86.0 if enraged else 64.0
            self.obstacles.append(
                GorgeObstacle(sx, 86.0, 34.0, 68.0, idx, has_camera=has_cam, kind="moving", vy=spd, y_min=26.0, y_max=162.0)
            )
        elif pattern == 4:
            # Tight high-gap archway
            top_h = 58.0
            self.obstacles.append(GorgeObstacle(sx, -10.0, 32.0, top_h, idx, has_camera=has_cam))
            self.obstacles.append(GorgeObstacle(sx, top_h - 10.0 + gap, 32.0, 150.0, idx, has_camera=False))
        else:
            # Double moving-gate challenge or low-gap archway!
            top_h = 132.0
            self.obstacles.append(GorgeObstacle(sx, -10.0, 32.0, top_h, idx, has_camera=False))
            self.obstacles.append(GorgeObstacle(sx, top_h - 10.0 + gap, 32.0, 110.0, idx, has_camera=has_cam))

    def start_jetpack_chase(self) -> WaveEvent:
        """Enters the side-scrolling Jetpack Chase mode against Hecatoncheir!"""
        self.stage = "jetpack_chase"
        self.chase_active = True
        self.chase_speed = 182.0
        self._enrage_announced = False
        self.enemies = []
        self.obstacles = []
        self._obstacle_counter = 0
        self._obstacle_spawn_timer = 0.85
        if self.backvit is not None:
            self.backvit.visible = False
        if self.boss is None:
            self.boss = HecatoncheirBoss(366.0, 90.0)
        self.boss.x = 366.0
        self.boss.y = 90.0
        self.boss.facing = -1
        # Hero flies RIGHT-TO-LEFT (facing=-1), Hecatoncheir pursues behind on the RIGHT, obstacles rush from LEFT!
        self.player.x = 224.0
        self.player.y = 112.0
        self.player.vx = 0.0
        self.player.vy = 0.0
        self.player.facing = -1
        p2 = getattr(self, "player2", None)
        if p2 is not None and p2 is not self.player and p2.alive:
            p2.x = 246.0
            p2.y = 144.0
            p2.vx = 0.0
            p2.vy = 0.0
            p2.facing = -1
        return WaveEvent(
            banner_text="ПОГОНЯ: ГЕКАТОНХЕЙР!",
            bark_text="",
        )

    def update(self, dt: float = 0.0, hold_interact: bool = False, interact_pressed: bool = False) -> WaveEvent:
        if self.stage == "flyers":
            if not any(e.alive for e in self.enemies):
                # Trigger magnetic debris assembly into Hecatoncheir!
                self.stage = "assembling"
                self.assemble_timer = 2.25
                bx = max(360.0, min(980.0, self.player.x + 150.0))
                self.boss_origin = (bx, 146.0)
                if not self.debris_points:
                    self.debris_points = [[bx - 90, 180], [bx, 120], [bx + 90, 180]]
                self.player.pending_sfx.append("boss_assemble")
                return WaveEvent(banner_text="ОБЛОМКИ ПРИТЯГИВАЮТСЯ...")
            return WaveEvent()

        if self.stage == "assembling":
            self.assemble_timer -= dt
            tx, ty = self.boss_origin
            for pt in self.debris_points:
                pt[0] += (tx - pt[0]) * min(1.0, dt * 4.2)
                pt[1] += (ty - pt[1]) * min(1.0, dt * 4.2)
            if self.assemble_timer <= 0.0:
                self.stage = "boss_dialogue"
                self.enemies = []
                self.debris_points = []
                self.boss = HecatoncheirBoss(tx - 44.0, self.level.ground_y - 90.0)
                if self.backvit is not None:
                    self.backvit.x = max(180.0, self.player.x - 44.0)
                    self.backvit.y = self.level.ground_y - self.backvit.h
                    self.backvit.visible = True
                    self.backvit.appear_timer = 0.55
                return WaveEvent(
                    dialogue_lines=list(CASTLE_BOSS_DIALOGUE),
                    dialogue_speaker="backvit",
                    banner_text="БОСС: ГЕКАТОНХЕЙР!",
                )
            return WaveEvent()

        if self.stage == "escape":
            if self.boss is not None:
                self.boss.update_courtyard(dt)
            if interact_pressed and self.is_near_jetpack():
                self.has_jetpack = True
                self.player.pending_sfx.append("pickup")
                return WaveEvent(banner_text="РЕАКТИВНЫЙ РАНЕЦ НАДЕТ!", bark_text=CASTLE_JETPACK_BARK)
            # Once wearing the jetpack, jumping left off the cliff launches the Jetpack Chase!
            if self.has_jetpack and self.level.cliff_x is not None and any(pl.x < self.level.cliff_x - 6.0 for pl in _director_players(self)):
                return self.start_jetpack_chase()
            return WaveEvent()

        if self.stage == "jetpack_chase":
            enraged = False
            rage_event: Optional[WaveEvent] = None
            if self.boss is not None:
                self.boss.update_chase(dt)
                enraged = self.boss.is_enraged
                # Escalate speed continuously as boss loses HP (210 -> 276 px/sec, crisp & exhilarating!)
                hp_frac = 1.0 - (self.boss.hp / max(1, self.boss.max_hp))
                self.chase_speed = 210.0 + hp_frac * 66.0
                if enraged and not self._enrage_announced:
                    self._enrage_announced = True
                    self.player.pending_sfx.append("boss_assemble")
                    rage_event = WaveEvent(
                        banner_text="ЯРОСТЬ ГЕКАТОНХЕЙРА!",
                        bark_text="",
                    )
                if not self.boss.alive:
                    self.stage = "boss_dying"
                    self._boss_dying_timer = 1.85
                    self.obstacles.clear()
                    return WaveEvent(banner_text="ГЕКАТОНХЕЙР ПОВЕРЖЕН!")

            self.chase_scroll += self.chase_speed * dt
            self._obstacle_spawn_timer -= dt
            if self._obstacle_spawn_timer <= 0.0:
                self._obstacle_spawn_timer = 0.96 if enraged else 1.24
                self._spawn_chase_obstacle()

            for ob in self.obstacles:
                ob.x += self.chase_speed * dt
                ob.update_motion(dt)
            self.obstacles = [ob for ob in self.obstacles if ob.x < 516.0 and not ob.smashed_by_boss]
            return rage_event if rage_event is not None else WaveEvent()

        if self.stage == "boss_dying":
            self._boss_dying_timer -= dt
            if self._boss_dying_timer <= 0.0:
                # Backvit arrives at the end of Level 4! If playing as Masha, she upgrades to Lv.2 (+20 HP, +5 atk, Double-Space Flight!)
                self.stage = "backvit_gate_outro"
                lu_text = ""
                if self.player.hero_id == "masha":
                    lu_text = self.player.level_up_to_2()
                return WaveEvent(
                    dialogue_lines=list(CASTLE_BACKVIT_WIN_DIALOGUE),
                    dialogue_speaker="backvit",
                    banner_text="БАКВИТ НА СВЯЗИ!",
                    level_up_text=lu_text,
                    play_victory_sfx=True,
                )
            return WaveEvent()

        return WaveEvent()

    def spawn_sparring_dummy(self) -> bool:
        return False

    @property
    def objective_text(self) -> str:
        if self.stage == "flyers":
            left = sum(1 for e in self.enemies if e.alive)
            return f"Летающие роботы ({left}/3)"
        if self.stage in ("assembling", "boss_dialogue"):
            return "Гекатонхейр"
        if self.stage == "escape":
            return "Ранец слева [E]" if not self.has_jetpack else "Пропасть слева"
        if self.stage == "jetpack_chase" and self.boss is not None:
            return "Погоня: W/S • ЛКМ огонь"
        if self.stage == "backvit_gate_outro":
            return "Баквит"
        return "Босс повержен"


class LivingQuarterDirector:
    """Drives Level 5 (The living quarter):
    1. Platforming across 5 small left platforms -> Big right plaza guarded by 2 Morgart Robots.
    2. Defeat 2 Robots -> Vic levels up to Lv.3 (+20 HP, +5 melee, +1 Fireball w/ 10s cd!); no mid-level heal for others.
    3. Creep flies in & delivers Golden Key (stays on Kira's shoulder as pet; flies away for others!).
    4. Press [E] at the massive Gate -> Gate awakens into Boss KARKINOS (200 HP, 40 HP claw, x2 claw weak spot!).
    5. Defeat Karkinos -> Boss plunges into the abyss -> Level 5 Complete!
    """

    def __init__(self, level: LevelData, player: Player, backvit: Optional[BackvitNPC] = None) -> None:
        self.level = level
        self.player = player
        self.backvit = backvit
        self.stage = "guards"  # guards | creep_delivery | gate_locked | boss | backvit_shop_outro | finished
        self.enemies: List = []
        self.exit_pipe_active = False

        self.creep = CreepActor(900.0, -40.0)
        self.has_gate_key = False
        self.gate_awakened = False
        self.karkinos: Optional[KarkinosBoss] = None
        self.unlocked_kira_pet = False

    def start_level(self) -> WaveEvent:
        self.stage = "guards"
        self.enemies = [
            MorgartRobot(950.0, self.level.ground_y - 42.0, initial_weak_zone="head"),
            MorgartRobot(1120.0, self.level.ground_y - 42.0, initial_weak_zone="back"),
        ]
        return WaveEvent(
            bark_text=QUARTER_INTRO_BARK,
            banner_text="THE LIVING QUARTER",
        )

    def on_enemy_killed(self, enemy) -> None:
        pass

    def on_dialogue_finished(self) -> WaveEvent:
        if self.stage == "backvit_shop_outro":
            self.stage = "finished"
            return WaveEvent(open_level_complete=True)
        return WaveEvent()

    def is_near_gate(self) -> bool:
        if self.gate_awakened or self.level.gate_box is None:
            return False
        return any(abs(pl.box.centerx - self.level.gate_box.left) <= 52.0 for pl in _director_players(self))

    def update(self, dt: float = 0.0, hold_interact: bool = False, interact_pressed: bool = False) -> WaveEvent:
        # Stage 1: 2 Morgart Robots guarding the Gate!
        if self.stage == "guards":
            if not any(e.alive for e in self.enemies):
                self.stage = "creep_delivery"
                self.enemies = []
                self.creep.launch_delivery(self.player.box.centerx, self.player.box.centery)
                self.player.pending_sfx.append("creep_chirp")

                if self.player.hero_id == "vic":
                    msg = self.player.level_up_to_3(play_celebration=True)
                    return WaveEvent(
                        banner_text="ВИК ДОСТИГ 3 УРОВНЯ!",
                        level_up_text=msg,
                        bark_text="",
                    )
                return WaveEvent(
                    banner_text="ОХРАНА ПОВЕРЖЕНА!",
                    bark_text="",
                )
            return WaveEvent()

        # Keep Creep animated both during delivery and while flying away!
        if self.creep.state in ("entering", "deliver", "leaving"):
            kira_pl = next((pl for pl in _director_players(self) if pl.hero_id == "kira"), None)
            creep_tgt = kira_pl if kira_pl is not None else self.player
            delivered = self.creep.update(dt, creep_tgt.box, is_kira=(kira_pl is not None))
            if delivered:
                self.has_gate_key = True
                self.player.pending_sfx.append("pickup")
                self.player.pending_sfx.append("creep_chirp")
                if kira_pl is not None:
                    kira_pl.has_creep_pet = True
                    self.unlocked_kira_pet = True
                    self.stage = "gate_locked"
                    return WaveEvent(
                        banner_text="ПОЛУЧЕН КЛЮЧ И ПИТОМЕЦ КРИП!",
                        bark_text=QUARTER_CREEP_KIRA_BARK,
                    )
                self.stage = "gate_locked"
                return WaveEvent(
                    banner_text="ПОЛУЧЕН ЗОЛОТОЙ КЛЮЧ!",
                    bark_text=QUARTER_CREEP_OTHER_BARK,
                )

        # Stage 3: Unlock the Gate with [E] -> Gate awakens into Boss KARKINOS!
        if self.stage == "gate_locked":
            if interact_pressed and self.has_gate_key and self.is_near_gate():
                self.gate_awakened = True
                self.stage = "boss"
                gx = self.level.gate_box.x if self.level.gate_box is not None else 1236.0
                self.karkinos = KarkinosBoss(gx + 10.0, ground_y=float(self.level.ground_y))
                self.enemies = [self.karkinos]
                return WaveEvent(
                    banner_text="БОСС: KARKINOS!",
                    bark_text=QUARTER_KARKINOS_BARK,
                )
            return WaveEvent()

        # Stage 4: Boss KARKINOS (250 HP) -> plunges into abyss -> Backvit announces The Shop -> Victory!
        if self.stage == "boss" and self.karkinos is not None:
            if self.karkinos.fallen_into_abyss:
                self.stage = "backvit_shop_outro"
                if self.backvit is not None:
                    self.backvit.x = max(720.0, min(1160.0, self.player.x - 42.0))
                    self.backvit.y = self.level.ground_y - self.backvit.h
                    self.backvit.visible = True
                    self.backvit.appear_timer = 0.55
                return WaveEvent(
                    dialogue_lines=list(QUARTER_BACKVIT_SHOP_DIALOGUE),
                    dialogue_speaker="backvit",
                    banner_text="ОТКРЫТ МАГАЗИН!",
                    play_victory_sfx=True,
                )
            return WaveEvent()

        return WaveEvent()

    def spawn_sparring_dummy(self) -> bool:
        return False

    @property
    def objective_text(self) -> str:
        if self.stage == "guards":
            left = sum(1 for e in self.enemies if e.alive)
            return f"Стража ворот ({left}/2)"
        if self.stage == "creep_delivery":
            return "Крип"
        if self.stage == "gate_locked":
            return "Ворота [E]"
        if self.stage == "boss" and self.karkinos is not None:
            return "Karkinos" if self.karkinos.alive else "Победа!"
        if self.stage == "backvit_shop_outro":
            return "Баквит"
        return "Ворота открыты"


class ShopDirector:
    """Drives Level 6 (The shop):
    - Supports both combat mode (`with_monsters=True`) and peaceful shop visits (`with_monsters=False`).
    - Combat mode:
      1. Player spawns on FAR RIGHT; Backvit is shocked that Zombie-Vegetables overran his shop on the FAR LEFT!
      2. Wave 1: 4 micro-waves every 5.0s -> [1, 2, 3, 4] (= 10 fast jumping 25 HP veggies!).
      3. Clearing all 10 veggies upgrades ART to Lv.3 (+20 HP, +5 melee, Sword Blaster 10 fireballs x 10 HP!)
         or heals other heroes +20 HP, and opens the walk-in Shop on the left (no Wave 2)!
    """

    WAVE1_MICRO: tuple[int, ...] = (1, 2, 3, 4, 5)   # 15 Zombie-Vegetables across 5 waves!
    MICRO_INTERVAL: float = 5.0

    def __init__(self, level: LevelData, player: Player, backvit: Optional[BackvitNPC] = None, with_monsters: bool = True) -> None:
        self.level = level
        self.player = player
        self.backvit = backvit
        self.with_monsters = with_monsters
        self.stage = "shopping" if not with_monsters else "intro"
        self.enemies: List = []
        self.exit_pipe_active = False

        self.micro_idx = 0
        self.micro_timer = 0.0
        self.spawn_counter = 0

    def _place_backvit_at_counter(self) -> None:
        if self.backvit is not None and self.level.shop_x is not None:
            self.backvit.x = float(self.level.shop_x + 44)
            self.backvit.y = float(self.level.ground_y - self.backvit.h - 2)
            self.backvit.visible = True
            self.backvit.facing = 1

    def start_level(self) -> WaveEvent:
        self.player.facing = -1
        if not self.with_monsters:
            self.stage = "shopping"
            self.enemies = []
            self._place_backvit_at_counter()
            return WaveEvent(banner_text="THE SHOP • МИРНЫЙ ВИЗИТ")

        self.stage = "intro"
        self.enemies = []
        if self.backvit is not None:
            self.backvit.x = self.level.backvit_x
            self.backvit.y = self.level.ground_y - self.backvit.h
            self.backvit.facing = -1
            self.backvit.visible = True
            self.backvit.appear_timer = 0.5
        return WaveEvent(
            dialogue_lines=list(SHOP_SHOCK_DIALOGUE),
            dialogue_speaker="backvit",
            banner_text="THE SHOP",
        )

    def _spawn_veggies(self, count: int) -> None:
        """Spawns fast Zombie-Vegetables pouring out of the left Shop doorway & alpine street."""
        base_x = float((self.level.shop_interior_x or 438) + 18)
        for i in range(count):
            self.spawn_counter += 1
            sx = base_x + (i % 4) * 34.0 + (i // 4) * 18.0
            sx = max(base_x, min(self.level.width - 140.0, sx))
            # If player pushed far left, also ambush from slightly right so combat stays dynamic
            if abs(sx - self.player.x) < 65.0:
                sx = min(self.level.width - 90.0, self.player.x + 170.0 + i * 24.0)
            wz = "head" if (self.spawn_counter % 2 == 0) else "back"
            self.enemies.append(ZombieVeggie(sx, self.level.ground_y - 24.0, initial_weak_zone=wz, seed=self.spawn_counter))

    def on_enemy_killed(self, enemy) -> None:
        pass

    def on_dialogue_finished(self) -> WaveEvent:
        if self.stage == "intro":
            self.stage = "wave1"
            self.micro_idx = 1
            self.micro_timer = self.MICRO_INTERVAL
            self._spawn_veggies(self.WAVE1_MICRO[0])
            if self.backvit is not None:
                self.backvit.visible = False
            return WaveEvent(banner_text="ВОЛНА 1: ЗОМБИ-ОВОЩИ!")
        if self.stage == "cleared_dialogue":
            self.stage = "shopping"
            return WaveEvent(open_level_complete=True)
        return WaveEvent()

    def nearest_shop_stand(self):
        """Returns the closest in-world ShopDisplayStand within interaction reach of P1 or P2 while shopping."""
        if self.stage != "shopping" or not self.level.shop_stands:
            return None
        best = None
        best_dist = 24.0
        for pl in _director_players(self):
            pcx = pl.box.centerx
            for st in self.level.shop_stands:
                d = abs(pcx - st.centerx)
                if d <= best_dist:
                    best = st
                    best_dist = d
        return best

    def is_near_counter(self) -> bool:
        if self.stage != "shopping" or self.level.shop_counter_box is None:
            return False
        cb = self.level.shop_counter_box
        return any(abs(pl.box.centerx - cb.centerx) <= 36.0 for pl in _director_players(self))

    def update(self, dt: float = 0.0, hold_interact: bool = False, interact_pressed: bool = False) -> WaveEvent:
        if self.stage == "wave1":
            if self.micro_idx < len(self.WAVE1_MICRO):
                self.micro_timer -= dt
                if self.micro_timer <= 0.0:
                    self._spawn_veggies(self.WAVE1_MICRO[self.micro_idx])
                    self.micro_idx += 1
                    self.micro_timer = self.MICRO_INTERVAL
            elif not any(e.alive for e in self.enemies):
                # All 10 Zombie-Vegetables defeated -> Art reaches Lv.3 (no +20 HP heal for others) & Shop opens!
                self.stage = "cleared_dialogue"
                self.enemies = []
                self._place_backvit_at_counter()
                if self.player.hero_id == "art":
                    msg = self.player.level_up_to_3(play_celebration=True)
                    return WaveEvent(
                        dialogue_lines=list(SHOP_CLEARED_DIALOGUE),
                        dialogue_speaker="backvit",
                        banner_text="МАГАЗИН СПАСЁН! АРТ — УР. 3!",
                        level_up_text=msg,
                        play_victory_sfx=True,
                        mark_level_completed=True,
                    )
                return WaveEvent(
                    dialogue_lines=list(SHOP_CLEARED_DIALOGUE),
                    dialogue_speaker="backvit",
                    banner_text="МАГАЗИН СПАСЁН!",
                    play_victory_sfx=True,
                    mark_level_completed=True,
                )
            return WaveEvent()

        return WaveEvent()

    def spawn_sparring_dummy(self) -> bool:
        return False

    @property
    def objective_text(self) -> str:
        if self.stage == "wave1":
            alive = sum(1 for e in self.enemies if e.alive)
            pending = sum(self.WAVE1_MICRO[self.micro_idx:])
            return f"Зомби-овощи ({alive + pending}/10)"
        if self.stage == "shopping":
            return "Магазин [E] • Мост справа"
        return "Баквит"


class BridgeDirector:
    """Drives Level 7 (The bridge) — same alpine street & walk-in Shop, now with the Forest Bridge
    and 100-coin Toll Gate on the right guarded by Boss PiggyBankBoss (250 HP)!
    - Approach toll gate -> PiggyBankBoss appears!
    - Defeat PiggyBankBoss -> +100 coins, drops Hidden Mini-Camera, Phil reaches Lv.3 (2 Energyballs x2 vs robots)!
    - Pay 100 coins [E] at the Toll Gate -> Gate opens -> cross bridge to the forest -> Level 7 Complete!
    """

    TOLL_COST: int = 100

    def __init__(self, level: LevelData, player: Player, backvit: Optional[BackvitNPC] = None) -> None:
        self.level = level
        self.player = player
        self.backvit = backvit
        self.stage = "approach"  # approach | boss | pay_gate | cross_bridge | finished
        self.enemies: List = []
        self.exit_pipe_active = False

        self.piggy: Optional[PiggyBankBoss] = None
        self.gate_open = False
        self.camera_dropped = False
        self.camera_vx = 0.0
        self.camera_vy = 0.0

    def _place_backvit_at_counter(self) -> None:
        if self.backvit is not None and self.level.shop_x is not None:
            self.backvit.x = float(self.level.shop_x + 44)
            self.backvit.y = float(self.level.ground_y - self.backvit.h - 2)
            self.backvit.visible = True
            self.backvit.facing = 1

    def start_level(self) -> WaveEvent:
        self.stage = "approach"
        self.enemies = []
        self._place_backvit_at_counter()
        self.player.facing = 1
        return WaveEvent(
            banner_text="THE BRIDGE",
            bark_text=BRIDGE_GATE_BARK,
        )

    def on_enemy_killed(self, enemy) -> None:
        pass

    def on_dialogue_finished(self) -> WaveEvent:
        return WaveEvent()

    def nearest_shop_stand(self):
        """Players (P1 or P2) can browse/buy from Backvit's Shop displays on the left before/after the bridge boss!"""
        if self.stage == "boss" or not self.level.shop_stands:
            return None
        best = None
        best_dist = 24.0
        for pl in _director_players(self):
            pcx = pl.box.centerx
            for st in self.level.shop_stands:
                d = abs(pcx - st.centerx)
                if d <= best_dist:
                    best = st
                    best_dist = d
        return best

    def is_near_counter(self) -> bool:
        if self.stage == "boss" or self.level.shop_counter_box is None:
            return False
        cb = self.level.shop_counter_box
        return any(abs(pl.box.centerx - cb.centerx) <= 36.0 for pl in _director_players(self))

    def is_near_toll_gate(self) -> bool:
        if self.gate_open or self.level.bridge_gate_box is None:
            return False
        return any(abs(pl.box.centerx - self.level.bridge_gate_box.left) <= 56.0 for pl in _director_players(self))

    def try_pay_toll(self, progression) -> tuple[bool, int]:
        """Attempts to pay 100 coins at the bridge toll gate. Returns (opened, coins_missing)."""
        if self.gate_open or self.stage != "pay_gate":
            return (False, 0)
        if progression.coins < self.TOLL_COST:
            return (False, self.TOLL_COST - progression.coins)
        progression.set_coins(progression.coins - self.TOLL_COST)
        self.gate_open = True
        self.stage = "cross_bridge"
        self.player.pending_sfx.append("bridge_gate")
        return (True, 0)

    def update(self, dt: float = 0.0, hold_interact: bool = False, interact_pressed: bool = False) -> WaveEvent:
        # Physics for the Hidden Mini-Camera bouncing out of the defeated Piggy Bank onto the road!
        if self.camera_dropped:
            cam = self.level.hidden_camera
            floor_y = float(self.level.ground_y - 8)
            if cam.y < floor_y or self.camera_vy < 0.0:
                cam.x += self.camera_vx * dt
                cam.y += self.camera_vy * dt
                self.camera_vy += 580.0 * dt
                if cam.y >= floor_y:
                    cam.y = floor_y
                    if abs(self.camera_vy) > 75.0:
                        self.camera_vy = -self.camera_vy * 0.42
                        self.camera_vx *= 0.55
                    else:
                        self.camera_vy = 0.0
                        self.camera_vx = 0.0

        # Stage 1: Walk right toward the closed 100-coin Bridge Toll Gate -> Piggy Bank Boss ambushes!
        if self.stage == "approach":
            gate_x = self.level.bridge_gate_box.left if self.level.bridge_gate_box is not None else 1524.0
            if any(pl.box.centerx >= gate_x - 245.0 for pl in _director_players(self)) or (interact_pressed and self.is_near_toll_gate()):
                self.stage = "boss"
                spawn_x = min(gate_x - 135.0, max(1060.0, self.player.x + 110.0))
                self.piggy = PiggyBankBoss(spawn_x, ground_y=float(self.level.ground_y))
                self.enemies = [self.piggy]
                self.player.pending_sfx.append("karkinos_roar")
                return WaveEvent(
                    banner_text="БОСС: КОПИЛКА-МОНСТР!",
                    bark_text=BRIDGE_PIGGY_BARK,
                )
            return WaveEvent()

        # Stage 2: Boss PiggyBankBoss (250 HP) -> +100 coins, drops Hidden Mini-Camera, Phil Lv.3!
        if self.stage == "boss" and self.piggy is not None:
            if not self.piggy.alive:
                self.stage = "pay_gate"
                self.enemies = []
                # Drop the Hidden Mini-Camera physically out of the Piggy Bank!
                self.camera_dropped = True
                self.level.hidden_camera.x = self.piggy.box.centerx
                self.level.hidden_camera.y = self.piggy.box.centery
                self.camera_vx = -48.0 if self.player.x < self.piggy.box.centerx else 48.0
                self.camera_vy = -195.0

                if self.player.hero_id == "phil":
                    msg = self.player.level_up_to_3(play_celebration=True)
                    return WaveEvent(
                        banner_text="КОПИЛКА ПОВЕРЖЕНА! ФИЛЛ — УР. 3! (+101 МОН.)",
                        level_up_text=msg,
                        bark_text=BRIDGE_WIN_BARK,
                        bonus_coins=101,
                        play_victory_sfx=True,
                    )
                return WaveEvent(
                    banner_text="КОПИЛКА ПОВЕРЖЕНА! ВЫПАЛА 101 МОНЕТА!",
                    bark_text=BRIDGE_WIN_BARK,
                    bonus_coins=101,
                    play_victory_sfx=True,
                )
            return WaveEvent()

        # Stage 4: Cross the open bridge into the forest -> Level 7 Complete!
        if self.stage == "cross_bridge":
            exit_x = self.level.forest_exit_x or 1760.0
            if any(pl.box.centerx >= exit_x for pl in _director_players(self)):
                self.stage = "finished"
                return WaveEvent(open_level_complete=True)
            return WaveEvent()

        return WaveEvent()

    def spawn_sparring_dummy(self) -> bool:
        return False

    @property
    def objective_text(self) -> str:
        if self.stage == "approach":
            return "Мост справа (100 мон.)"
        if self.stage == "boss":
            return "Копилка-монстр"
        if self.stage == "pay_gate":
            return "Ворота [E] (100 мон.)"
        if self.stage == "cross_bridge":
            return "Иди по мосту в лес ->"
        return "Лес открыт!"


class ForestGladeDirector:
    """Drives Level 8 (Forest glade) — 2-tier Avatar-style bioluminescent forest:
    1. Agile masked Vell (100 HP) prowls ONLY Tier 2 (tree crowns), shooting 10 HP arrows (unblockable downward!).
       At 0 HP she sends '...' to chat and sprints swiftly off to the right!
    2. Further right, a 50 HP Carnivorous Trap Tree grabs & roots the hero on EITHER tier (10 HP/sec) until slain!
    3. On the wide lower glade at right, 2 Morgart Robots hold Vell captive in handcuffs!
    4. Defeating both Robots frees Vell -> she removes her mask, reveals her face, and sends a Morse-code
       apology & thank-you message -> Level 8 Complete!
    """

    def __init__(self, level: LevelData, player: Player, backvit: Optional[BackvitNPC] = None) -> None:
        self.level = level
        self.player = player
        self.backvit = backvit
        # Stages: explore | vell_fight | vell_ellipsis | vell_flee | tree_trap | rescue_robots | vell_morse | finished
        self.stage = "explore"
        self.enemies: List = []
        self.exit_pipe_active = False

        self.vell: Optional[VellEnemy] = None
        self.tree: Optional[CarnivorousTreeEnemy] = None
        self.tree_spot: tuple[float, float] = (1360.0, float(level.ground_y))
        self.decoy_flora_spots: List[tuple[float, float]] = list(level.forest_flora_spots)
        self.robots: List[MorgartRobot] = []
        self.vell_captive_state = "hidden"  # hidden | captured | unmasked
        self._tree_bark_shown = False
        self._rescue_bark_shown = False

    def start_level(self) -> WaveEvent:
        self.stage = "explore"
        # Vell waits deeper in the forest crowns (x=800) so the player can look around & practice vines first!
        self.vell = VellEnemy(800.0, crown_y=114.0, patrol_min_x=480.0, patrol_max_x=1180.0, engaged=False)
        # Randomly choose WHICH Pandora bush becomes the Carnivorous Trap Tree on every run!
        candidates = list(self.level.tree_candidate_spots) or [(1360.0, float(self.level.ground_y))]
        chosen = random.choice(candidates)
        self.tree_spot = chosen
        self.decoy_flora_spots = list(self.level.forest_flora_spots) + [pt for pt in candidates if pt != chosen]
        self.tree = CarnivorousTreeEnemy(chosen[0] - 20.0, ground_y=chosen[1], top_y=114.0)
        self.robots = []
        self.enemies = [self.vell, self.tree]
        self.vell_captive_state = "hidden"
        return WaveEvent(
            banner_text="FOREST GLADE",
            bark_text=FOREST_INTRO_BARK,
        )

    def on_enemy_killed(self, enemy) -> None:
        pass

    def on_dialogue_finished(self) -> WaveEvent:
        if self.stage == "vell_ellipsis":
            self.stage = "vell_flee"
            if self.vell is not None:
                self.vell.start_fleeing()
            return WaveEvent()
        if self.stage == "vell_morse":
            # No Backvit at the end of Level 8 — hero simply walks deeper into the forest to reach The ravine!
            self.stage = "walk_exit"
            return WaveEvent(bark_text="")
        return WaveEvent()

    def update(self, dt: float = 0.0, hold_interact: bool = False, interact_pressed: bool = False) -> WaveEvent:
        # Stage 0: Calm exploration of the mystical forest & vine climbing before Vell's ambush!
        if self.stage == "explore" and self.vell is not None:
            if self.vell.ellipsis_triggered:
                self.stage = "vell_ellipsis"
                return WaveEvent(
                    dialogue_lines=list(VELL_ELLIPSIS_DIALOGUE),
                    dialogue_speaker="vell_masked",
                )
            if any(pl.x >= 470.0 for pl in _director_players(self)) or self.vell.engaged:
                self.stage = "vell_fight"
                self.vell.engaged = True
                self.vell.shoot_cd = 0.9
                return WaveEvent(
                    banner_text="ЗАСАДА НА КРОНАХ: ВЕЛЛ!",
                    bark_text="",
                )
            return WaveEvent()

        # Stage 1: Fight Vell on Tier 2 until 0 HP -> she pauses & says '...'!
        if self.stage == "vell_fight" and self.vell is not None:
            if self.vell.ellipsis_triggered:
                self.stage = "vell_ellipsis"
                return WaveEvent(
                    dialogue_lines=list(VELL_ELLIPSIS_DIALOGUE),
                    dialogue_speaker="vell_masked",
                )
            return WaveEvent()

        # Stage 2: Vell flees rapidly right across the treetops -> player advances to Carnivorous Tree!
        if self.stage == "vell_flee":
            if self.vell is None or self.vell.fled_done or any(pl.x >= 1180.0 for pl in _director_players(self)):
                self.stage = "tree_trap"
                self.enemies = [self.tree] if (self.tree is not None and self.tree.alive) else []
            return WaveEvent()

        # Stage 3: Carnivorous Trap Tree (50 HP) grabs hero on EITHER floor (10 HP/sec) until defeated!
        if self.stage == "tree_trap":
            if self.tree is not None and self.tree.is_grabbing and not self._tree_bark_shown:
                self._tree_bark_shown = True
                return WaveEvent(bark_text=FOREST_TREE_BARK)
            if self.tree is None or not self.tree.alive:
                # Tree slain! Advance to the lower rescue glade where 3 Morgart Robots hold Vell captive!
                self.stage = "rescue_robots"
                self.vell_captive_state = "captured"
                self.robots = [
                    MorgartRobot(1990.0, float(self.level.ground_y) - 42.0, initial_weak_zone="head"),
                    MorgartRobot(2115.0, float(self.level.ground_y) - 42.0, initial_weak_zone="back"),
                    MorgartRobot(2240.0, float(self.level.ground_y) - 42.0, initial_weak_zone="head"),
                ]
                self.enemies = list(self.robots)
                return WaveEvent(
                    banner_text="ДЕРЕВО ПОВЕРЖЕНО! ВПЕРЁД НА ПОЛЯНУ!",
                )
            return WaveEvent()

        # Stage 4: Lower Glade Rescue — defeat 2 Morgart Robots holding Vell captive!
        if self.stage == "rescue_robots":
            if not self._rescue_bark_shown and any(pl.x >= 1780.0 for pl in _director_players(self)):
                self._rescue_bark_shown = True
                return WaveEvent(bark_text=FOREST_RESCUE_BARK)
            if not any(r.alive for r in self.robots):
                # Vell is freed -> removes her mask, shows her face, sends Morse thank-you & apology!
                self.stage = "vell_morse"
                self.enemies = []
                self.vell_captive_state = "unmasked"
                self.player.pending_sfx.append("morse_beep")
                return WaveEvent(
                    dialogue_lines=list(VELL_MORSE_DIALOGUE),
                    dialogue_speaker="vell_unmasked",
                    banner_text="ВЕЛЛ ОСВОБОЖДЕНА!",
                    play_victory_sfx=True,
                )
            return WaveEvent()

        # Stage 5: Walk deeper right into the mythical forest -> Level 8 complete (no Backvit!)
        if self.stage == "walk_exit":
            if any(pl.x >= 2410.0 for pl in _director_players(self)):
                self.stage = "finished"
                return WaveEvent(open_level_complete=True)
            return WaveEvent()

        return WaveEvent()

    def spawn_sparring_dummy(self) -> bool:
        return False

    @property
    def objective_text(self) -> str:
        if self.stage == "explore":
            return "Исследуй лес (лианы [W/S])"
        if self.stage in ("vell_fight", "vell_ellipsis", "vell_flee"):
            return "Велл (2 этаж, кроны)"
        if self.stage == "tree_trap":
            if self.tree is not None and not self.tree.revealed:
                return "Догони Велл ->"
            return "Дерево-ловушка (100 HP)"
        if self.stage == "rescue_robots":
            left = sum(1 for r in self.robots if r.alive)
            return f"Освободи Велл ({left}/3)"
        if self.stage == "vell_morse":
            return "Велл (Азбука Морзе)"
        if self.stage == "walk_exit":
            return "Иди дальше в лес ->"
        return "Лес пройден!"


class RavineDirector:
    """Drives Level 9 (The ravine):
    1. Player spawns on the large left stone slab -> immediately attacked by 25 Cyber-Bees (1 HP, 2 dmg melee, 1 dmg -1% slow stingers).
    2. After defeating the swarm, player crosses 24 narrow chaotically moving & crisscrossing ravine pillars:
       - Green: Safe pillar & respawn checkpoint!
       - Blue:  Collapses 1.0s after stepping on it!
       - Red:   Unleashes 25 MORE Cyber-Bees!
       (NO text hints explaining colors — player discovers them organically!)
    3. Reaching the far right slab & clearing any chasing bees completes Level 9;
       if playing as Kira, upgrades Kira to Level 3 (+20 HP, +5 melee, +5 bolts per crossbow)!
    """

    def __init__(self, level: LevelData, player: Player, backvit: Optional[BackvitNPC] = None) -> None:
        self.level = level
        self.player = player
        self.backvit = backvit
        # Stages: swarm_1 | pillars | finished
        self.stage = "swarm_1"
        self.enemies: List = []
        self.exit_pipe_active = False

        self.pillars: List[RavinePillar] = list(level.ravine_pillars)
        self.checkpoint_pillar: Optional[RavinePillar] = None
        self.red_swarms_triggered = 0
        self.standing_pillar: Optional[RavinePillar] = None
        self.just_upgraded_kira_lv3 = False
        self.celebrate_timer = 0.0
        self.collapsed_pillars: List[RavinePillar] = []
        self.reformed_pillars: List[RavinePillar] = []

    def spawn_bee_swarm(self, center_x: float, count: int = 10) -> None:
        base_idx = len(self.enemies)
        for i in range(count):
            # Spread bees out cleanly across a wide arc so they don't clump together!
            frac = (i + 0.5) / max(1, count)
            bx = max(44.0, min(self.level.width - 44.0, center_x - 110.0 + frac * 290.0 + random.uniform(-16.0, 16.0)))
            by = 38.0 + ((i * 37) % 124)
            self.enemies.append(CyberBeeEnemy(bx, by, swarm_idx=base_idx + i))

    def start_level(self) -> WaveEvent:
        self.stage = "swarm_1"
        self.enemies = []
        self.spawn_bee_swarm(center_x=290.0, count=10)
        return WaveEvent(
            banner_text="THE RAVINE",
            bark_text=RAVINE_INTRO_BARK,
        )

    def on_enemy_killed(self, enemy) -> None:
        pass

    def on_dialogue_finished(self) -> WaveEvent:
        return WaveEvent()

    def active_pillar_boxes(self) -> List[Box]:
        return [p.top_box for p in self.pillars if p.solid_active]

    def on_pillar_stepped(self, pillar: RavinePillar) -> Optional[str]:
        """Handles mysterious color-mark effect with ZERO spoiler text!
        - Green: safe solid pillar (no collapse, no swarm; falling into abyss still loses the level!)
        - Blue:  collapses 1.0s after stepping on it!
        - Red:   unleashes 10 more Cyber-Bees!
        """
        ev = pillar.on_player_step()
        if ev == "green_save":
            self.player.pending_sfx.append("checkpoint")
        elif ev == "blue_start":
            self.player.pending_sfx.append("pillar_crumble")
        elif ev == "red_swarm":
            self.red_swarms_triggered += 1
            self.spawn_bee_swarm(center_x=pillar.x + pillar.w * 0.5, count=10)
            self.player.pending_sfx.append("pillar_alarm")
        return ev

    def respawn_at_checkpoint(self) -> bool:
        """v0.9.1: No checkpoints on green pillars — falling into the ravine always defeats the player!"""
        return False

    def update(self, dt: float = 0.0, hold_interact: bool = False, interact_pressed: bool = False) -> WaveEvent:
        # Advance all 24 chaotically moving ravine pillars & record collapse/reform VFX events!
        self.collapsed_pillars.clear()
        self.reformed_pillars.clear()
        for p in self.pillars:
            prev_state = p.state
            pev = p.update(dt)
            if pev == "collapsed":
                self.collapsed_pillars.append(p)
                self.player.pending_sfx.append("pillar_crumble")
            elif prev_state == "fallen" and p.state == "active":
                self.reformed_pillars.append(p)

        # Prune dead Cyber-Bees once their brief crash-tumble finishes (never hang in mid-air!)
        self.enemies = [e for e in self.enemies if e.alive or getattr(e, "death_timer", 0.0) > 0.0]

        alive_bees = sum(1 for e in self.enemies if e.alive)

        # Stage 1: Defeat the initial swarm of 25 Cyber-Bees on the starting slab!
        if self.stage == "swarm_1":
            if alive_bees == 0:
                self.stage = "pillars"
                self.enemies = []
                return WaveEvent(
                    banner_text="РОЙ ПОВЕРЖЕН! ПЕРЕБЕРИСЬ ЧЕРЕЗ УЩЕЛЬЕ!",
                    bark_text=RAVINE_PILLARS_BARK,
                )
            return WaveEvent()

        # Stage 2: Cross the 24 moving colored pillars to the far right slab (x >= 2245)!
        if self.stage == "pillars":
            if any(pl.x >= 2245.0 for pl in _director_players(self)) and alive_bees == 0:
                if self.player.hero_id == "kira":
                    msg = self.player.level_up_to_3(play_celebration=True)
                    self.just_upgraded_kira_lv3 = True
                    self.stage = "celebrate"
                    self.celebrate_timer = 2.3
                    return WaveEvent(
                        banner_text="КИРА ДОСТИГЛА 3 УРОВНЯ!",
                        level_up_text=msg,
                        play_victory_sfx=True,
                        mark_level_completed=True,
                    )
                self.stage = "finished"
                return WaveEvent(
                    banner_text="УЩЕЛЬЕ ПРОЙДЕНО!",
                    play_victory_sfx=True,
                    open_level_complete=True,
                )
            return WaveEvent()

        if self.stage == "celebrate":
            self.celebrate_timer -= dt
            if self.celebrate_timer <= 0.0:
                self.stage = "finished"
                return WaveEvent(open_level_complete=True)
            return WaveEvent()

        return WaveEvent()

    def spawn_sparring_dummy(self) -> bool:
        return False

    @property
    def objective_text(self) -> str:
        alive_bees = sum(1 for e in self.enemies if e.alive)
        if self.stage == "swarm_1":
            return f"Рой пчёл ({alive_bees}/10)"
        if self.stage == "pillars":
            if alive_bees > 0:
                return f"Ущелье • Пчёлы ({alive_bees})"
            return "Переберись через ущелье ->"
        return "Ущелье пройдено!"


class UnknownLocationDirector:
    """Drives Level 10 (Unknown location):
    1. forest_walk: Same Pandora forest walk with zero Backvit — walking past x=290 (with a hard
       right wall at x=448 so it is IMPOSSIBLE to miss or jump over!) triggers an unmissable glitch fall!
    2. glitch_fall: Floor textures tear apart and hero drops straight through the map into a surreal cosmic void!
    3. void_land -> steal_dash -> chupa_intro: Hero lands on a medium wild cosmic platform; Chupacabra pops out!
       - If playing as Art: Chupacabra dashes in and STEALS Art's sword, then flees rightward!
       - Otherwise: Chupacabra taunts and flees rightward!
    4. chase: Hero chases Chupacabra across 22 narrow chaotically moving cosmic platforms (ALL collapse 0.85s
       after stepping on them, zero bees!).
    5. chupa_apology -> chupa_flee -> finished: Cornering Chupacabra on the far-right cosmic platform returns
       Art's sword (if Art), Chupacabra apologizes and runs off into the void, completing Level 10!
    """

    def __init__(self, level: LevelData, player: Player, backvit: Optional[BackvitNPC] = None, peaceful: bool = False) -> None:
        self.level = level
        self.player = player
        self.backvit = backvit
        self.peaceful = peaceful
        # Stages: forest_walk | glitch_fall | void_land | steal_dash | chupa_intro | chase | chupa_apology | chupa_flee | finished
        self.stage = "forest_walk"
        self.enemies: List = []
        self.exit_pipe_active = False

        self.in_void = False
        self.fall_timer = 0.0
        self.glitch_intensity = 0.0
        self.music_switch_requested = False

        # Temporary forest floor (with hard wall at x=448 so glitch zone x>=290 is 100% unmissable!)
        self.forest_solids: List[Box] = [
            Box(0, 212, 460, 32),
            Box(0, 0, 14, level.height),
            Box(448, 0, 14, level.height),
        ]
        self.fall_walls: List[Box] = [
            Box(0, 0, 14, level.height),
            Box(448, 0, 14, level.height),
        ]

        self.void_platforms: List[VoidPlatform] = list(level.void_platforms)
        self.standing_platform: Optional[VoidPlatform] = None
        self.collapsed_platforms: List[VoidPlatform] = []
        self.reformed_platforms: List[VoidPlatform] = []

        self.chupa = ChupacabraActor(x=278.0, y=float(level.ground_y - 34.0))
        self.sword_stolen_event = False
        self.sword_returned_event = False
        self.ascend_timer = 0.0

    def start_level(self) -> WaveEvent:
        self.stage = "forest_walk"
        self.in_void = False
        self.player.x = 64.0
        self.player.y = 212.0 - self.player.h
        self.player.facing = 1
        return WaveEvent(
            banner_text="UNKNOWN LOCATION",
            bark_text=VOID_FOREST_BARK,
        )

    def on_enemy_killed(self, enemy) -> None:
        pass

    def on_dialogue_finished(self) -> WaveEvent:
        if self.stage == "chupa_intro":
            self.stage = "chase"
            self.chupa.state = "chase"
            return WaveEvent(banner_text="ДОГОНИ ЧУПАКАБРА!")
        if self.stage == "chupa_apology":
            self.stage = "chupa_flee"
            self.chupa.state = "flee_away"
            self.player.pending_sfx.append("chupa_squeak")
            return WaveEvent()
        return WaveEvent()

    def active_platform_boxes(self) -> List[Box]:
        if not self.in_void:
            return []
        return [p.top_box for p in self.void_platforms if p.solid_active]

    def on_platform_stepped(self, plat: VoidPlatform) -> Optional[str]:
        ev = plat.on_player_step(peaceful=self.peaceful)
        if ev == "collapse_start":
            self.player.pending_sfx.append("pillar_crumble")
        return ev

    def update(self, dt: float = 0.0, hold_interact: bool = False, interact_pressed: bool = False) -> WaveEvent:
        self.collapsed_platforms.clear()
        self.reformed_platforms.clear()

        # Advance moving cosmic platforms once in the Cosmic Void!
        if self.in_void:
            for p in self.void_platforms:
                prev_state = p.state
                pev = p.update(dt)
                if pev == "collapsed":
                    self.collapsed_platforms.append(p)
                    self.player.pending_sfx.append("pillar_crumble")
                elif prev_state == "fallen" and p.state == "active":
                    self.reformed_platforms.append(p)

        # Phase 1: Walk rightward through the familiar Pandora forest -> UNMISSABLE texture glitch drop!
        if self.stage == "forest_walk":
            if any(pl.x >= 290.0 for pl in _director_players(self)):
                self.stage = "glitch_fall"
                self.fall_timer = 1.85
                self.glitch_intensity = 1.0
                for pl in _director_players(self):
                    pl.on_ground = False
                    pl.vy = max(pl.vy, 185.0)
                self.player.pending_sfx.append("glitch_fall")
                return WaveEvent(banner_text="ОШИБКА ТЕКСТУР!...")
            return WaveEvent()

        # Phase 2: Fall straight through the floor textures -> drop from the cosmic sky onto the void platform!
        if self.stage == "glitch_fall":
            self.fall_timer -= dt
            self.glitch_intensity = max(0.0, min(1.0, self.fall_timer / 1.85 + 0.15))
            if not self.in_void and self.fall_timer <= 0.90:
                self.in_void = True
                self.music_switch_requested = True
                self.player.x = 148.0
                self.player.y = -22.0
                self.player.vx = 0.0
                self.player.vy = 155.0
                self.player.on_ground = False
                _sync_p2_beside_p1(self, -24.0)
            if self.in_void and (self.player.on_ground or self.fall_timer <= -0.65):
                if not self.player.on_ground:
                    self.player.x = 148.0
                    self.player.y = float(self.level.ground_y) - self.player.h
                    self.player.vy = 0.0
                    self.player.on_ground = True
                _sync_p2_beside_p1(self, -24.0)
                self.glitch_intensity = 0.0
                self.stage = "void_land"
                self.chupa.x = 278.0
                self.chupa.base_y = float(self.level.ground_y - self.chupa.h)
                self.chupa.y = self.chupa.base_y
                self.chupa.state = "pop_in"
                self.chupa.state_timer = 0.45
                self.player.pending_sfx.append("chupa_squeak")
                return WaveEvent(banner_text="UNKNOWN LOCATION")
            return WaveEvent()

        # Phase 3: Chupacabra pops out on the cosmic landing platform!
        if self.stage == "void_land":
            cev = self.chupa.update(dt, self.player.box, self.void_platforms, finish_y=float(self.level.ground_y))
            if cev == "pop_done":
                if self.player.hero_id == "art" and not self.peaceful:
                    self.stage = "steal_dash"
                    self.chupa.state = "steal_dash"
                else:
                    self.stage = "chupa_intro"
                    return WaveEvent(
                        dialogue_lines=list(CHUPA_TAUNT_OTHER_DIALOGUE),
                        dialogue_speaker="chupa",
                        banner_text="КТО ЭТО ТАКОЙ?!",
                    )
            return WaveEvent()

        # Phase 3b (Art only!): Chupacabra darts in, steals Art's sword, and taunts!
        if self.stage == "steal_dash":
            cev = self.chupa.update(dt, self.player.box, self.void_platforms, finish_y=float(self.level.ground_y))
            if cev == "stole_sword":
                self.sword_stolen_event = True
                self.stage = "chupa_intro"
                return WaveEvent(
                    dialogue_lines=list(CHUPA_STEAL_ART_DIALOGUE),
                    dialogue_speaker="chupa",
                    banner_text="ЧУПАКАБР УКРАЛ МЕЧ!",
                )
            return WaveEvent()

        # Phase 4: Chase Chupacabra across the 22 collapsing moving cosmic platforms!
        if self.stage == "chase":
            lead_p = max(_director_players(self), key=lambda pl: pl.x)
            self.chupa.update(dt, lead_p.box, self.void_platforms, finish_y=float(self.level.ground_y))
            if lead_p.x >= 2140.0 and (
                abs(lead_p.box.centerx - self.chupa.box.centerx) <= 105.0 or lead_p.x >= 2245.0
            ):
                self.stage = "chupa_apology"
                self.chupa.x = max(self.chupa.x, min(2360.0, self.player.x + 38.0))
                self.chupa.y = float(self.level.ground_y - self.chupa.h)
                self.chupa.state = "apologize"
                self.chupa.has_stolen_sword = False
                if self.player.hero_id == "art":
                    self.sword_returned_event = True
                    return WaveEvent(
                        dialogue_lines=list(CHUPA_APOLOGY_ART_DIALOGUE),
                        dialogue_speaker="chupa",
                        banner_text="МЕЧ ВОЗВРАЩЁН!",
                        play_victory_sfx=True,
                    )
                return WaveEvent(
                    dialogue_lines=list(CHUPA_APOLOGY_OTHER_DIALOGUE),
                    dialogue_speaker="chupa",
                    banner_text="ЧУПАКАБР ПОЙМАН!",
                    play_victory_sfx=True,
                )
            return WaveEvent()

        # Phase 5: Chupacabra apologizes & flees -> hero slowly floats UPWARD out of the Cosmic Void!
        if self.stage == "chupa_flee":
            cev = self.chupa.update(dt, self.player.box, self.void_platforms, finish_y=float(self.level.ground_y))
            if cev == "fled_done" or self.chupa.state == "gone":
                self.stage = "ascend"
                self.ascend_timer = 2.55
                self.player.on_ground = False
                self.player.vx = 0.0
                self.player.vy = 0.0
                self.player.pending_sfx.append("portal_open")
                return WaveEvent(banner_text="ВОЗНЕСЕНИЕ...")
            return WaveEvent()

        # Phase 6 (v0.11.0): Hero gently levitates upward toward the sky -> Level 10 Complete!
        if self.stage == "ascend":
            self.ascend_timer -= dt
            for pl in _director_players(self):
                pl.on_ground = False
                pl.vx = 0.0
                pl.vy = 0.0
                pl.y -= 86.0 * dt
                pl.anim_state = "jump"
            if self.ascend_timer <= 0.0 or self.player.y < -36.0:
                self.stage = "finished"
                return WaveEvent(open_level_complete=True)
            return WaveEvent()

        return WaveEvent()

    def spawn_sparring_dummy(self) -> bool:
        return False

    @property
    def objective_text(self) -> str:
        if self.stage == "forest_walk":
            return "Иди дальше в лес ->"
        if self.stage == "glitch_fall":
            return "???"
        if self.stage in ("void_land", "steal_dash", "chupa_intro"):
            return "Чупакабр!"
        if self.stage == "chase":
            if self.player.hero_id == "art" and self.chupa.has_stolen_sword:
                return "Верни меч Арта! ->"
            return "Догони Чупакабра! ->"
        if self.stage == "ascend":
            return "Вверх..."
        return "Локация пройдена!"


class HiddenVillageDirector:
    """Drives Level 11 (The hidden village — Vic exclusive!):
    Zone A (Withered Grey Infected Forest) <-> Zone B (Luminous Avatar Treehouse Village over dangerous abyss!):
    1. intro: Backvit warns that Morgart drained all life from the forest -> hero must save it!
    2. meet_vell: Walk right -> Vell opens a dazzling bright cyan/turquoise door in the giant stone boulder!
    3. portal_enter: Enter portal [E] (or walk in) -> arrive in the Avatar Treehouse Village (bow-wielding
       adult villagers, stacked 2-story treehouses, hanging suspension bridges over the abyss!).
    4. village_explore -> king_greet: Meet the Village King (Vell's polite father; Vic learns Vell is Princess!).
    5. king_escort -> feast_table -> pearl_gift: King leads Vic into his Treehouse Castle to the banquet table,
       serves dinner (visual feast!), and gifts the Forest Pearl (leads Vic's way!).
    6. village_return: Return through the left stone portal back into the dead grey forest!
    7. forest_pearl_walk -> robot1: Follow the glowing Forest Pearl right to the broken suspension bridge;
       1 Morgart Robot ambushes -> defeating it upgrades Vic to LEVEL 4 (+20 HP, +5 melee, REPAIR ability!).
    8. repair_bridge: Hold [E] at the snapped bridge anchor to repair the suspension bridge across the chasm!
    9. bridge_cross -> vell_warning: Crossing the repaired bridge, Vell catches up & warns in Morse code
       that Morgart reached their village!
    10. robots_4: 4 Morgart Robots attack while Vell transforms into a glowing yellow butterfly & flies away!
    11. forest_exit -> finished: Defeat all 4 robots and walk right into the forest -> Level 11 Complete!
    """

    def __init__(self, level: LevelData, player: Player, backvit: Optional[BackvitNPC] = None, peaceful: bool = False) -> None:
        self.level = level
        self.player = player
        self.backvit = backvit
        self.peaceful = peaceful
        # Zone: "forest" (Withered grey infected forest) | "village" (Luminous Avatar treehouse village)
        self.zone = "forest"
        # Stages:
        #   intro | to_portal | portal_open | village_explore | king_greet | king_escort |
        #   feast_eat | pearl_dialogue | village_return | to_bridge | robot1 | repair_bridge |
        #   bridge_cross | vell_warning | robots_4 | forest_exit | finished
        self.stage = "intro"
        self.enemies: List = []
        self.exit_pipe_active = False

        self.portal_opened = False
        self.portal_flash = 0.0
        self.music_switch_to: Optional[str] = None
        self.snap_camera_requested = False

        self.vell = VellVillageActor(x=446.0, y=float(level.ground_y - 34.0))
        self.king = VillageKingNPC(x=1228.0, y=204.0 - 52.0)
        self.villagers: List[VillageVillager] = list(level.village_villagers)
        self.pearl = ForestPearlOrb()
        self.feast_served = False
        self.feast_timer = 0.0
        self.feast_beat = 0  # 0=none | 1=toast | 2=eating | 3=pearl_rise
        self.feast_event_vfx = ""  # consumed by GameplayScene for rich banquet sparkles & toasts!
        self.bridge_repair_progress = 0.0
        self.bridge_repair_time = 2.0
        self.butterfly_burst_event = False

    def start_level(self) -> WaveEvent:
        self.zone = "forest"
        self.stage = "intro"
        if self.backvit is not None:
            self.backvit.x = float(self.level.backvit_x)
            self.backvit.y = float(self.level.ground_y - self.backvit.h)
            self.backvit.visible = True
            self.backvit.facing = -1
        return WaveEvent(
            dialogue_lines=list(VILLAGE_BACKVIT_INTRO),
            dialogue_speaker="backvit",
            banner_text="THE HIDDEN VILLAGE",
        )

    def on_enemy_killed(self, enemy) -> None:
        pass

    def active_world_width(self) -> int:
        return self.level.village_width if self.zone == "village" else self.level.width

    def active_solids(self) -> List[Box]:
        if self.zone == "village":
            sol = list(self.level.village_solids)
            for b in self.level.village_bridges:
                if b.y >= 180.0:
                    sb = b.solid_box
                    if sb is not None:
                        sol.append(sb)
            return sol
        if self.level.forest_bridge is not None and not self.level.forest_bridge.broken:
            # Once repaired, merge west ground + suspension bridge + east ground into ONE seamless floor
            # so all 4 Morgart Robots march across the bridge simultaneously with zero edge-seam pauses!
            return [
                Box(0, self.level.ground_y, self.level.width, self.level.height - self.level.ground_y),
                *self.level.solids[-2:],
            ]
        return list(self.level.solids)

    def active_platforms(self) -> List[Box]:
        if self.zone != "village":
            return []
        plats = list(self.level.village_platforms)
        # Upper 2nd-story hanging sky-bridges behave as one-way walkable bridges so you can walk under them too!
        for b in self.level.village_bridges:
            if b.y < 180.0:
                sb = b.solid_box
                if sb is not None:
                    plats.append(sb)
        return plats

    def active_vines(self):
        return list(self.level.village_vines) if self.zone == "village" else []

    def is_near_forest_portal(self) -> bool:
        if self.zone != "forest" or not self.portal_opened or self.level.portal_forest_box is None:
            return False
        return any(abs(pl.box.centerx - self.level.portal_forest_box.centerx) <= 44.0 for pl in _director_players(self))

    def is_near_village_portal(self) -> bool:
        if self.zone != "village" or self.level.portal_village_box is None:
            return False
        return any(abs(pl.box.centerx - self.level.portal_village_box.centerx) <= 44.0 for pl in _director_players(self))

    def is_near_broken_bridge(self) -> bool:
        if self.zone != "forest" or self.level.forest_bridge is None or not self.level.forest_bridge.broken:
            return False
        return any(abs(pl.box.centerx - self.level.forest_bridge.x0) <= 52.0 for pl in _director_players(self))

    def _enter_village(self) -> None:
        self.zone = "village"
        self.stage = "village_explore"
        self.portal_flash = 1.0
        self.music_switch_to = "hidden_village_theme"
        self.snap_camera_requested = True
        if self.backvit is not None:
            self.backvit.visible = False
        self.vell.state = "entered_portal"
        self.player.x = 134.0
        self.player.y = 204.0 - self.player.h
        self.player.vx = 0.0
        self.player.vy = 0.0
        self.player.facing = 1
        _sync_p2_beside_p1(self, -24.0)
        self.player.pending_sfx.append("portal_enter")

    def _return_to_forest(self) -> None:
        self.zone = "forest"
        self.stage = "to_bridge"
        self.portal_flash = 1.0
        self.music_switch_to = "withered_forest_theme"
        self.snap_camera_requested = True
        self.player.x = 564.0
        self.player.y = float(self.level.ground_y) - self.player.h
        self.player.vx = 0.0
        self.player.vy = 0.0
        self.player.facing = 1
        _sync_p2_beside_p1(self, -24.0)
        self.pearl.activate(self.player.x + 30.0, self.player.y - 8.0)
        self.player.pending_sfx.append("portal_enter")

    def on_dialogue_finished(self) -> WaveEvent:
        if self.stage == "intro":
            self.stage = "to_portal"
            if self.backvit is not None:
                self.backvit.visible = False
            return WaveEvent(bark_text="")
        if self.stage == "king_greet":
            self.stage = "king_escort"
            self.king.walk_to(1846.0)
            return WaveEvent(banner_text="ИДИ ЗА КОРОЛЁМ В ЗАМОК НА ДЕРЕВЕ")
        if self.stage == "pearl_dialogue":
            self.stage = "village_return"
            self.pearl.activate(self.king.box.centerx, self.king.y + 18.0)
            self.player.pending_sfx.append("pearl_chime")
            return WaveEvent(
                banner_text="ПОЛУЧЕНА ЖЕМЧУЖИНА ЛЕСА!",
                bark_text=VILLAGE_PEARL_BARK,
            )
        if self.stage == "vell_warning":
            self.stage = "robots_4"
            self.vell.start_butterfly_escape()
            self.butterfly_burst_event = True
            if not self.peaceful:
                gy = float(self.level.ground_y)
                px = self.player.box.centerx
                # Spawn ALL 4 Morgart Robots simultaneously right on screen (2 left + 2 right) so all 4 rush in at once!
                xs = [
                    max(60.0, px - 156.0),
                    max(100.0, px - 104.0),
                    min(self.level.width - 80.0, px + 104.0),
                    min(self.level.width - 44.0, px + 156.0),
                ]
                self.enemies = [
                    MorgartRobot(xs[0], gy - 42.0, initial_weak_zone="head"),
                    MorgartRobot(xs[1], gy - 42.0, initial_weak_zone="back"),
                    MorgartRobot(xs[2], gy - 42.0, initial_weak_zone="head"),
                    MorgartRobot(xs[3], gy - 42.0, initial_weak_zone="back"),
                ]
            return WaveEvent(banner_text="4 РОБОТА МОРГАРТА! ЗАЩИЩАЙСЯ!")
        return WaveEvent()

    def update(self, dt: float = 0.0, hold_interact: bool = False, interact_pressed: bool = False) -> WaveEvent:
        if self.portal_flash > 0.0:
            self.portal_flash = max(0.0, self.portal_flash - dt * 2.4)

        guide_dir = -1 if (self.zone == "village" and self.stage == "village_return") else 1
        self.pearl.update(dt, self.player.box, guide_dir=guide_dir)

        if self.zone == "village":
            for v in self.villagers:
                v.update(dt, self.player.box.centerx)
            self.king.update(dt, self.player.box)
        else:
            vev = self.vell.update(dt, self.player.box)
            if vev == "vell_arrived" and self.stage == "bridge_cross":
                self.stage = "vell_warning"
                return WaveEvent(
                    dialogue_lines=list(VILLAGE_VELL_MORSE_WARNING),
                    dialogue_speaker="vell_unmasked",
                    banner_text="ВЕЛЛ ДОГНАЛА ТЕБЯ!",
                )

        # Stage 1: Approach Vell & the giant boulder -> Vell opens glowing cyan portal!
        if self.stage == "to_portal":
            if any(pl.x >= 355.0 for pl in _director_players(self)):
                self.portal_opened = True
                self.stage = "portal_open"
                self.player.pending_sfx.append("portal_open")
                return WaveEvent(
                    banner_text="ТАЙНЫЙ ПОРТАЛ ОТКРЫТ!",
                    bark_text=VILLAGE_PORTAL_BARK,
                )
            return WaveEvent()

        # Stage 2: Step into the blazing cyan portal (press [E] or walk straight into the arch!)
        if self.stage == "portal_open":
            if self.is_near_forest_portal() and (
                interact_pressed
                or any(abs(pl.box.centerx - self.level.portal_forest_box.centerx) <= 18.0 for pl in _director_players(self))
            ):
                self._enter_village()
                return WaveEvent(
                    banner_text="СКРЫТАЯ ДЕРЕВНЯ НА ДЕРЕВЬЯХ",
                    bark_text=VILLAGE_EXPLORE_BARK,
                )
            return WaveEvent()

        # Stage 3: Explore the multi-story Avatar treehouse village -> meet the King (Vell's father)!
        if self.stage == "village_explore":
            if any(pl.x >= 1125.0 for pl in _director_players(self)):
                self.stage = "king_greet"
                return WaveEvent(
                    dialogue_lines=list(VILLAGE_KING_GREET),
                    dialogue_speaker="king",
                    banner_text="КОРОЛЬ ДЕРЕВНИ (ОТЕЦ ВЕЛЛ)",
                )
            return WaveEvent()

        # Stage 4: Follow the King into his Treehouse Castle -> sit at the royal banquet table!
        if self.stage == "king_escort":
            if any(pl.x >= 1690.0 for pl in _director_players(self)) and self.king.state == "at_table":
                self.stage = "feast_eat"
                self.feast_served = True
                self.feast_timer = 3.1
                self.feast_beat = 1
                self.feast_event_vfx = "toast"
                self.player.x = 1738.0
                self.player.y = 204.0 - self.player.h
                self.player.vx = 0.0
                self.player.facing = 1
                self.king.x = 1846.0
                self.king.facing = -1
                self.player.pending_sfx.append("pickup")
                return WaveEvent(banner_text="КОРОЛЕВСКИЙ УЖИН В ЗАМКЕ")
            return WaveEvent()

        # Stage 5: Lively 3-beat animated Royal Banquet (Toast -> Cozy Eating -> Forest Pearl Rising!)
        if self.stage == "feast_eat":
            self.feast_timer -= dt
            self.player.x = 1738.0
            self.player.facing = 1
            self.king.facing = -1
            if self.feast_beat == 1 and self.feast_timer <= 2.1:
                self.feast_beat = 2
                self.feast_event_vfx = "eat"
                self.player.pending_sfx.append("pickup")
            elif self.feast_beat == 2 and self.feast_timer <= 1.0:
                self.feast_beat = 3
                self.feast_event_vfx = "pearl_rise"
                self.player.pending_sfx.append("pearl_chime")
            if self.feast_timer <= 0.0:
                self.stage = "pearl_dialogue"
                return WaveEvent(
                    dialogue_lines=list(VILLAGE_KING_FEAST_PEARL),
                    dialogue_speaker="king",
                )
            return WaveEvent()

        # Stage 6: Return back across the village to the same stone portal!
        if self.stage == "village_return":
            if self.is_near_village_portal() and (interact_pressed or any(pl.x <= 106.0 for pl in _director_players(self))):
                self._return_to_forest()
                return WaveEvent(
                    banner_text="СЛЕДУЙ ЗА ЖЕМЧУЖИНОЙ ЛЕСА ->",
                    bark_text="",
                )
            return WaveEvent()

        # Stage 7: Walk right through the withered forest with Forest Pearl -> broken suspension bridge + 1 Morgart Robot!
        if self.stage == "to_bridge":
            if any(pl.x >= 910.0 for pl in _director_players(self)):
                if self.peaceful:
                    # Peaceful mode: skip ambush, grant Vic Lv.4 Repair right away so bridge can be repaired!
                    self.stage = "repair_bridge"
                    msg = self.player.level_up_to_4(play_celebration=True) if self.player.hero_id == "vic" else ""
                    return WaveEvent(
                        banner_text="ВИК — УРОВЕНЬ 4! ПОЧИНИ МОСТ [E]" if msg else "ПОЧИНИ МОСТ [E]",
                        level_up_text=msg,
                    )
                self.stage = "robot1"
                # Spawn firmly on solid ground well left of the x=1185 broken-bridge chasm (never over the abyss!)
                spawn_rx = 1085.0 if self.player.x < 1030.0 else max(860.0, self.player.x - 110.0)
                self.enemies = [MorgartRobot(spawn_rx, float(self.level.ground_y - 42.0), initial_weak_zone="head")]
                return WaveEvent(
                    banner_text="ЗАСАДА: РОБОТ МОРГАРТА!",
                    bark_text=VILLAGE_BRIDGE_BARK,
                )
            return WaveEvent()

        # Stage 8: Defeat the 1st Morgart Robot -> VIC LEVELS UP TO LEVEL 4 (REPAIR ABILITY!)
        if self.stage == "robot1":
            # Prevent 1st Morgart Robot from ever stepping off the x=1185 broken-bridge cliff into the chasm!
            fb = self.level.forest_bridge
            if fb is not None and fb.broken:
                max_rx = fb.x0 - 38.0
                for e in self.enemies:
                    if e.alive:
                        if e.x > max_rx:
                            e.x = max_rx
                            e.vx = min(0.0, e.vx)
                        if e.y + e.h > self.level.ground_y + 2.0:
                            e.y = float(self.level.ground_y) - e.h
                            e.vy = 0.0
                            e.on_ground = True
            if not any(e.alive for e in self.enemies):
                self.enemies = []
                self.stage = "repair_bridge"
                if self.player.hero_id == "vic":
                    msg = self.player.level_up_to_4(play_celebration=True)
                    return WaveEvent(
                        banner_text="ВИК ДОСТИГ 4 УРОВНЯ! ПОЧИНКА!",
                        level_up_text=msg,
                        bark_text="",
                    )
                return WaveEvent(banner_text="РОБОТ ПОВЕРЖЕН!")
            return WaveEvent()

        # Stage 9: Hold [E] at the snapped suspension bridge -> Vic Lv.4 repairs it plank-by-plank (P1 or P2)!
        if self.stage == "repair_bridge":
            fb = self.level.forest_bridge
            can_fix = any(pl.can_repair for pl in _director_players(self)) or self.peaceful
            if fb is not None and hold_interact and self.is_near_broken_bridge() and can_fix:
                self.bridge_repair_progress = min(1.0, self.bridge_repair_progress + dt / self.bridge_repair_time)
                fb.repair_progress = self.bridge_repair_progress
                if self.bridge_repair_progress >= 1.0:
                    fb.broken = False
                    self.stage = "bridge_cross"
                    self.player.pending_sfx.append("checkpoint")
                    return WaveEvent(
                        banner_text="МОСТ ПОЧИНЕН! ПЕРЕХОДИ ->",
                        bark_text="",
                    )
            return WaveEvent()

        # Stage 10: Crossing the repaired bridge -> Vell catches up from behind!
        if self.stage == "bridge_cross":
            lead_p = max(_director_players(self), key=lambda pl: pl.x)
            if lead_p.x >= 1345.0 and self.vell.state in ("hidden", "entered_portal", "at_portal"):
                self.vell.x = lead_p.x - 165.0
                self.vell.y = float(self.level.ground_y - self.vell.h)
                self.vell.state = "bridge_run"
                self.vell.facing = 1
            return WaveEvent()

        # Stage 11: Defeat all 4 Morgart Robots while Vell flies away as a glowing yellow butterfly!
        if self.stage == "robots_4":
            if not any(e.alive for e in self.enemies):
                self.enemies = []
                self.stage = "forest_exit"
                return WaveEvent(
                    banner_text="РОБОТЫ ПОВЕРЖЕНЫ! ИДИ В ЛЕС ->",
                    play_victory_sfx=True,
                )
            return WaveEvent()

        # Stage 12: Walk right into the deep forest -> Level 11 Complete!
        if self.stage == "forest_exit":
            if any(pl.x >= 2320.0 for pl in _director_players(self)):
                self.stage = "finished"
                return WaveEvent(open_level_complete=True)
            return WaveEvent()

        return WaveEvent()

    def spawn_sparring_dummy(self) -> bool:
        return False

    @property
    def objective_text(self) -> str:
        if self.stage in ("intro", "to_portal"):
            return "Иди вперёд по лесу ->"
        if self.stage == "portal_open":
            return "Войди в портал [E]"
        if self.stage == "village_explore":
            return "Исследуй деревню ->"
        if self.stage in ("king_greet", "king_escort", "feast_eat", "pearl_dialogue"):
            return "Замок короля ->"
        if self.stage == "village_return":
            return "<- Вернись в портал"
        if self.stage == "to_bridge":
            return "За жемчужиной ->"
        if self.stage == "robot1":
            return "Робот Моргарта (1)"
        if self.stage == "repair_bridge":
            return "Почини мост [Зажми E]"
        if self.stage in ("bridge_cross", "vell_warning"):
            return "Перейди мост ->"
        if self.stage == "robots_4":
            alive = sum(1 for e in self.enemies if e.alive)
            return f"Роботы Моргарта ({alive}/4)"
        if self.stage == "forest_exit":
            return "Вглубь леса ->"
        return "Уровень пройден!"


class LevelEditorDirector:
    """Drives Level 12 (Level editor):
    1. forest_walk: Hero walks onward through Morgart's withered infected forest.
    2. boss_fight: Encounters the 250 HP Petrifying Tentacle Boss (GlitchStalkerBoss):
       - 25 HP arching red-circuit tentacle strikes (medium delay),
       - Neon visor eye bullets that PETRIFY the hero for 2.5 seconds!
    3. backvit_talk: After boss defeat, Backvit appears and says he has something to show the hero!
    4. editor_room: Backvit teleports the hero into a large Level-10-style cosmic glitch room
       (the Level Editor!); after ~5.0 seconds of exploring the room, Level 12 completes!
    """

    def __init__(self, level: LevelData, player: Player, backvit: Optional[BackvitNPC] = None, peaceful: bool = False) -> None:
        self.level = level
        self.player = player
        self.backvit = backvit
        self.peaceful = peaceful
        # Zone: "forest" (Withered Forest boss arena) | "editor" (Large Level-10-style Cosmic Editor Room!)
        self.zone = "forest"
        # Stages: forest_walk | boss_fight | backvit_talk | editor_room | finished
        self.stage = "forest_walk"
        self.enemies: List = []
        self.exit_pipe_active = False

        self.stalker: Optional[GlitchStalkerBoss] = None
        self.teleport_flash = 0.0
        self.room_timer = 0.0
        self.music_switch_to: Optional[str] = None
        self.snap_camera_requested = False

    def start_level(self) -> WaveEvent:
        self.zone = "forest"
        self.stage = "forest_walk"
        if self.backvit is not None:
            self.backvit.visible = False
        return WaveEvent(
            banner_text="LEVEL EDITOR",
            bark_text=EDITOR_FOREST_BARK,
        )

    def on_enemy_killed(self, enemy) -> None:
        pass

    def active_world_width(self) -> int:
        return self.level.editor_room_width if self.zone == "editor" else self.level.width

    def active_solids(self) -> List[Box]:
        return list(self.level.editor_room_solids) if self.zone == "editor" else list(self.level.solids)

    def _summon_backvit_for_teleport(self) -> WaveEvent:
        self.stage = "backvit_talk"
        self.enemies = []
        if self.backvit is not None:
            bx = min(self.level.width - 70.0, max(70.0, self.player.x + 68.0))
            self.backvit.x = bx
            self.backvit.y = float(self.level.ground_y - self.backvit.h)
            self.backvit.visible = True
            self.backvit.facing = -1 if self.player.x < bx else 1
        return WaveEvent(
            dialogue_lines=list(EDITOR_BACKVIT_DIALOGUE),
            dialogue_speaker="backvit",
            banner_text="МОНСТР ПОВЕРЖЕН!",
            play_victory_sfx=True,
        )

    def on_dialogue_finished(self) -> WaveEvent:
        if self.stage == "backvit_talk":
            # Backvit teleports the hero into the large cosmic Level Editor room!
            self.zone = "editor"
            self.stage = "editor_room"
            self.room_timer = 5.0
            self.teleport_flash = 1.0
            self.music_switch_to = "level_editor_theme"
            self.snap_camera_requested = True
            self.player.petrified_timer = 0.0
            self.player.x = 340.0
            self.player.y = 212.0 - self.player.h
            self.player.vx = 0.0
            self.player.vy = 0.0
            self.player.facing = 1
            _sync_p2_beside_p1(self, -26.0)
            p2 = getattr(self, "player2", None)
            if p2 is not None:
                p2.petrified_timer = 0.0
            if self.backvit is not None:
                self.backvit.x = 416.0
                self.backvit.y = 212.0 - self.backvit.h
                self.backvit.visible = True
                self.backvit.facing = -1
            self.player.pending_sfx.append("teleport_warp")
            return WaveEvent(
                banner_text="LEVEL EDITOR",
                bark_text=EDITOR_ROOM_BARK,
            )
        if self.stage == "backvit_warp_talk":
            # Backvit teleports the hero from Level Editor straight into Mourgarth's Castle (Level 13: Throne room)!
            self.stage = "finished"
            self.teleport_flash = 1.0
            self.player.pending_sfx.append("teleport_warp")
            return WaveEvent(
                banner_text="ТЕЛЕПОРТ В ЗАМОК МОРГАРТА!",
                open_level_complete=True,
                play_victory_sfx=True,
            )
        return WaveEvent()

    def update(self, dt: float = 0.0, hold_interact: bool = False, interact_pressed: bool = False) -> WaveEvent:
        if self.teleport_flash > 0.0:
            self.teleport_flash = max(0.0, self.teleport_flash - dt * 1.9)

        # Stage 1: Walk deeper into Morgart's withered forest -> Petrifying Tentacle Boss ambushes!
        if self.stage == "forest_walk":
            if any(pl.x >= 380.0 for pl in _director_players(self)):
                if self.peaceful:
                    return self._summon_backvit_for_teleport()
                self.stage = "boss_fight"
                self.stalker = GlitchStalkerBoss(760.0, ground_y=float(self.level.ground_y))
                self.enemies = [self.stalker]
                self.music_switch_to = "level_editor_theme"
                self.player.pending_sfx.append("karkinos_roar")
                return WaveEvent(
                    banner_text="БОСС: ОКАМЕНЯЮЩИЙ МОНСТР!",
                    bark_text=EDITOR_BOSS_BARK,
                )
            return WaveEvent()

        # Stage 2: Defeat the 250 HP Petrifying Tentacle Boss -> Backvit appears!
        if self.stage == "boss_fight":
            if self.stalker is None or not self.stalker.alive:
                return self._summon_backvit_for_teleport()
            return WaveEvent()

        # Stage 3: Explore Level Editor room for a few seconds -> Backvit explains it links to ANY level & warps to Mourgarth's Castle!
        if self.stage == "editor_room":
            self.room_timer -= dt
            if self.room_timer <= 0.0:
                self.stage = "backvit_warp_talk"
                if self.backvit is not None:
                    self.backvit.facing = -1 if self.player.x < self.backvit.x else 1
                return WaveEvent(
                    dialogue_lines=list(EDITOR_WARP_CASTLE_DIALOGUE),
                    dialogue_speaker="backvit",
                )
            return WaveEvent()

        return WaveEvent()

    def spawn_sparring_dummy(self) -> bool:
        return False

    @property
    def objective_text(self) -> str:
        if self.stage == "forest_walk":
            return "Иди вглубь леса ->"
        if self.stage == "boss_fight":
            hp = self.stalker.hp if self.stalker is not None else 0
            return f"Монстр ({hp}/250 HP)"
        if self.stage in ("backvit_talk", "backvit_warp_talk"):
            return "Поговори с Баквитом"
        if self.stage == "editor_room":
            return f"Level Editor ({max(1, int(math.ceil(self.room_timer)))}с)"
        return "Уровень пройден!"


class ThroneRoomDirector:
    """Drives Level 13 (Throne room — Mourgarth's dark 2-floor chamber):
    1. intro_talk: Hero arrives in Mourgarth's dark tech throne room; Mourgarth welcomes them.
    2. boss_fight: Battle 500 HP 4-armed MourgarthBoss (50 HP per strike!):
       - < 300 HP: Phase 2 — 3 immortal CrawlingCables slither across the floor, grabbing legs (0 dmg, no HP!).
       - < 200 HP: Phase 3 — 4 MorgartRobots join the fight simultaneously!
       - Mourgarth 0 HP -> cables & remaining robots deactivate immediately -> Level 13 Complete!
    """

    def __init__(self, level: LevelData, player: Player, backvit: Optional[BackvitNPC] = None, peaceful: bool = False) -> None:
        self.level = level
        self.player = player
        self.backvit = backvit
        self.peaceful = peaceful
        # Stages: intro_talk | boss_fight | finished
        self.stage = "intro_talk"
        self.enemies: List = []
        self.cables: List[CrawlingCable] = []
        self.mourgarth: Optional[MourgarthBoss] = None
        self.exit_pipe_active = False
        self.phase_flash = 0.0
        self.mourgarth_dead_announced = False

    def start_level(self) -> WaveEvent:
        if self.backvit is not None:
            self.backvit.visible = False
        if self.peaceful:
            self.stage = "finished"
            self.enemies = []
            self.cables = []
            return WaveEvent(
                banner_text="THRONE ROOM (МИРНЫЙ)",
                bark_text="",
            )
        self.mourgarth = MourgarthBoss(700.0, ground_y=float(self.level.ground_y))
        self.enemies = [self.mourgarth]
        self.cables = []
        self.stage = "intro_talk"
        self.player.pending_sfx.append("mourgarth_laugh")
        return WaveEvent(
            dialogue_lines=list(THRONE_MOURGARTH_INTRO),
            dialogue_speaker="mourgarth",
            banner_text="THRONE ROOM",
        )

    def on_dialogue_finished(self) -> WaveEvent:
        if self.stage == "intro_talk":
            self.stage = "boss_fight"
            return WaveEvent(banner_text="БОСС: МОРГАРТ (500 HP)!")
        if self.stage == "mourgarth_revive":
            self.stage = "finished"
            # v0.14.1: Phil reaches Lv.4 at the END of Level 13 (2 Timeballs + [C] 2x Haste)!
            lu_text = self.player.level_up_to_4() if self.player.hero_id == "phil" else ""
            return WaveEvent(
                banner_text="МОРГАРТ ВОЗВРАЩАЕТСЯ!",
                level_up_text=lu_text,
                open_level_complete=True,
                play_victory_sfx=True,
            )
        return WaveEvent()

    def on_enemy_killed(self, enemy) -> None:
        pass

    def update(self, dt: float = 0.0, hold_interact: bool = False, interact_pressed: bool = False) -> WaveEvent:
        if self.phase_flash > 0.0:
            self.phase_flash = max(0.0, self.phase_flash - dt * 2.0)

        if self.peaceful:
            if self.stage != "peaceful_done" and any(pl.x >= self.level.width - 96.0 for pl in _director_players(self)):
                self.stage = "peaceful_done"
                return WaveEvent(open_level_complete=True, play_victory_sfx=True)
            return WaveEvent()

        if self.stage != "boss_fight":
            return WaveEvent()

        boss = self.mourgarth

        # Update chaotic immortal floor CrawlingCables (snare hero's legs with 0 damage until 2 hits!)
        for cable in self.cables:
            cx_c = getattr(cable, "head_x", getattr(cable, "anchor_x", 0.0))
            c_tgt = min(_director_players(self), key=lambda pl: abs(pl.box.centerx - cx_c))
            cable.update(dt, c_tgt, float(self.level.width), sibling_cables=self.cables)

        # Phase 2 (< 60% HP): 3 chaotic spread-out immortal crawling plug-cables slither across the floor!
        if boss is not None and not boss.phase2_triggered and boss.hp < int(boss.max_hp * 0.6):
            boss.phase2_triggered = True
            self.phase_flash = 0.9
            gy = float(self.level.ground_y)
            w = float(self.level.width)
            self.cables = [
                CrawlingCable(anchor_x=24.0, ground_y=gy, speed=84.0, phase=0.0, zone_min=44.0, zone_max=w * 0.42),
                CrawlingCable(anchor_x=w * 0.5, ground_y=gy, speed=78.0, phase=2.1, zone_min=w * 0.28, zone_max=w * 0.72),
                CrawlingCable(anchor_x=w - 24.0, ground_y=gy, speed=88.0, phase=4.2, zone_min=w * 0.58, zone_max=w - 44.0),
            ]
            self.player.pending_sfx.append("mourgarth_laugh")
            return WaveEvent(
                banner_text="ФАЗА 2: ОЖИВШИЕ ПРОВОДА-ТРУБЫ!",
                bark_text=THRONE_PHASE2_BARK,
            )

        # Phase 3 (< 40% HP): 4 Morgart Robots attack simultaneously (and MUST be defeated to clear Level 13!)
        if boss is not None and not boss.phase3_triggered and boss.hp < int(boss.max_hp * 0.4):
            boss.phase3_triggered = True
            self.phase_flash = 1.0
            gy = float(self.level.ground_y)
            for rx in (164.0, 354.0, 646.0, 868.0):
                rob = MorgartRobot(rx, gy - 44.0)
                rob.facing = 1 if rx < self.player.x else -1
                self.enemies.append(rob)
            self.player.pending_sfx.append("mourgarth_laugh")
            return WaveEvent(
                banner_text="ФАЗА 3: 4 РОБОТА МОРГАРТА!",
                bark_text=THRONE_PHASE3_BARK,
            )

        # Once Mourgarth AND all 4 Morgart Robots are defeated, announce his return on the NEXT level
        # and keep the arena clear (no respawn on Level 13!) so the hero can freely collect all dropped coins!
        boss_dead = boss is None or not boss.alive
        alive_robots = [e for e in self.enemies if isinstance(e, MorgartRobot) and e.alive]
        if boss_dead and not alive_robots:
            self.stage = "mourgarth_revive"
            for c in self.cables:
                c.active = False
            self.cables = []
            for pl in _director_players(self):
                pl.cable_snared_timer = 0.0
            self.enemies = []
            self.phase_flash = 0.85
            self.player.pending_sfx.append("mourgarth_laugh")
            return WaveEvent(
                dialogue_lines=list(THRONE_MOURGARTH_REVIVE_DIALOGUE),
                dialogue_speaker="mourgarth",
                banner_text="МОРГАРТ ВОЗВРАЩАЕТСЯ!",
            )
        if boss_dead and alive_robots and not self.mourgarth_dead_announced:
            self.mourgarth_dead_announced = True
            return WaveEvent(
                banner_text="МОРГАРТ ПОВЕРЖЕН! ДОБЕЙ РОБОТОВ!",
                bark_text=f"Осталось роботов Моргарта: {len(alive_robots)}!",
            )

        return WaveEvent()

    def spawn_sparring_dummy(self) -> bool:
        return False

    @property
    def objective_text(self) -> str:
        if self.peaceful:
            return "Иди к трону справа ->"
        if self.stage == "intro_talk":
            return "Моргарт встречает героев"
        if self.stage == "boss_fight":
            if self.mourgarth is not None and self.mourgarth.alive:
                return f"Моргарт ({self.mourgarth.hp}/500 HP)"
            alive_r = sum(1 for e in self.enemies if isinstance(e, MorgartRobot) and e.alive)
            return f"Добей роботов ({alive_r})"
        if self.stage == "mourgarth_revive":
            return "Моргарт возвращается..."
        return "Моргарт повержен!"


class MourgarthLairDirector:
    """Drives Level 14 (Moukgarth's lair):
    - Hero starts in the same Throne Hall and is immediately attacked by MourgarthArmedBoss (500 HP, 4 hero weapons:
      Kira's infinite 10 HP crossbow, Art's 50 HP shield that allows attacking, Phil's unlimited Fire/Freeze/Timeball staff,
      and Masha's life-draining guitar!).
    - When Mourgarth drops below 250 HP:
      * MASHA branch: Mourgarth fires an unavoidable RED MOUTH BEAM -> Masha collapses & is sealed in golden AMBER!
        Level counts as COMPLETED for Masha, BUT the completion screen shows 'ПОРАЖЕНИЕ'!
      * OTHER HEROES branch: Hecatoncheir (Level 4 boss) crashes down & smashes the floor -> smooth animated floor shatter
        -> hero falls into an OLDER, LESS ALIVE lower vault -> after ~2s, ambushed by 2x MorgartRobot+ & 2x Empowered Salamander!
        After defeating both, Salamander rises, says 'Ещё увидимся!', and flees!
        (Phil already reached Level 4 at the end of Level 13.)
    """

    def __init__(self, level: LevelData, player: Player, backvit: Optional[BackvitNPC] = None, peaceful: bool = False) -> None:
        self.level = level
        self.player = player
        self.backvit = backvit
        self.peaceful = peaceful
        # Zone: "upper" (Throne Chamber) | "lower" (Older, less alive collapsed vault!)
        self.zone = "upper"
        # Stages: armed_fight | masha_beam | masha_amber | hecatoncheir_slam | floor_fall | lower_wait | lower_ambush | salamander_taunt | salamander_flee | finished
        self.stage = "armed_fight"
        self.enemies: List = []
        self.mourgarth: Optional[MourgarthArmedBoss] = None
        self.robot_plus: Optional[MorgartRobotPlus] = None
        self.salamander: Optional[ShadowLizard] = None
        self.exit_pipe_active = False

        # Cutscene & animation timers
        self.cutscene_timer = 0.0
        self.red_beam_progress = 0.0
        self.masha_sealed_in_amber = False
        self.hecatoncheir_y = -110.0
        self.hecatoncheir_x = 520.0
        self.hecatoncheir_visible = False
        self.floor_cracks = 0.0  # 0.0 -> 1.0 smooth floor crack/shatter progress!
        self.floor_shattered = False
        self.floor_chunks: List[list[float]] = []  # [x, y, vx, vy, w, h, rot]
        self.phase_flash = 0.0
        self.snap_camera_requested = False

    def start_level(self) -> WaveEvent:
        if self.backvit is not None:
            self.backvit.visible = False
        if self.peaceful:
            self.stage = "peaceful_walk"
            self.enemies = []
            return WaveEvent(
                banner_text="MOUKGARTH'S LAIR (МИРНЫЙ)",
                bark_text="",
            )
        self.mourgarth = MourgarthArmedBoss(660.0, ground_y=float(self.level.ground_y))
        self.enemies = [self.mourgarth]
        self.stage = "armed_fight"
        self.player.pending_sfx.append("mourgarth_laugh")
        return WaveEvent(
            banner_text="MOUKGARTH'S LAIR",
            bark_text=LAIR_INTRO_BARK,
        )

    def on_enemy_killed(self, enemy) -> None:
        pass

    def on_dialogue_finished(self) -> WaveEvent:
        if self.stage == "masha_amber":
            self.stage = "backvit_outro_masha"
            if self.backvit is not None:
                self.backvit.visible = True
                self.backvit.x = max(48.0, min(self.level.width - 80.0, self.player.x + 56.0))
                self.backvit.y = self.level.ground_y - 38.0
                self.backvit.facing = -1
            return WaveEvent(
                dialogue_lines=list(LAIR_BACKVIT_ENDING_DIALOGUE),
                dialogue_speaker="backvit",
            )
        if self.stage == "backvit_outro_masha":
            self.stage = "finished"
            return WaveEvent(
                open_level_complete=True,
                masha_amber_defeat_title=True,
            )
        if self.stage == "backvit_outro":
            self.stage = "finished"
            return WaveEvent(
                banner_text="НИЖНИЙ ЗАЛ ЗАЧИЩЕН!",
                open_level_complete=True,
                play_victory_sfx=True,
            )
        if self.stage == "salamander_taunt":
            if self.salamander is not None:
                self.salamander.start_flee()
            self.stage = "salamander_flee"
            self.cutscene_timer = 1.15
            return WaveEvent()
        return WaveEvent()

    def _finish_lower_vault(self) -> WaveEvent:
        self.stage = "backvit_outro"
        if self.backvit is not None:
            self.backvit.visible = True
            self.backvit.x = max(48.0, min(self.level.width - 80.0, self.player.x + 52.0))
            self.backvit.y = self.level.ground_y - 38.0
            self.backvit.facing = -1
        return WaveEvent(
            dialogue_lines=list(LAIR_BACKVIT_ENDING_DIALOGUE),
            dialogue_speaker="backvit",
            banner_text="НИЖНИЙ ЗАЛ ЗАЧИЩЕН!",
        )

    def update(self, dt: float = 0.0, hold_interact: bool = False, interact_pressed: bool = False) -> WaveEvent:
        if self.phase_flash > 0.0:
            self.phase_flash = max(0.0, self.phase_flash - dt * 1.9)

        # Animate falling shattered floor debris chunks smoothly!
        for ch in self.floor_chunks:
            ch[0] += ch[2] * dt
            ch[3] += 460.0 * dt
            ch[1] += ch[3] * dt
            ch[6] += ch[2] * 1.8 * dt
        if self.floor_chunks:
            self.floor_chunks = [ch for ch in self.floor_chunks if ch[1] < 360.0]

        if self.peaceful:
            if self.stage != "finished" and any(pl.x >= self.level.width - 96.0 for pl in _director_players(self)):
                self.stage = "finished"
                return self._finish_lower_vault()
            return WaveEvent()

        # Stage 1: Fight MourgarthArmedBoss until < 50% HP!
        if self.stage == "armed_fight":
            boss = self.mourgarth
            if boss is not None and boss.hp < (boss.max_hp // 2):
                boss.state = "cutscene"
                boss.fired_projectiles.clear()
                if self.player.hero_id == "masha":
                    # MASHA BRANCH: Unavoidable red mouth beam -> collapses & sealed in Amber!
                    self.stage = "masha_beam"
                    self.cutscene_timer = 2.35
                    self.red_beam_progress = 0.0
                    self.player.is_flying = False
                    self.player.vx = 0.0
                    self.player.pending_sfx.append("red_beam")
                    return WaveEvent(banner_text="КРАСНЫЙ ЛУЧ МОРГАРТА!")
                else:
                    # OTHER HEROES BRANCH: Level 4 boss Hecatoncheir drops in & smashes the floor!
                    self.stage = "hecatoncheir_slam"
                    self.cutscene_timer = 2.25
                    self.hecatoncheir_visible = True
                    self.hecatoncheir_x = max(160.0, min(self.level.width - 180.0, self.player.box.centerx + 70.0))
                    self.hecatoncheir_y = -96.0
                    self.floor_cracks = 0.0
                    self.player.pending_sfx.append("karkinos_roar")
                    return WaveEvent(banner_text="ГЕКАТОНХЕЙР РАЗРУШАЕТ ПОЛ!")
            return WaveEvent()

        # Masha Branch Step A: Unavoidable red beam from Mourgarth's mouth!
        if self.stage == "masha_beam":
            self.cutscene_timer -= dt
            self.red_beam_progress = min(1.0, 1.0 - (self.cutscene_timer / 2.35))
            if self.cutscene_timer <= 0.0:
                self.stage = "masha_amber"
                self.masha_sealed_in_amber = True
                self.player.pending_sfx.append("amber_seal")
                self.phase_flash = 0.85
                return WaveEvent(
                    dialogue_lines=list(LAIR_MASHA_AMBER_DIALOGUE),
                    dialogue_speaker="mourgarth",
                    banner_text="МАША ЗАТОЧЕНА В ЯНТАРЬ...",
                )
            return WaveEvent()

        # Other Heroes Branch Step A: Hecatoncheir slams the floor with his giant fist!
        if self.stage == "hecatoncheir_slam":
            self.cutscene_timer -= dt
            slam_y = float(self.level.ground_y - 84.0)
            if self.cutscene_timer > 1.05:
                # Plunging rapidly down toward the floor!
                t = 1.0 - (self.cutscene_timer - 1.05) / 1.20
                self.hecatoncheir_y = -96.0 + (slam_y + 96.0) * (t * t)
            else:
                if not self.floor_shattered:
                    self.floor_shattered = True
                    self.hecatoncheir_y = slam_y
                    self.phase_flash = 0.9
                    self.player.pending_sfx.append("floor_shatter")
                    # Spawn 24 tumbling steel floor chunks across the shattered chamber!
                    rng = random.Random(1400)
                    for i in range(24):
                        cx_f = max(24.0, self.player.box.centerx - 220.0 + i * 20.0)
                        self.floor_chunks.append([
                            cx_f,
                            float(self.level.ground_y + rng.uniform(-4, 14)),
                            rng.uniform(-65.0, 65.0),
                            rng.uniform(-90.0, 20.0),
                            rng.uniform(14.0, 24.0),
                            rng.uniform(8.0, 14.0),
                            0.0,
                        ])
                self.floor_cracks = min(1.0, (1.05 - self.cutscene_timer) / 1.05)
            if self.cutscene_timer <= 0.0:
                self.stage = "floor_fall"
                self.cutscene_timer = 1.75
                self.enemies = []
                self.mourgarth = None
                self.hecatoncheir_visible = False
                return WaveEvent()
            return WaveEvent()

        # Other Heroes Branch Step B: Smoothly fall down through the shattered floor into the Older Lower Vault!
        if self.stage == "floor_fall":
            self.cutscene_timer -= dt
            for pl in _director_players(self):
                pl.y += 185.0 * dt
            if self.cutscene_timer <= 0.0:
                self.zone = "lower"
                self.stage = "lower_wait"
                self.cutscene_timer = 2.6
                self.floor_shattered = False
                self.floor_cracks = 0.0
                self.floor_chunks.clear()
                self.player.x = 220.0
                self.player.y = 48.0
                self.player.vx = 0.0
                self.player.vy = 60.0
                _sync_p2_beside_p1(self, -24.0)
                self.snap_camera_requested = True
                self.phase_flash = 0.55
                return WaveEvent(
                    banner_text="СТАРЫЙ НИЖНИЙ ЗАЛ...",
                    bark_text="",
                )
            return WaveEvent()

        # Other Heroes Branch Step C: Brief tense quiet -> Ambush by 2x MorgartRobot+ & 2x Empowered Salamander!
        if self.stage == "lower_wait":
            self.cutscene_timer -= dt
            if self.cutscene_timer <= 0.0:
                self.stage = "lower_ambush"
                gy = float(self.level.ground_y)
                self.robot_plus = MorgartRobotPlus(620.0, gy - 44.0)
                self.salamander = ShadowLizard(480.0, 24.0, power_mult=4.0)  # Drops from ceiling, 4x stronger!
                self.enemies = [self.robot_plus, self.salamander]
                self.player.pending_sfx.append("karkinos_roar")
                return WaveEvent(
                    banner_text="РОБОТ МОРГАРТА+ И САЛАМАНДРА (×4)!",
                    bark_text="",
                )
            return WaveEvent()

        # Other Heroes Branch Step D: Defeat BOTH Robot+ AND 2x Salamander -> Salamander says "Ещё увидимся!" & flees!
        if self.stage == "lower_ambush":
            rob_dead = self.robot_plus is None or not self.robot_plus.alive
            sal = self.salamander
            sal_down = sal is None or sal.hp <= 0 or not sal.alive or sal.state in ("collapse", "getup", "taunt", "flee", "fled")
            if rob_dead and sal_down:
                if sal is not None and not sal.fled_done and sal.state not in ("fled", "flee"):
                    sal.state = "taunt"
                    sal.taunt_triggered = True
                    self.stage = "salamander_taunt"
                    return WaveEvent(
                        dialogue_lines=list(LAIR_SALAMANDER_ESCAPE_DIALOGUE),
                        dialogue_speaker="lizard",
                    )
                if sal is not None and sal.state == "flee" and not sal.fled_done:
                    self.stage = "salamander_flee"
                    self.cutscene_timer = 1.15
                    return WaveEvent()
                return self._finish_lower_vault()
            return WaveEvent()

        if self.stage == "salamander_flee":
            self.cutscene_timer -= dt
            if (self.salamander is not None and self.salamander.fled_done) or self.cutscene_timer <= 0.0:
                return self._finish_lower_vault()
            return WaveEvent()

        return WaveEvent()

    def spawn_sparring_dummy(self) -> bool:
        return False

    @property
    def objective_text(self) -> str:
        if self.peaceful:
            return "Иди направо ->"
        if self.stage == "armed_fight" and self.mourgarth is not None:
            return f"Моргарт ({self.mourgarth.hp}/500 HP)"
        if self.stage in ("masha_beam", "masha_amber"):
            return "Янтарная ловушка..."
        if self.stage in ("hecatoncheir_slam", "floor_fall"):
            return "Пол рушится!"
        if self.stage == "lower_wait":
            return "Осмотрись в нижнем зале..."
        if self.stage == "lower_ambush":
            r_hp = self.robot_plus.hp if (self.robot_plus and self.robot_plus.alive) else 0
            s_hp = self.salamander.hp if (self.salamander and self.salamander.hp > 0) else 0
            return f"Робот+ ({r_hp}) • Ящерица ({s_hp})"
        return "Уровень пройден!"


class CommunicationTowerDirector:
    """Level 15: Communication tower — Vertical & Horizontal floating TV-cube tower!
    - Spawns in the center at the highest point; descends via TV cubes to the bottom-right arena cluster.
    - Entering the bottom-right cluster summons the 250 HP holographic TV-Monster boss!
    - TV-Monster is 100% immune to ALL projectiles, teleports across cubes, and uses a TV remote to:
      * Play fire video on TV cubes (1 HP every 0.2s while standing on a burning cube!)
      * Trap hero inside the TV cube for 5.0 seconds!
      * Delete TV cubes for 12.5 seconds!
    - Defeating TV-Monster makes it crawl back into a TV cube!
    - Completing as Kira upgrades Kira to Level 4 (+20 HP, +5 atk, +5 bolts per crossbow = 20+20)!"""

    def __init__(self, level: LevelData, player: Player, backvit: Optional[BackvitNPC] = None, peaceful: bool = False) -> None:
        self.level = level
        self.player = player
        self.backvit = backvit
        self.peaceful = peaceful
        self.cubes: list[TvCube] = list(level.tv_cubes)
        self.boss: Optional[TvMonsterBoss] = None
        self.enemies: list = []
        self.stage = "explore"  # "peaceful_walk" | "explore" | "boss_fight" | "boss_crawl" | "finished"
        self.burn_tick_timer = 0.0
        self.phase_flash = 0.0
        self.exit_pipe_active = False
        self.last_remote_banner_cd = 0.0
        self.last_remote_tag = ""

    def active_platforms(self) -> list[Box]:
        # Overlap flush arena cubes by 3px on each side so `actor.py` edge margin never creates a seam gap!
        return [
            Box(c.x - (3.0 if c.is_arena else 0.0), c.y, c.w + (6.0 if c.is_arena else 0.0), 12.0)
            for c in self.cubes
            if c.is_active
        ]

    def start_level(self) -> WaveEvent:
        if self.backvit is not None:
            self.backvit.visible = False
        if self.peaceful:
            self.stage = "peaceful_walk"
            self.enemies = []
            return WaveEvent(
                banner_text="COMMUNICATION TOWER (МИРНЫЙ)",
                bark_text="",
            )
        self.stage = "explore"
        self.enemies = []
        return WaveEvent(
            banner_text="COMMUNICATION TOWER",
            bark_text=TOWER_INTRO_BARK,
        )

    def on_enemy_killed(self, enemy) -> None:
        pass

    def on_dialogue_finished(self) -> WaveEvent:
        if self.stage == "backvit_outro":
            self.stage = "finished"
            return WaveEvent(
                open_level_complete=True,
                play_victory_sfx=True,
            )
        return WaveEvent()

    def _finish_level(self) -> WaveEvent:
        self.stage = "backvit_outro"
        lu_text = ""
        if self.player.hero_id == "kira":
            lu_text = self.player.level_up_to_4()
        if self.backvit is not None:
            self.backvit.visible = True
            self.backvit.x = max(760.0, min(1210.0, self.player.x + 48.0))
            self.backvit.y = float(self.level.ground_y) - 38.0
            self.backvit.facing = -1
        return WaveEvent(
            dialogue_lines=list(TOWER_BACKVIT_SEA_DIALOGUE),
            dialogue_speaker="backvit",
            banner_text="ТВ-МОНСТР СКРЫЛСЯ В ТЕЛЕВИЗОРЕ!",
            level_up_text=lu_text,
        )

    def update(self, dt: float = 0.0, hold_interact: bool = False, interact_pressed: bool = False) -> WaveEvent:
        if self.phase_flash > 0.0:
            self.phase_flash = max(0.0, self.phase_flash - dt * 2.0)
        if self.last_remote_banner_cd > 0.0:
            self.last_remote_banner_cd = max(0.0, self.last_remote_banner_cd - dt)

        for cube in self.cubes:
            cube.update(dt)

        # Fire video burn damage: 1 HP every 0.2s while standing on ANY burning TV cube (checks BOTH P1 & P2)!
        burning_players: List[Player] = []
        for pl in _director_players(self):
            if pl.on_ground and not pl.is_tv_trapped:
                pb = pl.box
                for c in self.cubes:
                    if c.is_burning and (c.x - 4.0 <= pb.centerx <= c.x + c.w + 4.0) and abs(pb.bottom - c.y) <= 8.0:
                        burning_players.append(pl)
                        break
        if burning_players:
            self.burn_tick_timer += dt
            if self.burn_tick_timer >= 0.20:
                self.burn_tick_timer -= 0.20
                for pl in burning_players:
                    pl.take_damage(1, hit_side_override="top")
        else:
            self.burn_tick_timer = 0.0

        if self.peaceful:
            if self.stage != "finished" and any(pl.x >= 840.0 and pl.y >= 340.0 for pl in _director_players(self)):
                self.stage = "finished"
                return WaveEvent(open_level_complete=True, play_victory_sfx=True)
            return WaveEvent()

        # Trigger TV-Monster boss once ANY living player reaches the bottom-right TV cube cluster!
        if self.stage == "explore":
            if any(pl.x >= 720.0 and pl.y >= 330.0 for pl in _director_players(self)):
                self.stage = "boss_fight"
                self.boss = TvMonsterBoss(self.cubes, start_cube_idx=2)
                self.enemies = [self.boss]
                self.phase_flash = 0.75
                self.player.pending_sfx.append("tv_teleport")
                return WaveEvent(
                    banner_text="БОСС: ТВ-МОНСТР (250 HP)!",
                    bark_text=TOWER_BOSS_BARK,
                )
            return WaveEvent()

        if self.stage == "boss_fight" and self.boss is not None:
            if self.boss.state == "crawl_back":
                self.stage = "boss_crawl"
                self.phase_flash = 0.55
                # Clear fire/delete hazards once boss retreats!
                for c in self.cubes:
                    c.fire_timer = 0.0
                    c.deleted_timer = 0.0
                self.player.tv_trapped_timer = 0.0
                return WaveEvent(banner_text="ТВ-МОНСТР ЗАЛЕЗАЕТ В КУБ!")
            return WaveEvent()

        if self.stage == "boss_crawl":
            if self.boss is None or self.boss.crawl_done or self.boss.state == "gone":
                return self._finish_level()
            return WaveEvent()

        return WaveEvent()

    def spawn_sparring_dummy(self) -> bool:
        return False

    @property
    def objective_text(self) -> str:
        if self.peaceful:
            return "Спустись к нижним правым ТВ-кубам"
        if self.stage == "explore":
            return "Спустись вниз и направо к скоплению ТВ"
        if self.stage == "boss_fight" and self.boss is not None:
            return f"ТВ-Монстр ({self.boss.hp}/250 HP) • только ближний бой!"
        if self.stage == "boss_crawl":
            return "ТВ-Монстр уходит..."
        return "Башня пройдена!"


class FuelMineDirector:
    """Level 16: Fuel mine — Rebuilt 3-Zone Adventure (Art & Phil exclusive!):
    1. Surface (bright alpine castle): Crashed Morgart hover-aircraft on left (hold [E] to refuel),
       timber-framed mine entrance & sloping turquoise-rail Minecart descent on right ([E]).
    2. Panoramic Minecart Ride: Full-screen multi-layer parallax crystal mine shaft descent/ascent!
    3. Crystal Cavern: SUSPENDED mine platform over glowing crystal chasm (x=120..880, y=204) ->
       250 HP Crystal Scorpion boss + 5 Centipedes (10x weaker, clamped strictly on platform).
       Defeating Scorpion grants Art Lv.4 (+20 HP, +5 atk, Double Jump w/ 360 flip VFX!).
    4. Underground Miner Village: Real stone-and-timber cottages, glowing lantern garlands,
       crystal ore vein on right, 3 unique miners (Mira, Brom, Zik) + typical villagers ->
       2-stage interactive choice -> animated pickaxe mining cutscene w/ crystal sparks ->
       100 crystal fuel -> panoramic ride back up -> refuel aircraft -> Victory!"""

    def __init__(self, level: LevelData, player: Player, backvit: Optional[BackvitNPC] = None, peaceful: bool = False) -> None:
        self.level = level
        self.player = player
        self.backvit = backvit
        self.peaceful = peaceful
        self.prosperous_village = False
        self.exit_pipe_active = False

        self.zone = "surface"  # "surface" | "cavern" | "village"
        self.stage = "surface_explore"
        # Stages: surface_explore | ride_to_cavern | cavern_explore | scorpion_fight |
        #         cavern_cleared | ride_to_village | village_walk | village_greet |
        #         village_choice_1 | village_no_kill_talk | village_choice_2 |
        #         village_remember_talk | village_mining | village_mined_talk |
        #         village_return | ride_to_surface | refuel_aircraft | finished | defeated
        self.enemies: list = []
        self.scorpion: Optional[ScorpionBoss] = None
        self.scorpion_defeated = False
        self.fuel = 0  # Need 100 units of turquoise crystal fuel!
        self.refuel_progress = 0.0
        self.refuel_duration = 1.6
        self.aircraft_fueled = False
        self.takeoff_timer = 0.0
        self.takeoff_duration = 2.5
        self.aircraft_x = float(level.aircraft_box.x) if level.aircraft_box is not None else 118.0
        self.aircraft_y = float(level.aircraft_box.y) if level.aircraft_box is not None else float(level.ground_y - 38.0)
        self.cart_x = float(level.mine_cart_x or 874.0)
        self.cart_y = float(level.ground_y - 26.0)
        self.cart_angle = 0.0
        self.ride_timer = 0.0
        self.ride_duration = 4.6  # v0.16.1: smoother, slower scenic mine descent/ascent (0.85s rails + 3.75s panorama!)
        self.ride_phase1_dur = 0.85
        self.ride_panorama_active = False
        self.ride_panorama_t = 0.0
        self.ride_dir = 1  # +1 downhill into mine, -1 uphill to surface
        self.ride_label = ""
        self.mining_timer = 0.0
        self.mining_total = 6.6  # Full watchable mining cutscene: walk -> descend shaft -> swing pickaxes -> climb back!
        self.mining_fuel_collected = 0
        self.mining_camera_x: Optional[float] = None
        self._mine_clink_timer = 0.0
        self.mining_spark_events: list[tuple[float, float]] = []
        self.snap_camera_requested = False
        self.phase_flash = 0.0

        # Active zone physics
        # Cavern = TRUE SUSPENDED PLATFORM (x=120..880, y=204) over deep glowing crystal chasm!
        self.cavern_width = 1000
        self.cavern_ground_y = 204
        self.cavern_plat_min_x = 120
        self.cavern_plat_max_x = 880
        self.cavern_abyss_y = 264
        self.cavern_solids = [
            Box(self.cavern_plat_min_x, self.cavern_ground_y, self.cavern_plat_max_x - self.cavern_plat_min_x, 22),
        ]

        # Large weathered Underground Miner Village (size comparable to Level 11 Hidden Village!)
        # Right end (x=1780..2240) has real stepped wooden shaft stairs descending into the crystal mining pit!
        self.village_width = 2240
        self.village_ground_y = 206
        self.village_shaft_start_x = 1780.0
        self.village_shaft_bottom_x = 1950.0
        self.village_shaft_depth = 30.0
        self.village_vein_x = 2075.0
        pit_y = int(self.village_ground_y + self.village_shaft_depth)
        shaft_steps: list[Box] = []
        steps_n = 10
        for s in range(steps_n):
            sx0 = self.village_shaft_start_x + (self.village_shaft_bottom_x - self.village_shaft_start_x) * (s / steps_n)
            sx1 = self.village_shaft_start_x + (self.village_shaft_bottom_x - self.village_shaft_start_x) * ((s + 1) / steps_n)
            sy0 = self.village_ground_y + self.village_shaft_depth * (s / steps_n)
            shaft_steps.append(Box(sx0, sy0, max(2.0, sx1 - sx0 + 1.0), 270.0 - sy0))
        self.village_solids = [
            Box(0, self.village_ground_y, self.village_shaft_start_x, 270 - self.village_ground_y),
            *shaft_steps,
            Box(self.village_shaft_bottom_x, pit_y, self.village_width - self.village_shaft_bottom_x, 270 - pit_y),
            Box(0, 0, 14, 270),
            Box(self.village_width - 14, 0, 14, 270),
        ]

        # 11 Underground Village Residents with lively daily routines (walking, hauling crystals, tinkering, chatting!)
        self.miners: list[MinerActor] = [
            MinerActor("typical", "Шахтёр", 330.0, 330.0, mine_x=1966.0, facing=1, state="walk", phase=0.4, goes_to_mine=False, patrol_min=235.0, patrol_max=495.0, idle_role="patrol", act_timer=2.6, walk_speed=28.0),
            MinerActor("typical", "Шахтёр", 545.0, 545.0, mine_x=1982.0, facing=-1, state="walk", carrying=True, phase=1.7, goes_to_mine=False, patrol_min=430.0, patrol_max=695.0, idle_role="haul", act_timer=3.2, walk_speed=24.0),
            MinerActor("typical", "Шахтёр", 745.0, 745.0, mine_x=1990.0, facing=1, state="mine", phase=2.4, goes_to_mine=False, patrol_min=710.0, patrol_max=820.0, idle_role="tinker", act_timer=2.2, walk_speed=22.0),
            MinerActor("mira", "Мира", 996.0, 996.0, mine_x=1982.0, facing=1, state="walk", phase=0.0, goes_to_mine=True, patrol_min=955.0, patrol_max=1040.0, idle_role="chat", act_timer=1.8, walk_speed=24.0),
            MinerActor("brom", "Бром", 1054.0, 1054.0, mine_x=2010.0, facing=-1, state="idle", phase=1.1, goes_to_mine=True, patrol_min=1020.0, patrol_max=1095.0, idle_role="chat", act_timer=2.4, walk_speed=22.0),
            MinerActor("zik", "Зик", 1112.0, 1112.0, mine_x=2038.0, facing=-1, state="walk", phase=2.3, goes_to_mine=True, patrol_min=1075.0, patrol_max=1165.0, idle_role="patrol", act_timer=2.0, walk_speed=30.0),
            MinerActor("elder", "Староста", 1188.0, 1188.0, mine_x=1960.0, facing=-1, state="walk", phase=1.8, goes_to_mine=False, patrol_min=1145.0, patrol_max=1275.0, idle_role="patrol", act_timer=2.9, walk_speed=18.0),
            MinerActor("typical", "Шахтёр", 1290.0, 1290.0, mine_x=2000.0, facing=1, state="walk", carrying=True, phase=0.7, goes_to_mine=True, patrol_min=1220.0, patrol_max=1450.0, idle_role="haul", act_timer=3.4, walk_speed=26.0),
            MinerActor("typical", "Шахтёр", 1425.0, 1425.0, mine_x=2026.0, facing=-1, state="mine", phase=2.9, goes_to_mine=True, patrol_min=1380.0, patrol_max=1485.0, idle_role="tinker", act_timer=2.5, walk_speed=24.0),
            MinerActor("typical", "Шахтёр", 1560.0, 1560.0, mine_x=2054.0, facing=-1, state="walk", phase=1.3, goes_to_mine=True, patrol_min=1460.0, patrol_max=1680.0, idle_role="patrol", act_timer=2.7, walk_speed=30.0),
            MinerActor("typical", "Шахтёр", 1700.0, 1700.0, mine_x=1972.0, facing=1, state="mine", phase=2.1, goes_to_mine=False, patrol_min=1640.0, patrol_max=1745.0, idle_role="tinker", act_timer=2.1, walk_speed=22.0),
        ]

    @property
    def is_riding(self) -> bool:
        return self.stage in ("ride_to_cavern", "ride_to_village", "ride_to_surface")

    def active_solids(self) -> list[Box]:
        if self.zone == "cavern":
            return self.cavern_solids
        if self.zone == "village":
            return self.village_solids
        return self.level.solids

    def active_world_width(self) -> int:
        if self.zone == "cavern":
            return self.cavern_width
        if self.zone == "village":
            return self.village_width
        return self.level.width

    def active_ground_y(self) -> int:
        if self.zone == "cavern":
            return self.cavern_ground_y
        if self.zone == "village":
            return self.village_ground_y
        return self.level.ground_y

    def is_near_aircraft(self) -> bool:
        if self.zone != "surface" or self.level.aircraft_box is None:
            return False
        ab = self.level.aircraft_box
        return any(abs(pl.box.centerx - ab.centerx) <= 58.0 for pl in _director_players(self))

    def is_near_cart(self) -> bool:
        if self.zone == "surface":
            return any(abs(pl.box.centerx - (self.cart_x + 24.0)) <= 60.0 for pl in _director_players(self))
        if self.zone == "cavern" and self.stage == "cavern_cleared":
            return any(abs(pl.box.centerx - (self.cart_x + 24.0)) <= 64.0 for pl in _director_players(self))
        if self.zone == "village" and self.stage == "village_return":
            return any(abs(pl.box.centerx - (self.cart_x + 24.0)) <= 64.0 for pl in _director_players(self))
        return False

    def start_level(self) -> WaveEvent:
        if self.backvit is not None:
            self.backvit.visible = False
        if self.peaceful:
            self.scorpion_defeated = True
            self.stage = "surface_explore"
            return WaveEvent(
                banner_text="FUEL MINE (МИРНЫЙ)",
                bark_text="",
            )
        self.stage = "surface_explore"
        return WaveEvent(
            banner_text="FUEL MINE",
            bark_text=MINE_INTRO_BARK,
        )

    def on_enemy_killed(self, enemy) -> None:
        pass

    def _start_mining_cutscene(self) -> WaveEvent:
        self.stage = "village_mining"
        self.mining_timer = self.mining_total
        self.mining_fuel_collected = 0
        self.mining_camera_x = self.player.box.centerx
        self._mine_clink_timer = 0.0
        self.mining_spark_events.clear()
        for m in self.miners:
            m.carrying = False
            m.y_offset = 0.0
            if m.goes_to_mine:
                m.state = "walk"
                m.facing = 1
            else:
                m.state = "idle"
                m.facing = 1
        return WaveEvent(banner_text="ШАХТЁРЫ СПУСКАЮТСЯ В ЗАБОЙ ЗА ТОПЛИВОМ...")

    def on_dialogue_finished(self) -> WaveEvent:
        if self.stage == "village_greet":
            self.stage = "village_choice_1"
            return WaveEvent(
                choice_prompt=(
                    "ЧТО СКАЗАТЬ ЖИТЕЛЯМ ДЕРЕВНИ?",
                    "Сказать, что победил монстра",
                    "Сказать, что НЕ победил монстра",
                )
            )
        if self.stage == "village_no_kill_talk":
            self.stage = "village_choice_2"
            return WaveEvent(
                choice_prompt=(
                    "ЖИТЕЛИ ПРОЩАЮТСЯ...",
                    "Извиниться и сказать, что вспомнил — победил монстра!",
                    "Тоже попрощаться (поражение)",
                )
            )
        if self.stage == "village_remember_talk":
            return self._start_mining_cutscene()
        if self.stage == "village_mined_talk":
            self.fuel = 100
            self.stage = "village_return"
            self.player.pending_sfx.append("crystal_chime")
            for m in self.miners:
                m.carrying = False
                m.state = "idle"
                m.facing = -1
            return WaveEvent(
                banner_text="ПОЛУЧЕНО 100 ЕД. БИРЮЗОВОГО ТОПЛИВА!",
                bark_text="",
            )
        return WaveEvent()

    def on_choice_selected(self, idx: int) -> WaveEvent:
        if self.stage == "village_choice_1":
            if idx == 0:
                return self._start_mining_cutscene()
            self.stage = "village_no_kill_talk"
            return WaveEvent(
                dialogue_lines=list(MINE_VILLAGE_NO_KILL_DIALOGUE),
                dialogue_speaker="miner",
            )
        if self.stage == "village_choice_2":
            if idx == 0:
                self.stage = "village_remember_talk"
                return WaveEvent(
                    dialogue_lines=list(MINE_VILLAGE_REMEMBERED_DIALOGUE),
                    dialogue_speaker="miner",
                )
            self.stage = "defeated"
            return WaveEvent(
                force_defeat=True,
                banner_text="ПРОЩАНИЕ БЕЗ ТОПЛИВА — ПОРАЖЕНИЕ!",
            )
        return WaveEvent()

    def _begin_ride(self, target_stage: str) -> WaveEvent:
        self.stage = target_stage
        self.ride_timer = self.ride_duration
        self.ride_panorama_active = False
        self.ride_panorama_t = 0.0
        self.cart_angle = 0.0
        if target_stage == "ride_to_cavern":
            self.ride_dir = 1
            self.ride_label = "СПУСК В КРИСТАЛЬНУЮ ШАХТУ"
            self.player.facing = 1
        elif target_stage == "ride_to_village":
            self.ride_dir = 1
            self.ride_label = "СПУСК В ПОДЗЕМНУЮ ДЕРЕВНЮ"
            self.player.facing = 1
        else:
            self.ride_dir = -1
            self.ride_label = "ПОДЪЁМ НА ПОВЕРХНОСТЬ (100 ТОПЛИВА)"
            self.player.facing = -1
        self.phase_flash = 0.32
        self.player.vx = 0.0
        self.player.vy = 0.0
        self.player.pending_sfx.append("cart_ride")
        return WaveEvent()

    def update(self, dt: float = 0.0, hold_interact: bool = False, interact_pressed: bool = False) -> WaveEvent:
        if self.phase_flash > 0.0:
            self.phase_flash = max(0.0, self.phase_flash - dt * 1.8)
        self.mining_spark_events.clear()

        # --- 2-Phase Panoramic Minecart Rides ---
        if self.stage == "ride_to_cavern":
            self.ride_timer -= dt
            elapsed = self.ride_duration - max(0.0, self.ride_timer)
            if elapsed < self.ride_phase1_dur:
                # Phase 1: Roll smoothly along the sloping surface rails straight INTO the dark open mine tunnel!
                p = elapsed / self.ride_phase1_dur
                self.ride_panorama_active = False
                self.cart_x = 874.0 + 184.0 * p
                self.cart_y = float(self.level.ground_y - 26.0) + 32.0 * (p ** 1.15)
                self.cart_angle = -11.0 * min(1.0, p * 1.4)
                self.player.x = self.cart_x + 15.0
                self.player.y = self.cart_y - 16.0
            else:
                # Phase 2: Full-screen Panoramic Crystal Mine Shaft Ride!
                if not self.ride_panorama_active:
                    self.ride_panorama_active = True
                    self.phase_flash = 0.45
                self.ride_panorama_t = min(1.0, (elapsed - self.ride_phase1_dur) / max(0.1, self.ride_duration - self.ride_phase1_dur))
            if self.ride_timer <= 0.0:
                self.ride_panorama_active = False
                self.cart_angle = 0.0
                self.zone = "cavern"
                self.cart_x = 128.0
                self.cart_y = float(self.cavern_ground_y - 26.0)
                self.player.x = 192.0
                self.player.y = float(self.cavern_ground_y - self.player.h)
                self.player.vx = 0.0
                self.player.vy = 0.0
                self.player.facing = 1
                _sync_p2_beside_p1(self, -24.0)
                self.snap_camera_requested = True
                self.phase_flash = 0.55
                if self.peaceful or self.scorpion_defeated:
                    self.stage = "cavern_cleared"
                    self.cart_x = 816.0
                    self.cart_y = float(self.cavern_ground_y - 26.0)
                    return WaveEvent(banner_text="ПЕЩЕРА КРИСТАЛЛОВ — ПУТЬ СВОБОДЕН")
                self.stage = "cavern_explore"
                return WaveEvent(
                    banner_text="ОСТАНОВКА 1: ПОДВЕСНАЯ ПЛАТФОРМА",
                    bark_text="",
                )
            return WaveEvent()

        if self.stage == "ride_to_village":
            self.ride_timer -= dt
            elapsed = self.ride_duration - max(0.0, self.ride_timer)
            if elapsed < self.ride_phase1_dur:
                # Phase 1: Roll smoothly off the right cavern platform down the sloping turquoise rail trestle!
                p = elapsed / self.ride_phase1_dur
                self.ride_panorama_active = False
                self.cart_x = 816.0 + 165.0 * p
                self.cart_y = float(self.cavern_ground_y - 26.0) + 48.0 * (p ** 1.1)
                self.cart_angle = -15.0 * min(1.0, p * 1.4)
                self.player.x = self.cart_x + 15.0
                self.player.y = self.cart_y - 16.0
            else:
                if not self.ride_panorama_active:
                    self.ride_panorama_active = True
                    self.phase_flash = 0.45
                self.ride_panorama_t = min(1.0, (elapsed - self.ride_phase1_dur) / max(0.1, self.ride_duration - self.ride_phase1_dur))
            if self.ride_timer <= 0.0:
                self.ride_panorama_active = False
                self.cart_angle = 0.0
                self.zone = "village"
                self.cart_x = 114.0
                self.cart_y = float(self.village_ground_y - 26.0)
                self.player.x = 186.0
                self.player.y = float(self.village_ground_y - self.player.h)
                self.player.vx = 0.0
                self.player.vy = 0.0
                self.player.facing = 1
                _sync_p2_beside_p1(self, -24.0)
                self.snap_camera_requested = True
                self.phase_flash = 0.55
                self.stage = "village_walk"
                return WaveEvent(
                    banner_text="ПОДЗЕМНАЯ ДЕРЕВУШКА ШАХТЁРОВ",
                    bark_text="",
                )
            return WaveEvent()

        if self.stage == "ride_to_surface":
            self.ride_timer -= dt
            elapsed = self.ride_duration - max(0.0, self.ride_timer)
            if elapsed < self.ride_phase1_dur:
                # Phase 1: Roll up the left village station ramp along the rising turquoise rails!
                p = elapsed / self.ride_phase1_dur
                self.ride_panorama_active = False
                self.cart_x = 114.0 - 134.0 * p
                self.cart_y = float(self.village_ground_y - 26.0) - 44.0 * (p ** 1.1)
                self.cart_angle = -16.0 * min(1.0, p * 1.4)
                self.player.x = self.cart_x + 15.0
                self.player.y = self.cart_y - 16.0
            else:
                if not self.ride_panorama_active:
                    self.ride_panorama_active = True
                    self.phase_flash = 0.45
                self.ride_panorama_t = min(1.0, (elapsed - self.ride_phase1_dur) / max(0.1, self.ride_duration - self.ride_phase1_dur))
            if self.ride_timer <= 0.0:
                self.ride_panorama_active = False
                self.cart_angle = 0.0
                self.zone = "surface"
                self.cart_x = float(self.level.mine_cart_x or 874.0)
                self.cart_y = float(self.level.ground_y - 26.0)
                self.player.x = self.cart_x - 38.0
                self.player.y = float(self.level.ground_y - self.player.h)
                self.player.vx = 0.0
                self.player.vy = 0.0
                self.player.facing = -1
                _sync_p2_beside_p1(self, -24.0)
                self.snap_camera_requested = True
                self.phase_flash = 0.55
                self.stage = "refuel_aircraft"
                return WaveEvent(
                    banner_text="ПОВЕРХНОСТЬ — ЗАПРАВЬ ЛЕТАЮЩИЙ АППАРАТ!",
                    bark_text="",
                )
            return WaveEvent()

        # --- Zone 1: Surface ---
        if self.zone == "surface":
            if self.stage == "surface_explore":
                if self.is_near_aircraft() and (interact_pressed or hold_interact):
                    if self.fuel < 100 and interact_pressed:
                        self.player.pending_sfx.append("shield_block")
                        return WaveEvent(bark_text=MINE_NO_FUEL_BARK)
                if self.is_near_cart() and interact_pressed:
                    return self._begin_ride("ride_to_cavern")
                return WaveEvent()

            if self.stage == "refuel_aircraft":
                if self.is_near_aircraft() and hold_interact and self.fuel >= 100:
                    self.refuel_progress = min(1.0, self.refuel_progress + dt / self.refuel_duration)
                    if self.refuel_progress >= 1.0:
                        self.aircraft_fueled = True
                        self.stage = "takeoff_outro"
                        self.takeoff_timer = self.takeoff_duration
                        if self.level.aircraft_box is not None:
                            self.aircraft_x = float(self.level.aircraft_box.x)
                            self.aircraft_y = float(self.level.aircraft_box.y)
                        self.player.facing = -1
                        self.player.vx = 0.0
                        self.player.vy = 0.0
                        self.player.pending_sfx.append("crystal_chime")
                        self.player.pending_sfx.append("aircraft_fly")
                        return WaveEvent(banner_text="АППАРАТ ЗАПРАВЛЕН! ВЗЛЕТАЕМ НА ОСТРОВ!")
                return WaveEvent()

            if self.stage == "takeoff_outro":
                # v0.17.0: Hero boards the fueled hover-aircraft, lifts off into the sky, and flies AWAY TO THE LEFT!
                self.takeoff_timer -= dt
                elapsed = self.takeoff_duration - max(0.0, self.takeoff_timer)
                if elapsed < 0.85:
                    # Lift cleanly vertically off the ground
                    p = elapsed / 0.85
                    base_y = float(self.level.aircraft_box.y) if self.level.aircraft_box is not None else float(self.level.ground_y - 38.0)
                    self.aircraft_y = base_y - 76.0 * (p ** 1.2)
                else:
                    # Bank left & fly swiftly off the left edge of the screen across the sea!
                    self.aircraft_x -= 240.0 * dt
                    self.aircraft_y -= 26.0 * dt
                self.player.x = self.aircraft_x + 28.0
                self.player.y = self.aircraft_y - 8.0
                if self.takeoff_timer <= 0.0:
                    self.stage = "finished"
                    return WaveEvent(
                        banner_text="КУРС НА КРАЙ КАРТЫ!",
                        open_level_complete=True,
                        play_victory_sfx=True,
                    )
                return WaveEvent()

        # --- Zone 2: Crystal Cavern (Suspended Platform over Chasm!) ---
        if self.zone == "cavern":
            if self.stage == "cavern_explore":
                if any(pl.x >= 248.0 for pl in _director_players(self)):
                    self.stage = "scorpion_fight"
                    self.scorpion = ScorpionBoss(
                        612.0,
                        float(self.cavern_ground_y),
                        plat_min_x=float(self.cavern_plat_min_x + 12),
                        plat_max_x=float(self.cavern_plat_max_x - 12),
                    )
                    self.enemies = [self.scorpion]
                    self.phase_flash = 0.6
                    self.player.pending_sfx.append("karkinos_roar")
                    return WaveEvent(
                        banner_text="БОСС: БИРЮЗОВЫЙ СКОРПИОН (250 HP)!",
                        bark_text=MINE_SCORPION_BARK,
                    )
                return WaveEvent()

            if self.stage == "scorpion_fight" and self.scorpion is not None:
                if self.scorpion.pending_spawns:
                    self.enemies.extend(self.scorpion.pending_spawns)
                    self.scorpion.pending_spawns.clear()
                self.scorpion.minions_alive = sum(1 for e in self.enemies if isinstance(e, CentipedeEnemy) and e.alive)
                self.enemies = [e for e in self.enemies if e.alive or getattr(e, "death_timer", 0.0) > 0.0]

                if not self.scorpion.alive and self.scorpion.death_timer <= 0.0:
                    for e in self.enemies:
                        if isinstance(e, CentipedeEnemy) and e.alive:
                            e.force_die()
                    self.enemies = []
                    self.scorpion_defeated = True
                    self.stage = "cavern_cleared"
                    # Park the minecart at the right descending rail trestle so the hero rides DOWN to the village!
                    self.cart_x = 816.0
                    self.cart_y = float(self.cavern_ground_y - 26.0)
                    lu_text = self.player.level_up_to_4() if self.player.hero_id == "art" else ""
                    return WaveEvent(
                        banner_text="СКОРПИОН ПОВЕРЖЕН! ВАГОНЕТКА СПРАВА [E]!",
                        bark_text="",
                        level_up_text=lu_text,
                        play_victory_sfx=True,
                    )
                return WaveEvent()

            if self.stage == "cavern_cleared":
                if self.is_near_cart() and interact_pressed:
                    return self._begin_ride("ride_to_village")
                return WaveEvent()

        # --- Zone 3: Underground Miner Village ---
        if self.zone == "village":
            # Keep villagers genuinely ALIVE (walking between houses, hauling crystals, tinkering w/ pickaxes, chatting)!
            if self.stage in ("village_walk", "village_return"):
                for m in self.miners:
                    m.act_timer -= dt
                    if m.state == "walk":
                        m.x += m.facing * m.walk_speed * dt
                        if m.x <= m.patrol_min:
                            m.x = m.patrol_min
                            m.facing = 1
                            m.state = "mine" if m.idle_role == "tinker" else "idle"
                            m.act_timer = 1.4 + (m.phase % 1.4)
                        elif m.x >= m.patrol_max:
                            m.x = m.patrol_max
                            m.facing = -1
                            m.state = "mine" if m.idle_role == "tinker" else "idle"
                            m.act_timer = 1.4 + (m.phase % 1.4)
                        elif m.act_timer <= 0.0:
                            m.state = "mine" if m.idle_role == "tinker" else "idle"
                            m.act_timer = 1.3 + (m.phase % 1.6)
                    elif m.state == "mine":
                        if m.act_timer <= 0.0:
                            m.state = "walk"
                            m.facing = -m.facing if m.facing != 0 else 1
                            m.act_timer = 1.8 + (m.phase % 1.5)
                    else:
                        if m.act_timer <= 0.0:
                            if m.idle_role == "tinker":
                                m.state = "mine"
                                m.act_timer = 1.9 + (m.phase % 1.2)
                            else:
                                m.state = "walk"
                                if m.x <= m.patrol_min + 8.0:
                                    m.facing = 1
                                elif m.x >= m.patrol_max - 8.0:
                                    m.facing = -1
                                else:
                                    m.facing = -m.facing if m.facing != 0 else 1
                                m.act_timer = 2.0 + (m.phase % 1.8)
                    if m.idle_role == "haul":
                        m.carrying = (m.facing > 0)

            if self.stage == "village_walk":
                if any(pl.x >= 910.0 for pl in _director_players(self)):
                    self.stage = "village_greet"
                    # Key villagers notice the hero & turn toward them to talk!
                    for m in self.miners:
                        if abs(m.x - self.player.x) <= 260.0:
                            m.state = "idle"
                            m.facing = -1 if m.x >= self.player.x else 1
                    return WaveEvent(
                        dialogue_lines=list(MINE_VILLAGE_GREET_DIALOGUE),
                        dialogue_speaker="miner",
                    )
                return WaveEvent()

            if self.stage == "village_mining":
                self.mining_timer -= dt
                elapsed = self.mining_total - max(0.0, self.mining_timer)
                working = [m for m in self.miners if m.goes_to_mine]

                def _shaft_y_for_x(mx: float) -> float:
                    if mx <= self.village_shaft_start_x:
                        return 0.0
                    if mx >= self.village_shaft_bottom_x:
                        return self.village_shaft_depth
                    u = (mx - self.village_shaft_start_x) / max(1.0, self.village_shaft_bottom_x - self.village_shaft_start_x)
                    return self.village_shaft_depth * u

                if elapsed < 2.2:
                    # Phase A: Walk right through the village & visibly descend the sloped wooden shaft into the crystal pit!
                    for m in working:
                        m.facing = 1
                        if m.x < m.mine_x:
                            m.state = "walk"
                            m.x = min(m.mine_x, m.x + 480.0 * dt)
                        else:
                            m.state = "mine"
                        m.y_offset = _shaft_y_for_x(m.x)
                    # Smoothly pan camera right alongside the descending mining crew!
                    lead_x = sum(m.x for m in working) / max(1, len(working))
                    self.mining_camera_x = lead_x + 42.0
                elif elapsed < 4.7:
                    # Phase B: Down inside the shaft pit — swing pickaxes into the glowing turquoise vein w/ sparks & clinks!
                    frac = (elapsed - 2.2) / 2.5
                    self.mining_fuel_collected = min(100, int(frac * 100))
                    self._mine_clink_timer -= dt
                    if self._mine_clink_timer <= 0.0:
                        self._mine_clink_timer = 0.24
                        self.player.pending_sfx.append("pickaxe_clink")
                        vy = float(self.village_ground_y + self.village_shaft_depth)
                        self.mining_spark_events.append((self.village_vein_x - 8.0, vy - 24.0))
                        self.mining_spark_events.append((self.village_vein_x + 22.0, vy - 36.0))
                    for m in working:
                        m.facing = 1
                        if m.x < m.mine_x - 2.0:
                            m.state = "walk"
                            m.x = min(m.mine_x, m.x + 480.0 * dt)
                        else:
                            m.state = "mine"
                        m.y_offset = _shaft_y_for_x(m.x)
                    self.mining_camera_x = self.village_vein_x - 65.0
                else:
                    # Phase C: Hoist glowing crystal ore bundles, climb back UP out of the shaft & return to hero!
                    self.mining_fuel_collected = 100
                    for m in working:
                        m.carrying = True
                        m.facing = -1
                        if m.x > m.home_x:
                            m.state = "walk"
                            m.x = max(m.home_x, m.x - 560.0 * dt)
                        else:
                            m.state = "idle"
                        m.y_offset = _shaft_y_for_x(m.x)
                    lead_x = sum(m.x for m in working) / max(1, len(working))
                    self.mining_camera_x = lead_x - 20.0

                if self.mining_timer <= 0.0:
                    self.mining_camera_x = None
                    for m in self.miners:
                        m.x = m.home_x
                        m.y_offset = 0.0
                        m.state = "idle"
                        m.facing = -1
                        m.carrying = m.goes_to_mine
                    self.stage = "village_mined_talk"
                    self.player.pending_sfx.append("crystal_chime")
                    return WaveEvent(
                        dialogue_lines=list(MINE_VILLAGE_MINED_DIALOGUE),
                        dialogue_speaker="miner",
                    )
                return WaveEvent()

            if self.stage == "village_return":
                if self.is_near_cart() and interact_pressed:
                    return self._begin_ride("ride_to_surface")
                return WaveEvent()

        return WaveEvent()

    def spawn_sparring_dummy(self) -> bool:
        return False

    @property
    def objective_text(self) -> str:
        if self.stage == "surface_explore":
            return "Спустись в шахту справа на вагонетке [E]"
        if self.stage in ("ride_to_cavern", "ride_to_village", "ride_to_surface"):
            return "Едем по бирюзовым рельсам..."
        if self.stage == "cavern_explore":
            return "Осмотри сгусток бирюзовых кристаллов ->"
        if self.stage == "scorpion_fight" and self.scorpion is not None:
            return f"Бирюзовый скорпион ({self.scorpion.hp}/250 HP)"
        if self.stage == "cavern_cleared":
            return "Садись в вагонетку справа [E] -> в подземную деревню"
        if self.stage in ("village_walk", "village_greet", "village_choice_1", "village_choice_2"):
            return "Поговори с жителями подземной деревни"
        if self.stage == "village_mining":
            return f"Шахтёры добывают топливо в забое ({self.mining_fuel_collected}/100)..."
        if self.stage == "village_return":
            return "Топливо: 100/100 • Вагонетка слева [E]"
        if self.stage == "refuel_aircraft":
            pct = int(self.refuel_progress * 100)
            return f"Заправь аппарат слева (зажми [E]: {pct}%)"
        if self.stage == "takeoff_outro":
            return "Взлетаем на летающем аппарате налево..."
        return "Уровень пройден!"


class EdgeOfMapDirector:
    """Level 17: The edge of the map — High-seas flight arrival -> Scrap & Treasure Island ->
    500 HP Trash Monster Boss (wheel-charge, 25 machine-gun fireballs blocked by covers, weapon magnet claw!) ->
    Boss collapses into its round cockpit cabin -> Chupacabra emerges, demands Creep, and flees! (NO Kira!)"""

    def __init__(self, level: LevelData, player: Player, backvit: Optional[BackvitNPC] = None, peaceful: bool = False) -> None:
        self.level = level
        self.player = player
        self.backvit = backvit
        self.peaceful = peaceful
        self.prosperous_village = False
        self.exit_pipe_active = False

        self.stage = "fly_in"  # fly_in | explore | boss_fight | chupa_emerge | chupa_talk | chupa_flee | finished
        self.fly_timer = 2.6
        self.fly_duration = 2.6
        self.aircraft_x = -64.0
        self.aircraft_y = 62.0
        self.aircraft_parked_x = 152.0
        self.aircraft_parked_y = float(level.ground_y - 38.0)
        self.explore_timer = 2.8

        self.enemies: list = []
        self.boss: Optional[TrashMonsterBoss] = None
        self.boss_fireballs: list[TrashFireball] = []
        self.cover_hit_events: list[tuple[float, float]] = []
        self.cabin_visible = False
        self.cabin_open = False
        self.cabin_x = 820.0
        self.cabin_y = float(level.ground_y)
        self.chupa = ChupacabraActor(x=840.0, y=float(level.ground_y - 30.0))
        self.chupa.state = "hidden"
        self.chupa_timer = 0.0
        self.chupa_has_creep = False
        self.phase_flash = 0.0

    @property
    def is_flying_in(self) -> bool:
        return self.stage == "fly_in"

    def start_level(self) -> WaveEvent:
        if self.backvit is not None:
            self.backvit.visible = False
        self.stage = "fly_in"
        self.fly_timer = self.fly_duration
        self.aircraft_x = -60.0
        self.aircraft_y = 58.0
        self.player.facing = 1
        self.player.pending_sfx.append("aircraft_fly")
        return WaveEvent(
            banner_text="THE EDGE OF THE MAP",
            bark_text="",
        )

    def on_enemy_killed(self, enemy) -> None:
        pass

    def on_dialogue_finished(self) -> WaveEvent:
        if self.stage == "chupa_talk":
            if self.player.hero_id == "kira":
                # Chupacabra rushes straight to Kira, snatches Creep right off her shoulder, and flees with Creep!
                self.stage = "chupa_grab"
                self.chupa.state = "run"
                self.chupa.facing = -1 if self.player.box.centerx < self.chupa.x else 1
                self.chupa_timer = 1.6
                return WaveEvent(bark_text="")
            self.stage = "chupa_flee"
            self.chupa.facing = 1
            self.chupa.state = "run"
            self.chupa_timer = 1.45
            return WaveEvent(bark_text="")
        return WaveEvent()

    def update(self, dt: float = 0.0, hold_interact: bool = False, interact_pressed: bool = False) -> WaveEvent:
        if self.phase_flash > 0.0:
            self.phase_flash = max(0.0, self.phase_flash - dt * 1.8)
        self.cover_hit_events.clear()

        if self.stage == "fly_in":
            # Begin level mid-flight over the sea -> island appears on the right -> touch down smoothly on left shore!
            self.fly_timer -= dt
            t = max(0.0, min(1.0, 1.0 - max(0.0, self.fly_timer) / max(0.01, self.fly_duration)))
            ease = 1.0 - (1.0 - t) ** 2
            self.aircraft_x = -48.0 + (self.aircraft_parked_x + 48.0) * ease
            self.aircraft_y = 54.0 + (self.aircraft_parked_y - 54.0) * (t ** 1.35)
            self.player.x = self.aircraft_x + 28.0
            self.player.y = self.aircraft_y - 6.0
            self.player.vx = 0.0
            self.player.vy = 0.0
            if self.fly_timer <= 0.0:
                self.aircraft_x = self.aircraft_parked_x
                self.aircraft_y = self.aircraft_parked_y
                self.player.x = self.aircraft_parked_x + 76.0
                self.player.y = float(self.level.ground_y - self.player.h)
                self.player.facing = 1
                if self.peaceful:
                    self.stage = "finished"
                    return WaveEvent(
                        banner_text="ОСТРОВ ОСМОТРЕН (МИРНЫЙ РЕЖИМ)",
                        open_level_complete=True,
                        play_victory_sfx=True,
                    )
                self.stage = "explore"
                self.explore_timer = 2.8
                return WaveEvent(bark_text=JUNK_INTRO_BARK)
            return WaveEvent()

        if self.stage == "explore":
            self.explore_timer -= dt
            if self.explore_timer <= 0.0 or self.player.x >= 460.0:
                self.stage = "boss_fight"
                self.boss = TrashMonsterBoss(
                    840.0,
                    float(self.level.ground_y),
                    plat_min_x=150.0,
                    plat_max_x=1216.0,
                )
                self.enemies = [self.boss]
                self.phase_flash = 0.65
                self.player.pending_sfx.append("karkinos_roar")
                return WaveEvent(
                    banner_text="БОСС: МУСОРОМОНСТР (250 HP)!",
                    bark_text=JUNK_BOSS_BARK,
                )
            return WaveEvent()

        if self.stage == "boss_fight" and self.boss is not None:
            if self.boss.pending_fireballs:
                self.boss_fireballs.extend(self.boss.pending_fireballs)
                self.boss.pending_fireballs.clear()
            # Update active Trash Monster machine-gun fireballs & check cover barricade collisions!
            for fb in self.boss_fireballs:
                if not fb.alive:
                    continue
                fb.x += fb.vx * dt
                fb.y += fb.vy * dt
                fb.life -= dt
                if fb.life <= 0.0 or fb.x < -20 or fb.x > self.level.width + 20:
                    fb.alive = False
                    continue
                # Cover barricades on Level 17 only block fireballs when a player actively CROUCHES ([S]) behind them!
                # (Resolved in GameplayScene so standing players still take hits over the low barricade lip.)
            self.boss_fireballs = [fb for fb in self.boss_fireballs if fb.alive]

            if self.boss.state == "collapsed":
                # Boss fully collapsed -> leave broken round head-cabin & have Chupacabra climb out!
                self.boss_fireballs.clear()
                self.player.restore_weapon()
                self.cabin_visible = True
                self.cabin_open = False
                self.cabin_x = self.boss.box.centerx
                self.cabin_y = float(self.level.ground_y)
                self.enemies = []
                self.stage = "chupa_emerge"
                self.chupa_timer = 2.0
                self.chupa.x = self.cabin_x - 10.0
                self.chupa.y = self.cabin_y - 32.0
                self.chupa.facing = -1 if self.player.box.centerx < self.cabin_x else 1
                self.chupa.state = "hidden"
                return WaveEvent(banner_text="МУСОРОМОНСТР РАЗВАЛИЛСЯ! КТО ВНУТРИ КАБИНЫ?!")
            return WaveEvent()

        if self.stage == "chupa_emerge":
            self.chupa_timer -= dt
            if self.chupa_timer <= 1.25 and not self.cabin_open:
                self.cabin_open = True
                self.chupa.state = "idle"
                self.player.pending_sfx.append("jump")
            if self.cabin_open:
                # Chupacabra hops cleanly out of the round cockpit hatch onto the island!
                p = 1.0 - max(0.0, self.chupa_timer / 0.85)
                self.chupa.y = (self.cabin_y - 44.0) - math.sin(p * math.pi) * 26.0 + p * 14.0
                self.chupa.x = self.cabin_x - 10.0 + (34.0 * p)
            if self.chupa_timer <= 0.0:
                self.chupa.y = self.cabin_y - 30.0
                self.chupa.facing = -1 if self.player.box.centerx < self.chupa.x else 1
                if self.player.hero_id == "kira":
                    self.stage = "chupa_talk"
                    return WaveEvent(
                        dialogue_lines=list(JUNK_CHUPA_ULTIMATUM_DIALOGUE),
                        dialogue_speaker="chupa",
                    )
                # For non-Kira heroes: no Creep dialogue — Chupacabra simply flees!
                self.stage = "chupa_flee"
                self.chupa.facing = 1
                self.chupa.state = "run"
                self.chupa_timer = 1.35
                return WaveEvent()
            return WaveEvent()

        if self.stage == "chupa_grab":
            self.chupa_timer -= dt
            target_x = self.player.box.centerx + (14.0 if self.chupa.x >= self.player.box.centerx else -14.0)
            dx = target_x - self.chupa.x
            self.chupa.facing = 1 if dx >= 0 else -1
            self.chupa.state = "run"
            step = 260.0 * dt
            if abs(dx) <= step + 8.0 or self.chupa_timer <= 0.0:
                self.chupa.x = target_x
                # ACTUALLY snatches Creep right off Kira's shoulder!
                self.player.has_creep_pet = False
                self.chupa_has_creep = True
                self.player.pending_sfx.append("shield_break")
                self.stage = "chupa_flee"
                self.chupa.facing = 1
                self.chupa.state = "run"
                self.chupa_timer = 1.55
                return WaveEvent(banner_text="ЧУПАКАБР ПОХИТИЛ КРИПА!")
            self.chupa.x += (step if dx > 0 else -step)
            return WaveEvent()

        if self.stage == "chupa_flee":
            self.chupa_timer -= dt
            self.chupa.x += 220.0 * dt
            self.chupa.facing = 1
            self.chupa.state = "run"
            if self.chupa_timer <= 0.0:
                self.chupa.state = "hidden"
                self.stage = "finished"
                return WaveEvent(
                    banner_text="КРИП ПОХИЩЕН!" if self.chupa_has_creep else "УРОВЕНЬ ПРОЙДЕН!",
                    open_level_complete=True,
                    play_victory_sfx=True,
                )
            return WaveEvent()

        return WaveEvent()

    def spawn_sparring_dummy(self) -> bool:
        return False

    @property
    def objective_text(self) -> str:
        if self.stage == "fly_in":
            return "Приближаемся к острову на краю карты..."
        if self.stage == "explore":
            return "Осмотри остров свалки и сокровищ..."
        if self.stage == "boss_fight" and self.boss is not None:
            return f"Мусоромонстр ({self.boss.hp}/250 HP) • Огнемёт: {self.boss.fireballs_left}/25"
        if self.stage in ("chupa_emerge", "chupa_talk", "chupa_flee"):
            return "Чупакабр вылез из кабины!"
        return "Уровень пройден!"


class PetersburgDirector:
    """Level 18: Petersburg — Cozy atmospheric Saint Petersburg courtyard & narrow street (exclusively Kira & Art!).
    After 2.3s of soaking in the Petersburg courtyard atmosphere, an elite 4x Crimson Morgart Robot++
    (200 HP, 100 HP crimson shield, 40 HP melee) ambushes from the vaulted arch! Defeating it clears the level."""

    def __init__(self, level: LevelData, player: Player, backvit: Optional[BackvitNPC] = None, peaceful: bool = False) -> None:
        self.level = level
        self.player = player
        self.backvit = backvit
        self.peaceful = peaceful
        self.prosperous_village = False
        self.exit_pipe_active = False

        self.stage = "courtyard_intro"  # courtyard_intro | ambush_fight | finished
        self.intro_timer = 2.9
        self.enemies: list = []
        self.crimson_robot: Optional[MorgartRobotCrimson] = None
        self.phase_flash = 0.0

    def start_level(self) -> WaveEvent:
        if self.backvit is not None:
            self.backvit.visible = False
        if self.peaceful:
            self.stage = "finished"
            return WaveEvent(
                banner_text="PETERSBURG (МИРНЫЙ)",
                bark_text="",
                open_level_complete=True,
                play_victory_sfx=True,
            )
        self.stage = "courtyard_intro"
        self.intro_timer = 2.9
        return WaveEvent(
            banner_text="PETERSBURG",
            bark_text=SPB_INTRO_BARK,
        )

    def on_enemy_killed(self, enemy) -> None:
        pass

    def on_dialogue_finished(self) -> WaveEvent:
        if self.stage == "backvit_outro":
            self.stage = "finished"
            return WaveEvent(
                banner_text="УРОВЕНЬ 18 ПРОЙДЕН!",
                open_level_complete=True,
                play_victory_sfx=True,
            )
        return WaveEvent()

    def update(self, dt: float = 0.0, hold_interact: bool = False, interact_pressed: bool = False) -> WaveEvent:
        if self.phase_flash > 0.0:
            self.phase_flash = max(0.0, self.phase_flash - dt * 1.8)

        if self.stage == "courtyard_intro":
            self.intro_timer -= dt
            if self.intro_timer <= 0.0:
                self.stage = "ambush_fight"
                if self.player.x + 210.0 <= self.level.width - 80.0:
                    spawn_x = self.player.x + 210.0
                else:
                    spawn_x = max(80.0, self.player.x - 210.0)
                self.crimson_robot = MorgartRobotCrimson(spawn_x, float(self.level.ground_y - 42.0))
                self.enemies = [self.crimson_robot]
                self.phase_flash = 0.65
                self.player.pending_sfx.append("karkinos_roar")
                return WaveEvent(
                    banner_text="КРАСНЫЙ РОБОТ++",
                    bark_text=SPB_AMBUSH_BARK,
                )
            return WaveEvent()

        if self.stage == "ambush_fight" and self.crimson_robot is not None:
            self.enemies = [e for e in self.enemies if e.alive or getattr(e, "death_timer", 0.0) > 0.0]
            if not self.crimson_robot.alive and getattr(self.crimson_robot, "death_timer", 0.0) <= 0.0:
                self.enemies = []
                self.stage = "backvit_outro"
                if self.backvit is not None:
                    bx = self.player.x + 56.0 if self.player.x + 90.0 < self.level.width else self.player.x - 56.0
                    self.backvit.x = max(44.0, min(self.level.width - 64.0, bx))
                    self.backvit.y = float(self.level.ground_y - 38.0)
                    self.backvit.facing = -1 if self.backvit.x > self.player.x else 1
                    self.backvit.visible = True
                    self.backvit.appear_timer = 0.5
                return WaveEvent(
                    banner_text="КРАСНЫЙ РОБОТ ПОВЕРЖЕН!",
                    dialogue_lines=SPB_BACKVIT_OUTRO,
                    dialogue_speaker="backvit",
                    play_victory_sfx=True,
                )
            return WaveEvent()

        return WaveEvent()

    def spawn_sparring_dummy(self) -> bool:
        return False

    @property
    def objective_text(self) -> str:
        if self.stage == "courtyard_intro":
            return "Питерский двор-колодец..."
        if self.stage == "ambush_fight" and self.crimson_robot is not None:
            sh = f" • Щит {self.crimson_robot.shield_hp}/75" if self.crimson_robot.shield_hp > 0 else ""
            return f"Красный робот++ ({self.crimson_robot.hp}/150 HP{sh})"
        if self.stage == "backvit_outro":
            return "Разговор с Баквитом..."
        return "Уровень пройден!"


class ComebackMorgarthDirector:
    """Level 19: Comeback Morgarth — Nighttime Scrap & Treasure Island (exclusively Lena & Art!).
    1. Brief tense nocturnal exploration (~2.2s) on the dark scrap island from Level 17.
    2. A Level-4-style Morgart Flying Dropship descends from the starry sky and deploys:
       - Classic Level 13 MourgarthBoss (500 HP, 4 arms, 50 HP/hit, 0.72s windup, 1.70s cd — NO hero weapons!)
       - 4 Morgart Robots, each carrying 1 Fireball!
    3. After defeating ALL enemies (Mourgarth AND all 4 robots), Mourgarth warns that they will
       meet again soon and the finale is near -> Level 19 Complete (once all reachable coins are collected)!"""

    def __init__(self, level: LevelData, player: Player, backvit: Optional[BackvitNPC] = None, peaceful: bool = False) -> None:
        self.level = level
        self.player = player
        self.backvit = backvit
        self.peaceful = peaceful
        self.prosperous_village = False
        self.exit_pipe_active = False

        self.stage = "night_intro"  # night_intro | dropship_arrive | boss_fight | mourgarth_outro | finished
        self.stage_timer = 2.8
        self.enemies: list = []
        self.mourgarth: Optional[MourgarthBoss] = None
        self.robots: List[MorgartRobot] = []

        # Flying dropship transport state (Level-4 style!)
        self.dropship_visible = False
        self.dropship_x = 1260.0
        self.dropship_y = -64.0
        self.dropship_departing = False
        self.dropship_beam = 0.0
        self.phase_flash = 0.0
        self._deployed = False

    def start_level(self) -> WaveEvent:
        if self.backvit is not None:
            self.backvit.visible = False
        if self.peaceful:
            self.stage = "finished"
            return WaveEvent(
                banner_text="COMEBACK MORGARTH (МИРНЫЙ)",
                bark_text="",
                open_level_complete=True,
                play_victory_sfx=True,
            )
        self.stage = "night_intro"
        self.stage_timer = 2.8
        return WaveEvent(
            banner_text="COMEBACK MORGARTH",
            bark_text=COMEBACK_INTRO_BARK,
        )

    def on_enemy_killed(self, enemy) -> None:
        pass

    def on_dialogue_finished(self) -> WaveEvent:
        if self.stage == "mourgarth_outro":
            self.stage = "finished"
            return WaveEvent(
                banner_text="УРОВЕНЬ 19 ПРОЙДЕН!",
                open_level_complete=True,
                play_victory_sfx=True,
            )
        return WaveEvent()

    def _deploy_squad(self) -> None:
        if self._deployed:
            return
        self._deployed = True
        gy = float(self.level.ground_y)
        drop_cx = max(460.0, min(920.0, self.dropship_x))
        # Exact Level 13 MourgarthBoss (500 HP, 4 arms, 50 HP/hit, 0.72s windup, 1.70s cd — NO weapons!)
        self.mourgarth = MourgarthBoss(drop_cx - 28.0, ground_y=gy, min_x=152.0, max_x=1150.0)
        # 4 Morgart Robots arriving with him — each equipped with 1 Fireball!
        offsets = (-156.0, -86.0, 88.0, 162.0)
        cds = (1.1, 1.9, 2.7, 3.5)
        self.robots = []
        for idx, (ox, cd) in enumerate(zip(offsets, cds)):
            rx = max(168.0, min(1176.0, drop_cx + ox))
            rob = MorgartRobot(
                rx,
                gy - 42.0,
                initial_weak_zone="head" if idx % 2 == 0 else "back",
                fireballs_left=1,
            )
            rob.fireball_cd = cd
            self.robots.append(rob)
        self.enemies = [self.mourgarth, *self.robots]

    def update(self, dt: float = 0.0, hold_interact: bool = False, interact_pressed: bool = False) -> WaveEvent:
        if self.phase_flash > 0.0:
            self.phase_flash = max(0.0, self.phase_flash - dt * 1.8)

        # Departing dropship smoothly climbs back into the night sky after deploying Mourgarth + 4 robots
        if self.dropship_visible and self.dropship_departing:
            self.dropship_y -= 135.0 * dt
            self.dropship_x += 95.0 * dt
            self.dropship_beam = max(0.0, self.dropship_beam - dt * 2.5)
            if self.dropship_y < -84.0:
                self.dropship_visible = False
                self.dropship_departing = False

        if self.stage == "night_intro":
            self.stage_timer -= dt
            if self.stage_timer <= 0.0:
                self.stage = "dropship_arrive"
                self.stage_timer = 2.55
                self.dropship_visible = True
                self.dropship_departing = False
                target_x = max(520.0, min(880.0, self.player.x + 300.0))
                self.dropship_x = target_x + 340.0
                self.dropship_y = -48.0
                self._dropship_target_x = target_x
                self.player.pending_sfx.append("aircraft_fly")
                return WaveEvent(banner_text="В НЕБЕ ЛЕТАЮЩИЙ ТРАНСПОРТ МОРГАРТА!")
            return WaveEvent()

        if self.stage == "dropship_arrive":
            target_x = getattr(self, "_dropship_target_x", 720.0)
            self.dropship_x += (target_x - self.dropship_x) * min(1.0, dt * 3.4)
            self.dropship_y += (58.0 - self.dropship_y) * min(1.0, dt * 3.2)
            self.stage_timer -= dt
            if self.stage_timer <= 0.75:
                self.dropship_beam = min(1.0, self.dropship_beam + dt * 3.0)
            if self.stage_timer <= 0.0:
                self._deploy_squad()
                self.stage = "boss_fight"
                self.dropship_departing = True
                self.phase_flash = 0.80
                self.player.pending_sfx.append("karkinos_roar")
                return WaveEvent(
                    banner_text="МОРГАРТ (500 HP) И 4 РОБОТА ПРИЛЕТЕЛИ!",
                    bark_text=COMEBACK_AMBUSH_BARK,
                )
            return WaveEvent()

        if self.stage == "boss_fight":
            self.enemies = [e for e in self.enemies if e.alive]
            all_defeated = (
                (self.mourgarth is None or not self.mourgarth.alive)
                and all(not r.alive for r in self.robots)
            )
            if all_defeated:
                self.enemies = []
                self.stage = "mourgarth_outro"
                return WaveEvent(
                    banner_text="ВСЕ ВРАГИ ПОВЕРЖЕНЫ!",
                    dialogue_lines=COMEBACK_MOURGARTH_OUTRO,
                    dialogue_speaker="mourgarth",
                    play_victory_sfx=True,
                )
            return WaveEvent()

        return WaveEvent()

    def spawn_sparring_dummy(self) -> bool:
        return False

    @property
    def objective_text(self) -> str:
        if self.stage == "night_intro":
            return "Ночная свалка на краю карты..."
        if self.stage == "dropship_arrive":
            return "Высадка транспорта Моргарта!"
        if self.stage == "boss_fight":
            alive_r = sum(1 for r in self.robots if r.alive)
            m_txt = f"Моргарт {self.mourgarth.hp}/500 HP" if (self.mourgarth and self.mourgarth.alive) else "Моргарт повержен"
            return f"{m_txt} • Роботов: {alive_r}/4"
        if self.stage == "mourgarth_outro":
            return "Слова Моргарта..."
        return "Уровень пройден!"


@dataclass
class MothershipRocket:
    x: float
    y: float
    vx: float
    vy: float
    alive: bool = True


class MothershipDirector:
    """Level 20: Mothership — EXCLUSIVELY Vic (uses Vic's Repair ability!).
    1. Scrap Island: Backvit asks Vic to repair Chupacabra's exoskeleton [E] -> Vic repairs & takes off!
    2. High-Altitude Flight: Vic flies toward Mourgarth's giant Mothership; an overwhelming dense missile barrage
       inevitably hits the exoskeleton regardless of dodging -> crashes onto the Mothership!
    3. Instant scene switch -> Mothership Cargo Warehouse next to the smoking wrecked exoskeleton.
    4. Avatar King explains the entire tribe is captive aboard -> walk deeper -> defeat 3x Crimson Robot++
       (150 HP, 75 red shield, 30 dmg)!
    5. Yellow butterfly flies out of the defeated robot -> rises slightly -> transforms into Vell & faints ->
       wakes up and stands -> Vic returns to the warehouse where King & freed yellow-butterfly villagers fly
       away on the Mothership -> Level 20 Complete!"""

    def __init__(self, level: LevelData, player: Player, backvit: Optional[BackvitNPC] = None, peaceful: bool = False) -> None:
        self.level = level
        self.player = player
        self.backvit = backvit
        self.peaceful = peaceful
        self.prosperous_village = False
        self.exit_pipe_active = False

        # Zones: "scrap" | "sky" | "mothership"
        self.zone = "scrap"
        self.stage = "scrap_intro"
        # Stages: scrap_intro | repair_exo | takeoff | flight | crashing |
        #         warehouse_king | walk_to_robot | robot_fight | vell_butterfly |
        #         vell_faint | vell_wake | return_warehouse | escape_dialogue | ship_flyout | finished
        self.stage_timer = 0.0
        self.enemies: list = []
        self.crimson_robot: Optional[MorgartRobotCrimson] = None
        self.phase_flash = 0.0

        # Exoskeleton on scrap island & wrecked on Mothership warehouse
        self.exo_x = 304.0
        self.exo_y = float(self.level.ground_y - 52.0)
        self.repair_progress = 0.0

        # Aerial Flight & Unavoidable Rocket Barrage state
        self.fly_x = 84.0
        self.fly_y = 132.0
        self.fly_scroll = 0.0
        self.flight_elapsed = 0.0
        self.ship_x = 420.0
        self.ship_y = 66.0
        self.rockets: List[MothershipRocket] = []
        self.rocket_spawn_cd = 0.0
        self.crash_vy = 0.0
        self.crash_flash = 0.0

        # Mothership Warehouse NPCs: Avatar King, Vell (butterfly -> faint -> standing), & Freed Butterfly Tribe!
        self.king_x = 306.0
        self.king_facing = -1
        self.king_visible = False

        self.vell_state = "hidden"  # hidden | butterfly | fainted | standing | following
        self.vell_x = 900.0
        self.vell_y = float(self.level.ground_y - 36.0)
        self.vell_facing = -1

        # Freed villagers as yellow butterflies fluttering in the warehouse on return!
        self.tribe_butterflies: List[list[float]] = []  # [x, y, phase, radius]
        self.ship_flight_speed = 18.0
        self.warehouse_crates = [
            (38.0, float(self.level.ground_y - 32.0)),
            (182.0, float(self.level.ground_y - 32.0)),
            (412.0, float(self.level.ground_y - 32.0)),
            (548.0, float(self.level.ground_y - 32.0)),
            (1140.0, float(self.level.ground_y - 32.0)),
        ]

    @property
    def is_flying_mode(self) -> bool:
        return self.zone == "sky" and self.stage in ("flight", "crashing")

    def start_level(self) -> WaveEvent:
        if self.peaceful:
            self.zone = "mothership"
            self.stage = "finished"
            if self.backvit is not None:
                self.backvit.visible = False
            self.king_visible = True
            self._spawn_tribe_butterflies()
            return WaveEvent(
                banner_text="MOTHERSHIP (МИРНЫЙ)",
                bark_text="",
                open_level_complete=True,
                play_victory_sfx=True,
            )
        self.zone = "scrap"
        self.stage = "scrap_intro"
        self.exo_x = 304.0
        self.exo_y = float(self.level.ground_y - 52.0)
        if self.backvit is not None:
            self.backvit.x = 112.0
            self.backvit.y = float(self.level.ground_y - 38.0)
            self.backvit.facing = 1
            self.backvit.visible = True
        return WaveEvent(
            banner_text="MOTHERSHIP",
            dialogue_lines=MOTHERSHIP_BACKVIT_REPAIR,
            dialogue_speaker="backvit",
        )

    def _spawn_tribe_butterflies(self) -> None:
        if self.tribe_butterflies:
            return
        for i in range(14):
            bx = 160.0 + (i % 7) * 38.0 + (12.0 if i >= 7 else 0.0)
            by = float(self.level.ground_y - 44.0 - (i % 4) * 20.0)
            self.tribe_butterflies.append([bx, by, i * 0.72, 10.0 + (i % 3) * 5.0])

    def is_near_exo(self) -> bool:
        return self.zone == "scrap" and any(abs(pl.box.centerx - (self.exo_x + 29.0)) <= 56.0 for pl in _director_players(self))

    def on_enemy_killed(self, enemy) -> None:
        pass

    def on_dialogue_finished(self) -> WaveEvent:
        if self.stage == "scrap_intro":
            self.stage = "repair_exo"
            return WaveEvent(bark_text="")
        if self.stage == "warehouse_king":
            self.stage = "walk_to_robot"
            return WaveEvent(bark_text="")
        if self.stage == "vell_wake":
            self.stage = "return_warehouse"
            self.vell_state = "following"
            self._spawn_tribe_butterflies()
            self.king_x = 264.0
            self.king_facing = 1
            return WaveEvent(
                banner_text="ВЕЛЛ ОСВОБОЖДЕНА! ВЕРНИСЬ НА СКЛАД СЛЕВА!",
                bark_text="",
            )
        if self.stage == "escape_dialogue":
            self.stage = "ship_flyout"
            self.stage_timer = 2.4
            self.ship_flight_speed = 155.0
            self.player.pending_sfx.append("aircraft_fly")
            return WaveEvent(banner_text="ПЛЕМЯ СВОБОДНО! КОРАБЛЬ ВЗЛЕТАЕТ!")
        return WaveEvent()

    def update_flight(self, dt: float, move_x: int, move_y: int) -> WaveEvent:
        """Handles Stage 2: High-altitude flight in Vic's repaired exoskeleton under an unavoidable dense rocket barrage!"""
        self.fly_scroll += 135.0 * dt
        if self.crash_flash > 0.0:
            self.crash_flash = max(0.0, self.crash_flash - dt * 2.2)

        if self.stage == "flight":
            self.flight_elapsed += dt
            # Smooth player flight controls (dodge as hard as you want — the barrage escalates until a guaranteed hit!)
            self.fly_x = max(28.0, min(210.0, self.fly_x + move_x * 135.0 * dt))
            self.fly_y = max(34.0, min(216.0, self.fly_y + move_y * 145.0 * dt))
            # Colossal Mothership looms smoothly into the right half of the sky!
            self.ship_x += (268.0 - self.ship_x) * min(1.0, dt * 1.8)
            self.ship_y = 66.0 + math.sin(self.flight_elapsed * 1.8) * 6.0

            # After 1.7s of aerial flight, Mothership unleashes an overwhelming storm of fast rockets!
            if self.flight_elapsed >= 1.7:
                self.rocket_spawn_cd -= dt
                barrage_t = self.flight_elapsed - 1.7
                if self.rocket_spawn_cd <= 0.0:
                    # Escalating cadence -> huge dense swarm of fast rockets!
                    self.rocket_spawn_cd = max(0.075, 0.22 - barrage_t * 0.045)
                    # Dense fan volley from all 3 missile battery pods (6 fast rockets per salvo!)
                    for pod_off in (48.0, 66.0, 84.0):
                        for spread in (-42.0, 42.0):
                            aim_vy = (self.fly_y - (self.ship_y + pod_off)) * (0.95 if barrage_t > 2.0 else 0.35)
                            aim_vy += spread + random.uniform(-28.0, 28.0)
                            self.rockets.append(
                                MothershipRocket(
                                    x=self.ship_x + 22.0,
                                    y=self.ship_y + pod_off,
                                    vx=-random.uniform(265.0, 355.0),
                                    vy=max(-170.0, min(170.0, aim_vy)),
                                )
                            )
                    self.player.pending_sfx.append("rocket_whoosh")

                # Full-screen unavoidable wall volley after 4.0s of barrage so dodging forever is impossible!
                if barrage_t >= 4.0 and int(barrage_t * 10) % 2 == 0:
                    for wy in range(28, 240, 18):
                        self.rockets.append(
                            MothershipRocket(
                                x=self.ship_x + 18.0,
                                y=float(wy),
                                vx=-360.0,
                                vy=(self.fly_y - float(wy)) * 0.65,
                            )
                        )

            # Move rockets & check hit against Vic's exoskeleton (hitbox 36x28)
            exo_box = Box(self.fly_x - 18.0, self.fly_y - 14.0, 36.0, 28.0)
            hit_now = False
            for r in self.rockets:
                if not r.alive:
                    continue
                # Gentle late-barrage homing so rockets inevitably catch the exoskeleton!
                if self.flight_elapsed >= 4.6:
                    r.vy += (self.fly_y - r.y) * 2.8 * dt
                r.x += r.vx * dt
                r.y += r.vy * dt
                if r.x < -30.0 or r.y < -20.0 or r.y > 290.0:
                    r.alive = False
                    continue
                if Box(r.x, r.y, 18.0, 8.0).intersects(exo_box):
                    r.alive = False
                    hit_now = True
                    break
            self.rockets = [r for r in self.rockets if r.alive]

            # Guaranteed inevitable hit by ~6.8s even in extreme edge cases!
            if hit_now or self.flight_elapsed >= 6.8:
                self.stage = "crashing"
                self.stage_timer = 1.95
                self.crash_vy = -45.0
                self.crash_flash = 0.95
                self.rockets.clear()
                self.player.pending_sfx.append("exo_crash")
                return WaveEvent(banner_text="ПОПАДАНИЕ! ЭКЗОСКЕЛЕТ ПАДАЕТ НА КОРАБЛЬ!")
            return WaveEvent()

        if self.stage == "crashing":
            self.stage_timer -= dt
            self.crash_vy += 200.0 * dt
            self.fly_x += 96.0 * dt
            self.fly_y += self.crash_vy * dt
            if self.stage_timer <= 0.0:
                # Instant cinematic scene switch -> Mothership Cargo Warehouse!
                self.zone = "mothership"
                self.stage = "warehouse_king"
                self.stage_timer = 1.65
                self.phase_flash = 0.85
                self.exo_x = 76.0
                self.exo_y = float(self.level.ground_y - 52.0)
                self.player.x = 164.0
                self.player.y = float(self.level.ground_y - self.player.h)
                self.player.vx = 0.0
                self.player.vy = 0.0
                self.player.facing = 1
                _sync_p2_beside_p1(self, -24.0)
                self.king_visible = True
                self.king_x = 304.0
                self.king_facing = -1
                if self.backvit is not None:
                    self.backvit.visible = False
                return WaveEvent(banner_text="СКЛАД КОРАБЛЯ МОРГАРТА")
            return WaveEvent()

        return WaveEvent()

    def update(self, dt: float = 0.0, hold_interact: bool = False, interact_pressed: bool = False) -> WaveEvent:
        if self.phase_flash > 0.0:
            self.phase_flash = max(0.0, self.phase_flash - dt * 1.8)

        # Animate fluttering freed villagers in butterfly form
        for bf in self.tribe_butterflies:
            bf[2] += dt * 3.4

        if self.stage == "repair_exo":
            if self.is_near_exo() and hold_interact:
                self.repair_progress = min(1.0, self.repair_progress + dt * 0.58)
                if self.repair_progress >= 1.0:
                    self.stage = "takeoff"
                    self.stage_timer = 1.65
                    if self.backvit is not None:
                        self.backvit.visible = False
                    self.player.pending_sfx.append("aircraft_fly")
                    return WaveEvent(banner_text="ЭКЗОСКЕЛЕТ ПОЧИНЕН! ВЗЛЕТАЕМ!")
            return WaveEvent()

        if self.stage == "takeoff":
            self.stage_timer -= dt
            self.exo_y -= 175.0 * dt
            if self.stage_timer <= 0.0:
                self.zone = "sky"
                self.stage = "flight"
                self.flight_elapsed = 0.0
                self.fly_x = 84.0
                self.fly_y = 132.0
                self.ship_x = 435.0
                self.rockets.clear()
                self.phase_flash = 0.70
                return WaveEvent(banner_text="КОРАБЛЬ МОРГАРТА ВПЕРЕДИ! УКЛОНЯЙСЯ ОТ РАКЕТ!")
            return WaveEvent()

        if self.stage == "warehouse_king":
            self.stage_timer -= dt
            if self.stage_timer <= 0.0 or any(pl.x >= 224.0 for pl in _director_players(self)):
                return WaveEvent(
                    dialogue_lines=MOTHERSHIP_KING_GREET,
                    dialogue_speaker="king",
                )
            return WaveEvent()

        if self.stage == "walk_to_robot":
            lead_p = max(_director_players(self), key=lambda pl: pl.x)
            # King walks along beside Vic toward the combat bay!
            target_kx = max(290.0, min(620.0, lead_p.x - 42.0))
            if abs(target_kx - self.king_x) > 4.0:
                self.king_facing = 1 if target_kx > self.king_x else -1
                self.king_x += self.king_facing * 78.0 * dt
            if lead_p.x >= 670.0:
                self.stage = "robot_fight"
                spawn_x = max(880.0, min(1140.0, lead_p.x + 220.0))
                self.crimson_robot = MorgartRobotCrimson(spawn_x, float(self.level.ground_y - 42.0))
                self.enemies = [self.crimson_robot]
                self.phase_flash = 0.65
                self.player.pending_sfx.append("karkinos_roar")
                return WaveEvent(
                    banner_text="КРАСНЫЙ РОБОТ МОРГАРТА++ (150 HP • ЩИТ 75 • ×3)!",
                    bark_text="",
                )
            return WaveEvent()

        if self.stage == "robot_fight" and self.crimson_robot is not None:
            self.enemies = [e for e in self.enemies if e.alive or getattr(e, "death_timer", 0.0) > 0.0]
            if not self.crimson_robot.alive and getattr(self.crimson_robot, "death_timer", 0.0) <= 0.0:
                self.enemies = []
                # Yellow butterfly bursts out of the defeated Crimson Robot++!
                self.stage = "vell_butterfly"
                self.stage_timer = 2.05
                self.vell_state = "butterfly"
                self.vell_x = self.crimson_robot.box.centerx
                self.vell_y = float(self.level.ground_y - 26.0)
                self.player.pending_sfx.append("crystal_chime")
                return WaveEvent(banner_text="ИЗ РОБОТА ВЫЛЕТАЕТ ЖЁЛТАЯ БАБОЧКА...")
            return WaveEvent()

        if self.stage == "vell_butterfly":
            # Yellow butterfly rises gently into the air, then transforms into Vell & faints!
            self.stage_timer -= dt
            self.vell_y -= 26.0 * dt
            self.vell_x += math.sin(self.stage_timer * 7.0) * 18.0 * dt
            if self.stage_timer <= 0.0:
                self.stage = "vell_faint"
                self.stage_timer = 2.35
                self.vell_state = "fainted"
                self.vell_y = float(self.level.ground_y - 16.0)
                self.phase_flash = 0.55
                self.player.pending_sfx.append("pickup")
                return WaveEvent(banner_text="БАБОЧКА ПРЕВРАТИЛАСЬ В ВЕЛЛ — ОНА УПАЛА В ОБМОРОК!")
            return WaveEvent()

        if self.stage == "vell_faint":
            self.stage_timer -= dt
            if self.stage_timer <= 0.0:
                # Vell wakes up & gets back on her feet!
                self.stage = "vell_wake"
                self.vell_state = "standing"
                self.vell_y = float(self.level.ground_y - 36.0)
                self.vell_facing = -1 if self.player.x < self.vell_x else 1
                return WaveEvent(
                    banner_text="ВЕЛЛ ОЧНУЛАСЬ И ВСТАЛА НА НОГИ!",
                    dialogue_lines=MOTHERSHIP_VELL_MORSE,
                    dialogue_speaker="vell_unmasked",
                )
            return WaveEvent()

        if self.stage == "return_warehouse":
            left_p = min(_director_players(self), key=lambda pl: pl.x)
            # Vell accompanies Vic back to the warehouse on the left!
            target_vx = max(210.0, left_p.x + 36.0)
            if abs(target_vx - self.vell_x) > 5.0:
                self.vell_facing = 1 if target_vx > self.vell_x else -1
                self.vell_x += self.vell_facing * 105.0 * dt
            if left_p.x <= 345.0:
                self.stage = "escape_dialogue"
                self.king_facing = -1 if self.player.x < self.king_x else 1
                return WaveEvent(
                    dialogue_lines=MOTHERSHIP_TRIBE_ESCAPE,
                    dialogue_speaker="king",
                    play_victory_sfx=True,
                )
            return WaveEvent()

        if self.stage == "ship_flyout":
            self.stage_timer -= dt
            if self.stage_timer <= 0.0:
                self.stage = "finished"
                return WaveEvent(
                    banner_text="УРОВЕНЬ 20 ПРОЙДЕН! КОРАБЛЬ УЛЕТАЕТ!",
                    open_level_complete=True,
                    play_victory_sfx=True,
                )
            return WaveEvent()

        return WaveEvent()

    def spawn_sparring_dummy(self) -> bool:
        return False

    @property
    def objective_text(self) -> str:
        if self.stage in ("scrap_intro", "repair_exo"):
            pct = int(self.repair_progress * 100)
            return f"Почини экзоскелет [E] ({pct}%)" if pct > 0 else "Почини экзоскелет Чупакабры [E]"
        if self.stage == "takeoff":
            return "Взлёт на экзоскелете!"
        if self.stage in ("flight", "crashing"):
            return "Уклоняйся от ракет Корабля Моргарта!"
        if self.stage == "warehouse_king":
            return "Поговори с Королём на складе"
        if self.stage == "walk_to_robot":
            return "Иди вправо по кораблю с Королём"
        if self.stage == "robot_fight" and self.crimson_robot is not None:
            sh = f" • Щит {self.crimson_robot.shield_hp}/75" if self.crimson_robot.shield_hp > 0 else ""
            return f"Красный робот++ ({self.crimson_robot.hp}/150 HP{sh})"
        if self.stage in ("vell_butterfly", "vell_faint", "vell_wake"):
            return "Спасение Велл..."
        if self.stage == "return_warehouse":
            return "Вернись на склад слева к Королю!"
        if self.stage in ("escape_dialogue", "ship_flyout"):
            return "Полёт на корабле с племенем!"
        return "Уровень пройден!"


class FilhdorDirector(FuelMineDirector):
    """Level 21: 4K Filhdor (Exclusively Kira & Phil!):
    1. Starts on Scrap Island beside the parked Morgart Hover-Aircraft ([E] to board & fly LEFT over ocean!).
    2. Scene switches cleanly back to the Fuel Mine surface -> aircraft glides in and lands!
    3. Identical crystal minecart descent -> Crystal Cavern rematch against 250 HP Crystal Scorpion (2x in Co-op!).
    4. Descend to the flourished, stately medieval town of 4K Filhdor!
    5. Villagers warmly greet the heroes & mine 100 turquoise crystals -> ride up -> refuel -> fly away!"""

    def __init__(self, level: LevelData, player: Player, backvit: Optional[BackvitNPC] = None, peaceful: bool = False) -> None:
        super().__init__(level, player, backvit, peaceful=peaceful)
        self.prosperous_village = True
        self.zone = "scrap"  # "scrap" -> "surface" -> "cavern" -> "village" -> "surface"
        self.stage = "scrap_board"
        self.scrap_width = 1140
        self.scrap_ground_y = 212
        self.scrap_solids: List[Box] = [
            Box(0, self.scrap_ground_y, self.scrap_width, 58),
            Box(0, 0, 14, 270),
            Box(self.scrap_width - 14, 0, 14, 270),
        ]
        self.scrap_aircraft_x = 180.0
        self.scrap_aircraft_y = float(self.scrap_ground_y - 38.0)
        self.aircraft_x = self.scrap_aircraft_x
        self.aircraft_y = self.scrap_aircraft_y
        # Kira-only story event in 4K Filhdor village: Chupacabra with GROWN player-sized Creep (25 HP, ultra-agile, 0 damage)!
        self.chupa_thief: Optional[ChupacabraThiefEnemy] = None
        self.chupa_defeated: bool = False
        self.grown_creep_visible: bool = False
        self.grown_creep_x: float = 986.0
        self.grown_creep_y: float = float(self.village_ground_y - 34.0)
        self.grown_creep_facing: int = -1
        self.grown_creep_wing_t: float = 0.0
        self.grown_creep_flap_cd: float = 0.0
        self.grown_creep_flap_events: List[tuple[float, float]] = []
        self.creep_return_active: bool = False
        self.creep_return_t: float = 0.0
        self.creep_return_start: tuple[float, float] = (0.0, 0.0)
        self.creep_return_pos: tuple[float, float] = (0.0, 0.0)
        self.creep_restored: bool = False

    def _has_kira_player(self) -> bool:
        return any(pl.hero_id == "kira" for pl in _director_players(self))

    def _kira_player(self) -> Player:
        for pl in _director_players(self):
            if pl.hero_id == "kira":
                return pl
        return self.player

    def _ensure_chupa_in_village(self) -> None:
        if self.zone == "village" and self._has_kira_player() and not self.chupa_defeated and self.chupa_thief is None:
            self.chupa_thief = ChupacabraThiefEnemy(
                940.0,
                float(self.village_ground_y),
                min_x=220.0,
                max_x=1520.0,
            )
            self.grown_creep_visible = True
            self.grown_creep_x = 986.0
            self.grown_creep_y = float(self.village_ground_y - 36.0)
            self.grown_creep_facing = -1

    @property
    def is_aircraft_cutscene(self) -> bool:
        return self.stage in ("scrap_takeoff", "surface_arrive", "takeoff_outro")

    def active_world_width(self) -> int:
        if self.zone == "scrap":
            return self.scrap_width
        return super().active_world_width()

    def active_solids(self) -> List[Box]:
        if self.zone == "scrap":
            return list(self.scrap_solids)
        return super().active_solids()

    def active_ground_y(self) -> int:
        if self.zone == "scrap":
            return self.scrap_ground_y
        return super().active_ground_y()

    def is_near_scrap_aircraft(self) -> bool:
        if self.zone != "scrap" or self.stage != "scrap_board":
            return False
        cx = self.scrap_aircraft_x + 36.0
        return any(abs(pl.box.centerx - cx) <= 62.0 for pl in _director_players(self))

    def start_level(self) -> WaveEvent:
        if self.backvit is not None:
            self.backvit.visible = False
        self.zone = "scrap"
        self.stage = "scrap_board"
        if self.peaceful:
            self.scorpion_defeated = True
        self.player.x = 340.0
        self.player.y = float(self.scrap_ground_y - self.player.h)
        self.player.facing = -1
        _sync_p2_beside_p1(self, 24.0)
        return WaveEvent(
            banner_text="4K FILHDOR",
            bark_text="",
        )

    def on_dialogue_finished(self) -> WaveEvent:
        if self.stage == "village_chupa_intro":
            self.stage = "village_chupa_fight"
            if self.chupa_thief is not None:
                self.chupa_thief.state = "evade"
                self.enemies = [self.chupa_thief]
            return WaveEvent(banner_text="ДОГОНИ ЧУПАКАБРУ И ВЕРНИ КРИПА!")
        if self.stage == "village_chupa_win_talk":
            # Immediately after Creep returns, villagers greet the heroes & head to mine 100 fuel!
            self.stage = "village_greet"
            for m in self.miners:
                if abs(m.x - self.player.x) <= 320.0:
                    m.state = "idle"
                    m.facing = -1 if m.x >= self.player.x else 1
            return WaveEvent(
                dialogue_lines=list(FILHDOR_VILLAGE_GREET),
                dialogue_speaker="miner",
                banner_text="4K FILHDOR — ПОХОРОШЕВШАЯ ДЕРЕВНЯ!",
            )
        if self.stage == "village_greet":
            # In flourished 4K Filhdor, villagers happily head straight into the shaft to mine 100 fuel!
            return self._start_mining_cutscene()
        return super().on_dialogue_finished()

    def update(self, dt: float = 0.0, hold_interact: bool = False, interact_pressed: bool = False) -> WaveEvent:
        if self.phase_flash > 0.0:
            self.phase_flash = max(0.0, self.phase_flash - dt * 1.8)
        self.mining_spark_events.clear()

        # --- Zone 0: Scrap Island Departure ---
        if self.zone == "scrap":
            if self.stage == "scrap_board":
                if self.is_near_scrap_aircraft() and interact_pressed:
                    self.stage = "scrap_takeoff"
                    self.takeoff_timer = 2.55
                    self.aircraft_x = self.scrap_aircraft_x
                    self.aircraft_y = self.scrap_aircraft_y
                    self.player.facing = -1
                    self.player.vx = 0.0
                    self.player.vy = 0.0
                    self.player.pending_sfx.append("aircraft_fly")
                    return WaveEvent(banner_text="ВЗЛЁТ ЗА ОКЕАН -> К ШАХТЕ!")
                return WaveEvent()

            if self.stage == "scrap_takeoff":
                self.takeoff_timer -= dt
                elapsed = max(0.0, 2.55 - max(0.0, self.takeoff_timer))
                if elapsed < 0.85:
                    p = max(0.0, min(1.0, elapsed / 0.85))
                    self.aircraft_y = self.scrap_aircraft_y - 74.0 * (p ** 1.2)
                else:
                    self.aircraft_x -= 215.0 * dt
                    self.aircraft_y -= 16.0 * dt
                self.player.x = self.aircraft_x + 28.0
                self.player.y = self.aircraft_y - 8.0
                if self.takeoff_timer <= 0.0:
                    # Seamless scene switch to the Fuel Mine surface!
                    self.zone = "surface"
                    self.stage = "surface_arrive"
                    self.takeoff_timer = 2.15
                    self.aircraft_x = -86.0
                    self.aircraft_y = 76.0
                    self.snap_camera_requested = True
                    self.phase_flash = 0.65
                    self.player.x = 64.0
                    self.player.y = float(self.level.ground_y - self.player.h)
                    self.player.facing = 1
                    _sync_p2_beside_p1(self, 22.0)
                    return WaveEvent(banner_text="ПРИЛЁТ К ТОПЛИВНОЙ ШАХТЕ")
                return WaveEvent()

        # --- Zone 1 Arrival: Hover-Aircraft glides in from left & lands cleanly at Fuel Mine surface ---
        if self.zone == "surface" and self.stage == "surface_arrive":
            self.takeoff_timer -= dt
            t = max(0.0, min(1.0, 1.0 - max(0.0, self.takeoff_timer) / 2.15))
            tx = float(self.level.aircraft_box.x) if self.level.aircraft_box is not None else 118.0
            ty = float(self.level.aircraft_box.y) if self.level.aircraft_box is not None else float(self.level.ground_y - 38.0)
            ease = 1.0 - (1.0 - t) ** 2
            self.aircraft_x = -86.0 + (tx + 86.0) * ease
            self.aircraft_y = 76.0 + (ty - 76.0) * (t ** 1.35)
            self.player.x = self.aircraft_x + 28.0
            self.player.y = self.aircraft_y - 8.0
            if self.takeoff_timer <= 0.0:
                self.aircraft_x = tx
                self.aircraft_y = ty
                self.stage = "surface_explore"
                self.player.x = tx + 86.0
                self.player.y = float(self.level.ground_y - self.player.h)
                self.player.vx = 0.0
                self.player.vy = 0.0
                self.player.facing = 1
                _sync_p2_beside_p1(self, 24.0)
                return WaveEvent(banner_text="ШАХТА — СПУСТИСЬ НА ВАГОНЕТКЕ ->")
            return WaveEvent()

        # --- Zone 3 Override: Kira's Chupacabra Creep-Return Event + Flourished 4K Filhdor Village ---
        if self.zone == "village":
            self._ensure_chupa_in_village()
            self.grown_creep_flap_events.clear()
            if self.grown_creep_visible:
                self.grown_creep_wing_t += dt * 11.5
                self.grown_creep_flap_cd -= dt
                if self.grown_creep_flap_cd <= 0.0:
                    self.grown_creep_flap_cd = 0.42
                    self.grown_creep_flap_events.append((self.grown_creep_x, self.grown_creep_y + 22.0))
                if not self.creep_restored and not self.creep_return_active:
                    # Hover powerfully above the fountain plaza beating wings while waiting for Kira!
                    base_hy = float(self.village_ground_y - 38.0)
                    self.grown_creep_y = base_hy + math.sin(self.grown_creep_wing_t) * 6.5
            if self.chupa_thief is not None and self.chupa_thief.state == "flee":
                self.chupa_thief.update_flee(dt)

            if self.stage == "village_walk":
                if self._has_kira_player() and not self.chupa_defeated and self.chupa_thief is not None:
                    self.chupa_thief.hop_phase += dt * 8.0
                    if any(pl.x >= 720.0 for pl in _director_players(self)):
                        self.stage = "village_chupa_intro"
                        self.chupa_thief.facing = -1
                        return WaveEvent(
                            dialogue_lines=list(FILHDOR_CHUPA_INTRO),
                            dialogue_speaker="chupa",
                            banner_text="ЧУПАКАБРА С КРИПОМ!",
                        )
                    # Keep villagers strolling while Kira approaches the fountain plaza
                    return super().update(dt=dt, hold_interact=hold_interact, interact_pressed=interact_pressed)
                if any(pl.x >= 910.0 for pl in _director_players(self)):
                    self.stage = "village_greet"
                    for m in self.miners:
                        if abs(m.x - self.player.x) <= 260.0:
                            m.state = "idle"
                            m.facing = -1 if m.x >= self.player.x else 1
                    return WaveEvent(
                        dialogue_lines=list(FILHDOR_VILLAGE_GREET),
                        dialogue_speaker="miner",
                        banner_text="4K FILHDOR — ПОХОРОШЕВШАЯ ДЕРЕВНЯ!",
                    )
                return super().update(dt=dt, hold_interact=hold_interact, interact_pressed=interact_pressed)

            if self.stage == "village_chupa_fight" and self.chupa_thief is not None:
                # Grown player-sized Creep watches Kira eagerly from the plaza while she chases Chupacabra!
                kira_pl = self._kira_player()
                self.grown_creep_facing = 1 if kira_pl.box.centerx >= self.grown_creep_x else -1
                if not self.chupa_thief.alive:
                    self.enemies = []
                    self.chupa_defeated = True
                    self.stage = "village_creep_return"
                    self.creep_return_active = True
                    self.creep_return_t = 0.0
                    self.creep_return_start = (self.grown_creep_x, float(self.village_ground_y))
                    self.creep_return_pos = self.creep_return_start
                    self.chupa_thief.state = "flee"
                    return WaveEvent(
                        banner_text="КРИП ОСВОБОЖДЁН — ОН ВЫРОС!",
                        play_victory_sfx=True,
                    )
                return WaveEvent()

            if self.stage == "village_creep_return":
                kira_pl = self._kira_player()
                self.creep_return_t = min(1.0, self.creep_return_t + dt / 0.85)
                u = self.creep_return_t
                sx, sy = self.creep_return_start
                tx = kira_pl.box.centerx + (42.0 if sx >= kira_pl.box.centerx else -42.0)
                ty = kira_pl.y - 16.0
                self.grown_creep_x = sx + (tx - sx) * u
                self.grown_creep_y = sy + (ty - sy) * u - math.sin(u * math.pi) * 26.0
                self.grown_creep_facing = 1 if tx >= sx else -1
                self.creep_return_pos = (self.grown_creep_x, self.grown_creep_y)
                if self.creep_return_t >= 1.0:
                    self.creep_return_active = False
                    self.creep_restored = True
                    self.grown_creep_facing = 1 if kira_pl.box.centerx >= self.grown_creep_x else -1
                    # Grown Creep is player-sized: does NOT sit on Kira's shoulder or fetch arrows anymore!
                    for pl in _director_players(self):
                        if pl.hero_id == "kira":
                            pl.has_creep_pet = False
                    self.stage = "village_chupa_win_talk"
                    return WaveEvent(
                        dialogue_lines=list(FILHDOR_CHUPA_DEFEATED),
                        dialogue_speaker="chupa",
                        banner_text="ВЫРОСШИЙ КРИП ВЕРНУЛСЯ!",
                        play_victory_sfx=True,
                    )
                return WaveEvent()

            # Once freed, Grown Creep flies POWERFULLY behind Kira with big sweeping wingbeats!
            if self.creep_restored and self.grown_creep_visible:
                kira_pl = self._kira_player()
                want_x = kira_pl.box.centerx - kira_pl.facing * 44.0
                want_y = kira_pl.y - 18.0 + math.sin(self.grown_creep_wing_t) * 7.5
                dx_c = want_x - self.grown_creep_x
                dy_c = want_y - self.grown_creep_y
                if abs(dx_c) > 4.0:
                    self.grown_creep_facing = 1 if dx_c > 0 else -1
                    self.grown_creep_x += max(-260.0 * dt, min(260.0 * dt, dx_c * 5.2 * dt))
                else:
                    self.grown_creep_facing = kira_pl.facing
                self.grown_creep_y += max(-180.0 * dt, min(180.0 * dt, dy_c * 5.0 * dt))

        ev = super().update(dt=dt, hold_interact=hold_interact, interact_pressed=interact_pressed)
        # Ensure Chupacabra appears immediately upon arriving in village as Kira!
        if self.zone == "village":
            self._ensure_chupa_in_village()
        # Swap completion dialogue after village_mining to Filhdor's warm send-off!
        if self.stage == "village_mined_talk" and ev.dialogue_lines:
            ev.dialogue_lines = list(FILHDOR_VILLAGE_MINED)
        return ev

    @property
    def objective_text(self) -> str:
        if self.stage == "scrap_board":
            return "Транспорт слева [E]"
        if self.stage in ("scrap_takeoff", "surface_arrive"):
            return "Перелёт через океан..."
        if self.stage in ("village_chupa_intro", "village_chupa_fight"):
            return "Поймай Чупакабру (25 HP)"
        if self.stage in ("village_creep_return", "village_chupa_win_talk"):
            return "Крип возвращается!"
        return super().objective_text


class RuinsDirector:
    """Level 22: The Ruins — Ancient Rocky Ruins (All heroes EXCEPT Lena; Lena disappears from roster on L23+!).
    1. Hero traverses small stone stepping platforms up to the central ruins platform and meets Lena.
    2. Lena asks what they're doing here, grows furious, and transforms into a 2x Salamander (Level 14 strength)!
    3. Upon defeating the Salamander, Mourgarth's flying transport arrives & deploys:
       - Classic 4-armed MourgarthBoss (500 HP, 50 HP/hit, 0.72s windup, 1.70s cd) WITH random unavoidable
         Masha-guitar shockwave lifting the hero & immobilizing them for 5.0 seconds!
       - 4 Morgart Robots with INFINITE fireballs on a 5.0-second cooldown!
    4. After defeating Mourgarth and all 4 robots, Mourgarth rises & flies away warning that he is preparing
       something grandiose -> Level 22 Complete!"""

    def __init__(self, level: LevelData, player: Player, backvit: Optional[BackvitNPC] = None, peaceful: bool = False) -> None:
        self.level = level
        self.player = player
        self.backvit = backvit
        self.peaceful = peaceful
        self.prosperous_village = False
        self.exit_pipe_active = False

        # Stages: lena_approach | lena_talk | lena_transform | salamander_fight |
        #         dropship_arrive | mourgarth_fight | mourgarth_outro | mourgarth_fly_out | finished
        self.stage = "lena_approach"
        self.stage_timer = 0.0
        self.enemies: list = []
        self.salamander: Optional[ShadowLizard] = None
        self.mourgarth: Optional[MourgarthBoss] = None
        self.robots: List[MorgartRobot] = []

        # Lena NPC standing on the central medium ruins platform before transforming into 2x Salamander!
        self.lena_visible = True
        self.lena_x = 730.0
        self.lena_y = 126.0 - 30.0
        self.lena_facing = -1
        self.lena_angry = False
        self.transform_progress = 0.0  # 0.0 -> 1.0 during Lena -> Salamander metamorphosis!

        # Mourgarth flying transport state
        self.dropship_visible = False
        self.dropship_x = 1280.0
        self.dropship_y = -64.0
        self.dropship_departing = False
        self.dropship_beam = 0.0
        self._dropship_target_x = 730.0
        self._deployed = False

        # Mourgarth fly-away outro actor position
        self.mourgarth_outro_visible = False
        self.mourgarth_outro_x = 730.0
        self.mourgarth_outro_y = 112.0
        self.phase_flash = 0.0

    def start_level(self) -> WaveEvent:
        if self.backvit is not None:
            self.backvit.visible = False
        if self.peaceful:
            self.lena_visible = False
            self.stage = "finished"
            return WaveEvent(
                banner_text="THE RUINS (МИРНЫЙ)",
                bark_text="",
                open_level_complete=True,
                play_victory_sfx=True,
            )
        self.stage = "lena_approach"
        return WaveEvent(
            banner_text="THE RUINS",
            bark_text="",
        )

    def on_enemy_killed(self, enemy) -> None:
        pass

    def on_dialogue_finished(self) -> WaveEvent:
        if self.stage == "lena_talk":
            self.stage = "lena_transform"
            self.stage_timer = 2.05
            self.lena_angry = True
            self.transform_progress = 0.0
            self.player.pending_sfx.append("karkinos_roar")
            return WaveEvent(banner_text="ЛЕНА В ЯРОСТИ!")
        if self.stage == "mourgarth_outro":
            self.stage = "mourgarth_fly_out"
            self.stage_timer = 2.2
            self.player.pending_sfx.append("aircraft_fly")
            return WaveEvent(banner_text="МОРГАРТ УЛЕТАЕТ...")
        return WaveEvent()

    def _deploy_mourgarth_squad(self) -> None:
        if self._deployed:
            return
        self._deployed = True
        gy = float(self.level.ground_y)
        drop_cx = max(460.0, min(980.0, self.dropship_x))
        # Classic 4-armed MourgarthBoss (500 HP, 50 dmg, 0.72s windup, 1.70s cd) + random unavoidable Masha-guitar wave!
        self.mourgarth = MourgarthBoss(
            drop_cx - 28.0,
            ground_y=gy,
            min_x=84.0,
            max_x=float(self.level.width - 84.0 - 56.0),
            enable_guitar_wave=True,
        )
        # 4 Morgart Robots with INFINITE fireballs & 5.0-second cooldown!
        offsets = (-205.0, -108.0, 112.0, 212.0)
        init_cds = (1.5, 2.8, 4.0, 5.0)
        self.robots = []
        for idx, (ox, cd) in enumerate(zip(offsets, init_cds)):
            rx = max(92.0, min(float(self.level.width - 116.0), drop_cx + ox))
            rob = MorgartRobot(
                rx,
                gy - 42.0,
                initial_weak_zone="head" if idx % 2 == 0 else "back",
                fireballs_left=0,
                infinite_fireballs=True,
                fireball_cooldown=5.0,
            )
            rob.fireball_cd = cd
            self.robots.append(rob)
        self.enemies = [self.mourgarth, *self.robots]

    def update(self, dt: float = 0.0, hold_interact: bool = False, interact_pressed: bool = False) -> WaveEvent:
        if self.phase_flash > 0.0:
            self.phase_flash = max(0.0, self.phase_flash - dt * 1.8)

        # Departing dropship climbs away into the twilight sky
        if self.dropship_visible and self.dropship_departing:
            self.dropship_y -= 135.0 * dt
            self.dropship_x += 95.0 * dt
            self.dropship_beam = max(0.0, self.dropship_beam - dt * 2.5)
            if self.dropship_y < -84.0:
                self.dropship_visible = False
                self.dropship_departing = False

        # Phase 1: Meet Lena on the central medium ruins platform
        if self.stage == "lena_approach":
            players = _director_players(self)
            near_lena = any(
                pl.x >= 500.0 and abs(pl.box.centerx - self.lena_x) <= 220.0
                for pl in players
            )
            if near_lena:
                nearest = min(players, key=lambda pl: abs(pl.box.centerx - self.lena_x))
                self.lena_facing = -1 if nearest.box.centerx <= self.lena_x else 1
                self.lena_angry = True
                self.stage = "lena_talk"
                return WaveEvent(
                    dialogue_lines=list(RUINS_LENA_INTRO),
                    dialogue_speaker="lena",
                    banner_text="ВСТРЕЧА В РУИНАХ",
                )
            return WaveEvent()

        # Phase 1b: Dramatic Lena -> 3x Salamander transformation!
        if self.stage == "lena_transform":
            self.stage_timer -= dt
            self.transform_progress = min(1.0, 1.0 - max(0.0, self.stage_timer) / 2.05)
            if self.stage_timer <= 0.0:
                self.lena_visible = False
                self.phase_flash = 0.85
                self.salamander = ShadowLizard(
                    self.lena_x - 24.0,
                    126.0 - 38.0,
                    power_mult=3.0,
                    enable_stealth_clones=True,
                )
                self.enemies = [self.salamander]
                self.stage = "salamander_fight"
                self.player.pending_sfx.append("boss_explode")
                return WaveEvent(banner_text="ЛЕНА ПРЕВРАТИЛАСЬ В САЛАМАНДРУ (×3)!")
            return WaveEvent()

        # Phase 1c: Fight 3x Salamander (with Kira-style stealth & identical illusion clones!)
        if self.stage == "salamander_fight":
            sal = self.salamander
            if sal is not None and sal.alive and sal.pending_clones:
                live_clones = sum(1 for e in self.enemies if isinstance(e, ShadowLizard) and e.is_illusion_clone and e.alive)
                room = max(0, 6 - live_clones)
                if room > 0:
                    self.enemies.extend(sal.pending_clones[:room])
                sal.pending_clones.clear()
            # Prune evaporated illusion clones cleanly
            self.enemies = [
                e for e in self.enemies
                if not (isinstance(e, ShadowLizard) and e.is_illusion_clone and not e.alive)
            ]
            sal_down = (
                sal is None
                or not sal.alive
                or sal.hp <= 0
                or sal.state in ("collapse", "getup", "taunt", "flee", "fled")
            )
            if sal_down:
                if sal is not None:
                    sal.alive = False
                    sal.hp = 0
                self.enemies = []
                self.stage = "dropship_arrive"
                self.stage_timer = 2.45
                self.dropship_visible = True
                self.dropship_departing = False
                self.dropship_beam = 0.0
                target_x = max(540.0, min(920.0, self.player.x + 180.0))
                self._dropship_target_x = target_x
                self.dropship_x = target_x + 340.0
                self.dropship_y = -48.0
                self.player.pending_sfx.append("aircraft_fly")
                return WaveEvent(
                    banner_text="САЛАМАНДРА ПОВЕРЖЕНА! ПРИЛЕТАЕТ МОРГАРТ!",
                    play_victory_sfx=True,
                )
            return WaveEvent()

        # Phase 2a: Mourgarth + 4 infinite-fireball robots descend by transport!
        if self.stage == "dropship_arrive":
            self.dropship_x += (self._dropship_target_x - self.dropship_x) * min(1.0, dt * 3.4)
            self.dropship_y += (54.0 - self.dropship_y) * min(1.0, dt * 3.2)
            self.stage_timer -= dt
            if self.stage_timer <= 0.72:
                self.dropship_beam = min(1.0, self.dropship_beam + dt * 3.0)
            if self.stage_timer <= 0.0:
                self._deploy_mourgarth_squad()
                self.stage = "mourgarth_fight"
                self.dropship_departing = True
                self.phase_flash = 0.80
                self.player.pending_sfx.append("karkinos_roar")
                return WaveEvent(banner_text="МОРГАРТ (500 HP) И 4 РОБОТА С ФАЕРБОЛЛАМИ!")
            return WaveEvent()

        # Phase 2b: Fight Mourgarth (4 arms + random guitar wave!) & 4 infinite-fireball robots!
        if self.stage == "mourgarth_fight":
            self.enemies = [e for e in self.enemies if e.alive]
            all_defeated = (
                (self.mourgarth is None or not self.mourgarth.alive)
                and all(not r.alive for r in self.robots)
            )
            if all_defeated:
                self.enemies = []
                # Clear any active levitation cleanly before outro dialogue
                for pl in _director_players(self):
                    pl.guitar_levitate_timer = 0.0
                self.mourgarth_outro_visible = True
                self.mourgarth_outro_x = self.mourgarth.box.centerx if self.mourgarth is not None else 730.0
                self.mourgarth_outro_y = float(self.level.ground_y - 118.0)
                self.stage = "mourgarth_outro"
                return WaveEvent(
                    banner_text="ВСЕ ВРАГИ ПОВЕРЖЕНЫ!",
                    dialogue_lines=list(RUINS_MOURGARTH_OUTRO),
                    dialogue_speaker="mourgarth",
                    play_victory_sfx=True,
                )
            return WaveEvent()

        # Phase 3: Mourgarth rises & flies away into the twilight sky -> Level 22 Complete!
        if self.stage == "mourgarth_fly_out":
            self.stage_timer -= dt
            self.mourgarth_outro_y -= 175.0 * dt
            self.mourgarth_outro_x += 72.0 * dt
            if self.stage_timer <= 0.0:
                self.mourgarth_outro_visible = False
                self.stage = "finished"
                return WaveEvent(
                    banner_text="УРОВЕНЬ 22 ПРОЙДЕН!",
                    open_level_complete=True,
                    play_victory_sfx=True,
                )
            return WaveEvent()

        return WaveEvent()

    def spawn_sparring_dummy(self) -> bool:
        return False

    @property
    def objective_text(self) -> str:
        if self.stage in ("lena_approach", "lena_talk", "lena_transform"):
            return "Пройди по платформам к Лене"
        if self.stage == "salamander_fight":
            hp = self.salamander.hp if (self.salamander and self.salamander.alive) else 0
            return f"Саламандра (×3): {hp} HP"
        if self.stage == "dropship_arrive":
            return "Прилетает Моргарт!"
        if self.stage == "mourgarth_fight":
            alive_r = sum(1 for r in self.robots if r.alive)
            m_txt = f"Моргарт {self.mourgarth.hp}/{self.mourgarth.max_hp}" if (self.mourgarth and self.mourgarth.alive) else "Моргарт повержен"
            return f"{m_txt} • Роботов: {alive_r}/4"
        if self.stage in ("mourgarth_outro", "mourgarth_fly_out"):
            return "Моргарт улетает..."
        return "Уровень пройден!"


class SalamanderPalaceDirector:
    """Level 23: Salamander's Palace — Same 2-floor dark-tech castle hall as Mourgarth's Throne Room,
    exclusively playable as Art!
    - Instead of Mourgarth, Boss Salamander (4x stronger than Level 2 across all stats: 100 HP, 40 dmg,
      4x speed, full stealth invisibility & identical illusion clones!) reigns alone as a true Game Boss.
    - Upon defeat: all clones vanish, Salamander declares 'Финал близок.' and departs -> Level 23 Complete!"""

    def __init__(self, level: LevelData, player: Player, backvit: Optional[BackvitNPC] = None, peaceful: bool = False) -> None:
        self.level = level
        self.player = player
        self.backvit = backvit
        self.peaceful = peaceful
        self.prosperous_village = False
        self.exit_pipe_active = False

        # Stages: boss_intro | boss_fight | boss_outro | boss_flee | finished
        self.stage = "boss_intro"
        self.stage_timer = 2.15
        self.enemies: list = []
        self.salamander: Optional[ShadowLizard] = None
        self.phase_flash = 0.0

    def start_level(self) -> WaveEvent:
        if self.backvit is not None:
            self.backvit.visible = False
        if self.peaceful:
            self.stage = "finished"
            return WaveEvent(
                banner_text="SALAMANDER'S PALACE (МИРНЫЙ)",
                bark_text="",
                open_level_complete=True,
                play_victory_sfx=True,
            )
        self.stage = "boss_intro"
        self.stage_timer = 2.15
        return WaveEvent(
            banner_text="SALAMANDER'S PALACE",
            bark_text="",
        )

    def on_enemy_killed(self, enemy) -> None:
        pass

    def on_dialogue_finished(self) -> WaveEvent:
        if self.stage == "boss_outro":
            # v0.24.0: Salamander does NOT flee at the end of Level 23 — she stays as an ally!
            self.stage = "finished"
            return WaveEvent(
                banner_text="СОЮЗ ПРОТИВ МОРГАРТА!",
                open_level_complete=True,
                play_victory_sfx=True,
            )
        return WaveEvent()

    def update(self, dt: float = 0.0, hold_interact: bool = False, interact_pressed: bool = False) -> WaveEvent:
        if self.phase_flash > 0.0:
            self.phase_flash = max(0.0, self.phase_flash - dt * 1.8)

        if self.stage == "boss_intro":
            self.stage_timer -= dt
            if self.stage_timer <= 0.0:
                self.salamander = ShadowLizard(
                    760.0,
                    24.0,
                    power_mult=5.0,
                    enable_stealth_clones=True,
                )
                self.enemies = [self.salamander]
                self.stage = "boss_fight"
                self.phase_flash = 0.72
                self.player.pending_sfx.append("karkinos_roar")
                return WaveEvent(banner_text="БОСС: САЛАМАНДРА (×5)!")
            return WaveEvent()

        if self.stage == "boss_fight":
            sal = self.salamander
            if sal is not None and sal.alive and sal.pending_clones:
                live_clones = sum(
                    1 for e in self.enemies if isinstance(e, ShadowLizard) and e.is_illusion_clone and e.alive
                )
                room = max(0, 6 - live_clones)
                if room > 0:
                    self.enemies.extend(sal.pending_clones[:room])
                sal.pending_clones.clear()
            self.enemies = [
                e for e in self.enemies
                if not (isinstance(e, ShadowLizard) and e.is_illusion_clone and not e.alive)
            ]
            sal_down = (
                sal is None
                or not sal.alive
                or sal.hp <= 0
                or sal.state in ("collapse", "getup", "taunt", "flee", "fled")
            )
            if sal_down:
                if sal is not None:
                    sal.stealth_timer = 0.0
                    sal.state = "taunt"
                    sal.taunt_triggered = False
                    sal.facing = -1 if self.player.box.centerx <= sal.box.centerx else 1
                    self.enemies = [sal]
                else:
                    self.enemies = []
                self.stage = "boss_outro"
                return WaveEvent(
                    banner_text="БОСС САЛАМАНДРА ПОВЕРЖЕНА!",
                    dialogue_lines=list(PALACE_SALAMANDER_OUTRO),
                    dialogue_speaker="lizard",
                    play_victory_sfx=True,
                )
            return WaveEvent()

        if self.stage == "boss_flee":
            self.stage_timer -= dt
            fled = self.salamander is None or self.salamander.fled_done or self.stage_timer <= 0.0
            if fled:
                self.enemies = []
                self.stage = "finished"
                return WaveEvent(
                    banner_text="УРОВЕНЬ 23 ПРОЙДЕН!",
                    open_level_complete=True,
                    play_victory_sfx=True,
                )
            return WaveEvent()

        return WaveEvent()

    def spawn_sparring_dummy(self) -> bool:
        return False

    @property
    def objective_text(self) -> str:
        if self.stage == "boss_intro":
            return "Замок Моргарта..."
        if self.stage == "boss_fight":
            hp = self.salamander.hp if (self.salamander and self.salamander.alive) else 0
            mhp = self.salamander.max_hp if self.salamander else 125
            return f"Босс Саламандра (×5): {hp}/{mhp}"
        if self.stage in ("boss_outro", "boss_flee"):
            return "Финал близок..."
        return "Уровень пройден!"


class ShowdownDirector:
    """Level 24: Showdown — Massive multi-act siege!
    Act 1 (zone='palace'): Starts inside Salamander's Palace amidst shaking & falling stone debris (visual only).
      Salamander (or Lena herself if playing Lena — NO separate Salamander!) warns Mourgarth has arrived -> cut to courtyard!
    Act 2 (zone='courtyard'): Huge castle courtyard with pipes & cables; Mourgarth's giant Mothership hovers on the LEFT!
      - Deploys 5 Flying Morgart Robots (now with infinite fireballs!) while Mothership fires dodgeable 25 HP explosive missiles!
      - Mid-battle: Salamander summons 2 red-orange Ally Morgart Robots (or they arrive automatically if playing Lena!) who fight ON THE PLAYER'S SIDE!
    Act 3 (Vic ONLY!): After defeating all 5 flying robots, an unavoidable missile barrage blasts Vic -> Vic freezes in amber ->
      Vell leaps down, sacrifices her life energy to free & heal Vic, says 'Прости...' WITHOUT Morse code, turns into a
      yellow butterfly and dissolves into golden light -> Vic unlocks his 2x Exoskeleton ([E]) for this level!
    Act 4 (Climax Boss): Colossal 500 HP Giant Robot from Level 4 slams 50 HP giant fists onto the platform —
      players must smash its slammed fists to destroy it -> Level 24 Complete!"""

    def __init__(self, level: LevelData, player: Player, backvit: Optional[BackvitNPC] = None, peaceful: bool = False) -> None:
        self.level = level
        self.player = player
        self.backvit = backvit
        self.peaceful = peaceful
        self.prosperous_village = False
        self.exit_pipe_active = False

        self.zone = "palace"  # "palace" -> "courtyard"
        # Stages: palace_rumble | palace_talk | courtyard_arrive | courtyard_siege | allies_talk |
        #         post_siege_breath | vic_barrage | vic_amber | vell_jump | vell_forgive |
        #         vell_butterfly | vic_exo_talk | fist_boss_fight | boss_collapse | finished
        self.stage = "palace_rumble"
        self.stage_timer = 3.2
        self.enemies: list = []
        self.allies: List[AllyMorgartRobot] = []
        self.ally_projectiles: list = []  # kept empty (allies are pure melee, NO fireballs!)
        self.ally_hit_events: List[tuple[float, float]] = []
        self.missiles: List[ShowdownMissile] = []
        self.fist_boss: Optional[HecatoncheirFistBoss] = None

        # Salamander ally NPC (NEVER shown when playing Lena, since Lena IS Salamander!)
        self.salamander_npc_visible = False
        self.salamander_npc_x = 560.0
        self.salamander_npc_facing = -1

        # Hovering Mothership on left of courtyard
        self.ship_visible = False
        self.ship_x = -160.0
        self.ship_y = 50.0
        self.ship_retreating = False
        self.missile_cd = 2.9
        self.robots_deployed = 0
        self.robots_total = 5
        self.robot_deploy_cd = 2.8
        self.allies_spawned = False
        self.allies_trigger_timer = 4.2

        # Vic-only amber + Vell sacrifice cutscene state
        self.vic_amber_progress = 0.0  # 0.0 -> 1.0 amber encasement around Vic!
        self.vell_visible = False
        self.vell_state = "hidden"  # hidden | jump_in | heal_beam | kneel | butterfly | dissolved
        self.vell_x = 640.0
        self.vell_y = -28.0
        self.vell_alpha = 1.0

        # Falling palace rumble debris (cosmetic, 0 damage!)
        self.debris: List[List[float]] = []  # [x, y, vy, size]
        self.explosion_events: List[tuple[float, float]] = []
        self.phase_flash = 0.0
        self.snap_camera_requested = False
        self._rng = random.Random(2401)

    def _is_lena_playing(self) -> bool:
        return any(pl.hero_id == "lena" for pl in _director_players(self))

    def _has_vic_player(self) -> bool:
        return any(pl.hero_id == "vic" for pl in _director_players(self))

    def _vic_player(self) -> Player:
        for pl in _director_players(self):
            if pl.hero_id == "vic":
                return pl
        return self.player

    def start_level(self) -> WaveEvent:
        if self.backvit is not None:
            self.backvit.visible = False
        if self.peaceful:
            self.zone = "courtyard"
            self.ship_visible = True
            self.ship_x = 136.0
            self.stage = "finished"
            return WaveEvent(
                banner_text="SHOWDOWN (МИРНЫЙ)",
                bark_text="",
                open_level_complete=True,
                play_victory_sfx=True,
            )
        self.zone = "palace"
        self.stage = "palace_rumble"
        self.stage_timer = 3.2
        self.salamander_npc_visible = not self._is_lena_playing()
        self.salamander_npc_x = self.player.x + 125.0
        self.salamander_npc_facing = -1
        self.player.pending_sfx.append("karkinos_slam")
        return WaveEvent(
            banner_text="SHOWDOWN",
            bark_text="",
        )

    def on_enemy_killed(self, enemy) -> None:
        pass

    def _deploy_one_flying_robot(self, idx: int) -> None:
        fx = self.ship_x + 92.0 + (idx % 2) * 34.0
        fy = 82.0 + (idx % 3) * 18.0
        fr = FlyingMorgartRobot(
            fx,
            hover_y=fy,
            initial_dive_cd=1.4 + (idx % 2) * 0.65,
            initial_weak_zone="head" if idx % 2 == 0 else "back",
            infinite_fireballs=True,
            fireball_cooldown=5.0,
        )
        fr.ground_y = float(self.level.ground_y)
        fr.fireball_cd = 2.6 + (idx % 3) * 0.9
        self.enemies.append(fr)
        self.robots_deployed += 1

    def _enter_courtyard_siege(self) -> WaveEvent:
        self.zone = "courtyard"
        self.stage = "courtyard_arrive"
        self.stage_timer = 2.6
        self.phase_flash = 0.85
        self.snap_camera_requested = True
        self.debris.clear()
        self.ship_visible = True
        self.ship_x = -160.0
        self.ship_y = 50.0
        self.ship_retreating = False
        self.salamander_npc_visible = not self._is_lena_playing()
        self.salamander_npc_x = 1240.0
        self.salamander_npc_facing = -1

        self.player.x = 680.0
        self.player.y = float(self.level.ground_y - self.player.h)
        self.player.facing = -1
        _sync_p2_beside_p1(self, 28.0)

        self.enemies = []
        self.robots_deployed = 0
        self.robot_deploy_cd = 2.8
        self.missile_cd = 3.0
        self.allies_trigger_timer = 4.2
        self.player.pending_sfx.append("aircraft_fly")
        return WaveEvent(banner_text="ДВОР ЗАМКА — КОРАБЛЬ МОРГАРТА ПРИБЛИЖАЕТСЯ!")

    def _spawn_salamander_allies(self) -> WaveEvent:
        if self.allies_spawned:
            return WaveEvent()
        self.allies_spawned = True
        gy = float(self.level.ground_y)
        self.allies = [
            AllyMorgartRobot(1140.0, gy - 42.0),
            AllyMorgartRobot(1210.0, gy - 42.0),
        ]
        self.player.pending_sfx.append("crystal_chime")
        return WaveEvent(banner_text="2 РОБОТА САЛАМАНДРЫ ПРИШЛИ НА ПОМОЩЬ!")

    def _spawn_fist_boss(self) -> WaveEvent:
        self.missiles.clear()
        self.fist_boss = HecatoncheirFistBoss(
            center_x=860.0,
            ground_y=float(self.level.ground_y),
            min_x=210.0,
            max_x=float(self.level.width - 140.0),
        )
        self.enemies = [self.fist_boss]
        self.stage = "fist_boss_fight"
        self.phase_flash = 0.85
        self.player.pending_sfx.append("karkinos_roar")
        return WaveEvent(banner_text="БОСС: ГИГАНТСКИЙ РОБОТ (500 HP) — БЕЙ ПО КУЛАКАМ!")

    def on_dialogue_finished(self) -> WaveEvent:
        if self.stage == "palace_talk":
            return self._enter_courtyard_siege()
        if self.stage == "allies_talk":
            self.stage = "courtyard_siege"
            return self._spawn_salamander_allies()
        if self.stage == "vell_forgive":
            self.stage = "vell_butterfly"
            self.stage_timer = 2.2
            self.vell_state = "butterfly"
            self.vell_alpha = 1.0
            self.player.pending_sfx.append("crystal_chime")
            return WaveEvent(banner_text="ВЕЛЛ РАСТВОРИЛАСЬ В СВЕТЕ...")
        if self.stage == "vic_exo_talk":
            return self._spawn_fist_boss()
        return WaveEvent()

    def _launch_dodgeable_missile(self, target_pl: Player) -> None:
        sx = self.ship_x + 92.0
        sy = self.ship_y + 52.0
        tx = max(240.0, min(float(self.level.width - 120.0), target_pl.box.centerx + self._rng.uniform(-22.0, 22.0)))
        ty = float(self.level.ground_y - 6.0)
        dx = tx - sx
        dy = ty - sy
        mag = max(1.0, math.hypot(dx, dy))
        spd = 220.0
        self.missiles.append(
            ShowdownMissile(
                x=sx,
                y=sy,
                vx=(dx / mag) * spd,
                vy=(dy / mag) * spd,
                target_x=tx,
                target_y=ty,
                damage=25,
                unavoidable=False,
            )
        )
        self.player.pending_sfx.append("rocket_whoosh")

    def _update_missiles(self, dt: float) -> None:
        players = _director_players(self)
        for m in self.missiles:
            if m.exploded:
                m.explosion_timer -= dt
                if m.explosion_timer <= 0.0:
                    m.alive = False
                continue
            m.x += m.vx * dt
            m.y += m.vy * dt
            hit_ground = m.y >= m.target_y
            hit_player = None
            for pl in players:
                if pl.alive and m.box.intersects(pl.box):
                    hit_player = pl
                    break
            if hit_player is not None or hit_ground:
                m.exploded = True
                m.explosion_timer = 0.36
                self.explosion_events.append((m.x, m.y))
                self.player.pending_sfx.append("boss_explode")
                if not m.unavoidable:
                    # 25 HP explosion blast radius (dodgeable — hits players AND ally robots!)
                    for pl in players:
                        if pl.alive and math.hypot(pl.box.centerx - m.x, pl.box.centery - m.y) <= 32.0:
                            pl.take_damage(m.damage, attacker_x=m.x, hit_side_override="top")
                    for ally in self.allies:
                        if ally.alive and math.hypot(ally.box.centerx - m.x, ally.box.centery - m.y) <= 36.0:
                            ally.take_damage_ally(m.damage, attacker_x=m.x)
        self.missiles = [m for m in self.missiles if m.alive]

    def update(self, dt: float = 0.0, hold_interact: bool = False, interact_pressed: bool = False) -> WaveEvent:
        if self.phase_flash > 0.0:
            self.phase_flash = max(0.0, self.phase_flash - dt * 1.5)
        self.explosion_events.clear()
        self.ally_hit_events.clear()

        # --- Act 1: Rumble inside Salamander's Palace ---
        if self.zone == "palace":
            if self.stage == "palace_rumble":
                self.stage_timer -= dt
                # Spawn harmless falling ceiling stones & dust particles
                if len(self.debris) < 28 and self._rng.random() < 0.65:
                    self.debris.append([self._rng.uniform(40.0, 920.0), -6.0, self._rng.uniform(125.0, 215.0), self._rng.uniform(2.0, 4.5)])
                for d in self.debris:
                    d[1] += d[2] * dt
                self.debris = [d for d in self.debris if d[1] < self.level.ground_y + 10.0]
                if self.stage_timer <= 0.0:
                    self.stage = "palace_talk"
                    if self._is_lena_playing():
                        return WaveEvent(
                            dialogue_lines=list(SHOWDOWN_RUMBLE_LENA),
                            dialogue_speaker="lena",
                            banner_text="МОРГАРТ ПРИЛЕТЕЛ!",
                        )
                    return WaveEvent(
                        dialogue_lines=list(SHOWDOWN_RUMBLE_SALAMANDER),
                        dialogue_speaker="lizard",
                        banner_text="МОРГАРТ ПРИЛЕТЕЛ!",
                    )
            return WaveEvent()

        # --- Act 2..4: Castle Courtyard Siege ---
        if self.stage == "courtyard_arrive":
            self.stage_timer -= dt
            t = 1.0 - max(0.0, self.stage_timer) / 2.6
            ease = 1.0 - (1.0 - t) ** 2
            self.ship_x = -160.0 + (136.0 - (-160.0)) * ease
            if self.stage_timer <= 0.0:
                self.ship_x = 136.0
                self.stage = "courtyard_siege"
                # Deploy opening pair of Flying Morgart Robots smoothly; remaining 3 deploy over time!
                self._deploy_one_flying_robot(0)
                self._deploy_one_flying_robot(1)
                self.robot_deploy_cd = 2.8
                self.missile_cd = 2.8
                self.allies_trigger_timer = 4.2
                self.player.pending_sfx.append("karkinos_roar")
                return WaveEvent(banner_text="ШТУРМ — 5 ЛЕТАЮЩИХ РОБОТОВ И РАКЕТЫ!")
            return WaveEvent()

        if self.ship_retreating and self.ship_visible:
            self.ship_x -= 130.0 * dt
            self.ship_y -= 52.0 * dt
            if self.ship_x < -280.0:
                self.ship_visible = False

        # Update Salamander's 2 red-orange Ally Robots (pure melee — jump-slash flyers AND hammer boss fists!)
        if self.allies:
            for ally in self.allies:
                ally.update_ally(dt, self.enemies, self.level.solids, self.level.platforms, float(self.level.width))
                if ally.hit_events:
                    self.ally_hit_events.extend(ally.hit_events)
                    ally.hit_events.clear()
                if ally.pending_sfx:
                    self.player.pending_sfx.extend(ally.pending_sfx)
                    ally.pending_sfx.clear()
                # Hostile flying robots diving close can also strike ally robots!
                if ally.alive:
                    for enemy in self.enemies:
                        if isinstance(enemy, FlyingMorgartRobot) and enemy.alive and enemy.state == "dive":
                            if enemy.box.intersects(ally.box):
                                ally.take_damage_ally(10, attacker_x=enemy.box.centerx)

        self._update_missiles(dt)

        if self.stage == "courtyard_siege":
            # Staggered deployment of the remaining Flying Morgart Robots up to 5 total (much better pacing!)
            if self.robots_deployed < self.robots_total:
                self.robot_deploy_cd -= dt
                if self.robot_deploy_cd <= 0.0:
                    self._deploy_one_flying_robot(self.robots_deployed)
                    self.robot_deploy_cd = 2.8
                    self.player.pending_sfx.append("aircraft_fly")

            # Periodic dodgeable 25 HP missiles from hovering Mothership (unhurried rhythm!)
            self.missile_cd -= dt
            if self.missile_cd <= 0.0:
                self.missile_cd = self._rng.uniform(2.7, 3.5)
                living = [p for p in _director_players(self) if p.alive]
                if living:
                    self._launch_dodgeable_missile(self._rng.choice(living))

            # Trigger Salamander's 2 red-orange Ally Robots mid-battle!
            if not self.allies_spawned:
                self.allies_trigger_timer -= dt
                if self.allies_trigger_timer <= 0.0:
                    if self._is_lena_playing():
                        # Lena IS Salamander -> no separate Salamander dialogue; her 2 red-orange robots join right in!
                        return self._spawn_salamander_allies()
                    self.stage = "allies_talk"
                    return WaveEvent(
                        dialogue_lines=list(SHOWDOWN_ALLIES_SALAMANDER),
                        dialogue_speaker="lizard",
                    )

            self.enemies = [e for e in self.enemies if e.alive]
            if not self.enemies and self.robots_deployed >= self.robots_total:
                # All 5 Flying Morgart Robots defeated -> short cinematic breather before next phase!
                self.missiles.clear()
                self.stage = "post_siege_breath"
                self.stage_timer = 2.0
                return WaveEvent(banner_text="ВСЕ 5 РОБОТОВ ПОВЕРЖЕНЫ!")
            return WaveEvent()

        if self.stage == "post_siege_breath":
            self.stage_timer -= dt
            if self.stage_timer <= 0.0:
                if self._has_vic_player():
                    self.stage = "vic_barrage"
                    self.stage_timer = 2.2
                    self.missiles.clear()
                    vic_pl = self._vic_player()
                    for k in range(7):
                        sx = self.ship_x + 70.0 + k * 14.0
                        sy = self.ship_y + 38.0 + (k % 3) * 14.0
                        dx = vic_pl.box.centerx - sx
                        dy = vic_pl.box.centery - sy
                        mag = max(1.0, math.hypot(dx, dy))
                        spd = 235.0 + k * 18.0
                        self.missiles.append(
                            ShowdownMissile(
                                x=sx,
                                y=sy,
                                vx=(dx / mag) * spd,
                                vy=(dy / mag) * spd,
                                target_x=vic_pl.box.centerx,
                                target_y=vic_pl.box.centery,
                                damage=0,
                                unavoidable=True,
                            )
                        )
                    self.player.pending_sfx.append("rocket_whoosh")
                    return WaveEvent(banner_text="МАССИРОВАННЫЙ РАКЕТНЫЙ ЗАЛП ПО ВИКУ!")
                return self._spawn_fist_boss()
            return WaveEvent()

        # --- Act 3 (Vic ONLY): Unavoidable barrage -> Amber freeze -> Vell jumps down & sacrifices herself! ---
        if self.stage == "vic_barrage":
            self.stage_timer -= dt
            vic_pl = self._vic_player()
            vic_pl.vx = 0.0
            if self.stage_timer <= 0.0 or (self.stage_timer < 1.0 and all(m.exploded for m in self.missiles)):
                self.missiles.clear()
                self.stage = "vic_amber"
                self.stage_timer = 2.8
                self.vic_amber_progress = 0.0
                # Almost fatal hit — leaves Vic near death while encasing him in realistic amber crystal!
                vic_pl._hp = max(1.0, min(vic_pl._hp, max(5.0, vic_pl.max_hp * 0.08)))
                vic_pl.hp = int(round(vic_pl._hp))
                self.phase_flash = 0.75
                self.player.pending_sfx.append("boss_explode")
                return WaveEvent(banner_text="ВИК ЗАМЕРЗАЕТ В ЯНТАРЕ!")
            return WaveEvent()

        if self.stage == "vic_amber":
            self.stage_timer -= dt
            self.vic_amber_progress = min(1.0, 1.0 - max(0.0, self.stage_timer) / 2.8)
            if self.stage_timer <= 0.0:
                vic_pl = self._vic_player()
                self.stage = "vell_jump"
                self.stage_timer = 2.7
                self.vell_visible = True
                self.vell_state = "jump_in"
                self.vell_x = vic_pl.box.centerx + 48.0
                self.vell_y = -28.0
                self.vell_alpha = 1.0
                self.player.pending_sfx.append("jump")
                return WaveEvent(banner_text="ВЕЛЛ ПРИХОДИТ НА ПОМОЩЬ!")
            return WaveEvent()

        if self.stage == "vell_jump":
            self.stage_timer -= dt
            vic_pl = self._vic_player()
            gy = float(self.level.ground_y - 34.0)
            if self.vell_state == "jump_in":
                self.vell_y = min(gy, self.vell_y + 320.0 * dt)
                if self.vell_y >= gy:
                    self.vell_state = "heal_beam"
                    self.player.pending_sfx.append("crystal_chime")
            else:
                # Vell channels her life energy into Vic -> realistic amber fractures & shatters, healing Vic fully!
                self.vic_amber_progress = max(0.0, self.vic_amber_progress - dt * 0.72)
                vic_pl._hp = min(float(vic_pl.max_hp), vic_pl._hp + vic_pl.max_hp * 0.75 * dt)
                vic_pl.hp = int(round(vic_pl._hp))
            if self.stage_timer <= 0.0:
                self.vic_amber_progress = 0.0
                vic_pl._hp = float(vic_pl.max_hp)
                vic_pl.hp = vic_pl.max_hp
                self.vell_state = "kneel"
                self.stage = "vell_forgive"
                return WaveEvent(
                    dialogue_lines=list(SHOWDOWN_VELL_SACRIFICE),
                    dialogue_speaker="vell_unmasked",
                )
            return WaveEvent()

        if self.stage == "vell_butterfly":
            self.stage_timer -= dt
            self.vell_y -= 38.0 * dt
            self.vell_alpha = max(0.0, self.stage_timer / 2.2)
            if self.stage_timer <= 0.0:
                self.vell_visible = False
                self.vell_state = "dissolved"
                # Unlock Vic's 2x Exoskeleton ([E]) for THIS level!
                for pl in _director_players(self):
                    if pl.hero_id == "vic":
                        pl.vic_exo_unlocked = True
                self.stage = "vic_exo_talk"
                return WaveEvent(
                    dialogue_lines=list(SHOWDOWN_VIC_EXO_READY),
                    dialogue_speaker="backvit",
                    banner_text="ВИК: [E] — ЭКЗОСКЕЛЕТ (×2 КО ВСЕМ ПАРАМЕТРАМ)!",
                    play_victory_sfx=True,
                )
            return WaveEvent()

        # --- Act 4: Colossal 500 HP Giant Fist Robot Boss! ---
        if self.stage == "fist_boss_fight":
            self.enemies = [e for e in self.enemies if e.alive]
            if self.fist_boss is None or not self.fist_boss.alive:
                self.enemies = []
                self.ship_retreating = True
                self.stage = "boss_collapse"
                self.stage_timer = 2.2
                self.phase_flash = 0.90
                self.player.pending_sfx.append("boss_explode")
                return WaveEvent(banner_text="ГИГАНТСКИЙ РОБОТ ПОВЕРЖЕН!", play_victory_sfx=True)
            return WaveEvent()

        if self.stage == "boss_collapse":
            self.stage_timer -= dt
            if self.fist_boss is not None and self._rng.random() < 0.25:
                self.explosion_events.append(
                    (
                        self.fist_boss.box.centerx + self._rng.uniform(-60.0, 60.0),
                        self.fist_boss.box.centery + self._rng.uniform(-50.0, 40.0),
                    )
                )
            if self.stage_timer <= 0.0:
                self.stage = "finished"
                return WaveEvent(
                    banner_text="УРОВЕНЬ 24 ПРОЙДЕН!",
                    open_level_complete=True,
                    play_victory_sfx=True,
                )
            return WaveEvent()

        return WaveEvent()

    def spawn_sparring_dummy(self) -> bool:
        return False

    @property
    def is_cutscene_locked(self) -> bool:
        return self.stage in ("palace_rumble", "courtyard_arrive", "vic_barrage", "vic_amber", "vell_jump", "vell_butterfly")

    @property
    def objective_text(self) -> str:
        if self.stage in ("palace_rumble", "palace_talk"):
            return "Грохот в замке — прилетел Моргарт!"
        if self.stage == "courtyard_arrive":
            return "Корабль Моргарта подлетает к замку..."
        if self.stage in ("courtyard_siege", "allies_talk"):
            rem = sum(1 for e in self.enemies if e.alive) + max(0, self.robots_total - self.robots_deployed)
            return f"Уклоняйся от ракет • Роботов: {rem}/5"
        if self.stage == "post_siege_breath":
            return "Передышка..."
        if self.stage in ("vic_barrage", "vic_amber", "vell_jump", "vell_forgive", "vell_butterfly"):
            return "Жертва Велл..."
        if self.stage == "fist_boss_fight" and self.fist_boss is not None:
            return f"Гигантский Робот {self.fist_boss.hp}/{self.fist_boss.max_hp} — бей по кулакам!"
        return "Уровень пройден!"


class FinalDirector:
    """Level 25: Final — Grand 16-bit Finale in a vast overcast nighttime Petersburg courtyard-well (дом-колодец)!
    - Playable by ALL 5 heroes including Lena.
    - Centerpiece: Colossal Mourgarth Throne built from tangled pipes, cables & salvaged tech at x=720.
    - Act 1 (courtyard_intro -> intro_talk -> citizens_wave):
      Mourgarth sits upon his pipe-and-cable throne controlling 25 distinct floating Petersburg citizens
      with glowing blue eyes (25 HP, 5 dmg each), deployed cleanly in waves (up to 7 active at once).
    - Act 2 (boss_breather -> boss_talk -> boss_fight):
      Mourgarth rises into flight as FinalMourgarthBoss (500 HP), uniting BOTH Mourgarths in one flying form
      (4-arm 50 HP dives + rare guitar wave + Art's 50 HP shield + Kira's Crossbow + Phil's Staff + Scepter quake).
    - Act 3 (Finale):
      * LENA branch: As Mourgarth falls, his dying red mouth beam encases Lena in realistic amber ->
        Mourgarth permanently dies, level counts as COMPLETED with the 'ПОРАЖЕНИЕ' title (just like Masha on L14!).
      * OTHER HEROES branch: Mourgarth permanently dies (NO resurrection!) amidst final explosions & dawn glow ->
        Backvit finale speech -> Level 25 Final Complete!"""

    def __init__(self, level: LevelData, player: Player, backvit: Optional[BackvitNPC] = None, peaceful: bool = False) -> None:
        self.level = level
        self.player = player
        self.backvit = backvit
        self.peaceful = peaceful
        self.prosperous_village = False
        self.exit_pipe_active = False

        # Stages: courtyard_intro | intro_talk | citizens_wave | boss_breather | boss_talk |
        #         boss_fight | lena_beam | lena_amber_talk | boss_final_death | victory_talk | finished
        self.stage = "courtyard_intro"
        self.stage_timer = 2.6
        self.enemies: list = []
        self.throne_x = 720.0
        self.mourgarth_seated = True
        self.mourgarth: Optional[FinalMourgarthBoss] = None

        # 25 unique mind-controlled floating Petersburg citizens
        self.citizens_total = 25
        self.citizens_spawned = 0
        self.citizens_freed = 0
        self.citizen_spawn_cd = 0.0
        self.max_concurrent_citizens = 7

        # Lena amber finale & Mourgarth permanent death cutscene state
        self.red_beam_progress = 0.0
        self.lena_amber_progress = 0.0
        self.lena_sealed_in_amber = False
        self.death_x = 720.0
        self.death_y = 90.0
        self.death_alpha = 1.0
        self.dawn_progress = 0.0
        self.explosion_events: List[tuple[float, float]] = []
        self.phase_flash = 0.0
        self._rng = random.Random(2501)

    def _is_lena_playing(self) -> bool:
        return any(pl.hero_id == "lena" for pl in _director_players(self))

    def _lena_player(self) -> Player:
        for pl in _director_players(self):
            if pl.hero_id == "lena":
                return pl
        return self.player

    def start_level(self) -> WaveEvent:
        if self.backvit is not None:
            self.backvit.visible = False
        if self.peaceful:
            self.mourgarth_seated = False
            self.stage = "finished"
            return WaveEvent(
                banner_text="FINAL (МИРНЫЙ)",
                bark_text="",
                open_level_complete=True,
                play_victory_sfx=True,
            )
        self.stage = "courtyard_intro"
        self.stage_timer = 2.6
        self.mourgarth_seated = True
        return WaveEvent(
            banner_text="FINAL — ПЕТЕРБУРГ",
            bark_text="",
        )

    def _spawn_one_citizen(self) -> None:
        if self.citizens_spawned >= self.citizens_total:
            return
        vid = self.citizens_spawned
        self.citizens_spawned += 1
        # Emerge ominously from around the giant central throne & upper courtyard windows
        side = -1.0 if vid % 2 == 0 else 1.0
        sx = max(90.0, min(float(self.level.width - 110.0), self.throne_x + side * self._rng.uniform(70.0, 420.0)))
        sy = self._rng.uniform(42.0, 122.0)
        cit = PossessedCitizenEnemy(sx, sy, variant_id=vid)
        self.enemies.append(cit)

    def on_enemy_killed(self, enemy) -> None:
        if isinstance(enemy, PossessedCitizenEnemy):
            self.citizens_freed += 1

    def on_dialogue_finished(self) -> WaveEvent:
        if self.stage == "intro_talk":
            self.stage = "citizens_wave"
            # Opening wave of 6 distinct floating blue-eyed citizens (remaining deploy smoothly up to 25!)
            for _ in range(6):
                self._spawn_one_citizen()
            self.citizen_spawn_cd = 1.15
            self.player.pending_sfx.append("karkinos_roar")
            return WaveEvent(banner_text="ОСВОБОДИ 25 ЗАКОЛДОВАННЫХ ЛЮДЕЙ!")
        if self.stage == "boss_talk":
            self.mourgarth_seated = False
            self.mourgarth = FinalMourgarthBoss(
                x=self.throne_x - 28.0,
                ground_y=float(self.level.ground_y),
                min_x=86.0,
                max_x=float(self.level.width - 86.0),
            )
            self.enemies = [self.mourgarth]
            self.stage = "boss_fight"
            self.phase_flash = 0.85
            self.player.pending_sfx.append("karkinos_roar")
            return WaveEvent(banner_text="ФИНАЛЬНЫЙ БОСС: МОРГАРТ (500 HP)!")
        if self.stage == "lena_amber_talk":
            self.stage = "finished"
            return WaveEvent(
                banner_text="ЛЕНА ЗАТОЧЕНА В ЯНТАРЬ...",
                open_level_complete=True,
                masha_amber_defeat_title=True,
            )
        if self.stage == "victory_talk":
            self.stage = "finished"
            return WaveEvent(
                banner_text="ФИНАЛ ПРОЙДЕН — МОРГАРТ ПОВЕРЖЕН НАВСЕГДА!",
                open_level_complete=True,
                play_victory_sfx=True,
            )
        return WaveEvent()

    def update(self, dt: float = 0.0, hold_interact: bool = False, interact_pressed: bool = False) -> WaveEvent:
        if self.phase_flash > 0.0:
            self.phase_flash = max(0.0, self.phase_flash - dt * 1.5)
        self.explosion_events.clear()

        if self.stage == "courtyard_intro":
            self.stage_timer -= dt
            if self.stage_timer <= 0.0:
                self.stage = "intro_talk"
                return WaveEvent(
                    dialogue_lines=list(FINAL_INTRO_MOURGARTH),
                    dialogue_speaker="mourgarth",
                )
            return WaveEvent()

        if self.stage == "citizens_wave":
            # Prune fully vanished freed citizens
            self.enemies = [
                e for e in self.enemies
                if getattr(e, "alive", False) or getattr(e, "freed_timer", 0.0) > 0.0
            ]
            living_cits = sum(1 for e in self.enemies if isinstance(e, PossessedCitizenEnemy) and e.alive)
            if self.citizens_spawned < self.citizens_total and living_cits < self.max_concurrent_citizens:
                self.citizen_spawn_cd -= dt
                if self.citizen_spawn_cd <= 0.0:
                    self._spawn_one_citizen()
                    living_cits += 1
                    self.citizen_spawn_cd = 0.72
            if self.citizens_spawned >= self.citizens_total and living_cits == 0:
                self.enemies = []
                self.stage = "boss_breather"
                self.stage_timer = 2.0
                self.phase_flash = 0.65
                self.player.pending_sfx.append("crystal_chime")
                return WaveEvent(banner_text="ВСЕ 25 ЛЮДЕЙ ОСВОБОЖДЕНЫ!")
            return WaveEvent()

        if self.stage == "boss_breather":
            self.stage_timer -= dt
            if self.stage_timer <= 0.0:
                self.stage = "boss_talk"
                return WaveEvent(
                    dialogue_lines=list(FINAL_MOURGARTH_RISES),
                    dialogue_speaker="mourgarth",
                    banner_text="МОРГАРТ ПОДНИМАЕТСЯ С ТРОНА!",
                )
            return WaveEvent()

        if self.stage == "boss_fight":
            self.enemies = [e for e in self.enemies if e.alive]
            if self.mourgarth is None or not self.mourgarth.alive:
                if self.mourgarth is not None:
                    self.death_x = self.mourgarth.box.centerx
                    self.death_y = self.mourgarth.box.centery
                self.enemies = []
                if self._is_lena_playing():
                    # LENA BRANCH: Dying Mourgarth fires unavoidable red mouth beam -> seals Lena in amber!
                    self.stage = "lena_beam"
                    self.stage_timer = 2.35
                    self.red_beam_progress = 0.0
                    self.lena_amber_progress = 0.0
                    lena_pl = self._lena_player()
                    lena_pl.is_flying = False
                    lena_pl.vx = 0.0
                    self.player.pending_sfx.append("red_beam")
                    return WaveEvent(banner_text="КРАСНЫЙ ЛУЧ МОРГАРТА!")
                # OTHER HEROES BRANCH: Mourgarth permanently dies — NO resurrection!
                self.stage = "boss_final_death"
                self.stage_timer = 2.8
                self.death_alpha = 1.0
                self.phase_flash = 0.95
                self.player.pending_sfx.append("boss_explode")
                return WaveEvent(banner_text="МОРГАРТ УНИЧТОЖЕН ОКОНЧАТЕЛЬНО!")
            return WaveEvent()

        if self.stage == "lena_beam":
            self.stage_timer -= dt
            p = min(1.0, 1.0 - max(0.0, self.stage_timer) / 2.35)
            self.red_beam_progress = p
            if p > 0.35:
                self.lena_amber_progress = min(1.0, (p - 0.35) / 0.65)
            self.death_alpha = max(0.0, 1.0 - p * 0.85)
            if self._rng.random() < 0.25:
                self.explosion_events.append((self.death_x + self._rng.uniform(-34, 34), self.death_y + self._rng.uniform(-34, 34)))
            if self.stage_timer <= 0.0:
                self.lena_amber_progress = 1.0
                self.lena_sealed_in_amber = True
                self.death_alpha = 0.0
                self.stage = "lena_amber_talk"
                self.phase_flash = 0.85
                self.player.pending_sfx.append("amber_seal")
                return WaveEvent(
                    dialogue_lines=list(FINAL_LENA_AMBER_OUTRO),
                    dialogue_speaker="mourgarth",
                    banner_text="ЛЕНА ЗАТОЧЕНА В ЯНТАРЬ...",
                )
            return WaveEvent()

        if self.stage == "boss_final_death":
            self.stage_timer -= dt
            t = 1.0 - max(0.0, self.stage_timer) / 2.8
            self.death_y = min(float(self.level.ground_y - 24.0), self.death_y + 52.0 * dt)
            self.death_alpha = max(0.0, 1.0 - t * 1.15)
            self.dawn_progress = min(1.0, t)
            if t < 0.80 and self._rng.random() < 0.34:
                self.explosion_events.append((self.death_x + self._rng.uniform(-44, 44), self.death_y + self._rng.uniform(-38, 30)))
            if self.stage_timer <= 0.0:
                self.death_alpha = 0.0
                self.dawn_progress = 1.0
                self.stage = "victory_talk"
                if self.backvit is not None:
                    bx = self.player.x + 58.0 if self.player.x + 96.0 < self.level.width else self.player.x - 58.0
                    self.backvit.x = max(48.0, min(self.level.width - 68.0, bx))
                    self.backvit.y = float(self.level.ground_y - 38.0)
                    self.backvit.facing = -1 if self.backvit.x > self.player.x else 1
                    self.backvit.visible = True
                    self.backvit.appear_timer = 0.65
                return WaveEvent(
                    dialogue_lines=list(FINAL_VICTORY_OUTRO),
                    dialogue_speaker="backvit",
                    play_victory_sfx=True,
                )
            return WaveEvent()

        return WaveEvent()

    def spawn_sparring_dummy(self) -> bool:
        return False

    @property
    def is_cutscene_locked(self) -> bool:
        return self.stage in ("courtyard_intro", "boss_breather", "lena_beam", "boss_final_death")

    @property
    def objective_text(self) -> str:
        if self.stage in ("courtyard_intro", "intro_talk"):
            return "Петербург • Двор-колодец Моргарта"
        if self.stage == "citizens_wave":
            rem = sum(1 for e in self.enemies if isinstance(e, PossessedCitizenEnemy) and e.alive) + max(0, self.citizens_total - self.citizens_spawned)
            return f"Заколдованные люди: {rem}/25"
        if self.stage in ("boss_breather", "boss_talk"):
            return "Моргарт поднимается с трона..."
        if self.stage == "boss_fight" and self.mourgarth is not None:
            sh = f" • Щит {self.mourgarth.shield_hp}/50" if self.mourgarth.shield_hp > 0 else ""
            return f"МОРГАРТ (ФИНАЛ) {self.mourgarth.hp}/{self.mourgarth.max_hp}{sh}"
        if self.stage in ("lena_beam", "lena_amber_talk"):
            return "Красный луч Моргарта..."
        if self.stage in ("boss_final_death", "victory_talk"):
            return "Моргарт повержен навсегда!"
        return "Финал пройден!"
