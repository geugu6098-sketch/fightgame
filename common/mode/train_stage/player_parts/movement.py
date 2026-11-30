class MovementMixin:
    def apply_knockback(self, distance, direction):
        self.x = max(
            self.x_min,
            min(self.x + distance * direction, self.x_max),
        )

    def is_jump_active(self, current_time):
        if self.animations is None or self.jump_started_at is None:
            return False
        self._advance_jump(current_time)
        return self.animations.is_jump_active(0.0, self._jump_elapsed)

    def jump_frame_index(self, current_time):
        self._advance_jump(current_time)
        return self.animations.jump_frame_index(0.0, self._jump_elapsed)

    def jump_offset(self, current_time):
        self._advance_jump(current_time)
        return self.animations.jump_offset(0.0, self._jump_elapsed)

    def _advance_jump(self, current_time):
        if (
            self.animations is None
            or self.jump_started_at is None
            or self._jump_last_updated_at is None
        ):
            return
        elapsed = max(0.0, current_time - self._jump_last_updated_at)
        if self.animations.is_jump_active(0.0, self._jump_elapsed):
            self._jump_elapsed += elapsed * self.speed_multiplier(current_time)
        self._jump_last_updated_at = current_time

    def _advance_crouch(self, current_time):
        if (
            self.crouch_started_at is None
            or self._crouch_last_updated_at is None
            or self.crouch_key not in self.pressed_keys
        ):
            return
        elapsed = max(0.0, current_time - self._crouch_last_updated_at)
        self._crouch_elapsed += elapsed * self.speed_multiplier(current_time)
        self._crouch_last_updated_at = current_time
