"""Offline GW3 qualification. Import the installed test package and candidate WEPPpy."""

import argparse
import datetime as dt
import hashlib
import json
import math
import subprocess
import tempfile
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq
from wepp_runner import forest_recharge as gw
from wepppyo3.wepp_interchange import wepp_interchange_rust as native

ROOT = Path(__file__).resolve().parents[1] / "gw2"
M = json.loads((ROOT / "manifest.json").read_bytes())
EXPECTED = json.loads((ROOT / "expected.json").read_bytes())
IDS = json.loads((ROOT / "ids.json").read_bytes())


def reject(call, *args, **kwargs):
    try:
        call(*args, **kwargs)
    except ValueError:
        return
    raise AssertionError(f"{call.__name__} accepted an incompatible input")


def check_columns(columns, row):
    hill = row["hill"]
    assert set(columns) == set(gw.PROJECTION.names)
    assert {len(c) for c in columns.values()} == {731}
    days = EXPECTED["hills"][str(hill)]["days"]
    if row["reason"] == "all-dry-network":
        days = {}
    for i, actual in enumerate(columns["date"]):
        date = dt.date(2023, 1, 1) + dt.timedelta(days=i)
        assert actual in (date, date.isoformat())
        kind, water, lateral, tile, recharge = days.get(
            date.isoformat(), EXPECTED["other_days"]
        )
        assert columns["hillslope_id"][i] == hill
        assert columns["kind"][i] == ["NO EVENT", "SUBEVENT", "EVENT"].index(kind)
        for name, value in zip(
            ["surface_m3", "lateral_m3", "tile_m3"], [water, lateral, tile], strict=True
        ):
            assert columns[name][i] == round(value * 1e9) * 1e-9
        assert columns["bottom_drainage_m3"][i].hex() == float(recharge).hex()
        masses = EXPECTED["event"]["class_kg"] if water else [0] * 5
        assert columns["class_kg"][i] == masses
        assert columns["sediment_kg"][i] == sum(masses)


def readers():
    for row in M["files"]:
        path = ROOT / row["path"]
        data = path.read_bytes()
        assert hashlib.sha256(data).hexdigest() == row["sha256"]
        hill = row["hill"]
        if row["expect"] == "accept":
            columns = native.read_recharge_hbp(path, hill)
            assert native.read_recharge_hbp_bytes(data, hill) == columns
            check_columns(columns, row)
            reject(native.read_recharge_hbp_bytes, data, hill + 1)
            reject(native.read_recharge_hbp, path, hill + 1)
        else:
            reject(native.read_recharge_hbp_bytes, data, hill)
            reject(native.read_recharge_hbp, path, hill)
        if row["expect"] == "legacy-only":
            old = native.hillslope_pass_to_columns(str(path), 1, 0, None, "hbp")
            assert len(old["year"]) == (1 if row["legacy_slots"] == 1 else 731)
            assert old["gwbfv"][0] == EXPECTED["legacy"]["first_day_baseflow_m3"]
            assert old["gwdsv"][0] == EXPECTED["legacy"]["first_day_seepage_m3"]
            if hill == 1:
                assert old["runvol"][0] == 4
                assert math.isclose(old["tdet"][0] - old["tdep"][0], 15)
        else:
            reject(native.hillslope_pass_to_columns, str(path), 1, 0, None, "hbp")
    print("Both installed reader APIs and legacy reporting agree on all 48 passes.")


def capabilities(binary):
    fields = json.loads((ROOT / "interfaces.json").read_bytes())["tables"][
        "projection"
    ]["fields"]
    types = {
        "f64": pa.float64(),
        "u32": pa.uint32(),
        "u8": pa.uint8(),
        "date32": pa.date32(),
        "f64[5]": pa.list_(pa.field("element", pa.float64(), nullable=False), 5),
    }
    assert gw.PROJECTION.equals(
        pa.schema(
            [pa.field(k, types[v], nullable=False) for k, v in fields],
            metadata={"schema": IDS["projection"]},
        ),
        check_metadata=True,
    )
    old = json.loads(subprocess.check_output([binary, "capabilities", "--json"]))
    assert "hbp_write_profiles" not in old and "hbp_read_profiles" not in old
    assert gw.PROFILE == M["profile"]
    assert all(value == IDS[key] for key, value in gw.SCHEMAS.items())
    writer = {"hbp_write_profiles": [M["profile"]], "recharge_schemas": IDS}
    router = {"hbp_read_profiles": [M["profile"]], "recharge_schemas": IDS}
    roles = {
        "writer": writer,
        "writer_sidecar": writer,
        "router": router,
        "router_sidecar": router,
        "extension": native,
    }
    for role, info in roles.items():
        reject(gw.preflight, **(roles | {role: None}))
        reject(gw.preflight, **(roles | {role: old}))
        if role == "extension":
            continue
        field = (
            "hbp_write_profiles" if role.startswith("writer") else "hbp_read_profiles"
        )
        for patch in [
            {"day_minor": 2},
            {"producer": "wepp-forest-rs/interval-v1"},
            {"major": 2},
        ]:
            reject(
                gw.preflight, **(roles | {role: info | {field: [M["profile"] | patch]}})
            )
        reject(gw.preflight, **(roles | {role: info | {"recharge_schemas": {}}}))
    return gw.preflight(**roles)


