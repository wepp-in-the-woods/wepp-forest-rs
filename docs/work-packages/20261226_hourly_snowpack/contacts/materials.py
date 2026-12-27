"""Screen retained contacts in the archived source and prepared profiles."""

import hashlib
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

PACKAGE = Path(__file__).resolve().parents[1]
RUNS = {"cedar": "wa/warming-championship", "blackwood": "gr/graceful-ratification"}


def areas(prior, basin):
    audit = pd.read_csv(prior / "daily" / basin / "D-same/audit.csv")
    for h in audit.itertuples():
        file = prior / basin / f"D-same/hills/{h.hill}/interchange/H.wat.parquet"
        frame = next(
            pq.ParquetFile(file).iter_batches(
                batch_size=h.ofes, columns=["Area", "OFE"]
            )
        ).to_pandas()
        assert frame.OFE.tolist() == list(range(1, h.ofes + 1))
        assert np.isclose(frame.Area.sum(), h.area, rtol=1e-6)
        deck = (prior / basin / f"D-same/runs/p{h.hill}.sol").read_text()
        profiles = iter(deck.split("Any comments:")[1].strip().splitlines()[1:])
        for row in frame.itertuples():
            count = int(next(profiles).split("'")[4].split()[0])
            layers = [next(profiles).split() for _ in range(count)]
            next(profiles)  # restrictive layer
            z = [int(float(a[0])) for a in layers]
            k = [float(a[2]) for a in layers]
            yield {
                "basin": basin,
                "hill": h.hill,
                "ofe": row.OFE,
                "area": row.Area,
                "bottom_mm": "/".join(map(str, z)),
                "k_mm_h": "/".join(map(str, k)),
                "drops_mm": "/".join(str(d) for d, a, b in zip(z, k, k[1:]) if a > b),
            }
        assert next(profiles, None) is None


def main(prior, out):
    maps = pd.read_csv(PACKAGE / "conductivity/inputs.csv").query("mode=='D'").copy()
    maps["mukey"] = maps.mapping.str.split("-").str[0].astype(int)
    weights = pd.DataFrame(r for b in RUNS for r in areas(prior, b))
    panel = maps.merge(weights, validate="1:1")
    assert len(maps) == len(weights) == len(panel)
    assert panel.apply(
        lambda r: float(r.k_mm_h.split("/")[0]) == r.prepared_k_mm_h, axis=1
    ).all()
    panel["area_pct"] = 100 * panel.area / panel.groupby("basin").area.transform("sum")
    panel[
        [
            "basin",
            "hill",
            "ofe",
            "mapping",
            "area",
            "area_pct",
            "bottom_mm",
            "k_mm_h",
            "drops_mm",
        ]
    ].to_csv(out / "prepared.csv", index=False, float_format="%.10g")
    print(panel.groupby(["basin", "drops_mm"]).area_pct.agg(["size", "sum"]))
    source = pd.read_csv(PACKAGE / "storage/source.csv")
    rows = []
    for (b, m), group in panel.groupby(["basin", "mukey"]):
        path = Path("/wc1/runs") / RUNS[b] / f"soils/{m}.sol"
        assert group.sha256.eq(hashlib.sha256(path.read_bytes()).hexdigest()).all()
        text = path.read_text().split("Any comments:")[1].strip().splitlines()
        horizons = source[(source.basin == b) & (source.mukey == m)].sort_values(
            "bottom"
        )
        layers = {
            int(float(line.split()[0])): float(line.split()[2]) for line in text[2:-1]
        }
        assert set(layers) - set(horizons.bottom) <= {200}
        if 200 in set(layers) - set(horizons.bottom):
            assert layers[200] == layers[next(d for d in horizons.bottom if d > 200)]
        k = [layers[d] for d in horizons.bottom]
        bottom = (10 * horizons.hzdepb_r).astype(int).tolist()
        rows.append(
            {
                "basin": b,
                "mukey": m,
                "component": horizons.compname.iloc[0],
                "ofes": len(group),
                "area_m2": group.area.sum(),
                "area_pct": 100 * group.area.sum() / panel[panel.basin == b].area.sum(),
                "bottom_mm": "/".join(map(str, bottom)),
                "k_mm_h": "/".join(map(str, k)),
                "drops_mm": "/".join(
                    str(z) for z, a, v in zip(bottom, k, k[1:]) if a > v
                ),
            }
        )
    frame = pd.DataFrame(rows)
    frame.to_csv(out / "materials.csv", index=False, float_format="%.10g")
    print(frame.groupby(["basin", frame.drops_mm != ""])[["area_pct", "ofes"]].sum())


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
