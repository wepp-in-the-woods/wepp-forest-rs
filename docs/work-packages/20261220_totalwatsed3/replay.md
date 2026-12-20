# Reproduce the TotalWatSed3 comparison

On Forest use the same locked release profile, local disk and Linux CPU affinity for both builds. The three private generations together need about 12 GiB of input storage. Keep this opt-in replay outside CI. The comparison reads the three runs without writing to them. The separate process tests run bundled examples in scratch.

From the repository root with the performance branch checked out, in Bash:

```bash
set -eu
s=$(mktemp -d /workdir/tws.XXXXXXXX)
pkg=docs/work-packages/20261220_totalwatsed3
uv sync --locked
git worktree add --detach "$s/parent" ad09aa34e09f3df5c6c1cb675f0bd583e4100a53
(cd "$s/parent" && cargo build --locked --release)
cargo build --locked --release
base=$s/parent/target/release/wepp-forest-rs
bin=$PWD/target/release/wepp-forest-rs
small=southernmost-transponder
for run in "$small" extensional-deepness unprofitable-hotdog; do
    src=/wc1/runs/${run:0:2}/$run/wepp/output/interchange
    out=$s/$run
    mkdir -p "$out/interchange"
    cp "$src"/{H.reporting.json,H.{pass,wat,soil,element,wat.annual}.parquet,interchange_version.json} "$out/interchange/"
    cp "$src/totalwatsed3.parquet" "$out/original.parquet"
    # Let the copies age past the opening second before timing.
    sleep 1
    taskset -c 10 .venv/bin/python "$pkg/measure.py" "$base" "$out" base0 --reference "$out/original.parquet"
    taskset -c 10 .venv/bin/python "$pkg/measure.py" "$bin" "$out" candidate --reference "$out/base0.parquet"
done
.venv/bin/python "$pkg/check_changes.py" "$bin" "$s/$small/interchange"
prev=docs/work-packages/20261218_native_reporting
.venv/bin/python "$prev/process.py" "$bin" "$s/process"
mkdir "$s/audit"
cp -R "$s/$small/interchange" "$s/audit/"
cp "$s/$small/candidate.parquet" "$s/audit/interchange/totalwatsed3.parquet"
uv run --locked --group analysis python -B "$prev/audit.py" "$s/audit" --gw 0 .04 0
git worktree remove "$s/parent"
```

Use fresh output labels to repeat. Compare generation digests before interpreting timing differences. A rerun can replace the source generation. Each measurement uses a new process and reports the child's elapsed and CPU seconds, Linux peak RSS in KiB and the output SHA-256. Phase times attribute each progress interval to its ending event and omit final process teardown. The harness reads the result after stopping the timer. Scratch copies are disposable.

The small comparison interleaved the parent, the projected scan, the pinned inputs and the final calendar optimization for three rounds on CPU 10. Build intermediate revisions `e7e9c2f` and `e3313c6` for those two intermediate measurements. The larger parent measurements used CPU 20 and the candidates used CPU 6. Large trials used one pass per revision. They shared the host with other work, including some compilation and tests. These are local elapsed times with warm filesystem caches, without RQ overhead or a cold network read.
