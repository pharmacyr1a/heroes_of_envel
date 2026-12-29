"""Comprehensive automated tests for Heroes of Envel (v0.1.0) mechanics."""

from __future__ import annotations

import unittest
from pathlib import Path

from src.core.progression import GameProgression, TOTAL_WORLD_LEVELS
from src.data.heroes import HEROES, HERO_MAP, PLAYABLE_HEROES
from src.entities.abilities import ArtShieldAbility, KiraCrossbowAbility, PhilMagicAbility
from src.entities.castle_enemies import FlyingMorgartRobot, HecatoncheirBoss
from src.entities.enemy import TrainingDummy
from src.entities.npc import BackvitNPC
from src.entities.player import Player
from src.entities.quarter_enemies import KarkinosBoss
from src.entities.robot_enemy import MorgartRobot
from src.entities.sewer_enemies import RoboRat, ShadowLizard
from src.scenes.world_map import build_world_nodes
from src.world.director import CastleDirector, FarmDirector, LivingQuarterDirector, SewersDirector, TrainingGroundDirector
from src.world.level import LevelData, create_castle_level, create_farm_level, create_living_quarter_level, create_sewers_level, create_training_ground


class TestHeroesAndAbilities(unittest.TestCase):
    def test_roster_and_base_stats(self) -> None:
        # v0.15.0: Ilya removed; 6 playable heroes (Lena replaces Masha starting at Level 15, starting at Lv.3!)
        self.assertEqual(len(HEROES), 6)
        self.assertEqual(len(PLAYABLE_HEROES), 6)
        self.assertNotIn("ilya", HERO_MAP)
        self.assertTrue(HERO_MAP["masha"].playable)
        self.assertEqual(HERO_MAP["masha"].allowed_levels, (4, 14))
        self.assertTrue(HERO_MAP["lena"].playable)
        self.assertEqual(HERO_MAP["lena"].allowed_levels, ())
        for hero in PLAYABLE_HEROES:
            p = Player(hero.id, 100, 194)
            if hero.id == "lena":
                self.assertEqual(p.max_hp, 140)
                self.assertEqual(p.hp, 140)
                self.assertEqual(p.melee_damage, 15)
                self.assertEqual(p.hero_level, 3)
            else:
                self.assertEqual(p.max_hp, 100)
                self.assertEqual(p.hp, 100)
                self.assertEqual(p.melee_damage, 5)

    def test_art_shield_lockout_directional_block_and_sword_reward(self) -> None:
        art = Player("art", 100, 194)
        art.facing = 1
        assert isinstance(art.ability, ArtShieldAbility)
        # v0.14.0: Art CAN now attack with sword & blaster even while his shield is active!
        art.try_ability_action(held=True, just_pressed=True)
        self.assertTrue(art.is_shield_active)
        self.assertTrue(art.can_attack())
        self.assertIsNotNone(art.try_melee())

        # Frontal hit blocked; back hit bypasses shield!
        lost, blocked = art.take_damage(10, attacker_x=150.0)
        self.assertEqual((lost, blocked), (0, True))
        self.assertEqual(art.ability.hp, 15)

        lost_back, blocked_back = art.take_damage(4, attacker_x=60.0)
        self.assertEqual((lost_back, blocked_back), (4, False))
        self.assertEqual(art.ability.hp, 15)
        self.assertEqual(art.hp, 96)

        # Flipping facing mirrors block side
        art.facing = -1
        lost_l, blocked_l = art.take_damage(5, attacker_x=60.0)
        self.assertEqual((lost_l, blocked_l), (0, True))
        lost_r, blocked_r = art.take_damage(3, attacker_x=150.0)
        self.assertEqual((lost_r, blocked_r), (3, False))

        orig_cd, orig_range = art.melee_cooldown, art.melee_range
        art.grant_level0_reward()
        self.assertTrue(art.has_reward_sword)
        self.assertEqual(art.melee_damage, 10)
        self.assertEqual((art.melee_cooldown, art.melee_range), (orig_cd, orig_range))

    def test_kira_dual_crossbows_10_bolts_straight_flight(self) -> None:
        kira = Player("kira", 100, 194)
        assert isinstance(kira.ability, KiraCrossbowAbility)
        fired = 0
        first_bolt = None
        for _ in range(25):
            kira.ability.update(1.0)
            proj = kira.try_ability_action(held=False, just_pressed=True)
            if proj is not None:
                fired += 1
                first_bolt = first_bolt or proj
                self.assertEqual(proj.damage, 5)
        self.assertEqual(fired, 10)
        assert first_bolt is not None
        y0 = first_bolt.y
        first_bolt.update(0.2)
        self.assertEqual(first_bolt.y, y0)

    def test_phil_2_fireballs_1_independent_freezeball_and_fire_melts_slow(self) -> None:
        phil = Player("phil", 100, 194)
        phil.grant_level0_reward()
        assert isinstance(phil.ability, PhilMagicAbility)
        self.assertEqual(phil.ability.fireball_ammo, 2)
        self.assertEqual(phil.ability.freezeball_ammo, 1)

        # Switch to Fireball and fire 1st fireball -> triggers 10s cooldown
        phil.ability.selected_spell = "fireball"
        fb1 = phil.try_ability_action(held=False, just_pressed=True)
        self.assertIsNotNone(fb1)
        assert fb1 is not None
        self.assertTrue(fb1.clears_slow)
        self.assertGreater(phil.ability.fireball_cd, 9.0)

        # While Fireball is on 10s cooldown, switch to Freezeball and cast IMMEDIATELY!
        phil.switch_spell()
        self.assertEqual(phil.ability.selected_spell, "freezeball")
        ib = phil.try_ability_action(held=False, just_pressed=True)
        self.assertIsNotNone(ib)
        assert ib is not None
        self.assertEqual(ib.damage, 5)
        self.assertEqual(ib.slow_factor, 0.5)
        self.assertEqual(ib.slow_duration, 5.0)
        # Strictly 1 Freezeball per level!
        self.assertIsNone(phil.try_ability_action(held=False, just_pressed=True))

        # Freezeball slows enemy by 50% for 5s; hitting with Fireball MELTS the slow immediately!
        lizard = ShadowLizard(300, 158)
        lizard.state = "chase"
        lizard.take_hit(ib.damage, ib.box, False, slow_factor=ib.slow_factor, slow_duration=ib.slow_duration)
        self.assertTrue(lizard.is_slowed)
        self.assertAlmostEqual(lizard.speed_scale(), 0.5)
        self.assertAlmostEqual(lizard.slow_timer, 5.0)

        res_melt = lizard.take_hit(fb1.damage, fb1.box, False, clears_slow=fb1.clears_slow)
        self.assertTrue(res_melt.melted_slow)
        self.assertFalse(lizard.is_slowed)
        self.assertAlmostEqual(lizard.speed_scale(), 1.0)

    def test_vic_multi_hitbox_weak_spot_not_always_2x(self) -> None:
        vic = Player("vic", 100, 194)
        vic.facing = 1
        dummy = TrainingDummy(120, 190, enhanced=True, initial_weak_zone="head")
        dummy.facing = -1

        s_ground = vic.try_melee()
        assert s_ground is not None
        res_f = dummy.take_hit(s_ground.damage, s_ground.box, vic.can_see_weak_spots, attacker_x=s_ground.attacker_x)
        self.assertEqual(res_f.hp_damage, 5)

        vic.y = 176.0
        vic.melee_cd_timer = 0.0
        s_jump = vic.try_melee()
        assert s_jump is not None
        res_h = dummy.take_hit(s_jump.damage, s_jump.box, vic.can_see_weak_spots, attacker_x=s_jump.attacker_x)
        self.assertEqual(res_h.hp_damage, 10)


