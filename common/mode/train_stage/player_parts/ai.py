from types import SimpleNamespace

from pico2d import SDL_KEYDOWN, SDL_KEYUP

from mode.train_stage.characters.superman import ATTACKS, SPECIAL_ATTACKS


_DECISION_INTERVAL = 0.12
_MOBILITY_INTERVAL = 2.4
_MOBILITY_HOLD_DURATION = 0.3
_DEFENSE_ACTIONS = ("guard", "jump", "crouch")


class OpponentAI:
    def __init__(self):
        self._next_decision_at = 0.0
        self._next_attack_at = 0.0
        self._held_keys = set()
        self._defending_against = None
        self._defense_action = None
        self._defense_index = 0
        self._melee_attack_index = 0
        self._mobility_action_index = 0
        self._next_mobility_at = 0.0
        self._mobility_key = None
        self._mobility_ends_at = 0.0

    def update(self, player, target, current_time):
        if current_time < self._next_decision_at:
            return
        self._next_decision_at = current_time + _DECISION_INTERVAL

        if player.health <= 0 or target.health <= 0:
            self._release_all(player, current_time)
            return

        desired_keys = set()
        distance = max(
            0.0,
            (target.x - player.x) * player.forward_direction,
        )
        target_attack = target.attack_type
        target_attack_started_at = target.attack_started_at
        target_profile = target._attack_profile(target_attack)
        threatened = (
            target_profile is not None
            and distance <= target_profile.range + 100
        )

        if threatened and target_attack_started_at is not None:
            if target_attack_started_at != self._defending_against:
                self._defending_against = target_attack_started_at
                self._defense_action = _DEFENSE_ACTIONS[
                    self._defense_index % len(_DEFENSE_ACTIONS)
                ]
                self._defense_index += 1
                if self._defense_action == "jump":
                    self._tap(player, player.jump_key, current_time)
            if self._defense_action == "guard":
                desired_keys.add(player.guard_key)
            elif self._defense_action == "crouch":
                desired_keys.add(player.crouch_key)
        else:
            self._defending_against = None
            self._defense_action = None

        if player.attack_type is None and not desired_keys:
            if distance <= ATTACKS["heavy"].range:
                used_mobility = self._choose_mobility(
                    player,
                    current_time,
                    desired_keys,
                )
                attack_key = (
                    None
                    if used_mobility
                    else self._choose_attack_key(
                        player,
                        distance,
                        current_time,
                    )
                )
            else:
                attack_key = self._choose_attack_key(
                    player,
                    distance,
                    current_time,
                )
            if attack_key is not None:
                self._tap(player, attack_key, current_time)
                profile = player._attack_profile(player.attack_type)
                self._next_attack_at = current_time + max(
                    0.3,
                    profile.duration if profile is not None else 0.3,
                )
                self._mobility_key = None
                self._mobility_ends_at = 0.0
            elif distance > ATTACKS["heavy"].range:
                desired_keys.add(player.forward_key)

        self._sync_keys(player, desired_keys, current_time)

    def _choose_attack_key(self, player, distance, current_time):
        if (
            player.attack_type is not None
            or current_time < self._next_attack_at
        ):
            return None

        if player.character == "batman":
            for attack_type in player.special_attack_names:
                profile = player._attack_profile(attack_type)
                if (
                    profile is not None
                    and distance <= profile.range
                    and player.get_special_cooldown_remaining(
                        attack_type,
                        current_time,
                    ) == 0
                ):
                    return player.special_attack_key(attack_type)
            if distance <= ATTACKS["heavy"].range:
                return player.heavy_attack_key
            if distance <= ATTACKS["light"].range:
                return player.light_attack_key
            return None

        if (
            distance <= SPECIAL_ATTACKS["fly"].range
            and player.get_special_cooldown_remaining(
                "fly",
                current_time,
            ) == 0
        ):
            return player.special_attack_keys["fly"]
        if (
            distance > SPECIAL_ATTACKS["wind"].range
            and distance <= SPECIAL_ATTACKS["laser"].range
            and player.get_special_cooldown_remaining(
                "laser",
                current_time,
            ) == 0
        ):
            return player.special_attack_keys["laser"]
        if (
            distance <= SPECIAL_ATTACKS["wind"].range
            and player.get_special_cooldown_remaining(
                "wind",
                current_time,
            ) == 0
        ):
            return player.special_attack_keys["wind"]
        if distance <= ATTACKS["heavy"].range:
            if distance <= ATTACKS["light"].range:
                attack_keys = (
                    player.heavy_attack_key,
                    player.light_attack_key,
                )
                attack_key = attack_keys[
                    self._melee_attack_index % len(attack_keys)
                ]
                self._melee_attack_index += 1
                return attack_key
            return player.heavy_attack_key
        return None

    def _choose_mobility(
        self,
        player,
        current_time,
        desired_keys,
    ):
        if self._mobility_key is not None:
            if current_time < self._mobility_ends_at:
                desired_keys.add(self._mobility_key)
                return True
            self._mobility_key = None

        if current_time < self._next_mobility_at:
            return False

        action = _DEFENSE_ACTIONS[
            self._mobility_action_index % len(_DEFENSE_ACTIONS)
        ]
        self._mobility_action_index += 1
        self._next_mobility_at = current_time + _MOBILITY_INTERVAL
        if action == "jump":
            self._tap(player, player.jump_key, current_time)
            return True
        else:
            self._mobility_key = (
                player.guard_key
                if action == "guard"
                else player.crouch_key
            )
            self._mobility_ends_at = (
                current_time + _MOBILITY_HOLD_DURATION
            )
            desired_keys.add(self._mobility_key)
            return True

    def _tap(self, player, key, current_time):
        if key is None:
            return
        player.handle_event(
            SimpleNamespace(type=SDL_KEYDOWN, key=key),
            current_time,
        )
        player.handle_event(
            SimpleNamespace(type=SDL_KEYUP, key=key),
            current_time,
        )

    def _sync_keys(self, player, desired_keys, current_time):
        for key in self._held_keys - desired_keys:
            player.handle_event(
                SimpleNamespace(type=SDL_KEYUP, key=key),
                current_time,
            )
        for key in desired_keys - self._held_keys:
            player.handle_event(
                SimpleNamespace(type=SDL_KEYDOWN, key=key),
                current_time,
            )
        self._held_keys = desired_keys

    def _release_all(self, player, current_time):
        self._sync_keys(player, set(), current_time)
