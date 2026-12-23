# Distributed upwind qualification

For the [current model](../20261222_functional_hydrology/package.md)
use the run file. The replay driver now writes the key in a separate
trial deck. Reproduce the historical evidence with the original revision
of both driver and model.

The historical run selector was `WEPP_DISTRIBUTED=1` on continuous hourly hillslopes.
Unset it for the original model. The executable identifies the selected
path on stderr. Daily balance, fixed or depletion irrigation, furrow
routing and contour retry remain controls. Selection rejects those
combinations before simulation. The trial uses the same deck schema and
pass versions. No deployment or production default changed.

## Decision on 21 December 2026

DH-01 through DH-06 are implemented. **Qualification is partial.**
Use the completed cases as an opt-in upwind reference. Hold formal
Stage 2 qualification pending a decision on the two expensive histories.
The user stopped both for runtime. No alternative solver was benchmarked.
No default, release or deployment changed.

[Completed comparisons](pairs.csv) cover 423 of the 424 December
hourly multi-OFE decks (6,913,801 OFE-days), pinned P11, single-OFE
agricultural ID 1 and 34 control-only histories. All 459 unselected
daily CSVs and ten applicable chemistry files matched the starting
binary byte for byte. The 25 daily decks, contours 17, 1569 and 1570,
furrows 1575–1577 and sprinklers 1579–1581 rejected trial selection.
Their trial columns contain unselected controls. No archived input was
missing. General rollout also requires coverage for these combinations.

Each field records both values at the largest absolute change on any
OFE, then sums on the last OFE over the full history. Sums of daily
peaks are diagnostic. Q is depth on cumulative area and QOFE on local
area. Rust CSV is round-trip precision. Native WAT Q uses seven fractional
digits in scientific notation. Timings are concurrent wall seconds on
Linux, with up to twelve workers. The 423 cases took a median 0.221 s
control and 18.926 s trial. The median paired slowdown was 91.7×.
Terminal runoff totals increased on 326, fell on 95 and matched on two.
Sediment increased on 362, fell on 47 and matched on 14. Accuracy
requires independent observations, particularly for the large erosion
changes.

| History | Forest Q mm | Rust control Q mm | Trial Q mm | Control → trial sediment kg/m | Trial s |
|---|---:|---:|---:|---:|---:|
| P11 | 370.147 | 1805.473 | 994.063 | 0.01792 → 0.16541 | 52.535 |
| P45 | 53092.519 | 48610.660 | 48341.729 | 4.760 → 14.342 | 1028.299 |
| P395 | 2807.791 | 3013.469 | 3060.941 | 32118.690 → 29835.740 | 89.875 |

[Independent balances](balances.csv) cover 425 completed selected
histories. Every daily check passed. The largest absolute hillslope
residual was +0.117897 m³ on ID 1636, synthetic year 32 day 4, against
8.17204 m³ allowed. The largest absolute accumulated hillslope drift
was −33.91224 m³ on ID 1473. The largest surface link discrepancy was
1.274 × 10⁻¹⁰ m³. A zero maximum leaves the date unset (0,0,0).
The ledger includes terminal stocks. For example, P45 ended with
36.6255 mm retained and 0.4242 mm mobile on OFE 12 plus 1.39039 m³
of incoming return in transit.

[Stopped histories](prefixes.csv) cover complete days only, from
the beginning of each input. The trial ran 14,327 s on H2637 through
2006/358 (138,662 OFE-days) and 14,461 s on Hangman P181, ID 1536,
through 2017/077 (63,935 OFE-days). H2637 terminal Q was 26669.414
versus 26669.773 mm and P181 292.767 versus 273.354 mm, control then
trial. All three target H2637 dates are included. No full-period totals,
final inventory or final drift are claimed for either. Earlier builds
and the experiment that merged source days are excluded. A faster
reference preserving source attribution or an explicitly revised
acceptance scope is needed before closing these two cases.

## Method

The comparison starts at Rust `173f487f5c79a608865d7c9fc9c0956d915071c7`.
The trial is `beda897596924df721f208acbde3e44b3494c27a`. Build both with
the lockfile. The [driver](qualify.sh) stages native Forest
`b96bfced25b7388e930100693f5549df93375a99` and the input pins listed
in [the package](package.md). The full driver includes both long
histories and can take many hours. For the completed subset use
`replay.py` with the IDs in pairs.csv after staging P11. With both
partial CSVs alongside that subset and the four native WAT files,
`python3 "$pkg/evidence.py" "$work" --prefix` reproduces the fixed
cutoffs. The full campaign commands from the repository root are

