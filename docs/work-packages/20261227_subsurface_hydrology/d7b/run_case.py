"""Manual full-history terminal K experiment. All writes go to new scratch cases."""

import hashlib
import json
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "d7a1"))
import simulate
from cases import case_path, digest
from run import command

HASH = json.loads((HERE.parent / "d7a/inputs.json").read_text())
FOOT = re.compile(r"^1 10000\.0 ([\d.]+)$", re.MULTILINE)


def blackwood(work, prior, home):
    control = case_path(work, "D25")
    assert digest(control / "runs") == HASH["inputs"]["D25"]
    survey, uniform = [prior / f"k{k}-b0.04" for k in ("source", "0.1")]
    direct = simulate.replacements("source")
    runs = home / "runs"
    runs.mkdir(parents=True)
    (home / "hills").mkdir()
    (home / "output").mkdir()
    records = []
    for p in sorted((control / "runs").iterdir()):
        dst = runs / p.name
        prev = survey / "runs" / p.name
        alt = uniform / "runs" / p.name
        m = re.fullmatch(r"p(\d+)\.sol", p.name)
        if not m:
            for q in (prev, alt):
                assert p.samefile(q) or q.read_bytes() == p.read_bytes()
            dst.symlink_to(p)
            continue
        i = int(m[1])
        original = p.read_text()
        expected = FOOT.sub(lambda m: "1 10000.0 " + direct(m[1]), original)
        assert prev.read_text() == expected
        fallback = FOOT.findall(original).count("0.01")
        data = expected.replace("1 10000.0 0.01\n", "1 10000.0 0.1\n")
        assert FOOT.findall(data).count("0.1") == fallback
        dst.write_text(data)
        label = "fresh"
        for candidate in (survey, uniform):
            if (
                dst.read_bytes() == (candidate / "runs" / p.name).read_bytes()
                and (candidate / f"output/H{i}.hbp").exists()
            ):
                label = candidate.name
                for item in (f"hills/{i}", f"{i}.err", f"{i}.log", f"output/H{i}.hbp"):
                    target = candidate / item
                    assert target.exists()
                    (home / item).symlink_to(target)
                break
        records.append([i, len(FOOT.findall(data)), fallback, label])
    info = pd.DataFrame(records, columns=["hill", "ofes", "fallback", "history"])
    assert info.ofes.sum() == 2335 and info.fallback.sum() == 304
    assert info.history.value_counts().to_dict() == {
        "ksource-b0.04": 488,
        "k0.1-b0.04": 8,
        "fresh": 105,
    }
    print(info.history.value_counts(), flush=True)
    info.sort_values("hill").to_csv(home / "manifest.csv", index=False)
    return control


def run(work, home, base, workers, route, deck):
    print(home, digest(home / "runs"), flush=True)
    hills = pd.read_csv(base / "audit.csv").sort_values("cpu_s", ascending=False)
    simulate.model = work / "d6"
    with ThreadPoolExecutor(workers) as pool:
        codes = list(pool.map(simulate.simulate, [(home, i) for i in hills.hill]))
    assert not any(codes), sum(codes)
    print("routing", flush=True)
    code = command(
        home,
        "route",
        [
            work / route,
            "watershed",
            f"runs/{deck}",
            "out",
            "--threads",
            "10",
            "--pass-memory-mib",
            "4096",
        ],
    )
    assert code == 0


if __name__ == "__main__":
    work, prior, scratch = [Path(s).resolve() for s in sys.argv[1:4]]
    name, workers = sys.argv[4], int(sys.argv[5])
    home = scratch / name
    for exe in ("d6", "route"):
        assert (
            hashlib.sha256((work / exe).read_bytes()).hexdigest()
            == HASH["binaries"][exe]
        )
    if name == "blackwood":
        base = blackwood(work, prior, home)
        run(work, home, base, workers, "route", "width.toml")
    elif name in ("map", "fallback"):
        from cedar import prepare

        base = prepare(home, name == "map")
        run(work, home, base, workers, "d6", "pw0.run.toml")
    else:
        raise ValueError(name)
