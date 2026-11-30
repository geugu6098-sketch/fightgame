import json
import math

from pico2d import SDL_SetTextureColorMod, draw_line, get_time, load_image

import game_config
from mode.train_stage.pixel_collision import load_frame_opaque_runs
from mode.train_stage.player_parts.constants import (
    _BATMAN_IDLE_FOOT_OFFSET_PIXELS,
    _JUMP_HEAD_CLEARANCE,
    _PLAYER_HEIGHT,
)


_FRAMES_PER_SECOND = 8
_JUMP_PREPARATION_FRAME_COUNT = 3
_JUMP_LANDING_FRAME_COUNT = 2
_JUMP_PREPARATION_DURATION = 0.2
_JUMP_ASCENT_DURATION = 0.1
_JUMP_HANG_DURATION = 0.4
_JUMP_DESCENT_DURATION = 0.35
_JUMP_TIME_EPSILON = 1e-9
_JUMP_AIR_DURATION = (
    _JUMP_ASCENT_DURATION
    + _JUMP_HANG_DURATION
    + _JUMP_DESCENT_DURATION
)
_JUMP_LANDING_HOLD_DURATION = 0.05
_JUMP_DURATION = (
    _JUMP_PREPARATION_DURATION
    + _JUMP_AIR_DURATION
    + _JUMP_LANDING_HOLD_DURATION
)
_JUMP_HEIGHT = _PLAYER_HEIGHT + _JUMP_HEAD_CLEARANCE
_IDLE_FOOT_OFFSET_PIXELS = 8
_LASER_BEAM_SOURCE_X = 90
_LASER_BEAM_SOURCE_Y = 14
_LASER_BEAM_SOURCE_WIDTH = 63
_LASER_BEAM_SOURCE_HEIGHT = 16
_LASER_PROJECTILE_FIRST_FRAME = 2
_BATMAN_HOOK_MUZZLE_SOURCE_X = 104
_BATMAN_HOOK_MUZZLE_SOURCE_Y = 38
_ANIMATION_ASSETS = {
    "idle",
    "walk",
    "jump",
    "sit",
    "guard",
    "attacked",
    "ko",
    "laser",
    "wind",
    "fly",
    "weak",
    "strong",
}
_ANIMATION_ACTIONS = {
    "idle": "idle",
    "forward": "walk",
    "backward": "walk",
    "jump": "jump",
    "crouch": "sit",
    "guard": "guard",
    "attacked": "attacked",
    "ko": "ko",
    "laser": "laser",
    "wind": "wind",
    "fly": "fly",
    "light_attack": "weak",
    "heavy_attack": "strong",
}
_BATMAN_ANIMATION_FILES = {
    "idle": "batman_idle.png",
    "walk": "batman_walk.png",
    "back": "batman_back.png",
    "jump": "batman_jump.png",
    "sit": "batman_sit.png",
    "guard": "batman_guard.png",
    "attacked": "batman_attacked.png",
    "ko": "batman_ko.png",
    "weak": "batman_weak.png",
    "strong": "batman_strong.png",
    "batring": "batman_batring.png",
    "hook": "batman_hook.png",
}
_BATMAN_ANIMATION_ACTIONS = {
    "idle": "idle",
    "forward": "walk",
    "backward": "back",
    "jump": "jump",
    "crouch": "sit",
    "guard": "guard",
    "attacked": "attacked",
    "ko": "ko",
    "light_attack": "weak",
    "heavy_attack": "strong",
    "batring": "batring",
    "hook": "hook",
    "batmobile": "idle",
}
_BATMAN_FRAME_COUNT = 9
_BATMOBILE_FRAME_COUNT = 9
_BATMAN_HURTBOX = {
    "x": 34,
    "y": 12,
    "width": 60,
    "height": 110,
}