```bash
pkg=docs/work-packages/20261221_distributed_hydrology
cargo test --workspace --locked
cargo build --release --locked
cargo test --locked --lib -- equal_mesh nineteen_width return_pulse --nocapture
WEPP_DISTRIBUTED=1 cargo test --locked --test parquet -- pollutant_confluence two_headwaters
bash "$pkg/qualify.sh" "$(mktemp -d)" ../wepp-forest
```

[Replay](replay.py) binds December IDs to one-based data rows in the
[manifest](../../../diagnostics/hillslopes/inventory.csv), including
soil version, KSFlag, management and input checksums. The converter
retains parameter, groundwater, frost, snow and management sidecars.
No hydraulic or erosion parameter overrides. The synthetic CLIGEN test
changes initial saturation and conductivity only in its temporary deck.
H and P identify the pinned H2637 and P11 controls. Both pinned decks have soil 9002, KSFlag 0 and management 98.4.
ID 1637 is watchlist
P45 and 1143 is mdobre-foursquare-fovea P395.

Forest reconstructs the untimed hyetograph with midnight origin.
Supplied clocks take precedence. WINTER keeps the existing generated
start and actual hourly release including gaps. The wave consumes the
local net depth after interception. A release without a positive
storm clock goes directly to soil in equal hourly shares. Storm shape
and resistance are computed in f32 and wave fluxes in f64. The 32 equal
strips use local length and the existing management-dependent Forest
alpha. The source grid is one minute, split at forcing and intake changes
and shortened by the celerity bound. A dry idle interval can skip to the
next source, arrival or soil boundary. No drainage cutoff is used.

Each strip spends its available share of the top two layers' pore
space, accounting for ice. The trial takes no advance credit for
predicted percolation. Each completed hour posts entry and upstream
lateral inflow once, drains the actual column and shares its updated
room across strips. The sign-sensitive Forest redistribution rule
uses cumulative entry to that point. Hour 24 retains evaporation before
drainage. The common column and hourly redistribution are modeling
assumptions. No subhourly redistribution between strips is implied.
Overflow enters at the toe at hour close. It contributes no shear on
the producing OFE, and can reinfiltrate or drive erosion on the next.
Actual direct and return packets stay distinct through intake. Mobile
water mixed in the receiving wave becomes its direct discharge.

## Independent checks

[The ledger](../../../src/continuous/audit.rs) sums layer liquid,
ice and dry-point offsets in f64. It measures accepted packets,
changes in surface and transit inventories, actual soil entry, toe
return, ET and other exits. Soil ET excludes interception exchange.
The hillslope boundary starts at source precipitation, includes pending
forcing, snow, held thaw water, canopy and transit, and ends before
groundwater and channel routing. Deep drainage leaves this boundary.
Winter trace omission is a separate documented exit. The whole-slope
calculation uses no internal runon terms.

Bounds use the unit roundoff and operation counts in the ledger, in
m³. The f64 wave sum allows strip and face operations per step, plus
REAL entry conversion. Capacity and friction evaluation affect the
partition but the same actual withdrawal funds each credit. The layer
bound counts hourly rounded updates and daily ET. The external bound
also allows snow and frost transformations. These are absolute bounds
on conservation, not error estimates for hydrograph timing. HBP PS02
rounds to 10⁻⁹ SI and keeps interval masses. The native hourly writer
admits positive representable volume on both sides of the historical
1 mm threshold. Source-to-channel evidence uses the real HBP parser
and HillDay decoder in [timed rain](../../../tests/timed_rain.rs).

[openWEPP](../../../third_party/openwepp/NOTICE) at
`ce22bcd2248800d7cd254a8ee5e6c3177e09ffb2` supplied the D10B
partial-bin, width, dry-front and 19-OFE test designs and the active
adapter's independent release/receipt comparison. The scratch probe
passed 49 routing and 87 complete module tests including the 49.
The source law, vegetation inputs and absence of runon infiltration
preclude importing that cascade intact. Its prescribed Manning flume
is a separate benchmark. No Stage 2 comparisons were performed.

At constant supply 10⁻⁴ m/s on a 10 × 4 m impermeable plane with
alpha 1, equilibrium toe depth is 0.01 m. The characteristic after
cutoff satisfies x = h^(3/2)/R + 1.5 sqrt(h) t. Integrating h dx gives
the independent storage test. At fixed 320 cells and common steps the
1, 2, 5, 10, 20 and 40 part meshes each exported 0.7629747381210147 m³.
Their peak was 0.003999999999999942 m³/s against the analytical
0.004 m³/s from supply times area.
The per-step checks use committed depths, nonnegative transfer,
actual dt, CFL and transit. Refinement at one OFE gave the following
absolute storage errors.

