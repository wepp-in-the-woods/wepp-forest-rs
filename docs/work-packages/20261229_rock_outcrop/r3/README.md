# R3 · Surface armor beneath existing vegetation

[Interactive experiment](armor.html) · [Campaign](../package.md) · [R2 geology](../r2/README.md) · [Cover evidence](../cover.md)

**29 December 2026.** Experimental Forest-RS `babcf255` with the R2 fractional soil patch and R3 sediment diagnostics. Cedar Creek, Oregon, GW8 Map. The hills run continuously from 1980 through 2003. Evaluate 1982–2003 after two years of initialization.

**Recommendation for review.** Retain intact rock on the exposed share of forested hills. Keep the assigned management, canopy and soil-bearing cover. Carry D0 as primary and D1 as a connectivity sensitivity. Retain the existing treatment of explicitly assigned Armored Bare. Use the protected-fines case to quantify uncertainty where field evidence suggests a mobile veneer on rock. We have no measured veneer thickness, replenishment rate or spatial confirmation of which fraction connects to flow. There is no basis here for a new user calibration parameter.

## What changes at the hill toe

The 68 transition hills span 240.85 ha including 34.22 ha of component-weighted rock. D0 admits lateral water to the remaining soil. D1 returns it to the surface at all 71 selected contacts. Both preserve the full management footprint. The three supply assumptions range from fully erodible fines (L), through protected fines (E), to no fresh supply on rock (I, archived R2). Read each entry as tonnes delivered at the ends of these hills. There is no downstream channel calculation in this study.

| Period | Water | L | E | I | E relative to L |
| --- | --- | ---: | ---: | ---: | ---: |
| Annual mean | D0 | 16.673 | 12.606 | 12.153 | −24.4% |
| Annual mean | D1 | 20.962 | 15.725 | 15.140 | −25.0% |
| Sum of 23 autumn weeks | D0 | 48.495 | 38.354 | 37.227 | −20.9% |
| Sum of 23 autumn weeks | D1 | 44.795 | 35.096 | 34.016 | −21.7% |
| 24–30 October 1994 | D0 | 0.781 | 0.576 | 0.554 | −26.2% |
| 24–30 October 1994 | D1 | 0.906 | 0.670 | 0.644 | −26.0% |
| 22–28 November 1999 | D0 | 3.587 | 2.863 | 2.783 | −20.2% |
| 22–28 November 1999 | D1 | 2.572 | 2.043 | 1.984 | −20.6% |

