"""Run on stdin in the private engine after the R11 smoke projects exist."""

import json
from hashlib import sha256
from pathlib import Path
from urllib.parse import urlsplit

import requests
from wepppy.forest_inventory import pinned
from wepppy.forest_qualification import _controllers
from wepppy.nodb.core import forest_inputs
from wepppy.weppcloud.utils.auth_tokens import issue_token

BUILDER = "http://127.0.0.1:8001/api/project-config/builder"


def headers(uid):
    claims = {
        "user_id": uid,
        "email": ("owner" if uid == 1 else "other") + "@example.invalid",
        "token_class": "user",
    }
    token = issue_token(
        str(uid),
        audience="rq-engine",
        scopes=["rq:enqueue", "rq:status", "rq:export"],
        extra_claims=claims,
    )["token"]
    return {"Authorization": "Bearer " + token}


def main():
    if not __debug__:
        raise RuntimeError("Enable assertions")
    web = requests.get(
        "https://127.0.0.1:8000/config-builder/",
        verify="/state/web.pem",
        allow_redirects=False,
        timeout=60,
    )
    assert web.status_code == 302 and urlsplit(web.headers["Location"]).path == "/login"
    owner, other = headers(1), headers(2)
    assert requests.get(BUILDER, timeout=60).status_code == 401
    desc = requests.get(BUILDER, headers=owner, timeout=60).json()
    revision = desc["disturbed_oss"]["revision"]
    inventory = pinned()
    for choice in ("daily", "hourly"):
        for prefix in ("", "refresh-"):
            item = json.loads(Path("/state", prefix + choice + ".json").read_bytes())
            rid, report = item["runid"], item["report"]
            active = item["payload"]["selections"]["revision"] == revision
            assert active == (bool(prefix) == (inventory.forest_tag == "r12-local"))
            response = requests.post(
                BUILDER + "/validate", headers=owner, json=item["payload"], timeout=60
            )
            assert response.status_code == (200 if active else 400), (
                response.status_code
            )
            climate, soils = _controllers(rid, 1)
            if active:
                assert forest_inputs.report(climate, soils, inventory) == report
            else:
                try:
                    forest_inputs.admit(climate, soils, inventory)
                except ValueError as exc:
                    assert str(exc) == "Stale Disturbed OSS project or runtime"
                else:
                    raise AssertionError("Admitted a project from another recipe")
            name = f"forest-inputs/{report['generation']}/receipt.json"
            assert (
                sha256(Path(climate.wd, name).read_bytes()).hexdigest()
                == report["generation"]
            )
            url = f"http://127.0.0.1:8002/weppcloud/runs/{rid}/config/browse/{name}"
            for actor, status in ((owner, 200), (other, 403)):
                result = requests.get(
                    url, headers=actor, allow_redirects=False, timeout=90
                )
                assert result.status_code == status, result.status_code
            print(
                prefix + choice,
                response.status_code,
                "receipt verified, Browse 200/403",
            )
    print("verified", inventory.forest_tag, revision)


if __name__ == "__main__":
    main()
