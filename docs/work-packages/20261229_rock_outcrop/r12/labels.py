"""Hold cover and materials fixed. Use the R0 hill label solely for soil specialization."""

import csv
import json
import shutil
import sys

from paired import HERE, x


def prepare():
    updated = {}
    original = json.loads((x / "CE.json").read_bytes())["hills"]
    with (HERE.parent / "r0/results/ofes.csv").open() as stream:
        for r in csv.DictReader(stream):
            i = r["hill"]
            p = original[i][int(r["ofe"]) - 1]
            if p["effective"] != r["landuse"]:
                p["effective"] = p["selected"] = r["landuse"]
                updated[i] = original[i]
    assert len(updated) == 6
    (x / "labels.json").write_text(json.dumps(updated, sort_keys=True))


def replay():
    changes = json.loads((x / "labels.json").read_bytes())
    (x / "Z").mkdir()
    for i in range(1, 865):
        source = x / "C" / str(i)
        dest = x / "Z" / str(i)
        if str(i) not in changes:
            dest.symlink_to(source, target_is_directory=True)
            continue
        dest.mkdir()
        for f in ("frost.txt", "pmetpara.txt", f"p{i}.cli", f"p{i}.man", f"p{i}.slp"):
            (dest / f).symlink_to((source / f).resolve())
        shutil.copyfile(source / "run.toml", dest / "run.toml")
        p = f"p{i}.soil.yaml"
        shutil.copyfile(x / "alternative" / p, dest / p)
        a, b = [json.loads((folder / p).read_bytes()) for folder in (source, dest)]
        assert (source / p).read_bytes() != (dest / p).read_bytes()
        assert sum(t != s for t, s in zip(a["ofes"], b["ofes"], strict=True)) == 1
        for t, s in zip(a["ofes"], b["ofes"], strict=True):
            del t["specialization"], s["specialization"]
        assert a == b


if __name__ == "__main__":
    if sys.argv[1] == "prepare":
        prepare()
    else:
        replay()
