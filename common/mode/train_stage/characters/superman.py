import game_config
from game_data import CHARACTER_LAYOUT, COMBAT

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

_LASER_LAYOUT = CHARACTER_LAYOUT["superman"]["laser_beam_region"]
LASER_BEAM_SOURCE_X = _LASER_LAYOUT["x"]
LASER_BEAM_SOURCE_Y = _LASER_LAYOUT["y"]
LASER_BEAM_SOURCE_WIDTH = _LASER_LAYOUT["width"]
LASER_BEAM_SOURCE_HEIGHT = _LASER_LAYOUT["height"]
LASER_PROJECTILE_FIRST_FRAME = CHARACTER_LAYOUT["superman"][
    "laser_projectile_first_frame"
]

ATTACKS = {
    "light": AttackProfile(
        "light_attack",
        damage=COMBAT["attacks"]["superman"]["light"],
        range=round(150 * game_config.SCREEN_SCALE),
        startup=0.125,
        active=0.625,
        recovery=0.375,
    ),
    "heavy": AttackProfile(
        "heavy_attack",
        damage=COMBAT["attacks"]["superman"]["heavy"],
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
        damage=COMBAT["attacks"]["superman"]["laser"],
        range=round(1500 * game_config.SCREEN_SCALE),
        startup=0.25,
        active=1.125,
        recovery=0.0,
        cooldown=6.0,
    ),
    "wind": AttackProfile(
        "wind",
        damage=COMBAT["attacks"]["superman"]["wind"],
        range=round(650 * game_config.SCREEN_SCALE),
        startup=0.125,
        active=1.0,
        recovery=0.25,
        cooldown=5.0,
        status_effect="freeze",
    ),
    "fly": AttackProfile(
        "fly",
        damage=COMBAT["attacks"]["superman"]["fly"],
        range=round(200 * game_config.SCREEN_SCALE),
        startup=0.125,
        active=1.125,
        recovery=0.125,
        cooldown=8.0,
        movement_speed=round(1000 * game_config.SCREEN_SCALE),
        knockback_distance=round(180 * game_config.SCREEN_SCALE),
    ),
}
