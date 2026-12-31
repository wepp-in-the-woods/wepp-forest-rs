# R12a · Cedar comparison methods

30 December 2026 · [Interactive report](cedar-hydraulics.html) · [Findings](README.md) · [Campaign](../package.md)

## Water experiment

The [R12 setup](../r12/methods.md) defines the historical forcing, network, soil recipes and comparison windows. This follow-up uses its candidate executable `5c7f9717`, with the original [binary and inputs](../r12/results/inputs.json). It also retains the earlier A and D0 water histories from `0d130a8b` as context. Native daily discharge comes from the archived `wepp_260430` history. The runs are private experiments. None replace the deployed model.

We ran 1 January 1980 through 31 December 2003. All 864 hills kept the same gridMET climate at ×1.00, management, slopes, Kcb 0.80, initial saturation fraction 0.75, D6 drainage at eight intervals per hour, frost, hourly Harder–Pomeroy at zero offset and single-layer snow at albedo 0.5. The 371 reaches kept the R12 groundwater and R3 settings. The effective shallow store has 100 mm capacity, 30 days turnover, full local return and next-day overflow. Deep loss is zero.

C is the continental soil build with half of mapped rubble exposed. H is the same hydraulic setup with the bottom conductivity of each of the 1,904 overland flow elements (OFEs) restored from D0. [Staging](stage.py) checks archived deck hashes. [Scoring](water.py) verifies the mapped values against the original soil file and the [D7b table](../../20261227_subsurface_hydrology/d7b/cedar/hills.csv). Each hill receives one quarter of its archived map value. This tests the inherited Cedar parameterization as a whole. The mean conductivity and its spatial pattern change together.

**Exception on hill 24.** The original H input stopped on 11 April 1981, OFE 4, minute 70, during a five-minute erosion calculation. The normalized load entering a deposition segment was 0.0022805906612355423. The segment ended at 0.0022805906612361655 with no interrill supply. That increase of 6.23 × 10⁻¹⁶ exceeded available class mass. The normalized segment spans 0.7647999981631074 to 0.7648. The [recorded operands and 24 rejected grids](results/limit24.txt) point to cancellation on a very short segment. Finer sampling alone did not resolve it. Keep the supply check and review the deposition endpoint separately from [the two earlier failures](../r12/numerics.md).

[Two replays](control.py) started again in 1980. One restored the earlier critical shear. The routed one also restored the earlier rill erodibility. The two gave identical [water, peak and soil files](results/hill24.json). Comparing all 8,766 recharge rows found differences only in the two sediment columns. The original failed history cannot supply a full direct comparison. H is used solely to evaluate water. Its sediment fields in the raw run audit serve conservation checks only.

The [hillslope analysis](hill_flux.py) compares terminal exports, splits hills by the direction of the conductivity change and checks calendar and OFE alignment. It converts volume to basin depth using 19,258,143.32 m² and divides the 1982–2003 total by 22. Soil storage is area-weighted over all elements on 30 September and 30 November. The [network audit](../r12/score.py) independently reconstructs those quantities and checks the daily allocation of recharge to reaches, groundwater and channel balances, material sources and particle classes. See [hill checks](results/balances.csv.gz), [network checks](results/audit.csv), [full-period totals and largest daily differences](results/changes.csv) and the [run receipt](results/run.json).

Input climate hashes match. As in [R12](../r12/README.md), the winter routine can shift rain across midnight when soil ice differs. The [arrival records](results/arrivals.csv) list every affected day and the preceding soil ice in mm for each OFE. Differences cancel within single-precision reporting error per OFE. We check the date-wise basin difference against those records. Full-profile capacity reported by WAT differed by at most 0.000060 mm per OFE. We verified unchanged mineral layers directly from the inputs.

## Observations and scoring

Use the [original USGS 14139700 series](../r0/results/daily.csv) and [frozen scoring code](../r4/observations.py). After two initialization years, 7,942 observed daily means run through 29 September 2003, including 304 estimates. Monthly means use these same dates. Mean low flow uses the model on each summer's observed lowest July–September seven-day window. Annual simulation budgets include all of calendar 2003.

Use the 50 largest nonoverlapping seven-day windows from each of 1982–1994 and 1995–2003. The center date is the observed peak. We sum discharge over the same dates and divide the signed difference by the summed observation for volume, peak-day and three-day recession biases. A miss means the largest simulation within one day of the center is below half the observed peak. The autumn subset uses October and November centers. The unflagged option drops the one autumn week containing estimates. These diagnostics describe the same watershed used to develop the earlier parameterization.

