# Which residue mechanisms could explain nitrate depletion?

Use the [high-straw core and gas accounting](package.md) with reconstructed
opening nitrate of 92 mg N/kg. At day 30, after allowing for withdrawal
and gas, the core needs another 46.90 kg N/ha of nitrate removal to reach
the measured zero. Direct absorption by fresh litter is too small.
The ratio of N demand to respired C matters more than the speed of decay.

## One residue addition in DSSAT-CENTURY

[Original CENTURY](https://www.nrel.colostate.edu/projects/century/) uses a monthly
step. For daily agricultural processes we examined [DSSAT's adaptation](https://dssat.net/models-overview/components/century-organic-matter-module/).
We compiled its unchanged [PARTIT_C](https://github.com/DSSAT/dssat-csm-os/blob/25c93b9a2f73f8ec45bf441b198dac5fb7b22849/Soil/CENTURY_OrganicMatter/PARTIT_C.for#L58-L205)
with a one-layer N-only driver and the N entries from
[SOMFX048.SDA](https://github.com/DSSAT/dssat-csm-os/blob/25c93b9a2f73f8ec45bf441b198dac5fb7b22849/Data/StandardData/SOMFX048.SDA).
Only the placement step ran natively. The comparisons below are calculations
from individual pathways. No whole-model simulations of other systems ran.

Apply 5 g dry maize/kg with measured 44.05% C and 0.78% N, retaining the
assumed initial ammonium of 0.5 mg N/kg. The Rust trajectories use 44% C.
At 1.25 g/cm³ the layer is 5.197 cm thick. The addition saturates the
routine's residue factor. Incorporated litter absorbs 2% of mineral N
divided by thickness in cm, **0.23125 kg N/ha** once, under 0.5% of the
remaining requirement. Surface residue absorbs zero. Direct absorption
is from combined mineral N. Crediting all of it to nitrate favors removal.

[All 18 runs](partition.csv) vary placement, nitrate reconstruction and
assumed lignin fraction. Stocks are kg C or N/ha. Layer 0 is the surface.
At 6%, 12% and 18% lignin the metabolic share of incorporated C is 74%,
63% and 52% respectively. Structural C includes lignin. The split depends
on lignin relative to N after absorption. The driver checks C and N
closure within 0.001 kg/ha and checks the direct absorption independently.

## First transfer out of litter

[Calculated capacities](reference-bounds.csv) use all measured respiratory
C, maximize demand, ignore N released by litter, and assume no recycling.
Multiply respiration by retained C per respired C and the receiving N:C,
then add direct absorption once where applicable. Required and gross N
columns are kg N/ha. The table gives minimum nitrate remaining in mg N/kg
under those conditions. Day 13 is conditional on whole-soil depletion,
which the solution sample alone cannot establish.

| Pathway | Gross N per respired C | Day 13 | Day 30 |
| --- | ---: | ---: | ---: |
| Rust coupled | 0.0833 | 58.26 | 32.82 |
| DSSAT soil litter, including direct absorption | 0.1364 | 47.21 | 7.40 |
| SWAT+ top layer, nonlignin | 0.0818 | 58.57 | 33.53 |
| SWAT+ N-rich deeper layer, nonlignin | 0.2700 | 20.62 | 0.00 |

In DSSAT, [CE_RATIO_C](https://github.com/DSSAT/dssat-csm-os/blob/25c93b9a2f73f8ec45bf441b198dac5fb7b22849/Soil/CENTURY_OrganicMatter/CE_RATIO_C.for#L230-L345)
lets new soil microbial C:N fall from 14 to 6 as available N increases.
For metabolic and structural nonlignin C the maximum is 0.45/0.55/6.
Lignin transfers to slow organic matter at C:N 18–20, giving at most
0.70/0.30/18. Use the larger ratio throughout. Actual partitioning and
declining N supply would reduce uptake. See also LITDEC_C.for and
IMMOBLIMIT_C.for in the same directory for decomposition and N limitation.

For SWAT+ follow the cswat=2 path in
[hru_control](https://github.com/rogerlew/swatplus/blob/0459a0021b3161066023820ad8c8f26a1218a9c5/src/hru_control.f90#L371-L390)
through cbn_rsd_decomp and [cbn_zhang2](https://github.com/rogerlew/swatplus/blob/0459a0021b3161066023820ad8c8f26a1218a9c5/src/cbn_zhang2.f90#L403-L625).
With ufc false, metabolic and structural coefficients are 0.0405 and
0.0107 at the top, 0.0507 and 0.0132 below. Lignin further slows structural
decay. For the metabolic and nonlignin branches only, 55% is respired.
The two successive top-layer IF statements give a peak receiving N:C
of 1/(20.05 − 5.0251 × 2). The second ELSE assigns 0.05 above 2.
Below the top layer at mineral N above 7.15 ppm the code assigns 0.33.
Holding that value throughout gives capacity above the day-30 requirement.
It would imply microbial C:N near 3 and ignores the decline in mineral N.
The core has one layer. This extreme case cannot justify using the deeper
coefficient there. Other transfers and lignin lie outside the SWAT+ screen.

## What to test in Rust

SWAT+ scales N-deficient flows using mineral N and surplus N from other
flows. [APSIM OrganicFlow](https://github.com/APSIMInitiative/ApsimX/blob/f424c1a5f18c9365d4bd76401bf1362fff37a70e/Models/Soils/Nutrients/OrganicFlow.cs#L116-L198)
uses destination N:C, source N and the accessible fraction of mineral N.
When supply falls short it scales both C and N leaving the source.
Excess N goes to ammonium. A deficit draws ammonium first, then nitrate.

For example, let potential flux be 100 C and 1 N, with 0.5 ammonium
and 1.5 nitrate available, in kg/ha. Assume full contact, C:N 8 and
40% retention, with no turnover. Under APSIM's rule the net deficit is
5 − 1 = 4. Supply halves decomposition, leaving 50 C in litter, 20 in
growth and 30 respired. Rust releases 0.8 N to nitrate and sends 0.2 to
active humus. Growth takes 2.8 N, so 22.4 C enters growth and 77.6 is
respired. This is a common-input illustration using chosen parameters.

Test that limiter independently of a metabolic/structural split. Check
remaining litter, respiratory C and fertilizer label together. Limiting
decay alone cannot raise the gross N per respired C ceiling at fixed
efficiency. Require independent biomass C and N before varying C:N.

For eventual export, [SWAT+ nut_orgnc2](https://github.com/rogerlew/swatplus/blob/0459a0021b3161066023820ad8c8f26a1218a9c5/src/nut_orgnc2.f90#L69-L191)
separates erosion from water-driven microbial C mobilization and partitions
mobile C across runoff, lateral flow and percolation. First define measured
source pools in WEPP and debit each export exactly once. Keep unresolved
turnover out of the mobile inventory until its fate is constrained.

## Reproduce from the Rust root

```sh
work=$(mktemp -d)
rev=25c93b9a2f73f8ec45bf441b198dac5fb7b22849
curl -fsSL "https://raw.githubusercontent.com/DSSAT/dssat-csm-os/$rev/Soil/CENTURY_OrganicMatter/PARTIT_C.for" -o "$work/PARTIT_C.for"
python3 tools/reference_carbon.py "$work/PARTIT_C.for" "$work/results"
```

The script checks the source SHA-256 before compiling with gfortran.
It reads the mean-gas rows of bounds.csv and writes partition.csv and
reference-bounds.csv. The SWAT+ and APSIM checks use source inspection.
