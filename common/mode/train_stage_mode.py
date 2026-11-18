import json

from pico2d import (
    SDLK_a,
    SDLK_d,
    SDLK_ESCAPE,
    SDLK_LEFT,
    SDLK_RIGHT,
    SDLK_DOWN,
    SDLK_s,
    SDLK_UP,
    SDLK_w,
    SDL_KEYDOWN,
    SDL_KEYUP,
    SDL_QUIT,
    get_events,
    get_time,
    load_image,
)

import game_config
import game_state
import menu_ui


_stage_image = None
_superman_animation_image = None
_superman_animations = None
_animation_cell_width = 0
_animation_cell_height = 0
_health_bar_image = None
_name_button_image = None
_name_button_font = None

_FRAMES_PER_SECOND = 8
_SUPERMAN_START_X = 180
_SUPERMAN_P2_START_X = game_config.SCREEN_WIDTH - _SUPERMAN_START_X
_SUPERMAN_Y = 305
_SUPERMAN_HEIGHT = 400
_SUPERMAN_MOVE_SPEED = 240
_JUMP_LANDING_FRAME_COUNT = 2
_JUMP_HEIGHT = 180
_SUPERMAN_X_MIN = 150
_SUPERMAN_X_MAX = game_config.SCREEN_WIDTH - _SUPERMAN_X_MIN
_HEALTH_BAR_WIDTH = 560
_HEALTH_BAR_HEIGHT = 187
_HEALTH_BAR_Y = 595
_HEALTH_BAR_PLAYERS = (
    (350, 1, False),
    (930, 2, True),
)
_NAME_BUTTON_WIDTH = 160
_NAME_BUTTON_HEIGHT = 48
_NAME_BUTTON_Y = 687
_CHARACTER_LABELS = {"superman": ("슈퍼맨", 60)}
_DEFAULT_CHARACTER_LABEL = ("상대", 40)
_pressed_keys = set()
_superman_x = _SUPERMAN_START_X
_superman_p2_x = _SUPERMAN_P2_START_X
_player1_jump_started_at = None
_player2_jump_started_at = None
_player1_crouch_started_at = None
_player2_crouch_started_at = None
_last_update_time = 0.0


def init():
    global _stage_image, _superman_animation_image
    global _superman_animations
    global _animation_cell_width, _animation_cell_height
    global _health_bar_image
    global _name_button_image, _name_button_font
    global _superman_x, _superman_p2_x, _last_update_time
    global _player1_jump_started_at, _player2_jump_started_at
    global _player1_crouch_started_at, _player2_crouch_started_at
    image_path = game_config.RESOURCE_DIR / "stage" / "train_stage.png"
    _stage_image = load_image(str(image_path))
    health_bar_path = game_config.RESOURCE_DIR / "screen" / "health_bar.png"
    _health_bar_image = load_image(str(health_bar_path))
    selected_characters = (
        game_state.player1_character,
        game_state.player2_character,
    )
    if "superman" in selected_characters:
        character_dir = game_config.RESOURCE_DIR / "character" / "superman"
        _superman_animation_image = load_image(
            str(character_dir / "superman_animations.png")
        )
        (
            _superman_animations,
            _animation_cell_width,
            _animation_cell_height,
        ) = _load_superman_animations(
            character_dir / "superman_animations.json",
            _superman_animation_image,
        )
    else:
        _superman_animation_image = None
        _superman_animations = None
        _animation_cell_width = 0
        _animation_cell_height = 0
    _pressed_keys.clear()
    _superman_x = _SUPERMAN_START_X
    _superman_p2_x = _SUPERMAN_P2_START_X
    _player1_jump_started_at = None
    _player2_jump_started_at = None
    _player1_crouch_started_at = None
    _player2_crouch_started_at = None
    _last_update_time = get_time()
    _name_button_image, _name_button_font = menu_ui.load_exit_button_assets()


def finish():
    global _stage_image, _superman_animation_image, _superman_animations
    global _animation_cell_width, _animation_cell_height
    global _health_bar_image
    global _name_button_image, _name_button_font
    _stage_image = None
    _superman_animation_image = None
    _superman_animations = None
    _animation_cell_width = 0
    _animation_cell_height = 0
    _health_bar_image = None
    _name_button_image = None
    _name_button_font = None
    _pressed_keys.clear()


