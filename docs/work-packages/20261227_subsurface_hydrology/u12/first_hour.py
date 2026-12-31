"""Identify the first differing winter bin from initialization, before stock divergence."""

import shutil
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pandas as pd
from experiment import GROUP, PROFILES, compile_model, deck, launch, sub
from pin import path
from results import save


def build(w):
    # Use the full-history timing build as the source. The localall marker
    # selects the revised clock only in this prefix probe.
    m = w / "prefix/model"
    shutil.copytree(w / "model", m, ignore=shutil.ignore_patterns("target"))
    p = m / "src/continuous/driver.rs"
    s = sub(
        p.read_text(),
        "let schedule = melt_event.then",
        'let schedule = (melt_event && Path::new("localall").exists()).then',
    )
    s = sub(
        s,
        "            passes+=1;",
        """            passes+=1;
            eprintln!("TRY,{julian},{passes}");""",
    )
    s = sub(
        s,
        "                a.worst=a.worst.max(gap.abs());",
        """                eprintln!("BIN,{julian},{},{},{},{},{},{},{opening_soil},{closing},{hour_input}",hour+1,index+1,hourly[hour],partition.as_ref().unwrap().rain[hour],partition.as_ref().unwrap().soil[hour],partition.as_ref().unwrap().direct[hour]);
                a.worst=a.worst.max(gap.abs());""",
    )
    s = sub(
        s,
        "        } prepared.clear();",
        """        } prepared.clear();
        // A diagnostic only. January 12 brackets the first differences in
        // both climates. Exit before any shortened history is published.
        if julian==12 {std::process::exit(0);}""",
    )
    p.write_text(s)
    compile_model(m)

    def run(job):
        b, h, g = job
        return launch(w / "prefix", g, b, h, "S", deck(b, h, "S"))

    with ThreadPoolExecutor(8) as pool:
        codes = list(
            pool.map(
                run, [(b, h, g) for b, h in PROFILES for g in ("local", "localall")]
            )
        )
    if any(codes):
        raise RuntimeError(codes)


def parse(p, control):
    days = []
    audit = []
    with (p / "err").open() as f:
        for line in f:
            if line.startswith("TRY,"):
                bins = []
            if line.startswith("BIN,"):
                bins.append(list(map(float, line.strip().split(",")[1:])))
            if line.startswith("PAIR,"):
                days.extend(bins)
            if line.startswith(("WHOLE,", "PAIR,", "CYCLE,")):
                audit.append(line)
            if line.startswith("cost "):
                _, _wall, user, system, rss = line.split()
    with (control / "err").open() as f:
        first = []
        for line in f:
            if line.startswith(("WHOLE,", "PAIR,", "CYCLE,")):
                first.append(line)
            if line.startswith("WHOLE,1980,12,"):
                break
    assert audit == first
    x = (
        pd.DataFrame(
            days,
            columns=[
                "day",
                "hour",
                "cell",
                "release",
                "allocated",
                "intake",
                "direct",
                "opening",
                "closing",
                "entry",
            ],
        )
        .set_index(["day", "hour", "cell"])
        .sort_index()
    )
    assert (
        len(x) == 12 * 24 * x.index.get_level_values("cell").max() and x.index.is_unique
    )
    return x, float(user) + float(system), int(rss)


def reduce(w):
    data = []
    for basin, h in PROFILES:
        p = lambda base, g, basin=basin, h=h: path(base, g, basin, h, "S")
        tag = "local" if h != 1 else "localplane"
        a, cpu1, mem1 = parse(p(w / "prefix", "local"), p(GROUP, tag))
        b, cpu2, mem2 = parse(p(w / "prefix", "localall"), p(w, tag))
        pd.testing.assert_index_equal(a.index, b.index)
        for k in a:
            changed = a.index[a[k] != b[k]]
            if not len(changed):
                continue
            day, hour, i = changed[0]
            data.append(
                {
                    "basin": basin,
                    "hill": h,
                    "field": k,
                    "day": int(day),
                    "hour": int(hour),
                    "cell": int(i),
                    "prior_mm": a.loc[changed[0], k] * 1000,
                    "new_mm": b.loc[changed[0], k] * 1000,
                    "cpu_s": cpu1 + cpu2,
                    "rss_kib": max(mem1, mem2),
                    "binary": (p(w / "prefix", "local") / "binary").read_text().strip(),
                }
            )
    save(pd.DataFrame(data), w / "first_hour.csv")


if __name__ == "__main__":
    w = Path(sys.argv[1]).resolve()
    build(w)
    reduce(w)