- Average annual delivery fell on 67 of 68 hills with either water path. Hill 714 yielded zero. On D0, detachment fell by 4.351 t/yr and deposition by 0.284 t/yr, leaving a 4.067 t/yr reduction at the toe. Allowing protected fines added only 0.453 t/yr over intact rock. Those comparisons answer different questions. A 24.4% reduction would be misleading as a prediction of changing R2 to E.
- Hill 143 accounts for 1.465 t/yr of the D0 reduction, 36.0% of the total. Its last OFE is shrub with 42.5% estimated rock. Detachment on that element fell from 3,936 to 2,432 kg/yr. Excluding the entire hill leaves 12.81 versus 10.21 t/yr, a 20.3% reduction. An assignment taken solely from the hillslope key would miss this shrub element.
- Relative to D0, D1 produced more annual delivery but less during the autumn weeks under all three assumptions. Even the direction differs between the two highlighted floods. The extra 2.99 t/yr from changing connectivity on intact rock exceeds the residual fines contribution. A much larger change already occurred in [R2](../r2/README.md) when the representative mineral soil alone changed the spatial assignment result from 24.68 to 14.20 t/yr. Preserve both controls.
- The largest daily D0 L–E difference in evaluation was 27 April 1990, with 19,783.89 versus 15,761.29 kg and 15,314.14 kg on intact rock. Across the full 8,766 days including initialization, the 68 D0 hills exported 405.311, 307.533 and 296.646 t for L, E and I. D1 totals were 501.694, 377.379 and 363.486 t. The largest individual E–I change occurred on hill 143 on 5 January 1983. D1 delivered 1,066.19 versus 992.88 kg.
- [Flood windows](../r0/results/events.csv) are seven-day windows centered on observed daily discharge at USGS 14139700, seven estimated days across the 23 autumn weeks. They select dates only. No observed sediment series enters this comparison. [R4](../package.md#r4r5--watershed-decision) must evaluate routed consequences separately.

## Selection before treatment

[Selection replay](selection.py) reads the archived NoDb selections for each OFE, the R0 overlay and the **Git objects** at WEPPpy `0f916a89ad90ad584cde7f924b78c48a1e5c068f`. It extracts the actual unit, decision and exclusion functions, replacing application imports and external lookups with fixed inputs. It checks both Disturbed mappings, the survey file against the classifier's pinned digest and the [management lookup](results/lookup.csv). This is an isolated decision replay. It does not write NoDb or rerun the producer.

- The pinned [classifier](https://github.com/rogerlew/wepppy/blob/0f916a89ad90ad584cde7f924b78c48a1e5c068f/wepppy/nodb/armored_bare.py) requires eligible survey evidence, natural Bare selection and a verified soil identity. The verified soil must occupy strictly more than half the footprint. All 1,904 Cedar units fall outside the screen. Neither the original soil keys nor the 192,583 survey pixels contain a listed unit. There are no NLCD class 31 pixels or selections of key 998. The management split is 1,882 forest, three mixed forest, two shrub and 17 short grass. Six OFE keys differ from the representative hill key. Both maps agree with the individual specializations.
- The [Blackwood checks](results/positive.csv) inject the published counts after assuming verified profile identity for unit 1652136. They reproduce 381, 553, 569 and 591 going from 31 to 998, with 383 and 532 remaining 31. A synthetic tie stays Bare. Explicit 998, forest, buffer and custom cover retain precedence. The [published whole-treatment checks](https://github.com/rogerlew/wepppy/blob/0f916a89ad90ad584cde7f924b78c48a1e5c068f/docs/work-packages/20261217_blackwood_outcrop/artifacts/validation.md) remain separate historical controls. No existing selections were overwritten and no Blackwood simulation was rerun.
- In all four textures key 998 keeps Bare interrill erodibility and critical stress, multiplies rill erodibility by 0.1 and bundles 1 mm/h effective surface conductivity. The table at `414a40c1b` instead gives 6 or 10 mm/h. The exposure test applies neither conductivity. Forest canopy and rock can overlap. See [R1's NLCD, RAP and MRLC reconstruction](../cover.md#r1-reconstruction).

## Experiment and physical checks

[Main patch](armor.patch) applies to the [R2 solver](../r2/solver.patch) in a scratch archive. Each worker handles one hill. It advances two independent distributed sediment chains using the same accepted water, day state, hydraulic geometry and clock. Each has its own stored deposits, incoming class loads and midnight transfers. L supplies the main pass. E runs alongside and checks the resulting rill and top widths against L. The source and class checks from R2 apply to both. A third independent run on hills 143, 149 and 793 promotes E to the main chain and compares it with protection of rills alone.

1. **Inputs.** Use the [same R2 mixed profiles and fraction files](../r2/results/cases.csv), preserving all soil, slope, land use and weather controls. The check uses the [R1 non-soil input digests](../r1/results/history.sha256). gridMET precipitation ×1.00, distributed D6, Harder–Pomeroy with zero phase offset, hourly pack, albedo 0.5, frost and Kcb 0.80 remain fixed. Use D0 on all 102 hills and D1 on the 68 candidates. The 33 soil-only controls and diagnostic hill 1 have no designated D1 contact. Reuse their D0 histories in the viewer. The 64 majority and four plurality hills are disjoint. The 13 terminal hills have at least one selected terminal contact. The other 55 have interior contacts only.
2. **Geometry.** On each OFE use the R2 rock share `r`, soil share `s = 1 − r` and unchanged surface profile. D0 and D1 both have soil on every OFE here. R2 C and its [plane tests](../r2/results/plane.csv) remain the zero-soil end member. Aschoff from 61825 represents the remaining material at 14 OFEs where 61829 leads. The remainder includes uncertain rubble. Water from the exposed share enters the toe clean, with no extra local detachment or rainfall energy along that bypass. Water received by a lower soil can infiltrate again.
3. **Erosion.** L uses the full surface's original effective rill and interrill response. E multiplies `Kr` by `s + 0.1 r`. For ground cover `c`, E uses the interrill factor `s A(c) + r A(c + 0.9 (1 − c))`. The existing `A` combines canopy, roots, consolidation, freeze/thaw, slope and the ground term `exp(−2.5 c)` before applying its 0.03 floor. The added shielding affects only this erosion call. I scales both fresh-supply terms by `s`. Transport of arriving material and deposition remain possible. These are area-weighted coefficients in one shared water calculation. L and E assume sediment is available whenever flow can detach it. Neither depletes a finite stock on rock. The 90% contrasts are diagnostic analogues from key 998, with no fitted parameter.
4. **Energy.** Call the existing IDAT rain energy accumulator once on the local shape with positive overhead supply and no melt event. For each positive interval, use `max(0, (3.812 + 0.3796 ln i) Δt i × 10000)` J/m², where `i` is intensity in m/h capped at 0.0765 and `Δt` is hours. Sum over area for joules. Rock energy uses weight `r` and the open-rock index uses `r (1 − c)`. The displayed susceptible index multiplies that index by 1, 0.1 or 0. This diagnostic neither adds energy to the solver nor measures actual throughfall impact. D0 and D1 can differ in melt classification because thermal histories diverge. Compare sediment treatments within a water path.
5. **Verification.** All 170 histories match R2 daily OFE water digests and terminal surface, lateral and recharge arrays exactly. This covers 6,285,222 OFE-days including initialization and both water paths. All 33 soil controls have identical delivery, class values, HBP and terminal hashes. The maximum absolute daily hill balance residual was 4.18 × 10⁻¹⁰ m³. The largest difference between the five exported class masses summed and the reported total was 2.28 × 10⁻¹³ kg or less. Cumulative detachment minus deposition and toe export tracks sediment in transit, up to 0.085 kg. Maximum absolute end residual was below 1.23 × 10⁻¹¹ kg. The area reported by the old aggregate table differs from the summed model areas by 0.016 m² in 240.85 ha. The reducer checks the 200 shared period, group and path combinations for delivered water, generated water and intact delivery.
6. **Attribution.** [Rill-only checks](results/isolation.csv) reproduce E with either chain order. The rill-only and protected runs agree exactly across all nine sediment fields on every OFE-day of those three hills. There are 243,226 OFE-days with both positive incident rain energy and surface excess across the main comparisons. None of the 170 paired histories reports a positive Wave-1 interrill contribution. A daily coincidence does not ensure that rain, excess and a gain in runoff coincide within a routing interval.

### Interrill follow-up

[Interval probe](probe.patch) · [Counts](results/probe.csv) · [Replay](probe.py)

We selected three shorter D0 histories with many wet OFE-days and nonzero delivery. On hills 175, 190 and 862, the primary L solve saw 1,909,146 active routing intervals with both local rain and excess. Of these, 339,793 retained positive effective rainfall intensity. All had 100 mm random roughness to the nearest micrometre and zero interrill delivery ratio. Recomputing the ratio with the call's actual particles and roughness left the complete water, terminal, paired sediment and pass files byte-identical. The count table separates melt, direct flow, a gain indicator based on peak flow times profile length versus inflow, positive effective intensity, positive interrill contribution, surface frost, positive delivery ratio and roughness in µm. No conclusion depends on the gain indicator.

The [distributed erosion call](../../../../src/continuous/erosion.rs) uses the roughness-dependent branch of [erosion_interrill_delivery](../../../../third_party/openwepp/erosion/erosion_operands.rs). For random roughness `R` in metres its factor is `clamp(1.14 − 23 R, 0, 1)`. It reaches zero at 49.565 mm. At zero both particle formulas give zero after bounds, so the interrill delivery ratio and `DETINR` vanish even with positive effective rain. The value 100 mm is a management input here. See [initial roughness](../../../../src/continuous/tillage.rs). This suffices to explain the three instrumented histories. The other histories have the same zero reported contribution without a complete interval diagnosis. Keep the roughness rule unchanged in R4. Verify lower-roughness surfaces with active interrill supply before generalizing the armor treatment to natural Bare or disturbance.

### Cost and scope

[Process costs](results/cost.csv) include two erosion calculations and uncompressed audit records per run. Across the 68 candidate hills D0 used 12,611 summed wall seconds and 12,378 CPU seconds with maximum worker RSS 50.9 MiB. D1 used 16,901 wall and 16,571 CPU seconds with maximum RSS 56.8 MiB. On wet hill 790 D0 took 271.56 wall and 265.76 CPU seconds with 42.9 MiB peak RSS. D1 took 483.83 wall and 477.35 CPU seconds with 52.9 MiB. The corresponding single-chain R2 times were 218.75/204.76 and 379.31/357.45 seconds with 38.3 and 47.0 MiB. R3 used up to 44 main workers with additional independent checks, R2 up to 39 primary workers. This comparison describes diagnostic expense. The matched production speed gate remains open.

**Do not route experimental passes.** The main HBP contains the loose-fines history. The ordinary metadata lacks fractional soil semantics. Preserve the R2 treatment of recharge and channel ownership. Rebuild the chosen sediment case with a checked handoff for the next experiment.

## Data and replay

- [Decisions](results/decisions.csv) retain both assignments, management and survey keys. [Sources](results/sources.sha256) cover NoDb files and WEPPpy blobs. Paths prefixed `project/` refer to the archived Cedar directory. Other paths use the pinned Git tree unless a revision precedes them.
- [Groups](results/groups.csv), [hill histories](results/hills.csv.gz) and [OFE budgets](results/ofes.csv.gz) use `annual` for the 22-year annual mean, `autumn` for the sum over the windows and a bare ISO date for the week centered on it. Groups and hills also give calendar-year totals and `day:YYYY-MM-DD` for the 14 focal dates. [Daily cohort](results/daily.csv.gz) covers all 8,035 evaluation days per path. The viewer exports the selected group row.
- Areas are m² and water volumes m³. Generated water sums local rock supply, diverted lateral flow, pore return and local excess. It can move again or infiltrate before reaching the toe. At OFE level `net`, `rock`, `cut`, `incoming` and `surface` refer to net local water, local rock water, diverted lateral inflow, accepted surface runon and surface outflow. Energy terms are J, with `ground_energy` weighted by uncovered ground. All sediment masses are kg. `det` includes all local detachment, `dep` is deposition, `export` crosses the downstream edge, `splash` is the interrill diagnostic already represented in the calculation, and `pending` is the signed transit change. Classes are clay, silt, small and large aggregates, and sand. I has no separate class series here.
- [Verification](results/verification.csv) includes full histories, worst individual dates relative to I, hashes, cover ranges, balance residuals and OFE-day counts. Read `armor` as little-endian f64 in day then OFE order, 23 values per record. The first five are incident energy density, canopy fraction, interrill cover, rill cover and canopy height. Each chain then gives detachment, deposition, interrill contribution, export and the five delivered masses. R2 supplies the daily water and intact terminal layouts. All joins preserve calendar order from 1 January 1980, including leap days.

### Offline report

Use the [project Python environment](../../../python.md) with pandas and NumPy. Run from the repository root. The report reads only versioned tables. The manual Chromium check requires Playwright.

```sh
D=docs/work-packages/20261229_rock_outcrop/r3
PY="$PWD/.venv/bin/python"
X=$(mktemp -d)
(cd "$D/results" && sha256sum --quiet -c outputs.sha256)
(cd "$D" && sha256sum --quiet -c evidence.sha256)
"$PY" -B "$D/report.py" "$D/results" "$X/armor.html"
cmp "$X/armor.html" "$D/armor.html"
"$PY" -B "$D/browser.py" /path/to/chromium "$X/armor.html"
```

### Manual full replay

Use the [R2 replay](../r2/README.md#reproduction) through its main experiment first. Here `R` is the R2 root containing `experiment`. The local evidence used `/workdir/scratch/cedar-r2.VtluslpM` and `/workdir/scratch/cedar-r3.YBTBfRqm`. Provide the original WEPPpy Git objects and Cedar archives. Use a fresh scratch directory on a large filesystem and a shell with `pipefail`. The program checks the manifest and reads the prior outputs without modifying them.

```sh
set -euo pipefail
D=docs/work-packages/20261229_rock_outcrop/r3
PY="$PWD/.venv/bin/python"
R=/workdir/scratch/cedar-r2.VtluslpM
X=$(mktemp -d /workdir/scratch/cedar-r3.XXXXXXXX)
mkdir "$X"/{code,test,rill,rough,results}
"$PY" -B "$D/selection.py" /wc1/runs/wa/warming-championship /workdir/wepppy "$X/results"
for name in sources.sha256 decisions.csv lookup.csv positive.csv
do
  cmp "$X/results/$name" "$D/results/$name"
done
git archive babcf255 Cargo.toml Cargo.lock src third_party examples | tar -x -C "$X/code"
patch -d "$X/code" -p1 < "$D/../r2/solver.patch"
patch -d "$X/code" -p1 < "$D/armor.patch"
build_diagnostic() {
  (cd "$X/code" && cargo build --release --locked)
  cp "$X/code/target/release/wepp-forest-rs" "$X/$1/solver"
}
build_diagnostic test
"$PY" -B "$D/study.py" "$R/experiment" "$X/test" 44
patch -d "$X/code" -p1 < "$D/isolate.patch"
build_diagnostic rill
"$PY" -B "$D/isolate.py" "$X/test" "$X/rill"
patch -R -d "$X/code" -p1 < "$D/isolate.patch"
patch -d "$X/code" -p1 < "$D/probe.patch"
build_diagnostic rough
"$PY" -B "$D/probe.py" "$X/test" "$X/rough" "$X/results/probe.csv"
"$PY" -B "$D/measure.py" "$X" "$R/experiment" "$X/results"
(cd "$X/results" && sha256sum --quiet -c "$OLDPWD/$D/results/outputs.sha256")
```

[Build hashes](builds.sha256) identify the local binaries. Scientific hashes exclude machine-specific cost records. Repeating the table reductions from the full histories produced identical output. The [browser checks](browser.py) exercise standalone and site views at 1,300 and 390 pixels, keyboard interaction, the daily rank chart, profile selection, working links and CSV export. Stop for review before R4.
