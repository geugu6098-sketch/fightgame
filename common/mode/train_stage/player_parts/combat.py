from pico2d import SDL_KEYDOWN, SDL_KEYUP

from mode.train_stage.combat import ATTACKS, SPECIAL_ATTACKS
from mode.train_stage.player_parts.constants import (
    _LASER_PROJECTILE_SPEED,
    _PLAYER_HEIGHT,
)


class CombatMixin:
    def get_hurtboxes(self, current_time):
        """Get hurtboxes in world coordinates for the current animation frame."""
        if self.character != "superman" or self.animations is None:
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
        if self.character != "superman" or self.animations is None:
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
            elif event.key == self.special_attack_keys["laser"]:
                self.start_attack("laser", current_time)
            elif event.key == self.special_attack_keys["wind"]:
                self.start_attack("wind", current_time)
            elif event.key == self.special_attack_keys["fly"]:
                self.start_attack("fly", current_time)
            elif (
                event.key == self.jump_key
                and self.character == "superman"
                and self.animations is not None
                and not self.is_jump_active(current_time)
            ):
                self.jump_started_at = current_time
                self._jump_elapsed = 0.0
                self._jump_last_updated_at = current_time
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
            or self.character != "superman"
            or self.animations is None
            or self.health <= 0
            or self.attack_type is not None
            or self.guard_key in self.pressed_keys
            or self.crouch_key in self.pressed_keys
            or self.is_jump_active(current_time)
        ):
            return
        if (
            attack_type in SPECIAL_ATTACKS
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
        if attack_type in SPECIAL_ATTACKS:
            self._special_cooldown_ready_at[attack_type] = (
                current_time + profile.cooldown
            )

    def _attack_profile(self, attack_type):
        return SPECIAL_ATTACKS.get(attack_type) or ATTACKS.get(attack_type)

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

    def _clear_laser_projectile(self):
        self._laser_projectile_x = None
        self._laser_projectile_previous_x = None
        self._laser_projectile_updated_at = None
        self._laser_projectile_started_at = None
        self._laser_projectile_launched = False

    def update_laser_projectile(self, current_time):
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
