# Historical RAP hold on negative root mass

**[Resolved in both models](rap_parity.md).** The following evidence describes the original failure.

**Confirmed in native Forest 079bda22545a6744689a073a6e24c19907361153.**
The [MIPA P1 input](../../../diagnostics/hillslopes/cloud/mi/mipa-rap-20261103/wepp/runs)
at Rust e75b0fa5d59694498bc6deed9a651f6dd63e4262 uses Saint Maries,
1986–2020, two OFEs, V9005 soil with KSFLAG 0, management 98.4,
hourly balance and no chemistry. Use all files, including cancov.txt,
simfire.txt, firedate.txt and p1.cov. Fire is scheduled for June 1,
2005. The failure occurs before fire.

Two complete runs produced identical dynamic traces. Both runs
reported success. Of 25,568 GROW rows, two have negative RTMASS,
the total root stock in kg/m² defined in src/ccrpout.inc.
The [trace excerpt](rap_growth.txt) gives tag, OFE, year, Julian
day, canopy fraction, height, shoot mass, root mass, depth, LAI
and maximum root depth.

| OFE | Jan 30, 1986 | Jan 31 | Feb 1 |
| --- | ---: | ---: | ---: |
| 1 | 0.500000000 | −0.0351132676 | 0.00958097540 |
| 2 | 0.500000000 | −0.0348292738 | 0.00972297229 |

On day 31 OFE 1 canopy drops from 0.90 to 0.334000021. Shoot
mass falls from 0.164470345 to 0.0290332567 kg/m².
[GROW_RAP](https://github.com/wepp-in-the-woods/wepp-forest/blob/079bda22545a6744689a073a6e24c19907361153/src/grow_rap.for#L662-L768)
sets RTMASS from the new shoot mass times the root-to-shoot
ratio 0.33. It copies this new value into RTMASY, then adds
the change in shoot mass times 0.33 again. With unchanged shoots
the next day, the second term vanishes. Negative total root mass
violates the nonnegative live stock invariant. The specialized
[compatibility contract](https://github.com/wepp-in-the-woods/wepp-forest/blob/079bda22545a6744689a073a6e24c19907361153/docs/contracts/specialized-revegetation-consumer.md)
preserves reference arithmetic. Resolve the root update and its
depth and partition consequences explicitly before porting it.

## Reproduce

Run in Bash from the Rust root with FOREST set to a Forest checkout
containing the merge. The optional observation flag is the only
addition to the input directory.

```bash
set -eu
export PATH=/usr/bin:/bin:$PATH FC=/usr/bin/gfortran
work=$(mktemp -d)
git -C "$FOREST" archive 079bda225 src fpm-src | tar -xC "$work"
(cd "$work/src" && make clean && make -j12 wepp && make -j12 wepp_hill && make prepare_watershed_includes)
cp -a diagnostics/hillslopes/cloud/mi/mipa-rap-20261103/wepp/runs "$work/"
mkdir "$work/output"
(cd "$work/runs" && touch wepp_observe.on && ../src/wepp_hill <p1.run >../log)
log="$work/runs/wepp_rap_dynamic.csv"
awk '$1=="GROW" && $3==1986 && $4>=30 && $4<=32' "$log" | sed 's/[[:blank:]]*$//' > "$work/actual"
diff docs/work-packages/20261213_hillslope_support/rap_growth.txt "$work/actual"
awk '$1=="GROW" && $8<0 {print; bad++} END {exit (bad>0 ? 1 : 0)}' "$log"
```

The final command must fail on this parent. Rust 7bfac16 stops at
the unsupported conductivity policy before simulating a day.
