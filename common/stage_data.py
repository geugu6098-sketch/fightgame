from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class StageDefinition:
    stage_id: str
    display_name: str
    image_path: Path
    floor_source_y: int


STAGES = (
    StageDefinition(
        "train_stage",
        "트레이닝 룸",
        Path("stage") / "train_stage.png",
        438,
    ),
    StageDefinition(
        "metropolis",
        "메트로폴리스",
        Path("stage") / "Metropolis" / "Metropolis.png",
        610,
    ),
    StageDefinition(
        "arkham",
        "아캄 수용소",
        Path("stage") / "Arkham" / "Arkham.png",
        610,
    ),
)

DEFAULT_STAGE_ID = STAGES[0].stage_id
STAGES_BY_ID = {stage.stage_id: stage for stage in STAGES}


def get_stage(stage_id):
    stage = STAGES_BY_ID.get(stage_id)
    if stage is None:
        raise ValueError("Unknown stage id: {}".format(stage_id))
    return stage
