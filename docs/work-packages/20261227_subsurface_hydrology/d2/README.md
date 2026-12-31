# D2 vertical interface

27 December 2026 UTC · [Campaign](../package.md) · [D1 stocks and clocks](../d1/stocks.md)

## What switches?

Forest `86924d1f` [PERC](https://github.com/wepp-in-the-woods/wepp-forest/blob/86924d1f7728f2d5676e8e0584d0e38326ce1508/src/perc.for#L131-L176) describes a saturated lower interface. [PURK](https://github.com/wepp-in-the-woods/wepp-forest/blob/86924d1f7728f2d5676e8e0584d0e38326ce1508/src/purk.for) has already processed the receiver. Either (S + ice)/U at 95% can force full conductivity. U excludes the wilting reserve. [WATBAL_HOURLY](https://github.com/wepp-in-the-woods/wepp-forest/blob/86924d1f7728f2d5676e8e0584d0e38326ce1508/src/watbal_hourly.for#L703-L723) instead tests liquid below at 100% for lateral support. Room omits this support condition throughout. The exact 95% cutoff has no independent physical justification here.

The [native probe](native.for) calls both pinned routines on two 100 mm cells with 31.25 mm limits, a non-draining receiver and small enough K to keep the daily excess cap inactive. The [16 cases](native.csv) verify each debit and credit within one REAL spacing of the limit. With donor ratio 0.5, exponent 4 and K 0.036 mm/h, expected transfer jumps from 0.00225 to 0.036 mm. The [Room probe](cross.csv) on the actual Cedar opening reproduces 0.162152 → 2.309841 → 2.309841 mm. With donor near 95%, crossing its trigger raises request from 24.190 to 32.400 mm but there is only 2.310 mm of space. Both trigger tests change requests. Only some requests change realized transfers.

The historical [clock sweep](../../20261226_hourly_snowpack/surface/clock.csv) prescribed 223.877695 mm intake over 48 h and spread it uniformly within each hour. At both 60 and 30 s the unavailable debit was 0.0000169914 mm, under 0.004% of the 0.428262 mm change. Intake cannot respond to a new moisture state in that test.

## Experiments

Both = archived Room. Donor and receiver retain only the named trigger. Power removes both, bounds the donor ratio at one and keeps the 0.002 floor. These three retain the same lateral demand, proportional sharing, upward redistribution and space constraint. Series applies Power to the two half-cell resistances in series, with a common donor wetness multiplier. For thickness d and current vertical conductivity K, use (d₁+d₂)/(d₁/K₁+d₂/K₂) times a unit downward hydraulic gradient. A zero conductivity blocks the contact. This assumes equal pressure heads, without evidence of a capillary gradient. Frost changes each material K as supplied by the existing model. Ice occupies receiver space and offsets field capacity. Retain the separate historical bedrock rule. A full lower cell can pass the amount released to its outlet in the same step.

[Column checks](contacts.py) include the 2.5 mm/h hand result for 100 and 50 mm layers with K of 10 and 1 mm/h. [Limits](limits.csv) separate gross downward flux from net storage change at zero and unit gradient as the receiver freezes and thaws, including a sealed base. These are stock tests. Coupled histories retain active frost.

Run from the repository root after D1, with `work` the D1 scratch directory. Use a fresh D2 folder.

```sh
set -eu
d=docs/work-packages/20261227_subsurface_hydrology/d2
p=.venv/bin/python
w="$work/d2"
mkdir "$w"
bash "$d/native.sh" "$w"
"$p" -B "$d/contacts.py" "$w"
/usr/bin/time -v "$p" -B "$d/replay.py" "$w" >"$work/d2.log" 2>&1
"$p" -B "$d/measure.py" "$w"
"$p" -B "$d/attribute.py" "$w"
```

[Build and run](replay.py) uses the archived D1 sources and inputs. [Binary hashes](binaries.sha256) identify the eight private builds. [First contacts](first.csv) record year, Julian day, one-based OFE and hour, zero-based layer, both entering stocks and the two realized flux pairs on identical stocks in m. A missing row means no changed pair. [Runs](runs.csv) report timings, pass hashes, maximum distributed audit magnitudes and mean July–September totals in mm. [Daily changes](changes.csv) include spin-up, in mm, with the first changed date and both values at the largest difference. Ignore worst dates when no day changed.

[Storms](storms.csv) use mm over the hill. Prior starts October 1, sept is September 30 close and opening is the previous day close. Soil includes ice above the reserve. Peak is the maximum hourly sum of terminal surface and lateral depths in mm/h from event start. Delivery also includes daily baseflow. The uniform planes have forty 2 m columns with 1 m surface strips. The six actual hills keep their OFEs and 2 m target. Standard is paired separately.

[Attribution](attribute.csv) crosses the rule used to generate the entering history with the rule applied to the storm. The [independent calculation](attribute.py) fixes local hourly intake, ice and signed ET adjustments for each history and recomputes all lateral receipts. It caps and reports unavailable water. Only matched rows check reconstruction. Crossed rows isolate direct soil effects conditional on those inputs. Differences in full coupled histories also include feedback to intake and ET.

## Decision

Carry Series into the directional test. It honors a slow receiving material and removes both discontinuities. This is a contact hypothesis, with no claim of improved discharge. The inherited floor has a kink where the power reaches 0.002. The unit upper bound and room and supply limits also have kinks but no finite jump in the realized flux. Keep the basal daily cap separate.

- All 64 new histories and 16 archived controls completed. Distributed daily audit magnitudes reached 2.94 × 10⁻¹⁰ m³ or less, with absolute cumulative drift below 7.61 × 10⁻⁸ m³. Standard rounding is separate. Of 64 alternatives, 52 logged a differing flux. Neither mode changed Blackwood 501. On 581, January 1, 1980 hour 1, OFE 1 layer 2 (zero based), Series reduced downward flux from 8.10734 to 4.09051 mm with the same 0.24991 mm lateral draw.
- The distributed Cedar plane exported 5.91376 mm laterally on October 26–27 with hourly Room. Donor alone gave 5.90990 mm from January 1980 and 5.91386 mm when applied only during the event. Power gave 5.925 and Series 5.925 mm after full spin-up. The 60–30 s jump is a clock interaction with the receiver switch. It does not measure the effect of removing that switch from the hourly model.
- On Cedar 341 the first Donor change was January 3, 1980 hour 24, OFE 1 layer 7, downward 5.474 → 0.806 mm. September 1999 close rose by 0.417 mm and November 25 opening by 0.332 mm. Changing just that day's rule on the original inputs left terminal lateral at 15.354 mm. The full history raised delivery by 0.332 mm, mostly surface. Corresponding delivery increases on 601 and 421 were 0.280 and 0.118 mm.
- Blackwood plane December lateral increased by only 0.006 mm with Series and January 1 surface by 0.002 mm. The historical 5.29 and −2.72 mm changes involved soil spacing. On 581 December lateral fell 0.181 mm. Flood-day delivery on all three actual Blackwood hills changed by less than 0.001 mm. These hills do not establish outlet sensitivity.

The conditional storm check covers the four trigger combinations on distributed histories. The trace substitutes basal conductivity in the last layer, so it cannot independently reconstruct the Series resistance there. Matched maximum layer error was 4.17 × 10⁻¹³ mm or less, maximum absolute event balance error 2.34 × 10⁻¹² mm and unavailable debit zero. Actual coupled input and ET remain free to change.

Scratch `/workdir/scratch/forest-subsurface.pMVG3G/d2`. Build and replay took 279 s wall, measurement 30 s and attribution 3.54 s. The native check was built in sibling `forest-test` after adding the include path. Verify the hashes from the D2 scratch directory with `sha256sum -c` on the saved manifest for this build.
