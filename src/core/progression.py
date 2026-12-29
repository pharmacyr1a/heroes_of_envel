"""Version-safe persistent player progression stored in %APPDATA%/Heroes of Envel/save.json."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, Optional, Set

from src.core.settings import DIFFICULTY_MAP, GAME_VERSION, LEGACY_SAVE_PATH, SAVE_PATH

TOTAL_WORLD_LEVELS = 25
SAVE_SCHEMA_VERSION = 2

# Maximum achievable level per hero as of v0.16.0 (Vic Lv.4 L11; Art Lv.4 L16; Phil Lv.4 L13; Kira Lv.4 L15; Masha Lv.2 L4; Lena Lv.3 L15!)
HERO_MAX_LEVELS: Dict[str, int] = {
    "art": 4,
    "kira": 4,
    "phil": 4,
    "vic": 4,
    "masha": 2,
    "lena": 3,
}


def required_heroes_for_level(level_num: int) -> tuple[str, ...]:
    """Returns all playable heroes available on `level_num` — EVERY one must clear it to unlock `level_num + 1`!"""
    if level_num == 2:
        return ("art", "kira", "phil")  # Vic is story-locked on Level 2 (Sewers)
    if level_num == 4:
        return ("art", "kira", "phil", "vic", "masha")  # Masha joins on Level 4 (Castle)
    if level_num == 11:
        return ("vic",)  # Level 11 (The hidden village) is exclusive to Vic!
    if level_num == 14:
        return ("art", "kira", "phil", "vic", "masha")  # Masha returns on Level 14 (Moukgarth's lair)!
    if level_num == 15:
        return ("art", "kira", "phil", "vic", "lena")  # v0.15.0: Lena replaces Masha starting at Level 15!
    if level_num == 16:
        return ("art", "phil")  # v0.16.0: Level 16 (Fuel mine) is exclusively Art and Phil!
    if level_num == 17:
        return ("art", "kira", "phil", "vic", "lena")  # Level 17 (The edge of the map) — Kira included so Chupacabra kidnaps Creep!
    if level_num == 18:
        return ("art", "kira")  # v0.18.0: Level 18 (Petersburg) — EXCLUSIVELY Kira and Art!
    if level_num == 19:
        return ("art", "lena")  # v0.19.0: Level 19 (Comeback Morgarth) — EXCLUSIVELY Lena and Art!
    if level_num == 20:
        return ("vic",)  # v0.20.0: Level 20 (Mothership) — EXCLUSIVELY Vic (uses Vic's Repair ability on Chupacabra's exoskeleton)!
    if level_num == 21:
        return ("kira", "phil")  # v0.21.0: Level 21 (4K Filhdor) — EXCLUSIVELY Kira and Phil!
    if level_num == 22:
        return ("art", "kira", "phil", "vic")  # v0.22.0: Level 22 (The Ruins) — all 4 core heroes (Lena unavailable!)
    if level_num == 23:
        return ("art",)  # v0.23.0: Level 23 (Salamander's Palace) — EXCLUSIVELY Art!
    if level_num == 24:
        return ("art", "kira", "phil", "vic", "lena")  # v0.24.0: Level 24 (Showdown) — ALL heroes including Lena!
    if level_num == 25:
        return ("art", "kira", "phil", "vic", "lena")  # v0.25.0: Level 25 (Final) — ALL 5 heroes including Lena!
    if level_num > 25:
        return ("art", "kira", "phil", "vic")
    return ("art", "kira", "phil", "vic")


def expected_first_play_hero_level(level_num: int, hero_id: str) -> int:
    """Story-accurate starting level for a hero's FIRST playthrough of `level_num` (fallback for older saves)."""
    if hero_id == "lena":
        return 3
    if hero_id == "masha":
        return 1 if level_num <= 4 else 2
    if level_num <= 3:
        return 1
    if level_num <= 5:
        return 2
    if level_num == 6:
        return 3 if hero_id == "vic" else 2
    if level_num == 7:
        return 3 if hero_id in ("vic", "art") else 2
    if level_num <= 9:
        return 3 if hero_id in ("vic", "art", "phil") else 2
    if level_num <= 11:
        return 3
    if level_num >= 17 and hero_id == "art":
        return 4  # Art reaches Lv.4 (double jump) on Level 16
    if level_num >= 16 and hero_id == "kira":
        return 4  # Kira reaches Lv.4 at the end of Level 15
    if level_num >= 14 and hero_id == "phil":
        return 4  # Phil reaches Lv.4 at the end of Level 13
    return 4 if hero_id == "vic" else 3

