"""Audit the review tables against the full public Git tree without legacy source or binaries."""

import csv
import math
import subprocess
import tomllib
from collections import Counter
from datetime import date
from functools import cache
from pathlib import Path

ROOT = Path(__file__).resolve().parent
REV = "122577e229dd88acdc4f02e86d008949a79e5936"
FURROW = "management/release_audit/furrow-depletion"


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT.parents[4], text=True)


@cache
def source(path):
    return git("show", f"{REV}:{path}")


def read(filename):
    with (ROOT / filename).open() as file:
        values = list(csv.DictReader(file))
    assert all(None not in r and None not in r.values() for r in values), filename
    return values


def keyed(filename, *cols):
    items = read(filename)
    index = {
        tuple(row[k] for k in cols) if len(cols) > 1 else row[cols[0]]: row
        for row in items
    }
    assert len(index) == len(items), filename
    return index


def history():
    commits = git("rev-list", "--reverse", "--topo-order", REV).splitlines()
    changes = keyed("change-register.csv", "change_id")
    studies = keyed("../evidence.csv", "id")
    records = read("history.csv")
    assert [r["rust_commit"] for r in records] == commits and len(commits) == 479
    assert (
        len(changes) == 28
        and set(keyed("../../change-register.csv", "change_id")) <= changes.keys()
    )
    seen = []
    for tag, r in changes.items():
        assert all(r.values()) and set(r["evidence_ids"].split()) <= studies.keys()
        for block in r["source_range_or_origin"].split()[-1].split(","):
            ends = block.split("-")
            for i in range(int(ends[0]), int(ends[-1]) + 1):
                record = records[i - 1]
                assert (
                    all(record.values())
                    and record["change_id"] == tag
                    and int(record["row"]) == i
                )
                seen.append(i)
    assert sorted(seen) == list(range(1, 480))
    patches = keyed("../ledger.csv", "id")
    links = keyed("forest-crosswalk.csv", "id")
    assert set(links) == set(patches) | {"BRKPT"} and len(patches) == 275
    assert Counter(links[i]["disposition"] for i in patches) == {
        "verified-change": 4,
        "different": 132,
        "outside": 88,
        "retained": 42,
        "component-review": 9,
    }
    components = keyed("components.csv", "id", "component")
    assert (
        {name for name, _ in components}
        == {k for k, v in links.items() if v["disposition"] == "component-review"}
        == {"H036", "H040", "H041", "H046", "H055", "H062", "H067", "H080", "N001"}
    )
    assert Counter(r["disposition"] for r in components.values()) == {
        "retained": 45,
        "different": 33,
        "outside": 7,
        "tested-difference": 2,
    }
    for r in components.values():
        assert r["evidence"] and all(r.values())
        if r["evidence"] != "source inspection":
            assert (ROOT / r["evidence"].split("#")[0]).is_file()
    for r in [*links.values(), *components.values()]:
        assert r["basis"]
        if r["rust_100_site"] == "-":
            assert r["disposition"] == "outside"
            continue
        path, number = r["rust_100_site"].rsplit(":", 1)
        assert int(number) > 0 and source(path).splitlines()[int(number) - 1].strip()
    deps = keyed("dependencies.csv", "manifest", "package", "locked")
    lock = tomllib.loads(source("Cargo.lock"))["package"]
    expected = {}
    for p in git("ls-tree", "-r", "--name-only", REV).splitlines():
        if p != "Cargo.toml" and not (
            p.startswith("third_party/") and p.endswith("/Cargo.toml")
        ):
            continue
        doc = tomllib.loads(source(p))
        if "package" not in doc:
            continue
        for key, spec in doc.get("dependencies", {}).items():
            if isinstance(spec, str):
                spec = {"version": spec}
            package = spec.get("package", key)
            found = [l for l in lock if l["name"] == package]
            assert found
            for item in found:
                expected[p, package, item["version"]] = (
                    spec.get("version", "local"),
                    item.get("checksum", "local"),
                    ",".join(spec.get("features", [])),
                )
    assert expected == {
        k: (r["requested"], r["checksum"], r["features"]) for k, r in deps.items()
    }
    print(
        "Checked Rust history, study links, direct dependencies, Forest coverage and source locations."
    )


