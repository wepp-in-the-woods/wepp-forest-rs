# WEPP-Forest release guide

The [native build workflow](../.github/workflows/build.yml) prepares
[WEPP-Forest 1.3.3 builds](wepp_forest_rs_261222_release_notes.md) and tests the four source packages. Cargo
builds one program for both roles. The workflow stages the same program
under separate hillslope and watershed names and runs both after extraction.
It has read-only repository permissions. Tags, GitHub Releases, crates.io
uploads and Zenodo archiving are separate release steps.

Use the [source distribution runbook](source-distribution.md) to vendor
the locked dependencies, reconstruct an archive offline, stage the
qualified pairs and check public downloads. A source rehearsal and an
ordinary candidate build are separate modes of the same workflow.

Follow the [release checklist](../docs/release-checklist.md) for each build.
The [release-note workflow](../docs/release-notes/README.md) covers the
[ledger](../change-log.md), dated summaries and scientific reports.

Use the source commit date for the six-digit identifier. If its dated
summary already exists in that revision, take the next unused calendar
code. A build on December 17 can therefore use 261218. Read the actual
UTC build time from the sidecars. The 1.3.0 reissue keeps the 261219
role names and has a distinct Git tag, `wepp_forest_rs_261219-1.3.0`.
Use the package version and SHA-256 to distinguish it from 1.2.1 and 1.2.2. Always rebuild from the recorded commit.

## Native build and comparison

Push the candidate to a `build/**` branch or start **Native builds**
manually on the candidate branch or tag with the source fields empty. To qualify the current tip of
`main`, run `gh workflow run build.yml --ref main`. Verify the run's
commit before using its artifacts.

Pull requests and pushes to `main` use [routine Linux CI](../docs/dev-infrastructure.md).
They produce no release candidates. Each native job runs the locked
workspace tests and builds on the target architecture with Rust 1.92.0.

| System | Target | Runner | Archive |
| --- | --- | --- | --- |
| Linux x86-64, dynamically linked glibc | `x86_64-unknown-linux-gnu` | Ubuntu 22.04 | tar.gz |
| Windows x86-64 | `x86_64-pc-windows-msvc` | Windows 2025 | zip |
| macOS Apple Silicon | `aarch64-apple-darwin` | macOS 26 | tar.gz |

The Linux release job verifies the ELF interpreter and the dependency on `libc.so.6`
and prints the highest glibc symbol version. The release matrix has no
static builds. To reproduce a job from a clean checkout, set `TARGET`
to the host triple from the table. Use Bash, Cargo's default target
directory, Python 3.12 and an unused output path.

```sh
export RUSTUP_TOOLCHAIN=1.92.0
TARGET=$(rustc -vV | tr -d '\r' | sed -n 's/^host: //p')
cargo test --workspace --locked --no-fail-fast --target "$TARGET"
cargo build --release --locked --target "$TARGET"
if [ "$TARGET" = x86_64-unknown-linux-gnu ]; then
    WEPP_FOREST_TEST_BIN="$PWD/target/$TARGET/release/wepp-forest-rs" python -m unittest discover -s tools
fi
python tools/release_candidate.py "$TARGET" --output "target/candidate-$TARGET"
```

Download all three artifacts from the **same** run to a fresh directory.
Keep the evidence files with the candidate archives.

```sh
gh run download "$RUN_ID" --pattern 'candidate-*' --dir "target/results-$RUN_ID"
python3 tools/compare_candidates.py "target/results-$RUN_ID"
```

The comparison checks archive SHA-256, commit, compiler, version and
date. It compares 1,095 daily hillslope records and 365 days of channel
water, peak flow and sediment results against Linux. A difference in any
numeric field fails the job. Review the [qualification record](../docs/work-packages/20261215_release_builds/package.md)
for the decks, water balance limitation and what the checks establish.

## Public distribution

See the [source and citation specification](../docs/requirements/release-framework.md)
for distribution controls and the [release index](DOIS.md)
for existing releases. Before publishing a release, complete the
[software management and release checklist](../docs/software-management.md).
Confirm the award and redistribution terms for the exact files, including
Git history and example inputs. Recheck the [source credits](../docs/attribution.md)
and the license of each dependency shipped with the target.

