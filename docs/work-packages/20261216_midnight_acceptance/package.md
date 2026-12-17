# Midnight rollover · Final integration and acceptance

**Ready for protected-main review · 16 December 2026** · [Campaign](../20261216_midnight_rollover/package.md) · [MR-15–18](../../requirements/midnight-rollover.md#protect-existing-corrections) · [Board](../../../ROADMAP.md)

[Independent review against 1.0.0](../20261216_midnight_review/package.md) · [Four comparison plots](../20261216_midnight_review/midnight-rollover.pdf)

**Decision** — The supported rollover cases pass at
[`e8b25b59ecc4d9e4b4cea6cbe5711063348232ea`](https://github.com/wepp-in-the-woods/wepp-forest-rs/commit/e8b25b59ecc4d9e4b4cea6cbe5711063348232ea).
The campaign contains the designated source and current main. The
[history review](#integrated-histories) found no new integration
difference or demonstrated Rust regression. The [two native parity
failures](#external-fixtures) also occur on earlier Rust builds.
Review the [furrow sensitivity](#matched-furrow-experiments) before
interpreting predicted erosion. The next action is protected-branch
review. No merge, release qualification or native change was made.

## Establish the baseline

| Reference on 16 December | Role |
| --- | --- |
| `39b3030c1f3be1fa93aaeed47aae4c4b921bcbb1` | Campaign code and verified downstream handoff before this package |
| `46e594ba30159b6380dfb17a0430f26ba53ac5c8` | Remote main, including the Grand Lake fix, already in the campaign |
| `122577e229dd88acdc4f02e86d008949a79e5936` | [Tested 1.0.0 candidate source](../20261215_release_builds/package.md), already in the campaign |
| `8f6832b600089b1ef973796433a1f9b40bd965a8` | Remote build/1.0.0 tip, three documentation commits beyond the common ancestor `9a9733e` |

At scaffolding there was no 1.0.0 tag or GitHub release. The candidate
and build tip have identical model sources. The build branch removed
the scientific draft while retaining links to it. A merge preview
reported a conflict in ROADMAP.md. Neither a branch tip nor the Cargo
version establishes which revision will ship.

```bash
git fetch origin --tags
git ls-remote --symref origin HEAD refs/heads/main refs/heads/build/1.0.0 refs/heads/midnight-rollover
gh release list --limit 10
git log --oneline HEAD..origin/main
git log --oneline HEAD..origin/build/1.0.0
git diff --name-status HEAD...origin/build/1.0.0
git merge-tree --write-tree --name-only HEAD origin/build/1.0.0
```

The last command previews the merge without changing the working tree.
Exit 1 indicates conflicts. Refresh these observations against current
refs. Identify the final source from the release record or an explicit
owner designation and link the evidence. Distinguish the built source
from follow-up documentation. If the final source is still undecided,
complete the independent checks, record the missing decision and keep
final integration open. Leave the release checkout and its drafts alone.

## Reproduce the controls

Run from the Rust campaign root in Bash with the archived decks and
PyArrow available. Save the pre-integration executable before changing
the branch. Use a new directory for each run.

```bash
set -o pipefail
pkg=docs/work-packages/20261216_midnight_acceptance
work=$(mktemp -d)
export PYTHON=/workdir/wepppy/.venv/bin/python
cargo fmt --all -- --check
bash "$pkg/checks.sh" "$work/pre" 2>&1 | tee "$work/pre.log"

build_reference() (
    set -eu
    mkdir "$2"
    git rev-parse "$1^{commit}" > "$2/revision"
    git archive "$(cat "$2/revision")" | tar -x -C "$2"
    cd "$2"
    cargo build --release --locked --target-dir target
)
build_reference 122577e229dd88acdc4f02e86d008949a79e5936 "$work/candidate"
bash "$pkg/compare.sh" "$work/candidate/target/release/wepp-forest-rs" "$work/trial"
diff -u "$pkg/candidate-histories.csv" "$work/trial/histories.csv"
diff -u "$pkg/candidate-irrigation.csv" "$work/trial/p2/comparisons.csv"
```

[checks.sh](checks.sh) saves the source, status, toolchain, full test log,
20 named passing tests, release executable and winter, pass and channel
replays. [compare.sh](compare.sh) compares the supplied executable with
the current release build. It retains both histories, binary hashes,
25 byte comparisons in `files.csv`, HBP versions, daily extrema and
period summaries. It also audits all 18 P2 histories, including class
balances and pass readback. A successful run collects differences.
Review them before declaring parity.

## Candidate evidence

These observations compare `122577e` to `39b3030` on Linux x86-64 with
Rust 1.92.0. Preserve the two tables as historical evidence. The
workspace passed 534 tests with four external-fixture checks ignored.
All 20 named regressions ran. Winter, reach inlet and Grand Lake onset
checks passed. Grand Lake first exported sediment on day 59 at 23:50,
with zero through 23:30 and annual water residual +0.000059 m³.
A repeat reproduced both candidate tables exactly. With the same
campaign executable on both sides, all 25 files matched byte for byte
and all 141 history and 92 irrigation summary rows showed zero change.

All 25 files differed over 25,567 OFE-days. Four hourly passes changed
from 2.1 to 2.2. The daily single-input pass stayed at 2.0. Earlier
byte-identical results used a recent campaign parent. Compare [dated
changes](candidate-histories.csv) with [MR-02](../20261216_mr02_winter/package.md#complete-histories)
and [MR-05–06](../20261216_mr05_mr06_pass/package.md#five-histories).
Six outlet rows changed relative to the MR-02 comparison table.

| History | Period surface volume, candidate → campaign (m³) | Period sediment, candidate → campaign (kg) |
| --- | ---: | ---: |
| McCall | 178178.2281 → 178195.3202 | 0 → 0 |
| McMinnville road | 10037.14615 → 10106.15169 | 1656.166144 → 1414.450517 |
| Single input | 13.34816528 → 13.14506704 | 0 → 0 |
| Conservation rotation | 16717.847 → 17975.40131 | 0 → 48.74676002 |
| Sprinkler | 730.68945 → 392.86368 | 0 → 0 |

The [history reader](../20261216_mr02_winter/histories.py) pairs OFE,
calendar year and Julian day. It sums fluxes in binary64, reports closing
stocks and maximum peaks, and prints ten significant digits. Inspect
the raw files for first differences in element, outlet and pass reports.
Trace McCall 1/17 and rotation 6/41 from the preceding forcing and stocks.
Record units, precision, largest daily difference and both period totals.
Do not sum connected OFE exports as watershed delivery.

### Furrow review

The [P2 table](candidate-irrigation.csv) compares nine schedules in each
balance mode. Early and late hourly export increased from 19.039405 to
112.165695 and from 20.237666 to 111.907556 kg/m, respectively. Both
histories first differ on day 49, when precipitation changes from 2.4
to 1.6000001 mm. Irrigation starts on day 150. The late tail supplies
4.4125977 and 1.7712855 mm on days 150 and 151.

Separate the effect of entering soil state from the [MR-03 transport
change](../20261216_mr03_mr04_irrigation/package.md#sediment-sensitivity).
Check advance, arrival, recession, deposition and five-class carry on
matched forcing. Review the 60, 30 and 15 s results and the toe-discharge
sensitivity. Repeat any affected experiments in scratch. Explain the
change from the earlier 112.141064 and 111.875623 kg/m results.
Record whether evidence warrants a correction or a disclosed limitation.
Keep [field validation](../../backlog/20261216-furrow-sediment-validation.md)
open without paired observations. Conservation alone cannot establish
absolute yield. Do not tune transport to match earlier output.

## Acceptance decisions

| Scope | Evidence required at the integrated revision |
| --- | --- |
| MR-15 | [MC4](../../../src/channel_confluence_tests.rs) preserves late flow, the shared endpoint, half-interval volume and peak tie order. Verify both inlet clocks and [Grand Lake](../20261216_mr10_mr12_channel/package.md#full-histories-and-limits) over complete years. |
| MR-16 | [Tributaries](../../../src/channel_interval.rs) preserve class and arrival order. Check bed, suspension, dry-front settling and subsequent release by source through confluence and drought. |
| MR-17 | Repeat McCall single release, P114 shallow thaw, early shutdown and first-hour residual ice. Check opening and closing stocks and the [winter controls](../20261216_mr02_winter/package.md#physical-checks). |
| MR-18 | Retain [pond library](../../../src/impoundment.rs) cutoff, accepted discharge, midnight losses and suspended class handoff. State the library-only limit. If executable pond routing becomes available, add a late-inflow deck with water and sediment closure. |
| MR-01–14 and MR-19 | Preserve [event acceptance](../20261216_mr19_event_state/package.md#acceptance-review), invalid breakpoint rejection and [reporting checks](../20261216_mr14_reporting/package.md#verification-commands). Use the original MR-14 parent for its defect reproducer. Recheck dated stocks, chemical links, dry days and terminal inventories. |
| HBP | Repeat the [ten-file comparison](../20261216_wepppyo3_hbp22/package.md#verified-reader) with the integrated producer and a scratch build from wepppyo3 `4a38afac97ee30eb520f355d636bd4a6e5840442`. Check 10,590 rows through both APIs. Keep the packaged py312 refresh as a separate release dependency. |

Record each result here with commits, commands, skipped checks and
residuals. Review the ignored agricultural and tile fixtures against
[known tile discrepancies](../20261216_mr05_mr06_pass/package.md#tile-histories).
Investigate failures against the parent. Correct demonstrated Rust
regressions with focused tests and independent balances. Keep native
Forest unchanged. Carry remaining uncertainties into the appropriate
package, user guide or backlog with their effect on merge readiness.

## Integration and handoff

1. Verify ancestry of the confirmed source and current main with
   `git merge-base --is-ancestor`. Integrate missing changes on the
   campaign branch through normal merges. Review conflicts individually,
   including removed draft references, release history and roadmap rules.
   Preserve issued records and keep the campaign board during testing.
2. Build the confirmed source with `build_reference` above. Run
   `checks.sh` again into `$work/post`. Run `compare.sh` twice in new
   directories, first with the confirmed baseline executable and then
   with `$work/pre/model`. Explain every new difference against the
   pre-integration run separately from the cumulative campaign changes.
   Repeat affected controls after fixes and retain evidence by revision.
3. Update the requirements, index and campaign. State ready or blocked
   and list the open decisions. Once ready, transfer remaining actions,
   restore the blank board from current main and verify that ROADMAP.md
   matches the main template. Run `git diff --cached --check` and
   `markdown-doc lint --staged`. Commit and push to `midnight-rollover`
   and verify the remote SHA. Hand off the tested revision and review
   summary for the protected-main pull request.

The package ends at merge readiness. Keep 1.1.0 qualification under the
[release checklist](../../release-checklist.md) after campaign merge.
Leave versioning, release artifacts, publication and deployment unchanged.

## Source decision and integration

On 16 December the repository owner designated
[`122577e229dd88acdc4f02e86d008949a79e5936`](https://github.com/wepp-in-the-woods/wepp-forest-rs/commit/122577e229dd88acdc4f02e86d008949a79e5936)
as the authoritative 1.0.0 source for campaign integration and acceptance.
The [build record](../20261215_release_builds/package.md) identifies the
same source. The designation covers this comparison only. The remote
checks above returned the listed main and build references, no release
or tag and campaign `e8b25b5`. Both ancestry checks returned 0.
The campaign already includes the Grand Lake change via `7228334`.

```bash
git merge-base --is-ancestor 122577e229dd88acdc4f02e86d008949a79e5936 HEAD
git merge-base --is-ancestor 46e594ba30159b6380dfb17a0430f26ba53ac5c8 HEAD
git diff --exit-code 122577e 8f6832b -- src third_party Cargo.toml Cargo.lock
git diff --exit-code 39b3030 e8b25b5 -- src tests Cargo.toml Cargo.lock
```

The build-tip preview conflicted only on the roadmap. Its three unique
documentation commits were reviewed separately and excluded from source
integration. No merge commit was needed.

| Build change | Disposition |
| --- | --- |
| [cfaa948](https://github.com/wepp-in-the-woods/wepp-forest-rs/commit/cfaa948fa679a78e0da252a66bcb2a88853bf93d) | Keep the candidate review board on its branch. Restore main's rules and template here. |
| [e253a39](https://github.com/wepp-in-the-woods/wepp-forest-rs/commit/e253a391c8a272fab71817bf7120f2d344f22995) | The introduction describes 6.98 mm of barley runoff reclassified without changing daily totals. `irrigation_is_local_to_the_runoff_day` passes. Leave the draft 0.2 narrative and links with its author. |
| [8f6832b](https://github.com/wepp-in-the-woods/wepp-forest-rs/commit/8f6832b600089b1ef973796433a1f9b40bd965a8) | Removal of eight draft files leaves references on that branch in the ledger, build package, notes and board. Preserve the campaign's existing draft and records. The release owner must reconcile those references if using that tip. |

### Repeat verification

From the [preparation commands](#reproduce-the-controls), continue in
the same shell. The locked workspace passed **534 tests** twice with
four ignored each time. Both runs passed all 20 named protections and
the winter, inlet and routing replays. Formatting passed. The statuses
were clean. On x86-64 Linux with Rust 1.92.0 the SHA-256 of each campaign
executable was `b29cda8bd31f11b6f39e1f7334ab1c493eb15f0971bf90a1c342dad77e31912e`.
The local baseline build gave `f89495e30465649ad3cc56807ed13ab2eb687f46d91ac38c65bb0c1466dcdae1`.

```bash
bash "$pkg/checks.sh" "$work/post" 2>&1 | tee "$work/post.log"
cmp "$work/pre/model" "$work/post/model"
cmp "$work/pre/protections.txt" "$work/post/protections.txt"
bash "$pkg/compare.sh" "$work/candidate/target/release/wepp-forest-rs" "$work/base"
bash "$pkg/compare.sh" "$work/pre/model" "$work/self"
for run in trial base; do
    cmp "$pkg/candidate-histories.csv" "$work/$run/histories.csv"
    cmp "$pkg/candidate-irrigation.csv" "$work/$run/p2/comparisons.csv"
done
cargo test --locked --test timed_rain --test breakpoint
cargo test --locked --lib mr09_ -- --nocapture
p=docs/work-packages
bash "$p/20261216_mr19_event_state/check-brkpt.sh" /workdir/wepp-forest
bash "$p/20261216_mr09_sediment/check-transport.sh" /workdir/wepp-forest
bash "$p/20261216_mr03_mr04_irrigation/check-irrigation.sh" /workdir/wepp-forest
```

Both historical CSVs reproduced exactly before and after confirmation.
With the saved campaign executable as reference all 25 files and 18
P2 daily CSVs matched byte for byte. All 141 and 92 summary rows had
no first change and zero gap. The original MR-14 parent also matched
all 25 ordinary files. Its failing connected case is covered below.

## Integrated histories

Run [the reader preparation](../20261216_wepppyo3_hbp22/package.md#verified-reader)
to produce `$work/fixtures/reference`. Use
`python3 -B "$pkg/views.py" "$work/base/five" "$work/fixtures/reference"`.
[views.py](views.py) joins the union of sparse event dates and distinguishes
calendar rows from padding. Each cell below gives the first changed
calendar year/day and one changed value, baseline → campaign. Element
entries use OFE 1. The outlet is the sparse hillslope report. Boundary
and decoded pass first differ on the same date.

| History | Element | Outlet runoff (mm) | Boundary and HBP (m³) |
| --- | --- | --- | --- |
| McCall | 1/32 SWE 234.2876 → 234.28761 mm | 2/97 17.900436 → 17.900404 | 1/122 lateral 1176.9574 → 1176.963 |
| Road | 2000/14 lateral 12.664897 → 12.664709 mm | 2000/14 1.8160977 → 2.0576494 | 2000/12 lateral 22.814013 → 22.012396 |
| Single input | 2020/15 SWE 179.53015 → 163.70322 mm | 2020/23 10.209434 → 5.745884 | 2020/22 lateral 2.1295738 → 0 |
| Rotation | 1/60 lateral 0.42286956 → 0.4228577 mm | 1/347 1.3693191 → 1.3467131 | 1/19 surface 0 → 4.9188814 |
| Sprinkler | 1/60 lateral 0.42635173 → 0.42634365 mm | 1/347 0.94459593 → 0.9186082 | 1/51 lateral 53.204628 → 53.204617 |

The [baseline totals](#candidate-evidence) and [dated extrema](candidate-histories.csv)
stand. The largest daily changes in outlet surface volume were McCall
4/123 −787.067, road 2012/19 −67.0865, SI 2020/319 −3.1594963, rotation
5/32 +615.9037 and sprinkler 1/349 −590.97154 m³. Road sediment changed
most on 2012/75, 130.437131 → 21.896305 kg. Rotation changed most on
6/41, 0 → 44.503679 kg. CSV values use round-trip precision and the
HBP volume quantum is 10⁻⁹ m³.

### Attribution by revision

Repeat `build_reference` and the [ownership comparison](../20261216_midnight_rollover/compare-ownership.sh)
against `$work/post/model` for `058ec635d1df60305aa871b8425a9b680a039f8d`
and `9cff319aee7db3b7778d77e449ff00563c12fb1e`. Compare each retained
`old.*` with the corresponding baseline and final files.

- Before MR-02 all 25 files still matched 1.0.0. MR-02 alone reproduces
  all 15 final daily, element and outlet CSVs and both SI pass views.
  The [first weather slots, soil versions and sidecars](../20261216_mr02_winter/package.md#complete-histories)
  apply unchanged. Generated winter precipitation now falls on its
  receiving date. Later melt, interception, soil moisture, runoff,
  detachment and depletion requests respond to that history.
- Only four hourly boundary/HBP pairs change further. The six different
  rows against [MR-02](../20261216_mr02_winter/histories.csv) match
  [MR-05–06 admissions](../20261216_mr05_mr06_pass/package.md#five-histories).
  McCall gains 713.781622 m³ surface, road 5.406779 m³ surface and
  0.03851846 m³ lateral, rotation 548.168013 m³ surface and 4.243081 kg,
  and sprinkler 111.605930 m³ surface. Daily SI remains 2.0. Hourly 2.2
  adds interval composition. Common-year padding cleared 8, 12, 2 and
  1 repeated groundwater records respectively. Rotation's subprecision
  baseflow omissions total 1.2365554 × 10⁻⁸ m³.
- Thirteen additional road HBP changes on real dates with equal printed
  boundary fluxes are already present at `9cff319`. The first, 2002/346,
  changes equal detachment and deposition from 0.414435901 to 0.414435959 kg.
  The largest such pair changes by −0.000000524 kg on 2010/305. The
  remaining fields affected are concentration time and class 4 concentration.
  The latter moves by about 7 × 10⁻¹⁸ kg/m³ on 2006/317.

Repeat [balance.py](../20261216_mr02_winter/balance.py) in scratch
with its revision set to `e8b25b5`. All original columns matched across
25,567 OFE-days. No winter trace was omitted. Maximum absolute water
residual was 0.000621 mm. Signed totals in mm were −0.08981 at McCall,
+0.04538, −0.05507 and +0.12795 on road, −0.00105 and −0.00095 on SI,
−0.01047 on rotation and −0.00407 on sprinkler. Terminal pending weather
was 0.391667 mm at McCall and 1.646154 mm on rotation.

### Two dated traces

At McCall 1/17 both runs open with 115.28783 mm SWE and 304.30798 mm
soil water. Moving 2.04 of 5.1 mm to day 18 reduces closing SWE from
111.94291 to 109.90294 mm at identical 8.444823 mm liquid release.
Day 18 receives 4.022609 mm including the tail. Liquid first differs
on 1/115. This separates a timing change from a duplicate release.

Run each model from initialization with `run p2.run.toml --trace 6 41`
on the staged rotation. Day 40 closes with 233.98181 → 235.85234 mm
soil water and zero snow. Both receive 2.8 mm in each generated slot
15–20. Interception falls from 0.23481481 to 0.22790165 mm and effective
conductivity from 9.2981175 × 10⁻⁸ to 8.7000345 × 10⁻⁸ m/s. Runoff
rises from 0.9507716 to 1.4839234 mm and export from 0.03221811 to
0.04978040 kg/m. The old 1 mm pass gate suppressed the first result.
The revised depth already cleared it at MR-02. Multiplying by 894 m
gives 44.503679 kg. MR-05 additionally admits 0.482327 and 3.760754 kg
on 6/43 and 7/28. This is untimed CLIGEN input. Both builds use a
midnight-start runoff distribution (hours 1–2 and 1–3 respectively)
despite later winter phase slots. Use [timed inputs](../../run-files/v1/hillslope.md#timed-rain)
for arrival studies. No physical storm clock can be inferred here.

## Matched furrow experiments

Use `build_reference` for `2838d6cbd8fa5ff974cbafa10698a69bf84d575d`
(before MR-03) and the two MR-02 comparison revisions above.
Run `"$PYTHON" -B "$p/20261216_mr03_mr04_irrigation/replay.py" "$work/NAME/p2" --binary "$work/NAME/target/release/wepp-forest-rs"`
per build, replacing `NAME` with the chosen directory. For the last
three experiments below use separate scratch
archives at `e8b25b5`. In `src/continuous/furrow.rs` set `MINUTE`
to 30 or 15 s, or in `src/continuous/erosion/timed.rs` use `s.outlet`
in place of `0.5 * (s.head + s.outlet)` at 60 s. Rebuild each with
`cargo build --release --locked`. Apply [check_transport](../20261216_mr03_mr04_irrigation/audit.py)
to the early and late histories. Sum the five entries per interval
in days 150–152, grouping by zero outlet, overlapping supply and
outlet, then outlet alone.

| Hourly P2 model | Early kg/m | Late kg/m |
| --- | ---: | ---: |
| 1.0.0 and before MR-03 | 19.039405 | 20.237666 |
| Persistent transport, before MR-02 | 112.141064 | 111.875623 |
| MR-02 and integrated, 60 s | 112.165695 | 111.907556 |
| 30 s | 111.742492 | 111.533737 |
| 15 s | 111.497610 | 111.316002 |
| Toe discharge alone | 57.822944 | 56.883973 |

**Matched advance.** Before and after MR-03 the late case opens with
526.91394 mm soil water, 0.061966345 m ridge, conductivity 8.69797 ×
10⁻⁶ m/s and 0.003 m³/s supply from 82,800 s for one hour.
[Forest FURRUN](../20261216_mr03_mr04_irrigation/check-irrigation.sh)
at `b96bfced25b7388e930100693f5549df93375a99` gives the same advance
to 84,850.4375 s, duration 2,173.7344 s and 6.182743 mm runoff
from 66.225164 mm. The old hour-24 solve detaches 681,174.758 kg and
deposits 663,082.285 kg. The mixed calculation stores 58,043.442 kg
during advance with zero outlet load. It detaches another 46,480.498 kg
before cutoff, exports 74,353.098 kg and carries 30,170.842 kg. The dry
tail deposits 4,507.133 kg and exports 25,663.709 kg by 624.171875 s.
Load limits detachment as capacity fills. Less sediment settles back
out of suspension. The early case also increases with no midnight
crossing. This isolates the large yield change to transport.

**Changed opening state.** The first forcing difference on 1/49
(2.4 → 1.6000001 mm) precedes irrigation. Day 149 now closes at
526.90735 mm, the ridge is 0.061934978 m and conductivity is
8.697924 × 10⁻⁶ m/s. Arrival shifts to 84,851.3984375 s. The
2,170.234375 s discharge delivers 4.4125977 and 1.7712855 mm. Advance
detaches 58,078.778 kg, overlapping flow another 46,467.357 kg.
Day 150 exports 74,442.121 kg and carries 30,104.014 kg in all five
classes. Day 151 deposits 4,500.780 kg and exports 25,603.234 kg by
621.6328125 s. Suspension and mobile water both empty. Day 152 adds
nothing. Dividing total exports by 894 m reproduces the table. MR-02
alone reproduces all 18 final daily CSVs in the hourly and daily modes
(repeat the replay with `--daily` in separate directories). The small increments
of 0.024632 and 0.031933 kg/m follow the changed soil history.

**Decision.** Maximum absolute interval discrepancies through all grid
and shear trials were 7.81 × 10⁻¹⁸ m and 3.64 × 10⁻¹² kg per class.
Rill and top widths and opening stocks agree across reports. Refining
the grid reduces late yield by 0.59 kg/m. Toe-only shear removes all
advance detachment and nearly halves yield. The specified head supply
is active then. There is no physical basis here to discard it or tune
to earlier yields. Retain the current calculation for rollover and
keep [validation](../../backlog/20261216-furrow-sediment-validation.md)
open before release. These controls cannot establish field accuracy.

The [18 schedules](candidate-irrigation.csv) use both balance modes.
Fixed amounts are unchanged. The long sprinkler now delivers 8.64,
8.64 and 2.72 mm instead of stopping after 8.64. Depletion responds to
history, including changes on day 150 for furrows and 152 for sprinklers.
All schedules have their largest runoff gap on winter day 349. Short
fixed furrows infiltrate completely. Sprinkler sediment stays zero.
Daily-mode late export changes from 21.988708 to 111.938228 kg/m.
Maximum daily furrow water error was 0.000244 mm. The late hourly
reader recovers 536.106750 and 215.201614 m³ with the two loads above.

## Integrated protections

[checks.sh](checks.sh) requires all named regressions to run. For
MR-15 and MR-16 both inlet clocks and both Grand Lake forcing cases
ran through the full year. Independent inlet checks found zero
mismatches in surface, lateral, baseflow and sediment at McCall, road
and Grand Lake.

| Protection | Observed result |
| --- | --- |
| MR-15 | MC4 retains late flow and the shared ordinate. A midnight-only 1.1 × 10⁻⁸ m³/s at a 600 s step contributes 3.3 × 10⁻⁶ m³ per half. The first positive-time tie wins over the opening, and an opening-only peak stays at zero seconds. First and last hours keep their volumes. |
| MR-16 | Tributary pulses keep slot and class. A dry front settles only earlier arrivals. At confluence 6 kg hillslope and 3 kg channel material in class 5 settle, survive the dry day and remobilize in the same 2:1 ratio under a common transport budget. |
| MR-17 | All ten winter controls passed. At McCall 4/143–144 a bare surface releases 3.273708 mm, retains 22.237402 mm and releases 25.42629 mm after the last 3.188889 mm arrives. SWE ends at zero. P114 first-hour thaw clears 1.94143122 × 10⁻⁵ and 2.19559388 × 10⁻⁵ m ice on 1986/16 and 1996/36. Early shutdown publishes 1.65622214 × 10⁻⁶ m once. The first active hour retains 1.665328 × 10⁻⁶ m ice alongside 0.0201608799 m liquid. |
| MR-18 | Pond trials stop at 0.01 and 23.95 h then at midnight. Two accepted 0.05 h steps give 90 then 270 ft³ cumulative. Losses lower stage 3.553531 → 3.523784 ft with 0.076196 ft³/s and 3.293427 → 3.263668 ft with zero flow. No-flow handoff carries only suspended classes and trace releases retain class identity. The executable still rejects impoundments. A combined late-inflow deck awaits executable support. |

| Grand Lake, both clocks | First outlet sediment | Annual kg | Largest daily water residual m³ | Annual residual m³ |
| --- | --- | ---: | ---: | ---: |
| First-day pulse | 1/1 at 1,200 s, 0.008829912 kg | 0.491832 | 1/3 −0.000012159 | −0.000022443 |
| Midnight | 1/59 at 23:50, 0.538226718 kg, zero through 23:30 | 5490.365247 | 1/60 +0.000089830 | +0.000058657 |

The [additional frost histories](../20261216_mr02_winter/package.md#mccall-and-frost-controls)
reproduced all three first changes, daily runoff maxima and period totals.
The largest P114 change was 2007/3, 31.102345 → 0 mm over a 14,245-day
history of 573.452160 → 528.792510 mm. Maximum absolute and signed
period water residuals in mm were 0.000257 and −0.213683 at P114,
0.000203 and −0.002327 on grazing and 0.000232 and −0.002304 on
cuttings. All three end with zero SWE.

### Earlier gates and reporting

- MR-01–09 and MR-19 retain the [uninterrupted and dry-day checks](../20261216_mr19_event_state/package.md#acceptance-review).
  All 14 timed and five breakpoint tests passed, including rejection
  before output. The scratch BRKPT probe still accepts equal-depth
  nonincreasing times. Keep Rust's explicit rejection. All five MR-09
  routine tests passed. For identical SHEARS/YALIN inputs native and Rust
  widths were 0.171905801 and 0.171905801 m, shear 21.4429588 and
  21.4429634 Pa and capacity 3.01923060 and 3.01923165 kg/(m s).
- MR-10–12 and MR-19 passed
  `python3 -B "$p/20261216_mr19_event_state/replay.py" "$work/before"`
  with the MR-14 parent below. Event and observation encodings matched
  on 365 days, 52,560 outlet intervals and 3,650 bed rows. Hill
  export of 13,653.822838 kg produced the midnight outlet result above.
  With identical passes the parent matched all three routing files.
- Repeated [MR-14 commands](../20261216_mr14_reporting/package.md#verification-commands)
  including MR-13 and the terminal variants, with the original parent
  `755e718b20113347d958d97068c80d2b4e1133f3`. The connected P11
  comparison recovers 0 → 0.000223279236 kg internal detachment on
  2000/180 and deposition of 0.000217234404 then 0.000006044831 kg
  through dry day 181. Calendar pesticide pending on the link was
  0.000218436116 kg dissolved and 5.807653 × 10⁻¹⁰ kg attached. The
  next day accepted 0.000219524328 kg dissolved including fresh input.
  Maximum calendar species error was 1.86 × 10⁻¹³ kg/ha. Harvest,
  interruption and thaw controls passed.
- Stopped and extended reports agreed through 2021/365. The hill
  retained 40 mm pending, 10.240179 mm mobile and 2,735.218287 kg
  suspended. The reach held 239.574987 m³, 17,047.450466 kg bed and
  303.195179 kg suspended. Physical and completed detachment converge
  at 51,746.846036 kg over the full run. Maximum reach residual
  +0.000040233 m³ occurred on 2021/1, signed total +0.000049026 m³.
  Scratch reporting comparisons used the same Forest `b96bfced`
  operands over 1,096 dates. Day-365 P2 kept 11.36 mm sprinkler
  pending after 8.64 mm applied. Furrow exported 9.233855 mm and
  retained 3.041514 mm and 49,604.668 kg. No restart API exists.

### HBP handoff

Regenerated [all ten fixtures](../20261216_wepppyo3_hbp22/fixtures.sha256)
and repeated the [staged comparison](../20261216_wepppyo3_hbp22/package.md#verify-the-candidate-and-hand-off)
with wepppyo3 main `4a38afac97ee30eb520f355d636bd4a6e5840442`.
All hashes matched. The scratch Python 3.12 extension SHA-256 was
`175fd507126419862ee315aebce165ec0edfbe04321de69e808aff22503a1755`.
Both automatic and explicit HBP paths agreed on all 32 columns over
10,590 rows, including 6,574 at 2.2. The independent decoder covered
23 fields. The 33 focused and all 191 interchange tests passed, with
one pytz deprecation warning. Preserve daily 2.0, both 2.1 profiles
and rejection of weighted 2.2 routing, including dry files. The reader
source gate is closed. The packaged py312 library still needs a separate
refresh before distributing 2.2 passes to those consumers.

## External fixtures

All four ignored checks ran separately. Two passed. The two historical
Forest equality tests still fail. Keep their assertions intact. They
compare different hydrologic histories or admission rules. The physical
checks below test the actual water and sediment delivered to the pass.

### Agricultural delivery

Use [the paired archive and native build](../20261212_sediment_delivery/package.md#reproduction)
at Forest `48e50aa5b3c6bd3d17d820ca565e981163bf1a7a`. In a scratch
copy of the agricultural replay with its inputs and expected CSVs,
call `python3 tools/convert_run.py` on each staged `p2.run` before
running Rust and give both Rust calls `p2.run.toml`. Run the replay
with `--check-harvest --binary "$work/pre/model"`. Use the resulting
25 directories as `WEPP_AG_PAIRED`. Run the scratch native hill from
each `runs` directory with `p2.run` on stdin. All harvest checks passed.

```bash
cargo test --release --locked --test ag_sediment -- --ignored
# Continue after the recorded date mismatch. Use a separate MR-02 archive.
python3 -B "$pkg/agriculture.py" "$WEPP_AG_PAIRED" "$work/fixtures/reference" \
    "$work/candidate/target/release/wepp-forest-rs" \
    "$work/winterOnly/target/release/wepp-forest-rs" "$work/before" "$work/post/model"
```

`cropland_pass_class_delivery` requires identical event dates before
checking concentrations. It fails on `122577e`, `755e718` and `e8b25b5`.
[The diagnostic](agriculture.py) pairs 19,349 dates using 135.9 × 894 m
and the five concentrations. Totals below sum the independent cases
for comparison. Forest ASCII has five significant digits.

| Model | Wet dates / shared with Forest | Volume m³ | Sediment dates / kg |
| --- | ---: | ---: | ---: |
| Forest | 157 / 157 | 88644.42 | 2 / 171.253100 |
| 1.0.0 | 163 / 153 | 94881.604744 | 1 / 76.684451 |
| MR-02 | 160 / 143 | 89100.919098 | 2 / 133.494148 |
| MR-14 parent and integrated | 227 / 147 | 92568.517244 | 10 / 148.591372 |

In sorted case order the first Rust event absent from Forest on the
baseline is
`SprWht,WntrWht,Grbz_AS` 2/9, 0 → 152.199509 m³. On the integrated
build it is conventional Palouse barley 1/347, 0 → 110.653839 m³,
consistent with 0.9107717 mm below the old cutoff. The largest gap
is cuttings 4/6, 0 → 923.367615 m³ on baseline and 0 → 903.710510 m³
after MR-02. The largest current sediment gap is conservation rotation
6/41, 65.664727 → 44.503679 kg. Removing the threshold admits 67
additional wet dates including eight sediment dates. Daily versus HBP
quantity discrepancies fall from 75 at MR-02 to zero for both the
MR-14 parent and current build. Native concentration parity under
matched runoff remains a separate [cropland investigation](../20261212_sediment_delivery/package.md#separate-flow-sensitivity-from-sediment-routing).

### Tile drainage

- `drain_on_forest_inlet_states` passed with `WEPP_TILE_TRACES` from
  the scratch `20261213_hourly_tile/replay.py` at Forest
  `9a27a38603472787eeaa6b35647dce404786933f` and WEPP-WQ
  `f2a99bf7906db066763f27a8f0bbb65ce84750c3`. Use
  `cargo test --release --locked --test tile_inlet -- --ignored`.
- Stage `$work/before` as `$work/tile/before`. Run
  `bash "$p/20261216_mr05_mr06_pass/tile.sh" "$work/tile"`
  with Forest `b96bfced` and the same WQ revision. The script returns
  failure for native parity. The seven Rust daily CSVs match across
  revisions. `tile_volume_reaches_importer_once` passes on both.
- With `WEPP_TILE_HISTORY` pointing at each of `tile-before` and
  `tile-revised`, `cargo test --release --locked --test tile_pass native_tile_parity -- --ignored --nocapture`
  fails identically. First, largest and period differences reproduce
  [all three Hoytville comparisons](../20261216_mr05_mr06_pass/package.md#tile-histories).
  Daily 2014/78 is already 0 → 0.038173202 mm before serialization.
  Hourly 2017/194 is 0 → 232.902283 m³ and period totals are
  227.116304 → 23491.497051 m³. Keep production parity open in that
  package. Passing the importer checks cannot validate tile generation.

## Review handoff

Proceed to protected-main review for the supported scope. The owner
designation closes the only source decision. No baseline conflict,
new integration failure or failed rollover balance requires a code
change. The two external comparisons limit claims of native agreement.
Keep the agricultural and tile investigations above, [field
validation](../../backlog/20261216-furrow-sediment-validation.md),
packaged reader refresh and any build-branch report reconciliation
with their respective owners. Future pond support needs an executable
late-inflow test. Keep the [routing limits](../20261216_mr10_mr12_channel/package.md#full-histories-and-limits)
and untimed-weather assumption visible. The board was reset to the
main template after verification. Versioning, approval, publication and
1.1.0 qualification remain separate.
