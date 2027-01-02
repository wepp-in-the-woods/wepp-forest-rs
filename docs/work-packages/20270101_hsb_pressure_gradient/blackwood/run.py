"""Stage and run Blackwood Creek variable-width MOFE (G2) with HSB vs matched D6.

601 variable-width hillslopes (46 years, 1980-2025, 16,802 days, format 2023.3
.slp + R13 wepp-forest-soil-v2 .soil.yaml + HBP 3.0) + 315-reach v3 watershed
routing (pw0.run.toml).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

N_HILLS = 601
EXPECTED_DAYS = 16802  # 1980-01-01..2025-12-31
SMOKE_HILLS = [350, 547, 548, 549, 581]
BALANCE_RE = re.compile(
    r"balance=(\w+) days=(\d+) drift_m3=(\S+) max_signed_m3=(\S+) bound_m3=(\S+)"
)


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def compact_record(values: list) -> dict:
    raw = json.dumps(values, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    return {"sha256": hashlib.sha256(raw).hexdigest(), "values": values}


def write_recharge_receipt(home: Path, solver: str, pass_hashes: list[tuple[int, str]]) -> None:
    hill_values = [
        "wepp-forest-recharge-cache-v1",
        [3, 0, "wepp-forest-rs/interval-recharge-v1", 0],
        f"blackwood-g2-{solver}",
        ["wepp-gregorian-v1", "1980-01-01", "2025-12-31"],
    ]
    hill_rec = compact_record(hill_values)
    receipt_values = [
        "wepp-forest-recharge-receipt-v1",
        hill_rec["sha256"],
        [[hid, digest] for hid, digest in sorted(pass_hashes)],
    ]
    receipt_rec = compact_record(receipt_values)
    payload = {"hill": hill_rec, "receipt": receipt_rec}
    out = home / "output/H.recharge.json"
    out.write_text(json.dumps(payload, separators=(",", ":")), encoding="utf-8")


def run_timed(cwd: Path, err_path: Path, log_path: Path, args: list[str]) -> tuple[int, float, float, int]:
    t0 = time.monotonic()
    with err_path.open("wb") as err, log_path.open("wb") as log:
        proc = subprocess.Popen(args, cwd=cwd, stdout=log, stderr=err)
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


def stage_deck(
    base_g2: Path,
    ws_runs: Path,
    home: Path,
    solver: str,
    hill_ids: list[int],
    rock_porosity: bool = False,
) -> None:
    (home / "inputs").mkdir(parents=True, exist_ok=True)
    (home / "hills").mkdir(parents=True, exist_ok=True)
    (home / "output").mkdir(parents=True, exist_ok=True)
    runs_dst = home / "runs"
    if runs_dst.is_symlink():
        runs_dst.unlink()
    runs_dst.mkdir(parents=True, exist_ok=True)
    for src in sorted(ws_runs.iterdir()):
        dst = runs_dst / src.name
        if not dst.exists() and not dst.is_symlink():
            dst.symlink_to(src)

    for i in hill_ids:
        src_dir = base_g2 / str(i)
        dst_dir = home / "inputs" / str(i)
        dst_dir.mkdir(parents=True, exist_ok=True)
        for src in sorted(src_dir.iterdir()):
            if src.name in ("output", "log", "ok", "time"):
                continue
            dst = dst_dir / src.name
            if src.name == "run.toml":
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
            else:
                if not dst.exists() and not dst.is_symlink():
                    dst.symlink_to(src)


def check_hill_err(
    err_path: Path, expected_solver: str, rock_porosity: bool = False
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
        if d != EXPECTED_DAYS or abs(p) > b:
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
        log_path = home / f"{i}.log"
        if target.exists() and err_path.exists():
            try:
                ledgers = check_hill_err(err_path, solver, rock_porosity=rock_porosity)
                cost = err_path.read_text(encoding="utf-8").splitlines()[-1].split()
                if cost[0] == "cost":
                    return {
                        "hill": i,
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
        run_toml = home / f"inputs/{i}/run.toml"
        rc, wall, cpu, rss = run_timed(
            home,
            err_path,
            log_path,
            [str(binary), "hillslopes", str(out), str(run_toml), "--threads", "1"],
        )
        if rc != 0:
            tail = err_path.read_text(encoding="utf-8")[-1200:]
            raise RuntimeError(f"hill {i} failed (rc={rc}):\n{tail}")
        ledgers = check_hill_err(err_path, solver, rock_porosity=rock_porosity)
        src_hbp = out / f"H{i}.hbp"
        assert src_hbp.exists(), f"missing {src_hbp}"
        if target.exists():
            target.unlink()
        os.link(src_hbp, target)
        return {
            "hill": i,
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


def run_watershed(binary: Path, home: Path, solver: str, pass_hashes: list[tuple[int, str]], threads: int) -> None:
    assert len(pass_hashes) == N_HILLS
    write_recharge_receipt(home, solver, pass_hashes)
    print(f"Routing Blackwood watershed ({home.name}, threads={threads})...", flush=True)
    rc, wall, cpu, rss = run_timed(
        home,
        home / "route.err",
        home / "route.log",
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
        tail = (home / "route.err").read_text(encoding="utf-8")[-1500:]
        raise RuntimeError(f"watershed failed (rc={rc}):\n{tail}")
    print(
        f"Blackwood watershed done ({home.name}): wall={wall:.2f}s cpu={cpu:.2f}s rss={rss} KiB",
        flush=True,
    )


def ordered_hills(base_g2: Path) -> list[int]:
    # Sort longest/most-OFE hills first for optimal worker load balancing
    items = []
    for i in range(1, N_HILLS + 1):
        slp = (base_g2 / f"{i}/p{i}.slp").read_text(encoding="utf-8").splitlines()
        nofe = int(slp[1])
        items.append((-nofe, -len(slp), i))
    items.sort()
    return [x[2] for x in items]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument(
        "--binary",
        type=Path,
        default=Path("/Users/roger/src/wepp-forest-rs/target/release/wepp-forest-rs"),
    )
    ap.add_argument(
        "--scratch",
        type=Path,
        default=Path("/Users/roger/.gemini/antigravity/scratch/blackwood-g2-hsb"),
    )
    ap.add_argument("--workers", type=int, default=9)
    ap.add_argument(
        "--mode",
        choices=["smoke", "hsb", "d6", "both", "cpm-both", "hsb-cpm"],
        default="smoke",
    )
    args = ap.parse_args()

    binary = args.binary.resolve()
    base_g2 = (args.scratch / "g2").resolve()
    ws_runs = (args.scratch / "watershed_runs").resolve()
    assert binary.exists() and base_g2.is_dir() and ws_runs.is_dir()

    if args.mode == "smoke":
        for name, solver in [("d6", "d6"), ("hsb", "hsb_semi_implicit")]:
            home = args.scratch / name
            stage_deck(base_g2, ws_runs, home, solver, SMOKE_HILLS)
            res = run_hills(binary, home, SMOKE_HILLS, solver, min(args.workers, 5))
            print(
                f"SMOKE {name}: {len(res)} hills OK, "
                f"total_cpu={sum(r['cpu_s'] for r in res):.2f}s, "
                f"max_peak={max(r['max_peak_m3'] for r in res):.3e} m3",
                flush=True,
            )
        return

    hill_ids = ordered_hills(base_g2)
    targets = (
        [("hsb", "hsb_semi_implicit", False)]
        if args.mode == "hsb"
        else [("d6", "d6", False)]
        if args.mode == "d6"
        else [("hsb_cpm", "hsb_semi_implicit", True)]
        if args.mode == "hsb-cpm"
        else [("d6_cpm", "d6", True), ("hsb_cpm", "hsb_semi_implicit", True)]
        if args.mode == "cpm-both"
        else [("hsb", "hsb_semi_implicit", False), ("d6", "d6", False)]
    )
    for name, solver, rock_por in targets:
        home = args.scratch / name
        stage_deck(base_g2, ws_runs, home, solver, hill_ids, rock_porosity=rock_por)
        t0 = time.monotonic()
        res = run_hills(binary, home, hill_ids, solver, args.workers, rock_porosity=rock_por)
        wall = time.monotonic() - t0
        print(
            f"ALL {N_HILLS} {name.upper()} HILLS OK: wall={wall:.1f}s "
            f"cpu={sum(r['cpu_s'] for r in res):.1f}s "
            f"max_peak={max(r['max_peak_m3'] for r in res):.3e} m3",
            flush=True,
        )
        run_watershed(
            binary,
            home,
            f"{solver}{'-cpm' if rock_por else ''}",
            [(r["hill"], r["pass_sha256"]) for r in res],
            args.workers,
        )


if __name__ == "__main__":
    main()