def handle_events():
    global _superman_x, _superman_p2_x, _last_update_time
    global _player1_jump_started_at, _player2_jump_started_at
    global _player1_crouch_started_at, _player2_crouch_started_at
    for event in get_events():
        if event.type == SDL_QUIT:
            return "quit"
        if event.type == SDL_KEYDOWN and event.key == SDLK_ESCAPE:
            return "stage_select"

        if event.type == SDL_KEYDOWN and event.key in (
            SDLK_a,
            SDLK_d,
            SDLK_s,
            SDLK_w,
            SDLK_LEFT,
            SDLK_RIGHT,
            SDLK_DOWN,
            SDLK_UP,
        ):
            is_new_press = event.key not in _pressed_keys
            _pressed_keys.add(event.key)
            if is_new_press:
                key_time = get_time()
                if event.key == SDLK_s:
                    _player1_crouch_started_at = key_time
                elif event.key == SDLK_DOWN:
                    _player2_crouch_started_at = key_time
                elif event.key == SDLK_w and game_state.player1_character == "superman":
                    if (
                        _player1_jump_started_at is None
                        or key_time - _player1_jump_started_at
                        >= _jump_duration()
                    ):
                        _player1_jump_started_at = key_time
                elif event.key == SDLK_UP and game_state.player2_character == "superman":
                    if (
                        _player2_jump_started_at is None
                        or key_time - _player2_jump_started_at
                        >= _jump_duration()
                    ):
                        _player2_jump_started_at = key_time
        elif event.type == SDL_KEYUP and event.key in (
            SDLK_a,
            SDLK_d,
            SDLK_s,
            SDLK_w,
            SDLK_LEFT,
            SDLK_RIGHT,
            SDLK_DOWN,
            SDLK_UP,
        ):
            _pressed_keys.discard(event.key)
            if event.key == SDLK_s:
                _player1_crouch_started_at = None
            elif event.key == SDLK_DOWN:
                _player2_crouch_started_at = None

    current_time = get_time()
    elapsed_time = max(0.0, current_time - _last_update_time)
    _last_update_time = current_time
    player1_jumping = _is_jump_active(_player1_jump_started_at, current_time)
    player1_direction = int(SDLK_d in _pressed_keys) - int(
        SDLK_a in _pressed_keys
    )
    if (
        game_state.player1_character == "superman"
        and not player1_jumping
        and player1_direction
    ):
        _superman_x += player1_direction * _SUPERMAN_MOVE_SPEED * elapsed_time
        _superman_x = max(
            _SUPERMAN_X_MIN,
            min(_superman_x, _SUPERMAN_X_MAX),
        )
    player2_direction = int(SDLK_RIGHT in _pressed_keys) - int(
        SDLK_LEFT in _pressed_keys
    )
    player2_jumping = _is_jump_active(_player2_jump_started_at, current_time)
    if (
        game_state.player2_character == "superman"
        and not player2_jumping
        and player2_direction
    ):
        _superman_p2_x += (
            player2_direction * _SUPERMAN_MOVE_SPEED * elapsed_time
        )
        _superman_p2_x = max(
            _SUPERMAN_X_MIN,
            min(_superman_p2_x, _SUPERMAN_X_MAX),
        )
    return None


def _is_jump_active(started_at, current_time):
    if started_at is None:
        return False
    return 0 <= current_time - started_at < _jump_duration()


def _jump_duration():
    return (
        _superman_animations["jump"]["frame_count"] / _FRAMES_PER_SECOND
    )


def _jump_flight_duration():
    flight_frame_count = (
        _superman_animations["jump"]["frame_count"]
        - _JUMP_LANDING_FRAME_COUNT
    )
    return flight_frame_count / _FRAMES_PER_SECOND


def _animation_frame(started_at, current_time, frame_count, hold_last_frame=False):
    frame = int(max(0.0, current_time - started_at) * _FRAMES_PER_SECOND)
    if hold_last_frame:
        frame = min(frame, frame_count - 1)
    else:
        frame %= frame_count
    return frame


