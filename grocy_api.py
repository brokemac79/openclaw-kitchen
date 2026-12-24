import os, json
from pathlib import Path
import requests


def api(path, data=None, method=None):
    if os.getenv("DEMO") == "1":
        return sample(path, data, method)
    r = requests.request(
        method or ("GET" if data is None else "POST"),
        os.environ.get("GROCY_URL", "http://127.0.0.1:19284/api") + "/" + path,
        headers={"GROCY-API-KEY": Path("private/key").read_text()},
        json=data,
        timeout=4,
        allow_redirects=False,
    )
    r.raise_for_status()
    return r.json() if r.content else None


def sample(path, data, method):
    file = Path("private/sample.json")
    db = json.loads(file.read_text())
    parts = path.split("/")
    if data is None and not method:
        return db[parts[-1]]
    if parts[0] == "stock":
        pid = int(parts[2])
        p = next(x for x in db["products"] if x["id"] == pid)
        row = next((x for x in db["stock"] if x["product"]["id"] == pid), None)
        if not row:
            row = dict(product=p, amount=0)
            db["stock"].append(row)
        if parts[-1] == "add":
            row["amount"] += data["amount"]
            row["best_before_date"] = min(
                row.get("best_before_date", "2999-12-31"), data["best_before_date"]
            )
        else:
            row["amount"] -= data["amount"]
        if not row["amount"]:
            db["stock"].remove(row)
    else:
        rows = db[parts[1]]
        if len(parts) == 2:
            rows.append(dict(data, id=max([x["id"] for x in rows] + [0]) + 1, done=0))
        else:
            row = next(x for x in rows if x["id"] == int(parts[2]))
            if method == "DELETE":
                rows.remove(row)
            else:
                row.update(data)
    tmp = file.with_suffix(".tmp")
    tmp.write_text(json.dumps(db))
    tmp.replace(file)
