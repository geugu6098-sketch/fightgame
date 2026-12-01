from pico2d import (
    SDL_BUTTON_LEFT,
    SDL_MOUSEBUTTONDOWN,
    SDL_MOUSEBUTTONUP,
    SDL_MOUSEMOTION,
    SDL_QUIT,
    draw_circle,
    get_events,
    load_image,
)

import game_config
import game_state
import menu_ui
from game_data import UI_LAYOUT


_OPTIONS_LAYOUT = UI_LAYOUT["options"]
_options_image = None
_exit_button_image = None
_exit_button_font = None
_is_dragging_brightness = False
_brightness_slider_center = (
    game_config.SCREEN_WIDTH // 2,
    game_config.SCREEN_HEIGHT // 2,
)
_brightness_slider_width = round(
    _OPTIONS_LAYOUT["slider_width"] * game_config.SCREEN_SCALE
)
_brightness_slider_height = round(
    _OPTIONS_LAYOUT["slider_height"] * game_config.SCREEN_SCALE
)
_brightness_handle_radius = round(
    _OPTIONS_LAYOUT["handle_radius"] * game_config.SCREEN_SCALE
)
_brightness_handle_min_x = (
    _brightness_slider_center[0]
    - _brightness_slider_width // 2
    + _brightness_handle_radius
)
_brightness_handle_max_x = (
    _brightness_slider_center[0]
    + _brightness_slider_width // 2
    - _brightness_handle_radius
)
_brightness_title_y = (
    _brightness_slider_center[1]
    + _brightness_slider_height // 2
    + round(
        _OPTIONS_LAYOUT["title_vertical_offset"]
        * game_config.SCREEN_SCALE
    )
)
_brightness_labels_y = (
    _brightness_slider_center[1]
    - _brightness_slider_height // 2
    - round(
        _OPTIONS_LAYOUT["labels_vertical_offset"]
        * game_config.SCREEN_SCALE
    )
)


def init():
    global _options_image, _exit_button_image, _exit_button_font
    global _is_dragging_brightness
    screen_path = game_config.RESOURCE_DIR / "screen"
    _options_image = load_image(str(screen_path / "main_select.png"))
    _exit_button_image, _exit_button_font = menu_ui.load_exit_button_assets()
    _is_dragging_brightness = False


def finish():
    global _options_image, _exit_button_image, _exit_button_font
    global _is_dragging_brightness
    _options_image = None
    _exit_button_image = None
    _exit_button_font = None
    _is_dragging_brightness = False


def _update_brightness_from_mouse_x(mouse_x):
    slider_range = _brightness_handle_max_x - _brightness_handle_min_x
    fraction = (mouse_x - _brightness_handle_min_x) / slider_range
    fraction = max(0.0, min(1.0, fraction))
    game_state.screen_brightness = (
        game_config.SCREEN_BRIGHTNESS_MIN
        + fraction
        * (
            game_config.SCREEN_BRIGHTNESS_MAX
            - game_config.SCREEN_BRIGHTNESS_MIN
        )
    )


def _brightness_handle_x():
    fraction = (
        game_state.screen_brightness
        - game_config.SCREEN_BRIGHTNESS_MIN
    ) / (
        game_config.SCREEN_BRIGHTNESS_MAX
        - game_config.SCREEN_BRIGHTNESS_MIN
    )
    return round(
        _brightness_handle_min_x
        + fraction
        * (_brightness_handle_max_x - _brightness_handle_min_x)
    )


def handle_events():
    global _is_dragging_brightness
    for event in get_events():
        if event.type == SDL_QUIT:
            return "quit"
        if menu_ui.exit_button_clicked(event):
            _is_dragging_brightness = False
            return "select"
        if (
            event.type == SDL_MOUSEBUTTONDOWN
            and event.button == SDL_BUTTON_LEFT
            and menu_ui.point_over_button(
                event,
                *_brightness_slider_center,
                _brightness_slider_width,
                _brightness_slider_height,
            )
        ):
            _is_dragging_brightness = True
            _update_brightness_from_mouse_x(event.x)
        elif (
            event.type == SDL_MOUSEMOTION
            and _is_dragging_brightness
        ):
            _update_brightness_from_mouse_x(event.x)
        elif (
            event.type == SDL_MOUSEBUTTONUP
            and event.button == SDL_BUTTON_LEFT
        ):
            _is_dragging_brightness = False
    return None


def draw():
    if _options_image is None or _exit_button_image is None or _exit_button_font is None:
        raise RuntimeError("Option mode has not been initialized.")
    _options_image.draw(
        game_config.SCREEN_WIDTH // 2,
        game_config.SCREEN_HEIGHT // 2,
        game_config.SCREEN_WIDTH,
        game_config.SCREEN_HEIGHT,
    )
    slider_x, slider_y = _brightness_slider_center
    _exit_button_image.draw(
        slider_x,
        slider_y,
        _brightness_slider_width,
        _brightness_slider_height,
    )
    _exit_button_font.draw(
        slider_x
        - round(
            _OPTIONS_LAYOUT["title_x_offset"]
            * game_config.SCREEN_SCALE
        ),
        _brightness_title_y,
        "화면 밝기",
        (255, 255, 255),
    )
    _exit_button_font.draw(
        _brightness_handle_min_x
        - round(
            _OPTIONS_LAYOUT["dark_label_x_offset"]
            * game_config.SCREEN_SCALE
        ),
        _brightness_labels_y,
        "어두움",
        (255, 255, 255),
    )
    _exit_button_font.draw(
        _brightness_handle_max_x
        + round(
            _OPTIONS_LAYOUT["bright_label_x_offset"]
            * game_config.SCREEN_SCALE
        ),
        _brightness_labels_y,
        "밝음",
        (255, 255, 255),
    )
    handle_x = _brightness_handle_x()
    draw_circle(
        handle_x,
        slider_y,
        _brightness_handle_radius + round(4 * game_config.SCREEN_SCALE),
        45,
        45,
        45,
        255,
        filled=True,
    )
    draw_circle(
        handle_x,
        slider_y,
        _brightness_handle_radius,
        160,
        160,
        160,
        255,
        filled=True,
    )
    menu_ui.draw_exit_button(_exit_button_image, _exit_button_font)