def close(x, y):
    return math.isclose(float(x), float(y), rel_tol=1e-8, abs_tol=1e-8)


def panel():
    trials = keyed("data/panel.csv", "case")
    matched = {k for k, r in trials.items() if int(r["matched"])}
    assert len(trials) == 195 and len(matched) == 187
    assert sum(int(r["matched"]) for r in trials.values()) == 485379
    assert sum(r["rust"] == "complete" for r in trials.values()) == 193
    hourly = [
        int(r["matched"])
        for r in trials.values()
        if r["balance"] == "hourly" and int(r["matched"])
    ]
    assert len(hourly) == 168 and sum(hourly) == 438992
    for name, r in trials.items():
        if name in matched:
            year = int(r["start"])
            days = (date(year + int(r["years"]), 1, 1) - date(year, 1, 1)).days
            assert r["event_read"] == r["beta"] == r["rust"] == "complete"
            assert int(r["matched"]) == int(r["ofes"]) * days
        else:
            assert r["beta"] == "incomplete"
    water = keyed("data/water.csv", "case", "ofe", "quantity")
    assert {k[0] for k in water} == matched
    for (name, _, _), r in water.items():
        assert int(r["days"]) * int(trials[name]["ofes"]) == int(
            trials[name]["matched"]
        )
        assert close(
            abs(float(r["beta_at_max"]) - float(r["rust_at_max"])), r["max_abs"]
        )
    for row in read("../pilot.csv"):
        case = row["case"]
        if case in ("mccall", "delicate") or row["quantity"] == "liquid_input_mm":
            continue
        name = FURROW if case == "furrow" else case.replace("-", "/")
        check = water[name, "1", row["quantity"]]
        assert close(row["beta6_period"], check["beta"]) and close(
            row["rust100_period"], check["rust"]
        )
    elements = keyed("data/element.csv", "case")
    sediment = keyed("data/sediment.csv", "case")
    assert set(elements) == set(sediment) == matched
    for name, r in sediment.items():
        e = elements[name]
        assert r["terminal_ofe"] == e["ofe"] == trials[name]["ofes"]
        total = float(r["rust_full_kg_m"])
        assert close(
            total, float(e["rust_same_rows_kg_m"]) + float(e["rust_other_rows_kg_m"])
        )
        assert close(
            total, float(r["rust_same_dates_kg_m"]) + float(r["rust_other_dates_kg_m"])
        )
    focus = keyed("data/focus.csv", "case", "date")
    assert len(focus) == 11321
    days = [r for (name, _), r in focus.items() if name == FURROW]
    assert [
        r["date"]
        for r in days
        if bool(float(r["beta_irrigation_mm"])) != bool(float(r["rust_irrigation_mm"]))
    ] == ["0001-169", "0001-170"]
    for version, last in [("beta", 2873), ("rust", 3007)]:
        for group in [
            "tile/hourly",
            "tile/daily",
            "variant/bed-low",
            "variant/bed-high",
            "variant/bed-open",
            "variant/depth-shallow",
            FURROW,
        ]:
            for q in ["tile_mm", "irrigation_mm", "runoff_mm", "deep_percolation_mm"]:
                summed = math.fsum(
                    float(r[version + "_" + q])
                    for (c, _), r in focus.items()
                    if c == group
                )
                assert close(summed, water.get((group, "1", q), {}).get(version, 0))
        sweep = [r for r in read("data/threshold.csv") if r["version"] == version]
        for i, r in zip(range(2500, 3051), sweep, strict=True):
            assert float(r["threshold"]) == i / 10000
            assert (float(r["day169_mm"]) > 0) == (i <= last)
            if i == 3000:
                assert close(
                    r["annual_mm"], water[FURROW, "1", "irrigation_mm"][version]
                )
    print(
        "Checked complete calendar counts, pilot overlap, sediment coverage and all 1,102 irrigation histories."
    )


