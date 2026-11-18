import game_config
import game_state
import menu_ui
from pico2d import load_image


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


class HUD:
    def __init__(self):
        health_bar_path = game_config.RESOURCE_DIR / "screen" / "health_bar.png"
        self._health_bar_image = load_image(str(health_bar_path))
        (
            self._name_button_image,
            self._name_button_font,
        ) = menu_ui.load_exit_button_assets()

    def draw(self):
        players = (
            game_state.player1_character,
            game_state.player2_character,
        )
        for center_x, player_number, mirrored in _HEALTH_BAR_PLAYERS:
            if mirrored:
                self._health_bar_image.composite_draw(
                    0,
                    "h",
                    center_x,
                    _HEALTH_BAR_Y,
                    _HEALTH_BAR_WIDTH,
                    _HEALTH_BAR_HEIGHT,
                )
            else:
                self._health_bar_image.draw(
                    center_x,
                    _HEALTH_BAR_Y,
                    _HEALTH_BAR_WIDTH,
                    _HEALTH_BAR_HEIGHT,
                )
            character_name, label_width = _CHARACTER_LABELS.get(
                players[player_number - 1],
                _DEFAULT_CHARACTER_LABEL,
            )
            self._name_button_image.draw(
                center_x,
                _NAME_BUTTON_Y,
                _NAME_BUTTON_WIDTH,
                _NAME_BUTTON_HEIGHT,
            )
            self._name_button_font.draw(
                center_x - label_width // 2,
                _NAME_BUTTON_Y,
                character_name,
                (255, 255, 255),
            )
