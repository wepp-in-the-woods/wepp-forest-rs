# WEPP Forest Rust release guide

**Draft for maintainers.** Today Cargo builds one executable,
`wepp-forest-rs`. It runs both hillslope and watershed commands. The
dated bundles, Zenodo archive, cross-platform CI and Cargo
registry release described below are planned work.

Read the [draft release notes](wepp_forest_rs_unreleased_release_notes.md)
to decide which runs have supporting evidence. Keep one set of notes per
release, shared by both roles and all targets. Update qualification there as
evidence changes. The JSON sidecars describe the shipped bytes and capabilities.

Use the [release checklist](../docs/release-checklist.md) for each build.
The [report workflow](../docs/release-notes/README.md) covers authoring,
review, approval and publication.

## Public distribution

Before making a repository or release public, complete the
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

## Proposed release bundle

Use the basename `wepp_forest_rs_<tag>`. The example tag `261214` illustrates
the dated Forest convention. It does not designate a published release.

| File in a Linux or macOS bundle | Purpose |
| --- | --- |
| `wepp_forest_rs_261214` | Watershed executable |
| `wepp_forest_rs_261214.json` | Watershed identity and features |
| `wepp_forest_rs_261214_hill` | Hillslope executable |
| `wepp_forest_rs_261214_hill.json` | Hillslope identity and features |
| `wepp_forest_rs_261214_release_notes.md` | Shared qualification, limitations and operational guidance |

Use two copies of the same target build so each role has a distinct resolved
filename. Append `.json` to the complete executable name. On Windows this
gives `wepp_forest_rs_261214.exe.json` and
`wepp_forest_rs_261214_hill.exe.json`. Keep the Markdown filename unchanged.

**WEPPpy integration is still pending.** Its current launcher passes the
run file on standard input. The Rust CLI expects a subcommand and paths.
Verify the invocation adapter with a complete hillslope-to-watershed replay
before advertising a drop-in replacement.

## Sidecar contents and ownership

Follow Forest's `wepp-binary-release-metadata-v1` contract. The two
sidecars share the release and source identity. The name, role and hash
are checked against each staged file. Identical executables may have the
same SHA-256.

