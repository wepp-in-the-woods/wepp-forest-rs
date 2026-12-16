# Midnight rollover · Final integration and acceptance

**Ready for verification · 16 December 2026** · [Campaign](../20261216_midnight_rollover/package.md) · [MR-15–18](../../requirements/midnight-rollover.md#protect-existing-corrections) · [Board](../../../ROADMAP.md)

**Next action** — Reproduce the candidate comparisons, review the furrow
yield change and verify the four protections. Resolve the final 1.0.0
source and integrate its changes on `midnight-rollover`. Deliver a
merge-readiness decision with the exact tested commits and outstanding
risks. Keep the live board until the final checks pass.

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
