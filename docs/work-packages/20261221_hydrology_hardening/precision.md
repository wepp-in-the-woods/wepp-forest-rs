# H01–H02 · Bounded repeat and precision decision

On CPU 6, the [repeat](base.csv) gave median / p95 / worst / pooled
native wall ratios of 5.903 / 64.697 / 65.462 / 9.954 for frozen,
1.006 / 3.359 / 3.508 / 1.045 for A04 20 m and 2.311 / 3.389 /
3.521 / 1.546 for A04 5 m. See [per-deck comparisons](base-scores.csv).
All completed. The P11 time problem and fixed mesh cost reproduce.
The 20 m median crossing unity is within the measured variation.

## Stock experiment

The pinned openWEPP direct runtime (ce22bcd2, storage and runoff) does
not own this column. See Forest b96bfced src/perc.for and src/purk.for
for bottom conductivity, saturation order, REAL postings and the inherited
trace clearing below 10⁻¹⁰ m. Its physical rationale is unknown. No
cutoff was changed. This is a Rust precision investigation.

[Drift](drift.csv) uses committed stocks either side of percolation,
evaporation and drainage and the actual boundary fluxes. Depths multiply
by the promoted REAL OFE area. Positive error means unspent water.
The ET debit column is the signed stock decrease **inside the evaporation
call**. It excludes later plant uptake and can be negative from intercepted
water returned to soil. It is not the hill ET flux. Supply includes
internal lateral receipts. Never sum these diagnostics as external inputs.

On frozen 1641 year 11 days 066–072, all 504 postings had zero input.
The early percolation discrepancy was −0.000145945 m³ (95.8% of
the hill error), hour 24 added −0.000006463 m³, and the drain step
and evaporation call changed no stock. Deep export totaled 0.413717950
of the 0.496207367 m³ external expenditure. The remaining +7.19 × 10⁻⁸
m³ discrepancy spans the daily uptake and REAL export conversions.
All 168 OFE 2 updates reported drainage without changing the layer vector.
At 11/066 hour 1 the last layer held 0.008558768779039383 m against
0.00855871383100748 m field capacity, no ice, effective K
2.8333162482852003 × 10⁻⁹ m/s. The available depth divided by 24
gave 2.289501255248183 × 10⁻⁹ m in REAL and 2.2895013292630515 × 10⁻⁹
m in double. The upper layer replenishes the bottom concurrently.
Summing all paired layer changes independently gives +5.43 × 10⁻¹⁴ m³
error with wider postings. The single-donor unit test isolates the
simpler sub-ULP case without upstream supply.

[Scratch column](column.rs) also advances a second full history with
f64 liquid and transfers during bottom-up percolation. It promotes the
REAL parameters and bottom K, narrows deep and layer values for existing
consumers, and restarts from REAL on a drainage mutation or new day.
This bounded experiment only covers the two non-WQ decks. The audit
always reads committed layers. No unreported inventory enters the balance.

**Reject the partial widening.** It reduced the weekly error to
+5.44 × 10⁻⁷ m³ but still missed by a factor of 11. On
[1641](precision-1641.csv) union drift went from +0.00409 to −0.00624 m³.
On [485](precision-485.csv) the frozen −5.51141 m³ includes −3.13749
in percolation and −2.36031 in subsequent drainage. The trial left
−5.20842 m³. Drainage often changes the column, forcing early narrowing.
On 2004/345 OFE 3 discharge changed from 49.44323 to 49.43724 m³.
The two histories retained all wet, detachment and shear decisions.
Neither satisfies the gate. Next isolate f64 drainage, ET, frost and
lateral transfers together with an authoritative liquid column across
days. Audit unrounded exports before the report conversions. No numerical
change lands in the model here.
