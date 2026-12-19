# Python tools with uv

Cargo builds the model. The optional [uv project](../pyproject.toml) gives
the conversion, replay and analysis tools a local Python 3.12 environment
matching the CI interpreter series. Each checkout has its own ignored
`.venv/`. Run these commands from the repository root with `uv` on PATH.

## Start with the standard library

```sh
uv sync --locked
uv run --locked python --version
uv run --locked python tools/replay_local.py --help
```

The default sync installs no third-party packages. To run the same routine
Python tests as CI after `cargo test --workspace --locked`, reuse the debug
CLI. For a release build, substitute the path to the release executable.

```sh
WEPP_FOREST_TEST_BIN="$PWD/target/debug/wepp-forest-rs" \
    uv run --locked python -B -m unittest discover -s tools
```

CI runs Python directly. Keep routine discovery usable with the standard
library. The release-note lint test also needs the external commands listed
in the [checklist](release-checklist.md#release-note-lint). It reports a
skip if they are unavailable.

## Select the groups a task needs

| Group | Direct dependencies | Use |
| --- | --- | --- |
| `analysis` | NumPy, pandas, PyArrow, DuckDB | Read Parquet, join histories and check water and sediment budgets |
| `plots` | Matplotlib | Draw study figures and report panels |
| `geo` | Rasterio | Inspect terrain rasters and channel geometry |
| `release` | cffconvert | Validate citation metadata |

Use repeated `--group` options to combine groups. For example, validate
the citation or check that both analysis and plotting imports work.

```sh
uv run --locked --group release cffconvert --validate
uv run --locked --group analysis --group plots python -c "import duckdb, matplotlib, numpy, pandas, pyarrow"
uv run --locked --group analysis --group geo python -c "import rasterio, duckdb"
```

For a persistent working set, run `uv sync --locked --group analysis --group plots`
or `uv sync --locked --all-groups`. A later plain `uv sync --locked` removes
optional packages. Specify the groups on each `uv run` command in a recipe
so it also works in a fresh checkout.

### Check an actual report

After running the [included storm](run-files/v1/README.md#run-the-included-storm)
in a fresh directory, generate the standalone daily report once. Use the
same release executable as the storm. The audit independently reduces the
source tables and checks the annual and daily values.

```sh
out=examples/run-files/output
target/release/wepp-forest-rs totalwatsed3 "$out"
uv run --locked --group analysis python -B \
    docs/work-packages/20261218_native_reporting/audit.py "$out"
```

Expect 365 daily rows and 79 fields. If the report already exists, run only
the audit. Keep [WEPPpy reader comparisons](work-packages/20261218_native_reporting/package.md)
and pinned WEPPpyo3 extensions in their matching integration environments.
Older work packages record their original interpreters and dependencies.
Use those records to reproduce historical results.

## Maintain the lock

- [`.python-version`](../.python-version) selects Python 3.12.
  [`pyproject.toml`](../pyproject.toml) describes a tools environment with
  no installable Python package. Cargo owns the executable version.
- Add dependencies to the smallest applicable group. Review the change
  to [`uv.lock`](../uv.lock) with the manifest. Run `uv lock --check`,
  sync the affected groups with `--locked`, then exercise a real input.
  Commit the manifest and lock together. Keep CI independent of uv.
- DuckDB 2.0.1 raised an illegal instruction on import on Forest. Test
  import and the report audit on that host before lifting the 1.x constraint.
