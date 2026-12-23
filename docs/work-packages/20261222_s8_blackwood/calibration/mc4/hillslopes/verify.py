"""Check the complete set after running report.py and brief.py. No model runs."""

from report import read
from run import CONTROL, FACTORS, HERE, archived, decode, digest, np, write


def verify():
    summaries = read(HERE / "summary.csv")
    assert len(summaries) == 12 and all(
        (int(r["hills"]), int(r["ofes"])) == (601, 2335) for r in summaries
    )
    events = read(HERE / "event.csv")
    assert len(events) == 12
    rows = []
    flags = []
    source_hashes = {i: r["full_hbp_sha256"] for i, r in CONTROL.items()}
    for h in range(1, 602):
        work = HERE / "work" / f"H{h}"
        build, reference = (work / "verified").read_text().splitlines()[0].split()
        assert build == digest_cached and reference == source_hashes[h]
        control = list(archived(h))
        for m in FACTORS:
            out = HERE / f"f{m}" / f"H{h}.csv"
            rr = read(out)
            assert len(rr) == 4
            for j, r in enumerate(rr, 1):
                body = (work / f"f{m}_{j}.bin").read_bytes()
                if m == 1:
                    assert body == control[j - 1]
                expected = decode(h, j, body)
                assert r["date"] == expected["date"] and int(r["hill"]) == h
                assert all(
                    float(r[k]) == expected[k]
                    for k in expected
                    if k not in ("hill", "date")
                )
            rows.append({"hill": h, "factor": m, "csv_sha256": digest(out)})
        trace = (work / "trace.log").read_text().splitlines()
        assert (
            len([s for s in trace if s.startswith("balance=") and "days=6214 " in s])
            == 15
        )
        flags.extend(
            (h, s)
            for s in trace
            if not s.startswith(("distributed=", "balance=", "PLANE,", "BRANCH "))
        )
    write("output_hashes.csv", rows)
    (HERE / "other_messages.log").write_text("".join(f"{h} {s}\n" for h, s in flags))
    assert (HERE / "output_hashes.csv").read_text() == (
        HERE / "reference/output_hashes.csv"
    ).read_text()
    for fn in (
        "event.csv",
        "summary.csv",
        "intervals.csv",
        "examples.csv",
        "maxima.csv",
    ):
        got = read(HERE / fn)
        ref = read(HERE / "reference" / fn)
        assert len(got) == len(ref)
        for i, (g, r) in enumerate(zip(got, ref)):
            assert g.keys() == r.keys()
            for key in g:
                if g[key] != r[key]:
                    assert np.isclose(
                        float(g[key]), float(r[key]), rtol=1e-12, atol=1e-12
                    ), (fn, i, key, g[key], r[key])
    print(
        "601 x 3 x 4 PASS payloads and CSV values checked. 601 x 4 control days byte-identical with final, 9,015 balance reports."
    )
    print("Other log lines", len(flags))
    print(
        "Cases listed as factor, days, surface peak, peak end h, centroid h, half-volume h, coincidence, surface, lateral, base, total, held change, soil change, reinfiltration, excess, entry, soil return, residual"
    )
    for r in events:
        print(
            r["factor"],
            r["days"],
            *[
                format(float(r[k]), ".11g")
                for k in (
                    "peak_600s_m3_s",
                    "peak_end_h",
                    "centroid_h",
                    "half_volume_h",
                    "coincidence",
                    "surface_m3",
                    "lateral_m3",
                    "base_m3",
                    "pass_total_m3",
                    "held_change_m3",
                    "soil_change_m3",
                    "reinfiltration_m3",
                    "excess_m3",
                    "entry_m3",
                    "toe_returns_m3",
                    "residual_m3",
                )
            ],
        )


if __name__ == "__main__":
    digest_cached = digest(HERE / "probe")
    verify()
