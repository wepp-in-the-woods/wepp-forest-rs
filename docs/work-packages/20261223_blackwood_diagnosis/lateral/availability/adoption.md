# Hourly percolation in both Rust modes

**Adopted December 23, 2026 in `f0452aab`.** The hourly soil balance now
converts the effective vertical conductivity to a one-hour depth before
limiting transfer by current liquid excess above ice-adjusted field capacity.
A stock has units of depth. Dividing it by 24 kept water in upper layers
and could activate shallow lateral flow above a freely draining receiver.

For each interior interface, with rate K in m/s and excess V in metres,
the transferred depth is `min(3600 K, V)`. The daily calculation and bottom
seepage retain their historical rules. The bottom boundary needs a separate
assessment. Layer order, lateral donors, anisotropy inputs, erosion laws and
calibration defaults are unchanged. No hydraulic gradient closure was added.

## Independent checks

- Reran the [native probe](https://github.com/wepp-in-the-woods/wepp-forest/blob/95067434e58192613f8209929389b337e0cb1d34/docs/wepp-forest-defect-ledger-2026-12-13.md#hourly-percolation)
  at Forest `ee541eb06` and 260430 `dac3c950`. With a 24 mm excess,
  a freely draining receiver and capacity to transfer 2 mm/h, both
  transferred 1 mm in an hour. Rust `165a596a` failed the same check in
  both precision paths. Both now debit and credit 2 mm and record that
  flux once. The regression covers the daily result and an icy donor just
  below, at and above the one-hour limit. Both tests finish in under 0.01 s
  after compilation.
- Repeated all 56 [column probes](../coweeta.md) against the corrected code.
  For the sealed 914 mm column at 1 mm/h under DRFC, splitting the first
  200 mm into 50/150, 100/100 or 150/50 mm gave first lateral flow at
  hours 301, 301 and 302 respectively in both modes. All three first drained
  from the bottom layer. Previously the hours were 307, 80 and 70.
  This tests sensitivity to the numerical boundary. It does not reproduce
  a measured field hydrograph.
- Rebuilt the release executable. Across 1980–2025, ten distributed passes
  matched the archived hourly experiment byte for byte. Use H90, H417
  and H572 in [C10](passes-C10.csv), [C25](passes-C25.csv) and
  [P25](passes-P25.csv), plus H565 in P25. P25 is R25 in the
  [calibrated comparison](calibration.md). The first three hills also
  completed on C10 inputs in standard mode. Only the distributed runs
  have matching experiment passes for this check.

## Reproduction

Run the following from the repository root. The column probe stays in
scratch. The historical [experiment](methods.md) and
[calibration](calibration.md) supply the manual Blackwood inputs.

```sh
cargo test --workspace --locked
cargo build --release --locked
scratch=$(mktemp -d)
pkg=docs/work-packages/20261223_blackwood_diagnosis/lateral
git archive f0452aab | tar -x -C "$scratch"
cat "$pkg/coweeta.rs" >> "$scratch/src/continuous/soil.rs"
(cd "$scratch" && cargo test --locked --lib boll_coweeta_column -- --nocapture --test-threads=1 > trace)
archive=/home/workdir/blackwood-hourly-SEHELZS5
for case in C10 C25 P25; do
    for h in 90 417 572 565; do
        if [ "$h" = 565 ] && [ "$case" != P25 ]; then continue; fi
        dir="$archive/$case/full/distributed"
        target/release/wepp-forest-rs hillslopes "$scratch/$case-$h" "$dir/runs/p$h.run.toml" --threads 1
        cmp "$scratch/$case-$h/H$h.hbp" "$dir/output/H$h.hbp" || exit 1
    done
done
```

## Regression fixtures

The parent passed the workspace suite. Ten tests exposed changes to
antecedent storage or event selection. P351 now starts from the parent's
post-percolation stocks so the lateral withdrawal and air correction
remain independently testable. Delicate Game P1 soil storage changes from
71.02 to 70.86 mm on the first day and from 20.26 to 20.27 mm on the last.
The furrow check integrates the revised outlet interval across midnight.
McCall year 2 day 130 still has a melt peak without rain. The generated
Forest pass now tests return alone on day 2 and mixed runoff on day 4.
The road fixture has 419 erosion events and 226 surface passes, including
eight small discharges.

In the synthetic leap-day tests, the original 80 mm hour no longer
produced the required return. The revised 120 mm hour with upper
conductivity 60 mm/h generates return at hour close. The 30-minute
direct pulse is unchanged. The separate rill test uses 400 and 200 m
OFEs to retain two dry hours of recession. All water, class, geometry
and pass checks keep their original tolerances. The full suite passed
669 Rust tests with five existing manual tests ignored and 59 Python tests.
