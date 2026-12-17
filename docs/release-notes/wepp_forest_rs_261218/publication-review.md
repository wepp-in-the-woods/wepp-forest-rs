# Review of 1.2.0 draft 0.1

## Owner decision

The release request covers merging the peak work and releasing version 1.2.0. The owner has not yet approved a scientific report revision. Keep the [review copy](wepp_forest_rs_261218_release-notes-r0.1-draft.pdf) as a draft. No deployment, registry upload or WEPPpy handoff is part of this review.

## Identity and coverage

On December 17, 2026 UTC, Codex checked [the range](https://github.com/wepp-in-the-woods/wepp-forest-rs/compare/995f11f...f672459) and [register](change-register.csv). The source change baseline is 1.1.1. The [report](README.md) compares Fortran 260430 and Rust 1.0.0 with the tested 1.2.0 build and uses 1.1.1 to isolate reporting effects. The previous public report is 1.1.1 revision 1.1. PR 10 merged at 3f9d19c. Only the selected hydraulic estimator ships. The diagnostic clock and alternative erosion replay remain research tools.

## Scientific review

Codex checked event timing against the [manual results](../../work-packages/20261217_peakflow_suite/candidates.md) and the interpretation of soil return against the [original report](../wepp_forest_rs_261215/README.md). The printed Fortran event peak and the two Rust means have distinct time and source definitions. Severity, represented area, repeated dates, synthetic forcing, mixed return, omitted histories and the absence of field validation are explicit. The figure uses the original 1.0.0 intervals. Independent human scientific review remains open.

## Software review

Codex checked the [qualification](https://github.com/wepp-in-the-woods/wepp-forest-rs/actions/runs/50139711603) at f672459 and verified the three [candidate archive hashes](archive-sha256.txt), six executable hashes, roles, compiler, source, native target and run-file versions against the extracted metadata. The [packaged roles](https://github.com/wepp-in-the-woods/wepp-forest-rs/actions/runs/50141148122) at verification revision 28ed6a3 reproduced the original outputs on each native target. The [final archive checksums](SHA256SUMS) differ after adding the notes and updating sidecars and citation. The executable hashes remain unchanged. Comparisons of both downloaded sets gave zero differences.

On Linux the [historical comparison](compare.py) produced identical three CSV summaries with the local and hosted 1.2.0 executables. The run checked every previous daily field against 1.1.1. External replay skips are recorded in the [operator notes](../../../release/wepp_forest_rs_261218_release_notes.md). These are implementation checks by Codex. Independent human software review remains open.

## Disclosure review and proof

Codex reviewed the prose, figure, references and manifest on December 17, 2026 UTC. The report uses original explanations and a plot of simulated intervals. It contains no legacy source listing, embedded attachment or private observation. The comparison requires a separately supplied Fortran executable. Owner disclosure approval remains open.

The draft has 12 pages and SHA-256 `d7b775ef24cf952edc7f86455f724cf2cc904de39ad4bc39596bb813d54d34d7`. A repeated build reproduced the PDF. The title, contents and sample body pages match the layout of 1.1.1 revision 1.1. Inspection covered [source hashes](inputs.sha256), extracted text, plots, links, metadata, section navigation, page breaks and the absence of embedded files. The global and canonical release-note checks passed.
