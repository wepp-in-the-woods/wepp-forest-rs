"""Package the local release build in scratch space and replay Grand Lake on Linux."""
import argparse
import csv
from datetime import datetime, timezone
import hashlib
import json
import math
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
import tomllib

import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools"))
from release_sidecars import write_pair  # noqa: E402


def package(folder):
    roles = [folder / ("wepp_forest_rs_261219" + suffix) for suffix in ("", "_hill")]
    for path in roles:
        shutil.copy2(ROOT / "target/release/wepp-forest-rs", path)
    rev = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    paths = write_pair(folder, "261219", rev, "feature/pollutants-v1", stamp, candidate=True)
    for path, binary, role in zip(paths, roles, ["watershed", "hillslope"], strict=True):
        data = json.loads(path.read_text())
        assert data["binary_role"] == role and data["binary_name"] == binary.name
        assert data["sha256"] == hashlib.sha256(binary.read_bytes()).hexdigest()
        assert data["features"] == json.loads(subprocess.check_output([binary, "capabilities", "--json"]))
    print(rev, data["sha256"])
    return roles


def check_wepppy(roles):
    from wepp_runner import forest_release
    from wepp_runner.wepp_binary_capabilities import read_binary_capabilities
    from wepp_runner.wepp_runner import _load_binary_release_metadata

    installed = Path(forest_release.__file__).resolve().parent / "bin"
    for name in ("wepp_261210", forest_release.RELEASE):
        features = read_binary_capabilities(str(installed / name), str(installed / (name + "_hill")))
        assert not features.get("pollutants_supported")
        print(name, features)
    for path in roles:
        assert _load_binary_release_metadata(str(path))["features"]["pollutants_version"] == 1
    sidecar = roles[1].with_suffix(".json")
    original = sidecar.read_bytes()
    for patch, expected in [({}, "Unverified Forest"), ({"binary_role": "watershed"}, "binary_role"),
                            ({"sha256": "0" * 64}, "sha256")]:
        sidecar.write_text(json.dumps(json.loads(original) | patch))
        try:
            read_binary_capabilities(*map(str, roles))
        except ValueError as exc:
            assert expected in str(exc), exc
        else:
            raise AssertionError("unexpected candidate selection")
        finally:
            sidecar.write_bytes(original)
    print("WEPPpy read both sidecars and rejected the unpinned, wrong-role and bad-hash pairs")


def check_wepppy_reports(output):
    from wepppy.wepp.interchange.interchange_documentation import _summarize_file

    for report in ("hill", "channel", "outlet"):
        path = output / "interchange" / f"pollutant.{report}.parquet"
        summary = _summarize_file(path, "Hillslope-derived load")
        assert all(key in summary for key in ("constituent_id", "total_kg", "TP", "NO3_N"))
    print("WEPPpy preview read the schemas and both IDs from all three reports")


def prepare(folder, count, repeat):
    for part in ("examples/run-files", "examples/delicate-game", "tests/fixtures/channel-runon"):
        shutil.copytree(ROOT / part, folder / part, ignore=shutil.ignore_patterns("output"))
    deck = folder / "examples/run-files"
    (deck / "phosphorus.txt").write_text("ignored legacy file\n")
    if count:
        hill = deck / "p1.run.toml"
        hill.write_text(hill.read_text().replace("[inputs]", '[inputs]\npollutants = "pollutants.toml"'))
        panel = deck / "pollutants.toml"
        if count != 2:
            head, tp, _ = panel.read_text().split("[[constituent]]")
            panel.write_text(head + "[[constituent]]" + tp + "".join(
                "[[constituent]]" + tp.replace('id = "TP"', f'id = "P{i:03d}"')
                for i in range(1, count)))
    if repeat:
        climate = deck / "p1.cli"
        lines = climate.read_text().splitlines()
        header = lines[:15]
        header[4] = "40.27 -105.83 2554 40 2000 2"
        for year in (2000, 2001):
            for line in lines[15:]:
                fields = line.split()
                fields[2] = str(year)
                # Keep the New Year storm liquid and supply all rain explicitly.
                fields[3:] = "0 0 0 0 11 1 180 2 170 -2".split()
                header.append(" ".join(fields))
                if year == 2000 and fields[:2] == ["28", "2"]:
                    fields[0] = "29"
                    header.append(" ".join(fields))
        climate.write_text("\n".join(header) + "\n")
        for name in ("p1.run.toml", "pw0.run.toml"):
            path = deck / name
            path.write_text(path.read_text().replace("years = 1", "years = 2"))
        with (deck / "p1.run.toml").open("a") as stream:
            stream.write("\n[[inputs.rain_events]]\nstart_day = 366\nstart_s = 84600\n"
                         "duration_s = 3600\ndepth_mm = 80\n")
    return deck


