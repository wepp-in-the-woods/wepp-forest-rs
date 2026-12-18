"""Compare connected 600 s and refined routing in disposable builds of Git HEAD."""
import argparse
import csv
from itertools import groupby, zip_longest
import math
from pathlib import Path
import subprocess
import tempfile
import time

import subhourly

ROOT = subhourly.ROOT
DRIVER = ROOT / "tools/short_storm/main.rs"
CONTROL = 600
# Nested grids used by the convergence study, all exact divisors of an hour.
STEPS = (120, 60, 30, 15, 10, 5)


def replace(path, old, new):
    text = path.read_text()
    if text.count(old) != 1:
        raise ValueError(f"expected one {old!r} in {path}")
    path.write_text(text.replace(old, new))


def configure(tree, step):
    """Keep production 2.2 readers and writers isolated from the diagnostic."""
    src = tree / "src"
    parser = tree / "third_party/openwepp/crates/openwepp-input-contract/src/parsers/hbp"
    (src / "main.rs").write_bytes(DRIVER.read_bytes())
    replace(src / "pass_day.rs", "STEP_SECONDS: usize = 600;", f"STEP_SECONDS: usize = {step};")
    # Refuse stale passes even on dry histories with no interval payloads.
    for file in (parser / "mod.rs", src / "continuous/hbp.rs"):
        replace(file, "WFPHBP01", f"DIAG{step:04d}")
    count = 86400 // step
    replace(parser / "types.rs", "[[f64; 6]; 144]", f"[[f64; 6]; {count}]")
    validator = parser / "payload_validator.rs"
    for old, new in [
        ("cursor, 144 * 6,", f"cursor, {count} * 6,"),
        ("Box::new([[0.; 6]; 144])", f"Box::new([[0.; 6]; {count}])"),
        ("rows: &[[f64; 6]; 144],", f"rows: &[[f64; 6]; {count}],"),
        ("(144. * 6.)", f"({count}. * 6.)"),
        ("rows.chunks_exact(6)", f"rows.chunks_exact({count // 24})"),
    ]:
        replace(validator, old, new)
    # Validate the unchanged 600 s control deck. Both arms regenerate every pass.
    replace(src / "pass_boundary.rs", "dir.join(&h.pass_file)",
            'Path::new("hills").join(format!("H{}.hbp", h.hillslope_id))')
    channel = src / "channel.rs"
    replace(channel, "routing.dtchr_norm_s != DT as i32", "routing.dtchr_norm_s != 600")
    anchor = "if day_index + 1 == calendar.len() {"
    replace(channel, anchor, """
            if channel_id == channels.len() {
                println!("{},{j},{peak},{},{volume},{loss},{},{balance},{}",
                    d.year, peak_time(&out, peak), state.reach.storage, sediment.export_kg);
            }
            """ + anchor)


def build(revision, step):
    subhourly.BUILD.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=subhourly.BUILD) as tmp:
        tree = Path(tmp) / "model"
        tree.mkdir()
        archive = Path(tmp) / "model.tar"
        subprocess.run(["git", "archive", "-o", archive, revision, *subhourly.MODEL],
                       cwd=ROOT, check=True)
        subprocess.run(["tar", "-xf", archive, "-C", tree], check=True)
        configure(tree, step)
        source = subhourly.cache_source(tree)
    binary = subhourly.cargo_binary(source, source.parent / "target", "wepp-forest-rs")
    return binary, source.parent.name


def aggregated(stream, step):
    def key(row):
        hill, year, day, end = map(int, row[:4])
        if len(row) != 10 or not 0 < end <= 86400 or end % step:
            raise ValueError(f"bad arrival row on {step} s grid: {row}")
        return hill, year, day, (end - 1) // CONTROL

    rows = csv.reader(stream)
    next(rows)
    for stamp, group in groupby(rows, key):
        amounts = [tuple(map(float, row[4:])) for row in group]
        if any(not math.isfinite(v) or v < 0 for row in amounts for v in row):
            raise ValueError(f"invalid water or sediment at {stamp}")
        yield stamp, [math.fsum(col) for col in zip(*amounts)]


