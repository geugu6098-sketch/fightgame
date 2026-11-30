import math

import game_config
import game_state
import menu_ui
from mode.train_stage.combat import MAX_HEALTH
from pico2d import draw_rectangle, load_image


_HEALTH_BAR_WIDTH = round(560 * game_config.SCREEN_SCALE)
_HEALTH_BAR_HEIGHT = round(187 * game_config.SCREEN_SCALE)
_HEALTH_BAR_Y = round(595 * game_config.SCREEN_SCALE)
_HEALTH_BAR_PLAYERS = (
    (round(350 * game_config.SCREEN_SCALE), 1, False),
    (round(930 * game_config.SCREEN_SCALE), 2, True),
)
_HEALTH_BAR_FILL_BOUNDS = (141, 313, 2034, 371)
_NAME_BUTTON_WIDTH = round(160 * game_config.SCREEN_SCALE)
_NAME_BUTTON_HEIGHT = round(48 * game_config.SCREEN_SCALE)
_NAME_BUTTON_Y = round(687 * game_config.SCREEN_SCALE)
_MATCH_RESULT_FONT_SIZE = 72
_ABILITY_BUTTON_SIZE = round(72 * game_config.SCREEN_SCALE)
_ABILITY_BUTTON_GAP = round(12 * game_config.SCREEN_SCALE)
_ABILITY_BUTTON_MARGIN = round(20 * game_config.SCREEN_SCALE)
_ABILITY_NUMBER_FONT_SIZE = round(26 * game_config.SCREEN_SCALE)
_ABILITY_DETAIL_FONT_SIZE = round(14 * game_config.SCREEN_SCALE)
_CHARACTER_LABELS = {
    "superman": ("슈퍼맨", 60),
    "batman": ("배트맨", 60),
}
_DEFAULT_CHARACTER_LABEL = ("상대", 40)


class HUD:
    def __init__(self):
        health_bar_path = game_config.RESOURCE_DIR / "screen" / "health_bar.png"
        self._health_bar_image = load_image(str(health_bar_path))
        (
            self._name_button_image,
            self._name_button_font,
        ) = menu_ui.load_exit_button_assets()
        self._match_result_font = menu_ui.load_ui_font(
            _MATCH_RESULT_FONT_SIZE
        )
        self._ability_number_font = menu_ui.load_ui_font(
            _ABILITY_NUMBER_FONT_SIZE
        )
        self._ability_detail_font = menu_ui.load_ui_font(
            _ABILITY_DETAIL_FONT_SIZE
        )

    def draw(self, players, current_time):
        characters = (
            game_state.player1_character,
            game_state.player2_character,
        )
        for player, (center_x, player_number, mirrored) in zip(
            players,
            _HEALTH_BAR_PLAYERS,
        ):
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
            self._draw_health_bar_depletion(
                center_x,
                player_number,
                player.health,
            )
            character_name, label_width = _CHARACTER_LABELS.get(
                characters[player_number - 1],
                _DEFAULT_CHARACTER_LABEL,
            )
            self._name_button_image.draw(
                center_x,
                _NAME_BUTTON_Y,
                _NAME_BUTTON_WIDTH,
                _NAME_BUTTON_HEIGHT,
            )
            self._name_button_font.draw(
                center_x - round(
                    label_width * game_config.SCREEN_SCALE
                ) // 2,
                _NAME_BUTTON_Y,
                character_name,
                (255, 255, 255),
            )
            self._draw_ability_buttons(
                player,
                player_number,
                current_time,
            )

    def _draw_ability_buttons(self, player, player_number, current_time):
        size = _ABILITY_BUTTON_SIZE
        step = size + _ABILITY_BUTTON_GAP
        center_y = _ABILITY_BUTTON_MARGIN + size // 2
        attack_names = player.special_attack_names
        for index, attack_name in enumerate(attack_names):
            if player_number == 1:
                center_x = _ABILITY_BUTTON_MARGIN + size // 2 + index * step
            else:
                center_x = (
                    game_config.SCREEN_WIDTH
                    - _ABILITY_BUTTON_MARGIN
                    - size // 2
                    - (len(attack_names) - 1 - index) * step
                )
            self._name_button_image.draw(
                center_x,
                center_y,
                size,
                size,
            )
            self._ability_number_font.draw(
                center_x - round(9 * game_config.SCREEN_SCALE),
                center_y,
                player.special_attack_key_labels[index],
                (255, 255, 255),
            )

            cooldown = player.get_special_cooldown_remaining(
                attack_name,
                current_time,
            )
            if cooldown > 0:
                displayed_cooldown = math.ceil(cooldown * 10) / 10
                cooldown_text = "{:.1f}s".format(displayed_cooldown)
                self._ability_detail_font.draw(
                    center_x - round(20 * game_config.SCREEN_SCALE),
                    center_y
                    + size // 2
                    + round(10 * game_config.SCREEN_SCALE),
                    cooldown_text,
                    (255, 100, 100),
                )

    def _draw_health_bar_depletion(self, center_x, player_number, health):
        x_start, y_start, x_end, y_end = _HEALTH_BAR_FILL_BOUNDS
        scale_x = _HEALTH_BAR_WIDTH / self._health_bar_image.w
        scale_y = _HEALTH_BAR_HEIGHT / self._health_bar_image.h
        bar_left = center_x - _HEALTH_BAR_WIDTH / 2 + x_start * scale_x
        bar_right = center_x - _HEALTH_BAR_WIDTH / 2 + x_end * scale_x
        bar_bottom = (
            _HEALTH_BAR_Y
            - _HEALTH_BAR_HEIGHT / 2
            + (self._health_bar_image.h - y_end) * scale_y
        )
        bar_top = (
            _HEALTH_BAR_Y
            - _HEALTH_BAR_HEIGHT / 2
            + (self._health_bar_image.h - y_start) * scale_y
        )
        remaining_health = max(0, min(health, MAX_HEALTH)) / MAX_HEALTH
        if player_number == 1:
            mask_left = bar_left + (bar_right - bar_left) * remaining_health
            mask_right = bar_right
        else:
            mask_left = bar_left
            mask_right = bar_right - (bar_right - bar_left) * remaining_health
        if mask_left < mask_right:
            draw_rectangle(
                mask_left,
                bar_bottom,
                mask_right,
                bar_top,
                r=26,
                g=23,
                b=36,
                filled=True,
            )

    def draw_match_result(self, text, is_ko):
        center_x = game_config.SCREEN_WIDTH // 2
        center_y = game_config.SCREEN_HEIGHT // 2
        text_width = 350 if is_ko else 310
        text_color = (255, 75, 75) if is_ko else (255, 220, 70)
        self._match_result_font.draw(
            center_x - text_width // 2,
            center_y,
            text,
            text_color,
        )
