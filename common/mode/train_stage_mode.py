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
    SDLK_f,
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
    SDL_QUIT,
    get_events,
    get_time,
    load_image,
)

import game_config
import game_state
from mode.train_stage.animations import AnimationSet
from mode.train_stage.combat import SPECIAL_ATTACKS
from mode.train_stage.hud import HUD
from mode.train_stage.player import Player
from mode.train_stage.player_parts.ai import OpponentAI
from mode.train_stage.player_parts.constants import (
    _BATMOBILE_DRAW_WIDTH,
    _JUMP_HEAD_CLEARANCE,
)


_stage_image = None
_players = None
_opponent_ai = None
_hud = None
_stage_width = 0.0
_stage_height = 0.0
_camera_offset = 0.0
_camera_y_offset = 0.0
_camera_zoom = 1.0
_match_result_started_at = None
_match_result_loser_number = None
_match_result_winner_number = None
_last_update_time = 0.0
_STAGE_SIZE_MULTIPLIER = 1.5
_PLAYER_START_X = round(180 * game_config.SCREEN_SCALE)
_PLAYER_COLLISION_DISTANCE = round(120 * game_config.SCREEN_SCALE)
_CAMERA_FRAME_MARGIN = round(40 * game_config.SCREEN_SCALE)
_CAMERA_MIN_ZOOM = min(1.0, 1 / _STAGE_SIZE_MULTIPLIER)
_MATCH_KO_DISPLAY_DURATION = 3.0
# Horizontal floor grid line in train_stage.png, measured from the top.
_STAGE_FLOOR_SOURCE_Y = 438


def init():
    global _stage_image, _players, _opponent_ai, _hud
    global _stage_width, _stage_height, _camera_offset, _camera_y_offset
    global _camera_zoom
    global _last_update_time
    global _match_result_started_at, _match_result_loser_number
    global _match_result_winner_number
    _match_result_started_at = None
    _match_result_loser_number = None
    _match_result_winner_number = None
    stage_path = game_config.RESOURCE_DIR / "stage" / "train_stage.png"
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
        (_stage_image.h - _STAGE_FLOOR_SOURCE_Y)
        * stage_scale
    )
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
    global _stage_image, _players, _opponent_ai, _hud
    global _stage_width, _stage_height, _camera_offset
    global _camera_y_offset
    global _camera_zoom
    global _match_result_started_at, _match_result_loser_number
    global _match_result_winner_number
    _stage_image = None
    _players = None
    _opponent_ai = None
    _hud = None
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


def _set_player_distance(
    center_x,
    distance,
    left_player=None,
    right_player=None,
):
    if left_player is None or right_player is None:
        left_player, right_player = sorted(
            _players,
            key=lambda player: player.x,
        )
    left_player.x = max(
        left_player.x_min,
        min(
            center_x - distance / 2,
            right_player.x_max - distance,
        ),
    )
    right_player.x = left_player.x + distance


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


def _players_vertically_separated(current_time):
    player1, player2 = _players
    player1_jump = player1.jump_offset(current_time)
    player2_jump = player2.jump_offset(current_time)
    return (
        player1_jump - player2_jump >= player2._draw_height()
        or player2_jump - player1_jump >= player1._draw_height()
    )


def _resolve_player_collision(previous_positions, current_time):
    player1, player2 = _players
    if abs(player2.x - player1.x) >= _PLAYER_COLLISION_DISTANCE:
        return

    if _players_vertically_separated(current_time):
        return

    if previous_positions[0] < previous_positions[1] or (
        previous_positions[0] == previous_positions[1]
        and player1.x < player2.x
    ):
        left_player, right_player = player1, player2
        left_movement = player1.x - previous_positions[0]
        right_movement = player2.x - previous_positions[1]
    else:
        left_player, right_player = player2, player1
        left_movement = player2.x - previous_positions[1]
        right_movement = player1.x - previous_positions[0]

    center_x = (player1.x + player2.x) / 2
    if left_movement > 0 and right_movement < 0:
        center_x = (left_player.x + right_player.x) / 2
    elif left_movement > 0:
        center_x = right_player.x - _PLAYER_COLLISION_DISTANCE / 2
    elif right_movement < 0:
        center_x = left_player.x + _PLAYER_COLLISION_DISTANCE / 2

    _set_player_distance(
        center_x,
        _PLAYER_COLLISION_DISTANCE,
        left_player,
        right_player,
    )


def _update_player_facing():
    player1, player2 = _players
    player1.face_opponent(player2.x)
    player2.face_opponent(player1.x)


def _vertical_overlap(rect1, rect2):
    """Check if two rectangles overlap vertically."""
    return (
        rect1["top"] > rect2["bottom"]
        and rect1["bottom"] < rect2["top"]
    )


def _move_fly_attacks(elapsed_time, current_time):
    profile = SPECIAL_ATTACKS["fly"]
    for attacker, defender in (
        (_players[0], _players[1]),
        (_players[1], _players[0]),
    ):
        if (
            attacker.attack_type != "fly"
            or attacker.health <= 0
            or defender.health <= 0
        ):
            continue
        distance = (
            defender.x - attacker.x
        ) * attacker.forward_direction
        travel_distance = max(
            0.0,
            distance - _PLAYER_COLLISION_DISTANCE,
        )
        movement = min(
            travel_distance,
            profile.movement_speed
            * attacker.speed_multiplier(current_time)
            * elapsed_time,
        )
        attacker.x += attacker.forward_direction * movement


