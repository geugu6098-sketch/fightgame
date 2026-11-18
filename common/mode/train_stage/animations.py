import json

from pico2d import get_time, load_image


_FRAMES_PER_SECOND = 8
_JUMP_TAKEOFF_FRAME_COUNT = 2
_JUMP_LANDING_FRAME_COUNT = 1
_JUMP_HEIGHT = 180
_IDLE_FOOT_OFFSET = 15
_CROUCH_BASELINE_OFFSETS = (0, -2, -3, -9, -37)
_JUMP_GROUNDING_OFFSETS = (0, 1, 2, 0, 0, 0, 0)


class AnimationSet:
    def __init__(self, image, spritesheet):
        self._image = image
        self._cell_width = spritesheet["cell_size"]["width"]
        self._cell_height = spritesheet["cell_size"]["height"]
        columns = spritesheet["columns"]
        sheet_size = spritesheet["sheet_size"]
        if image.w != sheet_size["width"] or image.h != sheet_size["height"]:
            raise RuntimeError(
                "Superman animation sheet does not match its metadata."
            )
        if self._cell_width <= 0 or self._cell_height <= 0 or columns <= 0:
            raise RuntimeError("Superman animation metadata has invalid dimensions.")

        east_rows = {
            row["animation"]: row
            for row in spritesheet["rows"]
            if row["type"] == "animation" and row["direction"] == "east"
        }
        idle_names = [
            name for name in east_rows if name.startswith("Breathing Idle")
        ]
        backward_names = [
            name for name in east_rows if "backwards" in name.lower()
        ]
        if len(idle_names) != 1 or len(backward_names) != 1:
            raise RuntimeError(
                "Superman animation metadata is missing unique East animations."
            )

        animation_names = {
            "idle": idle_names[0],
            "forward": "Walking",
            "backward": backward_names[0],
            "jump": "Two-Footed Jump",
            "crouch": "Crouching",
        }
        missing_animations = [
            name for name in animation_names.values() if name not in east_rows
        ]
        if missing_animations:
            raise RuntimeError(
                "Superman animation metadata is missing: "
                + ", ".join(missing_animations)
            )
        if (
            east_rows[animation_names["crouch"]]["frame_count"]
            < len(_CROUCH_BASELINE_OFFSETS)
        ):
            raise RuntimeError(
                "Superman crouch animation has too few grounded frames."
            )

        self._animations = {
            action: {
                "row": east_rows[name]["row"],
                "frame_count": (
                    len(_CROUCH_BASELINE_OFFSETS)
                    if action == "crouch"
                    else east_rows[name]["frame_count"]
                ),
            }
            for action, name in animation_names.items()
        }
        if any(
            animation["frame_count"] < 1
            or animation["frame_count"] > columns
            for animation in self._animations.values()
        ):
            raise RuntimeError("Superman animation has an invalid frame count.")
        if self.frame_count("jump") != len(_JUMP_GROUNDING_OFFSETS):
            raise RuntimeError(
                "Superman jump animation does not match its grounding offsets."
            )
        if self.frame_count("jump") <= (
            _JUMP_TAKEOFF_FRAME_COUNT + _JUMP_LANDING_FRAME_COUNT
        ):
            raise RuntimeError("Superman jump animation has no flight frames.")
        if self.frame_count("crouch") != len(_CROUCH_BASELINE_OFFSETS):
            raise RuntimeError(
                "Superman crouch animation does not match its baseline offsets."
            )

    @classmethod
    def load(cls, character_dir):
        image = load_image(str(character_dir / "superman_animations.png"))
        metadata_path = character_dir / "superman_animations.json"
        with open(metadata_path, encoding="utf-8") as metadata_file:
            metadata = json.load(metadata_file)
        return cls(image, metadata["spritesheet"])

    def frame_count(self, animation_name):
        return self._animations[animation_name]["frame_count"]

    def frame_index(
        self,
        animation_name,
        started_at,
        current_time,
        hold_last_frame=False,
    ):
        frame_count = self.frame_count(animation_name)
        frame = int(max(0.0, current_time - started_at) * _FRAMES_PER_SECOND)
        if hold_last_frame:
            return min(frame, frame_count - 1)
        return frame % frame_count

    def crouch_frame_index(self, started_at, current_time):
        frame = int(
            max(0.0, current_time - started_at) * _FRAMES_PER_SECOND
        )
        return min(frame, len(_CROUCH_BASELINE_OFFSETS) - 1)

    def jump_duration(self):
        return self.frame_count("jump") / _FRAMES_PER_SECOND

    def is_jump_active(self, started_at, current_time):
        return (
            started_at is not None
            and 0 <= current_time - started_at < self.jump_duration()
        )

    def jump_frame_index(self, started_at, current_time):
        return self.frame_index(
            "jump",
            started_at,
            current_time,
            hold_last_frame=True,
        )

    def jump_offset(self, started_at, current_time, draw_height):
        if started_at is None or not self.is_jump_active(
            started_at,
            current_time,
        ):
            return 0.0
        frame_index = self.jump_frame_index(started_at, current_time)
        grounding_offset = (
            _JUMP_GROUNDING_OFFSETS[frame_index]
            * draw_height
            / self._cell_height
        )
        elapsed = max(0.0, current_time - started_at)
        flight_start = _JUMP_TAKEOFF_FRAME_COUNT / _FRAMES_PER_SECOND
        flight_duration = (
            self.frame_count("jump")
            - _JUMP_TAKEOFF_FRAME_COUNT
            - _JUMP_LANDING_FRAME_COUNT
        ) / _FRAMES_PER_SECOND
        flight_elapsed = min(
            flight_duration,
            max(0.0, elapsed - flight_start),
        )
        initial_velocity = 4 * _JUMP_HEIGHT / flight_duration
        gravity = 8 * _JUMP_HEIGHT / flight_duration ** 2
        jump_height = max(
            0.0,
            initial_velocity * flight_elapsed
            - 0.5 * gravity * flight_elapsed ** 2,
        )
        return jump_height + grounding_offset

    def baseline_offset(self, animation_name, frame_index, draw_height):
        if animation_name != "crouch":
            return 0.0
        return (
            _CROUCH_BASELINE_OFFSETS[frame_index]
            * draw_height
            / self._cell_height
        )

    def grounded_center_y(self, ground_y, draw_height):
        foot_offset = _IDLE_FOOT_OFFSET * draw_height / self._cell_height
        return ground_y + draw_height / 2 - foot_offset

    def draw(
        self,
        animation_name,
        center_x,
        center_y,
        draw_height,
        flip_horizontal=False,
        frame_index=None,
    ):
        animation = self._animations[animation_name]
        if frame_index is None:
            frame_index = (
                int(get_time() * _FRAMES_PER_SECOND)
                % animation["frame_count"]
            )
        frame_left = frame_index * self._cell_width
        frame_bottom = self._image.h - (
            animation["row"] + 1
        ) * self._cell_height
        draw_width = self._cell_width * draw_height // self._cell_height
        if flip_horizontal:
            self._image.clip_composite_draw(
                frame_left,
                frame_bottom,
                self._cell_width,
                self._cell_height,
                0,
                "h",
                center_x,
                center_y,
                draw_width,
                draw_height,
            )
        else:
            self._image.clip_draw(
                frame_left,
                frame_bottom,
                self._cell_width,
                self._cell_height,
                center_x,
                center_y,
                draw_width,
                draw_height,
            )