# Shop upgrades (100 coins each, persisted forever!)
SHOP_ITEMS: tuple[dict, ...] = (
    {
        "id": "art_speed",
        "hero_id": "art",
        "name": "Сапоги ускорения (Арт)",
        "desc": "+10% к скорости передвижения Арта навсегда.",
        "cost": 100,
    },
    {
        "id": "kira_style",
        "hero_id": "kira",
        "name": "Неон и капюшон (Кира)",
        "desc": "[Ctrl] надеть/снять капюшон (с анимацией), [C] салатовая неон-подсветка!",
        "cost": 100,
    },
    {
        "id": "phil_extra_spells",
        "hero_id": "phil",
        "name": "Кристалл стихий (Филл)",
        "desc": "+1 фаерболл и +1 фризболл на каждый уровень.",
        "cost": 100,
    },
    {
        "id": "vic_extra_fireball",
        "hero_id": "vic",
        "name": "Огненный модуль (Вик)",
        "desc": "+1 дополнительный фаерболл на каждый уровень.",
        "cost": 100,
    },
)

# Persistent Achievements (v0.13.0 — easily extensible!)
ACHIEVEMENTS: tuple[dict, ...] = (
    {
        "id": "all_cameras",
        "title": "Охотник за камерами",
        "desc": "Найди все скрытые мини-камеры (кликни курсором) на всех 25 уровнях.",
        "target": TOTAL_WORLD_LEVELS,
        "icon": "camera",
    },
    {
        "id": "ironman_all_levels",
        "title": "Без единой смерти",
        "desc": "Пройди все 25 уровней игры подряд (1–25), ни разу не умирая.",
        "target": TOTAL_WORLD_LEVELS,
        "icon": "ironman",
    },
)


def format_level_time(seconds: float) -> str:
    """Formats elapsed seconds cleanly as MM:SS.d (e.g. 01:24.3) for HUD timer & Records table."""
    sec = max(0.0, float(seconds))
    total_tenths = int(round(sec * 10.0))
    tenths = total_tenths % 10
    total_s = total_tenths // 10
    mins = total_s // 60
    rem_s = total_s % 60
    return f"{mins:02d}:{rem_s:02d}.{tenths}"


def _default_hero_levels() -> Dict[str, int]:
    return {"art": 1, "kira": 1, "phil": 1, "vic": 1, "masha": 1, "lena": 3}


def _clamp_hero_level(hero_id: str, level: int) -> int:
    cap = HERO_MAX_LEVELS.get(hero_id, 2)
    return max(1, min(cap, int(level)))


