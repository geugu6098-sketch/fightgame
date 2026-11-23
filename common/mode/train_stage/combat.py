from dataclasses import dataclass


MAX_HEALTH = 100
GUARD_DAMAGE_MULTIPLIER = 0.25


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
        damage=8,
        range=150,
        startup=0.125,
        active=0.125,
        recovery=0.125,
    ),
    "heavy": AttackProfile(
        "heavy_attack",
        damage=25,
        range=240,
        startup=0.375,
        active=0.125,
        recovery=0.25,
    ),
}
