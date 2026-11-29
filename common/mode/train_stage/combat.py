from dataclasses import dataclass

import game_config


MAX_HEALTH = 1000
GUARD_DAMAGE_MULTIPLIER = 0.5


@dataclass(frozen=True)
class AttackProfile:
    animation_name: str
    damage: int
    range: float
    startup: float
    active: float
    recovery: float

    @property
    def duration(self):
        return self.startup + self.active + self.recovery


ATTACKS = {
    "light": AttackProfile(
        "light_attack",
        damage=50,
        range=round(150 * game_config.SCREEN_SCALE),
        startup=0.125,
        active=0.625,
        recovery=0.375,
    ),
    "heavy": AttackProfile(
        "heavy_attack",
        damage=80,
        range=round(240 * game_config.SCREEN_SCALE),
        startup=0.625,
        active=0.125,
        recovery=0.375,
    ),
}
