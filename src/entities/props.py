"""Environmental props, rare modern pipes, and mandatory HiddenCamera easter egg."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class TorchProp:
    x: float
    y: float
    phase: float = 0.0


@dataclass
class BannerProp:
    x: float
    y: float
    color: tuple[int, int, int] = (128, 28, 38)
    length: int = 24


@dataclass
class ModernPipeProp:
    """Rare, subtly weathered modern industrial pipe hidden off the beaten path."""

    x: float
    y: float
    flip_x: bool = False


@dataclass
class VineProp:
    """Climbable bioluminescent Pandora forest vine connecting lower stone floor & upper tree crowns."""

    x: float
    top_y: float
    bottom_y: float
    phase: float = 0.0


@dataclass
class HiddenCamera:
    """Mandatory subtle easter egg placed in every level of Heroes of Envel."""

    x: float
    y: float
    facing: int = -1
    blink_period: float = 4.6
    blink_duration: float = 0.22
    timer: float = 0.0

    def update(self, dt: float) -> None:
        self.timer = (self.timer + dt) % self.blink_period

    @property
    def led_on(self) -> bool:
        return self.timer < self.blink_duration
