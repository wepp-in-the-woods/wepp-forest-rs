"""Repeat or audit the full-basin, two-rule phase profile and deterministic refinement."""

import argparse
import hashlib
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
from run import BOUNDS, CONTROLS, HERE, MODES, SPRING, configure, name, simulate

sys.path.insert(0, str(SPRING))
from audit import trial_outlet
from score import daily, flow, observations
from standard import digest

STEPS = (0.5, 0.25, 0.125, 0.0625, 0.03125)


def validate_inputs(archive, work, rule, value, mode, control):
    """Check all source files at the replay boundary, including the channel run."""
    original = archive / "P25/full" / MODES[mode] / "runs"
    folder = work / "full" / MODES[mode]
    files = folder / "runs"
    h = hashlib.sha256()
    manifest = pd.read_csv(folder / "passes.csv", index_col="hill").sort_index()
    assert manifest.index.tolist() == list(range(1, 602))
    paths = sorted(p.name for p in original.iterdir())
    assert len(paths) == 3015 and paths == sorted(p.name for p in files.iterdir())
    for file in paths:
        expected = (original / file).read_bytes()
        if file.endswith(".run.toml") or file == "width.toml":
            if control:
                if rule == "HP":
                    expected = expected.replace(
                        b"[inputs.snow]",
                        b'[inputs.snow]\nprecipitation_phase = "harder_pomeroy_hourly"',
                    )
            else:
                expected = configure(expected, rule, value)
        actual = (files / file).read_bytes()
        assert actual == expected, file
        code = hashlib.sha256(actual)
        if file.endswith(".run.toml"):
            assert (
                manifest.at[int(file[1:].split(".")[0]), "deck_sha256"]
                == code.hexdigest()
            )
        h.update(file.encode() + b"\0" + code.digest())
    passes = hashlib.sha256("".join(manifest.hbp_sha256).encode()).hexdigest()
    return h.hexdigest(), passes


def metric(archive, root, hp, rule, x, mode, step, gauge):
    control = x == CONTROLS[rule]
    if control:
        work = hp if rule == "HP" else archive / "P25"
    else:
        work = root / name(rule, x)
    full = work / "full"
    case = full / MODES[mode]
    model = digest(full / "model")
    assert (case / "model.sha256").read_text().strip() == model
    if not control:
        assert model == digest(root / "model")
    inputs, passes = validate_inputs(archive, work, rule, x, mode, control)
    outlet = full / (MODES[mode] + ".csv")
    if not control:
        checks = trial_outlet(work, MODES[mode], outlet if outlet.exists() else None)
        assert checks["min_volume_minus_peak_halfstep_m3"] >= 0
    q = daily(outlet).volume_m3 / 86400
    assert q.index.equals(gauge.index) and np.isfinite(q).all()
    scores = flow(q, gauge)
    if control:
        old = pd.read_csv(HERE.parent / "basin/scores.csv")
        code = ("H" if rule == "HP" else "") + mode
        baseline = old[(old.period == "daily") & (old.model == code)].iloc[0]
        np.testing.assert_allclose(
            list(scores.values()), baseline[list(scores)].astype(float), rtol=1e-9
        )
    return dict(
        rule=rule,
        mode=mode,
        value_c=x,
        step_c=step,
        control=control,
        **scores,
        monthly_joint=flow(q.resample("MS").mean(), gauge.resample("MS").mean())[
            "joint"
        ],
        model_sha256=model,
        inputs_sha256=inputs,
        passes_sha256=passes,
        outlet_sha256=digest(outlet),
    )


def rank(r):
    return (r["joint"], r["nse"], r["control"], -r["value_c"])


def peaks(rows):
    """Local maxima include one-sided endpoints. Equal neighbors both qualify."""
    keys = sorted(rows)
    return [
        x
        for i, x in enumerate(keys)
        if all(
            rows[x]["joint"] >= rows[y]["joint"] for y in keys[max(0, i - 1) : i + 2]
        )
    ]


def profile(batch):
    results = {r: {} for r in BOUNDS}
    traces = []
    for step in STEPS:
        trials = []
        for rule, (lo, hi) in BOUNDS.items():
            done = results[rule]
            if not done:
                values = [float(x) for x in np.arange(lo, hi + step, step)]
            else:
                values = sorted(
                    {
                        x + dx
                        for x in peaks(done)
                        for dx in (-step, step)
                        if lo <= x + dx <= hi and x + dx not in done
                    }
                )
            trials.extend((rule, x, "D", step) for x in values)
        if step == STEPS[0]:
            trials.sort(key=lambda t: (t[1] % 1, t[1] - BOUNDS[t[0]][0], t[0]))
        for r in batch(trials):
            results[r["rule"]][r["value_c"]] = r
        for rule, done in results.items():
            best = max(done.values(), key=rank)
            x = best["value_c"]
            traces.append(
                {
                    "rule": rule,
                    "step_c": step,
                    "n": len(done),
                    "best_c": x,
                    "joint": best["joint"],
                    "left": max((y for y in done if y < x), default=None),
                    "right": min((y for y in done if y > x), default=None),
                }
            )
    paired = []
    for rule, done in results.items():
        x = max(done.values(), key=rank)["value_c"]
        order = sorted(done)
        i = order.index(x)
        for y in sorted({CONTROLS[rule], *order[max(0, i - 1) : i + 2]}):
            paired.append((rule, y, "S", done[y]["step_c"]))
    batch(paired)
    return traces


def main(args):
    archive, root, hp = args.archive, args.root, args.hp
    gauge = observations()[0].mean_m3_s
    records = []

    def batch(trials):
        jobs = []
        out = []

        def record(job, params):
            if job:
                job.result()
            rule, x, mode, _step = params
            if x != CONTROLS[rule]:
                log = root / name(rule, x) / (mode + ".log")
                assert "Exit status: 0" in log.read_text(), log
            row = metric(archive, root, hp, *params, gauge)
            print(rule, x, mode, row["joint"], flush=True)
            out.append(row)
            records.append(row)
            pd.DataFrame(records).to_csv(root / "response.csv", index=False)

        with ThreadPoolExecutor(2) as pool:
            for rule, x, mode, step in trials:
                if x == CONTROLS[rule]:
                    record(None, (rule, x, mode, step))
                    continue
                work = root / name(rule, x)
                log = work / (mode + ".log")
                job = None
                if not log.exists() and args.simulate:
                    print("Starting", rule, x, mode, flush=True)
                    job = pool.submit(
                        simulate, archive, root, rule, x, mode, args.workers
                    )
                if jobs:
                    record(*jobs.pop())
                if args.simulate:
                    # Pipeline the next hill batch with routing only.
                    while not log.exists() or "routing " not in log.read_text():
                        if job and job.done():
                            job.result()
                        if log.exists() and "Exit status:" in log.read_text():
                            raise RuntimeError(log)
                        time.sleep(10)
                jobs.append((job, (rule, x, mode, step)))
        for job, params in jobs:
            record(job, params)
        return out

    traces = profile(batch)
    pd.DataFrame(traces).to_csv(root / "convergence.csv", index=False)
    print("Search complete", flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    for arg in ["archive", "root", "hp"]:
        ap.add_argument(arg, type=Path)
    ap.add_argument("--simulate", action="store_true")
    ap.add_argument("--workers", type=int, default=44)
    main(ap.parse_args())
