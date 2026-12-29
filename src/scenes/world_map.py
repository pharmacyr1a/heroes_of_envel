"""Scrollable 25-level dark-fantasy World Map with dense opaque storm clouds & free panning."""

from __future__ import annotations

import math
import random
from dataclasses import dataclass
from typing import List

import pygame

from src.core.progression import TOTAL_WORLD_LEVELS, required_heroes_for_level
from src.core.settings import PALETTE, TILES_DIR, UI_SCALE, VIRTUAL_HEIGHT, VIRTUAL_WIDTH
from src.data.heroes import HERO_MAP
from src.scenes.base import Scene
from src.ui.widgets import draw_panel

PLAYABLE_LEVELS = {
    1: ("Training Ground", "Средневековые Альпы"),
    2: ("Sewers", "Подземная канализация"),
    3: ("Farm", "Светлое фэнтези • Поляна и ферма"),
    4: ("Castle", "Тёмный замок • Босс Гекатонхейр"),
    5: ("The living quarter", "Свет и тьма • Ворота и босс Karkinos"),
    6: ("The shop", "Магазин улучшений • Зомби-овощи"),
    7: ("The bridge", "Мост в лес • Босс Копилка-монстр"),
    8: ("Forest glade", "Мифический лес • Велл и Дерево-ловушка"),
    9: ("The ravine", "Ущелье • Рой кибер-пчёл и 24 движущихся столба"),
    10: ("Unknown location", "Провал за текстуры • Космос и Чупакабр"),
    11: ("The hidden village", "Увядший лес и деревня на деревьях (Только Вик)"),
    12: ("Level editor", "Окаменяющий монстр и Редактор уровней"),
    13: ("Throne room", "Замок Моргарта • Босс Моргарт и 2 этажа"),
    14: ("Moukgarth's lair", "Логово Моргарта • 4 оружия, Маша и нижний зал"),
    15: ("Communication tower", "Башня связи • ТВ-Монстр (250 HP) и Лена"),
    16: ("Fuel mine", "Топливная шахта • Бирюзовый скорпион (250 HP) и шахтёры"),
    17: ("The edge of the map", "Остров свалки • Мусоромонстр (250 HP) и Чупакабр"),
    18: ("Petersburg", "Санкт-Петербург • Двор-колодец и Красный робот Моргарта++"),
    19: ("Comeback Morgarth", "Ночная свалка • Возвращение Моргарта и 4 роботов"),
    20: ("Mothership", "Корабль Моргарта • Полёт на экзоскелете, Король и Велл (Только Вик)"),
    21: ("4K Filhdor", "Свалка -> Шахта -> Похорошевшая деревня Филдор (Кира и Филл)"),
    22: ("The Ruins", "Древние руины • Тайна Лены, Моргарт и 4 робота"),
    23: ("Salamander's Palace", "Замок Моргарта • Босс Саламандра (×5) • Только Арт"),
    24: ("Showdown", "Штурм двора замка • Корабль Моргарта, Велл и Гигантский Робот (500 HP)"),
    25: ("Final", "Финал • Питерский двор-колодец, 25 заколдованных и Последний бой с Моргартом"),
}


@dataclass
class MapNode:
    num: int
    x: int
    y: int
    name: str
    subtitle: str
    playable: bool


def build_world_nodes() -> List[MapNode]:
    """Generates a winding 25-level dark-fantasy expedition path (Part 1 — 16-bit edition)."""
    nodes: List[MapNode] = []
    for i in range(1, TOTAL_WORLD_LEVELS + 1):
        nx = 72 + (i - 1) * 46
        ny = int(140 + math.sin(i * 0.72) * 34 + math.cos(i * 0.31) * 12)
        ny = max(86, min(186, ny))
        if i in PLAYABLE_LEVELS:
            name, sub = PLAYABLE_LEVELS[i]
            playable = True
        else:
            name = f"Уровень {i}"
            sub = "Скрыто за густыми облаками (скоро)"
            playable = False
        nodes.append(MapNode(num=i, x=nx, y=ny, name=name, subtitle=sub, playable=playable))
    return nodes


