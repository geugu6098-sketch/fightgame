import game_config
from game_data import CHARACTER_LAYOUT, COMBAT

from mode.train_stage.combat import AttackProfile


ANIMATION_FILES = {
    "idle": "batman_idle.png",
    "walk": "batman_walk.png",
    "back": "batman_back.png",
    "jump": "batman_jump.png",
    "sit": "batman_sit.png",
    "guard": "batman_guard.png",
    "attacked": "batman_attacked.png",
    "ko": "batman_ko.png",
    "weak": "batman_weak.png",
    "strong": "batman_strong.png",
    "batring": "batman_batring.png",
    "hook": "batman_hook.png",
}

ANIMATION_ACTIONS = {
    "idle": "idle",
    "forward": "walk",
    "backward": "back",
    "jump": "jump",
    "crouch": "sit",
    "guard": "guard",
    "attacked": "attacked",
    "ko": "ko",
    "light_attack": "weak",
    "heavy_attack": "strong",
    "batring": "batring",
    "hook": "hook",
    "batmobile": "idle",
}

FRAME_COUNT = 9
BATMOBILE_FRAME_COUNT = 9
HIT_REACTION_START_FRAME = 1
_BATMAN_LAYOUT = CHARACTER_LAYOUT["batman"]
HOOK_MUZZLE_SOURCE_X = _BATMAN_LAYOUT["hook_muzzle_source"]["x"]
HOOK_MUZZLE_SOURCE_Y = _BATMAN_LAYOUT["hook_muzzle_source"]["y"]
HURTBOX = _BATMAN_LAYOUT["hurtbox"]

ATTACKS = {
    "light": AttackProfile(
        "light_attack",
        damage=COMBAT["attacks"]["batman"]["light"],
        range=round(150 * game_config.SCREEN_SCALE),
        startup=0.125,
        active=0.625,
        recovery=0.375,
    ),
    "heavy": AttackProfile(
        "heavy_attack",
        damage=COMBAT["attacks"]["batman"]["heavy"],
        range=round(240 * game_config.SCREEN_SCALE),
        startup=0.625,
        active=0.125,
        recovery=0.375,
        knockback_distance=round(45 * game_config.SCREEN_SCALE),
    ),
}

SPECIAL_ATTACKS = {
    "batring": AttackProfile(
        "batring",
        damage=COMBAT["attacks"]["batman"]["batring"],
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
        damage=COMBAT["attacks"]["batman"]["hook"],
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
        damage=COMBAT["attacks"]["batman"]["batmobile"],
        range=round(2500 * game_config.SCREEN_SCALE),
        startup=0.35,
        active=4.0,
        recovery=0.25,
        cooldown=12.0,
        projectile_speed=round(1100 * game_config.SCREEN_SCALE),
    ),
}
