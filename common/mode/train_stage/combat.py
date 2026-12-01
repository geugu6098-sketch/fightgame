from dataclasses import dataclass
from typing import Optional

from game_data import COMBAT


MAX_HEALTH = COMBAT["max_health"]


@dataclass(frozen=True)
class AttackProfile:
    animation_name: str
    damage: int
    range: float
    startup: float
    active: float
    recovery: float
    cooldown: float = 0.0
    movement_speed: float = 0.0
    knockback_distance: float = 0.0
    projectile_speed: float = 0.0
    status_effect: Optional[str] = None
    pull_speed: float = 0.0

    @property
    def duration(self):
        return self.startup + self.active + self.recovery
