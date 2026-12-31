# Reproducing the surface-ice experiment

27 December 2026 UTC · [Findings](README.md) · [Plan](plan.md) · [Annual comparison](annual.md) · [Native decision](native.md)

## Inputs and execution

Use the repository root, the [project environment](../../../python.md) with Python assertions enabled, rustc 1.92.0, Cargo and GNU Fortran (16.1.0 here) on x86-64 Linux. Keep these four long histories manual. The [recipe](repeat.sh) requires the read-only synchronized archive at `/workdir/scratch/forest-d5-sync.s8f9PY`, the soil and winter comparisons at `/workdir/scratch/forest-d5-impact.HkVQ58` and the native Git objects in `/workdir/wepp-forest`. It writes only to a fresh directory. This study used `/workdir/scratch/forest-d5-thaw.eqITBd`.

```sh
p=docs/work-packages/20261227_subsurface_hydrology/d5_thaw
work=$(mktemp -d /workdir/scratch/forest-d5-thaw.XXXXXX)
bash "$p/repeat.sh" "$work"
```

The parent is the [archived synchronized integrated driver](../d5_sync/methods.md) documented at `03404740`. The [profile comparisons](../d5_sensitivity/methods.md) are from `e96ce1b9`. The plan was recorded at `5ebbcc2f`. Check the [archive digests](../d5_sync/binaries.sha256) and require the parent's frost source to match [the repository file](../../../../src/continuous/frost.rs). The [builder](thaw_build.py) copies the model without its target directory, checks the replacement sites, generates the [experimental difference](surface.diff) and compiles the release executable and example in scratch. The only other source changes expose the two precision modules to the example and add observers. Check the [generated source hashes](sources.sha256) and compare the generated difference to the recorded one before launching the histories. Production builds omit all of this code.

## Cell and energy checks

The [example](cell.rs.in) supplies a single fine cell, adjusted surface temperature and lower heat flux to the decision and update code extracted from `Frost::hour`. It skips weather adjustment and the seasonal lower heat calculation. The first harness inadvertently recomputed the lower heat flux. The unused argument warning exposed the error. The initial output remains in scratch as `uncontrolled.csv` and is excluded. Both the corrected harness and the full histories use the original phase-change and routing functions. The histories compute both heat inputs normally.

Use a 10 mm uncovered cell with liquid fraction 0.2, capacity 0.5, 2 mm ice and zero frozen thickness unless the [case table](cell.csv) specifies otherwise. Check the original dispatch, ordinary branch 3 when the new condition holds, and the same branch with bottom thaw suppressed in this condition. The [independent calculation](trials.py) tests both precision modes before launching any full histories.

For surface heating, let Δt = 3,600 s, L = 335,000,000 J/m³ of water, I be ice in water-equivalent m, θ the liquid volume fraction and z the fine-cell thickness in m. MLTTP starts at the middle of the first cell. Its resistance R is z/(2 × 1.75) in m² K/W plus conductive snow and residue terms. Use depth divided by conductivity for each cover deeper than 0.001 m with positive conductivity above the existing numerical floor. The branch selector uses its own path to determine the direction of heating. Use the adjusted temperature T in °C above freezing for the melt calculation.

```text
available heat = Δt T / R
expected latent use = min(L I₀, available heat)
measured latent use = L (I₀ − I₁)
water residual = z (θ₁ − θ₀) + I₁ − I₀ + pond₁ − pond₀ + bottom₁ − bottom₀
```

The latent check stops at exhaustion of ice. It does not assign the surplus to sensible heating or establish a complete energy balance for snow and soil. The cell checks include the bottom store and verify publication of liquid and ice. The surface-only path cannot send water to the bottom store. In the histories the observer samples before optional redistribution, so only ice, liquid and pond change across the call. Reconstruct the f32 residue input before widening to f64. Allow 16 machine epsilons times opening water for the short cell calculation, including its round trip through decimal output. Use 32 epsilons on opening water and on opening ice energy for the longer resistance, phase and volume calculations. These are checks on accumulated floating-point arithmetic. They never affect a model decision.

[Individual checks](checks.csv) give measured minus expected latent use and water residuals. The 14 cases include actual pond freezing, zero heat, removal of lower heat, no ice, partial and complete melt, saturated and partly filled pore space, and the immediately adjacent representable values around 0.010 mm ice and +0.01 °C. Use the raw cell data to distinguish adjacent floating-point values. Summary tables round to 12 significant digits.

## Coupled replay and data reduction

Use [the previous launch procedure](../d5_sync/sync_histories.py) with the same decks, clock specifications and controls. Four one-worker runs overlap in wall time. The uniform Cedar Zygore plane is 80 m long and 160 m wide with Kcb 0.80. Use the same forcing from January 1980 to December 2003. At 2 m soil spacing hold surface strips at 1 m and compare 8 and 16 integration intervals per hour. At 1 and 0.5 m soil spacing hold surface strips at 0.5 m and use 8/h. The frost calculation stays hourly. The [clock and deck checks](trials.py) compare each parent to the [synchronized manifest](../d5_sync/manifest.csv).

