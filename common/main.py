import pico2d.pico2d as pico2d_core
from pico2d import (
    SDL_BLENDMODE_BLEND,
    SDL_BLENDMODE_NONE,
    SDL_SetRenderDrawBlendMode,
    close_canvas,
    draw_rectangle,
    open_canvas,
    update_canvas,
)

import game_config
import game_state
from mode import (
    character_select_mode,
    control_mode,
    game_mode,
    opening_mode,
    option_mode,
    select_mode,
    stage_select_mode,
    train_stage_mode,
)


_next_modes = {
    "select": select_mode,
    "game": game_mode,
    "options": option_mode,
    "character_select": character_select_mode,
    "controls": control_mode,
    "stage_select": stage_select_mode,
    "train_stage": train_stage_mode,
}


def _draw_screen_brightness_overlay():
    brightness = game_state.screen_brightness
    default_brightness = game_config.SCREEN_BRIGHTNESS_DEFAULT
    if brightness == default_brightness:
        return

    if brightness < default_brightness:
        alpha = round(
            (default_brightness - brightness) * 255
        )
        color = (0, 0, 0)
    else:
        alpha = round(
            (brightness - default_brightness)
            / (
                game_config.SCREEN_BRIGHTNESS_MAX
                - default_brightness
            )
            * 128
        )
        color = (255, 255, 255)

    renderer = pico2d_core.renderer
    if renderer is None:
        raise RuntimeError("The canvas renderer has not been initialized.")
    if (
        SDL_SetRenderDrawBlendMode(renderer, SDL_BLENDMODE_BLEND)
        != 0
    ):
        raise RuntimeError("Could not enable brightness overlay blending.")
    try:
        draw_rectangle(
            0,
            0,
            game_config.SCREEN_WIDTH - 1,
            game_config.SCREEN_HEIGHT - 1,
            color[0],
            color[1],
            color[2],
            alpha,
            filled=True,
        )
    finally:
        if (
            SDL_SetRenderDrawBlendMode(renderer, SDL_BLENDMODE_NONE)
            != 0
        ):
            raise RuntimeError("Could not restore renderer blending.")


def main():
    open_canvas(game_config.SCREEN_WIDTH, game_config.SCREEN_HEIGHT)
    current_mode = opening_mode
    try:
        current_mode.init()
        while True:
            transition = current_mode.handle_events()
            if transition == "quit":
                break
            if transition in _next_modes:
                current_mode.finish()
                current_mode = _next_modes[transition]
                current_mode.init()
            current_mode.draw()
            _draw_screen_brightness_overlay()
            update_canvas()
    finally:
        current_mode.finish()
        close_canvas()


if __name__ == "__main__":
    main()