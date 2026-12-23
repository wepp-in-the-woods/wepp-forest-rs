# Hillslope diagnostic archive

[Inventory](inventory.csv) lists 1,678 run controls. Use the `run` path as
the identifier. A number such as P1 is local to a project or experiment.
`sets` records overlapping uses. The archive includes deliberate rejection
probes and hillslopes whose Forest passes supplied watershed comparisons.
A listing implies neither successful execution nor agreement.
Append new entries to preserve the row numbers used in historical studies.

[Two malformed decks must fail in both models](../../docs/work-packages/20261213_hillslope_support/package.md#expected-input-failures).
Keep the duplicate P26 slope position and the P5 NaN dew points intact.
Exclude partial outputs from hydrology totals.

## Compare hourly and five-minute runoff and erosion

From the repository root, pass an archived control directly to the
[subhourly diagnostic](../../docs/subhourly.md). It stages and converts the
deck in scratch. Use one rainfed OFE with hourly balance. For breakpoint
CLIGEN use the [routed example](../../docs/subhourly.md#observe-a-breakpoint-storm)
to compare the same outlet wave at two reporting intervals.

```sh
python3 tools/subhourly.py diagnostics/hillslopes/disturbed/p4-one-year/p4.run --minutes 5 -o "$(mktemp -d)/p4"
```

Read the paired daily peaks and sediment exports in `comparison.csv` under
the printed path. For the complete century use `disturbed/p4/p4.run` under
this archive. Only the hourly model advances overnight.

## Replay in scratch

From the repository root, verify the archive and stage a copy. Native WEPP
can write files in its working directory. Keep the archive read-only.
The [Blackwood MOFE cases](../../docs/work-packages/20261222_s7_wave1/blackwood.md)
already have Rust TOML controls. Stage these directly and skip conversion.

```sh
python3 tools/stage_hillslope.py
cargo build --release --locked
work=$(mktemp -d)
bin=$PWD/target/release/wepp-forest-rs
deck=cloud/fr/fractious-injustice/wepp/runs/p143.run
python3 tools/stage_hillslope.py "$deck" "$work/rust"
python3 tools/stage_hillslope.py "$deck" "$work/forest"
python3 tools/convert_run.py "$work/rust/runs/p143.run"
"$bin" run "$work/rust/runs/p143.run.toml" > "$work/rust/daily.csv"
(cd "$work/forest/runs" && "$NATIVE" < p143.run > ../log)
```

Set `NATIVE` to the absolute path of the desired Forest hillslope executable.
For Rust, add the active `wq_config` to the converted run file.

```sh
python3 tools/stage_hillslope.py wq/multi/p11.run "$work/wq"
deck="$work/wq/runs/p11.run"
python3 tools/convert_run.py "$deck"
cat >> "$deck.toml" <<'TOML'
[water_quality]
config = "p11.wq"
budget = "../ledger.csv"
TOML
"$bin" run "$deck.toml" > "$work/wq/daily.csv"
```

A blank configuration means chemistry off. Some projects retain older
chemistry files. An empty `wepp_ui.txt` still selects hourly balance.
Preserve both absence and zero-length files. `first_year` is the CLIGEN
start year (often synthetic year 1), `years` comes from the control,
`ofes` from the slope and `ksflag` from the soil.

## Provenance

The source column identifies the project, fixture, archive or work package.
Numbered work packages refer to this repository or the named upstream
repository. Paths such as `/wc1` identify the original collection site.
All inputs needed for staging are here.

* **cloud** contains 1,460 hillslopes from 33 WEPPcloud projects. The 23
  local cases match the manifests in `tools/replay_local.py`. The lost
  incorporate-cerebrum P1 was recovered from the earlier arcane-p1 Forest
  replay copy. Fractious, Subtle and Palouse supplied 185 paired passes.
  The 11 watershed validation projects used 1,289 shared Forest passes.
  [Networks](networks.csv) identifies the full project inputs and replay
  drivers. Preserve their staging steps for output names and channel edits.
  WB34 supplied three pond cases. Two format probes exercise single-input
  and RAP projects. Graceful-ratification supplied four 46-year
  MOFE histories for the distributed sediment checks. The [H352 case](../../docs/work-packages/20261222_s7_wave1/blackwood11.md)
  from the 11-OFE build has its own `mofe11` directory because the shared
  PMET inputs changed.
* **hangman** preserves the December hybrid P181 trace. The 19-OFE
  reconstruction uses mdobre-undimmed-cellulite terrain, soil and weather
  with agricultural management from P1308, P1419 and P1513.
* **forest**, **m4**, **roads**, **pond** and **watchlist** include pinned
  source fixtures, numbered M4 substitutions, the McMinnville accounting
  archive and the one-year culvert case. All 36 entries of Forest
  `bebedaa5`'s hillslope watchlist are represented across directories,
  including the chemistry overlays staged by its watchlist driver.
* **disturbed** holds McKenzie P4, P59 and P60 and two one-year reductions.
  **forest2006** uses Grand Lake P23 with the 32 WEPPpy soil substitutions
  and two restrictive-layer controls. **palouse** holds rotations 223,
  225 and 227. **agriculture** uses the 25 archived management substitutions
  on the 223 donor. **management** preserves named treatment pairs,
  grazing histories and release-audit probes including irrigation files.
* **wq** follows `tools/replay_wq.py --washington`, including three
  Washington archive decks. **cook** contains stock and coupled chemistry
  treatments. **tile** includes the seven hydraulic replay cases and the
  daily/hourly B2 geometry and soil sensitivity inputs.

The unit of capture is the staged file set. Repeated runs, temporary
instrumentation, in-memory substitutions and alternative runtime flags
are not separate hillslopes. In cloud directories each case uses its
`pN.*` files and all unnumbered sidecars. Elsewhere the whole directory
travels together. SHA-256 covers the sorted `sha256sum` records for those
files using bare filenames and LF endings. Network hashes include every
file in the runs directory, including `pw0.*`.
