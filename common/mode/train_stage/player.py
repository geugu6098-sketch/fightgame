from mode.train_stage.characters.batman import (
    SPECIAL_ATTACKS as BATMAN_SPECIAL_ATTACKS,
)
from mode.train_stage.characters.superman import SPECIAL_ATTACKS
from mode.train_stage.combat import MAX_HEALTH
from mode.train_stage.player_parts.combat import CombatMixin
from mode.train_stage.player_parts.constants import (
    _JUMP_HEAD_CLEARANCE,
    _PLAYER_MOVE_SPEED,
    _PLAYER_X_MIN,
)
from mode.train_stage.player_parts.movement import MovementMixin
from mode.train_stage.player_parts.projectiles import ProjectileMixin
from mode.train_stage.player_parts.rendering import RenderingMixin
from mode.train_stage.player_parts.status_effects import StatusEffectsMixin


_JUMP_MOVE_SPEED_MULTIPLIER = 2.4


class Player(
    MovementMixin,
    CombatMixin,
    ProjectileMixin,
    StatusEffectsMixin,
    RenderingMixin,
):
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
        if character == "batman" and animations is None:
            raise ValueError("Batman requires an animation set.")
        self.jump_height = self._draw_height() + _JUMP_HEAD_CLEARANCE
        self.ground_y = ground_y
        self.x_min = _PLAYER_X_MIN
        self.x_max = world_width - _PLAYER_X_MIN
        self.world_width = world_width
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
            attack_name: 0.0
            for attack_name in (
                set(SPECIAL_ATTACKS) | set(BATMAN_SPECIAL_ATTACKS)
            )
        }
        self._laser_projectile_x = None
        self._laser_projectile_previous_x = None
        self._laser_projectile_updated_at = None
        self._laser_projectile_started_at = None
        self._laser_projectile_launched = False
        self._batring_x = None
        self._batring_previous_x = None
        self._batring_updated_at = None
        self._batring_started_at = None
        self._batring_launched = False
        self._batring_range_exhausted = False
        self._hook_projectile_x = None
        self._hook_projectile_previous_x = None
        self._hook_projectile_updated_at = None
        self._hook_projectile_started_at = None
        self._hook_projectile_launched = False
        self._hook_projectile_range_exhausted = False
        self._hook_pull_source = None
        self._hook_pull_separation = 0.0
        self._hook_pull_speed = 0.0
        self._batmobile_x = None
        self._batmobile_previous_x = None
        self._batmobile_updated_at = None
        self._batmobile_launched = False
        self.hit_started_at = None
        self.ko_started_at = None
        self._burn_started_at = None
        self._burn_ends_at = None
        self._burn_next_damage_at = None
        self._bleed_ends_at = None
        self._bleed_next_damage_at = None
        self._active_statuses = {}
        self._status_sequence = 0
        self.health = MAX_HEALTH
        self._hit_flash_timer = 0.0

    def update(self, elapsed_time, current_time):
        if self.animations is None:
            return
        if self.health <= 0:
            return
        self._update_statuses(current_time)
        self._update_burn(current_time)
        self._update_bleed(current_time)
        if self.health <= 0:
            return
        if self.is_stunned(current_time):
            for attribute in (
                "_attack_last_updated_at",
                "_jump_last_updated_at",
                "_crouch_last_updated_at",
            ):
                if getattr(self, attribute) is not None:
                    setattr(self, attribute, current_time)
            self._movement_animation_elapsed = 0.0
            return
        self._advance_jump(current_time)
        self._advance_crouch(current_time)
        self._advance_attack(current_time)
        if self._hit_flash_timer > 0:
            self._hit_flash_timer = max(
                0.0,
                self._hit_flash_timer - elapsed_time,
            )
        if self._advance_hook_pull(elapsed_time):
            self._movement_animation_elapsed = 0.0
            return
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
            self._clear_batring_projectile()
            self._clear_hook_projectile()
            self._clear_batmobile()
        if self.attack_type is not None:
            self._movement_animation_elapsed = 0.0
            return
        if self.is_guarding():
            self._movement_animation_elapsed = 0.0
            return
        if self.crouch_key in self.pressed_keys:
            self._movement_animation_elapsed = 0.0
            return
        direction = int(self.forward_key in self.pressed_keys) - int(
            self.backward_key in self.pressed_keys
        )
        if direction == 0:
            self._movement_animation_elapsed = 0.0
            return
        jump_speed_multiplier = (
            _JUMP_MOVE_SPEED_MULTIPLIER
            if self.jump_offset(current_time) > 0
            else 1.0
        )
        previous_x = self.x
        self.x += (
            direction
            * self.forward_direction
            * _PLAYER_MOVE_SPEED
            * jump_speed_multiplier
            * self.speed_multiplier(current_time)
            * elapsed_time
        )
        self.x = max(self.x_min, min(self.x, self.x_max))
        if self.x == previous_x:
            self._movement_animation_elapsed = 0.0
        else:
            self._movement_animation_elapsed += (
                max(0.0, elapsed_time)
                * self.speed_multiplier(current_time)
            )

    def face_opponent(self, opponent_x):
        if opponent_x == self.x:
            return
        direction = 1 if opponent_x > self.x else -1
        if direction == self.forward_direction:
            return
        self.forward_key, self.backward_key = (
            self.backward_key,
            self.forward_key,
        )
        self.forward_direction = direction
        self.flip_horizontal = direction < 0
