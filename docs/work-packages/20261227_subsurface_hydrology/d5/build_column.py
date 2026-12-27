"""Manual scratch builds. Use the Room decks and clocks."""

import hashlib
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from ice import guard

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "d2"))
from replay import FIELD, replace


def patch(model, steps, target):
    path = model / "src/continuous"
    wave = path / "wave.rs"
    if target != 2:
        wave.write_text(
            replace(
                wave.read_text(),
                "DISTRIBUTED_SPACING_M: f64 = 2.0;",
                f"DISTRIBUTED_SPACING_M: f64 = {float(target)};",
            )
        )
    mod = path / "mod.rs"
    mod.write_text(
        replace(
            mod.read_text(),
            "    donors: [[f64;10];24],",
            "    bins:Vec<[f64;10]>, widths:[f64;10],\n    donors: [[f64;10];24],",
        )
    )
    with (path / "soil.rs").open("a") as f:
        for name in [HERE.parent / "d4/loss.rs", HERE / "link.rs", HERE / "column.rs"]:
            f.write("\n" + name.read_text())
    driver = path / "driver.rs"
    s = driver.read_text()
    s = replace(
        s,
        "struct Link<'a> {",
        f"""const STEPS:usize={steps};
struct Link<'a> {{
    from:[f64;10],
    incoming:&'a [[f64;10]],
    emitted:std::cell::RefCell<Vec<[f64;10]>>,""",
    )
    s = replace(
        s,
        "c.layers[index.min(last)].st += depth;",
        "// Credit the volume at its subinterval below.",
    )
    s = replace(
        s,
        "let seepage = c.percolate(surface)?;",
        """let j=h*STEPS;
        let bins=self.incoming.get(j..j+STEPS).unwrap_or_default();
        let seepage=c.cascade(surface,f64::from(self.area),self.from,bins,
            &mut self.emitted.borrow_mut()[j..j+STEPS])?;""",
    )
    s = replace(
        s,
        "let link=Link{volumes:",
        """let link=Link{from:transfer.widths,incoming:&transfer.bins,
                emitted:std::cell::RefCell::new(vec![[0.;10];24*STEPS]),volumes:""",
    )
    s = replace(
        s,
        "transfer.donors=donors;",
        """transfer.widths=column.widths();
                transfer.bins=link.emitted.into_inner();
                transfer.donors=donors;""",
    )
    s = replace(
        s,
        "let actual = f64::from(flux.0 * self.area);",
        """let actual = f64::from(flux.0 * self.area);
        let mut rows=self.emitted.borrow_mut();
        for i in 0..c.layers.len(){
            let bins=&mut rows[h*STEPS..(h+1)*STEPS];
            let emitted:f64=bins.iter().map(|x| x[i]).sum();
            let target=draw[i]/sum*actual;
            if emitted>0. {
                let scale=target/emitted;
                for b in bins.iter_mut(){b[i]*=scale;}
            }
            let check:f64=bins.iter().map(|x|x[i]).sum();
            assert!((check-target).abs()<=(STEPS+4) as f64*f64::EPSILON*actual);
        }""",
    )
    s = replace(
        s,
        "let cells = wave::cell_count(plane.slplen, target_m);",
        """let cells = wave::cell_count(plane.slplen, target_m);
        eprintln!("GRID,{},{cells},{STEPS}",plane.slplen);""",
    )
    driver.write_text(s)
    guard(path / "soil.rs", replace)


def build(job):
    work, t, n = job
    model = work / f"{t}-{n}" / "model"
    shutil.copytree(FIELD / "model", model)
    patch(model, n, t)
    with (model.parent / "build.log").open("w") as f:
        subprocess.run(
            ["cargo", "build", "--locked", "--release", "-j", "6"],
            cwd=model,
            stdout=f,
            stderr=f,
            check=True,
        )
    binary = model / "target/release/wepp-forest-rs"
    print(hashlib.sha256(binary.read_bytes()).hexdigest(), binary, flush=True)


if __name__ == "__main__":
    with ThreadPoolExecutor(6) as pool:
        list(
            pool.map(
                build,
                [
                    (Path(sys.argv[1]).resolve(), *map(int, x.split("-")))
                    for x in sys.argv[2:]
                ],
            )
        )
