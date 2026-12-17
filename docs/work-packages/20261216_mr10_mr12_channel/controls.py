"""Exercise generated layouts and route across a leap day and year end."""
import datetime as dt
import math
import subprocess
import sys
from pathlib import Path

from grand_lake import stage, read

work = Path(sys.argv[1]).resolve()
binary = Path("target/release/wepp-forest-rs").resolve()
before = work / "before"


def reject(*args):
    p = subprocess.run(args, capture_output=True)
    assert p.returncode != 0 and p.stderr, args
    print(p.stderr.decode().strip().splitlines()[-1])


for name in ["daily", "src3", "calendar"]:
    folder = work / name
    folder.mkdir()
    stage(folder, "midnight" if name == "calendar" else "first")
    hill = folder / "p1.run.toml"
    deck = folder / "pw0.run.toml"
    flags = ["--forest-sources"] if name == "src3" else []
    if name == "calendar":
        cli = folder / "p1.cli"
        rows = cli.read_text().splitlines()[:15]
        rows[4] = rows[4].replace("30 1 1", "30 2020 2")
        for i in range(731):
            d = dt.date(2020, 1, 1) + dt.timedelta(days=i)
            rows.append(f"{d.day} {d.month} {d.year} 0 0 0 0 11 1 180 2 170 -2")
        cli.write_text("\n".join(rows)+"\n")
        for path in [hill, deck]:
            path.write_text(path.read_text().replace("years = 1", "years = 2"))
        with hill.open("a") as f:
            for day in (366, 731):
                f.write(f"\n[[inputs.rain_events]]\nstart_day = {day}\nstart_s = 84600\n"
                        "duration_s = 1800\ndepth_mm = 80\n")
    else:
        text = deck.read_text()
        deck.write_text(text.split("[inputs.channel_sediment]")[0] + "[[inputs.hillslopes_block]]"
                        + text.split("[[inputs.hillslopes_block]]")[1].split("[outputs.channel_sediment]")[0])
        if name == "daily":
            hill.write_text(hill.read_text().replace('= "hourly"', '= "daily"'))
        else:
            # Same return-only day 1 and mixed day 4 as tests/parquet.rs.
            cli = folder / "p1.cli"
            rows = cli.read_text().splitlines()
            for day in range(1, 10):
                hours = 1.3 if day == 4 else 12.
                rows[14+day] = f"{day} 1 1 80.0 {hours} 0.1 3.1 15.0 8.0 120 2.3 182 5.0"
            cli.write_text("\n".join(rows)+"\n")
    out = folder / "output"
    subprocess.run([binary, "hillslopes", out, "--write-pass", *flags, "1", hill], check=True)
    hbp = (out / "H1.hbp").read_bytes()
    assert hbp == subprocess.check_output([binary, "write-pass", hill, "1", *flags])
    inlet = subprocess.check_output([binary, "pass-boundary", deck, *flags])
    (folder / "inlet.csv").write_bytes(inlet)
    print(name, len(hbp), len(inlet.splitlines())-1)
    if name == "calendar":
        reject(before, "pass-boundary", deck)
    else:
        assert inlet == subprocess.check_output([before, "pass-boundary", deck, *flags])
        reject(binary, "watershed", deck, folder/"invalid", *flags, "--sediment", "hourly")
    for mode, opts in [("default", []), ("average", ["--interval-average"])]:
        subprocess.run([binary, "watershed", deck, folder/mode, *flags, *opts], check=True)
        if name == "calendar":
            rows = read(folder/mode/"sediment_budget.csv")
            assert len(rows) == 731
            for i in (58, 365, 730):
                kg = float(rows[i]["closing_suspended_kg"])
                print(mode, rows[i]["year"], rows[i]["day"], "closing kg", kg)
                assert math.isfinite(kg) and kg > 0.
                if i < 730:
                    assert kg == float(rows[i+1]["opening_suspended_kg"])
