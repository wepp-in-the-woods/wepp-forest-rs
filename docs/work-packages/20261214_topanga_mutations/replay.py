"""Stage verified original Topanga inputs, replay both engines and check observers."""

import argparse
import hashlib
import json
import os
import subprocess
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

ENV = {k: v for k, v in os.environ.items() if not k.startswith("WEPP_")}
HASHES = {
    "plan.json": "b00731c1840e543be0cd4a4c8f06ade090b8b26c110cb68cd4d0db60f1a4da15",
    "inputs.json": "0714d38e17cc0524094003264ed37e61c62f7bf14c7a89282a423bcbe541b775",
}
SCENARIOS = ("undisturbed", "burned")


def sha(data):
    return hashlib.sha256(data).hexdigest()


def design(ref):
    for name, digest in HASHES.items():
        assert sha((ref / name).read_bytes()) == digest
    trials = json.loads((ref / "plan.json").read_text())["trials"]
    cases = {
        Path(s, f"h{h}", "baseline"): None for s in SCENARIOS for h in range(1, 141)
    }
    for trial in trials:
        if trial["eligibility"] != "eligible":
            assert trial["exclusion_reason"] == "paired_cover_direction_would_clip"
            continue
        key = Path(
            trial["scenario"],
            f"h{trial['hillslope_id']}",
            trial["family"] + "-" + trial["direction"],
        )
        assert key not in cases
        cases[key] = trial
    assert len(cases) == 1368 and len(trials) == 1120
    return cases


def stage(ref, root, key, trial, original):
    src = ref / "executions/observer" / key
    meta = json.loads((src / "terminal.json").read_text())
    assert meta["success"] and meta["label"] == key.name
    assert meta["changed_inputs"] == ([] if not trial else [trial["relative_input"]])
    if trial:
        mut = meta["mutation"]
        assert mut["before_sha256"] == trial["input_sha256"]
        assert mut["expected_value"] == trial["expected_value"]
        assert mut["after_sha256"] == meta["inputs_after"][trial["relative_input"]]
    runs = root / "runs"
    runs.mkdir(parents=True)
    for name, digest in meta["inputs_after"].items():
        assert meta["inputs_before"][name] == original[key.parts[0]]["sha256"][name]
        if name not in meta["changed_inputs"]:
            assert meta["inputs_before"][name] == digest
        data = (src / "runs" / name).read_bytes()
        assert sha(data) == digest
        (runs / name).write_bytes(data)
    (root / "output").mkdir()
    return sha(json.dumps(meta["inputs_after"], sort_keys=True).encode())


def forest(binary, root, deck):
    with deck.open("rb") as src, (root / "forest.log").open("wb") as out:
        subprocess.run(
            [binary],
            cwd=deck.parent,
            env=ENV,
            stdin=src,
            stdout=out,
            stderr=subprocess.STDOUT,
            check=True,
        )
    assert (
        b"WEPP COMPLETED HILLSLOPE SIMULATION SUCCESSFULLY"
        in (root / "forest.log").read_bytes()
    )
    files = {p.name: sha(p.read_bytes()) for p in (root / "output").iterdir()}
    assert len(files) == 7
    return files


def rust(binary, root, deck):
    with (root / "rust.csv").open("wb") as trace:
        output = subprocess.check_output(
            [binary, "run", deck.name, "--output", "daily"],
            cwd=deck.parent,
            env=ENV,
            stderr=trace,
        )
    assert output.count(b"\n") == 16438
    return sha(output)


def run(args, key, trial, original):
    root = args.work / "cases" / key
    digest = stage(args.ref, root, key, trial, original)
    deck = root / "runs" / ("p" + key.parts[1][1:] + ".run")
    daily = rust(args.work / "rust/target/release/wepp-forest-rs", root, deck)
    assert (root / "rust.csv").stat().st_size
    files = forest(args.work / "native/observer", root, deck)
    assert (root / "runs/census.csv").stat().st_size
    if key.parts[1] == "h106":
        control = args.work / "neutrality" / key
        staged = stage(args.ref, control, key, trial, original)
        assert staged == digest
        plain = control / "runs" / deck.name
        expected = forest(args.work / "native/plain", control, plain)
        assert files == expected
        plain_daily = rust(args.plain, control, plain)
        assert daily == plain_daily
    return f"{digest}  {key}\n"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ["ref", "work", "plain"]:
        parser.add_argument(arg, type=lambda s: Path(s).resolve())
    parser.add_argument("--jobs", type=int, default=24)
    parser.add_argument("--sample", action="store_true")
    args = parser.parse_args()
    cases = design(args.ref)
    original = json.loads((args.ref / "inputs.json").read_text())
    todo = [k for k in cases if not args.sample or k.parts[1] == "h106"]
    done = []
    with ThreadPoolExecutor(args.jobs) as pool:
        jobs = {pool.submit(run, args, k, cases[k], original): k for k in todo}
        for job in as_completed(jobs):
            try:
                done.append(job.result())
            except (
                AssertionError,
                OSError,
                subprocess.SubprocessError,
                ValueError,
            ) as error:
                print(jobs[job], repr(error), flush=True)
            if len(done) % 100 == 0 and done:
                print(len(done), flush=True)
    assert len(done) == len(todo)
    listing = "".join(sorted(done))
    if not args.sample:
        assert (
            sha(listing.encode())
            == "8297c589cb254d7e11fd7751ad2e8d387070716aab52e0a4590fbf1a95b7ff2f"
        )
    (args.work / "staged.sha256").write_text(listing)
