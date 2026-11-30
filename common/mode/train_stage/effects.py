import math
from typing import Any, Protocol

from pico2d import draw_line, load_image

import game_config
from mode.train_stage.characters.batman import (
    BATMOBILE_FRAME_COUNT,
    HOOK_MUZZLE_SOURCE_X,
    HOOK_MUZZLE_SOURCE_Y,
)
from mode.train_stage.characters.superman import (
    LASER_BEAM_SOURCE_HEIGHT,
    LASER_BEAM_SOURCE_WIDTH,
    LASER_BEAM_SOURCE_X,
    LASER_BEAM_SOURCE_Y,
    LASER_PROJECTILE_FIRST_FRAME,
)


FRAMES_PER_SECOND = 8
_STATUS_EFFECT_COLUMNS = 4
_STATUS_EFFECT_ROWS = 2
STATUS_EFFECT_FRAME_COUNT = (
    _STATUS_EFFECT_COLUMNS * _STATUS_EFFECT_ROWS
)
_STATUS_EFFECT_IMAGE_FILES = {
    "burn": "fire.png",
    "freeze": "ice.png",
    "shock": "electricity.png",
    "poison": "poison.png",
    "bleed": "blood.png",
}
_status_effect_images = None


def load_status_effect_images():
    global _status_effect_images
    if _status_effect_images is None:
        effect_directory = game_config.RESOURCE_DIR / "effect"
        loaded_images = {}
        for status, filename in _STATUS_EFFECT_IMAGE_FILES.items():
            image = load_image(str(effect_directory / filename))
            if (
                image.w % _STATUS_EFFECT_COLUMNS != 0
                or image.h % _STATUS_EFFECT_ROWS != 0
            ):
                raise RuntimeError(
                    "Status effect sprite sheet has invalid dimensions: "
                    "{}".format(filename)
                )
            loaded_images[status] = image
        _status_effect_images = loaded_images
    return dict(_status_effect_images)


class _AnimationSetProtocol(Protocol):
    _auxiliary_images: dict[str, Any]

    def _animation(self, animation_name: str) -> dict[str, Any]:
        ...

    def frame_count(self, animation_name: str) -> int:
        ...

    def animation_cell_height(self, animation_name: str) -> int:
        ...

    def laser_projectile_size(self, draw_height: float) -> tuple[float, float]:
        ...


