from pico2d import SDL_QUIT, get_events

import game_state
import menu_ui


_menu_items = (
    ("혼자 하기", 122),
    ("같이 하기", 122),
    ("연습", 56),
)
_PLAY_MODES = (
    game_state.PLAY_MODE_SOLO,
    game_state.PLAY_MODE_VERSUS,
    game_state.PLAY_MODE_PRACTICE,
)
_background_image = None
_button_image = None
_button_font = None
_exit_button_image = None
_exit_button_font = None


def init():
    global _background_image, _button_image, _button_font
    global _exit_button_image, _exit_button_font
    _background_image, _button_image, _button_font = menu_ui.load_assets()
    _exit_button_image, _exit_button_font = menu_ui.load_exit_button_assets()


def finish():
    global _background_image, _button_image, _button_font
    global _exit_button_image, _exit_button_font
    _background_image = None
    _button_image = None
    _button_font = None
    _exit_button_image = None
    _exit_button_font = None


def handle_events():
    for event in get_events():
        if event.type == SDL_QUIT:
            return "quit"
        if menu_ui.exit_button_clicked(event):
            return "select"
        clicked_index = menu_ui.clicked_button_index(
            event,
            len(_menu_items),
        )
        if clicked_index is not None:
            game_state.play_mode = _PLAY_MODES[clicked_index]
            return "character_select"
    return None


def draw():
    if (
        _background_image is None
        or _button_image is None
        or _button_font is None
        or _exit_button_image is None
        or _exit_button_font is None
    ):
        raise RuntimeError("Game mode has not been initialized.")
    menu_ui.draw(
        _background_image,
        _button_image,
        _button_font,
        _menu_items,
    )
    menu_ui.draw_exit_button(_exit_button_image, _exit_button_font)
