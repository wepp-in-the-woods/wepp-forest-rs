"""Add daily snow state and the snowpack_tests.rs hourly ledger in scratch only."""

import os
import pathlib
import subprocess

root = pathlib.Path(os.environ["X"]) / "observer"
root.mkdir()
with subprocess.Popen(
    [
        "git",
        "archive",
        "5c7f9717",
        "src",
        "Cargo.lock",
        "Cargo.toml",
        "examples",
        "third_party",
        "docs/run-files",
        "tests/fixtures",
    ],
    stdout=subprocess.PIPE,
) as ar:
    subprocess.run(["tar", "-xf", "-"], stdin=ar.stdout, cwd=root, check=True)
    assert ar.wait() == 0


def insert(module, token, extra):
    f = root / "src/continuous" / module
    s = f.read_text()
    assert s.count(token) == 1
    f.write_text(s.replace(token, extra + token))


insert("winter.rs", "    pub bare_rain: bool,", "    pub audit: [f64; 6],\n")
insert(
    "winter.rs", "        let mut bare_rain =", "        let mut audit = [0_f64; 6];\n"
)
insert(
    "winter.rs",
    "                let r = column.step(",
    "                let before = *column;\n",
)
insert(
    "winter.rs",
    "                self.depth = column.depth_m();",
    """
                let snow = forcing.snow_m as f64;
                let liquid = forcing.rain_m as f64;
                let available = before.swe_m() as f64 + snow + liquid;
                let incoming = liquid + forcing.rain_heat_m + 2.1 / 333.4 * snow * forcing.air_c.min(0.);
                let mass = (column.swe_m() as f64 + r.water_m as f64 - available).abs();
                let heat = (r.water_m as f64 - column.cold_content_m() + r.exported_heat_m -
                    (incoming - before.cold_content_m() + r.atmospheric_heat_m)).abs();
                let eps = 32. * Depth::EPSILON as f64;
                assert!(mass <= eps * available && heat <= eps *
                    (available + incoming.abs() + forcing.atmosphere.at_freezing.abs()));
                audit[0]+=snow; audit[1]+=liquid; audit[2]+=r.water_m as f64;
                audit[3]=audit[3].max(mass); audit[4]=audit[4].max(heat); audit[5]+=1.;
""",
)
insert("winter.rs", "            bare_rain,", "            audit,\n")
insert(
    "driver.rs",
    "            let mut winter_input = false;",
    "            let mut obs = [0_f64;6];\n",
)
insert(
    "driver.rs",
    "                hourly = release.hourly;",
    "                obs = release.audit;\n",
)
insert(
    "driver.rs",
    "            let application = if irrigated {",
    """
            if obs[5]!=0. || pack.depth!=0. || natural_m!=0. || pack.pending_m()!=0. || winter_trace!=0. {
                println!("N,{},{julian},{},{},{},{},{},{},{},{},{},{},{}",d.year,index+1,
                    pack.depth,pack.pending_m(),winter_trace,natural_m,obs[0],obs[1],obs[2],obs[3],obs[4],obs[5]);
            }
""",
)
subprocess.run(
    ["cargo", "build", "--locked", "--release", "--offline", "-j", "12"],
    cwd=root,
    check=True,
)
