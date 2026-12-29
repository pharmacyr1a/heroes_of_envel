"""Combat Visuals & Feel 2.0 — Pure Visual Polish (Zero Balance/Input Changes, Locked 60 FPS!).

Provides:
- True 16-bit crescent blade slashes with 3-phase alternating choreography (down / up / spin finisher)
- Directional speed-line hit sparks & 4-point impact stars (+ anime diagonal kill slash!)
- Crisp enemy attack windup danger telegraph spark (`!` star + converging ring)
- Inline enemy HP bars (with white trailing damage ghost bar & shield pip) when wounded
- Pre-baked HD screen-edge damage vignette, crit flash, and low-HP pulse overlays
"""

from __future__ import annotations

import math
from typing import Dict

import pygame

from src.core.settings import PALETTE, UI_SCALE, VIRTUAL_HEIGHT, VIRTUAL_WIDTH

# States that signal an imminent enemy attack across all 20 levels!
WINDUP_STATES = frozenset(
    {
        "windup",
        "slam_windup",
        "sweep_windup",
        "whip_windup",
        "arm_windup",
        "tentacle_windup",
        "beam_windup",
        "charge_windup",
        "remote_windup",
        "shoot_windup",
        "eye_windup",
        "tongue_windup",
    }
)


def _scale_col(col: tuple[int, int, int], k: float) -> tuple[int, int, int]:
    return (
        max(0, min(255, int(col[0] * k))),
        max(0, min(255, int(col[1] * k))),
        max(0, min(255, int(col[2] * k))),
    )


