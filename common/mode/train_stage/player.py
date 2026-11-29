from pico2d import SDL_KEYDOWN, SDL_KEYUP

import game_config
from mode.train_stage.combat import (
    ATTACKS,
    BURN_ATTACK_DAMAGE_MULTIPLIER,
    BURN_DAMAGE_PER_SECOND,
    BURN_DURATION,
    FREEZE_SPEED_MULTIPLIER,
    GUARD_DAMAGE_MULTIPLIER,
    MAX_HEALTH,
    SPECIAL_ATTACKS,
    STATUS_DURATIONS,
)


_PLAYER_HEIGHT = round(400 * game_config.SCREEN_SCALE)
_PLAYER_MOVE_SPEED = round(240 * game_config.SCREEN_SCALE)
_PLAYER_X_MIN = round(150 * game_config.SCREEN_SCALE)
_BATMAN_IDLE_FRAME_RATE = 8
# Sprite spans exclude Batman's cowl ears and align both characters' feet.
_BATMAN_IDLE_FOOT_OFFSET_PIXELS = 1
_SUPERMAN_IDLE_VISIBLE_HEIGHT_PIXELS = 107
_BATMAN_IDLE_VISIBLE_HEIGHT_PIXELS = 116
_BATMAN_REFERENCE_HEIGHT_CM = 188
_SUPERMAN_REFERENCE_HEIGHT_CM = 190
_HIT_FLASH_DURATION = 0.15  # seconds
_LASER_PROJECTILE_SPEED = round(1400 * game_config.SCREEN_SCALE)
_STATUS_COLORS = {
    "burn": (255, 0, 0),
    "freeze": (0, 0, 255),
    "shock": (255, 255, 0),
    "poison": (0, 255, 0),
    "bleed": (180, 0, 100),
}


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
        light_attack_key=None,
        heavy_attack_key=None,
        guard_key=None,
        laser_attack_key=None,
        wind_attack_key=None,
        fly_attack_key=None,
        special_attack_key_labels=None,
        idle_image=None,
    ):
        self.character = character
        self.x = start_x
        self.forward_key = forward_key
        self.backward_key = backward_key
        self.crouch_key = crouch_key
        self.jump_key = jump_key
        self.light_attack_key = light_attack_key
        self.heavy_attack_key = heavy_attack_key
        self.guard_key = guard_key
        self.special_attack_keys = {
            "laser": laser_attack_key,
            "wind": wind_attack_key,
            "fly": fly_attack_key,
        }
        self.special_attack_key_labels = special_attack_key_labels or (
            "1",
            "2",
            "3",
        )
        self.forward_direction = forward_direction
        self.animations = animations
        self.idle_image = idle_image
        self._idle_frame_count = 0
        if idle_image is not None:
            if idle_image.h <= 0 or idle_image.w % idle_image.h:
                raise ValueError(
                    "Idle sprite sheets must contain square frames."
                )
            self._idle_frame_count = idle_image.w // idle_image.h
        if character == "batman" and self._idle_frame_count == 0:
            raise ValueError("Batman requires an idle sprite sheet.")
        self.ground_y = ground_y
        self.x_min = _PLAYER_X_MIN
        self.x_max = world_width - _PLAYER_X_MIN
        self.flip_horizontal = flip_horizontal
        self.pressed_keys = set()
        self.jump_started_at = None
        self._jump_elapsed = 0.0
        self._jump_last_updated_at = None
        self.crouch_started_at = None
        self._crouch_elapsed = 0.0
        self._crouch_last_updated_at = None
        self.guard_started_at = None
        self.attack_type = None
        self.attack_started_at = None
        self._attack_elapsed = 0.0
        self._attack_last_updated_at = None
        self._movement_animation_elapsed = 0.0
        self._attack_hit = False
        self._special_cooldown_ready_at = {
            attack_name: 0.0 for attack_name in SPECIAL_ATTACKS
        }
        self._laser_projectile_x = None
        self._laser_projectile_previous_x = None
        self._laser_projectile_updated_at = None
        self._laser_projectile_started_at = None
        self._laser_projectile_launched = False
        self.hit_started_at = None
        self.ko_started_at = None
        self._burn_started_at = None
        self._burn_ends_at = None
        self._burn_next_damage_at = None
        self._active_statuses = {}
        self._status_sequence = 0
        self.health = MAX_HEALTH
        self._hit_flash_timer = 0.0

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

    def get_current_animation_and_frame(self, current_time):
        """Get the current animation name and frame index."""
        if self.character != "superman" or self.animations is None:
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
            if self.attack_type == "laser":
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

    def get_hurtboxes(self, current_time):
        """Get hurtboxes in world coordinates for the current animation frame."""
        if self.character != "superman" or self.animations is None:
            return []

        animation_name, frame_index = self.get_current_animation_and_frame(current_time)
        if animation_name is None:
            return []
        if frame_index is None:
            frame_index = self.animations.frame_index(
                animation_name,
                0.0,
                current_time,
            )

        hurtboxes = self.animations.get_hurtboxes(animation_name, frame_index)
        if not hurtboxes:
            return []

        # Convert to world coordinates
        center_y = self.animations.grounded_center_y(
            self.ground_y,
            _PLAYER_HEIGHT,
        ) + self.jump_offset(current_time)

        # Get cell dimensions for scaling
        animation = self.animations._animation(animation_name)
        image = animation["image"]
        columns = animation["columns"]
        rows = animation["rows"]
        cell_width = image.w // columns
        cell_height = image.h // rows

        scale = _PLAYER_HEIGHT / cell_height

        world_hurtboxes = []
        for hb in hurtboxes:
            # hb coordinates are relative to sprite top-left
            # Convert to center-relative coordinates
            hb_center_x = hb["x"] + hb["width"] / 2 - cell_width / 2
            hb_center_y = cell_height / 2 - (hb["y"] + hb["height"] / 2)

            # Scale and translate to world position
            world_x = self.x + hb_center_x * scale * self.forward_direction
            world_y = center_y + hb_center_y * scale
            world_width = hb["width"] * scale
            world_height = hb["height"] * scale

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

        # Convert to world coordinates
        center_y = self.animations.grounded_center_y(
            self.ground_y,
            _PLAYER_HEIGHT,
        ) + self.jump_offset(current_time)

        # Get cell dimensions for scaling
        animation = self.animations._animation(animation_name)
        image = animation["image"]
        columns = animation["columns"]
        rows = animation["rows"]
        cell_width = image.w // columns
        cell_height = image.h // rows

        scale = _PLAYER_HEIGHT / cell_height

        world_hitboxes = []
        for hb in hitboxes:
            # hb coordinates are relative to sprite top-left
            # Convert to center-relative coordinates
            hb_center_x = hb["x"] + hb["width"] / 2 - cell_width / 2
            hb_center_y = cell_height / 2 - (hb["y"] + hb["height"] / 2)

            # Scale and translate to world position
            world_x = self.x + hb_center_x * scale * self.forward_direction
            world_y = center_y + hb_center_y * scale
            world_width = hb["width"] * scale
            world_height = hb["height"] * scale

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

    def take_damage(self, damage, current_time, show_hit_feedback=True):
        if self.health <= 0:
            return 0
        if self.is_guarding():
            damage = max(1, round(damage * GUARD_DAMAGE_MULTIPLIER))
        applied_damage = min(self.health, damage)
        self.health -= applied_damage
        if applied_damage > 0 and show_hit_feedback:
            self._hit_flash_timer = _HIT_FLASH_DURATION
            if (
                self.animations is not None
                and self.animations.has_animation("attacked")
            ):
                self.hit_started_at = current_time
        if self.health == 0:
            self.ko_started_at = current_time
            self.pressed_keys.clear()
            self.attack_type = None
            self.attack_started_at = None
            self._attack_elapsed = 0.0
            self._attack_last_updated_at = None
            self._clear_laser_projectile()
            self._clear_burn()
            self._active_statuses.clear()
            self.hit_started_at = None
            self.jump_started_at = None
            self._jump_elapsed = 0.0
            self._jump_last_updated_at = None
            self.crouch_started_at = None
            self._crouch_elapsed = 0.0
            self._crouch_last_updated_at = None
            self.guard_started_at = None
            self._hit_flash_timer = 0.0
        return applied_damage

    def apply_burn(self, current_time):
        if self.health <= 0:
            return
        self.apply_status("burn", current_time)
        self._burn_started_at = current_time
        self._burn_ends_at = current_time + BURN_DURATION
        self._burn_next_damage_at = current_time + 1.0

    def apply_status(self, status, current_time):
        if status not in STATUS_DURATIONS:
            raise ValueError("Unknown status effect: {}".format(status))
        if self.health <= 0:
            return
        duration = STATUS_DURATIONS[status]
        self._active_statuses[status] = (
            current_time,
            current_time + duration,
            self._status_sequence,
        )
        self._status_sequence += 1

    def _update_statuses(self, current_time):
        for status, (_, ends_at, _) in tuple(self._active_statuses.items()):
            if current_time >= ends_at:
                del self._active_statuses[status]

    def is_status_active(self, status, current_time):
        status_data = self._active_statuses.get(status)
        return (
            status_data is not None
            and current_time < status_data[1]
            and self.health > 0
        )

    def speed_multiplier(self, current_time):
        return (
            FREEZE_SPEED_MULTIPLIER
            if self.is_status_active("freeze", current_time)
            else 1.0
        )

    def _clear_burn(self):
        self._burn_started_at = None
        self._burn_ends_at = None
        self._burn_next_damage_at = None
        self._active_statuses.pop("burn", None)

    def is_burning(self, current_time):
        return (
            self._burn_started_at is not None
            and self._burn_ends_at is not None
            and current_time < self._burn_ends_at
            and self.health > 0
        )

    def status_color(self, current_time):
        active_statuses = [
            (started_at, sequence, status)
            for status, (started_at, _, sequence)
            in self._active_statuses.items()
            if self.is_status_active(status, current_time)
        ]
        if not active_statuses:
            return None
        _, _, status = max(active_statuses)
        return _STATUS_COLORS[status]

    def attack_damage(self, damage, current_time):
        if self.is_burning(current_time):
            return max(
                1,
                round(damage * BURN_ATTACK_DAMAGE_MULTIPLIER),
            )
        return damage

    def _update_burn(self, current_time):
        if self._burn_ends_at is None or self._burn_next_damage_at is None:
            return
        while (
            self._burn_next_damage_at <= current_time
            and self._burn_next_damage_at <= self._burn_ends_at
        ):
            self._burn_next_damage_at += 1.0
            self.take_damage(
                BURN_DAMAGE_PER_SECOND,
                current_time,
                show_hit_feedback=False,
            )
            if self.health <= 0:
                return
        if current_time >= self._burn_ends_at:
            self._clear_burn()

    def update(self, elapsed_time, current_time):
        if self.character != "superman" or self.animations is None:
            return
        if self.health <= 0:
            return
        self._update_statuses(current_time)
        self._update_burn(current_time)
        if self.health <= 0:
            return
        self._movement_animation_elapsed += (
            max(0.0, elapsed_time) * self.speed_multiplier(current_time)
        )
        self._advance_jump(current_time)
        self._advance_crouch(current_time)
        self._advance_attack(current_time)
        if self._hit_flash_timer > 0:
            self._hit_flash_timer = max(0.0, self._hit_flash_timer - elapsed_time)
        attack_profile = self._attack_profile(self.attack_type)
        if (
            attack_profile is not None
            and self.attack_started_at is not None
            and self._attack_elapsed >= attack_profile.duration
        ):
            self.attack_type = None
            self.attack_started_at = None
            self._attack_elapsed = 0.0
            self._attack_last_updated_at = None
            self._attack_hit = False
            self._clear_laser_projectile()
        if self.is_jump_active(current_time):
            return
        if self.attack_type is not None:
            return
        if self.is_guarding():
            return
        if self.crouch_key in self.pressed_keys:
            return
        direction = int(self.forward_key in self.pressed_keys) - int(
            self.backward_key in self.pressed_keys
        )
        self.x += (
            direction
            * self.forward_direction
            * _PLAYER_MOVE_SPEED
            * self.speed_multiplier(current_time)
            * elapsed_time
        )
        self.x = max(self.x_min, min(self.x, self.x_max))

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

    def draw(self, current_time, camera_offset=0, camera_y_offset=0):
        if self.character == "batman":
            self._draw_batman_idle(
                current_time,
                camera_offset,
                camera_y_offset,
            )
            return
        if self.character != "superman" or self.animations is None:
            return

        center_y = self.animations.grounded_center_y(
            self.ground_y,
            _PLAYER_HEIGHT,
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
            if self.attack_type == "laser":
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
            _PLAYER_HEIGHT,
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

    def _draw_batman_idle(
        self,
        current_time,
        camera_offset,
        camera_y_offset,
    ):
        frame_height = self.idle_image.h
        frame_width = frame_height
        frame_index = (
            int(current_time * _BATMAN_IDLE_FRAME_RATE)
            % self._idle_frame_count
        )
        draw_height = round(
            _PLAYER_HEIGHT
            * _SUPERMAN_IDLE_VISIBLE_HEIGHT_PIXELS
            / _BATMAN_IDLE_VISIBLE_HEIGHT_PIXELS
            * _BATMAN_REFERENCE_HEIGHT_CM
            / _SUPERMAN_REFERENCE_HEIGHT_CM
        )
        draw_width = frame_width * draw_height // frame_height
        center_y = (
            self.ground_y
            + draw_height / 2
            - _BATMAN_IDLE_FOOT_OFFSET_PIXELS
            * draw_height
            / frame_height
            - camera_y_offset
        )
        draw_args = (
            frame_index * frame_width,
            0,
            frame_width,
            frame_height,
        )
        draw_position = (
            int(self.x - camera_offset),
            center_y,
            draw_width,
            draw_height,
        )
        if self.flip_horizontal:
            self.idle_image.clip_composite_draw(
                *draw_args,
                0,
                "h",
                *draw_position,
            )
        else:
            self.idle_image.clip_draw(
                *draw_args,
                *draw_position,
            )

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