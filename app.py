import inventory
import meals
from flask import Flask, request, render_template, redirect, abort
from alerts import *
from grocy_api import api
import threading

app = Flask(__name__)
file = Path("private/week.json")
lock = threading.Lock()
import features as ft
import os

host = os.getenv("KITCHEN_HOST", settings.get("host", "127.0.0.1:5197"))
app.config["MAX_CONTENT_LENGTH"] = 100000


@app.errorhandler(ValueError)
def invalid(e):
    return "Invalid value. Check dates and amounts.", 400


@app.route("/snapshot")
def snapshot():
    with lock:
        state = inventory.read()
        cfg = json.loads(ft.config.read_text()) if ft.config.exists() else {}
        _, plan, rev = week_plan(file)
        result = dict(
            shopping=[],
            settings={k: cfg[k] for k in ("name", "diet", "appliances") if k in cfg},
            plan=plan,
            recipes=json.loads(ft.book.read_text()),
            meals=meals.recent(),
            rev=rev,
            version=state["rev"],
            leftovers=state["leftovers"],
            pending=bool(state.get("pending")),
            demo=ft.demo,
        )
        try:
            result["shopping"] = [
                x["note"] for x in api("objects/shopping_list") if not int(x["done"])
            ]
            stock = api("stock")
            balances = inventory.products(state, stock)
            result["products"] = [
                dict(id=p["id"], name=p["name"], balance=balances.get(int(p["id"])))
                for p in api("objects/products")
                if int(p["active"])
            ]
            result["dates"] = {
                str(r["product"]["id"]): r.get("best_before_date") for r in stock
            }
        except Exception:
            result["stock_unavailable"] = True
        return result


app.jinja_env.globals["kitchen_name"] = kitchen_name


@app.after_request
def secure(r):
    r.headers.update(
        {
            "Cache-Control": "no-store",
            "Content-Security-Policy": "default-src 'self'; style-src 'unsafe-inline'; frame-ancestors 'none'; form-action 'self'",
        }
    )
    return r


@app.route("/", methods=["GET", "POST"])
def home():
    if request.host != host:
        abort(403)
    with lock:
        cfg = json.loads(ft.config.read_text()) if ft.config.exists() else {}

        offset = int(request.args.get("week", 0))
        if not -52 <= offset <= 104:
            abort(400)
        selected, p, revision = week_plan(file, offset)
        review = None
        days = p["days"]
        dates = [date.fromisoformat(p["week"]) + timedelta(days=i) for i in range(7)]
        if request.method == "POST":
            if request.headers.get("Origin") != "http://" + host:
                abort(403)
            f = request.form
            if f["rev"] != revision:
                abort(409, "Plan changed. Refresh first.")
            op = f["op"]
            if op == "profile":
                ft.profile(f)
                return redirect("/", 303)
            if op in ("recipe", "delete_recipe"):
                ft.recipe(f)
                return redirect("/#recipes", 303)
            if op == "eat":
                key = f["key"]
                if (
                    key[10:] not in ("-breakfast", "-lunch", "-dinner", "-snack")
                    or not f["title"].strip()
                ):
                    abort(400)
                date.fromisoformat(key[:10])
                rating = float(f["rating"]) if f.get("rating") else None
                if rating is not None and not 0 <= rating <= 10:
                    abort(400)
                with meals.db() as db:
                    if not db.execute(
                        "INSERT OR IGNORE INTO meals VALUES(?,?,?,?)",
                        (key, f["title"][:120], rating, "[]"),
                    ).rowcount:
                        abort(409)
                return redirect("/#meals", 303)
            if op == "review":
                review = ft.parse(f["lines"])
            if op == "receive":
                rows = ft.parse(f["lines"])
                if json.loads(f["reviewed"]) != rows:
                    abort(409)
                ft.receive(int(f["version"]), f["ref"].strip(), rows)
                return redirect("/#stock", 303)
            if op == "size":
                state = inventory.read()
                k = str(int(f["id"]))
                if (
                    state.get("pending")
                    or int(f["version"]) != state["rev"]
                    or state["offset"].get(k)
                ):
                    abort(409)
                if not 1 <= int(f["size"]) <= 100000 or not f["unit"].strip():
                    abort(400)
                state["sizes"][k] = [int(f["size"]), f["unit"].strip()[:20]]
                state["rev"] += 1
                inventory.save(state)
                return redirect("/#stock", 303)
            if op in ("adjust", "left", "cooked"):
                inventory.update(f)
                return redirect("/#stock", 303)
            if op in ("swap", "save"):
                i = int(f["day"])
                if not 0 <= i < 7:
                    abort(400)
                if op == "swap":
                    j = int(f["other"])
                    if not 0 <= j < 7:
                        abort(400)
                    days[i], days[j] = days[j], days[i]
                else:
                    name = f["name"].strip()[:120]
                    m = int(f["minutes"] or 0)
                    if not 0 <= m <= 1440:
                        abort(400)
                    days[i] = [name, m or None]
                list(events(p))
                tmp = selected.with_suffix(".tmp")
                tmp.write_text(json.dumps(p, indent=2))
                tmp.replace(selected)
                return redirect(f"/?week={offset}#week", 303)
            if op == "archive":
                pid = int(f["id"])
                state = inventory.read()
                if state.get("pending") or state["offset"].get(str(pid), 0) > 0:
                    abort(409)
                if any(int(row["product"]["id"]) == pid for row in api("stock")):
                    abort(
                        409,
                        "There is counted stock for this product. Refresh before trying again.",
                    )
                api("objects/products/" + str(pid), {"active": 0}, "PUT")
                return redirect("/#stock", 303)
            if op == "remove_shop":
                api("objects/shopping_list/" + str(int(f["id"])), method="DELETE")
                return redirect("/#shop", 303)
            if op == "add":
                n = int(f["amount"])
                if not 1 <= n <= 100:
                    abort(400)
                ft.receive(
                    int(f["version"]),
                    "add:" + f["version"],
                    [
                        [
                            int(f["id"]),
                            "",
                            n,
                            int(f["where"]),
                            date.fromisoformat(f["expiry"]).isoformat(),
                        ]
                    ],
                )
                return redirect("/#stock", 303)
            if op == "buy" and f["note"].strip():
                api(
                    "objects/shopping_list",
                    dict(note=f["note"].strip()[:150], amount=1, shopping_list_id=1),
                )
            elif op == "done":
                api("objects/shopping_list/" + str(int(f["id"])), {"done": 1}, "PUT")
            elif op != "review":
                abort(400)
            if op != "review":
                return redirect("/#shop", 303)
        now = datetime.now(ZoneInfo(p["zone"]))
        index = dates.index(now.date()) if now.date() in dates else None
        g = {}
        try:
            for k in ["products", "locations", "shopping_list", "stock"]:
                g[k] = api("stock" if k == "stock" else "objects/" + k)
        except Exception:
            g = {}
        codes = {}
        if g:
            try:
                for x in api("objects/product_barcodes"):
                    codes.setdefault(int(x["product_id"]), []).append(str(x["barcode"]))
            except Exception:
                pass
        state = inventory.read()
        return render_template(
            "home.html",
            codes=codes,
            state=state,
            balances=inventory.products(state, g.get("stock", [])),
            meals=meals.recent(),
            p=p,
            g=g,
            dates=dates,
            today=index,
            rev=revision,
            offset=offset,
            cfg=cfg,
            kitchen_name=cfg.get("name", "My Kitchen"),
            recipes=json.loads(ft.book.read_text()),
            demo=ft.demo,
            review=review,
            upcoming=sorted((t, s) for t, s in events(p) if t > now)[:3],
        )
