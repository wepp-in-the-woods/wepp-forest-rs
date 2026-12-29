"""Manual GW7 acceptance with a prepared D2 fork and private installed role pair."""

import json
import shutil
import sys
import time
import tomllib
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq
from wepp_runner import forest_controls as controls
from wepp_runner import forest_groundwater as gw7
from wepp_runner import forest_recharge as gw
from wepp_runner import groundwater_reports as reports
from wepp_runner.channel_soil import generated_7778
from wepp_runner.forest_release import digest, verify_pair
from wepp_runner.wepp_rs_runner import ForestRunner

fixture, root, pair, legacy = map(Path, sys.argv[1:5])
candidate = gw7.Candidate(pair / "wepp_forest_rs_261228", *sys.argv[5:8])
params = {
    "first_year": 1,
    "generated_bed": (1e-6, 19.0),
    "threads": 4,
    "deadline": time.monotonic() + 600,
    "cancelled": lambda: False,
    "aquifer": {"initial_storage_mm": 6.0, "recession_per_mm_day": 1 / 6},
    "reaches": tomllib.loads((fixture / "fork.channel.toml").read_text())["reaches"],
}
ids = tuple(range(1, 9))


def prepare(runs):
    runs.mkdir(parents=True)
    for ext, name in [
        ("chn", "pw0.chn"),
        ("inp", "chan.inp"),
        ("str", "pw0.str"),
        ("slp", "pw0.slp"),
        ("man", "pw0.man"),
    ]:
        shutil.copyfile(fixture / f"fork.{ext}", runs / name)
    (runs / "pw0.sol").write_text(generated_7778(3, *params["generated_bed"]))
    for name in ("pmetpara.txt", "gwcoeff.txt", "p1.cli"):
        shutil.copyfile(fixture / name, runs / name)
    for i in (*ids, None):
        options = {
            "pmetpara": "pmetpara.txt",
            "gwcoeff": "gwcoeff.txt",
            "snow": {"rst": 0.0, "newsnw": 100.0, "ssd": 250.0},
        }
        stem, c = controls.make_control(
            years=3, options=options, hill=i, ids=ids, hourly=True
        )
        if i:
            files = tomllib.loads((fixture / f"legacy{i}.toml").read_text())["inputs"]
            for key in controls.PHYSICAL:
                shutil.copyfile(fixture / files[key], runs / c["inputs"][key])
        else:
            c["inputs"]["climate"] = "p1.cli"
        controls.write_control(runs, stem, c)


def old(project):
    runs = project / "runs"
    runner = ForestRunner(
        legacy,
        runs,
        threads=4,
        deadline=params["deadline"],
        cancelled=params["cancelled"],
    )
    generation = runner.hillslopes(ids, admitted=controls.inspect_controls(runs, ids))
    runner.watershed(
        generation, admitted=controls.inspect_controls(runs, ids, watershed=True)
    )
    runner.totalwatsed3(generation)


def inventory(folder):
    return {
        str(p.relative_to(folder)): digest(p)
        for p in sorted(folder.rglob("*"))
        if p.is_file()
    }


def rejected(label, call, match):
    try:
        call()
    except (RuntimeError, ValueError) as exc:
        if match.lower() not in str(exc).lower():
            raise
        print("rejected", label, flush=True)
        return
    raise AssertionError(f"accepted {label}")


def combined(folder):
    return json.loads((folder / "output/groundwater-summary.json").read_bytes())


def check_schema():
    tables = json.loads(
        (Path(__file__).resolve().parents[1] / "gw2/interfaces.json").read_text()
    )["tables"]
    types = {
        "f64": pa.float64(),
        "u32": pa.uint32(),
        "date32": pa.date32(),
        "bool": pa.bool_(),
        "f64[5]": pa.list_(pa.field("element", pa.float64(), False), 5),
    }
    for name in ("interval", "gauge", "ledger"):
        table = tables[name]
        expected = pa.schema(
            [
                pa.field(k, types[t.rstrip("?")], nullable=t.endswith("?"))
                for k, t in table["fields"]
            ],
            metadata={"schema": gw.SCHEMAS[name]},
        )
        assert expected.equals(reports.schema(name), check_metadata=True)
        assert table["file"] == reports.FILES[name] + ".parquet"


def check_reference(folder, case):
    path = fixture.parent / case / "interchange"
    for name in (*reports.FILES.values(), "sediment.channel.daily"):
        ref = pq.read_table(path / (name + ".parquet"))
        new = pq.read_table(folder / "output" / "interchange" / (name + ".parquet"))
        assert ref.equals(new, check_metadata=True), name


