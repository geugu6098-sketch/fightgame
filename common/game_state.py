import game_config

from stage_data import DEFAULT_STAGE_ID


player1_character = None
player2_character = None
selected_stage_id = DEFAULT_STAGE_ID
screen_brightness = game_config.SCREEN_BRIGHTNESS_DEFAULT

PLAY_MODE_SOLO = "solo"
PLAY_MODE_VERSUS = "versus"
PLAY_MODE_PRACTICE = "practice"
play_mode = PLAY_MODE_VERSUS
