"""Reachability analyzer: for every level & hero, simulate the REAL player physics (jumps, sprint-jumps,
double-jump, air control) from every standing spot and BFS over platform surfaces. Reports platforms / ledges
a hero can never stand on. Uses a temp copy of the save; writes nothing."""
import os, sys, shutil, tempfile
os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"
from pathlib import Path
import pygame
from src.core.engine import GameEngine
from src.core.settings import SAVE_PATH
from src.core.progression import GameProgression
from src.scenes.gameplay import GameplayScene
from src.scenes.hero_select import HeroSelectScene

TMP = Path(tempfile.mkdtemp()) / "save_copy.json"
if SAVE_PATH.exists():
    shutil.copy(SAVE_PATH, TMP)
eng = GameEngine()
eng.progression = GameProgression.load(TMP)
eng.progression.save = lambda: None

DT = 1 / 60


def surfaces(solids, platforms):
    out = []
    for s in solids:
        if s.w >= 10 and s.y > 24:
            out.append((s.x, s.x + s.w, s.y, "solid"))
    for p in platforms:
        if p.w >= 10:
            out.append((p.x, p.x + p.w, p.y, "plat"))
    return out


def surface_of(player, surfs):
    b = player.box
    best = None
    for i, (x0, x1, y, _) in enumerate(surfs):
        if abs(b.bottom - y) <= 1.5 and b.right > x0 + 3 and b.left < x1 - 3:
            best = i
    return best


def analyze(level, hero):
    sc = GameplayScene(eng, hero_id=hero, level_num=level, difficulty="easy")
    d = sc.director
    solids = list(d.active_solids()) if hasattr(d, "active_solids") else list(sc.level.solids)
    plats = list(d.active_platforms()) if hasattr(d, "active_platforms") else list(sc.level.platforms)
    ww = float(d.active_world_width()) if hasattr(d, "active_world_width") else float(sc.level.width)
    surfs = surfaces(solids, plats)
    if not surfs:
        return None, None
    p = sc.player
    p.x, p.y = sc.level.spawn_x, 0
    # find start surface: drop spawn onto world
    for _ in range(240):
        p.update_player(DT, 0, False, solids, plats, ww)
    start = surface_of(p, surfs)
    if start is None:
        return "no-start", surfs
    reach = {start}
    frontier = [start]
    while frontier:
        si = frontier.pop()
        x0, x1, y, _ = surfs[si]
        xs = list(range(int(x0) + 4, int(x1) - 4, 12)) + [int(x0) + 2, int(x1) - 2 - int(p.w)]
        for sx in xs:
            for dirx in (-1, 0, 1):
                for sprint in (False, True):
                    for dj in (None, 14, 28):
                        p.x, p.y = float(sx), y - p.h
                        p.vx = p.vy = 0.0
                        p.on_ground = True
                        for fr in range(110):
                            jump = fr == 0 or (dj is not None and fr == dj)
                            if fr > 4 and dirx == 0 and not jump and fr % 7:
                                pass
                            p.update_player(DT, dirx, jump, solids, plats, ww, sprint_held=sprint)
                            if fr > 6 and p.on_ground:
                                ni = surface_of(p, surfs)
                                if ni is not None and ni not in reach:
                                    reach.add(ni)
                                    frontier.append(ni)
                        # also pure walk-off
                    p.x, p.y = float(sx), y - p.h
                    p.vx = p.vy = 0.0
                    p.on_ground = True
                    for fr in range(120):
                        p.update_player(DT, dirx, False, solids, plats, ww, sprint_held=sprint)
                        if fr > 6 and p.on_ground:
                            ni = surface_of(p, surfs)
                            if ni is not None and ni not in reach:
                                reach.add(ni)
                                frontier.append(ni)
    unreachable = [surfs[i] for i in range(len(surfs)) if i not in reach]
    return unreachable, surfs


if __name__ == "__main__":
    levels = range(1, 26) if len(sys.argv) < 2 or sys.argv[1] == "all" else [int(x) for x in sys.argv[1].split(",")]
    for lv in levels:
        hs = HeroSelectScene(eng, target_level=lv)
        heroes = [h.id for h in hs.visible_heroes if hs._is_hero_allowed(h)]
        for hero in heroes:
            try:
                un, surfs = analyze(lv, hero)
            except Exception as e:
                print(f"L{lv:02d} {hero}: ANALYZER ERROR {e!r}", flush=True)
                continue
            if un is None:
                print(f"L{lv:02d} {hero}: (no static geometry)", flush=True)
            elif un == "no-start":
                print(f"L{lv:02d} {hero}: could not find spawn surface", flush=True)
            elif not un:
                print(f"L{lv:02d} {hero}: all {len(surfs)} surfaces reachable", flush=True)
            else:
                desc = ", ".join(f"[{int(a)}..{int(b)} @y={int(y)} {k}]" for a, b, y, k in un[:8])
                print(f"L{lv:02d} {hero}: UNREACHABLE {len(un)}/{len(surfs)}: {desc}", flush=True)
