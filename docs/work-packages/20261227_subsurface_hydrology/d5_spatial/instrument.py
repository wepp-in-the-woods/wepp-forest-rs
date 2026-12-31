"""Additional hourly columns and daily stores in a private copy of accepted D5."""

import hashlib
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
ARCHIVE = Path("/workdir/scratch/forest-subsurface.pMVG3G/d5c")
PANEL = ARCHIVE / "0.5-8"


def sha(file):
    with file.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def edit(file, old, new):
    src = file.read_text()
    assert src.count(old) == 1, old
    file.write_text(src.replace(old, new))


def instrument(path):
    driver = path / "driver.rs"
    soil = path / "soil.rs"
    edit(
        driver, "(1994,299..=300)|(1999,329)|(1997,1)", "(1996,336..=366)|(1997,1..=7)"
    )
    edit(
        driver,
        "let seepage=c.cascade(surface,",
        "let seepage=c.cascade(self.day.map(|(y,j,i)|(y,j,i,h)),surface,",
    )
    edit(
        soil,
        "pub(super) fn cascade(\n        &mut self,",
        "pub(super) fn cascade(\n        &mut self, trace:Option<(i32,i32,usize,usize)>,",
    )
    edit(
        soil,
        "let mut total = [0.; 10];",
        """let mut total = [0.; 10];
        let mut gross=[0.;10];
        let mut constrained=[0;10];
        let mut received=[0.;10];""",
    )
    edit(
        soil,
        "total[i] += side;",
        """total[i] += side;
                if trace.is_some(){
                    gross[i]+=down;
                    received[i]+=supply[i]*dt;
                    constrained[i]+=(caps[i]<rates[i][4]) as i32;
                }""",
    )
    edit(
        soil,
        "Ok(deep as Depth)\n    }\n}",
        """if let Some((y,j,i,h))=trace {
            let mut line=format!("V,{y},{j},{i},{h}");
            use std::fmt::Write;
            for z in 0..n {
                let [g,u,kv,kh,v,r]=rates[z];
                write!(line,",{g},{u},{kv},{kh},{v},{r},{},{},{}",received[z],gross[z],constrained[z]).unwrap();
            }
            eprintln!("{line}");
        }
        Ok(deep as Depth)
    }
}""",
    )
    # Copy the D1 recording expressions only. No builder from the archive runs.
    import ast

    tree = ast.parse((BASE / "d1/observe.py").read_text())
    loop = next(
        x
        for x in ast.walk(tree)
        if isinstance(x, ast.For)
        and isinstance(x.target, ast.Tuple)
        and x.target.elts[0].id == "marker"
    )
    for key, statement in ast.literal_eval(loop.iter):
        edit(
            driver,
            key,
            "if matches!((d.year,julian),(1996,336..=366)|(1997,1..=7)){"
            + statement
            + "}\n"
            + key,
        )


def compile_model(work):
    root = work / "model"
    shutil.copytree(PANEL / "model", root)
    instrument(root / "src/continuous")
    with (work / "build.log").open("w") as log:
        subprocess.run(
            ["cargo", "build", "--release", "--locked", "-j", "12"],
            cwd=root,
            stdout=log,
            stderr=log,
            check=True,
        )
    binary = root / "target/release/wepp-forest-rs"
    print(sha(binary), binary, flush=True)
    return binary


def replay(work, binary, n):
    old = PANEL / "blackwood" / f"D-room-{n}"
    new = work / f"D-room-{n}"
    new.mkdir()
    shutil.copytree(old / "runs", new / "runs")
    for name in ["trial", "inflow", "study-arm"]:
        shutil.copyfile(old / name, new / name)
    with (new / "1.err").open("xb") as err, (new / "1.log").open("xb") as log:
        subprocess.run(
            [
                "/usr/bin/time",
                "-f",
                "cost %e %U %S %M",
                binary,
                "hillslopes",
                new / "hills/1",
                new / "runs/p1.run.toml",
                "--threads",
                "1",
            ],
            cwd=new,
            stderr=err,
            stdout=log,
            check=True,
        )
    with (new / "1.err").open("rb") as f:
        assert b" target_m=0.5 " in next(f)
        grid = [r.split(b",")[1:] for r in f if r.startswith(b"GRID,")]
        assert len(grid) == n and all(
            (float(x), int(t), int(q)) == (80 / n, 160 // n, 8) for x, t, q in grid
        )
    for file in ["H1.hbp", "interchange/H.pass.parquet", "interchange/H.wat.parquet"]:
        assert sha(old / "hills/1" / file) == sha(new / "hills/1" / file), (n, file)
    print(n, "verified", flush=True)


if __name__ == "__main__":
    work = Path(sys.argv[1]).resolve()
    work.mkdir()
    binary = compile_model(work)
    with ThreadPoolExecutor(3) as pool:
        list(pool.map(lambda n: replay(work, binary, n), [40, 80, 160]))
