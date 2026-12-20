# Qualify the hillslope event threshold

## Progress

- [x] Route new hillslope source labels through a configurable daily mass cutoff. Preserve the physical sediment solution and existing source stocks.
- [x] Compare the full 46-year project at 0, 10 and 100 kg, read back the annual table, record event counts and physical parity.
- [x] Retain zero pending user evaluation, update user guidance and verify routing modes and invalid parameters.

## Decision log

Use daily hillslope-foot export as the event mass. Applying a cutoff to the 600-second mass or each particle class separately would make the result sensitive to event timing and composition.

The requester asked to evaluate both candidates before a default decision. Preserve zero when omitted.

## Surprises and discoveries

Of 75,921 positive hill-days, 10 kg excludes 16.28% and 100 kg excludes 33.22%. Their masses are respectively 0.00295% and 0.05861% of the total.

## Outcomes and retrospective

All three 46-year trials and artifact comparisons passed. [Results](../../package.md#measured-outcome) quantify the runtime and local accuracy tradeoff. Keep the omitted value at zero pending user evaluation.
