"""Build six real CLIGEN products with controlled synthetic meteorology."""

import argparse
import hashlib
import json
import math
import shutil
import subprocess
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq

HERE = Path(__file__).resolve().parent
H4 = "melodist_h4_v1"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def es(t):
    return 611 * math.exp(17.3 * t / (237.3 + t))


def td(vp):
    u = math.log(vp / 611)
    return 237.3 * u / (17.3 - u)


def endpoints(day, source, i):
    cold, warm = es(day["low"]), es(day["high"])
    vp = es(day["dew"])
    if source == "gridMET":
        return 45.0 + i % 10, 85.0 + i % 10, "provided"
    if source == "PRISM":
        # Controlled hPa inputs. Include negative implied pressure and reversal.
        low, high = (1.0, 15.0) if i == 1 else (3.0, 1.0) if i == 2 else (0.5, 3.0)
        a, b = 100 * (1 - high * 100 / warm), 100 * (1 - low * 100 / cold)
        if low <= high and 0 < a <= b <= 100:
            return a, b, "derived"
        status = "reversed" if low > high else "invalid_pair"
    else:
        status = "capped" if vp > cold else "derived"
    return min(100.0, 100 * vp / warm), min(100.0, 100 * vp / cold), status


def phase_reference(rh):
    # Solve the psychrometric residual directly by bisection in Pa and Celsius.
    def density(t):
        p = 611.15 * math.exp(22.452 * t / (272.55 + t)) if t <= 0 else es(t)
        return p * 0.01801528 / (8.31441 * (273.15 + t))

    lo, hi = -20.0, 1.0
    for _ in range(80):
        x = (lo + hi) / 2
        latent = 2834.1 - 0.29 * x - 0.004 * x * x if x < 0 else 2501 - 2.361 * x
        loss = (
            2.06e-5
            * (274.15 / 273.15) ** 1.75
            * 1000
            * latent
            * (density(x) - rh * density(1.0))
        )
        if (1.0 - x) * (0.000063 * 274.15 + 0.00673) > loss:
            lo = x
        else:
            hi = x
    ratio = 2.50286 * 0.125006**hi
    return [es(1.0) * rh, ratio / (1 + ratio)]


def run(args):
    root = args.cligen_root.resolve()
    handoff = root / "docs/work-packages/20261225-observed-hourly-contract/artifacts"
    station = root / "fixtures/mt-wilson-ca/ca046006.par"
    daily = handoff / "inputs/daily.prn.parquet"
    hourly = handoff / "inputs/hourly.parquet"
    template = handoff / "inp.yaml"
    result = {
        "inputs": {p.name: sha(p) for p in (station, daily, hourly, template)},
        "series": {},
    }
    files = []
    for source in ("gridMET", "Daymet", "PRISM"):
        rows = pq.read_table(daily).to_pylist()
        if source == "Daymet":
            for row in rows[::2]:
                row["dew"] = row["low"] - 3.0
        expected = [endpoints(row, source, i) for i, row in enumerate(rows)]
        for row, (a, b, _) in zip(rows, expected):
            if source == "Daymet":
                row["vp"] = es(row.pop("dew"))
            else:
                row.update(rh_lo=a, rh_hi=b)
        method = "daily_vp_v1" if source == "Daymet" else H4
        binding = (
            "vp_pa: vp"
            if source == "Daymet"
            else "tdew_c: dew\n    rhmin_pct: rh_lo\n    rhmax_pct: rh_hi"
        )
        spec = (
            template.read_text()
            .replace("daily_tdew_v1", method)
            .replace("tdew_c: dew", binding)
        )
        rec = {"method": method, "counts": {}, "examples": []}
        result["series"][source] = rec
        for i, (a, b, status) in enumerate(expected):
            rec["counts"][status] = rec["counts"].get(status, 0) + 1
            if i in (0, 1, 2, 424):
                rec["examples"].append([str(rows[i]["day"]), a, b, status])
        for version in ("v2", "v3"):
            job = args.out.resolve() / source / version
            job.mkdir(parents=True)
            shutil.copy(station, job / "station.par")
            daily_path = job / daily.name
            pq.write_table(pa.Table.from_pylist(rows), daily_path)
            if version == "v2":
                config = (
                    spec.split("  hourly:")[0].replace(
                        "observed_hourly_parquet_v1", "observed_parquet_v1"
                    )
                    + "output:"
                    + spec.split("output:")[1]
                )
            else:
                shutil.copy(hourly, job / hourly.name)
                config = spec
            (job / "inp.yaml").write_text(config)
            subprocess.run(
                [args.cligen.resolve(), "run", "inp.yaml"],
                cwd=job,
                check=True,
                stdout=subprocess.DEVNULL,
            )
            file = job / "site.cli.parquet"
            files.append(file)
            data = pq.read_table(file)
            print(source, version, len(data), flush=True)
            if version == "v2":
                baseline = data
                assert "hourly_air_c" not in data.column_names
            else:
                assert [
                    k for k in baseline.column_names if not data[k].equals(baseline[k])
                ] == ["run_id", "generation_profile"]
            assert len(data) == 731
            for row, (a, b, _), out in zip(
                rows, expected, data.to_pylist(), strict=True
            ):
                assert (
                    out["humidity_method"] == H4
                    and row["measured"] == out["source_observed"]
                )
                scalar = td(row["vp"]) if source == "Daymet" else row["dew"]
                for key, want in [
                    ("precip_mm", row["rain"]),
                    ("rhmin_pct", a),
                    ("rhmax_pct", b),
                    ("tdew_c", scalar),
                    ("tmin_c", row["low"]),
                    ("tmax_c", row["high"]),
                ]:
                    assert abs(out[key] - want) < 1e-10, (key, out[key], want)
                if version == "v3":
                    air = out["hourly_air_c"]
                    assert (
                        len(air) == 24
                        and min(air) == row["low"]
                        and max(air) == row["high"]
                    )
            rec[version] = {
                "config": sha(job / "inp.yaml"),
                "prepared": sha(daily_path),
                "product": sha(file),
            }
    witness = subprocess.check_output([args.reader, *files], text=True).splitlines()
    assert len(witness) == 2
    result["pressure_pa_and_snow_mm"] = [phase_reference(f) for f in (0.6, 0.9)]
    for line, (p, snow) in zip(witness, result["pressure_pa_and_snow_mm"]):
        a, b = map(float, line.split())
        assert abs(a - p) < 1e-9 and abs(b - snow) < 1e-8
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("cligen_root", "cligen", "reader", "out"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    report = run(args)
    (args.out / "weather.json").write_text(json.dumps(report, indent=2) + "\n")
