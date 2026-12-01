from dataclasses import dataclass
from typing import Any, Optional

from pico2d import load_image

import game_config
from game_balance import BALANCE
import menu_ui


_OBJECT_DEFINITIONS = (
    (
        "Electronic_display_board.png",
        "전자기기",
        "electronic_display_board",
        "shock",
        210,
        64,
        48,
        2.0,
        160,
    ),
    (
        "Explanatory_panel.png",
        "설명판",
        "explanatory_panel",
        None,
        460,
        64,
        48,
        2.0,
        0,
    ),
    ("glass.png", "유리 파편", "glass", "bleed", 1180, 64, 48, 2.8, 0),
    ("water_tank.png", "물탱크", "water_tank", None, 1440, 96, 64, 2.6, 0),
)
_OBJECT_DAMAGE = BALANCE["objects"]["metropolis"]
_INTERACTION_DISTANCE = 190 * game_config.SCREEN_SCALE
_THROW_SPEED = 1000 * game_config.SCREEN_SCALE
_THROW_LAUNCH_HEIGHT = 100 * game_config.SCREEN_SCALE
_THROW_LAUNCH_VELOCITY = 300 * game_config.SCREEN_SCALE
_THROW_GRAVITY = 450 * game_config.SCREEN_SCALE
_THROW_ANIMATION_FPS = 12


@dataclass
class MetropolisObject:
    name: str
    damage: int
    status_effect: Optional[str]
    x: float
    frame_width: int
    frame_height: int
    size_multiplier: float
    vertical_offset: float
    image: Any
    available: bool = True


@dataclass
class ThrownObject:
    stage_object: MetropolisObject
    opponent: Any
    x: float
    y: float
    previous_x: float
    previous_y: float
    velocity_x: float
    velocity_y: float
    started_at: float
    updated_at: float