| Cells | End of supply (m³) | Recession at 7 Tc/6 (m³) |
|---:|---:|---:|
| 40 | 0.00253017 | 0.00277159 |
| 80 | 0.00128498 | 0.00141023 |
| 160 | 0.00064864 | 0.00071240 |
| 320 | 0.00032654 | 0.00035860 |

The two-OFE 12 mm CLIGEN test sent its first packet at 275.671674 s.
The permeable receiver accepted 1.970159817 m³, posted 31.153265 mm
including local rain and closed with zero surface water and export.
A separate rainless input tests complete absorption versus transmission,
including simultaneous direct and return arrivals at midnight.

## Failures found during qualification

- McMinnville road ID 1600, 2001/122 OFE 2, had 0.8 mm of rain.
  Restoring carry after allocation put 0.8124397 mm in interception,
  making net supply −0.012439676 mm. ID 1601 encountered the same
  mechanism on OFE 3. The trial now reapplies canopy priority and
  bounds the residue allocation against available water. No signed
  debit or compensating flux is used.
- P225 ID 973, 2020/014 OFE 5, emitted 7.492380378515803 × 10⁻⁴⁶ m
  in the first hour. Its REAL report rounded to 1.401298464324817 ×
  10⁻⁴⁵ m. Relative precision alone rejected that conversion. The
  reporting check now allows half a subnormal spacing. The carrier
  remains f64. ID 1079 also tripped hourly closure on 2020/014.
- The first WQ staging attempt reused a create-only ledger path.
  Separate control and trial ledgers now preserve both histories.
  Trial CLIGEN runs expose the existing timed columns for dissolved,
  attached and pending mass.
- A separate run of the confluence tests with the selector inherited
  also selected an intentionally invalid daily deck. The trial rejected
  it before the test reached its expected panel error. That negative
  check now unsets the selector explicitly. Both confluence tests pass
  with selected hourly inputs. The replay checks the trial rejection
  separately for each daily, irrigation and contour control.

## Sediment and constituents

A clear 0.4 m³ return pulse at 3,600 s supplied no minerals or local rain
to the [dry receiver](../../../src/continuous/erosion/timed/tests.rs).
With complete infiltration it detached nothing. The impermeable case
reached 70.084 Pa and detached 53.879566 kg. Export was 53.833991 kg,
deposition 0.045575 kg and closing mobile mass zero. Without the pulse
all three were zero. In the separate MR09 mineral test a fully absorbed
0.4 m³ packet carrying 0.4 kg deposited all five classes locally.
These constructed responses test the location and timing of shear.
Their magnitudes have no field calibration.

On Hangman hybrid P181, long wet spells left many sediment sources on
the mesh. Rebuilding an inventory by source for every wave step made
balance checks expensive. The trial now checks the five class stocks
directly at step boundaries and retains every OFE and day tag for
chemistry. Daily exchange, settling and transport still use the
source-resolved loads. An experiment in scratch merged source days
without chemistry. On P395 it changed the printed sediment result
even at fixed water, so it was excluded from the reference.

[Constituent budgets](chemistry.csv) use both three-year, three-OFE
histories, IDs 1617 and 1660. Each model emitted 9,864 species rows
per deck. The script converts local kg/ha to kg, checks the donor and
receiver separately including pending kg and sums only external terms
over the hill. Net external supply includes inputs less removal, tile,
bottom, gas, decay, harvest and grazing. Terminal dissolved, attached
and lateral exports are separate. Closing stock includes suspended and
routed mass. Trial maximum absolute residuals were 5.59 × 10⁻¹⁵ kg
locally, 5.43 × 10⁻²⁰ kg on links and 7.70 × 10⁻¹⁵ kg for the full
hill and history, rounded up. For species 2 on 1617, surface dissolved
export fell from 1.394 to 0.975 g while attached export rose from zero
to 0.561 g. No mass remained in transit at either endpoint.

The additional selected [Parquet tests](../../../tests/parquet.rs)
write plain and tagged passes, route three tributaries through a
confluence and read back channel and outlet records. They compare
each day's tagged sediment with the hillslope contribution in the
channel bed budget, check unchanged carrier files and exercise
different worker counts. The full Cargo gate passed 604 tests with
four external-fixture tests ignored. The locked release build passed.

## What changed on wet days

[Selected dates](events.csv) include the preceding day for each event.
For detail, run both binaries with the staged TOML and append
`--trace Y J` where Y is the **one-based simulation year** and J is
Julian day. Set the selector only on the trial. Compare rows with the
same calendar keys. The following depths are local unless labeled Q.

