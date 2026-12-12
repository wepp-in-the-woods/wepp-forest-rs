# Older residue uses the newest crop’s decomposition constant

**Confirmed in native Forest.** In the conventional-tillage corn, soybean, wheat and four-year alfalfa rotation, the first failing flat rill-residue update occurs on OFE 1, calendar year 1, Julian day 106. DECOMP tracks bromegrass in slot 2. The management deck assigns that crop an above-ground decomposition constant of 0.009. Slot 1 holds alfalfa with a constant of 0.015. DECOMP selects the slot 1 constant before entering the loop over residue types.

With fixed environmental forcing, each identified crop’s flat residue must decay according to its own above-ground decomposition constant. Forest defines ORATEA by plant type in src/cdecvar1.inc. DECOMP documents the exponential update for flat residues, including the fertility and particle-size factors. The probe reads the stored rill stock after the production update and its lower bound. It computes the expected stock from the entering stock, the slot’s crop identity and the same forcing.

| Quantity | Year 1, day 106 |
| --- | ---: |
| Entering bromegrass rill residue (kg/m²) | 0.00570892636 |
| Flat residue environmental index | 0.401634723 |
| Fertility and particle-size factors | 1.0 each |
| Forest stored residue (kg/m²) | 0.00567463599 |
| Expected bromegrass residue (kg/m²) | 0.00568832736 |

## Reproduction

Forest revision `1ba274c283e06c269f77e8e11e4a73c3394f9751`. Rust revision `f40f1b88164e001cc9f8653adfd1f0bebc10a5ab`. Run from the Rust checkout with a sibling Forest clone and the agricultural replay archive available. The staged 7778 soil, original sidecars and hourly balance setting match the agricultural corpus. The run starts on day one. The diagnostic checks every identified flat rill cohort and stops with code 41 at the first difference exceeding four single-precision epsilons scaled to the mass.

~~~sh
scratch=$(mktemp -d)
probe="$PWD/docs/work-packages/20261211_mixed_residue_decay/trace.patch"
git -C ../wepp-forest archive 1ba274c28 src fpm-src | tar -x -C "$scratch"
(cd "$scratch" && patch -p1 < "$probe")
make -C "$scratch/src" -j4 wepp_hill
cargo build --release --locked
python3 docs/work-packages/20261211_agricultural_management/replay.py "$scratch/decks" --check-harvest
runs="$scratch/decks/corn,soybean,wheat,alfalfa(4yrs)- conv till/runs"
(cd "$runs" && "$scratch/src/wepp_hill" < p2.run)
~~~

## Whole-deck context and Rust review

Across 2,556 daily rows the seven-year runoff totals were 154.81728211 mm in Forest and 162.0567515 mm in Rust. The largest daily difference occurred on OFE 1, year 7, Julian day 317, at 1.063112 mm and 6.964184 mm respectively. Forest WAT reports runoff with seven fractional digits in scientific notation. These comparisons motivated the trace. The runoff impact attributable to residue decay requires a parent-to-corrected replay.

Rust’s ResidueCover::decay in src/continuous/plant.rs likewise uses one surface rate across cohorts. Adding residue can replace that rate while older residue remains. The native reproducer establishes the flat rill-stock defect. Buried residue and dead roots have separate stocks and need their own checks during repair.

**Next action.** Await authorization for this Forest repair. Preserve the day-106 regression, verify crop-specific rates across mixed stocks, review Rust on identical operands, and measure the corrected deck against its parent.
