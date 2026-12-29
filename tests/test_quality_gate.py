"""Automated crash-prevention quality gate for Heroes of Envel.

Runs automatically via `python -m unittest discover -s tests -v`:
1. Strict AST undefined-name linter across `main.py` and every module under `src/`.
2. Sound effect integrity check: every SFX name referenced in code exists in `assets/sfx/`.
3. Full live end-to-end playthrough across MainMenu, WorldMap, HeroSelect, and ALL 5 levels
   (exercising real update/render/render_ui loops, mid-air enemy jumps, projectiles, bosses,
   dialogues, pauses, defeats, and level completions without touching the user's real save.json).
"""

from __future__ import annotations

import ast
import builtins
import os
import re
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

BUILTIN_NAMES = set(dir(builtins)) | {"__name__", "__file__", "__doc__", "__annotations__"}


def _collect_top_level_names(body: list[ast.stmt]) -> set[str]:
    names: set[str] = set()
    for st in body:
        if isinstance(st, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            names.add(st.name)
        elif isinstance(st, (ast.Import, ast.ImportFrom)):
            for alias in st.names:
                names.add(alias.asname or alias.name.split(".")[0])
        elif isinstance(st, (ast.Assign, ast.AnnAssign)):
            targets = st.targets if isinstance(st, ast.Assign) else [st.target]
            for t in targets:
                for sub in ast.walk(t):
                    if isinstance(sub, ast.Name) and isinstance(sub.ctx, ast.Store):
                        names.add(sub.id)
    return names


def _collect_function_locals(nodes: list[ast.stmt], scope: set[str]) -> None:
    """Recursively collects all locally bound names/imports inside a function (excluding nested defs' internals)."""
    for st in nodes:
        if isinstance(st, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            scope.add(st.name)
            continue
        if isinstance(st, (ast.Import, ast.ImportFrom)):
            for alias in st.names:
                scope.add(alias.asname or alias.name.split(".")[0])
            continue
        if isinstance(st, (ast.If, ast.For, ast.AsyncFor, ast.While, ast.With, ast.AsyncWith, ast.Try)):
            if isinstance(st, (ast.For, ast.AsyncFor)):
                for sub in ast.walk(st.target):
                    if isinstance(sub, ast.Name) and isinstance(sub.ctx, ast.Store):
                        scope.add(sub.id)
            elif isinstance(st, (ast.With, ast.AsyncWith)):
                for item in st.items:
                    if item.optional_vars is not None:
                        for sub in ast.walk(item.optional_vars):
                            if isinstance(sub, ast.Name) and isinstance(sub.ctx, ast.Store):
                                scope.add(sub.id)
            _collect_function_locals(getattr(st, "body", []), scope)
            _collect_function_locals(getattr(st, "orelse", []), scope)
            _collect_function_locals(getattr(st, "finalbody", []), scope)
            for handler in getattr(st, "handlers", []):
                if handler.name:
                    scope.add(handler.name)
                _collect_function_locals(handler.body, scope)
            continue
        for sub in ast.walk(st):
            if isinstance(sub, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                continue
            if isinstance(sub, ast.Name) and isinstance(sub.ctx, ast.Store):
                scope.add(sub.id)
            elif isinstance(sub, ast.ExceptHandler) and sub.name:
                scope.add(sub.name)


def _lint_undefined_names(path: Path) -> list[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    errors: list[str] = []
    top_names = BUILTIN_NAMES | _collect_top_level_names(tree.body)

    def check_func(fn: ast.FunctionDef | ast.AsyncFunctionDef, enclosing: set[str]) -> None:
        local = set(enclosing)
        for a in fn.args.posonlyargs + fn.args.args + fn.args.kwonlyargs:
            local.add(a.arg)
        if fn.args.vararg:
            local.add(fn.args.vararg.arg)
        if fn.args.kwarg:
            local.add(fn.args.kwarg.arg)
        _collect_function_locals(fn.body, local)

        def visit(node: ast.AST, scope: set[str]) -> None:
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                check_func(node, scope)
                return
            if isinstance(node, ast.AnnAssign):
                if node.value is not None:
                    visit(node.value, scope)
                return
            if isinstance(node, ast.Lambda):
                lscope = set(scope) | {a.arg for a in node.args.args}
                visit(node.body, lscope)
                return
            if isinstance(node, (ast.ListComp, ast.SetComp, ast.GeneratorExp, ast.DictComp)):
                cscope = set(scope)
                for gen in node.generators:
                    visit(gen.iter, cscope)
                    for sub in ast.walk(gen.target):
                        if isinstance(sub, ast.Name) and isinstance(sub.ctx, ast.Store):
                            cscope.add(sub.id)
                    for cond in gen.ifs:
                        visit(cond, cscope)
                if isinstance(node, ast.DictComp):
                    visit(node.key, cscope)
                    visit(node.value, cscope)
                else:
                    visit(node.elt, cscope)
                return
            if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Load):
                if node.id not in scope:
                    errors.append(f"{path.relative_to(ROOT)}:{node.lineno} undefined name {node.id!r} in {fn.name}()")
                return
            for child in ast.iter_child_nodes(node):
                visit(child, scope)

        for st in fn.body:
            visit(st, local)

    for st in tree.body:
        if isinstance(st, (ast.FunctionDef, ast.AsyncFunctionDef)):
            check_func(st, top_names)
        elif isinstance(st, ast.ClassDef):
            for cst in st.body:
                if isinstance(cst, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    check_func(cst, top_names)
    return errors


class TestQualityGate(unittest.TestCase):
    def test_static_ast_no_undefined_names(self) -> None:
        """Catches NameError typos (like accidental copy-paste inside properties) before runtime."""
        files = [ROOT / "main.py", *sorted((ROOT / "src").rglob("*.py"))]
        all_errors: list[str] = []
        for f in files:
            all_errors.extend(_lint_undefined_names(f))
        self.assertEqual(all_errors, [], "Undefined names found:\n" + "\n".join(all_errors))

    def test_all_referenced_sfx_files_exist(self) -> None:
        """Every hardcoded SFX played by code must exist in assets/sfx/*.wav."""
        sfx_dir = ROOT / "assets" / "sfx"
        available = {p.stem for p in sfx_dir.glob("*.wav")}
        pat = re.compile(r"""(?:audio\.play|pending_sfx\.append)\(\s*["']([a-z0-9_]+)["']""")
        missing: list[str] = []
        for f in sorted((ROOT / "src").rglob("*.py")):
            text = f.read_text(encoding="utf-8")
            for m in pat.finditer(text):
                name = m.group(1)
                if name not in available:
                    missing.append(f"{f.relative_to(ROOT)}: missing sfx {name!r}")
        self.assertEqual(missing, [], "Missing SFX files:\n" + "\n".join(missing))

    def test_live_full_playthrough_all_5_levels_and_menus(self) -> None:
        """Plays through MainMenu, WorldMap, HeroSelect, and ALL 5 levels with full update + render + UI!"""
        os.environ["SDL_VIDEODRIVER"] = "dummy"
        os.environ["SDL_AUDIODRIVER"] = "dummy"
        import pygame

        from src.core.engine import GameEngine
        from src.core.progression import GameProgression
        from src.entities.projectile import Projectile
        from src.scenes.gameplay import GameplayScene
        from src.scenes.hero_select import HeroSelectScene
        from src.scenes.main_menu import MainMenuScene
        from src.scenes.world_map import WorldMapScene

        eng = GameEngine()
        try:
            with tempfile.TemporaryDirectory() as tmp:
                eng.progression = GameProgression(_path=Path(tmp) / "save.json")
                eng.progression.unlocked_level = 6
                eng.progression.completed_levels = {1, 2, 3, 4, 5}
                eng.progression.art_sword_unlocked = True
                eng.progression.phil_freezeball_unlocked = True
                eng.progression.hero_levels.update({"art": 2, "kira": 2, "phil": 2, "vic": 2, "masha": 1})

                def step(scene, frames: int = 1) -> None:
                    for _ in range(frames):
                        scene.update(1 / 60)
                        scene.render(eng.canvas)
                        pygame.transform.scale(eng.canvas, eng.screen.get_size(), eng.screen)
                        scene.render_ui(eng.screen)

                # 1. Menus & World Map
                for sc in (
                    MainMenuScene(eng),
                    WorldMapScene(eng, focus_level=5),
                    HeroSelectScene(eng, target_level=4),
                    HeroSelectScene(eng, target_level=5),
                ):
                    sc.on_enter()
                    eng.input.begin_frame()
                    step(sc, 4)

                # 2. Levels 1, 2, 3 quick live combat + render smoke
                for lvl_num, hero in ((1, "art"), (2, "phil"), (3, "kira")):
                    sc = GameplayScene(eng, hero, level_num=lvl_num)
                    sc.on_enter()
                    for i in range(45):
                        eng.input.begin_frame()
                        if sc.dialogue.active and i % 3 == 0:
                            eng.input.keys_pressed.add(pygame.K_RETURN)
                        if i % 8 == 0:
                            eng.input.keys_pressed.add(pygame.K_j)
                            eng.input.keys_pressed.add(pygame.K_k)
                        if i % 15 < 5:
                            eng.input.keys_down.add(pygame.K_s)
                        else:
                            eng.input.keys_down.discard(pygame.K_s)
                        step(sc, 1)

                # 3. Level 4 (Castle): flyers hit by bolts/fireballs + Boss Hecatoncheir + Jetpack Chase + Backvit outro!
                sc4 = GameplayScene(eng, "masha", level_num=4)
                sc4.on_enter()
                target = sc4.director.enemies[0]
                for proj in (
                    Projectile(kind="bolt", x=target.box.centerx, y=target.box.centery, vx=285, damage=5, owner_id="kira"),
                    Projectile(kind="fireball", x=target.box.centerx, y=target.box.centery, vx=195, damage=10, owner_id="phil", clears_slow=True),
                ):
                    sc4.projectiles.append(proj)
                    eng.input.begin_frame()
                    step(sc4, 1)
                sc4.director.start_jetpack_chase()
                for i in range(90):
                    eng.input.begin_frame()
                    eng.input.keys_down.clear()
                    eng.input.keys_down.add(pygame.K_w if i % 20 < 10 else pygame.K_s)
                    if i % 5 == 0:
                        eng.input.keys_pressed.add(pygame.K_j)
                    sc4.director.obstacles.clear()
                    if sc4.director.boss and sc4.director.boss.alive:
                        sc4.player.y = sc4.director.boss.y + 20.0
                    step(sc4, 1)

                # 4. Level 5 (The living quarter):
                #    MUST verify MorgartRobot actually leaps mid-air while _sync_anims() & render() run!
                sc5 = GameplayScene(eng, "vic", level_num=5)
                sc5.on_enter()
                sc5.player.x = 60.0
                sc5.player.y = 204.0 - sc5.player.h
                saw_robot_mid_jump = False
                for _ in range(360):
                    eng.input.begin_frame()
                    step(sc5, 1)
                    if any(getattr(e, "_jump", {}).get("active", False) for e in sc5.director.enemies):
                        saw_robot_mid_jump = True
                        # Keep rendering several more frames while robot is mid-air!
                        step(sc5, 25)
                        break
                self.assertTrue(saw_robot_mid_jump, "MorgartRobot must actively leap across gaps on Level 5!")

                # Kill both robots -> Vic Lv.3 -> Creep glides gently w/ key -> Boss Karkinos full fight!
                for e in sc5.director.enemies:
                    e.hp = 0
                    e.alive = False
                for _ in range(420):
                    eng.input.begin_frame()
                    step(sc5, 1)
                    if sc5.director.stage == "gate_locked":
                        break
                self.assertEqual(sc5.director.stage, "gate_locked")
                self.assertEqual(sc5.player.hero_level, 3)

                sc5.player.x = sc5.level.gate_box.left - 20
                sc5.player.y = sc5.level.ground_y - sc5.player.h
                eng.input.begin_frame()
                eng.input.keys_pressed.add(pygame.K_e)
                step(sc5, 1)
                self.assertEqual(sc5.director.stage, "boss")

                # Hit Karkinos with bolt, freezeball, fireball, and melee until he falls into the abyss!
                boss = sc5.director.karkinos
                for proj in (
                    Projectile(kind="bolt", x=boss.claw_x + 12, y=boss.claw_y + 12, vx=285, damage=5, owner_id="kira"),
                    Projectile(kind="freezeball", x=boss.claw_x + 12, y=boss.claw_y + 12, vx=195, damage=10, owner_id="phil", slow_factor=0.5, slow_duration=5.0),
                    Projectile(kind="fireball", x=boss.claw_x + 12, y=boss.claw_y + 12, vx=195, damage=10, owner_id="vic", clears_slow=True),
                ):
                    sc5.projectiles.append(proj)
                    eng.input.begin_frame()
                    step(sc5, 1)
                boss.take_hit(500, boss.claw_box)
                for i in range(220):
                    eng.input.begin_frame()
                    if sc5.dialogue.active and i % 3 == 0:
                        eng.input.keys_pressed.add(pygame.K_RETURN)
                    step(sc5, 1)
                    if sc5.level_complete:
                        break
                self.assertTrue(sc5.level_complete)

                # 5. Level 6 (The shop): ZombieVeggie combat + Art Lv.3 Blaster + Walk-In Shop + Shop UI + Kira Style!
                sc6 = GameplayScene(eng, "art", level_num=6, shop_monsters=True)
                sc6.on_enter()
                for i in range(60):
                    eng.input.begin_frame()
                    if sc6.dialogue.active and i % 3 == 0:
                        eng.input.keys_pressed.add(pygame.K_RETURN)
                    if i % 8 == 0:
                        eng.input.keys_pressed.add(pygame.K_j)
                    step(sc6, 1)
                sc6_peace = GameplayScene(eng, "kira", level_num=6, shop_monsters=False)
                sc6_peace.on_enter()
                eng.progression.add_coins(120)
                # Walk straight up to Kira's in-world display stand & press [E] to buy directly on the map!
                kira_stand = next(s for s in sc6_peace.level.shop_stands if s.item_id == "kira_style")
                sc6_peace.player.x = float(kira_stand.centerx - sc6_peace.player.w * 0.5)
                eng.input.begin_frame()
                step(sc6_peace, 2)
                eng.input.begin_frame()
                eng.input.keys_pressed.add(pygame.K_e)
                step(sc6_peace, 2)
                self.assertTrue(eng.progression.has_upgrade("kira_style"))
                # Also verify empty future-expansion stand handles [E] safely without crash!
                empty_stand = next(s for s in sc6_peace.level.shop_stands if s.item_id is None)
                sc6_peace.player.x = float(empty_stand.centerx - sc6_peace.player.w * 0.5)
                eng.input.begin_frame()
                eng.input.keys_pressed.add(pygame.K_e)
                step(sc6_peace, 2)
                # Test Ctrl hood & C neon render live!
                eng.input.begin_frame()
                eng.input.keys_pressed.add(pygame.K_LCTRL)
                eng.input.keys_pressed.add(pygame.K_c)
                step(sc6_peace, 15)
                self.assertTrue(sc6_peace.player.kira_hood_on)
                self.assertTrue(sc6_peace.player.kira_neon_on)

                # 6. Level 7 (The bridge): PiggyBankBoss + Phil Lv.3 Energyball + dropped Mini-Camera + 100-coin Toll Gate!
                sc7 = GameplayScene(eng, "phil", level_num=7)
                sc7.on_enter()
                sc7.player.x = 1310.0
                for _ in range(10):
                    eng.input.begin_frame()
                    step(sc7, 1)
                self.assertEqual(sc7.director.stage, "boss")
                sc7.director.piggy.take_hit(300, sc7.director.piggy.box)
                for _ in range(25):
                    eng.input.begin_frame()
                    step(sc7, 1)
                self.assertEqual(sc7.director.stage, "pay_gate")
                self.assertEqual(sc7.player.hero_level, 3)
                self.assertTrue(sc7.director.camera_dropped)
                # Collect the 101 physical coins dropped by the defeated Piggy Bank!
                for _ in range(105):
                    eng.input.begin_frame()
                    step(sc7, 1)
                for coin in list(sc7.coin_drops):
                    sc7.player.x = coin.x
                    eng.input.begin_frame()
                    step(sc7, 3)
                self.assertEqual(len(sc7.coin_drops), 0)
                # Fire Phil's new Lv.3 Energyball & pay 100 coins at the bridge toll gate!
                sc7.player.x = float(sc7.level.bridge_gate_box.left - 30.0)
                eng.input.begin_frame()
                eng.input.keys_pressed.add(pygame.K_k)
                eng.input.keys_pressed.add(pygame.K_e)
                step(sc7, 6)
                self.assertTrue(sc7.director.gate_open)
                sc7.player.x = 1775.0
                eng.input.begin_frame()
                step(sc7, 110)
                self.assertTrue(sc7.level_complete)

                # 7. Level 8 (Forest glade): Kira standing-still bolt drops & sticks at screen edge -> Creep returns +1 bolt!
                eng.progression.kira_creep_pet = True
                sc8 = GameplayScene(eng, "kira", level_num=8)
                sc8.on_enter()
                sc8.player.x = 60.0
                sc8.player.y = 212.0 - sc8.player.h
                start_bolts = sc8.player.ability.total_ammo
                eng.input.begin_frame()
                eng.input.keys_pressed.add(pygame.K_k)
                step(sc8, 1)
                self.assertEqual(sc8.player.ability.total_ammo, start_bolts - 1)
                saw_stuck = False
                saw_creep_fly = False
                for _ in range(380):
                    eng.input.begin_frame()
                    step(sc8, 1)
                    if sc8.stuck_bolts:
                        saw_stuck = True
                        # Bolt must stick near screen edge (~180..235px from Kira)!
                        self.assertLessEqual(abs(sc8.stuck_bolts[0].x - sc8.player.x), 245.0)
                    if sc8.creep_fetcher.is_flying:
                        saw_creep_fly = True
                    if saw_stuck and sc8.player.ability.total_ammo == start_bolts:
                        break
                self.assertTrue(saw_stuck, "Kira's missed bolt MUST drop & stick into the ground at screen edge!")
                self.assertTrue(saw_creep_fly, "Creep MUST fly off Kira's shoulder to retrieve the stuck bolt!")
                self.assertEqual(sc8.player.ability.total_ammo, start_bolts, "Creep MUST restore +1 bolt to Kira!")
                # Climb Vine #1 up to Tier 2 & render realistic climbing animation!
                sc8.player.x = sc8.level.vines[0].x - sc8.player.w * 0.5
                sc8.player.y = sc8.level.vines[0].bottom_y - sc8.player.h
                eng.input.begin_frame()
                eng.input.keys_down.add(pygame.K_w)
                eng.input.keys_pressed.add(pygame.K_w)
                step(sc8, 25)
                eng.input.keys_down.clear()
                # Defeat Vell -> '...' dialogue -> flee -> Carnivorous Tree grab -> 2 Morgart Robots -> Unmasked Morse!
                sc8.director.vell.take_hit(120, sc8.director.vell.box)
                for i in range(40):
                    eng.input.begin_frame()
                    if sc8.dialogue.active and i % 3 == 0:
                        eng.input.keys_pressed.add(pygame.K_RETURN)
                    step(sc8, 1)
                sc8.player.x = 1350.0
                sc8.player.y = 212.0 - sc8.player.h
                step(sc8, 15)
                if sc8.director.tree is not None and sc8.director.tree.alive:
                    sc8.director.tree.take_hit(80, sc8.director.tree.box)
                step(sc8, 10)
                self.assertEqual(sc8.director.stage, "rescue_robots")
                sc8.player.x = 2000.0
                sc8.player.y = 212.0 - sc8.player.h
                step(sc8, 6)
                for r in sc8.director.robots:
                    r.take_hit(200, r.box, attacker_can_crit_weak_spot=False)
                for i in range(170):
                    eng.input.begin_frame()
                    if sc8.dialogue.active and i % 3 == 0:
                        eng.input.keys_pressed.add(pygame.K_RETURN)
                    step(sc8, 1)
                    if sc8.director.stage == "walk_exit":
                        sc8.player.x = 2425.0
                    if sc8.level_complete:
                        break
                self.assertTrue(sc8.level_complete)

                # 8. Level 9 (The ravine): 25 Cyber-Bees, 24 chaotic colored pillars, Green/Blue/Red triggers & Kira Lv.3!
                sc9 = GameplayScene(eng, "kira", level_num=9)
                sc9.on_enter()
                step(sc9, 15)
                for b in sc9.director.enemies:
                    b.take_hit(1, b.box)
                step(sc9, 10)
                self.assertEqual(sc9.director.stage, "pillars")
                # Step onto a Green, Blue, and Red pillar live while rendering!
                for col_name in ("green", "blue", "red"):
                    p = next(pp for pp in sc9.director.pillars if pp.mark == col_name)
                    sc9.player.x = p.x + 8.0
                    sc9.player.y = p.y - sc9.player.h
                    sc9.player.on_ground = True
                    sc9.camera.x = max(0.0, p.x - 200.0)
                    step(sc9, 12)
                for b in sc9.director.enemies:
                    b.take_hit(1, b.box)
                sc9.player.x = 2260.0
                sc9.player.y = sc9.level.ground_y - sc9.player.h
                for _ in range(285):
                    eng.input.begin_frame()
                    step(sc9, 1)
                    if sc9.level_complete:
                        break
                self.assertTrue(sc9.level_complete)
                self.assertEqual(sc9.player.hero_level, 3)

                # 9. Level 10 (Unknown location): Pandora walk -> glitch fall -> cosmic void -> Art sword theft & return!
                eng.progression.unlock_hero_reward("art")
                eng.progression.set_hero_level("art", 3)
                sc10 = GameplayScene(eng, "art", level_num=10)
                sc10.on_enter()
                self.assertTrue(sc10.player.has_reward_sword)
                sc10.player.x = 305.0
                for _ in range(210):
                    eng.input.begin_frame()
                    step(sc10, 1)
                    if sc10.director.stage == "chupa_intro":
                        break
                self.assertTrue(sc10.director.in_void)
                self.assertEqual(sc10.director.stage, "chupa_intro")
                self.assertFalse(sc10.player.has_reward_sword, "Art must visibly lose his sword during the chase!")
                self.assertTrue(sc10.director.chupa.has_stolen_sword)
                # Advance Chupacabra intro dialogue -> enter moving collapsing-platform chase!
                for _ in range(20):
                    eng.input.begin_frame()
                    if sc10.dialogue.active:
                        eng.input.keys_pressed.add(pygame.K_RETURN)
                    step(sc10, 1)
                    if sc10.director.stage == "chase":
                        break
                self.assertEqual(sc10.director.stage, "chase")
                # Step onto a collapsing cosmic platform live while rendering!
                vp0 = sc10.director.void_platforms[0]
                sc10.player.x = vp0.x + 8.0
                sc10.player.y = vp0.y - sc10.player.h
                sc10.player.on_ground = True
                step(sc10, 14)
                self.assertEqual(vp0.state, "shaking")
                # Catch Chupacabra on the far-right platform -> sword returned + apology + flee + slow upward float!
                sc10.player.x = 2255.0
                sc10.player.y = sc10.level.ground_y - sc10.player.h
                sc10.player.on_ground = True
                for i in range(470):
                    eng.input.begin_frame()
                    if sc10.dialogue.active and i % 3 == 0:
                        eng.input.keys_pressed.add(pygame.K_RETURN)
                    step(sc10, 1)
                    if sc10.level_complete:
                        break
                self.assertTrue(sc10.player.has_reward_sword, "Art must get his sword back upon catching Chupacabra!")
                self.assertTrue(sc10.level_complete)

                # 10. Level 11 (The hidden village — Vic exclusive!): Withered forest -> Portal -> Avatar Village ->
                #     King + Castle Feast + Forest Pearl -> Vic Lv.4 Repair Bridge -> Vell Butterfly & 4 Robots!
                eng.progression.set_hero_level("vic", 3)
                sc11 = GameplayScene(eng, "vic", level_num=11)
                sc11.on_enter()
                # Dismiss Backvit intro
                for _ in range(15):
                    eng.input.begin_frame()
                    if sc11.dialogue.active:
                        eng.input.keys_pressed.add(pygame.K_RETURN)
                    step(sc11, 1)
                # Walk to Vell & Stone Portal -> enter Avatar Treehouse Village!
                sc11.player.x = 380.0
                step(sc11, 6)
                self.assertTrue(sc11.director.portal_opened)
                sc11.player.x = sc11.level.portal_forest_box.centerx - sc11.player.w * 0.5
                eng.input.begin_frame()
                eng.input.keys_pressed.add(pygame.K_e)
                step(sc11, 4)
                self.assertEqual(sc11.director.zone, "village")
                # Meet King, walk to Castle feast, receive Forest Pearl!
                sc11.player.x = 1140.0
                for i in range(30):
                    eng.input.begin_frame()
                    if sc11.dialogue.active and i % 3 == 0:
                        eng.input.keys_pressed.add(pygame.K_RETURN)
                    step(sc11, 1)
                sc11.director.king.x = 1846.0
                sc11.director.king.state = "at_table"
                sc11.player.x = 1720.0
                for i in range(240):
                    eng.input.begin_frame()
                    if sc11.dialogue.active and i % 3 == 0:
                        eng.input.keys_pressed.add(pygame.K_RETURN)
                    step(sc11, 1)
                    if sc11.director.stage == "village_return":
                        break
                self.assertTrue(sc11.director.pearl.active)
                # Return through village portal -> Forest -> 1st robot -> Vic Lv.4 -> repair bridge -> 4 robots -> win!
                sc11.player.x = 92.0
                eng.input.begin_frame()
                eng.input.keys_pressed.add(pygame.K_e)
                step(sc11, 4)
                self.assertEqual(sc11.director.zone, "forest")
                sc11.player.x = 985.0
                step(sc11, 4)
                self.assertEqual(sc11.director.stage, "robot1")
                sc11.director.enemies[0].take_hit(200, sc11.director.enemies[0].box, attacker_can_crit_weak_spot=True)
                step(sc11, 6)
                self.assertEqual(sc11.player.hero_level, 4)
                self.assertTrue(sc11.player.can_repair)
                sc11.player.x = 1165.0
                for _ in range(135):
                    eng.input.begin_frame()
                    eng.input.keys_down.add(pygame.K_e)
                    step(sc11, 1)
                    if not sc11.level.forest_bridge.broken:
                        break
                eng.input.keys_down.clear()
                self.assertFalse(sc11.level.forest_bridge.broken)
                sc11.player.x = 1385.0
                for i in range(95):
                    eng.input.begin_frame()
                    if sc11.dialogue.active and i % 3 == 0:
                        eng.input.keys_pressed.add(pygame.K_RETURN)
                    step(sc11, 1)
                    if sc11.director.stage == "robots_4":
                        break
                self.assertEqual(sc11.director.stage, "robots_4")
                self.assertTrue(sc11.director.vell.is_butterfly)
                for r in sc11.director.enemies:
                    r.take_hit(200, r.box, attacker_can_crit_weak_spot=True)
                step(sc11, 8)
                sc11.player.x = 2345.0
                step(sc11, 110)
                self.assertTrue(sc11.level_complete)

                # 11. Level 12 (Level editor): Petrifying Tentacle Boss (250 HP) + Backvit teleport -> Cosmic Editor Room!
                sc12 = GameplayScene(eng, "art", level_num=12, difficulty="medium")
                sc12.on_enter()
                sc12.player.x = 400.0
                step(sc12, 8)
                self.assertEqual(sc12.director.stage, "boss_fight")
                # Verify live petrification render & boss defeat -> Backvit teleport -> cosmic editor room!
                sc12.player.apply_petrify(0.3)
                step(sc12, 8)
                sc12.director.stalker.take_hit(300, sc12.director.stalker.box, attacker_can_crit_weak_spot=False)
                for i in range(40):
                    eng.input.begin_frame()
                    if sc12.dialogue.active and i % 3 == 0:
                        eng.input.keys_pressed.add(pygame.K_RETURN)
                    step(sc12, 1)
                    if sc12.director.stage == "editor_room":
                        break
                self.assertEqual(sc12.director.zone, "editor")
                self.assertEqual(sc12.director.stage, "editor_room")
                sc12.director.room_timer = 0.05
                for i in range(155):
                    eng.input.begin_frame()
                    if sc12.dialogue.active and i % 3 == 0:
                        eng.input.keys_pressed.add(pygame.K_RETURN)
                    step(sc12, 1)
                    if sc12.level_complete:
                        break
                self.assertTrue(sc12.level_complete)

                # 12. Level 13 (Throne room): 2 floors, 500 HP 4-armed Mourgarth, Phase 2 cables, Phase 3 4 robots!
                sc13 = GameplayScene(eng, "art", level_num=13, difficulty="easy")
                sc13.on_enter()
                for i in range(40):
                    eng.input.begin_frame()
                    if sc13.dialogue.active and i % 3 == 0:
                        eng.input.keys_pressed.add(pygame.K_RETURN)
                    step(sc13, 1)
                    if sc13.director.stage == "boss_fight":
                        break
                self.assertEqual(sc13.director.stage, "boss_fight")
                # Trigger Phase 2 (<300 HP) -> immortal floor cables!
                sc13.director.mourgarth.take_hit(220, sc13.director.mourgarth.box, attacker_can_crit_weak_spot=False)
                step(sc13, 8)
                self.assertTrue(sc13.director.mourgarth.phase2_triggered)
                self.assertEqual(len(sc13.director.cables), 3)
                # Trigger Phase 3 (<200 HP) -> 4 MorgartRobots!
                sc13.director.mourgarth.take_hit(110, sc13.director.mourgarth.box, attacker_can_crit_weak_spot=False)
                step(sc13, 8)
                self.assertTrue(sc13.director.mourgarth.phase3_triggered)
                # Defeat Mourgarth -> Level 13 stays active until all 4 MorgartRobots are also defeated!
                sc13.director.mourgarth.take_hit(300, sc13.director.mourgarth.box, attacker_can_crit_weak_spot=False)
                step(sc13, 6)
                self.assertFalse(sc13.level_complete)
                for e in sc13.director.enemies:
                    e.hp = 0
                    e.alive = False
                for i in range(155):
                    eng.input.begin_frame()
                    if sc13.dialogue.active and i % 3 == 0:
                        eng.input.keys_pressed.add(pygame.K_RETURN)
                    step(sc13, 1)
                    if sc13.level_complete:
                        break
                self.assertTrue(sc13.level_complete)

                # 13. Level 14 (Moukgarth's lair): live render of Armed Mourgarth + Masha amber ending + Lower Old Vault!
                sc14m = GameplayScene(eng, "masha", level_num=14, difficulty="easy")
                sc14m.on_enter()
                step(sc14m, 4)
                sc14m.director.mourgarth.take_hit(260, sc14m.director.mourgarth.box, attacker_can_crit_weak_spot=False)
                for i in range(280):
                    eng.input.begin_frame()
                    if sc14m.dialogue.active and i % 3 == 0:
                        eng.input.keys_pressed.add(pygame.K_RETURN)
                    step(sc14m, 1)
                    if sc14m.level_complete:
                        break
                self.assertTrue(sc14m.level_complete)
                self.assertTrue(sc14m.complete_show_defeat_title)

                # 14. Level 15 (Communication tower): live render with Lena Lv.3 + TV-Monster boss!
                sc15 = GameplayScene(eng, "lena", level_num=15, difficulty="easy")
                sc15.on_enter()
                step(sc15, 6)
                sc15.player.x = 880.0
                sc15.player.y = 410.0
                sc15.camera.snap_to(sc15.player.x, sc15.player.y)
                step(sc15, 6)
                self.assertIsNotNone(sc15.director.boss)

                # 15. Level 16 (Fuel mine): live render across Surface, Crystal Cavern w/ Scorpion, and Underground Miner Village!
                sc16 = GameplayScene(eng, "art", level_num=16, difficulty="easy")
                sc16.on_enter()
                step(sc16, 4)
                sc16.director.zone = "cavern"
                sc16.director.stage = "cavern_explore"
                sc16.player.x = 340.0
                sc16.player.y = 186.0
                sc16.camera.snap_to(sc16.player.x, sc16.player.y)
                step(sc16, 6)
                self.assertIsNotNone(sc16.director.scorpion)
                sc16.director.zone = "village"
                sc16.director.stage = "village_walk"
                sc16.director.enemies = []
                sc16.player.x = 460.0
                sc16.camera.snap_to(sc16.player.x, sc16.player.y)
                step(sc16, 4)
        finally:
            pygame.quit()


if __name__ == "__main__":
    unittest.main()
