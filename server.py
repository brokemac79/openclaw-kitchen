"""Authenticated entry point. Never serve app.py directly."""

from app import app, host
from flask import request, abort
from features import password, config
import json
from secrets import compare_digest

token = password.read_text().strip()
if len(token) < 20:
    raise RuntimeError("Missing kitchen password")


@app.before_request
def authenticate():
    if request.host != host:
        abort(403)
    if json.loads(config.read_text()).get("require_login", True) is False:
        return None
    auth = request.authorization
    if not (
        auth
        and auth.type == "basic"
        and auth.username == "kitchen"
        and compare_digest((auth.password or "").encode(), token.encode())
    ):
        return "Sign in", 401, {"WWW-Authenticate": 'Basic realm="Kitchen"'}