class MetropolisObjects:
    def __init__(self, stage_scale, ground_y, world_width):
        self.stage_scale = stage_scale
        self.ground_y = ground_y
        self.world_width = world_width
        self.objects = []
        self.projectiles = []
        object_directory = game_config.RESOURCE_DIR / "stage" / "Metropolis"
        for (
            filename,
            name,
            damage_key,
            status_effect,
            source_x,
            frame_width,
            frame_height,
            size_multiplier,
            vertical_offset,
        ) in _OBJECT_DEFINITIONS:
            image = load_image(str(object_directory / filename))
            if (
                image.h != frame_height
                or image.w % frame_width != 0
            ):
                raise RuntimeError(
                    "Metropolis object sprite sheet has invalid dimensions: "
                    "{}".format(filename)
                )
            self.objects.append(
                MetropolisObject(
                    name,
                    _OBJECT_DAMAGE[damage_key],
                    status_effect,
                    source_x * stage_scale,
                    frame_width,
                    frame_height,
                    size_multiplier,
                    vertical_offset * stage_scale,
                    image,
                )
            )
        self.prompt_font = menu_ui.load_ui_font(
            round(18 * game_config.SCREEN_SCALE)
        )

    def try_throw(self, player, opponent, current_time):
        if (
            player.health <= 0
            or opponent.health <= 0
            or player.is_stunned(current_time)
        ):
            return False
        stage_object = self._nearest_available_object(player)
        if stage_object is None:
            return False

        stage_object.available = False
        direction = player.forward_direction
        self.projectiles.append(
            ThrownObject(
                stage_object,
                opponent,
                player.x + direction * 45 * game_config.SCREEN_SCALE,
                self.ground_y + _THROW_LAUNCH_HEIGHT,
                player.x,
                self.ground_y + _THROW_LAUNCH_HEIGHT,
                direction * _THROW_SPEED,
                _THROW_LAUNCH_VELOCITY,
                current_time,
                current_time,
            )
        )
        return True

    def _nearest_available_object(self, player):
        nearby_objects = (
            stage_object
            for stage_object in self.objects
            if stage_object.available
            and abs(stage_object.x - player.x) <= _INTERACTION_DISTANCE
        )
        return min(
            nearby_objects,
            key=lambda item: abs(item.x - player.x),
            default=None,
        )

    def update(self, current_time):
        remaining_projectiles = []
        for projectile in self.projectiles:
            elapsed = max(0.0, current_time - projectile.updated_at)
            projectile.previous_x = projectile.x
            projectile.previous_y = projectile.y
            projectile.x += projectile.velocity_x * elapsed
            projectile.y += projectile.velocity_y * elapsed
            projectile.velocity_y -= _THROW_GRAVITY * elapsed
            projectile.updated_at = current_time

            object_half_width = (
                projectile.stage_object.frame_width
                * self.stage_scale
                * projectile.stage_object.size_multiplier
                / 2
            )
            object_half_height = (
                projectile.stage_object.frame_height
                * self.stage_scale
                * projectile.stage_object.size_multiplier
                / 2
            )
            if self._projectile_hits(
                projectile,
                projectile.opponent,
                object_half_width,
                object_half_height,
            ):
                stage_object = projectile.stage_object
                projectile.opponent.take_damage(
                    stage_object.damage,
                    current_time,
                )
                if stage_object.status_effect is not None:
                    projectile.opponent.apply_status(
                        stage_object.status_effect,
                        current_time,
                    )
                continue

            if (
                projectile.x < -object_half_width
                or projectile.x > self.world_width + object_half_width
                or projectile.y <= self.ground_y
            ):
                continue
            remaining_projectiles.append(projectile)
        self.projectiles = remaining_projectiles

    def _projectile_hits(
        self,
        projectile,
        opponent,
        half_width,
        half_height,
    ):
        left = min(projectile.previous_x, projectile.x) - half_width
        right = max(projectile.previous_x, projectile.x) + half_width
        if not left <= opponent.x <= right:
            return False

        movement = projectile.x - projectile.previous_x
        progress = (
            (opponent.x - projectile.previous_x) / movement
            if movement
            else 0.0
        )
        progress = max(0.0, min(progress, 1.0))
        projectile_y = projectile.previous_y + (
            projectile.y - projectile.previous_y
        ) * progress

        hurtboxes = opponent.get_hurtboxes(projectile.updated_at)
        return any(
            hurtbox["bottom"] - half_height
            <= projectile_y
            <= hurtbox["top"] + half_height
            for hurtbox in hurtboxes
        )

    def draw_objects(self, camera_offset, camera_y_offset, camera_zoom):
        for stage_object in self.objects:
            if not stage_object.available:
                continue
            draw_width = round(
                stage_object.frame_width
                * self.stage_scale
                * stage_object.size_multiplier
                * camera_zoom
            )
            draw_height = round(
                stage_object.frame_height
                * self.stage_scale
                * stage_object.size_multiplier
                * camera_zoom
            )
            world_draw_height = (
                stage_object.frame_height
                * self.stage_scale
                * stage_object.size_multiplier
            )
            stage_object.image.clip_draw(
                0,
                0,
                stage_object.frame_width,
                stage_object.frame_height,
                (stage_object.x - camera_offset) * camera_zoom,
                (
                    self.ground_y
                    + stage_object.vertical_offset
                    + world_draw_height / 2
                    - camera_y_offset
                )
                * camera_zoom,
                draw_width,
                draw_height,
            )

    def draw_projectiles(self, camera_offset, camera_y_offset, camera_zoom):
        for projectile in self.projectiles:
            stage_object = projectile.stage_object
            frame_count = stage_object.image.w // stage_object.frame_width
            frame = (
                int(
                    (projectile.updated_at - projectile.started_at)
                    * _THROW_ANIMATION_FPS
                )
                % frame_count
            )
            stage_object.image.clip_draw(
                frame * stage_object.frame_width,
                0,
                stage_object.frame_width,
                stage_object.frame_height,
                (projectile.x - camera_offset) * camera_zoom,
                (projectile.y - camera_y_offset) * camera_zoom,
                round(
                    stage_object.frame_width
                    * self.stage_scale
                    * stage_object.size_multiplier
                    * camera_zoom
                ),
                round(
                    stage_object.frame_height
                    * self.stage_scale
                    * stage_object.size_multiplier
                    * camera_zoom
                ),
            )

    def draw_prompts(
        self,
        players,
        keys,
        camera_offset,
        camera_y_offset,
        camera_zoom,
    ):
        for player, key in zip(players, keys):
            nearby_object = self._nearest_available_object(player)
            if nearby_object is None:
                continue
            center_x = (nearby_object.x - camera_offset) * camera_zoom
            center_y = (
                self.ground_y
                + nearby_object.vertical_offset
                + (
                    nearby_object.frame_height
                    * self.stage_scale
                    * nearby_object.size_multiplier
                    / 2
                    + 28 * game_config.SCREEN_SCALE
                )
                - camera_y_offset
            ) * camera_zoom
            self.prompt_font.draw(
                center_x - 48 * game_config.SCREEN_SCALE * camera_zoom,
                center_y,
                "{} : 던지기".format(key),
                (255, 255, 255),
            )
