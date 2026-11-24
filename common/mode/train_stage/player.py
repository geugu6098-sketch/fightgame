from pico2d import SDL_KEYDOWN, SDL_KEYUP

from mode.train_stage.combat import (
    ATTACKS,
    GUARD_DAMAGE_MULTIPLIER,
    MAX_HEALTH,
)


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
        self.health = MAX_HEALTH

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

    def is_guarding(self, current_time):
        return (
            self.guard_key is not None
            and self.guard_key in self.pressed_keys
            and self.attack_type is None
            and self.animations is not None
            and not self.animations.is_jump_active(
                self.jump_started_at,
                current_time,
            )
        )

    def take_damage(self, damage, current_time):
        if self.health <= 0:
            return 0
        if self.is_guarding(current_time):
            damage = max(1, round(damage * GUARD_DAMAGE_MULTIPLIER))
        applied_damage = min(self.health, damage)
        self.health -= applied_damage
        if self.health == 0:
            self.pressed_keys.clear()
            self.attack_type = None
            self.attack_started_at = None
            self.jump_started_at = None
            self.crouch_started_at = None
            self.guard_started_at = None
        return applied_damage

    def update(self, elapsed_time, current_time):
        if self.character != "superman" or self.animations is None:
            return
        if self.health <= 0:
            return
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
        if self.is_guarding(current_time):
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
            animation_name = "idle"
            frame_index = None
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
        elif self.animations.is_jump_active(
            self.jump_started_at, current_time
        ):
            animation_name = "jump"
            frame_index = self.animations.jump_frame_index(
                self.jump_started_at, current_time
            )
        elif self.is_guarding(current_time):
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

        self.animations.draw(
            animation_name,
            int(self.x - camera_offset),
            center_y,
            _PLAYER_HEIGHT,
            flip_horizontal=self.flip_horizontal,
            frame_index=frame_index,
        )
