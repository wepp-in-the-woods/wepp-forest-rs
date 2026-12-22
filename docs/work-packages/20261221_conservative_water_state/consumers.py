"""Check reported products against clean binaries and balance species in kg."""

import csv
import io
import hashlib
import subprocess
import sys
import tempfile
from contextlib import ExitStack
from pathlib import Path
from statistics import median

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "20261221_hydrology_hardening"))
from results import (
    checks,
    work,
    same_daily,
    folder,
    writer,
    native,
    DEVELOPMENT,
    CHALLENGE,
)
from bench import prepare, stage_control

PAIRS = [("base", "fixed"), ("parent-20", "candidate-20"), ("parent-5", "candidate-5")]


def digest(root, mode):
    with (root / mode.partition("-")[0]).open("rb") as binary:
        return hashlib.file_digest(binary, "sha256").hexdigest()


def harvest(root, dest):
    with ExitStack() as stack:
        out = writer(stack, dest, "harvest.csv")
        ref = None
        for modes in PAIRS:
            for name in modes:
                path = root / "harvest" / name
                cmd, run, env = prepare(root, path, 1, name, daily=True)
                cmd[-1] = stage_control(run, csv_view="harvest")
                r = subprocess.run(
                    cmd,
                    cwd=run.parent,
                    env=env,
                    text=True,
                    capture_output=True,
                    check=True,
                )
                events = list(csv.reader(r.stdout.splitlines()))[1:]
                assert events
                keys = [row[:-1] for row in events]
                if ref is None:
                    ref = keys
                assert keys == ref
                out.writerows([name, *row] for row in events)


def chemistry(root, dest):
    with tempfile.TemporaryDirectory() as tmp, ExitStack() as stack:
        out = writer(stack, dest, "chemistry.csv")
        checks.evidence.work = Path(tmp)
        for idx in (1617, 1660):
            p = Path(tmp) / str(idx)
            p.mkdir()
            for dx in ("", "-20", "-5"):
                a, b = [
                    root / "hist" / str(idx) / (mode + dx) / "budget.csv"
                    for mode in ["prior", "audited"]
                ]
                with a.open() as left, b.open() as right:
                    for x, y in zip(
                        csv.DictReader(left), csv.DictReader(right), strict=True
                    ):
                        assert all(
                            x[k] == y[k]
                            for k in [
                                "ofe",
                                "year",
                                "julian_day",
                                "species",
                                "operations",
                            ]
                        )
                for label, src in [("control", a), ("trial", b)]:
                    link = p / (label + ".wq.csv")
                    link.unlink(missing_ok=True)
                    link.symlink_to(src)
                buf = io.StringIO()
                checks.evidence.chemistry(idx, csv.writer(buf))
                for r in csv.reader(buf.getvalue().splitlines()):
                    out.writerow(
                        [
                            dx[1:] or "fixed",
                            idx,
                            "parent" if r[1] == "control" else "candidate",
                            *r[2:],
                        ]
                    )


def diagnostics(root, dest):
    with ExitStack() as stack:
        out = writer(
            stack,
            dest,
            "diagnostics.csv",
            "id,mode,sha256,wall_s,cpu_s,rss_kib,exit,complete",
        )
        runs = [
            line.split()
            for name in ("oldruns", "newruns")
            for line in (root / name).read_text().splitlines()
        ]
        assert len(runs) == len({(r[0], r[1]) for r in runs}) == 112
        for r in sorted(runs):
            assert r[2] == digest(root, r[1]) and r[-2:] == ["0", "True"]
            out.writerow(r)
        for i in [*DEVELOPMENT, *CHALLENGE]:
            d = root / "hist" / str(i)
            work.compare(d / "control", d / "plain")
            series = "daily" if i in DEVELOPMENT else "check"
            same_daily(
                folder(root, series, i, "control"), folder(root, series, i, "plain")
            )
            for old, new in PAIRS:
                suffix = new.removeprefix("candidate") if new != "fixed" else ""
                work.compare(d / old, d / ("prior" + suffix))
                work.compare(d / new, d / ("audited" + suffix))
            print("Matched", i, flush=True)


def scores(root, dest):
    with ExitStack() as stack:
        summary = writer(
            stack,
            dest,
            "scores.csv",
            "series,mode,reference,id,median_ratio,p95_decks,worst_pair,pooled,wall_s,cpu_s,rss_kib",
        )
        for series in ("final", "common"):
            source = root / series / "raw.csv"
            rows = list(csv.DictReader(source.read_text().splitlines()))
            (dest / (series + ".csv")).write_bytes(source.read_bytes())
            ids = DEVELOPMENT if series == "final" else (1617, 1660)
            obs = {(r["mode"], int(r["id"]), int(r["rep"])): r for r in rows}
            assert len(rows) == len(obs) == 9 * 4 * len(ids)
            for (name, i, rep), r in obs.items():
                assert (
                    r["sha256"] == digest(root, name)
                    and r["complete"] == "True"
                    and r["exit"] == "0"
                )
                if name != "native":
                    ref = (
                        root / "hist" / str(i) / name
                        if series == "final"
                        else folder(root, series, i, name)
                    )
                    work.compare(ref, folder(root, series, i, name, rep))
            for old, new in [("control", "plain"), *PAIRS]:
                for ref in dict.fromkeys([old, "native", "plain"]):
                    if new == ref:
                        continue
                    all_x, all_y, ratios = [], [], []
                    for i in ids:

                        def samples(mode, key="wall_s"):
                            return [float(obs[mode, i, j][key]) for j in range(1, 4)]

                        x, y = samples(new), samples(ref)
                        pairs = [a / b for a, b in zip(x, y)]
                        all_x.extend(x)
                        all_y.extend(y)
                        ratios.append(median(pairs))
                        summary.writerow(
                            [
                                series,
                                new,
                                ref,
                                i,
                                ratios[-1],
                                "",
                                max(pairs),
                                sum(x) / sum(y),
                                median(x),
                                median(samples(new, "cpu_s")),
                                int(max(samples(new, "rss_kib"))),
                            ]
                        )
                    summary.writerow(
                        [
                            series,
                            new,
                            ref,
                            "all",
                            median(ratios),
                            max(ratios),
                            max(a / b for a, b in zip(all_x, all_y)),
                            sum(all_x) / sum(all_y),
                            "",
                            "",
                            "",
                        ]
                    )
    native(root, dest)


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Use assertions")
    root, dest = map(lambda x: Path(x).resolve(), sys.argv[1:3])
    dest.mkdir(exist_ok=True)
    if sys.argv[3:] == ["scores"]:
        scores(root, dest)
    else:
        diagnostics(root, dest)
        chemistry(root, dest)
        harvest(root, dest)
