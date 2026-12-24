import asyncio, json, logging, sys
from pathlib import Path
from pyvesync import VeSync
from pyvesync.base_devices.fryer_base import AirFryerPresetRecipe, AirFryerSyncType


async def run(f, args):
    if args != ["status"] and not (len(args) == 5 and args[0] == "stage"):
        raise SystemExit("status | stage TOP_C TOP_MIN BOTTOM_C BOTTOM_MIN")

    async def refresh():
        await f.update()
        return (f.state_chamber_1, f.state_chamber_2)

    def show(rows):
        for c in rows:
            print(
                c.connection_status,
                c.cook_status,
                c.cook_set_temp,
                c.temp_unit,
                c.cook_set_time,
                getattr(c, "cook_time_remaining", None),
            )
        print("Sync:", f.sync_chambers)

    rows = await refresh()
    if args == ["status"]:
        show(rows)
        return
    if any(
        c.connection_status != "online"
        or c.device_status != "off"
        or c.cook_status not in ("standby", "cookEnd")
        for c in rows
    ):
        raise SystemExit("Offline, busy or unknown; not staged")
    a, b, c, d = map(int, args[1:])
    targets = ((a, b), (c, d))
    if not all(80 <= t <= 200 and 1 <= m <= 60 for t, m in targets):
        raise SystemExit("Outside supported range")
    recipes = [
        AirFryerPresetRecipe("AirFry", "AirFry", 0, 0, t, "c", m * 60)
        for t, m in targets
    ]
    ok = await f.set_chamber_modes(
        *recipes, sync_type=AirFryerSyncType.SYNC, ready_start=True
    )
    await asyncio.sleep(2)
    rows = await refresh()
    show(rows)
    if (
        not ok
        or not f.sync_chambers
        or any(
            x.connection_status != "online"
            or (x.cook_status, x.cook_set_temp, x.temp_unit, x.cook_set_time)
            != ("ready", t, "c", m * 60)
            for x, (t, m) in zip(rows, targets)
        )
    ):
        raise SystemExit("Not verified. Do not start.")
    print("READY. Check settings before pressing physical Start.")


async def main():
    logging.disable(logging.CRITICAL)
    path = Path.home() / ".config/kitchen/vesync.json"
    if path.stat().st_mode & 0o077:
        raise SystemExit("Restrict credentials to owner only")
    cfg = json.loads(path.read_text())
    async with VeSync(
        cfg["email"], cfg["password"], cfg["country"], time_zone=cfg["timezone"]
    ) as v:
        if not await v.login():
            raise SystemExit("Login failed")
        await v.get_devices()
        (f,) = [x for x in v.devices if hasattr(x, "set_chamber_modes")]
        await run(f, sys.argv[1:])


if __name__ == "__main__":
    asyncio.run(main())
