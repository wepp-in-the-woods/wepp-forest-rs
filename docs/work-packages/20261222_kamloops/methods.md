# Reproduce the Kamloops check

Use model `553fc40e7f35599fcc0ec1cb004ed4b60a1e8766`, matching examples
and tools, the [project Python with PyArrow](../../python.md) and
a populated Cargo cache. The original scratch directory was
`/home/workdir/kamloops-4C68BpsE`. Run manually from the repository root.

```sh
set -e
s=docs/work-packages/20261222_kamloops
p=.venv/bin/python
w=$(mktemp -d)
echo "$w"
cargo build --release --locked
"$p" -B "$s/run.py" "$w"
"$p" -B "$s/observe.py" "$w"
"$p" -B "$s/audit.py" "$w"
for table in balances comparison events routing sources substrate; do
    cmp "$s/$table.csv" "$w/$table.csv"
done
cargo test --locked --bin wepp-forest-rs channel
cargo test --locked --test reporting --test parquet
cargo test --locked --test timed_rain --test run_files distributed_
```

The 89 channel, 16 Parquet, three reporting and three distributed
hydrology tests passed. A second staging and complete clean replay reproduced
all files in each of the three output directories. The manual network replay
stays outside CI.

## Controls

[Stage and run](run.py) copies `/wc1/runs/ed/edde-ca-20261014/wepp/runs`
to scratch. The 265 hillslope files match the [earlier manifest](../20261212_watershed_validation/networks.csv).
Pin the original watershed inputs and sidecars too. All hills are rainfed,
one OFE, 98.4 management, 7778 soil and KSFlag 0. Channel soil uses
KSFlag 1 and the original management. Preserve the hourly marker, PM
inputs and groundwater coefficients. No ponds, irrigation, snow sidecar
or imposed parameter changes. Use the single year requested in the
control even though the CLIGEN files contain more years.

Translate the legacy pass list with the prior binary-control adapter
and [run-file converter](../../../tools/convert_run.py). Preserve
topology, widths, slopes, original weather files, outlet 74 and
600 s routing. Add the three channel diagnostics, annual sediment tracing
at zero threshold and standalone TotalWatSed3. Select distributed
hydrology in every hillslope TOML. Compare to a separate generation
omitting that key. Time measurements are outside this check.

## Transfers and reports

[Observe](observe.py) reuses the confluence probe builder in an isolated
archive and expands only the reporting list to every channel. The
[interval check](check.rs) observes water before exchange and R3 loads
before mixing. Reconstruct the two side contributions and head inflow
from HBP volumes and interval shares. Add lateral and eligible groundwater
uniformly. Use both endpoints of each parent hydrograph. Check each
incoming class and origin at the matching slot, including the side
component. Require exact equality after the production precision
conversions. Compare water release plus storage to available supply within
four binary64 epsilons of that supply.

[Audit](audit.py) compares unchanged watershed products byte for byte
and filters expanded reports to the original elements before comparison.
Check 19,398 pass records, 7,686 reach-days, 52,704 outlet intervals,
annual LOSS, traced delivery and gross bed turnover. [Source totals](sources.csv)
include residual stocks by origin. [Substrate](substrate.csv) uses the
original footprint and erodible depth at 96 lb/ft³. The largest fresh
withdrawal was 2,393 kg. Even the smallest reserve exceeded 30 million kg.

[Daily routing](routing.csv) uses integrated interval volumes. The EBE
and LOSS comparison uses reported daily volumes rounded to binary32.
Their annual total exceeds the interval sum by 0.00468 m³. Use pass
groundwater for admission. [TotalWatSed3](../../run-files/v1/reporting.md#groundwater-and-dates)
has its own day-one reservoir convention. Its Streamflow column is a
hillslope summary. Check the physical PASS components and delivered
classes separately.

## Conservation

Use [the campaign scale](../../requirements/distributed-hydrology-performance.md#conservation)
on nonoverlapping seven-day windows from day one, the final two days
and the whole year. The table records inclusive day numbers. Exclude
internal tributary transfers from network inputs and outputs. For water,
add positive local exchange to the passes. Count actual withdrawals and
integrated outlet volume as outputs. For sediment, add fresh detachment
and loose pickup to local hill deliveries. Count deposition and outlet
export as outputs. Subtract the change in water or suspension. Check the
loose bed change separately for both origins and each class.

The water rounding allowance uses four binary32 epsilons times inputs
plus the internal water volume subject to endpoint summation. The
sediment allowance uses four binary64 epsilons per daily slot times
accumulated fluxes and endpoint stocks. Report actual residuals against
10⁻⁷ independently. These channel checks start at the pass boundary.
They do not independently recompute the entire soil water budget.