def _jump_animation_frame(started_at, current_time):
    frame_count = _superman_animations["jump"]["frame_count"]
    flight_frame_count = frame_count - _JUMP_LANDING_FRAME_COUNT
    flight_duration = _jump_flight_duration()
    elapsed_time = max(0.0, current_time - started_at)
    if elapsed_time < flight_duration:
        return min(
            int(elapsed_time * _FRAMES_PER_SECOND),
            flight_frame_count - 1,
        )
    landing_frame = flight_frame_count + int(
        (elapsed_time - flight_duration) * _FRAMES_PER_SECOND
    )
    return min(landing_frame, frame_count - 1)


def _jump_offset(started_at, current_time):
    if started_at is None:
        return 0.0
    flight_duration = _jump_flight_duration()
    initial_velocity = 4 * _JUMP_HEIGHT / flight_duration
    gravity = 8 * _JUMP_HEIGHT / (flight_duration ** 2)
    elapsed_time = min(
        flight_duration,
        max(0.0, current_time - started_at),
    )
    return max(
        0.0,
        initial_velocity * elapsed_time
        - 0.5 * gravity * elapsed_time ** 2,
    )


def _load_superman_animations(metadata_path, image):
    with open(metadata_path, encoding="utf-8") as metadata_file:
        metadata = json.load(metadata_file)

    spritesheet = metadata["spritesheet"]
    cell_width = spritesheet["cell_size"]["width"]
    cell_height = spritesheet["cell_size"]["height"]
    columns = spritesheet["columns"]
    sheet_size = spritesheet["sheet_size"]
    if image.w != sheet_size["width"] or image.h != sheet_size["height"]:
        raise RuntimeError("Superman animation sheet does not match its metadata.")

    east_rows = {
        row["animation"]: row
        for row in spritesheet["rows"]
        if row["type"] == "animation" and row["direction"] == "east"
    }
    idle_names = [
        name for name in east_rows if name.startswith("Breathing Idle")
    ]
    backward_names = [
        name for name in east_rows if "backwards" in name.lower()
    ]
    if len(idle_names) != 1 or len(backward_names) != 1:
        raise RuntimeError("Superman animation metadata is missing unique East animations.")

    animation_names = {
        "idle": idle_names[0],
        "forward": "Walking",
        "backward": backward_names[0],
        "jump": "Two-Footed Jump",
        "crouch": "Crouching",
    }
    missing_animations = [
        name for name in animation_names.values() if name not in east_rows
    ]
    if missing_animations:
        raise RuntimeError(
            "Superman animation metadata is missing: "
            + ", ".join(missing_animations)
        )

    animations = {
        action: {
            "row": east_rows[name]["row"],
            "frame_count": east_rows[name]["frame_count"],
        }
        for action, name in animation_names.items()
    }
    if any(animation["frame_count"] > columns for animation in animations.values()):
        raise RuntimeError("Superman animation exceeds the spritesheet columns.")
    if any(animation["frame_count"] < 1 for animation in animations.values()):
        raise RuntimeError("Superman animation metadata has an empty animation.")
    if animations["jump"]["frame_count"] <= _JUMP_LANDING_FRAME_COUNT:
        raise RuntimeError("Superman jump animation has no flight frames.")
    return animations, cell_width, cell_height


def _draw_animation_frame(
    image,
    animation,
    center_x,
    flip_horizontal=False,
    frame_index=None,
    center_y=_SUPERMAN_Y,
):
    if frame_index is None:
        frame_index = (
            int(get_time() * _FRAMES_PER_SECOND) % animation["frame_count"]
        )
    frame_left = frame_index * _animation_cell_width
    frame_bottom = image.h - (animation["row"] + 1) * _animation_cell_height
    draw_width = (
        _animation_cell_width * _SUPERMAN_HEIGHT // _animation_cell_height
    )
    if flip_horizontal:
        image.clip_composite_draw(
            frame_left,
            frame_bottom,
            _animation_cell_width,
            _animation_cell_height,
            0,
            "h",
            center_x,
            center_y,
            draw_width,
            _SUPERMAN_HEIGHT,
        )
    else:
        image.clip_draw(
            frame_left,
            frame_bottom,
            _animation_cell_width,
            _animation_cell_height,
            center_x,
            center_y,
            draw_width,
            _SUPERMAN_HEIGHT,
        )