class AnimationEffectsMixin:
    def draw_status_effect(
        self: _AnimationSetProtocol,
        status,
        frame_index,
        center_x,
        center_y,
        draw_size,
    ):
        image = self._auxiliary_images["status_effect_{}".format(status)]
        cell_width = image.w // _STATUS_EFFECT_COLUMNS
        cell_height = image.h // _STATUS_EFFECT_ROWS
        frame_index %= STATUS_EFFECT_FRAME_COUNT
        column = frame_index % _STATUS_EFFECT_COLUMNS
        row = frame_index // _STATUS_EFFECT_COLUMNS
        image.clip_draw(
            column * cell_width,
            image.h - (row + 1) * cell_height,
            cell_width,
            cell_height,
            center_x,
            center_y,
            draw_size,
            draw_size,
        )

    def draw_batmobile(
        self: _AnimationSetProtocol,
        frame_index,
        center_x,
        center_y,
        draw_width,
        draw_height,
        flip_horizontal=False,
    ):
        image = self._auxiliary_images["batmobile"]
        cell_width = image.w // BATMOBILE_FRAME_COUNT
        cell_height = image.h
        frame_left = frame_index % BATMOBILE_FRAME_COUNT * cell_width
        source_bottom = image.h - cell_height
        if flip_horizontal:
            image.clip_composite_draw(
                frame_left,
                source_bottom,
                cell_width,
                cell_height,
                0,
                "h",
                center_x,
                center_y,
                draw_width,
                draw_height,
            )
        else:
            image.clip_draw(
                frame_left,
                source_bottom,
                cell_width,
                cell_height,
                center_x,
                center_y,
                draw_width,
                draw_height,
            )

    def draw_batring_projectile(
        self,
        center_x,
        center_y,
        elapsed,
        trail_start_x=None,
        zoom=1.0,
    ):
        scale = game_config.SCREEN_SCALE * zoom
        half_width = 32 * scale
        half_height = 20 * scale
        rotation = elapsed * 18
        cosine = math.cos(rotation)
        sine = math.sin(rotation)
        shape = (
            (-1.0, 0.0),
            (-0.55, 0.12),
            (-0.36, 0.55),
            (-0.08, 0.2),
            (0.0, 0.38),
            (0.08, 0.2),
            (0.36, 0.55),
            (0.55, 0.12),
            (1.0, 0.0),
            (0.55, -0.12),
            (0.36, -0.55),
            (0.08, -0.2),
            (0.0, -0.38),
            (-0.08, -0.2),
            (-0.36, -0.55),
            (-0.55, -0.12),
        )
        points = []
        for x, y in shape:
            x *= half_width
            y *= half_height
            points.append((
                center_x + x * cosine - y * sine,
                center_y + x * sine + y * cosine,
            ))
        if trail_start_x is not None:
            for offset in (-2, -1, 0, 1, 2):
                trail_color = (
                    (255, 255, 255)
                    if offset == 0
                    else (170, 182, 198)
                )
                draw_line(
                    trail_start_x,
                    center_y + offset * scale,
                    center_x,
                    center_y + offset * scale,
                    *trail_color,
                )
        min_y = math.ceil(min(point[1] for point in points))
        max_y = math.floor(max(point[1] for point in points))
        for scan_y in range(min_y, max_y + 1):
            intersections = []
            for index, (x1, y1) in enumerate(points):
                x2, y2 = points[(index + 1) % len(points)]
                if (y1 <= scan_y < y2) or (y2 <= scan_y < y1):
                    intersections.append(
                        x1 + (scan_y - y1) * (x2 - x1) / (y2 - y1)
                    )
            intersections.sort()
            for index in range(0, len(intersections) - 1, 2):
                draw_line(
                    intersections[index],
                    scan_y,
                    intersections[index + 1],
                    scan_y,
                    8,
                    10,
                    14,
                )
        for index, start in enumerate(points):
            end = points[(index + 1) % len(points)]
            draw_line(
                start[0],
                start[1],
                end[0],
                end[1],
                8,
                10,
                14,
            )
            draw_line(
                start[0],
                start[1] + 1,
                end[0],
                end[1] + 1,
                235,
                240,
                248,
            )
        draw_line(
            center_x - 4 * game_config.SCREEN_SCALE,
            center_y,
            center_x + 4 * game_config.SCREEN_SCALE,
            center_y,
            255,
            220,
            230,
        )

    def draw_hook_projectile(
        self,
        origin_x,
        origin_y,
        tip_x,
        direction,
        scale,
    ):
        cable_colors = ((18, 27, 40), (54, 70, 88), (92, 108, 124))
        for offset, color in zip((-1, 0, 1), cable_colors):
            cable_y = origin_y + offset * scale
            draw_line(
                origin_x,
                cable_y,
                tip_x,
                cable_y,
                *color,
            )

        hook_points = (
            (tip_x - direction * 5 * scale, origin_y + scale),
            (tip_x + direction * 2 * scale, origin_y + scale),
            (tip_x + direction * 5 * scale, origin_y - 2 * scale),
            (tip_x + direction * 5 * scale, origin_y - 7 * scale),
            (tip_x + direction * 2 * scale, origin_y - 10 * scale),
            (tip_x - direction * 2 * scale, origin_y - 9 * scale),
            (tip_x - direction * 4 * scale, origin_y - 6 * scale),
        )
        for start, end in zip(hook_points, hook_points[1:]):
            draw_line(
                start[0],
                start[1],
                end[0],
                end[1],
                18,
                27,
                40,
            )
        for start, end in zip(hook_points[1:5], hook_points[2:6]):
            draw_line(
                start[0],
                start[1] + scale,
                end[0],
                end[1] + scale,
                104,
                121,
                138,
            )

    def hook_muzzle_offset(
        self: _AnimationSetProtocol,
        draw_height,
        direction,
    ):
        scale = draw_height / self.animation_cell_height("hook")
        center = self.animation_cell_height("hook") / 2
        return (
            (HOOK_MUZZLE_SOURCE_X - center) * scale * direction,
            (center - HOOK_MUZZLE_SOURCE_Y) * scale,
        )

    def animation_cell_height(
        self: _AnimationSetProtocol,
        animation_name,
    ):
        animation = self._animation(animation_name)
        return animation["image"].h // animation["rows"]

    def laser_projectile_size(
        self: _AnimationSetProtocol,
        draw_height,
    ):
        scale = draw_height / self.animation_cell_height("laser")
        return (
            LASER_BEAM_SOURCE_WIDTH * scale,
            LASER_BEAM_SOURCE_HEIGHT * scale,
        )

    def laser_projectile_offsets(
        self: _AnimationSetProtocol,
        draw_height,
    ):
        animation = self._animation("laser")
        image = animation["image"]
        cell_width = image.w // animation["columns"]
        cell_height = image.h // animation["rows"]
        scale = draw_height / cell_height
        return (
            (LASER_BEAM_SOURCE_X - cell_width / 2) * scale,
            (
                cell_height / 2
                - LASER_BEAM_SOURCE_Y
                - LASER_BEAM_SOURCE_HEIGHT / 2
            )
            * scale,
        )

    def laser_projectile_frame_index(
        self: _AnimationSetProtocol,
        elapsed,
    ):
        last_frame = self.frame_count("laser") - 1
        return min(
            last_frame,
            LASER_PROJECTILE_FIRST_FRAME
            + int(max(0.0, elapsed) * FRAMES_PER_SECOND),
        )

    def draw_laser_projectile(
        self: _AnimationSetProtocol,
        frame_index,
        center_x,
        center_y,
        draw_height,
        beam_width,
        flip_horizontal=False,
    ):
        animation = self._animation("laser")
        image = animation["image"]
        columns = animation["columns"]
        rows = animation["rows"]
        row = frame_index // columns
        column = frame_index % columns
        frame_left = column * image.w // columns
        frame_top = row * image.h // rows
        source_left = frame_left + LASER_BEAM_SOURCE_X
        source_bottom = (
            image.h
            - frame_top
            - LASER_BEAM_SOURCE_Y
            - LASER_BEAM_SOURCE_HEIGHT
        )
        _, beam_height = self.laser_projectile_size(draw_height)
        draw_width = round(beam_width)
        if flip_horizontal:
            image.clip_composite_draw(
                source_left,
                source_bottom,
                LASER_BEAM_SOURCE_WIDTH,
                LASER_BEAM_SOURCE_HEIGHT,
                0,
                "h",
                center_x,
                center_y,
                round(draw_width),
                round(beam_height),
            )
        else:
            image.clip_draw(
                source_left,
                source_bottom,
                LASER_BEAM_SOURCE_WIDTH,
                LASER_BEAM_SOURCE_HEIGHT,
                center_x,
                center_y,
                round(draw_width),
                round(beam_height),
            )
