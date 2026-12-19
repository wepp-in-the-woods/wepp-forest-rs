# Contributing to WEPP-Forest

Questions, documentation corrections, small reproducible examples and model
changes are welcome. Read the [code of conduct](CODE_OF_CONDUCT.md). Start
with the [run files](docs/run-files/v1/README.md), [work packages](docs/work-packages/README.md)
and [known limitations](release/wepp_forest_rs_261215_release_notes.md).

## Report an issue

Use the [issue tracker](https://github.com/wepp-in-the-woods/wepp-forest-rs/issues).
Include the exact revision, platform, command, run-file version and the
smallest input you have permission to share. Give the observed and expected
values with units, output precision and the date and location in the simulation.
For stateful failures, include the preceding forcing and initialization or a
recipe to reproduce them. State whether the expectation comes from observations,
a physical constraint or another model.

Keep security reports, unpublished site data and private project identifiers
out of public issues. Contact Roger Lew privately at
[rogerlew@uidaho.edu](mailto:rogerlew@uidaho.edu) to arrange a safe handoff.
Do not attach confidential material to the first message.

## Submit a change

1. Open a focused branch in a fork or authorized checkout. For a model change,
   identify the physical or management rule and discuss the proposed test.
   Use an existing work package if it covers the change.
2. Add a small regression for the affected quantity. Check the relevant water,
   sediment or nutrient budget. For a numerical threshold, explain its units
   and basis and test both sides and the boundary. Preserve the model's
   starting state and replay through the affected date.
3. With Rust and Cargo installed, run the following from the repository root.
   Use Python 3.11 or later for the example conversion and replay tools.
   The [optional uv environment](docs/python.md) uses Python 3.12 like CI.
   Follow [release test governance](docs/release-test-governance.md) when
   deciding which checks belong in routine discovery and which studies
   to run separately.

   ```sh
   cargo test --workspace --locked
   cargo build --release --locked
   work=$(mktemp -d)
   target/release/wepp-forest-rs run examples/delicate-game/p1.run.toml > "$work/p1.csv"
   wc -l "$work/p1.csv"
   ```

   The sample produces 1,095 daily rows plus the header. For routing, run
   the [connected example](docs/run-files/v1/README.md). Some comparison
   tests need external histories. Report which checks ran and which were
   unavailable. A Fortran build is optional for the bundled Rust examples.
4. In the pull request, describe user-visible changes and assumptions. Give
   test commands, revisions and before/after results. For numerical changes,
   report the largest daily difference and full-period totals. Separate
   model agreement from physical or observational evidence. For documentation
   changes, check links and run any changed commands.

## Source and rights

Submit only work you can contribute under the [project license](LICENSE),
GNU AGPL version 3 only. Contributors retain copyright in their original
work. Identify outside sources, authors, licenses, modifications and dates.
For translations give the repository, revision and routine or publication.
Preserve upstream notices, including the Apache terms for openWEPP.
Document data origin and redistribution terms separately. If you cannot
share an input, use a synthetic reproducer or explain how an authorized
reader can obtain it. See [attribution and source history](docs/attribution.md).