class AnimationSet:
    def __init__(
        self,
        animations,
        animation_actions=None,
        idle_foot_offset_pixels=_IDLE_FOOT_OFFSET_PIXELS,
        auxiliary_images=None,
    ):
        self._animation_actions = (
            _ANIMATION_ACTIONS
            if animation_actions is None
            else animation_actions
        )
        self._animations = animations
        expected_assets = (
            _ANIMATION_ASSETS
            if animation_actions is None
            else set(self._animation_actions.values())
        )
        if set(animations) != expected_assets:
            raise RuntimeError(
                "Animation set does not match its available assets."
            )
        self._idle_foot_offset_pixels = idle_foot_offset_pixels
        self._auxiliary_images = auxiliary_images or {}

    @classmethod
    def load(cls, character_dir):
        metadata_path = character_dir / "superman_animations.json"
        with open(metadata_path, encoding="utf-8") as metadata_file:
            metadata = json.load(metadata_file)

        animation_specs = metadata["animations"]
        if set(animation_specs) != _ANIMATION_ASSETS:
            raise RuntimeError(
                "Superman animation metadata does not match the available "
                "assets."
            )

        animations = {}
        for name, spec in animation_specs.items():
            image = load_image(str(character_dir / spec["image"]))
            columns = spec["columns"]
            rows = spec["rows"]
            if (
                columns <= 0
                or rows <= 0
                or columns > image.w
                or rows > image.h
            ):
                raise RuntimeError(
                    "Superman animation metadata has invalid dimensions."
                )
            frame_count = spec.get("frame_count", columns * rows)
            if frame_count <= 0 or frame_count > columns * rows:
                raise RuntimeError(
                    "Superman animation metadata has an invalid frame count."
                )
            # Load hitboxes and hurtboxes
            hitboxes = spec.get("hitboxes", [])
            hurtboxes = spec.get("hurtboxes", [])
            # Organize by frame index for quick lookup
            hitboxes_by_frame = {}
            for hb in hitboxes:
                frame = hb["frame"]
                if frame not in hitboxes_by_frame:
                    hitboxes_by_frame[frame] = []
                hitboxes_by_frame[frame].append({
                    "x": hb["x"],
                    "y": hb["y"],
                    "width": hb["width"],
                    "height": hb["height"],
                })
            hurtboxes_by_frame = {}
            for hb in hurtboxes:
                frame = hb["frame"]
                if frame not in hurtboxes_by_frame:
                    hurtboxes_by_frame[frame] = []
                hurtboxes_by_frame[frame].append({
                    "x": hb["x"],
                    "y": hb["y"],
                    "width": hb["width"],
                    "height": hb["height"],
                })
            animations[name] = {
                "image": image,
                "columns": columns,
                "rows": rows,
                "frame_count": frame_count,
                "hitboxes_by_frame": hitboxes_by_frame,
                "hurtboxes_by_frame": hurtboxes_by_frame,
                "opaque_runs": load_frame_opaque_runs(
                    character_dir / spec["image"],
                    image.w,
                    image.h,
                    columns,
                    rows,
                    frame_count,
                ),
            }
        return cls(animations)

    @classmethod
    def load_batman(cls, character_dir):
        animations = {}
        hurtboxes_by_frame = {
            0: [_BATMAN_HURTBOX],
        }
        for name, image_name in _BATMAN_ANIMATION_FILES.items():
            image = load_image(str(character_dir / image_name))
            if image.w % _BATMAN_FRAME_COUNT or image.h <= 0:
                raise RuntimeError(
                    "Batman animation sprite sheet has invalid dimensions."
                )
            animations[name] = {
                "image": image,
                "columns": _BATMAN_FRAME_COUNT,
                "rows": 1,
                "frame_count": _BATMAN_FRAME_COUNT,
                "hitboxes_by_frame": {},
                "hurtboxes_by_frame": hurtboxes_by_frame,
                "opaque_runs": load_frame_opaque_runs(
                    character_dir / image_name,
                    image.w,
                    image.h,
                    _BATMAN_FRAME_COUNT,
                    1,
                    _BATMAN_FRAME_COUNT,
                ),
            }
        batmobile_image = load_image(
            str(character_dir / "batman_batmobile.png")
        )
        if batmobile_image.w % _BATMOBILE_FRAME_COUNT:
            raise RuntimeError(
                "Batman Batmobile sprite sheet has invalid dimensions."
            )
        return cls(
            animations,
            animation_actions=_BATMAN_ANIMATION_ACTIONS,
            idle_foot_offset_pixels=_BATMAN_IDLE_FOOT_OFFSET_PIXELS,
            auxiliary_images={"batmobile": batmobile_image},
        )

    def _animation(self, animation_name):
        return self._animations[self._animation_actions[animation_name]]

    def frame_count(self, animation_name):
        return self._animation(animation_name)["frame_count"]

    def animation_duration(self, animation_name):
        return self.frame_count(animation_name) / _FRAMES_PER_SECOND

    def has_animation(self, animation_name):
        return animation_name in self._animation_actions

    def frame_index(
        self,
        animation_name,
        started_at,
        current_time,
        hold_last_frame=False,
        reverse=False,
    ):
        frame_count = self.frame_count(animation_name)
        frame = int(max(0.0, current_time - started_at) * _FRAMES_PER_SECOND)
        if hold_last_frame:
            frame = min(frame, frame_count - 1)
        else:
            frame %= frame_count
        if reverse:
            frame_count -= 1
            return frame_count - frame
        return frame

    def get_hitboxes(self, animation_name, frame_index):
        """Get hitboxes for a specific animation frame."""
        animation = self._animation(animation_name)
        hitboxes_by_frame = animation.get("hitboxes_by_frame", {})
        return hitboxes_by_frame.get(frame_index, [])

    def get_hurtboxes(self, animation_name, frame_index):
        """Get hurtboxes for a specific animation frame."""
        animation = self._animation(animation_name)
        hurtboxes_by_frame = animation.get("hurtboxes_by_frame", {})
        return hurtboxes_by_frame.get(frame_index, hurtboxes_by_frame.get(0, []))

    def get_opaque_runs(self, animation_name, frame_index):
        animation = self._animation(animation_name)
        return animation["opaque_runs"][frame_index]

    def jump_duration(self):
        return _JUMP_DURATION

    def is_jump_active(self, started_at, current_time):
        return (
            started_at is not None
            and 0 <= current_time - started_at < self.jump_duration()
        )

    def jump_frame_index(self, started_at, current_time):
        if started_at is None:
            return 0
        frame_count = self.frame_count("jump")
        elapsed = max(0.0, current_time - started_at)
        landing_frame_index = max(
            0,
            frame_count - _JUMP_LANDING_FRAME_COUNT,
        )
        if elapsed >= _JUMP_PREPARATION_DURATION + _JUMP_AIR_DURATION:
            return frame_count - 1
        if elapsed < _JUMP_PREPARATION_DURATION:
            return min(
                _JUMP_PREPARATION_FRAME_COUNT - 1,
                int(
                    elapsed
                    * _JUMP_PREPARATION_FRAME_COUNT
                    / _JUMP_PREPARATION_DURATION
                ),
            )

        air_elapsed = elapsed - _JUMP_PREPARATION_DURATION
        ascent_frame_index = min(
            _JUMP_PREPARATION_FRAME_COUNT,
            landing_frame_index,
        )
        if air_elapsed + _JUMP_TIME_EPSILON < _JUMP_ASCENT_DURATION:
            return ascent_frame_index
        if air_elapsed + _JUMP_TIME_EPSILON < (
            _JUMP_ASCENT_DURATION + _JUMP_HANG_DURATION
        ):
            flight_frame_start = ascent_frame_index + 1
            flight_frame_count = max(
                1,
                landing_frame_index - flight_frame_start,
            )
            progress = (
                air_elapsed - _JUMP_ASCENT_DURATION
            ) / _JUMP_HANG_DURATION
            return flight_frame_start + min(
                flight_frame_count - 1,
                int(progress * flight_frame_count),
            )
        return landing_frame_index

    def jump_offset(self, started_at, current_time, jump_height=_JUMP_HEIGHT):
        if started_at is None or not self.is_jump_active(
            started_at,
            current_time,
        ):
            return 0.0
        elapsed = max(0.0, current_time - started_at)
        if elapsed < _JUMP_PREPARATION_DURATION:
            return 0.0
        air_elapsed = elapsed - _JUMP_PREPARATION_DURATION
        if air_elapsed >= _JUMP_AIR_DURATION:
            return 0.0
        flight_duration = _JUMP_HANG_DURATION
        if air_elapsed < _JUMP_ASCENT_DURATION:
            progress = air_elapsed / _JUMP_ASCENT_DURATION
        elif air_elapsed < _JUMP_ASCENT_DURATION + flight_duration:
            return jump_height
        else:
            progress = 1 - (
                air_elapsed
                - _JUMP_ASCENT_DURATION
                - flight_duration
            ) / _JUMP_DESCENT_DURATION
        progress = max(0.0, min(progress, 1.0))
        eased_progress = progress * progress * (3 - 2 * progress)
        return jump_height * eased_progress

    def grounded_center_y(self, ground_y, draw_height):
        cell_height = (
            self._animations["idle"]["image"].h
            // self._animations["idle"]["rows"]
        )
        foot_offset = (
            self._idle_foot_offset_pixels * draw_height / cell_height
        )
        return ground_y + draw_height / 2 - foot_offset

    def draw(
        self,
        animation_name,
        center_x,
        center_y,
        draw_height,
        flip_horizontal=False,
        frame_index=None,
        color_mod=(255, 255, 255),
    ):
        animation = self._animation(animation_name)
        if frame_index is None:
            frame_index = (
                int(get_time() * _FRAMES_PER_SECOND)
                % animation["frame_count"]
            )
        columns = animation["columns"]
        rows = animation["rows"]
        row = frame_index // columns
        column = frame_index % columns
        image = animation["image"]
        frame_left = column * image.w // columns
        frame_right = (column + 1) * image.w // columns
        frame_top = row * image.h // rows
        frame_bottom = (row + 1) * image.h // rows
        cell_width = frame_right - frame_left
        cell_height = frame_bottom - frame_top
        source_bottom = image.h - frame_bottom
        draw_width = cell_width * draw_height // cell_height
        try:
            if color_mod != (255, 255, 255):
                SDL_SetTextureColorMod(image.texture, *color_mod)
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
        finally:
            if color_mod != (255, 255, 255):
                SDL_SetTextureColorMod(image.texture, 255, 255, 255)

    def draw_batmobile(
        self,
        frame_index,
        center_x,
        center_y,
        draw_width,
        draw_height,
        flip_horizontal=False,
    ):
        image = self._auxiliary_images["batmobile"]
        cell_width = image.w // _BATMOBILE_FRAME_COUNT
        cell_height = image.h
        frame_left = frame_index % _BATMOBILE_FRAME_COUNT * cell_width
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

    def hook_muzzle_offset(self, draw_height, direction):
        scale = draw_height / self.animation_cell_height("hook")
        center = self.animation_cell_height("hook") / 2
        return (
            (_BATMAN_HOOK_MUZZLE_SOURCE_X - center) * scale * direction,
            (center - _BATMAN_HOOK_MUZZLE_SOURCE_Y) * scale,
        )

    def animation_cell_height(self, animation_name):
        animation = self._animation(animation_name)
        return animation["image"].h // animation["rows"]

    def laser_projectile_size(self, draw_height):
        scale = draw_height / self.animation_cell_height("laser")
        return (
            _LASER_BEAM_SOURCE_WIDTH * scale,
            _LASER_BEAM_SOURCE_HEIGHT * scale,
        )

    def laser_projectile_offsets(self, draw_height):
        animation = self._animation("laser")
        image = animation["image"]
        cell_width = image.w // animation["columns"]
        cell_height = image.h // animation["rows"]
        scale = draw_height / cell_height
        return (
            (_LASER_BEAM_SOURCE_X - cell_width / 2) * scale,
            (
                cell_height / 2
                - _LASER_BEAM_SOURCE_Y
                - _LASER_BEAM_SOURCE_HEIGHT / 2
            )
            * scale,
        )

    def laser_projectile_frame_index(self, elapsed):
        last_frame = self.frame_count("laser") - 1
        return min(
            last_frame,
            _LASER_PROJECTILE_FIRST_FRAME
            + int(max(0.0, elapsed) * _FRAMES_PER_SECOND),
        )

    def draw_laser_projectile(
        self,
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
        source_left = frame_left + _LASER_BEAM_SOURCE_X
        source_bottom = (
            image.h
            - frame_top
            - _LASER_BEAM_SOURCE_Y
            - _LASER_BEAM_SOURCE_HEIGHT
        )
        _, beam_height = self.laser_projectile_size(draw_height)
        draw_width = round(beam_width)
        if flip_horizontal:
            image.clip_composite_draw(
                source_left,
                source_bottom,
                _LASER_BEAM_SOURCE_WIDTH,
                _LASER_BEAM_SOURCE_HEIGHT,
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
                _LASER_BEAM_SOURCE_WIDTH,
                _LASER_BEAM_SOURCE_HEIGHT,
                center_x,
                center_y,
                round(draw_width),
                round(beam_height),
            )
