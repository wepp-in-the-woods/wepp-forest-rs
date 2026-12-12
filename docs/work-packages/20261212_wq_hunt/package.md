# Hillslope WQ inventory hunt

Halted on a confirmed Forest defect. Rust `7da5f744d9688ae1cb847d820bd7b25fbcaaab10`, Forest `48e50aa5b3c6bd3d17d820ca565e981163bf1a7a`, published WEPP-WQ `f2a99bf7906db066763f27a8f0bbb65ce84750c3` with the ordered Forest patches and replacement reader. No model edits.

## First failing boundary

Grand Lake control, V9003, hourly UI, stock rate 0.8, OFE 1, January 1, 2005 (Julian 1), species 3 (pesticide ID 1). The opening inventory must equal foliage plus the sum of the declared layer inventories, regardless of density or thickness. Forest's `docs/specs/source/palouse-wq-host.md` lines 63–65 distinguishes pesticide inventories from N/P concentrations.

`src/wepp_wq/readSoilChemicalInputFile.f90:73` assigns soil_kg_ha to sol_pst. Assembled `SRC/initializeSoilChemistry.f90:55–59` then multiplies it by dry bulk density (Mg/m³) times thickness (mm) divided by 100. This converts a concentration to mass a second time for an input already in kg/ha. The 200 mm bottom layer at 1.505661 Mg/m³ makes a unit inventory approximately 3.011322. Rust `src/continuous/wq/mod.rs` in Simulation::add takes the inventory directly. This difference is present before any daily reaction, export or application. A ledger closing against its own opening cannot detect the error.

| Identical soil inputs, surface first | Foliage | Expected and Rust opening | Forest opening | Forest / Rust first-day decay | Forest / Rust 1,095-day decay |
|---|---:|---:|---:|---:|---:|
| [1, 1, 1] | 1 | 4 | 7.013629675 | 3.506298602 / 2 | 7.976807308 / 4.983598486 |
| [1, 0, 0] | 0 | 1 | 1.501153469 | 0.750466228 / 0.5 | 2.500791573 / 1.999817396 |
| [0, 0, 1] | 0 | 1 | 3.011322737 | 1.505439758 / 0.5 | 3.977056453 / 1.986035817 |
| [0, 0, 0] | 1 | 1 | 1 | 0.499926388 / 0.5 | 2 / 2 |

All figures are kg active ingredient/ha. Both ledgers print 17 significant digits. The largest control daily decay gap was 1.506298602 on day one. The later 1 kg/ha spray remains on 2007 day 59 in all histories. Decay totals include subsequent differences in kinetics and transport. See the [full control comparison](../20261212_wq/comparison.csv). The control opening and decay totals reproduced at this revision.

## Reproduce

Run the [pinned build and replay](../20261212_wq/package.md#reproduce) from the Rust root. Then use the same work directory and binaries for the isolated bottom-layer case.

```sh
set -euo pipefail
root=$PWD
for model in Forest Rust; do
  mkdir -p "$work/$model/output"
  cp -r "$work/results/control/runs" "$work/$model/runs"
  (
    cd "$work/$model/runs"
    sed -i 's/^foliage_kg_ha = 1$/foliage_kg_ha = 0/;s/^soil_kg_ha = .*/soil_kg_ha = [0, 0, 1]/' p1.chm
    export WEPP_WQ_CONFIG="$PWD/p1.wq" WEPP_WQ_BUDGET_FILE="$PWD/../ledger.csv"
    if [ "$model" = Forest ]; then
      "$work/bin/wepp_hill" <p1.run >../native.log
      grep 'COMPLETED HILLSLOPE SIMULATION SUCCESSFULLY' ../native.log
    else
      "$root/target/release/wepp-forest-rs" run p1.run >../daily.csv
    fi
    python3 - <<'PY'
import csv, math
with open('../ledger.csv') as stream:
    rows = [r for r in csv.DictReader(stream) if int(r['species']) == 3]
assert len(rows) == 1095
print(rows[0]['opening'], rows[0]['decay'], math.fsum(float(r['decay']) for r in rows))
PY
  )
done
```

Next action requires authorization to patch Forest. Preserve the N/P concentration conversions, verify the soil and foliage cases independently and replay the control. Resume snow deposition, residue, uptake and transport investigations after the stop is lifted.