def clean_hourly_pack():
    # A prepared new project can select the current distributed snow physics.
    # Its settings do not participate in the like-for-like migration check.
    project = root / "hourly-pack"
    source = project / "runs"
    prepare(source)
    for deck in source.glob("*.run.toml"):
        c = tomllib.loads(deck.read_text())
        del c["inputs"]["gwcoeff"]
        c["inputs"]["snow"] = {
            "precipitation_phase": "harder_pomeroy_hourly",
            "snowpack_model": "single_layer_hourly",
        }
        controls.write_control(source, c["run_name"], c)
    (source / "gwcoeff.txt").unlink()
    generation = gw7.run(source, project / "versions", candidate, **params)
    for deck in (generation / "runs").glob("*.run.toml"):
        c = tomllib.loads(deck.read_text())
        assert c["inputs"]["snow"]["snowpack_model"] == "single_layer_hourly"
        assert "gwcoeff" not in c["inputs"]
    return combined(generation)


def execute():
    import hashlib
    from dataclasses import replace
    from unittest.mock import patch

    check_schema()
    root.mkdir()
    released, _ = verify_pair(legacy)
    reader = candidate.check()
    print("native", reader.__file__, flush=True)
    for role in ("writer", "router"):
        staged = root / f"tamper-{role}"
        shutil.copytree(pair, staged)
        bad = replace(candidate, router=staged / candidate.router.name)
        side = staged / (getattr(bad, role).name + ".json")
        meta = json.loads(side.read_bytes())
        meta["features"]["recharge_schemas"].pop("projection")
        side.write_text(json.dumps(meta))
        rejected(role + " stale sidecar", bad.check, "stale")
    rejected(
        "wrong reader", replace(candidate, reader_sha256="0" * 64).check, "wepppyo3"
    )
    rejected("wrong executable", replace(candidate, router=released).check, "untrusted")
    project = root / "old"
    source = project / "runs"
    prepare(source)
    clean = root / "clean"
    shutil.copytree(source, clean / "runs")
    old(project)
    prior = inventory(project)
    print("legacy complete", len(prior), flush=True)
    backup = gw7.LegacySnapshot.capture(project, legacy)
    fresh = gw7.run(clean / "runs", clean / "versions", candidate, **params)
    versions = root / "versions"
    active = gw7.run(source, versions, candidate, **params)
    assert prior == inventory(project)
    assert inventory(fresh / "output") == inventory(active / "output")
    assert inventory(fresh / "passes") == inventory(active / "passes")
    assert (versions / "current").read_text() == active.name
    assert not list((active / "output").rglob("totalwatsed3*"))
    assert not (active / "runs/gwcoeff.txt").exists()
    assert digest(active / "runs/pw0.sol") == digest(source / "pw0.sol")
    assert (active / "runs/pw0.channel.sol").read_bytes() == (
        source / "pw0.sol"
    ).read_bytes().replace(b"1 10000 0.0001", b"0 0 0")
    for i in ids:
        assert digest(active / f"runs/p{i}.sol") == digest(source / f"p{i}.sol")
        assert (project / f"output/H{i}.hbp").read_bytes()[8:12] == b"\x02\0\x02\0"
    for i in ids:
        expected = reader.read_recharge_hbp(
            fixture.parent / "forkhill" / f"H{i}.hbp", i
        )
        assert reader.read_recharge_hbp(active / "passes" / f"H{i}.hbp", i) == expected
    passes = inventory(active / "passes")
    print("clean and migration match", combined(active), flush=True)
    before = inventory(versions)
    # Inject a genuine 2.2 last hill just after the writer exits. All IDs,
    # geometries, calendars and preceding passes remain correct.
    original = gw.stage

    def mixed(dest, launch, sources, extension):
        sources[-1] = (ids[-1], project / "output/H8.hbp")
        return original(dest, launch, sources, extension)

    with patch.object(gw, "stage", mixed):
        rejected(
            "mixed final hill",
            lambda: gw7.run(source, versions, candidate, **params),
            "hill 8 requires HBP 3.0",
        )
    assert inventory(versions) == before
    different = root / "different" / "runs"
    shutil.copytree(source, different)
    soil = different / "p8.sol"
    soil.write_bytes(soil.read_bytes() + b"\n")
    rejected(
        "hill input drift",
        lambda: gw7.run(different, versions, candidate, reuse=True, **params),
        "stale recharge receipt",
    )
    rejected(
        "supplied active restriction",
        lambda: gw7.run(
            source,
            versions,
            candidate,
            reuse=True,
            **(params | {"generated_bed": None}),
        ),
        "unrestricted",
    )
    rejected(
        "changed erosion parameter",
        lambda: gw7.run(
            source, versions, candidate, **(params | {"generated_bed": (1e-5, 19.0)})
        ),
        "differs",
    )
    assert inventory(versions) == before
    # A report from the wrong generation must not replace the current set.
    check = reports.verify

    def invalid_report(output, *args):
        path = output / "interchange/gauge_groundwater.parquet"
        table = pq.read_table(path)
        pq.write_table(table.replace_schema_metadata({"schema": "old"}), path)
        check(output, *args)

    with patch.object(reports, "verify", invalid_report):
        rejected(
            "stale gauge schema",
            lambda: gw7.run(source, versions, candidate, reuse=True, **params),
            "incompatible groundwater gauge",
        )
    assert inventory(versions) == before
    # Changing only aquifer storage must leave the hill files, channel
    # hydraulic history and sediment invariant. Capture actual CLI calls.
    revised = params | {"aquifer": params["aquifer"] | {"initial_storage_mm": 0.0}}
    with patch.object(gw7, "_execute", wraps=gw7._execute) as observed:
        rerun = gw7.run(source, versions, candidate, reuse=True, **revised)
    assert [c.args[0][1] for c in observed.call_args_list] == ["watershed"]
    assert (rerun / "hill-owner").read_text() == active.name
    assert inventory(active / "passes") == passes and not (rerun / "passes").exists()
    for row in tomllib.loads((rerun / "runs/pw0.run.toml").read_text())["inputs"][
        "hillslopes_block"
    ]:
        assert (rerun / "runs" / row["pass_file"]).samefile(
            active / "passes" / f"H{row['hillslope_id']}.hbp"
        )
    check_reference(active, "control")
    check_reference(rerun, "dilution")
    first = combined(active)
    second = combined(rerun)
    assert (
        first["watershed"] != second["watershed"]
        and first["gauge_m3"] > second["gauge_m3"]
    )
    assert (
        first["routed_m3"] == second["routed_m3"]
        and first["sediment_kg"] == second["sediment_kg"]
    )
    for name in ("reach_groundwater", "sediment.channel.daily", "soil_pw0"):
        rel = f"output/interchange/{name}.parquet"
        assert digest(active / rel) == digest(rerun / rel)
    print("reused all hills", second, flush=True)
    # Reject rollback if a prior result has been altered. Use a copy.
    damaged = root / "corrupt"
    shutil.copytree(project, damaged)
    path = damaged / "output/H1.hbp"
    path.write_bytes(path.read_bytes() + b"!")
    rejected(
        "changed backup",
        lambda: replace(backup, project=damaged).rollback(versions),
        "Forest",
    )
    assert (versions / "current").read_text() == rerun.name
    assert backup.rollback(versions) == project
    assert not (versions / "current").exists() and inventory(project) == prior
    restored = root / "restored"
    shutil.copytree(project / "runs", restored / "runs")
    old(restored)
    actual = inventory(restored)
    diff = [p for p, h in prior.items() if actual.get(p) != h]
    assert inventory(restored) == prior, diff
    print("legacy rerun matches", len(prior), flush=True)

    def fingerprint(inv):
        return hashlib.sha256(
            json.dumps(inv, sort_keys=True, separators=(",", ":")).encode()
        ).hexdigest()

    summary = {
        "legacy_files": len(prior),
        "legacy_binary": digest(released),
        "sidecars": {file.name: digest(file) for file in sorted(pair.glob("*.json"))},
        "source_commit": candidate.commit,
        "explicit_hourly_pack": clean_hourly_pack(),
        "gw6_matches": ["control", "dilution"],
        "original": fingerprint(prior),
        "restored": fingerprint(inventory(restored)),
        "passes": {k: v for k, v in passes.items() if k.endswith(".hbp")},
        "migrated": first,
        "reroute": second,
        "extensions": digest(Path(reader.__file__)),
        "executable": digest(candidate.router),
    }
    (root / "evidence.json").write_text(
        json.dumps(summary, indent=2, sort_keys=True) + "\n"
    )


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run with assertions enabled")
    execute()