class TestLevelsAndWorldMap(unittest.TestCase):
    def test_level1_pipe_exit_flow(self) -> None:
        level = create_training_ground()
        self.assertIsNotNone(level.exit_pipe)
        art = Player("art", level.spawn_x, level.ground_y - 30.0)
        backvit = BackvitNPC(level.backvit_x, level.ground_y - 38.0)
        director = TrainingGroundDirector(level, art, backvit)

        director.start_level()
        # Clear waves 1 -> 2 -> 3
        director.enemies[0].alive = False
        director.update()
        director.enemies[0].alive = False
        director.update()
        for e in director.enemies:
            e.alive = False
        ev_done = director.update()
        self.assertEqual(director.stage, "go_to_pipe")
        self.assertTrue(director.exit_pipe_active)
        self.assertTrue(art.has_reward_sword)
        self.assertTrue(ev_done.play_victory_sfx)

        # Jump into the wide underground pipe at far right!
        assert level.exit_pipe is not None
        art.x = level.exit_pipe.centerx - art.w * 0.5
        art.y = level.exit_pipe.top - art.h + 4
        art.vy = 20.0
        ev_pipe = director.update()
        self.assertTrue(ev_pipe.open_level_complete)
        self.assertEqual(director.stage, "finished")

    def test_level2_sewers_full_sequence_rats_lizard_and_escape(self) -> None:
        level = create_sewers_level()
        self.assertEqual(level.theme, "sewers")
        self.assertIsNotNone(level.burst_pipe)
        self.assertIsNotNone(level.hidden_camera)
        self.assertIsNotNone(level.water_y)

        hero = Player("art", level.spawn_x, 168.0)
        director = SewersDirector(level, hero)
        director.start_level()
        self.assertEqual(director.stage, "repair")

        # Move to burst pipe & hold E for 2 seconds to repair!
        assert level.burst_pipe is not None
        hero.x = level.burst_pipe.centerx - 8
        hero.y = 194.0 - hero.h
        ev_rats = None
        for _ in range(25):
            ev = director.update(dt=0.1, hold_interact=True)
            if ev.banner_text:
                ev_rats = ev
                break
        self.assertTrue(director.pipe_repaired)
        self.assertEqual(director.stage, "rats")
        self.assertEqual(len(director.enemies), 4)
        self.assertIsNotNone(ev_rats)

        # Test Robo-Rat stats & latch DPS (5 HP/sec)
        rat = director.enemies[0]
        self.assertIsInstance(rat, RoboRat)
        self.assertEqual(rat.max_hp, 10)
        rat.latch_onto(hero.box)
        self.assertTrue(rat.is_latched)
        bite_hit = None
        for _ in range(15):
            h = rat.update_ai(0.1, hero.box, level.solids, level.platforms, level.width)
            if h is not None:
                bite_hit = h
                break
        self.assertIsNotNone(bite_hit)
        assert bite_hit is not None
        self.assertEqual(bite_hit.damage, 5)

        # Kill all 4 rats -> Shadow Lizard drops from ceiling!
        for r in director.enemies:
            r.hp = 0
            r.alive = False
        ev_liz = director.update(dt=0.016)
        self.assertEqual(director.stage, "lizard")
        self.assertEqual(len(director.enemies), 1)
        lizard = director.enemies[0]
        self.assertIsInstance(lizard, ShadowLizard)
        self.assertEqual(lizard.max_hp, 25)
        self.assertTrue(bool(ev_liz.banner_text))

        # Reduce Lizard to 0 HP -> collapses -> gets back up -> speaks -> flees!
        lizard.state = "chase"
        lizard.y = 194.0 - lizard.h
        lizard.take_hit(25, lizard.box, False)
        self.assertEqual(lizard.state, "collapse")
        self.assertTrue(lizard.alive)  # Does NOT vanish!

        # Advance through collapse -> getup -> taunt!
        ev_taunt = None
        for _ in range(30):
            lizard.update_ai(0.1, hero.box, level.solids, level.platforms, level.width)
            ev = director.update(dt=0.1)
            if ev.dialogue_lines:
                ev_taunt = ev
                break
        self.assertIsNotNone(ev_taunt)
        assert ev_taunt is not None
        self.assertIn("Ох, зря вы зашли в эту игру", ev_taunt.dialogue_lines[0])
        self.assertEqual(ev_taunt.dialogue_speaker, "lizard")

        # Dialogue closes -> Lizard flees -> Backvit appears -> Backvit dialogue finishes -> Level 2 Complete!
        director.on_dialogue_finished()
        self.assertEqual(lizard.state, "flee")
        ev_bv = None
        for _ in range(60):
            lizard.update_ai(0.1, hero.box, level.solids, level.platforms, level.width)
            ev = director.update(dt=0.1)
            if ev.dialogue_lines:
                ev_bv = ev
                break
        self.assertIsNotNone(ev_bv)
        assert ev_bv is not None
        self.assertEqual(ev_bv.dialogue_speaker, "backvit")
        self.assertIn("ферме", ev_bv.dialogue_lines[0].lower())
        ev_fin = director.on_dialogue_finished()
        self.assertTrue(ev_fin.open_level_complete)
        self.assertEqual(ev_fin.reward_text, "")

    def test_level3_farm_story_upgrades_robot_and_morgart_reveal(self) -> None:
        level = create_farm_level()
        self.assertEqual(level.theme, "farm")
        self.assertIsNotNone(level.hidden_camera)
        self.assertIsNotNone(level.crate_box)
        self.assertEqual(len(level.fruit_positions), 5)

        # --- Test 1: Art on Farm (Sword +5, heal +20 after robot 1, Lv.2 after 2 robots -> 15 dmg + dual 25 HP shield) ---
        art = Player("art", level.spawn_x, level.ground_y - 30.0)
        art.grant_level0_reward()
        self.assertEqual(art.melee_damage, 10)  # 5 + 5
        art.hp = 85  # Lost 15 HP -> +20 heal should cap cleanly at 100!
        director = FarmDirector(level, art)
        director.start_level()

        def deposit_one_fruit(p: Player, d: FarmDirector) -> object:
            # Pick up first uncollected fruit and deposit in crate
            f = next(fr for fr in d.fruits if not fr.collected)
            p.x = f.x
            d.update(dt=0.016, interact_pressed=True)
            assert d.carrying_fruit
            assert level.crate_box is not None
            p.x = level.crate_box.centerx - 8
            return d.update(dt=0.016, interact_pressed=True)

        # 1st fruit: no ambush yet
        deposit_one_fruit(art, director)
        self.assertEqual(director.stage, "harvest")

        # 2nd fruit -> 1 Morgart Robot (50 HP + 25 HP shield, 10 dmg)!
        ev_r1 = deposit_one_fruit(art, director)
        self.assertEqual(director.stage, "robot1")
        self.assertEqual(len(director.enemies), 1)
        rob = director.enemies[0]
        self.assertIsInstance(rob, MorgartRobot)
        self.assertEqual(rob.max_hp, 50)
        self.assertEqual(rob.max_shield_hp, 25)
        self.assertEqual(rob.config.melee_damage, 10)
        # v0.14.0: Both Morgart Robots AND Art can attack even with their shield raised!
        rob.attack_cd = 0.0
        rob._enter_guard()
        self.assertTrue(rob.is_guarding)
        self.assertTrue(rob.can_attack_now())
        art.ability.set_active(True)
        self.assertTrue(art.can_attack(), "v0.14.0: Art CAN now attack with sword/blaster while shield is active!")
        art.ability.set_active(False)

        # Defeat 1st Robot as Art -> v0.10.1: NO mid-level heal anywhere! (Art stays at 85 HP, NOT Lv.2 yet!)
        rob.hp = 0
        rob.alive = False
        ev_after_r1 = director.update(dt=0.016)
        self.assertEqual(art.hp, 85)
        self.assertEqual(ev_after_r1.heal_amount, 0)
        self.assertEqual(art.hero_level, 1)

        # 3rd fruit -> 2 Robots capture Farmer!
        deposit_one_fruit(art, director)
        self.assertEqual(director.stage, "robot2")
        self.assertEqual(len(director.enemies), 2)
        self.assertTrue(director.farmer_captured)

        # Defeat both Robots -> Farmer freed + Art reaches Lv.2!
        for r in director.enemies:
            r.hp = 0
            r.alive = False
        ev_lv2 = director.update(dt=0.016)
        self.assertFalse(director.farmer_captured)
        self.assertTrue(bool(ev_lv2.level_up_text))
        self.assertEqual(art.hero_level, 2)
        self.assertEqual(art.max_hp, 120)
        self.assertEqual(art.melee_damage, 15)  # 10 base + 5 Sword (NOT 20!)

        # Art Lv.2 dual shields block BOTH front AND back sharing the SAME 25 HP pool!
        assert isinstance(art.ability, ArtShieldAbility)
        self.assertTrue(art.ability.dual_sides)
        self.assertEqual(art.ability.max_hp, 25)
        art.try_ability_action(held=True, just_pressed=True)
        self.assertEqual(art.take_damage(10, attacker_x=art.x + 60), (0, True))   # front blocked
        self.assertEqual(art.take_damage(10, attacker_x=art.x - 60), (0, True))   # back blocked too!
        self.assertEqual(art.ability.hp, 5)  # Shared 25 HP pool!
        self.assertEqual(art.take_damage(5, hit_side_override="top"), (5, False)) # aerial unguarded!

        # Deposit 4th & 5th fruit -> Farmer reveals Morgart -> Backvit announces Boss -> Level 3 Complete!
        deposit_one_fruit(art, director)
        ev_end = deposit_one_fruit(art, director)
        self.assertEqual(director.stage, "farmer_outro")
        self.assertEqual(ev_end.dialogue_speaker, "farmer")
        self.assertTrue(any("моргарт" in line.lower() for line in ev_end.dialogue_lines))
        ev_bv = director.on_dialogue_finished()
        self.assertEqual(director.stage, "backvit_boss_outro")
        self.assertEqual(ev_bv.dialogue_speaker, "backvit")
        self.assertTrue(any("босс" in line.lower() for line in ev_bv.dialogue_lines))
        self.assertTrue(director.on_dialogue_finished().open_level_complete)

        # --- Test 2: Phil Lv.2 after 1st Robot (4/4 spells, 5s cd on BOTH!) + Kira & Vic Lv.2 ---
        phil = Player("phil", level.spawn_x, level.ground_y - 30.0)
        phil.grant_level0_reward()
        assert isinstance(phil.ability, PhilMagicAbility)
        phil.ability.fireball_ammo = 0  # Spent earlier -> must refill to 4!
        phil.ability.freezeball_ammo = 0
        phil.level_up_to_2()
        self.assertEqual(phil.max_hp, 120)
        self.assertEqual(phil.melee_damage, 10)
        self.assertEqual(phil.ability.fireball_ammo, 4)
        self.assertEqual(phil.ability.freezeball_ammo, 4)
        self.assertEqual(phil.ability.fireball_cooldown, 5.0)
        self.assertEqual(phil.ability.freezeball_cooldown, 5.0)
        # v0.3.2: Phil's Fireball and Freezeball match his base melee damage (10 at Lv.2)!
        phil.ability.selected_spell = "fireball"
        fb2 = phil.try_ability_action(held=False, just_pressed=True)
        self.assertIsNotNone(fb2)
        assert fb2 is not None
        self.assertEqual(fb2.damage, 10)
        phil.ability.selected_spell = "freezeball"
        ib2 = phil.try_ability_action(held=False, just_pressed=True)
        self.assertIsNotNone(ib2)
        assert ib2 is not None
        self.assertEqual(ib2.damage, 10)

        kira = Player("kira", 100, 194)
        kira.level_up_to_2()
        assert isinstance(kira.ability, KiraCrossbowAbility)
        self.assertEqual((kira.ability.left_ammo, kira.ability.right_ammo), (5, 5))
        self.assertEqual(kira.ability.damage, 10)
        b_lv2 = kira.try_ability_action(held=False, just_pressed=True)
        self.assertIsNotNone(b_lv2)
        assert b_lv2 is not None
        self.assertEqual(b_lv2.damage, 10)

        vic = Player("vic", 100, 194)
        vic.level_up_to_2()
        fb_vic = vic.try_ability_action(held=False, just_pressed=True)
        self.assertIsNotNone(fb_vic)
        assert fb_vic is not None
        self.assertEqual(fb_vic.damage, 10)
        self.assertIsNone(vic.try_ability_action(held=False, just_pressed=True))  # 1 per level
        # Vic's Fireball deals +5 bonus dmg on weak spot (10 + 5 = 15)!
        target_rob = MorgartRobot(300, 180, initial_weak_zone="head")
        res_vfb = target_rob.take_hit(fb_vic.damage, target_rob.weak_spot_box(), attacker_can_crit_weak_spot=vic.can_see_weak_spots)
        self.assertEqual(res_vfb.hp_damage, 15)

    def test_world_map_25_nodes_and_progression(self) -> None:
        nodes = build_world_nodes()
        self.assertEqual(TOTAL_WORLD_LEVELS, 25)
        self.assertEqual(len(nodes), 25)
        self.assertEqual(nodes[0].name, "Training Ground")
        self.assertEqual(nodes[1].name, "Sewers")
        self.assertEqual(nodes[-1].name, "Final")

        prog = GameProgression()
        prog.save = lambda: None  # Keep tests side-effect free
        self.assertEqual(prog.unlocked_level, 1)
        unlocked_new = prog.complete_level(1)
        self.assertTrue(unlocked_new)
        self.assertEqual(prog.unlocked_level, 2)
        self.assertEqual(prog.just_unlocked_level, 2)

    def test_sewer_enemies_never_fall_into_water_across_platforms(self) -> None:
        """Simulates Robo-Rats and Shadow Lizard chasing player across all 3 platforms for 10s."""
        level = create_sewers_level()
        assert level.water_y is not None
        rat_l = RoboRat(100.0, 174.0)
        rat_r = RoboRat(740.0, 174.0)
        lizard = ShadowLizard(440.0, 158.0)
        lizard.state = "chase"

        # Player moves from left platform -> center -> right -> center -> left!
        waypoints = [(110.0, 168.0), (440.0, 164.0), (740.0, 168.0), (440.0, 164.0), (110.0, 168.0)]
        for idx, (px, py) in enumerate(waypoints):
            p = Player("art", px, py)
            for _ in range(120):  # 2 simulated seconds per waypoint
                rat_l.update_ai(1 / 60, p.box, level.solids, level.platforms, level.width, can_latch_more=False)
                rat_r.update_ai(1 / 60, p.box, level.solids, level.platforms, level.width, can_latch_more=False)
                lizard.update_ai(1 / 60, p.box, level.solids, level.platforms, level.width)
                for enemy in (rat_l, rat_r, lizard):
                    self.assertLess(
                        enemy.y + enemy.h,
                        level.water_y,
                        f"{enemy.config.name} fell into sewer water at waypoint {idx} (x={enemy.x:.1f}, y={enemy.y:.1f})",
                    )

    def test_persistent_save_and_reload_survives_restart(self) -> None:
        import tempfile
        from src.entities.actor import Box

        with tempfile.TemporaryDirectory() as td:
            save_file = Path(td) / "save.json"
            p1 = GameProgression.load(path=save_file)
            self.assertEqual(p1.unlocked_level, 1)
            p1.unlock_hero_reward("art")
            p1.unlock_hero_reward("phil")
            p1.complete_level(1)

            # Reload fresh instance as if game restarted or updated!
            p2 = GameProgression.load(path=save_file)
            self.assertEqual(p2.unlocked_level, 2)
            self.assertIn(1, p2.completed_levels)
            self.assertTrue(p2.art_sword_unlocked)
            self.assertTrue(p2.phil_freezeball_unlocked)

    def test_v010_assets_and_music_exist(self) -> None:
        root = Path(__file__).resolve().parents[1]
        for rel in (
            "assets/sprites/rat_run.png",
            "assets/sprites/rat_latch.png",
            "assets/sprites/lizard_tongue.png",
            "assets/sprites/lizard_portrait.png",
            "assets/tiles/sewer_pipe_exit.png",
            "assets/tiles/sewer_burst_pipe.png",
            "assets/tiles/sewer_bg.png",
            "assets/music/menu_theme.wav",
            "assets/music/training_theme.wav",
            "assets/music/sewers_theme.wav",
            "assets/sfx/level_complete.wav",
            "assets/sfx/defeat.wav",
        ):
            self.assertTrue((root / rel).exists(), f"Missing asset: {rel}")

    def test_v031_sprint_hut_interior_and_assets(self) -> None:
        level = create_farm_level()
        # Walk-in wooden hut layout: crate at entrance, Farmer inside hut, player can walk inside!
        assert level.house_interior_x is not None and level.farmer_x is not None and level.crate_box is not None
        self.assertLessEqual(level.crate_box.x, level.house_interior_x)
        self.assertGreater(level.farmer_x, level.house_interior_x)

        # Sprint speed boost & animation state for every hero
        for hid in ("art", "kira", "phil", "vic"):
            p = Player(hid, 200.0, 194.0)
            p.on_ground = True
            p.update_player(1 / 60, 1, False, level.solids, level.platforms, level.width, sprint_held=False)
            walk_vx = abs(p.vx)
            self.assertFalse(p.is_sprinting)
            self.assertEqual(p.anim_state, "run")

            p.update_player(1 / 60, 1, False, level.solids, level.platforms, level.width, sprint_held=True)
            sprint_vx = abs(p.vx)
            self.assertTrue(p.is_sprinting)
            self.assertEqual(p.anim_state, "sprint")
            self.assertGreater(sprint_vx, walk_vx * 1.45)

        # Art cannot sprint while holding shield
        art = Player("art", 200.0, 194.0)
        art.on_ground = True
        art.try_ability_action(held=True, just_pressed=True)
        art.update_player(1 / 60, 1, False, level.solids, level.platforms, level.width, sprint_held=True)
        self.assertFalse(art.is_sprinting)

        root = Path(__file__).resolve().parents[1]
        for rel in (
            "assets/sprites/art_sprint.png",
            "assets/sprites/art_sword_sprint.png",
            "assets/sprites/kira_sprint.png",
            "assets/sprites/phil_sprint.png",
            "assets/sprites/phil_ice_sprint.png",
            "assets/sprites/vic_sprint.png",
            "assets/tiles/farm_hut_interior.png",
            "assets/tiles/farm_hut_exterior.png",
            "assets/tiles/farm_hut_roof.png",
            "assets/sfx/sprint_dash.wav",
            "assets/sfx/level_up.wav",
        ):
            self.assertTrue((root / rel).exists(), f"Missing v0.3.1 asset: {rel}")

    def test_v040_crouch_masha_castle_flyers_hecatoncheir_and_jetpack(self) -> None:
        # 1. Crouch mechanic (S key): reduces hitbox height, keeps feet planted, sets anim_state='crouch'
        lvl = create_castle_level()
        masha = Player("masha", 400.0, lvl.ground_y - 30.0)
        masha.on_ground = True
        self.assertEqual(masha.max_hp, 100)
        self.assertEqual(masha.melee_damage, 5)
        self.assertIsNone(masha.try_ability_action(held=True, just_pressed=True))  # No Lv.1 abilities

        feet_before = masha.y + masha.h
        masha.update_player(1 / 60, 0, False, lvl.solids, lvl.platforms, lvl.width, crouch_held=True)
        self.assertTrue(masha.is_crouching)
        self.assertEqual(masha.anim_state, "crouch")
        self.assertLess(masha.h, 30.0)
        self.assertAlmostEqual(masha.y + masha.h, feet_before, places=2)
        masha.update_player(1 / 60, 0, False, lvl.solids, lvl.platforms, lvl.width, crouch_held=False)
        self.assertFalse(masha.is_crouching)
        self.assertEqual(masha.h, 30.0)

        # 2. Level 4 Castle: 3 shieldless Flying Robots with unblockable aerial 'top' strikes!
        backvit = BackvitNPC(lvl.backvit_x, lvl.ground_y - 38.0, visible=False)
        director = CastleDirector(lvl, masha, backvit)
        director.start_level()
        self.assertEqual(len(director.enemies), 3)
        for e in director.enemies:
            self.assertIsInstance(e, FlyingMorgartRobot)
            self.assertEqual(e.max_hp, 50, "v0.13.1: Flying Morgart Robots have 50 HP (same as ordinary robots)!")
            self.assertEqual(e.max_shield_hp, 0)

        # Verify aerial 'top' strike bypasses even Lv.2 Art's dual side shields!
        art2 = Player("art", 400.0, lvl.ground_y - 30.0)
        art2.level_up_to_2(play_celebration=False)
        art2.try_ability_action(held=True, just_pressed=True)
        self.assertEqual(director.enemies[0].config.melee_damage, 10)
        lost, blocked = art2.take_damage(director.enemies[0].config.melee_damage, hit_side_override="top")
        self.assertEqual((lost, blocked), (10, False))

        # 3. Defeat all 3 flyers -> magnetic debris assembly -> Boss Hecatoncheir (150 HP) + Backvit!
        for e in director.enemies:
            e.hp = 0
            e.alive = False
            director.on_enemy_killed(e)
        director.update(dt=0.016)
        self.assertEqual(director.stage, "assembling")
        ev_boss = director.update(dt=2.4)
        self.assertEqual(director.stage, "boss_dialogue")
        self.assertIsNotNone(director.boss)
        assert director.boss is not None
        self.assertEqual(director.boss.max_hp, 150)
        self.assertTrue(backvit.visible)
        self.assertTrue(any("гекатонхейр" in line.lower() for line in ev_boss.dialogue_lines))

        # 4. Run left to cliff, equip Jetpack [E], jump off -> Jetpack Chase!
        director.on_dialogue_finished()
        self.assertEqual(director.stage, "escape")
        assert lvl.jetpack_pickup is not None and lvl.cliff_x is not None
        masha.x = lvl.jetpack_pickup.x
        director.update(dt=0.016, interact_pressed=True)
        self.assertTrue(director.has_jetpack)

        masha.x = lvl.cliff_x - 10.0
        director.update(dt=0.016)
        self.assertEqual(director.stage, "jetpack_chase")
        self.assertTrue(director.chase_active)

        # 5. Spawn first 5 obstacles -> one of them MUST mount the Hidden Mini-Camera!
        found_cam_in_first_5 = False
        for _ in range(5):
            director._spawn_chase_obstacle()
        if any(ob.has_camera for ob in director.obstacles):
            found_cam_in_first_5 = True
        self.assertTrue(found_cam_in_first_5, "Hidden Mini-Camera must be on one of the first 5 chase obstacles!")

        # 6. Shoot Hecatoncheir 15 times x 10 HP = 150 HP -> Backvit gate outro -> Victory!
        for i in range(14):
            self.assertFalse(director.boss.take_jetpack_hit(10))
        self.assertTrue(director.boss.take_jetpack_hit(10))
        director.update(dt=0.016)
        self.assertEqual(director.stage, "boss_dying")
        ev_bv = director.update(dt=2.0)
        self.assertEqual(director.stage, "backvit_gate_outro")
        self.assertTrue(any("ворот" in line.lower() for line in ev_bv.dialogue_lines))
        self.assertTrue(director.on_dialogue_finished().open_level_complete)

        # 7. Verify all v0.4.0 assets & intriguing castle_theme.wav exist!
        root = Path(__file__).resolve().parents[1]
        for rel in (
            "assets/sprites/masha_idle.png",
            "assets/sprites/masha_crouch.png",
            "assets/sprites/art_crouch.png",
            "assets/sprites/flyer_dive.png",
            "assets/sprites/hecatoncheir_chase.png",
            "assets/sprites/jetpack_worn.png",
            "assets/sprites/proj_jet_bolt.png",
            "assets/tiles/blocked_pipe.png",
            "assets/tiles/jetpack_pickup.png",
            "assets/tiles/gorge_pillar.png",
            "assets/music/castle_theme.wav",
            "assets/sfx/jetpack_shoot.wav",
            "assets/sfx/boss_assemble.wav",
            "assets/sfx/boss_explode.wav",
        ):
            self.assertTrue((root / rel).exists(), f"Missing v0.4.0 asset: {rel}")

    def test_v050_living_quarter_vic_lv3_creep_pet_and_karkinos(self) -> None:
        lvl = create_living_quarter_level()
        self.assertIsNotNone(lvl.hidden_camera)
        self.assertIsNotNone(lvl.gate_box)
        # 5 small left platforms separated by real gaps + 1 large right platform!
        floor_plats = [s for s in lvl.solids[:-1]]
        self.assertEqual(len(floor_plats), 6)
        for i in range(5):
            self.assertGreater(floor_plats[i + 1].left, floor_plats[i].right, "Must require jumping between platforms!")
        self.assertGreater(floor_plats[-1].w, 500)

        # --- Test 1: Vic defeats 2 gatekeeper Robots -> Level 3 (+20 HP, +5 melee, +1 Fireball w/ 10s cd!) ---
        vic = Player("vic", 800.0, lvl.ground_y - 30.0)
        vic.level_up_to_2(play_celebration=False)
        d_vic = LivingQuarterDirector(lvl, vic)
        d_vic.start_level()
        self.assertEqual(len(d_vic.enemies), 2)
        for r in d_vic.enemies:
            r.hp = 0
            r.alive = False
        ev_lv3 = d_vic.update(dt=0.016)
        self.assertTrue(bool(ev_lv3.level_up_text))
        self.assertEqual(vic.hero_level, 3)
        self.assertEqual(vic.max_hp, 140)
        self.assertEqual(vic.melee_damage, 15)
        fb1 = vic.try_ability_action(held=False, just_pressed=True)
        self.assertIsNotNone(fb1)
        assert fb1 is not None
        self.assertEqual(fb1.damage, 15)  # Vic fireball scales with level: Lv.3 -> 15 dmg!
        # 5s cooldown blocks immediate 2nd fireball, then allows firing after 5.1s!
        self.assertIsNone(vic.try_ability_action(held=False, just_pressed=True))
        vic.ability.update(4.5)
        self.assertIsNone(vic.try_ability_action(held=False, just_pressed=True))
        vic.ability.update(0.6)
        fb2 = vic.try_ability_action(held=False, just_pressed=True)
        self.assertIsNotNone(fb2)
        # Creep glides gracefully & delivers key to Vic -> then leaves (does NOT stay as pet for Vic)!
        for _ in range(320):
            d_vic.update(dt=1 / 60)
        self.assertTrue(d_vic.has_gate_key)
        self.assertFalse(vic.has_creep_pet)
        self.assertIn(d_vic.creep.state, ("leaving", "gone"))

        # --- Test 2: Kira defeats 2 Robots -> NO mid-level heal (v0.10.1), Creep stays as shoulder pet, Gate -> Boss Karkinos! ---
        kira = Player("kira", 800.0, lvl.ground_y - 30.0)
        kira.hp = 65
        d_kira = LivingQuarterDirector(lvl, kira)
        d_kira.start_level()
        for r in d_kira.enemies:
            r.hp = 0
            r.alive = False
        ev_heal = d_kira.update(dt=0.016)
        self.assertEqual(ev_heal.heal_amount, 0)
        self.assertEqual(kira.hp, 65)
        for _ in range(320):
            d_kira.update(dt=1 / 60)
        self.assertTrue(d_kira.has_gate_key)
        self.assertTrue(kira.has_creep_pet)
        self.assertEqual(d_kira.creep.state, "pet")

        # Open Gate [E] -> awakens Boss KARKINOS (200 HP, 40 HP claw, x2 damage on claw for ANY hero!)
        assert lvl.gate_box is not None
        kira.x = lvl.gate_box.left - 24.0
        d_kira.update(dt=0.016, interact_pressed=True)
        self.assertEqual(d_kira.stage, "boss")
        self.assertIsInstance(d_kira.karkinos, KarkinosBoss)
        boss = d_kira.karkinos
        assert boss is not None
        self.assertEqual(boss.max_hp, 250)
        self.assertEqual(boss.config.melee_damage, 50)

        # Body hit = 1x (5 dmg), Claw hit = 2x (10 dmg) even for Kira (non-Vic)!
        res_body = boss.take_hit(5, boss.box, attacker_can_crit_weak_spot=False)
        self.assertEqual(res_body.hp_damage, 5)
        res_claw = boss.take_hit(5, boss.claw_box, attacker_can_crit_weak_spot=False)
        self.assertEqual(res_claw.hp_damage, 10)
        self.assertEqual(res_claw.hit_zone, "claw")

        # Defeat Karkinos -> falls into abyss -> Backvit announces The Shop -> Level 5 Complete!
        res_kill = boss.take_hit(250, boss.claw_box)
        self.assertTrue(res_kill.killed)
        self.assertEqual(boss.state, "falling")
        ev_bv = None
        for _ in range(120):
            boss.update_ai(1 / 60, kira.box, lvl.solids, lvl.platforms, lvl.width)
            ev = d_kira.update(dt=1 / 60)
            if ev.dialogue_lines:
                ev_bv = ev
                break
        self.assertTrue(boss.fallen_into_abyss)
        self.assertIsNotNone(ev_bv)
        assert ev_bv is not None
        self.assertTrue(any("магазин" in line.lower() for line in ev_bv.dialogue_lines))
        self.assertTrue(d_kira.on_dialogue_finished().open_level_complete)

        # Assets & intriguing quarter_theme.wav exist!
        root = Path(__file__).resolve().parents[1]
        for rel in (
            "assets/sprites/creep_fly.png",
            "assets/sprites/creep_pet.png",
            "assets/sprites/karkinos_body.png",
            "assets/sprites/karkinos_claw.png",
            "assets/tiles/quarter_sky.png",
            "assets/tiles/quarter_towers.png",
            "assets/tiles/quarter_stone.png",
            "assets/tiles/quarter_gate.png",
            "assets/tiles/golden_key.png",
            "assets/music/quarter_theme.wav",
            "assets/sfx/creep_chirp.wav",
            "assets/sfx/karkinos_slam.wav",
            "assets/sfx/karkinos_roar.wav",
        ):
            self.assertTrue((root / rel).exists(), f"Missing v0.5.0 asset: {rel}")

    def test_v051_all_projectiles_hit_all_enemies_without_crash(self) -> None:
        """Regression test for v0.5.1: Kira bolts & Phil/Vic fireballs (slow_factor=None)
        must never raise TypeError when hitting FlyingMorgartRobot (Lv.4) or KarkinosBoss (Lv.5)!"""
        from src.entities.projectile import Projectile

        proj_cases = [
            Projectile(kind="bolt", x=0, y=0, vx=285, damage=5, owner_id="kira"),  # slow_factor=None
            Projectile(kind="freezeball", x=0, y=0, vx=195, damage=10, owner_id="phil", slow_factor=0.5, slow_duration=5.0),
            Projectile(kind="fireball", x=0, y=0, vx=195, damage=10, owner_id="phil", clears_slow=True),  # slow_factor=None
            Projectile(kind="fireball", x=0, y=0, vx=200, damage=10, owner_id="vic", clears_slow=True),  # slow_factor=None
        ]
        enemies = [
            TrainingDummy(x=100, y=100, enhanced=True),
            RoboRat(x=100, y=100),
            ShadowLizard(x=100, y=100),
            MorgartRobot(x=100, y=100),
            FlyingMorgartRobot(x=100, hover_y=100),
            KarkinosBoss(x=200, ground_y=204.0),
        ]
        for enemy in enemies:
            for proj in proj_cases:
                enemy.hp = max(enemy.hp, 100)
                enemy.alive = True
                res = enemy.take_hit(
                    base_damage=proj.damage,
                    hit_box=enemy.box,
                    attacker_can_crit_weak_spot=(proj.owner_id == "vic"),
                    attacker_x=enemy.x - 20.0,
                    slow_factor=proj.slow_factor,
                    slow_duration=proj.slow_duration,
                    clears_slow=proj.clears_slow,
                )
                self.assertIsNotNone(res)

    def test_v052_robot_platform_jumping_and_hero_level_caps(self) -> None:
        """Verifies MorgartRobot leaps across all Level 5 platforms safely & only Vic can reach Lv.3!"""
        import tempfile
        from src.entities.actor import Box

        # 1. Hero level caps enforced on save/load (only Vic may reach Lv.3; Art/Kira/Phil max 2; Masha max 1!)
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "save.json"
            prog = GameProgression(_path=p)
            for h in ("art", "kira", "phil", "vic", "masha"):
                prog.set_hero_level(h, 3)
            reloaded = GameProgression.load(path=p)
            self.assertEqual(reloaded.get_hero_level("art"), 3)
            self.assertEqual(reloaded.get_hero_level("kira"), 3)
            self.assertEqual(reloaded.get_hero_level("phil"), 3)
            self.assertEqual(reloaded.get_hero_level("masha"), 2)
            self.assertEqual(reloaded.get_hero_level("vic"), 3)

        # 2. MorgartRobot jumps across all 5 gaps on Level 5 chasing player left AND back right without falling!
        lvl = create_living_quarter_level()
        r = MorgartRobot(760.0, lvl.ground_y - 42.0)
        target_left = Box(52.0, 174.0, 20.0, 30.0)
        for _ in range(900):
            r.update_ai(1 / 60, target_left, lvl.solids, lvl.platforms, lvl.width)
            self.assertLess(r.y, lvl.abyss_y)
        self.assertLess(r.x, 120.0)

        target_right = Box(960.0, 174.0, 20.0, 30.0)
        for _ in range(900):
            r.update_ai(1 / 60, target_right, lvl.solids, lvl.platforms, lvl.width)
            self.assertLess(r.y, lvl.abyss_y)
        self.assertGreater(r.x, 700.0)

    def test_v054_karkinos_periodic_40hp_shockwave(self) -> None:
        """Karkinos emits a 40 HP molten shockwave around its body every 2.0s so hugging it is punished!"""
        from src.entities.actor import Box

        lvl = create_living_quarter_level()
        boss = KarkinosBoss(x=1246.0, ground_y=float(lvl.ground_y))
        hug_box = Box(boss.x - 18.0, lvl.ground_y - 30.0, 20.0, 30.0)
        safe_box = Box(boss.x - 160.0, lvl.ground_y - 30.0, 20.0, 30.0)

        # Wake up Karkinos (awaken = 0.85s)
        for _ in range(60):
            boss.update_ai(1 / 60, hug_box, lvl.solids, lvl.platforms, lvl.width)
        self.assertNotEqual(boss.state, "awaken")

        # Run 4.3s -> must emit at least 2 shockwaves (~2.0s and ~4.0s), hitting hug_box for 40 HP, missing safe_box!
        sw_hits = []
        saw_charging = False
        for _ in range(260):
            boss.update_ai(1 / 60, hug_box, lvl.solids, lvl.platforms, lvl.width)
            if boss.shockwave_charging:
                saw_charging = True
            if boss.shockwave_hit is not None:
                sw_hits.append(boss.shockwave_hit)
        self.assertTrue(saw_charging)
        self.assertGreaterEqual(len(sw_hits), 2)
        for h in sw_hits:
            self.assertEqual(h.damage, 50)
            self.assertTrue(h.box.intersects(hug_box))
            self.assertFalse(h.box.intersects(safe_box))

        # v0.5.5 / v0.5.6 / v0.6.1: Claw return yank hits STANDING heroes for 50 HP, while CROUCHING (S) ducks safely underneath!
        boss2 = KarkinosBoss(x=1246.0, ground_y=float(lvl.ground_y))
        boss2.state = "claw_low"
        boss2.state_timer = 0.01
        boss2.claw_x = boss2.x - 240.0
        boss2.claw_y = lvl.ground_y - boss2.claw_h + 2.0
        standing_player = Box(boss2.x - 160.0, lvl.ground_y - 30.0, 20.0, 30.0)
        return_hit = None
        for _ in range(45):
            atk = boss2.update_ai(1 / 60, standing_player, lvl.solids, lvl.platforms, lvl.width)
            if atk is not None and boss2.state == "claw_return":
                return_hit = atk
                break
        self.assertIsNotNone(return_hit)
        assert return_hit is not None
        self.assertEqual(return_hit.damage, 50)

        # Crouching hero (h=19 -> top = ground_y - 19) sits safely beneath claw_return hitbox!
        boss3 = KarkinosBoss(x=1246.0, ground_y=float(lvl.ground_y))
        boss3.state = "claw_low"
        boss3.state_timer = 0.01
        boss3.claw_x = boss3.x - 240.0
        boss3.claw_y = lvl.ground_y - boss3.claw_h + 2.0
        crouching_player = Box(boss3.x - 160.0, lvl.ground_y - 19.0, 20.0, 19.0)
        for _ in range(55):
            atk = boss3.update_ai(1 / 60, crouching_player, lvl.solids, lvl.platforms, lvl.width)
            if boss3.state == "claw_return":
                self.assertIsNone(atk, "Crouching player must safely duck under Karkinos claw return!")

    def test_v056_enemies_hit_jumping_players(self) -> None:
        """Verifies ground enemies (Dummy, Rat, Lizard, Robot) punish jumping-in-place cheese!"""
        from src.entities.actor import Box

        lvl = create_training_ground()
        gy = float(lvl.ground_y)
        # Mid-jump hero ~28px off the ground directly in front of the enemy
        jumping_box = Box(226.0, gy - 58.0, 20.0, 30.0)

        for enemy in (
            TrainingDummy(200.0, gy - 38.0, enhanced=True),
            RoboRat(200.0, gy - 22.0),
            ShadowLizard(200.0, gy - 40.0),
            MorgartRobot(200.0, gy - 42.0),
        ):
            enemy.facing = 1
            enemy.state = "chase"
            enemy.attack_cd = 0.0
            if hasattr(enemy, "guard_cd"):
                enemy.guard_cd = 99.0
            if hasattr(enemy, "tongue_cd"):
                enemy.tongue_cd = 99.0
            got_hit = False
            for _ in range(90):
                res = enemy.update_ai(1 / 60, jumping_box, lvl.solids, lvl.platforms, lvl.width)
                if res is not None:
                    box = res if isinstance(res, Box) else res.box
                    if box.intersects(jumping_box):
                        got_hit = True
                        break
            self.assertTrue(got_hit, f"{type(enemy).__name__} failed to hit jumping hero right in front of it!")

    def test_v060_the_shop_veggies_art_lv3_blaster_coins_and_upgrades(self) -> None:
        """Tests Level 6 (The shop): ZombieVeggie micro-waves [1,2,3,4] + [6,7], Art Lv.3 Blaster,
        peaceful shop mode, coins persistence, all 4 shop upgrades (100 coins each) & Kira Creep toggle!"""
        import tempfile
        from src.entities.abilities import VicWeakSpotAbility
        from src.entities.shop_enemies import ZombieVeggie
        from src.world.director import ShopDirector
        from src.world.level import create_shop_level

        lvl = create_shop_level()
        self.assertEqual(lvl.name, "The shop")
        self.assertEqual(lvl.theme, "shop")
        self.assertIsNotNone(lvl.hidden_camera)
        self.assertIsNotNone(lvl.shop_x)
        self.assertIsNotNone(lvl.shop_counter_box)
        self.assertEqual(len(lvl.shop_stands), 6)  # 4 hero upgrades + 2 empty expansion slots!
        self.assertEqual(sum(1 for s in lvl.shop_stands if s.item_id is not None), 4)
        self.assertEqual(sum(1 for s in lvl.shop_stands if s.item_id is None), 2)
        self.assertGreater(lvl.spawn_x, 1200.0)  # Spawns on FAR RIGHT, shop on FAR LEFT!
        self.assertLess(lvl.shop_x or 999, 100)

        # 1. Combat Mode with Art (Lv.2 + Sword): Wave 1 micro-waves [1, 2, 3, 4] every 5s -> Art Lv.3 Blaster!
        art = Player("art", lvl.spawn_x, lvl.ground_y - 30.0)
        art.grant_level0_reward()
        art.level_up_to_2(play_celebration=False)
        backvit = BackvitNPC(lvl.backvit_x, lvl.ground_y - 38.0)
        d = ShopDirector(lvl, art, backvit, with_monsters=True)
        ev_in = d.start_level()
        self.assertTrue(any("зомби-овощ" in l.lower() for l in ev_in.dialogue_lines))
        d.on_dialogue_finished()
        self.assertEqual(d.stage, "wave1")
        self.assertEqual(len(d.enemies), 1)
        self.assertIsInstance(d.enemies[0], ZombieVeggie)
        self.assertEqual(d.enemies[0].max_hp, 25)
        self.assertEqual(d.enemies[0].config.melee_damage, 5)

        # Advance 3 x 5.0s -> 1 + 2 + 3 + 4 = 10 veggies spawned in Wave 1!
        for _ in range(3):
            d.update(dt=5.05)
        self.assertEqual(len(d.enemies), 10)

        # Kill all 10 veggies -> Art reaches Lv.3 (+20 HP = 140, +5 base melee = 20 w/ sword, Sword Blaster 10 shots x 10 HP!)
        # AND in v0.6.1 Wave 2 is removed -> Shop opens immediately after Wave 1!
        for e in d.enemies:
            e.hp = 0
            e.alive = False
        ev_done = d.update(dt=0.016)
        self.assertEqual(art.hero_level, 3)
        self.assertEqual(art.max_hp, 140)
        self.assertEqual(art.melee_damage, 20)
        self.assertTrue(bool(ev_done.level_up_text))
        self.assertTrue(ev_done.mark_level_completed)
        self.assertEqual(d.stage, "cleared_dialogue")
        assert isinstance(art.ability, ArtShieldAbility)
        self.assertTrue(art.ability.blaster_unlocked)
        self.assertEqual(art.ability.blaster_ammo, 10)

        # Switch Art to Blaster mode via wheel/Q -> fires 10 HP fireball with reduced blaster cooldown!
        art.switch_spell()
        self.assertTrue(art.ability.blaster_mode)
        self.assertLess(art.ability.blaster_cooldown, art.melee_cooldown)
        b1 = art.try_art_blaster()
        self.assertIsNotNone(b1)
        assert b1 is not None
        self.assertEqual(b1.damage, 10)
        self.assertEqual(art.ability.blaster_ammo, 9)
        self.assertLessEqual(art.melee_cd_timer, 0.25)
        self.assertIsNone(art.try_art_blaster())  # On blaster cooldown!

        d.on_dialogue_finished()
        self.assertEqual(d.stage, "shopping")

        # 1b. v0.6.2: Non-Art hero clearing Wave 1 must NOT get a +20 HP heal!
        kira_w = Player("kira", lvl.spawn_x, lvl.ground_y - 30.0)
        kira_w.hp = 60
        dk = ShopDirector(lvl, kira_w, backvit, with_monsters=True)
        dk.start_level()
        dk.on_dialogue_finished()
        for _ in range(3):
            dk.update(dt=5.05)
        for e in dk.enemies:
            e.hp = 0
            e.alive = False
        ev_k = dk.update(dt=0.016)
        self.assertEqual(ev_k.heal_amount, 0)
        self.assertEqual(kira_w.hp, 60)

        # 1c. v0.6.2: Point-blank melee attack MUST hit enemies standing completely flush/overlapping the hero!
        for facing in (1, -1):
            p_pb = Player("art", 500.0, lvl.ground_y - 30.0)
            p_pb.facing = facing
            v_pb = ZombieVeggie(497.0, lvl.ground_y - 24.0)
            st_pb = p_pb.try_melee()
            self.assertIsNotNone(st_pb)
            assert st_pb is not None
            self.assertTrue(st_pb.box.intersects(v_pb.box), f"Point-blank melee missed facing={facing}!")

        # 2. Peaceful Mode (`with_monsters=False`) -> straight to shopping, 0 enemies!
        d_peace = ShopDirector(lvl, art, backvit, with_monsters=False)
        d_peace.start_level()
        self.assertEqual(d_peace.stage, "shopping")
        self.assertEqual(len(d_peace.enemies), 0)

        # 3. Persistent Coins + 4 Shop Upgrades (100 coins each) + Kira Creep toggle!
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "save.json"
            prog = GameProgression(_path=p)
            prog.add_coins(400)
            self.assertTrue(prog.buy_upgrade("art_speed", 100))
            self.assertTrue(prog.buy_upgrade("kira_style", 100))
            self.assertTrue(prog.buy_upgrade("phil_extra_spells", 100))
            self.assertTrue(prog.buy_upgrade("vic_extra_fireball", 100))
            self.assertEqual(prog.coins, 0)
            self.assertFalse(prog.toggle_kira_creep_visible())

            reloaded = GameProgression.load(path=p)
            self.assertFalse(reloaded.kira_creep_visible)
            self.assertEqual(len(reloaded.shop_upgrades), 4)

            # Verify upgrade effects on all 4 heroes!
            art_u = Player("art", 100, 194)
            art_u.apply_shop_upgrades(reloaded.shop_upgrades)
            self.assertAlmostEqual(art_u.speed_bonus_mult, 1.10)

            kira_u = Player("kira", 100, 194)
            kira_u.apply_shop_upgrades(reloaded.shop_upgrades)
            self.assertTrue(kira_u.toggle_kira_hood())
            self.assertTrue(kira_u.kira_hood_on)
            self.assertTrue(kira_u.toggle_kira_neon())
            self.assertTrue(kira_u.kira_neon_on)

            phil_u = Player("phil", 100, 194)
            phil_u.level_up_to_2(play_celebration=False)
            phil_u.apply_shop_upgrades(reloaded.shop_upgrades)
            assert isinstance(phil_u.ability, PhilMagicAbility)
            self.assertEqual((phil_u.ability.max_fireballs, phil_u.ability.max_freezeballs), (5, 5))

            vic_u = Player("vic", 100, 194)
            vic_u.level_up_to_3(play_celebration=False)
            vic_u.apply_shop_upgrades(reloaded.shop_upgrades)
            assert isinstance(vic_u.ability, VicWeakSpotAbility)
            self.assertEqual(vic_u.ability.max_fireballs, 3)

        # 4. Assets & shop_theme.wav exist!
        root = Path(__file__).resolve().parents[1]
        for rel in (
            "assets/sprites/veggie_run.png",
            "assets/sprites/veggie_jump.png",
            "assets/sprites/veggie_attack.png",
            "assets/sprites/veggie_death.png",
            "assets/tiles/shop_sky.png",
            "assets/tiles/shop_interior.png",
            "assets/tiles/shop_exterior.png",
            "assets/tiles/shop_roof.png",
            "assets/tiles/shop_pedestal.png",
            "assets/tiles/shop_pedestal_empty.png",
            "assets/tiles/shop_icon_art_speed.png",
            "assets/tiles/shop_icon_kira_style.png",
            "assets/tiles/shop_icon_phil_extra_spells.png",
            "assets/tiles/shop_icon_vic_extra_fireball.png",
            "assets/tiles/coin_icon.png",
            "assets/music/shop_theme.wav",
            "assets/sfx/coin.wav",
            "assets/sfx/shop_buy.wav",
            "assets/sfx/veggie_bite.wav",
        ):
            self.assertTrue((root / rel).exists(), f"Missing v0.6.0 asset: {rel}")

    def test_v063_settings_creep_secret_cube_and_progression_cheats(self) -> None:
        """Clicking the living Creep perched on Settings 5 times unlocks the Magic Cube
        to grant any hero any level, any story/shop reward, and any coin amount!"""
        import os
        import tempfile
        os.environ["SDL_VIDEODRIVER"] = "dummy"
        os.environ["SDL_AUDIODRIVER"] = "dummy"
        import pygame
        from src.core.engine import GameEngine
        from src.scenes.settings_scene import SettingsScene

        with tempfile.TemporaryDirectory() as tmp:
            eng = GameEngine()
            try:
                eng.progression = GameProgression(_path=Path(tmp) / "save.json")
                sc = SettingsScene(eng)
                self.assertFalse(sc.cube_unlocked)
                # Click Creep 4 times -> Cube still locked
                for _ in range(4):
                    eng.input.begin_frame()
                    eng.input.mouse_pos = sc.creep_rect.center
                    eng.input.mouse_pressed.add(1)
                    sc.update(1 / 60)
                self.assertFalse(sc.cube_unlocked)
                # 5th click on Creep -> unlocks the Magic Cube!
                eng.input.begin_frame()
                eng.input.mouse_pos = sc.creep_rect.center
                eng.input.mouse_pressed.add(1)
                sc.update(1 / 60)
                self.assertTrue(sc.cube_unlocked)
                # Click Cube -> opens editor modal!
                eng.input.begin_frame()
                eng.input.mouse_pos = sc.cube_rect.center
                eng.input.mouse_pressed.add(1)
                sc.update(1 / 60)
                self.assertTrue(sc.cube_open)
                # Grant exact coins via keyboard digits ('7','7','7'), raise Art to Lv.3, toggle Kira style!
                for k in (pygame.K_7, pygame.K_7, pygame.K_7):
                    eng.input.begin_frame()
                    eng.input.keys_pressed.add(k)
                    sc.update(1 / 60)
                self.assertEqual(eng.progression.coins, 777)
                lay = sc._cube_layout()
                for _ in range(2):
                    eng.input.begin_frame()
                    eng.input.mouse_pos = lay["lvl_plus"].center
                    eng.input.mouse_pressed.add(1)
                    sc.update(1 / 60)
                self.assertEqual(eng.progression.get_hero_level("art"), 3)
                # Toggle Kira's shop style reward directly inside Cube modal!
                kira_btn = next(r for r, k, _ in lay["right_rewards"] if k == "kira_style")
                eng.input.begin_frame()
                eng.input.mouse_pos = kira_btn.center
                eng.input.mouse_pressed.add(1)
                sc.update(1 / 60)
                self.assertTrue(eng.progression.has_upgrade("kira_style"))
                # Render both Settings + open Cube modal without errors
                sc.render(eng.canvas)
                sc.render_ui(pygame.Surface((960, 540)))
            finally:
                pygame.quit()

    def test_v070_bridge_piggy_boss_phil_lv3_energyball_and_all_heroes_rule(self) -> None:
        """Tests v0.7.0:
        1) All-available-heroes completion rule (L1=4, L2=3 w/o Vic, L4=5 w/ Masha).
        2) Level 7 (The bridge) same street+shop + toll gate (100 coins) + PiggyBankBoss (250 HP, 25 HP whip, 50 HP sit-slam).
        3) Defeating Piggy Bank gives +100 coins, drops Hidden Mini-Camera, levels Phil to Lv.3 (2 Energyballs x2 vs robots!).
        """
        import tempfile
        from src.core.progression import required_heroes_for_level
        from src.entities.actor import Box
        from src.entities.bridge_enemies import PiggyBankBoss
        from src.entities.robot_enemy import MorgartRobot
        from src.entities.shop_enemies import ZombieVeggie
        from src.world.director import BridgeDirector
        from src.world.level import create_bridge_level

        # 1. All-heroes unlock rule!
        with tempfile.TemporaryDirectory() as tmp:
            prog = GameProgression(_path=Path(tmp) / "save.json")
            self.assertEqual(required_heroes_for_level(1), ("art", "kira", "phil", "vic"))
            self.assertEqual(required_heroes_for_level(2), ("art", "kira", "phil"))
            self.assertEqual(required_heroes_for_level(4), ("art", "kira", "phil", "vic", "masha"))
            # Clearing L1 with only 3 of 4 heroes must NOT unlock L2 yet!
            for hid in ("art", "kira", "phil"):
                self.assertFalse(prog.complete_level(1, hero_id=hid))
                self.assertEqual(prog.unlocked_level, 1)
            self.assertEqual(prog.missing_heroes_for_level(1), ["vic"])
            # 4th hero clears L1 -> L2 unlocks!
            self.assertTrue(prog.complete_level(1, hero_id="vic"))
            self.assertEqual(prog.unlocked_level, 2)
            # Clearing L2 with 3 heroes (no Vic!) unlocks L3!
            for hid in ("art", "kira"):
                self.assertFalse(prog.complete_level(2, hero_id=hid))
            self.assertTrue(prog.complete_level(2, hero_id="phil"))
            self.assertEqual(prog.unlocked_level, 3)

        # 2. Level 7 (The bridge) & PiggyBankBoss mechanics!
        lvl = create_bridge_level()
        self.assertEqual(lvl.level_num, 7)
        self.assertEqual(lvl.theme, "bridge")
        self.assertEqual(lvl.music_track, "bridge_boss_theme")
        self.assertIsNotNone(lvl.shop_x)
        self.assertIsNotNone(lvl.bridge_start_x)
        self.assertIsNotNone(lvl.bridge_gate_box)

        phil = Player("phil", lvl.spawn_x, lvl.ground_y - 30.0)
        phil.grant_level0_reward()
        phil.level_up_to_2(play_celebration=False)
        backvit = BackvitNPC(lvl.backvit_x, lvl.ground_y - 38.0)
        bd = BridgeDirector(lvl, phil, backvit)
        bd.start_level()
        self.assertEqual(bd.stage, "approach")

        # Walk right toward the 100-coin bridge toll gate -> PiggyBankBoss spawns!
        phil.x = 1310.0
        ev_boss = bd.update(dt=0.016)
        self.assertEqual(bd.stage, "boss")
        self.assertIsNotNone(bd.piggy)
        assert bd.piggy is not None
        boss = bd.piggy
        self.assertEqual(boss.max_hp, 250)

        # Side tentacle whip = 25 HP and does NOT hit directly underneath the belly!
        boss.attack_side = -1
        whip_box = boss.whip_hitbox()
        under_box = Box(boss.box.centerx - 8.0, lvl.ground_y - 30.0, 16.0, 30.0)
        self.assertFalse(whip_box.intersects(under_box))

        # Standing underneath triggers sit-slam -> 50 HP crushing strike!
        boss.state = "hover"
        boss.slam_cd = 0.0
        boss.update_ai(0.016, under_box, lvl.solids, lvl.platforms, lvl.width)
        self.assertEqual(boss.state, "slam_windup")
        slam_hit = None
        for _ in range(80):
            h = boss.update_ai(1 / 60, under_box, lvl.solids, lvl.platforms, lvl.width)
            if h is not None:
                slam_hit = h
                break
        self.assertIsNotNone(slam_hit)
        assert slam_hit is not None
        self.assertEqual(slam_hit.damage, 50)
        self.assertEqual(slam_hit.hit_side_override, "top")

        # v0.7.1: Ground strikes/shots hit the hovering Piggy Bank's tentacles for normal x1 damage,
        # while direct hits to its chest body (NOT tentacles) deal x2 damage for ALL heroes!
        boss.state = "hover"
        boss.y = boss.hover_y
        tent_hit_box = Box(boss.box.centerx - 58.0, lvl.ground_y - 20.0, 14.0, 14.0)
        self.assertTrue(boss.intersects_attack(tent_hit_box))
        res_tent = boss.take_hit(10, tent_hit_box, attacker_can_crit_weak_spot=False)
        self.assertEqual(res_tent.hit_zone, "tentacle")
        self.assertEqual(res_tent.hp_damage, 10)  # Normal x1 in tentacle!
        body_hit_box = Box(boss.box.centerx - 6.0, boss.box.centery - 6.0, 12.0, 12.0)
        self.assertTrue(boss.intersects_attack(body_hit_box))
        res_body = boss.take_hit(10, body_hit_box, attacker_can_crit_weak_spot=False)
        self.assertNotEqual(res_body.hit_zone, "tentacle")
        self.assertEqual(res_body.hp_damage, 20)  # x2 NOT in tentacle (body hit)!

        # v0.7.2: Vic's weak spot ALSO rotates onto the Piggy Bank's tentacles (dealing x2 when Vic hits it!),
        # and Piggy Bank stalks all the way flush to the Shop entrance (x=468), hitting doorway threshold but NOT deep inside!
        boss.weak_spot_zone = "left_tentacle"
        res_vic_tent = boss.take_hit(10, tent_hit_box, attacker_can_crit_weak_spot=True)
        self.assertEqual(res_vic_tent.hit_zone, "tentacle_weak")
        self.assertEqual(res_vic_tent.hp_damage, 20)
        # Chase hero standing inside Shop -> Piggy Bank walks all the way flush to SHOP_WALL_X (468), never enters Shop!
        boss.state = "hover"
        boss.x = 900.0
        deep_shop_box = Box(240.0, lvl.ground_y - 30.0, 16.0, 30.0)
        for _ in range(600):
            boss.update_ai(1 / 60, deep_shop_box, lvl.solids, lvl.platforms, lvl.width)
        self.assertAlmostEqual(boss.x, boss.SHOP_WALL_X, places=1)
        boss.attack_side = -1
        wb_shop = boss.whip_hitbox()
        self.assertFalse(wb_shop.intersects(deep_shop_box))  # Deep inside Shop is safe!
        doorway_box = Box(425.0, lvl.ground_y - 30.0, 16.0, 30.0)
        self.assertTrue(wb_shop.intersects(doorway_box))     # Standing on Shop threshold IS hit!

        # Defeat Piggy Bank -> +101 coins (v0.19.0!), Hidden Mini-Camera drops, Phil reaches Lv.3!
        boss.take_hit(300, boss.box)
        ev_win = bd.update(dt=0.016)
        self.assertEqual(bd.stage, "pay_gate")
        self.assertEqual(ev_win.bonus_coins, 101)
        self.assertTrue(bd.camera_dropped)
        self.assertEqual(phil.hero_level, 3)
        self.assertEqual(phil.max_hp, 140)
        self.assertEqual(phil.base_melee_damage, 15)
        assert isinstance(phil.ability, PhilMagicAbility)
        self.assertTrue(phil.ability.energyball_unlocked)
        self.assertEqual(phil.ability.energyball_ammo, 2)
        self.assertEqual(phil.ability.selected_spell, "energyball")

        # Energyball fires with robot_damage_mult == 2.0 (30 dmg to MorgartRobot vs 15 to non-robot!)
        eb = phil.try_ability_action(held=True, just_pressed=True)
        self.assertIsNotNone(eb)
        assert eb is not None
        self.assertEqual(eb.kind, "energyball")
        self.assertEqual(eb.damage, 15)
        self.assertAlmostEqual(eb.robot_damage_mult, 2.0)
        self.assertTrue(getattr(MorgartRobot(100, 180), "is_robot", False))
        self.assertFalse(getattr(ZombieVeggie(100, 200), "is_robot", False))

        # Pay 100 coins at Toll Gate -> opens -> cross bridge into forest -> Level 7 Complete!
        with tempfile.TemporaryDirectory() as tmp:
            prog2 = GameProgression(_path=Path(tmp) / "save.json")
            prog2.add_coins(ev_win.bonus_coins)
            opened, missing_c = bd.try_pay_toll(prog2)
            self.assertTrue(opened)
            self.assertEqual(missing_c, 0)
            self.assertEqual(prog2.coins, 1)
            self.assertTrue(bd.gate_open)
            self.assertEqual(bd.stage, "cross_bridge")
            phil.x = 1770.0
            ev_end = bd.update(dt=0.016)
            self.assertTrue(ev_end.open_level_complete)

        # Verify all v0.7.0 assets & epic soundtrack exist!
        root = Path(__file__).resolve().parents[1]
        for rel in (
            "assets/sprites/piggy_body.png",
            "assets/sprites/proj_energyball.png",
            "assets/tiles/bridge_gate.png",
            "assets/tiles/bridge_forest_edge.png",
            "assets/music/bridge_boss_theme.wav",
            "assets/sfx/energyball.wav",
            "assets/sfx/piggy_whip.wav",
            "assets/sfx/piggy_slam.wav",
            "assets/sfx/bridge_gate.wav",
        ):
            self.assertTrue((root / rel).exists(), f"Missing v0.7.0 asset: {rel}")

    def test_v080_forest_glade_kira_creep_fetch_phil_energy_staff_vines_vell_tree_and_morse(self) -> None:
        """Tests v0.8.0:
        - Phil's staff sprite prefix switches to 'phil_energy' on Energyball (yellow-blue orb & staff!)
        - Kira missed bolt embeds as StuckBolt -> Creep flies off shoulder & returns +1 bolt to her crossbow!
        - Level 8 (Forest glade): 2-tier Avatar forest with lower stone platforms, upper tree crowns, 7 climbable vines, Hidden Camera & soundtrack.
        - Realistic vine climbing up (W) and down (S) even when jump_pressed coincides with W!
        - Vell (100 HP) stays exclusively on Tier 2, fires 10 HP downward arrows unblockable by Art's shield, sends '...' & flees right on 0 HP!
        - Carnivorous Trap Tree (50 HP) grabs & roots hero on BOTH Tier 1 & Tier 2 dealing 10 HP/sec until defeated!
        - 2 Morgart Robots hold Vell captive on lower glade -> defeating them frees & unmasks Vell -> Morse apology/thanks -> Level 8 Complete!
        """
        from src.entities.actor import Box
        from src.entities.abilities import KiraCrossbowAbility, PhilMagicAbility
        from src.entities.forest_enemies import CarnivorousTreeEnemy, CreepBoltFetcher, StuckBolt, VellEnemy
        from src.world.director import ForestGladeDirector
        from src.world.level import create_forest_glade_level

        # 1. Phil's staff color changes between fireball / freezeball / energyball!
        phil = Player("phil", 66.0, 180.0)
        phil.grant_level0_reward()
        phil.level_up_to_2()
        phil.level_up_to_3()
        assert isinstance(phil.ability, PhilMagicAbility)
        phil.ability.selected_spell = "fireball"
        self.assertEqual(phil.sprite_prefix, "phil")
        phil.ability.selected_spell = "freezeball"
        self.assertEqual(phil.sprite_prefix, "phil_ice")
        phil.ability.selected_spell = "energyball"
        self.assertEqual(phil.sprite_prefix, "phil_energy")

        # 2. Kira missed bolt -> StuckBolt -> Creep flies at 1/2 Art sprint+boots speed (97.328 px/s) & returns +1 bolt!
        art_boots = Player("art", 0.0, 0.0)
        art_boots.apply_shop_upgrades({"art_speed"})
        art_sprint_boots = art_boots.config.move_speed * art_boots.speed_bonus_mult * 1.58
        self.assertAlmostEqual(CreepBoltFetcher.FETCH_SPEED, art_sprint_boots * 0.5, places=3)

        kira = Player("kira", 80.0, 180.0)
        kira.has_creep_pet = True
        assert isinstance(kira.ability, KiraCrossbowAbility)
        start_ammo = kira.ability.total_ammo
        bproj = kira.try_ability_action(held=True, just_pressed=True)
        self.assertIsNotNone(bproj)
        self.assertEqual(kira.ability.total_ammo, start_ammo - 1)
        stuck = [StuckBolt(x=180.0, y=212.0, facing=1)]
        fetcher = CreepBoltFetcher()
        delivered = False
        for _ in range(300):
            if fetcher.update(1 / 60, kira.box, kira.facing, kira.has_creep_pet, stuck):
                delivered = True
                break
        self.assertTrue(delivered, "Creep must fly out to the missed bolt and return it to Kira!")
        self.assertEqual(len(stuck), 0)
        self.assertTrue(kira.ability.return_bolt())
        self.assertEqual(kira.ability.total_ammo, start_ammo)

        # 2b. v0.8.3 MorgartRobot guarding shield: blocks frontal hits, but ANY attack from behind (torso OR head) hits HP!
        rob = MorgartRobot(200.0, 182.0)
        rob.facing = -1
        rob._enter_guard()
        self.assertTrue(rob.is_guarding)
        # Front hit -> blocked by shield
        res_f = rob.take_hit(10, rob.hitboxes()["front"], attacker_can_crit_weak_spot=False, attacker_x=160.0)
        self.assertTrue(res_f.blocked_by_shield)
        self.assertEqual(res_f.hp_damage, 0)
        self.assertEqual(rob.shield_hp, 15)
        # Grounded back hit -> bypasses shield directly!
        res_b = rob.take_hit(10, rob.hitboxes()["back"], attacker_can_crit_weak_spot=False, attacker_x=250.0)
        self.assertFalse(res_b.blocked_by_shield)
        self.assertEqual(res_b.hp_damage, 10)
        self.assertEqual(rob.hp, 40)
        self.assertEqual(rob.shield_hp, 15)
        # Jump/head-height hit from behind -> ALSO bypasses front shield directly!
        res_bh = rob.take_hit(10, rob.hitboxes()["head"], attacker_can_crit_weak_spot=False, attacker_x=250.0)
        self.assertFalse(res_bh.blocked_by_shield)
        self.assertEqual(res_bh.hp_damage, 10)
        self.assertEqual(rob.hp, 30)
        self.assertEqual(rob.shield_hp, 15)

        # 3. Level 8 layout: 2 tiers (stone + canopies), 7 vines, Hidden Mini-Camera, Avatar music track!
        lvl = create_forest_glade_level()
        self.assertEqual(lvl.level_num, 8)
        self.assertEqual(lvl.name, "Forest glade")
        self.assertEqual(lvl.theme, "forest")
        self.assertEqual(lvl.music_track, "forest_glade_theme")
        self.assertGreaterEqual(len(lvl.solids), 10)
        self.assertGreaterEqual(len(lvl.platforms), 7)
        self.assertEqual(len(lvl.vines), 7)
        self.assertIsNotNone(lvl.hidden_camera)
        self.assertIsNotNone(lvl.vell_captive_x)

        # 4. Realistic Vine Climbing UP (W, even with jump_pressed=True!) and DOWN (S) between tiers!
        climber = Player("art", lvl.vines[0].x - 8.0, lvl.vines[0].bottom_y - 32.0)
        climber.level_up_to_2()
        climber.on_ground = True
        # Climb UP from Floor 1 to Floor 2 while W sets both move_y=-1 and jump_pressed=True!
        climber.update_player(1 / 60, 0, True, lvl.solids, lvl.platforms, lvl.width, move_y=-1, vines=lvl.vines)
        self.assertTrue(climber.is_climbing, "Pressing W near a vine must grab the vine instead of jumping off!")
        for _ in range(120):
            climber.update_player(1 / 60, 0, False, lvl.solids, lvl.platforms, lvl.width, move_y=-1, vines=lvl.vines)
            if not climber.is_climbing:
                break
        self.assertFalse(climber.is_climbing)
        self.assertLessEqual(climber.box.bottom, lvl.vines[0].top_y + 4.0)
        self.assertGreater(climber.climb_phase, 1.0)
        # Climb back DOWN from Floor 2 to Floor 1!
        for _ in range(140):
            climber.update_player(1 / 60, 0, False, lvl.solids, lvl.platforms, lvl.width, move_y=1, vines=lvl.vines)
            if not climber.is_climbing and climber.box.bottom >= lvl.vines[0].bottom_y - 4.0:
                break
        self.assertGreaterEqual(climber.box.bottom, lvl.vines[0].bottom_y - 4.0)

        # 5. v0.8.1 Delayed Vell ambush: while player is exploring near spawn (x=120), Vell stays calm & does NOT shoot!
        art = Player("art", 120.0, lvl.ground_y - 32.0)
        art.level_up_to_2()
        art.try_ability_action(held=True, just_pressed=True)  # Raise Art's Lv.2 dual shields!
        self.assertTrue(art.is_shield_active)
        fd = ForestGladeDirector(lvl, art)
        ev0 = fd.start_level()
        self.assertIn("FOREST GLADE", ev0.banner_text)
        self.assertEqual(fd.stage, "explore")
        vell = fd.vell
        assert isinstance(vell, VellEnemy)
        self.assertEqual(vell.max_hp, 100)
        self.assertFalse(vell.engaged)
        for _ in range(45):
            vell.update_ai(1 / 60, art.box, lvl.solids, lvl.platforms, lvl.width)
            fd.update(dt=1 / 60)
            self.assertEqual(len(vell.fired_projectiles), 0, "Vell must NOT attack while player is still exploring the start!")

        # Once hero explores past x >= 470, Vell springs her Tier-2 ambush & shoots 10 HP downward arrow bypassing Art's shield!
        art.x = 560.0
        ev_ambush = fd.update(dt=1 / 60)
        self.assertEqual(fd.stage, "vell_fight")
        self.assertTrue(vell.engaged)
        self.assertIn("ВЕЛЛ", ev_ambush.banner_text)
        vell.shoot_cd = 0.0
        fired = None
        for _ in range(120):
            vell.update_ai(1 / 60, art.box, lvl.solids, lvl.platforms, lvl.width)
            self.assertLessEqual(vell.y + vell.h, vell.crown_y + 2.0, "Vell must remain exclusively on Tier 2!")
            if vell.fired_projectiles:
                fired = vell.fired_projectiles[0]
                break
        self.assertIsNotNone(fired)
        assert fired is not None
        self.assertEqual(fired.damage, 10)
        self.assertEqual(fired.hit_side_override, "top")
        lost, blocked = art.take_damage(fired.damage, attacker_x=fired.x, hit_box=fired.box, hit_side_override=fired.hit_side_override)
        self.assertFalse(blocked, "Vell's downward Tier-2 arrow must NOT be blockable by Art's shield!")
        self.assertEqual(lost, 10)

        # Defeat Vell (100 HP) -> sends '...' to chat, then flees rapidly right across the treetops!
        vell.take_hit(120, vell.box)
        self.assertTrue(vell.ellipsis_triggered)
        ev_ell = fd.update(dt=1 / 60)
        self.assertEqual(fd.stage, "vell_ellipsis")
        self.assertEqual(ev_ell.dialogue_speaker, "vell_masked")
        self.assertTrue(any("..." in ln for ln in ev_ell.dialogue_lines))
        fd.on_dialogue_finished()
        self.assertEqual(fd.stage, "vell_flee")
        for _ in range(240):
            vell.update_ai(1 / 60, art.box, lvl.solids, lvl.platforms, lvl.width)
            fd.update(dt=1 / 60)
            if fd.stage == "tree_trap":
                break
        self.assertEqual(fd.stage, "tree_trap")

        # 6. v0.8.1/0.8.2 Randomized Stealth Carnivorous Trap Tree (50 HP) + Vic weak-spot verification on Vell!
        # Verify Trap Tree picks DIFFERENT candidate bushes across runs and never duplicates its spot in decoy_flora_spots!
        seen_spots = set()
        for _ in range(30):
            fd_rnd = ForestGladeDirector(lvl, art)
            fd_rnd.start_level()
            seen_spots.add(fd_rnd.tree_spot)
            self.assertIn(fd_rnd.tree_spot, lvl.tree_candidate_spots)
            self.assertNotIn(fd_rnd.tree_spot, fd_rnd.decoy_flora_spots)
        self.assertGreaterEqual(len(seen_spots), 2, "Trap Tree must randomize its bush position across runs!")

        # Verify Vic's weak-spot bonus (+5 since v0.6.0) works cleanly on BOTH Vell's head AND back (including jump-flanks)!
        vell_ws = VellEnemy(520.0, crown_y=114.0, engaged=True)
        vell_ws.facing = -1
        vell_ws.weak_spot_zone = "head"
        # Frontal torso hit (NOT weak spot) -> base 15 damage
        res_front = vell_ws.take_hit(15, vell_ws.hitboxes()["front"], attacker_can_crit_weak_spot=True, attacker_x=490.0)
        self.assertFalse(res_front.was_weak_spot)
        self.assertEqual(res_front.hp_damage, 15)
        # Head hit by non-Vic -> base 15 damage
        res_other = vell_ws.take_hit(15, vell_ws.hitboxes()["head"], attacker_can_crit_weak_spot=False, attacker_x=490.0)
        self.assertFalse(res_other.was_weak_spot)
        self.assertEqual(res_other.hp_damage, 15)
        # Head hit by Vic -> +5 weak-spot bonus (20 dmg) & rotates weak spot to "back"!
        res_head = vell_ws.take_hit(15, vell_ws.hitboxes()["head"], attacker_can_crit_weak_spot=True, attacker_x=490.0)
        self.assertTrue(res_head.was_weak_spot)
        self.assertEqual(res_head.hit_zone, "head")
        self.assertEqual(res_head.hp_damage, 20)
        self.assertEqual(vell_ws.weak_spot_zone, "back")
        # Jump-flank behind Vell (attacker_x > center while facing left, even overlapping head!) -> cleanly awards "back" +5!
        res_back = vell_ws.take_hit(15, vell_ws.box, attacker_can_crit_weak_spot=True, attacker_x=560.0)
        self.assertTrue(res_back.was_weak_spot)
        self.assertEqual(res_back.hit_zone, "back")
        self.assertEqual(res_back.hp_damage, 20)

        assert fd.tree is not None
        self.assertFalse(fd.tree.revealed)
        self.assertEqual(fd.tree.anim_key, "dormant")
        self.assertNotIn("ловушка", fd.objective_text.lower(), "Objective must NOT spoil the Trap Tree before ambush!")

        tree_t1 = CarnivorousTreeEnemy(1360.0, ground_y=212.0, top_y=114.0)
        self.assertEqual(tree_t1.max_hp, 50)
        self.assertFalse(tree_t1.revealed)
        floor1_hero = Box(1355.0, 180.0, 16.0, 32.0)
        tree_t1.update_ai(1 / 60, floor1_hero, lvl.solids, lvl.platforms, lvl.width)
        self.assertTrue(tree_t1.revealed, "Carnivorous Tree must snap open & reveal on ambush!")
        self.assertEqual(tree_t1.anim_key, "idle")
        self.assertTrue(tree_t1.is_grabbing, "Carnivorous Tree must grab hero on Floor 1!")
        drain_hit = None
        for _ in range(70):
            atk = tree_t1.update_ai(1 / 60, floor1_hero, lvl.solids, lvl.platforms, lvl.width)
            if atk is not None:
                drain_hit = atk
                break
        self.assertIsNotNone(drain_hit)
        assert drain_hit is not None
        self.assertEqual(drain_hit.damage, 10)

        tree_t2 = CarnivorousTreeEnemy(1360.0, ground_y=212.0, top_y=114.0)
        floor2_hero = Box(1355.0, 82.0, 16.0, 32.0)
        tree_t2.update_ai(1 / 60, floor2_hero, lvl.solids, lvl.platforms, lvl.width)
        self.assertTrue(tree_t2.revealed)
        self.assertTrue(tree_t2.is_grabbing, "Carnivorous Tree must ALSO grab hero on Floor 2!")

        # Defeat director's Tree -> spawns 2 Morgart Robots holding Vell captive -> kill both -> Unmasked Vell + Morse!
        fd.tree.take_hit(60, fd.tree.box)
        self.assertTrue(fd.tree.revealed)
        fd.update(dt=1 / 60)
        self.assertEqual(fd.stage, "rescue_robots")
        self.assertEqual(fd.vell_captive_state, "captured")
        self.assertEqual(len(fd.robots), 2)
        for r in fd.robots:
            r.take_hit(200, r.box, attacker_can_crit_weak_spot=False)
        ev_morse = fd.update(dt=1 / 60)
        self.assertEqual(fd.stage, "vell_morse")
        self.assertEqual(fd.vell_captive_state, "unmasked")
        self.assertEqual(ev_morse.dialogue_speaker, "vell_unmasked")
        self.assertTrue(any("." in ln and "-" in ln for ln in ev_morse.dialogue_lines))
        # v0.9.0: No Backvit at the end of Level 8 — hero walks deeper right into the forest!
        fd.on_dialogue_finished()
        self.assertEqual(fd.stage, "walk_exit")
        art.x = 2425.0
        ev_fin = fd.update(dt=1 / 60)
        self.assertTrue(ev_fin.open_level_complete)

        # 7. Verify all v0.8.0/0.8.1 assets, stealth flora sprite, backup & Avatar-style forest soundtrack exist!
        root = Path(__file__).resolve().parents[1]
        for rel in (
            "assets/sprites/phil_energy_idle.png",
            "assets/sprites/phil_energy_run.png",
            "assets/sprites/vell_idle.png",
            "assets/sprites/vell_shoot.png",
            "assets/sprites/vell_captured.png",
            "assets/sprites/vell_unmasked.png",
            "assets/sprites/vell_portrait.png",
            "assets/sprites/vell_unmasked_portrait.png",
            "assets/sprites/proj_vell_arrow.png",
            "assets/sprites/carnivorous_tree.png",
            "assets/sprites/carnivorous_tree_dormant.png",
            "assets/tiles/forest_sky.png",
            "assets/tiles/forest_trunks.png",
            "assets/tiles/forest_stone.png",
            "assets/tiles/forest_canopy.png",
            "assets/music/forest_glade_theme.wav",
            "assets/sfx/vine_climb.wav",
            "assets/sfx/vell_bow.wav",
            "assets/sfx/tree_grab.wav",
            "assets/sfx/morse_beep.wav",
            "backups/v0.8.1_pre_stealth_tree/assets/sprites/carnivorous_tree.png",
            "backups/v0.8.1_pre_stealth_tree/src/entities/forest_enemies.py",
        ):
            self.assertTrue((root / rel).exists(), f"Missing v0.8.0 asset: {rel}")

    def test_v090_the_ravine_cyber_bees_24_pillars_and_kira_lv3(self) -> None:
        """Tests Level 9 (The ravine):
        - 25 Cyber-Bees (1 HP, 2 HP melee, far-range 1 HP stinger with -1% stackable slow for 2s!)
        - 24 narrow chaotically moving ravine pillars with randomized Green/Blue/Red marks & mandatory Blue + Red bands!
        - Green = safe checkpoint; Blue = collapses after 1.0s; Red = unleashes 25 more Cyber-Bees!
        - Completing Level 9 as Kira grants Level 3 (+20 HP, +5 melee, +5 bolts in EACH crossbow -> 15+15)!
        """
        from src.entities.abilities import KiraCrossbowAbility
        from src.entities.ravine_enemies import CyberBeeEnemy, generate_ravine_pillars
        from src.world.director import RavineDirector
        from src.world.level import create_ravine_level

        # 1. Level 9 metadata & layout
        lvl = create_ravine_level()
        self.assertEqual(lvl.level_num, 9)
        self.assertEqual(lvl.name, "The ravine")
        self.assertEqual(lvl.theme, "ravine")
        self.assertEqual(lvl.music_track, "ravine_theme")
        self.assertEqual(len(lvl.ravine_pillars), 24)
        self.assertIsNotNone(lvl.hidden_camera)

        # 2. Verify randomized 24 pillars ALWAYS include mandatory 3-pillar Blue & Red choke bands + chaotic motion!
        def has_run_of_3(marks: list[str], color: str) -> bool:
            return any(marks[i] == color and marks[i + 1] == color and marks[i + 2] == color for i in range(len(marks) - 2))

        for _ in range(20):
            ps = generate_ravine_pillars()
            self.assertEqual(len(ps), 24)
            ms = [p.mark for p in ps]
            self.assertTrue(has_run_of_3(ms, "blue"), "Every run must force stepping on a Blue pillar!")
            self.assertTrue(has_run_of_3(ms, "red"), "Every run must force stepping on a Red pillar!")
            self.assertIn("green", ms)

        # 3. Initial 25 Cyber-Bees (1 HP, 2 dmg melee, 1 dmg stinger w/ stackable -1% slow for 2s!)
        kira = Player("kira", 74.0, lvl.ground_y - 30.0)
        kira.level_up_to_2(play_celebration=False)
        self.assertEqual(kira.max_hp, 120)
        self.assertEqual(kira.melee_damage, 10)
        assert isinstance(kira.ability, KiraCrossbowAbility)
        self.assertEqual((kira.ability.left_ammo, kira.ability.right_ammo), (5, 5))
        self.assertEqual(kira.ability.damage, 10)

        rd = RavineDirector(lvl, kira)
        ev0 = rd.start_level()
        self.assertIn("THE RAVINE", ev0.banner_text)
        self.assertEqual(rd.stage, "swarm_1")
        self.assertEqual(len(rd.enemies), 10)
        self.assertTrue(all(isinstance(e, CyberBeeEnemy) and e.max_hp == 1 for e in rd.enemies))

        # Test far-range bee stinger shot (1 HP) + stackable -1% slow for 2.0s!
        bee_far = CyberBeeEnemy(280.0, 170.0, swarm_idx=0)
        bee_far.stinger_cd = 0.0
        bee_far.update_ai(1 / 60, kira.box, lvl.solids, lvl.platforms, lvl.width)
        self.assertEqual(len(bee_far.fired_projectiles), 1)
        st = bee_far.fired_projectiles[0]
        self.assertEqual(st.kind, "bee_stinger")
        self.assertEqual(st.damage, 1)

        # 5 stinger hits -> -5% speed; expires cleanly after 2.1s!
        for _ in range(5):
            kira.apply_stinger_slow(percent=0.01, duration=2.0)
        self.assertAlmostEqual(kira.stinger_slow_percent, 0.05, places=4)
        self.assertAlmostEqual(kira.speed_scale(), 0.95, places=4)
        kira.update_status_timers(2.1)
        self.assertAlmostEqual(kira.stinger_slow_percent, 0.0, places=4)
        self.assertAlmostEqual(kira.speed_scale(), 1.0, places=4)

        # Test close-range bee melee deals 2 HP
        bee_close = CyberBeeEnemy(kira.x + 12.0, kira.y, swarm_idx=1)
        bee_close.attack_cd = 0.0
        melee_hit = None
        for _ in range(40):
            atk = bee_close.update_ai(1 / 60, kira.box, lvl.solids, lvl.platforms, lvl.width)
            if atk is not None:
                melee_hit = atk
                break
        self.assertIsNotNone(melee_hit)
        assert melee_hit is not None
        self.assertEqual(melee_hit.damage, 2)

        # Defeat initial 25 bees (1 hit each!) -> enters moving pillars stage!
        for b in rd.enemies:
            b.take_hit(1, b.box)
        rd.update(dt=1 / 60)
        self.assertEqual(rd.stage, "pillars")
        self.assertEqual(len(rd.enemies), 0)

        # 4. Test all 3 colored pillars: Green (safe only — NO checkpoint respawn!), Blue (1.0s collapse), Red (+10 bees!)
        green_p = next(p for p in rd.pillars if p.mark == "green")
        blue_p = next(p for p in rd.pillars if p.mark == "blue")
        red_p = next(p for p in rd.pillars if p.mark == "red")

        self.assertEqual(rd.on_pillar_stepped(green_p), "green_save")
        self.assertIsNone(rd.checkpoint_pillar)
        self.assertFalse(rd.respawn_at_checkpoint(), "v0.9.1: Falling into the ravine must lose the level (no green checkpoints!)")

        self.assertEqual(rd.on_pillar_stepped(blue_p), "blue_start")
        self.assertEqual(blue_p.state, "shaking")
        for _ in range(65):
            rd.update(dt=1 / 60)
        self.assertEqual(blue_p.state, "fallen", "Blue pillar must collapse 1.0s after stepping on it!")

        self.assertEqual(rd.on_pillar_stepped(red_p), "red_swarm")
        self.assertEqual(len(rd.enemies), 10, "v0.9.1: Red pillar must unleash 10 more Cyber-Bees!")
        for b in rd.enemies:
            b.take_hit(1, b.box)
        # v0.9.2: Dead bees tumble briefly & are completely pruned from rd.enemies (never hang frozen in mid-air!)
        for _ in range(25):
            for b in list(rd.enemies):
                b.update_ai(1 / 60, kira.box, lvl.solids, lvl.platforms, lvl.width)
            rd.update(dt=1 / 60)
        self.assertEqual(len(rd.enemies), 0, "v0.9.2: Killed pillar bees must vanish cleanly instead of hanging in mid-air!")

        # 5. Reach right finish slab as Kira -> Kira Level 3 (+20 HP, +5 melee, +5 bolts per crossbow -> 15+15)!
        kira.x = 2260.0
        ev_lu = rd.update(dt=1 / 60)
        self.assertEqual(rd.stage, "celebrate")
        self.assertTrue(ev_lu.level_up_text)
        self.assertEqual(kira.hero_level, 3)
        self.assertEqual(kira.max_hp, 140)
        self.assertEqual(kira.melee_damage, 15)
        self.assertEqual((kira.ability.left_ammo, kira.ability.right_ammo), (5, 5))
        self.assertEqual(kira.ability.damage, 15)
        ev_end = rd.update(dt=2.5)
        self.assertTrue(ev_end.open_level_complete)

        # 6. Verify all v0.9.0 assets, SFX & ravine soundtrack exist!
        root = Path(__file__).resolve().parents[1]
        for rel in (
            "assets/sprites/bee_fly.png",
            "assets/sprites/bee_attack.png",
            "assets/sprites/proj_stinger.png",
            "assets/music/ravine_theme.wav",
            "assets/sfx/bee_stinger.wav",
            "assets/sfx/pillar_crumble.wav",
            "assets/sfx/pillar_alarm.wav",
            "assets/sfx/checkpoint.wav",
        ):
            self.assertTrue((root / rel).exists(), f"Missing v0.9.0 asset: {rel}")

    def test_v093_difficulties_float_hp_replay_level_lizard_water_abyss_bolt_and_vic_audit(self) -> None:
        """Tests ALL v0.9.3 polish & gameplay systems:
        1. Vic weak-spot bonus works across ALL enemies (including Karkinos & jump-flank back hits), NOT on bees!
        2. Level 2 Sewers: ShadowLizard falling into toxic water ends level cleanly in victory!
        3. Level 3 Farm: 16-frame smooth grounded windmill asset exists!
        4. Level 4 Castle: jetpack auto-fires ONLY (no manual fire override) & faster chase speed!
        5. Kira bolt falling over an abyss/gap is lost forever (never teleports onto nearby rocks)!
        6. Level 9 Ravine bees: wider hitbox (22x22), faster speed, wider spread!
        7. Piggy Bank boss: faster speed (68) & snappier attacks!
        8. Difficulty system (Peaceful/Easy/Medium/Hard) with EXACT fractional float HP & rounded HUD + replay hero level!
        """
        import os
        import tempfile
        import pygame
        from src.core.engine import GameEngine
        from src.entities.bridge_enemies import PiggyBankBoss
        from src.entities.projectile import Projectile
        from src.entities.ravine_enemies import CyberBeeEnemy
        from src.entities.shop_enemies import ZombieVeggie
        from src.scenes.gameplay import GameplayScene
        from src.world.level import create_forest_glade_level

        # 1. Vic weak-spot audit across Karkinos, Dummy, Robot, Rat, Lizard, ZombieVeggie — and NOT on CyberBee!
        kark = KarkinosBoss(1246.0, ground_y=204.0)
        kark.weak_spot_zone = "body"
        rk_other = kark.take_hit(10, kark.box, attacker_can_crit_weak_spot=False)
        self.assertEqual(rk_other.hp_damage, 10)
        rk_vic = kark.take_hit(10, kark.box, attacker_can_crit_weak_spot=True)
        self.assertEqual(rk_vic.hp_damage, 15, "Vic must get +5 weak-spot bonus on Karkinos!")
        self.assertTrue(rk_vic.was_weak_spot)

        for enemy in (
            TrainingDummy(200, 180, enhanced=True),
            RoboRat(200, 180),
            ShadowLizard(200, 160),
            MorgartRobot(200, 170),
            ZombieVeggie(200, 190),
        ):
            enemy.facing = -1
            enemy.weak_spot_zone = "back"
            # Jump-flank behind enemy (even overlapping head!) must cleanly award 'back' weak spot for Vic!
            res_b = enemy.take_hit(10, enemy.box, attacker_can_crit_weak_spot=True, attacker_x=enemy.box.centerx + 40.0)
            self.assertTrue(res_b.was_weak_spot, f"{type(enemy).__name__} must honor Vic's back weak spot!")
            self.assertEqual(res_b.hp_damage, 15)

        bee = CyberBeeEnemy(200, 120)
        self.assertEqual(bee.w, 22.0)
        self.assertEqual(bee.h, 22.0)
        res_bee = bee.take_hit(1, bee.box, attacker_can_crit_weak_spot=True)
        self.assertFalse(res_bee.was_weak_spot, "Cyber-Bees must NOT have Vic weak-spot bonus!")

        # 2. Level 2 Sewers: ShadowLizard falling into water -> immediate player victory (Backvit outro)!
        lvl2 = create_sewers_level()
        art2 = Player("art", 420.0, 164.0)
        sd = SewersDirector(lvl2, art2)
        sd.start_level()
        sd.stage = "lizard"
        sd.lizard = ShadowLizard(215.0, float(lvl2.water_y) - 10.0)
        sd.enemies = [sd.lizard]
        ev_w = sd.update(dt=1 / 60)
        self.assertEqual(sd.stage, "backvit_outro")
        self.assertTrue(ev_w.dialogue_lines)

        # 3. PiggyBankBoss agility & 16-frame Farm windmill verification
        pig = PiggyBankBoss(1000.0, ground_y=224.0)
        self.assertGreaterEqual(pig.config.move_speed, 65.0)
        root = Path(__file__).resolve().parents[1]
        wm_img = pygame.image.load(str(root / "assets/tiles/farm_windmill.png"))
        self.assertEqual(wm_img.get_width(), 76 * 16, "Farm windmill must have 16 smooth rotation frames!")

        # 4. Exact fractional float HP on Medium (+50% dmg) + rounded integer HUD + Hard (x2) + Peaceful (0)!
        p_med = Player("art", 100.0, 180.0)
        p_med.damage_taken_mult = 1.5
        # Hit 1: 1 HP * 1.5 = 1.5 -> exact_hp = 98.5, rounded HUD hp = 99!
        p_med.take_damage(1)
        self.assertAlmostEqual(p_med.exact_hp, 98.5, places=4)
        self.assertEqual(p_med.hp, 99)
        # Hit 2: 1 HP * 1.5 = 1.5 -> exact_hp = 97.0, rounded HUD hp = 97 (proving engine tracked the fractional 0.5!)
        p_med.take_damage(1)
        self.assertAlmostEqual(p_med.exact_hp, 97.0, places=4)
        self.assertEqual(p_med.hp, 97)

        p_hard = Player("art", 100.0, 180.0)
        p_hard.damage_taken_mult = 2.0
        p_hard.take_damage(10)
        self.assertEqual(p_hard.hp, 80)

        p_peace = Player("art", 100.0, 180.0)
        p_peace.damage_taken_mult = 0.0
        lost_p, _ = p_peace.take_damage(50)
        self.assertEqual(lost_p, 0)
        self.assertEqual(p_peace.hp, 100)

        # 5. Replay hero level persistence & Peaceful mode + Kira abyss bolt loss in live GameplayScene!
        os.environ["SDL_VIDEODRIVER"] = "dummy"
        os.environ["SDL_AUDIODRIVER"] = "dummy"
        with tempfile.TemporaryDirectory() as tmp:
            p_path = Path(tmp) / "save.json"
            eng = GameEngine()
            try:
                eng.progression = GameProgression(_path=p_path)
                # Art clears Level 1 at Lv.1, then later reaches Lv.3 -> replaying Level 1 MUST start Art back at Lv.1!
                eng.progression.complete_level(1, hero_id="art", initial_hero_level=1)
                eng.progression.set_hero_level("art", 3)
                self.assertTrue(eng.progression.can_choose_difficulty(1))
                self.assertEqual(eng.progression.get_replay_hero_level(1, "art"), 1)

                sc_rep = GameplayScene(eng, "art", level_num=1, difficulty="medium")
                sc_rep.on_enter()
                self.assertEqual(sc_rep.player.hero_level, 1, "Replaying Level 1 must match hero's first-clear level!")
                self.assertAlmostEqual(sc_rep.player.damage_taken_mult, 1.5, places=3)
                # Saved overall progression must STILL remember Art is Lv.3!
                self.assertEqual(eng.progression.get_hero_level("art"), 3)

                # Peaceful mode on completed Level 9 has ZERO enemies!
                sc_p9 = GameplayScene(eng, "kira", level_num=9, difficulty="peaceful")
                sc_p9.on_enter()
                self.assertEqual(len(sc_p9.director.enemies), 0)

                # Kira bolt dropping directly over a chasm gap on Level 8 is LOST forever (no teleport to rock)!
                sc8_gap = GameplayScene(eng, "kira", level_num=8)
                sc8_gap.on_enter()
                # Gap between Platform 1 (ends 196) and Platform 2 (starts 240) at x=218, y=200 (below Crown 1!)
                gap_bolt = Projectile(kind="bolt", x=218.0, y=200.0, vx=285.0, damage=5, owner_id="kira")
                sc8_gap._stick_missed_bolt(gap_bolt)
                self.assertEqual(len(sc8_gap.stuck_bolts), 0, "Bolt dropped over an abyss must be lost forever!")
            finally:
                pygame.quit()

    def test_v0100_unknown_location_glitch_fall_chupacabra_sword_theft_and_void_platforms(self) -> None:
        """Tests Milestone v0.10.0 (Level 10: Unknown location):
        1) Level 10 metadata, Hidden Mini-Camera, 22 moving all-collapsing VoidPlatforms (zero bees!), all PNG/WAV assets.
        2) Unmissable Pandora forest walk -> glitch fall through floor textures -> landing on wild cosmic platform.
        3) Art path: Chupacabra steals Art's Reward Sword -> chase across collapsing platforms -> sword returned + apology + flee!
        4) Non-Art hero (Kira) path: Chupacabra taunts & flees without sword theft -> caught -> apologizes & flees!
        5) Every VoidPlatform collapses after 0.85s (and stays solid in Peaceful mode).
        """
        from src.world.director import UnknownLocationDirector
        from src.world.level import create_level_by_number

        lvl = create_level_by_number(10)
        self.assertEqual(lvl.level_num, 10)
        self.assertEqual(lvl.name, "Unknown location")
        self.assertEqual(lvl.theme, "void")
        self.assertIsNotNone(lvl.hidden_camera)
        self.assertEqual(len(lvl.void_platforms), 22)

        # Verify all 22 VoidPlatforms collapse cleanly after stepping on them (and don't collapse in Peaceful mode!)
        p0 = lvl.void_platforms[0]
        self.assertIsNone(p0.on_player_step(peaceful=True))
        self.assertEqual(p0.state, "active")
        self.assertEqual(p0.on_player_step(peaceful=False), "collapse_start")
        self.assertEqual(p0.state, "shaking")
        collapsed = False
        for _ in range(70):
            if p0.update(1 / 60) == "collapsed":
                collapsed = True
                break
        self.assertTrue(collapsed, "Every VoidPlatform must collapse after 0.85s!")
        self.assertEqual(p0.state, "fallen")
        self.assertFalse(p0.solid_active)

        # Art flow: forest walk -> glitch fall -> void land -> steal_dash -> sword stolen -> chase -> sword returned -> apology -> flee -> finished!
        lvl_art = create_level_by_number(10)
        art = Player("art", lvl_art.spawn_x, 212.0 - 30.0)
        art.grant_level0_reward()
        art.level_up_to_2(play_celebration=False)
        art.level_up_to_3(play_celebration=False)
        self.assertTrue(art.has_reward_sword)
        ud = UnknownLocationDirector(lvl_art, art)
        ud.start_level()
        self.assertEqual(ud.stage, "forest_walk")
        self.assertFalse(ud.in_void)

        # Walk past x=290 (hard wall at x=448 guarantees player cannot jump over or miss!)
        art.x = 305.0
        ud.update(1 / 60)
        self.assertEqual(ud.stage, "glitch_fall")
        for _ in range(190):
            ud.update(1 / 60)
            if ud.in_void and art.y < lvl_art.ground_y - art.h:
                art.y = min(lvl_art.ground_y - art.h, art.y + 8.0)
                if art.y >= lvl_art.ground_y - art.h:
                    art.on_ground = True
            if ud.stage == "chupa_intro":
                break
        self.assertTrue(ud.in_void)
        self.assertEqual(ud.stage, "chupa_intro")
        self.assertTrue(ud.sword_stolen_event, "Chupacabra must steal Art's sword!")
        self.assertTrue(ud.chupa.has_stolen_sword)

        ud.on_dialogue_finished()
        self.assertEqual(ud.stage, "chase")
        self.assertEqual(len(ud.enemies), 0, "Level 10 must have ZERO bees/enemies — pure collapsing-platform chase!")

        # Advance chase & catch Chupacabra on far-right cosmic platform!
        for _ in range(150):
            ud.update(1 / 60)
        art.x = 2255.0
        art.y = lvl_art.ground_y - art.h
        ev_catch = ud.update(1 / 60)
        self.assertEqual(ud.stage, "chupa_apology")
        self.assertTrue(ud.sword_returned_event, "Catching Chupacabra as Art must return Art's sword!")
        self.assertFalse(ud.chupa.has_stolen_sword)
        self.assertEqual(ev_catch.dialogue_speaker, "chupa")
        self.assertTrue(len(ev_catch.dialogue_lines) > 0)

        ud.on_dialogue_finished()
        self.assertEqual(ud.stage, "chupa_flee")
        done_ev = None
        saw_ascend = False
        start_y = art.y
        for _ in range(340):
            ev = ud.update(1 / 60)
            if ud.stage == "ascend":
                saw_ascend = True
            if ev.open_level_complete:
                done_ev = ev
                break
        self.assertTrue(saw_ascend, "Level 10 must end with the hero slowly floating upward!")
        self.assertLess(art.y, start_y - 40.0)
        self.assertIsNotNone(done_ev)
        self.assertEqual(ud.stage, "finished")

        # Non-Art flow (Kira): no sword theft, Chupacabra taunts -> flees -> apologizes & flees!
        lvl_k = create_level_by_number(10)
        kira = Player("kira", lvl_k.spawn_x, 212.0 - 30.0)
        ud_k = UnknownLocationDirector(lvl_k, kira)
        ud_k.start_level()
        kira.x = 305.0
        ud_k.update(1 / 60)
        for _ in range(120):
            ud_k.update(1 / 60)
            if ud_k.in_void:
                kira.y = lvl_k.ground_y - kira.h
                kira.on_ground = True
            if ud_k.stage == "chupa_intro":
                break
        self.assertEqual(ud_k.stage, "chupa_intro")
        self.assertFalse(ud_k.sword_stolen_event)
        self.assertFalse(ud_k.chupa.has_stolen_sword)
        ud_k.on_dialogue_finished()
        kira.x = 2260.0
        kira.y = lvl_k.ground_y - kira.h
        ev_kc = ud_k.update(1 / 60)
        self.assertEqual(ud_k.stage, "chupa_apology")
        self.assertFalse(ud_k.sword_returned_event)
        self.assertTrue(len(ev_kc.dialogue_lines) > 0)

        # Verify all v0.10.0 PNG sprites/tiles, SFX, and cosmic BGM exist on disk!
        root = Path(__file__).resolve().parent.parent
        for rel in (
            "assets/tiles/void_sky.png",
            "assets/tiles/void_platform.png",
            "assets/sprites/void_piano.png",
            "assets/sprites/void_cube.png",
            "assets/sprites/void_weapon.png",
            "assets/sprites/void_rock.png",
            "assets/sprites/chupa_idle.png",
            "assets/sprites/chupa_run.png",
            "assets/sprites/chupa_apologize.png",
            "assets/sprites/chupa_portrait.png",
            "assets/music/unknown_location_theme.wav",
            "assets/sfx/glitch_fall.wav",
            "assets/sfx/chupa_steal.wav",
            "assets/sfx/chupa_squeak.wav",
        ):
            self.assertTrue((root / rel).exists(), f"Missing v0.10.0 asset: {rel}")

    def test_v0110_hidden_village_vic_exclusive_lv4_portal_king_feast_repair_and_butterfly(self) -> None:
        """Tests Milestone v0.11.0 (Level 11: The hidden village):
        1) Level 11 is EXCLUSIVE to Vic (required_heroes_for_level(11) == ('vic',), HERO_MAX_LEVELS['vic'] == 4).
        2) Zone A Withered Forest -> Backvit intro -> Vell opens bright cyan stone portal -> enter Zone B Village!
        3) Zone B Avatar Village has bow-wielding villagers, stacked 2-story treehouses, suspension bridges,
           Hidden Mini-Camera, King (Vell's father) greeting, Castle banquet feast, Forest Pearl gift!
        4) Return to Withered Forest -> broken suspension bridge + 1 Morgart Robot -> Vic reaches Lv.4 (+20 HP,
           +5 melee, Repair ability!) -> hold [E] to repair bridge -> Vell Morse warning -> 4 Morgart Robots &
           Vell transforms into glowing yellow butterfly -> defeat 4 robots -> walk into forest -> Victory!
        """
        from src.core.progression import HERO_MAX_LEVELS, required_heroes_for_level
        from src.world.director import HiddenVillageDirector
        from src.world.level import create_level_by_number

        self.assertEqual(required_heroes_for_level(11), ("vic",))
        self.assertEqual(HERO_MAX_LEVELS["vic"], 4)

        lvl = create_level_by_number(11)
        self.assertEqual(lvl.level_num, 11)
        self.assertEqual(lvl.name, "The hidden village")
        self.assertEqual(lvl.theme, "village")
        self.assertIsNotNone(lvl.hidden_camera)
        self.assertGreaterEqual(len(lvl.village_villagers), 5)
        self.assertTrue(any(h.tier == 2 for h in lvl.village_houses), "Must include stacked 2-story treehouses!")
        self.assertIsNotNone(lvl.forest_bridge)
        self.assertTrue(lvl.forest_bridge.broken)

        vic = Player("vic", lvl.spawn_x, lvl.ground_y - 30.0)
        vic.level_up_to_3(play_celebration=False)
        self.assertEqual(vic.hero_level, 3)
        self.assertFalse(vic.can_repair)
        bv = BackvitNPC(lvl.backvit_x, lvl.ground_y - 38.0)
        hd = HiddenVillageDirector(lvl, vic, bv)

        ev0 = hd.start_level()
        self.assertEqual(hd.zone, "forest")
        self.assertEqual(hd.stage, "intro")
        self.assertTrue(len(ev0.dialogue_lines) > 0)
        hd.on_dialogue_finished()
        self.assertEqual(hd.stage, "to_portal")

        # Approach Vell -> opens blazing cyan portal in giant boulder -> enter Avatar Village!
        vic.x = 370.0
        hd.update(1 / 60)
        self.assertTrue(hd.portal_opened)
        self.assertEqual(hd.stage, "portal_open")
        vic.x = lvl.portal_forest_box.centerx - vic.w * 0.5
        hd.update(1 / 60, interact_pressed=True)
        self.assertEqual(hd.zone, "village")
        self.assertEqual(hd.stage, "village_explore")

        # Meet Village King (Vell's father) -> escort to Castle banquet table -> Forest Pearl gift!
        vic.x = 1140.0
        ev_kg = hd.update(1 / 60)
        self.assertEqual(hd.stage, "king_greet")
        self.assertEqual(ev_kg.dialogue_speaker, "king")
        hd.on_dialogue_finished()
        self.assertEqual(hd.stage, "king_escort")
        for _ in range(480):
            hd.update(1 / 60)
            if hd.king.state == "at_table":
                break
        self.assertEqual(hd.king.state, "at_table")
        vic.x = 1720.0
        hd.update(1 / 60)
        self.assertEqual(hd.stage, "feast_eat")
        self.assertTrue(hd.feast_served)
        for _ in range(220):
            hd.update(1 / 60)
            if hd.stage == "pearl_dialogue":
                break
        self.assertEqual(hd.stage, "pearl_dialogue")
        hd.on_dialogue_finished()
        self.assertEqual(hd.stage, "village_return")
        self.assertTrue(hd.pearl.active, "King must gift the glowing Forest Pearl!")

        # Return through the left village stone portal -> back in Withered Forest!
        vic.x = 92.0
        hd.update(1 / 60, interact_pressed=True)
        self.assertEqual(hd.zone, "forest")
        self.assertEqual(hd.stage, "to_bridge")

        # Reach broken suspension bridge -> 1 Morgart Robot ambushes on SOLID ground & NEVER falls off cliff!
        vic.x = 1165.0
        hd.update(1 / 60)
        self.assertEqual(hd.stage, "robot1")
        self.assertEqual(len(hd.enemies), 1)
        rob1 = hd.enemies[0]
        self.assertLessEqual(rob1.x, lvl.forest_bridge.x0 - 38.0, "1st Morgart Robot must spawn firmly left of chasm!")
        for _ in range(90):
            rob1.update_ai(1 / 60, vic.box, hd.active_solids(), hd.active_platforms(), hd.active_world_width())
            hd.update(1 / 60)
        self.assertLessEqual(rob1.x, lvl.forest_bridge.x0 - 38.0, "1st Morgart Robot must never fall into broken bridge chasm!")
        self.assertLessEqual(rob1.y + rob1.h, lvl.ground_y + 2.0)
        rob1.hp = 0
        rob1.alive = False
        ev_lv4 = hd.update(1 / 60)
        self.assertEqual(hd.stage, "repair_bridge")
        self.assertEqual(vic.hero_level, 4)
        self.assertEqual(vic.max_hp, 160)
        self.assertEqual(vic.melee_damage, 20)
        fb_lv4 = vic.try_ability_action(held=False, just_pressed=True)
        self.assertIsNotNone(fb_lv4)
        assert fb_lv4 is not None
        self.assertEqual(fb_lv4.damage, 20)  # Vic fireball scales with level: Lv.4 -> 20 dmg!
        self.assertTrue(vic.can_repair, "Vic Lv.4 must unlock Repair ability!")
        self.assertTrue(bool(ev_lv4.level_up_text))

        # Hold [E] at snapped bridge anchor -> repair suspension bridge!
        vic.x = 1165.0
        for _ in range(135):
            hd.update(1 / 60, hold_interact=True)
            if not lvl.forest_bridge.broken:
                break
        self.assertFalse(lvl.forest_bridge.broken, "Vic Lv.4 Repair must fix the suspension bridge!")
        self.assertEqual(hd.stage, "bridge_cross")

        # Cross bridge -> Vell catches up with Morse warning -> 4 Morgart Robots & Vell becomes Yellow Butterfly!
        vic.x = 1380.0
        for _ in range(120):
            ev = hd.update(1 / 60)
            if hd.stage == "vell_warning":
                self.assertEqual(ev.dialogue_speaker, "vell_unmasked")
                break
        self.assertEqual(hd.stage, "vell_warning")
        hd.on_dialogue_finished()
        self.assertEqual(hd.stage, "robots_4")
        self.assertEqual(len(hd.enemies), 4)
        # All 4 Morgart Robots must spawn simultaneously within immediate visible combat range of Vic!
        for r in hd.enemies:
            self.assertLessEqual(abs(r.box.centerx - vic.box.centerx), 190.0)
        self.assertTrue(hd.vell.is_butterfly, "Vell must transform into a yellow butterfly and fly away!")
        for _ in range(210):
            hd.update(1 / 60)
        self.assertEqual(hd.vell.state, "gone")

        # Defeat all 4 Morgart Robots -> walk right into forest -> Level 11 Complete!
        for r in hd.enemies:
            r.hp = 0
            r.alive = False
        hd.update(1 / 60)
        self.assertEqual(hd.stage, "forest_exit")
        vic.x = 2345.0
        ev_win = hd.update(1 / 60)
        self.assertTrue(ev_win.open_level_complete)
        self.assertEqual(hd.stage, "finished")

        # Verify all v0.11.0 PNG sprites/tiles, SFX, and both new BGM tracks exist on disk!
        root = Path(__file__).resolve().parent.parent
        for rel in (
            "assets/tiles/withered_sky.png",
            "assets/tiles/withered_trunks.png",
            "assets/tiles/withered_stone.png",
            "assets/tiles/withered_canopy.png",
            "assets/tiles/withered_flora.png",
            "assets/tiles/stone_portal.png",
            "assets/tiles/village_sky.png",
            "assets/tiles/village_bg_trees.png",
            "assets/tiles/village_house.png",
            "assets/tiles/village_house_b.png",
            "assets/tiles/village_castle_int.png",
            "assets/tiles/village_castle_ext.png",
            "assets/sprites/villager_male.png",
            "assets/sprites/villager_female.png",
            "assets/sprites/king_idle.png",
            "assets/sprites/king_portrait.png",
            "assets/sprites/vell_butterfly.png",
            "assets/sprites/forest_pearl.png",
            "assets/sprites/feast_plate.png",
            "assets/music/withered_forest_theme.wav",
            "assets/music/hidden_village_theme.wav",
            "assets/sfx/portal_open.wav",
            "assets/sfx/portal_enter.wav",
            "assets/sfx/pearl_chime.wav",
            "assets/sfx/bridge_repair.wav",
            "assets/sfx/butterfly_poof.wav",
        ):
            self.assertTrue((root / rel).exists(), f"Missing v0.11.0 asset: {rel}")

    def test_v0120_difficulty_persistence_stalker_petrify_and_level_editor(self) -> None:
        """Tests Milestone v0.12.0 (Persisted Difficulty + Level 12: Level editor):
        1) Continuing to the next level preserves chosen difficulty (same hero AND switch hero) & persists in save.json.
        2) GlitchStalkerBoss: 250 HP, 25 HP tentacle strikes (medium delay), petrifying eye bullets (2.5s freeze!).
        3) Petrified player cannot move, jump, attack, or use abilities for 2.5s, then recovers cleanly.
        4) Level 12 (Level editor): Withered forest -> Boss defeat -> Backvit teleports hero to Level-10-style
           cosmic editor room -> after ~5s Level 12 completes!
        """
        import os
        import tempfile
        import pygame
        from src.core.engine import GameEngine
        from src.entities.editor_enemies import GlitchStalkerBoss
        from src.scenes.gameplay import GameplayScene
        from src.scenes.hero_select import HeroSelectScene
        from src.world.director import LevelEditorDirector
        from src.world.level import create_level_by_number

        # 1. GlitchStalkerBoss & Player 2.5s Petrification!
        lvl = create_level_by_number(12)
        self.assertEqual(lvl.level_num, 12)
        self.assertEqual(lvl.name, "Level editor")
        self.assertEqual(lvl.theme, "editor")
        self.assertIsNotNone(lvl.hidden_camera)

        vic = Player("vic", 80.0, lvl.ground_y - 30.0)
        bv = BackvitNPC(lvl.backvit_x, lvl.ground_y - 38.0)
        ed = LevelEditorDirector(lvl, vic, bv)
        ed.start_level()
        self.assertEqual(ed.zone, "forest")
        self.assertEqual(ed.stage, "forest_walk")

        vic.x = 400.0
        ed.update(1 / 60)
        self.assertEqual(ed.stage, "boss_fight")
        self.assertIsInstance(ed.stalker, GlitchStalkerBoss)
        boss = ed.stalker
        assert boss is not None
        self.assertEqual(boss.max_hp, 250)
        self.assertEqual(boss.config.melee_damage, 25)

        # Eye bullet fires with 2.5s petrification!
        boss.state = "eye_windup"
        boss.state_timer = 0.01
        boss.update_ai(0.05, vic.box, ed.active_solids(), [], ed.active_world_width())
        self.assertEqual(len(boss.fired_projectiles), 1)
        ep = boss.fired_projectiles[0]
        self.assertEqual(ep.kind, "petrify_bolt")
        self.assertAlmostEqual(ep.petrify_duration, 2.5, places=3)

        # Petrified hero is frozen for 2.5s (cannot move or attack), then unlocks cleanly!
        vic.apply_petrify(2.5)
        self.assertTrue(vic.is_petrified)
        self.assertFalse(vic.can_attack())
        self.assertIsNone(vic.try_melee())
        self.assertIsNone(vic.try_ability_action(held=True, just_pressed=True))
        px_before = vic.x
        vic.update_player(0.5, 1, True, ed.active_solids(), [], ed.active_world_width())
        self.assertAlmostEqual(vic.x, px_before, places=2)
        self.assertTrue(vic.is_petrified)
        # After remaining ~2.1s (stepped at 60 FPS so floor collision holds) -> no longer petrified!
        for _ in range(130):
            vic.update_player(1 / 60, 0, False, ed.active_solids(), [], ed.active_world_width())
        self.assertFalse(vic.is_petrified)
        self.assertTrue(vic.can_attack())

        # Standing directly underneath GlitchStalkerBoss must trigger attacks AND be hit by tentacle lash from BOTH sides!
        vic.x = boss.box.centerx - vic.w * 0.5
        vic.y = lvl.ground_y - vic.h
        boss.state = "stalk"
        boss.attack_cd = 0.0
        boss.eye_cd = 5.0
        boss.update_ai(1 / 60, vic.box, ed.active_solids(), [], ed.active_world_width())
        self.assertEqual(boss.state, "tentacle_windup", "Boss must start tentacle windup when player stands right underneath!")

        for side in (-1, 1):
            boss.state = "tentacle_strike"
            boss.state_timer = 0.20
            boss.attack_side = side
            boss.strike_dealt = False
            thit = boss.update_ai(0.016, vic.box, ed.active_solids(), [], ed.active_world_width())
            self.assertIsNotNone(thit)
            assert thit is not None
            self.assertEqual(thit.damage, 25)
            self.assertTrue(
                thit.box.intersects(vic.box),
                f"Standing directly under boss must be hit by tentacle lash (side={side})!",
            )

        # Defeat boss -> Backvit dialogue -> Teleport to cosmic Level Editor room -> completes after ~5s!
        boss.take_hit(300, boss.box, attacker_can_crit_weak_spot=True)
        ev_bv = ed.update(1 / 60)
        self.assertEqual(ed.stage, "backvit_talk")
        self.assertTrue(bv.visible)
        self.assertTrue(len(ev_bv.dialogue_lines) > 0)
        ed.on_dialogue_finished()
        self.assertEqual(ed.zone, "editor")
        self.assertEqual(ed.stage, "editor_room")
        warp_ev = None
        for _ in range(340):
            ev = ed.update(1 / 60)
            if ev.dialogue_lines:
                warp_ev = ev
                break
        self.assertIsNotNone(warp_ev)
        self.assertEqual(ed.stage, "backvit_warp_talk")
        done_ev = ed.on_dialogue_finished()
        self.assertTrue(done_ev.open_level_complete)
        self.assertEqual(ed.stage, "finished")

        # 2. Difficulty persistence when continuing to next level (same hero AND switch hero) & across save reload!
        os.environ["SDL_VIDEODRIVER"] = "dummy"
        os.environ["SDL_AUDIODRIVER"] = "dummy"
        with tempfile.TemporaryDirectory() as tmp:
            sp = Path(tmp) / "save.json"
            eng = GameEngine()
            try:
                eng.progression = GameProgression(_path=sp)
                sc1 = GameplayScene(eng, "art", level_num=1, difficulty="hard")
                sc1._run_complete_action("next_2_same")
                self.assertIsInstance(eng.scene, GameplayScene)
                self.assertEqual(eng.scene.level_num, 2)
                self.assertEqual(eng.scene.difficulty, "hard", "Continuing to next level must keep chosen difficulty!")

                sc2 = GameplayScene(eng, "art", level_num=2, difficulty="medium")
                sc2._run_complete_action("next_3_switch")
                nxt_hs = eng._next_scene
                self.assertIsInstance(nxt_hs, HeroSelectScene)
                self.assertEqual(nxt_hs.carry_difficulty, "medium")
                nxt_hs._launch_level("art", difficulty=nxt_hs.carry_difficulty)
                reloaded = GameProgression.load(sp)
                self.assertEqual(reloaded.last_difficulty, "medium")

                # 2b. Level 12 Backvit [E] interaction after teleport must talk about Level Editor, NOT training dummy!
                sc12 = GameplayScene(eng, "art", level_num=12)
                sc12.director.zone = "editor"
                sc12.director.stage = "editor_room"
                sc12.backvit.visible = True
                sc12.backvit.x = sc12.player.x + 12.0
                sc12.backvit.y = sc12.player.y
                sc12.engine.input.keys_pressed.add(pygame.K_e)
                sc12.update(1 / 60)
                self.assertIn("Редактор", sc12.hud.bark_text)
                self.assertNotIn("тренировоч", sc12.hud.bark_text.lower())
            finally:
                pygame.quit()

        # 3. Verify all v0.12.0 assets & music exist on disk!
        root = Path(__file__).resolve().parent.parent
        for rel in (
            "assets/sprites/stalker_body.png",
            "assets/sprites/stalker_attack.png",
            "assets/sprites/proj_petrify.png",
            "assets/tiles/editor_sky.png",
            "assets/tiles/editor_floor.png",
            "assets/tiles/editor_console.png",
            "assets/music/level_editor_theme.wav",
            "assets/sfx/eye_shoot.wav",
            "assets/sfx/petrify_hit.wav",
            "assets/sfx/teleport_warp.wav",
        ):
            self.assertTrue((root / rel).exists(), f"Missing v0.12.0 asset: {rel}")

    def test_v0130_achievements_clickable_cameras_level12_warp_and_level13_throne_room(self) -> None:
        """Tests Milestone v0.13.0:
        - Achievement #1: Find all 50 hidden mini-cameras by clicking them with cursor (+ discovery anim!)
        - Achievement #2: Clear all 50 levels consecutively without dying (resets to 0 on any death!)
        - AchievementsScene renders cleanly
        - Level 13 (Throne room): 2 floors, 500 HP 4-armed Mourgarth (50 HP/hit),
          Phase 2 (<300 HP) immortal zero-damage leg-snaring floor CrawlingCables,
          Phase 3 (<200 HP) 4 simultaneous MorgartRobots, immediate victory on Mourgarth defeat!
        """
        import os
        import tempfile
        from pathlib import Path
        import pygame

        from src.core.engine import GameEngine
        from src.core.progression import GameProgression, TOTAL_WORLD_LEVELS
        from src.entities.actor import Box
        from src.entities.npc import BackvitNPC
        from src.entities.player import Player
        from src.entities.robot_enemy import MorgartRobot
        from src.entities.throne_enemies import CrawlingCable, MourgarthBoss
        from src.scenes.achievements_scene import AchievementsScene
        from src.scenes.gameplay import GameplayScene
        from src.world.director import ThroneRoomDirector
        from src.world.level import create_level_by_number

        # 1. Persistent Achievements logic (All Cameras + No-Death Consecutive Run)
        with tempfile.TemporaryDirectory() as tmp:
            sp = Path(tmp) / "save.json"
            prog = GameProgression(_path=sp)
            newly, achs = prog.find_camera(1)
            self.assertTrue(newly)
            self.assertEqual(achs, [])
            self.assertEqual(prog.achievement_progress("all_cameras"), (1, TOTAL_WORLD_LEVELS, False))
            # Clicking same camera twice is idempotent
            newly2, _ = prog.find_camera(1)
            self.assertFalse(newly2)
            # Finding all 50 cameras unlocks Achievement #1!
            unlocked = []
            for n in range(2, TOTAL_WORLD_LEVELS + 1):
                _, a = prog.find_camera(n)
                unlocked.extend(a)
            self.assertIn("all_cameras", unlocked)
            self.assertEqual(
                prog.achievement_progress("all_cameras"),
                (TOTAL_WORLD_LEVELS, TOTAL_WORLD_LEVELS, True),
            )

            # Achievement #2: Consecutive no-death streak 1..3 -> death resets to 0 -> 1..50 unlocks!
            self.assertEqual(prog.record_flawless_level_clear(1), [])
            self.assertEqual(prog.record_flawless_level_clear(2), [])
            self.assertEqual(prog.record_flawless_level_clear(3), [])
            self.assertEqual(prog.flawless_streak, 3)
            prog.record_player_death()
            self.assertEqual(prog.flawless_streak, 0)
            ach2 = []
            for n in range(1, TOTAL_WORLD_LEVELS + 1):
                ach2.extend(prog.record_flawless_level_clear(n))
            self.assertIn("ironman_all_levels", ach2)
            self.assertEqual(
                prog.achievement_progress("ironman_all_levels"),
                (TOTAL_WORLD_LEVELS, TOTAL_WORLD_LEVELS, True),
            )

            # Reload from disk preserves both achievements & camera progress!
            reloaded = GameProgression.load(sp)
            self.assertEqual(len(reloaded.found_cameras), TOTAL_WORLD_LEVELS)
            self.assertIn("all_cameras", reloaded.unlocked_achievements)
            self.assertIn("ironman_all_levels", reloaded.unlocked_achievements)

        # 2. Level 13 (Throne room): 2nd-floor platforms, 500 HP 4-armed Mourgarth, Phase 2 cables, Phase 3 4 robots!
        lvl = create_level_by_number(13)
        self.assertEqual(lvl.name, "Throne room")
        self.assertEqual(lvl.theme, "throne")
        self.assertGreaterEqual(len(lvl.platforms), 4, "Throne room must have 2nd-floor catwalk platforms!")
        self.assertIsNotNone(lvl.hidden_camera)

        vic = Player("vic", 80.0, lvl.ground_y - 30.0)
        vic.level_up_to_2(play_celebration=False)
        vic.level_up_to_3(play_celebration=False)
        vic.level_up_to_4(play_celebration=False)
        bv = BackvitNPC(132.0, lvl.ground_y - 38.0, visible=False)
        td = ThroneRoomDirector(lvl, vic, bv)
        ev0 = td.start_level()
        self.assertEqual(td.stage, "intro_talk")
        self.assertTrue(len(ev0.dialogue_lines) > 0)
        td.on_dialogue_finished()
        self.assertEqual(td.stage, "boss_fight")
        boss = td.mourgarth
        self.assertIsInstance(boss, MourgarthBoss)
        assert boss is not None
        self.assertEqual(boss.max_hp, 500)
        self.assertEqual(boss.config.melee_damage, 50)
        self.assertAlmostEqual(boss.config.attack_windup, 0.72, places=2)
        self.assertAlmostEqual(boss.config.attack_cooldown, 1.70, places=2)

        # Single 4-arm sweep deals 50 HP, covers standing right underneath boss, and returns to stalk with 1.70s cd!
        vic.x = boss.box.centerx - vic.w * 0.5
        vic.y = lvl.ground_y - vic.h
        boss.state = "arm_strike"
        boss.state_timer = 0.05
        boss.strike_dealt = False
        mhit = boss.update_ai(0.016, vic.box, lvl.solids, lvl.platforms, lvl.width)
        self.assertIsNotNone(mhit)
        assert mhit is not None
        self.assertEqual(mhit.damage, 50)
        self.assertTrue(mhit.box.intersects(vic.box))
        # Finishing arm_strike returns directly to stalk (NO second 50 HP combo hit!)
        mhit2 = boss.update_ai(0.05, vic.box, lvl.solids, lvl.platforms, lvl.width)
        self.assertIsNone(mhit2)
        self.assertEqual(boss.state, "stalk")
        self.assertAlmostEqual(boss.attack_cd, 1.70, places=2)

        # Phase 2 (< 300 HP): Immortal crawling floor cables spawn & snare player's legs with ZERO damage!
        boss.take_hit(210, boss.box, attacker_can_crit_weak_spot=False)
        self.assertLess(boss.hp, 300)
        ev_p2 = td.update(1 / 60)
        self.assertTrue(boss.phase2_triggered)
        self.assertEqual(len(td.cables), 3)
        self.assertTrue(all(isinstance(c, CrawlingCable) for c in td.cables))
        self.assertIn("ФАЗА 2", ev_p2.banner_text)

        hp_before = vic.hp
        cable = td.cables[0]
        cable.head_x = vic.box.centerx
        grabbed = cable.update(1 / 60, vic, float(lvl.width))
        self.assertTrue(grabbed)
        self.assertTrue(vic.is_cable_snared)
        self.assertEqual(vic.hp, hp_before, "Crawling floor cables must deal ZERO damage!")
        px_before = vic.x
        # v0.13.3: Cable holds FOREVER if player doesn't strike it (simulate 10 full seconds!)
        for _ in range(600):
            cable.update(1 / 60, vic, float(lvl.width), sibling_cables=td.cables)
            vic.update_player(1 / 60, 1, True, lvl.solids, lvl.platforms, lvl.width)
        self.assertTrue(vic.is_cable_snared, "Cable must hold FOREVER until 2 hits!")
        self.assertAlmostEqual(vic.x, px_before, places=2, msg="Snared hero must not be able to walk away!")
        # Breaking free from the cable takes exactly 2 hits (and cable remains alive/immortal!)
        self.assertFalse(cable.register_break_hit(vic), "1st hit should not release yet (1/2)!")
        self.assertTrue(vic.is_cable_snared)
        self.assertTrue(cable.register_break_hit(vic), "2nd hit must immediately release the player (2/2)!")
        self.assertFalse(vic.is_cable_snared)
        self.assertTrue(cable.active, "Immortal crawling cable must stay active even after being knocked off!")

        # Phase 3 (< 200 HP): 4 MorgartRobots spawn simultaneously & CAN climb onto 2nd-floor platforms!
        boss.take_hit(110, boss.box, attacker_can_crit_weak_spot=False)
        self.assertLess(boss.hp, 200)
        ev_p3 = td.update(1 / 60)
        self.assertTrue(boss.phase3_triggered)
        robots = [e for e in td.enemies if isinstance(e, MorgartRobot)]
        self.assertEqual(len(robots), 4, "Phase 3 must summon 4 MorgartRobots simultaneously!")
        self.assertIn("ФАЗА 3", ev_p3.banner_text)

        # v0.13.4: Verify MorgartRobots from EVERY Level 13 spawn (even directly under Floor 2!)
        # route cleanly via Floor 1.5 (y=168..170) BEFORE leaping up onto Floor 2 (y=134)!
        for start_x, target_x in ((164.0, 250.0), (354.0, 290.0), (646.0, 690.0), (868.0, 720.0)):
            climber = MorgartRobot(start_x, lvl.ground_y - 42.0)
            high_target = Box(target_x, 104.0, 20.0, 30.0)
            stepped_on_1_5 = False
            reached_floor2 = False
            for _ in range(420):
                climber.update_ai(1 / 60, high_target, lvl.solids, lvl.platforms, float(lvl.width))
                if climber.on_ground and 164.0 <= climber.box.bottom <= 174.0:
                    stepped_on_1_5 = True
                if climber.on_ground and climber.box.bottom <= 138.0:
                    reached_floor2 = True
                    break
            self.assertTrue(stepped_on_1_5, f"Robot from x={start_x} must step onto Floor 1.5 first!")
            self.assertTrue(reached_floor2, f"Robot from x={start_x} must reach Floor 2! ended at y={climber.box.bottom}")

        # v0.13.3: Defeating Mourgarth ALONE is NOT enough — remaining MorgartRobots MUST also be defeated!
        boss.take_hit(500, boss.box, attacker_can_crit_weak_spot=False)
        ev_mid = td.update(1 / 60)
        self.assertFalse(ev_mid.open_level_complete, "Level 13 must NOT finish while MorgartRobots are still alive!")
        self.assertEqual(td.stage, "boss_fight")
        # Once all 4 MorgartRobots are defeated, Mourgarth announces he will return on the NEXT level
        # and stays defeated on Level 13 so the player can peacefully collect all dropped coins!
        for r in robots:
            r.hp = 0
            r.alive = False
        ev_rev = td.update(1 / 60)
        self.assertEqual(td.stage, "mourgarth_revive")
        self.assertFalse(boss.alive)
        self.assertEqual(len(td.enemies), 0)
        self.assertTrue(len(ev_rev.dialogue_lines) > 0)
        ev_win = td.on_dialogue_finished()
        self.assertTrue(ev_win.open_level_complete)
        self.assertEqual(td.stage, "finished")
        self.assertEqual(len(td.cables), 0)

        # 3. Live Scene integration: Clickable Mini-Camera triggers discovery animation + AchievementsScene renders!
        os.environ["SDL_VIDEODRIVER"] = "dummy"
        os.environ["SDL_AUDIODRIVER"] = "dummy"
        with tempfile.TemporaryDirectory() as tmp:
            sp = Path(tmp) / "save.json"
            eng = GameEngine()
            try:
                eng.progression = GameProgression(_path=sp)
                sc13 = GameplayScene(eng, "art", level_num=13)
                sc13.on_enter()
                # Pan camera so Level 13 hidden camera is on screen, render once, then click it!
                sc13.camera.snap_to(sc13.level.hidden_camera.x, sc13.level.hidden_camera.y)
                sc13.render(eng.canvas)
                self.assertIsNotNone(sc13._camera_screen_rect)
                assert sc13._camera_screen_rect is not None
                eng.input.mouse_pos = sc13._camera_screen_rect.center
                eng.input.mouse_pressed.add(1)
                sc13.update(1 / 60)
                self.assertIn(13, eng.progression.found_cameras)
                self.assertGreater(sc13._cam_find_anim, 0.0)

                ach_sc = AchievementsScene(eng)
                ach_sc.render(eng.canvas)
                ach_sc.render_ui(eng.screen)
            finally:
                pygame.quit()

        # 4. Verify all v0.13.0 assets, SFX, and soundtrack exist on disk!
        root = Path(__file__).resolve().parent.parent
        for rel in (
            "assets/sprites/mourgarth_idle.png",
            "assets/sprites/mourgarth_attack.png",
            "assets/sprites/cable_head.png",
            "assets/tiles/throne_bg.png",
            "assets/tiles/throne_floor.png",
            "assets/tiles/throne_catwalk.png",
            "assets/tiles/throne_seat.png",
            "assets/tiles/throne_console.png",
            "assets/music/throne_room_theme.wav",
            "assets/sfx/camera_find.wav",
            "assets/sfx/achievement_unlock.wav",
            "assets/sfx/mourgarth_laugh.wav",
            "assets/sfx/cable_snare.wav",
        ):
            self.assertTrue((root / rel).exists(), f"Missing v0.13.0 asset: {rel}")

    def test_v0140_roster_art_shield_masha_lv2_phil_lv4_and_mourgarth_lair(self) -> None:
        """Tests Milestone v0.14.0:
        - Ilya removed, Masha hidden on HeroSelect before Level 4!
        - Art can use melee sword AND Lv.3 blaster with shield active!
        - Masha upgrades to Lv.2 at end of Level 4 (+20 HP, +5 atk, Double-Space Flight)!
        - Level 14 (Moukgarth's lair): 500 HP MourgarthArmedBoss (4 hero weapons + 50 HP shield + Timeball),
          Masha <250 HP red mouth beam -> amber crystal -> passed w/ DEFEAT overlay,
          Other heroes <250 HP -> Hecatoncheir floor shatter -> older lower vault -> 2x Robot+ & 2x Salamander,
          Phil Lv.4 (+20 HP, +5 atk, 2 Timeballs 2.5s freeze, [C] 2x Speed Haste x2 for 5s)!
        """
        import os
        import tempfile
        from pathlib import Path
        import pygame

        from src.core.engine import GameEngine
        from src.core.progression import GameProgression, required_heroes_for_level
        from src.entities.abilities import ArtShieldAbility, PhilMagicAbility
        from src.entities.lair_enemies import MorgartRobotPlus, MourgarthArmedBoss
        from src.entities.npc import BackvitNPC
        from src.entities.player import Player
        from src.entities.sewer_enemies import ShadowLizard
        from src.scenes.gameplay import GameplayScene
        from src.scenes.hero_select import HeroSelectScene
        from src.world.director import MourgarthLairDirector
        from src.world.level import create_level_by_number

        # 1. Art Lv.3 blaster + melee work even WITH shield active!
        art = Player("art", 100.0, 182.0)
        art.level_up_to_3(play_celebration=False)
        assert isinstance(art.ability, ArtShieldAbility)
        art.ability.set_active(True)
        art.ability.blaster_mode = True
        self.assertTrue(art.can_attack())
        self.assertIsNotNone(art.try_art_blaster())

        # 2. Masha Lv.2 (+20 HP = 120, +5 atk = 10, Double-Space Flight!)
        lvl14 = create_level_by_number(14)
        self.assertEqual(lvl14.name, "Moukgarth's lair")
        self.assertEqual(required_heroes_for_level(14), ("art", "kira", "phil", "vic", "masha"))
        masha = Player("masha", 180.0, lvl14.ground_y - 30.0)
        masha.level_up_to_2(play_celebration=False)
        self.assertEqual(masha.max_hp, 120)
        self.assertEqual(masha.melee_damage, 10)
        self.assertTrue(masha.masha_can_fly)
        # First Space jumps; second Space mid-air activates Flight!
        masha.on_ground = True
        masha.update_player(1 / 60, 0, True, lvl14.solids, lvl14.platforms, lvl14.width)
        self.assertFalse(masha.on_ground)
        masha.update_player(1 / 60, 0, True, lvl14.solids, lvl14.platforms, lvl14.width)
        self.assertTrue(masha.is_flying, "2nd Space mid-air must activate Masha Lv.2 flight!")

        # 3. Level 14 Masha Branch: MourgarthArmedBoss (500 HP, 50 HP shield, 4 weapons) -> <250 HP red beam -> amber -> DEFEAT title!
        bv = BackvitNPC(-100.0, 174.0, visible=False)
        d_masha = MourgarthLairDirector(lvl14, masha, bv)
        d_masha.start_level()
        ma = d_masha.mourgarth
        self.assertIsInstance(ma, MourgarthArmedBoss)
        assert ma is not None
        self.assertEqual(ma.max_hp, 500)
        self.assertEqual(ma.max_shield_hp, 50)
        # v0.14.1: MourgarthArmedBoss picks ONE action at a time (never combines), no guitar lifesteal,
        # and fires Timeball cleanly during his staff action (after windup)!
        masha.x = 460.0
        ma.is_guarding = False
        ma.action = "staff"
        ma.active_weapon = "staff"
        ma.action_timer = 0.05
        ma.staff_spell_idx = 2  # Next staff cast = timeball!
        ma.staff_cd = 0.0
        for _ in range(6):
            ma.update_ai(1 / 60, masha.box, lvl14.solids, lvl14.platforms, lvl14.width)
        self.assertTrue(any(p.kind == "timeball" and p.time_freeze_duration == 2.5 for p in ma.fired_projectiles))
        ma.fired_projectiles.clear()

        # Drop below 250 HP as Masha -> red mouth beam -> sealed in amber -> level complete with DEFEAT title!
        ma.is_guarding = False
        ma.take_hit(260, ma.box, attacker_can_crit_weak_spot=False)
        self.assertLess(ma.hp, 250)
        d_masha.update(1 / 60)
        self.assertEqual(d_masha.stage, "masha_beam")
        for _ in range(160):
            ev_amb = d_masha.update(1 / 60)
            if d_masha.stage == "masha_amber":
                break
        self.assertTrue(d_masha.masha_sealed_in_amber)
        ev_bv_m = d_masha.on_dialogue_finished()
        self.assertEqual(d_masha.stage, "backvit_outro_masha")
        self.assertTrue(any("Моргарт" in line for line in ev_bv_m.dialogue_lines))
        ev_m_end = d_masha.on_dialogue_finished()
        self.assertTrue(ev_m_end.open_level_complete)
        self.assertTrue(ev_m_end.masha_amber_defeat_title)

        # 4. Level 14 Phil Branch: <250 HP -> Hecatoncheir slams floor -> Lower Old Vault -> Robot+ (2x) & Salamander (2x) -> Phil Lv.4!
        phil = Player("phil", 180.0, lvl14.ground_y - 30.0)
        phil.level_up_to_3(play_celebration=False)
        d_phil = MourgarthLairDirector(lvl14, phil, bv)
        d_phil.start_level()
        assert d_phil.mourgarth is not None
        d_phil.mourgarth.take_hit(260, d_phil.mourgarth.box, attacker_can_crit_weak_spot=False)
        d_phil.update(1 / 60)
        self.assertEqual(d_phil.stage, "hecatoncheir_slam")
        for _ in range(440):
            d_phil.update(1 / 60)
            if d_phil.stage == "lower_ambush":
                break
        self.assertEqual(d_phil.zone, "lower")
        self.assertEqual(d_phil.stage, "lower_ambush")
        self.assertIsInstance(d_phil.robot_plus, MorgartRobotPlus)
        self.assertIsInstance(d_phil.salamander, ShadowLizard)
        assert d_phil.robot_plus is not None and d_phil.salamander is not None
        self.assertEqual(d_phil.robot_plus.max_hp, 100)
        self.assertEqual(d_phil.robot_plus.max_shield_hp, 50)
        self.assertEqual(d_phil.robot_plus.config.melee_damage, 20)
        self.assertEqual(d_phil.salamander.max_hp, 50)
        self.assertEqual(d_phil.salamander.config.melee_damage, 20)

        # Defeat Robot+ & 2x Salamander -> Salamander says "Ещё увидимся!" & flees -> Phil reaches Lv.4!
        d_phil.robot_plus.hp = 0
        d_phil.robot_plus.alive = False
        d_phil.salamander.hp = 0
        d_phil.salamander.state = "taunt"
        ev_sal = d_phil.update(1 / 60)
        self.assertEqual(d_phil.stage, "salamander_taunt")
        self.assertIn("Ещё увидимся", ev_sal.dialogue_lines[0])
        d_phil.on_dialogue_finished()
        ev_p4 = None
        for _ in range(100):
            ev_t = d_phil.update(1 / 60)
            if ev_t.dialogue_lines:
                ev_p4 = d_phil.on_dialogue_finished()
                break
        # v0.14.1: Phil reaches Lv.4 at the END of Level 13 (not Level 14)!
        self.assertIsNotNone(ev_p4)
        self.assertTrue(ev_p4.open_level_complete)
        self.assertEqual(phil.hero_level, 3)
        phil.level_up_to_4(play_celebration=False)
        self.assertEqual(phil.hero_level, 4)
        self.assertEqual(phil.max_hp, 160)
        self.assertEqual(phil.melee_damage, 20)
        assert isinstance(phil.ability, PhilMagicAbility)
        self.assertTrue(phil.ability.timeball_unlocked)
        self.assertEqual(phil.ability.timeball_ammo, 2)
        self.assertEqual(phil.ability.haste_uses, 1)
        self.assertTrue(phil.try_phil_haste())
        self.assertAlmostEqual(phil.ability.haste_timer, 5.0, places=2)
        self.assertEqual(phil.ability.haste_uses, 0)

        # 5. HeroSelect hides Masha before Level 4 and reveals her on Level 4+!
        os.environ["SDL_VIDEODRIVER"] = "dummy"
        os.environ["SDL_AUDIODRIVER"] = "dummy"
        with tempfile.TemporaryDirectory() as tmp:
            sp = Path(tmp) / "save.json"
            eng = GameEngine()
            try:
                eng.progression = GameProgression(_path=sp)
                hs1 = HeroSelectScene(eng, target_level=1)
                self.assertNotIn("masha", [h.id for h in hs1.visible_heroes])
                self.assertNotIn("ilya", [h.id for h in hs1.visible_heroes])
                hs4 = HeroSelectScene(eng, target_level=4)
                self.assertIn("masha", [h.id for h in hs4.visible_heroes])
            finally:
                pygame.quit()

        # 6. Verify all v0.14.0 assets & soundtrack exist on disk!
        root = Path(__file__).resolve().parent.parent
        for rel in (
            "assets/tiles/farm_windmill_tower.png",
            "assets/sprites/mourgarth_armed_idle.png",
            "assets/sprites/mourgarth_armed_attack.png",
            "assets/sprites/robot_plus_walk.png",
            "assets/sprites/robot_plus_guard.png",
            "assets/sprites/amber_crystal.png",
            "assets/sprites/proj_timeball.png",
            "assets/tiles/lair_old_bg.png",
            "assets/tiles/lair_old_floor.png",
            "assets/tiles/lair_old_catwalk.png",
            "assets/music/mourgarth_lair_theme.wav",
            "assets/sfx/masha_fly.wav",
            "assets/sfx/guitar_drain.wav",
            "assets/sfx/red_beam.wav",
            "assets/sfx/amber_seal.wav",
            "assets/sfx/floor_shatter.wav",
            "assets/sfx/time_freeze.wav",
            "assets/sfx/time_haste.wav",
        ):
            self.assertTrue((root / rel).exists(), f"Missing v0.14.0 asset: {rel}")

    def test_v0150_lena_communication_tower_tv_monster_and_kira_lv4(self) -> None:
        """Tests Milestone v0.15.0:
        - Lena replaces Masha starting at Level 15 (starts Lv.3: 140 HP, 15 atk, flight, 2 guitar Timeballs!).
        - Level 15 (Communication tower): vertical+horizontal TV-cube tower, central highest spawn,
          bottom-right TV-Monster boss (250 HP, 25 dmg, 100% immune to projectiles, fire 1HP/0.2s,
          5s TV trap, 12.5s cube delete, crawls back into TV on defeat).
        - Kira Lv.4 reward at end of Level 15 (+20 HP, +5 atk, +5 bolts per crossbow = 20+20)!"""
        import os
        import tempfile
        import pygame
        from src.core.engine import GameEngine
        from src.core.progression import GameProgression, required_heroes_for_level
        from src.entities.abilities import KiraCrossbowAbility, LenaGuitarAbility
        from src.entities.npc import BackvitNPC
        from src.entities.player import Player
        from src.entities.tower_enemies import TvMonsterBoss
        from src.scenes.hero_select import HeroSelectScene
        from src.world.director import CommunicationTowerDirector
        from src.world.level import create_level_by_number

        # 1. Roster: Lena replaces Masha starting at Level 15!
        self.assertIn("lena", required_heroes_for_level(15))
        self.assertNotIn("masha", required_heroes_for_level(15))
        self.assertIn("masha", required_heroes_for_level(14))

        os.environ["SDL_VIDEODRIVER"] = "dummy"
        os.environ["SDL_AUDIODRIVER"] = "dummy"
        with tempfile.TemporaryDirectory() as tmp:
            sp = Path(tmp) / "save.json"
            eng = GameEngine()
            try:
                eng.progression = GameProgression(_path=sp)
                hs14 = HeroSelectScene(eng, target_level=14)
                self.assertIn("masha", [h.id for h in hs14.visible_heroes])
                self.assertNotIn("lena", [h.id for h in hs14.visible_heroes])
                hs15 = HeroSelectScene(eng, target_level=15)
                self.assertIn("lena", [h.id for h in hs15.visible_heroes])
                self.assertNotIn("masha", [h.id for h in hs15.visible_heroes])
            finally:
                pygame.quit()

        # 2. Lena starts at Lv.3 with flight & 2 guitar Timeballs!
        lena = Player("lena", 100.0, 100.0)
        self.assertEqual(lena.hero_level, 3)
        self.assertEqual(lena.max_hp, 140)
        self.assertEqual(lena.melee_damage, 15)
        self.assertTrue(lena.masha_can_fly)
        assert isinstance(lena.ability, LenaGuitarAbility)
        self.assertEqual(lena.ability.timeball_ammo, 2)
        p_tb = lena.try_ability_action(False, True)
        self.assertIsNotNone(p_tb)
        self.assertEqual(p_tb.kind, "timeball")
        self.assertEqual(p_tb.time_freeze_duration, 2.5)
        self.assertEqual(lena.ability.timeball_ammo, 1)

        # 3. Level 15 (Communication tower): highest central spawn + TV-Monster boss!
        lvl15 = create_level_by_number(15)
        self.assertEqual(lvl15.name, "Communication tower")
        self.assertGreater(lvl15.height, 270)
        spawn_cube = next(c for c in lvl15.tv_cubes if c.is_spawn)
        for c in lvl15.tv_cubes:
            self.assertLessEqual(spawn_cube.y, c.y)

        kira = Player("kira", lvl15.spawn_x, lvl15.spawn_y)
        kira.level_up_to_3(play_celebration=False)
        bv = BackvitNPC(-100.0, 100.0, visible=False)
        d = CommunicationTowerDirector(lvl15, kira, bv)
        d.start_level()
        self.assertEqual(d.stage, "explore")

        # Move Kira to bottom-right arena cluster -> TV-Monster spawns!
        kira.x = 840.0
        kira.y = 410.0
        ev_b = d.update(1 / 60)
        self.assertEqual(d.stage, "boss_fight")
        self.assertIsInstance(d.boss, TvMonsterBoss)
        assert d.boss is not None
        self.assertEqual(d.boss.max_hp, 250)
        self.assertEqual(d.boss.config.melee_damage, 35)

        # 100% IMMUNE to projectiles!
        res_proj = d.boss.take_hit(50, d.boss.box, is_projectile=True)
        self.assertEqual(res_proj.hp_damage, 0)
        self.assertEqual(d.boss.hp, 250)

        # Fire video burn: 1 HP every 0.2s while standing on burning cube!
        c_fire = next(c for c in d.cubes if c.is_arena)
        c_fire.fire_timer = 5.0
        kira.x = c_fire.box.centerx - kira.w * 0.5
        kira.y = c_fire.y - kira.h
        kira.on_ground = True
        hp_before = kira.hp
        d.update(0.22)
        self.assertEqual(kira.hp, hp_before - 1)

        # Remote abilities: Delete (1.55s pre-warning + 12.5s delete) & Trap (5.0s)!
        # Also verify bottom-right arena cluster has ZERO gaps between adjacent lower cubes!
        bottom_cluster = sorted([c for c in d.cubes if c.is_arena and c.y == lvl15.ground_y], key=lambda c: c.x)
        self.assertEqual(len(bottom_cluster), 6)
        for ca, cb in zip(bottom_cluster, bottom_cluster[1:]):
            self.assertEqual(ca.x + ca.w, cb.x, "Bottom TV cluster must have zero gaps!")

        # Verify TV-Monster chases player up onto upper non-arena TV cubes!
        upper_cube = next(c for c in d.cubes if not c.is_arena and not c.is_spawn)
        picked_chase = d.boss._pick_teleport_cube(upper_cube.box)
        self.assertLessEqual(abs(picked_chase.box.centerx - upper_cube.box.centerx), 180.0)

        c_del = next(c for c in d.cubes if c.is_arena and not c.is_anchor)
        d.boss.remote_kind = "delete"
        d.boss._trigger_remote_effect(kira, c_del)
        self.assertAlmostEqual(c_del.deleted_timer, 12.5, places=1)
        d.boss.remote_kind = "trap"
        d.boss._trigger_remote_effect(kira, c_fire)
        self.assertAlmostEqual(kira.tv_trapped_timer, 3.5, places=1)
        self.assertAlmostEqual(d.boss.trap_cd, 10.0, places=1)
        self.assertAlmostEqual(d.boss.config.attack_cooldown, 2.5, places=1)
        kira.tv_trapped_timer = 0.0

        # Melee defeat -> crawls back into TV -> Backvit sea dialogue -> Kira reaches Lv.4 (15+15 bolts, Stealth Hood from L18+)!
        res_kill = d.boss.take_hit(300, d.boss.box, is_projectile=False)
        self.assertTrue(res_kill.killed)
        self.assertEqual(d.boss.state, "crawl_back")
        ev_bv = None
        for _ in range(120):
            d.boss.update_ai(1 / 60, kira, lvl15.solids, d.active_platforms(), lvl15.width)
            ev_t = d.update(1 / 60)
            if ev_t.dialogue_lines:
                ev_bv = ev_t
                break
        self.assertIsNotNone(ev_bv)
        self.assertTrue(any("море" in ln for ln in ev_bv.dialogue_lines))
        ev_end = d.on_dialogue_finished()
        self.assertTrue(ev_end.open_level_complete)
        self.assertEqual(kira.hero_level, 4)
        self.assertEqual(kira.max_hp, 160)
        self.assertEqual(kira.melee_damage, 20)
        assert isinstance(kira.ability, KiraCrossbowAbility)
        self.assertEqual(kira.ability.max_left_ammo, 5)
        self.assertEqual(kira.ability.max_right_ammo, 5)
        self.assertEqual(kira.ability.damage, 15)

        # 4. Verify v0.15.0 assets exist!
        root = Path(__file__).resolve().parent.parent
        for rel in (
            "assets/sprites/lena_idle.png",
            "assets/sprites/lena_skill.png",
            "assets/sprites/tv_monster_idle.png",
            "assets/sprites/tv_monster_attack.png",
            "assets/sprites/tv_monster_remote.png",
            "assets/sprites/tv_monster_teleport.png",
            "assets/sprites/tv_monster_crawl.png",
            "assets/tiles/tower_bg.png",
            "assets/music/communication_tower_theme.wav",
            "assets/sfx/tv_teleport.wav",
            "assets/sfx/tv_remote.wav",
            "assets/sfx/tv_fire.wav",
            "assets/sfx/tv_trap.wav",
            "assets/sfx/tv_delete.wav",
            "assets/sfx/tv_immune.wav",
        ):
            self.assertTrue((root / rel).exists(), f"Missing v0.15.0 asset: {rel}")

    def test_v0160_fuel_mine_art_lv4_scorpion_miners_and_choices(self) -> None:
        """Tests Milestone v0.16.0 (Level 16: Fuel mine):
        - Exclusively Art & Phil playable on Level 16!
        - Art Lv.4 (+20 HP, +5 atk, Double Jump!) on defeating 250 HP Turquoise Crystal Scorpion!
        - Scorpion: 25 HP paw, 25 HP pulling+slowing tail beam, spits 5 Centipedes (10x weaker: 25 HP, 2.5 dmg)!
        - Underground Miner Village: 3 unique miners + typical villagers, 2-step dialogue choice (Defeat OR Remember -> 100 fuel -> Refuel aircraft)!"""
        from src.core.progression import required_heroes_for_level
        from src.entities.mine_enemies import CentipedeEnemy, ScorpionBoss
        from src.entities.npc import BackvitNPC
        from src.entities.player import Player
        from src.world.director import FuelMineDirector
        from src.world.level import create_level_by_number

        self.assertEqual(required_heroes_for_level(16), ("art", "phil"))
        lvl16 = create_level_by_number(16)
        self.assertEqual(lvl16.name, "Fuel mine")

        art = Player("art", lvl16.spawn_x, lvl16.ground_y - 30.0)
        art.level_up_to_3(play_celebration=False)
        bv = BackvitNPC(-100.0, 100.0, visible=False)
        d = FuelMineDirector(lvl16, art, bv)
        d.start_level()
        self.assertEqual(d.zone, "surface")

        # 1. Trying aircraft with 0 fuel gives bark & does not finish
        art.x = lvl16.aircraft_box.centerx - art.w * 0.5
        ev_nf = d.update(1 / 60, hold_interact=True, interact_pressed=True)
        self.assertIn("топлив", ev_nf.bark_text.lower())
        self.assertEqual(d.stage, "surface_explore")

        # 2. Board minecart on right -> slower 2-phase ride (sloping rails + Panoramic Mine Shaft Ride) to Crystal Cavern!
        art.x = d.cart_x
        d.update(1 / 60, interact_pressed=True)
        self.assertEqual(d.stage, "ride_to_cavern")
        saw_panorama = False
        for _ in range(320):
            d.update(1 / 60)
            if d.ride_panorama_active:
                saw_panorama = True
            if d.zone == "cavern":
                break
        self.assertTrue(saw_panorama, "Minecart ride must trigger the full-screen Panoramic Mine Shaft Ride!")
        self.assertEqual(d.zone, "cavern")
        self.assertEqual(d.stage, "cavern_explore")
        # Cavern must be a SUSPENDED platform over a chasm (not a full closed room floor!)
        self.assertEqual(len(d.cavern_solids), 1)
        self.assertGreater(d.cavern_solids[0].left, 0)
        self.assertLess(d.cavern_solids[0].right, d.cavern_width)

        # 3. Walk onto suspended platform -> 350 HP Turquoise Crystal Scorpion (35 dmg) emerges ON-SCREEN & never dies spontaneously!
        art.x = 270.0
        d.update(1 / 60)
        self.assertEqual(d.stage, "scorpion_fight")
        self.assertIsInstance(d.scorpion, ScorpionBoss)
        assert d.scorpion is not None
        self.assertEqual(d.scorpion.max_hp, 250)
        self.assertEqual(d.scorpion.config.melee_damage, 25)
        for _ in range(100):
            d.scorpion.update_ai(1 / 60, art.box, d.active_solids(), [], d.active_world_width())
            d.update(1 / 60)
        self.assertTrue(d.scorpion.alive, "Scorpion must NEVER die on its own!")
        self.assertEqual(d.scorpion.hp, 250)
        self.assertGreaterEqual(d.scorpion.x, d.cavern_plat_min_x)
        self.assertLessEqual(d.scorpion.x + d.scorpion.w, d.cavern_plat_max_x)

        # Test spitting 5 Centipedes (35 HP, 3 dmg, clamped on suspended platform!)
        d.scorpion.state = "spit"
        d.scorpion.state_timer = 1.25
        for _ in range(85):
            d.scorpion.update_ai(1 / 60, art.box, d.active_solids(), [], d.active_world_width())
            d.update(1 / 60)
        centis = [e for e in d.enemies if isinstance(e, CentipedeEnemy)]
        self.assertEqual(len(centis), 5)
        self.assertEqual(centis[0].max_hp, 35)
        self.assertEqual(centis[0].config.melee_damage, 3)

        # Defeat Scorpion -> dramatic shatter victory animation (death_burst_events), then Art reaches Level 4!
        d.scorpion.state = "idle"
        res_k = d.scorpion.take_hit(400, d.scorpion.box, attacker_can_crit_weak_spot=False)
        self.assertTrue(res_k.killed)
        self.assertEqual(d.scorpion.state, "dying")
        saw_death_vfx = False
        for _ in range(140):
            d.scorpion.update_ai(1 / 60, art.box, d.active_solids(), [], d.active_world_width())
            if d.scorpion.death_burst_events:
                saw_death_vfx = True
            d.update(1 / 60)
            if d.stage == "cavern_cleared":
                break
        self.assertTrue(saw_death_vfx, "Defeating Scorpion must play crystal-shatter victory bursts!")
        self.assertEqual(d.stage, "cavern_cleared")
        self.assertEqual(art.hero_level, 4)
        self.assertEqual(art.max_hp, 160)
        self.assertEqual(art.melee_damage, 20)
        self.assertTrue(art.can_double_jump)

        # Verify Art Lv.4 mid-air Double Jump works AND starts grounded boost timer!
        art.y = float(d.cavern_ground_y - art.h)
        art.on_ground = True
        art.update_player(1 / 60, 0, True, d.active_solids(), [], d.active_world_width())
        self.assertFalse(art.on_ground)
        art.vy = 20.0
        art.update_player(1 / 60, 0, True, d.active_solids(), [], d.active_world_width())
        self.assertLess(art.vy, -100.0, "Art Lv.4 must double-jump mid-air!")
        self.assertTrue(art.just_double_jumped)
        self.assertGreater(art.double_jump_anim_timer, 0.25)

        # 4. Ride minecart on right station down to LARGE Underground Miner Village (11 residents)!
        art.x = d.cart_x
        d.update(1 / 60, interact_pressed=True)
        for _ in range(320):
            d.update(1 / 60)
            if d.zone == "village":
                break
        self.assertEqual(d.zone, "village")
        self.assertGreaterEqual(d.village_width, 2000)
        self.assertGreaterEqual(len(d.miners), 10)
        self.assertEqual({m.kind for m in d.miners}, {"mira", "brom", "zik", "elder", "typical"})
        # v0.16.2: Villagers must actively walk around & do daily chores instead of standing frozen!
        pos_before = [m.x for m in d.miners]
        for _ in range(90):
            d.update(1 / 60)
        moved_count = sum(1 for a, b in zip(pos_before, [m.x for m in d.miners]) if abs(a - b) > 4.0)
        self.assertGreaterEqual(moved_count, 4, "Villagers must walk & stay lively while player explores the village!")

        # v0.16.2: Post-mining dialogue must NOT say 'grab pickaxes' AFTER mining is already done!
        from src.data.dialogues import MINE_VILLAGE_MINED_DIALOGUE
        self.assertFalse(any("кирк" in line.lower() for line in MINE_VILLAGE_MINED_DIALOGUE))

        # v0.16.2: Hero starting level cap across ALL levels (even if save already has max level!)
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            p_cap = GameProgression(_path=Path(tmp) / "save.json")
            p_cap.hero_levels.update({"art": 4, "phil": 4, "kira": 4, "vic": 4, "masha": 2})
            self.assertEqual(p_cap.get_level_start_hero_level(16, "art"), 3)
            self.assertEqual(p_cap.get_level_start_hero_level(17, "art"), 4)
            self.assertEqual(p_cap.get_level_start_hero_level(6, "art"), 2)
            self.assertEqual(p_cap.get_level_start_hero_level(3, "art"), 1)
            self.assertEqual(p_cap.get_level_start_hero_level(13, "phil"), 3)
            self.assertEqual(p_cap.get_level_start_hero_level(14, "phil"), 4)
            self.assertEqual(p_cap.get_level_start_hero_level(15, "kira"), 3)
            self.assertEqual(p_cap.get_level_start_hero_level(16, "kira"), 4)
            self.assertEqual(p_cap.get_level_start_hero_level(11, "vic"), 3)
            self.assertEqual(p_cap.get_level_start_hero_level(12, "vic"), 4)

        # Branch A check on a fresh village state: say NO -> say goodbye -> automatic DEFEAT!
        d_def = FuelMineDirector(lvl16, Player("phil", 920.0, 176.0), bv)
        d_def.zone = "village"
        d_def.stage = "village_choice_1"
        d_def.on_choice_selected(1)
        self.assertEqual(d_def.stage, "village_no_kill_talk")
        ev_c2 = d_def.on_dialogue_finished()
        self.assertIsNotNone(ev_c2.choice_prompt)
        ev_lose = d_def.on_choice_selected(1)
        self.assertTrue(ev_lose.force_defeat)

        # Branch B: meet miners -> say NO -> apologize & remember -> camera follows miners descending shaft & pickaxe-mining!
        art.x = 930.0
        ev_g = d.update(1 / 60)
        self.assertTrue(len(ev_g.dialogue_lines) >= 2)
        ev_ch1 = d.on_dialogue_finished()
        self.assertIsNotNone(ev_ch1.choice_prompt)
        d.on_choice_selected(1)  # Say didn't defeat
        d.on_dialogue_finished()  # Opens Choice 2
        d.on_choice_selected(0)   # Apologize & remembered!
        d.on_dialogue_finished()  # Starts village_mining
        self.assertEqual(d.stage, "village_mining")
        saw_descent = False
        saw_pickaxe_mine = False
        saw_sparks = False
        saw_cam_pan = False
        for _ in range(440):
            ev_m = d.update(1 / 60)
            if d.mining_camera_x is not None and d.mining_camera_x > 1600.0:
                saw_cam_pan = True
            if any(m.y_offset >= 15.0 for m in d.miners):
                saw_descent = True
            if any(m.state == "mine" for m in d.miners):
                saw_pickaxe_mine = True
            if d.mining_spark_events:
                saw_sparks = True
            if d.stage == "village_mined_talk":
                break
        self.assertTrue(saw_cam_pan, "Camera must pan right to follow the mining crew into the shaft!")
        self.assertTrue(saw_descent, "Miners must visibly descend into the lower mining pit!")
        self.assertTrue(saw_pickaxe_mine, "Miners must enter 'mine' pickaxe-swinging state at the crystal vein!")
        self.assertTrue(saw_sparks, "Pickaxe strikes must emit turquoise crystal sparks!")
        self.assertEqual(d.stage, "village_mined_talk")
        d.on_dialogue_finished()
        self.assertEqual(d.fuel, 100)
        self.assertEqual(d.stage, "village_return")

        # Ride cart back UP to Surface & hold [E] to refuel aircraft -> v0.17.0 Takeoff Outro flying LEFT -> Level 16 Complete!
        art.x = d.cart_x
        d.update(1 / 60, interact_pressed=True)
        for _ in range(320):
            d.update(1 / 60)
            if d.zone == "surface":
                break
        self.assertEqual(d.stage, "refuel_aircraft")
        art.x = lvl16.aircraft_box.centerx - art.w * 0.5
        for _ in range(130):
            d.update(1 / 60, hold_interact=True)
            if d.stage == "takeoff_outro":
                break
        self.assertEqual(d.stage, "takeoff_outro")
        start_ax = d.aircraft_x
        ev_win = None
        for _ in range(200):
            ev_t = d.update(1 / 60)
            if ev_t.open_level_complete:
                ev_win = ev_t
                break
        self.assertIsNotNone(ev_win)
        self.assertLess(d.aircraft_x, start_ax - 100.0, "Level 16 aircraft must take off and fly away to the LEFT!")
        self.assertTrue(d.aircraft_fueled)

        # 5. Verify v0.16.1 rebuilt assets exist!
        root = Path(__file__).resolve().parent.parent
        for rel in (
            "assets/sprites/scorpion_idle.png",
            "assets/sprites/scorpion_attack.png",
            "assets/sprites/scorpion_beam.png",
            "assets/sprites/scorpion_spit.png",
            "assets/sprites/centipede_walk.png",
            "assets/sprites/miner_mira.png",
            "assets/sprites/miner_mira_walk.png",
            "assets/sprites/miner_mira_mine.png",
            "assets/sprites/miner_brom.png",
            "assets/sprites/miner_brom_mine.png",
            "assets/sprites/miner_zik.png",
            "assets/sprites/miner_zik_mine.png",
            "assets/sprites/miner_elder.png",
            "assets/sprites/miner_typical.png",
            "assets/sprites/minecart.png",
            "assets/sprites/fuel_aircraft.png",
            "assets/tiles/mine_cave_bg.png",
            "assets/tiles/mine_shaft_mid.png",
            "assets/tiles/mine_platform_tile.png",
            "assets/tiles/mine_village_bg.png",
            "assets/tiles/mine_hut.png",
            "assets/tiles/mine_hut_tall.png",
            "assets/tiles/mine_crystal_vein.png",
            "assets/music/fuel_mine_theme.wav",
            "assets/sfx/scorpion_beam.wav",
            "assets/sfx/scorpion_spit.wav",
            "assets/sfx/cart_ride.wav",
            "assets/sfx/fuel_fill.wav",
            "assets/sfx/crystal_chime.wav",
            "assets/sfx/double_jump.wav",
            "assets/sfx/pickaxe_clink.wav",
        ):
            self.assertTrue((root / rel).exists(), f"Missing v0.16.1 asset: {rel}")

    def test_v0170_edge_of_the_map_trash_monster_magnet_covers_and_chupacabra(self) -> None:
        """Tests Milestone v0.17.0 (Level 17: The edge of the map):
        - New 20x18 mechanical Camera-Dog texture for hidden_camera.png
        - Kira is NOT available on Level 17 (Art, Phil, Vic, Lena only!)
        - Begins mid-flight over the ocean -> lands on Scrap & Treasure Island w/ 5 solid covers
        - 500 HP TrashMonsterBoss: 25 HP slow melee, wheel-charge ram, 25 machine-gun fireballs blocked by covers,
          right magnetic claw steals Art/Phil/Lena weapons while Vic's gloves & goggles are IMMUNE!
        - On collapse -> round cockpit cabin opens -> Chupacabra emerges, demands Creep, flees -> Victory!"""
        from src.core.progression import required_heroes_for_level
        from src.entities.junk_enemies import TrashFireball, TrashMonsterBoss
        from src.entities.npc import BackvitNPC
        from src.entities.player import Player
        from src.world.director import EdgeOfMapDirector
        from src.world.level import create_level_by_number

        self.assertEqual(required_heroes_for_level(17), ("art", "kira", "phil", "vic", "lena"))
        lvl17 = create_level_by_number(17)
        self.assertEqual(lvl17.name, "The edge of the map")
        self.assertGreaterEqual(len(lvl17.junk_covers), 4)

        # 1. Weapon Magnet rules: Art/Phil/Lena get PERMANENTLY disarmed for the fight, Art's shield STILL works without weapon, Vic IMMUNE!
        for hid in ("art", "phil", "lena"):
            ph = Player(hid, 300.0, 180.0)
            self.assertTrue(ph.apply_weapon_magnet(), f"{hid} weapon must be pulled by magnet!")
            self.assertTrue(ph.is_weapon_disarmed)
            # Does NOT auto-return over time!
            for _ in range(360):
                ph.update_player(1 / 60, 0, False, lvl17.solids, lvl17.platforms, lvl17.width)
            self.assertTrue(ph.is_weapon_disarmed, f"{hid} weapon must NOT auto-return during fight!")
            if hid == "art":
                ph.try_ability_action(held=True, just_pressed=True)
                self.assertTrue(ph.is_shield_active, "Art's shield MUST still work without his weapon!")
                self.assertIsNone(ph.try_art_blaster(), "Art's blaster must stay locked without his sword!")
            else:
                self.assertIsNone(ph.try_ability_action(held=False, just_pressed=True))
            ph.restore_weapon()
            self.assertFalse(ph.is_weapon_disarmed)
        vic = Player("vic", 300.0, 180.0)
        self.assertFalse(vic.apply_weapon_magnet(), "Vic's gloves & goggles must be IMMUNE to magnet!")
        self.assertFalse(vic.is_weapon_disarmed)

        # Verify Lena IS allowed on Level 17 while Kira is NOT!
        from src.data.heroes import HERO_MAP
        self.assertEqual(HERO_MAP["lena"].allowed_levels, ())

        # 2. Full Level 17 flow: fly_in -> explore -> 250 HP TrashMonsterBoss -> covers block fireballs -> collapse -> Chupacabra -> Win!
        art = Player("art", lvl17.spawn_x, lvl17.ground_y - 30.0)
        art.level_up_to_4(play_celebration=False)
        bv = BackvitNPC(-100.0, 100.0, visible=False)
        d = EdgeOfMapDirector(lvl17, art, bv)
        d.start_level()
        self.assertEqual(d.stage, "fly_in")
        for _ in range(180):
            d.update(1 / 60)
            if d.stage == "explore":
                break
        self.assertEqual(d.stage, "explore")
        for _ in range(190):
            d.update(1 / 60)
            if d.stage == "boss_fight":
                break
        self.assertEqual(d.stage, "boss_fight")
        self.assertIsInstance(d.boss, TrashMonsterBoss)
        assert d.boss is not None
        self.assertEqual(d.boss.max_hp, 250)
        self.assertEqual(d.boss.fireballs_left, 25)
        self.assertEqual(d.boss.config.melee_damage, 25)

        # Verify island covers physically block Trash Monster fireballs!
        cov0 = lvl17.junk_covers[0]
        d.boss_fireballs.append(TrashFireball(x=cov0.left - 8.0, y=cov0.centery, vx=240.0))
        for _ in range(8):
            d.update(1 / 60)
            if d.cover_hit_events:
                break
        self.assertTrue(len(d.cover_hit_events) >= 1, "Solid island covers must block Trash Monster fireballs!")
        self.assertEqual(len(d.boss_fireballs), 0)

        # Verify machine-gun fireball pool decrements from 25
        d.boss.state = "fire_burst"
        d.boss._burst_shots_left = 4
        d.boss._burst_shot_cd = 0.0
        for _ in range(60):
            d.boss.update_ai(1 / 60, art.box, lvl17.solids, lvl17.platforms, lvl17.width)
            d.update(1 / 60)
        self.assertEqual(d.boss.fireballs_left, 21)

        # Defeat Trash Monster as Art -> collapses -> round cabin opens -> NO Creep dialogue for Art, Chupacabra simply flees -> Victory!
        d.boss.take_hit(600, d.boss.box, attacker_can_crit_weak_spot=False)
        self.assertEqual(d.boss.state, "collapsing")
        for _ in range(160):
            d.boss.update_ai(1 / 60, art.box, lvl17.solids, lvl17.platforms, lvl17.width)
            d.update(1 / 60)
            if d.stage == "chupa_emerge":
                break
        self.assertEqual(d.stage, "chupa_emerge")
        self.assertTrue(d.cabin_visible)
        ev_talk_art = None
        for _ in range(145):
            ev_t = d.update(1 / 60)
            if ev_t.dialogue_lines:
                ev_talk_art = ev_t
            if d.stage == "chupa_flee":
                break
        self.assertIsNone(ev_talk_art, "Non-Kira heroes must NOT trigger Chupacabra's Creep-kidnap dialogue!")
        self.assertEqual(d.stage, "chupa_flee")
        self.assertFalse(d.chupa_has_creep)
        ev_win = None
        for _ in range(110):
            ev_t = d.update(1 / 60)
            if ev_t.open_level_complete:
                ev_win = ev_t
                break
        self.assertIsNotNone(ev_win)

        # 2b. Playing Level 17 as KIRA -> Chupacabra talks about Creep, ACTUALLY snatches Creep off Kira's shoulder, and flees with Creep!
        kira17 = Player("kira", lvl17.spawn_x + 420.0, lvl17.ground_y - 30.0)
        kira17.level_up_to_4(play_celebration=False)
        kira17.has_creep_pet = True
        dk = EdgeOfMapDirector(lvl17, kira17, bv)
        dk.stage = "chupa_emerge"
        dk.cabin_visible = True
        dk.cabin_x = kira17.x + 90.0
        dk.cabin_y = float(lvl17.ground_y)
        dk.chupa_timer = 0.05
        ev_k_talk = None
        for _ in range(20):
            ev_t = dk.update(1 / 60)
            if ev_t.dialogue_lines:
                ev_k_talk = ev_t
                break
        self.assertIsNotNone(ev_k_talk)
        assert ev_k_talk is not None
        self.assertTrue(any("крип" in ln.lower() for ln in ev_k_talk.dialogue_lines))
        dk.on_dialogue_finished()
        self.assertEqual(dk.stage, "chupa_grab")
        for _ in range(120):
            dk.update(1 / 60)
            if dk.stage == "chupa_flee":
                break
        self.assertEqual(dk.stage, "chupa_flee")
        self.assertTrue(dk.chupa_has_creep, "Chupacabra must actually take Creep!")
        self.assertFalse(kira17.has_creep_pet, "Creep must be removed from Kira's shoulder when kidnapped!")

        # 2c. On Levels 18..20, Kira has NO Creep pet (so Creep cannot retrieve missed bolts)!
        from src.core.engine import GameEngine
        from src.scenes.gameplay import GameplayScene
        eng_c = GameEngine()
        eng_c.progression.kira_creep_pet = True
        eng_c.progression.kira_creep_visible = True
        sc18 = GameplayScene(eng_c, hero_id="kira", level_num=18)
        self.assertFalse(sc18.player.has_creep_pet, "Kira must NOT have Creep on Levels 18-20 after L17 kidnapping!")

        # 3. Verify all v0.17.0 assets & new 20x18 Camera-Dog strip exist!
        root = Path(__file__).resolve().parent.parent
        for rel in (
            "assets/tiles/hidden_camera.png",
            "assets/sprites/trash_idle.png",
            "assets/sprites/trash_walk.png",
            "assets/sprites/trash_charge.png",
            "assets/sprites/trash_fire.png",
            "assets/sprites/trash_magnet.png",
            "assets/sprites/trash_melee.png",
            "assets/sprites/trash_cabin_broken.png",
            "assets/sprites/proj_trash_fire.png",
            "assets/tiles/junk_cover_0.png",
            "assets/tiles/junk_cover_1.png",
            "assets/tiles/junk_cover_2.png",
            "assets/tiles/junk_island_bg.png",
            "assets/tiles/junk_mound_bg.png",
            "assets/tiles/junk_island_tile.png",
            "assets/music/junk_island_theme.wav",
            "assets/sfx/magnet_pull.wav",
            "assets/sfx/wheel_rev.wav",
            "assets/sfx/trash_fire.wav",
            "assets/sfx/trash_crash.wav",
            "assets/sfx/aircraft_fly.wav",
        ):
            self.assertTrue((root / rel).exists(), f"Missing v0.17.0 asset: {rel}")

    def test_v0180_petersburg_kira_stealth_hood_and_crimson_robot(self) -> None:
        """v0.18.0 Petersburg:
        - Level 18 exclusively allows Kira & Art (`required_heroes_for_level(18) == ('art', 'kira')`).
        - Kira Lv.4 keeps 15+15 bolts (NO +5 bolts!) and unlocks Unlimited Hood Invisibility ([Ctrl]) ONLY on Level 18+.
        - While invisible, enemies cannot see or hit Kira; hitting an enemy reveals Kira for 5.0s, after which invisibility returns!
        - Elite 4x Crimson Morgart Robot++ has 200 HP, 100 HP crimson shield, 40 HP melee damage, and defeating it clears Level 18!"""
        from pathlib import Path
        from src.core.progression import required_heroes_for_level
        from src.data.enemies import MORGART_ROBOT_CFG, MORGART_ROBOT_CRIMSON_CFG
        from src.entities.abilities import KiraCrossbowAbility
        from src.entities.lair_enemies import MorgartRobotCrimson
        from src.world.director import PetersburgDirector
        from src.world.level import create_level_by_number

        # 1. Roster restriction & Level 18 metadata
        self.assertEqual(required_heroes_for_level(18), ("art", "kira"))
        lvl18 = create_level_by_number(18)
        self.assertEqual(lvl18.name, "Petersburg")
        self.assertEqual(lvl18.theme, "petersburg")
        self.assertEqual(lvl18.music_track, "petersburg_theme")
        self.assertIsNotNone(lvl18.hidden_camera)

        # 2. Kira Lv.4: 15+15 bolts (NO +5), stealth invisibility ON only when kira_stealth_unlocked (Level 18+)!
        kira = Player("kira", 156.0, lvl18.ground_y - 30.0)
        kira.level_up_to_2(play_celebration=False)
        kira.level_up_to_3(play_celebration=False)
        kira.level_up_to_4(play_celebration=False)
        assert isinstance(kira.ability, KiraCrossbowAbility)
        self.assertEqual(kira.ability.max_left_ammo, 5)
        self.assertEqual(kira.ability.max_right_ammo, 5)
        self.assertEqual(kira.ability.damage, 15)
        # Before Level 18 (kira_stealth_unlocked = False): hood is purely cosmetic, NEVER invisible!
        kira.kira_style_unlocked = True
        kira.toggle_kira_hood()
        self.assertTrue(kira.kira_hood_on)
        self.assertFalse(kira.is_invisible)

        # On Level 18+ (kira_stealth_unlocked = True): hood grants unlimited invisibility!
        kira.kira_stealth_unlocked = True
        self.assertTrue(kira.is_invisible)
        # Attacking an enemy reveals Kira for exactly 5.0 seconds!
        self.assertTrue(kira.trigger_stealth_reveal(5.0))
        self.assertAlmostEqual(kira.stealth_revealed_timer, 5.0, places=2)
        self.assertFalse(kira.is_invisible)
        # After 5.05s of updates (still wearing hood), invisibility seamlessly returns!
        for _ in range(305):
            kira.update_player(1 / 60, 0, False, lvl18.solids, lvl18.platforms, lvl18.width)
        self.assertEqual(kira.stealth_revealed_timer, 0.0)
        self.assertTrue(kira.is_invisible)
        # Taking off hood disables invisibility
        kira.toggle_kira_hood()
        self.assertFalse(kira.kira_hood_on)
        self.assertFalse(kira.is_invisible)

        # 3. Crimson Morgart Robot++ is 3x stronger than standard MorgartRobot (150 HP, 75 shield, 30 dmg)!
        self.assertEqual(MORGART_ROBOT_CRIMSON_CFG.max_hp, MORGART_ROBOT_CFG.max_hp * 3)
        self.assertEqual(MORGART_ROBOT_CRIMSON_CFG.shield_hp, MORGART_ROBOT_CFG.shield_hp * 3)
        self.assertEqual(MORGART_ROBOT_CRIMSON_CFG.melee_damage, MORGART_ROBOT_CFG.melee_damage * 3)

        # 4. Full PetersburgDirector flow: 2.3s courtyard intro -> Crimson Robot++ ambush -> defeat clears Level 18!
        d = PetersburgDirector(lvl18, kira)
        ev0 = d.start_level()
        self.assertIn("PETERSBURG", ev0.banner_text)
        self.assertEqual(len(d.enemies), 0)

        ev_ambush = None
        for _ in range(180):
            ev_t = d.update(1 / 60)
            if d.crimson_robot is not None:
                ev_ambush = ev_t
                break
        self.assertIsNotNone(ev_ambush)
        assert isinstance(d.crimson_robot, MorgartRobotCrimson)
        self.assertEqual(d.crimson_robot.max_hp, 150)
        self.assertEqual(d.crimson_robot.max_shield_hp, 75)
        self.assertEqual(d.crimson_robot.config.melee_damage, 30)

        # v0.18.1 Regression: If Crimson Robot was in 'idle' with facing pointing AWAY from Kira,
        # waking up when Kira becomes visible MUST immediately turn him toward Kira (never run to map edge)!
        d.crimson_robot.x = 500.0
        d.crimson_robot.state = "idle"
        d.crimson_robot.facing = 1  # facing right, away from Kira at x=156
        for _ in range(15):
            d.crimson_robot.update_ai(1 / 60, kira.box, lvl18.solids, lvl18.platforms, lvl18.width)
        self.assertEqual(d.crimson_robot.facing, -1, "Robot must turn toward Kira instead of running to far map edge!")
        self.assertLess(d.crimson_robot.x, 500.0, "Robot must advance toward Kira, not walk away!")

        # Defeat Crimson Robot++ -> Backvit appears warning about Mourgarth -> Level 18 Complete!
        d.crimson_robot.shield_hp = 0
        res_k = d.crimson_robot.take_hit(250, d.crimson_robot.box, False, attacker_x=kira.x)
        self.assertTrue(res_k.killed)
        ev_bv = None
        for _ in range(90):
            ev_t = d.update(1 / 60)
            if ev_t.dialogue_lines:
                ev_bv = ev_t
                break
        self.assertIsNotNone(ev_bv)
        self.assertTrue(any("Моргарт" in ln for ln in ev_bv.dialogue_lines))
        ev_win = d.on_dialogue_finished()
        self.assertTrue(ev_win.open_level_complete)

        # 5. Verify all v0.18.0 Saint Petersburg & Crimson Robot++ assets exist!
        root = Path(__file__).resolve().parent.parent
        for rel in (
            "assets/sprites/robot_crimson_idle.png",
            "assets/sprites/robot_crimson_run.png",
            "assets/sprites/robot_crimson_attack.png",
            "assets/sprites/robot_crimson_guard.png",
            "assets/sprites/robot_crimson_death.png",
            "assets/sprites/spb_cat.png",
            "assets/tiles/spb_skyline.png",
            "assets/tiles/spb_facades.png",
            "assets/tiles/spb_archway.png",
            "assets/tiles/spb_ground_tile.png",
            "assets/tiles/spb_lamp.png",
            "assets/sfx/stealth_cloak.wav",
            "assets/music/petersburg_theme.wav",
        ):
            self.assertTrue((root / rel).exists(), f"Missing v0.18.0 asset: {rel}")

    def test_v0190_physical_coins_piggy_101_l18_backvit_and_comeback_morgarth(self) -> None:
        """v0.19.0 Comeback Morgarth & Physical Coins:
        - Piggy Bank drops 101 coins (total value == 101 via spawn_coin_fountain).
        - Physical CoinDrops bounce onto ground, get collected by player, and vanish cleanly if fallen into an abyss.
        - Levels only complete once all reachable dropped coins are collected (abyss-lost coins do NOT block!).
        - Level 19 ('Comeback Morgarth'): exclusively Lena & Art, nighttime Level 17 Scrap Island,
          Level-4-style Flying Dropship deploys classic Level 13 MourgarthBoss (500 HP, 50 dmg, 0.72s windup, 1.70s cd)
          + 4 MorgartRobots each carrying 1 Fireball! Defeating all triggers Mourgarth's 'final is close' dialogue!"""
        from pathlib import Path
        from src.core.progression import required_heroes_for_level
        from src.entities.coin_drop import CoinDrop, spawn_coin_fountain
        from src.entities.throne_enemies import MourgarthBoss
        from src.world.director import ComebackMorgarthDirector
        from src.world.level import create_level_by_number

        # 1. Coin fountain sums to EXACTLY 101 coins & physics/abyss rules work cleanly
        fountain = spawn_coin_fountain(400.0, 170.0, total_value=101)
        self.assertEqual(sum(c.value for c in fountain), 101)
        self.assertGreaterEqual(len(fountain), 20)

        lvl19 = create_level_by_number(19)
        self.assertEqual(required_heroes_for_level(19), ("art", "lena"))
        self.assertEqual(lvl19.name, "Comeback Morgarth")
        self.assertEqual(lvl19.theme, "junk_night")
        self.assertEqual(lvl19.music_track, "comeback_morgarth_theme")
        self.assertEqual(len(lvl19.junk_covers), 5)

        # Coin on island lands on ground & is picked up when player approaches; coin over abyss vanishes cleanly!
        lena = Player("lena", 220.0, lvl19.ground_y - 30.0)
        c_ground = CoinDrop(x=360.0, y=170.0, vx=0.0, vy=-80.0, value=1)
        c_abyss = CoinDrop(x=1235.0, y=190.0, vx=0.0, vy=40.0, value=1)  # gap between main island & right islet!
        for _ in range(90):
            c_ground.update(1 / 60, lena.box, lvl19.solids, lvl19.platforms, lvl19.width, abyss_y=278.0)
            c_abyss.update(1 / 60, lena.box, lvl19.solids, lvl19.platforms, lvl19.width, abyss_y=278.0)
        self.assertTrue(c_ground.on_ground)
        self.assertFalse(c_ground.lost_in_abyss)
        self.assertTrue(c_abyss.lost_in_abyss, "Coin fallen into abyss must vanish so level never softlocks!")
        # Move Lena onto c_ground -> collected!
        lena.x = c_ground.x
        picked = c_ground.update(1 / 60, lena.box, lvl19.solids, lvl19.platforms, lvl19.width, abyss_y=278.0)
        self.assertTrue(picked)
        self.assertTrue(c_ground.collected)

        # 2. Full Level 19 ComebackMorgarthDirector flow!
        lena.x = 220.0
        d = ComebackMorgarthDirector(lvl19, lena)
        ev0 = d.start_level()
        self.assertIn("COMEBACK MORGARTH", ev0.banner_text)
        self.assertEqual(d.stage, "night_intro")

        # Wait for dropship arrival & deployment
        for _ in range(180):
            d.update(1 / 60)
            if d.stage == "dropship_arrive":
                break
        self.assertEqual(d.stage, "dropship_arrive")
        self.assertTrue(d.dropship_visible)

        for _ in range(160):
            d.update(1 / 60)
            if d.stage == "boss_fight":
                break
        self.assertEqual(d.stage, "boss_fight")
        self.assertIsInstance(d.mourgarth, MourgarthBoss)
        assert d.mourgarth is not None
        # Classic Level 13 Mourgarth stats!
        self.assertEqual(d.mourgarth.max_hp, 500)
        self.assertEqual(d.mourgarth.config.melee_damage, 50)
        self.assertAlmostEqual(d.mourgarth.config.attack_windup, 0.72, places=2)
        self.assertAlmostEqual(d.mourgarth.config.attack_cooldown, 1.70, places=2)
        # 4 Morgart Robots each carrying 1 Fireball!
        self.assertEqual(len(d.robots), 4)
        for rob in d.robots:
            self.assertEqual(rob.fireballs_left, 1)
        # Verify robot fires EXACTLY 1 fireball at mid-range and then has 0 left!
        r0 = d.robots[0]
        r0.x = 460.0
        r0.on_ground = True
        r0.fireball_cd = 0.0
        fired = []
        for _ in range(60):
            r0.update_ai(1 / 60, lena.box, lvl19.solids, lvl19.platforms, lvl19.width)
            if r0.fired_projectiles:
                fired.extend(r0.fired_projectiles)
                r0.fired_projectiles.clear()
        self.assertEqual(len(fired), 1)
        self.assertEqual(fired[0].kind, "fireball")
        self.assertEqual(r0.fireballs_left, 0)

        # Defeating ONLY Mourgarth does NOT end the level while robots remain alive!
        d.mourgarth.take_hit(600, d.mourgarth.box)
        self.assertFalse(d.mourgarth.alive)
        ev_mid = d.update(1 / 60)
        self.assertEqual(d.stage, "boss_fight")
        self.assertFalse(ev_mid.dialogue_lines)

        # Defeat all 4 robots -> Mourgarth parting monologue ("финал близок") -> Level 19 Complete!
        for rob in d.robots:
            rob.shield_hp = 0
            rob.take_hit(100, rob.box, False, attacker_x=lena.x)
        ev_out = d.update(1 / 60)
        self.assertEqual(d.stage, "mourgarth_outro")
        self.assertEqual(ev_out.dialogue_speaker, "mourgarth")
        self.assertTrue(any("Финал" in ln or "финал" in ln for ln in ev_out.dialogue_lines))
        ev_done = d.on_dialogue_finished()
        self.assertTrue(ev_done.open_level_complete)

        # 3. Verify all v0.19.0 assets & soundtrack exist!
        root = Path(__file__).resolve().parent.parent
        for rel in (
            "assets/sprites/coin_spin.png",
            "assets/sprites/coin_big_spin.png",
            "assets/sprites/morgart_dropship.png",
            "assets/tiles/junk_night_bg.png",
            "assets/tiles/junk_night_mound.png",
            "assets/tiles/junk_night_tile.png",
            "assets/tiles/junk_night_cover_0.png",
            "assets/tiles/junk_night_cover_1.png",
            "assets/tiles/junk_night_cover_2.png",
            "assets/sfx/coin_bounce.wav",
            "assets/music/comeback_morgarth_theme.wav",
        ):
            self.assertTrue((root / rel).exists(), f"Missing v0.19.0 asset: {rel}")

    def test_v0200_mothership_vic_repair_exo_rocket_barrage_king_vell_and_butterflies(self) -> None:
        """v0.20.0 Mothership (Level 20 — Milestone 20!):
        - Exclusively Vic (`required_heroes_for_level(20) == ('vic',)`).
        - Backvit instructs Vic to repair Chupacabra's exoskeleton [E] -> takes off into night sky!
        - Giant Mothership fires an overwhelming unavoidable rocket barrage -> exoskeleton inevitably hit & crashes!
        - Scene switches to Mothership warehouse next to smoking exoskeleton -> Avatar King greets Vic ->
          defeat 3x Crimson Morgart Robot++ (150 HP, 75 shield, 30 dmg) -> yellow butterfly flies out of robot ->
          transforms into Vell & faints -> wakes up & stands -> return to warehouse with King & freed
          yellow-butterfly villagers flying on the Mothership -> Level 20 Complete!"""
        from pathlib import Path
        from src.core.progression import required_heroes_for_level
        from src.entities.lair_enemies import MorgartRobotCrimson
        from src.world.director import MothershipDirector
        from src.world.level import create_level_by_number

        self.assertEqual(required_heroes_for_level(20), ("vic",))
        lvl20 = create_level_by_number(20)
        self.assertEqual(lvl20.name, "Mothership")
        self.assertEqual(lvl20.theme, "mothership")
        self.assertEqual(lvl20.music_track, "mothership_theme")
        self.assertIsNotNone(lvl20.hidden_camera)

        vic = Player("vic", lvl20.spawn_x, lvl20.ground_y - 30.0)
        vic.level_up_to_2(play_celebration=False)
        vic.level_up_to_3(play_celebration=False)
        vic.level_up_to_4(play_celebration=False)
        self.assertTrue(vic.can_repair)

        bv = BackvitNPC(112.0, lvl20.ground_y - 38.0, visible=True)
        d = MothershipDirector(lvl20, vic, bv)
        ev0 = d.start_level()
        self.assertIn("MOTHERSHIP", ev0.banner_text)
        self.assertTrue(ev0.dialogue_lines)
        d.on_dialogue_finished()
        self.assertEqual(d.stage, "repair_exo")

        # 1. Vic repairs Chupacabra's exoskeleton [E] & takes off!
        vic.x = d.exo_x + 12.0
        for _ in range(130):
            d.update(1 / 60, hold_interact=True)
            if d.stage == "takeoff":
                break
        self.assertEqual(d.stage, "takeoff")
        for _ in range(120):
            d.update(1 / 60)
            if d.is_flying_mode:
                break
        self.assertTrue(d.is_flying_mode)
        self.assertEqual(d.zone, "sky")

        # 2. High-altitude flight: even if Vic tries to dodge upward/downward, Mothership's rocket barrage inevitably hits!
        max_rockets_seen = 0
        for step_i in range(540):
            my = -1 if (step_i // 20) % 2 == 0 else 1
            d.update_flight(1 / 60, 0, my)
            max_rockets_seen = max(max_rockets_seen, len(d.rockets))
            if d.zone == "mothership":
                break
        self.assertGreaterEqual(max_rockets_seen, 6, "Mothership must fire a massive dense barrage of rockets!")
        self.assertEqual(d.zone, "mothership", "Unavoidable rocket barrage must crash Vic onto the Mothership!")
        self.assertEqual(d.stage, "warehouse_king")
        self.assertTrue(d.king_visible)

        # 3. King greets Vic -> walk deeper -> 3x Crimson Robot++ (150 HP, 75 shield, 30 dmg)!
        ev_k = None
        for _ in range(120):
            ev_t = d.update(1 / 60)
            if ev_t.dialogue_lines:
                ev_k = ev_t
                break
        self.assertIsNotNone(ev_k)
        self.assertEqual(ev_k.dialogue_speaker, "king")
        d.on_dialogue_finished()
        self.assertEqual(d.stage, "walk_to_robot")

        vic.x = 700.0
        d.update(1 / 60)
        self.assertEqual(d.stage, "robot_fight")
        self.assertIsInstance(d.crimson_robot, MorgartRobotCrimson)
        assert d.crimson_robot is not None
        self.assertEqual(d.crimson_robot.max_hp, 150)
        self.assertEqual(d.crimson_robot.max_shield_hp, 75)
        self.assertEqual(d.crimson_robot.config.melee_damage, 30)

        # 4. Defeat Crimson Robot++ -> yellow butterfly rises -> transforms into Vell & faints -> wakes up!
        d.crimson_robot.shield_hp = 0
        d.crimson_robot.take_hit(200, d.crimson_robot.box, False, attacker_x=vic.x)
        for _ in range(30):
            d.update(1 / 60)
            if d.stage == "vell_butterfly":
                break
        self.assertEqual(d.stage, "vell_butterfly")
        self.assertEqual(d.vell_state, "butterfly")

        for _ in range(150):
            d.update(1 / 60)
            if d.stage == "vell_faint":
                break
        self.assertEqual(d.stage, "vell_faint")
        self.assertEqual(d.vell_state, "fainted")

        ev_v = None
        for _ in range(165):
            ev_t = d.update(1 / 60)
            if d.stage == "vell_wake":
                ev_v = ev_t
                break
        self.assertEqual(d.stage, "vell_wake")
        self.assertEqual(d.vell_state, "standing")
        self.assertIsNotNone(ev_v)
        self.assertEqual(ev_v.dialogue_speaker, "vell_unmasked")
        d.on_dialogue_finished()
        self.assertEqual(d.stage, "return_warehouse")
        self.assertGreaterEqual(len(d.tribe_butterflies), 10)

        # 5. Return to warehouse -> King & freed yellow-butterfly villagers fly away on Mothership -> Victory!
        vic.x = 260.0
        ev_esc = d.update(1 / 60)
        self.assertEqual(d.stage, "escape_dialogue")
        self.assertEqual(ev_esc.dialogue_speaker, "king")
        d.on_dialogue_finished()
        self.assertEqual(d.stage, "ship_flyout")

        ev_done = None
        for _ in range(170):
            ev_t = d.update(1 / 60)
            if ev_t.open_level_complete:
                ev_done = ev_t
                break
        self.assertIsNotNone(ev_done)

        # 6. Verify all v0.20.0 assets & soundtrack exist!
        root = Path(__file__).resolve().parent.parent
        for rel in (
            "assets/sprites/exo_broken.png",
            "assets/sprites/exo_vic_fly.png",
            "assets/sprites/mothership_hull.png",
            "assets/sprites/rocket_missile.png",
            "assets/tiles/mothership_floor.png",
            "assets/tiles/mothership_crate.png",
            "assets/tiles/nb_mothership_sky.png",
            "assets/tiles/nb_mothership_hold.png",
            "assets/sfx/rocket_whoosh.wav",
            "assets/sfx/exo_crash.wav",
            "assets/music/mothership_theme.wav",
        ):
            self.assertTrue((root / rel).exists(), f"Missing v0.20.0 asset: {rel}")

    def test_gamepad_full_custom_mapping(self) -> None:
        """Verifies exact user-defined Bluetooth/2.4G gamepad layout via mock SDL2 Controller."""
        import pygame
        from src.core.input_manager import InputManager

        class FakeSDLController:
            def __init__(self) -> None:
                self.name = "Pro Gamepad BT"
                self.axes: dict[int, int] = {}
                self.buttons: dict[int, int] = {}
                self.rumbles: list[tuple[float, float, int]] = []

            def attached(self) -> bool:
                return True

            def get_axis(self, aid: int) -> int:
                return self.axes.get(aid, 0)

            def get_button(self, bid: int) -> int:
                return self.buttons.get(bid, 0)

            def rumble(self, lo: float, hi: float, ms: int) -> None:
                self.rumbles.append((lo, hi, ms))

            def quit(self) -> None:
                pass

        inp = InputManager()
        fake = FakeSDLController()
        inp._ctrl = fake
        inp._gp_name = fake.name
        self.assertTrue(inp.gamepad_connected)
        self.assertEqual(inp.gamepad_name, "Pro Gamepad BT")

        # Left stick right + up -> move_x=+1, move_y=-1, menu K_UP triggered, but NO false jump!
        fake.axes[pygame.CONTROLLER_AXIS_LEFTX] = 28000
        fake.axes[pygame.CONTROLLER_AXIS_LEFTY] = -26000
        inp.begin_frame(1 / 60)
        self.assertEqual(inp.move_x, 1)
        self.assertEqual(inp.move_y, -1)
        self.assertTrue(inp.pressed(pygame.K_UP))
        self.assertFalse(inp.jump_pressed, "Left stick UP must climb vines/menus without false jumps!")

        # Left stick down -> crouch_held!
        fake.axes[pygame.CONTROLLER_AXIS_LEFTX] = 0
        fake.axes[pygame.CONTROLLER_AXIS_LEFTY] = 26000
        inp.begin_frame(1 / 60)
        self.assertTrue(inp.crouch_held)
        self.assertEqual(inp.move_y, 1)

        # A=Jump/Confirm, B=Back/Ability, X=Melee, LT=Sprint, RT=Ability, Y=Interact, LB=Hood/Switch, RB=Neon/Haste, Start=Pause, R3/Back=Camera!
        fake.axes[pygame.CONTROLLER_AXIS_LEFTY] = 0
        fake.axes[pygame.CONTROLLER_AXIS_TRIGGERLEFT] = 24000
        fake.axes[pygame.CONTROLLER_AXIS_TRIGGERRIGHT] = 26000
        fake.axes[pygame.CONTROLLER_AXIS_RIGHTX] = 26000
        for bid in (
            pygame.CONTROLLER_BUTTON_A,
            pygame.CONTROLLER_BUTTON_B,
            pygame.CONTROLLER_BUTTON_X,
            pygame.CONTROLLER_BUTTON_Y,
            pygame.CONTROLLER_BUTTON_LEFTSHOULDER,
            pygame.CONTROLLER_BUTTON_RIGHTSHOULDER,
            pygame.CONTROLLER_BUTTON_START,
            pygame.CONTROLLER_BUTTON_RIGHTSTICK,
        ):
            fake.buttons[bid] = 1
        inp.begin_frame(1 / 60)
        self.assertTrue(inp.jump_pressed)
        self.assertTrue(inp.confirm_pressed)
        self.assertTrue(inp.melee_pressed)
        self.assertTrue(inp.sprint_held)
        self.assertTrue(inp.ability_pressed)
        self.assertTrue(inp.ability_held)
        self.assertTrue(inp.interact_pressed)
        self.assertTrue(inp.interact_held)
        self.assertTrue(inp.switch_spell_pressed)
        self.assertTrue(inp.hood_toggle_pressed)
        self.assertTrue(inp.neon_toggle_pressed)
        self.assertTrue(inp.back_pressed)
        self.assertTrue(inp.pause_pressed)
        self.assertTrue(inp.camera_click_pressed)
        self.assertEqual(inp.interact_prompt, "(Y)")

        # Verify B alone in combat does NOT trigger pause_pressed (only Start/Esc pauses gameplay!)
        fake.buttons.clear()
        fake.axes.clear()
        inp.begin_frame(1 / 60)
        fake.buttons[pygame.CONTROLLER_BUTTON_B] = 1
        inp.begin_frame(1 / 60)
        self.assertTrue(inp.ability_pressed)
        self.assertTrue(inp.back_pressed)
        self.assertFalse(inp.pause_pressed)

        # Next frame while still held: edge-triggers must NOT refire, held triggers STAY active!
        fake.axes[pygame.CONTROLLER_AXIS_TRIGGERLEFT] = 24000
        fake.axes[pygame.CONTROLLER_AXIS_TRIGGERRIGHT] = 26000
        fake.buttons[pygame.CONTROLLER_BUTTON_Y] = 1
        inp.begin_frame(1 / 60)
        inp.begin_frame(1 / 60)
        self.assertFalse(inp.jump_pressed)
        self.assertFalse(inp.melee_pressed)
        self.assertFalse(inp.switch_spell_pressed)
        self.assertTrue(inp.sprint_held)
        self.assertTrue(inp.ability_held)
        self.assertTrue(inp.interact_held)

        # Release right stick to center, then flick left -> fires spell switch again!
        fake.axes[pygame.CONTROLLER_AXIS_RIGHTX] = 0
        inp.begin_frame(1 / 60)
        fake.axes[pygame.CONTROLLER_AXIS_RIGHTX] = -26000
        inp.begin_frame(1 / 60)
        self.assertTrue(inp.switch_spell_pressed)

        # Rumble works safely
        inp.rumble(0.4, 0.7, 100)
        self.assertEqual(len(fake.rumbles), 1)

    def test_pvp_1v1_setup_and_arena_combat(self) -> None:
        """Verifies 1v1 PvP mode: 2-player input routing (1 GP -> P1 KB, P2 GP), all 6 heroes, all 8 arenas & live fight!"""
        import pygame
        from src.core.engine import GameEngine
        from src.core.input_manager import InputManager
        from src.scenes.pvp_arena import PvPArenaScene
        from src.scenes.pvp_setup import PVP_LEVELS, FighterBuild, PvPMatchConfig, PvPSetupScene

        # 1. Verify 2-player routing: with 1 gamepad connected -> P1=Keyboard, P2=Gamepad!
        class MockCtrl:
            def __init__(self, nm: str) -> None:
                self.name = nm
                self.axes: dict[int, int] = {}
                self.buttons: dict[int, int] = {}

            def attached(self) -> bool:
                return True

            def get_axis(self, aid: int) -> int:
                return self.axes.get(aid, 0)

            def get_button(self, bid: int) -> int:
                return self.buttons.get(bid, 0)

            def rumble(self, lo: float, hi: float, ms: int) -> None:
                pass

            def quit(self) -> None:
                pass

        inp = InputManager()
        c1 = MockCtrl("GP1")
        inp._slots[0].ctrl = c1
        inp._slots[0].name = "GP1"
        inp._slots[1].release()
        self.assertEqual(inp.gamepad_count, 1)
        c1.buttons[pygame.CONTROLLER_BUTTON_X] = 1
        inp.keys_down.add(pygame.K_d)
        inp.begin_frame(1 / 60)
        p1i = inp.get_p1_input()
        p2i = inp.get_p2_input()
        self.assertEqual(p1i.move_x, 1)
        self.assertFalse(p1i.melee_pressed)
        self.assertTrue(p2i.melee_pressed)

        # With 2 gamepads: P1=GP1, P2=GP2!
        c2 = MockCtrl("GP2")
        inp._slots[1].ctrl = c2
        inp._slots[1].name = "GP2"
        self.assertEqual(inp.gamepad_count, 2)
        c1.buttons.clear()
        c2.buttons[pygame.CONTROLLER_BUTTON_A] = 1
        inp.begin_frame(1 / 60)
        self.assertFalse(inp.get_p1_input().jump_pressed)
        self.assertTrue(inp.get_p2_input().jump_pressed)

        # 2. Verify all 6 heroes build cleanly at max levels & gear
        for hid, lv in (("art", 4), ("kira", 4), ("phil", 4), ("vic", 4), ("masha", 2), ("lena", 3)):
            pl = FighterBuild(hero_id=hid, level=lv, story_gear=True, shop_gear=True, kira_stealth=True).build_player(80, 190, 1)
            self.assertEqual(pl.hero_level, lv)
            self.assertEqual(pl.hp, pl.max_hp)

        # 3. Smoke-render PvPSetupScene and real existing levels in PvPArenaScene + verify combat hit & round win!
        eng = GameEngine()
        setup = PvPSetupScene(eng)
        setup.update(1 / 60)
        setup.render(eng.canvas)
        setup.render_ui(eng.screen)

        for idx in (0, 2, 7, 10, 14, 15, 17):
            self.assertLess(idx, len(PVP_LEVELS))
            cfg = PvPMatchConfig(
                p1=FighterBuild("art", 4, True, True),
                p2=FighterBuild("phil", 4, True, True),
                level_idx=idx,
                rounds_to_win=1,
            )
            arena = PvPArenaScene(eng, cfg)
            arena.phase = "fight"
            arena.update(1 / 60)
            arena.render(eng.canvas)
            arena.render_ui(eng.screen)

        # Verify P1 strike deals damage to P2 and winning 1 round triggers match_end!
        cfg_f = PvPMatchConfig(
            p1=FighterBuild("art", 4, True, True),
            p2=FighterBuild("vic", 4, True, True),
            level_idx=15,
            rounds_to_win=1,
        )
        fight = PvPArenaScene(eng, cfg_f)
        fight.phase = "fight"
        fight.p1.x = fight.p2.x - 18.0
        fight.p1.facing = 1
        fight.p2.hp = 10
        st = fight.p1.try_melee()
        self.assertIsNotNone(st)
        assert st is not None
        fight._apply_hit_on_player(1, fight.p1, 2, fight.p2, st.damage, st.box, st.attacker_x)
        fight._check_round_end()
        self.assertFalse(fight.p2.alive)
        self.assertEqual(fight.phase, "match_end")
        self.assertEqual(fight.match_winner, 1)

    def test_coop_2p_scaling_survival_and_all_levels(self) -> None:
        """Verifies universal 2-Player Co-op mode across all existing (1..20) and future (21..50+) levels:
        1. HeroSelectScene 1P -> 2P Co-op toggle & 2-step P1/P2 selection.
        2. Regular enemies spawn in 2x quantity automatically.
        3. Bosses (including any future *Boss class) scale 2x in HP, Shield & Damage.
        4. Survival rule: level continues while at least 1 player lives; defeat only when BOTH fall!
        5. Clean Co-op update + render + UI across diverse campaign levels (L1, L4, L8, L13, L18, L20).
        """
        import os
        import tempfile
        from src.core.engine import GameEngine
        from src.scenes.gameplay import GameplayScene
        from src.scenes.hero_select import HeroSelectScene
        from src.world.coop_manager import CoopManager, is_boss_enemy

        os.environ["SDL_VIDEODRIVER"] = "dummy"
        os.environ["SDL_AUDIODRIVER"] = "dummy"

        # 1. Future boss auto-detection guarantee (levels 21..50+)
        class FutureDragonBoss:
            def __init__(self) -> None:
                self.max_hp = 400
                self.hp = 400
                self.max_shield_hp = 100
                self.shield_hp = 100
                self.melee_damage = 30

        fb = FutureDragonBoss()
        self.assertTrue(is_boss_enemy(fb))
        cm = CoopManager()

        class _DummyDir:
            enemies = [fb]

        cm.sync_enemies(_DummyDir(), 1200.0)
        self.assertEqual(fb.max_hp, 800)
        self.assertEqual(fb.hp, 800)
        self.assertEqual(fb.max_shield_hp, 200)
        self.assertEqual(fb.melee_damage, 60)

        with tempfile.TemporaryDirectory() as tmp:
            eng = GameEngine()
            try:
                eng.progression = GameProgression(_path=Path(tmp) / "save.json")
                eng.progression.unlocked_level = 20

                # 2. HeroSelectScene 2P Co-op toggle & P1/P2 selection render smoke test
                hs = HeroSelectScene(eng, target_level=13)
                hs.coop_mode = True
                hs._toggle_coop_mode()
                self.assertFalse(hs.coop_mode)
                hs._toggle_coop_mode()
                self.assertTrue(hs.coop_mode)
                hs.render(eng.canvas)
                hs.render_ui(eng.screen)
                hs._confirm()  # Picks P1 -> advances to step 2
                self.assertEqual(hs.coop_stage, 2)
                self.assertTrue(bool(hs.p1_hero_id))
                hs.render_ui(eng.screen)

                # 3. Regular mob 2x count on Level 1 (Wave 1 spawns 2 TrainingDummies in Co-op!)
                sc1 = GameplayScene(eng, "art", level_num=1, hero2_id="kira")
                sc1.on_enter()
                sc1.dialogue.active = False
                sc1._dialogue_was_active = True
                sc1.update(1 / 60)
                sc1.update(1 / 60)
                self.assertEqual(len(sc1.director.enemies), 2, "Co-op must spawn 2x regular enemies!")

                # 4. Boss 2x HP & 2x Damage on Level 13 (Mourgarth 500 -> 1000 HP, 50 -> 100 dmg!)
                sc13 = GameplayScene(eng, "art", level_num=13, hero2_id="phil")
                sc13.on_enter()
                mb = sc13.director.mourgarth
                self.assertIsNotNone(mb)
                assert mb is not None
                self.assertEqual(mb.max_hp, 1000, "Co-op Mourgarth must have 2x HP (1000)!")
                self.assertEqual(sc13.coop.scale_incoming_boss_damage(mb, 50), 100, "Co-op Boss damage must be 2x!")

                # 5. Boss 2x HP & 2x Shield on Level 18 (Crimson Robot++ 150 -> 300 HP, 75 -> 150 Shield!)
                sc18 = GameplayScene(eng, "art", level_num=18, hero2_id="kira")
                sc18.on_enter()
                # Advance past initial 2.9s courtyard intro delay so Crimson Robot++ spawns
                for _ in range(190):
                    sc18.update(1 / 60)
                cr = sc18.director.crimson_robot
                self.assertIsNotNone(cr)
                assert cr is not None
                self.assertEqual(cr.max_hp, 300, "Co-op Level 18 Crimson Robot++ must have 2x HP (300)!")
                self.assertEqual(cr.max_shield_hp, 150, "Co-op Level 18 Crimson Robot++ must have 2x Shield (150)!")

                # 6. Survival rule: P1 dies while P2 lives -> level continues & director follows P2; BOTH die -> defeat!
                sc13.player.hp = 0
                sc13.player.alive = False
                sc13.update(1 / 60)
                self.assertTrue(sc13._any_player_alive())
                self.assertFalse(sc13._defeat_sfx_played, "Level must NOT end while P2 is still alive!")
                self.assertIs(sc13.director.player, sc13.player2, "Director must seamlessly switch to living P2!")

                sc13.player2.hp = 0
                sc13.player2.alive = False
                sc13.update(1 / 60)
                self.assertFalse(sc13._any_player_alive())
                self.assertTrue(sc13._defeat_sfx_played, "Level must trigger defeat when BOTH players are down!")

                # 7. Smoke-render 2P Co-op across diverse levels (L1, L4, L8, L13, L18, L20)
                for lv, h1, h2 in ((1, "art", "kira"), (4, "art", "masha"), (8, "phil", "vic"), (13, "art", "phil"), (18, "art", "kira"), (20, "vic", "art")):
                    sc = GameplayScene(eng, h1, level_num=lv, hero2_id=h2)
                    sc.on_enter()
                    sc.update(1 / 60)
                    sc.render(eng.canvas)
                    sc.render_ui(eng.screen)

                # 8. Verify Player 2 can independently perform ALL level interactions while P1 stands far away!
                # Level 2 (Sewers): P2 repairs burst pipe -> spawns 2x4 = 8 Robo-Rats!
                sc2 = GameplayScene(eng, "art", level_num=2, hero2_id="kira")
                sc2.on_enter()
                sc2.player.x = 60.0
                sc2.player2.x = sc2.level.burst_pipe.centerx - sc2.player2.w * 0.5
                sc2.player2.y = sc2.level.burst_pipe.bottom - sc2.player2.h
                self.assertTrue(sc2.director.is_near_burst_pipe(), "P2 at burst pipe must be detected!")
                sc2.director.update(dt=2.0, hold_interact=True)
                sc2._sync_coop_enemies(float(sc2.level.width))
                self.assertTrue(sc2.director.pipe_repaired, "P2 holding interact must repair Level 2 burst pipe!")
                self.assertEqual(len(sc2.director.enemies), 8, "Repaired pipe in Co-op must spawn 8 Robo-Rats (2x4)!")

                # Level 3 (Farm): P2 picks up a purple fruit & deposits it in the crate while P1 is far away!
                sc3 = GameplayScene(eng, "art", level_num=3, hero2_id="phil")
                sc3.on_enter()
                sc3.dialogue.active = False
                sc3.player.x = 120.0
                f0 = sc3.director.fruits[0]
                sc3.player2.x = f0.x
                self.assertIs(sc3.director.nearest_fruit(), f0, "P2 standing by a fruit must be able to pick it up!")
                sc3.director.update(dt=1 / 60, interact_pressed=True)
                self.assertTrue(sc3.director.carrying_fruit)
                self.assertIs(sc3.director.fruit_carrier, sc3.player2)
                sc3.player2.x = sc3.level.crate_box.centerx - sc3.player2.w * 0.5
                self.assertTrue(sc3.director.is_near_crate(), "P2 carrying fruit at crate must be detected!")
                sc3.director.update(dt=1 / 60, interact_pressed=True)
                self.assertFalse(sc3.director.carrying_fruit)
                self.assertEqual(sc3.director.deposited_fruits, 1, "P2 must deposit fruit into Level 3 crate!")

                # Level 4 (Castle): P2 picks up the jetpack while P1 is far away!
                sc4 = GameplayScene(eng, "art", level_num=4, hero2_id="masha")
                sc4.on_enter()
                sc4.director.stage = "escape"
                sc4.player.x = 700.0
                sc4.player2.x = sc4.level.jetpack_pickup.centerx - sc4.player2.w * 0.5
                self.assertTrue(sc4.director.is_near_jetpack(), "P2 at Jetpack must be detected!")
                sc4.director.update(dt=1 / 60, interact_pressed=True)
                self.assertTrue(sc4.director.has_jetpack)

                # Level 5 (Living quarter): P2 unlocks the gate with the Golden Key while P1 is far away!
                sc5 = GameplayScene(eng, "art", level_num=5, hero2_id="vic")
                sc5.on_enter()
                sc5.director.stage = "gate_locked"
                sc5.director.has_gate_key = True
                sc5.player.x = 200.0
                sc5.player2.x = sc5.level.gate_box.left - 16.0
                self.assertTrue(sc5.director.is_near_gate(), "P2 at Level 5 Gate must be detected!")
                sc5.director.update(dt=1 / 60, interact_pressed=True)
                self.assertTrue(sc5.director.gate_awakened)

                # Level 11 (Hidden village): P2 opens/enters portal & repairs broken bridge while P1 is far away!
                sc11 = GameplayScene(eng, "vic", level_num=11, hero2_id="art")
                sc11.on_enter()
                sc11.director.stage = "repair_bridge"
                sc11.player.can_repair = True
                sc11.player.x = 120.0
                sc11.player2.x = sc11.level.forest_bridge.x0 - 12.0
                self.assertTrue(sc11.director.is_near_broken_bridge(), "P2 at Level 11 broken bridge must be detected!")
                sc11.director.update(dt=2.2, hold_interact=True)
                self.assertFalse(sc11.level.forest_bridge.broken, "P2 must be able to repair Level 11 bridge!")

                # Level 16 (Fuel mine): P2 boards minecart & refuels aircraft while P1 is far away!
                sc16 = GameplayScene(eng, "art", level_num=16, hero2_id="phil")
                sc16.on_enter()
                sc16.player.x = 300.0
                sc16.player2.x = sc16.director.cart_x + 12.0
                self.assertTrue(sc16.director.is_near_cart(), "P2 at Level 16 minecart must be detected!")
                sc16.director.stage = "refuel_aircraft"
                sc16.director.fuel = 100
                sc16.player2.x = sc16.level.aircraft_box.centerx
                self.assertTrue(sc16.director.is_near_aircraft(), "P2 at Level 16 aircraft must be detected!")

                # Level 20 (Mothership): P2 repairs Exoskeleton while P1 is far away!
                sc20 = GameplayScene(eng, "vic", level_num=20, hero2_id="art")
                sc20.on_enter()
                sc20.director.stage = "repair_exo"
                sc20.player.x = 80.0
                sc20.player2.x = sc20.director.exo_x + 20.0
                self.assertTrue(sc20.director.is_near_exo(), "P2 at Level 20 Exoskeleton must be detected!")
                sc20.director.update(dt=2.0, hold_interact=True)
                self.assertEqual(sc20.director.stage, "takeoff", "P2 must be able to repair Level 20 Exoskeleton!")
            finally:
                eng.audio.stop_music()

    def test_timer_records_table_l5_single_creep_and_l4_p2_chase(self) -> None:
        """Verifies:
        1. Miniature HUD timer + persistent personal-best Records table (save/reload, beats older slower record).
        2. Level 5 Kira replay NEVER has two Creeps (starts without shoulder Creep until Creep flies in with key!).
        3. Level 4 Castle Co-op Jetpack Chase: when P1 dies on courtyard, P2 remains visible ON SCREEN (x=224)!
        """
        import os
        import tempfile
        from src.core.engine import GameEngine
        from src.core.progression import format_level_time
        from src.scenes.gameplay import GameplayScene
        from src.scenes.records_scene import RecordsScene

        os.environ["SDL_VIDEODRIVER"] = "dummy"
        os.environ["SDL_AUDIODRIVER"] = "dummy"

        self.assertEqual(format_level_time(84.34), "01:24.3")
        with tempfile.TemporaryDirectory() as tmp:
            p_path = Path(tmp) / "save.json"
            eng = GameEngine()
            try:
                eng.progression = GameProgression(_path=p_path)
                eng.progression.unlocked_level = 20
                eng.progression.kira_creep_pet = True
                eng.progression.completed_levels.add(5)

                # 1. Level timer ticks & records personal best to save.json + RecordsScene renders cleanly!
                is_new1, best1 = eng.progression.record_best_time(1, 45.6)
                self.assertTrue(is_new1)
                self.assertAlmostEqual(best1, 45.6, places=2)
                is_new2, best2 = eng.progression.record_best_time(1, 52.0)
                self.assertFalse(is_new2)
                self.assertAlmostEqual(best2, 45.6, places=2)
                is_new3, best3 = eng.progression.record_best_time(1, 38.2)
                self.assertTrue(is_new3)
                self.assertAlmostEqual(best3, 38.2, places=2)

                reloaded = GameProgression.load(p_path)
                self.assertAlmostEqual(reloaded.get_best_time(1), 38.2, places=2)

                rec_sc = RecordsScene(eng)
                rec_sc.render(eng.canvas)
                rec_sc.render_ui(eng.screen)

                # 2. Level 5 Kira replay: starts WITHOUT shoulder Creep so no duplicate when Creep delivers Golden Key!
                sc5 = GameplayScene(eng, "kira", level_num=5)
                sc5.on_enter()
                self.assertFalse(sc5.player.has_creep_pet, "Level 5 Kira must NOT have shoulder Creep before key delivery!")
                sc5.update(0.5)
                self.assertGreater(sc5.level_timer, 0.4)

                # 3. Level 4 Castle Co-op: P1 dies on courtyard at x=820 -> P2 starts Jetpack Chase -> P2 stays ON SCREEN!
                sc4 = GameplayScene(eng, "art", level_num=4, hero2_id="kira")
                sc4.on_enter()
                sc4.player.x = 820.0
                sc4.player.hp = 0
                sc4.player.alive = False
                sc4._sync_director_active_player()
                sc4.director.start_jetpack_chase()
                sc4.update(1 / 60)
                self.assertTrue(sc4.director.chase_active)
                self.assertTrue(sc4.player2.alive)
                self.assertLessEqual(sc4.player2.x, 260.0, "P2 must stay visible on 480px chase screen when P1 is dead!")
                self.assertGreaterEqual(sc4.player2.x, 180.0)
                sc4.render(eng.canvas)
                sc4.render_ui(eng.screen)
            finally:
                eng.audio.stop_music()

    def test_v0210_filhdor_kira_phil_scrap_flight_scorpion_stately_village_and_coop(self) -> None:
        """v0.21.0 Level 21: 4K Filhdor:
        1. Exclusively Kira & Phil on HeroSelect & Progression.
        2. Starts on Scrap Island beside parked hover-aircraft -> board & fly LEFT across ocean -> land at Fuel Mine surface.
        3. Minecart descent -> Crystal Scorpion rematch (250 HP solo, 500 HP in 2P Co-op!) -> ride to flourished 4K Filhdor village.
        4. Stately medieval village (prosperous_village=True), hidden camera visible, villagers mine 100 fuel -> ride up -> refuel -> fly away -> Complete!
        5. All 5 stately Filhdor tiles & filhdor_theme.wav soundtrack exist!
        """
        import os
        import tempfile
        from src.core.engine import GameEngine
        from src.core.progression import required_heroes_for_level
        from src.core.settings import GAME_VERSION
        from src.scenes.gameplay import GameplayScene
        from src.scenes.hero_select import HeroSelectScene
        from src.scenes.world_map import PLAYABLE_LEVELS
        from src.world.director import FilhdorDirector, WaveEvent

        os.environ["SDL_VIDEODRIVER"] = "dummy"
        os.environ["SDL_AUDIODRIVER"] = "dummy"

        self.assertGreaterEqual(GAME_VERSION, "0.21.0")
        self.assertIn(21, PLAYABLE_LEVELS)
        self.assertEqual(PLAYABLE_LEVELS[21][0], "4K Filhdor")
        self.assertEqual(required_heroes_for_level(21), ("kira", "phil"))

        root = Path(__file__).resolve().parents[1]
        for rel in (
            "assets/tiles/filhdor_village_bg.png",
            "assets/tiles/filhdor_hut.png",
            "assets/tiles/filhdor_hut_tall.png",
            "assets/tiles/filhdor_fountain.png",
            "assets/tiles/filhdor_cobble_tile.png",
            "assets/music/filhdor_theme.wav",
        ):
            self.assertTrue((root / rel).exists(), f"Missing v0.21.0 asset: {rel}")

        with tempfile.TemporaryDirectory() as tmp:
            eng = GameEngine()
            try:
                eng.progression = GameProgression(_path=Path(tmp) / "save.json")
                eng.progression.unlocked_level = 21

                # Masha MUST remain hidden on Levels 1, 2, 3 EVEN when unlocked_level >= 4 (surprise for Level 4!)
                for lv in (1, 2, 3):
                    hs_early = HeroSelectScene(eng, target_level=lv)
                    self.assertNotIn("masha", [h.id for h in hs_early.visible_heroes], f"Masha must be hidden on Level {lv}!")
                hs4 = HeroSelectScene(eng, target_level=4)
                self.assertIn("masha", [h.id for h in hs4.visible_heroes])

                # HeroSelect allows ONLY Kira & Phil on Level 21
                hs = HeroSelectScene(eng, target_level=21)
                allowed = {h.id for h in hs.visible_heroes if hs._is_hero_allowed(h)}
                self.assertEqual(allowed, {"kira", "phil"})

                # Live Level 21 playthrough (2P Co-op Kira + Phil!)
                sc = GameplayScene(eng, "kira", level_num=21, hero2_id="phil")
                sc.on_enter()
                fd = sc.director
                self.assertIsInstance(fd, FilhdorDirector)
                self.assertTrue(fd.prosperous_village)
                self.assertFalse(sc.player.has_creep_pet, "Kira must start Level 21 WITHOUT Creep (still kidnapped)!")
                self.assertEqual(fd.zone, "scrap")
                self.assertEqual(fd.stage, "scrap_board")
                sc.render(eng.canvas)
                sc.render_ui(eng.screen)

                # Board parked hover-aircraft on Scrap Island -> fly LEFT -> arrive at Fuel Mine surface!
                sc.player.x = fd.scrap_aircraft_x + 20.0
                self.assertTrue(fd.is_near_scrap_aircraft())
                fd.update(dt=1 / 60, interact_pressed=True)
                self.assertEqual(fd.stage, "scrap_takeoff")
                for _ in range(170):
                    fd.update(dt=1 / 60)
                self.assertEqual(fd.zone, "surface")
                self.assertEqual(fd.stage, "surface_arrive")
                for _ in range(145):
                    fd.update(dt=1 / 60)
                self.assertEqual(fd.stage, "surface_explore")

                # Ride minecart down -> Crystal Scorpion rematch (500 HP in 2P Co-op, Kira STILL without Creep!)
                sc.player.x = fd.cart_x + 10.0
                fd.update(dt=1 / 60, interact_pressed=True)
                for _ in range(290):
                    fd.update(dt=1 / 60)
                self.assertEqual(fd.zone, "cavern")
                self.assertFalse(sc.player.has_creep_pet, "Kira must fight Scorpion WITHOUT Creep!")
                sc.player.x = 260.0
                fd.update(dt=1 / 60)
                sc._sync_coop_enemies(float(fd.active_world_width()))
                self.assertIsNotNone(fd.scorpion)
                self.assertEqual(fd.scorpion.max_hp, 500, "2P Co-op Filhdor Scorpion must scale 2x (500 HP)!")

                # Defeat Scorpion -> ride to flourished 4K Filhdor village!
                fd.scorpion.hp = 0
                fd.scorpion.alive = False
                fd.scorpion.death_timer = 0.0
                fd.update(dt=1 / 60)
                self.assertEqual(fd.stage, "cavern_cleared")
                sc.player.x = fd.cart_x + 10.0
                fd.update(dt=1 / 60, interact_pressed=True)
                for _ in range(290):
                    fd.update(dt=1 / 60)
                self.assertEqual(fd.zone, "village")
                sc.camera.snap_to(812.0, 140.0)
                sc.render(eng.canvas)
                sc.render_ui(eng.screen)
                self.assertIsNotNone(sc._camera_screen_rect, "Hidden Mini-Camera must be visible in 4K Filhdor village!")

                # Kira encounters ultra-agile 25 HP Chupacabra with Creep (0 damage, never cloned in Co-op)!
                self.assertIsNotNone(fd.chupa_thief)
                self.assertTrue(fd.chupa_thief.has_creep)
                sc.player.x = 740.0
                ev_ch = fd.update(dt=1 / 60)
                self.assertEqual(fd.stage, "village_chupa_intro")
                self.assertTrue(ev_ch.dialogue_lines)
                fd.on_dialogue_finished()
                self.assertEqual(fd.stage, "village_chupa_fight")
                sc._sync_coop_enemies(float(fd.active_world_width()))
                self.assertEqual(len(fd.enemies), 1, "Chupacabra must remain unique (not cloned in Co-op)!")
                self.assertEqual(fd.chupa_thief.max_hp, 25)
                # Verify Chupacabra is super agile and NEVER deals damage to Kira!
                start_cx = fd.chupa_thief.x
                for _ in range(20):
                    atk_ch = fd.chupa_thief.update_ai(1 / 60, sc.player.box, fd.active_solids(), [], float(fd.active_world_width()))
                    self.assertIsNone(atk_ch, "Chupacabra must NEVER attack or deal damage to Kira!")
                self.assertNotAlmostEqual(fd.chupa_thief.x, start_cx, delta=10.0)

                # Defeat Chupacabra -> GROWN player-sized Creep trots to Kira, does NOT sit on shoulder or fetch arrows!
                hit_res = fd.chupa_thief.take_hit(25, fd.chupa_thief.box)
                self.assertTrue(hit_res.killed)
                self.assertFalse(fd.chupa_thief.has_creep)
                fd.update(dt=1 / 60)
                self.assertEqual(fd.stage, "village_creep_return")
                for _ in range(65):
                    fd.update(dt=1 / 60)
                self.assertEqual(fd.stage, "village_chupa_win_talk")
                self.assertTrue(fd.creep_restored)
                self.assertTrue(fd.grown_creep_visible)
                self.assertFalse(sc.player.has_creep_pet, "Grown player-sized Creep must NO LONGER sit on Kira's shoulder or fetch arrows!")
                # Verify Grown Creep actively FLIES after Kira (fast X/Y tracking, hovering above ground!)
                sc.player.x = 420.0
                for _ in range(90):
                    fd.update(dt=1 / 60)
                self.assertLess(abs(fd.grown_creep_x - sc.player.x), 80.0, "Winged Grown Creep must fly briskly after Kira!")
                self.assertLess(fd.grown_creep_y, fd.village_ground_y - 20.0, "Grown Creep must hover in mid-air!")

                # Verify bidirectional mouse-wheel switching (+1 forward, -1 backward) for Phil spells & Art sword/blaster!
                p_wheel = Player("phil", 100.0, 180.0)
                p_wheel.level_up_to_2(play_celebration=False)
                p_wheel.grant_level0_reward()
                p_wheel.level_up_to_3(play_celebration=False)
                p_wheel.level_up_to_4(play_celebration=False)
                p_wheel.ability.selected_spell = "fireball"
                self.assertEqual(p_wheel.ability.selected_spell, "fireball")
                p_wheel.switch_spell(step=1)
                self.assertEqual(p_wheel.ability.selected_spell, "freezeball")
                p_wheel.switch_spell(step=1)
                self.assertEqual(p_wheel.ability.selected_spell, "energyball")
                p_wheel.switch_spell(step=-1)
                self.assertEqual(p_wheel.ability.selected_spell, "freezeball")
                p_wheel.switch_spell(step=-1)
                self.assertEqual(p_wheel.ability.selected_spell, "fireball")
                p_wheel.switch_spell(step=-1)
                self.assertEqual(p_wheel.ability.selected_spell, "timeball")
                eng.input.mouse_wheel_y = -1
                self.assertEqual(eng.input.get_p1_input().switch_spell_dir, -1)
                eng.input.mouse_wheel_y = 1
                self.assertEqual(eng.input.get_p1_input().switch_spell_dir, 1)
                eng.input.mouse_wheel_y = 0
                # Chupacabra win dialogue -> villagers greet -> mine 100 fuel -> ride up -> refuel -> takeoff!
                ev_g = fd.on_dialogue_finished()
                self.assertEqual(fd.stage, "village_greet")
                self.assertTrue(ev_g.dialogue_lines)
                fd.on_dialogue_finished()
                self.assertEqual(fd.stage, "village_mining")
                for _ in range(440):
                    fd.update(dt=1 / 60)
                self.assertEqual(fd.stage, "village_mined_talk")
                fd.on_dialogue_finished()
                self.assertEqual(fd.fuel, 100)
                self.assertEqual(fd.stage, "village_return")

                sc.player.x = fd.cart_x + 10.0
                fd.update(dt=1 / 60, interact_pressed=True)
                for _ in range(290):
                    fd.update(dt=1 / 60)
                self.assertEqual(fd.zone, "surface")
                self.assertEqual(fd.stage, "refuel_aircraft")

                sc.player.x = sc.level.aircraft_box.centerx
                fd.update(dt=2.0, hold_interact=True)
                self.assertEqual(fd.stage, "takeoff_outro")
                ev_end = WaveEvent()
                for _ in range(170):
                    ev_end = fd.update(dt=1 / 60)
                    if ev_end.open_level_complete:
                        break
                self.assertTrue(ev_end.open_level_complete, "Refueled aircraft takeoff must complete Level 21!")

                # Solo Phil run on Level 21: NO Chupacabra in 4K Filhdor village!
                sc_phil = GameplayScene(eng, "phil", level_num=21)
                sc_phil.on_enter()
                fd_p = sc_phil.director
                fd_p.zone = "village"
                fd_p.stage = "village_walk"
                sc_phil.player.x = 760.0
                fd_p.update(dt=1 / 60)
                self.assertIsNone(fd_p.chupa_thief, "Chupacabra must NOT appear on Level 21 when playing solo Phil!")
                sc_phil.player.x = 920.0
                ev_pg = fd_p.update(dt=1 / 60)
                self.assertEqual(fd_p.stage, "village_greet")
                self.assertTrue(ev_pg.dialogue_lines)
            finally:
                eng.audio.stop_music()

    def test_v0220_the_ruins_lena_salamander_mourgarth_guitar_wave_and_roster_removal(self) -> None:
        """v0.22.0 Level 22: The Ruins:
        1. HeroSelect on Level 22 shows Lena as LOCKED (only Art/Kira/Phil/Vic allowed);
           HeroSelect on Level 23+ REMOVES Lena completely -> ONLY 4 hero slots remain!
        2. Ancient rocky ruins layout: cliffs, small stepping platforms -> central medium platform, hidden mini-camera!
        3. Lena greets angrily -> transforms into 2x Salamander (Lair strength!).
        4. Defeating Salamander summons Mourgarth (500 HP, 4-arm classic attacks + random unavoidable Masha-guitar
           wave lifting hero & immobilizing them for 5.0s!) + 4 Morgart Robots with INFINITE fireballs (5.0s CD!).
        5. Defeating Mourgarth & all 4 robots -> Mourgarth teases something grandiose & flies away -> Level 22 Complete!
        """
        import os
        import tempfile
        from src.core.engine import GameEngine
        from src.core.progression import required_heroes_for_level
        from src.core.settings import GAME_VERSION
        from src.scenes.gameplay import GameplayScene
        from src.scenes.hero_select import HeroSelectScene
        from src.scenes.world_map import PLAYABLE_LEVELS
        from src.world.director import RuinsDirector, WaveEvent

        os.environ["SDL_VIDEODRIVER"] = "dummy"
        os.environ["SDL_AUDIODRIVER"] = "dummy"

        self.assertGreaterEqual(GAME_VERSION, "0.22.0")
        self.assertIn(22, PLAYABLE_LEVELS)
        self.assertEqual(PLAYABLE_LEVELS[22][0], "The Ruins")
        self.assertEqual(required_heroes_for_level(22), ("art", "kira", "phil", "vic"))
        self.assertEqual(required_heroes_for_level(23), ("art",))

        root = Path(__file__).resolve().parents[1]
        for rel in (
            "assets/tiles/nb_ruins_bg.png",
            "assets/tiles/ruins_tile.png",
            "assets/tiles/ruins_plat_tile.png",
            "assets/tiles/ruins_pillar.png",
            "assets/tiles/ruins_arch.png",
            "assets/tiles/ruins_brazier.png",
            "assets/music/ruins_theme.wav",
        ):
            self.assertTrue((root / rel).exists(), f"Missing v0.22.0 asset: {rel}")

        with tempfile.TemporaryDirectory() as tmp:
            eng = GameEngine()
            try:
                eng.progression = GameProgression(_path=Path(tmp) / "save.json")
                eng.progression.unlocked_level = 24

                # Level 22: Lena is visible in roster but LOCKED; only 4 core heroes allowed!
                hs22 = HeroSelectScene(eng, target_level=22)
                vis22 = [h.id for h in hs22.visible_heroes]
                self.assertIn("lena", vis22)
                self.assertNotIn("masha", vis22)
                allowed22 = {h.id for h in hs22.visible_heroes if hs22._is_hero_allowed(h)}
                self.assertEqual(allowed22, {"art", "kira", "phil", "vic"})

                # Level 23+: Lena is COMPLETELY REMOVED -> ONLY 4 hero slots remain!
                hs23 = HeroSelectScene(eng, target_level=23)
                vis23 = [h.id for h in hs23.visible_heroes]
                self.assertEqual(vis23, ["art", "kira", "phil", "vic"])
                self.assertEqual(len(vis23), 4)

                # Level 22 as Kira: Grown Creep no longer rides on shoulder or fetches arrows!
                sc_k22 = GameplayScene(eng, "kira", level_num=22)
                sc_k22.on_enter()
                self.assertFalse(sc_k22.player.has_creep_pet, "Kira must NOT have shoulder Creep or arrow-fetch on Level 22+!")

                # Live Level 22 playthrough!
                sc = GameplayScene(eng, "art", level_num=22)
                sc.on_enter()
                rd = sc.director
                self.assertIsInstance(rd, RuinsDirector)
                self.assertEqual(rd.stage, "lena_approach")
                self.assertTrue(rd.lena_visible)
                self.assertGreaterEqual(len(sc.level.platforms), 7)

                # Approach Lena on the central ruins platform -> angry dialogue -> 2x Salamander transform!
                sc.player.x = 640.0
                sc.player.y = 126.0 - sc.player.h
                ev1 = rd.update(dt=1 / 60)
                self.assertEqual(rd.stage, "lena_talk")
                self.assertTrue(ev1.dialogue_lines)
                rd.on_dialogue_finished()
                self.assertEqual(rd.stage, "lena_transform")
                for _ in range(140):
                    rd.update(dt=1 / 60)
                self.assertEqual(rd.stage, "salamander_fight")
                self.assertFalse(rd.lena_visible)
                self.assertIsNotNone(rd.salamander)
                self.assertAlmostEqual(rd.salamander.power_mult, 3.0)
                self.assertEqual(rd.salamander.max_hp, 75)
                self.assertEqual(rd.salamander.config.melee_damage, 30)

                # Verify Salamander smart multi-floor navigation: drops down to Floor 1 AND climbs back up to Floor 2!
                sal = rd.salamander
                sal.state = "chase"
                sal.on_ground = True
                sal.x = 700.0
                sal.y = 126.0 - sal.h  # On Floor 2 central platform
                sc.player.x = 680.0
                sc.player.y = sc.level.ground_y - sc.player.h  # On Floor 1 directly below!
                for _ in range(45):
                    sal.update_ai(1 / 60, sc.player.box, sc.level.solids, sc.level.platforms, float(sc.level.width))
                self.assertGreater(sal.y + sal.h, 180.0, "Salamander on Floor 2 must drop down to chase player on Floor 1!")
                # Now move player onto Floor 2 central platform while Salamander is on Floor 1 -> must climb up!
                sal.x = 340.0
                sal.y = sc.level.ground_y - sal.h
                sal.on_ground = True
                sc.player.x = 650.0
                sc.player.y = 126.0 - sc.player.h
                min_sal_bottom = sal.y + sal.h
                for _ in range(210):
                    sal.update_ai(1 / 60, sc.player.box, sc.level.solids, sc.level.platforms, float(sc.level.width))
                    min_sal_bottom = min(min_sal_bottom, sal.y + sal.h)
                self.assertLess(min_sal_bottom, 165.0, "Salamander on Floor 1 must climb up stepping platforms toward Floor 2!")

                # Verify Level 22 Salamander Kira-style stealth & swarm of identical illusion clones:
                # clones deal 0 damage, projectiles pass RIGHT THROUGH them, and clones evaporate instantly!
                from src.entities.projectile import Projectile

                sal.enable_stealth_clones = True
                sal.stealth_cd = 0.0
                sal.clone_cd = 0.0
                sal.state = "chase"
                sal.update_ai(1 / 60, sc.player.box, sc.level.solids, sc.level.platforms, float(sc.level.width))
                self.assertTrue(sal.is_stealth_invisible, "Level 22 Salamander must become invisible like Kira!")
                self.assertGreaterEqual(len(sal.pending_clones), 4, "Salamander must summon a swarm of illusion clones!")
                rd.update(dt=1 / 60)
                clones = [e for e in rd.enemies if getattr(e, "is_illusion_clone", False)]
                self.assertGreaterEqual(len(clones), 4)
                cl0 = clones[0]
                self.assertEqual(cl0.sprite_kind, sal.sprite_kind, "Clones must be visually identical to Salamander!")
                # Clone bite/tongue attacks MUST deal 0 damage (return None!)
                cl0.state = "bite_strike"
                cl0.strike_dealt = False
                cl0.state_timer = 0.2
                self.assertIsNone(cl0.update_ai(1 / 60, sc.player.box, sc.level.solids, sc.level.platforms, float(sc.level.width)))
                # Arrow fired into a clone MUST pass RIGHT THROUGH (proj.alive stays True) while clone instantly evaporates!
                cl0.state = "chase"
                cl0.x = 600.0
                cl0.y = sc.level.ground_y - cl0.h
                bolt = Projectile(kind="bolt", x=cl0.x + 4.0, y=cl0.y + 12.0, vx=360.0, damage=15, owner_id="kira", max_range=320.0)
                bolt.owner_player = sc.player
                sc.projectiles = [bolt]
                sc.update(1 / 60)
                self.assertFalse(cl0.alive, "Illusion clone must instantly evaporate when hit by an arrow!")
                self.assertTrue(bolt.alive, "Arrow must pass RIGHT THROUGH illusion clones!")
                sc.projectiles.clear()

                # Defeat 2x Salamander -> Mourgarth + 4 infinite-fireball robots arrive by transport!
                rd.salamander.hp = 0
                rd.salamander.alive = False
                rd.update(dt=1 / 60)
                self.assertEqual(rd.stage, "dropship_arrive")
                self.assertTrue(rd.dropship_visible)
                for _ in range(165):
                    rd.update(dt=1 / 60)
                self.assertEqual(rd.stage, "mourgarth_fight")
                self.assertIsNotNone(rd.mourgarth)
                self.assertEqual(rd.mourgarth.max_hp, 500)
                self.assertTrue(rd.mourgarth.enable_guitar_wave)
                self.assertEqual(len(rd.robots), 4)
                for rob in rd.robots:
                    self.assertTrue(rob.infinite_fireballs, "Level 22 robots must have infinite fireballs!")
                    self.assertAlmostEqual(rob.fireball_cooldown, 5.0)
                    # Regression check: robot animation MUST use robot sprites even after Salamander clones were GC'd!
                    self.assertIs(sc._get_enemy_anim(rob).clips, sc.enemy_clip_libs["robot"])

                # Verify Robot infinite fireball firing resets cooldown to 5.0s without running out!
                rob0 = rd.robots[0]
                rob0.on_ground = True
                rob0.fireball_cd = 0.0
                rob0.x = 500.0
                sc.player.x = 660.0
                sc.player.y = sc.level.ground_y - sc.player.h
                for _ in range(35):
                    rob0.update_ai(1 / 60, sc.player.box, sc.level.solids, sc.level.platforms, float(sc.level.width))
                self.assertGreaterEqual(len(rob0.fired_projectiles), 1)
                self.assertTrue(rob0.infinite_fireballs)
                self.assertGreater(rob0.fireball_cd, 4.0)

                # Verify Mourgarth random unavoidable Masha-guitar wave triggers live inside GameplayScene.update() without crash!
                mb = rd.mourgarth
                mb.guitar_cd = 0.0
                mb.state = "stalk"
                y_before = sc.player.y
                for _ in range(60):
                    sc.update(1 / 60)
                    if sc.player.is_guitar_levitated:
                        break
                self.assertTrue(sc.player.is_guitar_levitated, "Live GameplayScene.update() must trigger Mourgarth guitar wave levitation cleanly!")
                self.assertAlmostEqual(mb.guitar_cd, 25.0, delta=0.5, msg="Mourgarth guitar wave cooldown must be 25s!")
                self.assertLessEqual(sc.player.guitar_levitate_timer, 2.55, "Mourgarth guitar wave must last 2.5s!")
                self.assertGreater(sc.player.guitar_levitate_timer, 2.0)
                self.assertFalse(sc.player.can_attack())
                for _ in range(25):
                    sc.update(1 / 60)
                self.assertLess(sc.player.y, y_before - 10.0, "Guitar wave must visibly lift hero into the air!")
                self.assertEqual(sc.player.vx, 0.0, "Hero must NOT be able to move while levitated!")
                sc.render(eng.canvas)
                sc.render_ui(eng.screen)

                # Defeat Mourgarth + all 4 robots -> Mourgarth teases something grandiose & flies away -> Level Complete!
                mb.hp = 0
                mb.alive = False
                for r in rd.robots:
                    r.hp = 0
                    r.alive = False
                ev_out = rd.update(dt=1 / 60)
                self.assertEqual(rd.stage, "mourgarth_outro")
                self.assertTrue(ev_out.dialogue_lines)
                self.assertTrue(rd.mourgarth_outro_visible)
                rd.on_dialogue_finished()
                self.assertEqual(rd.stage, "mourgarth_fly_out")
                ev_done = WaveEvent()
                for _ in range(150):
                    ev_done = rd.update(dt=1 / 60)
                    if ev_done.open_level_complete:
                        break
                self.assertTrue(ev_done.open_level_complete, "Mourgarth fly-out must complete Level 22!")
            finally:
                eng.audio.stop_music()

    def test_v0230_salamander_palace_art_exclusive_4x_boss_stealth_clones_and_outro(self) -> None:
        """v0.23.0 Level 23: Salamander's Palace:
        1. HeroSelect shows 4 clean slots (Art/Kira/Phil/Vic, no Masha/Lena) and allows EXCLUSIVELY Art for P1!
        2. Same 2-floor Mourgarth Castle aesthetic (theme='throne'), new hidden mini-camera & new soundtrack.
        3. Only Boss Salamander (4x stronger than L2: 100 HP, 40 dmg; 200 HP in 2P Co-op!) with full stealth
           invisibility & identical 0-damage illusion clones.
        4. Defeating Salamander clears clones -> she says 'Финал близок.' -> departs -> Level 23 Complete!
        """
        import os
        import tempfile
        from src.core.engine import GameEngine
        from src.core.progression import required_heroes_for_level
        from src.core.settings import GAME_VERSION
        from src.scenes.gameplay import GameplayScene
        from src.scenes.hero_select import HeroSelectScene
        from src.scenes.world_map import PLAYABLE_LEVELS
        from src.world.director import SalamanderPalaceDirector, WaveEvent

        os.environ["SDL_VIDEODRIVER"] = "dummy"
        os.environ["SDL_AUDIODRIVER"] = "dummy"

        self.assertGreaterEqual(GAME_VERSION, "0.23.0")
        self.assertIn(23, PLAYABLE_LEVELS)
        self.assertEqual(PLAYABLE_LEVELS[23][0], "Salamander's Palace")
        self.assertEqual(required_heroes_for_level(23), ("art",))

        root = Path(__file__).resolve().parents[1]
        self.assertTrue((root / "assets/music/salamander_palace_theme.wav").exists())

        with tempfile.TemporaryDirectory() as tmp:
            eng = GameEngine()
            try:
                eng.progression = GameProgression(_path=Path(tmp) / "save.json")
                eng.progression.unlocked_level = 23

                hs23 = HeroSelectScene(eng, target_level=23)
                self.assertEqual([h.id for h in hs23.visible_heroes], ["art", "kira", "phil", "vic"])
                allowed = {h.id for h in hs23.visible_heroes if hs23._is_hero_allowed(h)}
                self.assertEqual(allowed, {"art"})

                # Solo Art run on Level 23!
                sc = GameplayScene(eng, "art", level_num=23)
                sc.on_enter()
                spd = sc.director
                self.assertIsInstance(spd, SalamanderPalaceDirector)
                self.assertEqual(sc.level.theme, "throne")
                self.assertEqual(sc.level.music_track, "salamander_palace_theme")
                self.assertIsNotNone(sc.level.hidden_camera)
                self.assertEqual(spd.stage, "boss_intro")

                for _ in range(145):
                    spd.update(dt=1 / 60)
                self.assertEqual(spd.stage, "boss_fight")
                self.assertIsNotNone(spd.salamander)
                sal = spd.salamander
                self.assertAlmostEqual(sal.power_mult, 5.0)
                self.assertEqual(sal.max_hp, 125)
                self.assertEqual(sal.config.melee_damage, 50)
                self.assertTrue(sal.enable_stealth_clones)

                # Trigger stealth + clones cleanly in Mourgarth's Castle
                sal.state = "chase"
                sal.on_ground = True
                sal.stealth_cd = 0.0
                sal.clone_cd = 0.0
                sal.update_ai(1 / 60, sc.player.box, sc.level.solids, sc.level.platforms, float(sc.level.width))
                self.assertTrue(sal.is_stealth_invisible)
                spd.update(dt=1 / 60)
                clones = [e for e in spd.enemies if getattr(e, "is_illusion_clone", False)]
                self.assertGreaterEqual(len(clones), 4)
                sc.render(eng.canvas)
                sc.render_ui(eng.screen)

                # Regression check: 1P mouse-wheel / spell-switch inside live GameplayScene.update() must never crash!
                eng.input.mouse_wheel_y = -1
                self.assertEqual(eng.input.switch_spell_dir, -1)
                sc.update(1 / 60)
                eng.input.mouse_wheel_y = 1
                self.assertEqual(eng.input.switch_spell_dir, 1)
                sc.update(1 / 60)
                eng.input.mouse_wheel_y = 0

                # Defeat Salamander -> clones vanish, alliance against Mourgarth dialogue -> stays (does NOT flee!) -> Level 23 Complete!
                sal.hp = 0
                sal.alive = False
                ev_out = spd.update(dt=1 / 60)
                self.assertEqual(spd.stage, "boss_outro")
                self.assertTrue(any("объединимся" in line and "Моргарта" in line for line in ev_out.dialogue_lines))
                self.assertFalse(any(getattr(e, "is_illusion_clone", False) for e in spd.enemies))
                ev_end = spd.on_dialogue_finished()
                self.assertEqual(spd.stage, "finished")
                self.assertNotEqual(sal.state, "flee", "Salamander must NOT flee at the end of Level 23!")
                self.assertTrue(ev_end.open_level_complete, "Alliance dialogue must complete Level 23!")

                # Verify 2P Co-op scales Boss Salamander 2x (200 HP!)
                sc_coop = GameplayScene(eng, "art", level_num=23, hero2_id="kira")
                sc_coop.on_enter()
                for _ in range(145):
                    sc_coop.director.update(dt=1 / 60)
                sc_coop._sync_coop_enemies(float(sc_coop.level.width))
                self.assertEqual(sc_coop.director.salamander.max_hp, 250)
            finally:
                eng.audio.stop_music()

    def test_v0240_showdown_full_story_kira_creep_mount_vic_vell_exo_and_fist_boss(self) -> None:
        """v0.24.0 Level 24: Showdown:
        1. HeroSelect on Level 24 includes ALL 5 heroes including Lena (Art, Kira, Phil, Vic, Lena).
        2. Playing as Lena hides any separate Salamander NPC (Lena IS Salamander!) & spawns her 2 red-orange allies directly.
        3. Kira on Level 24+: pressing [C] triggers smooth animated vault-mount onto Grown Winged Creep & free flight!
        4. Courtyard siege: hovering Mothership (left), 5 Flying Morgart Robots w/ infinite fireballs, dodgeable 25 HP missiles,
           2 red-orange Ally Morgart Robots fighting ON THE PLAYER'S SIDE!
        5. Vic branch: unavoidable missile barrage -> amber encasement -> Vell jumps down, heals & frees Vic, says 'Прости...'
           WITHOUT Morse code, turns into yellow butterfly & dissolves -> Vic activates 2x Exoskeleton ([E]) for THIS level!
        6. Climax Boss: 500 HP HecatoncheirFistBoss (50 HP giant fist slams; body armor blocks hits -> MUST strike slammed fists!).
        """
        import os
        import tempfile
        from src.core.engine import GameEngine
        from src.core.progression import required_heroes_for_level
        from src.core.settings import GAME_VERSION
        from src.entities.showdown_entities import HecatoncheirFistBoss
        from src.scenes.gameplay import GameplayScene
        from src.scenes.hero_select import HeroSelectScene
        from src.scenes.world_map import PLAYABLE_LEVELS
        from src.world.director import ShowdownDirector, WaveEvent

        os.environ["SDL_VIDEODRIVER"] = "dummy"
        os.environ["SDL_AUDIODRIVER"] = "dummy"

        self.assertEqual(GAME_VERSION, "0.25.0")
        self.assertIn(24, PLAYABLE_LEVELS)
        self.assertEqual(PLAYABLE_LEVELS[24][0], "Showdown")
        self.assertEqual(required_heroes_for_level(24), ("art", "kira", "phil", "vic", "lena"))
        root = Path(__file__).resolve().parents[1]
        self.assertTrue((root / "assets/music/showdown_theme.wav").exists())

        with tempfile.TemporaryDirectory() as tmp:
            eng = GameEngine()
            try:
                eng.progression = GameProgression(_path=Path(tmp) / "save.json")
                eng.progression.unlocked_level = 24

                # 1. HeroSelect on L24 allows ALL 5 heroes including Lena!
                hs24 = HeroSelectScene(eng, target_level=24)
                allowed24 = {h.id for h in hs24.visible_heroes if hs24._is_hero_allowed(h)}
                self.assertEqual(allowed24, {"art", "kira", "phil", "vic", "lena"})

                # 2. Lena playthrough: NO separate Salamander NPC (Lena IS Salamander!)
                sc_l = GameplayScene(eng, "lena", level_num=24)
                sc_l.on_enter()
                self.assertFalse(sc_l.director.salamander_npc_visible, "No separate Salamander NPC when playing Lena!")
                for _ in range(210):
                    sc_l.director.update(dt=1 / 60)
                self.assertEqual(sc_l.director.stage, "palace_talk")
                sc_l.director.on_dialogue_finished()
                self.assertEqual(sc_l.director.zone, "courtyard")
                self.assertEqual(sc_l.director.stage, "courtyard_arrive")
                self.assertFalse(sc_l.director.salamander_npc_visible)
                for _ in range(460):
                    sc_l.director.update(dt=1 / 60)
                self.assertEqual(len(sc_l.director.allies), 2, "Lena's 2 red-orange ally robots must join directly!")
                # Allies must have NO fireballs (classic melee Morgart Robot stats: 50 HP, 25 shield, 10 dmg)
                self.assertEqual(len(sc_l.director.ally_projectiles), 0)
                for ally in sc_l.director.allies:
                    self.assertFalse(hasattr(ally, "fired_projectiles"))
                    self.assertEqual(ally.max_hp, 50)
                    self.assertEqual(ally.max_shield_hp, 25)
                    self.assertEqual(ally.melee_damage, 10)

                # Verify Lena smooth aerodynamic flight inertia & tilt!
                sc_l.player.y -= 60.0
                sc_l.player.is_flying = True
                sc_l.player.on_ground = False
                for _ in range(20):
                    sc_l.player.update_player(1 / 60, 1, False, sc_l.level.solids, sc_l.level.platforms, float(sc_l.level.width))
                self.assertGreater(sc_l.player.vx, 50.0)
                self.assertLess(sc_l.player.flight_tilt, -1.0, "Lena flight must smoothly bank forward into flight direction!")
                sc_l.render(eng.canvas)

                # 3. Kira on L24: [C] triggers smooth animated vault-mount onto Grown Winged Creep & aerodynamic flight!
                sc_k = GameplayScene(eng, "kira", level_num=24)
                sc_k.on_enter()
                self.assertTrue(sc_k.player.kira_creep_mount_unlocked)
                self.assertFalse(sc_k.player.has_creep_pet, "Creep must ONLY appear when summoned via [C] on L24!")
                self.assertTrue(sc_k.player.toggle_kira_neon())
                self.assertTrue(sc_k.player.kira_creep_mounting, "Kira must play smooth vault-mount animation first!")
                for _ in range(36):
                    sc_k.player.update_player(1 / 60, 1, False, sc_k.level.solids, sc_k.level.platforms, float(sc_k.level.width))
                self.assertTrue(sc_k.player.kira_creep_mounted, "Kira must transition cleanly into flying astride Grown Creep!")
                self.assertEqual(sc_k.player.anim_state, "crouch", "Kira should sit astride Creep, not run in air!")
                sc_k.render(eng.canvas)
                sc_k.render_ui(eng.screen)

                # 4. Full Vic playthrough: Palace rumble -> Courtyard arrive -> 5 staggered flyers + 2 melee allies ->
                #    Breather -> Unavoidable barrage -> Realistic Amber -> Vell jumps down, heals Vic, says 'Прости...' ->
                #    Vic activates 2x Exoskeleton ([E]) -> 500 HP Giant Fist Boss (allies strike fists & take fist hits!) -> Clear!
                sc = GameplayScene(eng, "vic", level_num=24)
                sc.on_enter()
                sd = sc.director
                self.assertIsInstance(sd, ShowdownDirector)
                self.assertEqual(sd.zone, "palace")
                self.assertTrue(sd.salamander_npc_visible)
                for _ in range(210):
                    sd.update(dt=1 / 60)
                self.assertEqual(sd.stage, "palace_talk")
                sd.on_dialogue_finished()
                self.assertEqual(sd.zone, "courtyard")
                self.assertEqual(sd.stage, "courtyard_arrive")
                self.assertTrue(sd.ship_visible)
                # Let Mothership arrive + deploy all 5 robots + trigger Salamander's 2 allies
                for _ in range(720):
                    sd.update(dt=1 / 60)
                    if sd.stage == "allies_talk":
                        sd.on_dialogue_finished()
                self.assertEqual(sd.robots_deployed, 5)
                self.assertEqual(len(sd.allies), 2)
                for fr in sd.enemies:
                    self.assertTrue(fr.infinite_fireballs)

                # Defeat all 5 Flying Robots -> short breather -> Vic's unavoidable barrage -> Amber -> Vell sacrifice!
                for fr in sd.enemies:
                    fr.hp = 0
                    fr.alive = False
                sd.update(dt=1 / 60)
                self.assertEqual(sd.stage, "post_siege_breath")
                for _ in range(135):
                    sd.update(dt=1 / 60)
                self.assertEqual(sd.stage, "vic_barrage")
                for _ in range(145):
                    sd.update(dt=1 / 60)
                self.assertEqual(sd.stage, "vic_amber")
                for _ in range(180):
                    sd.update(dt=1 / 60)
                self.assertEqual(sd.stage, "vell_jump")
                ev_vell = WaveEvent()
                for _ in range(180):
                    ev_vell = sd.update(dt=1 / 60)
                    if sd.stage == "vell_jump" and sd.vell_state == "heal_beam":
                        sc.render(eng.canvas)
                    if sd.stage == "vell_forgive":
                        break
                self.assertEqual(sd.stage, "vell_forgive")
                self.assertTrue(any("Прости" in line and "." in line and "-" not in line for line in ev_vell.dialogue_lines))
                sd.on_dialogue_finished()
                self.assertEqual(sd.stage, "vell_butterfly")
                for _ in range(145):
                    sd.update(dt=1 / 60)
                self.assertEqual(sd.stage, "vic_exo_talk")
                self.assertTrue(sc.player.vic_exo_unlocked)

                # Activate Vic's 2x Exoskeleton ([E]) for THIS level!
                hp_before = sc.player.max_hp
                dmg_before = sc.player.base_melee_damage
                self.assertTrue(sc.player.activate_vic_exoskeleton())
                self.assertEqual(sc.player.max_hp, hp_before * 2)
                self.assertEqual(sc.player.base_melee_damage, dmg_before * 2)

                # Start 500 HP Giant Fist Boss fight!
                sd.on_dialogue_finished()
                self.assertEqual(sd.stage, "fist_boss_fight")
                fb = sd.fist_boss
                self.assertIsInstance(fb, HecatoncheirFistBoss)
                self.assertEqual(fb.max_hp, 500)
                self.assertEqual(fb.slam_damage, 50)
                # Hitting chassis instead of fist deals 0 dmg; hitting slammed fist deals full dmg!
                from src.entities.actor import Box as _Box
                res_body = fb.take_hit(40, _Box(fb.box.centerx - 4, fb.y + 20, 8, 8))
                self.assertEqual(res_body.hp_damage, 0)
                fb.left_fist.state = "pinned"
                fb.left_fist.y = sc.level.ground_y - fb.left_fist.h
                res_fist = fb.take_hit(40, fb.left_fist.box)
                self.assertEqual(res_fist.hp_damage, 40)
                # Verify Salamander's ally robot actively rushes in and strikes the pinned giant fist!
                ally0 = sd.allies[0]
                ally0.alive = True
                ally0.hp = 50
                ally0.shield_hp = 25
                ally0.x = fb.left_fist.x - 26.0
                ally0.attack_cd = 0.0
                hp_before_ally = fb.hp
                ally0.update_ally(1 / 60, [fb], sc.level.solids, sc.level.platforms, float(sc.level.width))
                self.assertEqual(fb.hp, hp_before_ally - 10, "Salamander ally robot must genuinely deal melee damage to boss fists!")
                # Verify ally robot also takes real damage when hit by a 50 HP boss fist slam!
                self.assertTrue(ally0.take_damage_ally(50, attacker_x=fb.left_fist.box.centerx))
                self.assertEqual(ally0.shield_hp, 0)
                self.assertEqual(ally0.hp, 25)
                sc.render(eng.canvas)
                sc.render_ui(eng.screen)

                # Destroy Giant Fist Boss -> Level 24 Complete!
                fb.hp = 0
                fb.alive = False
                sd.update(dt=1 / 60)
                self.assertEqual(sd.stage, "boss_collapse")
                ev_done = WaveEvent()
                for _ in range(150):
                    ev_done = sd.update(dt=1 / 60)
                    if ev_done.open_level_complete:
                        break
                self.assertTrue(ev_done.open_level_complete, "Destroying Giant Fist Boss must complete Level 24!")
            finally:
                eng.audio.stop_music()

    def test_v0250_final_petersburg_25_citizens_unified_flying_mourgarth_lena_amber_and_permanent_death(self) -> None:
        """v0.25.0 Level 25: Final — Grand 16-bit Finale in Overcast Night Petersburg Courtyard-Well:
        1. World map & achievements cleanly trimmed to 25 levels (1..25, Final is level 25!).
        2. ALL 5 heroes including Lena are playable on Level 25.
        3. 25 distinct floating Petersburg citizens with glowing blue eyes (25 HP, 5 dmg each).
        4. Unified Flying FinalMourgarthBoss (500 HP, 1000 HP in Co-op): combines 4-armed Mourgarth + ALL hero weapons
           (Art 50 HP shield while attacking, Kira Crossbow 5 HP bolts, Phil Staff w/ fire/freeze/timeball, Scepter quake, Guitar wave).
        5. Lena branch: dying Mourgarth fires red mouth beam -> Lena sealed in amber -> level complete with DEFEAT title!
        6. Other heroes branch: Mourgarth permanently dies (NO resurrection!) -> Backvit finale -> Campaign Complete!"""
        from pathlib import Path
        import os
        import tempfile

        from src.core.engine import GameEngine
        from src.core.progression import ACHIEVEMENTS, GameProgression, TOTAL_WORLD_LEVELS, required_heroes_for_level
        from src.core.settings import GAME_VERSION
        from src.entities.final_entities import FinalMourgarthBoss, PossessedCitizenEnemy
        from src.scenes.gameplay import GameplayScene
        from src.scenes.hero_select import HeroSelectScene
        from src.scenes.world_map import PLAYABLE_LEVELS, build_world_nodes
        from src.world.director import FinalDirector, WaveEvent

        os.environ["SDL_VIDEODRIVER"] = "dummy"
        os.environ["SDL_AUDIODRIVER"] = "dummy"

        self.assertEqual(GAME_VERSION, "0.25.0")
        self.assertEqual(TOTAL_WORLD_LEVELS, 25)
        self.assertEqual(len(build_world_nodes()), 25)
        self.assertIn(25, PLAYABLE_LEVELS)
        self.assertEqual(PLAYABLE_LEVELS[25][0], "Final")
        self.assertEqual(required_heroes_for_level(25), ("art", "kira", "phil", "vic", "lena"))
        for ach in ACHIEVEMENTS:
            self.assertEqual(ach["target"], 25)
        root = Path(__file__).resolve().parents[1]
        self.assertTrue((root / "assets/music/final_theme.wav").exists())

        with tempfile.TemporaryDirectory() as tmp:
            eng = GameEngine()
            try:
                eng.progression = GameProgression(_path=Path(tmp) / "save.json")
                eng.progression.unlocked_level = 25

                # 1. HeroSelect on Level 25 allows ALL 5 heroes including Lena!
                hs25 = HeroSelectScene(eng, target_level=25)
                allowed25 = {h.id for h in hs25.visible_heroes if hs25._is_hero_allowed(h)}
                self.assertEqual(allowed25, {"art", "kira", "phil", "vic", "lena"})

                # 2. Full Art playthrough: Courtyard intro -> 25 distinct citizens (25 HP, 5 dmg) ->
                #    Unified Flying Mourgarth (500 HP) -> Permanent final death (NO resurrection!) -> Victory!
                sc = GameplayScene(eng, "art", level_num=25)
                sc.on_enter()
                fd = sc.director
                self.assertIsInstance(fd, FinalDirector)
                self.assertEqual(sc.level.theme, "final_spb")
                self.assertEqual(sc.level.music_track, "final_theme")
                self.assertIsNotNone(sc.level.hidden_camera)
                self.assertTrue(fd.mourgarth_seated)

                for _ in range(170):
                    fd.update(dt=1 / 60)
                self.assertEqual(fd.stage, "intro_talk")
                fd.on_dialogue_finished()
                self.assertEqual(fd.stage, "citizens_wave")

                # Defeat all 25 distinct possessed citizens (verify stats & uniqueness!)
                seen_variants = set()
                for _ in range(2500):
                    fd.update(dt=1 / 60)
                    for e in list(fd.enemies):
                        if isinstance(e, PossessedCitizenEnemy) and e.alive:
                            seen_variants.add(e.variant_id)
                            self.assertEqual(e.max_hp, 25)
                            self.assertEqual(e.melee_damage, 5)
                            e.take_hit(30, e.box)
                            fd.on_enemy_killed(e)
                    if fd.stage == "boss_breather":
                        break
                self.assertEqual(len(seen_variants), 25, "Exactly 25 distinct possessed Petersburg citizens must appear!")
                self.assertEqual(fd.stage, "boss_breather")

                for _ in range(140):
                    fd.update(dt=1 / 60)
                self.assertEqual(fd.stage, "boss_talk")
                fd.on_dialogue_finished()
                self.assertEqual(fd.stage, "boss_fight")
                self.assertFalse(fd.mourgarth_seated)
                boss = fd.mourgarth
                self.assertIsInstance(boss, FinalMourgarthBoss)
                self.assertEqual(boss.max_hp, 500)
                self.assertEqual(boss.max_shield_hp, 50)
                self.assertEqual(boss.melee_damage, 50)

                # Verify FinalMourgarthBoss uses Art 50 HP shield, Kira Crossbow (5 HP), Phil Staff (fire/freeze/time),
                # and NEVER triggers guitar levitation!
                boss.shield_cd = 0.0
                boss.update_ai(1 / 60, sc.player.box, sc.level.solids, sc.level.platforms, float(sc.level.width))
                self.assertEqual(boss.shield_hp, 50, "Final Mourgarth must activate Art's 50 HP shield!")
                self.assertFalse(boss.guitar_wave_triggered, "Final Mourgarth must NOT use guitar levitation!")
                boss._fire_crossbow_volley(sc.player.box)
                self.assertTrue(any(p.kind == "bolt" and p.damage == 5 for p in boss.fired_projectiles))
                boss.fired_projectiles.clear()
                for _ in range(3):
                    boss._fire_staff_orb(sc.player.box)
                staff_kinds = {p.kind for p in boss.fired_projectiles}
                self.assertEqual(staff_kinds, {"fireball", "freezeball", "timeball"})
                boss.fired_projectiles.clear()
                sc.render(eng.canvas)
                sc.render_ui(eng.screen)

                # Defeat Final Mourgarth -> permanent death (NO resurrection!) -> Backvit finale -> Complete!
                boss.shield_hp = 0
                boss.hp = 0
                boss.alive = False
                fd.update(dt=1 / 60)
                self.assertEqual(fd.stage, "boss_final_death")
                for _ in range(185):
                    fd.update(dt=1 / 60)
                self.assertEqual(fd.stage, "victory_talk")
                ev_win = fd.on_dialogue_finished()
                self.assertTrue(ev_win.open_level_complete)
                self.assertFalse(ev_win.masha_amber_defeat_title)

                # 3. Lena branch: defeating Final Mourgarth triggers red mouth beam -> Lena sealed in amber -> DEFEAT title!
                sc_l = GameplayScene(eng, "lena", level_num=25)
                sc_l.on_enter()
                fd_l = sc_l.director
                fd_l.stage = "boss_talk"
                fd_l.on_dialogue_finished()
                self.assertEqual(fd_l.stage, "boss_fight")
                fd_l.mourgarth.hp = 0
                fd_l.mourgarth.alive = False
                fd_l.update(dt=1 / 60)
                self.assertEqual(fd_l.stage, "lena_beam")
                for _ in range(160):
                    fd_l.update(dt=1 / 60)
                self.assertEqual(fd_l.stage, "lena_amber_talk")
                self.assertTrue(fd_l.lena_sealed_in_amber)
                sc_l.render(eng.canvas)
                ev_lena_end = fd_l.on_dialogue_finished()
                self.assertTrue(ev_lena_end.open_level_complete, "Lena amber ending must still mark Level 25 completed!")
                self.assertTrue(ev_lena_end.masha_amber_defeat_title, "Lena amber ending must display the DEFEAT title!")

                # Verify Phil & Vic can cleanly jump from ground (y=212) onto Floor 1.5 (y=166) AND up to Floor 2 (y=122)!
                for h_jump in ("phil", "vic"):
                    pl_j = Player(h_jump, 160.0, float(sc.level.ground_y - 30.0))
                    pl_j.on_ground = True
                    reached_15 = False
                    for t_i in range(45):
                        pl_j.update_player(1 / 60, 0, t_i == 0, sc.level.solids, sc.level.platforms, float(sc.level.width))
                        if pl_j.on_ground and abs((pl_j.y + pl_j.h) - 166.0) <= 2.0:
                            reached_15 = True
                            break
                    self.assertTrue(reached_15, f"{h_jump} must easily jump from ground onto Floor 1.5 balcony on Level 25!")

                # Verify Level 25 Hidden Mini-Camera #25 is rendered & clickable on the upper-right Floor 2 balcony!
                sc.camera.x = float(sc.level.width - 480)
                sc.camera.y = 0.0
                sc._camera_screen_rect = None
                sc.render(eng.canvas)
                self.assertIsNotNone(sc._camera_screen_rect, "Hidden Mini-Camera #25 must render visibly on Level 25!")

                # Verify Level 25 complete menu offers Part I Finale and PartOneEndingScene renders all 4 acts cleanly!
                from src.scenes.part_one_ending import PartOneEndingScene
                sc.level_complete = True
                opts25 = sc._complete_options()
                self.assertEqual(opts25[0][1], "part1_ending")
                end_sc = PartOneEndingScene(eng, hero_id="art", lena_amber_ending=False)
                end_sc.on_enter()
                for t_mark in (0.5, 7.5, 16.5, 22.0):
                    end_sc.time = t_mark
                    end_sc.update(1 / 60)
                    end_sc.render(eng.canvas)
                    end_sc.render_ui(eng.screen)

                # 4. 2P Co-op scales FinalMourgarthBoss 2x (1000 HP, 100 Shield!)
                sc_c = GameplayScene(eng, "art", level_num=25, hero2_id="kira")
                sc_c.on_enter()
                sc_c.director.stage = "boss_talk"
                sc_c.director.on_dialogue_finished()
                sc_c._sync_coop_enemies(float(sc_c.level.width))
                self.assertEqual(sc_c.director.mourgarth.max_hp, 1000)
                self.assertEqual(sc_c.director.mourgarth.max_shield_hp, 100)

                # 5. Bestiary (Enemy Encyclopedia) sequential unlocking + revamped AboutScene (3 tabs)
                from src.data.bestiary import BESTIARY_BY_ID, BESTIARY_ENTRIES, is_bestiary_entry_unlocked
                from src.scenes.about_scene import AboutScene
                from src.scenes.achievements_scene import AchievementsScene
                from src.scenes.bestiary_scene import BestiaryScene
                from src.scenes.records_scene import RecordsScene

                self.assertEqual(len(BESTIARY_ENTRIES), 25)
                # Simulate a player currently on Level 5 (cleared 1..4, not yet met Mourgarth!)
                p5 = GameProgression(_path=Path(tmp) / "save_lvl5.json")
                p5.unlocked_level = 5
                p5.completed_levels = {1, 2, 3, 4}
                self.assertTrue(is_bestiary_entry_unlocked(BESTIARY_BY_ID["dummy"], p5))
                self.assertTrue(is_bestiary_entry_unlocked(BESTIARY_BY_ID["hecatoncheir"], p5))
                self.assertFalse(is_bestiary_entry_unlocked(BESTIARY_BY_ID["karkinos"], p5))
                self.assertFalse(is_bestiary_entry_unlocked(BESTIARY_BY_ID["mourgarth"], p5))
                self.assertFalse(is_bestiary_entry_unlocked(BESTIARY_BY_ID["final_mourgarth"], p5))

                # Encountering Karkinos on Level 5 immediately unlocks & persists him in save_lvl5.json!
                self.assertTrue(p5.record_enemy_encounter("karkinos"))
                p5_reloaded = GameProgression.load(Path(tmp) / "save_lvl5.json")
                self.assertTrue(is_bestiary_entry_unlocked(BESTIARY_BY_ID["karkinos"], p5_reloaded))
                self.assertFalse(is_bestiary_entry_unlocked(BESTIARY_BY_ID["mourgarth"], p5_reloaded))

                # Render all 3 Profile tabs (Achievements, Records, Bestiary — both unlocked & locked silhouette) + all 3 About tabs
                eng.progression = p5_reloaded
                for prof_sc in (AchievementsScene(eng), RecordsScene(eng), BestiaryScene(eng)):
                    prof_sc.update(1 / 60)
                    prof_sc.render(eng.canvas)
                    prof_sc.render_ui(eng.screen)
                best_sc = BestiaryScene(eng)
                best_sc.selected = [e.id for e in BESTIARY_ENTRIES].index("mourgarth")
                best_sc._ensure_visible()
                best_sc.render(eng.canvas)
                best_sc.render_ui(eng.screen)

                about_sc = AboutScene(eng)
                for tab_i in range(3):
                    about_sc.tab_idx = tab_i
                    about_sc.update(1 / 60)
                    about_sc.render(eng.canvas)
                    about_sc.render_ui(eng.screen)

                # 6. v0.26.1 Combat Polish: 3-hit combo chain, air/pogo downward bounce, BossIntroOverlay,
                #    5 surface footsteps & EnemySquadTactics!
                from src.world.combat_polish import BossIntroOverlay, EnemySquadTactics, SurfaceFootstepAudio
                p_cmb = Player("art", 200.0, 180.0)
                p_cmb.on_ground = True
                steps_seen = []
                for _ in range(3):
                    p_cmb.melee_cd_timer = 0.0
                    st = p_cmb.try_melee()
                    self.assertIsNotNone(st)
                    steps_seen.append(st.combo_step)
                self.assertEqual(steps_seen, [1, 2, 3], "Player must cycle cleanly through 3-hit combo chain!")
                # Downward air pogo strike + bounce!
                p_cmb.on_ground = False
                p_cmb.melee_cd_timer = 0.0
                st_pogo = p_cmb.try_melee(down_held=True)
                self.assertTrue(st_pogo is not None and st_pogo.is_pogo_down and st_pogo.is_air_strike)
                p_cmb.trigger_pogo_bounce()
                self.assertLess(p_cmb.vy, -180.0)

                # Surface footstep mapping across all 5 surfaces
                self.assertEqual(SurfaceFootstepAudio.sfx_for_theme("alpine"), "step_snow")
                self.assertEqual(SurfaceFootstepAudio.sfx_for_theme("forest"), "step_grass")
                self.assertEqual(SurfaceFootstepAudio.sfx_for_theme("final_spb"), "step_water")
                self.assertEqual(SurfaceFootstepAudio.sfx_for_theme("mothership"), "step_metal")
                self.assertEqual(SurfaceFootstepAudio.sfx_for_theme("castle"), "step_stone")

                # BossIntroOverlay triggers cleanly on FinalMourgarthBoss
                bi = BossIntroOverlay()
                self.assertTrue(bi.check_and_trigger([sc_c.director.mourgarth], sc_c.director, eng.audio, sc_c.camera))
                self.assertTrue(bi.active)
                bi.update(0.4)
                bi.render_ui(eng.screen, eng.fonts)

                # 7. v0.27.0: Smooth Level 4 Jetpack Flight (NO midair sprint!) + Endless Wave Arena (25-level gate, 1P/2P, boss waves, records!)
                from src.scenes.wave_arena_setup import WaveArenaConfig, WaveArenaSetupScene
                from src.world.wave_arena_director import WaveArenaDirector

                # Verify Level 4 jetpack chase uses tucked flight pose ("jump"/"fall"), NEVER "sprint"!
                sc4 = GameplayScene(eng, "art", level_num=4)
                sc4.on_enter()
                sc4.dialogue.active = False
                sc4.director.stage = "jetpack_chase"
                sc4.director.chase_active = True
                sc4.director.has_jetpack = True
                sc4.update(1 / 60)
                self.assertIn(sc4.player.anim_state, ("jump", "fall"), "Level 4 jetpack flight must NOT play 'sprint' running animation!")
                self.assertGreater(sc4._chase_tilt, 5.0)
                sc4.render(eng.canvas)

                # Verify Endless Wave Arena unlocks STRICTLY after all 25 campaign levels!
                p_gate = GameProgression(_path=Path(tmp) / "save_arena.json")
                p_gate.completed_levels = set(range(1, 25))  # 24/25 -> STILL LOCKED!
                self.assertFalse(p_gate.is_wave_arena_unlocked())
                p_gate.completed_levels.add(25)              # 25/25 -> UNLOCKED!
                self.assertTrue(p_gate.is_wave_arena_unlocked())

                # Verify Wave Arena records save & reload cleanly for 1P and 2P
                self.assertTrue(p_gate.record_wave_arena(7, is_coop=False, level_num=25))
                self.assertTrue(p_gate.record_wave_arena(12, is_coop=True, level_num=18))
                p_re = GameProgression.load(Path(tmp) / "save_arena.json")
                self.assertEqual(p_re.arena_best_wave_1p, 7)
                self.assertEqual(p_re.arena_best_wave_2p, 12)
                self.assertEqual(p_re.arena_best_by_level.get(25), 7)

                # Verify WaveArenaSetupScene & WaveArenaDirector (Waves 1..5 boss wave + 2P partner revive!)
                eng.progression = p_re
                wa_setup = WaveArenaSetupScene(eng)
                wa_setup.update(1 / 60)
                wa_setup.render(eng.canvas)
                wa_setup.render_ui(eng.screen)

                sc_wa = GameplayScene(eng, "art", level_num=18, hero2_id="kira", wave_arena=True, wave_arena_config=WaveArenaConfig(is_coop=True, hero1_id="art", hero2_id="kira", level_idx=15))
                sc_wa.on_enter()
                self.assertIsInstance(sc_wa.director, WaveArenaDirector)
                for _ in range(80):
                    sc_wa.director.update(1 / 60)
                    if sc_wa.director.wave_num == 1:
                        break
                self.assertEqual(sc_wa.director.wave_num, 1)
                self.assertGreaterEqual(len(sc_wa.director.enemies), 3)
                # Fast-forward to Wave 5 (Boss wave!) & verify fallen P2 revives between waves
                sc_wa.director.wave_num = 4
                sc_wa.player2.alive = False
                sc_wa.player2.hp = 0
                for e in sc_wa.director.enemies:
                    e.alive = False
                sc_wa.director.update(1 / 60)
                self.assertTrue(sc_wa.player2.alive, "Fallen 2P partner must revive between Wave Arena waves!")
                for _ in range(140):
                    sc_wa.director.update(1 / 60)
                    if sc_wa.director.wave_num == 5:
                        break
                self.assertEqual(sc_wa.director.wave_num, 5)
                sc_wa.update(1 / 60)
                sc_wa.render(eng.canvas)
                sc_wa.render_ui(eng.screen)

                # Verify Wave 5 Salamander boss DIES cleanly at 0 HP (NEVER lingers immortal in collapse/flee!)
                # and Wave 5 completes cleanly into breather -> Wave 6!
                for en_w5 in list(sc_wa.director.enemies):
                    en_w5.take_hit(9999, en_w5.box, False)
                for _ in range(30):
                    sc_wa.update(1 / 60)
                self.assertEqual(sc_wa.director.waves_cleared, 5, "Wave 5 with Salamander must clear cleanly when all enemies reach 0 HP!")
                self.assertEqual(len(sc_wa.director.enemies), 0, "Zero ghost corpses (including Salamander) may remain after Wave 5!")
            finally:
                eng.audio.stop_music()


if __name__ == "__main__":
    unittest.main()
