# Distributed hourly hillslopes

**Functional development model · 22 December 2026.** Use the
[2 m grid](../20261221_spatial_convergence/decision.md#sediment-stability)
now. Defer optimization. The runtime targets still apply to qualification.

Add `distributed_hydrology = true` before the first table in a rainfed
[hourly hillslope file](../../run-files/v1/hillslope.md#distributed-hourly-model).
The executable now ignores `WEPP_DISTRIBUTED`. Omission keeps the standard
runner. Daily balance, irrigation and contour retry are excluded from
the distributed option.

Each OFE uses the smallest positive number of equal strips needed to
keep spacing at or below 2 m. This is a working resolution. The upwind
water solver, WEPP erosion calculations, chemistry and pass formats are
unchanged. The independent five-minute peak grid stays separate.

## Run the bundled storm

From the repository root, use a fresh output directory and copies of the
two example controls. Leave the copies beside the original inputs so the
relative paths still work.

```sh
cargo build --release --locked
bin=target/release/wepp-forest-rs
case=examples/run-files
out=$(mktemp -d)
hill=$(mktemp "$case/hill.XXXXXX")
ws=$(mktemp "$case/ws.XXXXXX")
printf 'distributed_hydrology = true\n' > "$hill"
cat "$case/p1.run.toml" >> "$hill"
sed "s|output/H1.hbp|$out/H1.hbp|" "$case/pw0.run.toml" > "$ws"
"$bin" hillslopes "$out" "$hill"
"$bin" watershed "$ws" "$out"
head -2 "$out/sediment_budget.csv"
rm "$hill" "$ws"
```

The one-year synthetic Grand Lake case produced 22 Parquet tables. On
day 1 the hill supplied 13,045.94 kg and the watershed exported 4,399.78 kg.
These are software checks. The streamed pass matched the batch pass.
In a two-worker batch with a standard second hill, each pass matched
its own single-hill output.

## Verification

The manual [comparison](check.py) uses the [eight saved histories](../20261221_spatial_convergence/methods.md)
as references. It stages inputs from their manifests, includes both P11
chemistry budgets and sets the retired selector contrary to the run file.
Run from the repository root after the release build.

```sh
pkg=docs/work-packages/20261222_functional_hydrology
ref=/home/workdir/spatial-F5TUXgFZ
.venv/bin/python -B "$pkg/check.py" target/release/wepp-forest-rs "$ref" "$(mktemp -d)"
```

All eight selected runs matched the W06 scratch 2 m products byte for
byte. All eight unselected runs matched the standard controls. This
covers the HBP files, Parquet reports, reporting metadata and applicable
chemistry ledgers. Local evidence is in `/home/workdir/functional-HmNNrA5E`.
The [paired replay](../20261221_distributed_hydrology/replay.py) also
completed deck 925 with 4,384 OFE-days and an unchanged unselected CSV.

The locked workspace suite passed 643 tests with five ignored. Python
discovery passed 59. The new run-file test took 0.12 s in isolation
and catches accidental activation by inherited settings, malformed
keys and incompatible balance or irrigation choices.

**Next.** [Time refinement](../20261222_time_refinement/decision.md)
supports keeping the current adaptive step. [One-reach routing](../20261222_connected_routing/package.md)
passed with the 2 m model. Check tributaries joining a downstream reach.
Leave optimization, final mesh qualification, A06 and the two long
histories for later. No default change, release or deployment.
