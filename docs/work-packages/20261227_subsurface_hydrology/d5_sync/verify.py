"""Validate final tables against private run records and (on replay) the committed evidence."""

import sys
from pathlib import Path

import pandas as pd
from sync_build import HERE
from sync_reduce import digest, records, sha


def manifest(work):
    rows = []
    for folder in ["cascade", "integrated", "quiet", "midmonth"]:
        for path in sorted((work / folder).rglob("1.err")):
            case = path.parent
            log = records(case)
            wall, user, system, rss = map(float, log[-1].split()[1:])
            item = {
                "path": str(case.relative_to(work)),
                "deck": digest(case),
                "spec": (case / "sync").read_text().strip(),
                "wall_s": wall,
                "cpu_s": user + system,
                "rss_kib": rss,
            }
            for key, name in [
                ("hbp", "hills/1/H1.hbp"),
                ("wat", "hills/1/interchange/H.wat.parquet"),
                ("pass", "hills/1/interchange/H.pass.parquet"),
                ("stocks", "stocks"),
            ]:
                if key != "stocks" or (case / name).exists():
                    item[key] = sha(case / name)
            rows.append(item)
    data = pd.DataFrame(rows)
    assert len(data) == 76 and data.stocks.count() == 19
    data.to_csv(work / "manifest.csv", index=False, float_format="%.12g")
    return data.set_index("path")


def verify(work):
    def read(name):
        return pd.read_csv(work / (name + ".csv"))

    meta = manifest(work)
    runs = read("planes")
    assert runs.arm.value_counts().to_dict() == {
        "standard": 2,
        "cascade": 4,
        "integrated": 43,
    }
    for x in runs.itertuples():
        row = meta.loc[
            ("cascade" if x.arm == "cascade" else "integrated") + "/" + x.run
        ]
        assert row.hbp == x.sha256 and row.deck == x.deck
        cells = 80 / x.soil_m
        assert x.column_hours == 24 * 4 * cells
        if x.mode == "D":
            assert x.strips == 80 / x.target and 0 < x.max_kh_dt <= 0.5
    assert len(read("regroup")) == 28
    assert read("regroup").filter(like="_pct").max().max() <= 0.1
    assert len(read("scheduling")) == 66
    assert len(read("increments")) == 64
    assert len(read("event_steps")) == 94
    assert len(read("daily")) == 320
    assert len(read("storms")) == 72
    assert len(read("profile")) == 345
    assert len(read("attribution")) == 12
    assert len(read("midmonth")) == 4
    assert len(read("depth")) == 6
    for row in read("depth").itertuples():
        check = meta.loc[f"midmonth/depth-{row.from_mm}-{row.to_mm}"]
        assert check.hbp == row.sha256 and check.stocks == row.stocks_sha256
        assert check.deck == meta.loc["midmonth/160-80", "deck"]
    assert len(read("quiet")) == 4
    assert len(read("december")) == 24 and len(read("layers")) == 96
    assert len(read("exceptions")) == 24
    for source, table in [
        ("midmonth", "midmonth.csv"),
        ("integrated/mapped", "integrated/swap.csv"),
    ]:
        df = pd.read_csv(work / table)
        for x in df.itertuples():
            n, h = int(80 / x.grid_m), int(80 / x.prior_grid_m)
            row = meta.loc[f"{source}/{n}-{h}"]
            old = meta.loc[f"integrated/0.5-8/blackwood/D-room-{n}"]
            assert (
                row.stocks == x.stocks_sha256
                and row.hbp == x.sha256
                and row.deck == old.deck
            )
            if n == h:
                assert old.hbp == row.hbp and x.applied_mm == 0
    assert len(pd.read_csv(work / "integrated/swap.csv")) == 9
    for path in sorted(HERE.glob("*.csv")):
        name = path.stem
        src = work
        if name == "swap":
            src = work / "integrated"
        if name in ("timing", "halves", "violations", "shapes"):
            src = work / "timing"

        def data(p):
            return pd.read_csv(p).drop(
                columns=["wall_s", "cpu_s", "rss_kib"], errors="ignore"
            )

        pd.testing.assert_frame_equal(
            data(path), data(src / path.name), check_exact=True
        )
    print("Validated the driver, intervention, management and history records.")


if __name__ == "__main__":
    verify(Path(sys.argv[1]).resolve())