## How we followed stored sediment

The sediment study uses F, E and C from R12. F and E have identical water histories. They differ in hillslope erosion settings. E and C share erosion settings and differ in rubble exposure. The [original episodes](../r12/results/episodes.csv) group consecutive days above 1.8303774966 t/day, the 99th percentile in historical simulation A. All event counts are conditional on this reference. Only discharge has paired observations.

[Instrumenting a scratch copy](instrument.py) adds eight passive masses per sediment parcel. Each of four snapshots tracks hillslope and channel origin separately within each particle class. A snapshot marks loose sediment on the bed, excluding suspended material. It follows fractions transferred by the existing routing equations, including repeated settling and pickup. The marks contribute no physical mass.

- The episode snapshot resets before each run's own first exceedance day. For direct paired tests we also require identical first and last dates. Grouping consecutive dates from the union of both runs measures how many events occurred in just one run, even when endpoints shift.
- On 1 October the newest annual snapshot starts and the two preceding snapshots move forward. The earliest two-year comparison is October 1982. January through September 1982 have no two-year label. Earlier contact can include downstream travel and redeposition. No label measures uninterrupted residence time. The annual and episode snapshots overlap.
- First passage means no prior deposition on a channel bed. The original model also records export after any bed contact. Gross pickup sums all remobilizations, including material subsequently deposited. Net loss in depleted reaches sums only reaches ending below their own opening bed stock.

[Replay verification](tag_run.py) checks the original archive digest and every file. For each run 20 files matched byte for byte. All 48 restart and replay files matched after accounting for the diagnostic binary hash and the identities derived from it. The verifier compares bytes in memory and leaves both directories intact. [Label checks](labels.py) reconcile the four source terms to total outlet mass, test daily opening minus export against closing stock for every tag, check relabeling dates and compare 371 reach stocks with the daily network ledger. The largest absolute daily tag residual was 4.78 × 10⁻⁸ kg or less. [Probe identities](results/probes.json) record both digests.

## Replay

From the repository root, verify the evidence and rebuild the standalone report from its tables with the [project environment](../../../python.md).

```bash
export K=docs/work-packages/20261229_rock_outcrop PY="$PWD/.venv/bin/python"
export J="$K/r12" H="$K/r12a"
(cd "$H" && sha256sum --quiet -c evidence.sha256)
"$PY" -B "$H/report.py"
```

For a full replay use a new empty working directory on the private Forest development host. The archived projects and R11 container image are large external inputs, as described in [R12](../r12/methods.md). Never use R12's directory as the destination. The hydraulic scripts reuse the name C only inside that new working directory. The published tables use H.

```bash
set -eu
export PREV=/workdir/scratch/r12.c8efe272
export D=/workdir/scratch/cedar-r4.VOLm1xJg
export G=/workdir/scratch/forest-gw8.cUfVUdSA/formal/full
export L=/workdir/scratch/r11.a33d709e
export X="$(mktemp -d /workdir/scratch/r12a.XXXXXXXX)"
export E="$X/retry" OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
bash "$H/run.sh"
"$PY" -B "$H/hill_flux.py"
"$PY" -B "$H/water.py"
"$PY" -B "$H/instrument.py" "$X/probe"
(cd "$X/probe" && cargo build --release --locked --bin wepp-forest-rs -j 6)
"$PY" -B "$H/tag_run.py"
"$PY" -B "$H/labels.py"
"$PY" -B "$H/report.py"
```

The recorded run resumed interrupted workers after isolating partial outputs and rechecking completed pass hashes. The tracer runs restarted from the beginning. Timings in the receipts describe these executions only. To verify completed probes again use `tag_run.py verify`. The [independent failure probe](limit.py) builds source in a separate scratch directory. Build it with the same Cargo command under `$X/limit` and run its executable with `hillslopes "$X/test24" "$X/failed/24/run.toml" --threads 1`. It should reject the trial. The evidence retains the first distinct failing segment, inputs and grid checks.

The [browser checks](browser.py) accept a Chromium executable followed by the standalone file and the hosted report URL. They use Playwright and run at 390 and 1,280 pixels. The week CSV uses m³/s and tonnes per day. Episode CSV masses are tonnes. The archived tables retain twelve significant digits.