def render_crescent_slash(surface: pygame.Surface, sl, cx: int, cy: int) -> None:
    """Renders a tapered, razor-sharp 16-bit crescent blade slash with outer glow & bright white edge."""
    prog = 1.0 - max(0.0, min(1.0, sl.life / max(0.001, sl.max_life)))
    fade = max(0.22, 1.0 - prog * 0.78)
    sx = sl.x - cx
    sy = sl.y - cy
    f = 1.0 if sl.facing >= 0 else -1.0

    # Sweep angle & shape vary across the 3-step visual choreography!
    style = getattr(sl, "style", "down")
    rad_x = sl.radius * (1.28 if style == "spin" else (1.12 if sl.heavy else 1.02))
    rad_y = sl.radius * (0.64 if style == "spin" else 0.96)

    if style == "up":
        a0, a1 = 1.25, -1.18
    elif style == "spin":
        a0, a1 = -1.65, 1.55
    elif style == "sonic":
        a0, a1 = -1.05, 1.05
    else:
        a0, a1 = -1.25, 1.18

    # Dynamic animated sweep head leading the blade across the arc!
    sweep_end = a0 + (a1 - a0) * min(1.0, 0.35 + prog * 1.15)
    sweep_start = a0 + (a1 - a0) * max(0.0, (prog - 0.18) * 0.95)

    steps = 11
    outer_pts = []
    inner_pts = []
    core_pts = []
    thickness_peak = (8.5 if style == "spin" else (7.0 if sl.heavy else 5.2)) * (1.0 - prog * 0.45)

    for i in range(steps + 1):
        u = i / steps
        ang = sweep_start + (sweep_end - sweep_start) * u
        # Taper cleanly to razor points at both ends (strongest near leading edge u~0.72)
        taper = math.sin(u * math.pi) ** 0.72 * (0.65 + 0.55 * u)
        thick = max(0.8, thickness_peak * taper)

        ca = math.cos(ang) * f
        sa = math.sin(ang)
        ox = sx + ca * rad_x
        oy = sy + sa * rad_y
        ix = sx + ca * max(2.0, rad_x - thick)
        iy = sy + sa * max(2.0, rad_y - thick * 0.85)
        mx = sx + ca * max(2.0, rad_x - thick * 0.36)
        my = sy + sa * max(2.0, rad_y - thick * 0.34)
        outer_pts.append((int(ox), int(oy)))
        inner_pts.append((int(ix), int(iy)))
        core_pts.append((int(mx), int(my)))

    poly = outer_pts + list(reversed(inner_pts))
    if len(poly) >= 4:
        c_outer = _scale_col(sl.color, fade)
        c_core = _scale_col(sl.core_color, min(1.0, fade * 1.15))
        pygame.draw.polygon(surface, c_outer, poly)
        if len(core_pts) >= 2:
            pygame.draw.lines(surface, c_core, False, core_pts, 2 if (sl.heavy or style == "spin") else 1)
        if len(outer_pts) >= 2:
            pygame.draw.lines(surface, (255, 255, 246), False, outer_pts[len(outer_pts) // 2 :], 1)

    # Extra echoing inner blade ribbon on 3rd spin finisher or musical sonic slash!
    if style in ("spin", "sonic") and len(inner_pts) >= 3:
        echo_pts = [
            (int(sx + (px - sx) * 0.74), int(sy + (py - sy) * 0.74))
            for (px, py) in outer_pts[1:-1]
        ]
        if len(echo_pts) >= 2:
            pygame.draw.lines(surface, _scale_col(sl.core_color, fade * 0.85), False, echo_pts, 1)


def render_impact_sparks_and_stars(surface: pygame.Surface, particles, cx: int, cy: int) -> None:
    """Draws fast directional hit speed-lines & 4-point impact stars / kill finisher cuts."""
    for sp in particles.sparks:
        k = max(0.0, sp.life / max(0.001, sp.max_life))
        spd = math.hypot(sp.vx, sp.vy)
        if spd < 1.0:
            continue
        nx, ny = sp.vx / spd, sp.vy / spd
        cur_len = sp.length * (0.35 + 0.65 * k)
        x1 = int(sp.x - cx)
        y1 = int(sp.y - cy)
        x0 = int(x1 - nx * cur_len)
        y0 = int(y1 - ny * cur_len)
        if -24 <= x1 <= VIRTUAL_WIDTH + 24 and -24 <= y1 <= VIRTUAL_HEIGHT + 24:
            pygame.draw.line(surface, _scale_col(sp.color, 0.35 + 0.65 * k), (x0, y0), (x1, y1), sp.thickness)

    for st in particles.stars:
        k = max(0.0, st.life / max(0.001, st.max_life))
        sx, sy = int(st.x - cx), int(st.y - cy)
        if not (-48 <= sx <= VIRTUAL_WIDTH + 48 and -48 <= sy <= VIRTUAL_HEIGHT + 48):
            continue
        r_main = max(3, int(st.radius * (1.28 - 0.55 * k)))
        r_cross = max(2, int(r_main * 0.58))
        c_out = _scale_col(st.color, min(1.0, k * 1.2))
        c_in = _scale_col(st.core_color, min(1.0, k * 1.35))

        if st.finisher:
            # Dramatic anime diagonal finisher cut slicing across the defeated foe!
            ang = -0.58 + st.angle
            dx = int(math.cos(ang) * r_main * 1.85)
            dy = int(math.sin(ang) * r_main * 1.85)
            pygame.draw.line(surface, c_out, (sx - dx, sy - dy), (sx + dx, sy + dy), 3 if k > 0.45 else 2)
            pygame.draw.line(surface, c_in, (sx - int(dx * 0.8), sy - int(dy * 0.8)), (sx + int(dx * 0.8), sy + int(dy * 0.8)), 1)

        # Crisp 4-point contact star
        pygame.draw.line(surface, c_out, (sx - r_main, sy), (sx + r_main, sy), 2 if k > 0.5 else 1)
        pygame.draw.line(surface, c_out, (sx, sy - r_main), (sx, sy + r_main), 2 if k > 0.5 else 1)
        pygame.draw.line(surface, c_in, (sx - r_cross, sy - r_cross), (sx + r_cross, sy + r_cross), 1)
        pygame.draw.line(surface, c_in, (sx - r_cross, sy + r_cross), (sx + r_cross, sy - r_cross), 1)
        if k > 0.55:
            pygame.draw.circle(surface, c_in, (sx, sy), max(2, int(3.5 * k)))


def render_enemy_telegraph(surface: pygame.Surface, enemy, cx: int, cy: int, t: float) -> None:
    """Draws a crisp crimson-gold danger flash spark when any enemy enters its attack windup!"""
    if not getattr(enemy, "alive", False):
        return
    st = getattr(enemy, "state", "")
    if st not in WINDUP_STATES:
        return
    ex = int(enemy.box.centerx - cx)
    ey = int(enemy.y - 7 - cy)
    if not (-20 <= ex <= VIRTUAL_WIDTH + 20 and -20 <= ey <= VIRTUAL_HEIGHT + 20):
        return
    pulse = 0.5 + 0.5 * math.sin(t * 28.0)
    r = int(5 + pulse * 4)
    col = (255, 86, 68) if int(t * 16.0) % 2 == 0 else (255, 224, 92)
    # 4-point danger star + crisp contracting ring
    pygame.draw.line(surface, col, (ex - r, ey), (ex + r, ey), 2)
    pygame.draw.line(surface, col, (ex, ey - r), (ex, ey + r), 2)
    pygame.draw.line(surface, (255, 252, 232), (ex - r // 2, ey - r // 2), (ex + r // 2, ey + r // 2), 1)
    pygame.draw.line(surface, (255, 252, 232), (ex - r // 2, ey + r // 2), (ex + r // 2, ey - r // 2), 1)
    ring_r = max(3, int(11 - pulse * 5))
    pygame.draw.circle(surface, col, (ex, ey), ring_r, 1)


def render_enemy_inline_hp_bar(
    surface: pygame.Surface,
    enemy,
    cx: int,
    cy: int,
    trail_hp: Dict[int, float],
    dt: float,
) -> None:
    """Draws a sleek overhead HP bar (with white ghost-damage trail & shield pip) on wounded regular enemies."""
    if not getattr(enemy, "alive", False):
        return
    max_hp = getattr(enemy, "max_hp", 0)
    hp = getattr(enemy, "hp", 0)
    if max_hp <= 1 or hp >= max_hp:
        return
    # Skip large bosses that already display full HD boss bars in HUD!
    if max_hp >= 200:
        return

    eid = id(enemy)
    cur_trail = trail_hp.get(eid, float(hp))
    if cur_trail > hp:
        cur_trail = max(float(hp), cur_trail - max(18.0, max_hp * 0.75) * dt)
    else:
        cur_trail = float(hp)
    trail_hp[eid] = cur_trail

    bw = max(20, min(36, int(enemy.w) + 6))
    bx = int(enemy.box.centerx - bw * 0.5 - cx)
    by = int(enemy.y - 7 - cy)
    if not (-40 <= bx <= VIRTUAL_WIDTH + 40 and 4 <= by <= VIRTUAL_HEIGHT - 8):
        return

    # Dark crisp frame
    pygame.draw.rect(surface, (14, 12, 20), (bx - 1, by - 1, bw + 2, 5))
    pygame.draw.rect(surface, (52, 20, 26), (bx, by, bw, 3))
    # Trailing white-gold ghost damage bar!
    tw = int(bw * max(0.0, min(1.0, cur_trail / max(1, max_hp))))
    if tw > 0:
        pygame.draw.rect(surface, (255, 232, 168), (bx, by, tw, 3))
    # Actual remaining HP bar
    fw = int(bw * max(0.0, min(1.0, hp / max(1, max_hp))))
    if fw > 0:
        pygame.draw.rect(surface, (236, 62, 68), (bx, by, fw, 3))
        pygame.draw.line(surface, (255, 148, 132), (bx, by), (bx + fw - 1, by), 1)

    # Optional thin cyan/crimson shield bar right below HP if enemy has an intact shield!
    sh_hp = getattr(enemy, "shield_hp", 0)
    sh_max = getattr(enemy, "shield_max_hp", 0)
    if sh_hp > 0 and sh_max > 0:
        sw = int(bw * min(1.0, sh_hp / sh_max))
        sc = (246, 64, 78) if "Crimson" in type(enemy).__name__ else (68, 240, 224)
        pygame.draw.rect(surface, (14, 18, 26), (bx - 1, by + 4, bw + 2, 3))
        if sw > 0:
            pygame.draw.rect(surface, sc, (bx, by + 4, sw, 2))


class CombatScreenFX:
    """Pre-baked HD screen-edge combat overlays (damage vignette, crit rim flash, low-HP heartbeat,
    subtle anime speedlines on sprint/finishers, and brief boss-kill dramatic spotlight).
    Zero per-frame allocations -> locked 60 FPS!"""

    def __init__(self) -> None:
        w = VIRTUAL_WIDTH * UI_SCALE
        h = VIRTUAL_HEIGHT * UI_SCALE
        self._w = w
        self._h = h
        self._dmg_edges = self._bake_edge_vignette(w, h, (226, 28, 42), thickness=30)
        self._crit_edges = self._bake_edge_vignette(w, h, (255, 220, 96), thickness=18)
        self._spot_overlay = pygame.Surface((w, h), pygame.SRCALPHA)

    @staticmethod
    def _bake_edge_vignette(w: int, h: int, color: tuple[int, int, int], thickness: int) -> pygame.Surface:
        surf = pygame.Surface((w, h), pygame.SRCALPHA)
        for i in range(thickness):
            k = (1.0 - i / thickness) ** 1.8
            alpha = int(165 * k)
            if alpha <= 0:
                continue
            pygame.draw.rect(surf, (*color, alpha), (i, i, w - i * 2, h - i * 2), 1)
        return surf

    def render_speedlines(self, ui_surface: pygame.Surface, strength: float, t: float) -> None:
        """Crisp translucent anime speedlines along screen edges during sprints & finishers."""
        if strength <= 0.02:
            return
        w, h = self._w, self._h
        alpha = min(140, int(120 * strength))
        col = (242, 248, 255, alpha)
        for i in range(10):
            phase = (t * 28.0 + i * 1.73) % 1.0
            y = int(((i * 0.105 + 0.04) % 1.0) * h)
            length = int((42 + phase * 68) * strength)
            if i % 2 == 0:
                x0 = int(phase * 18)
                pygame.draw.line(ui_surface, col, (x0, y), (x0 + length, y), 2 if i % 3 == 0 else 1)
            else:
                x1 = w - int(phase * 18)
                pygame.draw.line(ui_surface, col, (x1 - length, y), (x1, y), 2 if i % 3 == 0 else 1)

    def render_finisher_spotlight(
        self,
        ui_surface: pygame.Surface,
        strength: float,
        focus_screen_pos: tuple[int, int],
    ) -> None:
        """Brief 0.15s dramatic spotlight dimming around the hero & defeated boss on the killing blow."""
        if strength <= 0.02:
            return
        self._spot_overlay.fill((6, 8, 16, min(148, int(140 * strength))))
        fx, fy = int(focus_screen_pos[0] * UI_SCALE), int(focus_screen_pos[1] * UI_SCALE)
        rad = int(96 * UI_SCALE * (0.85 + 0.25 * (1.0 - strength)))
        pygame.draw.circle(self._spot_overlay, (0, 0, 0, 0), (fx, fy), rad)
        pygame.draw.circle(self._spot_overlay, (255, 232, 148, min(90, int(80 * strength))), (fx, fy), rad, 3)
        ui_surface.blit(self._spot_overlay, (0, 0))

    def render(
        self,
        ui_surface: pygame.Surface,
        damage_flash: float,
        crit_flash: float,
        low_hp_ratio: float,
        t: float,
    ) -> None:
        # Soft heartbeat edge pulse when hero is critically wounded (< 30% HP)
        low_a = 0.0
        if 0.0 < low_hp_ratio <= 0.30:
            beat = max(0.0, math.sin(t * 5.2)) ** 3
            low_a = 0.18 + 0.26 * beat

        red_strength = max(damage_flash, low_a)
        if red_strength > 0.01:
            self._dmg_edges.set_alpha(min(235, int(235 * red_strength)))
            ui_surface.blit(self._dmg_edges, (0, 0))

        if crit_flash > 0.01:
            self._crit_edges.set_alpha(min(175, int(175 * crit_flash)))
            ui_surface.blit(self._crit_edges, (0, 0))