def nitrogen():
    profiles = keyed("data/fields.csv", "site", "version", "quantity", "period")
    stocks = keyed("data/wilke.csv", "version", "quantity")
    chemistry = keyed("data/chemistry.csv", "case", "ofe", "species", "quantity")
    assert len(chemistry) == 770 and len(profiles) == 1638
    assert sum(r["basis"] == "opening" for r in chemistry.values()) == 77
    assert all(
        r["basis"] == r["quantity"]
        for r in chemistry.values()
        if r["quantity"] in ("opening", "closing")
    )
    for site, version, qty, t in profiles:
        if qty == "grain_mass" and site.startswith("pullman"):
            assert ((site, version, "wheat_yield", t) in profiles) == (
                date.fromisoformat(t).year % 3 != 0
            )
    daily = keyed("data/wilke_daily.csv", "date")
    assert [date.fromisoformat(t).toordinal() for t in daily] == list(
        range(date(2023, 4, 19).toordinal(), date(2024, 4, 15).toordinal() + 1)
    )
    for t, r in daily.items():
        assert close(
            float(r["beta_nitrate_kg_N_ha"]) - float(r["rust_nitrate_kg_N_ha"]),
            r["beta_minus_rust_kg_N_ha"],
        )
        for v in ("beta", "rust"):
            if (v, t + "_profile_nitrate") in stocks:
                assert close(
                    stocks[v, t + "_profile_nitrate"]["kg_N_ha"],
                    r[v + "_nitrate_kg_N_ha"],
                )
    start = chemistry["wq/control", "1", "3", "opening"]
    assert close(start["rust"], 1 + 3) and close(start["beta"], 7.0136296749)
    for version in ["beta", "rust"]:

        def amount(k, version=version):
            return float(stocks[version, k]["kg_N_ha"])

        for day in ["2023-04-19", "2024-04-15"]:
            values = [
                float(profiles["wilke-season", version, q, day]["value"])
                for q in ["nitrate_to_1219.2mm", "nitrate_0_to_2ft", "nitrate_2_to_4ft"]
            ]
            assert close(values[0], values[1] + values[2]) and close(
                values[0], amount(day + "_nitrate_4ft")
            )
        assert close(
            amount("harvest"),
            chemistry["wq/wilke-season", "1", "1", "harvest"][version],
        )
        assert close(
            amount("opening")
            + amount("applied")
            + amount("wet")
            + amount("dry")
            - amount("harvest")
            - amount("runoff")
            - amount("gas")
            - amount("sediment")
            - amount("bottom")
            - amount("residual_kg_N_ha"),
            amount("closing"),
        )
    print(
        "Checked starting pesticide, sampling depths, harvested N and Wilke budget terms."
    )


def network():
    routes = keyed("data/routes.csv", "site", "run")
    scores = keyed("data/gauge.csv", "site", "run")
    assert len(routes) == 14 and len(scores) == 9
    reduced = keyed("data/gauge_unflagged.csv", "site", "run")
    assert reduced.keys() == scores.keys()
    for pair, r in reduced.items():
        assert int(r["days"]) + int(r["omitted"]) == int(scores[pair]["days"])
        assert int(r["omitted"]) == {"black": 322, "cedar": 145}[pair[0]]
        assert close(
            100 * (float(r["volume_m3"]) / float(r["observed_m3"]) - 1), r["bias_pct"]
        )

    for (site, run), r in routes.items():
        assert int(r["days"]) == {"black": 4749, "cedar": 8766, "grand": 365}[site]
        if run in ["BR", "RR"]:
            assert r["passes_sha256"] == routes[site, run[0] + "B"]["passes_sha256"]
        if site == "grand":
            continue
        item = scores[site, run]
        assert close(
            100 * (float(item["volume_m3"]) / float(item["observed_m3"]) - 1),
            item["bias_pct"],
        )
        assert int(item["days"]) == {"black": 2464, "cedar": 3194}[site]
    for r in read("data/contrasts.csv"):
        site = r["site"]
        old = routes[site, r["reference"]]
        new = routes[site, r["alternative"]]
        assert close(
            abs(float(r["alternative_on_date"]) - float(r["reference_on_date"])),
            r["max_abs"],
        )
        if r["quantity"] == "peak_m3_s":
            continue
        key, factor = (
            ("volume_m3", 1) if r["quantity"] == "volume_m3" else ("sediment_t", 1000)
        )
        assert close(
            (float(new[key]) - float(old[key])) * factor, r["period_difference"]
        )
    events = keyed("data/events.csv", "event")
    assert len(events) == 21
    for key in (
        "observed_suspended_t",
        "BB_t",
        "BR_t",
        "RB_t",
        "RR_t",
        "paired_t",
        "days",
    ):
        total = float(events["all"][key])
        assert close(
            total,
            sum(
                float(events[i][key])
                for i in ["two_largest", "other_events", "outside"]
            ),
        )
        assert close(
            total,
            sum(
                float(r[key])
                for i, r in events.items()
                if i.isdigit() or i == "outside"
            ),
        )
        assert close(
            float(events["two_largest"][key]),
            sum(float(events[i][key]) for i in ("22", "23")),
        )
        if key not in ("observed_suspended_t", "days"):
            assert close(total, scores["black", key[:-2]]["sediment_t"])
    print(
        "Checked 14 routed histories, common pass hashes, later volume scores and 17 sediment events."
    )


