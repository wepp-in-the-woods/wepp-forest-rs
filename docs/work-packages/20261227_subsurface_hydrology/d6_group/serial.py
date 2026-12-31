"""Check the synchronized schedule against the one-way day driver at matched precision."""

import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from make import ARCH, replace_span
from run import FIELDS, launch


def build(w):
    home = w / "serial"
    m = home / "model"
    shutil.copytree(
        ARCH / "candidate/model", m, ignore=shutil.ignore_patterns("target")
    )
    p = m / "src/continuous/driver.rs"
    # Do not rescale previously accepted f64 volumes to rounded f32 reports.
    s = replace_span(
        p.read_text(),
        "        let mut applied =",
        "        let j=h*STEPS;",
        "        let surface=combined;\n",
    )
    s = replace_span(
        s, "        let actual = f64::from(flux.0 * self.area);", "    }\n}", ""
    )
    # Feed the independent per-column cascade only local intake and return.
    # Accepted lateral volumes travel separately in the original eight bins.
    s = replace_span(
        s,
        "                    } else if funded > 0. {",
        "                    column.prepare_hour(gradient,length);",
        """                    } else if fin < 0. {
                        ((f64::from(fin)+funded)/24. + (1.-return_fraction)*f64::from(transfer.hourly_return_volume[hour])/f64::from(area)) as Depth
                    } else {
                        partition.as_ref().unwrap().soil[hour] as Depth + transfer.hourly_return_volume[hour]/area
                    };
""",
    )
    p.write_text(s)
    with (home / "build.log").open("xb") as f:
        subprocess.run(
            ["cargo", "build", "--release", "--locked", "--offline", "-j", "12"],
            cwd=m,
            stdout=f,
            stderr=f,
            check=True,
        )
    with ThreadPoolExecutor(5) as pool:
        codes = list(pool.map(lambda t: launch(home, "cascade", *t, "S"), FIELDS))

        if any(codes):
            raise RuntimeError(codes)


if __name__ == "__main__":
    build(Path(sys.argv[1]).resolve())
