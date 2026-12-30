"""Run inside the private qualification network with the prepared R11 source frames."""

import json
import shutil
import time
from pathlib import Path

import requests
from redis import Redis
from rq.job import Job
from wepppy.config.redis_settings import RedisDB, redis_connection_kwargs
from wepppy.forest_inventory import pinned
from wepppy.forest_qualification import submit
from wepppy.microservices.rq_engine.auth import AuthError
from wepppy.nodb.core import Climate, Soils, forest_inputs
from wepppy.nodb.core.climate import ClimateSpatialMode
from wepppy.weppcloud.utils.auth_tokens import issue_token
from wepppy.weppcloud.utils.helpers import get_wd


def header(i):
    email = ("owner" if i == 1 else "other") + "@example.invalid"
    bearer = issue_token(
        str(i),
        audience="rq-engine",
        scopes=["rq:enqueue", "rq:status", "rq:export"],
        extra_claims={"token_class": "user", "email": email, "user_id": i},
    )["token"]
    return {"Authorization": "Bearer " + bearer}


def check(r, n):
    if r.status_code != n:
        print("unexpected", r.status_code)
        r.raise_for_status()
        raise ValueError(n)
    return r


api = "http://127.0.0.1:8001/api/project-config/builder"
owner = header(1)
other = header(2)
base = Path("/state")
if not __debug__:
    raise RuntimeError("Enable assertions")
for i in range(180):
    try:
        r = requests.get(api, timeout=20)
    except requests.ConnectionError:
        time.sleep(2)
        continue
    break
check(r, 401)
desc = check(requests.get(api, headers=owner), 200).json()
print("descriptor", desc.get("disturbed_oss"))
recipe = desc["disturbed_oss"]
assert len(recipe["choices"]) == 3
for choice in ["ordinary", "daily", "hourly"]:
    file = base / (choice + ".json")
    selection = {
        "preset": "disturbed-oss",
        "revision": recipe["revision"],
        "provider": "gridMET",
        "observed_reconstruction": choice,
    }
    if choice == "ordinary":
        selection = {
            "locale": "continental-us",
            "dem": "usgs-ned13-2022",
            "delineation_backend": "wbt",
            "watershed_representation": "single-ofe",
            "wepp_binary": "wepp_260803",
            "soil": "ssurgo-gnatsgso-2025",
            "landuse": "nlcd-2019",
            "climate": "vanilla_cligen",
            "climate_station_database": "cligen-stations-2015",
            "mods": [],
        }
    payload = {
        "builder_description_schema_version": 2,
        "registry_revision": desc["registry_revision"],
        "selections": selection,
    }
    check(requests.post(api + "/validate", headers=owner, json=payload), 200)
    created = dict(payload, creation_idempotency_key="forest-private-r11-" + choice)
    response = requests.post(api + "/create", headers=owner, json=created, timeout=120)
    if response.status_code != 200:
        check(response, 201)
    rid = response.json()["run_id"]
    assert (
        check(requests.post(api + "/create", headers=owner, json=created), 200).json()[
            "run_id"
        ]
        == rid
    )
    wd = Path(get_wd(rid))
    print(choice, rid, wd)
    result = {"runid": rid, "payload": payload}
    if choice == "ordinary":
        assert "disturbed-oss" not in (wd / "config.cfg").read_text()
        file.write_text(json.dumps(result))
        continue
    source = wd / "forest-source"
    climate = Climate.getInstance(str(wd))
    soils = Soils.getInstance(str(wd))
    if not source.exists():
        with climate.locked():
            climate._climate_spatialmode = ClimateSpatialMode.Single
            climate._cligen_seed_override = 17
            climate._observed_start_year = 2019
            climate._observed_end_year = 2020
        fixture = next(
            Path("/checks").glob("wt-*/test_recipe0/r10-forest-0/forest-source")
        )
        shutil.copytree(fixture, source)
    try:
        submit(rid, 2)
    except AuthError as exc:
        assert exc.status_code == 403
    else:
        raise AssertionError("nonowner submitted work")
    original = None
    if not file.exists():
        result["job"] = submit(rid, 1)
        file.write_text(json.dumps(result))
    else:
        original = json.loads(file.read_text())
        assert original["runid"] == rid
        assert forest_inputs.report(climate, soils, pinned()) == original["report"]
        result["job"] = submit(rid, 1)
        assert result["job"] != original["job"]
    print("checking", result["job"])
    j = Job.fetch(
        result["job"], connection=Redis(**redis_connection_kwargs(RedisDB.RQ))
    )
    for _ in range(400):
        if j.is_finished:
            break
        if j.is_failed:
            raise RuntimeError(j.exc_info)
        time.sleep(2)
    assert j.is_finished
    info = forest_inputs.report(climate, soils, pinned())
    assert info["days"] == 731 and j.return_value()["generation"] == info["generation"]
    if original is not None:
        assert all(
            info[key] == value
            for key, value in original["report"].items()
            if key != "generation"
        )
        assert (
            wd / "forest-inputs" / original["report"]["generation"] / "receipt.json"
        ).is_file()
    result["report"] = info
    file.write_text(json.dumps(result))
    print("completed", j.return_value())
    path = (
        "/weppcloud/runs/"
        + rid
        + "/config/browse/forest-inputs/"
        + info["generation"]
        + "/receipt.json"
    )
    for actor in [owner, other]:
        req = requests.get(
            "http://127.0.0.1:8002" + path, headers=actor, allow_redirects=False
        )
        print("browse", req.status_code)
        check(req, 200 if actor == owner else 403)
