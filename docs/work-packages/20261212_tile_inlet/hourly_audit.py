"""Trace independent hourly histories in scratch. Require unchanged HBP and daily CSV."""
from datetime import date, timedelta
from math import fsum
from pathlib import Path
import shutil
import struct
import subprocess
import sys

from b2_steps import ROOT, single

# The first balance covers percolation. Evaporation can intervene before
# the second balance, which covers upward redistribution and all three outlets.
STOCK = """let liquid = |c: &soil::Column| c.layers.iter().map(|l| f64::from(l.st)).sum::<f64>();
                let before = liquid(&column);
                """


def build(forest, upstream, work):
    work.mkdir()
    for name in ("src", "tools", "fpm-src"):
        shutil.copytree(forest / name, work / name)
    source = work / "src/watbal_hourly.for"
    text = source.read_text(encoding="latin1")
    call = "            call drain(solthk(nsl(iplane),iplane),nowcrp,watbl,1.0)"
    assert text.count(call) == 1
    source.write_text(text.replace(call, """            write(95,*) watbl,(solthk(i,iplane),dg(i,iplane),
     1        st(i,iplane),frzw(i,iplane),fc(i,iplane),
     2        coca(i,iplane),ssc(i,iplane),i=1,nsl(iplane))
""" + call + """
            write(95,*) drainq(iplane),watbl,
     1                    (st(i,iplane),i=1,nsl(iplane))"""), encoding="latin1")
    script = work / "tools/build_wepp_wq_pair.sh"
    script.write_text(script.read_text().replace("for role in wepp wepp_hill", "for role in wepp_hill"))
    subprocess.run([script, upstream, work / "bin"], cwd=work, check=True)

    port = work / "port"
    for name in ("src", "examples", "third_party"):
        shutil.copytree(ROOT / name, port / name)
    for name in ("Cargo.toml", "Cargo.lock"):
        shutil.copy(ROOT / name, port)
    source = port / "src/continuous/mod.rs"
    text = source.read_text()
    percolate = "deep += column.percolate(hour_input);"
    drain = "let (lat, overflow, drained) = if hourly_balance {"
    add = "tile += drained;"
    assert all(text.count(s) == 1 for s in (percolate, drain, add))
    source.write_text(text.replace(percolate, STOCK + """
                    let loss = column.percolate(hour_input);
                    eprint!("{} ", before + f64::from(hour_input) - liquid(&column) - f64::from(loss));
                    deep += loss;""").replace(drain, STOCK + drain).replace(add, """
                eprintln!("{}", before - liquid(&column) - f64::from(lat) - f64::from(overflow) - f64::from(drained));
                tile += drained;"""))
    subprocess.run(["cargo", "build", "--release", "--locked", "--target-dir", port / "target"],
                   cwd=port, check=True)


def audit(work, case):
    folder = work / case.name
    runs = folder / "runs"
    shutil.copytree(case / "hourly/runs", runs)
    (folder / "output").mkdir()
    with (folder / "native.log").open("x") as log:
        subprocess.run([work / "bin/wepp_hill"], cwd=runs, stdout=log, check=True,
                       input=(runs / "p2.run").read_text(), text=True)
    assert (folder / "output/H2.hbp").read_bytes() == (case / "hourly/output/H2.hbp").read_bytes()
    result = subprocess.run([work / "port/target/release/wepp-forest-rs", "run", "p2.run"],
                            cwd=runs, capture_output=True, check=True)
    assert result.stdout == (case / "hourly/daily.csv").read_bytes()
    residuals = [tuple(map(float, line.split())) for line in result.stderr.splitlines()]
    assert len(residuals) == 43824
    print(case.name, "percolation and drainage residuals mm",
          *(fsum(column)*1000 for column in zip(*residuals, strict=True)))
    differences = []
    with (runs / "fort.95").open() as native, (case / "hourly.log").open() as rust:
        for i, (before, line) in enumerate(zip(native, rust, strict=True)):
            after = single(map(float, next(native).split()))
            state, _, closing = line.split("|")
            other = single(map(float, closing.split()))
            if other[0] != after[0]:
                day = date(2014, 1, 1) + timedelta(days=i//24)
                # Layer five liquid in m, rounded back to the original f32.
                pair = (float(before.split()[31]), float(state.split()[35]))
                stocks = struct.unpack("2f", struct.pack("2f", *pair))
                differences.append((day, i%24+1, after[0]*1000, other[0]*1000,
                                    *(x*1000 for x in stocks)))
    assert i+1 == 43824
    print(case.name, len(differences), "differences. Date, step, Forest/Rust tile mm and layer 5 mm")
    for row in differences:
        print(*row)


if __name__ == "__main__":
    forest, upstream, cases, work = (Path(x).resolve() for x in sys.argv[1:])
    build(forest, upstream, work)
    layouts = sorted(cases.glob("*-*"))
    assert len(layouts) == 4
    for case in layouts:
        audit(work, case)
