"""Replay hill 1 to split the terminal OFE surface response and check HBP bytes."""

import datetime as dt
import hashlib
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pandas as pd
from panel import ARMS, original


def make(work):
    # A separate executable avoids writing 24 hourly values for every panel run.
    root = work / "trace"
    shutil.copytree(work / "model", root, ignore=shutil.ignore_patterns("target"))
    p = root / "src/continuous/driver.rs"
    marker = "            let returnflow = returnflow as f32;"
    code = """            if matches!((d.year,julian),(1994,300)|(1999,329)|(1997,1)|(1996,322)) {
                eprintln!("RETURN,{},{},{},{},{},{},{}",d.year,julian,index+1,
                    area_m2,storm_volume / length,returnflow,total_area);
            }
"""
    text = p.read_text()
    assert text.count(marker) == 1
    p.write_text(text.replace(marker, code + marker))
    subprocess.run(
        ["cargo", "build", "--locked", "--release", "-j", "8"], cwd=root, check=True
    )


def run(job):
    archive, work, basin, arm = job
    src = work / basin / ("D-" + arm)
    if arm == "active":
        src = original(archive, basin, "D")
    elif arm == "listed":
        src = archive / "storage" / basin / "D-listed"
    home = work / "return" / basin / arm
    dest = home / "runs"
    dest.mkdir(parents=True)
    (home / "study-arm").write_text(arm if arm in ARMS else "partial")
    for name in [
        "p1.run.toml",
        "p1.man",
        "p1.cli",
        "p1.slp",
        "pmetpara.txt",
        "gwcoeff.txt",
        "frost.txt",
    ]:
        (dest / name).symlink_to(src / "runs" / name)
    lines = (src / "runs/p1.sol").read_text().splitlines()
    j = lines.index("Any comments:") + 1
    n = int(lines[j].split()[0])
    if arm == "active":
        # Restore INPUT's increment in the deck. Both profiles already have
        # complete cells. Require identical pass bytes below.
        for _ in range(n):
            j += 1
            j += int(lines[j].split("'")[4].split()[0])
            row = lines[j].split()
            row[0] = str(float(row[0]) + 200)
            lines[j] = " ".join(row)
            j += 1
    (dest / "p1.sol").write_text("\n".join(lines) + "\n")
    with (home / "log").open("x") as out, (home / "err").open("x") as err:
        subprocess.run(
            [
                work / "trace/target/release/wepp-forest-rs",
                "hillslopes",
                home / "hill",
                dest / "p1.run.toml",
                "--threads",
                "1",
            ],
            cwd=home,
            stdout=out,
            stderr=err,
            check=True,
        )
    return home


def report(archive, work):
    result = []
    for b in ["cedar", "blackwood"]:
        for arm in ["active", "listed", *ARMS]:
            home = work / "return" / b / arm
            data = (home / "hill/H1.hbp").read_bytes()
            digest = hashlib.sha256(data).hexdigest()
            src = work / b / ("D-" + arm)
            if arm == "active":
                src = original(archive, b, "D")
            elif arm == "listed":
                src = archive / "storage" / b / "D-listed"
            assert data == (src / "hills/1/H1.hbp").read_bytes(), (b, arm)
            df = pd.read_parquet(home / "hill/interchange/H.pass.parquet")
            for s in (home / "err").read_text().splitlines():
                if not s.startswith("RETURN,"):
                    continue
                _, y, j, i, area, storm, flow, total = s.split(",")
                if int(i) != (1 if b == "cedar" else 2):
                    continue
                date = dt.date(int(y), 1, 1) + dt.timedelta(days=int(j) - 1)
                if str(date) not in (
                    ["1994-10-27", "1999-11-25"]
                    if b == "cedar"
                    else ["1996-11-17", "1997-01-01"]
                ):
                    continue
                runvol = df.loc[
                    (df.year == int(y)) & (df.julian == int(j)), "runvol"
                ].item()
                scale = 1000 * float(area) / float(total)
                surface = 1000 * runvol / float(total)
                direct = float(storm) * scale
                returned = float(flow) * scale
                assert abs(surface - direct - returned) < 0.001, (
                    b,
                    arm,
                    date,
                    surface,
                    direct,
                    returned,
                )
                result.append(
                    {
                        "basin": b,
                        "arm": arm,
                        "date": date,
                        "surface_mm": surface,
                        "storm_or_runon_mm": direct,
                        "local_return_mm": returned,
                        "hbp_sha256": digest,
                    }
                )
    assert len(result) == 20
    pd.DataFrame(result).to_csv(work / "returns.csv", index=False, float_format="%.10g")


if __name__ == "__main__":
    archive, work = (Path(x).resolve() for x in sys.argv[1:3])
    if sys.argv[3] == "run":
        make(work)
        with ThreadPoolExecutor(5) as pool:
            list(
                pool.map(
                    run,
                    [
                        (archive, work, b, k)
                        for b in ["cedar", "blackwood"]
                        for k in ["active", "listed", *ARMS]
                    ],
                )
            )
    else:
        report(archive, work)