- **H2637, 1987/044** (1 44). OFE 19 had 34 mm liquid. The first
  arrival at midnight included 35.37350 m³ of return and 0.00139 m³
  direct. It accepted 1,350.28454 m³ over the day and closed with
  35.36808 m³ in transit. Control and trial QOFE were 180.74669 and
  168.47115 mm. The [old FIN jump](investigation.md#replayed-event)
  has no counterpart in the trial. The original probe through this
  date matched the qualified daily CSV through all 836 rows.
- **H2637, 1995/048** (9 48). Forest entered with 47.00 mm snow on
  OFE 19 and reported 131.76 mm liquid. Both Rust runs entered with
  75.160385 mm snow, 911.70605 mm soil water and received 19.66547 mm
  liquid. Their terminal layer inputs, interception, Ks and suction
  agree. Trial net liquid arrived in hours 22–24. It began with
  7.82324 mm retained and 0.18437 mm mobile and accepted 44.50674 mm
  against the control's 61.97465 mm runon. Terminal Q was 83.82259,
  4.8408866 and 3.6728764 mm respectively. The Forest gap already
  involves different winter forcing and stocks upstream of routing.
- **H2637, 1996/037** (10 37). Forest began with 104.50 mm snow
  and reported 205.14 mm liquid. Both Rust runs began with 167.72685 mm
  snow and reported 188.59064 mm liquid. Q was 161.1072, 151.79758
  and 151.24405 mm. Trial QOFE was 2,873.637 mm on the nineteenth
  equal-area element. Dividing by 19 recovers the whole-hill depth.
- **P11, 2014/290** (15 290). OFE 2 absorbed the entire pulse in
  all three models. Runon was 1.139633, 1.0820209 and 1.065745 mm.
  Trial acceptance was 0.129680 m³ starting at 3,836.719 s.
  Capture was 1.047040 mm and reinfiltration 0.018705 mm. Both
  are included in entry. On 2012/075, the native dry outlet coincides
  with only 65.80 mm of liquid against 83.60 mm in Rust.
- **P395, 2025/352** (6 352). Both Rust histories delivered 133.1 mm
  rain. Entering OFE 5 soil water was 700.17664 and 695.498 mm and
  rill width 0.16997 and 0.15757 m. Q increased from 100.91792 to
  106.69497 mm and peak from 19.706532 to 20.012457 mm/h. Delivery
  fell from 1,886.222 to 1,742.780 kg/m. Control hour 2 included
  66.20216 mm return in 98.53265 mm outflow. The trial had no local
  return that day. Its hour 2 received 494.123 m³, discharged
  606.247 m³ and detached 33,338 kg in rills. Maximum strip shear
  reached 16.24 Pa against 3.5247 Pa critical. Large erosion persists
  with direct surface flow. The [prior Kr sensitivity](../20261214_hourly_event/package.md#sediment-transfer-and-the-large-p395-response)
  and differing antecedent states preclude attributing the change
  to toe return alone.

### Additional archive traces

These four full-history traces produced the same CSVs as the ordinary
runs. The unequal opening states matter when interpreting the changes.

| ID and trace | OFE | Observation |
|---|---:|---|
| 459, 2009/001 (10 1) | 1 | Both released 137.017 mm rain plus melt. Control outflow was 1.5022 mm return. Trial net supply of 136.6563 mm split into 95.9356 mm entry and 40.7207 mm direct outflow, starting in hour 4 as available room fell. Lateral flow dropped from 83.0143 to 48.5272 mm. |
| 485, 2011/105 (12 105) | 1 | The control peak of 27.1146 mm/h in hour 1 was return. Trial peak was 5.8017 mm/h in hour 2. Of 38.6389 mm net input, retention rose by 21.9918 mm from 9.1017 mm, 6.5377 mm entered soil and 10.1093 mm left directly. Another 2.3479 mm returned at hour 24. |
| 1631, 2005/003 (26 3) | 14 | Entering soil water changed from 400.227 to 377.530 mm. Local receipt rose from 1,368.984 to 1,555.782 mm. The trial accepted 4,669.235 m³, admitted 44.739 mm to soil and discharged 1,674.176 mm locally, equivalent to 119.584 mm Q. |
| 1143, 2025/074 (6 74) | 5 | Both entered with 841.8834 mm of soil water. The control's entire 363.7104 mm outlet was return. Trial return was 1.9810 mm of 352.0791 mm outflow. Initial mobile water was 1.162 mm plus midnight arrivals, including 13.282 m³ of return. Delivery fell from 891.4364 to 660.4040 kg/m. |
