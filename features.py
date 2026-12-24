import csv, io, json, os, secrets
from pathlib import Path
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo
from flask import abort
import inventory
from grocy_api import api

root = Path("private")
config = root / "settings.json"
book = root / "recipes.json"
password = root / "password"
demo = os.environ.get("DEMO") == "1"


def write(path, data):
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, indent=2))
    tmp.replace(path)


def initialise():
    mode = root / "mode"
    if not mode.exists():
        if demo and (root / "meals.db").exists():
            raise RuntimeError("Use an empty demo directory")
        mode.write_text("demo" if demo else "real")
    if mode.read_text() != ("demo" if demo else "real"):
        raise RuntimeError("Use separate data volumes")
    if not password.exists():
        with password.open("x") as out:
            out.write(secrets.token_urlsafe(24))
        password.chmod(0o600)
    if not book.exists():
        write(book, {})
    if demo and not (root / "sample.json").exists():
        names = ["Tomatoes", "Basil", "Pasta", "Peppers", "Bread rolls"]
        products = [dict(id=i, name=n, active=1) for i, n in enumerate(names, 1)]
        today = date.today()
        plan = json.loads((root / "week.json").read_text())
        dishes = [
            "Tomato & basil pasta",
            "Roast pepper soup",
            "Garden risotto",
            "Lemon linguine",
            "Bean tacos",
            "Herby flatbreads",
            "Sunday stew",
        ]
        plan["days"] = [[dishes[(i - today.weekday()) % 7], 25] for i in range(7)]
        write(root / "week.json", plan)
        write(
            book,
            {
                "Tomato & basil pasta": dict(
                    minutes=25,
                    method="Simmer chopped tomatoes while the pasta cooks. Toss together with fresh basil.",
                )
            },
        )
        write(
            inventory.path,
            dict(rev=1, offset={}, sizes={"3": [500, "g"]}, leftovers={}),
        )
        write(
            root / "sample.json",
            dict(
                products=products,
                locations=[dict(id=1, name="Kitchen")],
                shopping_list=[dict(id=1, note="Olive oil", done=0)],
                product_barcodes=[dict(product_id=3, barcode="1234567890128")],
                stock=[
                    dict(
                        product=x,
                        amount=2,
                        best_before_date=str(today + timedelta(days=x["id"])),
                    )
                    for x in products
                ],
            ),
        )


def profile(f):
    zone = f["zone"]
    try:
        ZoneInfo(zone)
    except (KeyError, ValueError):
        abort(400, "Use an IANA time zone.")
    a, b = f["start"], f["end"]
    for t in (a, b):
        datetime.strptime(t, "%H:%M")
    if a >= b or not f["name"].strip():
        abort(400)
    cfg = json.loads(config.read_text())
    if f.get("login_mode") in ("required", "network"):
        cfg["require_login"] = f["login_mode"] == "required"
    cfg.update(
        name=f["name"].strip()[:60],
        zone=zone,
        window=[a, b],
        diet=f["diet"][:300],
        appliances=f["appliances"][:300],
        configured=True,
    )
    if not demo and f.get("key", "").strip():
        key = root / "key"
        key.write_text(f["key"].strip())
        key.chmod(0o600)
    write(config, cfg)
    plan = json.loads((root / "week.json").read_text())
    plan.update(zone=zone, window=[a, b])
    write(root / "week.json", plan)


def recipe(f):
    recipes = json.loads(book.read_text())
    name = f["name"].strip()[:120]
    if not name:
        abort(400)
    if f["op"] == "delete_recipe":
        recipes.pop(name, None)
    else:
        minutes = int(f["minutes"])
        if not 1 <= minutes <= 1440:
            abort(400)
        recipes[name] = dict(minutes=minutes, method=f["method"][:5000])
    write(book, recipes)


def parse(text):
    products = {
        p["name"].strip().casefold(): p
        for p in api("objects/products")
        if int(p["active"])
    }
    codes = {
        str(x["barcode"]): int(x["product_id"]) for x in api("objects/product_barcodes")
    }
    ids = {int(p["id"]): p for p in products.values()}
    locations = {int(x["id"]) for x in api("objects/locations")}
    rows = []
    for row in csv.reader(io.StringIO(text)):
        if not row:
            continue
        if len(row) != 4:
            abort(400, "Expected product, packs, location ID, expiry per line.")
        name, n, loc, expiry = map(str.strip, row)
        p = ids.get(codes.get(name)) or products.get(name.casefold())
        if not p or not 1 <= int(n) <= 100 or int(loc) not in locations:
            abort(400, "Unknown product, location or pack count. Check Grocy.")
        rows.append(
            [
                int(p["id"]),
                p["name"],
                int(n),
                int(loc),
                date.fromisoformat(expiry).isoformat(),
            ]
        )
    if not 1 <= len(rows) <= 100:
        abort(400)
    return rows


def receive(version, ref, rows):
    s = inventory.read()
    if not ref or len(ref) > 100:
        abort(400)
    if s.get("pending") or version != s["rev"] or ref in s.setdefault("orders", []):
        abort(409, "Already recorded, pending or stale. Refresh and check stock.")
    s["pending"] = dict(ref=ref, rows=rows)
    inventory.save(s)
    for pid, name, n, loc, expiry in rows:
        api(
            f"stock/products/{pid}/add",
            dict(amount=n, location_id=loc, best_before_date=expiry),
        )
    del s["pending"]
    s["orders"].append(ref)
    s["rev"] += 1
    inventory.save(s)
