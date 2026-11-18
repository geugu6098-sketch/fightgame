from pico2d import SDL_KEYDOWN, SDL_KEYUP


_PLAYER_HEIGHT = 400
_PLAYER_MOVE_SPEED = 240
_PLAYER_X_MIN = 150


class Player:
    def __init__(
        self,
        character,
        start_x,
        forward_key,
        backward_key,
        crouch_key,
        jump_key,
        forward_direction,
        animations,
        ground_y,
        world_width,
        flip_horizontal=False,
    ):
        self.character = character
        self.x = start_x
        self.forward_key = forward_key
        self.backward_key = backward_key
        self.crouch_key = crouch_key
        self.jump_key = jump_key
        self.forward_direction = forward_direction
        self.animations = animations
        self.ground_y = ground_y
        self.x_min = _PLAYER_X_MIN
        self.x_max = world_width - _PLAYER_X_MIN
        self.flip_horizontal = flip_horizontal
        self.pressed_keys = set()
        self.jump_started_at = None
        self.crouch_started_at = None

    def handle_event(self, event, current_time):
        if event.type == SDL_KEYDOWN and event.key in (
            self.forward_key,
            self.backward_key,
            self.crouch_key,
            self.jump_key,
        ):
            is_new_press = event.key not in self.pressed_keys
            self.pressed_keys.add(event.key)
            if not is_new_press:
                return
            if event.key == self.crouch_key:
                self.crouch_started_at = current_time
            elif (
                event.key == self.jump_key
                and self.character == "superman"
                and self.animations is not None
                and (
                    self.jump_started_at is None
                    or current_time - self.jump_started_at
                    >= self.animations.jump_duration()
                )
            ):
                self.jump_started_at = current_time
        elif event.type == SDL_KEYUP:
            self.pressed_keys.discard(event.key)
            if event.key == self.crouch_key:
                self.crouch_started_at = None

    def update(self, elapsed_time, current_time):
        if self.character != "superman" or self.animations is None:
            return
        if self.animations.is_jump_active(self.jump_started_at, current_time):
            return
        direction = int(self.forward_key in self.pressed_keys) - int(
            self.backward_key in self.pressed_keys
        )
        self.x += (
            direction
            * self.forward_direction
            * _PLAYER_MOVE_SPEED
            * elapsed_time
        )
        self.x = max(self.x_min, min(self.x, self.x_max))

    def draw(self, current_time, camera_offset=0):
        if self.character != "superman" or self.animations is None:
            return

        center_y = self.animations.grounded_center_y(
            self.ground_y,
            _PLAYER_HEIGHT,
        ) + self.animations.jump_offset(
            self.jump_started_at,
            current_time,
            _PLAYER_HEIGHT,
        )
        if self.animations.is_jump_active(
            self.jump_started_at, current_time
        ):
            jump_frame_index = self.animations.jump_frame_index(
                self.jump_started_at, current_time
            )
            # Later jump cells touch the sheet's top edge.
            if jump_frame_index < 3:
                animation_name = "jump"
                frame_index = jump_frame_index
            else:
                animation_name = "idle"
                frame_index = None
        elif self.crouch_key in self.pressed_keys:
            animation_name = "crouch"
            frame_index = self.animations.crouch_frame_index(
                self.crouch_started_at,
                current_time,
            )
            center_y += self.animations.baseline_offset(
                animation_name,
                frame_index,
                _PLAYER_HEIGHT,
            )
        elif self.forward_key in self.pressed_keys and (
            self.backward_key not in self.pressed_keys
        ):
            animation_name = "forward"
            frame_index = None
        elif self.backward_key in self.pressed_keys and (
            self.forward_key not in self.pressed_keys
        ):
            animation_name = "backward"
            frame_index = None
        else:
            animation_name = "idle"
            frame_index = None

        self.animations.draw(
            animation_name,
            int(self.x - camera_offset),
            center_y,
            _PLAYER_HEIGHT,
            flip_horizontal=self.flip_horizontal,
            frame_index=frame_index,
        )
