import game_config
from game_balance import BALANCE

from mode.train_stage.combat import AttackProfile


ANIMATION_ASSETS = {
    "idle",
    "walk",
    "jump",
    "sit",
    "guard",
    "attacked",
    "ko",
    "laser",
    "wind",
    "fly",
    "weak",
    "strong",
}

HIT_REACTION_START_FRAME = 3

ANIMATION_ACTIONS = {
    "idle": "idle",
    "forward": "walk",
    "backward": "walk",
    "jump": "jump",
    "crouch": "sit",
    "guard": "guard",
    "attacked": "attacked",
    "ko": "ko",
    "laser": "laser",
    "wind": "wind",
    "fly": "fly",
    "light_attack": "weak",
    "heavy_attack": "strong",
}

LASER_BEAM_SOURCE_X = 90
LASER_BEAM_SOURCE_Y = 14
LASER_BEAM_SOURCE_WIDTH = 63
LASER_BEAM_SOURCE_HEIGHT = 16
LASER_PROJECTILE_FIRST_FRAME = 2

ATTACKS = {
    "light": AttackProfile(
        "light_attack",
        damage=BALANCE["attacks"]["superman"]["light"],
        range=round(150 * game_config.SCREEN_SCALE),
        startup=0.125,
        active=0.625,
        recovery=0.375,
    ),
    "heavy": AttackProfile(
        "heavy_attack",
        damage=BALANCE["attacks"]["superman"]["heavy"],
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
        damage=BALANCE["attacks"]["superman"]["laser"],
        range=round(1500 * game_config.SCREEN_SCALE),
        startup=0.25,
        active=1.125,
        recovery=0.0,
        cooldown=6.0,
    ),
    "wind": AttackProfile(
        "wind",
        damage=BALANCE["attacks"]["superman"]["wind"],
        range=round(650 * game_config.SCREEN_SCALE),
        startup=0.125,
        active=1.0,
        recovery=0.25,
        cooldown=5.0,
        status_effect="freeze",
    ),
    "fly": AttackProfile(
        "fly",
        damage=BALANCE["attacks"]["superman"]["fly"],
        range=round(200 * game_config.SCREEN_SCALE),
        startup=0.125,
        active=1.125,
        recovery=0.125,
        cooldown=8.0,
        movement_speed=round(1000 * game_config.SCREEN_SCALE),
        knockback_distance=round(180 * game_config.SCREEN_SCALE),
    ),
}