def controls():
    crop = keyed("data/crop_height.csv", "height_m", "program")
    assert len(crop) == 6
    control = keyed("data/water.csv", "case", "ofe", "quantity")[
        "agriculture/barley-conventional-tillage-palouse", "1", "runoff_mm"
    ]
    assert control["max_date"] == "0001-349"
    for version in ("beta", "rust"):
        row = crop["1.00000", version]
        assert close(row["annual_runoff_mm"], control[version])
        assert close(row["day349_runoff_mm"], control[version + "_at_max"])
    assert float(crop["0.00000", "rust"]["annual_runoff_mm"]) == 0
    for (h, program), r in crop.items():
        if r["completed"] == "False":
            assert r["annual_runoff_mm"] == r["day349_runoff_mm"] == ""
        if float(h) > 0 or (float(h) == 0 and program == "rust"):
            assert int(r["days_written"]) == 365 and r["completed"] == "True"
        elif program == "beta":
            assert (
                int(r["days_written"]) == 0
                and int(r["exit_code"]) == 0
                and r["completed"] == "False"
            )
        else:
            assert int(r["days_written"]) == 346 and r["completed"] == "False"
    soil = keyed("data/soil.csv", "case", "program")
    assert len(soil) == 16
    for pair, r in soil.items():
        assert int(r["days"]) == (0 if pair == ("24", "beta") else 1826)
    for program in ("beta", "rust"):
        ordered = [
            float(soil["k_" + value, program]["day1_deep_mm"])
            for value in ["0.00000036", "0.000005", "0.00001", "0.00002"]
        ]
        assert ordered == sorted(set(ordered))
    # Soil stocks in the isolated Rust call are binary32 meters, printed as mm.
    # Allow one binary32 epsilon at the scale of the input column or the demand.
    draws = keyed("data/withdrawal.csv", "demand_mm")
    assert list(draws) == ["0.1", "0.2", "0.4", "1.1", "1.2"]
    for demand, row in draws.items():
        amount = float(demand)
        tol = 2**-23 * max(1.1, amount)
        first, second = float(row["first_after_mm"]), float(row["second_after_mm"])
        assert abs(first - (0.1 - amount / 2)) <= tol
        assert abs(second - (1.0 - amount / 2)) <= tol
        assert float(row["deep_mm"]) == 0
        assert abs(first + second + amount - 1.1) <= tol
    routes = keyed("data/calendar.csv", "producer", "router", "date")
    storms = ["2003-01-01", "2004-01-02", "2004-02-29", "2004-12-31", "2005-01-03"]
    pairs = [
        ("beta", "beta"),
        ("beta", "rust"),
        ("rust", "beta"),
        ("rust", "rust"),
        ("paired", "rust"),
    ]
    assert set(routes) == {(p, r, t) for p, r in pairs for t in storms}
    for (p, _, t), r in routes.items():
        assert (
            int(r["days"]) == 1096
            and float(r["surface_m3"]) > 0
            and float(r["peak_m3_s"]) > float(r["largest_off_date_peak_m3_s"])
        )
        assert r["pass_sha256"] == routes[p, "rust", t]["pass_sha256"]
    print(
        "Checked height rejection, horizon counts, low conductivity, hourly withdrawals and five storm calendars."
    )


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Use normal Python with assertions enabled.")
    history()
    panel()
    nitrogen()
    network()
    controls()
