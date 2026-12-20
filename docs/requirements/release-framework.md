# WEPP-Forest binary distribution and source preservation

**Design for implementation · December 20, 2026** · [Work package](../work-packages/20261220_release_framework/package.md) · [Current release guide](../../release/README.md) · [Release index](../../release/DOIS.md)

A recipient of either executable must be able to find the matching source,
rebuild with the documented toolchain without fetching dependencies, and
cite the model used in a paper. Apply this specification to new public
WEPP-Forest Rust binary releases, including patches. Keep development
builds and internal candidates outside the DOI workflow. The
[tracker](../work-packages/20261220_release_framework/tracker.md) records
what has actually been demonstrated.

## First DOI release

**1.3.2 is the first planned Zenodo release.** Versions through 1.3.1
predate enablement. Retain their release pages, tags, matching source,
notes, scientific reports and historical checksums. Withdraw only the
[18 precompiled platform archives](../work-packages/20261220_release_framework/withdrawal.md)
from the six GitHub releases. This preserves the scientific record while
retiring the development downloads. Exclude those versions from DOI
generation and backfill. Use 1.3.1 only as
a local packaging rehearsal. Qualify 1.3.2 independently from its own
tested commit and full tag before assigning its version DOI to any bundle.

The maintainer reports that WEPPpy use has been confined to the
development box. Its only vendored Rust pair is 1.3.1
(`wepp_forest_rs_261220` and `wepp_forest_rs_261220_hill`). The separate
WEPPpy follow-up will replace both together with verified 1.3.2 binaries,
sidecars and notices. Keep the development pair intact until that handoff.

