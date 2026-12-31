"""Rebuild the D2 hills from their generating inputs and a three-reach cut."""

import re
import shutil
import sys
from pathlib import Path

d, out = map(Path, sys.argv[1:])
r = out / "runs"
r.mkdir(parents=True)
shutil.copyfile(d / "gw.toml", r / "gw.toml")
for f in d.iterdir():
    if f.suffix in (".man", ".cli", ".sol", ".slp", ".txt", ".inp", ".chn", ".str"):
        shutil.copyfile(f, r / f.name)
snow = '[inputs.snow]\nprecipitation_phase = "legacy_rst"\nsnowpack_model = "legacy_forest"'
for i in range(1, 1001):
    header = (d.parent / "output" / f"H{i}.hbp").open("rb").read(400)
    zone = re.search(rb"zone(\d+).cli", header)[1].decode()
    s = (d / f"zone{zone}.run.toml").read_text().replace("[inputs.snow]", snow)
    s = s.replace("hillslope_id = 1", f"hillslope_id = {i}").replace(
        "H1.hbp", f"H{i}.hbp"
    )
    (r / f"legacy{i}.toml").write_text(s)
    s = s.replace("runfile-v1", "runfile-v2").replace(
        "[outputs]", '[outputs]\npass_layout = "interval_recharge"'
    )
    (r / f"hill{i}.toml").write_text(s)
for n, name in [(3, "fork"), (400, "scale")]:
    m = 8 if n == 3 else 1000

    def copy(ext, lines, name=name):
        (r / f"{name}.{ext}").write_text("\n".join(lines) + "\n")

    for ext, start, each, index in [
        ("chn", 4, 10, 1),
        ("slp", 2, 3, 1),
        ("sol", 3, 3, 2),
    ]:
        rows = (d / f"pw0.{ext}").read_text().splitlines()[: start + each * n]
        rows[index] = rows[index].replace("400", str(n))
        if ext == "sol":
            assert all(x == "1 10000 0.0001" for x in rows[5::3])
            rows[5::3] = ["0 0 0"] * n
        copy(ext, rows)
    rows = (d / "pw0.man").read_text().splitlines()
    assert set(rows[52:]) == {"1"}
    rows[1] = rows[51] = str(n)
    copy("man", rows[: 54 + 3 * n])
    copy("inp", ["1 600", "0", "1", str(n + m)])
    if n == 3:
        copy(
            "str",
            [
                "99.1",
                "2 1 2 3 0 0 0 0 0 0",
                "2 4 5 6 0 0 0 0 0 0",
                "2 7 8 0 9 10 0 0 0 0",
            ],
        )
    else:
        shutil.copyfile(d / "pw0.str", r / "scale.str")
    s = (d / "gw.toml").read_text().split("[[inputs.hillslopes_block]]")[0]
    s = (
        s.replace("runfile-v1", "runfile-v2")
        .replace("pw0.", name + ".")
        .replace("chan.inp", name + ".inp")
    )
    s = s.replace(name + ".chn", name + ".channel.toml").replace(
        'gwcoeff = "gwcoeff.txt"', ""
    )
    s += "[inputs.aquifer]\ninitial_storage_mm = 6.0\nrecession_per_mm_day = 0.16666666666666666\n"
    for i in range(1, m + 1):
        s += f'[[inputs.hillslopes_block]]\nhillslope_id = {i}\npass_file = "../output/H{i}.hbp"\n'
    (r / f"{name}.toml").write_text(
        s + '[outputs]\nformat = "parquet"\noutlet_timing = true\n'
    )
    ch = f'schema = "wepp-forest-channel-groundwater-v1"\nhydraulics = "{name}.chn"\n'
    for i in range(1, n + 1):
        ch += f"""[[reaches]]
reach_id = {i}
drainable_depth_m = 0.6
shallow_turnover_days = 10.0
local_return_fraction = 0.8
initial_shallow_fraction = 0.8333333333333334
"""
    (r / f"{name}.channel.toml").write_text(ch)
