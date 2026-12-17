"""Explicit manual campaign. Replay a verified suite against isolated Git revisions."""

import argparse
import csv
import hashlib
import json
import os
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import subhourly

FAMILIES = ("reconstruction", "reservoir", "wave", "adaptive")


def git(*args):
    return subprocess.check_output(["git", *args], cwd=subhourly.ROOT)


def revision(name):
    return git("rev-parse", "--verify", name + "^{commit}").decode().strip()


def configure(tree, refs):
    src = tree / "src/continuous"
    folder = src / "experiment"
    folder.mkdir()
    for name in ("contract.rs", "experiment.rs", "window.rs"):
        (folder / ("mod.rs" if name == "experiment.rs" else name)).write_bytes(
            (HERE / name).read_bytes()
        )
    lines = []
    for name, ref in refs.items():
        for file in ("contract.rs", "model.rs"):
            data = git("show", f"{ref}:tools/peakflow/{file}")
            matches = data == (HERE / file).read_bytes()
            if matches != (file == "contract.rs"):
                raise ValueError(f"{name} has incompatible {file} or an empty model")
        (folder / f"{name}.rs").write_bytes(data)
        lines.append(f"mod {name};")
    lines.append("type Run = fn(&str,&Input<'_>)->Result<Output,String>;")
    lines.append("const FAMILIES: &[(&[&str], Run)] = &[")
    lines.extend(f"({k}::NAMES, {k}::simulate)," for k in refs)
    (folder / "families.rs").write_text("\n".join(lines + ["];"]))
    file = src / "erosion.rs"
    code = file.read_text()
    # Keep the original solve call sites on the original runoff operand.
    # Diagnostic calls pass local excess independently of outlet water.
    signature = code[
        code.index("fn solve(") : code.index(
            "    let surface = &day.surface;", code.index("fn solve(")
        )
    ]
    adapter = signature.replace("fn solve(", "fn solve_generated(").replace(
        "    step: Quantum<'_>,", "    step: Quantum<'_>,\n    generated: f32,"
    )
    for before, after in (
        (
            signature,
            signature + "    let generated = step.runoff;\n"
            "    solve_generated(plane, soil, ini, day, inflow, incoming_load, top_width, boundary, step, generated)\n}\n"
            + adapter,
        ),
        (
            "runoff.into(),\n        intensity.effdrr_s,",
            "generated.into(),\n        intensity.effdrr_s,",
        ),
        (
            "pub(super) struct Diagnostic {",
            '#[path = "experiment/mod.rs"] mod experiment;\npub(super) struct Diagnostic {\n    trials: Csv,',
        ),
        (
            "outlet: breakpoint.then",
            "trials: experiment::open()?,\n            outlet: breakpoint.then",
        ),
        (
            'let flow = day.flow.as_ref().ok_or("missing hourly partition")?;',
            (
                "experiment::record(&mut self.trials, plane, soil, ini, day, upper, active, base, year, j, self.outlet.is_some())?;\n"
                '        let flow = day.flow.as_ref().ok_or("missing hourly partition")?;'
            ),
        ),
        ("self.daily.flush()?;", "self.trials.flush()?;\n        self.daily.flush()?;"),
    ):
        if code.count(before) != 1:
            raise ValueError(f"diagnostic hook changed: {before}")
        code = code.replace(before, after)
    file.write_text(code)


def check_history(directory, baseline):
    """The first campaign predates the appended five-minute column."""
    actual = (directory / "hourly.csv").read_bytes()
    old = (baseline / "daily.csv").read_bytes()
    if actual != old:
        new_header = old.partition(b"\n")[0] + b",peak_5min_mm_h\n"
        if not actual.startswith(new_header):
            raise ValueError(f"{baseline} changed daily.csv")
        # Only the new trailing estimate can differ from a historical suite.
        projected = b"".join(
            row.rsplit(b",", 1)[0] + b"\n" for row in actual.splitlines()
        )
        if projected != old:
            raise ValueError(f"{baseline} changed historical daily values")
    if (directory / "comparison.csv").read_bytes() != (
        baseline / "5/comparison.csv"
    ).read_bytes():
        raise ValueError(f"{baseline} changed the aligned comparison")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "suite", type=Path, help="completed manual suite with production histories"
    )
    parser.add_argument("out", type=Path, help="new directory")
    parser.add_argument("--manual-run", action="store_true", required=True)
    parser.add_argument("--jobs", type=int, default=4)
    parser.add_argument(
        "--control", action="append", help="restrict to a manifest path, repeatable"
    )
    for name in FAMILIES:
        parser.add_argument(
            "--" + name, default="peakflow-" + name, help="candidate Git revision"
        )
    args = parser.parse_args()
    if __name__ != "__main__" or any(
        os.getenv(k) for k in ("CI", "GITHUB_ACTIONS", "PYTEST_CURRENT_TEST")
    ):
        parser.error(
            "use directly for a manual investigation outside CI or test runners"
        )
    suite = args.suite.resolve(strict=True)
    out = args.out.absolute()
    with (suite / "manifest.csv").open() as f:
        cases = list(csv.DictReader(f))
    if args.control:
        cases = [c for c in cases if c["control"] in args.control]
        if len(cases) != len(set(args.control)):
            parser.error("unknown control")
    if not cases or args.jobs < 1:
        parser.error("need controls and positive job count")
    refs = {k: revision(getattr(args, k)) for k in FAMILIES}
    head = revision("HEAD")
    out.mkdir(parents=True)
    binary, digest = subhourly.build(head, lambda tree: configure(tree, refs))
    (out / "run.json").write_text(
        json.dumps(
            {
                "source": head,
                "families": refs,
                "digest": digest,
                "suite": (suite / "version.txt").read_text(),
            },
            indent=2,
        )
        + "\n"
    )
    env = dict(subhourly.model_environment(), DIAGNOSTIC_MINUTES="5")

    def replay(case):
        deck = suite / case["control"]
        weather = deck.parent / (case["climate"] + ".cli")
        if hashlib.sha256(weather.read_bytes()).hexdigest() != case["climate_sha256"]:
            raise ValueError(f"climate changed for {deck}")
        directory = out / Path(case["control"]).with_suffix("")
        directory.mkdir(parents=True)
        start = time.monotonic()
        with (directory / "model.log").open("x") as log:
            p = subprocess.run(
                [binary, deck], cwd=directory, env=env, stderr=log, check=False
            )
        if p.returncode:
            raise ValueError(f"{deck} failed, see {directory}/model.log")
        check_history(directory, deck.with_suffix(""))
        return dict(case, seconds=round(time.monotonic() - start, 3))

    with ThreadPoolExecutor(args.jobs) as pool, (out / "completed.csv").open("x") as f:
        writer = csv.DictWriter(f, fieldnames=[*cases[0], "seconds"])
        writer.writeheader()
        for row in pool.map(replay, cases):
            writer.writerow(row)
            f.flush()
    (out / "complete").touch()
    print(out)


if __name__ == "__main__":
    main()
