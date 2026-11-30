import json

from pico2d import SDL_SetTextureColorMod, get_time, load_image

from mode.train_stage.characters.batman import (
    ANIMATION_ACTIONS as _BATMAN_ANIMATION_ACTIONS,
    ANIMATION_FILES as _BATMAN_ANIMATION_FILES,
    BATMOBILE_FRAME_COUNT as _BATMOBILE_FRAME_COUNT,
    FRAME_COUNT as _BATMAN_FRAME_COUNT,
    HIT_REACTION_START_FRAME as _BATMAN_HIT_REACTION_START_FRAME,
    HURTBOX as _BATMAN_HURTBOX,
)
from mode.train_stage.characters.superman import (
    ANIMATION_ACTIONS as _ANIMATION_ACTIONS,
    ANIMATION_ASSETS as _ANIMATION_ASSETS,
    HIT_REACTION_START_FRAME as _HIT_REACTION_START_FRAME,
)
from mode.train_stage.effects import (
    AnimationEffectsMixin,
    FRAMES_PER_SECOND as _FRAMES_PER_SECOND,
    load_status_effect_images,
)
from mode.train_stage.pixel_collision import load_frame_opaque_runs
from mode.train_stage.player_parts.constants import (
    _BATMAN_IDLE_FOOT_OFFSET_PIXELS,
    _JUMP_HEAD_CLEARANCE,
    _PLAYER_HEIGHT,
)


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


class AnimationSet(AnimationEffectsMixin):
    def __init__(
        self,
        animations,
        animation_actions=None,
        idle_foot_offset_pixels=_IDLE_FOOT_OFFSET_PIXELS,
        auxiliary_images=None,
        hit_reaction_start_frame=0,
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
        attacked_frame_count = animations[
            self._animation_actions["attacked"]
        ]["frame_count"]
        if not 0 <= hit_reaction_start_frame < attacked_frame_count:
            raise RuntimeError(
                "Hit reaction start frame is outside the animation."
            )
        self._idle_foot_offset_pixels = idle_foot_offset_pixels
        self._auxiliary_images = auxiliary_images or {}
        self._hit_reaction_start_frame = hit_reaction_start_frame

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
        auxiliary_images = {
            "status_effect_{}".format(status): image
            for status, image in load_status_effect_images().items()
        }
        return cls(
            animations,
            auxiliary_images=auxiliary_images,
            hit_reaction_start_frame=_HIT_REACTION_START_FRAME,
        )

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
        auxiliary_images = {
            "status_effect_{}".format(status): image
            for status, image in load_status_effect_images().items()
        }
        auxiliary_images["batmobile"] = batmobile_image
        return cls(
            animations,
            animation_actions=_BATMAN_ANIMATION_ACTIONS,
            idle_foot_offset_pixels=_BATMAN_IDLE_FOOT_OFFSET_PIXELS,
            auxiliary_images=auxiliary_images,
            hit_reaction_start_frame=_BATMAN_HIT_REACTION_START_FRAME,
        )

    def _animation(self, animation_name):
        return self._animations[self._animation_actions[animation_name]]

    def frame_count(self, animation_name):
        return self._animation(animation_name)["frame_count"]

    def animation_duration(self, animation_name):
        return self.frame_count(animation_name) / _FRAMES_PER_SECOND

    def hit_reaction_frame_index(self, started_at, current_time):
        elapsed_frames = int(
            max(0.0, current_time - started_at) * _FRAMES_PER_SECOND
        )
        return min(
            self._hit_reaction_start_frame + elapsed_frames,
            self.frame_count("attacked") - 1,
        )

    def hit_reaction_duration(self):
        return (
            self.frame_count("attacked") - self._hit_reaction_start_frame
        ) / _FRAMES_PER_SECOND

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
