from pico2d import (
    SDLK_DOWN,
    SDLK_ESCAPE,
    SDLK_LEFT,
    SDLK_RIGHT,
    SDLK_UP,
    SDLK_a,
    SDLK_d,
    SDLK_s,
    SDLK_w,
    SDL_KEYDOWN,
    SDL_QUIT,
    get_events,
    get_time,
    load_image,
)

import game_config
import game_state
from mode.train_stage.animations import AnimationSet
from mode.train_stage.hud import HUD
from mode.train_stage.player import Player


_stage_image = None
_players = None
_hud = None
_stage_width = 0.0
_camera_offset = 0.0
_last_update_time = 0.0
_PLAYER_START_X = 180
# Horizontal floor grid line in train_stage.png, measured from the top.
_STAGE_FLOOR_SOURCE_Y = 438


def init():
    global _stage_image, _players, _hud
    global _stage_width, _camera_offset, _last_update_time
    stage_path = game_config.RESOURCE_DIR / "stage" / "train_stage.png"
    _stage_image = load_image(str(stage_path))
    stage_scale = game_config.SCREEN_HEIGHT / _stage_image.h
    _stage_width = _stage_image.w * stage_scale
    _camera_offset = (_stage_width - game_config.SCREEN_WIDTH) / 2
    ground_y = (
        (_stage_image.h - _STAGE_FLOOR_SOURCE_Y)
        * game_config.SCREEN_HEIGHT
        / _stage_image.h
    )
    player1_x = _camera_offset + _PLAYER_START_X
    player2_x = (
        _camera_offset + game_config.SCREEN_WIDTH - _PLAYER_START_X
    )

    characters = (
        game_state.player1_character,
        game_state.player2_character,
    )
    animations = None
    if "superman" in characters:
        character_dir = game_config.RESOURCE_DIR / "character" / "superman"
        animations = AnimationSet.load(character_dir)

    _players = (
        Player(
            characters[0],
            player1_x,
            SDLK_d,
            SDLK_a,
            SDLK_s,
            SDLK_w,
            1,
            animations,
            ground_y,
            _stage_width,
        ),
        Player(
            characters[1],
            player2_x,
            SDLK_LEFT,
            SDLK_RIGHT,
            SDLK_DOWN,
            SDLK_UP,
            -1,
            animations,
            ground_y,
            _stage_width,
            flip_horizontal=True,
        ),
    )
    _hud = HUD()
    _last_update_time = get_time()


def finish():
    global _stage_image, _players, _hud, _stage_width, _camera_offset
    _stage_image = None
    _players = None
    _hud = None
    _stage_width = 0.0
    _camera_offset = 0.0


def _update_camera():
    global _camera_offset
    players_center = (_players[0].x + _players[1].x) / 2
    max_offset = max(0.0, _stage_width - game_config.SCREEN_WIDTH)
    _camera_offset = max(
        0.0,
        min(
            players_center - game_config.SCREEN_WIDTH / 2,
            max_offset,
        ),
    )


def handle_events():
    global _last_update_time
    for event in get_events():
        if event.type == SDL_QUIT:
            return "quit"
        if event.type == SDL_KEYDOWN and event.key == SDLK_ESCAPE:
            return "stage_select"
        event_time = get_time()
        for player in _players:
            player.handle_event(event, event_time)

    current_time = get_time()
    elapsed_time = max(0.0, current_time - _last_update_time)
    _last_update_time = current_time
    for player in _players:
        player.update(elapsed_time, current_time)
    _update_camera()
    return None


def draw():
    if _stage_image is None or _players is None or _hud is None:
        raise RuntimeError("Train stage mode has not been initialized.")
    _stage_image.draw(
        _stage_width / 2 - _camera_offset,
        game_config.SCREEN_HEIGHT // 2,
        _stage_width,
        game_config.SCREEN_HEIGHT,
    )
    current_time = get_time()
    for player in _players:
        player.draw(current_time, _camera_offset)
    _hud.draw()
