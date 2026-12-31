"""Build only in scratch. Emit one winter ledger and one closing state per day."""

import subprocess
import sys
from pathlib import Path

root = Path(sys.argv[1]).resolve()
root.mkdir(parents=True)
with subprocess.Popen(
    [
        "git",
        "archive",
        "3fe2067c",
        "Cargo.lock",
        "Cargo.toml",
        "src",
        "examples",
        "third_party",
    ],
    stdout=subprocess.PIPE,
) as archive:
    subprocess.run(["tar", "-xf", "-"], cwd=root, stdin=archive.stdout, check=True)
    assert archive.wait() == 0


def insert(module, token, extra):
    file = root / "src/continuous" / module
    code = file.read_text()
    assert code.count(token) == 1
    file.write_text(code.replace(token, extra + token))


insert(
    "winter.rs",
    "        let mut bare_rain =",
    """
        let mut snowfall=0_f64;
        let mut rainfall=0_f64;
        let mut rain_on_ice=0_f64;
        let mut wet=0_usize;
        let mut melt=0_f64;
        let mut freeze=0_f64;
        let mut heat=0_f64;
        let mut max_heat=0_f64;
        let mut max_water=0_f64;
""",
)
insert(
    "winter.rs",
    "            if let (Some(column), Some(heat))",
    """
            wet+=usize::from(water>0.);
            snowfall+=frozen as f64;
            rainfall+=rain as f64;
            if self.swe()>0. {rain_on_ice+=rain as f64;}
            let opening=self.swe() as f64;
            let prior_cold=self.column.map_or(0., |v| v.cold_content_m());
""",
)
# Avoid shadowing the heat forcing object.
insert(
    "winter.rs",
    "                self.depth = column.depth_m();",
    """
                melt+=r.melt_m;
                freeze+=r.refreeze_m;
                let change=column.cold_content_m()-prior_cold;
                let energy=(2.1/333.4)*(frozen as f64)*forcing.air_c.min(0.)+
                    rain as f64+forcing.rain_heat_m+r.atmospheric_heat_m-r.exported_heat_m-r.water_m as f64+change;
                let residual=opening+water as f64-r.water_m as f64-column.swe_m() as f64;
                max_heat=max_heat.max(energy.abs());
                max_water=max_water.max(residual.abs());
                heat_sum+=energy;
""",
)
insert(
    "winter.rs",
    "        Ok(WinterRelease {",
    """
        eprintln!("W,{},{j},{wet},{snowfall:.17e},{rainfall:.17e},{rain_on_ice:.17e},{:.17e},{melt:.17e},{freeze:.17e},{heat_sum:.17e},{max_heat:.17e},{max_water:.17e}",
            day.year,input.omitted_m);
""",
)
path = root / "src/continuous/winter.rs"
path.write_text(
    path.read_text().replace("let mut heat=0_f64;", "let mut heat_sum=0_f64;")
)
insert(
    "driver.rs",
    "            Ok(Daily {",
    """
            eprintln!("C,{},{julian},{:.17e},{:.17e},{:.17e},{:.17e},{:.17e},{:.17e}",
                d.year,pack.depth,pack.density,pack.swe(),pack.pending_m(),plant.cover,
                frost.as_ref().map_or(-1.,|f|f.top_layer_frozen_depths_m()[0]));
""",
)
subprocess.run(["cargo", "build", "--locked", "--release"], cwd=root, check=True)