def publish(binary, root, reader):
    names = {r["path"]: r for r in M["files"]}
    keys = json.loads((ROOT / "keys.json").read_bytes())
    prior = None
    for case in M["networks"]:
        ids = case["expected_ids"]
        sources = [
            (i, ROOT / name) for i, name in zip(ids, case["files"], strict=False)
        ]
        deck = {i: {"run": ROOT / "controls/p1.run.toml"} for i in ids}
        launch = gw.HillInputs.resolve(2023, 2, binary, deck)
        if not case["publish"]:
            # Keep the active three-hill generation while testing the one-hill control.
            reject(gw.publish, root, launch, sources, reader)
            assert gw.current(root, launch) == prior
            continue
        dest = root if len(ids) == 3 else root / "dry"
        published = gw.publish(dest, launch, sources[::-1], reader)
        assert gw.current(dest, launch) == published
        if len(ids) == 3:
            prior = published
        for hill, source in sources:
            assert (published / source.name).read_bytes() == source.read_bytes()
            table = pq.read_table(
                published / "interchange" / f"H{hill}.recharge.parquet"
            )
            assert table.schema.equals(gw.PROJECTION, check_metadata=True)
            check_columns(table.to_pydict(), names[source.relative_to(ROOT).as_posix()])
        # Recompute the frozen key vector with the synthetic digests from GW2.
        receipt = json.loads((published / "H.recharge.json").read_bytes())
        hill_values = receipt["hill"]["values"]
        hill_values[6] = keys["hill"]["values"][6]
        hill_values[-1] = keys["hill"]["values"][-1]
        assert gw._record(hill_values) == keys["hill"]
        if len(ids) == 3:
            rec = receipt["receipt"]["values"]
            rec[1] = keys["hill"]["sha256"]
            rec[-1] = keys["receipt"]["values"][-1]
            assert gw._record(rec) == keys["receipt"]
        for year in [2022, 2024]:
            stale = gw.HillInputs.resolve(year, 2, binary, deck)
            reject(gw.current, dest, stale)
            reject(gw.publish, dest, stale, sources, reader)
        changed = gw.HillInputs.resolve(
            2023, 2, binary, {i: {"run": ROOT / "controls/pw0.run.toml"} for i in ids}
        )
        reject(gw.current, dest, changed)
        # Reject internally rehashed receipts from a different generation.
        proof = published / "H.recharge.json"
        original = proof.read_bytes()
        for slot, wrong in [
            (1, [2, 2, "wepp-forest-rs/interval-v1", 2]),
            (5, "H.pass.parquet"),
        ]:
            stale = json.loads(original)
            fields = stale["hill"]["values"]
            fields[slot] = wrong
            stale["hill"] = gw._record(fields)
            values = stale["receipt"]["values"]
            values[1] = stale["hill"]["sha256"]
            stale["receipt"] = gw._record(values)
            proof.write_bytes(gw._compact(stale))
            reject(gw.current, dest, launch)
        proof.write_bytes(original)
        for file in [
            published / "H1.hbp",
            published / "interchange/H1.recharge.parquet",
            published / "H.recharge.json",
        ]:
            data = file.read_bytes()
            file.write_bytes(data + b"x")
            reject(gw.current, dest, launch)
            file.write_bytes(data)
        assert gw.current(dest, launch) == published
    # A late failure with the right filename must not publish partial output.
    sub = root / "bad"
    sub.mkdir()
    replacement = sub / "H3.hbp"
    for wrong in [sources[0][1].read_bytes(), sources[-1][1].read_bytes()[:-1]]:
        replacement.write_bytes(wrong)
        reject(gw.publish, root, launch, [*sources[:2], (3, replacement)], reader)
        assert gw.current(root, launch) == prior
    reject(gw.publish, root, launch, [*sources, sources[0]], reader)
    assert gw.current(root, launch) == prior
    print(
        "Six networks, capability negotiation, Parquet, receipt and failed publication checks passed."
    )


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Enable assertions")
    parser = argparse.ArgumentParser()
    parser.add_argument("binary", type=Path)
    binary = parser.parse_args().binary.resolve()
    print(native.__file__)
    assert (
        hashlib.sha256((ROOT / "manifest.json").read_bytes()).hexdigest()
        == "d1ca4a34b1b109051cbc63b6c2cf4f016f2d6f49745873beed8071bfd9e8c4f2"
    )
    for name, digest in M["assets"].items():
        assert hashlib.sha256((ROOT / name).read_bytes()).hexdigest() == digest
    readers()
    with tempfile.TemporaryDirectory() as tmp:
        publish(binary, Path(tmp), capabilities(binary))
