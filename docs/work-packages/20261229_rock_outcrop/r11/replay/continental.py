"""Submit a fresh post-recovery project with the formerly held map unit 61829."""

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
from wepppy.nodb.core import Climate, Soils, forest_inputs
from wepppy.nodb.core.climate import ClimateSpatialMode
from wepppy.soils.forest_rs import evidence
from wepppy.weppcloud.utils.auth_tokens import issue_token
from wepppy.weppcloud.utils.helpers import get_wd

assert __debug__
state = Path("/state")
control = json.loads((state / "daily.json").read_bytes())
token = issue_token(
    "1",
    audience="rq-engine",
    scopes=["rq:enqueue"],
    extra_claims={
        "token_class": "user",
        "user_id": 1,
        "email": "owner@example.invalid",
    },
)["token"]
url = "http://127.0.0.1:8001/api/project-config/builder/create"
request = dict(control["payload"], creation_idempotency_key="r11-former-hold-61829")
response = requests.post(
    url, headers={"Authorization": "Bearer " + token}, json=request, timeout=120
)
assert response.status_code in (200, 201), response.status_code
rid = response.json()["run_id"]
assert rid != control["runid"]
wd = Path(get_wd(rid))
climate = Climate.getInstance(str(wd))
soils = Soils.getInstance(str(wd))
source = wd / "forest-source"
if not source.exists():
    with climate.locked():
        climate._climate_spatialmode = ClimateSpatialMode.Single
        climate._cligen_seed_override = 17
        climate._observed_start_year = 2019
        climate._observed_end_year = 2020
    shutil.copytree(Path(get_wd(control["runid"])) / "forest-source", source)
plan = forest_inputs._read(source / "plan.json")
plane = plan["hills"]["1"][0]
plane["weights_m2"] = {"61829": plane["area_m2"]}
evidence.publish(source / "plan.json", plan)
evidence.publish(
    source / "survey.json", [forest_inputs._read(Path("/opt/survey/61829"))]
)
job_id = submit(rid, 1)
job = Job.fetch(job_id, connection=Redis(**redis_connection_kwargs(RedisDB.RQ)))
for _ in range(180):
    if job.is_finished or job.is_failed:
        break
    time.sleep(1)
assert job.is_finished, job_id
report = forest_inputs.report(climate, soils, pinned())
(row,) = report["ofes"]
assert row["mukey"] == "61829" and row["rock_area_fraction"] == 0.7
assert row["landuse"] == "42" and report["days"] == 731
assert report["series"] == control["report"]["series"]
archive = forest_inputs._read(
    wd / "forest-inputs" / report["generation"] / "soils/p1.base.evidence.json"
)
assert (
    archive["source"]["61829"]
    == forest_inputs._read(Path("/opt/survey/61829"))["tables"]
)
assert archive["policy"] == "rock-mineral-v2"
result = {
    "job": job_id,
    "generation": report["generation"],
    "ofe": row,
    "days": report["days"],
    "policy": archive["policy"],
    "status": job.get_status(),
}
evidence.publish(state / "continental.json", result)
print(job_id, report["days"], row["rock_area_fraction"])
