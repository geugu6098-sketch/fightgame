import game_config

from mode.train_stage.player_parts.constants import (
    _BATMAN_IDLE_VISIBLE_HEIGHT_PIXELS,
    _BATMAN_REFERENCE_HEIGHT_CM,
    _BATMOBILE_DRAW_HEIGHT,
    _BATMOBILE_DRAW_WIDTH,
    _HIT_FLASH_DURATION,
    _PLAYER_HEIGHT,
    _SUPERMAN_IDLE_VISIBLE_HEIGHT_PIXELS,
    _SUPERMAN_REFERENCE_HEIGHT_CM,
)


class RenderingMixin:
    def is_crouching(self, current_time):
        animation_name, _ = self.get_current_animation_and_frame(current_time)
        return animation_name == "crouch"

    def get_current_animation_and_frame(self, current_time):
        """Get the current animation name and frame index."""
        if self.animations is None:
            return None, None

        if self.health <= 0:
            if (
                self.ko_started_at is not None
                and self.animations.has_animation("ko")
            ):
                return (
                    "ko",
                    self.animations.frame_index(
                        "ko",
                        self.ko_started_at,
                        current_time,
                        hold_last_frame=True,
                    ),
                )
            return "idle", None
        elif self.is_hit_reaction_active(current_time):
            animation_name = "attacked"
            frame_index = self.animations.frame_index(
                animation_name,
                self.hit_started_at,
                current_time,
                hold_last_frame=True,
            )
            return animation_name, frame_index
        elif self.attack_type is not None:
            if self.attack_type in ("laser", "batmobile"):
                return "idle", None
            profile = self._attack_profile(self.attack_type)
            if profile is None:
                return "idle", None
            animation_name = profile.animation_name
            if self.animations.has_animation(animation_name):
                frame_index = self.animations.frame_index(
                    animation_name,
                    0.0,
                    self._attack_elapsed,
                    hold_last_frame=True,
                )
                return animation_name, frame_index
            else:
                return "idle", None
        elif self.is_guarding():
            animation_name = "guard"
            if self.animations.has_animation(animation_name):
                frame_index = self.animations.frame_index(
                    animation_name,
                    self.guard_started_at,
                    current_time,
                    hold_last_frame=True,
                )
                return animation_name, frame_index
            else:
                return "idle", None
        elif self.is_jump_active(current_time):
            animation_name = "jump"
            frame_index = self.jump_frame_index(current_time)
            return animation_name, frame_index
        elif self.crouch_key in self.pressed_keys:
            animation_name = "crouch"
            frame_index = self.animations.frame_index(
                animation_name,
                0.0,
                self._crouch_elapsed,
                hold_last_frame=True,
            )
            return animation_name, frame_index
        elif self.forward_key in self.pressed_keys and (
            self.backward_key not in self.pressed_keys
        ):
            animation_name = "forward"
            frame_index = self.animations.frame_index(
                animation_name,
                0.0,
                self._movement_animation_elapsed,
            )
            return animation_name, frame_index
        elif self.backward_key in self.pressed_keys and (
            self.forward_key not in self.pressed_keys
        ):
            animation_name = "backward"
            frame_index = self.animations.frame_index(
                animation_name,
                0.0,
                self._movement_animation_elapsed,
                reverse=True,
            )
            return animation_name, frame_index
        else:
            return "idle", None

    def draw(self, current_time, camera_offset=0, camera_y_offset=0):
        if self.animations is None:
            return

        draw_height = self._draw_height()
        center_y = self.animations.grounded_center_y(
            self.ground_y,
            draw_height,
        ) + self.jump_offset(current_time) - camera_y_offset
        if self.health <= 0:
            if (
                self.ko_started_at is not None
                and self.animations.has_animation("ko")
            ):
                animation_name = "ko"
                frame_index = self.animations.frame_index(
                    animation_name,
                    self.ko_started_at,
                    current_time,
                    hold_last_frame=True,
                )
            else:
                animation_name = "idle"
                frame_index = None
        elif self.is_hit_reaction_active(current_time):
            animation_name = "attacked"
            frame_index = self.animations.frame_index(
                animation_name,
                self.hit_started_at,
                current_time,
                hold_last_frame=True,
            )
        elif self.attack_type is not None:
            if self.attack_type in ("laser", "batmobile"):
                animation_name = "idle"
                frame_index = None
            else:
                profile = self._attack_profile(self.attack_type)
                animation_name = (
                    profile.animation_name if profile is not None else "idle"
                )
                if (
                    profile is not None
                    and self.animations.has_animation(animation_name)
                ):
                    frame_index = self.animations.frame_index(
                        animation_name,
                        0.0,
                        self._attack_elapsed,
                        hold_last_frame=True,
                    )
                else:
                    animation_name = "idle"
                    frame_index = None
        elif self.is_guarding():
            animation_name = "guard"
            if self.animations.has_animation(animation_name):
                frame_index = self.animations.frame_index(
                    animation_name,
                    self.guard_started_at,
                    current_time,
                    hold_last_frame=True,
                )
            else:
                animation_name = "idle"
                frame_index = None
        elif self.is_jump_active(current_time):
            animation_name = "jump"
            frame_index = self.jump_frame_index(current_time)
        elif self.crouch_key in self.pressed_keys:
            animation_name = "crouch"
            frame_index = self.animations.frame_index(
                animation_name,
                0.0,
                self._crouch_elapsed,
                hold_last_frame=True,
            )
        elif self.forward_key in self.pressed_keys and (
            self.backward_key not in self.pressed_keys
        ):
            animation_name = "forward"
            frame_index = self.animations.frame_index(
                animation_name,
                0.0,
                self._movement_animation_elapsed,
            )
        elif self.backward_key in self.pressed_keys and (
            self.forward_key not in self.pressed_keys
        ):
            animation_name = "backward"
            frame_index = self.animations.frame_index(
                animation_name,
                0.0,
                self._movement_animation_elapsed,
                reverse=True,
            )
        else:
            animation_name = "idle"
            frame_index = None

        if not self.animations.has_animation(animation_name):
            animation_name = "idle"
            frame_index = None

        status_color = self.status_color(current_time)
        if status_color is not None:
            color_mod = status_color
        elif self._hit_flash_timer > 0:
            # Flash between red and white
            flash_progress = self._hit_flash_timer / _HIT_FLASH_DURATION
            # Use sine wave for smooth flashing
            import math
            flash_intensity = (math.sin(flash_progress * 20) + 1) / 2
            # Red tint: (255, 100, 100) mixed with white (255, 255, 255)
            r = int(255 - 155 * flash_intensity)
            g = int(255 - 155 * flash_intensity)
            b = int(255 - 155 * flash_intensity)
            color_mod = (r, g, b)
        else:
            color_mod = (255, 255, 255)

        self.animations.draw(
            animation_name,
            int(self.x - camera_offset),
            center_y,
            draw_height,
            flip_horizontal=self.flip_horizontal,
            frame_index=frame_index,
            color_mod=color_mod,
        )
        if (
            self.attack_type == "laser"
            and self._laser_projectile_launched
        ):
            self._draw_laser_projectile(
                current_time,
                center_y,
                camera_offset,
            )
        if (
            self.attack_type == "batmobile"
            and self._batmobile_launched
            and self._batmobile_x is not None
        ):
            self.animations.draw_batmobile(
                int(self._attack_elapsed * 8),
                self._batmobile_x - camera_offset,
                self.ground_y
                - camera_y_offset
                + _BATMOBILE_DRAW_HEIGHT / 2,
                _BATMOBILE_DRAW_WIDTH,
                _BATMOBILE_DRAW_HEIGHT,
                flip_horizontal=self.forward_direction < 0,
            )
        if (
            self.attack_type == "batring"
            and self._batring_launched
            and self._batring_x is not None
            and self._batring_started_at is not None
        ):
            self.animations.draw_batring_projectile(
                self._batring_x - camera_offset,
                self.batring_projectile_y(current_time) - camera_y_offset,
                current_time - self._batring_started_at,
                trail_start_x=(
                    self._batring_previous_x - camera_offset
                    if self._batring_previous_x is not None
                    else None
                ),
            )
        if (
            self.attack_type == "hook"
            and self._hook_projectile_launched
            and self._hook_projectile_x is not None
            and self._hook_projectile_started_at is not None
        ):
            hook_y = (
                self.hook_projectile_y(current_time) - camera_y_offset
            )
            muzzle_offset_x, _ = self.animations.hook_muzzle_offset(
                draw_height,
                self.forward_direction,
            )
            self.animations.draw_hook_projectile(
                self.x
                + round(muzzle_offset_x)
                - camera_offset,
                hook_y,
                self._hook_projectile_x - camera_offset,
                self.forward_direction,
                draw_height
                / self.animations.animation_cell_height("hook"),
            )

    def _draw_height(self):
        if self.character == "batman":
            return round(
                _PLAYER_HEIGHT
                * _SUPERMAN_IDLE_VISIBLE_HEIGHT_PIXELS
                / _BATMAN_IDLE_VISIBLE_HEIGHT_PIXELS
                * _BATMAN_REFERENCE_HEIGHT_CM
                / _SUPERMAN_REFERENCE_HEIGHT_CM
            )
        return _PLAYER_HEIGHT

    def _draw_laser_projectile(
        self,
        current_time,
        center_y,
        camera_offset,
    ):
        origin_offset, beam_y_offset = (
            self.animations.laser_projectile_offsets(_PLAYER_HEIGHT)
        )
        origin_x = (
            self.x
            + self.forward_direction * origin_offset
            - camera_offset
        )
        projectile_x = self._laser_projectile_x - camera_offset
        beam_length = max(
            0.0,
            (projectile_x - origin_x) * self.forward_direction,
        )
        projectile_center_x = (origin_x + projectile_x) / 2
        projectile_center_y = center_y + beam_y_offset
        frame_index = self.animations.laser_projectile_frame_index(
            current_time - self._laser_projectile_started_at
        )
        self.animations.draw_laser_projectile(
            frame_index,
            projectile_center_x,
            projectile_center_y,
            _PLAYER_HEIGHT,
            beam_length,
            flip_horizontal=self.flip_horizontal,
        )

    def is_hit_reaction_active(self, current_time):
        return (
            self.hit_started_at is not None
            and self.animations is not None
            and self.animations.has_animation("attacked")
            and 0
            <= current_time - self.hit_started_at
            < self.animations.animation_duration("attacked")
        )
