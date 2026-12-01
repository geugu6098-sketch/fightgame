from pico2d import (
    SDLK_0,
    SDLK_1,
    SDLK_2,
    SDLK_3,
    SDLK_8,
    SDLK_9,
    SDLK_ESCAPE,
    SDLK_SEMICOLON,
    SDLK_a,
    SDLK_d,
    SDLK_e,
    SDLK_f,
    SDLK_i,
    SDLK_j,
    SDLK_k,
    SDLK_l,
    SDLK_o,
    SDLK_p,
    SDLK_q,
    SDLK_s,
    SDLK_t,
    SDLK_w,
    SDLK_y,
    SDL_KEYDOWN,
    SDL_KEYUP,
    SDL_QUIT,
    get_events,
    get_time,
    load_image,
)

import game_config
import game_state
from mode.train_stage.animations import AnimationSet
from mode.train_stage.combat_resolution import (
    move_fly_attacks as _move_fly_attacks,
    resolve_attacks as _resolve_attacks,
    resolve_player_collision as _resolve_player_collision,
)
from mode.train_stage.hud import HUD
from mode.train_stage.player import Player
from mode.train_stage.player_parts.ai import OpponentAI
from mode.train_stage.player_parts.constants import (
    _JUMP_HEAD_CLEARANCE,
)
from mode.train_stage.stage_objects import StageObjects
from stage_data import GAMEPLAY_LAYOUT, get_stage


_stage_image = None
_players = None
_opponent_ai = None
_hud = None
_stage_objects = None
_interaction_keys_down = set()
_stage_width = 0.0
_stage_height = 0.0
_camera_offset = 0.0
_camera_y_offset = 0.0
_camera_zoom = 1.0
_match_result_started_at = None
_match_result_loser_number = None
_match_result_winner_number = None
_last_update_time = 0.0
_STAGE_SIZE_MULTIPLIER = GAMEPLAY_LAYOUT["stage_size_multiplier"]
_PLAYER_START_X = round(
    GAMEPLAY_LAYOUT["player_start_offset"] * game_config.SCREEN_SCALE
)
_CAMERA_FRAME_MARGIN = round(
    GAMEPLAY_LAYOUT["camera_frame_margin"] * game_config.SCREEN_SCALE
)
_CAMERA_MIN_ZOOM = min(1.0, 1 / _STAGE_SIZE_MULTIPLIER)
_MATCH_KO_DISPLAY_DURATION = 3.0


def init():
    global _stage_image, _players, _opponent_ai, _hud, _stage_objects
    global _stage_width, _stage_height, _camera_offset, _camera_y_offset
    global _camera_zoom
    global _last_update_time
    global _match_result_started_at, _match_result_loser_number
    global _match_result_winner_number
    global _interaction_keys_down
    _match_result_started_at = None
    _match_result_loser_number = None
    _match_result_winner_number = None
    stage = get_stage(game_state.selected_stage_id)
    stage_path = game_config.RESOURCE_DIR / stage.image_path
    _stage_image = load_image(str(stage_path))
    stage_scale = (
        game_config.SCREEN_HEIGHT
        * _STAGE_SIZE_MULTIPLIER
        / _stage_image.h
    )
    _stage_width = _stage_image.w * stage_scale
    _stage_height = _stage_image.h * stage_scale
    _camera_offset = (_stage_width - game_config.SCREEN_WIDTH) / 2
    _camera_y_offset = 0.0
    _camera_zoom = 1.0
    ground_y = (
        (_stage_image.h - stage.floor_source_y)
        * stage_scale
    )
    _stage_objects = (
        StageObjects(stage.stage_id, stage_scale, ground_y, _stage_width)
        if stage.stage_id in ("metropolis", "arkham")
        else None
    )
    _interaction_keys_down = set()
    player1_x = _camera_offset + _PLAYER_START_X
    player2_x = (
        _camera_offset + game_config.SCREEN_WIDTH - _PLAYER_START_X
    )

    characters = (
        game_state.player1_character,
        game_state.player2_character,
    )
    character_animations = {}
    if "superman" in characters:
        character_dir = (
            game_config.RESOURCE_DIR / "character" / "superman"
        )
        character_animations["superman"] = AnimationSet.load(character_dir)
    if "batman" in characters:
        character_dir = (
            game_config.RESOURCE_DIR
            / "character"
            / "batman"
        )
        character_animations["batman"] = AnimationSet.load_batman(
            character_dir
        )

    _players = (
        Player(
            characters[0],
            player1_x,
            SDLK_d,
            SDLK_a,
            SDLK_s,
            SDLK_w,
            1,
            character_animations[characters[0]],
            ground_y,
            _stage_width,
            light_attack_key=SDLK_f,
            heavy_attack_key=SDLK_t,
            guard_key=SDLK_q,
            laser_attack_key=SDLK_1,
            wind_attack_key=SDLK_2,
            fly_attack_key=SDLK_3,
            special_attack_key_labels=("1", "2", "3"),
        ),
        Player(
            characters[1],
            player2_x,
            SDLK_k,
            SDLK_SEMICOLON,
            SDLK_l,
            SDLK_o,
            -1,
            character_animations[characters[1]],
            ground_y,
            _stage_width,
            flip_horizontal=True,
            light_attack_key=SDLK_j,
            heavy_attack_key=SDLK_y,
            guard_key=SDLK_p,
            laser_attack_key=SDLK_8,
            wind_attack_key=SDLK_9,
            fly_attack_key=SDLK_0,
            special_attack_key_labels=("8", "9", "0"),
        ),
    )
    _players[0].jump_height = (
        _players[1]._draw_height() + _JUMP_HEAD_CLEARANCE
    )
    _players[1].jump_height = (
        _players[0]._draw_height() + _JUMP_HEAD_CLEARANCE
    )
    _opponent_ai = (
        OpponentAI()
        if game_state.play_mode == game_state.PLAY_MODE_SOLO
        else None
    )
    _hud = HUD()
    _last_update_time = get_time()


