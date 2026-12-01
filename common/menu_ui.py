import os
from pathlib import Path

from pico2d import SDL_BUTTON_LEFT, SDL_MOUSEBUTTONDOWN, load_font, load_image

import game_config
from game_data import UI_LAYOUT


_MAIN_MENU_LAYOUT = UI_LAYOUT["shared"]["main_menu"]
_EXIT_BUTTON_LAYOUT = UI_LAYOUT["shared"]["exit_button"]
_HOVER_BUTTON_LAYOUT = UI_LAYOUT["shared"]["hover_button"]

_BUTTON_WIDTH = round(
    _MAIN_MENU_LAYOUT["button_width"] * game_config.SCREEN_SCALE
)
_BUTTON_HEIGHT = round(
    _MAIN_MENU_LAYOUT["button_height"] * game_config.SCREEN_SCALE
)
_BUTTON_CENTER_X = round(
    _MAIN_MENU_LAYOUT["button_center_x"] * game_config.SCREEN_SCALE
)
_BUTTON_VERTICAL_SPACING = round(
    _MAIN_MENU_LAYOUT["button_vertical_spacing"] * game_config.SCREEN_SCALE
)
_FONT_SIZE = round(
    _MAIN_MENU_LAYOUT["font_size"] * game_config.SCREEN_SCALE
)
_EXIT_BUTTON_WIDTH = round(
    _EXIT_BUTTON_LAYOUT["width"] * game_config.SCREEN_SCALE
)
_EXIT_BUTTON_HEIGHT = round(
    _EXIT_BUTTON_LAYOUT["height"] * game_config.SCREEN_SCALE
)
_EXIT_BUTTON_MARGIN = round(
    _EXIT_BUTTON_LAYOUT["margin"] * game_config.SCREEN_SCALE
)
_EXIT_BUTTON_CENTER_X = _EXIT_BUTTON_MARGIN + _EXIT_BUTTON_WIDTH // 2
_EXIT_BUTTON_CENTER_Y = (
    game_config.SCREEN_HEIGHT - _EXIT_BUTTON_MARGIN - _EXIT_BUTTON_HEIGHT // 2
)
_EXIT_FONT_SIZE = round(
    _EXIT_BUTTON_LAYOUT["font_size"] * game_config.SCREEN_SCALE
)
_HOVER_BUTTON_TOP_MARGIN = round(
    _HOVER_BUTTON_LAYOUT["top_margin"] * game_config.SCREEN_SCALE
)


def load_ui_font(size):
    font_path = Path(os.environ["WINDIR"]) / "Fonts" / "malgunbd.ttf"
    return load_font(str(font_path), size)


def load_assets():
    screen_path = game_config.RESOURCE_DIR / "screen"
    return (
        load_image(str(screen_path / "mod_select.png")),
        load_image(str(screen_path / "button.png")),
        load_ui_font(_FONT_SIZE),
    )


def load_exit_button_assets():
    screen_path = game_config.RESOURCE_DIR / "screen"
    return (
        load_image(str(screen_path / "button.png")),
        load_ui_font(_EXIT_FONT_SIZE),
    )


def draw(background_image, button_image, button_font, menu_items):
    background_image.draw(
        game_config.SCREEN_WIDTH // 2,
        game_config.SCREEN_HEIGHT // 2,
        game_config.SCREEN_WIDTH,
        game_config.SCREEN_HEIGHT,
    )
    first_button_y = game_config.SCREEN_HEIGHT // 2 + (
        (len(menu_items) - 1) * _BUTTON_VERTICAL_SPACING // 2
    )
    for index, (label, label_width) in enumerate(menu_items):
        button_y = first_button_y - index * _BUTTON_VERTICAL_SPACING
        button_image.draw(
            _BUTTON_CENTER_X,
            button_y,
            _BUTTON_WIDTH,
            _BUTTON_HEIGHT,
        )
        button_font.draw(
            _BUTTON_CENTER_X
            - round(label_width * game_config.SCREEN_SCALE) // 2,
            button_y,
            label,
            (255, 255, 255),
        )


def draw_exit_button(button_image, button_font):
    button_image.draw(
        _EXIT_BUTTON_CENTER_X,
        _EXIT_BUTTON_CENTER_Y,
        _EXIT_BUTTON_WIDTH,
        _EXIT_BUTTON_HEIGHT,
    )
    button_font.draw(
        _EXIT_BUTTON_CENTER_X
        - round(
            _EXIT_BUTTON_LAYOUT["label_x_offset"]
            * game_config.SCREEN_SCALE
        ),
        _EXIT_BUTTON_CENTER_Y,
        "나가기",
        (255, 255, 255),
    )


def draw_hover_button(
    button_image,
    button_font,
    label,
    label_width,
):
    hover_button_x = game_config.SCREEN_WIDTH // 2
    hover_button_y = (
        game_config.SCREEN_HEIGHT
        - _HOVER_BUTTON_TOP_MARGIN
        - _EXIT_BUTTON_HEIGHT // 2
    )
    button_image.draw(
        hover_button_x,
        hover_button_y,
        _EXIT_BUTTON_WIDTH,
        _EXIT_BUTTON_HEIGHT,
    )
    button_font.draw(
        hover_button_x
        - round(label_width * game_config.SCREEN_SCALE) // 2,
        hover_button_y,
        label,
        (255, 255, 255),
    )


def point_over_button(event, center_x, center_y, width, height):
    mouse_y = game_config.SCREEN_HEIGHT - event.y
    return (
        center_x - width // 2 <= event.x <= center_x + width // 2
        and center_y - height // 2 <= mouse_y <= center_y + height // 2
    )


def exit_button_clicked(event):
    if event.type != SDL_MOUSEBUTTONDOWN or event.button != SDL_BUTTON_LEFT:
        return False

    mouse_y = game_config.SCREEN_HEIGHT - event.y
    button_left = _EXIT_BUTTON_CENTER_X - _EXIT_BUTTON_WIDTH // 2
    button_right = _EXIT_BUTTON_CENTER_X + _EXIT_BUTTON_WIDTH // 2
    button_bottom = _EXIT_BUTTON_CENTER_Y - _EXIT_BUTTON_HEIGHT // 2
    button_top = _EXIT_BUTTON_CENTER_Y + _EXIT_BUTTON_HEIGHT // 2
    return (
        button_left <= event.x <= button_right
        and button_bottom <= mouse_y <= button_top
    )


def clicked_button_index(event, button_count):
    if event.type != SDL_MOUSEBUTTONDOWN or event.button != SDL_BUTTON_LEFT:
        return None

    mouse_y = game_config.SCREEN_HEIGHT - event.y
    first_button_y = game_config.SCREEN_HEIGHT // 2 + (
        (button_count - 1) * _BUTTON_VERTICAL_SPACING // 2
    )
    button_left = _BUTTON_CENTER_X - _BUTTON_WIDTH // 2
    button_right = _BUTTON_CENTER_X + _BUTTON_WIDTH // 2
    for index in range(button_count):
        button_y = first_button_y - index * _BUTTON_VERTICAL_SPACING
        button_bottom = button_y - _BUTTON_HEIGHT // 2
        button_top = button_y + _BUTTON_HEIGHT // 2
        if (
            button_left <= event.x <= button_right
            and button_bottom <= mouse_y <= button_top
        ):
            return index
    return None
