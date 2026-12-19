"""Extra Linux fault checks with real multi-window producers, on private copies."""

import os
import subprocess
import sys
from pathlib import Path

from bench import copy, inventory

execution = Path(__file__).resolve().parents[1] / "20261218_native_execution"
sys.path.insert(0, str(execution))
from consumer import consume


def stage(w, name, inline=False, slow=False):
    root = w / name
    runs = root / "runs"
    runs.mkdir(parents=True)
    output = root / "output"
    output.mkdir()
    (output / "unrelated").write_bytes(b"keep")
    for f in ["gwcoeff.txt", "pmetpara.txt", "snow.txt", "wepp_ui.txt"]:
        copy(w / "full" / f, runs / f)
    files = []
    for i in range(1, 5):
        src = w / ("long" if slow and i == 1 else "full")
        for ext in ["man", "cli", "sol", "slp", "run.toml"]:
            f = f"p{i}.{ext}"
            copy(src / f, runs / f)
        ctl = runs / f"p{i}.run.toml"
        if inline:
            ctl.write_text(
                ctl.read_text().replace("totalwatsed3 = false", "totalwatsed3 = true")
            )
        files.append(ctl)
    return files, output


def verify(w, parent, candidate):
    lib = w / "spill.so"
    source = (
        (execution / "fault.c")
        .read_text()
        .replace("#include <signal.h>", "#include <signal.h>\n#include <limits.h>")
    )
    source = source.replace(
        "if (mode && fd > 2) {",
        """if (mode && fd > 2) {
        char fdname[64], file[PATH_MAX] = {0};
        snprintf(fdname,sizeof fdname,"/proc/self/fd/%d",fd);
        if (!strcmp(mode,"spill") && readlink(fdname,file,sizeof file-1)>0 && strstr(file,"/spill/")){
            errno=ENOSPC;
            return -1;
        }""",
    )
    subprocess.run(
        ["cc", "-shared", "-fPIC", "-x", "c", "-", "-o", lib, "-ldl"],
        input=source.encode(),
        check=True,
    )
    flags = ["--threads", "4", "--progress-json"]
    files, out = stage(w, "faults")
    inputs = inventory(files[0].parent)
    sentinel = inventory(out)
    for fault in ["spill", "local"]:
        events, _ = consume(
            candidate,
            out,
            files,
            flags,
            w / fault,
            expected=False,
            extra={"LD_PRELOAD": str(lib), "PROBE": fault},
        )
        if fault == "spill":
            assert "No space" in events[-1]["error"]
        else:
            assert events[-1]["succeeded"] == 3 and events[-2]["id"] == 2
        assert inventory(out) == sentinel and not list(out.glob(".interchange*"))
        assert inventory(files[0].parent) == inputs
    consume(candidate, out, files, flags, w / "retry")
    assert inventory(files[0].parent) == inputs
    assert (out / "unrelated").read_bytes() == b"keep"
    assert not list(out.glob(".interchange*"))
    files, out = stage(w, "blocked", slow=True)
    seen = []

    def cancel(proc, event):
        if not seen and event["event"] == "waiting":
            assert event["id"] != 1
            assert len(list(out.glob(".interchange-*/spill/*"))) > 0
            proc.terminate()
            seen.append(event["id"])

    events, _ = consume(
        candidate, out, files, flags, w / "waiting", hook=cancel, expected=False
    )
    assert seen and events[-1]["error"] == "cancelled" and inventory(out) == sentinel
    assert not list(out.glob(".interchange*"))
    for label, exe in [("before", parent), ("after", candidate)]:
        files, out = stage(w, "inline-" + label, inline=True)
        consume(
            exe,
            out,
            files if exe == parent else files[::-1],
            flags,
            w / ("inline-" + label),
        )
        assert (out / "interchange/totalwatsed3.parquet").is_file()
    before = inventory(w / "inline-before/output")
    assert before == inventory(out)
    del before["interchange/totalwatsed3.parquet"]
    assert before == inventory(w / "faults/output")
    print(
        "spill failure, independent failure, retry, waiting cancellation, inline parity passed"
    )


if __name__ == "__main__":
    os.umask(0o077)
    verify(*[Path(p).resolve(strict=True) for p in sys.argv[1:]])
