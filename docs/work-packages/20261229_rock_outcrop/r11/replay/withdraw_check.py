import json
from pathlib import Path

import requests
from wepppy.weppcloud.utils.auth_tokens import issue_token


def headers(i):
    name = "owner" if i == 1 else "other"
    token = issue_token(
        str(i),
        audience="rq-engine",
        scopes=["rq:enqueue", "rq:status"],
        extra_claims={
            "user_id": i,
            "email": name + "@example.invalid",
            "token_class": "user",
        },
    )["token"]
    return {"Authorization": "Bearer " + token}


api = "http://127.0.0.1:8001/api/project-config/builder"
owner = headers(1)
r = requests.get(api, headers=owner, timeout=60)
assert r.status_code == 200 and "disturbed_oss" not in r.json()
for choice in ["ordinary", "daily", "hourly"]:
    old = json.loads(Path("/state", choice + ".json").read_bytes())
    r = requests.post(api + "/validate", headers=owner, json=old["payload"], timeout=30)
    print(choice, "validate", r.status_code)
    if choice == "ordinary":
        assert r.status_code == 200
        continue
    assert r.status_code == 400
    url = (
        "http://127.0.0.1:8002/weppcloud/runs/"
        + old["runid"]
        + "/config/browse/forest-inputs/"
        + old["report"]["generation"]
        + "/receipt.json"
    )
    for actor, status in ((owner, 200), (headers(2), 403)):
        r = requests.get(url, headers=actor, timeout=90)
        print(choice, "previous generation", r.status_code)
        assert r.status_code == status
