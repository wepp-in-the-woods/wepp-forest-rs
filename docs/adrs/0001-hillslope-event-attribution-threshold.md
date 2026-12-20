# Hillslope event attribution threshold

**Decision, 2026-12-19.** Provide `routing.hillslope_event_threshold_kg` as a watershed run-file parameter. Its unit is kg of dry sediment exported at one hillslope foot on one simulated day, summed across particle classes. Sources meeting the threshold retain their label throughout subsequent routing. Physical and pollutant transport use all events.

**Rationale.** Large hillslope losses can dominate total sediment export. Avoiding labels for small source events may reduce persistent downstream mixing work. A cutoff per transport interval or particle class would change eligibility with storm timing or grain size. Removing small stocks downstream would erase portions of events already selected for tracking.

**Provenance.** The requester proposed comparing 10 and 100 kg with exact tracking available at 0 kg, then directed that both cutoffs be evaluated before selecting a default. Codex implemented the parameter and ran the comparison. The omission default remains 0 kg during evaluation. No nonzero default has been approved.

**Consequences.** Positive cutoffs reduce the attributed numerator in annual delivery and both ratios. They can suppress all tracked export from a small source. Keep both full hillslope LOSS denominators and record the threshold in annual Parquet metadata so readers can distinguish estimates. [Measurement and per-hill effects](../work-packages/20261219_hillslope_event_threshold/package.md).

**Amendment, 2026-12-20.** After reviewing the 10 kg and 100 kg archive trials, the requester chose opt-in hillslope source routing. Set `routing.trace_hillslope_sediment = true` to request the annual source report. The threshold still defaults to zero within enabled runs. Daily channel exchange and pollutant reports have independent controls. [Default-path verification](../work-packages/20261220_optional_hillslope_tracing/tracker.md).
