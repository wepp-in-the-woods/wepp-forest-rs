# Continue the Rust port for one checkpoint

Work in /workdir/wepp-forest-rs with one integration owner. This prompt replaces the previous open-ended continuation. Finish one decision and stop. Use this handoff as context.

## Delegation and model selection

- Default to solo work. The integration owner may make at most two short assignments per checkpoint, with one helper active at a time. A reviewer or a follow-up counts as an assignment. Only the owner delegates. Use shell scripts for repeatable comparisons and log extraction.
- Choose the least costly available model and reasoning effort adequate for the assignment. A lightweight model can verify a manifest or identify missing output keys. A standard coding model can make a localized parser fix or add a regression. Reserve a stronger reasoning model for conflicting evidence, numerical behavior across routines, or a promotion decision. Select the model explicitly when the interface supports it.
- Give each helper a fresh, minimal brief with the SHA, relevant paths, one question, a round allowance, and a return condition. Ask for a result, decisive numbers, and a reproducible command or diff in at most 150 words. Assign each experiment to one agent.
- The owner owns integration and publication. For a scientific behavior change or a decision to push, a stronger model reviews the narrow diff and independently checks the decisive observation against the reference. A capable supervising owner can do this directly. If the owner is running on a lighter model, reserve one assignment for that review. If the evidence conflicts, record the disagreement and hold promotion.

## Next decision: Fractious hill 143

Private main incorporated candidate `47a8a6b` at `e8e5914` and preserved the earlier continuation commit. The promotion is complete. Start from this merge or a verified descendant. Read AGENTS.md and the Fractious checkpoint section in README.md.

Identify the first model state that explains the largest daily sediment deficit on hill 143, then stop with the measured discriminator. Begin with the completed 145-hill joint replay at `/workdir/m5-fractious-joint-checked`. Its native and Rust pass producers cover 14,245 dates. Across the full history hill 143 supplied about 129,560 kg less sediment in Rust. The 552.40 kg gap on January 10, 1995 is a separate same-pass watershed comparison.

1. Verify the executable hashes and input manifest in the joint report. Compare the two staged H143 passes by date. Report the worst signed sediment difference, its five class contributions, and the surface volume in m³ from each producer. Reuse the existing reports and passes.
2. An earlier diagnostic build points to January 10, 1999 (1999/010). Test that lead against the promoted run. On that earlier build Rust entered SOIL with a 0.10361 m frost front and zero thaw depth, while Forest entered with a 0.10899 m front and 0.06405 m thaw depth. Check whether this switches the morning erodibility adjustment on the identified date. Record the post-WINTER state separately because PARAM reads it later.
3. If a trace is needed, rerun only the original P143 deck with its own sidecars and one date-filtered probe. Preserve the model inputs and label any matched-operand experiment. Use b96bfced for the dated hill control, b84898a for mixed-snow behavior, and 2219599f for the independent watershed comparison.
4. Finish with the promoted SHA, date, first divergent operand, both measured values and units, evidence path and one next action. The completed watershed matrix is available for a future behavior change.

## Weekly quota warnings

Apply the lowest remaining-allowance warning visible to the agent or reported by the user, including at startup. These rules override the round budget and the instruction to finish a checkpoint. The owner monitors warnings for the whole team. A helper that sees one reports it immediately and ends its assignment.

- Below 25% weekly allowance, end delegation immediately. Interrupt any active helper; do not wait for a final report or send a follow-up. The owner may use one brief solo check of existing evidence to record the current SHA, validation status, and next command. Write the handoff and end the session.
- Below 10%, skip even that check. Use facts already in hand for a brief handoff and stop. Below 5%, stop immediately with a one-line status. Leave any running native replay to write its log without model polling.
- Resume only on the user's explicit direction after the warning or quota reset. If quota telemetry is unavailable, keep the shared round cap in force and honor any warning the user relays.

## Consumption and stop rule

Use one checkout and one existing replay at a time. Redirect long command output to files. Return counters, exact error signatures and a few relevant lines; keep each tool result under about 500 tokens. Batch independent checks. Let native programs run without model-driven polling. A long replay can finish in the shell across sessions.

Share a soft limit of 12 model/tool rounds across the owner and all helpers combined. When delegating, allocate from the remaining rounds and reserve at least two for review and disposition. If the checkpoint needs more investigation, write a short handoff with the next discriminator and stop. End at the first verified promotion, documented hold, or identified running validation. Do not start a second increment. Final reply under 150 words: candidate SHA, disposition, decisive measurements, evidence path and the one next action.
