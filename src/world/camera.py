"""Studio-grade smooth side-scrolling camera:
- Velocity-aware exponentially-damped lookahead (zero snap-jolt when turning around!)
- Calm vertical jump deadzone (locks smoothly to floor/balcony transitions without bounce seasickness)
- Exponentially-decaying trauma screen shake & directional elastic recoil / landing nod
- 100% frame-rate-independent damping (`1 - exp(-k * dt)`) and full backwards compatibility.
"""

from __future__ import annotations

import math
import random

from src.core.settings import VIRTUAL_HEIGHT, VIRTUAL_WIDTH


class Camera:
    def __init__(self, world_width: int, world_height: int) -> None:
        self.world_width = world_width
        self.world_height = world_height
        self.x = 0.0
        self.y = 0.0
        self.shake_timer = 0.0
        self.shake_duration = 0.14
        self.shake_intensity = 0.0
        self._shake_phase = 0.0
        self.offset_x = 0
        self.offset_y = 0
        self.kick_x = 0.0
        self.kick_y = 0.0
        self.shake_scale = 1.0
        # Smooth lookahead & vertical floor anchor (zero snap on quick turns or small hops!)
        self._lookahead_x = 30.0
        self._anchor_y = 0.0
        self._anchor_init = False

    def snap_to(self, target_x: float, target_y: float, facing: int = 1) -> None:
        self._lookahead_x = float(facing) * 28.0
        self._anchor_y = float(target_y)
        self._anchor_init = True
        self.x = self._clamp_x(target_x + self._lookahead_x - VIRTUAL_WIDTH * 0.5)
        self.y = self._clamp_y(target_y - VIRTUAL_HEIGHT * 0.56)
        self.kick_x = 0.0
        self.kick_y = 0.0

    def add_shake(self, intensity: float = 2.5, duration: float = 0.14) -> None:
        if self.shake_scale <= 0.0:
            return
        scaled = intensity * self.shake_scale
        if scaled >= self.shake_intensity or self.shake_timer <= 0.02:
            self.shake_intensity = max(self.shake_intensity, scaled)
            self.shake_duration = max(0.05, max(self.shake_duration, duration))
        self.shake_timer = max(self.shake_timer, duration)

    def add_kick(self, dx: float, dy: float = 0.0) -> None:
        """Directional elastic recoil kick along the strike vector (visual combat punch!)."""
        if self.shake_scale <= 0.0:
            return
        self.kick_x = max(-9.0, min(9.0, self.kick_x + dx * self.shake_scale))
        self.kick_y = max(-6.5, min(6.5, self.kick_y + dy * self.shake_scale))

    def add_landing_nod(self, impact_speed: float) -> None:
        """Subtle elastic downward camera nod when landing from a high ledge or balcony."""
        if self.shake_scale <= 0.0:
            return
        if impact_speed > 210.0:
            nod = min(4.2, (impact_speed - 210.0) / 85.0) * self.shake_scale
            self.kick_y = max(-6.5, min(6.5, self.kick_y + nod))

    def _clamp_x(self, val: float) -> float:
        return max(0.0, min(float(max(0, self.world_width - VIRTUAL_WIDTH)), val))

    def _clamp_y(self, val: float) -> float:
        return max(0.0, min(float(max(0, self.world_height - VIRTUAL_HEIGHT)), val))

    def update(
        self,
        dt: float,
        target_x: float,
        target_y: float,
        facing: int = 1,
        on_ground: bool = True,
        vx: float = 0.0,
    ) -> None:
        dt = max(0.0, min(0.05, float(dt)))
        if not self._anchor_init:
            self._anchor_y = float(target_y)
            self._anchor_init = True

        # 1. Velocity-aware smooth lookahead (never snaps when tapping left/right!)
        speed_boost = min(14.0, abs(vx) * 0.08)
        desired_look = float(facing) * (28.0 + speed_boost)
        # Slower pan when reversing direction so rapid combat turns feel rock-steady!
        look_rate = 3.6 if (desired_look * self._lookahead_x < 0.0) else 5.8
        self._lookahead_x += (desired_look - self._lookahead_x) * (1.0 - math.exp(-look_rate * dt))

        # 2. Calm vertical floor tracking: stay steady during small hops, glide smoothly onto new ledges/flight!
        if on_ground:
            self._anchor_y += (target_y - self._anchor_y) * (1.0 - math.exp(-8.5 * dt))
        else:
            dy = target_y - self._anchor_y
            if dy < -32.0:
                self._anchor_y += (target_y + 24.0 - self._anchor_y) * (1.0 - math.exp(-6.5 * dt))
            elif dy > 22.0:
                self._anchor_y += (target_y - 14.0 - self._anchor_y) * (1.0 - math.exp(-7.5 * dt))

        desired_x = self._clamp_x(target_x + self._lookahead_x - VIRTUAL_WIDTH * 0.5)
        desired_y = self._clamp_y(self._anchor_y - VIRTUAL_HEIGHT * 0.56)

        # Frame-rate-independent smooth exponential follow
        follow_x = 1.0 - math.exp(-7.8 * dt)
        follow_y = 1.0 - math.exp(-6.2 * dt)
        self.x += (desired_x - self.x) * follow_x
        self.y += (desired_y - self.y) * follow_y

        # 3. Smoothly decaying trauma screen shake (never abruptly cuts off!)
        if self.shake_timer > 0.0:
            self.shake_timer = max(0.0, self.shake_timer - dt)
            self._shake_phase += dt * 58.0
            t_rem = self.shake_timer / max(0.04, self.shake_duration)
            amp = self.shake_intensity * (t_rem ** 1.45)
            if amp < 0.2:
                self.offset_x = 0
                self.offset_y = 0
            else:
                sx = math.sin(self._shake_phase * 1.13) * amp * 0.72 + random.uniform(-amp * 0.35, amp * 0.35)
                sy = math.cos(self._shake_phase * 1.47) * amp * 0.72 + random.uniform(-amp * 0.35, amp * 0.35)
                self.offset_x = int(round(sx))
                self.offset_y = int(round(sy))
            if self.shake_timer <= 0.0:
                self.shake_intensity = 0.0
                self.offset_x = 0
                self.offset_y = 0
        else:
            self.offset_x = 0
            self.offset_y = 0

        # 4. Smooth exponential decay for directional impact kick & landing nod
        kick_decay = math.exp(-16.0 * dt)
        self.kick_x *= kick_decay
        self.kick_y *= kick_decay
        if abs(self.kick_x) < 0.08:
            self.kick_x = 0.0
        if abs(self.kick_y) < 0.08:
            self.kick_y = 0.0

    @property
    def shake_mag(self) -> float:
        return self.shake_intensity

    @property
    def render_x(self) -> int:
        return int(round(self.x + self.kick_x)) + self.offset_x

    @property
    def render_y(self) -> int:
        return int(round(self.y + self.kick_y)) + self.offset_y
