"""Trace two days in a scratch N5 build. Keep all production operations intact."""

import subprocess
import sys
from pathlib import Path

root = Path(sys.argv[1]).resolve()
root.mkdir(parents=True, exist_ok=True)
with subprocess.Popen(
    [
        "git",
        "archive",
        "69ba651b",
        "Cargo.toml",
        "Cargo.lock",
        "src",
        "third_party",
        "examples",
    ],
    stdout=subprocess.PIPE,
) as archive:
    subprocess.run(["tar", "-x", "-C", root], stdin=archive.stdout, check=True)
    assert archive.wait() == 0


def edit(marker, addition, after=False):
    path = root / "src/continuous/driver.rs"
    s = path.read_text()
    assert s.count(marker) == 1, marker
    path.write_text(
        s.replace(marker, marker + addition if after else addition + marker)
    )


edit(
    "            transfer.storage = accumulate(capacity as f32, transfer.storage);",
    """
            let audit = matches!((d.year,julian),(1994,300)|(1999,329));
""",
)
edit(
    "            let opening = state.event.surface.mean();",
    """
            if audit {
                println!("P,{},{},{area_m2},{length},{gradient},{ks},{suction},{capacity},{maximum_intensity},{net},{depression},{min_perc}", d.year,index+1);
                for l in &column.layers {
                    println!("L,{},{},{},{},{},{},{},{},{},{},{}",l.dz,l.wp,l.fc,l.ul,l.st,l.ice,l.frost_k,l.lateral_k,l.threshold,l.rock,l.cpm);
                }
            }
""",
)
edit(
    "                let flux = column.drain_hourly(entered",
    """
                if audit {
                    print!("H,{h},{supply},{},{deep}",lateral_in[h] / area as Depth);
                    for l in &column.layers { print!(",{}", l.st); }
                }
""",
)
edit(
    "                drainage.post(h, flux, area as Depth, true);",
    """
                if audit {
                    print!(",{},{}",flux.0,flux.1);
                    for l in &column.layers { print!(",{}", l.st); }
                    println!();
                }
""",
)
edit(
    "                    deep += column.percolate(hour_input)",
    """
                    if audit {
                        let incoming = lateral_in[hour] / area as Depth;
                        print!("H,{hour},{},{incoming}",hour_input-incoming);
                    }
""",
)
edit(
    "                if hour + 1 == substeps {",
    """
                if audit {
                    print!(",{deep}");
                    for l in &column.layers { print!(",{}", l.st); }
                }
""",
)
edit(
    "                // Daily WATBAL posts return at day close.",
    """
                if audit {
                    print!(",{},{}",flux.0,flux.1);
                    for l in &column.layers { print!(",{}", l.st); }
                    println!();
                }
""",
)
edit(
    "                transfer.direct_m2 = partition.direct.map",
    """
                if audit {
                    for h in 0..24 {
                        println!("B,{h},{},{},{}",partition.rain[h],partition.direct[h],return_depths[h]);
                    }
                }
""",
)
assert sys.argv[2:] in ([], ["former"])
if sys.argv[2:]:
    p = root / "src/continuous/soil.rs"
    s = p.read_text()
    old = subprocess.check_output(
        ["git", "show", "f0452aab^:src/continuous/soil.rs"], text=True
    )
    line = next(
        row
        for row in old.splitlines(keepends=True)
        if "let sep = (86400. * fx * k)" in row
    )
    a = s.index("            // Between layers, convert conductivity")
    b = s.index("            if let Some(log)", a)
    assert "(3600. * fx * k).min(vv)" in s[a:b]
    p.write_text(s[:a] + line + s[b:])
subprocess.run(["cargo", "build", "--locked", "--release"], cwd=root, check=True)
