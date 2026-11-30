from pico2d import SDL_KEYDOWN, SDL_KEYUP

import game_config
from mode.train_stage.combat import (
    ATTACKS,
    BATMAN_ATTACKS,
    BATMAN_SPECIAL_ATTACKS,
    SPECIAL_ATTACKS,
)
from mode.train_stage.player_parts.constants import (
    _BATMOBILE_DRAW_WIDTH,
    _LASER_PROJECTILE_SPEED,
    _PLAYER_HEIGHT,
)


class CombatMixin:
    def get_hurtboxes(self, current_time):
        """Get hurtboxes in world coordinates for the current animation frame."""
        if self.animations is None:
            return []

        animation_name, frame_index = self.get_current_animation_and_frame(
            current_time
        )
        if animation_name is None:
            return []
        if frame_index is None:
            frame_index = self.animations.frame_index(
                animation_name,
                0.0,
                current_time,
            )

        hurtboxes = self.animations.get_hurtboxes(
            animation_name,
            frame_index,
        )
        if not hurtboxes:
            return []

        center_y = self.animations.grounded_center_y(
            self.ground_y,
            _PLAYER_HEIGHT,
        ) + self.jump_offset(current_time)

        animation = self.animations._animation(animation_name)
        image = animation["image"]
        columns = animation["columns"]
        rows = animation["rows"]
        cell_width = image.w // columns
        cell_height = image.h // rows
        scale = _PLAYER_HEIGHT / cell_height

        world_hurtboxes = []
        for hitbox in hurtboxes:
            hitbox_center_x = (
                hitbox["x"] + hitbox["width"] / 2 - cell_width / 2
            )
            hitbox_center_y = cell_height / 2 - (
                hitbox["y"] + hitbox["height"] / 2
            )
            world_x = (
                self.x
                + hitbox_center_x * scale * self.forward_direction
            )
            world_y = center_y + hitbox_center_y * scale
            world_width = hitbox["width"] * scale
            world_height = hitbox["height"] * scale
            world_hurtboxes.append({
                "left": world_x - world_width / 2,
                "right": world_x + world_width / 2,
                "bottom": world_y - world_height / 2,
                "top": world_y + world_height / 2,
            })
        return world_hurtboxes

    def get_hitboxes(self, current_time):
        """Get hitboxes in world coordinates for the current attack animation frame."""
        if self.animations is None:
            return []
        if self.attack_type is None or self.attack_started_at is None:
            return []

        profile = self._attack_profile(self.attack_type)
        if profile is None:
            return []
        animation_name = profile.animation_name
        if not self.animations.has_animation(animation_name):
            return []

        frame_index = self.animations.frame_index(
            animation_name,
            0.0,
            self._attack_elapsed,
            hold_last_frame=True,
        )
        hitboxes = self.animations.get_hitboxes(animation_name, frame_index)
        if self.character == "batman":
            center_y = self.animations.grounded_center_y(
                self.ground_y,
                self._draw_height(),
            ) + self.jump_offset(current_time)
            reach_start = self.x + (
                self.forward_direction
                * round(24 * self._draw_height() / _PLAYER_HEIGHT)
            )
            reach_end = self.x + self.forward_direction * profile.range
            return [{
                "left": min(reach_start, reach_end),
                "right": max(reach_start, reach_end),
                "bottom": center_y - self._draw_height() * 0.3,
                "top": center_y + self._draw_height() * 0.3,
            }]
        if not hitboxes:
            return []

        center_y = self.animations.grounded_center_y(
            self.ground_y,
            _PLAYER_HEIGHT,
        ) + self.jump_offset(current_time)
        animation = self.animations._animation(animation_name)
        image = animation["image"]
        columns = animation["columns"]
        rows = animation["rows"]
        cell_width = image.w // columns
        cell_height = image.h // rows
        scale = _PLAYER_HEIGHT / cell_height

        world_hitboxes = []
        for hitbox in hitboxes:
            hitbox_center_x = (
                hitbox["x"] + hitbox["width"] / 2 - cell_width / 2
            )
            hitbox_center_y = cell_height / 2 - (
                hitbox["y"] + hitbox["height"] / 2
            )
            world_x = (
                self.x
                + hitbox_center_x * scale * self.forward_direction
            )
            world_y = center_y + hitbox_center_y * scale
            world_width = hitbox["width"] * scale
            world_height = hitbox["height"] * scale
            world_hitboxes.append({
                "left": world_x - world_width / 2,
                "right": world_x + world_width / 2,
                "bottom": world_y - world_height / 2,
                "top": world_y + world_height / 2,
            })
        return world_hitboxes

    def handle_event(self, event, current_time):
        if event.type == SDL_KEYDOWN and event.key in (
            self.forward_key,
            self.backward_key,
            self.crouch_key,
            self.jump_key,
            self.light_attack_key,
            self.heavy_attack_key,
            self.guard_key,
            *self.special_attack_keys.values(),
        ):
            is_new_press = event.key not in self.pressed_keys
            self.pressed_keys.add(event.key)
            if not is_new_press:
                return
            if event.key == self.crouch_key:
                self.crouch_started_at = current_time
                self._crouch_elapsed = 0.0
                self._crouch_last_updated_at = current_time
            elif event.key == self.guard_key:
                self.guard_started_at = current_time
            elif event.key == self.light_attack_key:
                self.start_attack("light", current_time)
            elif event.key == self.heavy_attack_key:
                self.start_attack("heavy", current_time)
            else:
                if (
                    event.key == self.jump_key
                    and self.animations is not None
                    and not self.is_jump_active(current_time)
                ):
                    self.jump_started_at = current_time
                    self._jump_elapsed = 0.0
                    self._jump_last_updated_at = current_time
                else:
                    for slot, attack_type in zip(
                        ("laser", "wind", "fly"),
                        self.special_attack_names,
                    ):
                        if event.key == self.special_attack_keys[slot]:
                            self.start_attack(attack_type, current_time)
                            break
        elif event.type == SDL_KEYUP:
            self.pressed_keys.discard(event.key)
            if event.key == self.crouch_key:
                self.crouch_started_at = None
                self._crouch_elapsed = 0.0
                self._crouch_last_updated_at = None
            if event.key == self.guard_key:
                self.guard_started_at = None

    def start_attack(self, attack_type, current_time):
        profile = self._attack_profile(attack_type)
        if (
            profile is None
            or self.animations is None
            or self.health <= 0
            or self.attack_type is not None
            or self.guard_key in self.pressed_keys
            or self.crouch_key in self.pressed_keys
            or self.is_jump_active(current_time)
        ):
            return
        if (
            attack_type in self.special_attack_names
            and current_time
            < self._special_cooldown_ready_at[attack_type]
        ):
            return
        self.attack_type = attack_type
        self.attack_started_at = current_time
        self._attack_elapsed = 0.0
        self._attack_last_updated_at = current_time
        self._attack_hit = False
        if attack_type == "laser":
            self._clear_laser_projectile()
        elif attack_type == "batring":
            self._start_batring()
        elif attack_type == "hook":
            self._start_hook_projectile()
        elif attack_type == "batmobile":
            self._start_batmobile(current_time)
        if attack_type in self.special_attack_names:
            self._special_cooldown_ready_at[attack_type] = (
                current_time + profile.cooldown
            )

    def _attack_profile(self, attack_type):
        if self.character == "batman":
            return (
                BATMAN_SPECIAL_ATTACKS.get(attack_type)
                or BATMAN_ATTACKS.get(attack_type)
            )
        return SPECIAL_ATTACKS.get(attack_type) or ATTACKS.get(attack_type)

    @property
    def special_attack_names(self):
        if self.character == "batman":
            return ("batring", "hook", "batmobile")
        return ("laser", "wind", "fly")

    def special_attack_key(self, attack_type):
        slot = ("laser", "wind", "fly")[
            self.special_attack_names.index(attack_type)
        ]
        return self.special_attack_keys[slot]

    def get_special_cooldown_remaining(self, attack_type, current_time):
        ready_at = self._special_cooldown_ready_at.get(attack_type, 0.0)
        return max(0.0, ready_at - current_time)

    def attack_hit_window(self, current_time):
        if (
            self.health <= 0
            or self.attack_type is None
            or self.attack_started_at is None
        ):
            return None
        self._advance_attack(current_time)
        profile = self._attack_profile(self.attack_type)
        if profile is None:
            return None
        elapsed = self._attack_elapsed
        if (
            not self._attack_hit
            and profile.startup <= elapsed < profile.startup + profile.active
        ):
            return profile
        return None

    def mark_attack_hit(self):
        self._attack_hit = True
        if self.attack_type == "laser":
            self._clear_laser_projectile()
        elif self.attack_type == "batring":
            self._clear_batring_projectile()
        elif self.attack_type == "hook":
            self._clear_hook_projectile()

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
        self._hook_projectile_x = (
            self.x + round(launch_offset)
        )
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

    def is_guarding(self):
        return (
            self.guard_key is not None
            and self.guard_key in self.pressed_keys
            and self.attack_type is None
            and self.animations is not None
        )

    def _advance_attack(self, current_time):
        if (
            self.attack_type is None
            or self.attack_started_at is None
            or self._attack_last_updated_at is None
        ):
            return
        elapsed = max(0.0, current_time - self._attack_last_updated_at)
        self._attack_elapsed += elapsed * self.speed_multiplier(current_time)
        self._attack_last_updated_at = current_time
