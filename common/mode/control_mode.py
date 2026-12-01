from pico2d import SDL_QUIT, get_events, load_image

import game_config
import menu_ui
from game_data import UI_LAYOUT


_CONTROLS_LAYOUT = UI_LAYOUT["controls"]
_control_image = None
_control_panel_image = None
_title_font = None
_panel_title_font = None
_control_font = None
_exit_button_image = None
_exit_button_font = None
_CONTROL_COLUMN_CENTERS = (
    round(
        _CONTROLS_LAYOUT["column_edge_offsets"][0]
        * game_config.SCREEN_SCALE
    ),
    game_config.SCREEN_WIDTH
    - round(
        _CONTROLS_LAYOUT["column_edge_offsets"][1]
        * game_config.SCREEN_SCALE
    ),
)
_CONTROL_PANEL_WIDTH = round(
    _CONTROLS_LAYOUT["panel_width"] * game_config.SCREEN_SCALE
)
_CONTROL_PANEL_HEIGHT = round(
    _CONTROLS_LAYOUT["panel_height"] * game_config.SCREEN_SCALE
)
_TITLE_Y = round(
    _CONTROLS_LAYOUT["title_y"] * game_config.SCREEN_SCALE
)
_PANEL_HEADER_Y = round(
    _CONTROLS_LAYOUT["panel_header_y"] * game_config.SCREEN_SCALE
)
_CONTROL_FIRST_ROW_Y = round(
    _CONTROLS_LAYOUT["first_row_y"] * game_config.SCREEN_SCALE
)
_CONTROL_ROW_SPACING = round(
    _CONTROLS_LAYOUT["row_spacing"] * game_config.SCREEN_SCALE
)
_CONTROL_TEXT_X_OFFSET = round(
    _CONTROLS_LAYOUT["text_x_offset"] * game_config.SCREEN_SCALE
)
_PLAYER_CONTROLS = (
    (
        "이동 D / A (방향에 따라 전진/후진)",
        "웅크리기 S   /   점프 W",
        "약공격 F   /   강공격 T",
        "가드 Q",
        "캐릭터별 스킬 1 / 2 / 3",
        "메트로폴리스 오브젝트 던지기 E",
    ),
    (
        "이동 K / ; (방향에 따라 전진/후진)",
        "웅크리기 L   /   점프 O",
        "약공격 J   /   강공격 Y",
        "가드 P",
        "캐릭터별 스킬 8 / 9 / 0",
        "메트로폴리스 오브젝트 던지기 I",
    ),
)


def init():
    global _control_image, _control_panel_image
    global _title_font, _panel_title_font, _control_font
    global _exit_button_image, _exit_button_font
    screen_path = game_config.RESOURCE_DIR / "screen"
    _control_image = load_image(str(screen_path / "main_select.png"))
    _control_panel_image = load_image(str(screen_path / "stage_select.png"))
    _title_font = menu_ui.load_ui_font(
        round(
            _CONTROLS_LAYOUT["title_font_size"]
            * game_config.SCREEN_SCALE
        )
    )
    _panel_title_font = menu_ui.load_ui_font(
        round(
            _CONTROLS_LAYOUT["panel_title_font_size"]
            * game_config.SCREEN_SCALE
        )
    )
    _control_font = menu_ui.load_ui_font(
        round(
            _CONTROLS_LAYOUT["text_font_size"]
            * game_config.SCREEN_SCALE
        )
    )
    _exit_button_image, _exit_button_font = menu_ui.load_exit_button_assets()


def finish():
    global _control_image, _control_panel_image
    global _title_font, _panel_title_font, _control_font
    global _exit_button_image, _exit_button_font
    _control_image = None
    _control_panel_image = None
    _title_font = None
    _panel_title_font = None
    _control_font = None
    _exit_button_image = None
    _exit_button_font = None


def handle_events():
    for event in get_events():
        if event.type == SDL_QUIT:
            return "quit"
        if menu_ui.exit_button_clicked(event):
            return "select"
    return None


def draw():
    if (
        _control_image is None
        or _control_panel_image is None
        or _title_font is None
        or _panel_title_font is None
        or _control_font is None
        or _exit_button_image is None
        or _exit_button_font is None
    ):
        raise RuntimeError("Control mode has not been initialized.")
    _control_image.draw(
        game_config.SCREEN_WIDTH // 2,
        game_config.SCREEN_HEIGHT // 2,
        game_config.SCREEN_WIDTH,
        game_config.SCREEN_HEIGHT,
    )
    _control_panel_image.draw(
        game_config.SCREEN_WIDTH // 2,
        game_config.SCREEN_HEIGHT // 2,
        _CONTROL_PANEL_WIDTH,
        _CONTROL_PANEL_HEIGHT,
    )
    _title_font.draw(
        game_config.SCREEN_WIDTH // 2
        - round(
            _CONTROLS_LAYOUT["title_x_offset"]
            * game_config.SCREEN_SCALE
        ),
        _TITLE_Y,
        "조작키 확인",
        (255, 255, 255),
    )
    for center_x, title, controls in zip(
        _CONTROL_COLUMN_CENTERS,
        ("1P 조작키", "2P 조작키"),
        _PLAYER_CONTROLS,
    ):
        _panel_title_font.draw(
            center_x
            - round(
                _CONTROLS_LAYOUT["panel_header_x_offset"]
                * game_config.SCREEN_SCALE
            ),
            _PANEL_HEADER_Y,
            title,
            (255, 255, 255),
        )
        text_x = center_x - _CONTROL_TEXT_X_OFFSET
        for index, control in enumerate(controls):
            _control_font.draw(
                text_x,
                _CONTROL_FIRST_ROW_Y - index * _CONTROL_ROW_SPACING,
                control,
                (255, 255, 255),
            )
    menu_ui.draw_exit_button(_exit_button_image, _exit_button_font)
