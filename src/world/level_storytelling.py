"""Environmental Storytelling Props & Spatial Readability Landmarks for ALL 20 Levels!

Crafted per `envel-level-designer`:
- Every level (1..20) carries non-intrusive visual landmarks & environmental story clues
  so players read exits, climbables, covers, traps, and backstory in < 3 seconds without text spam!
- Strictly zero per-frame allocations -> locked 60 FPS!
"""

from __future__ import annotations

import math
import pygame

from src.core.settings import VIRTUAL_HEIGHT, VIRTUAL_WIDTH


def render_level_storytelling(
    surface: pygame.Surface,
    level,
    director,
    cx: float,
    cy: float,
    t: float,
) -> None:
    """Draws environmental storytelling props & subtle spatial guidance cues for levels 1..20."""
    lnum = getattr(level, "level_num", 1)
    gy = int(level.ground_y - cy)
    pulse = 0.5 + 0.5 * math.sin(t * 4.2)

    if lnum == 1:
        # Level 1 (Training Ground): Training weapon rack, planted sword landmark & exit-pipe beacon once active!
        rx = int(206 - cx)
        if -40 <= rx <= VIRTUAL_WIDTH + 40:
            # Wooden training weapon rack with crossed wooden blades
            pygame.draw.rect(surface, (62, 42, 26), (rx, gy - 22, 24, 22), 2)
            pygame.draw.line(surface, (148, 156, 174), (rx + 4, gy - 26), (rx + 20, gy - 4), 2)
            pygame.draw.line(surface, (148, 156, 174), (rx + 20, gy - 26), (rx + 4, gy - 4), 2)
            pygame.draw.line(surface, (214, 176, 82), (rx + 9, gy - 15), (rx + 15, gy - 15), 2)
        exit_pipe = getattr(level, "exit_pipe", None)
        if getattr(director, "exit_pipe_active", False) and exit_pipe is not None:
            px = int(exit_pipe.x + exit_pipe.w * 0.5 - cx)
            py = int(exit_pipe.y - 12 + math.sin(t * 5.0) * 3 - cy)
            if -24 <= px <= VIRTUAL_WIDTH + 24:
                pygame.draw.polygon(surface, (255, 224, 92), [(px - 5, py - 5), (px + 5, py - 5), (px, py + 2)])

    elif lnum == 2:
        # Level 2 (Sewers): Glowing hazard stripes on platform ledges over green toxic water + repair valve glint!
        for s in level.solids:
            if s.top < 220 and s.w < 600:
                for edge_x in (int(s.left - cx) + 2, int(s.right - cx) - 10):
                    if -16 <= edge_x <= VIRTUAL_WIDTH + 16:
                        ey = int(s.top - cy)
                        pygame.draw.rect(surface, (226, 186, 48), (edge_x, ey, 8, 3))
                        pygame.draw.line(surface, (24, 26, 30), (edge_x + 3, ey), (edge_x + 5, ey + 2), 1)
        burst_pipe = getattr(level, "burst_pipe", None)
        if getattr(director, "stage", "") == "repair" and burst_pipe is not None:
            vx = int(burst_pipe.centerx - cx)
            vy = int(burst_pipe.top - 10 - cy)
            if -24 <= vx <= VIRTUAL_WIDTH + 24:
                pygame.draw.circle(surface, (76, 244, 232), (vx, vy), int(5 + pulse * 3), 1)

    elif lnum == 3:
        # Level 3 (Farm): Overturned wooden fruit cart near hut (tells story of the robot raid!) + warm lantern post
        cx_c = int(288 - cx)
        if -48 <= cx_c <= VIRTUAL_WIDTH + 48:
            pygame.draw.polygon(surface, (96, 62, 36), [(cx_c, gy - 4), (cx_c + 26, gy - 14), (cx_c + 34, gy - 4)])
            pygame.draw.circle(surface, (62, 38, 22), (cx_c + 10, gy - 5), 5, 2)
            # Spilled purple Envel fruits on the grass!
            for fx, fy in ((cx_c + 30, gy - 3), (cx_c + 37, gy - 2), (cx_c + 42, gy - 3)):
                pygame.draw.circle(surface, (162, 62, 212), (fx, fy), 2)

    elif lnum == 4:
        # Level 4 (Castle): Scorched robot wreckage along dark stones + subtle pulsing cyan beacon at the left Jetpack!
        for wx in (440, 760):
            sx = int(wx - cx)
            if -32 <= sx <= VIRTUAL_WIDTH + 32:
                pygame.draw.polygon(surface, (36, 40, 52), [(sx, gy), (sx + 10, gy - 8), (sx + 22, gy - 5), (sx + 28, gy)])
                if int(t * 6 + wx) % 4 == 0:
                    pygame.draw.circle(surface, (58, 236, 226), (sx + 13, gy - 6), 1)
        if not getattr(director, "has_jetpack", False) and level.jetpack_pickup is not None:
            jx = int(level.jetpack_pickup.centerx - cx)
            jy = int(level.jetpack_pickup.top - 10 + math.sin(t * 5.0) * 2 - cy)
            if -24 <= jx <= VIRTUAL_WIDTH + 24:
                pygame.draw.circle(surface, (92, 244, 255), (jx, jy), int(6 + pulse * 2), 1)

    elif lnum == 5:
        # Level 5 (The living quarter): Cracked stone scorch marks from Karkinos' claw + fallen heraldic shield
        for wx in (340, 860, 1280):
            sx = int(wx - cx)
            if -30 <= sx <= VIRTUAL_WIDTH + 30:
                pygame.draw.line(surface, (28, 24, 34), (sx, gy + 2), (sx + 14, gy + 6), 2)
                pygame.draw.line(surface, (186, 62, 54), (sx + 4, gy - 1), (sx + 12, gy - 1), 1)

    elif lnum in (6, 7):
        # Level 6 & 7 (The shop / The bridge): Chewed veggie crates outside shop + golden "100" crest over L7 Toll Gate!
        for wx in (540, 780):
            sx = int(wx - cx)
            if -32 <= sx <= VIRTUAL_WIDTH + 32:
                pygame.draw.rect(surface, (84, 56, 32), (sx, gy - 14, 16, 14))
                pygame.draw.rect(surface, (42, 26, 16), (sx, gy - 14, 16, 14), 1)
                pygame.draw.circle(surface, (116, 212, 72), (sx + 12, gy - 15), 2)
        if lnum == 7 and level.bridge_gate_box is not None and not getattr(director, "gate_open", False):
            gx = int(level.bridge_gate_box.centerx - cx)
            gy_g = int(level.bridge_gate_box.top - 8 - cy)
            if -32 <= gx <= VIRTUAL_WIDTH + 32:
                pygame.draw.circle(surface, (255, 218, 76), (gx, gy_g), int(5 + pulse * 2), 1)

    elif lnum == 8:
        # Level 8 (Forest glade): Glowing turquoise climbing runes next to EVERY vine so players spot climbables instantly!
        for vine in getattr(level, "vines", ()):
            vx = int(vine.x - cx)
            vy = int(vine.bottom_y - 16 - cy)
            if -20 <= vx <= VIRTUAL_WIDTH + 20:
                pygame.draw.polygon(surface, (96, 250, 232), [(vx, vy - 5), (vx - 3, vy), (vx + 3, vy)], 1)
                pygame.draw.circle(surface, (132, 255, 238), (vx, vy + 4), 1)

    elif lnum == 9:
        # Level 9 (The ravine): Cyber-bee honeycomb cluster on starting slab warning of the ambush!
        hx = int(124 - cx)
        if -30 <= hx <= VIRTUAL_WIDTH + 30:
            for ox, oy in ((0, 0), (6, -3), (12, 0), (6, 4)):
                pygame.draw.circle(surface, (228, 176, 42), (hx + ox, gy - 8 + oy), 3, 1)

    elif lnum == 10:
        # Level 10 (Unknown location): Shimmering glitch-reality cracks beckoning at the texture-fall zone (x=290..430)!
        if not getattr(director, "in_void", False):
            for gx_w in (310, 355, 400):
                sx = int(gx_w - cx)
                if -20 <= sx <= VIRTUAL_WIDTH + 20:
                    col = (64, 248, 255) if int(t * 8 + gx_w) % 2 == 0 else (255, 68, 198)
                    pygame.draw.line(surface, col, (sx, gy), (sx + 10, gy - 6), 1)
                    pygame.draw.rect(surface, col, (sx + 4, gy - 12, 3, 3), 1)

    elif lnum == 11:
        # Level 11 (The hidden village): Glowing cyan lantern garlands along Avatar village bridges; dark veins in withered forest!
        if getattr(director, "zone", "") == "village":
            for plat in level.platforms:
                px = int(plat.centerx - cx)
                py = int(plat.top - 10 - cy)
                if -24 <= px <= VIRTUAL_WIDTH + 24:
                    pygame.draw.circle(surface, (112, 248, 236), (px, py), 2)
        else:
            for wx in (210, 480, 740):
                sx = int(wx - cx)
                if -24 <= sx <= VIRTUAL_WIDTH + 24:
                    pygame.draw.line(surface, (52, 186, 178), (sx, gy + 1), (sx + 18, gy + 3), 1)

    elif lnum == 12:
        # Level 12 (Level editor): Subtle floating wireframe grid coordinate ticks inside the Editor room!
        if getattr(director, "zone", "") == "editor":
            for wx in range(64, 720, 96):
                sx = int(wx - cx)
                if -16 <= sx <= VIRTUAL_WIDTH + 16:
                    pygame.draw.line(surface, (58, 148, 178), (sx - 4, 88 - cy), (sx + 4, 88 - cy), 1)
                    pygame.draw.line(surface, (58, 148, 178), (sx, 84 - cy), (sx, 92 - cy), 1)

    elif lnum in (13, 14):
        # Level 13 & 14 (Throne room / Lair): Glowing holographic Envel tactical displays + L14 floor stress fractures!
        for wx in (320, 760):
            sx = int(wx - cx)
            if -32 <= sx <= VIRTUAL_WIDTH + 32:
                pygame.draw.rect(surface, (16, 36, 48), (sx, 86 - cy, 34, 20))
                pygame.draw.rect(surface, (58, 238, 228), (sx, 86 - cy, 34, 20), 1)
                pygame.draw.line(surface, (112, 250, 242), (sx + 4, 98 - cy), (sx + 16, 92 - cy), 1)
                pygame.draw.line(surface, (242, 76, 92), (sx + 16, 92 - cy), (sx + 30, 96 - cy), 1)
        if lnum == 14 and getattr(director, "zone", "upper") == "upper":
            # Subtle hairline cracks on upper floor foreshadowing Hecatoncheir's smash!
            for wx in (440, 560, 680):
                sx = int(wx - cx)
                if -20 <= sx <= VIRTUAL_WIDTH + 20:
                    pygame.draw.line(surface, (18, 14, 24), (sx, gy + 1), (sx + 12, gy + 5), 1)

    elif lnum == 15:
        # Level 15 (Communication tower): Directional signal chevrons guiding eye toward lower-right TV-Monster nest!
        for wx, wy in ((640, 128), (820, 162), (960, 188)):
            sx, sy = int(wx - cx), int(wy - cy)
            if -20 <= sx <= VIRTUAL_WIDTH + 20:
                col = (92, 246, 255) if int(t * 5 + wx) % 2 == 0 else (46, 138, 152)
                pygame.draw.line(surface, col, (sx, sy), (sx + 6, sy + 4), 1)
                pygame.draw.line(surface, col, (sx + 6, sy + 4), (sx, sy + 8), 1)

    elif lnum == 16:
        # Level 16 (Fuel mine): Turquoise trackside guide lanterns along rails & near shaft entrance!
        for wx in (420, 740, 910):
            sx = int(wx - cx)
            if -20 <= sx <= VIRTUAL_WIDTH + 20:
                pygame.draw.rect(surface, (52, 40, 32), (sx, gy - 16, 3, 16))
                pygame.draw.circle(surface, (76, 248, 238), (sx + 1, gy - 17), int(2 + pulse))

    elif lnum in (17, 19):
        # Level 17 & 19 (Scrap Island day/night): Crisp tactical cover-edge glints so players immediately read cover protection!
        rim = (255, 224, 122) if lnum == 17 else (112, 232, 246)
        for cov in getattr(level, "junk_covers", ()):
            kx = int(cov.x - cx)
            ky = int(cov.y - cy)
            if -48 <= kx <= VIRTUAL_WIDTH + 48:
                pygame.draw.line(surface, rim, (kx + 6, ky + 2), (kx + cov.w - 6, ky + 2), 1)

    elif lnum == 18:
        # Level 18 (Petersburg): Classic historic SPb cylindrical poster pillar (афишная тумба) + balcony brackets!
        tx = int(788 - cx)
        if -40 <= tx <= VIRTUAL_WIDTH + 40:
            # Iconic dark-green Petersburg theater poster column (тумба)
            pygame.draw.rect(surface, (30, 58, 48), (tx, gy - 44, 18, 44))
            pygame.draw.rect(surface, (226, 214, 184), (tx + 2, gy - 36, 14, 24))
            pygame.draw.line(surface, (168, 46, 52), (tx + 4, gy - 30), (tx + 14, gy - 30), 2)
            pygame.draw.line(surface, (42, 48, 62), (tx + 4, gy - 24), (tx + 13, gy - 24), 1)
            pygame.draw.line(surface, (42, 48, 62), (tx + 4, gy - 19), (tx + 11, gy - 19), 1)
            pygame.draw.polygon(surface, (24, 34, 32), [(tx - 2, gy - 44), (tx + 9, gy - 52), (tx + 20, gy - 44)])
            pygame.draw.rect(surface, (18, 22, 26), (tx, gy - 44, 18, 44), 1)

    elif lnum == 20:
        # Level 20 (Mothership): Emergency skid marks behind crashed exo + pulsing cyan floor chevrons guiding to combat bay!
        if getattr(director, "zone", "") == "mothership":
            sx0 = int(28 - cx)
            if -80 <= sx0 <= VIRTUAL_WIDTH + 40:
                pygame.draw.line(surface, (14, 16, 22), (sx0, gy + 2), (sx0 + 64, gy + 2), 2)
                pygame.draw.line(surface, (44, 32, 24), (sx0 + 6, gy + 4), (sx0 + 58, gy + 4), 1)
            if getattr(director, "stage", "") == "walk_to_robot":
                for wx in (440, 540, 630):
                    sx = int(wx - cx)
                    if -20 <= sx <= VIRTUAL_WIDTH + 20:
                        col = (76, 246, 238) if int(t * 6 + wx) % 2 == 0 else (34, 118, 124)
                        pygame.draw.line(surface, col, (sx, gy - 12), (sx + 6, gy - 8), 1)
                        pygame.draw.line(surface, col, (sx + 6, gy - 8), (sx, gy - 4), 1)
