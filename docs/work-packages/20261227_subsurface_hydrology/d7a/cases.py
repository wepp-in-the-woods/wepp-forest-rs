"""Extend the D6 source-hydraulics controls to the full Blackwood archive."""

import csv
import hashlib
import re
import sys
from pathlib import Path
from functools import cache

HERE = Path(__file__).resolve().parent
N5 = HERE.parents[1] / "20261226_hourly_snowpack/n5"
ARCHIVE = Path("/workdir/blackwood.snowpack.1000/n5/blackwood/D-both")
PANEL = Path("/workdir/scratch/forest-drainage.OxzfJB/extra/blackwood/D-room/runs")
SOIL = Path("/wc1/runs/gr/graceful-ratification/soils")


def digest(root):
    h = hashlib.sha256()
    for path in sorted(root.iterdir()):
        h.update(
            path.name.encode() + b"\0" + hashlib.sha256(path.read_bytes()).digest()
        )
    return h.hexdigest()


@cache
def source(key):
    p = SOIL / (key + ".sol")
    head, data = p.read_text().split("Any comments:")
    # Unmasked SSURGO horizons have a blank mask field. Ignore the X and R records.
    rows = re.findall(r"^# +(\d+) +\S+ +(\d+\.\d+)", head, re.M)
    depth = int(float(rows[-1][1]) * 10)
    layers = [l.split() for l in data.strip().splitlines()[2:-1]]
    assert depth <= float(layers[-1][0]) < depth + 200, (key, depth, layers[-1])
    return layers, depth, rows[-1][0], hashlib.sha256(p.read_bytes()).hexdigest()


def restore(text, ratio):
    lines = text.splitlines()
    keys = re.findall(r"/soils/(\d+)-", text)
    start = lines.index("Any comments:") + 1
    assert lines[start].split() == [str(len(keys)), "0"]
    lines[start] = f"{len(keys)} 1"
    j = start + 1
    for key in keys:
        layers, depth, *_ = source(key)
        count = int(lines[j].split("'")[4].split()[0])
        j += 1
        for i in range(count):
            x = lines[j].split()
            y = next(l for l in layers if float(l[0]) >= float(x[0]))
            assert all(float(x[k]) == float(y[k]) for k in [1, 4, 5, 10]), (key, x, y)
            x[2:4] = y[2:4]
            assert float(x[3]) in (1, 10)
            if float(x[3]) == 10:
                x[3] = str(float(ratio))
            if i == count - 1:
                assert float(x[0]) == float(layers[-1][0]) and depth > float(
                    lines[j - 1].split()[0]
                ), (key, depth)
                x[0] = str(depth)
            lines[j] = " ".join(x)
            j += 1
        j += 1
    assert j == len(lines)
    return "\n".join(lines) + "\n", keys


# Label, hydrology, anisotropy of originally anisotropic layers, basal Kcb.
CASES = {
    "base": ("D6", 10, 0.95),
    "previous": ("old", 10, 0.95),
    "standard": ("standard", 10, 0.95),
    "D25": ("D6", 25, 0.95),
    "P25": ("old", 25, 0.95),
    "S25": ("standard", 25, 0.95),
    "D25L": ("D6", 25, 0.80),
    "P25L": ("old", 25, 0.80),
    "D10L": ("D6", 10, 0.80),
    "P10L": ("old", 10, 0.80),
}


def case_path(work, label):
    if label == "Q25":
        return work / label / "blackwood" / "D-both"
    return (
        work
        / label
        / "blackwood"
        / ("S-both" if CASES[label][0] == "standard" else "D-both")
    )


def stage(home, standard=False, ratio=10, kcb=0.95):
    src = ARCHIVE / "runs"
    assert (
        digest(src)
        == "f42750811736fb4c32692977d3111dc53bfb63136255c41884c6de7f6f964f19"
    )
    out = home / "runs"
    out.mkdir(parents=True)
    (home / "output").mkdir()
    units = []
    (out / "frost.txt").write_bytes((PANEL / "frost.txt").read_bytes())
    for path in sorted(src.iterdir()):
        target = out / path.name
        if re.fullmatch(r"p\d+.sol", path.name):
            content, keys = restore(path.read_text(), ratio)
            units += keys
            target.write_text(content)
        elif path.name.endswith(".run.toml"):
            s = path.read_text().replace("[inputs]", '[inputs]\nfrost = "frost.txt"')
            if standard:
                s = s.replace(
                    "distributed_hydrology = true", "distributed_hydrology = false"
                )
            target.write_text(s)
        elif path.name == "width.toml":
            target.write_bytes(path.read_bytes())
        elif path.name == "pmetpara.txt" and kcb != 0.95:
            s = path.read_text()
            assert s.count(",0.95,") == 40
            target.write_text(s.replace(",0.95,", f",{kcb:.2f},"))
        else:
            target.symlink_to(path)
    assert len(units) == 2335
    if not standard and ratio == 10 and kcb == 0.95:
        for path in PANEL.iterdir():
            assert path.read_bytes() == (out / path.name).read_bytes(), path
    with (home / "sources.csv").open("w") as f:
        writer = csv.writer(f)
        writer.writerow(["mukey", "ofes", "depth_mm", "last_chkey", "sha256"])
        for k in sorted(set(units)):
            writer.writerow([k, units.count(k), *source(k)[1:]])
    print(home, digest(out), flush=True)


if __name__ == "__main__":
    work = Path(sys.argv[1]).resolve()
    for label in sys.argv[2:] or CASES:
        model, ratio, kcb = CASES[label]
        home = case_path(work, label)
        stage(home, model == "standard", ratio, kcb)


def completed(work):
    """Admit full histories or require explicit evidence of all attempted hills."""
    for key in [*CASES, "Q25"]:
        folder = case_path(work, key)
        if (folder / "summary.json").exists():
            yield key
            continue
        assert CASES[key][0] == "old", key
        failed = []
        for i in range(1, 602):
            if (folder / f"output/H{i}.hbp").exists():
                continue
            err = (folder / f"{i}.err").read_text()
            assert "published=false" in err and "residual" in err, err
            failed.append(i)
        assert failed and not (folder / "out").exists()
        print("Excluded", key, failed)
