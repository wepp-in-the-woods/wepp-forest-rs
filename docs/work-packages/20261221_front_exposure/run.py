"""Manual, bounded follow-up. Reuse the two original captures and product checks."""

import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "20261221_boundary_experiment"))
from replay import build, change, patch, replay


def observe(src):
    patch(src)
    driver = src / "driver.rs"
    change(
        driver,
        """deep += column.percolate(supply as Depth + lateral_in[h] / area as Depth)?;
                let flux = column.drain_hourly(entered, gradient, length, phase.pipe.as_ref());""",
        """
                let focus=(year,julian,index,h)==(2,348,1,0);
                let snapshot=|c:&soil::Column| {
                    let l=&c.layers[0];
                    (soil::stock(c), f64::from(l.st),f64::from(l.ul)-f64::from(l.ice))
                };
                let before=focus.then(||snapshot(column));
                let loss=column.percolate(supply as Depth + lateral_in[h] / area as Depth)?;
                deep+=loss;
                let input=focus.then(||snapshot(column));
                let flux = column.drain_hourly(entered, gradient, length, phase.pipe.as_ref());
                if let Some((stock,st,limit))=before {
                    let (mid,top,_)=input.unwrap();
                    let (close,last,_)=snapshot(column);
                    eprintln!("RETURN {area} {stock} {st} {limit} {supply} {} {loss} {mid} {top} {} {} {} {close} {last}",
                        lateral_in[h],flux.0,flux.1,flux.2);
                }""",
    )
    timed = src / "erosion/timed.rs"
    change(
        timed,
        "pub accepted: Load,",
        """pub accepted: Load,
    sections: Vec<boundary::Section>, position:usize,""",
    )
    change(
        timed,
        "let out = physics\n                .cell(",
        """exchange.position=i;
            let out = physics
                .cell(""",
    )
    change(
        timed,
        "exchange.deposited.mix(&deposit);\n        let settled",
        """exchange.deposited.mix(&deposit);
        if !exchange.sections.is_empty() {
            let factor=self.slopes.len()/20;
            let zone=&mut exchange.sections[exchange.position/factor];
            if tau>self.critical {
                zone.exposure+=wetted*dt;
                let free=self.kr*(tau-self.critical)*wetted*dt;
                zone.potential+=free;
                if total(available)>=capacity {zone.blocked+=free;}
            }
            zone.peak=zone.peak.max(tau);
            zone.deposit.mix(&deposit);
            add(&mut zone.generated,detached);
            assert_eq!(inter,0.);
        }
        let settled""",
    )
    change(
        timed,
        "cell.mix(&moving);",
        """if !exchange.sections.is_empty() {
                let factor=cells/20;
                if (i+1)%factor==0 {
                    let zone=&mut exchange.sections[i/factor];
                    zone.out.mix(&out);
                    zone.water+=water.out*(physics.area/cells as f64);
                }
            }
            cell.mix(&moving);""",
    )
    path = timed.with_name("boundary.rs")
    code = path.read_text()
    # Keep the exact capture, before launching only this study's fixtures.
    path.write_text(
        code[: code.index("// Uniform recession")]
        + code[code.index("const DURATION") : code.index("    let mut fixtures")]
        + "if direct { experiment(p, *plane, widths, packet, make); } }\n"
        + (HERE / "sections.rs").read_text()
    )


if __name__ == "__main__":
    work = Path(sys.argv[1]).resolve()
    build(work, "mesh")
    folder = work / "mesh-src"
    observe(folder / "src/continuous")
    subprocess.run(
        ["cargo", "build", "--release", "--locked", "--target-dir", folder / "target"],
        cwd=folder,
        check=True,
    )
    shutil.copy(folder / "target/release/wepp-forest-rs", work / "observer")
    replay(work, work / "runs")
