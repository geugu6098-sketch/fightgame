from pico2d import SDL_KEYDOWN, SDL_KEYUP

import game_config
from mode.train_stage.combat import (
    ATTACKS,
    GUARD_DAMAGE_MULTIPLIER,
    MAX_HEALTH,
)


_PLAYER_HEIGHT = round(400 * game_config.SCREEN_SCALE)
_PLAYER_MOVE_SPEED = round(240 * game_config.SCREEN_SCALE)
_PLAYER_X_MIN = round(150 * game_config.SCREEN_SCALE)
_HIT_FLASH_DURATION = 0.15  # seconds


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
        self.forward_direction = forward_direction
        self.animations = animations
        self.ground_y = ground_y
        self.x_min = _PLAYER_X_MIN
        self.x_max = world_width - _PLAYER_X_MIN
        self.flip_horizontal = flip_horizontal
        self.pressed_keys = set()
        self.jump_started_at = None
        self.crouch_started_at = None
        self.guard_started_at = None
        self.attack_type = None
        self.attack_started_at = None
        self._attack_hit = False
        self.hit_started_at = None
        self.ko_started_at = None
        self.health = MAX_HEALTH
        self._hit_flash_timer = 0.0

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
            animation_name = ATTACKS[self.attack_type].animation_name
            if self.animations.has_animation(animation_name):
                frame_index = self.animations.frame_index(
                    animation_name,
                    self.attack_started_at,
                    current_time,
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
        elif self.animations.is_jump_active(
            self.jump_started_at, current_time
        ):
            animation_name = "jump"
            frame_index = self.animations.jump_frame_index(
                self.jump_started_at, current_time
            )
            return animation_name, frame_index
        elif self.crouch_key in self.pressed_keys:
            animation_name = "crouch"
            frame_index = self.animations.frame_index(
                animation_name,
                self.crouch_started_at,
                current_time,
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
                current_time,
            )
            return animation_name, frame_index
        elif self.backward_key in self.pressed_keys and (
            self.forward_key not in self.pressed_keys
        ):
            animation_name = "backward"
            frame_index = self.animations.frame_index(
                animation_name,
                0.0,
                current_time,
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
        ) + self.animations.jump_offset(
            self.jump_started_at,
            current_time,
        )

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

        animation_name = ATTACKS[self.attack_type].animation_name
        if not self.animations.has_animation(animation_name):
            return []

        frame_index = self.animations.frame_index(
            animation_name,
            self.attack_started_at,
            current_time,
            hold_last_frame=True,
        )

        hitboxes = self.animations.get_hitboxes(animation_name, frame_index)
        if not hitboxes:
            return []

        # Convert to world coordinates
        center_y = self.animations.grounded_center_y(
            self.ground_y,
            _PLAYER_HEIGHT,
        ) + self.animations.jump_offset(
            self.jump_started_at,
            current_time,
        )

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
        ):
            is_new_press = event.key not in self.pressed_keys
            self.pressed_keys.add(event.key)
            if not is_new_press:
                return
            if event.key == self.crouch_key:
                self.crouch_started_at = current_time
            elif event.key == self.guard_key:
                self.guard_started_at = current_time
            elif event.key == self.light_attack_key:
                self.start_attack("light", current_time)
            elif event.key == self.heavy_attack_key:
                self.start_attack("heavy", current_time)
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
            if event.key == self.guard_key:
                self.guard_started_at = None

    def start_attack(self, attack_type, current_time):
        if (
            self.character != "superman"
            or self.animations is None
            or self.health <= 0
            or self.attack_type is not None
            or self.guard_key in self.pressed_keys
            or self.crouch_key in self.pressed_keys
            or self.animations.is_jump_active(
                self.jump_started_at,
                current_time,
            )
        ):
            return
        self.attack_type = attack_type
        self.attack_started_at = current_time
        self._attack_hit = False

    def attack_hit_window(self, current_time):
        if (
            self.health <= 0
            or self.attack_type is None
            or self.attack_started_at is None
        ):
            return None
        profile = ATTACKS[self.attack_type]
        elapsed = current_time - self.attack_started_at
        if (
            not self._attack_hit
            and profile.startup <= elapsed < profile.startup + profile.active
        ):
            return profile
        return None

    def mark_attack_hit(self):
        self._attack_hit = True

    def is_guarding(self):
        return (
            self.guard_key is not None
            and self.guard_key in self.pressed_keys
            and self.attack_type is None
            and self.animations is not None
        )

    def take_damage(self, damage, current_time):
        if self.health <= 0:
            return 0
        if self.is_guarding():
            damage = max(1, round(damage * GUARD_DAMAGE_MULTIPLIER))
        applied_damage = min(self.health, damage)
        self.health -= applied_damage
        if applied_damage > 0:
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
            self.hit_started_at = None
            self.jump_started_at = None
            self.crouch_started_at = None
            self.guard_started_at = None
            self._hit_flash_timer = 0.0
        return applied_damage

    def update(self, elapsed_time, current_time):
        if self.character != "superman" or self.animations is None:
            return
        if self.health <= 0:
            return
        if self._hit_flash_timer > 0:
            self._hit_flash_timer = max(0.0, self._hit_flash_timer - elapsed_time)
        if (
            self.attack_type is not None
            and self.attack_started_at is not None
            and current_time - self.attack_started_at
            >= ATTACKS[self.attack_type].duration
        ):
            self.attack_type = None
            self.attack_started_at = None
            self._attack_hit = False
        if self.animations.is_jump_active(self.jump_started_at, current_time):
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
            * elapsed_time
        )
        self.x = max(self.x_min, min(self.x, self.x_max))

    def draw(self, current_time, camera_offset=0, camera_y_offset=0):
        if self.character != "superman" or self.animations is None:
            return

        center_y = self.animations.grounded_center_y(
            self.ground_y,
            _PLAYER_HEIGHT,
        ) + self.animations.jump_offset(
            self.jump_started_at,
            current_time,
        ) - camera_y_offset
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
            animation_name = ATTACKS[self.attack_type].animation_name
            if self.animations.has_animation(animation_name):
                frame_index = self.animations.frame_index(
                    animation_name,
                    self.attack_started_at,
                    current_time,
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
        elif self.animations.is_jump_active(
            self.jump_started_at, current_time
        ):
            animation_name = "jump"
            frame_index = self.animations.jump_frame_index(
                self.jump_started_at, current_time
            )
        elif self.crouch_key in self.pressed_keys:
            animation_name = "crouch"
            frame_index = self.animations.frame_index(
                animation_name,
                self.crouch_started_at,
                current_time,
                hold_last_frame=True,
            )
        elif self.forward_key in self.pressed_keys and (
            self.backward_key not in self.pressed_keys
        ):
            animation_name = "forward"
            frame_index = self.animations.frame_index(
                animation_name,
                0.0,
                current_time,
            )
        elif self.backward_key in self.pressed_keys and (
            self.forward_key not in self.pressed_keys
        ):
            animation_name = "backward"
            frame_index = self.animations.frame_index(
                animation_name,
                0.0,
                current_time,
                reverse=True,
            )
        else:
            animation_name = "idle"
            frame_index = None

        if not self.animations.has_animation(animation_name):
            animation_name = "idle"
            frame_index = None

        # Calculate hit flash color modulation
        if self._hit_flash_timer > 0:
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

    def is_hit_reaction_active(self, current_time):
        return (
            self.hit_started_at is not None
            and self.animations is not None
            and self.animations.has_animation("attacked")
            and 0
            <= current_time - self.hit_started_at
            < self.animations.animation_duration("attacked")
        )