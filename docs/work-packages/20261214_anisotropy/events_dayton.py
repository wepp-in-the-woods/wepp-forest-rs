"""Find the largest gain and loss in daily sediment at Dayton, ratio 1 to 10."""

import sys
from pathlib import Path

from sweep import MODELS, cases  # isort: split

from closure import budget, native, rust, save
from study import geometry, history, keys


def main(work):
    row = next(row for i, row, mode in cases() if i == 748 and mode == "hourly")
    index = list(keys(*(int(row[k]) for k in ("first_year", "years", "ofes"))))
    root = work / "748/hourly"
    width, lengths = geometry(root / "archive/rs")
    records = []
    for model in MODELS:
        pairs = {}
        for ratio in ("1", "10"):
            folder = root / ratio
            source = folder / model
            data = (
                rust(source, index, lengths)
                if model == "rs"
                else native(folder / "trace" / model, source, index)
            )
            h, _, _, _ = budget(data, lengths)
            _, daily = history(source, row, index, width, lengths)
            h["peak_mm_h"] = daily["peak_mm_h"]
            h["yield_t_ha"] = daily["SedLeave_kg_m"] * 10 / lengths.sum()
            pairs[ratio] = h
        delta = pairs["10"]["yield_t_ha"] - pairs["1"]["yield_t_ha"]
        for j in (delta.argmax(), delta.argmin()):
            assert j > 0
            o, y, d = index[j]
            for ratio, h in pairs.items():
                records.append(
                    {
                        "model": model,
                        "ofe": o,
                        "year": y,
                        "julian": d,
                        "ratio": ratio,
                        "soil_open_mm": h["soil"][j - 1],
                        "snow_open_mm": h["snow"][j - 1],
                        "carry_open_mm": h["carry"][j - 1],
                        "P_mm": h["P"][j],
                        "lateral_mm": h["lateral"][j],
                        "Q_mm": h["Q"][j],
                        "peak_mm_h": h["peak_mm_h"][j],
                        "yield_t_ha": h["yield_t_ha"][j],
                        "period_gains_t_ha": delta[delta > 0].sum(),
                        "period_losses_t_ha": delta[delta < 0].sum(),
                    }
                )
    save(work, "dayton.csv", records)


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve())
