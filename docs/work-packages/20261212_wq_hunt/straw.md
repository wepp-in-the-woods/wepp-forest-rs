# Maize straw, nitrate retention and gas timing

**Keep production rates unchanged.** In the Fuhrberg incubation, heavier
straw additions increased early gas loss and left less nitrate at day 30.
With immobilization enabled, Rust predicted the opposite early gas
response in all 54 sensitivity comparisons. Removing immobilization
reversed that sign but lost the observed nitrate order in every case.

## Joint evidence

Compare high straw to nitrate alone for gas. Require the measured order
of all four day-30 nitrate means (none > low > medium > high). These
are descriptive direction checks on the same experiment under alternative
assumptions. They are not 54 independent observations or significance tests.

| Nitrate immobilization | Early gas rises | Late gas falls | Correct nitrate order | All three |
|---|---:|---:|---:|---:|
| Enabled | 0/54 | 42/54 | 36/54 | 0/54 |
| Disabled in scratch | 54/54 | 0/54 | 0/54 | 0/54 |

Reference opening 92 mg nitrate-N/kg with sampling. Each triplet gives
gas N over days 0–13 and 13–30 in kg N/ha, then day-30 nitrate-N in
mg/kg dry soil. Gas means N₂-N plus N₂O-N. Rust denitrification is the
comparator. Volatilized ammonia leaves the N budget separately.

| Straw g/kg | Measured | Rust crop, stock 0.8 | Fixed decay, power4, immobilization on | Same, off |
|---:|---:|---:|---:|---:|
| 0 | 4.078 / 4.601 / 81 | 60.043 / 0.069 / 0.004 | 8.368 / 8.720 / 61.60 | 8.368 / 8.720 / 61.60 |
| 1 | 5.719 / 5.292 / 37 | 60.036 / 0.059 / 0.003 | 8.123 / 8.077 / 56.03 | 8.536 / 9.160 / 65.42 |
| 2.5 | 6.988 / 3.465 / 15 | 60.025 / 0.044 / 0.001 | 7.756 / 7.113 / 47.67 | 8.786 / 9.819 / 71.15 |
| 5 | 7.791 / 1.862 / 0 | 60.008 / 0.038 / 0.002 | 7.143 / 5.507 / 33.75 | 9.204 / 10.919 / 80.71 |

[All treatment means and predictions](straw-comparisons.csv) and
[within-scenario mean absolute errors and contrasts](straw-scores.csv)
retain nine significant digits. Errors are separate for each outcome.
No combined score mixes units.

The zero-straw case already loses almost the entire reconstructed opening
nitrate to gas in the first 13 days under stock kinetics. Immobilization
cannot correct that baseline because no fresh carbon is supplied.
In the fixed-decay power4 example, immobilization shifts 39.28 kg N/ha
out of nitrate with high straw. The final nitrate contrast changes from
+19.11 to −27.85 mg/kg, still short of the observed −81. The early gas
contrast changes from +0.836 to −1.225 kg N/ha against measured +3.713.

At fixed temperature, moisture and soil organic C, the stock routine
removes a common fraction of available nitrate. Fresh residue affects
nitrate supply and demand but cannot increase that fraction through
respiration. There is also a mass constraint. At 5 g straw/kg the
assumed 58% carbon and 0.78% N supply 2,900 mg C/kg and 39 mg N/kg.
Even complete decomposition gives gross immobilization demand of
2,900/25 − 39 = 77 mg N/kg before the donor limit. The 80% mineral
return adds 31.2 mg N/kg back. This isolated term cannot explain the
whole measured contrast under a common opening. The observations do
not identify which unmeasured sinks or initial conditions account for it.

## Assay definition

