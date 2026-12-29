"""Playthrough bot: plays every level like a player (keyboard injection) on a TEMP COPY of the save.
Detects crashes, stuck story stages, unwinnable levels. Never touches the real save.json."""
import os, sys, shutil, tempfile, traceback, random, time
os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"
import pygame
from pathlib import Path
from src.core.engine import GameEngine
from src.core.settings import SAVE_PATH, UI_WIDTH, UI_HEIGHT
from src.core.progression import GameProgression
from src.scenes.gameplay import GameplayScene
from src.scenes.hero_select import HeroSelectScene

TMP = Path(tempfile.mkdtemp()) / "save_copy.json"
if SAVE_PATH.exists():
    shutil.copy(SAVE_PATH, TMP)
eng = GameEngine()
eng.progression = GameProgression.load(TMP)   # temp copy only
eng.progression._path = TMP
eng.progression.save = lambda: None            # never write anything
random.seed(11)

BUDGET_S = float(sys.argv[2]) if len(sys.argv) > 2 else 120.0
STUCK_S = 40.0
K = pygame


def allowed_heroes(level):
    hs = HeroSelectScene(eng, target_level=level)
    return [h.id for h in hs.visible_heroes if hs._is_hero_allowed(h)]


def pick_hero(level):
    ok = allowed_heroes(level)
    for pref in ("phil", "vic", "art", "kira", "lena", "masha"):
        if pref in ok:
            return pref, ok
    return (ok[0] if ok else "art"), ok


def world_width(sc):
    d = sc.director
    try:
        return float(d.active_world_width())
    except Exception:
        return float(sc.level.width)


def press(keys):
    for k in keys:
        eng.input.keys_pressed.add(k)
        eng.input.keys_down.add(k)