def _draw_health_bars():
    players = (
        game_state.player1_character,
        game_state.player2_character,
    )
    for center_x, player_number, mirrored in _HEALTH_BAR_PLAYERS:
        if mirrored:
            _health_bar_image.composite_draw(
                0,
                "h",
                center_x,
                _HEALTH_BAR_Y,
                _HEALTH_BAR_WIDTH,
                _HEALTH_BAR_HEIGHT,
            )
        else:
            _health_bar_image.draw(
                center_x,
                _HEALTH_BAR_Y,
                _HEALTH_BAR_WIDTH,
                _HEALTH_BAR_HEIGHT,
            )
        character_name, label_width = _CHARACTER_LABELS.get(
            players[player_number - 1],
            _DEFAULT_CHARACTER_LABEL,
        )
        _name_button_image.draw(
            center_x,
            _NAME_BUTTON_Y,
            _NAME_BUTTON_WIDTH,
            _NAME_BUTTON_HEIGHT,
        )
        _name_button_font.draw(
            center_x - label_width // 2,
            _NAME_BUTTON_Y,
            character_name,
            (255, 255, 255),
        )


def draw():
    has_superman = "superman" in (
        game_state.player1_character,
        game_state.player2_character,
    )
    if (
        _stage_image is None
        or (
            has_superman
            and (_superman_animation_image is None or _superman_animations is None)
        )
        or _health_bar_image is None
        or _name_button_image is None
        or _name_button_font is None
    ):
        raise RuntimeError("Train stage mode has not been initialized.")
    _stage_image.draw(
        game_config.SCREEN_WIDTH // 2,
        game_config.SCREEN_HEIGHT // 2,
        game_config.SCREEN_WIDTH,
        game_config.SCREEN_HEIGHT,
    )
    if game_state.player1_character == "superman":
        current_time = get_time()
        center_y = _SUPERMAN_Y + _jump_offset(
            _player1_jump_started_at, current_time
        )
        if _is_jump_active(_player1_jump_started_at, current_time):
            animation = _superman_animations["jump"]
            frame_index = _jump_animation_frame(
                _player1_jump_started_at, current_time
            )
        elif SDLK_s in _pressed_keys:
            animation = _superman_animations["crouch"]
            frame_index = _animation_frame(
                _player1_crouch_started_at,
                current_time,
                animation["frame_count"],
                hold_last_frame=True,
            )
        elif SDLK_d in _pressed_keys and SDLK_a not in _pressed_keys:
            animation = _superman_animations["forward"]
            frame_index = None
        elif SDLK_a in _pressed_keys and SDLK_d not in _pressed_keys:
            animation = _superman_animations["backward"]
            frame_index = None
        else:
            animation = _superman_animations["idle"]
            frame_index = None
        _draw_animation_frame(
            _superman_animation_image,
            animation,
            int(_superman_x),
            frame_index=frame_index,
            center_y=center_y,
        )
    if game_state.player2_character == "superman":
        current_time = get_time()
        center_y = _SUPERMAN_Y + _jump_offset(
            _player2_jump_started_at, current_time
        )
        if _is_jump_active(_player2_jump_started_at, current_time):
            animation = _superman_animations["jump"]
            frame_index = _jump_animation_frame(
                _player2_jump_started_at, current_time
            )
        elif SDLK_DOWN in _pressed_keys:
            animation = _superman_animations["crouch"]
            frame_index = _animation_frame(
                _player2_crouch_started_at,
                current_time,
                animation["frame_count"],
                hold_last_frame=True,
            )
        elif SDLK_LEFT in _pressed_keys and SDLK_RIGHT not in _pressed_keys:
            animation = _superman_animations["forward"]
            frame_index = None
        elif SDLK_RIGHT in _pressed_keys and SDLK_LEFT not in _pressed_keys:
            animation = _superman_animations["backward"]
            frame_index = None
        else:
            animation = _superman_animations["idle"]
            frame_index = None
        _draw_animation_frame(
            _superman_animation_image,
            animation,
            int(_superman_p2_x),
            True,
            frame_index,
            center_y,
        )
    _draw_health_bars()
