"""One-off diagnostic on pinned frozen sources after A05 instrumentation."""

from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "20261221_hydrology_architecture"))
from build import change

src = Path(sys.argv[1]) / "src/continuous"
with (src / "soil.rs").open("a") as out:
    out.write("const WIDE: bool = " + sys.argv[2] + ";\n")
    out.write((HERE / "column.rs").read_text())
mod = src / "mod.rs"
change(
    mod,
    "let mut entered = 0.;",
    """
let mut columns=Vec::new();
let trace_week=d.year==11 && (66..=72).contains(&julian);
let mut entered = 0.;""",
)
change(
    mod,
    "deep += column.percolate(supply + lateral_in[h] / area)?;",
    """
let a = supply + lateral_in[h] / area;
let left = audit::soil(column);
let sep = column.experiment(&mut columns, a, trace_week)?;
deep += sep;
let right = audit::soil(column);""",
)
change(
    mod,
    "lateral_out[h] = lat * area;",
    """
eprintln!("HOUR {} {} {} {} {} {} {} {} {} {} {} {} {} {}", d.year,julian,index+1,h+1,
area,left,f64::from(a),f64::from(sep),right,right,f64::from(lat),f64::from(overflow),
f64::from(drained),audit::soil(column));
lateral_out[h] = lat * area;""",
)
change(
    mod,
    "deep += column.percolate(hour_input).map_err(|e| {",
    """
let left=audit::soil(column);
let sep=column.experiment(&mut columns,hour_input,trace_week).map_err(|e| {""",
)
change(mod, "deep = column.percolate_daily(daily_fin);", "unreachable!();")
change(
    mod,
    """                    })?;
                } else {
                    unreachable!();""",
    """
                    })?;
deep+=sep;
eprint!("HOUR {} {} {} 24 {} {} {} {} {} ", d.year,julian,index+1,area,left,
f64::from(hour_input),f64::from(sep),audit::soil(column));
                } else {
                    unreachable!();""",
)
change(
    mod,
    "let (lat, overflow, drained) = if hourly_balance",
    """
let after_et=audit::soil(column);
let (lat, overflow, drained) = if hourly_balance""",
)
change(
    mod,
    "return_depths[hour] = overflow;",
    """
eprintln!("{} {} {} {} {}",after_et,f64::from(lat),f64::from(overflow),
f64::from(drained),audit::soil(column));
return_depths[hour] = overflow;""",
)