def check_groundwater(root, roles):
    # Keep only the groundwater coefficient. Compare the same pass with
    # admission at 1 ha and bypass at a threshold above the entire basin.
    deck = prepare(root / "base", 1, False)
    panel = deck / "pollutants.toml"
    panel.write_text(panel.read_text().replace("0.003", "0.0").replace("0.004", "0.0")
                     .replace("1000.0", "0.0"))
    for name in ("p1.run.toml", "pw0.run.toml"):
        path = deck / name
        path.write_text(path.read_text().replace("[inputs]", '[inputs]\ngwcoeff = "gwcoeff.txt"'))
    gw = deck / "gwcoeff.txt"
    gw.write_text("200.0\n0.04\n0.0\n1.0\n")
    output = deck / "output"
    subprocess.run([roles[1], "hillslopes", output, deck / "p1.run.toml"], check=True)
    hill = pq.read_table(output / "interchange/pollutant.hill.parquet").to_pylist()[0]
    assert hill["total_kg"] == hill["baseflow_kg"] > 0
    flows = pq.read_table(output / "interchange/H.pass.parquet").to_pylist()
    assert any(h["gwbfv"] > 0 and h["event"] == "NO EVENT" for h in flows)
    for threshold in (1, 100):
        gw.write_text(f"200.0\n0.04\n0.0\n{threshold}.0\n")
        dest = deck / str(threshold)
        subprocess.run([roles[0], "watershed", deck / "pw0.run.toml", dest], check=True)
        rows = pq.read_table(dest / "interchange/pollutant.outlet.parquet").to_pylist()
        delivered = math.fsum(r["total_kg"] for r in rows)
        print("baseflow only, threshold ha, hill kg, outlet kg", threshold, hill["total_kg"], delivered)
        assert 0 < delivered <= hill["total_kg"] if threshold == 1 else delivered == 0


def check_tile(root, binary, forest):
    from convert_run import stage_control
    runs = root / "tile"
    runs.mkdir()
    source = "docs/ablation/20261207_tile_drain_hydraulics/artifacts/repro/inputs"
    for ext in ("man", "run", "slp", "sol", "cli"):
        data = subprocess.check_output(["git", "-C", forest, "show", f"21b838a04:{source}/p2.{ext}"])
        (runs / f"p2.{ext}").write_bytes(data)
    (runs / "wepp_ui.txt").touch()
    path = stage_control(runs / "p2.run")
    path.write_text(path.read_text().replace("[inputs]", '[inputs]\npollutants = "pollutants.toml"'))
    shutil.copy(ROOT / "examples/run-files/pollutants.toml", runs)
    subprocess.run([binary, "hillslopes", runs / "output", path], check=True)
    directory = runs / "output/interchange"
    hills = pq.read_table(directory / "pollutant.hill.parquet").to_pylist()
    flows = pq.read_table(directory / "H.pass.parquet").to_pylist()
    tile = math.fsum(h["drrunv"] for h in flows)
    assert tile > 0 and len(hills) == 10
    print("tile volume m³", tile)
    for h in hills:
        rate = 0.004 if h["constituent_id"] == "TP" else 1.2
        lateral = math.fsum(math.floor(r[k] / 1e-9 + .5) * 1e-9 for r in flows
                            if r["year"] == h["year"] for k in ("sbrunv", "drrunv"))
        assert math.isclose(h["lateral_kg"], lateral * rate / 1000,
                            rel_tol=len(flows) * sys.float_info.epsilon)


