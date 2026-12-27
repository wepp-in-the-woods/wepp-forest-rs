"""Isolate the look-ahead in a disposable shadow wave. Leave D6 calls untouched."""

import sys
from pathlib import Path

from probe import build, launch, sub


def shadow(src):
    p = src / "wave.rs"
    code = p.read_text()
    begin = code.index("    pub fn advance_observed(")
    end = code.index("\n    }\n}", begin) + 6
    method = code[begin:end].replace("fn advance_observed(", "fn advance_bound(")
    method = sub(
        method,
        "        rain: f64,",
        """        rain: f64,
        window: f64,
        horizon: f64,""",
    )
    method = sub(method, "rain * (left / dt)", "rain * ((horizon - elapsed) / window)")
    assert method.count("rain * (step / dt)") == 2
    method = method.replace("rain * (step / dt)", "rain * (step / window)")
    p.write_text(code + "\nimpl Wave {\n" + method + "\n}\n")
    p = src / "hourly.rs"
    code = p.read_text()
    begin = code.index("    pub async fn synchronized(")
    end = code.index("\n    }\n}", begin) + 6
    method = code[begin:end].replace("fn synchronized(", "fn fixed_horizon(")
    method = sub(method, "surface.advance_observed(", "surface.advance_bound(")
    # The segment can end at an arrival. The physical source and speed
    # envelope still extend to the independently scheduled minute end.
    method = sub(method, "water * (seconds / dt),", "water, dt, end - now,")
    code = sub(code, "Timed::synchronized(", "Timed::fixed_horizon(")
    p.write_text(code + "\nimpl Timed {\n" + method + "\n}\n")
    p = src / "scheduled.rs"
    code = sub(
        p.read_text(),
        "                hourly::probe(index+1,",
        """                for h in 0..24 {
                    eprintln!("DINPUT,{},{},{},{},{},{},{},{},{},{},{},{},{}",index+1,h+1,hourly[h],melt_rates[h],carry,plant_int,residue_int,net,wave_day.partition.rain[h],wave_day.partition.soil[h],wave_day.partition.direct[h],wave_day.history.intake.iter().filter(|a|(a.at_s/3600.).floor() as usize==h).map(|a|a.volume()).sum::<f64>(),rooms[h]);
                }
                hourly::probe(index+1,""",
    )
    p.write_text(code)


if __name__ == "__main__":
    w = Path(sys.argv[1]).resolve() / "bound"
    build(w, shadow)
    if launch(w / "probe", "local", "blackwood", 101, "D"):
        raise RuntimeError("shadow failed")
