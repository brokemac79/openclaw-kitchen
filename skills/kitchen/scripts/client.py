import base64, json, os, sys
from pathlib import Path
from urllib.request import Request, build_opener, HTTPRedirectHandler, ProxyHandler
from urllib.parse import urlencode
from urllib.error import HTTPError


class LocalOnly(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


url = "http://127.0.0.1:" + str(int(os.getenv("KITCHEN_PORT", "5197")))
token = (
    Path(os.getenv("KITCHEN_PASSWORD_FILE", "~/.config/kitchen/password"))
    .expanduser()
    .read_text()
    .strip()
)
headers = {
    "Origin": url,
    "Authorization": "Basic "
    + base64.b64encode(("kitchen:" + token).encode()).decode(),
}
opener = build_opener(ProxyHandler({}), LocalOnly())
if sys.argv[1:] == ["write"]:
    f = json.load(sys.stdin)
    if f["op"] not in ("save", "swap", "eat", "cooked", "left", "buy"):
        raise SystemExit("Unsupported action")
    try:
        opener.open(Request(url + "/", urlencode(f).encode(), headers), timeout=20)
    except HTTPError as e:
        if e.code != 303:
            raise SystemExit(f"HTTP {e.code}: check state before retrying")
    else:
        raise SystemExit("Unexpected response; check state")
elif sys.argv[1:]:
    raise SystemExit("Expected no arguments or write")
print(
    opener.open(Request(url + "/snapshot", headers=headers), timeout=20).read().decode()
)
