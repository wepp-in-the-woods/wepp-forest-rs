# Internal anisotropy and lateral conductivity by depth

**Deferred concept · December 23, 2026.** Keep the existing soil-file
ratios, surface conductivity adjustment and 200 mm split. The
[Blackwood controls](../work-packages/20261223_blackwood_diagnosis/drainage/conductivity/README.md)
found little change in winter excess from lowering vertical conductivity
alone. Lower lateral conductivity improved daily NSE but reduced KGE,
worsened the seven-day flood volume deficit and increased surface runoff.

The [literature review](../work-packages/20261223_blackwood_diagnosis/drainage/literature.md)
distinguishes the depth trend of lateral conductivity from the ratio of
lateral to vertical conductivity. The [two-hill pilot](../work-packages/20261223_blackwood_diagnosis/drainage/conductivity/curve.md)
interpolated lateral conductivity exponentially between a surface value
derived from the management-adjusted upper soil and a deep value derived
from the lowest mapped soil layer. It delayed runoff on H417 and increased
the May 19, 2005 lateral pulse on H572. The proposed switch belongs with
its parameters inside `[inputs.anisotropy]` if the idea is promoted.
The production run-file reader does not accept this table.

Reconsider if independent directional measurements or paired perched
water levels and hillslope discharge can constrain the profile. Compare
profiles at equal integrated lateral transmissivity to separate the
effect of depth from the total drainage capacity. The [last-horizon
control](../work-packages/20261223_blackwood_diagnosis/drainage/README.md#next-experiment)
also remains available. Check water balance, surface return, delayed
release, flood volumes and treatment response before attributing a gain
in outlet fit to a better soil representation. The depth scale and the
influence of surface disturbance at depth remain open questions.