def _resolve_attacks(current_time):
    player1, player2 = _players
    for attacker, defender in (
        (player1, player2),
        (player2, player1),
    ):
        attack = attacker.attack_hit_window(current_time)
        if attack is None:
            continue

        if attacker.attack_type == "batmobile":
            if attacker.batmobile_projectile_reached(
                defender.x,
                _PLAYER_COLLISION_DISTANCE / 2
                + _BATMOBILE_DRAW_WIDTH / 2,
            ):
                defender.take_damage(attack.damage, current_time)
                attacker.mark_attack_hit()
            continue

        if attacker.attack_type == "batring":
            projectile_y = attacker.batring_projectile_y(current_time)
            projectile_radius = round(15 * game_config.SCREEN_SCALE)
            batring_hit = (
                attacker.batring_projectile_reached(
                    defender.x,
                    _PLAYER_COLLISION_DISTANCE / 2
                    + round(20 * game_config.SCREEN_SCALE),
                )
                and any(
                    hurtbox["bottom"] - projectile_radius
                    <= projectile_y
                    <= hurtbox["top"] + projectile_radius
                    for hurtbox in defender.get_hurtboxes(current_time)
                )
            )
            if batring_hit:
                defender.take_damage(
                    attacker.attack_damage(attack.damage, current_time),
                    current_time,
                )
                if attack.status_effect is not None:
                    defender.apply_status(attack.status_effect, current_time)
                attacker.mark_attack_hit()
            continue

        if attacker.attack_type == "hook":
            projectile_y = attacker.hook_projectile_y(current_time)
            projectile_radius = round(15 * game_config.SCREEN_SCALE)
            hook_hit = (
                attacker.hook_projectile_reached(
                    defender.x,
                    _PLAYER_COLLISION_DISTANCE / 2
                    + round(20 * game_config.SCREEN_SCALE),
                )
                and any(
                    hurtbox["bottom"] - projectile_radius
                    <= projectile_y
                    <= hurtbox["top"] + projectile_radius
                    for hurtbox in defender.get_hurtboxes(current_time)
                )
            )
            if hook_hit:
                defender.take_damage(
                    attacker.attack_damage(attack.damage, current_time),
                    current_time,
                )
                if not defender.is_guarding():
                    defender.start_hook_pull(
                        attacker,
                        _PLAYER_COLLISION_DISTANCE,
                        attack.pull_speed,
                    )
                attacker.mark_attack_hit()
            continue

        if attacker.attack_type == "laser":
            hurtboxes = defender.get_hurtboxes(current_time)
            beam_y = attacker.laser_beam_y(current_time)
            laser_hit = attacker.laser_projectile_reached(
                defender.x,
                _PLAYER_COLLISION_DISTANCE / 2,
            ) and any(
                hurtbox["bottom"] <= beam_y <= hurtbox["top"]
                for hurtbox in hurtboxes
            )
            if laser_hit:
                defender.take_damage(
                    attacker.attack_damage(attack.damage, current_time),
                    current_time,
                )
                defender.apply_burn(current_time)
                attacker.mark_attack_hit()
            continue

        distance = (
            defender.x - attacker.x
        ) * attacker.forward_direction
        if not 0 <= distance <= attack.range:
            continue

        # Get hitboxes from attacker and hurtboxes from defender
        hitboxes = attacker.get_hitboxes(current_time)
        hurtboxes = defender.get_hurtboxes(current_time)

        if not hitboxes or not hurtboxes:
            continue

        # Check if any hitbox overlaps with any hurtbox
        hit_occurred = False
        for hitbox in hitboxes:
            for hurtbox in hurtboxes:
                if _vertical_overlap(hitbox, hurtbox):
                    hit_occurred = True
                    break
            if hit_occurred:
                break

        if hit_occurred:
            if (
                attacker.attack_type in ("light", "heavy")
                and defender.is_crouching(current_time)
            ):
                continue
            applied_damage = defender.take_damage(
                attacker.attack_damage(attack.damage, current_time),
                current_time,
            )
            if attack.status_effect is not None:
                defender.apply_status(attack.status_effect, current_time)
            if (
                applied_damage > 0
                and attack.knockback_distance > 0
            ):
                defender.apply_knockback(
                    attack.knockback_distance,
                    attacker.forward_direction,
                )
            attacker.mark_attack_hit()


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
    global _last_update_time
    for event in get_events():
        if event.type == SDL_QUIT:
            return "quit"
        if event.type == SDL_KEYDOWN and event.key == SDLK_ESCAPE:
            return "stage_select"
        if _match_result_started_at is not None:
            continue
        event_time = get_time()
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
    _move_fly_attacks(elapsed_time, current_time)
    _resolve_player_collision(previous_positions, current_time)
    _resolve_camera_distance(previous_positions)
    _update_player_facing()
    _resolve_attacks(current_time)
    _update_player_facing()
    _update_match_result(current_time)
    _update_camera(current_time)
    return None


def draw():
    if _stage_image is None or _players is None or _hud is None:
        raise RuntimeError("Train stage mode has not been initialized.")
    _draw_stage_background()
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
    _hud.draw(_players, current_time)
    if _match_result_started_at is not None:
        if current_time - _match_result_started_at < _MATCH_KO_DISPLAY_DURATION:
            text = "{}P K.O.".format(_match_result_loser_number)
            is_ko = True
        else:
            text = "{}P WIN".format(_match_result_winner_number)
            is_ko = False
        _hud.draw_match_result(text, is_ko)
