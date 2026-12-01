import json
from pathlib import Path


_BALANCE_PATH = Path(__file__).with_name("game_balance.json")

with _BALANCE_PATH.open(encoding="utf-8") as balance_file:
    BALANCE = json.load(balance_file)
