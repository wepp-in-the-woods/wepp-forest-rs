"""Check nine independent fixtures and the fresh, queued projects against R10."""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "r10"))
from verify import check_model, digest, read


def verify(results, jobs, runtime, live):
    historical = read(Path(__file__).resolve().parents[1] / "r10/results.json")
    pins = read(runtime)["inventory"]
    rows = []
    extras = iter(read(results / "retrieved.json"))
    for i, (ref, summary) in enumerate(
        zip(historical["projects"], read(results / "r10.json"), strict=True)
    ):
        project = jobs / f"r10-forest-{i}"
        frames = [(project, summary, ref, "prepared")]
        if ref["choice"] == "hourly":
            frames.append((project, next(extras), ref["era5_land"], "ERA5-Land"))
        if live and ref["provider"] == "gridMET":
            state = read(live / "state" / (ref["choice"] + ".json"))
            rid = state["runid"]
            frames.append(
                (live / "wc1/runs" / rid[:2] / rid, state["report"], ref, "queued")
            )
        for wd, info, old, source in frames:
            root = wd / "forest-inputs"
            folder = root / info["generation"]
            evidence = read(folder / "soils/p1.base.evidence.json")
            assert evidence["policy"] == "rock-mineral-v2"
            assert set(evidence["source"]) == {"61857", "61825"}
            assert evidence["catalog"] == pins["catalog"]
            record = read(folder / "receipt.json")
            for group in ("soils", "passes", "staged"):
                where = (
                    folder / "soils"
                    if group == "soils"
                    else folder
                    / "model"
                    / record["model"]
                    / ("runs" if group == "staged" else group)
                )
                for path, expected in record[group].items():
                    assert digest(where / path) == expected
            result = check_model(root, info, old["climate"], ref["soil"], pins)
            for key in ("output", "hbp", "gauge_sha256"):
                assert result[key] == old[key], (i, key)
            rows.append(
                dict(
                    provider=ref["provider"],
                    choice=ref["choice"],
                    source=source,
                    **result,
                )
            )
    assert next(extras, None) is None
    assert len(rows) == (11 if live else 9)
    return rows


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Enable assertions")
    results, jobs, runtime, *live = map(Path, sys.argv[1:])
    print(
        json.dumps(verify(results, jobs, runtime, live[0] if live else None), indent=2)
    )
