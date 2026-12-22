"""Follow the previously identified maximum loss visits in full W06 replays."""

import csv
import math
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "20261221_hillslope_study"))
from capture import change, compare, execute, rebuild


def instrument(root):
    src = root / "fixed-src/src/continuous"
    wave = src / "wave.rs"
    timed = src / "erosion/timed.rs"
    change(
        wave,
        "pub(super) struct Strip {",
        "pub(super) struct Strip {pub snapshot:[f64;12],",
    )
    change(
        wave,
        "let start = cell.mobile_m;",
        "let start = cell.mobile_m; let held=cell.retained_m;let front=cell.front_m;",
    )
    change(
        wave,
        "*strip = Strip {",
        """*strip = Strip {snapshot:[start,held,front,*space+f.entry,plane.depression,plane.ks,plane.suction,f.entry,f.reinfiltration,f.capture,cell.retained_m,rain * (step / dt)],""",
    )
    assert timed.read_text().count("water: Strip {") == 2
    timed.write_text(
        timed.read_text().replace("water: Strip {", "water: Strip {snapshot:[0.;12],")
    )
    change(
        timed,
        "let out = physics\n                .cell(",
        """let focus=matches!((source,i+1),((3,2686),6)|((2,2179),32));
            let record=if focus {Some((cell.classes(),budget.deposited,budget.rill,budget.interrill))}else{None};
            let out = physics
                .cell(""",
    )
    change(
        timed,
        "cell.mix(&moving);",
        """if let Some((opening,bed,det,splash))=record {
                let sum=|a:Classes| total(a);
                let area=physics.area/cells as f64;
                eprint!("REWET {} {} {} {} {} {}",source.0,source.1,i+1,step.start,step.dt,area);
                for v in water.snapshot { eprint!(" {}",v); }
                let delta=|a:Classes,b:Classes|sum(std::array::from_fn(|k|a[k]-b[k]));
                for v in [water.spill,water.mobile,water.out,sum(opening),delta(budget.rill,det),delta(budget.interrill,splash),delta(budget.deposited,bed),sum(out.classes()),sum(cell.classes()),sum(moving.classes())] {eprint!(" {}",v);}
                eprintln!();
            }
            cell.mix(&moving);""",
    )
    rebuild(root, "inspect")


def report(root, dest):
    assert (root / "fixed").read_bytes() != (root / "inspect").read_bytes()

    def one(idx):
        d = root / "hist" / str(idx)
        for name in ["fixed", "inspect"]:
            if not (d / name).exists():
                assert execute(root, d / name, idx, name)[-1]
        compare(d / "fixed", d / "inspect")
        with (d / "inspect/log").open() as f:
            rows = [[idx, *line.split()[1:]] for line in f if line.startswith("REWET ")]
        assert rows
        return rows

    fields = [
        "id",
        "ofe",
        "day",
        "strip",
        "start_s",
        "dt_s",
        "area_m2",
        "start_m",
        "retained_m",
        "front_m",
        "room_m",
        "depression_m",
        "ks_m_s",
        "suction_m",
        "entry_m",
        "reinfiltration_m",
        "capture_m",
        "closing_retained_m",
        "rain_m",
        "spill_m",
        "mobile_m",
        "out_m",
        "opening_kg",
        "rill_kg",
        "splash_kg",
        "deposit_kg",
        "exit_kg",
        "left_kg",
        "next_in_kg",
    ]
    with ThreadPoolExecutor(2) as pool, (dest / "history.csv").open("w") as stream:
        w = csv.writer(stream, lineterminator="\n")
        w.writerow(fields)
        for rows in pool.map(one, [1641, 925]):
            for line in rows:
                r = dict(zip(fields, map(float, line), strict=True))
                a = r["start_m"] + r["retained_m"] + r["rain_m"]
                b = r["closing_retained_m"] + r["mobile_m"] + r["entry_m"]
                assert math.isclose(a, b, rel_tol=1e-7)
                a = r["opening_kg"] + r["rill_kg"] + r["splash_kg"]
                b = r["exit_kg"] + r["left_kg"] + r["deposit_kg"]
                assert math.isclose(a, b, rel_tol=1e-7)
            w.writerows(rows)


if __name__ == "__main__":
    root, dest = map(Path, sys.argv[1:])
    if not (root / "inspect").exists():
        instrument(root)
    report(root, dest)
