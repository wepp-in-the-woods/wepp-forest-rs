"""Follow actual D6 layer withdrawals over the January 1997 event in scratch."""

import sys
import subprocess
from pathlib import Path
import numpy as np
import pandas as pd
from cases import HERE, case_path
from concurrent.futures import ThreadPoolExecutor

work = Path(sys.argv[1]).resolve()
root = work / "trace"
hills = [101, 561, 581]
arms = ["base", "D25"]
obs = r"""
    pub fn observe(&self,y:i32,j:i32){
        let line=self.batches.borrow();
        let mut volume=[0.;MAX_LAYERS];
        for (x,c) in line.iter().enumerate(){
            let add=if x==0 {[0.;MAX_LAYERS]} else {credit(volume,&c.map,c.area)};
            volume=[0.;MAX_LAYERS];
            for i in 0..c.n {
                volume[i]=c.total[i]*c.area;
                println!("L,{y},{j},{},{},{},{},{},{},{},{},{},{}",x+1,i+1,c.area,c.dz[i],c.opening[i],c.source[i],add[i],c.total[i],c.vertical_log[i],c.state[i]);
            }
        }
    }
"""


def build():
    assert root.is_dir() and root != Path.cwd()
    folder = root / "src/continuous"
    p = folder / "d6.rs"
    s = p.read_text()
    if "vertical_log" not in s:
        for a, b in [
            ("    total: Layers,", "    total: Layers,\n    vertical_log: Layers,"),
            (
                "                c.total[i] += side;",
                "                c.vertical_log[i] += down;\n                c.total[i] += side;",
            ),
            ("    pub async fn submit", obs + "    pub async fn submit"),
            (
                "        tasks: &mut [F],",
                "        tasks: &mut [F], year:i32, julian:i32,",
            ),
            (
                "            sweep(&mut self.batches.borrow_mut());",
                """            sweep(&mut self.batches.borrow_mut());
            if (year==1996 && julian>=361)||(year==1997 && julian<=5){self.observe(year,julian);}""",
            ),
        ]:
            assert s.count(a) == 1
            s = s.replace(a, b)
        p.write_text(s)
        driver = folder / "driver.rs"
        s = driver.read_text()
        assert s.count("line.advance_day(&mut tasks)?;") == 1
        driver.write_text(
            s.replace(
                "line.advance_day(&mut tasks)?;",
                "line.advance_day(&mut tasks,d.year as i32,julian as i32)?;",
            )
        )
    subprocess.run(["cargo", "build", "--locked", "--release"], cwd=root, check=True)


def trial(key):
    label, h = key
    dest = work / f"layers/{label}/{h}"
    deck = case_path(work, label) / f"runs/p{h}.run.toml"
    dest.mkdir(parents=True)
    with (dest / "log").open("xb") as log, (dest / "err").open("xb") as err:
        subprocess.run(
            [
                root / "target/release/wepp-forest-rs",
                "hillslopes",
                dest / "output",
                deck,
                "--threads",
                "1",
            ],
            cwd=dest,
            stdout=log,
            stderr=err,
            check=True,
        )
    print(label, h, flush=True)


def compare(label, h):
    dest = work / f"layers/{label}/{h}"
    ref = case_path(work, label) / f"hills/{h}"
    files = [p for p in (dest / "output").rglob("*") if p.is_file()]
    assert len(files) == 11 and all(
        p.read_bytes() == (ref / p.relative_to(dest / "output")).read_bytes()
        for p in files
    )
    with (dest / "log").open() as f:
        t = pd.DataFrame(
            [[float(y) for y in x.split(",")[1:]] for x in f if x.startswith("L,")],
            columns="year day ofe cell area dz open supply received lateral down close".split(),
        )
    t["hour"] = t.groupby(["year", "day", "ofe", "cell"]).cumcount()
    assert t.hour.max() == 23 and t.hour.min() == 0
    t["date"] = pd.to_datetime(
        t.year.astype(int).astype(str) + t.day.astype(int).astype(str).str.zfill(3),
        format="%Y%j",
    )
    g = t.groupby(["date", "hour", "ofe"])
    t["bottom_mm"] = g.dz.cumsum() * 1000
    t["inflow"] = g.down.shift().fillna(0)
    t["err"] = t.open + t.supply + t.received + t.inflow - t.down - t.lateral - t.close
    assert t.err.abs().max() < 1.0e-12
    t["lateral_m3"] = t.lateral * t.area
    t["received_m3"] = t.received * t.area
    daily = t.groupby(["date", "ofe"])[["lateral_m3", "received_m3"]].sum()
    a = daily.lateral_m3.unstack()
    b = daily.received_m3.unstack()
    np.testing.assert_allclose(a.values[:, :-1], b.values[:, 1:], atol=1e-9, rtol=1e-12)
    end = t.cell == g.cell.transform("max")
    basal = (t.down * t.area).where(end, 0).groupby(t.date).sum()
    pas = pd.read_parquet(ref / "interchange/H.pass.parquet")
    pas.index = pd.date_range("1980-01-01", "2025-12-31")
    np.testing.assert_allclose(
        a.iloc[:, -1], pas.loc[a.index, "sbrunv"], rtol=1e-5, atol=1e-6
    )
    wat = pd.read_parquet(ref / "interchange/H.wat.parquet")
    bottom = (wat.Dp * wat.Area / 1000).groupby([wat.year, wat.julian]).sum()
    bottom.index = pas.index
    np.testing.assert_allclose(basal, bottom.loc[a.index], rtol=1e-5, atol=1e-6)
    t["delta"] = t.close - t.open
    for k in ["ofe", "cell", "bottom_mm"]:
        t[k] = t[k].round().astype(int)
    z = (
        t.groupby(["date", "ofe", "cell", "bottom_mm", "area"])[
            ["supply", "received", "lateral", "down", "delta", "err"]
        ].sum()
        * 1000
    )
    return z.reset_index().assign(model="D10" if label == "base" else label, hill=h)


if __name__ == "__main__":
    tasks = [(label, h) for label in arms for h in hills]
    if sys.argv[2] == "run":
        build()
        with ThreadPoolExecutor(2) as pool:
            list(pool.map(trial, tasks))
    else:
        pd.concat([compare(*key) for key in tasks]).to_csv(
            HERE / "layers.csv", index=False, float_format="%.10g"
        )