The [reducer](evaluate.py) checks first-cell energy and mass on every special call, the unchanged soil geometry and deck, synchronized clock and rate bound, grid counts, five daily balance checks, and [column and link balances](../d5/inspect_planes.py) on four trace dates. The [manifest](manifest.csv) includes hashes, runtime, memory, maximum absolute residuals, and counts of partial melts and nonzero residuals below the activation depth. The [first melt](first_call.csv) records the opening state and heat. The [first WAT changes](first.csv) are in mm by date and one-based column.

* [Winter decisions](winter.csv) count columns each day from February 3 through March 9, 1997. Daily opening conditions and the actual decision must agree in every column. See [column 25](column.csv) on the 2 m soil grid. The [figure script](figures.py) pairs each of 264 hourly observations per clock with the [earlier heat trace](../d5_sensitivity/heat.csv) by day and hour. The special melt column includes only the new dispatch. Days are one-based Julian days. The observer leaves all decisions live.
* The [hourly reader](../d5_sensitivity/hours.rs) and [export checks](../d5_sensitivity/exports.py) match all days by calendar and WAT rows by OFE and area. PASS terminal volume divided by 12.8 gives mm over the plane. Delivery sums surface, lateral and groundwater (base). ET sums Ep, Er and Es by area. Hourly surface volumes must sum to daily PASS within the existing output precision. Peak means maximum hourly rate, in mm/h. Ties use the first hour, numbered 1–24. Dry days have no meaningful peak hour.
* [Effects](effects.csv) are trial minus its own unmodified parent. First and largest daily changes and flux totals cover the full history. Annual statistics and [individual years including July–September](corrected_years.csv) use 1982–2002. [Selected dates](event.csv) give both values, WAT stock above reserve, closing ice and snow, liquid supply and the runoff sum over seven days beginning on the named date.
* [Clock and spatial pairs](pairs.csv) and [annual differences](annual_pairs.csv) compare 8 minus 16/h or 1 minus 0.5 m within each model version for 1982–2002. Relative differences use the second member as denominator. Use days with at least 10 mm surface runoff in either member of that pair for both percentages. The largest absolute daily difference and March 2 comparison are unrestricted.
* The [archive calculation](annual.py) independently sums each year before differencing. It verifies hashes against the synchronized, [soil](../d5_sensitivity/manifest.csv) and [winter](../d5_sensitivity/winter_manifest.csv) manifests, checks earlier signed means, and uses linear interpolation for the 95th percentile. The [March intervention](intervention.csv) must agree with its control through February 28. These original histories retain the parent thaw calculation.

[Verification](verify.py) compares every recorded CSV, excluding the path-dependent executable digest and resource costs in the manifest. The native selector is a [separate experiment](native.md).

## Additional peak check

The large peak changes appeared during the first three full histories. The follow-up is exploratory. The [observation builds](watch.py) repeat the original and corrected 2 m and 1 m soil simulations at 8/h, retaining the full 1980–2003 history. They add output for March 1, 2 and 9, 1997 and January 16–17, February 23–25 and February 28, 1999. The first attempted observer referenced the preparation function's local flag in the routing function and failed compilation. The corrected observer selects the same dates independently in both functions. The failed builds remain in scratch under `watch-scope-error`.

The [source digests](watch_sources.sha256) cover the winter module and the two observed drivers. The [comparison](forcing.py) requires identical deck, HBP, WAT and PASS digests for each observed run and its uninstrumented counterpart. See [hashes and costs](watch_manifest.csv). The [daily rows](forcing.csv) count columns using winter, columns activated solely by frontless ice, and columns taking the hourly winter release. Here opening ice refers to the first fine cell. Winter can still pass ordinary rain to the storm calculation. Check the branch that actually sets the forcing, along with the sum of water entering the surface calculation after interception in each column.

The [February 24 groups](february24.csv) average the calculated snowfall and supplied water separately for the columns activated solely by ice and the other columns. The [hourly rows](supply.csv) pair area-mean net water supplied to surface routing with terminal HBP runoff in mm, one row per hour. The runoff centroid uses bin midpoints in hours after midnight, undefined on zero days. These are matched observations from two histories with different state. There is no imposed event-day switch or substitution of opening profiles in the peak check.

## Verification record

The initial 0.5 m replay received SIGTERM during December 2001. No completed export was available. Its files remain under `interrupted-160` in scratch. We restarted from January 1980 with the same executable, inputs and path. Both interrupted files match the new trace prefixes exactly, including 21,398,875 bytes of standard output and 1,175,200,393 bytes of standard error. To check this in the original scratch directory use

```sh
cd /workdir/scratch/forest-d5-thaw.eqITBd
for f in 1.log 1.err; do
    cmp -n "$(stat -c%s "interrupted-160/$f")" "interrupted-160/$f" "integrated/0.5-8/cedar/D-room-160/$f"
done
```

A separate clean scratch build reproduced the model source, experimental difference, cell output, independent checks and native selector table. The annual archive reduction repeated exactly. The unmodified repository passed `cargo test --workspace --locked` with 722 passed and 5 ignored. These tests cover the repository baseline. The scratch cell and history checks cover the experimental change.
