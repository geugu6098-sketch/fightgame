from pico2d import (
    SDL_BUTTON_LEFT,
    SDL_MOUSEBUTTONDOWN,
    SDL_MOUSEMOTION,
    SDL_QUIT,
    get_events,
    load_image,
)

import game_config
import game_state
import menu_ui


_character_select_image = None
_character_button_image = None
_superman_logo = None
_player1_marker_image = None
_player2_marker_image = None
_exit_button_image = None
_exit_button_font = None
_first_character_button_hovered = False
_player1_button_index = None
_player2_button_index = None

_character_button_positions = tuple(
    (
        round(x * game_config.SCREEN_SCALE),
        round(y * game_config.SCREEN_SCALE),
    )
    for x, y in (
        (380, 460),
        (640, 460),
        (900, 460),
        (380, 245),
        (640, 245),
        (900, 245),
    )
)
_character_button_size = round(200 * game_config.SCREEN_SCALE)
_superman_logo_size = round(150 * game_config.SCREEN_SCALE)
_player_marker_size = round(64 * game_config.SCREEN_SCALE)
_decision_button_width = round(240 * game_config.SCREEN_SCALE)
_decision_button_height = round(72 * game_config.SCREEN_SCALE)
_decision_button_margin = round(12 * game_config.SCREEN_SCALE)
_decision_button_center = (
    game_config.SCREEN_WIDTH
    - _decision_button_margin
    - _decision_button_width // 2,
    _decision_button_margin + _decision_button_height // 2,
)


def init():
    global _character_select_image, _character_button_image, _superman_logo
    global _player1_marker_image, _player2_marker_image
    global _exit_button_image, _exit_button_font
    global _first_character_button_hovered
    global _player1_button_index, _player2_button_index
    game_state.player1_character = None
    game_state.player2_character = None
    _first_character_button_hovered = False
    _player1_button_index = None
    _player2_button_index = None
    image_path = game_config.RESOURCE_DIR / "screen" / "main_select.png"
    _character_select_image = load_image(str(image_path))
    button_path = game_config.RESOURCE_DIR / "screen" / "character_select_button.png"
    _character_button_image = load_image(str(button_path))
    logo_path = (
        game_config.RESOURCE_DIR
        / "character"
        / "superman"
        / "superman_logo.png"
    )
    _superman_logo = load_image(str(logo_path))
    _player1_marker_image = load_image(
        str(game_config.RESOURCE_DIR / "screen" / "1p.png")
    )
    _player2_marker_image = load_image(
        str(game_config.RESOURCE_DIR / "screen" / "2p.png")
    )
    _exit_button_image, _exit_button_font = menu_ui.load_exit_button_assets()


def finish():
    global _character_select_image, _character_button_image, _superman_logo
    global _player1_marker_image, _player2_marker_image
    global _exit_button_image, _exit_button_font
    global _first_character_button_hovered
    global _player1_button_index, _player2_button_index
    _character_select_image = None
    _character_button_image = None
    _superman_logo = None
    _player1_marker_image = None
    _player2_marker_image = None
    _exit_button_image = None
    _exit_button_font = None
    _first_character_button_hovered = False
    _player1_button_index = None
    _player2_button_index = None


def _is_first_character_button_clicked(event):
    if event.type != SDL_MOUSEBUTTONDOWN or event.button != SDL_BUTTON_LEFT:
        return False

    x, y = _character_button_positions[0]
    mouse_y = game_config.SCREEN_HEIGHT - event.y
    half_size = _character_button_size // 2
    return (
        x - half_size <= event.x <= x + half_size
        and y - half_size <= mouse_y <= y + half_size
    )


def _is_decision_button_clicked(event):
    if event.type != SDL_MOUSEBUTTONDOWN or event.button != SDL_BUTTON_LEFT:
        return False

    center_x, center_y = _decision_button_center
    mouse_y = game_config.SCREEN_HEIGHT - event.y
    return (
        center_x - _decision_button_width // 2
        <= event.x
        <= center_x + _decision_button_width // 2
        and center_y - _decision_button_height // 2
        <= mouse_y
        <= center_y + _decision_button_height // 2
    )


def handle_events():
    global _first_character_button_hovered
    global _player1_button_index, _player2_button_index
    for event in get_events():
        if event.type == SDL_QUIT:
            return "quit"
        if event.type == SDL_MOUSEMOTION:
            x, y = _character_button_positions[0]
            _first_character_button_hovered = menu_ui.point_over_button(
                event,
                x,
                y,
                _character_button_size,
                _character_button_size,
            )
        if menu_ui.exit_button_clicked(event):
            return "select"
        if _is_first_character_button_clicked(event):
            if game_state.player1_character is None:
                game_state.player1_character = "superman"
                _player1_button_index = 0
            elif game_state.player2_character is None:
                game_state.player2_character = "superman"
                _player2_button_index = 0
        if _is_decision_button_clicked(event):
            if (
                game_state.player1_character is not None
                and game_state.player2_character is not None
            ):
                return "stage_select"
    return None


def draw():
    if (
        _character_select_image is None
        or _character_button_image is None
        or _superman_logo is None
        or _player1_marker_image is None
        or _player2_marker_image is None
        or _exit_button_image is None
        or _exit_button_font is None
    ):
        raise RuntimeError("Character select mode has not been initialized.")
    _character_select_image.draw(
        game_config.SCREEN_WIDTH // 2,
        game_config.SCREEN_HEIGHT // 2,
        game_config.SCREEN_WIDTH,
        game_config.SCREEN_HEIGHT,
    )
    for x, y in _character_button_positions:
        _character_button_image.draw(
            x,
            y,
            _character_button_size,
            _character_button_size,
        )
    x, y = _character_button_positions[0]
    _superman_logo.draw(x, y, _superman_logo_size, _superman_logo_size)
    if _player1_button_index is not None:
        x, y = _character_button_positions[_player1_button_index]
        _player1_marker_image.draw(
            x - _character_button_size // 2 - _player_marker_size // 2,
            y,
            _player_marker_size,
            _player_marker_size,
        )
    if _player2_button_index is not None:
        x, y = _character_button_positions[_player2_button_index]
        _player2_marker_image.draw(
            x + _character_button_size // 2 + _player_marker_size // 2,
            y,
            _player_marker_size,
            _player_marker_size,
        )
    if _first_character_button_hovered:
        menu_ui.draw_hover_button(
            _exit_button_image,
            _exit_button_font,
            "슈퍼맨",
            60,
        )
    menu_ui.draw_exit_button(_exit_button_image, _exit_button_font)
    decision_x, decision_y = _decision_button_center
    _exit_button_image.draw(
        decision_x,
        decision_y,
        _decision_button_width,
        _decision_button_height,
    )
    _exit_button_font.draw(
        decision_x - round(20 * game_config.SCREEN_SCALE),
        decision_y,
        "결정",
        (255, 255, 255),
    )
