"""Run both explicit closures on matched P2 schedules and audit the strip histories."""
import ast
import csv
import math
from pathlib import Path
import re
import shutil
import subprocess
import sys

HERE = Path(__file__).resolve().parent
IRR = HERE.parent / "20261216_mr03_mr04_irrigation"
BINARY = Path("target/release/wepp-forest-rs").resolve()
WIDTH, LENGTH = 894., 135.9
US_TONS_AC = 4046.8564224 / (907.18474 * WIDTH * LENGTH)


def compare(work):
    for suffix in ("", "-daily"):
        seed = work/("parent"+suffix)
        subprocess.run([sys.executable, "-B", IRR/"replay.py", seed, "--binary", BINARY]
                       + (["--daily"] if suffix else []), check=True)
        for method, folder in (("mixed", "parent"), ("spatial", "revised")):
            for original in sorted(seed.iterdir()):
                path = work/(folder+suffix)/original.name
                if folder != "parent":
                    shutil.copytree(original, path)
                deck = path/"p2.run.toml"
                if not path.name.startswith("furrow-"):
                    continue
                deck.write_text(deck.read_text().replace('furrow_transport = "mixed"\n',"").replace('system = "furrow"',
                    f'system = "furrow"\nfurrow_transport = "{method}"'))
                command = [BINARY, "run", deck]
                daily = subprocess.check_output(command)
                (path/"daily.csv").write_bytes(daily)
                if path.name in ("furrow-early", "furrow-late"):
                    for day in (150, 151, 152):
                        trace = subprocess.run([*command,"--trace","1",str(day)],
                                               check=True, capture_output=True)
                        assert trace.stdout == daily
                        (path/f"day-{day}.txt").write_bytes(trace.stderr)
    subprocess.run([sys.executable, "-B", IRR/"audit.py", work], check=True)
    for row in csv.DictReader((work/"comparisons.csv").read_text().splitlines()):
        if row["field"] != "sed_leave_kg_m":
            assert not row["first_change_day"], row


def trace(path, label):
    cumulative = 0.
    for day in (150,151):
        for line in (path/f"day-{day}.txt").read_text().splitlines():
            if not line.startswith("furrow_interval="):
                continue
            t = {k:float(v) for k,v in re.findall(r"(\w+): ([^, }\[]+)", line)}
            det, dep, out, mobile = [math.fsum(ast.literal_eval(x))
                                     for x in re.findall(r"_kg=(\[.*?\])", line)]
            cumulative += out
            yield dict(model=label, elapsed_s=(day-150)*86400+t["end"]-82800,
                       dt_s=t["dt"], applied_mm=t["head"]*1000, entry_mm=t["entry"]*1000,
                       out_mm=t["outlet"]*1000, closing_mm=t["closing"]*1000,
                       detached_kg=det, deposited_kg=dep, exported_kg=out,
                       mobile_kg=mobile, cumulative_ton_ac=cumulative*US_TONS_AC)


if __name__ == "__main__":
    work = Path(sys.argv[1]).resolve()
    work.mkdir()
    compare(work)
    all_rows = []
    for name, folder in (("Mixed", "parent"), ("Spatial", "revised")):
        rows = list(trace(work/folder/"furrow-late", name))
        for key in ("detached_kg","deposited_kg","exported_kg"):
            kg = math.fsum(r[key] for r in rows)
            print(name,key,kg,kg*US_TONS_AC,"US short tons/acre")
        all_rows.extend(rows)
    with (work/"p2.csv").open("w") as f:
        writer = csv.DictWriter(f,all_rows[0].keys(),lineterminator="\n")
        writer.writeheader()
        writer.writerows(all_rows)
