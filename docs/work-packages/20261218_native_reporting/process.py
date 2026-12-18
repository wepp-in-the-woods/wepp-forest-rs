"""Linux process boundary checks. Run from the repo with a new scratch path."""
from hashlib import sha256
from pathlib import Path
import json
import os
import shutil
import signal
import subprocess as sp
import sys
import time

binary = Path(sys.argv[1]).resolve()
scratch = Path(sys.argv[2]).resolve()
scratch.mkdir()
summary = "interchange/totalwatsed3.parquet"


def hashes(root):
    return {str(p.relative_to(root)): sha256(p.read_bytes()).hexdigest()
            for p in sorted(root.rglob("*")) if p.is_file() and not p.is_symlink()
            and not any(part.startswith(".interchange-") for part in p.parts)}


def call(cwd, args, ok=True):
    result = sp.run([binary, *args], cwd=cwd, capture_output=True, timeout=60)
    assert (result.returncode == 0) == ok, (args, result.stderr)
    return result.stdout


def stop(proc):
    proc.send_signal(signal.SIGSTOP)
    _, status = os.waitpid(proc.pid, os.WUNTRACED)
    assert os.WIFSTOPPED(status)


def finish(proc, ok=True):
    stdout, stderr = proc.communicate(timeout=60)
    assert (proc.returncode == 0) == ok, (proc.args, stdout[-200:], stderr[-200:])


def connected(case):
    root = scratch / case
    for src in ["examples/run-files", "examples/delicate-game", "tests/fixtures/channel-runon"]:
        shutil.copytree(src, root / src, ignore=shutil.ignore_patterns("output"))
    work = root / "examples/run-files"
    output = work / "output"
    if case == "timing":
        ws = work / "pw0.run.toml"
        ws.write_text(ws.read_text().replace("[outputs]", "[outputs]\noutlet_timing=true"))
    call(work, ["hillslopes", "output", "p1.run.toml", "--threads", "1"])
    before = hashes(output)
    total = ["totalwatsed3", "output", "--progress-json"]
    route = ["watershed", "pw0.run.toml", "output", "--threads", "1"]

    def start(cmd):
        return sp.Popen([binary, *cmd], cwd=work, stdout=sp.PIPE, stderr=sp.PIPE)

    if case in ("route-first", "cancel-report"):
        p = start(total)
        assert json.loads(p.stdout.readline())["event"] == "fingerprint"
        stop(p)
        try:
            call(work, route)
            assert (output / "interchange/chanwb.parquet").is_file()
            assert not (output / summary).exists() and p.poll() is None
            routed = hashes(output)
            if case == "cancel-report":
                p.terminate()
        finally:
            p.send_signal(signal.SIGCONT)
        finish(p, case != "cancel-report")
        if case == "cancel-report":
            assert hashes(output) == routed and not list(output.glob(".interchange-*"))
            call(work, total)
        assert routed.items() <= hashes(output).items()
    else:
        p = start(route)
        end = time.monotonic()+10
        while not list(output.glob(".interchange-*")):
            assert p.poll() is None and time.monotonic() < end
        stop(p)
        try:
            call(work, total)
            assert p.poll() is None and not (output / "interchange/chanwb.parquet").exists()
            aggregated = hashes(output)
            if case == "cancel-route":
                p.terminate()
        finally:
            p.send_signal(signal.SIGCONT)
        finish(p, case != "cancel-route")
        if case == "cancel-route":
            assert hashes(output) == aggregated
            # Only the suspended route's stage can exist in this private fixture.
            stage, = output.glob(".interchange-*")
            stage.rename(root / "abandoned")
            call(work, route)
        assert aggregated.items() <= hashes(output).items()
    after = hashes(output)
    assert before.items() <= after.items()
    assert summary in after and "sediment_budget.csv" in after
    assert not list(output.glob(".interchange-*"))
    call(work, total, False)
    call(work, route, False)
    assert hashes(output) == after
    print(case, len(before), len(after), after[summary])
    return after


def tributaries(inline):
    work = scratch / ("inline" if inline else "subsets")
    runs = work / "runs"
    shutil.copytree("diagnostics/hillslopes/wq/multi", runs)
    gw = runs / "gwcoeff.txt"
    gw.write_text("200\n0.04\n0.01\n1\n")
    files = []
    for i in range(1, 5):
        mode = "daily" if i == 1 else "hourly"
        control = f"""schema="wepp-forest-hillslope-runfile-v1"
run_name="P11"
unit_system="metric"
hillslope_id={i}
years=1
water_balance="{mode}"
[inputs]
management="p11.man"
slope="p11.slp"
climate="p11.cli"
soil="p11.sol"
pmetpara="pmetpara.txt"
gwcoeff="gwcoeff.txt"
[inputs.snow]
rst=-2.0
newsnw=100.0
ssd=250.0
[outputs]
pass="H{i}.hbp"
"""
        if inline:
            control += "totalwatsed3=true\n"
        if i in (2, 3):
            manifest = (runs / "p11.wq").read_text()
            if i == 3:
                manifest += '\n[outputs]\nmeasures=["vertical_n","mobile_p"]\nofes=true\nsoil_layers=true\n'
            (runs / f"{i}.wq").write_text(manifest)
            control += f'\n[water_quality]\nconfig="{i}.wq"\n'
        files.append(f"runs/{i}.toml")
        (work / files[-1]).write_text(control)
    if inline:
        files.reverse()
    out = work / "output"
    log = call(work, ["hillslopes", "output", *files, "--threads", "4" if inline else "1", "--progress-json"])
    assert json.loads(log.splitlines()[-1])["published"]
    if inline:
        return hashes(out)
    before = hashes(out)
    gw.write_text("changed after admission\n")
    selections = [[1], [1,2], [4,3], [2,3], [4,3,1,2,1]]
    jobs = [[binary, "totalwatsed3", "output"]]
    for i, ids in enumerate(selections):
        select = work / f"{i}.toml"
        select.write_text(f"schema='wepp-forest-totalwatsed3-subset-v1'\nwepp_ids={ids}\n")
        jobs.append([*jobs[0], select, f"{i}.parquet"])
    procs = [sp.Popen(cmd, cwd=work, stdout=sp.PIPE, stderr=sp.PIPE) for cmd in jobs]
    for p in procs:
        finish(p)
    assert before.items() <= hashes(out).items()
    assert (out / summary).read_bytes() == (work / "4.parquet").read_bytes()
    results = hashes(work)
    for dest in ("4.parquet", "output/interchange/H.wat.parquet", "missing/export.parquet"):
        call(work, ["totalwatsed3", "output", "0.toml", dest], False)
    assert hashes(work) == results
    call(work, ["totalwatsed3", "output", "0.toml", "retry.parquet"])
    assert (work / "retry.parquet").read_bytes() == (work / "0.parquet").read_bytes()
    print("concurrent selections", selections, hashes(out)[summary])
    return hashes(out)


baseline = connected("route-first")
for name in ["summary-first", "cancel-report", "cancel-route"]:
    assert connected(name) == baseline
assert "interchange/tc_out.parquet" in connected("timing")
assert tributaries(False) == tributaries(True)
