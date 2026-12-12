"""Compare the end-of-day fine and coarse frost stocks on the five-year deck."""
from pathlib import Path
import os
import shutil
import subprocess
import sys


def replay(binary, source, dest, exchange):
    runs = dest / "runs"
    shutil.copytree(source, runs)
    (dest / "output").mkdir()
    deck = runs / "p2.run"
    lines = deck.read_text().splitlines()
    assert lines[-3:] == ["0", "1", "0"]
    lines[-2] = "5"
    deck.write_text("\n".join(lines) + "\n")
    log = dest / "native.log"
    with deck.open() as inp, log.open("w") as out:
        subprocess.run([binary], cwd=runs, stdin=inp, stdout=out, stderr=subprocess.STDOUT,
                       env={**os.environ, "CHECK_FRWATC": str(int(exchange))}, check=True)
    text = log.read_text()
    assert "WEPP COMPLETED HILLSLOPE SIMULATION SUCCESSFULLY" in text
    rows = [line.split() for line in text.splitlines()]
    assert [tuple(map(int, r[1:])) for r in rows if r[:1] == ["ACTIVE"]] == [
        (5, 4, hour, 0) for hour in range(1, 9)]
    stocks = [tuple(float(v) * 1000 for v in r[5:9]) for r in rows if r[:1] == ["HANDOFF"]]
    assert len(stocks) == 1 + int(exchange)
    return stocks


def main():
    binary = Path(sys.argv[1]).resolve()
    dest = Path(sys.argv[2]).resolve()
    generate = Path(__file__).resolve().parents[1] / "20261212_grazing_cycle_area/replay.py"
    subprocess.run([sys.executable, generate, binary, dest], check=True)
    source = dest / "larger_future_area/runs"
    parent, = replay(binary, source, dest / "baseline", False)
    same, published = replay(binary, source, dest / "exchange", True)
    assert parent == same
    print("Baseline fine liquid/ice and coarse liquid/ice (mm)", parent)
    print("After same-input FRWATC(0) (mm)", published)
    assert published[:2] == same[:2]
    assert all(abs(f - c) < 0.00005 for f, c in zip(published[:2], published[2:]))
    if any(abs(f - c) > 0.00005 for f, c in zip(parent[:2], parent[2:])):
        raise SystemExit("Year 5 day 4: WINTER returned stale coarse frost stocks")


if __name__ == "__main__":
    main()
