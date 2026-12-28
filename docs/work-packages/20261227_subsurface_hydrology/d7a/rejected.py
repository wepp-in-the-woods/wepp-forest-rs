"""Observe the previous solver's winter handoff on a rejected P25 hill. No bypass."""

import math
import sys
import subprocess
from pathlib import Path


def main(work, patched):
    root = work / ("repair44" if patched else "partition44")
    root.mkdir()
    with subprocess.Popen(
        [
            "git",
            "archive",
            "dc39d2d6",
            "Cargo.toml",
            "Cargo.lock",
            "src",
            "third_party",
            "examples",
            "docs/run-files",
            "tests/fixtures",
        ],
        stdout=subprocess.PIPE,
    ) as p:
        subprocess.run(["tar", "-xf", "-"], cwd=root, stdin=p.stdout, check=True)
        assert p.wait() == 0
    frost = root / "src/continuous/frost.rs"
    source = (work / "old/src/continuous/frost.rs" if patched else frost).read_text()
    a = "                    let rest = fine.slsw_theta * unfrozen_depth_m;"
    b = "                    return (0., true);"
    start = source.index(a)
    end = source.index(b, start)
    frost.write_text(
        source[:start]
        + a
        + """
                    let stock=|cells:&[FrostFineLayerState]| cells.iter().map(|c| (c.fine_layer_thickness_m-c.slfsd_m)*c.slsw_theta).sum::<Depth>();
                    let liquid=stock(&fine_layers[index+1..]);
                    let held=*watbtm_m;
                    let receiver=fine_layers.get(index+1).map_or(0.,|c| c.fine_layer_thickness_m-c.slfsd_m);
                    let fine=&mut fine_layers[index];
"""
        + source[start + len(a) : end]
        + """
                    let gain=stock(&fine_layers[index+1..])-liquid;
                    eprintln!("displace,{rest},{receiver},{gain},{}",*watbtm_m-held);
"""
        + source[end:]
    )
    p = root / "src/continuous/driver.rs"
    s = p.read_text()
    key = "            let mut winter_input = false;"
    assert s.count(key) == 1
    s = s.replace(
        key,
        """
            let before_ice=soil::stock(column);
            let before_thaw=frost.as_ref().map_or(0.,|f| f64::from(f.thaw_storage()));
            let before_swe=f64::from(pack.swe())+pack.pending_m();
"""
        + key,
    )
    key = "            let natural = natural_m as f32;"
    assert s.count(key) == 2
    s = s.replace(
        key,
        """
            if d.year==1994 && julian==12 {
                let a=f64::from(area_m2);
                let ice=(soil::stock(column)-before_ice)*a;
                let thaw=(frost.as_ref().map_or(0.,|f| f64::from(f.thaw_storage()))-before_thaw)*a;
                let snow=(f64::from(pack.swe())+pack.pending_m()-before_swe)*a;
                eprintln!("winter,{},{a},{ice},{thaw},{snow},{},{}",index+1,f64::from(natural_m)*a,d.prcp*a);
            }
"""
        + key,
        1,
    )
    s = s.replace(
        "let mut winter_input = false;",
        "let mut winter_input = false; let mut frost_hour=0;",
    ).replace(
        "f.hour(",
        """frost_hour+=1;
                            if d.year==1994 && julian==12 && index==10 { eprintln!("begin,{frost_hour}"); }
                            f.hour(""",
    )
    p.write_text(s)
    target = root / "target"
    subprocess.run(
        [
            "cargo",
            "build",
            "--release",
            "--locked",
            "--bin",
            "wepp-forest-rs",
            "--target-dir",
            target,
        ],
        cwd=root,
        check=True,
    )
    with (root / "trace.txt").open("w") as log:
        r = subprocess.run(
            [
                target / "release/wepp-forest-rs",
                "hillslopes",
                root / "out",
                work / "P25/blackwood/D-both/runs/p44.run.toml",
                "--threads",
                "1",
            ],
            stdout=log,
            stderr=subprocess.STDOUT,
        )
    assert (r.returncode == 0) == patched
    record(root / "trace.txt", patched)


def record(trace, patched):
    lines = trace.read_text().splitlines()
    error = "residual 32.64042520892657 m3"
    assert any(error in line for line in lines) != patched
    assert any("published=false" in line for line in lines) != patched
    i = lines.index("begin,6")
    _, rest, open_m, gain, held = lines[i + 1].split(",")
    assert float(open_m) == 0
    assert math.isclose(
        float(rest) * 5889.38671875, 32.64042520892657, rel_tol=0, abs_tol=1e-10
    )
    assert math.isclose(
        float(gain) + float(held), float(rest) if patched else 0.0, abs_tol=1e-15
    )
    print(lines[i + 1])
    header = "ofe,area_m2,soil_change_m3,thaw_change_m3,pack_and_pending_change_m3,natural_release_m3,precipitation_m3"
    rows = [
        line.removeprefix("winter,") for line in lines if line.startswith("winter,")
    ]
    assert len(rows) == 11
    loss = 0.0
    for i, row in enumerate(rows, 1):
        ofe, area, soil, thaw, snow, out, rain = map(float, row.split(","))
        assert ofe == i and area > 0 and snow == out == rain == 0
        loss += rain - out - snow - soil - thaw
        if i < 11:
            assert abs(loss) < 1e-10
    assert math.isclose(
        loss, 0.0 if patched else 32.64042520892657, rel_tol=0, abs_tol=1e-10
    )
    Path(__file__).with_name(
        "corrected44.csv" if patched else "winter44.csv"
    ).write_text("\n".join([header, *rows, ""]))
    print(loss, "m³ missing across the winter step")


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve(), sys.argv[2:] == ["patched"])
