# Software management and public release plan

**Status on December 15, 2026.** The [source repository](https://github.com/wepp-in-the-woods/wepp-forest-rs) is public. The team plans
to add WEPP-Forest to the deliverables for NASA Science Mission Directorate
(SMD) award **80NSSC26K0800**, *Leveraging NASA Earth Observations for
High-Resolution, GPU-Accelerated Modeling of Water Quality Dynamics in
Fire-Susceptible Forested Watersheds* (July 1, 2026 through June 30, 2029).
The original scope did not identify the Rust port. This proposed software
plan does not amend the award or attribute the original port to NASA.

For release controls, owners and evidence see the
[compliance matrix](requirements/release-framework.md#compliance-matrix).
The [release index](../release/DOIS.md) tracks version identifiers.
Keep award decisions with this plan and the institution's records.

## Reconciling the project plan with a public release

The Notice of Award incorporates the approved Open Science and Data
Management Plan (OSDMP) and agreed changes. The submitted plan for
`25-WATERQ25-0061`, §§ 1.2 and 2, anticipates sharing new software where
permitted. It describes legacy WEPP source as proprietary and says the
project will not distribute that source. The [authorship record](attribution.md)
addresses copyright in individual contributions. Separate access agreements
and the project's distribution commitments still need review.

1. The PI and university should identify what the award will deliver, which
   work predates its inclusion and which enhancements use award support.
   Reconcile the proposed Rust source release, translations, Fortran probes
   and patches with the current OSDMP. Record agreed changes with NASA
   under GCAT 1.3.5. If the objective or scope changes significantly,
   obtain prior written approval from the NASA Grant Officer under GCAT
   1.1.10. Keep the decision with the award records.
2. Check the federal license rights in GCAT 1.3.2 for software and
   documentation first produced or acquired under the award. Identify earlier
   contributions and any terms limiting redistribution. Record the basis
   for releasing each affected component.
3. Under GCAT 1.4.8, acknowledge NASA support and identify the award on
   material resulting from it. For example, once the work is confirmed,
   use “NASA supported the WEPP-Forest work described in this release
   under award 80NSSC26K0800.” Narrow this to the supported work.
   For results outside journal articles and papers, also include the
   following award disclaimer.

   > Any opinions, findings, and conclusions or recommendations expressed
   > in this material are those of the author(s) and do not necessarily
   > reflect the views of the National Aeronautics and Space Administration.

Retain the separate [I-CREWS acknowledgment](../NOTICE) for NSF grant
OIA-2242769. Its funding amounts refer to the full I-CREWS project.

Use the executed award and amendments, the current approved OSDMP and
division guidance when applying [NASA's January 2026 grant terms](https://www.nasa.gov/wp-content/uploads/2026/01/nasa-gcat-january-2026.pdf),
[SPD-41a](https://science.nasa.gov/wp-content/uploads/2023/08/smd-information-policy-spd-41a.pdf),
[SMD guidance](https://science.nasa.gov/researchers/science-information-policy/)
and the [policy FAQ](https://science.nasa.gov/researchers/science-information-policy_faq/).

## Which software and who manages it?

The deliverable is the versioned `wepp-forest-rs` source and CLI for hillslope
and watershed modeling, including hillslope water quality. The source release
should include the locked dependencies' metadata, imported code, build
instructions, runnable examples, regression tests and documentation of model
assumptions and limitations. Record the source, build target and checksum
for each distributed binary. The [release guide](../release/README.md)
describes the proposed bundles.

- **Roger Lew, University of Idaho**, maintains the Git
  history, reviews contributions, tests candidates and records licensing,
  attribution and release evidence. Report problems through the
  [contribution guide](../CONTRIBUTING.md). No maintenance term is promised.
- **Award principal investigator and authorized university officials** confirm
  the additional deliverable, identify any covered enhancements, document
  restrictions, arrange approval and reporting, and retain records with the
  award. Record the funding acknowledgment, publication dates,
  responsible contacts and any agreed deviations in the
  award record before relying on this plan.
- **Release maintainer** prepares the cleared public source, tag and archives,
  verifies public downloads and records the identifiers in the release notes.
  Keep each cited release available. Publish corrections as new versions.

## Release checklist and evidence

| Item | Status and evidence to retain |
| --- | --- |
| Award alignment (§§ II, III.G, VII) | Pending. Retain the scope decision and applicable version of the OSDMP. Identify covered work, restrictions and release dates. |
| Rights and access (§§ II.C, III.D) | [License](../LICENSE), [notices](../NOTICE) and [provenance](attribution.md) recorded. The maintainer confirmed clearance for the existing repository and its history, including diagnostic inputs and Fortran excerpts. Review additions and separately distributed artifacts before publication. |
| Participation (§ III.D.iv) | [Code of conduct](../CODE_OF_CONDUCT.md) and [contribution guide](../CONTRIBUTING.md) included. Verify issue and contribution access from outside the organization after opening the project. |
| Source access (§§ III.D.v, VII.C–D) | Verified anonymous GitHub access at `378acf8`. Record the tag, immutable commit, build environment, commands and test results. |
| Reproducibility (OSDMP § 2) | Use Git, automated tests, documentation and semantic versions. Map each Cargo version to the dated artifact tag and source commit. The project commits to providing a containerized environment for reproducibility. Test the [optional reproducibility container](../release/README.md#optional-reproducibility-container) and preserve the environment and run instructions. |
| Citation and preservation (§§ III.D.vii, III.I) | [Citation metadata](../CITATION.cff) included. The [1.3.2 record](../release/records/wepp_forest_rs_261221.json) starts the Zenodo archive. Verify the version DOI, contents, license and authors against the tested source. Record the DOI and separate checksums for the Zenodo snapshot and the vendored Corresponding Source download. |
| NASA reporting (§§ III.D.vi, III.E) | Pending award review. Arrange NASA software catalog reporting and any required new technology disclosures through the institution and [NASA's reporting system](https://invention.nasa.gov/). Record confirmations separately. Check investigator identifiers under § III.H. |
| Supporting science (§§ III.C, III.F, VII.A–B) | The submitted plan calls for HydroShare and Zenodo for final datasets and outputs, and NASA Earthdata listings for data and tools. Identify the inputs, outputs, units, licenses, DOIs and matching code. Document CSV or NetCDF exports and ODM2 metadata for model time series. |

### When to release

For covered research software supporting a peer-reviewed paper, plan an
open-source release no later than publication. Release other covered research
software by the end of the award period to the extent practicable and allowed.
Check § VII.C.ii for enhancements to pre-existing software. Document restricted
components and seek award-specific guidance early if rights limit release.
Release scientifically useful simulation data supporting a paper at publication
and address remaining scientifically useful award data by award end. Apply the
award and division rules for archiving, metadata, accessibility and any
exceptions. Mission-specific obligations in § VI require a separate assessment
if applicable.

### Why AGPLv3?

SPD-41a § III.D.iii recommends a widely accepted permissive license where
other restrictions allow. This project includes a translation of
[WEPP-WQ Fortran](attribution.md#wepp-wq-fortran) under GNU AGPL version 3.
The project uses [AGPL-3.0-only](https://opensource.org/license/agpl-v3),
an OSI-approved copyleft license. This choice preserves the upstream terms.
No Apache or MIT alternative is offered for the combined work. Reconsider
licensing only after checking the actual grant for each affected contribution.
A license change for one upstream repository would not by itself change the
terms of unrelated contributions.

## Before distributing a release

Review the exact public candidate, reachable history, tags, attachments and
other resources included in the release. Keep confidential
approval records outside the public tree. Do not rely on deleting a file
in the latest commit to remove it from history.

1. Confirm permission for nonfederal Forest contributions, WEPP-WQ,
   third-party code and modifications against the [source history](attribution.md).
   Retain Srivastava's permission record. Check for separate agreements
   covering underlying source, Fortran probes and patch context. Preserve
   original notices. Review the target-specific dependency licenses and
   bundle the required attribution and license texts.
2. Review the [diagnostic archive](../diagnostics/hillslopes/README.md),
   examples, research data, compressed inputs, figures and model outputs for
   redistribution terms, private locations and identifying project details.
   A station coordinate can be public climatology. Confirm the source and
   permitted use before classifying any location. Scan the candidate and its
   history for secrets, including binary or compressed material separately.
3. If material cannot be shared, prepare a cleared export with approved
   examples and privately preserve the original research record. The
   [road](../tests/fixtures/run-files/road.run.toml) and
   [McCall](../tests/fixtures/run-files/mccall.run.toml) tests depend on
   archived inputs. [Event replay](../src/event.rs) embeds
   [climate](../examples/p23-day94/p23.cli) and
   [state](../examples/p23-day94/state.rs) in the executable.
   Some unit tests also compile data from work packages.
   Replace withheld fixtures with reproducible equivalents and rerun the
   suite. Do not publish a source tree that omits required build inputs.
4. From a clean copy, follow the [release checks](../release/README.md).
   Include exact commands, initial conditions, simulation periods, units
   and limitations for the examples. Check the archived copy again after
   download. Record what requires optional external reference material.
5. For binary distribution, provide the matching Corresponding Source in
   accordance with [AGPL §§ 4–6](../LICENSE), including required build scripts
   and notices. For a modified program supporting remote network interaction,
   offer those users access to its Corresponding Source under § 13. Review
   the deployed integration separately. The license does not automatically
   apply to every external service or dataset.

## Preliminary checks on December 15, 2026

The working copy based on `726e56d` passed 455 tests from a clean
source export with cached Cargo dependencies. Three additional replay
tests need external histories. On Linux x86-64, the native release build
and the offline container run produced byte-identical CSV for all 1,095
days of the bundled hillslope. The file including its header had SHA-256
`41919efb98fdf22216324ed843c6a0c2fbc83f92214dd52c389f2d3789e115be`.
These checks establish reproducibility for this example only.

### Initial inventory

The screening baseline is `726e56d19c6bed9bda4dae1c7cc9fa771b6c2dce`, a local
development snapshot. It contained 1,674 hillslope controls, 24 files ending
in `.for` or `.f90`, 104 `.diff` or `.patch` files and an agricultural
management input ZIP. These counts describe material to inspect, without
judging ownership. A text search found latitude and longitude headers in
1,382 distinct file contents and possible local home paths in 21. Review
the locations and identifiers before sharing. Gitleaks 8.30.1 found no
matches in the local and remote main histories, the diagnostic files or
the initial source export with nested archive scanning enabled. This
screening cannot establish rights or rule out confidential content.
Repeat the review on the actual release candidate.
