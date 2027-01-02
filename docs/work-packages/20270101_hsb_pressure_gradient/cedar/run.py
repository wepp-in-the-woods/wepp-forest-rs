"""Stage and run Cedar Creek (864 hillslopes + 371-reach watershed) with HSB.

Keeps the rsynced D7b Control A deck read-only. Writes all run outputs to a
separate scratch directory outside the git repository.
"""

from __future__ import annotations

import argparse
import hashlib
import os
import re
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

SAMPLE_HILLS = [157, 854, 15, 477, 429, 395]
BALANCE_RE = re.compile(
    r"balance=(\w+) days=(\d+) drift_m3=(\S+) max_signed_m3=(\S+) bound_m3=(\S+)"
)
HILL_TOML_RE = re.compile(r"p(\d+)\.run\.toml")


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def run_timed(case: Path, name: str, args: list[str]) -> tuple[int, float, float, int]:
    err_path = case / f"{name}.err"
    log_path = case / f"{name}.log"
    t0 = time.monotonic()
    with err_path.open("wb") as err, log_path.open("wb") as log:
        proc = subprocess.Popen(args, cwd=case, stdout=log, stderr=err)
        _, status, rusage = os.wait4(proc.pid, 0)
    wall = time.monotonic() - t0
    if os.WIFEXITED(status):
        rc = os.WEXITSTATUS(status)
    elif os.WIFSIGNALED(status):
        rc = -os.WTERMSIG(status)
    else:
        rc = 1
    user_s = rusage.ru_utime
    sys_s = rusage.ru_stime
    rss_kib = (
        int(rusage.ru_maxrss // 1024)
        if sys.platform == "darwin"
        else int(rusage.ru_maxrss)
    )
    with err_path.open("a", encoding="utf-8") as err:
        err.write(f"cost {wall:.4f} {user_s:.4f} {sys_s:.4f} {rss_kib}\n")
    return rc, wall, user_s + sys_s, rss_kib


def stage_deck(base_runs: Path, home: Path, solver: str, rock_porosity: bool = False) -> None:
    runs = home / "runs"
    runs.mkdir(parents=True, exist_ok=True)
    (home / "output").mkdir(exist_ok=True)
    (home / "hills").mkdir(exist_ok=True)
    toml_count = 0
    for src in sorted(base_runs.iterdir()):
        dst = runs / src.name
        m = HILL_TOML_RE.fullmatch(src.name)
        if m:
            text = src.read_text(encoding="utf-8")
            assert "distributed_hydrology = true" in text, src
            assert "subsurface_solver" not in text, src
            extra = ""
            if solver != "d6":
                extra += f'subsurface_solver = "{solver}"\n'
            extra += f"rock_fragment_porosity = {'true' if rock_porosity else 'false'}\n"
            updated = text.replace(
                "distributed_hydrology = true\n",
                f"distributed_hydrology = true\n{extra}",
                1,
            )
            if not dst.exists() or dst.read_text(encoding="utf-8") != updated:
                if dst.is_symlink():
                    dst.unlink()
                dst.write_text(updated, encoding="utf-8")
            toml_count += 1
        else:
            if not dst.exists() and not dst.is_symlink():
                dst.symlink_to(src)
    assert toml_count == 864, f"expected 864 hillslope runfiles, got {toml_count}"


def check_hill_err(
    err_path: Path,
    expected_solver: str,
    expected_days: int = 8766,
    rock_porosity: bool = False,
) -> dict:
    text = err_path.read_text(encoding="utf-8")
    tag = f"drainage={expected_solver}"
    if tag not in text:
        raise RuntimeError(f"{err_path}: missing {tag!r}")
    if rock_porosity and "rock_porosity=true" not in text:
        raise RuntimeError(f"{err_path}: missing 'rock_porosity=true'")
    if not rock_porosity and "rock_porosity=true" in text:
        raise RuntimeError(f"{err_path}: unexpected 'rock_porosity=true'")
    found = {}
    for key, days, drift, peak, bound in BALANCE_RE.findall(text):
        d = int(days)
        p = float(peak)
        b = float(bound)
        if d != expected_days or abs(p) > b:
            raise RuntimeError(
                f"{err_path}: ledger {key} failed (days={d}, peak={p}, bound={b})"
            )
        found[key] = (abs(p), b)
    expected_keys = {"surface", "soil", "link", "lateral", "hill"}
    if set(found) != expected_keys:
        raise RuntimeError(f"{err_path}: missing ledgers {expected_keys - set(found)}")
    return found


def run_hills(
    binary: Path,
    home: Path,
    hill_ids: list[int],
    solver: str,
    workers: int,
    rock_porosity: bool = False,
) -> list[dict]:
    t_start = time.monotonic()
    done = 0
    total = len(hill_ids)

    def one(i: int) -> dict:
        target = home / f"output/H{i}.hbp"
        out = home / f"hills/{i}"
        err_path = home / f"{i}.err"
        if target.exists() and err_path.exists():
            try:
                ledgers = check_hill_err(err_path, solver, rock_porosity=rock_porosity)
                cost = err_path.read_text(encoding="utf-8").splitlines()[-1].split()
                if cost[0] == "cost":
                    return {
                        "hill": i,
                        "rc": 0,
                        "reused": True,
                        "wall_s": float(cost[1]),
                        "cpu_s": float(cost[2]) + float(cost[3]),
                        "rss_kib": int(cost[4]),
                        "max_peak_m3": max(v[0] for v in ledgers.values()),
                        "pass_sha256": sha256_file(target),
                    }
            except Exception:
                target.unlink(missing_ok=True)
        out.mkdir(parents=True, exist_ok=True)
        rc, wall, cpu, rss = run_timed(
            home,
            str(i),
            [
                str(binary),
                "hillslopes",
                str(out),
                str(home / f"runs/p{i}.run.toml"),
                "--threads",
                "1",
            ],
        )
        if rc != 0:
            tail = err_path.read_text(encoding="utf-8")[-800:]
            raise RuntimeError(f"hill {i} failed (rc={rc}):\n{tail}")
        ledgers = check_hill_err(err_path, solver, rock_porosity=rock_porosity)
        src_hbp = out / f"H{i}.hbp"
        assert src_hbp.exists(), f"missing {src_hbp}"
        if target.exists():
            target.unlink()
        os.link(src_hbp, target)
        return {
            "hill": i,
            "rc": 0,
            "reused": False,
            "wall_s": wall,
            "cpu_s": cpu,
            "rss_kib": rss,
            "max_peak_m3": max(v[0] for v in ledgers.values()),
            "pass_sha256": sha256_file(target),
        }

    results = []
    with ThreadPoolExecutor(max_workers=workers) as pool:
        for res in pool.map(one, hill_ids):
            results.append(res)
            done += 1
            if done <= 6 or done % 50 == 0 or done == total:
                elapsed = time.monotonic() - t_start
                print(
                    f"[{solver}] {done:3d}/{total} hill={res['hill']:3d} "
                    f"cpu={res['cpu_s']:.2f}s peak={res['max_peak_m3']:.2e}m3 "
                    f"elapsed={elapsed:.1f}s"
                    + (" (reused)" if res["reused"] else ""),
                    flush=True,
                )
    return results


def run_watershed(binary: Path, home: Path, threads: int) -> None:
    assert (home / "runs/../output").samefile(home / "output")
    assert len(list((home / "output").glob("H*.hbp"))) == 864
    print(f"Routing watershed ({home.name}, threads={threads})...", flush=True)
    rc, wall, cpu, rss = run_timed(
        home,
        "route",
        [
            str(binary),
            "watershed",
            "runs/pw0.run.toml",
            "out",
            "--threads",
            str(threads),
            "--pass-memory-mib",
            "4096",
        ],
    )
    if rc != 0:
        tail = (home / "route.err").read_text(encoding="utf-8")[-1200:]
        raise RuntimeError(f"watershed failed (rc={rc}):\n{tail}")
    print(
        f"Watershed done: wall={wall:.2f}s cpu={cpu:.2f}s rss={rss} KiB",
        flush=True,
    )


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument(
        "--binary",
        type=Path,
        default=Path("/Users/roger/src/wepp-forest-rs/target/release/wepp-forest-rs"),
    )
    ap.add_argument(
        "--base-runs",
        type=Path,
        default=Path("/Users/roger/.gemini/antigravity/scratch/cedar-hsb/map/runs"),
    )
    ap.add_argument(
        "--scratch",
        type=Path,
        default=Path("/Users/roger/.gemini/antigravity/scratch/cedar-hsb"),
    )
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument(
        "--mode",
        choices=["smoke", "full", "route-only", "d6-full", "cpm-both"],
        default="smoke",
    )
    args = ap.parse_args()

    binary = args.binary.resolve()
    assert binary.exists(), binary
    base_runs = args.base_runs.resolve()
    assert base_runs.is_dir(), base_runs

    if args.mode == "smoke":
        for name, solver in [("d6_smoke", "d6"), ("hsb", "hsb_semi_implicit")]:
            home = args.scratch / name
            stage_deck(base_runs, home, solver)
            res = run_hills(binary, home, SAMPLE_HILLS, solver, min(args.workers, 6))
            print(
                f"SMOKE {name}: {len(res)} hills OK, "
                f"total_cpu={sum(r['cpu_s'] for r in res):.2f}s, "
                f"max_peak={max(r['max_peak_m3'] for r in res):.3e} m3",
                flush=True,
            )
    elif args.mode == "full":
        home = args.scratch / "hsb"
        stage_deck(base_runs, home, "hsb_semi_implicit")
        # Order longest hills first if d7b manifest/hills table is available
        hill_ids = list(range(1, 865))
        d7b_hills = Path(
            "/Users/roger/src/wepp-forest-rs/docs/work-packages/20261227_subsurface_hydrology/d7b/cedar/hills.csv"
        )
        if d7b_hills.exists():
            import csv

            with d7b_hills.open() as f:
                rows = list(csv.DictReader(f))
            rows.sort(key=lambda r: (-int(r["ofes"]), -float(r["area"])))
            hill_ids = [int(r["hill"]) for r in rows]
        t0 = time.monotonic()
        res = run_hills(binary, home, hill_ids, "hsb_semi_implicit", args.workers)
        wall_hills = time.monotonic() - t0
        print(
            f"ALL 864 HSB HILLS OK: wall={wall_hills:.1f}s "
            f"cpu={sum(r['cpu_s'] for r in res):.1f}s "
            f"max_peak={max(r['max_peak_m3'] for r in res):.3e} m3",
            flush=True,
        )
        run_watershed(binary, home, args.workers)
    elif args.mode == "route-only":
        run_watershed(binary, args.scratch / "hsb", args.workers)
    elif args.mode == "d6-full":
        home = args.scratch / "d6"
        stage_deck(base_runs, home, "d6")
        res = run_hills(binary, home, list(range(1, 865)), "d6", args.workers)
        print(
            f"ALL 864 D6 HILLS OK: cpu={sum(r['cpu_s'] for r in res):.1f}s "
            f"max_peak={max(r['max_peak_m3'] for r in res):.3e} m3",
            flush=True,
        )
        run_watershed(binary, home, args.workers)
    elif args.mode == "cpm-both":
        hill_ids = list(range(1, 865))
        d7b_hills = Path(
            "/Users/roger/src/wepp-forest-rs/docs/work-packages/20261227_subsurface_hydrology/d7b/cedar/hills.csv"
        )
        if d7b_hills.exists():
            import csv

            with d7b_hills.open() as f:
                rows = list(csv.DictReader(f))
            rows.sort(key=lambda r: (-int(r["ofes"]), -float(r["area"])))
            hill_ids = [int(r["hill"]) for r in rows]
        for folder_name, solver in [("d6_cpm", "d6"), ("hsb_cpm", "hsb_semi_implicit")]:
            home = args.scratch / folder_name
            stage_deck(base_runs, home, solver, rock_porosity=True)
            t0 = time.monotonic()
            res = run_hills(
                binary, home, hill_ids, solver, args.workers, rock_porosity=True
            )
            wall = time.monotonic() - t0
            print(
                f"ALL 864 {folder_name.upper()} HILLS OK: wall={wall:.1f}s "
                f"cpu={sum(r['cpu_s'] for r in res):.1f}s "
                f"max_peak={max(r['max_peak_m3'] for r in res):.3e} m3",
                flush=True,
            )
            run_watershed(binary, home, args.workers)


if __name__ == "__main__":
    main()
