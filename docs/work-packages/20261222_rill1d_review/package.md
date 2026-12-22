# Technical review of RILL1D

**Archived research.** [Sediment recovery](../../backlog/20261222-sediment-recovery.md)
is a separate scientific question outside the hydrology campaign.

22 December 2026 · Started at c4d661be on the distributed hydrology branch.

Review the user-supplied [Papanicolaou et al. (2010)](https://doi.org/10.1029/2009WR008486)
article against its own equations and evidence, then address implications
for the [mineral fate experiment](../20261222_mineral_fate/decision.md).
Keep the supplied PDF outside Git. Separate printed relationships,
independent checks and proposed Forest tests. This literature review
makes no production change or mesh decision.

**Review complete. Mesh selection remains on hold.** Read the [full review](review.md)
or copy [review.html](review.html) alone for offline use. Its two figures
reconstruct the constriction test and compare common critical shear
stresses with values chosen separately for each run.

Retain the transient sediment balance. Use the paper's active layer as
a hypothesis for accessible material. The published algebra has sign
and porosity inconsistencies. The original Fortran was unavailable.
The [next experiment](review.md#8-recommended-next-experiment) starts
with a finite, tagged deposit on an inert bed. Vary load at sustained
discharge before introducing a dry gap. Check contact time, remaining
stock and shared spare capacity on matched water histories.

## Verification

The [independent calculations](audit.py) reproduce the [recorded results](checks.json)
from transcribed inputs. The PDF checksum and source revisions are in
[section 9](review.md#9-reproducibility-and-sources). From the repository
root, with the project Python and Pandoc 3.1.3, run

```sh
d=docs/work-packages/20261222_rill1d_review
.venv/bin/python -B "$d/audit.py" | cmp - "$d/checks.json"
.venv/bin/python -B "$d/render.py"
```

For the optional [browser check](offline.cjs), supply absolute paths
to the installed Playwright module directory and Chrome executable.
The check passed with a single local file, networking disabled, all
nine navigation links, both figures and all four stress choices at
375 and 1200 pixels.

```sh
scratch=$(mktemp -d)
cp "$d/review.html" "$scratch/"
node "$d/offline.cjs" "$PLAYWRIGHT" "$CHROME" "$scratch/review.html"
```
