"""Create only missing files; never replace existing kitchen data."""

from datetime import date, timedelta
from pathlib import Path
import json

root = Path("private")
root.mkdir(mode=0o700, exist_ok=True)
today = date.today()
for file, data in {
    "settings": dict(name="My Kitchen", host="127.0.0.1:5197"),
    "week": dict(
        rolling=True,
        zone="Europe/London",
        week=str(today - timedelta(days=today.weekday())),
        window=["17:45", "18:00"],
        days=[["", None] for _ in range(7)],
        stock={},
    ),
    "balances": dict(rev=1, sizes={}, offset={}, leftovers={}),
}.items():
    path = root / (file + ".json")
    if not path.exists():
        with path.open("x") as out:
            json.dump(data, out, indent=2)

from features import initialise

initialise()
