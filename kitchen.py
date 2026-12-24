"""Local dinner plan preview; no notifications or mutations."""

import json
from datetime import date, datetime, time, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

settings_path = Path(__file__).parent / "private/settings.json"
settings = json.loads(settings_path.read_text()) if settings_path.exists() else {}
kitchen_name = settings.get("name", "My Kitchen")


def starts(day, window, minutes, zone):
    return [
        (
            datetime.combine(day, time.fromisoformat(t), zone).astimezone(timezone.utc)
            - timedelta(minutes=minutes)
        ).astimezone(zone)
        for t in window
    ]


def preview(plan):
    for i, (meal, minutes) in enumerate(plan["days"]):
        day = date.fromisoformat(plan["week"]) + timedelta(days=i)
        when = (
            "—"
            if minutes is None
            else "estimated start "
            + "–".join(
                t.strftime("%d %b %H:%M")
                for t in starts(day, plan["window"], minutes, ZoneInfo(plan["zone"]))
            )
        )
        yield f"{day:%a %d}  {meal}  {when}"


if __name__ == "__main__":
    print(*preview(json.loads(Path("private/week.json").read_text())), sep="\n")


def week_plan(file, offset=0):
    base = json.loads(file.read_text())
    first = date.fromisoformat(base["week"])
    today = datetime.now(ZoneInfo(base["zone"])).date()
    monday = today - timedelta(days=today.weekday()) + timedelta(weeks=offset)
    if not base.get("rolling"):
        monday = first + timedelta(weeks=offset)
    selected = (
        file if monday == first else file.parent / ("plan-" + str(monday) + ".json")
    )
    p = (
        json.loads(selected.read_text())
        if selected.exists()
        else dict(base, week=str(monday), days=[["", None] for _ in range(7)], thaw={})
    )
    p.update(zone=base["zone"], window=base["window"])
    revision = (
        str(selected.stat().st_mtime_ns) if selected.exists() else "new:" + str(monday)
    )
    return selected, p, revision
