"""Record water storage after each hourly close in the I0 scratch observer."""

from pathlib import Path

path = Path("src/continuous/driver.rs")
code = path.read_text()
before = "if julian == 7 && h == 5 { observe(6, column); }"
assert code.count(before) == 1
code = code.replace(before, "if (7..=13).contains(&julian) { observe(h+1, column); }")
before = "                observe(0, column);"
assert code.count(before) == 1
path.write_text(
    code.replace(
        before,
        before
        + """
                if julian == 1 {
                    for (layer,l) in column.layers.iter().enumerate() {
                        eprintln!("L,{index},{layer},{},{},{},{},{},{}",l.dz,l.wp,l.ul,l.ks,l.lateral_k,l.rock);
                    }
                }""",
    )
)

# The final exchange closes after the daily evaporation routine. Measure
# the actual change, separate from later plant use and from flux through soil.
code = path.read_text()
before = "                    if let Some((kcb, rawp)) = coefficients {"
assert code.count(before) == 1
code = code.replace(
    before,
    """                    let before_evap = soil::stock(column);
"""
    + before,
)
before = "                }\n                let flux = if let Some(line) = line {"
assert code.count(before) == 1
path.write_text(
    code.replace(
        before,
        """                    if julian <= 14 {
                        let a = f64::from(area);
                        eprintln!("B,{julian},{index},{},{},{},{},{}", before_evap*a, soil::stock(column)*a,
                            f64::from(residue_int)*a, f64::from(es)*a, coefficients.is_some());
                    }
"""
        + before,
    )
)
