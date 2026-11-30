class MovementMixin:
    def apply_knockback(self, distance, direction):
        self.x = max(
            self.x_min,
            min(self.x + distance * direction, self.x_max),
        )

    def start_hook_pull(self, source, separation, speed):
        if self.health <= 0:
            return
        distance = (
            self.x - source.x
        ) * source.forward_direction
        if distance <= separation:
            self.clear_hook_pull()
            return
        self._hook_pull_source = source
        self._hook_pull_separation = separation
        self._hook_pull_speed = speed

    def clear_hook_pull(self):
        self._hook_pull_source = None
        self._hook_pull_separation = 0.0
        self._hook_pull_speed = 0.0

    def _advance_hook_pull(self, elapsed_time):
        source = self._hook_pull_source
        if source is None:
            return False
        if source.health <= 0:
            self.clear_hook_pull()
            return False
        target_x = (
            source.x
            + source.forward_direction * self._hook_pull_separation
        )
        distance = target_x - self.x
        movement = min(
            abs(distance),
            max(0.0, elapsed_time) * self._hook_pull_speed,
        )
        if distance > 0:
            self.x = min(self.x_max, self.x + movement)
        elif distance < 0:
            self.x = max(self.x_min, self.x - movement)
        if movement >= abs(distance) or self.x == target_x:
            self.clear_hook_pull()
        return True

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
        return self.animations.jump_offset(
            0.0,
            self._jump_elapsed,
            self.jump_height,
        )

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
