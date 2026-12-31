"""Check the privately served app and static bundle before exercising Builder."""

import hashlib
import time
from pathlib import Path

import requests

base = "https://127.0.0.1:8000"
for _ in range(180):
    try:
        for url in (
            base + "/health",
            "http://127.0.0.1:8001/health",
            "http://127.0.0.1:8002/health",
        ):
            requests.get(url, verify="/state/web.pem", timeout=60).raise_for_status()
    except (requests.ConnectionError, requests.ReadTimeout):
        time.sleep(2)
        continue
    break
else:
    raise TimeoutError("Forest services did not become ready")
response = requests.get(
    base + "/static/js/controllers-gl.js", verify="/state/web.pem", timeout=60
)
response.raise_for_status()
assert (
    response.content
    == Path("/workdir/wepppy/wepppy/weppcloud/static/js/controllers-gl.js").read_bytes()
)
assert b"[data-oss]" in response.content
print("Served controller SHA-256", hashlib.sha256(response.content).hexdigest())