[Senbayram et al. (2018), Tables 1–2](https://doi.org/10.1016/j.soilbio.2018.09.005)
supply the archived means. The replay checks the pinned Forest transcription
in `docs/work-packages/20261206_weppwq_measured_fields/process/oxygen/straw-phase.py`
against its CSV. Late gas is the difference of cumulative means. Only
the four nitrate-fertilized treatments share the opening reconstruction.
No replicate variance or within-vessel covariance is inferred.

Each run represents one 1 kg, 14 cm diameter core at 20 °C and 67%
water-filled pore space. The conversion is 0.01/(π × 0.07²) kg/ha per
mg/kg. Bulk density is 1.25 g/cm³, organic C 1.8%, and saturation serves
as an upper bound for unknown field capacity. Background organic N is
955.8 mg/kg, 2% initially active. Initial ammonium is 0.5 mg N/kg.
The reconstructed opening nitrate (80, 92 or 105 mg/kg) already includes
background nitrate. Day 13 removes either zero or 15/283 of post-reaction
nitrate. Water is held fixed. The measured nitrate concentration at day
30 is compared after this withdrawal. No plant, atmospheric, transport
or erosion terms enter the vessel.

Each combination of three setups, three rates, three openings and two
sampling assumptions is run with and without nitrate immobilization.
The switch sets N demand to zero while retaining residue release and
all subsequent state feedbacks. P demand remains enabled.

* **crop** uses the Rust layer reaction with a residue coefficient of
  0.05, zero initial P as in the Forest assay, and ammonium oxidation.
  P scarcity keeps decomposition at the daily minimum of 0.0001.
* **crop_p25** adds 25 mg/kg initial labile P as an illustrative sensitivity.
  No other initial P pools are supplied. This is not a measured P level.
* **fixed** follows Forest's unplanted assay with fixed 5% daily residue
  decay and inert ammonium. Compare immobilization within a setup to
  avoid confounding changes in oxidation and turnover.
* **stock** uses the existing 0.8 rate. **slow** uses 0.08. **power4**
  uses 0.08 × 0.67⁴, equivalent to the archived moisture diagnostic
  only at the prescribed constant wetness. No coefficients were fitted.

## Reproduction and checks

Rust `031b797e98e6fcd70c0a8bc0653003a6e0e92bbe`, Forest
`4c46152ccd91a7de8a55fc417b9dbc20814c527e`. The archive's 72 native
controls use WEPP-WQ `a2fa67cb3f8ebabff9a3a1bee220ed552608bf1c`.
The additional linked controls use the Forest assembly of
`f2a99bf7906db066763f27a8f0bbb65ce84750c3`. Run from Rust with both
sibling repositories containing those revisions.

```sh
set -eu
work=$(mktemp -d)
mkdir "$work/forest"
git -C ../wepp-forest archive 4c46152ccd91a7de8a55fc417b9dbc20814c527e src fpm-src tools | tar -xC "$work/forest"
bash "$work/forest/tools/build_wepp_wq_library.sh" ../WEPP-WQ "$work/lib"
python3 tools/replay_straw.py ../wepp-forest "$work/results" --native-lib "$work/lib"
for name in comparisons scores; do
  diff "docs/work-packages/20261212_wq_hunt/straw-$name.csv" "$work/results/$name.csv"
done
```

Omit the library build and `--native-lib` to use the archived checks alone.
The driver stages a temporary Rust source copy, substitutes a dry host
record and compiles the production reaction with guarded diagnostic
switches. The full daily ledger stays in the destination. No executable
mode or calibration was added.

All 432 trajectories (12,960 daily records) closed within 5.19e−13 kg N/ha.
The matched fixed-decay runs with immobilization off agreed with all
72 archive controls within 0.001 in each endpoint's units. The 24 linked
stock cases had maximum absolute differences of 7.48e−6 and 6.08e−7
kg N/ha for gas and 1.03e−7 mg N/kg for nitrate. All 269 Rust workspace
tests and the locked release build passed.

Next separate nitrate-only kinetics from fresh-carbon effects. Check
the nitrate-only response across independent moisture and temperature
observations before testing a residue-dependent gas response against
both intervals and the nitrate endpoint. Keep tile and watershed work deferred.