| Information | Proposed source |
| --- | --- |
| `binary_name`, `binary_role`, `sha256` | Final staged executable and its role, either `watershed` or `hillslope` |
| `release_tag`, `source_repo`, `source_branch`, `source_commit`, `built_utc` | Release inputs, exact Git revision and UTC build time |
| `source_doi` (proposed extension) | [Zenodo version DOI](#future-source-archiving-with-zenodo) for the archived source, omitted until verified |
| Implementation, package version, Rust toolchain and target triple | Cargo build and compiler metadata |
| `features` | The built program's `capabilities --json` command and the [run-file specification](../docs/run-files/v1/README.md) |
| `validation.release_notes` | Relative filename of the shared notes shipped in the bundle |

After staging the two executable copies and the named notes, run the
[sidecar writer](../tools/release_sidecars.py) on the target host. Supply
the full revision, branch and UTC time recorded by the build. Use
`--windows` for `.exe` artifacts. The script queries both staged programs,
checks that their bytes and capabilities match, and refuses to overwrite
metadata. Signing or stripping after this step invalidates the hashes.

```sh
python3 tools/release_sidecars.py "$bundle" "$tag" \
  --commit "$source_commit" --branch "$source_branch" --built-utc "$built_utc"
```

Both `features` objects declare `run_file_format = "toml"`,
`run_file_version = 1` (JSON integer) and `run_file_schemas` keyed by
`binary_role`. See the [dispatch rules](../docs/run-files/v1/README.md#release-metadata-and-wepppy).
The generator currently records the fields needed for this contract,
identity, basic capabilities and notes. The optional DOI, toolchain and
target extensions remain future work.

Use `Cargo.toml` for options that change compilation. Derive capability
values from the code that implements each feature. For example, report
the HBP writer version separately from the versions the reader accepts,
and distinguish hillslope chemistry from watershed chemistry. Check that
both roles agree on HBP support, multi-OFE support, user-defined inputs and
any declared soil input capacity. Use the Rust CLI's actual limits.

The qualification reference in both sidecars should look like this fragment.

```json
{
  "validation": {
    "release_notes": "wepp_forest_rs_261214_release_notes.md"
  }
}
```

Keep benchmark numbers, replay outcomes, exceptions and deployment advice
in the notes. A new measurement can change the advice without changing the
binary. Date the update and identify the tested artifact. Preserve previously
published results and distinguish later corrections.

## Preparing a release

1. Choose a tag and source commit. Copy the [working draft](wepp_forest_rs_unreleased_release_notes.md)
   to `release/wepp_forest_rs_<tag>_release_notes.md`. Replace the draft
   status, identify the intended users and state what changed since the
   previous release. Keep evidence for older revisions labeled. Link to
   the tested commits so references work outside the checkout.
2. Build and test the same source for each intended target. Record which
   checks ran on each target, which were skipped and why. For numerical
   changes, include units, worst daily differences and full-period totals.
   Explain the implications for users who compare runs across versions.
3. Stage the role files, finish any signing or stripping, then hash each
   executable. Generate both sidecars from the final artifacts. Preserve
   the authored notes. A future `cargo xtask release --tag <tag>` could
   automate these steps after Cargo finishes linking.
4. Unpack each candidate into a clean directory. Check names, roles, hashes,
   matching identities, the shared notes link and executable permissions.
   Run the sample with the packaged files and record the outcome. Keep the
   previous bundle and its inputs available for rollback.
5. Once Zenodo is enabled, [finalize the DOI](#future-source-archiving-with-zenodo)
   before distributing the bundles. Include the notes with every target.
   For a rollback, restore the previous pair with its matching sidecars
   and notes. Regenerate passes and reports from day one when the format
   or model state has changed.

## Future source archiving with Zenodo

Plan to [connect this GitHub repository to Zenodo](https://help.zenodo.org/docs/vcs/enable-repository/)
so each new GitHub release archives the source code. Use the
[version DOI](https://zenodo.org/help/versioning) for that exact release.
The concept DOI resolves to the latest version and can change where it points.

1. After rights review and testing the candidate bundles, publish the GitHub release for the
   tested tag. Wait for the Zenodo record and verify its repository and
   version against the tag. Check that the tag resolves to `source_commit`.
2. Write the bare version DOI to the top-level `source_doi` field in both
   sidecars for every target. Link to `https://doi.org/<source_doi>` in the
   shared notes distributed with the bundles. If archiving is delayed, keep
   the tested binaries and retry finalization when the record is available.
3. Download the archived source, compare it with the tested revision,
   rebuild and rerun the sample. Verify that the archived inputs needed by
   the tests are present. Record the archive hash and the software catalog
   and reporting status in the release record.
4. Repackage the unchanged executables with the completed sidecars and notes.
   Repeat the bundle checks and verify that each SHA-256 still matches the
   tested executable. The DOI identifies the shared source archive, while
   each hash identifies the exact executable.

## Future CI and Cargo distribution

**Platform builds.** Put the Rust target triple in the archive name, for
example `wepp_forest_rs_261214-x86_64-unknown-linux-gnu.tar.gz`. Keep each
target in its own staging directory so the role filenames stay stable.
Collect native smoke tests for Linux, macOS and Windows separately. Record
any build-only targets explicitly in the shared notes. Finalize those notes
once the results are in, then bundle the same file for each target.

**Cargo releases.** Keep the Cargo package name `wepp-forest-rs` and its
semantic version distinct from the dated artifact tag. Map both to a single
source commit in the release notes. The [root manifest](../Cargo.toml)
currently disables publication and uses local openWEPP dependencies.
The [climate adapter](../third_party/openwepp/crates/openwepp-climate-runtime-adapter/Cargo.toml)
also disables publication. Resolve [registry dependencies](https://doc.rust-lang.org/cargo/reference/specifying-dependencies.html#local-paths-in-published-crates)
and test the packaged source in a clean environment before enabling
publication. A locally compiled executable has its own hash. Keep the
prebuilt bundle's sidecars with the binaries they describe.