class WorldMapScene(Scene):
    def __init__(self, engine, focus_level: int | None = None) -> None:
        super().__init__(engine)
        self.nodes = build_world_nodes()
        self.map_width = self.nodes[-1].x + 140
        prog = self.engine.progression
        self.selected = focus_level if focus_level is not None else min(prog.unlocked_level, max(PLAYABLE_LEVELS))
        self.selected = max(1, min(prog.unlocked_level, self.selected))

        self.max_cam_x = float(max(0, self.map_width - VIRTUAL_WIDTH))
        self.cam_x = self._clamp_cam(float(self.nodes[self.selected - 1].x - VIRTUAL_WIDTH * 0.32))
        self._target_cam_x = self.cam_x
        self.time = 0.0
        self.notice = ""
        self.notice_timer = 0.0

        # Animated hero compass marker that hops along the road in an arc between selected nodes!
        init_node = self.nodes[self.selected - 1]
        self._marker_from = (float(init_node.x), float(init_node.y))
        self._marker_to = (float(init_node.x), float(init_node.y))
        self._marker_hop_t = 1.0
        self._ambient_motes = [
            [random.uniform(0.0, float(VIRTUAL_WIDTH)), random.uniform(32.0, 200.0), random.uniform(6.0, 15.0), random.uniform(0.0, math.tau)]
            for _ in range(18)
        ]

        # Mouse drag scrolling state
        self._dragging = False
        self._drag_moved = False
        self._drag_start_mx = 0
        self._drag_start_cam = 0.0

        # Smooth cloud-parting animation when a new level just unlocked!
        self.clearing_level = prog.just_unlocked_level
        self.clear_anim = 0.0 if self.clearing_level > 0 else 1.0
        if prog.just_unlocked_level > 0:
            prog.just_unlocked_level = 0

        # Pre-generate dense multi-layered storm cloud billows across the entire 50-level map
        rng = random.Random(2026)
        self.cloud_billows: List[tuple[float, float, int, float, int]] = []  # (x, y, rad, speed, layer)
        for bx in range(40, self.map_width + 60, 22):
            for layer in range(3):
                cy = 58 + layer * 48 + rng.uniform(-16, 18)
                rad = rng.randint(24, 38)
                spd = rng.uniform(2.5, 6.5) * (1 if layer % 2 == 0 else -1)
                self.cloud_billows.append((float(bx + rng.uniform(-8, 8)), cy, rad, spd, layer))

        mrng = random.Random(505)
        self.peaks = [(x, mrng.randint(76, 134), mrng.randint(36, 70)) for x in range(-20, self.map_width + 60, 48)]
        self.stars = [(mrng.randint(0, VIRTUAL_WIDTH - 1), mrng.randint(6, 70)) for _ in range(44)]

        # Pre-baked opaque multi-tone cloud puff sprites (blazing fast 60 FPS!)
        self._puff_cache: dict[tuple[int, int], pygame.Surface] = {}
        nb_wm = TILES_DIR / "nb_worldmap_bg.png"
        self.nb_worldmap_bg = self.engine.sprites.load_tile("nb_worldmap_bg.png").convert() if nb_wm.exists() else None
        self._wm_vignette = pygame.Surface((VIRTUAL_WIDTH, VIRTUAL_HEIGHT), pygame.SRCALPHA)
        for i in range(28):
            a = int(76 * ((1.0 - i / 28.0) ** 2.0))
            pygame.draw.line(self._wm_vignette, (6, 8, 16, a), (0, i), (VIRTUAL_WIDTH - 1, i))
            pygame.draw.line(self._wm_vignette, (6, 8, 16, a), (0, VIRTUAL_HEIGHT - 1 - i), (VIRTUAL_WIDTH - 1, VIRTUAL_HEIGHT - 1 - i))

    def on_enter(self) -> None:
        self.engine.audio.play_music("menu_theme")

    def _clamp_cam(self, val: float) -> float:
        return max(0.0, min(self.max_cam_x, val))

    def _frontier_x(self) -> float:
        """World X coordinate where the dense opaque cloud wall begins."""
        unlocked = self.engine.progression.unlocked_level
        if unlocked >= TOTAL_WORLD_LEVELS and self.clear_anim >= 1.0:
            return float(self.map_width + 200)
        target_x = float(self.nodes[min(unlocked - 1, len(self.nodes) - 1)].x + 30)
        if self.clearing_level > 1 and self.clear_anim < 1.0:
            prev_x = float(self.nodes[self.clearing_level - 2].x + 30)
            ease = 1.0 - (1.0 - self.clear_anim) ** 2
            return prev_x + (target_x - prev_x) * ease
        return target_x

    def _get_cloud_puff(self, rad: int, layer: int) -> pygame.Surface:
        """Creates a lush multi-lobe horizontal 16-bit storm-cloud bank sprite (no bullseye rings)."""
        key = (rad, layer)
        surf = self._puff_cache.get(key)
        if surf is None:
            w = rad * 3 + 8
            h = rad * 2 + 8
            s = pygame.Surface((w, h), pygame.SRCALPHA)
            # Layered dark-fantasy storm palette (deepest in back, moonlit silver-indigo crests in front)
            shadow_c = ((16, 18, 30, 255), (22, 25, 42, 255), (28, 33, 54, 255))[layer]
            body_c = ((24, 28, 46, 255), (34, 40, 64, 255), (46, 54, 84, 255))[layer]
            rim_c = ((38, 44, 70, 255), (54, 62, 96, 255), (78, 88, 128, 255))[layer]

            cy = h // 2 + 2
            lobes = [
                (int(w * 0.28), cy + 3, int(rad * 0.65)),
                (int(w * 0.50), cy - 3, int(rad * 0.82)),
                (int(w * 0.72), cy + 2, int(rad * 0.68)),
                (int(w * 0.40), cy + 6, int(rad * 0.62)),
                (int(w * 0.60), cy + 6, int(rad * 0.62)),
            ]
            # 1. Soft top moonlit rim
            for lx, ly, lr in lobes[:3]:
                pygame.draw.circle(s, rim_c, (lx, ly - 2), lr)
            # 2. Main unified opaque cloud body (merges all lobes seamlessly!)
            for lx, ly, lr in lobes:
                pygame.draw.circle(s, body_c, (lx, ly), lr)
            # 3. Heavy storm underbelly shadow
            for lx, ly, lr in lobes[3:]:
                pygame.draw.circle(s, shadow_c, (lx, ly + 4), max(4, int(lr * 0.85)))
            self._puff_cache[key] = s
            surf = s
        return surf

    def _enter_selected_level(self) -> None:
        node = self.nodes[self.selected - 1]
        if node.num > self.engine.progression.unlocked_level:
            self.engine.audio.play("shield_block", 0.5)
            self.notice = "Уровень скрыт за облаками! Пройдите предыдущий."
            self.notice_timer = 2.0
            return
        if not node.playable:
            self.engine.audio.play("shield_block", 0.5)
            self.notice = f"Уровень {node.num} появится в следующих обновлениях!"
            self.notice_timer = 2.0
            return
        from src.scenes.hero_select import HeroSelectScene

        self.engine.audio.play("ui_select")
        self.engine.set_scene(HeroSelectScene(self.engine, target_level=node.num))

    def _go_back(self) -> None:
        from src.scenes.main_menu import MainMenuScene

        self.engine.audio.play("ui_move")
        self.engine.set_scene(MainMenuScene(self.engine))

    def _select_node(self, new_num: int, pan_camera: bool = True) -> None:
        if new_num == self.selected:
            return
        cur_mx, cur_my = self._current_marker_pos()
        self.selected = new_num
        dst = self.nodes[self.selected - 1]
        self._marker_from = (cur_mx, cur_my)
        self._marker_to = (float(dst.x), float(dst.y))
        self._marker_hop_t = 0.0
        if pan_camera:
            self._target_cam_x = self._clamp_cam(float(dst.x - VIRTUAL_WIDTH * 0.35))

    def _current_marker_pos(self) -> tuple[float, float]:
        t = max(0.0, min(1.0, self._marker_hop_t))
        ease = 1.0 - (1.0 - t) ** 3
        mx = self._marker_from[0] + (self._marker_to[0] - self._marker_from[0]) * ease
        my = self._marker_from[1] + (self._marker_to[1] - self._marker_from[1]) * ease - math.sin(t * math.pi) * 14.0
        return mx, my

    def update(self, dt: float) -> None:
        self.time += dt
        if self._marker_hop_t < 1.0:
            self._marker_hop_t = min(1.0, self._marker_hop_t + dt * 4.2)
        for m in self._ambient_motes:
            m[0] = (m[0] - m[2] * dt) % VIRTUAL_WIDTH
            m[1] += math.sin(self.time * 1.4 + m[3]) * 3.5 * dt
        if self.clear_anim < 1.0:
            self.clear_anim = min(1.0, self.clear_anim + dt * 0.65)
        if self.notice_timer > 0.0:
            self.notice_timer = max(0.0, self.notice_timer - dt)

        inp = self.engine.input
        if inp.back_pressed:
            self._go_back()
            return

        # 1. Intuitive level switching with Left/Right (and Up/Down/Q/E); Right Stick pans freely!
        unlocked = self.engine.progression.unlocked_level
        if inp.pressed(pygame.K_LEFT, pygame.K_a, pygame.K_q, pygame.K_UP):
            self._select_node(max(1, self.selected - 1), pan_camera=True)
            self.engine.audio.play("ui_move")
        elif inp.pressed(pygame.K_RIGHT, pygame.K_d, pygame.K_e, pygame.K_DOWN):
            self._select_node(min(unlocked, self.selected + 1), pan_camera=True)
            self.engine.audio.play("ui_move")
        elif inp.confirm_pressed:
            self._enter_selected_level()

        # Right stick smoothly pans across the 25-level map to preview upcoming realms
        if abs(inp.right_stick_x) > 0.0:
            self._target_cam_x = self._clamp_cam(self._target_cam_x + inp.right_stick_x * 280.0 * dt)

        # 2. Mouse wheel horizontal panning!
        if inp.mouse_wheel_y != 0:
            self._target_cam_x = self._clamp_cam(self._target_cam_x - inp.mouse_wheel_y * 78.0)

        # 3. Left / Right edge scroll buttons + Mouse drag panning + Clicking unlocked nodes!
        mx, my = inp.mouse_pos
        left_arrow = pygame.Rect(4, 118, 22, 34)
        right_arrow = pygame.Rect(VIRTUAL_WIDTH - 26, 118, 22, 34)
        if inp.mouse_held(1):
            if left_arrow.collidepoint(mx, my):
                self._target_cam_x = self._clamp_cam(self._target_cam_x - 280.0 * dt)
            elif right_arrow.collidepoint(mx, my):
                self._target_cam_x = self._clamp_cam(self._target_cam_x + 280.0 * dt)

        # Optional Part I Finale replay button (unlocked once Level 25 has been cleared!)
        prog = self.engine.progression
        finale_unlocked = (25 in prog.completed_levels) or bool(prog.completed_heroes_for_level(25))
        finale_btn = pygame.Rect(VIRTUAL_WIDTH - 96, 10, 86, 20)
        if finale_unlocked and (inp.pressed(pygame.K_f) or (finale_btn.collidepoint(mx, my) and inp.mouse_just_pressed(1))):
            from src.scenes.part_one_ending import PartOneEndingScene

            self.engine.audio.play("ui_select")
            self.engine.set_scene(PartOneEndingScene(self.engine))
            return

        if inp.mouse_just_pressed(1) and my < VIRTUAL_HEIGHT - 58:
            if not left_arrow.collidepoint(mx, my) and not right_arrow.collidepoint(mx, my):
                self._dragging = True
                self._drag_moved = False
                self._drag_start_mx = mx
                self._drag_start_cam = self.cam_x
        elif self._dragging:
            if inp.mouse_held(1):
                dx = mx - self._drag_start_mx
                if abs(dx) > 4:
                    self._drag_moved = True
                self.cam_x = self._clamp_cam(self._drag_start_cam - dx)
                self._target_cam_x = self.cam_x
            else:
                self._dragging = False
                if not self._drag_moved:
                    # Treat as a click on an unlocked level node!
                    for node in self.nodes[:unlocked]:
                        sx = node.x - int(self.cam_x)
                        if (mx - sx) ** 2 + (my - node.y) ** 2 <= 18 * 18:
                            if self.selected == node.num:
                                self._enter_selected_level()
                            else:
                                self._select_node(node.num, pan_camera=False)
                                self.engine.audio.play("ui_move")
                            break

        if not self._dragging:
            self.cam_x += (self._target_cam_x - self.cam_x) * (1.0 - math.exp(-10.5 * dt))

    def render(self, surface: pygame.Surface) -> None:
        cx = int(self.cam_x)

        if self.nb_worldmap_bg is not None:
            # Seamless 16-bit Nano Banana continent panorama gliding smoothly behind the 50-level trail!
            ox = int((-cx * 0.35) % VIRTUAL_WIDTH)
            surface.blit(self.nb_worldmap_bg, (ox - VIRTUAL_WIDTH, 0))
            surface.blit(self.nb_worldmap_bg, (ox, 0))
            surface.blit(self._wm_vignette, (0, 0))
        else:
            surface.fill((12, 14, 24))
            for sx, sy in self.stars:
                surface.set_at((sx, sy), (168, 176, 206))
            pygame.draw.circle(surface, (214, 220, 236), (420, 38), 13)
            pygame.draw.circle(surface, (12, 14, 24), (425, 35), 11)

            # Distant Alpine & Dark-Fantasy Mountain Silhouettes
            for px, py, pw in self.peaks:
                sx = px - int(cx * 0.45)
                if -80 <= sx <= VIRTUAL_WIDTH + 80:
                    pts = [(sx - pw // 2, 224), (sx, py), (sx + pw // 2, 224)]
                    pygame.draw.polygon(surface, (22, 26, 42), pts)
                    snow_pts = [(sx - pw // 6, py + (224 - py) // 3), (sx, py), (sx + pw // 6, py + (224 - py) // 3)]
                    pygame.draw.polygon(surface, (78, 92, 118), snow_pts)

            # Map dark terrain floor
            pygame.draw.rect(surface, (20, 24, 34), (0, 176, VIRTUAL_WIDTH, VIRTUAL_HEIGHT - 176))
            pygame.draw.line(surface, (46, 54, 72), (0, 176), (VIRTUAL_WIDTH, 176), 1)

        prog = self.engine.progression
        unlocked = prog.unlocked_level
        frontier = self._frontier_x()

        # Road connecting unlocked nodes (+ disappearing into the storm-cloud frontier)
        for i in range(min(unlocked, len(self.nodes) - 1)):
            a = self.nodes[i]
            b = self.nodes[i + 1]
            ax, bx = a.x - cx, b.x - cx
            if bx < -40 or ax > VIRTUAL_WIDTH + 40:
                continue
            is_open = b.num <= unlocked
            col = PALETTE["panel_gold"] if is_open else (74, 78, 96)
            pygame.draw.line(surface, col, (ax, a.y), (bx, b.y), 2)

        # Unlocked Level Nodes ONLY (locked nodes stay completely hidden behind the dense clouds!)
        for node in self.nodes[:unlocked]:
            sx = node.x - cx
            if sx < -24 or sx > VIRTUAL_WIDTH + 24:
                continue
            is_done = node.num in prog.completed_levels
            is_sel = node.num == self.selected

            if node.num == 6:
                # Standout Golden Shop Node on the World Map (pulsing lantern glow + striped medieval market roof!)
                glow_r = 16 + int(math.sin(self.time * 5.0) * 2)
                pygame.draw.circle(surface, (255, 212, 82), (sx, node.y), glow_r, 1)
                pygame.draw.circle(surface, (206, 146, 36), (sx, node.y), 12)
                pygame.draw.circle(surface, (255, 232, 128), (sx, node.y), 12, 2)
                # Tiny pitched crimson-gold shop awning roof crowning the node!
                pygame.draw.polygon(surface, (168, 46, 44), [(sx - 12, node.y - 7), (sx, node.y - 16), (sx + 12, node.y - 7)])
                pygame.draw.polygon(surface, (255, 224, 112), [(sx - 12, node.y - 7), (sx, node.y - 16), (sx + 12, node.y - 7)], 1)
            else:
                if is_sel:
                    pulse = 13 + int(math.sin(self.time * 7.0) * 2)
                    pygame.draw.circle(surface, PALETTE["text_gold"], (sx, node.y), pulse, 1)

                fill = (44, 128, 76) if is_done else ((146, 44, 52) if node.num == 1 else (36, 118, 66))
                pygame.draw.circle(surface, fill, (sx, node.y), 10)
                pygame.draw.circle(surface, PALETTE["text_gold"], (sx, node.y), 10, 2 if is_sel else 1)

            # Mini-camera found indicator (tiny 16-bit camera badge above node: green = found, gray = missing)
            cam_found = node.num in prog.found_cameras
            cam_y = node.y - (23 if node.num == 6 else 18)
            cam_body = (42, 168, 92) if cam_found else (58, 62, 78)
            cam_rim = (128, 255, 168) if cam_found else (106, 112, 130)
            pygame.draw.rect(surface, cam_body, (sx - 4, cam_y, 8, 5))
            pygame.draw.rect(surface, cam_rim, (sx - 4, cam_y, 8, 5), 1)
            pygame.draw.rect(surface, cam_rim, (sx - 2, cam_y - 1, 3, 1))
            pygame.draw.circle(surface, (112, 248, 255) if cam_found else (216, 72, 72), (sx, cam_y + 2), 1)

        # Animated hopping golden-turquoise Envel marker gliding along the path!
        mk_x, mk_y = self._current_marker_pos()
        msx = int(mk_x - cx)
        msy = int(mk_y - 16 + math.sin(self.time * 5.2) * 1.5)
        if -16 <= msx <= VIRTUAL_WIDTH + 16:
            pygame.draw.polygon(surface, (12, 16, 26), [(msx, msy + 6), (msx - 5, msy - 1), (msx, msy - 6), (msx + 5, msy - 1)])
            pygame.draw.polygon(surface, (255, 224, 96), [(msx, msy + 5), (msx - 4, msy - 1), (msx, msy - 5), (msx + 4, msy - 1)])
            pygame.draw.rect(surface, (112, 252, 246), (msx - 1, msy - 2, 2, 2))

        # Drifting twilight dust motes across the map
        for mx_m, my_m, _, ph_m in self._ambient_motes:
            if 0 <= int(mx_m) < VIRTUAL_WIDTH and 0 <= int(my_m) < VIRTUAL_HEIGHT:
                mcol = (212, 232, 255) if math.sin(self.time * 3.0 + ph_m) > 0.0 else (128, 174, 212)
                surface.set_at((int(mx_m), int(my_m)), mcol)

        # THICK, 100% OPAQUE MULTI-LAYERED STORM CLOUD WALL covering everything beyond frontier!
        front_screen_x = int(frontier - cx)
        if front_screen_x < VIRTUAL_WIDTH + 50:
            # 1. Solid opaque storm core blocking ALL locked terrain/nodes behind it
            wall_x = max(0, front_screen_x + 12)
            if wall_x < VIRTUAL_WIDTH:
                pygame.draw.rect(surface, (18, 20, 34), (wall_x, 42, VIRTUAL_WIDTH - wall_x, 174))

            # 2. Dense rolling 100%-opaque cloud billows along the frontier and across the entire fog bank!
            for bx, by, rad, spd, layer in self.cloud_billows:
                if bx < frontier - 8:
                    continue
                drift = math.sin(self.time * 0.55 + bx * 0.025 + layer) * spd
                sx = int(bx + drift - cx)
                if -rad * 2 <= sx <= VIRTUAL_WIDTH + rad * 2:
                    puff = self._get_cloud_puff(rad, layer)
                    surface.blit(puff, (sx - rad - 2, int(by) - rad - 2))

            # 3. Extra thick vertical wall of billows right at the cloud frontier edge!
            for fy in range(56, 204, 24):
                wobble = int(math.sin(self.time * 0.8 + fy * 0.07) * 5)
                puff = self._get_cloud_puff(26, (fy // 24) % 3)
                surface.blit(puff, (front_screen_x + wobble - 18, fy - 26))

    def render_ui(self, ui_surface: pygame.Surface) -> None:
        cx = int(self.cam_x)
        prog = self.engine.progression
        unlocked = prog.unlocked_level

        # Header
        self.engine.fonts.draw_text(
            ui_surface,
            "КАРТА УРОВНЕЙ ЭНВЕЛЛА",
            (VIRTUAL_WIDTH // 2, 15),
            color=PALETTE["text_gold"],
            size=13,
            bold=True,
            center=True,
        )
        self.engine.fonts.draw_text(
            ui_surface,
            f"Открыто: {unlocked} / {TOTAL_WORLD_LEVELS}  •  Пройдено: {len(prog.completed_levels)}  •  Монеты: {prog.coins}",
            (VIRTUAL_WIDTH // 2, 29),
            color=PALETTE["text_gold"] if prog.coins > 0 else PALETTE["text_muted"],
            size=8,
            center=True,
        )

        # Crisp node numbers & titles ONLY for unlocked visible nodes
        for node in self.nodes[:unlocked]:
            sx = node.x - cx
            if sx < 14 or sx > VIRTUAL_WIDTH - 14:
                continue
            self.engine.fonts.draw_text(ui_surface, str(node.num), (sx, node.y), color=(24, 18, 12) if node.num == 6 else PALETTE["text_light"], size=8, bold=True, center=True)
            title_y = node.y - 23 if node.num == 6 else node.y - 17
            self.engine.fonts.draw_text(
                ui_surface,
                node.name,
                (sx, title_y),
                color=(255, 226, 108) if (node.num == 6 or node.num == self.selected) else PALETTE["text_light"],
                size=8 if node.num == 6 else 7,
                bold=(node.num == 6 or node.num == self.selected),
                center=True,
            )
            if node.num == 6:
                self.engine.fonts.draw_text(ui_surface, "МАГАЗИН", (sx, node.y + 18), color=(255, 214, 92), size=7, bold=True, center=True)

        # Mysterious "НЕИЗВЕДАННЫЕ ЗЕМЛИ" label floating over deep clouds when scrolling right!
        front_sx = int(self._frontier_x() - cx)
        if unlocked < TOTAL_WORLD_LEVELS and front_sx < VIRTUAL_WIDTH - 110:
            label_x = max(front_sx + 100, VIRTUAL_WIDTH // 2)
            label_x = min(VIRTUAL_WIDTH - 110, label_x)
            self.engine.fonts.draw_text(
                ui_surface,
                f"НЕИЗВЕДАННЫЕ ЗЕМЛИ (УР. 2–{TOTAL_WORLD_LEVELS})" if unlocked == 1 else f"НЕИЗВЕДАННЫЕ ЗЕМЛИ (УР. {unlocked + 1}–{TOTAL_WORLD_LEVELS})",
                (label_x, 126),
                color=(124, 134, 172),
                size=9,
                bold=True,
                center=True,
            )

        # Left & Right on-screen scroll arrows so player immediately sees the map scrolls!
        if self.cam_x > 2.0:
            ar_l = pygame.Rect(4, 118, 20, 34)
            draw_panel(ui_surface, ar_l, bg=(18, 20, 32), border=PALETTE["panel_gold"], alpha=210)
            self.engine.fonts.draw_text(ui_surface, "<", ar_l.center, color=PALETTE["text_gold"], size=13, bold=True, center=True)
        if self.cam_x < self.max_cam_x - 2.0:
            ar_r = pygame.Rect(VIRTUAL_WIDTH - 24, 118, 20, 34)
            draw_panel(ui_surface, ar_r, bg=(18, 20, 32), border=PALETTE["panel_gold"], alpha=210)
            self.engine.fonts.draw_text(ui_surface, ">", ar_r.center, color=PALETTE["text_gold"], size=13, bold=True, center=True)

        # Slim continent minimap scroll bar above bottom panel
        bar_x, bar_y, bar_w, bar_h = 16 * UI_SCALE, (VIRTUAL_HEIGHT - 61) * UI_SCALE, (VIRTUAL_WIDTH - 32) * UI_SCALE, 4 * UI_SCALE
        pygame.draw.rect(ui_surface, (24, 26, 40), (bar_x, bar_y, bar_w, bar_h))
        if self.max_cam_x > 0:
            thumb_w = max(24 * UI_SCALE, int(bar_w * (VIRTUAL_WIDTH / self.map_width)))
            thumb_x = bar_x + int((bar_w - thumb_w) * (self.cam_x / self.max_cam_x))
            pygame.draw.rect(ui_surface, PALETTE["panel_gold"], (thumb_x, bar_y, thumb_w, bar_h))

        # Bottom Info & Rewards Panel
        sel_node = self.nodes[self.selected - 1]
        info = pygame.Rect(16, VIRTUAL_HEIGHT - 54, VIRTUAL_WIDTH - 32, 46)
        draw_panel(ui_surface, info, bg=PALETTE["panel_dark"], border=PALETTE["panel_gold"], accent_top=(156, 36, 44))

        req_h = required_heroes_for_level(sel_node.num)
        done_h = prog.completed_heroes_for_level(sel_node.num)
        status = "ПРОЙДЕН" if sel_node.num in prog.completed_levels else f"ОТКРЫТ ({len(done_h)}/{len(req_h)} героев)"
        st_col = PALETTE["vic_green"] if sel_node.num in prog.completed_levels else PALETTE["text_gold"]
        self.engine.fonts.draw_text(
            ui_surface,
            f"Уровень {sel_node.num}: {sel_node.name}   [{status}]",
            (info.x + 10, info.y + 6),
            color=st_col,
            size=10,
            bold=True,
        )
        self.engine.fonts.draw_text(ui_surface, sel_node.subtitle, (info.x + 10, info.y + 20), color=PALETTE["text_light"], size=8)

        # Show per-hero completion checklist for this level so player sees who still needs to clear it!
        hero_tags = []
        for hid in req_h:
            hname = HERO_MAP[hid].name if hid in HERO_MAP else hid
            hero_tags.append(f"[{hname}]" if hid in done_h else hname)
        self.engine.fonts.draw_text(
            ui_surface,
            "Герои: " + " • ".join(hero_tags),
            (info.x + 10, info.y + 33),
            color=PALETTE["vic_green"] if len(done_h) >= len(req_h) else (216, 206, 178),
            size=7,
            bold=(len(done_h) >= len(req_h)),
        )

        rewards = []
        if prog.art_sword_unlocked:
            rewards.append("Меч Арта")
        if prog.phil_freezeball_unlocked:
            rewards.append("Фризболл")
        if prog.get_hero_level("phil") >= 3:
            rewards.append("Энергоболл")
        rew_txt = "Награды: " + (", ".join(rewards) if rewards else "пока нет")
        self.engine.fonts.draw_text(ui_surface, rew_txt, (info.right - 10, info.y + 7), color=PALETTE["vic_green"] if rewards else PALETTE["text_muted"], size=8, bold=bool(rewards), right=True)
        self.engine.fonts.draw_text(
            ui_surface,
            "A/D/мышь — карта • Enter/Клик — играть",
            (info.right - 10, info.y + 33),
            color=PALETTE["text_muted"],
            size=7,
            right=True,
        )

        # Optional Part I Finale replay badge in top-right once Level 25 is cleared
        if (25 in prog.completed_levels) or bool(prog.completed_heroes_for_level(25)):
            finale_btn = pygame.Rect(VIRTUAL_WIDTH - 96, 10, 86, 20)
            hovered = finale_btn.collidepoint(self.engine.input.mouse_pos)
            draw_panel(
                ui_surface,
                finale_btn,
                bg=(34, 24, 14) if hovered else (18, 18, 30),
                border=PALETTE["text_gold"] if hovered else PALETTE["panel_gold"],
                accent_top=PALETTE["text_gold"],
            )
            self.engine.fonts.draw_text(
                ui_surface,
                ">> Финал I [F]",
                finale_btn.center,
                color=PALETTE["text_gold"],
                size=7,
                bold=True,
                center=True,
            )

        if self.notice_timer > 0.0:
            self.engine.fonts.draw_text(ui_surface, self.notice, (VIRTUAL_WIDTH // 2, 46), color=PALETTE["danger"], size=9, bold=True, center=True)