def finish():
    global _stage_image, _players, _opponent_ai, _hud, _stage_objects
    global _stage_width, _stage_height, _camera_offset
    global _camera_y_offset
    global _camera_zoom
    global _match_result_started_at, _match_result_loser_number
    global _match_result_winner_number
    global _interaction_keys_down
    _stage_image = None
    _players = None
    _opponent_ai = None
    _hud = None
    _stage_objects = None
    _interaction_keys_down = set()
    _stage_width = 0.0
    _stage_height = 0.0
    _camera_offset = 0.0
    _camera_y_offset = 0.0
    _camera_zoom = 1.0
    _match_result_started_at = None
    _match_result_loser_number = None
    _match_result_winner_number = None


def _update_camera(current_time):
    global _camera_offset, _camera_y_offset, _camera_zoom
    player_bounds = []
    for player in _players:
        draw_height = player._draw_height()
        center_y = (
            player.animations.grounded_center_y(
                player.ground_y,
                draw_height,
            )
            + player.jump_offset(current_time)
        )
        half_extent = draw_height / 2
        player_bounds.append(
            (
                player.x - half_extent,
                player.x + half_extent,
                center_y - half_extent,
                center_y + half_extent,
            )
        )

    left = min(bounds[0] for bounds in player_bounds)
    right = max(bounds[1] for bounds in player_bounds)
    bottom = min(bounds[2] for bounds in player_bounds)
    top = max(bounds[3] for bounds in player_bounds)
    required_width = max(1.0, right - left)
    available_width = (
        game_config.SCREEN_WIDTH - 2 * _CAMERA_FRAME_MARGIN
    )
    _camera_zoom = max(
        _CAMERA_MIN_ZOOM,
        min(
            1.0,
            available_width / required_width,
        ),
    )

    center_x = (left + right) / 2
    center_y = (bottom + top) / 2
    view_width = game_config.SCREEN_WIDTH / _camera_zoom
    view_height = game_config.SCREEN_HEIGHT / _camera_zoom
    if view_width <= _stage_width:
        _camera_offset = max(
            0.0,
            min(
                center_x - view_width / 2,
                _stage_width - view_width,
            ),
        )
    else:
        _camera_offset = center_x - view_width / 2
    _camera_y_offset = max(
        0.0,
        min(
            center_y - view_height / 2,
            max(0.0, _stage_height - view_height),
        ),
    )


def _draw_stage_background():
    image = _stage_image
    image.draw(
        (_stage_width / 2 - _camera_offset) * _camera_zoom,
        (_stage_height / 2 - _camera_y_offset) * _camera_zoom,
        _stage_width * _camera_zoom,
        _stage_height * _camera_zoom,
    )


