"""Compare every prefix and account for midnight transfers in both shadow replays."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from pin import ARCH, GROUP, path
from reduce import checksame, save


def logged(p, tag, fields):
    with (p / "err").open() as f:
        rows = [
            line.rstrip().split(",")[1:] for line in f if line.startswith(tag + ",")
        ]
    x = pd.DataFrame(rows, columns=fields.split()).drop_duplicates()
    for k in x:
        if k in ("kind", "case"):
            continue
        if k in ("connected", "same", "raw"):
            assert x[k].isin(["true", "false"]).all()
            x[k] = x[k].eq("true")
        else:
            x[k] = (
                pd.to_numeric(x[k], errors="raise")
                if k in ("cell", "sec", "n", "hour")
                else x[k].astype(float)
            )
    return x


def main(w):
    cases = []
    costs = []
    inputs = []
    for test, folder, m in [
        ("standard", w / "trials", "S"),
        ("d6", w / "trials", "D"),
        ("bound", w / "trials/bound", "D"),
    ]:
        p = path(folder / "probe", "local", "blackwood", 101, m)
        assert (p / "exit").read_text().strip() == "0"
        ref = (
            path(GROUP, "local", "blackwood", 101, "S")
            if m == "S"
            else path(ARCH, "flux", "blackwood", 101, "D")
        )
        files = checksame(p, ref)
        with (p / "err").open("rb") as f:
            f.seek(-200, 2)
            _, wall, user, system, rss = f.read().splitlines()[-1].decode().split()
        costs.append(
            {
                "test": test,
                "files": files,
                "binary": (p / "binary").read_text().strip(),
                "wall_s": wall,
                "cpu_s": float(user) + float(system),
                "rss_kib": rss,
            }
        )
        if m == "S":
            x = logged(
                p,
                "STD",
                "cell hour kind n requested_m face_m2 connected direct_m return_m old_h1_m new_h1_m old_prior_m new_prior_m",
            )
            assert len(x) == 126 and x.connected.equals(x.n > 0)
            assert ((x.direct_m > 0) == ((x.n > 0) & (x.kind != "return"))).all()
            assert ((x.return_m > 0) == ((x.n > 0) & (x.kind != "direct"))).all()
            for k in ["requested_m", "return_m", "face_m2", "old_h1_m", "new_h1_m"]:
                x[k] = x[k].astype("f").astype(float)
            save(x, w / "standard_pulses.csv")
            continue
        with (p / "err").open() as f:
            fixed = [line for line in f if line.startswith("FIXED,")]
        assert len(fixed) == 3
        if test == "d6":
            opening = fixed
            (w / "wave_states.txt").write_text("".join(fixed))
        else:
            assert opening == fixed
        source = logged(p, "SOURCE", "cell case local_m energy first_m last_m")
        assert len(source) == 24 and (source.energy > 0).equals(source.case == "bare")
        inputs.append(source)
        if test == "bound":
            d = logged(
                p,
                "DINPUT",
                "cell hour release rate_m_s carry plant residue net prescribed intake direct arrival_m3 reply_m",
            )
            assert len(d) == 72
            for _, a in d.groupby("cell"):
                # Remaining net is debited minute by minute before hourly sums.
                np.testing.assert_allclose(
                    a.prescribed.sum(),
                    a.net.iloc[0],
                    rtol=(24 * 60 + 60 + 24) * np.finfo(float).eps,
                )
            save(d, w / "distributed.csv")
        x = logged(
            p,
            "WAVE",
            "cell case sec kind n start_s ref_end_s end_s split_entry_m split_export_m gap_m3 raw same tomorrow_m3 timed_entry_m timed_export_m received_m accepted_m3 pending_m3 entry_m export_m",
        )
        assert len(x) == 3528 and x.received_m.gt(0).equals(x.n > 0)
        assert x.pending_m3.gt(0).equals((x.n > 0) & (x.sec == 86400))
        assert x.tomorrow_m3.gt(0).equals((x.n > 0) & (x.sec >= 86400))
        assert x.accepted_m3.gt(0).equals((x.n > 0) & (x.sec < 86400))
        if test == "bound":
            assert x.same.all()
        else:
            assert x.loc[~x.same, "sec"].unique().tolist() == [3599]
        cases.append(x.assign(test=test))
    pd.testing.assert_frame_equal(*inputs, check_exact=True)
    save(inputs[0], w / "sources.csv")
    save(pd.DataFrame(costs), w / "probe_runs.csv")
    allrows = pd.concat(cases)
    save(allrows, w / "all_pulses.csv")
    rows = []
    for (test, case, sec), x in allrows.groupby(["test", "case", "sec"]):
        small = x[x.n == 6]
        rows.append(
            {
                "test": test,
                "case": case,
                "sec": sec,
                "count": len(x),
                "changed": (~x.same).sum(),
                "raw_empty_changed": x[x.n == 0].raw.sum(),
                "worst_m3": x.gap_m3.abs().max(),
                "split_entry_mm": x.split_entry_m.max() * 1000,
                "split_export_mm": x.split_export_m.max() * 1000,
                "tiny_entry_mm": small.entry_m.max() * 1000,
                "tiny_export_mm": small.export_m.max() * 1000,
                "tiny_matched_mm": 1000
                * small[["timed_entry_m", "timed_export_m"]].max().max(),
                "midnight": x.pending_m3.gt(0).sum(),
                "tomorrow": x.tomorrow_m3.gt(0).sum(),
            }
        )
    save(pd.DataFrame(rows), w / "pulses.csv")
    save(
        allrows[
            (allrows.cell == 16) & (allrows.kind == "direct") & (allrows.sec == 3599)
        ],
        w / "minute.csv",
    )


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve())
