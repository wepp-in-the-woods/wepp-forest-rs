"""Build the continuous Blackwood trials only in an archived source tree."""

import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "load"))

# isort: split
from build_load import prior, variant

replace = prior.build.replace


def kernel(base, arm, audit):
    s = variant(base, "creep", arm, audit)
    # Keep the original four MELT terms and the prior clock and phase split.
    s = (
        s[: s.index("            let heat = exposure(")]
        + """
            let settle = loading(before,start_c);
            """
        + s[s.index("let tf = temp * 1.8;") :]
    )
    s = (
        s[: s.index("                    let energy = 0.0254")]
        + """
            let met=Forcing{air: temp.into(), dry:0.0254*(a+b+c) as f64,
                   slope:slope(wind.into(),cover.into(),wind_adjustment.into()),
                   rain_heat:0.0254*d as f64};
            let phase=Phase::hour(self.ice as f64,self.liquid as f64 + rain as f64,
                                  frozen as f64, start_c, met);
            let flux=before.update(phase,frozen,snow,rain,settle,"""
        + ("0." if arm == "zero" else "0.01")
        + """);
            self.ice_c=phase.temp;
            """
        + s[s.index("self.depth = flux.pack.depth;") :]
    )
    s = (
        s[: s.index("impl Inventory {")]
        + s[
            s.index(
                "// Audit build only."
                if audit
                else "impl Snow {\n    pub(super) fn initialize_ice"
            ) :
        ]
    )
    s = (
        s[: s.index("// Diagnostic ice temperature only.")]
        + s[s.index("// Vionnet et al.") :]
    )
    if audit:
        s = (
            s[: s.index("fn heatlog(")]
            + """
fn heatlog(hour:usize, t:f64, m:Forcing, p:Phase, fresh:Depth) {
    TEMPERATURE.with_borrow_mut(|file| {
        for v in [m.air,t,p.temp,m.dry,m.slope,m.rain_heat,p.freeze,p.excess,p.unused,p.cold_h,fresh as f64] {
            file.write_all(&v.to_le_bytes()).unwrap();
        }
        if hour==24 { file.flush().unwrap(); }
    });
}
"""
            + s[s.index("// Vionnet et al.") :]
        )
        s = replace(
            s,
            "heatlog(hour,temp,start_c,heat,self.ice_c);",
            "heatlog(hour,start_c,met,phase,frozen);",
        )
    return s + (HERE / "phase.rs").read_text()


def build(work):
    src = prior.build.source(work / "build")
    path = src / "src/continuous/winter.rs"
    base = path.read_text()
    driver = path.with_name("driver.rs")
    line = "pack.depth = ini.thaw_line[0] as Depth;"
    driver.write_text(
        replace(driver.read_text(), line, line + " pack.initialize_ice();")
    )
    dest = work / "thermal"
    dest.mkdir(exist_ok=True)
    for audit in [False, True]:
        for arm in ["zero", "pore"]:
            path.write_text(kernel(base, arm, audit))
            subprocess.run(
                ["cargo", "build", "--release", "--locked", "--jobs", "12"],
                cwd=src,
                check=True,
            )
            name = arm + ("-audit" if audit else "")
            shutil.copy2(src / "target/release/wepp-forest-rs", dest / name)
            print(name, "built", flush=True)


if __name__ == "__main__":
    build(Path(sys.argv[1]).resolve())
