from mode.train_stage.player_parts.constants import (
    _HIT_FLASH_DURATION,
)
from game_balance import BALANCE


GUARD_DAMAGE_MULTIPLIER = BALANCE["guard_damage_multiplier"]
_BURN = BALANCE["statuses"]["burn"]
_FREEZE = BALANCE["statuses"]["freeze"]
_SHOCK = BALANCE["statuses"]["shock"]
_BLEED = BALANCE["statuses"]["bleed"]
BURN_DAMAGE_PER_SECOND = _BURN["damage_per_second"]
BURN_DURATION = _BURN["duration"]
BURN_ATTACK_DAMAGE_MULTIPLIER = _BURN["attack_damage_multiplier"]
FREEZE_SPEED_MULTIPLIER = _FREEZE["speed_multiplier"]
SHOCK_STUN_CYCLE = _SHOCK["stun_cycle"]
SHOCK_STUN_DURATION = _SHOCK["stun_duration"]
BLEED_DAMAGE_PER_SECOND = _BLEED["damage_per_second"]
STATUS_DURATIONS = {
    status: values["duration"]
    for status, values in BALANCE["statuses"].items()
}


class StatusEffectsMixin:
    def take_damage(self, damage, current_time, show_hit_feedback=True):
        if self.health <= 0:
            return 0
        is_guarding = self.is_guarding()
        if is_guarding:
            damage = max(1, round(damage * GUARD_DAMAGE_MULTIPLIER))
        applied_damage = min(self.health, damage)
        self.health -= applied_damage
        if applied_damage > 0 and show_hit_feedback:
            if is_guarding:
                self._hit_flash_timer = 0.0
                self.hit_started_at = None
            else:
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
            self._clear_batring_projectile()
            self._clear_hook_projectile()
            self._clear_batmobile()
            self.clear_hook_pull()
            self._clear_burn()
            self._active_statuses.clear()
            self._bleed_ends_at = None
            self._bleed_next_damage_at = None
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
        if self.health <= 0 or self.is_guarding():
            return
        self.apply_status("burn", current_time)
        self._burn_started_at = current_time
        self._burn_ends_at = current_time + BURN_DURATION
        self._burn_next_damage_at = current_time + 1.0

    def apply_status(self, status, current_time):
        if status not in STATUS_DURATIONS:
            raise ValueError("Unknown status effect: {}".format(status))
        if self.health <= 0 or self.is_guarding():
            return
        duration = STATUS_DURATIONS[status]
        self._active_statuses[status] = (
            current_time,
            current_time + duration,
            self._status_sequence,
        )
        if status == "bleed":
            self._bleed_ends_at = current_time + duration
            self._bleed_next_damage_at = current_time + 1.0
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

    def is_stunned(self, current_time):
        shock = self._active_statuses.get("shock")
        if shock is None or not self.is_status_active("shock", current_time):
            return False
        elapsed = max(0.0, current_time - shock[0])
        return elapsed % SHOCK_STUN_CYCLE < SHOCK_STUN_DURATION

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

    def _update_bleed(self, current_time):
        if (
            self._bleed_ends_at is None
            or self._bleed_next_damage_at is None
        ):
            return
        while (
            self._bleed_next_damage_at <= current_time
            and self._bleed_next_damage_at <= self._bleed_ends_at
        ):
            self._bleed_next_damage_at += 1.0
            self.take_damage(
                BLEED_DAMAGE_PER_SECOND,
                current_time,
                show_hit_feedback=False,
            )
            if self.health <= 0:
                return
        if current_time >= self._bleed_ends_at:
            self._active_statuses.pop("bleed", None)
            self._bleed_ends_at = None
            self._bleed_next_damage_at = None
