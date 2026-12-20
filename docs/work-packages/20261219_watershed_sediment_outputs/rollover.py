"""Replay two calendar years, checking independent mass and storage ledgers."""
import csv
import math
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile

import pyarrow.parquet as pq

prepare = runpy.run_path(str(Path(__file__).resolve().parents[1] /
                             "20261219_pollutants/replay.py"))["prepare"]
binary = Path(sys.argv[1]).resolve()
with tempfile.TemporaryDirectory() as scratch:
    deck = prepare(Path(scratch), 2, True)
    # Deliver a storm early enough to complete hillslope export before New Year.
    path = deck / "p1.run.toml"
    path.write_text(path.read_text().replace("start_day = 366","start_day = 365"))
    dest = deck/"output"
    subprocess.run([binary,"hillslopes",dest,path],check=True)
    # Drive the channel footprint with a January storm after producing the dry
    # hillslope pass. A one-hill deck then has a known zero new sediment supply.
    climate = (deck / "p1.cli").read_text().splitlines()
    for i, line in enumerate(climate[15:], 15):
        fields = line.split()
        if fields[:3] == ["1", "1", "2001"]:
            fields[3:9] = ["80", "1.3", "0.1", "3.1", "15", "8"]
            climate[i] = " ".join(fields)
    (deck / "channel.cli").write_text("\n".join(climate)+"\n")
    ws = deck/"pw0.run.toml"
    ws.write_text(ws.read_text().replace('"p1.cli"', '"channel.cli"') + "\n[inputs.r3_response]\nloose_critical_ratio = 0.0\n")
    subprocess.run([binary,"watershed",deck/"pw0.run.toml",dest],check=True)
    tables = dest/"interchange"
    hills = pq.read_table(tables/"sediment_delivery.hill.parquet").to_pylist()
    pollutants = pq.read_table(tables/"pollutant.channel.parquet").to_pylist()
    daily = pq.read_table(tables/"sediment.channel.daily.parquet").to_pylist()
    assert len(hills) == 2 and len(daily) == 731
    with (dest/"bed_storage.csv").open() as stream:
        records = [r for r in csv.DictReader(stream) if r["element"]=="0"]
    for row in hills:
        year = row["year"]
        routed = row["outlet_delivery_kg"]
        tracer, = (r["particulate_kg"]*1000 for r in pollutants
                   if r["year"]==year and r["constituent_id"]=="TP")
        ledger = math.fsum(float(r["out_hill_kg"]) for r in records if int(r["year"])==year)
        assert math.isclose(routed, tracer, rel_tol=1e-12), (year,routed,tracer,ledger)
        assert math.isclose(routed, ledger, rel_tol=1e-12)
        print(year,"export",row["hillslope_export_kg"],"delivery",routed,"kg",
              "SDR",row["hillslope_to_outlet_sdr"],"channel ratio",row["channel_delivery_ratio"])
    assert hills[1]["hillslope_export_kg"] == 0 < hills[1]["outlet_delivery_kg"]
    assert hills[1]["channel_delivery_ratio"] is None and hills[1]["hillslope_to_outlet_sdr"] is None
    assert daily[365]["bed_storage_end_kg"] > 0