@dataclass
class GameProgression:
    """Stores unlocked levels (1..25), per-hero levels, and rewards across sessions & versions."""

    unlocked_level: int = 1
    completed_levels: Set[int] = field(default_factory=set)
    level_hero_completions: Dict[int, Set[str]] = field(default_factory=dict)
    first_clear_hero_levels: Dict[int, Dict[str, int]] = field(default_factory=dict)
    art_sword_unlocked: bool = False
    phil_freezeball_unlocked: bool = False
    kira_creep_pet: bool = False
    kira_creep_visible: bool = True
    coins: int = 0
    shop_upgrades: Set[str] = field(default_factory=set)
    hero_levels: Dict[str, int] = field(default_factory=_default_hero_levels)
    last_hero_id: str = "art"
    last_difficulty: str = "easy"
    just_unlocked_level: int = 0
    found_cameras: Set[int] = field(default_factory=set)
    flawless_streak: int = 0
    unlocked_achievements: Set[str] = field(default_factory=set)
    best_times: Dict[int, float] = field(default_factory=dict)
    encountered_enemies: Set[str] = field(default_factory=set)
    arena_best_wave_1p: int = 0
    arena_best_wave_2p: int = 0
    arena_best_by_level: Dict[int, int] = field(default_factory=dict)
    owned_skins: Set[str] = field(default_factory=set)
    equipped_skins: Dict[str, str] = field(default_factory=dict)
    finale_watched: bool = False
    _path: Optional[Path] = field(default=None, repr=False, compare=False)

    @property
    def save_path(self) -> Path:
        return self._path if self._path is not None else SAVE_PATH

    @classmethod
    def load(cls, path: Optional[Path] = None) -> "GameProgression":
        target = path if path is not None else SAVE_PATH
        src: Optional[Path] = None
        if target.exists():
            src = target
        elif path is None and LEGACY_SAVE_PATH.exists():
            src = LEGACY_SAVE_PATH

        if src is None:
            return cls(_path=path)

        try:
            raw = json.loads(src.read_text(encoding="utf-8"))
            levels = _default_hero_levels()
            raw_levels = raw.get("hero_levels", {})
            if isinstance(raw_levels, dict):
                for k, v in raw_levels.items():
                    hid = str(k)
                    levels[hid] = _clamp_hero_level(hid, int(v))
            completed = {int(x) for x in raw.get("completed_levels", []) if 1 <= int(x) <= TOTAL_WORLD_LEVELS}
            lhc: Dict[int, Set[str]] = {}
            raw_lhc = raw.get("level_hero_completions", {})
            if isinstance(raw_lhc, dict):
                for lk, hlist in raw_lhc.items():
                    if isinstance(hlist, list):
                        lhc[int(lk)] = {str(h) for h in hlist}
            fchl: Dict[int, Dict[str, int]] = {}
            raw_fchl = raw.get("first_clear_hero_levels", {})
            if isinstance(raw_fchl, dict):
                for lk, hmap in raw_fchl.items():
                    if isinstance(hmap, dict):
                        fchl[int(lk)] = {str(hk): _clamp_hero_level(str(hk), int(hv)) for hk, hv in hmap.items()}
            # Preserve pre-v0.7.0 progress: already-completed levels count as cleared by all their required heroes
            for c_lvl in completed:
                if c_lvl not in lhc:
                    lhc[c_lvl] = set(required_heroes_for_level(c_lvl))
            raw_bt = raw.get("best_times", {})
            bt: Dict[int, float] = {}
            if isinstance(raw_bt, dict):
                for bk, bv in raw_bt.items():
                    try:
                        lv_k = int(bk)
                        t_v = float(bv)
                        if lv_k >= 1 and t_v > 0.0:
                            bt[lv_k] = round(t_v, 2)
                    except (TypeError, ValueError):
                        pass
            raw_ab = raw.get("arena_best_by_level", {})
            ab: Dict[int, int] = {}
            if isinstance(raw_ab, dict):
                for ak, av in raw_ab.items():
                    try:
                        lv_k = int(ak)
                        w_v = int(av)
                        if lv_k >= 1 and w_v > 0:
                            ab[lv_k] = w_v
                    except (TypeError, ValueError):
                        pass
            raw_eq = raw.get("equipped_skins", {})
            eq_skins: Dict[str, str] = {}
            if isinstance(raw_eq, dict):
                for ek, ev in raw_eq.items():
                    eq_skins[str(ek)] = str(ev)
            prog = cls(
                unlocked_level=max(1, min(TOTAL_WORLD_LEVELS, int(raw.get("unlocked_level", 1)))),
                completed_levels=completed,
                level_hero_completions=lhc,
                first_clear_hero_levels=fchl,
                art_sword_unlocked=bool(raw.get("art_sword_unlocked", False)),
                phil_freezeball_unlocked=bool(raw.get("phil_freezeball_unlocked", False)),
                kira_creep_pet=bool(raw.get("kira_creep_pet", False)),
                kira_creep_visible=bool(raw.get("kira_creep_visible", True)),
                coins=max(0, int(raw.get("coins", 0))),
                shop_upgrades=set(str(x) for x in raw.get("shop_upgrades", [])),
                hero_levels=levels,
                last_hero_id=str(raw.get("last_hero_id", "art")),
                last_difficulty=str(raw.get("last_difficulty", "easy")) if str(raw.get("last_difficulty", "easy")) in DIFFICULTY_MAP else "easy",
                found_cameras={int(x) for x in raw.get("found_cameras", []) if 1 <= int(x) <= TOTAL_WORLD_LEVELS},
                flawless_streak=max(0, min(TOTAL_WORLD_LEVELS, int(raw.get("flawless_streak", 0)))),
                unlocked_achievements=set(str(x) for x in raw.get("unlocked_achievements", [])),
                best_times=bt,
                encountered_enemies=set(str(x) for x in raw.get("encountered_enemies", [])),
                arena_best_wave_1p=max(0, int(raw.get("arena_best_wave_1p", 0))),
                arena_best_wave_2p=max(0, int(raw.get("arena_best_wave_2p", 0))),
                arena_best_by_level=ab,
                owned_skins=set(str(x) for x in raw.get("owned_skins", [])),
                equipped_skins=eq_skins,
                finale_watched=bool(raw.get("finale_watched", False)) or all(n in completed for n in range(1, TOTAL_WORLD_LEVELS + 1)),
                _path=path,
            )
            if src != target:
                prog.save()
            return prog
        except Exception:
            return cls(_path=path)

    def save(self) -> None:
        data = {
            "schema_version": SAVE_SCHEMA_VERSION,
            "game_version": GAME_VERSION,
            "unlocked_level": self.unlocked_level,
            "completed_levels": sorted(self.completed_levels),
            "level_hero_completions": {str(k): sorted(v) for k, v in sorted(self.level_hero_completions.items())},
            "first_clear_hero_levels": {str(k): dict(v) for k, v in sorted(self.first_clear_hero_levels.items())},
            "art_sword_unlocked": self.art_sword_unlocked,
            "phil_freezeball_unlocked": self.phil_freezeball_unlocked,
            "kira_creep_pet": self.kira_creep_pet,
            "kira_creep_visible": self.kira_creep_visible,
            "coins": self.coins,
            "shop_upgrades": sorted(self.shop_upgrades),
            "hero_levels": self.hero_levels,
            "last_hero_id": self.last_hero_id,
            "last_difficulty": self.last_difficulty,
            "found_cameras": sorted(self.found_cameras),
            "flawless_streak": self.flawless_streak,
            "unlocked_achievements": sorted(self.unlocked_achievements),
            "best_times": {str(k): round(v, 2) for k, v in sorted(self.best_times.items())},
            "encountered_enemies": sorted(self.encountered_enemies),
            "arena_best_wave_1p": int(self.arena_best_wave_1p),
            "arena_best_wave_2p": int(self.arena_best_wave_2p),
            "arena_best_by_level": {str(k): int(v) for k, v in sorted(self.arena_best_by_level.items())},
            "owned_skins": sorted(self.owned_skins),
            "equipped_skins": dict(self.equipped_skins),
            "finale_watched": bool(self.finale_watched),
        }
        try:
            p = self.save_path
            p.parent.mkdir(parents=True, exist_ok=True)
            tmp = p.with_suffix(".tmp")
            tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
            tmp.replace(p)
        except OSError:
            pass

    def get_hero_level(self, hero_id: str) -> int:
        return _clamp_hero_level(hero_id, int(self.hero_levels.get(hero_id, 1)))

    def set_hero_level(self, hero_id: str, level: int) -> None:
        clamped = _clamp_hero_level(hero_id, level)
        if clamped > self.get_hero_level(hero_id):
            self.hero_levels[hero_id] = clamped
            self.save()

    def force_set_hero_level(self, hero_id: str, level: int) -> int:
        """Sets hero level freely (up or down within 1..HERO_MAX_LEVELS) — used by secret Settings Cube!"""
        clamped = _clamp_hero_level(hero_id, level)
        self.hero_levels[hero_id] = clamped
        self.save()
        return clamped

    def set_coins(self, amount: int) -> int:
        self.coins = max(0, min(999999, int(amount)))
        self.save()
        return self.coins

    def set_unlocked_level(self, level_num: int) -> int:
        clamped = max(1, min(TOTAL_WORLD_LEVELS, int(level_num)))
        self.unlocked_level = clamped
        self.completed_levels = {n for n in range(1, clamped)}
        for n in range(1, clamped):
            self.level_hero_completions[n] = set(required_heroes_for_level(n))
        for n in list(self.level_hero_completions.keys()):
            if n >= clamped:
                del self.level_hero_completions[n]
        self.save()
        return clamped

    def completed_heroes_for_level(self, level_num: int) -> Set[str]:
        return set(self.level_hero_completions.get(level_num, set()))

    def missing_heroes_for_level(self, level_num: int) -> list[str]:
        done = self.level_hero_completions.get(level_num, set())
        return [hid for hid in required_heroes_for_level(level_num) if hid not in done]

    def is_level_fully_completed(self, level_num: int) -> bool:
        return len(self.missing_heroes_for_level(level_num)) == 0

    def can_choose_difficulty(self, level_num: int) -> bool:
        """Difficulty selector (Peaceful/Easy/Medium/Hard) unlocks on any level already completed by the player!"""
        return (level_num in self.completed_levels) or (len(self.level_hero_completions.get(level_num, set())) > 0)

    def is_level_replayed(self, level_num: int, hero_id: str) -> bool:
        return (level_num in self.completed_levels) or (hero_id in self.level_hero_completions.get(level_num, set()))

    def get_replay_hero_level(self, level_num: int, hero_id: str) -> int:
        """Returns the exact level the hero had during their FIRST playthrough of `level_num` (capped at story level)."""
        story_cap = expected_first_play_hero_level(level_num, hero_id)
        rec = self.first_clear_hero_levels.get(level_num, {}).get(hero_id)
        if rec is not None:
            return min(_clamp_hero_level(hero_id, rec), story_cap)
        return min(self.get_hero_level(hero_id), story_cap)

    def get_level_start_hero_level(self, level_num: int, hero_id: str) -> int:
        """Returns the exact starting level when entering `level_num` (past, current & future levels!).
        Prevents starting any level above its story arrival level (e.g., Art ALWAYS enters Level 16 at Lv.3
        and earns Lv.4 mid-level from the Scorpion — never starting Lv.4 prematurely!)."""
        story_cap = expected_first_play_hero_level(level_num, hero_id)
        if self.is_level_replayed(level_num, hero_id):
            return self.get_replay_hero_level(level_num, hero_id)
        return min(self.get_hero_level(hero_id), story_cap)

    def complete_level(
        self,
        level_num: int,
        hero_id: Optional[str] = None,
        initial_hero_level: Optional[int] = None,
    ) -> bool:
        """Marks `hero_id` as having cleared `level_num`. Records the hero's starting level on first clear!
        Unlocks `level_num + 1` ONLY once ALL available heroes for `level_num` have cleared it."""
        req = required_heroes_for_level(level_num)
        done = self.level_hero_completions.setdefault(level_num, set())
        if hero_id is None:
            done.update(req)
        elif hero_id in req:
            if hero_id not in done:
                lvl_map = self.first_clear_hero_levels.setdefault(level_num, {})
                if hero_id not in lvl_map:
                    lvl_map[hero_id] = _clamp_hero_level(
                        hero_id,
                        initial_hero_level if initial_hero_level is not None else self.get_hero_level(hero_id),
                    )
            done.add(hero_id)

        newly_unlocked = False
        if self.is_level_fully_completed(level_num):
            self.completed_levels.add(level_num)
            next_lvl = min(TOTAL_WORLD_LEVELS, level_num + 1)
            if next_lvl > self.unlocked_level:
                self.unlocked_level = next_lvl
                self.just_unlocked_level = next_lvl
                newly_unlocked = True
        self.save()
        return newly_unlocked

    def toggle_reward(self, reward_key: str) -> bool:
        """Toggles any story reward, pet, or shop upgrade on/off and persists immediately."""
        if reward_key == "art_sword":
            self.art_sword_unlocked = not self.art_sword_unlocked
            state = self.art_sword_unlocked
        elif reward_key == "phil_freezeball":
            self.phil_freezeball_unlocked = not self.phil_freezeball_unlocked
            state = self.phil_freezeball_unlocked
        elif reward_key == "kira_creep":
            self.kira_creep_pet = not self.kira_creep_pet
            if self.kira_creep_pet:
                self.kira_creep_visible = True
            state = self.kira_creep_pet
        else:
            if reward_key in self.shop_upgrades:
                self.shop_upgrades.discard(reward_key)
                state = False
            else:
                self.shop_upgrades.add(reward_key)
                state = True
        self.save()
        return state

    def has_any_reward(self, reward_key: str) -> bool:
        if reward_key == "art_sword":
            return self.art_sword_unlocked
        if reward_key == "phil_freezeball":
            return self.phil_freezeball_unlocked
        if reward_key == "kira_creep":
            return self.kira_creep_pet
        return reward_key in self.shop_upgrades

    def grant_all_for_hero(self, hero_id: str) -> None:
        """Grants max level + every story & shop reward belonging to hero_id!"""
        self.hero_levels[hero_id] = HERO_MAX_LEVELS.get(hero_id, 1)
        if hero_id == "art":
            self.art_sword_unlocked = True
            self.shop_upgrades.add("art_speed")
        elif hero_id == "kira":
            self.kira_creep_pet = True
            self.kira_creep_visible = True
            self.shop_upgrades.add("kira_style")
        elif hero_id == "phil":
            self.phil_freezeball_unlocked = True
            self.shop_upgrades.add("phil_extra_spells")
        elif hero_id == "vic":
            self.shop_upgrades.add("vic_extra_fireball")
        self.save()

    def unlock_hero_reward(self, hero_id: str) -> None:
        if hero_id == "art":
            self.art_sword_unlocked = True
        elif hero_id == "phil":
            self.phil_freezeball_unlocked = True
        self.save()

    def has_reward(self, hero_id: str) -> bool:
        if hero_id == "art":
            return self.art_sword_unlocked
        if hero_id == "phil":
            return self.phil_freezeball_unlocked
        return False

    def unlock_kira_creep_pet(self) -> None:
        if not self.kira_creep_pet:
            self.kira_creep_pet = True
            self.save()

    def toggle_kira_creep_visible(self) -> bool:
        self.kira_creep_visible = not self.kira_creep_visible
        self.save()
        return self.kira_creep_visible

    def add_coins(self, amount: int = 1) -> None:
        if amount > 0:
            self.coins += amount
            self.save()

    def has_upgrade(self, upgrade_id: str) -> bool:
        return upgrade_id in self.shop_upgrades

    def buy_upgrade(self, upgrade_id: str, cost: int = 100) -> bool:
        if upgrade_id in self.shop_upgrades or self.coins < cost:
            return False
        self.coins -= cost
        self.shop_upgrades.add(upgrade_id)
        self.save()
        return True

    def find_camera(self, level_num: int) -> tuple[bool, list[str]]:
        """Records that the player clicked the hidden mini-camera on `level_num`.
        Returns (newly_found, newly_unlocked_achievement_ids)."""
        lvl = max(1, int(level_num))
        newly_found = lvl not in self.found_cameras
        self.found_cameras.add(lvl)
        unlocked_now: list[str] = []
        if len(self.found_cameras) >= TOTAL_WORLD_LEVELS and "all_cameras" not in self.unlocked_achievements:
            self.unlocked_achievements.add("all_cameras")
            unlocked_now.append("all_cameras")
        if newly_found or unlocked_now:
            self.save()
        return newly_found, unlocked_now

    def record_player_death(self) -> None:
        """Any player death resets the consecutive no-death streak for the Ironman achievement!"""
        if self.flawless_streak != 0:
            self.flawless_streak = 0
            self.save()

    def record_flawless_level_clear(self, level_num: int) -> list[str]:
        """Advances the consecutive no-death streak when completing levels in order (1 -> 2 -> ... -> 50).
        Returns newly_unlocked_achievement_ids."""
        lvl = max(1, int(level_num))
        changed = False
        if lvl == self.flawless_streak + 1:
            self.flawless_streak = lvl
            changed = True
        elif lvl == 1 and self.flawless_streak == 0:
            self.flawless_streak = 1
            changed = True
        unlocked_now: list[str] = []
        if self.flawless_streak >= TOTAL_WORLD_LEVELS and "ironman_all_levels" not in self.unlocked_achievements:
            self.unlocked_achievements.add("ironman_all_levels")
            unlocked_now.append("ironman_all_levels")
            changed = True
        if changed:
            self.save()
        return unlocked_now

    def achievement_progress(self, ach_id: str) -> tuple[int, int, bool]:
        """Returns (current, target, is_unlocked) for a given achievement id."""
        if ach_id == "all_cameras":
            return len(self.found_cameras), TOTAL_WORLD_LEVELS, ("all_cameras" in self.unlocked_achievements)
        if ach_id == "ironman_all_levels":
            return self.flawless_streak, TOTAL_WORLD_LEVELS, ("ironman_all_levels" in self.unlocked_achievements)
        return 0, 1, (ach_id in self.unlocked_achievements)

    def get_best_time(self, level_num: int) -> Optional[float]:
        """Returns the fastest recorded completion time in seconds for `level_num`, or None."""
        return self.best_times.get(int(level_num))

    def record_best_time(self, level_num: int, elapsed_sec: float) -> tuple[bool, float]:
        """Saves `elapsed_sec` if it beats the previous personal best for `level_num`.
        Returns (is_new_record, best_time_sec)."""
        lv = max(1, int(level_num))
        t = round(max(0.1, float(elapsed_sec)), 2)
        prev = self.best_times.get(lv)
        if prev is None or t < prev:
            self.best_times[lv] = t
            self.save()
            return True, t
        return False, prev

    def record_enemy_encounter(self, enemy_id: str) -> bool:
        """Records a first-time combat encounter for the Bestiary. Saves only on newly discovered enemies."""
        if not enemy_id or enemy_id in self.encountered_enemies:
            return False
        self.encountered_enemies.add(enemy_id)
        self.save()
        return True

    def unlock_all_achievements(self) -> None:
        """Unlocks every achievement, all 25 mini-cameras, and flawless ironman streak (Settings Cheat Cube)."""
        self.found_cameras.update(range(1, TOTAL_WORLD_LEVELS + 1))
        self.flawless_streak = TOTAL_WORLD_LEVELS
        for ach in ACHIEVEMENTS:
            self.unlocked_achievements.add(ach["id"])
        self.save()

    def is_wave_arena_unlocked(self) -> bool:
        """Endless Wave Arena unlocks strictly after completing ALL 25 campaign levels!"""
        return all(n in self.completed_levels for n in range(1, TOTAL_WORLD_LEVELS + 1))

    def mark_finale_watched(self) -> None:
        if not self.finale_watched:
            self.finale_watched = True
            self.save()

    def has_all_achievements(self) -> bool:
        """True once the player has unlocked EVERY achievement (all 25 mini-cameras AND 25-level ironman streak!)."""
        return all(ach["id"] in self.unlocked_achievements for ach in ACHIEVEMENTS)

    def should_drop_campaign_coins(self) -> bool:
        """Campaign levels keep dropping coins until the player completes ALL achievements
        (all mini-cameras found AND all levels in a row without dying); after that, coins come from Wave Arena."""
        return not self.has_all_achievements()

    def get_equipped_skin(self, hero_id: str) -> str:
        return self.equipped_skins.get(hero_id, "default")

    def is_skin_owned(self, skin_id: str) -> bool:
        return skin_id == "default" or skin_id in self.owned_skins

    def buy_skin(self, hero_id: str, skin_id: str, price: int) -> bool:
        if skin_id == "default" or skin_id in self.owned_skins:
            self.equip_skin(hero_id, skin_id)
            return True
        if self.coins < price:
            return False
        self.coins -= price
        self.owned_skins.add(skin_id)
        self.equipped_skins[hero_id] = skin_id
        self.save()
        return True

    def equip_skin(self, hero_id: str, skin_id: str) -> bool:
        if not self.is_skin_owned(skin_id):
            return False
        self.equipped_skins[hero_id] = skin_id
        self.save()
        return True

    def record_wave_arena(self, waves_cleared: int, is_coop: bool, level_num: int) -> bool:
        """Records best wave count for 1P/2P and per-level arena records. Returns True on new overall PB."""
        w = max(0, int(waves_cleared))
        if w <= 0:
            return False
        new_overall = False
        changed = False
        if is_coop:
            if w > self.arena_best_wave_2p:
                self.arena_best_wave_2p = w
                new_overall = True
                changed = True
        else:
            if w > self.arena_best_wave_1p:
                self.arena_best_wave_1p = w
                new_overall = True
                changed = True
        lv = max(1, int(level_num))
        if w > self.arena_best_by_level.get(lv, 0):
            self.arena_best_by_level[lv] = w
            changed = True
        if changed:
            self.save()
        return new_overall

    def reset(self) -> None:
        self.unlocked_level = 1
        self.completed_levels.clear()
        self.level_hero_completions.clear()
        self.first_clear_hero_levels.clear()
        self.encountered_enemies.clear()
        self.arena_best_wave_1p = 0
        self.arena_best_wave_2p = 0
        self.arena_best_by_level.clear()
        self.owned_skins.clear()
        self.equipped_skins.clear()
        self.finale_watched = False
        self.art_sword_unlocked = False
        self.phil_freezeball_unlocked = False
        self.kira_creep_pet = False
        self.kira_creep_visible = True
        self.coins = 0
        self.shop_upgrades.clear()
        self.hero_levels = _default_hero_levels()
        self.last_difficulty = "easy"
        self.just_unlocked_level = 0
        self.found_cameras.clear()
        self.flawless_streak = 0
        self.unlocked_achievements.clear()
        self.best_times.clear()
        self.save()
