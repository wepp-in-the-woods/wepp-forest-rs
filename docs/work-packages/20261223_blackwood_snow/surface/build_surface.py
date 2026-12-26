"""Generate experimental hourly snow operators only in a pinned scratch checkout."""

import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "load"))

# isort: split
from build_load import prior
from build_load import variant as single

replace = prior.build.replace
LAWS = ["creep", "strain", "burial"]


def variant(base, law, audit):
    s = single(base, "creep", "zero", audit)
    if law == "creep":
        return s
    assert law in LAWS
    s = replace(s, "pub struct Snow {", "pub struct Snow {\n    partition: Partition,")
    s = replace(
        s,
        "let settle = loading(before,start_c);",
        f"""
            let parts = self.partition.settle(before,start_c,frozen,snow,{str(law == "burial").lower()});
            let settle = parts.ratio;""",
    )
    s = replace(
        s,
        "self.depth = flux.pack.depth;",
        """
            self.partition = if flux.pack.ice > 0. { parts.next } else { Partition::default() };
            self.depth = flux.pack.depth;""",
    )
    s = s[: s.index("fn loading(pack: Inventory")] + (HERE / "surface.rs").read_text()
    if audit:
        s = replace(
            s,
            "            self.ice_c,\n        ]",
            "            self.ice_c, self.partition.mass, self.partition.volume,\n        ]",
        )
        s = replace(
            s,
            "ice_c: z[14],",
            "partition: Partition{mass:z[15],volume:z[16]},ice_c: z[14],",
        )
        s = replace(
            s,
            "heatlog(hour,temp,start_c,heat,self.ice_c);",
            "heatlog(hour,temp,start_c,heat,self.ice_c,self.partition);",
        )
        s = replace(
            s, "t: Thermal, close: f64)", "t: Thermal, close: f64, parts: Partition)"
        )
        s = replace(
            s,
            "t.end_c, t.warm_h, close]",
            "t.end_c, t.warm_h, close, parts.mass, parts.volume]",
        )
    return s


def build(work, laws):
    src = prior.build.source(work / "build")
    path = src / "src/continuous/winter.rs"
    base = path.read_text()
    driver = path.with_name("driver.rs")
    line = "pack.depth = ini.thaw_line[0] as Depth;"
    driver.write_text(
        replace(driver.read_text(), line, line + " pack.initialize_ice();")
    )
    for audit in [False, True]:
        for law in laws:
            if audit and law == "creep":
                continue
            path.write_text(variant(base, law, audit))
            subprocess.run(
                ["cargo", "build", "--release", "--locked", "--jobs", "12"],
                cwd=src,
                check=True,
            )
            (work / law).mkdir(exist_ok=True)
            shutil.copy2(
                src / "target/release/wepp-forest-rs",
                work / law / ("zero-audit" if audit else "zero"),
            )
            print(law, audit, "ready", flush=True)


if __name__ == "__main__":
    build(Path(sys.argv[1]).resolve(), sys.argv[2:] or LAWS)