def play(level, hero, hero2=None):
    sc = GameplayScene(eng, hero_id=hero, level_num=level, difficulty="easy", hero2_id=hero2)
    eng.set_scene(sc, instant=True)
    inp = eng.input
    stages = []
    last_stage = None
    stage_since = 0.0
    t = 0.0
    dt = 1 / 60
    frame = 0
    direction = 1
    last_x = sc.player.x
    blocked = 0
    info = {"level": level, "hero": hero + ("+" + hero2 if hero2 else ""), "result": "", "stages": stages, "t": 0.0, "deaths": [], "ignored": set()}
    engage = {}      # id(enemy) -> (start_t, hp_at_start)
    ignore_until = {}
    safe_pos = (sc.player.x, sc.player.y)
    try:
        while t < BUDGET_S:
            inp.begin_frame()
            inp.keys_down.clear()
            p = sc.player
            for pl in (p, sc.player2):
                if pl is not None and pl.alive:
                    pl.hp = pl.max_hp           # god mode: we test progression, not difficulty
            if sc.level_complete:
                info["result"] = "COMPLETED"
                break
            if p.alive and p.on_ground and frame % 10 == 0:
                safe_pos = (p.x, p.y)
            if not p.alive and sc.player2 is None:
                # bot fell in water/pit: log it, respawn on last safe ground and keep going
                info["deaths"].append((round(t, 1), round(p.x), round(p.y)))
                if len(info["deaths"]) > 12:
                    info["result"] = "DIED 12+ times (bot cannot avoid hazard) last at x=%.0f y=%.0f" % (p.x, p.y)
                    break
                p.alive = True
                p.hp = p.max_hp
                p.x, p.y = safe_pos[0] - 40 * direction, safe_pos[1] - 4
                p.vx = p.vy = 0.0
                direction *= -1
            keys_p = []
            if sc.dialogue.active:
                if frame % 18 == 0:
                    keys_p.append(K.K_RETURN)
            elif sc.choice_prompt is not None:
                if frame % 30 == 0:
                    keys_p.append(K.K_RETURN)
            else:
                d = sc.director
                enemies = []
                for e in getattr(d, "enemies", []):
                    if not (getattr(e, "alive", False) and hasattr(e, "box")):
                        continue
                    if ignore_until.get(id(e), 0.0) > t:
                        continue
                    st = engage.get(id(e))
                    hp_now = getattr(e, "hp", 0)
                    if st is None:
                        engage[id(e)] = (t, hp_now)
                    elif t - st[0] > 14.0:
                        if hp_now >= st[1]:
                            ignore_until[id(e)] = t + 40.0
                            info["ignored"].add(type(e).__name__)
                        engage[id(e)] = (t, hp_now)
                        continue
                    enemies.append(e)
                ww = world_width(sc)
                tx = None
                if enemies:
                    en = min(enemies, key=lambda e: abs(e.box.centerx - p.box.centerx))
                    tx = en.box.centerx
                    if abs(tx - p.box.centerx) < 40 and abs(en.box.centery - p.box.centery) < 50 and frame % 9 == 0:
                        keys_p.append(K.K_j)
                    if frame % 40 == 0:
                        keys_p.append(K.K_k)
                    if en.box.centery < p.box.centery - 24 and frame % 25 == 0:
                        keys_p.append(K.K_SPACE)
                else:
                    if p.box.centerx > ww - 60:
                        direction = -1
                    elif p.box.centerx < 60:
                        direction = 1
                    tx = p.box.centerx + direction * 200
                if tx is not None:
                    if tx > p.box.centerx + 6:
                        inp.keys_down.add(K.K_d)
                    elif tx < p.box.centerx - 6:
                        inp.keys_down.add(K.K_a)
                # progress interactions: tap + hold E
                if frame % 12 < 6:
                    inp.keys_down.add(K.K_e)
                if frame % 12 == 0:
                    keys_p.append(K.K_e)
                # blocked => jump (and flip patrol direction sometimes)
                if abs(p.x - last_x) < 0.4 and (K.K_d in inp.keys_down or K.K_a in inp.keys_down):
                    blocked += 1
                else:
                    blocked = 0
                if blocked > 14 and frame % 6 == 0:
                    keys_p.append(K.K_SPACE)
                if blocked > 120:
                    direction *= -1
                    blocked = 0
                last_x = p.x
                if frame % 70 == 0:
                    keys_p.append(K.K_SPACE)
            press(keys_p)
            sc.update(dt)
            if frame % 120 == 0:
                sc.render(eng.canvas)
                pygame.transform.scale(eng.canvas, (UI_WIDTH, UI_HEIGHT), eng.screen)
                sc.render_ui(eng.screen)
            stg = getattr(sc.director, "stage", None)
            zone = getattr(sc.director, "zone", None)
            key = (zone, stg)
            if key != last_stage:
                stages.append((round(t, 1), zone, stg))
                last_stage = key
                stage_since = t
            if t - stage_since > STUCK_S and not sc.level_complete:
                info["result"] = f"STUCK in zone={zone} stage={stg} for {STUCK_S:.0f}s at x={p.x:.0f},y={p.y:.0f}"
                break
            t += dt
            frame += 1
        else:
            info["result"] = f"NOT FINISHED in {BUDGET_S:.0f}s (last stage {last_stage})"
    except Exception:
        info["result"] = "CRASH\n" + traceback.format_exc(limit=5)
    info["t"] = round(t, 1)
    return info


if __name__ == "__main__":
    which = sys.argv[1] if len(sys.argv) > 1 else "all"
    levels = range(1, 26) if which == "all" else [int(x) for x in which.split(",")]
    for lv in levels:
        hero, ok = pick_hero(lv)
        r = play(lv, hero)
        print(f"L{lv:02d} [{r['hero']}] t={r['t']}s -> {r['result']}", flush=True)
        print("     stages:", r["stages"][-6:], flush=True)
        if r["deaths"]:
            print("     hazard deaths (t,x,y):", r["deaths"][:6], flush=True)
        if r["ignored"]:
            print("     enemies bot could not damage in 14s:", sorted(r["ignored"]), flush=True)
