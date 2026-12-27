"""Replicate hill 1 OFE 1 over the same physical plane at six model resolutions."""

import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "roots"))
from panel import launch

COUNTS = [1, 2, 4, 10, 20, 40]
ARMS = ["control", "open", "room"]
BASINS = ["cedar", "blackwood"]


def prepare(src, dst, b, n):
    initial, years = (1, 24) if b == "cedar" else (2, 46)
    dst.mkdir(parents=True)
    for name in ["p1.run.toml", "p1.cli", "pmetpara.txt", "gwcoeff.txt", "frost.txt"]:
        (dst / name).symlink_to(src / name)
    aspect = (src / "p1.slp").read_text().splitlines()[2].split()[0]
    (dst / "p1.slp").write_text(
        f"97.5\n{n}\n{aspect} 160.0\n" + f"2 {80 / n}\n0.0, 0.20 1.0, 0.20\n" * n
    )
    prefix, body = (src / "p1.sol").read_text().split(f"Any comments:\n{initial} 1\n")
    lines = body.strip().splitlines()
    profile = "\n".join(lines[: len(lines) // initial]) + "\n"
    assert profile * initial == body.strip() + "\n"
    (dst / "p1.sol").write_text(prefix + f"Any comments:\n{n} 1\n" + profile * n)
    man = (src / "p1.man").read_text()
    key = f"{initial} # number of ofes"
    assert man.count(key) == 2
    man = man.replace(key, f"{n} # number of ofes")
    pre, remaining = man.split("used for each OFE\n")
    a = remaining.splitlines()
    assert [int(x) for x in a[:initial]] == list(range(1, initial + 1))
    intro = a[initial : initial + 2]
    assert int(intro[1].split()[0]) == years
    rows = [line for line in a[initial + 2 :] if line.strip()]
    assert len(rows) == 2 * initial * years
    output = ["  1"] * n + intro
    for j in range(years):
        pos = 2 * initial * j
        pair = rows[pos : pos + 2]
        assert all(int(line.split()[0]) == 1 for line in pair)
        for i in range(n):
            output.extend(line.replace("OFE: 1>", f"OFE: {i + 1}>") for line in pair)
    (dst / "p1.man").write_text(pre + "used for each OFE\n" + "\n".join(output) + "\n")


def main(roots, drainage, experimental, work, workers):
    jobs = []
    for b in BASINS:
        for m in "DS":
            source = drainage / b / m
            for n in COUNTS:
                runs = work / b / f"{m}-{n}" / "runs"
                prepare(source / "runs", runs, b, n)
                for arm in ARMS:
                    model = roots if arm == "control" else experimental
                    home = work / b / f"{m}-{arm}-{n}"
                    home.mkdir()
                    for name in ["inflow", "study-arm"]:
                        (home / name).symlink_to(source / name)
                    (home / "runs").symlink_to(runs)
                    (home / "trial").write_text(arm + "\n")
                    jobs.append(
                        (
                            n * (2 if b == "blackwood" else 1),
                            model / "model/target/release/wepp-forest-rs",
                            home,
                            1,
                            None,
                        )
                    )
    with ThreadPoolExecutor(workers) as pool:
        tasks = [pool.submit(launch, item) for item in sorted(jobs, reverse=True)]
        for task in as_completed(tasks):
            task.result()


if __name__ == "__main__":
    main(*(Path(s).resolve() for s in sys.argv[1:5]), int(sys.argv[5]))
