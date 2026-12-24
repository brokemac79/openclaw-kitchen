"""Grocy counts packs including opened ones. Track loose units as a signed offset."""

import json
from pathlib import Path
from flask import abort
from grocy_api import api

path = Path("private/balances.json")


def read():
    return json.loads(path.read_text())


def save(state):
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(state, indent=2))
    tmp.replace(path)


def products(state, stock):
    packs = {str(r["product"]["id"]): int(r["amount"]) for r in stock}
    result = {}
    for k in packs.keys() | state["sizes"].keys() | state["offset"].keys():
        size, unit = state["sizes"].get(k, [1, "packs"])
        count = packs.get(k, 0)
        result[int(k)] = dict(
            q=count * size + state["offset"].get(k, 0),
            unit=unit,
            size=size,
            packs=count,
        )
    return result


def commit(rev, changes, label="", left=0):
    s = read()
    if s["rev"] != rev or s.get("pending"):
        abort(409, "Stock changed or needs checking. Refresh first.")
    rows = products(s, api("stock"))
    consume = {}
    for pid, delta in changes.items():
        row = rows.get(pid)
        if not row or not 0 <= row["q"] + delta <= 1000000:
            abort(400, "Check quantity")
        k = str(pid)
        remaining = row["q"] + delta
        used = max(0, row["packs"] - (remaining + row["size"] - 1) // row["size"])
        s["offset"][k] = remaining - (row["packs"] - used) * row["size"]
        if used:
            consume[k] = used
    if left:
        if not label or not 1 <= left <= 100:
            abort(400)
        s["leftovers"][str(rev)] = {"name": label, "q": left}
    if consume:
        original = read()
        original["pending"] = dict(
            consume=consume, changes=changes, label=label, left=left
        )
        save(original)
        for k, n in consume.items():
            api(
                "stock/products/" + k + "/consume",
                dict(amount=n, transaction_type="consume", spoiled=False),
            )
    s["rev"] += 1
    save(s)


def update(f):
    rev = int(f["version"])
    if f["op"] == "left":
        s = read()
        if s["rev"] != rev or s.get("pending"):
            abort(409)
        item = s["leftovers"][f["batch"]]
        item["q"] += int(f["delta"])
        if not 0 <= item["q"] <= 100:
            abort(400)
        s["rev"] += 1
        save(s)
    elif f["op"] == "adjust":
        n = int(f["units"])
        if n < 1 or f["delta"] not in ("1", "-1"):
            abort(400)
        commit(rev, {int(f["id"]): n * int(f["delta"])})
    else:
        changes = {
            int(k[4:]): -int(v)
            for k, v in f.items()
            if k.startswith("use_") and v and int(v)
        }
        left = int(f["left"] or 0)
        if any(n >= 0 for n in changes.values()) or not (changes or left):
            abort(400)
        commit(rev, changes, f["dish"].strip()[:120], left)