def _resolve_camera_distance(previous_positions):
    left_player, right_player = sorted(
        _players,
        key=lambda player: player.x,
    )
    max_visible_width = (
        game_config.SCREEN_WIDTH - 2 * _CAMERA_FRAME_MARGIN
    ) / _CAMERA_MIN_ZOOM
    player_half_widths = (
        left_player._draw_height() + right_player._draw_height()
    ) / 2
    max_distance = max(0.0, max_visible_width - player_half_widths)
    if right_player.x - left_player.x <= max_distance:
        return
    left_index = _players.index(left_player)
    right_index = _players.index(right_player)
    left_outward_movement = max(
        0.0,
        previous_positions[left_index] - left_player.x,
    )
    right_outward_movement = max(
        0.0,
        right_player.x - previous_positions[right_index],
    )
    if left_outward_movement >= right_outward_movement:
        left_player.x = right_player.x - max_distance
    else:
        right_player.x = left_player.x + max_distance


def _update_player_facing():
    player1, player2 = _players
    player1.face_opponent(player2.x)
    player2.face_opponent(player1.x)


def _update_match_result(current_time):
    global _match_result_started_at, _match_result_loser_number
    global _match_result_winner_number
    if _match_result_started_at is not None:
        return
    for index, player in enumerate(_players):
        if player.health <= 0:
            _match_result_started_at = current_time
            _match_result_loser_number = index + 1
            _match_result_winner_number = 2 - index
            return


def _player_is_human_controlled(index):
    return (
        index == 0
        or game_state.play_mode == game_state.PLAY_MODE_VERSUS
    )


def handle_events():
    global _last_update_time, _interaction_keys_down
    for event in get_events():
        if event.type == SDL_QUIT:
            return "quit"
        if event.type == SDL_KEYDOWN and event.key == SDLK_ESCAPE:
            return "stage_select"
        if event.type == SDL_KEYUP:
            _interaction_keys_down.discard(event.key)
        if _match_result_started_at is not None:
            continue
        event_time = get_time()
        if (
            event.type == SDL_KEYDOWN
            and event.key in (SDLK_e, SDLK_i)
            and event.key not in _interaction_keys_down
        ):
            _interaction_keys_down.add(event.key)
            if _stage_objects is not None:
                player_index = 0 if event.key == SDLK_e else 1
                if _player_is_human_controlled(player_index):
                    _stage_objects.try_throw(
                        _players[player_index],
                        _players[1 - player_index],
                        event_time,
                    )
        for index, player in enumerate(_players):
            if not _player_is_human_controlled(index):
                continue
            player.handle_event(event, event_time)

    if _match_result_started_at is not None:
        return None

    current_time = get_time()
    elapsed_time = max(0.0, current_time - _last_update_time)
    _last_update_time = current_time
    previous_positions = tuple(player.x for player in _players)
    if _opponent_ai is not None:
        _opponent_ai.update(_players[1], _players[0], current_time)
    for player in _players:
        player.update(elapsed_time, current_time)
        player.update_special_projectile(current_time)
    _move_fly_attacks(_players, elapsed_time, current_time)
    _resolve_player_collision(_players, previous_positions, current_time)
    _resolve_camera_distance(previous_positions)
    _update_player_facing()
    _resolve_attacks(_players, current_time)
    if _stage_objects is not None:
        _stage_objects.update(current_time)
    _update_player_facing()
    _update_match_result(current_time)
    _update_camera(current_time)
    return None


def draw():
    if _stage_image is None or _players is None or _hud is None:
        raise RuntimeError("Train stage mode has not been initialized.")
    _draw_stage_background()
    if _stage_objects is not None:
        _stage_objects.draw_objects(
            _camera_offset,
            _camera_y_offset,
            _camera_zoom,
        )
    current_time = get_time()
    players_by_height = sorted(
        _players,
        key=lambda player: player.jump_offset(current_time),
    )
    for player in players_by_height:
        player.draw(
            current_time,
            _camera_offset,
            camera_y_offset=_camera_y_offset,
            camera_zoom=_camera_zoom,
        )
    if _stage_objects is not None:
        _stage_objects.draw_projectiles(
            _camera_offset,
            _camera_y_offset,
            _camera_zoom,
        )
        _stage_objects.draw_prompts(
            _players,
            _camera_offset,
            _camera_y_offset,
            _camera_zoom,
        )
    _hud.draw(_players, current_time)
    if _match_result_started_at is not None:
        if current_time - _match_result_started_at < _MATCH_KO_DISPLAY_DURATION:
            text = "{}P K.O.".format(_match_result_loser_number)
            is_ko = True
        else:
            text = "{}P WIN".format(_match_result_winner_number)
            is_ko = False
        _hud.draw_match_result(text, is_ko)
