from dataclasses import dataclass
from pathlib import Path

from game_data import STAGE_LAYOUT


@dataclass(frozen=True)
class StageDefinition:
    stage_id: str
    display_name: str
    image_path: Path
    floor_source_y: int


STAGES = tuple(
    StageDefinition(
        stage["id"],
        stage["display_name"],
        Path(stage["image_path"]),
        stage["floor_source_y"],
    )
    for stage in STAGE_LAYOUT["stages"]
)
GAMEPLAY_LAYOUT = STAGE_LAYOUT["gameplay"]

DEFAULT_STAGE_ID = STAGES[0].stage_id
STAGES_BY_ID = {stage.stage_id: stage for stage in STAGES}


def get_stage(stage_id):
    stage = STAGES_BY_ID.get(stage_id)
    if stage is None:
        raise ValueError("Unknown stage id: {}".format(stage_id))
    return stage