def check_delivery(control, refined, step):
    """Check all original ten-minute amounts including zero support."""
    maxima = [0.] * 6
    with control.open() as a, refined.open() as b:
        for left, right in zip_longest(aggregated(a, CONTROL), aggregated(b, step)):
            if left is None or right is None or left[0] != right[0]:
                raise ValueError(f"wet interval mismatch: {left} vs {right}")
            for k, (x, y) in enumerate(zip(left[1], right[1], strict=True)):
                # As in HBP admission, allow reordering of one day's six fields.
                bound = (86400 // step) * 6 * math.ulp(1.) * max(x, y)
                if not (math.isfinite(x) and math.isfinite(y) and abs(x - y) <= bound):
                    raise ValueError(f"delivery mismatch {left[0]} column {k}: {x} vs {y}")
                maxima[k] = max(maxima[k], abs(x - y))
    return maxima


def compare(root, step):
    with (root / "600/peaks.csv").open() as a, (root / str(step) / "peaks.csv").open() as b, \
            (root / "comparison.csv").open("w", newline="") as out:
        x, y = csv.DictReader(a), csv.DictReader(b)
        if not x.fieldnames or x.fieldnames != y.fieldnames or x.fieldnames[:2] != ["year", "day"]:
            raise ValueError("missing or incompatible peak headers")
        fields = x.fieldnames[2:]
        writer = csv.writer(out)
        writer.writerow(["year", "day", *[f"{key}_{dt}s" for key in fields for dt in (600, step)]])
        previous = None
        for u, v in zip(x, y, strict=True):
            stamp = u["year"], u["day"]
            date = tuple(map(int, stamp))
            if previous is not None and date <= previous:
                raise ValueError("unordered or duplicate peak dates")
            previous = date
            if stamp != (v["year"], v["day"]):
                raise ValueError("physical calendars differ")
            writer.writerow([*stamp, *[row[key] for key in fields for row in (u, v)]])
        if previous is None:
            raise ValueError("missing outlet days")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("watershed", type=Path)
    parser.add_argument("hillslopes", type=Path, nargs="+")
    parser.add_argument("--seconds", type=int, choices=STEPS, required=True)
    parser.add_argument("-o", "--output", type=Path, required=True, help="new directory")
    args = parser.parse_args()
    dest = args.output.absolute()
    if dest.exists() or dest.is_symlink():
        parser.error(f"output already exists: {dest}")
    decks = [p.resolve(strict=True) for p in (args.watershed, *args.hillslopes)]
    revision = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    dest.parent.mkdir(parents=True, exist_ok=True)
    env = subhourly.model_environment()
    env.update(RUST_MIN_STACK=str(64 * 1024 * 1024), RAYON_NUM_THREADS="1")
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        root = Path(tmp) / "results"
        root.mkdir()
        log = ["Experimental connected routing", f"source={revision}", *map(str, decks)]
        for step in (CONTROL, args.seconds):
            binary, key = build(revision, step)
            folder = root / str(step)
            folder.mkdir()
            start = time.monotonic()
            with (folder / "peaks.csv").open("w") as out:
                subprocess.run([binary, *decks], cwd=folder, env=env, stdout=out, check=True)
            log.append(f"step_s={step} build={key} runtime_s={time.monotonic()-start:.3f}")
        errors = check_delivery(root / "600/arrivals.csv", root / str(args.seconds) / "arrivals.csv",
                                args.seconds)
        log.append(f"max_abs_error_m3_then_kg={errors}")
        compare(root, args.seconds)
        (root / "run.txt").write_text("\n".join(log) + "\n")
        root.rename(dest)
    print(dest)


if __name__ == "__main__":
    main()
