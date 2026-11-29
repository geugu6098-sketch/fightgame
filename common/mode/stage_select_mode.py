from pico2d import (
    SDL_BUTTON_LEFT,
    SDL_MOUSEBUTTONDOWN,
    SDL_MOUSEMOTION,
    SDL_QUIT,
    get_events,
    load_image,
)

import game_config
import menu_ui


_stage_select_image = None
_stage_button_image = None
_stage_selection_frame_image = None
_stage_preview_image = None
_exit_button_image = None
_exit_button_font = None
_first_stage_button_hovered = False
_selected_stage_index = None

_stage_button_positions = tuple(
    (
        round(x * game_config.SCREEN_SCALE),
        round(y * game_config.SCREEN_SCALE),
    )
    for x, y in (
        (230, 470),
        (640, 470),
        (1050, 470),
        (230, 250),
        (640, 250),
        (1050, 250),
    )
)
_stage_button_width = round(300 * game_config.SCREEN_SCALE)
_stage_button_height = round(169 * game_config.SCREEN_SCALE)
_stage_selection_frame_width = round(320 * game_config.SCREEN_SCALE)
_stage_selection_frame_height = round(180 * game_config.SCREEN_SCALE)
_stage_preview_width = round(250 * game_config.SCREEN_SCALE)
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
    global _stage_select_image, _stage_button_image
    global _stage_selection_frame_image, _stage_preview_image
    global _exit_button_image, _exit_button_font
    global _first_stage_button_hovered, _selected_stage_index
    _first_stage_button_hovered = False
    _selected_stage_index = None
    image_path = game_config.RESOURCE_DIR / "screen" / "main_select.png"
    _stage_select_image = load_image(str(image_path))
    button_path = game_config.RESOURCE_DIR / "screen" / "stage_select_button.png"
    _stage_button_image = load_image(str(button_path))
    frame_path = game_config.RESOURCE_DIR / "screen" / "stage_select.png"
    _stage_selection_frame_image = load_image(str(frame_path))
    preview_path = game_config.RESOURCE_DIR / "stage" / "train_stage.png"
    _stage_preview_image = load_image(str(preview_path))
    _exit_button_image, _exit_button_font = menu_ui.load_exit_button_assets()


def finish():
    global _stage_select_image, _stage_button_image
    global _stage_selection_frame_image, _stage_preview_image
    global _exit_button_image, _exit_button_font
    global _first_stage_button_hovered, _selected_stage_index
    _stage_select_image = None
    _stage_button_image = None
    _stage_selection_frame_image = None
    _stage_preview_image = None
    _exit_button_image = None
    _exit_button_font = None
    _first_stage_button_hovered = False
    _selected_stage_index = None


def _is_first_stage_button_clicked(event):
    if event.type != SDL_MOUSEBUTTONDOWN or event.button != SDL_BUTTON_LEFT:
        return False

    x, y = _stage_button_positions[0]
    mouse_y = game_config.SCREEN_HEIGHT - event.y
    half_width = _stage_button_width // 2
    half_height = _stage_button_height // 2
    return (
        x - half_width <= event.x <= x + half_width
        and y - half_height <= mouse_y <= y + half_height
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
    global _first_stage_button_hovered, _selected_stage_index
    for event in get_events():
        if event.type == SDL_QUIT:
            return "quit"
        if event.type == SDL_MOUSEMOTION:
            x, y = _stage_button_positions[0]
            _first_stage_button_hovered = menu_ui.point_over_button(
                event,
                x,
                y,
                _stage_button_width,
                _stage_button_height,
            )
        if menu_ui.exit_button_clicked(event):
            return "character_select"
        if _is_first_stage_button_clicked(event):
            _selected_stage_index = 0
        if _is_decision_button_clicked(event) and _selected_stage_index == 0:
            return "train_stage"
    return None


def draw():
    if (
        _stage_select_image is None
        or _stage_button_image is None
        or _stage_selection_frame_image is None
        or _stage_preview_image is None
        or _exit_button_image is None
        or _exit_button_font is None
    ):
        raise RuntimeError("Stage select mode has not been initialized.")
    _stage_select_image.draw(
        game_config.SCREEN_WIDTH // 2,
        game_config.SCREEN_HEIGHT // 2,
        game_config.SCREEN_WIDTH,
        game_config.SCREEN_HEIGHT,
    )
    preview_height = (
        _stage_preview_width
        * _stage_preview_image.h
        / _stage_preview_image.w
    )
    for index, (x, y) in enumerate(_stage_button_positions):
        if index == _selected_stage_index:
            _stage_selection_frame_image.draw(
                x,
                y,
                _stage_selection_frame_width,
                _stage_selection_frame_height,
            )
        _stage_button_image.draw(
            x,
            y,
            _stage_button_width,
            _stage_button_height,
        )
        if index == 0:
            _stage_preview_image.draw(
                x,
                y,
                _stage_preview_width,
                preview_height,
            )
    if _first_stage_button_hovered:
        menu_ui.draw_hover_button(
            _exit_button_image,
            _exit_button_font,
            "트레이닝 룸",
            112,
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
