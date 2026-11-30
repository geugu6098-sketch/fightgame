from dataclasses import dataclass
from typing import Optional

import game_config


MAX_HEALTH = 1000
GUARD_DAMAGE_MULTIPLIER = 0.5
BURN_DAMAGE_PER_SECOND = 10
BURN_DURATION = 3.0
BURN_ATTACK_DAMAGE_MULTIPLIER = 0.75
FREEZE_SPEED_MULTIPLIER = 0.5
STATUS_DURATIONS = {
    "burn": BURN_DURATION,
    "freeze": 3.0,
    "shock": 3.0,
    "poison": 6.0,
    "bleed": 5.0,
}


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
        knockback_distance=round(45 * game_config.SCREEN_SCALE),
    ),
}

BATMAN_ATTACKS = {
    "light": AttackProfile(
        "light_attack",
        damage=40,
        range=round(150 * game_config.SCREEN_SCALE),
        startup=0.125,
        active=0.625,
        recovery=0.375,
    ),
    "heavy": AttackProfile(
        "heavy_attack",
        damage=60,
        range=round(240 * game_config.SCREEN_SCALE),
        startup=0.625,
        active=0.125,
        recovery=0.375,
        knockback_distance=round(45 * game_config.SCREEN_SCALE),
    ),
}

SPECIAL_ATTACKS = {
    "laser": AttackProfile(
        "laser",
        damage=120,
        range=round(1500 * game_config.SCREEN_SCALE),
        startup=0.25,
        active=1.125,
        recovery=0.0,
        cooldown=6.0,
    ),
    "wind": AttackProfile(
        "wind",
        damage=80,
        range=round(650 * game_config.SCREEN_SCALE),
        startup=0.125,
        active=1.0,
        recovery=0.25,
        cooldown=5.0,
    ),
    "fly": AttackProfile(
        "fly",
        damage=150,
        range=round(200 * game_config.SCREEN_SCALE),
        startup=0.125,
        active=1.125,
        recovery=0.125,
        cooldown=8.0,
        movement_speed=round(1000 * game_config.SCREEN_SCALE),
        knockback_distance=round(180 * game_config.SCREEN_SCALE),
    ),
}

BATMAN_SPECIAL_ATTACKS = {
    "batring": AttackProfile(
        "batring",
        damage=40,
        range=round(1800 * game_config.SCREEN_SCALE),
        startup=5 / 8,
        active=1.0,
        recovery=0.375,
        cooldown=4.0,
        projectile_speed=round(2000 * game_config.SCREEN_SCALE),
        status_effect="bleed",
    ),
    "hook": AttackProfile(
        "hook",
        damage=60,
        range=game_config.SCREEN_WIDTH // 2,
        startup=0.25,
        active=1.0,
        recovery=0.5,
        cooldown=6.0,
        projectile_speed=round(3000 * game_config.SCREEN_SCALE),
        pull_speed=round(900 * game_config.SCREEN_SCALE),
    ),
    "batmobile": AttackProfile(
        "batmobile",
        damage=140,
        range=round(2500 * game_config.SCREEN_SCALE),
        startup=0.35,
        active=4.0,
        recovery=0.25,
        cooldown=12.0,
        projectile_speed=round(1100 * game_config.SCREEN_SCALE),
    ),
}
