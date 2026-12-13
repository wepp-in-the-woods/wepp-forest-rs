# Diagnostic hillslope inputs

**Captured.** Capture the historical hillslope comparisons as local inputs for manual diagnosis. Start from Rust `1ff49b746af4431d0737a0ffee0e7e8259ed2465` and Forest `bebedaa5f1479f811887cfea12086733a0fdda50`. Keep earlier fixture revisions where the replay tools pin them.

Preserve each control, climate, slope, soil, management and the sidecars staged with it. Distinguish controlled changes and known rejection cases from original production inputs. Check the pinned manifests, verify the local inventory and exercise the release CLI without making these cases part of Cargo tests.


## Verification

[Inventory and staging](../../../diagnostics/hillslopes/README.md) cover 1,674
cases. Verified the individual manifests, 13 network manifests, original
23 local hashes and staging of P143, incorporate-cerebrum P1 and chemistry
P11. The latter produced 3,288 daily and 9,864 ledger rows. The workspace
suite and 25 agricultural harvest checks passed.

At the starting Rust revision, separate scratch runs with the inventory
chemistry settings completed 1,640 controls with 11,737,177 OFE-days.
[34 stops](stops.csv) record the first failure and preceding row count.
Eleven concern management or irrigation, nine conductivity, eight sediment
class supply, two climate, two soil storage, one slope and one peak rate.
See the [support investigation](../20261213_hillslope_support/package.md).

The README local replay command paired 493,448 daily keys. Its optional
historical `--validate` gate fails on Grand Lake P23 with 220 Rust and 219
Forest element records. OFE 1 on 2022 day 302 had 0.013829436 versus 0 mm
runoff. The original mounted inputs gave byte-identical Rust element output.
Against Forest `1ae4b17f0fa0d945b4b853ddbb7586feef9d5630` the largest
daily Q gap over 1,096 days was 1.8769953 mm on 2020 day 68 (2.3027809
versus 0.4257856). Totals were 441.1899331571 versus 399.601626019 mm.
Rust daily CSV uses round-trip decimals and Forest WAT Q seven decimal
places in scientific notation. Retain the historical gate for investigation.
