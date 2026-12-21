# Distributed upwind qualification

The run selector is `WEPP_DISTRIBUTED=1` on continuous hourly hillslopes.
Unset it for the original model. The executable identifies the selected
path on stderr. Daily balance, fixed or depletion irrigation, furrow
routing and contour retry remain controls. Selection rejects those
combinations before simulation. The trial uses the same deck schema and
pass versions. No deployment or production default changed.

## Method

The comparison starts at Rust `173f487f5c79a608865d7c9fc9c0956d915071c7`.
The trial is `beda897596924df721f208acbde3e44b3494c27a`. Build both with
the lockfile. The [driver](qualify.sh) stages native Forest
`b96bfced25b7388e930100693f5549df93375a99` and the input pins listed
in [the package](package.md). From the repository root run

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
