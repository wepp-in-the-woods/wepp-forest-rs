# Surface residue C and N

**Decision.** Test an N-rich, readily decomposable fraction and a
slower fraction with microbial N demand in a research implementation.
Keep production defaults unchanged. A single release fraction tied
to mass loss misses residue N retention. A shared turnover rate can
match both placements when supplied with measured carbon disappearance,
but the test still has to predict that disappearance independently.

This follows the [paired wheat investigation](../20261212_coupled_calibration/package.md#surface-residue-n-and-the-autumn-uptake-gap)
at Rust c92bc8a, with the local Forest d636f4e43 study and winter fixes
through 86924d1f7. No source translation or native Forest run is needed
for this isolated assay. The current executable sends 80% of N lost in
surface decay to nitrate and 20% to active organic N. Its coupled
microbial C budget covers incorporated material. The alternatives below
are experiments outside the executable.

## Independent observations

**Dryland wheat.** [Douglas et al. (1980)](https://doi.org/10.2136/sssaj1980.03615995004400040035x)
found that net N release above or on the surface ranged from a loss
of 6 to a gain of 4 kg N/ha in the straw over 26 months, depending on
composition. A release-only pool cannot gain N from the soil. The
[WSU summary, Tables 4 and 5](https://pnwsteep.wsu.edu/pnw-conservation-tillage-handbook/wheat-residue-composition-decomposition-and-management/)
gives placement-specific dry weights and rounded N stocks for buried
straw. It does not separate the two surface placements for those N
stocks. [The wheat inputs](wheat.csv) retain the five sampling intervals
in order for each initial N level, starting at 3,800 lb dry matter/acre.
Holding initial N concentration constant and supplying observed weight
predicts retained N within ±50% at 7/15 points. All three final values
fail. The low-N treatment starts with 7 and reaches 9 lb N/acre as dry
mass declines. This total N includes colonizers and differs from a
residue-derived isotope measurement. The calculation tests the fixed
ratio assumption, without fitting a microbial turnover rate to wheat.

**Oilseed rape.** [Coppens et al. (2006), pp. 895–902, Tables 1 and 3](https://scientia.be/UserFiles/file/Coppens_et_al_2006b_EJSS.pdf)
([DOI](https://doi.org/10.1111/j.1365-2389.2006.00783.x)) placed labelled
residue on the surface or mixed it into the upper 10 cm. Each column
had 6 kg dry soil and 13.8 g dry residue containing 42.2% C and 1.45% N.
On a whole-profile basis this gives 970.6 mg C and 33.35 mg N/kg soil.
[Column inputs](columns.csv) express coarse tracer recovery as percent
of added tracer, summing both incorporated depths. C mineralization at
weeks 3 and 6 is 100 minus total tracer recovery. Week 9 uses the
authors' reported percentages, including their rounding. These are
cumulative estimates from tracer balances, not daily chamber fluxes.
Nitrate is the change over 63 days, not the final concentration.

## Conditional test

[The driver](run.py) compares three ways to estimate N leaving coarse
residue. Proportional release keeps the same fraction of initial N
as C. The two alternatives exhaust one measured fraction before the
rest. Cold water extracts 17.8% of C and 47.2% of N. Neutral detergent
extracts 39% of C and 71% of N, including the cold-water fraction.
They are alternatives and are never summed. Each fraction retains its
own initial C:N. Extraction is an operational laboratory definition,
so the assumed order is a hypothesis.

The measured-C run uses coarse C recovery at days 21, 42 and 63.
The dry-mass check instead uses only the final dry mass fractions
0.64 and 0.19 to calculate a first-order trajectory at those dates.
Both interpolate linearly within each interval. The second run tests
sensitivity to C forcing on the same experiment. Neither is a blind
prediction from weather. Coarse disappearance can include transfer to
fine organic matter as well as microbial processing.

[The Rust probe](column.rs) passes each day's departing material to
the unmodified LayerDay::configured reaction at unit activity. Dry mass
equivalent is departing C divided by the runtime carbon fraction, so
the measured C inventory is preserved. Microbial efficiency is 0.4,
C:N is 8, 20% of released N enters active organic stock, and half of
turnover N returns to mineral N. The zero-efficiency diagnostic credits
mineral N without microbial demand and assigns all processed C to
respiration. This last C assumption is a diagnostic upper limit.
Unresolved turnover C stays in the balance. No donor can go negative.
Daily C and N balances must close within 1e−9 mg/kg.

The observed control adds 6.3 mg N/kg uniformly over 63 days. Compare
the simulated mineral N change with nitrate accumulation assuming rapid
nitrification. The paper reports little ammonium. No gas loss, drainage,
priming or placement-dependent change in background mineralization is
modelled. Initial available N is an assumed 10 mg/kg with sensitivity
at 0 and 20. These simplifications matter particularly for nitrate.

## Results

One turnover rate per release rule minimizes relative error on **only
the incorporated day 63 nitrate gain** over 0 to 0.100/day in steps of
0.001. Apply it unchanged to the surface, earlier dates, other opening
stocks and dry-mass check. The choice among release rules used all
observations. The ±50% test is per positive observation. Each placement
has three coarse N fractions, three mineralized C fractions and one
nitrate gain. The C response and C forcing share tracer measurements.

| Release rule | Rate/day | Measured C input | Dry mass input |
| --- | ---: | ---: | ---: |
| Proportional | 0.035 | 7/14 | 10/14 |
| Water-extractable first | 0.025 | 13/14 | 12/14 |
| Neutral-detergent fraction first | 0.022 | 14/14 | 13/14 |

At 0.022/day with the detergent fraction first, measured C input and
10 mg/kg opening N, the worst error is 27.8%. Rates 0.017–0.028/day
pass across all three opening stocks. The fit is not unique. With
dry mass input, incorporated coarse N on day 21 is 27.33% versus
17.4% measured, an error of 57.1%. Changing turnover alone cannot
alter the coarse N calculation.

| Day 63 quantity | Surface observed | Surface calculated | Incorporated observed | Incorporated calculated |
| --- | ---: | ---: | ---: | ---: |
| Coarse labelled N, % | 43.1 | 52.30 | 13.4 | 9.84 |
| Mineralized residue C, % | 18.4 | 15.72 | 54.7 | 47.58 |
| Nitrate gain, mg N/kg | 10.7 | 9.77 | 3.6 | 3.55 |

For the same measured C input and detergent fraction, removing microbial
demand raises the two nitrate gains to 19.03 and 30.35. At default
turnover 0.05/day they are 11.30 and 8.43. The fit preserves net
mineralization at the surface and immobilization after incorporation
relative to the control. Do not transfer the fitted rate directly to
a deck. It applies to a normalized reaction and depends on the assumed
control, chemical fractions and disappearance history.

## Reproduce

From the Rust root with Python 3 and Rust 2024 support, run

```bash
d=docs/work-packages/20261212_surface_residue
work=$(mktemp -d)
python3 "$d/run.py" >"$work/scores.csv" 2>"$work/grid.txt"
cmp "$work/scores.csv" "$d/scores.csv"
```

[Scores](scores.csv) show the middle opening inventory. The grid log
lists the passing rates for each inventory and forcing. Two full runs
reproduced both files byte for byte. The locked workspace passed 277
tests. Release built and the separately enabled agricultural sediment
test passed.

**Next action.** Test a donor-limited surface pool on withheld data
with measured initial fractions, dry mass, mineral N, and respiration
through time. Separate physical wash-off and transfer to fine organic
matter from actual mineralization. Track surface C and N through burial
and harvest once. Keep the current buried-residue assay and paired
annual and silage histories as regression checks before any backport.
