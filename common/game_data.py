import json
from pathlib import Path


_CONFIG_DIRECTORY = Path(__file__).with_name("config")


def _load_config(filename):
    config_path = _CONFIG_DIRECTORY / filename
    with config_path.open(encoding="utf-8") as config_file:
        return json.load(config_file)


COMBAT = _load_config("combat.json")
STATUS_EFFECTS = _load_config("status_effects.json")
STAGE_OBJECTS = _load_config("stage_objects.json")
STAGE_LAYOUT = _load_config("stages.json")
CHARACTER_LAYOUT = _load_config("character_layout.json")
UI_LAYOUT = _load_config("ui_layout.json")
