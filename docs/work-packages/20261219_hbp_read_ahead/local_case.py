"""Read a channel-only Peridot network and the actual CLIGEN daily records."""
import argparse
from collections import Counter
from datetime import date, timedelta
import json
from pathlib import Path
import tomllib

import pyarrow.parquet as pq


def check_deck(deck, hills, channels, rows, years):
    control = tomllib.loads((deck / "pw0.run.toml").read_text())
    assert control["years"] == years
    inputs = control["inputs"]
    blocks = inputs["hillslopes_block"]
    assert [(b["hillslope_id"], b["pass_file"]) for b in blocks] == [
        (i, f"../output/H{i}.hbp") for i in range(1, len(hills) + 1)
    ]
    ids = {int(r["topaz_id"]): int(r["wepp_id"]) for r in hills + channels}
    assert len(ids) == len(hills) + len(channels)
    lines = (deck / inputs["structure"]).read_text().splitlines()
    assert lines[0].strip() == "99.1"
    for row, line in zip(rows, lines[1:], strict=True):
        expected = [ids[x] if x else 0 for x in row[1:]]
        assert list(map(int, line.split())) == [2, *expected], row[0]
    print(f"verified deck years={years} pass_paths={len(blocks)} structure_rows={len(rows)}")


def inspect(run, deck=None):
    root = run / "watershed"
    hills = pq.read_table(root / "hillslopes.parquet", columns=["topaz_id", "wepp_id"]).to_pylist()
    channels = pq.read_table(root / "channels.parquet",
                             columns=["topaz_id", "wepp_id", "chn_enum", "order"]).to_pylist()
    hill_ids = {int(r["topaz_id"]) for r in hills}
    channel_ids = {int(r["chn_enum"]): int(r["topaz_id"]) for r in channels}
    assert len(hill_ids) == len(hills)
    assert sorted(int(r["wepp_id"]) for r in hills + channels) == list(range(1, len(hills) + len(channels) + 1))
    assert all(int(r["wepp_id"]) == len(hills) + int(r["chn_enum"]) for r in channels)

    network = {}
    for line in (root / "network.txt").read_text().splitlines():
        receiver, children = line.split("|")
        network[int(receiver)] = set(map(int, children.split(",")))
    rows = json.loads((root / "structure.json").read_text())
    assert len(rows) == len(channels) == len(channel_ids)
    assigned = Counter()
    used = set()
    depth = {}
    order = {}
    for index, (number, *links) in enumerate(rows, 1):
        assert number == index and len(links) == 9 and not any(links[6:])
        node = channel_ids[number]
        assigned.update(x for x in links[:3] if x)
        sources = [x for x in links[3:6] if x]
        assert set(sources) == network.get(node, set())
        for x in sources:
            assert x in depth and x not in used
            used.add(x)
        depth[node] = 1 + max((depth[x] for x in sources), default=0)
        highest = max((order[x] for x in sources), default=1)
        order[node] = highest + int(sum(order[x] == highest for x in sources) > 1)
    assert assigned == Counter(hill_ids)
    assert len(depth) == len(channels) == len(used) + 1
    assert len(network) == sum(d > 1 for d in depth.values())
    assert all(order[int(r["topaz_id"])] == int(r["order"]) for r in channels)
    print(f"hills={len(hills)} channels={len(channels)} links={len(used)} outlet={set(depth) - used}")
    print(f"depth={max(depth.values())} order_counts={sorted(Counter(order.values()).items())}")

    dates = []
    for row in (run / "climate/wepp.cli").read_text().splitlines()[15:]:
        day, month, year = map(int, row.split()[:3])
        dates.append(date(year, month, day))
    assert all(b - a == timedelta(days=1) for a, b in zip(dates, dates[1:]))
    assert dates[0].timetuple().tm_yday == 1 and (dates[-1].month, dates[-1].day) == (12, 31)
    print(f"first={dates[0]} last={dates[-1]} hill_days={len(hills) * len(dates)}")
    if deck is not None:
        check_deck(deck, hills, channels, rows, dates[-1].year - dates[0].year + 1)
    largest = max(Counter(d.year for d in dates).values())
    print(f"daily_rows_bytes={largest * len(hills) * 64} synchronized_event_bytes={len(hills) * 7264}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path)
    parser.add_argument("--deck", type=Path, help="Prepared Forest wepp/runs directory")
    args = parser.parse_args()
    inspect(args.run, args.deck)