GitHub download availability is independent of WEPPpy deployment.
[Existing downloads](../work-packages/20261220_release_framework/tracker.md#baseline)
need a separate review of access to matching source wherever binaries
are offered. The DOI start date does not change that review.

## Distribution decision

Use **one version DOI per public source release** across Linux, Windows
and Apple Silicon, both roles and unchanged redistributions. GitHub
Releases hosts the binaries and a complete, vendored source download.
Zenodo archives the tested repository revision for scientific citation.
Record the two archives separately. The GitHub integration alone gives
no assurance that Zenodo preserved additional release assets.

For ordinary internet downloads use [AGPLv3 §§1, 4–6](../../LICENSE),
specifically §6(d). Put a free, direct **Corresponding Source** link beside
each binary download, including on downstream download pages. Keep access
equivalent and maintain the source for as long as required, including
while distributing the binaries. A different host is permissible with
clear directions and equivalent access. Keep an independent recoverable
copy of the vendored archive. Verify links anonymously on publication,
on redistribution and during release maintenance. The distributor remains
responsible if a host disappears. A repository homepage, a moving branch,
an index or a DOI for a snapshot missing required sources cannot serve
as the only directions. This route avoids administering written offers
for physical products.

Corresponding Source covers the preferred form for modification and the
materials needed to generate, install, run and modify the covered work,
including controlling scripts. Rust incorporates code from other crates.
A lockfile pins versions but supplies no source bytes. **Vendor the locked
dependency set** as a conservative, testable distribution policy. This
avoids deciding crate by crate which dependencies a future builder can
still obtain. Document system libraries, compiler, SDK and other external
prerequisites and review any exclusions under §1. An offline build alone
cannot determine license scope or redistribution rights.

## Compliance matrix

Use this matrix to collect evidence for a particular release. The
[software management plan](../software-management.md) owns award scope,
acknowledgments and reporting. The [license](https://opensource.org/license/agpl-3.0),
[NASA SMD SPD-41a](https://science.nasa.gov/wp-content/uploads/2023/08/smd-information-policy-spd-41a.pdf)
and executed award govern. The controls below are engineering decisions.
A passing build or a minted identifier cannot certify legal or award compliance.

| Basis and applicability | Project action | Evidence and responsible party |
| --- | --- | --- |
| AGPL §1 and §6, distributed object code | Supply matching modifiable sources, embedded inputs, scripts and locked dependency sources. Review exclusions and any native components. | Maintainer retains a source inventory, archive SHA-256, prerequisite list and clean offline rebuild results per target. |
| AGPL §§4–6 and third-party terms | Preserve license, copyright, warranty, attribution and applicable change notices with dates. Check all redistributed crates, including those used only on other targets. | Release reviewer checks extracted source and binary notices, modification history and license inventory. Escalate unclear rights before publishing affected material. |
| AGPL §6(d), downloads | Offer equivalent source access at no extra charge with each download. Keep directions with copied pairs. | Distributor tests anonymous downloads, compares hashes, saves recovery copy and records any outage and repair. |
| AGPL §13, modified program supporting remote interaction | Review whether the deployed program triggers a prominent free source offer to remote users. | Service owner assesses actual integration and verifies the offer where applicable in the separate WEPPpy effort. |
| SPD-41a §§II, III.D.i–iii, III.G and award terms | Confirm covered work, restrictions and approved Open Science and Data Management Plan (OSDMP). Retain AGPL-3.0-only given upstream terms. NASA recommends permissive licensing where possible. | PI and university retain the scope decision, rights review, management plan, applicable funding statements and approvals. Award alignment remains open. |
| SPD-41a §III.D.iv–v, public covered project | Keep the public source accessible, with [conduct](../../CODE_OF_CONDUCT.md) and [contribution](../../CONTRIBUTING.md) guidance. | Maintainer checks public access to the exact revision and guidance. |
| SPD-41a §§III.D.vii, III.I, citation and preservation | Make covered software citable with a persistent identifier. Use a verified version DOI and preserve code, documentation and processing scripts. | Maintainer checks the Zenodo download, metadata, citation and sample replay. Authors cite the version used. |
| SPD-41a §§III.D.vi, III.E, reporting | Address software catalog reporting and applicable new technology disclosures independently of archiving. | PI and university record applicability and submission receipts privately. No automated submission. |
| SPD-41a §VII.C–D, research awards | Release covered supporting software by peer-reviewed publication and other covered scientific software by award end to the extent practicable and allowed. Assess preexisting work, enhancements and exceptions. | PI records release dates, paper references, restrictions and any exceptions. Track data obligations separately under §§III.C and VII.A–B. |
| Project reproducibility choices | Use one version DOI per public release, vendor dependencies, exercise native builds offline and publish checksums and a plain-text notice. | Release maintainer retains package checks and a release record. These particular formats and tests are local policy. |

NASA's [policy FAQ](https://science.nasa.gov/researchers/science-information-policy_faq/)
identifies GitHub with Zenodo as an archival option. For award
80NSSC26K0800 the original scope did not identify the Rust port. Keep
the proposed deliverable distinct from confirmed NASA-supported work.
Preserve the existing I-CREWS credit. Use the
[award review process](../software-management.md#reconciling-the-project-plan-with-a-public-release)
before making new funding claims. Keep confidential decisions outside Git.

## Two source archives

| Download | Contents | Verification |
| --- | --- | --- |
| GitHub `<source_tag>_source.tar.gz` | Exact tested tree plus vendored dependencies, Cargo configuration, build instructions and required notices | Hash the delivered bytes as `source_sha256`. Rebuild from this extraction without external crate downloads. |
| Zenodo version record | Archived source snapshot of the same Git tag, with citation metadata | Resolve the DOI, download the record file, retain its own URL and SHA-256 and compare tracked content to the tested commit. |

Stage an export from the exact commit in a clean temporary directory.
Include the workspace, path crates under `third_party/openwepp`, manifests,
`Cargo.lock`, build and installation scripts, examples, fixtures, embedded
data, documentation, tests, license files and attribution. Resolve any
external source inputs or stop. Exclude Git internals, caches, credentials,
local outputs and build products. Never commit the generated vendor tree.
Preserve upstream license files and check the **union** of vendored packages
against the source inventory. Target-specific `DEPENDENCIES.txt` files cover
a different set.

From the export, use [Cargo vendor](https://doc.rust-lang.org/cargo/commands/cargo-vendor.html)
with a relative directory. Capture its configuration outside the
export until it succeeds. Install it as `.cargo/config.toml`, preserving
any existing project settings or stopping on conflict. Record the exact
Rust and Cargo versions, target, native prerequisites, flags, install
steps and commands for running both examples. The essential commands are

    cargo vendor --locked vendor
    cargo build --release --frozen --target "$TARGET"
    cargo test --workspace --frozen --no-fail-fast --target "$TARGET"

Run the last two commands **after extracting the finished archive** on
each native host with a provisioned toolchain, empty Cargo home and target
directory, no parent Cargo overrides, and network access disabled. Keep
the toolchain outside the empty home. Compare the example outputs with
the qualified candidate using the existing [native checks](../../release/README.md#native-build-and-comparison).
Report any permitted test skips. Rebuild the Zenodo snapshot with the
verified vendored inputs and rerun the sample. Compare source files after
removing archive root prefixes, accounting explicitly for packaging
differences. Never substitute a different revision. Rebuilt executable
bytes can vary by build environment. The **shipped** executables must
retain their original qualified hashes.

## Binary bundle and identity

Preserve [candidate metadata](../../release/README.md#sidecar-contents-and-ownership)
and the `wepp-binary-release-metadata-v1` schema. In fresh staging copies,
replace candidate status with the shared `validation.release_notes` filename
and add the fields below to both final sidecars on all targets. Leave old
bundles readable and omit unverified fields from candidates. No new
runtime network lookup is required.

| Field | Meaning |
| --- | --- |
| `source_tag` | Full Git tag resolving to `source_commit`. Preserve the existing six-digit `release_tag` for filenames. |
| `source_doi` | Bare verified Zenodo **version** DOI for this source release. |
| `source_url` | Public HTTPS download of the vendored Corresponding Source archive, pinned to the full tag. |
| `source_sha256` | Lowercase 64-digit hexadecimal SHA-256 of that downloadable archive. |
| `license` | `AGPL-3.0-only` for the combined program. Preserve component licenses. |

Keep `sha256` for the executable. Preserve role, target, compiler, version,
build time, source branch, commit and features. Use the full tag, commit
and package version to match releases. Versions 1.2.1, 1.2.2 and 1.3.0
share the `261219` stem. A filename cannot identify them uniquely.

Ship one UTF-8 `wepp_forest_rs_<YYMMDD>_SOURCE.txt` per pair alongside
the [existing bundle](../../release/README.md#bundle-layout), including
on Windows. Generate it from the same verified metadata. Make the first
link the direct source download. Include product, version, full tag, commit,
source SHA-256, build instructions location, repository, version DOI URL,
recommended author/year/software citation, license, warranty disclaimer
and paths to the bundled license and notices. Preserve `CITATION.cff`,
`LICENSE`, `NOTICE`, `DEPENDENCIES.txt`, attribution and openWEPP texts.
Link the source and DOI in the GitHub release body and full operator
notes. For [abstract summaries](../release-notes/README.md#abstract-summaries)
use the linked report README for these details and keep the summary
unchanged. Make the link resolvable from the distributed copy. Preserve
the shared notice and notes and all license files with redistributed pairs.

The two links a recipient needs should be visible without opening JSON.
For example, render the following from the release record and replace
all placeholders before distribution.

    WEPP-Forest {package_version} ({source_tag})
    Corresponding Source, including dependencies
    https://github.com/wepp-in-the-woods/wepp-forest-rs/releases/download/{source_tag}/{source_tag}_source.tar.gz
    SHA-256  {source_sha256}
    Source revision  {source_commit}
    Cite this version
    {authors} ({year}). WEPP-Forest ({package_version}). Zenodo.
    https://doi.org/{source_doi}
    GNU AGPL version 3 only. Distributed without warranty. See LICENSE and NOTICE.

## Publication and recovery

1. **Qualify.** Follow the [release checklist](../release-checklist.md).
   Bind the three candidates to one successful native run and one tested
   commit. Review proposed tag, citation authors, rights, notes and artifacts.
   Verify the repository can accept assets after publication. If
   [immutable releases](https://docs.github.com/en/code-security/concepts/supply-chain-security/immutable-releases)
   are enforced, stop before publication. A separately designed reservation
   and deposit flow would be needed. Never disable protection or create a
   second deposit to work around the timing.
2. **Publish source first.** After authorization, publish a GitHub Release
   for the tested tag with verified vendored source, clear build directions
   and a notice that binary qualification is pending. Keep it out of the
   latest binary recommendation. The [enabled integration](https://help.zenodo.org/docs/vcs/archive-software/vcs-upload/)
   processes a published release. A tag alone or a draft is insufficient.
3. **Verify the archive.** Match repository, full tag, peeled commit,
   software version, authors and license. Check the actual archived files
   and record the [version DOI](https://zenodo.org/help/versioning).
   Use the concept DOI only for the project as a whole. Missing, ambiguous
   or wrong records block binary publication. Resume against the same
   release and record after correction. Do not retag or mint on retries.
4. **Finalize.** Generate the notice, sidecars, release notes and citation
   from the verified record outside the tagged tree. Validate the bundled
   citation. Repack unchanged programs and retest both roles on each
   target. Produce `SHA256SUMS` for the source and final release assets,
   excluding the checksum file itself. Keep these separate from candidate
   checksums. Recheck public source access before exposing any binaries.
5. **Distribute and verify.** Publish approved assets with source directions
   already visible. Download anonymously, check hashes, extract each
   bundle, verify links, capabilities and roles, and reconcile against
   qualification. Record results before recommending the release. On
   failure stop promotion, identify affected assets, restore source access
   promptly and keep the previous verified release available. Preserve
   issued bytes and evidence. Publish changed payloads as a new release.
6. **Index and retain.** Store a public, machine-readable record per full
   tag under `release/records/` after publication. Include the identity
   fields above, version, commit, release URL, Zenodo record and archive
   hash, source inventory reference, native run, target bundle and executable
   hashes, notes, checks and dates. Generate [DOIS.md](../../release/DOIS.md)
   from those records. Keep the concept DOI on the README once verified.
   Start with 1.3.2. Preserve earlier build history and approved reports
   separately. Retain source, checksums and validation
   evidence independently of temporary CI artifacts.

Only the release operator publishes. Keep native jobs read-only and
separate privileged uploads from building or executing candidate code.
Report approval, package registry publication, binary release and service
deployment are independent decisions. The follow-up in `/workdir/wepppy`
owns WEPPcloud distribution, model run provenance, reports, citation UI
and assessment of the deployed service.
