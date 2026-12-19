"""Read matched 1.2.0 and 1.2.1 histories. See README for scratch layout."""
from pathlib import Path
import sys

import pandas as pd
import pyarrow.parquet as pq

report = Path(__file__).resolve().parent
sys.path.insert(0, str(report.parents[1] / "work-packages/20261218_hydrograph_routing"))
import audit  # noqa: E402

root = Path(sys.argv[1])
columns = "pair quantity year julian earlier later change period_earlier period_later".split()


def write(frame, name):
    frame.to_csv(report / name, index=False, float_format="%.12g")


def compare(name, histories, filename):
    write(pd.DataFrame(audit.differences(name, *histories), columns=columns), filename)


def grand():
    series = []
    storm = pd.DataFrame({"end_s": range(600, 7201, 600)})
    for case, version in [("old", "120"), ("new", "121")]:
        deck = root / case
        out = deck / "examples/run-files/output"
        metrics, day = audit.grand(deck, 600)
        print(metrics)
        series.append(day)
        bins = audit.read(out / "bins.csv")
        source = bins[bins.day == 1].set_index("end_s").m3
        storm["hill" + version] = source.reindex(storm.end_s, fill_value=0).values / 600
        storm["outlet" + version] = audit.read(out / "sediment_steps.csv").mean_m3_s[:12]
    write(storm, "storm.csv")
    compare("Grand Lake", series, "grand.csv")


def blackwood():
    old, new = (root / ("bw-" + case) for case in ("old", "new"))
    paths = sorted((old / "output").glob("H*.hbp"))
    assert len(paths) == len(list((new / "output").glob("H*.hbp"))) == 625
    print("changed passes", sum(p.read_bytes() != (new / "output" / p.name).read_bytes()
                                for p in paths))
    for file in sorted((old / "output/interchange").glob("H.*.parquet")):
        a = pq.ParquetFile(file)
        b = pq.ParquetFile(new / "output/interchange" / file.name)
        assert a.schema_arrow.equals(b.schema_arrow)
        assert a.metadata.num_rows == b.metadata.num_rows
        for x, y in zip(a.iter_batches(), b.iter_batches(), strict=True):
            assert x.equals(y)
        print(file.name, a.metadata.num_rows, "values equal")
    times, series = [], []
    for case in [old, new]:
        folder = case / "reports"
        day = audit.sediment(folder)
        events = audit.read(folder / "water_events.csv").set_index(["year", "day"])
        timing = pd.read_csv(folder / "chan.out", sep=r"\s+").set_index(["Year", "Day"])
        assert len(events) == 2557 and day.index.equals(events.index)
        assert timing.index.equals(day.index)
        times.append(timing.Seconds)
        print("max outlet disagreement (kg)", (day.out_kg - events.outlet_sediment_kg).abs().max())
        day["volume_m3"] = events.volume_m3
        day["peak_m3_s"] = events.peak_m3_s
        series.append(day)
    print("changed peak times", (times[0] != times[1]).sum())
    compare("Blackwood", series, "blackwood.csv")
    annual = [data.groupby(level=0).agg({"volume_m3": "sum", "peak_m3_s": "max",
                                         "out_kg": "sum"}) for data in series]
    write(annual[0].join(annual[1], lsuffix="_120", rsuffix="_121").reset_index(), "annual.csv")


if __name__ == "__main__":
    grand()
    if "--blackwood" in sys.argv:
        blackwood()