def verify(deck, count, repeat):
    directory = deck / "output/interchange"
    files = sorted(directory.glob("pollutant.*"))
    expected = ["channel", "hill", "outlet"] if count else []
    assert [p.name for p in files] == [f"pollutant.{name}.parquet" for name in expected]
    if not count:
        return [0, 0, 0]
    panel = tomllib.loads((deck / "pollutants.toml").read_text())["constituent"]
    ids = sorted(c["id"] for c in panel)
    assert len(set(ids)) == count
    years = {2000: 366, 2001: 365} if repeat else {1: 365}
    tables = [pq.read_table(p) for p in files]
    for t in tables:
        assert t.schema.metadata[b"schema_version"] == b"1"
        assert [f.name for f in t.schema if f.nullable] == (
            ["dissolved_mg_l", "total_mg_l"] if "julian" in t.column_names else [])
    channels, hills, days = [t.to_pylist() for t in tables]
    keys = [(y, p) for y in years for p in ids]
    for rows in (channels, hills):
        assert [(r["year"], r["constituent_id"]) for r in rows] == keys
    assert [(d["year"], d["julian"], d["constituent_id"]) for d in days] == [
        (y, j, p) for y, n in years.items() for j in range(1, n + 1) for p in ids]
    assert any(d["discharge_m3"] == 0 for d in days)
    for d in days:
        q = d["discharge_m3"]
        for phase in ("total", "dissolved"):
            kg = d[phase + "_kg"]
            value = d[phase + "_mg_l"]
            assert math.isclose(value, kg * 1000 / q) if q else value is None and kg == 0
    # Allow one rounding per addend for sums and five classes x 144 exchanges per day.
    eps = sys.float_info.epsilon
    suspended = {}
    with (directory.parent / "bed_storage.csv").open() as stream:
        network = [r for r in csv.DictReader(stream) if r["element"] == "0"]
    for year, length in years.items():
        period = [r for r in network if int(r["year"]) == year]
        assert len(period) == length * 5
        for k in range(1, 6):
            rows = [r for r in period if int(r["class"]) == k]
            assert len(rows) == length
            stock = 0.
            for r in rows:
                opening = float(r["opening_hill_kg"]) + float(r["opening_suspended_hill_kg"])
                if int(r["day"]) > 1:
                    assert opening == stock
                stock = float(r["closing_hill_kg"]) + float(r["closing_suspended_hill_kg"])
                supply = opening + float(r["local_hill_kg"])
                assert math.isclose(supply, stock + float(r["out_hill_kg"]), rel_tol=eps * 144 * 2)
        suspended[year] = math.fsum(float(r["closing_suspended_hill_kg"]) for r in period[-5:])
    print("year-end suspended hill kg", suspended)
    if repeat:
        assert suspended[2000] > 0.
    for i, row in enumerate(channels):
        series = [d for d in days[i % count::count] if d["year"] == row["year"]]
        for field in ("discharge_m3", "dissolved_kg", "particulate_kg", "total_kg"):
            assert math.isclose(math.fsum(d[field] for d in series), row[field],
                                rel_tol=eps * len(series)), field
        opening = channels[i-count]["hillslope_sediment_end_kg"] if i >= count else 0.
        end = row["hillslope_sediment_end_kg"]
        assert row["hillslope_sediment_change_kg"] == end - opening
        assert end == channels[i - i % count]["hillslope_sediment_end_kg"]
        if row["constituent_id"] == "NO3_N":
            assert row["particulate_kg"] == 0.
        else:
            before = suspended.get(row["year"] - 1, 0.)
            supply = hills[i]["particulate_kg"] + (opening + before) / 1000
            residual = supply - row["particulate_kg"] - (end + suspended[row["year"]]) / 1000
            assert abs(residual) <= eps * len(series) * 5 * 144 * supply
            if row["constituent_id"] == "TP":
                print("TP", row, "particulate residual", residual)
    if count == 2:
        print("hills", hills, "nitrate", channels[0])
        # Cold start. Reconstruct TP from independent run and water reports.
        water = pq.read_table(directory / "chanwb.parquet").to_pylist()
        flows = pq.read_table(directory / "H.pass.parquet").to_pylist()
        stored = lost = worst = uncertainty = 0.
        for daily, w, h in zip(days[ids.index("TP")::count], water, flows, strict=True):
            def volume(key):
                return math.floor(h[key] / 1e-9 + .5) * 1e-9
            assert h["gwbfv"] == 0
            mass = stored + (3 * volume("runvol") + 4 * (volume("sbrunv") + volume("drrunv"))) / 1e6
            q, stock, loss = [w[f"{field} (m^3)"] for field in ("Outflow", "Storage", "Loss")]
            destinations = q + stock + max(loss, 0.)
            concentration = mass / destinations if destinations else 0.
            stored = concentration * stock
            removed = concentration * max(loss, 0.)
            lost += removed
            diff = mass - stored - removed - daily["dissolved_kg"]
            worst = max(worst, abs(diff))
            # CHANWB stores closing m³ at REAL precision. MC4 and the
            # tracer keep binary64. Propagate the stock rounding bound.
            rounding = concentration * stock * 2**-24
            assert abs(diff) <= uncertainty + rounding + mass * eps * len(water), (daily, diff)
            uncertainty = (uncertainty * stock / destinations if destinations else 0.) + rounding
        residual = math.fsum(h["dissolved_kg"] for h in hills if h["constituent_id"] == "TP") - (
            math.fsum(d["dissolved_kg"] for d in days if d["constituent_id"] == "TP") + stored + lost)
        print("water", water[0], "max daily residual", worst, "lost", lost, "stored", stored,
              "period residual", residual)
    return [p.stat().st_size for p in files]


