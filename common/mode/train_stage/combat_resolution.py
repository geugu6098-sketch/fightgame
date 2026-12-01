import game_config
from mode.train_stage.characters.superman import SPECIAL_ATTACKS
from mode.train_stage.pixel_collision import (
    pixel_collision_contact_distance,
    pixel_collision_penetration,
)
from mode.train_stage.player_parts.constants import (
    _BATMOBILE_DRAW_WIDTH,
    _PLAYER_COLLISION_DISTANCE,
)


def resolve_player_collision(players, previous_positions, current_time):
    penetration = pixel_collision_penetration(
        players[0],
        players[1],
        current_time,
    )
    if penetration <= 0:
        return

    left_player, right_player = sorted(
        players,
        key=lambda player: player.x,
    )
    left_index = players.index(left_player)
    right_index = players.index(right_player)
    left_movement = left_player.x - previous_positions[left_index]
    right_movement = right_player.x - previous_positions[right_index]
    if left_movement > 0 and right_movement < 0:
        left_correction = penetration / 2
        right_correction = penetration / 2
    elif left_movement > 0:
        left_correction = penetration
        right_correction = 0.0
    elif right_movement < 0:
        left_correction = 0.0
        right_correction = penetration
    else:
        left_correction = penetration / 2
        right_correction = penetration / 2
    left_player.x = max(
        left_player.x_min,
        left_player.x - left_correction,
    )
    right_player.x = min(
        right_player.x_max,
        right_player.x + right_correction,
    )


def _vertical_overlap(rect1, rect2):
    return (
        rect1["top"] > rect2["bottom"]
        and rect1["bottom"] < rect2["top"]
    )


def _horizontal_overlap(rect1, rect2):
    return (
        rect1["right"] > rect2["left"]
        and rect1["left"] < rect2["right"]
    )


def move_fly_attacks(players, elapsed_time, current_time):
    profile = SPECIAL_ATTACKS["fly"]
    for attacker, defender in (
        (players[0], players[1]),
        (players[1], players[0]),
    ):
        if (
            attacker.attack_type != "fly"
            or attacker._attack_hit
            or attacker.health <= 0
            or defender.health <= 0
        ):
            continue
        distance = (
            defender.x - attacker.x
        ) * attacker.forward_direction
        travel_distance = max(
            0.0,
            distance - _PLAYER_COLLISION_DISTANCE,
        )
        movement = min(
            travel_distance,
            profile.movement_speed
            * attacker.speed_multiplier(current_time)
            * elapsed_time,
        )
        attacker.x += attacker.forward_direction * movement


def resolve_attacks(players, current_time):
    player1, player2 = players
    for attacker, defender in (
        (player1, player2),
        (player2, player1),
    ):
        attack = attacker.attack_hit_window(current_time)
        if attack is None:
            continue

        if attacker.attack_type == "batmobile":
            if attacker.batmobile_projectile_reached(
                defender.x,
                _PLAYER_COLLISION_DISTANCE / 2
                + _BATMOBILE_DRAW_WIDTH / 2,
            ):
                defender.take_damage(attack.damage, current_time)
                attacker.mark_attack_hit()
            continue

        if attacker.attack_type == "batring":
            projectile_y = attacker.batring_projectile_y(current_time)
            projectile_radius = round(15 * game_config.SCREEN_SCALE)
            batring_hit = (
                attacker.batring_projectile_reached(
                    defender.x,
                    _PLAYER_COLLISION_DISTANCE / 2
                    + round(20 * game_config.SCREEN_SCALE),
                )
                and any(
                    hurtbox["bottom"] - projectile_radius
                    <= projectile_y
                    <= hurtbox["top"] + projectile_radius
                    for hurtbox in defender.get_hurtboxes(current_time)
                )
            )
            if batring_hit:
                defender.take_damage(
                    attacker.attack_damage(attack.damage, current_time),
                    current_time,
                )
                if attack.status_effect is not None:
                    defender.apply_status(attack.status_effect, current_time)
                attacker.mark_attack_hit()
            continue

        if attacker.attack_type == "hook":
            projectile_y = attacker.hook_projectile_y(current_time)
            projectile_radius = round(15 * game_config.SCREEN_SCALE)
            hook_hit = (
                attacker.hook_projectile_reached(
                    defender.x,
                    _PLAYER_COLLISION_DISTANCE / 2
                    + round(20 * game_config.SCREEN_SCALE),
                )
                and any(
                    hurtbox["bottom"] - projectile_radius
                    <= projectile_y
                    <= hurtbox["top"] + projectile_radius
                    for hurtbox in defender.get_hurtboxes(current_time)
                )
            )
            if hook_hit:
                defender.take_damage(
                    attacker.attack_damage(attack.damage, current_time),
                    current_time,
                )
                if not defender.is_guarding():
                    defender.start_hook_pull(
                        attacker,
                        _PLAYER_COLLISION_DISTANCE,
                        attack.pull_speed,
                    )
                attacker.mark_attack_hit()
            continue

        if attacker.attack_type == "laser":
            hurtboxes = defender.get_hurtboxes(current_time)
            beam_y = attacker.laser_beam_y(current_time)
            laser_hit = (
                not defender.is_crouching(current_time)
                and attacker.laser_projectile_reached(
                    defender.x,
                    _PLAYER_COLLISION_DISTANCE / 2,
                )
                and any(
                    hurtbox["bottom"] <= beam_y <= hurtbox["top"]
                    for hurtbox in hurtboxes
                )
            )
            if laser_hit:
                defender.take_damage(
                    attacker.attack_damage(attack.damage, current_time),
                    current_time,
                )
                defender.apply_burn(current_time)
                attacker.mark_attack_hit()
            continue

        distance = (
            defender.x - attacker.x
        ) * attacker.forward_direction
        pixel_contact_distance = pixel_collision_contact_distance(
            attacker,
            defender,
            current_time,
        )
        if pixel_contact_distance > 0:
            distance -= pixel_contact_distance - _PLAYER_COLLISION_DISTANCE
        if not 0 <= distance <= attack.range:
            continue

        hitboxes = attacker.get_hitboxes(current_time)
        hurtboxes = defender.get_hurtboxes(current_time)
        if not hitboxes or not hurtboxes:
            continue

        hit_occurred = False
        for hitbox in hitboxes:
            for hurtbox in hurtboxes:
                if (
                    _vertical_overlap(hitbox, hurtbox)
                    and (
                        attacker.attack_type != "wind"
                        or _horizontal_overlap(hitbox, hurtbox)
                    )
                ):
                    hit_occurred = True
                    break
            if hit_occurred:
                break

        if hit_occurred:
            if (
                attacker.attack_type in ("light", "heavy")
                and defender.is_crouching(current_time)
            ):
                continue
            applied_damage = defender.take_damage(
                attacker.attack_damage(attack.damage, current_time),
                current_time,
            )
            if attack.status_effect is not None:
                defender.apply_status(attack.status_effect, current_time)
            if (
                applied_damage > 0
                and attack.knockback_distance > 0
            ):
                defender.apply_knockback(
                    attack.knockback_distance,
                    attacker.forward_direction,
                )
            attacker.mark_attack_hit()
