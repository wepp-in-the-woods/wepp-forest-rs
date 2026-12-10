# Continue the Rust port for one checkpoint

Work in /workdir/wepp-forest-rs with one integration owner. This prompt replaces the previous open-ended continuation. Finish one decision and stop. Use this handoff as context.

## Delegation and model selection

- Default to solo work. The integration owner may make at most two short assignments per checkpoint, with one helper active at a time. A reviewer or a follow-up counts as an assignment. Only the owner delegates. Use shell scripts for repeatable comparisons and log extraction.
- Choose the least costly available model and reasoning effort adequate for the assignment. A lightweight model can verify a manifest or identify missing output keys. A standard coding model can make a localized parser fix or add a regression. Reserve a stronger reasoning model for conflicting evidence, numerical behavior across routines, or a promotion decision. Select the model explicitly when the interface supports it.
- Give each helper a fresh, minimal brief with the SHA, relevant paths, one question, a round allowance, and a return condition. Ask for a result, decisive numbers, and a reproducible command or diff in at most 150 words. Assign each experiment to one agent.
- The owner owns integration and publication. For a scientific behavior change or a decision to push, a stronger model reviews the narrow diff and independently checks the decisive observation against the reference. A capable supervising owner can do this directly. If the owner is running on a lighter model, reserve one assignment for that review. If the evidence conflicts, record the disagreement and hold promotion.

## Next decision: January 9 thaw on Fractious hill 143

The promoted model checkpoint is `e8e5914`. Across 14,245 matched pass dates, the largest daily Rust-minus-Forest sediment deficit on hill 143 was −130,564.51 kg on January 10, 1999. The five class differences were −7,171.26, −19,127.71, −49,647.15, −44,175.44 and −10,442.95 kg. Rust produced 681.645 m³ of surface runoff and Forest produced 643.166 m³.

The January 10 morning SOIL trace already identifies the erosion switch. Rust entered with frost/thaw depths of 0.10361/0 m and set both interrill and rill freeze factors to zero. Forest entered at 0.10899/0.06405 m and retained both factors at one. Later, PARAM saw a thawed surface in both runs. The post-WINTER frost/thaw depths were 0.10000/0.06000 m in Rust and 0.10000/0.07000 m in Forest. Reuse the original deck, probe and daily traces in `/workdir/h143-checkpoint.vYRwe4`.

1. Compare only hill 143 on January 9, 1999 (1999/009), using the original inputs and dated Forest hillslope control b96bfced. Preserve the preceding weather and soil history to initialize both models. Use scratch for instrumentation.
2. Capture the entering state, then the frost and thaw depths after each hourly winter update. Align records by hour and routine boundary, including hours when an update is skipped. Check the closing state against the January 10 morning SOIL observations above.
3. If the January 9 entering states already differ, record that boundary and the preceding date needed to continue. Otherwise locate the first hourly update that creates a different surface classification or thaw depth large enough to explain the January 10 switch. Compare its entering operands and outgoing state in both engines.
4. Stop after recording the date, hour, routine, both depths in metres, and one discriminating next check. This checkpoint requires no watershed replay or model change.

## Weekly quota warnings

Apply the lowest remaining-allowance warning visible to the agent or reported by the user, including at startup. These rules override the round budget and the instruction to finish a checkpoint. The owner monitors warnings for the whole team. A helper that sees one reports it immediately and ends its assignment.

- Below 25% weekly allowance, end delegation immediately. Interrupt any active helper; do not wait for a final report or send a follow-up. The owner may use one brief solo check of existing evidence to record the current SHA, validation status, and next command. Write the handoff and end the session.
- Below 10%, skip even that check. Use facts already in hand for a brief handoff and stop. Below 5%, stop immediately with a one-line status. Leave any running native replay to write its log without model polling.
- Resume only on the user's explicit direction after the warning or quota reset. If quota telemetry is unavailable, keep the shared round cap in force and honor any warning the user relays.

## Consumption and stop rule

Use one checkout and one existing replay at a time. Redirect long command output to files. Return counters, exact error signatures and a few relevant lines; keep each tool result under about 500 tokens. Batch independent checks. Let native programs run without model-driven polling. A long replay can finish in the shell across sessions.

Share a soft limit of 12 model/tool rounds across the owner and all helpers combined. When delegating, allocate from the remaining rounds and reserve at least two for review and disposition. If the checkpoint needs more investigation, write a short handoff with the next discriminator and stop. End at the first verified promotion, documented hold, or identified running validation. Do not start a second increment. Final reply under 150 words: candidate SHA, disposition, decisive measurements, evidence path and the one next action.