def replay(root, roles, count, repeat=False):
    deck = prepare(root / (str(count) + ("-repeat" if repeat else "")), count, repeat)
    output = deck / "output"
    peak = 0
    start = time.perf_counter()
    for command in ([roles[1], "hillslopes", output, deck / "p1.run.toml"],
                    [roles[0], "watershed", deck / "pw0.run.toml", output, "--threads", "1"]):
        rss = root / "rss"
        subprocess.run(["/usr/bin/time", "-f", "%M", "-o", rss, *command],
                       cwd=deck, check=True, stdout=subprocess.DEVNULL)
        peak = max(peak, int(rss.read_text()))
    elapsed = time.perf_counter() - start
    if count and not repeat:
        baseline = root / "0/examples/run-files/output"
        for path in baseline.rglob("*"):
            if path.is_file() and path.suffix != ".hbp":
                assert path.read_bytes() == (output / path.relative_to(baseline)).read_bytes(), path
    sizes = verify(deck, count, repeat)
    print("IDs, HBP, channel, hill, outlet, KiB, s", count, (output / "H1.hbp").stat().st_size,
          *sizes, peak, round(elapsed, 3))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--wepppy", action="store_true", help="also check the pinned WEPPpy checkout")
    parser.add_argument("--baseline", type=Path, help="pre-feature binary for a byte comparison")
    parser.add_argument("--forest", type=Path, help="Forest checkout with the pinned tile fixture")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)
        pair = package(root)
        if args.wepppy:
            check_wepppy(pair)
        for size in (0, 1, 2, 50, 100):
            replay(root, pair, size)
        if args.wepppy:
            check_wepppy_reports(root / "2/examples/run-files/output")
        if args.baseline:
            original = root / "0/examples/run-files"
            (original / "phosphorus.txt").unlink()
            (original / "output").rename(original / "candidate")
            binary = args.baseline.resolve()
            subprocess.run([binary, "hillslopes", "output", "p1.run.toml"], cwd=original, check=True)
            subprocess.run([binary, "watershed", "pw0.run.toml", "output", "--threads", "1"],
                           cwd=original, check=True)
            def contents(folder):
                return {p.relative_to(folder): p.read_bytes() for p in folder.rglob("*") if p.is_file()}
            assert contents(original / "output") == contents(original / "candidate")
            print("Disabled run matches the pre-feature binary byte for byte")
        replay(root, pair, 2, repeat=True)
        check_groundwater(root, pair)
        if args.forest:
            check_tile(root, pair[1], args.forest)
