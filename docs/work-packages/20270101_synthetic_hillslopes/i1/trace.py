"""Apply only to an I0 diagnostic source archive, one model thread per process."""

import sys
from pathlib import Path


def replace(file, before, after):
    path = Path(file)
    s = path.read_text()
    assert s.count(before) == 1, before
    path.write_text(s.replace(before, after))


if sys.argv[1] == "fixed":
    # A ten-minute face history cannot supply the optional five-minute peak report.
    replace(
        "src/continuous/driver.rs",
        "let report_peak = hourly_balance",
        "let report_peak = false && hourly_balance",
    )
    f = "src/continuous/d6.rs"
    replace(
        f,
        "fn new(count: usize, variable_width: bool)",
        "fn new(count: usize, _variable_width: bool)",
    )
    replace(f, "fn active(&self, hour: usize)", "fn active(&self, _hour: usize)")
    # Use connected routing even on the single-section control.
    replace(
        f,
        "(self.arrivals.len() > 1).then(|| hourly::SurfaceLink {",
        "Some(hourly::SurfaceLink {",
    )
    replace(
        f,
        "refinement: variable_width.then(Refinement::default)",
        "refinement: Some(Refinement::default())",
    )
    replace(f, "self.0.get() & (1 << hour) != 0", "true")
    sys.exit()

f = "src/continuous/erosion/timed/distributed.rs"
marker = "                    let (_, mass, mut solved) = solve::<true>("
replace(
    f,
    marker,
    """                    eprintln!("P,{},{},{h},{idx},{dt}",source.1,source.0);
"""
    + marker,
)
marker = "            let supply = load + det;"
replace(
    f,
    marker,
    """            if source.1 <= 14 {
                eprintln!("E,{},{},{h},{idx},{dt},{load},{det},{dep},{},{},{},{},{},{},{},{},{},{},{},{face},{ret}",
                    source.1,source.0,total(exported),link.kg[0],link.kg[1],link.kg[2],link.kg[3],link.kg[4],
                    exported[0],exported[1],exported[2],exported[3],exported[4]);
            }
"""
    + marker,
)
marker = "    let friction = if let Some(c) = cache {"
replace(
    "src/continuous/erosion.rs",
    marker,
    """    if DISTRIBUTED {
        let scale=duration*transport.tcend_kg_s_m.max(WAVE1_TCEND_FLOOR)*width/spacing*strip_scale*plane.fwidth;
        eprintln!("R,{},{},{},{},{},{},{},{},{},{}",hydraulics.shrsol_pa,hydraulics.shrend_pa,
          inputs.shcrit_pa*inputs.tcadjf,gradient,slopes.slpend,discharge,hydraulics.width_m,
          result.interrill_contribution_kg_m2*plane.slplen*plane.fwidth,scale,result.load.len());
        for (l,c) in result.load.iter().zip(&result.tcap) {
            eprintln!("V,{},{}",l*scale,c*scale);
        }
    }
"""
    + marker,
)
marker = '    validate_finite("erosion.shears.shear", shear)?;'
replace(
    "third_party/openwepp/erosion/erosion_operands.rs",
    marker,
    """    eprintln!("Z,{sslope},{depth},{width_m},{shear},{hydrad},{frcsol},{frctrl}");
"""
    + marker,
)
