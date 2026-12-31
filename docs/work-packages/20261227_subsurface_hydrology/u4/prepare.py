"""Generate the private U4 driver from pinned D6 and U3. No shipped options."""

import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
U3 = HERE.parent / "u3"
sys.path.insert(0, str(U3))
from record import GROUP, PROFILES, compile_model, deck, sub, verify

# isort: split
from pin import digest, path
from window import shadow

__all__ = [
    "GROUP",
    "HERE",
    "PROFILES",
    "U3",
    "build",
    "compile_model",
    "deck",
    "digest",
    "path",
    "sub",
    "verify",
]


def surface():
    src = sub((U3 / "resume.rs").read_text(), "Clone, serde::Serialize", "Clone")
    src = sub(src, "struct SurfaceDay {", "struct SurfaceDay { fixed:bool,")
    src = sub(
        src,
        "        Self {\n            plane,",
        "        Self { fixed:false,\n            plane,",
    )
    src = sub(src, "s.surface.advance_observed(", "s.surface.advance_bound(")
    src = sub(
        src,
        "water * (seconds / dt),",
        """if self.fixed {water} else {water*(seconds/dt)},
                        if self.fixed {dt} else {seconds},
                        if self.fixed {end-now} else {seconds},""",
    )
    return src + "\n" + (HERE / "surface.rs").read_text()


def driver(s):
    def edit(a, b):
        nonlocal s
        s = sub(s, a, b)

    edit("struct Station {", "struct Station { book: RefCell<Journal>,")
    edit(
        'let flux=Path::new("discharge").exists();',
        """let flux=Path::new("discharge").exists();
    let fixed_window=Path::new("fixed-window").exists();
    let mut exchanges=Exchanges::default();""",
    )
    edit(
        "let post=async |h:usize, supply:f64| -> f64 {",
        """let post=async |h:usize, packet:Receipt| -> f64 {
                let supply=packet.depth_on(area as Depth);
                let a=area as Depth;
                {
                    let mut journal=station.book.borrow_mut();
                    let f=&mut journal.hours[h];
                    f.opening=soil::stock(column)*a;
                    f.ice=column.layers.iter().map(|l|l.ice).sum::<f64>()*a;
                }""",
    )
    edit(
        "    let seepage = c.settle(&b);",
        """    let seepage = c.settle(&b);
    {
        let mut journal=station.book.borrow_mut();
        let f=&mut journal.hours[h];
        f.basal=seepage*area;
        f.incoming=b.incoming;
    }""",
    )
    edit(
        "                record(day,h,column,&donors[h],flux);",
        """                {
                    let mut journal=station.book.borrow_mut();
                    let f=&mut journal.hours[h];
                    f.lateral=flux.0*a;
                    f.returned=flux.1*a;
                    f.closing=soil::stock(column)*a;
                }
                record(day,h,column,&donors[h],flux);""",
    )
    edit(
        "let (wave_day, rows, storm, q) = hourly::Timed::synchronized(",
        "let wave=Routing::begin(",
    )
    edit(
        """                        &station.arrivals, outlet, hourly::Recording::Sparse,post
                    ).await?;""",
        """                        fixed_window);
                    let (wave_day,rows,storm,q)=route_hours(wave,capacity.into(),station,outlet,
                        state.event.transit,post).await;""",
    )
    edit(
        "                record(day,hour,column,&donors[hour],flux);",
        """                {
                    let mut journal=station.book.borrow_mut();
                    let f=&mut journal.hours[hour];
                    f.lateral=flux.0*area as Depth;
                    f.returned=flux.1*area as Depth;
                    f.evaporation=(es+er-residue_int)*area as Depth;
                }
                record(day,hour,column,&donors[hour],flux);""",
    )
    edit(
        "            ep = water.et;",
        """            {
                let mut journal=station.book.borrow_mut();
                let f=&mut journal.hours[23];
                f.uptake=(water.et+water.carry-plant_int)*area as Depth;
                f.closing=soil::stock(column)*area as Depth;
            }
            ep = water.et;""",
    )
    edit(
        "                days.push(day);\n            }\n        }",
        """                days.push(day);
            }
            exchanges.verify(d.year as i32,julian,&stations,&days,final_day);
        }""",
    )
    select = (U3 / "tape.rs").read_text().split("fn selected(")[1]
    return s + "\nfn selected(" + select + "\n" + (HERE / "scheduler.rs").read_text()


def build(w):
    model = w / "model"
    shutil.copytree(
        GROUP / "model",
        model,
        ignore=shutil.ignore_patterns("target"),
        dirs_exist_ok=True,
    )
    src = model / "src/continuous"
    for file, fun in [
        ("wave", shadow),
        (
            "hourly",
            lambda s: (
                s
                + "\nimpl Flow{pub(crate) fn u4_direct(&self,h:usize)->f64{self.direct[h]}}"
                + "\npub(crate) mod live {\n"
                + surface()
                + "\n}\n"
            ),
        ),
        ("scheduled", driver),
    ]:
        p = src / (file + ".rs")
        p.write_text(fun(p.read_text()))
    compile_model(model)


if __name__ == "__main__":
    w = Path(sys.argv[1]).resolve()
    verify(w)
    build(w)
