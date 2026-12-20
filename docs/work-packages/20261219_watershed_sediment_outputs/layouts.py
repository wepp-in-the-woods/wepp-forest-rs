"""Exercise automatic routing on ordinary daily and historical hourly/SRC3 passes."""
from pathlib import Path
import runpy
import shutil
import subprocess
import sys
import tempfile

import pyarrow.parquet as pq

prepare = runpy.run_path(str(Path(__file__).resolve().parents[1] /
                             "20261219_pollutants/replay.py"))["prepare"]
binary, fixtures = map(Path, sys.argv[1:])
with tempfile.TemporaryDirectory() as scratch:
    deck = prepare(Path(scratch), 0, False)
    ws = (deck/"pw0.run.toml").read_text()
    ws = ws[:ws.index("[outputs.channel_sediment]")]
    ws = ws[:ws.index("[inputs.channel_sediment]")] + ws[ws.index("[[inputs.hillslopes_block]]"):]
    for name, mode in [("daily","daily"), ("hourly","hourly"), ("sources","daily")]:
        control = ws
        if name == "daily":
            hill = deck/"p1.run.toml"
            hill.write_text(hill.read_text().replace('water_balance = "hourly"', 'water_balance = "daily"'))
            subprocess.run([binary,"hillslopes",deck/"output",hill],check=True)
        else:
            shutil.copyfile(fixtures/name/"H1.hbp",deck/"output/H1.hbp")
            control = control.replace("years = 1","years = 3").replace('"p1.cli"','"../delicate-game/p1.cli"')
            if name == "sources":
                control = control.replace("[inputs]","[inputs]\npass_layout = 'forest_sources'")
        path = deck/f"{name}.toml"
        path.write_text(control)
        target = deck/name
        subprocess.run([binary,"watershed",path,target],check=True,stderr=subprocess.PIPE)
        tables = target/"interchange"
        hills = pq.read_table(tables/"sediment_delivery.hill.parquet")
        daily = pq.read_table(tables/"sediment.channel.daily.parquet")
        assert daily.schema.metadata[b"sediment_mode"].decode() == mode
        assert len(daily) == (365 if name=="daily" else 1095)
        assert len(hills) == (1 if name=="daily" else 3)
        assert daily["bed_storage_end_kg"].null_count == (len(daily) if mode=="daily" else 0)
        print(name,mode,len(hills),len(daily),hills["outlet_delivery_kg"].to_pylist(),flush=True)
