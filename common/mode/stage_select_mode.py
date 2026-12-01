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
from game_data import UI_LAYOUT
from stage_data import STAGES


_STAGE_SELECT_LAYOUT = UI_LAYOUT["stage_select"]
_DECISION_BUTTON_LAYOUT = UI_LAYOUT["shared"]["decision_button"]
_stage_select_image = None
_stage_button_image = None
_stage_selection_frame_image = None
_stage_preview_images = None
_exit_button_image = None
_exit_button_font = None
_hovered_stage_index = None
_selected_stage_index = None

_stage_button_positions = tuple(
    (
        round(x * game_config.SCREEN_SCALE),
        round(y * game_config.SCREEN_SCALE),
    )
    for x, y in _STAGE_SELECT_LAYOUT["button_positions"]
)
_stage_button_width = round(
    _STAGE_SELECT_LAYOUT["button_width"] * game_config.SCREEN_SCALE
)
_stage_button_height = round(
    _STAGE_SELECT_LAYOUT["button_height"] * game_config.SCREEN_SCALE
)
_stage_selection_frame_width = round(
    _STAGE_SELECT_LAYOUT["selection_frame_width"]
    * game_config.SCREEN_SCALE
)
_stage_selection_frame_height = round(
    _STAGE_SELECT_LAYOUT["selection_frame_height"]
    * game_config.SCREEN_SCALE
)
_stage_preview_width = round(
    _STAGE_SELECT_LAYOUT["preview_width"] * game_config.SCREEN_SCALE
)
_decision_button_width = round(
    _DECISION_BUTTON_LAYOUT["width"] * game_config.SCREEN_SCALE
)
_decision_button_height = round(
    _DECISION_BUTTON_LAYOUT["height"] * game_config.SCREEN_SCALE
)
_decision_button_margin = round(
    _DECISION_BUTTON_LAYOUT["margin"] * game_config.SCREEN_SCALE
)
_decision_button_center = (
    game_config.SCREEN_WIDTH
    - _decision_button_margin
    - _decision_button_width // 2,
    _decision_button_margin + _decision_button_height // 2,
)


def init():
    global _stage_select_image, _stage_button_image
    global _stage_selection_frame_image, _stage_preview_images
    global _exit_button_image, _exit_button_font
    global _hovered_stage_index, _selected_stage_index
    _hovered_stage_index = None
    _selected_stage_index = None
    image_path = game_config.RESOURCE_DIR / "screen" / "main_select.png"
    _stage_select_image = load_image(str(image_path))
    button_path = game_config.RESOURCE_DIR / "screen" / "stage_select_button.png"
    _stage_button_image = load_image(str(button_path))
    frame_path = game_config.RESOURCE_DIR / "screen" / "stage_select.png"
    _stage_selection_frame_image = load_image(str(frame_path))
    _stage_preview_images = tuple(
        load_image(str(game_config.RESOURCE_DIR / stage.image_path))
        for stage in STAGES
    )
    _exit_button_image, _exit_button_font = menu_ui.load_exit_button_assets()


def finish():
    global _stage_select_image, _stage_button_image
    global _stage_selection_frame_image, _stage_preview_images
    global _exit_button_image, _exit_button_font
    global _hovered_stage_index, _selected_stage_index
    _stage_select_image = None
    _stage_button_image = None
    _stage_selection_frame_image = None
    _stage_preview_images = None
    _exit_button_image = None
    _exit_button_font = None
    _hovered_stage_index = None
    _selected_stage_index = None


def _stage_index_at(event):
    for index, (x, y) in enumerate(_stage_button_positions):
        if menu_ui.point_over_button(
            event,
            x,
            y,
            _stage_button_width,
            _stage_button_height,
        ):
            return index
    return None


def _is_stage_button_clicked(event, index):
    if event.type != SDL_MOUSEBUTTONDOWN or event.button != SDL_BUTTON_LEFT:
        return False

    x, y = _stage_button_positions[index]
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
    global _hovered_stage_index, _selected_stage_index
    for event in get_events():
        if event.type == SDL_QUIT:
            return "quit"
        if event.type == SDL_MOUSEMOTION:
            _hovered_stage_index = _stage_index_at(event)
        if menu_ui.exit_button_clicked(event):
            return "character_select"
        for index in range(len(STAGES)):
            if _is_stage_button_clicked(event, index):
                _selected_stage_index = index
                break
        if (
            _is_decision_button_clicked(event)
            and _selected_stage_index is not None
        ):
            game_state.selected_stage_id = STAGES[
                _selected_stage_index
            ].stage_id
            return "train_stage"
    return None


def draw():
    if (
        _stage_select_image is None
        or _stage_button_image is None
        or _stage_selection_frame_image is None
        or _stage_preview_images is None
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
    for index, (x, y) in enumerate(_stage_button_positions):
        preview_image = _stage_preview_images[index]
        preview_height = (
            _stage_preview_width * preview_image.h / preview_image.w
        )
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
        preview_image.draw(x, y, _stage_preview_width, preview_height)
    if _hovered_stage_index is not None:
        menu_ui.draw_hover_button(
            _exit_button_image,
            _exit_button_font,
            STAGES[_hovered_stage_index].display_name,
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
        decision_x - round(
            _DECISION_BUTTON_LAYOUT["label_x_offset"]
            * game_config.SCREEN_SCALE
        ),
        decision_y,
        "결정",
        (255, 255, 255),
    )
