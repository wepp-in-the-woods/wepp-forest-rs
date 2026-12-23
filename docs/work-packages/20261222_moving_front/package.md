# Moving front and rewetting

22 December 2026. Follow the [contact decision](../20261222_contact_settling/decision.md#next-decisions)
from 35827d5e. Use the same pinned W06 and two profiles. Scratch only.

**Bounded tests complete · Mesh selection held.** [Decision](decision.md) ·
[Self-contained comparison](front.html) · [Reproduction](methods.md)

Tracking wet length removed the large early deposition on two
impermeable profiles. The receding 1641 pulse still arrives late,
and local deposition continues to shift under refinement. Finer
steps in the isolated 925 cycle exposed export before exhaustion.
No additional donor sediment left after exhaustion. Production
settings and the fixed 32 control are unchanged.

**Next** [Couple intake and storage to the moving front](decision.md#next-decision)
and test successive pulses while tracking source and class balances.

## Protocol before results

1. Keep MUSCL–Hancock on full cells. At the leading edge, carry a wet
   fraction and reconstruct depth from stored mass divided by wet area.
   Advance at the jump speed against a dry bed. Keep one funded transfer
   per face and one-step residence. Never use analytical arrival to
   drive the route. Measure volume before arrival, timing, spatial
   discharge error and balance on both dry pulses and the wet cutoff.
2. Separate wet duration at the downstream face from exchange on the
   advancing wetted area within a strip. Retain W06 local laws and both
   mineral origins. Compare the previous clear and loaded controls,
   activity by section, exposure, detachment, settling, export and
   residual suspension under grid, phase and Courant refinement.
   Require finite nonnegative inventories and relative water, section
   and source-class balances within 10⁻⁷. Report early transfers without
   a depth or time cutoff. No mesh selection on an unstable front.
3. Use W06 ponding and sediment routines for a wet–dry–rewet sequence.
   Isolate depression capture from reinfiltration. Follow water and
   every class and origin through exhaustion, retention and rewetting.
   Check adjacent floating-point values at loss of mobility. Keep
   physical assumptions separate from measured numerical behavior.
4. Keep A06, independent sites, archival qualification, toe timing and
   adoption held. Keep P11 performance as a separate investigation.
