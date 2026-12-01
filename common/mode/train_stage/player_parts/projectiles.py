import game_config
from mode.train_stage.player_parts.constants import (
    _BATMOBILE_DRAW_WIDTH,
    _LASER_PROJECTILE_SPEED,
    _PLAYER_HEIGHT,
)


class ProjectileMixin:
    def _clear_laser_projectile(self):
        self._laser_projectile_x = None
        self._laser_projectile_previous_x = None
        self._laser_projectile_updated_at = None
        self._laser_projectile_started_at = None
        self._laser_projectile_launched = False

    def _start_batring(self):
        launch_offset = round(40 * game_config.SCREEN_SCALE)
        self._batring_x = self.x + self.forward_direction * launch_offset
        self._batring_previous_x = self._batring_x
        self._batring_updated_at = None
        self._batring_started_at = None
        self._batring_launched = False
        self._batring_range_exhausted = False

    def _clear_batring_projectile(self):
        self._batring_x = None
        self._batring_previous_x = None
        self._batring_updated_at = None
        self._batring_started_at = None
        self._batring_launched = False
        self._batring_range_exhausted = False

    def _start_hook_projectile(self):
        launch_offset, _ = self.animations.hook_muzzle_offset(
            self._draw_height(),
            self.forward_direction,
        )
        self._hook_projectile_x = self.x + round(launch_offset)
        self._hook_projectile_previous_x = self._hook_projectile_x
        self._hook_projectile_updated_at = None
        self._hook_projectile_started_at = None
        self._hook_projectile_launched = False
        self._hook_projectile_range_exhausted = False

    def _clear_hook_projectile(self):
        self._hook_projectile_x = None
        self._hook_projectile_previous_x = None
        self._hook_projectile_updated_at = None
        self._hook_projectile_started_at = None
        self._hook_projectile_launched = False
        self._hook_projectile_range_exhausted = False

    def _start_batmobile(self, current_time):
        half_vehicle_width = _BATMOBILE_DRAW_WIDTH / 2
        self._batmobile_x = (
            half_vehicle_width
            if self.forward_direction > 0
            else self.world_width - half_vehicle_width
        )
        self._batmobile_previous_x = self._batmobile_x
        self._batmobile_updated_at = current_time
        self._batmobile_launched = False

    def _clear_batmobile(self):
        self._batmobile_x = None
        self._batmobile_previous_x = None
        self._batmobile_updated_at = None
        self._batmobile_launched = False

    def update_special_projectile(self, current_time):
        if self.is_stunned(current_time):
            for attribute in (
                "_laser_projectile_updated_at",
                "_batring_updated_at",
                "_hook_projectile_updated_at",
                "_batmobile_updated_at",
            ):
                if getattr(self, attribute) is not None:
                    setattr(self, attribute, current_time)
            return

        if (
            self.attack_type == "batring"
            and self.attack_started_at is not None
            and self._batring_x is not None
            and self.health > 0
        ):
            profile = self._attack_profile("batring")
            if self._attack_elapsed < profile.startup:
                return
            if not self._batring_launched:
                self._batring_launched = True
                self._batring_started_at = current_time
                self._batring_updated_at = current_time
                return
            if self._batring_range_exhausted:
                self._clear_batring_projectile()
                return
            self._batring_previous_x = self._batring_x
            elapsed = max(
                0.0,
                current_time - self._batring_updated_at,
            )
            self._batring_updated_at = current_time
            self._batring_x += (
                self.forward_direction
                * profile.projectile_speed
                * self.speed_multiplier(current_time)
                * elapsed
            )
            distance = (self._batring_x - self.x) * self.forward_direction
            if distance >= profile.range:
                self._batring_x = (
                    self.x + self.forward_direction * profile.range
                )
                self._batring_range_exhausted = True
            return

        if (
            self.attack_type == "hook"
            and self.attack_started_at is not None
            and self._hook_projectile_x is not None
            and self.health > 0
        ):
            profile = self._attack_profile("hook")
            if self._attack_elapsed < profile.startup:
                return
            if not self._hook_projectile_launched:
                self._hook_projectile_launched = True
                self._hook_projectile_started_at = current_time
                self._hook_projectile_updated_at = current_time
                return
            if self._hook_projectile_range_exhausted:
                self._clear_hook_projectile()
                return
            self._hook_projectile_previous_x = self._hook_projectile_x
            elapsed = max(
                0.0,
                current_time - self._hook_projectile_updated_at,
            )
            self._hook_projectile_updated_at = current_time
            self._hook_projectile_x += (
                self.forward_direction
                * profile.projectile_speed
                * self.speed_multiplier(current_time)
                * elapsed
            )
            distance = (
                self._hook_projectile_x - self.x
            ) * self.forward_direction
            if distance >= profile.range:
                self._hook_projectile_x = (
                    self.x + self.forward_direction * profile.range
                )
                self._hook_projectile_range_exhausted = True
            return

        if (
            self.attack_type == "batmobile"
            and self.attack_started_at is not None
            and self._batmobile_x is not None
            and self.health > 0
        ):
            profile = self._attack_profile("batmobile")
            if self._attack_elapsed < profile.startup:
                return
            if not self._batmobile_launched:
                self._batmobile_launched = True
                self._batmobile_updated_at = current_time
                return
            self._batmobile_previous_x = self._batmobile_x
            elapsed = max(
                0.0,
                current_time - self._batmobile_updated_at,
            )
            self._batmobile_updated_at = current_time
            self._batmobile_x += (
                self.forward_direction
                * profile.projectile_speed
                * self.speed_multiplier(current_time)
                * elapsed
            )
            half_vehicle_width = _BATMOBILE_DRAW_WIDTH / 2
            if not (
                -half_vehicle_width
                <= self._batmobile_x
                <= self.world_width + half_vehicle_width
            ):
                self._clear_batmobile()
            return

        if (
            self.attack_type != "laser"
            or self.attack_started_at is None
            or self.health <= 0
        ):
            return
        profile = self._attack_profile("laser")
        if self._attack_elapsed < profile.startup:
            return
        if not self._laser_projectile_launched:
            origin_offset, _ = self.animations.laser_projectile_offsets(
                _PLAYER_HEIGHT
            )
            projectile_width, _ = self.animations.laser_projectile_size(
                _PLAYER_HEIGHT
            )
            self._laser_projectile_x = (
                self.x
                + self.forward_direction
                * (origin_offset + projectile_width)
            )
            self._laser_projectile_previous_x = self._laser_projectile_x
            self._laser_projectile_updated_at = current_time
            self._laser_projectile_started_at = current_time
            self._laser_projectile_launched = True
            return

        self._laser_projectile_previous_x = self._laser_projectile_x
        elapsed = max(0.0, current_time - self._laser_projectile_updated_at)
        self._laser_projectile_updated_at = current_time
        self._laser_projectile_x += (
            self.forward_direction
            * _LASER_PROJECTILE_SPEED
            * self.speed_multiplier(current_time)
            * elapsed
        )
        projectile_distance = (
            self._laser_projectile_x - self.x
        ) * self.forward_direction
        if projectile_distance >= profile.range:
            self._clear_laser_projectile()

    def batmobile_projectile_reached(self, target_x, target_radius):
        if (
            not self._batmobile_launched
            or self._batmobile_x is None
            or self._batmobile_previous_x is None
        ):
            return False
        previous_distance = (
            self._batmobile_previous_x - target_x
        ) * self.forward_direction
        current_distance = (
            self._batmobile_x - target_x
        ) * self.forward_direction
        return (
            previous_distance <= target_radius
            and current_distance >= -target_radius
        )

    def batring_projectile_reached(self, target_x, target_radius):
        if (
            not self._batring_launched
            or self._batring_x is None
            or self._batring_previous_x is None
        ):
            return False
        previous_distance = (
            self._batring_previous_x - target_x
        ) * self.forward_direction
        current_distance = (
            self._batring_x - target_x
        ) * self.forward_direction
        return (
            previous_distance <= target_radius
            and current_distance >= -target_radius
        )

    def batring_projectile_y(self, current_time):
        return self._special_projectile_y(current_time)

    def hook_projectile_y(self, current_time):
        center_y = self.animations.grounded_center_y(
            self.ground_y,
            self._draw_height(),
        ) + self.jump_offset(current_time)
        _, muzzle_offset_y = self.animations.hook_muzzle_offset(
            self._draw_height(),
            self.forward_direction,
        )
        return center_y + muzzle_offset_y

    def _special_projectile_y(self, current_time):
        center_y = self.animations.grounded_center_y(
            self.ground_y,
            self._draw_height(),
        ) + self.jump_offset(current_time)
        return center_y + round(35 * game_config.SCREEN_SCALE)

    def hook_projectile_reached(self, target_x, target_radius):
        if (
            not self._hook_projectile_launched
            or self._hook_projectile_x is None
            or self._hook_projectile_previous_x is None
        ):
            return False
        previous_distance = (
            self._hook_projectile_previous_x - target_x
        ) * self.forward_direction
        current_distance = (
            self._hook_projectile_x - target_x
        ) * self.forward_direction
        return (
            previous_distance <= target_radius
            and current_distance >= -target_radius
        )

    def laser_projectile_reached(self, target_x, target_radius):
        if (
            not self._laser_projectile_launched
            or self._laser_projectile_x is None
            or self._laser_projectile_previous_x is None
        ):
            return False
        target_distance = (target_x - self.x) * self.forward_direction
        if target_distance < 0:
            return False
        target_near = max(0.0, target_distance - target_radius)
        target_far = target_distance + target_radius
        previous_distance = (
            self._laser_projectile_previous_x - self.x
        ) * self.forward_direction
        projectile_distance = (
            self._laser_projectile_x - self.x
        ) * self.forward_direction
        return (
            projectile_distance >= target_near
            and previous_distance <= target_far
        )

    def laser_beam_y(self, current_time):
        center_y = self.animations.grounded_center_y(
            self.ground_y,
            _PLAYER_HEIGHT,
        ) + self.jump_offset(current_time)
        _, beam_y_offset = self.animations.laser_projectile_offsets(
            _PLAYER_HEIGHT
        )
        return center_y + beam_y_offset
