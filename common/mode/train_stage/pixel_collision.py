import ctypes

from pico2d import (
    IMG_Load,
    SDL_ConvertSurfaceFormat,
    SDL_FreeSurface,
    SDL_LockSurface,
    SDL_PIXELFORMAT_RGBA32,
    SDL_UnlockSurface,
)


def load_frame_opaque_runs(
    image_path,
    image_width,
    image_height,
    columns,
    rows,
    frame_count,
):
    source_surface = IMG_Load(str(image_path).encode("utf-8"))
    if not source_surface:
        raise RuntimeError(
            "Unable to load sprite pixels for collision: {}".format(
                image_path
            )
        )
    try:
        rgba_surface = SDL_ConvertSurfaceFormat(
            source_surface,
            SDL_PIXELFORMAT_RGBA32,
            0,
        )
    finally:
        SDL_FreeSurface(source_surface)
    if not rgba_surface:
        raise RuntimeError(
            "Unable to convert sprite pixels for collision: {}".format(
                image_path
            )
        )

    try:
        surface = rgba_surface.contents
        if (surface.w, surface.h) != (image_width, image_height):
            raise RuntimeError(
                "Sprite dimensions changed while loading collision pixels: "
                "{}".format(image_path)
            )
        if SDL_LockSurface(rgba_surface) != 0:
            raise RuntimeError(
                "Unable to lock sprite pixels for collision: {}".format(
                    image_path
                )
            )
        try:
            pixels = ctypes.string_at(
                surface.pixels,
                surface.pitch * surface.h,
            )
        finally:
            SDL_UnlockSurface(rgba_surface)

        frame_runs = []
        for frame_index in range(frame_count):
            frame_row = frame_index // columns
            frame_column = frame_index % columns
            frame_left = frame_column * image_width // columns
            frame_right = (frame_column + 1) * image_width // columns
            frame_top = frame_row * image_height // rows
            frame_bottom = (frame_row + 1) * image_height // rows
            frame_width = frame_right - frame_left
            frame_rows = []
            for source_y in range(frame_top, frame_bottom):
                row_runs = []
                run_start = None
                row_offset = source_y * surface.pitch
                for x in range(frame_width):
                    alpha_offset = (
                        row_offset + (frame_left + x) * 4 + 3
                    )
                    if pixels[alpha_offset] > 0:
                        if run_start is None:
                            run_start = x
                    elif run_start is not None:
                        row_runs.append((run_start, x))
                        run_start = None
                if run_start is not None:
                    row_runs.append((run_start, frame_width))
                frame_rows.append(tuple(row_runs))
            frame_runs.append(tuple(frame_rows))
        return tuple(frame_runs)
    finally:
        SDL_FreeSurface(rgba_surface)


def pixel_collision_penetration(player1, player2, current_time):
    contact_distance = pixel_collision_contact_distance(
        player1,
        player2,
        current_time,
    )
    center_distance = abs(player2.x - player1.x)
    return max(0.0, contact_distance - center_distance)


def pixel_collision_contact_distance(player1, player2, current_time):
    left_player, right_player = sorted(
        (player1, player2),
        key=lambda player: player.x,
    )
    rows1 = _player_world_opaque_rows(left_player, current_time)
    rows2 = _player_world_opaque_rows(right_player, current_time)
    row1_index = 0
    row2_index = 0
    center_distance = right_player.x - left_player.x
    contact_distance = 0.0
    while row1_index < len(rows1) and row2_index < len(rows2):
        bottom1, top1, runs1 = rows1[row1_index]
        bottom2, top2, runs2 = rows2[row2_index]
        if top1 <= bottom2:
            row1_index += 1
            continue
        if top2 <= bottom1:
            row2_index += 1
            continue

        rightmost1 = max(right for _, right in runs1)
        leftmost2 = min(left for left, _ in runs2)
        contact_distance = max(
            contact_distance,
            center_distance + rightmost1 - leftmost2,
        )

        if top1 <= top2:
            row1_index += 1
        else:
            row2_index += 1
    return max(0.0, contact_distance)


def _player_world_opaque_rows(player, current_time):
    animation_name, frame_index = player.get_current_animation_and_frame(
        current_time
    )
    if animation_name is None:
        return []
    if frame_index is None:
        frame_index = player.animations.frame_index(
            animation_name,
            0.0,
            current_time,
        )
    animation = player.animations._animation(animation_name)
    image = animation["image"]
    cell_width = image.w // animation["columns"]
    cell_height = image.h // animation["rows"]
    draw_height = player._draw_height()
    draw_width = cell_width * draw_height // cell_height
    scale_x = draw_width / cell_width
    scale_y = draw_height / cell_height
    center_y = (
        player.animations.grounded_center_y(
            player.ground_y,
            draw_height,
        )
        + player.jump_offset(current_time)
    )
    opaque_rows = player.animations.get_opaque_runs(
        animation_name,
        frame_index,
    )
    world_rows = []
    for row_index, runs in enumerate(opaque_rows):
        if not runs:
            continue
        row_top = center_y + draw_height / 2 - row_index * scale_y
        row_bottom = row_top - scale_y
        world_runs = []
        for run_start, run_end in runs:
            if player.flip_horizontal:
                run_left = player.x + draw_width / 2 - run_end * scale_x
                run_right = player.x + draw_width / 2 - run_start * scale_x
            else:
                run_left = player.x - draw_width / 2 + run_start * scale_x
                run_right = player.x - draw_width / 2 + run_end * scale_x
            world_runs.append((run_left, run_right))
        world_runs.sort()
        world_rows.append((row_bottom, row_top, tuple(world_runs)))
    world_rows.reverse()
    return world_rows
