"""Independent reductions, deck and output fingerprints for the manual D7a replay."""

import csv
import hashlib
import json
import math
from pathlib import Path
import statistics
import sys
from cases import completed, ARCHIVE, CASES, HERE, case_path, digest


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def verify_inputs(work):
    names = [*CASES, "Q25"]
    inputs = {k: digest(case_path(work, k) / "runs") for k in names}
    for suffix in ["25", "10L", "25L"]:
        assert inputs["D" + suffix] == inputs["P" + suffix]
    assert inputs["base"] == inputs["previous"]
    source = (case_path(work, "base") / "sources.csv").read_text()
    assert all(
        (case_path(work, k) / "sources.csv").read_text() == source for k in CASES
    )
    (HERE / "soils.csv").write_text(source)
    for k in names:
        case = case_path(work, k)
        assert (case / "runs/../output").samefile(case / "output")
        assert len(list((case / "runs").glob("*.run.toml"))) == 601
    files = [
        "hills",
        "prev",
        "d6",
        "patched-previous",
        "route",
        "prior_route",
        "producer/target/release/cligen",
    ]
    meta = dict(
        inputs=inputs,
        binaries={f: sha(work / f) for f in files},
        n5=digest(ARCHIVE / "runs"),
    )
    (HERE / "inputs.json").write_text(json.dumps(meta, indent=2) + "\n")


def read(path):
    with path.open() as f:
        return list(csv.DictReader(f))


def check_files(work):
    results = []
    for key in ["N5", *completed(work)]:
        case = ARCHIVE if key == "N5" else case_path(work, key)
        rows = read(case / "audit.csv")
        assert len(rows) == 601 and {int(x["hill"]) for x in rows} == set(range(1, 602))
        for x in rows:
            h = case / "output" / ("H" + x["hill"] + ".hbp")
            assert x["pass_sha256"] == sha(h) and h.samefile(
                case / "hills" / x["hill"] / h.name
            )
        results.append(
            dict(
                run=key,
                pass_list=hashlib.sha256(
                    "".join(r["pass_sha256"] for r in rows).encode()
                ).hexdigest(),
                outlet=sha(case / "out/interchange/chanwb.parquet"),
                survey=sha(case / "survey.npz"),
                ledger=sha(case / "all.parquet"),
            )
        )
    with (HERE / "outputs.csv").open("w") as f:
        writer = csv.DictWriter(f, fieldnames=list(results[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(results)
    for key, hill, folder in [
        ("Q25", 1, "h4smoke/out"),
        ("P25", 44, "prev44"),
        ("D25", 44, "d644"),
    ]:
        baseline = work / folder
        files = [p for p in baseline.rglob("*") if p.is_file()]
        assert len(files) == 11
        for p in files:
            assert sha(p) == sha(
                case_path(work, key) / f"hills/{hill}" / p.relative_to(baseline)
            ), p


def fit():
    daily = read(HERE / "daily.csv")
    assert len(daily) == 16802
    results = read(HERE / "scores.csv")
    deltas = []
    for row in results:
        period = row["period"]
        if period[:4] in ["1980", "1981", "1982"]:
            series = [d for d in daily if d["date"][:4] >= period[:4]]
        else:
            assert period in {"Unestimated", "Clean", "N5 measured", "N5 clean"}, period
            series = [
                d
                for d in daily
                if d["estimated"] == "False"
                and (not period.startswith("N5") or d["date"][:4] >= "1982")
                and ("clean" not in period.lower() or d["native_flag"] == "False")
            ]
        obs = [float(r["obs"]) for r in series]
        sim = [float(r[row["model"]]) for r in series]
        delta = math.fsum(x - y for x, y in zip(sim, obs, strict=True)) * 0.0864
        assert math.isclose(delta, float(row["volume_error_Mm3"]), abs_tol=0.000001)
        if row["step"] == "monthly":
            import itertools

            def monthly(v):
                return [
                    statistics.fmean(x for _, x in g)
                    for _, g in itertools.groupby(
                        zip(series, v, strict=True), lambda item: item[0]["date"][:7]
                    )
                ]

            sim, obs = monthly(sim), monthly(obs)
        assert len(sim) == int(row["n"])
        nse = 1 - math.fsum((x - y) ** 2 for x, y in zip(sim, obs, strict=True)) / (
            statistics.variance(obs) * (len(obs) - 1)
        )
        kge = 1 - math.dist(
            (
                statistics.correlation(obs, sim),
                statistics.stdev(sim) / statistics.stdev(obs),
                statistics.mean(sim) / statistics.mean(obs),
            ),
            (1, 1, 1),
        )
        deltas.extend(
            [
                abs(nse - float(row["nse"])),
                abs(kge - float(row["kge"])),
                abs((nse + kge) / 2 - float(row["joint"])),
            ]
        )
    assert max(deltas) < 1e-8
    print(len(deltas), "statistics, maximum difference", max(deltas))


if __name__ == "__main__":
    work = Path(sys.argv[1]).resolve()
    if sys.argv[2] == "inputs":
        verify_inputs(work)
    else:
        check_files(work)
        fit()