Build from the approved revision and retain the corresponding source,
build instructions and exact lockfile. For a downloadable executable,
provide equally accessible matching source at no additional charge. Link
it prominently next to each download and in the release notes. Test those
links without credentials. Include [LICENSE](../LICENSE), [NOTICE](../NOTICE),
[CITATION.cff](../CITATION.cff), the openWEPP [license](../third_party/openwepp/LICENSE)
with its [full text](../third_party/openwepp/Apache-2.0.txt) and
[notice](../third_party/openwepp/NOTICE), and all other required dependency
notices in each bundle. Retain attribution and modification dates.
Preserve the [I-CREWS acknowledgment](../NOTICE). For work under NASA
award 80NSSC26K0800, identify the supported work and include the
[award acknowledgment and disclaimer](../docs/software-management.md#reconciling-the-project-plan-with-a-public-release)
where applicable. Keep the two funding statements separate.

Validate citation metadata with `cffconvert --validate` from the root.
Use the tested version, release date and verified DOI in release metadata.
Confirm that [Cargo.toml](../Cargo.toml) identifies `wepp-forest-rs` as
`AGPL-3.0-only` and the three imported openWEPP crates as `Apache-2.0`.

## Build and check the current CLI

From the checkout root on Linux, choose a writable temporary directory with
room for the outputs. The following example uses Cargo's default target directory.

```sh
git rev-parse HEAD
git status --short
rustc -Vv
cargo -V
cargo test --workspace --locked
cargo build --release --locked

bin=target/release/wepp-forest-rs
work=$(mktemp -d)
"$bin" run examples/delicate-game/p1.run.toml > "$work/p1.csv"
"$bin" hillslopes "$work/output" examples/delicate-game/p1.run.toml
wc -l "$work/p1.csv"
ls "$work/output/interchange"
sha256sum "$bin"
```

Expect 1,096 lines including the header, `output/H1.hbp`, six hillslope
Parquet tables and `interchange_version.json`. That manifest describes the
data format. The release sidecars belong beside the executables.

For changes to routing or report formats, use the
[connected watershed replay](../docs/work-packages/20261214_watershed_scale/package.md)
and [WEPPpy readback](../docs/work-packages/20261214_direct_parquet/package.md#replay).
Record the exact inputs, source revisions and results in the notes, linking
long tables or traces to their work packages.

## Optional reproducibility container

For routine use, [build and run WEPP-Forest directly](../README.md#run-it).
WEPP-Forest does not require Docker.

Section 2 of the NASA ROSES project's Open Science and Data Management Plan
commits to providing containerized environments for reproducibility. We
provide this Docker recipe so researchers can repeat a run with the same
compiler and Linux environment. See the [project plan](../docs/software-management.md)
for the award context.

The [Dockerfile](Dockerfile) pins the Rust builder and Debian runtime by
digest. From a clean checkout on Linux with Docker, build the CLI and
mount the bundled hillslope read-only. The build downloads locked crates.
The simulation runs offline and writes CSV to the host.

```sh
docker build -f release/Dockerfile -t wepp-forest-rs:local .
work=$(mktemp -d)
docker run --rm --network none --read-only --user "$(id -u):$(id -g)" \
  --mount "type=bind,src=$PWD/examples/delicate-game,dst=/input,readonly" \
  wepp-forest-rs:local run /input/p1.run.toml > "$work/p1.csv"
wc -l "$work/p1.csv"
docker image inspect --format '{{.Id}} {{.Os}}/{{.Architecture}}' wepp-forest-rs:local
```

Expect 1,095 daily rows and one header. Save the image ID, architecture,
source commit, inputs and command with the run. For commands that write
files, mount a writable output directory and pass its container path.
The runtime image contains the CLI and notices. The diagnostic event
replay embeds [state.rs](../examples/p23-day94/state.rs) and
[p23.cli](../examples/p23-day94/p23.cli) in the executable. Review both
files before distribution. Other decks, Python utilities and the test
suite stay outside the image. Distribute the recipe with the
source. Before distributing a built image, review the dependencies and
base image and provide all required notices and matching source.

## Bundle layout

The candidate basename uses the next available YYMMDD code, for example
`wepp_forest_rs_261215`. Add the target triple and `-candidate` to the
archive basename. Keep the role names stable inside the archive. Candidate
sidecars carry `validation.status = "candidate"`. Only finalized bundles
include the shared notes and reference them in both sidecars.

| File in a Linux or macOS bundle | Purpose |
| --- | --- |
| `wepp_forest_rs_261215` | Watershed executable |
| `wepp_forest_rs_261215.json` | Watershed identity and features |
| `wepp_forest_rs_261215_hill` | Hillslope executable |
| `wepp_forest_rs_261215_hill.json` | Hillslope identity and features |
| `wepp_forest_rs_261215_release_notes.md` | Shared qualification, limitations and operational guidance |

Use two copies of the same target build so each role has a distinct resolved
filename. Append `.json` to the complete executable name. On Windows this
gives `wepp_forest_rs_261215.exe.json` and
`wepp_forest_rs_261215_hill.exe.json`. Keep the Markdown filename unchanged.

The [final bundle](../docs/requirements/release-framework.md#binary-bundle-and-identity)
also carries one shared `wepp_forest_rs_<YYMMDD>_SOURCE.txt` for both roles.
For launcher compatibility see the [WEPPpy dispatch contract](../docs/run-files/v1/README.md#release-metadata-and-wepppy).
Downstream deployment and citation integration are separate work.

## Sidecar contents and ownership

Follow Forest's `wepp-binary-release-metadata-v1` contract. The two
sidecars share the release and source identity. The name, role and hash
are checked against each staged file. Identical executables may have the
same SHA-256.

| Information | Source |
| --- | --- |
| `binary_name`, `binary_role`, `sha256` | Final staged executable and its role, either `watershed` or `hillslope` |
| `release_tag`, `source_repo`, `source_branch`, `source_commit`, `built_utc` | Release inputs, exact Git revision and UTC build time |
| `source_tag`, `source_doi`, `source_url`, `source_sha256`, `license` (verified public bundles) | [Verified source and citation fields](../docs/requirements/release-framework.md#binary-bundle-and-identity) shared across roles and targets |
| Implementation, package version, Rust toolchain and target triple | Cargo build and compiler metadata |
| `features` | The built program's `capabilities --json` command and the [run-file specification](../docs/run-files/v1/README.md) |
| `validation.release_notes` | Relative filename of the shared notes shipped in the bundle |

The [candidate builder](../tools/release_candidate.py) calls the
[sidecar writer](../tools/release_sidecars.py) on the native host.
It queries both programs and verifies matching hashes and capabilities.
It includes the license, notices, citation, attribution and dependency
license texts. Each Actions artifact also contains `SHA256SUMS`,
`qualification.json` and the numerical comparison CSVs outside the archive.

Starting with 1.3.3, verify the [four sediment fields](../docs/run-files/v1/README.md#release-metadata-and-wepppy)
on both roles. Candidate and final packaging reject missing or mistyped declarations.
Replay the connected example with tracing off and on. Require the annual table
only with tracing enabled and compare the daily sediment budgets byte for byte.

Both `features` objects declare `run_file_format = "toml"`,
`run_file_version = 1` (JSON integer) and `run_file_schemas` keyed by
`binary_role`. See the [dispatch rules](../docs/run-files/v1/README.md#release-metadata-and-wepppy).
The builder records `rustc`, `target` and `package_version` alongside
the binary identity. Candidates omit unverified publication fields.

The qualification reference in both sidecars should look like this fragment.

```json
{
  "validation": {
    "release_notes": "wepp_forest_rs_261215_release_notes.md"
  }
}
```

Keep benchmark numbers, replay outcomes, exceptions and deployment advice
in the notes. A new measurement can change the advice without changing the
binary. Date the update and identify the tested artifact. Preserve previously
published results and distinguish later corrections.

## Preparing a release

1. Review the native comparisons and the workspace package job. Record
   the tested commit and the executable hashes. Keep the downloaded
   candidates intact. Any change to the executable requires a new run.
2. After the builds, copy the [summary template](_release_notes_template.md) to
   `release/wepp_forest_rs_<tag>_release_notes.md`
   for all three targets.
   Update the ledger, run [release-note lint](../docs/release-checklist.md#release-note-lint)
   and record the report decision separately. Include the source link, test outcomes, skipped
   checks, units, limitations and migration guidance.
3. In fresh staging copies, add the reviewed notes and replace the
   candidate validation object in both JSON files with the notes reference
   above. Preserve the original binary identity, target, toolchain and
   build time. For the public workflow, complete the
   [archive verification](#source-archiving-with-zenodo) before finalizing
   the sidecars, source notice and shared notes.
4. Repackage, recompute archive checksums and test each extracted pair on
   its native host. Verify hashes against the original qualification data,
   executable permissions, JSON role names and the shared notes link.
   Keep the previous bundle with its inputs. Regenerate passes and reports
   from day one if the producer or input history changes.

## Cargo package checks

The three Apache-2.0 dependencies use Forest-specific registry names.
In dependency order they are `wepp-forest-management-schema`,
`wepp-forest-input-contract` and `wepp-forest-climate`. The final
package is `wepp-forest-rs` (AGPL-3.0-only). The three supporting crates target 1.0.0. Local paths serve workspace builds and exact version requirements
serve registry builds. Run the same checks as CI from a clean checkout.

```sh
cargo fmt --all -- --check
cargo package --workspace --locked
cargo publish --workspace --locked --dry-run
```

The dry run verifies the packages together and stops before upload.
Review each archive in `target/package` before publication. Keep
prebuilt sidecars with the exact binaries they describe.

## Source archiving with Zenodo

The maintainer reports that the [GitHub integration](https://help.zenodo.org/docs/vcs/archive-software/vcs-upload/)
was enabled after 1.3.1. The [version index](DOIS.md) begins with 1.3.2. Earlier builds retain their commit references.
See [First DOI release](../docs/requirements/release-framework.md#first-doi-release)
for the WEPPpy development baseline and handoff.

The [publication sequence](../docs/requirements/release-framework.md#publication-and-recovery)
defines the handoff. Publish reviewed source first, verify the
Zenodo version DOI against the tested tag, then finalize the unchanged
native executables. Offer the vendored archive beside each download.
Keep its checksum separate from the Zenodo snapshot checksum. See the
[implementation tracker](../docs/work-packages/20261220_release_framework/tracker.md)
for the 1.3.2 qualification and download checks. The
[1.3.3 qualification](../docs/work-packages/20261220_sediment_capabilities/package.md#qualification-results)
covers the sidecar correction and the [verified release record](records/wepp_forest_rs_261222.json).
