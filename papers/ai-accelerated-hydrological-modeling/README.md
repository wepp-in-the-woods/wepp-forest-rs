# New methods for AI-accelerated research

**Reimplementing WEPP-Forest in Rust and testing competing explanations**

*Software and methods paper · Preprint draft · 26 December 2026*

*Roger Lew, University of Idaho, Moscow, Idaho*

## Abstract

We reimplemented WEPP-Forest, a Fortran model of runoff, erosion and
sediment transport, in Rust. Restrictions on redistributing core source
code and the difficulty of tracing state through Fortran `COMMON`
blocks motivated the recode. We describe how we worked with AI coding
agents on two kinds of research problem.

During the port we ran WEPP-Forest and WEPP-Forest-RS as a pair. We
used differences in their output to trace defects in both programs and
added test cases as we identified gaps in the Rust implementation.
One comparison covered 1,672 paired simulations and 12.6 million daily
records. Both programs also lost water in the same soil freezing
calculation. We found that error by checking conservation of mass.

In subsequent model development we used agents to implement competing
explanations for discrepancies with observations. At a French snow
research station, fitting one constant accounted for 92% of the
reduction in error we obtained by modeling how snow reflectivity
changes with age. The remaining benefit depended on the season.

We describe how we documented these investigations in open source
work packages and interactive reports. Within 12 days of starting the
port we had deployed the Rust model on WEPPcloud. We compare our
approach with the Bun team's rewrite of a JavaScript runtime in Rust.
Both projects used frontier AI coding agents to translate large
codebases and check the results against existing software.

**Keywords** — scientific software, AI agents, differential testing,
digital twins, multiple working hypotheses, open science, WEPP-Forest

## 1. Introduction

[WEPP-Forest-RS][repository] runs hillslope and watershed simulations
previously run with WEPP-Forest. We had access to the Fortran source,
working executables and an archive of inputs from real projects. We
also had Rust implementations of some of the same processes from
openWEPP, a previous Rust port attempt. This gave us a fairly direct
way to start the port. We could give an agent a routine to translate,
a case that exercised it and a reference calculation to check its work against.

We initially wanted to know how closely the Rust results matched
Fortran. As the port progressed, we spent more of our time figuring
out which differences justified a change and which program to change.
In one Oregon storm, for example, the programs agreed on daily runoff
to within 0.00002 mm. Tracing a difference in the peak runoff rate
showed that the Fortran program was using stale soil moisture values from
nine days earlier ([P580 investigation][p580]). We corrected Fortran.
We still had a difference in peak runoff to explain.

Section 3 describes how we used the two programs as a software digital
twin, expanded the test inputs and investigated discrepancies. Section 4
describes a second use of agents that became practical once we had a
working model. We could implement several proposed changes and compare
their predictions with observations before committing to one approach.

Both methods draw on established research practices adapted for late 2026
agentic AI human collaboration. Our interest is in
how to organize the work when a scientist can delegate much of the
implementation, testing and analysis to coding agents. In particular,
the same agent can write the code, decide how to test it and draft the
account of what it found. We describe where we obtained independent
checks, what we retained for review and what remains untested about
the approach.

## 2. WEPP-Forest and the Rust implementation

### 2.1 From WEPP to WEPP-Forest

The US Department of Agriculture and its collaborators developed the
Water Erosion Prediction Project (WEPP) model to estimate runoff,
soil erosion and sediment delivery ([Flanagan et al., 1995][wepp]).
WEPP divides a hillslope into segments called *overland flow elements*.
Each has its own slope, soil and management history. Water and sediment
leaving one segment can enter the next. In a watershed simulation,
channels receive flow and sediment from the hillslopes and route them
to the outlet. Some sediment may settle and move again in a later storm.
The [WEPP User Summary][usersum] describes the model and its inputs.

WEPP-Forest is a separately maintained version of WEPP. The
[WEPP feature lineage][lineage] documents how it developed alongside
the main releases maintained by the USDA Agricultural Research
Service's National Soil Erosion Research Laboratory (NSERL).
The US Forest Service and university researchers developed forest
applications and extensions through FSWEPP and the University of
Idaho's WEPP-UI. Several changes to winter hydrology, subsurface flow
and channel routing entered the NSERL releases.

The groundwater work followed a separate path. [Srivastava et al.
(2013)][baseflow] studied how to represent streamflow between storms.
Anurag Srivastava integrated groundwater storage, baseflow and deep
seepage with changes from NSERL version 2014.2. Groundwater and
phosphorus routines were already present in the [first WEPP-Forest
source import][legacy] on 15 May 2020. The [source audit][audit] and
[evidence ledger][history] document which features we could date from
the code and where we relied on other accounts.

WEPPcloud is a web platform for preparing, running and interpreting
watershed simulations. Subsequent WEPP-Forest development for WEPPcloud
included changes to soil water accounting and the transfer of hillslope
results to channels. WEPP-Forest also incorporated chemistry from
WEPP-WQ, which adapted processes from the Soil and Water Assessment Tool
for nonuniform slopes ([McGehee et al., 2023][wq]).

### 2.2 Reasons for the recode

We wanted researchers to be able to inspect, modify, build and
redistribute the model they used. We had restrictions on redistributing
parts of the legacy source. The [WEPP-WQ distribution][wqsource]
describes one such restriction. Under a source-access agreement the
developer distributed new routines and an executable while omitting
original WEPP source. The WEPP-Forest [software management
record][management] also describes a project plan that excluded
distribution of legacy WEPP source.

The terms depend on the contribution and the applicable agreements.
Translating code to Rust does not change that. The project's
[attribution record][credit] distinguishes US government work from
other contributions and records permission for Srivastava's work
and its Rust translations.

We also wanted to change how the program managed state. Much of
WEPP-Forest uses fixed-form Fortran, with syntax tied to column
positions and extensive use of `COMMON` blocks. Routines share storage
through these blocks. A routine can read or overwrite another routine's
state without either passing it as an argument. To identify the value
used in a calculation we sometimes had to trace writes across routines,
hillslope segments and simulated days.

Modern Fortran supports explicit interfaces and structured state.
We chose Rust for its ownership rules and because we could reuse
parts of openWEPP. In the port we could make the state a routine
updates explicit in its interface and test the routine separately.

### 2.3 Implementation and distribution

[WEPP-Forest-RS 1.3.3][release] (revision `65990305`) runs continuous
hillslope and watershed simulations, including runoff, erosion, channel
routing, sediment delivery and optional hillslope nutrient and pesticide
transport. It runs independently of the Fortran executable.

We used the Fortran source to establish branch order, numerical
precision and the sequence of state updates. We imported or adapted
openWEPP components including input readers and storm forcing, and
translated other components from Forest and WEPP-WQ
([port inventory][hills], [project notices][notice]). The project's
original work is licensed under GNU AGPL version 3 only. Imported
openWEPP components retain their Apache 2.0 terms. The notices list
other contributions and their terms.

The comparisons below span several development revisions. We list
the revisions for each study in the research record.

## 3. Strategy one — a software digital twin and parity testing

### 3.1 Paired execution

We use *software digital twin* to describe two implementations that
run the same simulation history and expose comparable intermediate
and final results. The counterpart in this study is the running
Fortran program. We have no live connection to a physical watershed
of the kind often associated with engineering digital twins
([National Academies, 2024][twin]).

The testing method is differential testing ([McKeeman, 1998][diff]).
[Eniser et al. (2024)][translation] used differences between executions
to guide repairs in language-model translations to Rust. [Coleman et
al. (2026)][fault] used fault injection to test modernized scientific
software. In WEPP-Forest, reproducing a difference sometimes required
decades of simulated history. We also had to allow for errors in the
reference.

We could assign an agent a portion of the port as soon as we had a
way to run and check that calculation. The assignment specified the
revisions, inputs, quantities to compare, physical constraints and
evidence to return. The agent could inspect the callers, translate the
routine, build both versions and isolate a discrepancy while other
parts of the Rust program were still under development.

### 3.2 Expanding the test inputs

A WEPP *input deck* includes the run control, climate, slope, soil,
management and auxiliary files for a simulation. The presence of an
empty auxiliary file can change which water balance calculation runs.
We therefore had to check how each program interpreted the deck before
comparing output.

Our [first three-year case, P1][roadmap], illustrates a limitation of
parity testing. Rust matched daily precipitation on all 1,095 dates.
Fortran produced no surface runoff in those three years. A Rust
implementation with no runoff calculation could pass a comparison
of daily runoff on P1.

We added P23, captured the weather and soil conditions entering a storm
that produced runoff and tested the storm calculation in isolation.
We then ran the full history to check whether Rust arrived at those
conditions on its own. At one stage the programs produced runoff on
the same 99 dates but differed in event volumes
([hillslope replay][hills]).

**Table 1. Selected additions to the test collection.** Cases overlap
across stages.

| Behavior | Test | Result |
| --- | --- | --- |
| Storm runoff | Add P23 and its three-year history to P1. | The programs agreed on runoff dates but differed in volume. |
| Transfer from hillslopes to channels | Exchange hillslope outputs between watershed programs. | Most of the difference in total outflow followed the watershed program (Table 2). |
| Crop management | Run all 25 rotations in the management library. | Fortran completed 25 and Rust initially completed 20. After repairs Rust completed all 25 and exercised 83 expected harvest operations. |
| Combinations of options used in practice | Stage 1,674 archived hillslope controls with their auxiliary files. | Rust initially completed 1,640. The 34 stops included unsupported features, numerical failures and invalid inputs. |

The [agricultural study][agriculture] held the other inputs fixed and
checked harvest dates and regrowth after cutting. The [project
archive][decks] let us test combinations of settings that were absent
from the individual feature tests. We recorded the first diagnostic
and the number of rows completed for [each failure][stops]. Some
inputs failed during parsing. One run stopped after 6,477 daily rows.

On 9 December 2026 (Pacific time), the first commits for the readers
and infiltration solver, storm replay, connected hillslopes and a
three-hillslope watershed run appeared at 00:41, 02:41, 08:35 and
09:10 respectively (`1b602806`, `f53fdce5`, `7f7ce728`, `be36b316`).
These times document the sequence of integration. Much of the underlying
work already existed in Fortran and openWEPP, and we have no measure
of the labor that went into those commits.

### 3.3 Isolating differences at an interface

The hillslope program writes a *pass file* containing the time series
of water and sediment entering the channel network. Both watershed
programs could read either producer's files. We ran all four combinations.

**Table 2. Three-year outflow at the watershed outlet (m³).** The
[early channel comparison][channels] used three hillslopes with P23
in the third position. Values sum the reported daily outflows.

| Hillslope producer | Fortran watershed | Rust watershed |
| --- | ---: | ---: |
| Fortran | 49,313.32 | 49,342.03 |
| Rust | 49,313.30 | 49,342.05 |

Switching hillslope programs changed the total by 0.02 m³ in either
column. Switching watershed programs changed it by about 29 m³ in
either row. We therefore investigated the receiving calculation first.
The totals alone tell us little about differences on individual days
or which implementation was correct.

### 3.4 Parity flags

The [early replay tools][hills] supported `--require-match` to return
a failing exit status when a difference exceeded tolerance. The
[archive runner][localreplay] provided a `--validate` check. We used
these flags to identify cases for investigation.

We matched daily records by hillslope segment, year and day of year,
checking for missing keys and nonfinite values. For each field and
history we recorded the largest absolute difference, its first
occurrence, both values and both totals. We used totals across
segments for repeatability checks. They can count the same water
more than once, so we used outlet records to assess delivery.

In the [full comparison][archive], 1,669 of the 1,674 controls ran in
both programs as configured. The Fortran host rejected a chemistry
option in three cases. We retained those failures and reran the three
cases with chemistry disabled. Those pairs establish only how the
water calculations compared. Both programs rejected the two remaining
inputs. One had a repeated slope position and the other a nonfinite
dew point.

The 1,672 paired histories covered 12,576,520 segment-days. We compared
12 fields for each history, giving 20,064 summaries.

**Table 3. Differences in the archived baseline before subsequent
repairs.** Counts are histories whose maximum absolute daily difference
exceeded the column threshold in the units of that row. The thresholds
were used to sort cases for investigation. Their physical significance
varies by quantity.

| Quantity | Above 0.1 | Above 1 | Largest difference |
| --- | ---: | ---: | ---: |
| Runoff depth (mm) | 48 | 14 | 9.4174 |
| Peak runoff rate (mm/h) | 62 | 24 | 515.6941 |
| Sediment leaving a segment (kg/m) | 34 | 8 | 8.8516 |
| Total soil water (mm) | 142 | 54 | 27.0884 |

The [status ledger][status] lists the original attempts and reruns.
The [numerical summaries][metrics] identify the day of each maximum.
We usually needed to look earlier in the simulation to find the cause.

### 3.5 Defects in Rust, Fortran and both implementations

**Rust.** On a [Lake Tahoe hillslope][tahoe], the Fortran program
checked whether any segment released more than 0.1 mm of snowmelt.
If so, vegetation on each segment could intercept its local melt.
We had translated the threshold correctly but applied it separately
to each segment.

On day 329 of year 38, segment 3 released 2.237 mm. That activated
interception for the whole slope. Segment 1 released 0.0945 mm and
had room to intercept all of it. Fortran intercepted it. Rust sent
it to the soil.

We moved the trigger to the hillslope and kept the water supply local
to each segment. Replaying the archive changed 101 Rust daily output
files. The maximum runoff difference decreased in 32 histories,
stayed the same in 64 and increased in five. We retained the correction
based on the local water accounting and tests of the trigger. The five
increases remained open for investigation.

**Fortran.** In the [Oregon case, P580][p580], the simulated runoff
on 18 December 2025 was 91.48168 mm in Fortran and 91.48166 mm in
Rust. The peak rates differed by 0.458 mm/h. We replayed 2020–2025
and traced the storage calculation for segment 5.

Segment 5 needed the soil moisture at the start of the day on the
four segments above it. Fortran stored these values in the `STOLD`
array in the `/mstart/` common block. The routine that updated the
array ran only when rainfall intensity exceeded a local infiltration
criterion. All four upstream segments skipped it that day. Segment 5
read the values from the last qualifying storm, nine days earlier.
By the time segment 5 ran, the upstream soil balances had already
advanced, so reading current moisture would also have been incorrect.

We compared each stored value with the moisture when the upstream
segment began its day. From the eight layer differences and the
contributing lengths, we calculated that available storage should
increase by 0.54921 mm. Refreshing just the skipped snapshots on
that day increased storage from 0.48724 to 1.03645 mm, as predicted.

We reduced the case to two equal lengths with 6 and 4 mm of available
storage. With a mean capacity of 5 mm and 100 mm supplied under the
test conditions, 95 mm should remain before recession. The original
Fortran routine returned 88 or 98 mm depending on the old contents of
the array. The corrected routine returned 95 mm. In the full replay,
the peak rate difference fell from 0.458 to 0.281 mm/h. We could
account for only part of the discrepancy.

**Both programs.** In the first active frost calculation of the day,
both programs could rebuild a soil layer from its liquid water content
and clear the ice stored separately. No water entered or left during
that operation, so the sum of liquid water and ice should have stayed
constant.

We [stopped the routine][ice] before subsequent exchanges. In Fortran,
the layer held 20.16254527 mm before the update and 20.16087950 mm
afterward. The loss exceeded the rounding difference in a control with
no ice. Rust had reproduced the omission. The mass balance was the
independent check that exposed it.

### 3.6 Procedure for agents and reviewers

We summarize the procedure here. The historical investigations varied
in the instrumentation available and how far we pursued each difference.

~~~text
Choose a reference revision and one behavior the new program must exhibit.
Keep a case that reaches the behavior and a control that bypasses it.
Stage the inputs independently and replay the complete preceding history.
Check keys, units, timing, output precision and physical constraints.
For each consequential flag
    Locate the first divergence that can explain it.
    Capture the entering state and give both routines the same inputs.
    Predict a result independently or change one condition at a time.
    Classify the finding and preserve a reproducer.
    Replay the affected history and check the wider collection.
Choose the next case from the behaviors still untested.
~~~

A difference can be a translation error, a reference error, an error
shared by both programs, a comparison error or a deliberate change.
Some differences remain unresolved. For a reference repair we kept the failing example and
the revisions before and after the change. To select additional decks
we looked for untested behavior. The count of completed simulations
gives no estimate of how much of the program the tests exercised.

## 4. Strategy two — comparing alternative implementations

### 4.1 Selecting alternatives

When we have to choose a model before we can afford to implement it,
we make much of the decision on the basis of previous work and our own
judgment. Once we have a working implementation we can calibrate it,
study its errors and improve it. We seldom have comparable information
about the alternatives we set aside.

If agents reduce the cost of implementation, we can defer some of that
decision until we have run several alternatives. Hydrologists already
use multiple working hypotheses ([Clark et al., 2011][multiple]).
FUSE and SUMMA let researchers compare process representations within
a common framework ([Clark et al., 2008][fuse], [2015][summa]). We
are particularly interested in cases where a comparison requires
changes to the framework itself, such as adding a state variable or
exposing an intermediate calculation.

The available measurements limit which comparisons we can interpret.
For example, too little snow in April could result from classifying
snowfall as rain, absorbing too much sunlight or overestimating the
temperature of the snowpack at the onset of melt. Each change could
improve the April estimate. Precipitation type during storms, incoming
and reflected sunlight, and temperatures within the snowpack provide
more direct tests of the respective explanations.

### 4.2 Snow albedo

We evaluated a proposed change to the fraction of sunlight
reflected by snow, or albedo. WEPP-Forest used a constant of 0.50.
At Col de Porte in France, we identified 214 snowfall episodes with
measurements on the first day and again on days three through seven.
In 195 episodes the snow reflected a smaller fraction of sunlight
as it aged.

We tested two changes. In one we fitted a single constant weighted
by incident sunlight. In the other we tracked the effect of fresh
snowfall and fitted the rate of aging and the amount of snowfall
needed to renew the surface. We prescribed albedo limits of 0.50
and 0.80 for the aging model. We used the same nine winters to fit
both alternatives and evaluated them on the next nine winters.

**Table 4. Mean absolute error in absorbed sunlight at Col de Porte
(W/m²).** The calculations used observed incident sunlight and recorded
snowfall. The evaluation included 10,751 eligible hours in winters
ending 2003–2011. The seasonal rows are subsets.

| Period | Existing constant, 0.50 | Fitted constant, 0.634 | Aging model |
| --- | ---: | ---: | ---: |
| All eligible hours | 36.25 | 19.38 | 17.83 |
| December–February | 36.55 | 16.16 | 17.66 |
| March–May | 36.73 | 22.85 | 18.60 |

Relative to the original constant, the aging model reduced mean
absolute error by 18.42 W/m². Fitting the constant alone reduced it
by 16.87 W/m², or about 92% of that improvement. Compared with the
fitted constant, tracking age reduced error by 4.25 W/m² in spring
and increased it by 1.50 W/m² in winter.

At Weissfluhjoch in Switzerland, the observed winter albedo weighted
by incident sunlight averaged 0.842. With an upper bound of 0.80,
the aging model could never reproduce that average, regardless of
how we fitted the two parameters.

We kept the fitted constant as a reference for further evaluation
and the aging model as an experimental option. The comparison covered
absorbed sunlight only. We would need coupled simulations to estimate
the effect on snowmelt and flooding. Two other limitations affect the
interpretation. We had already looked at the pooled aging pattern
across all 18 French winters before evaluating the later nine, and
we had to estimate the fraction of precipitation falling as snow in
the Swiss record. The research record identifies the comparison data
and paired annual results for this study.

### 4.3 An adaptive research cycle

We propose the following procedure for investigations where results
from one comparison inform the design of the next.

~~~text
State the decision and the consequence of a wrong prediction.
Record the evidence already seen and the resources available.
Repeat while the decision remains open
    Propose competing explanations, including a strong simple alternative.
    Identify a measurement on which their predictions should differ.
    If none is available, record the missing evidence and stop this pass.
    Freeze the comparison for this pass.
    Implement the alternatives and verify their shared assumptions.
    Compare on matched histories and retain failures as well as gains.
    Invite a challenge to the leading explanation.
    Record the result, costs, objections and human decision.
    If another experiment could change the decision, revise the question.
    Otherwise stop and state the remaining uncertainty.
~~~

We include observations that motivated a change in the development
record, even when the fitting code never used them. This applies to
the pooled French observations in §4.2. Repeatedly inspecting the same
test data while selecting candidates can bias estimates of performance
on new data ([Dwork et al., 2015][adaptive]). We can still use those
observations to refine an explanation. To assess how well it transfers,
we need cases we have yet to examine.

## 5. Evaluating the evidence and the cost of a comparison

### 5.1 Verification, validation and fidelity

**Table 5. Evidence used in the two procedures.**

| Reference | Question it can answer | What remains open |
| --- | --- | --- |
| Another implementation | Did the behavior change on these inputs? | Both programs may share an error. |
| An independently derived constraint | Could the proposed mechanism produce this result under the stated assumptions? | Many different models can obey the same balance. |
| Observations of the system | Does the prediction hold for this quantity, place and period? | Measurement error, alternative causes and transfer to other conditions remain. |

WEPP is generally described as a process-based model. That description
says little about how it represents any particular process. Some
components use empirical relationships, others solve physical equations
at varying levels of detail ([Hrachowitz and Clark, 2017][continuum]).

We distinguish the detail of a representation from the fidelity of its
predictions. In multifidelity computation a more expensive simulation
often serves as the reference ([Peherstorfer et al., 2018][multifidelity]).
For a claim about predictive fidelity we specify the observed quantity,
conditions and error measure. At Col de Porte, the simpler model gave
better estimates of absorbed sunlight in winter. We have no basis in
that comparison for ranking the models by their ability to predict
flood peaks.

The distinction between verification and validation is well established
([Oberkampf et al., 2003][verification]). With agents, we also need to
know how independent the checks are. A test generated from the same
misreading as the implementation can pass consistently. A second agent
reviewing the code may catch an indexing error while accepting the same
assumptions about the measurements. [Messeri and Crockett
(2024)][illusions] discuss the risk of overestimating how much we
understand when researchers rely on similar AI tools and methods.

### 5.2 Directing and reviewing agent work

We use [repository instructions][instructions], a campaign board and
dated work packages to carry decisions across agent sessions. One
[port handoff][handoff] assigns integration to a single owner. It asks
supporting agents to return the numbers that bear on the decision and
instructions for reproducing them. The reviewer checks the observation
that motivated a proposed change in model behavior.

A brief for the P580 investigation could have read as follows. This
is a reconstruction.

> Reproduce the difference in peak runoff using the recorded revisions
> and the full six-year history. Find the last write to each upstream
> moisture value. Calculate how much storage should change if those
> values are refreshed. Then run the substitution and report the
> remaining difference.

Calculating the expected change first gave
us a specific test of the proposed cause. The investigator remains
responsible for authorizing changes, allocating resources and deciding
what the results support.

### 5.3 Computational cost

The cost of running a model limits where we can deploy it and how
quickly we can investigate a problem. For a fixed-depth column,
halving cell thickness doubles the number of cells. A common explicit
diffusion scheme can also require four times as many time steps for
stability ([Driscoll and Braun][stability]). At constant work per cell
per step, each halving multiplies the work by eight. Three halvings
give a factor of 512 for that calculation. The effect on runtime depends
on how much of the program uses the finer grid and shorter time step.

We can run independent candidates in parallel. If the outcome of each
experiment determines the next one, the times add. Twenty such runs
at 30 seconds each take ten minutes. At 30 minutes each they take ten
hours. These are illustrative costs. We did not benchmark WEPP-Forest
for this example.

We prefer the simplest representation that meets the intended accuracy
and operating requirements. We would add complexity when an observed
error warrants it and a comparison can establish whether the extra
detail helps. In evaluating that choice we include the cost of
calibration, repeated testing and deployment.

## 6. WEPPcloud and the Open Source Science Initiative

Publishing a paper on each iteration of a model would leave much of
the work of reconstructing the investigation to the reader. Publishing
only the final comparison would omit decisions that affect how we
interpret it. In the albedo study, for instance, a reader needs to know
which constant we compared against and when we first looked at the
evaluation data.

Article volume was already straining scientific publishing before
generative AI became widely available ([Hanson et al., 2024][publishing]).
In a study covering 2.1 million preprints, [Kusumegi et al.
(2025)][production] found an association between language model use
in drafting and increased paper production. The size of the association
varied by field and author background. We have much less information
about how quickly others can check that work.

We propose using the records we keep during model development as part
of the published research. A paper can summarize findings across
investigations and explain their significance. The individual records
can document how we arrived at those findings, including the results
we set aside.

### 6.1 Work packages

The draft WEPPcloud Open Source Science Initiative (OSSI) covers the
workflow from preparing watershed inputs through interpreting results.
For example, the way WEPPcloud prepares weather data can affect a
prediction even when the model code stays fixed. Reproducing that
prediction requires a record of both steps.

We organize investigations in dated work packages. The [WEPP-Forest
catalog][catalog] and [report guide][viewer] illustrate the current
practice. A package describes the problem, work completed, evidence,
open objections and next decision. We use it to brief an agent starting
a new session and to review the results before authorizing further work.

Table 6 describes what we propose making available to other researchers.
It draws on the FAIR principles for making research objects findable,
accessible, interoperable and reusable ([Wilkinson et al., 2016][fair]).

**Table 6. Proposed contents of a public work package.**

| Purpose | Information to retain |
| --- | --- |
| Discovery | Process, catchment, observation, period, model revision, status and rejected explanations. |
| Study design | Original discrepancy, prior findings, candidate predictions and the decision under consideration. |
| Chronology | Dated protocol, observations already examined, subsequent changes and reasons for them. |
| Reproduction | Input identifiers and checksums, licenses, code revision, environment, run settings, scoring code and data. |
| Review | Work done by people and agents, shared dependencies, objections, responses, review status and responsibility for the decision. |
| Corrections | Dated versions with links to earlier results, corrections, follow-up studies and open questions. |

The catalog can change as work progresses. We propose assigning
persistent identifiers to released versions of each study and keeping
the earlier versions available. The record should distinguish when
the experiment ran from when the report was edited. Where inputs or
source code have access restrictions, the package should explain how
to obtain them and which results can be checked without them.

### 6.2 Interactive HTML reports

The [baseline data][metrics] illustrate how much a reader can check
without access to the Fortran code. Filtering for `field = runoff_mm`
and counting rows with `abs_diff > 0.1` reproduces the count of 48
histories in Table 3. Changing the cutoff shows which cases enter
or leave the sample. Investigating the cause of an individual
difference may require the original source, inputs and build tools.

The albedo report and comparison table give
another example. At Weissfluhjoch, the aging model underestimated
absorbed sunlight by 6.43 W/m² on average over all eligible hours.
Restricting the sample to measured snow depths of at least 10 cm
reversed the sign of the error. The model overestimated absorption
by 43.53 W/m². We need to know how well a shallow depth measurement
represents snow cover in the area seen by the radiation sensor.
The depth filter also changes the distribution of seasons and light
levels in the sample.

For this kind of investigation we want a reader to be able to change
the depth criterion and see both the sample size and the signed error
alongside the original results. The report should show observations
and predictions on common scales with units and gaps in the record.
Each plot should link to the data, calculation and model revision.
We propose retaining a self-contained HTML copy with keyboard controls,
accessible tables and downloadable data, along with the code used to
generate it. If a filter suggests a new hypothesis, we record the
filter and the data examined when designing the next study.

### 6.3 Review and auditability

An investigator interested in winter flooding may choose a different
score from one interested in seasonal energy. Retaining the simulation
histories lets both evaluate the same runs. We also want to retain
review objections and the reasons for accepting or declining proposed
changes.

For agent-assisted work we would identify the tasks delegated, files
changed, checks performed and unresolved concerns. We would report
automated checks, review by another agent, scientific review, independent
reproduction and external peer review separately. The distinction is
especially relevant when the implementation and its tests came from
the same agent.

## 7. Large-scale software reimplementation with frontier AI

We reimplemented WEPP-Forest in Rust and deployed it on WEPPcloud
in 12 days. The model we started with contained about 74,000 lines
of fixed-form Fortran. One investigator directed the work with
OpenAI Codex.

The [first commit][portstart] was on 9 December 2026. That morning
we ran a three-hillslope watershed in Rust. By [13 December][archivecommit]
we had compared 1,672 simulation histories covering 12.6 million
segment-days. We [merged the WEPPpy integration][weppintegration]
on 18 December and [integrated version 1.3.3][wepp133] on 20 December.
The model repository records 727 commits by one author through that
revision. The 12 days included investigating discrepancies, correcting
defects in both languages and getting the new model to run in the
application researchers already used.

### 7.1 The scale of the effort

The modernization of SWAT provides a useful historical comparison.
SWAT and WEPP-Forest both simulate runoff, erosion and sediment
transport at the watershed scale. The two teams started with remarkably
similar codebases in terms of size and language. We counted 67,999
lines of fixed-form Fortran in [SWAT2012][swatsource] and 74,060 in
[WEPP-Forest][forestsource].

The SWAT+ team reorganized the model in [free-form Fortran][swatstructure]
and introduced new ways to route water and pollutants across the
landscape. [Bieger et al. (2017)][bieger] evaluated a working version
against measured streamflow in Georgia. The journal [accepted their
paper][swatdates] in June 2016. The [official release][swatrelease]
followed in July 2019.

The interval from a documented working version of SWAT+ to its
official release was roughly **90 times as long** as the entire
WEPP-Forest-RS port through deployment. That gives some perspective
on the pace of development. The SWAT+ team delivered new modeling
capabilities and user tools. We concentrated on reproducing an existing
model and integrating it into a platform already in use.

### 7.2 A precedent in software engineering

Earlier in 2026 the Bun team used Claude to rewrite the Zig portion
of its JavaScript and TypeScript runtime in Rust. [Sumner (2026)][bun]
reports that the team merged the port of 535,496 lines of Zig after
11 days. Claude Code shipped with the Rust runtime on 17 June.

Both teams kept the initial translations close enough to the originals
for reviewers to compare the code directly. We also had independent
ways to check the agents' work. Bun's TypeScript tests ran against
either runtime. We could run the same project in Fortran and Rust.
A failing test or a discrepancy on a particular day gave an agent a
specific problem to reproduce and investigate.

**Table 7. Two AI-assisted rewrites that reached production in 2026.**

| Comparison | Bun | WEPP-Forest-RS |
| --- | --- | --- |
| Original source | 535,496 lines of Zig | 74,060 lines of fixed-form Fortran |
| Target language | Rust | Rust |
| Coding agent | Anthropic Claude | OpenAI Codex |
| Basis for parity testing | Existing TypeScript test suite | Fortran executables and archived project inputs |
| Verification | 60,624 tests on Debian, 58,850 on macOS and 57,337 on Windows | 1,672 paired histories covering 12,576,520 segment-days and 12 fields |
| Elapsed time | 11 days to merge | 12 days to production |
| Production use | Claude Code | WEPPcloud |

For WEPP-Forest-RS we deliberately preserved known defects during
translation. We came to that decision after two earlier attempts at
modernization. We had tried to correct the model as we went, first by
isolating calculations in Fortran and then by reconstructing the model
in openWEPP. When a result changed we often had trouble distinguishing
the effect of a correction from a translation error
([openWEPP retrospective][retrospective]).

We brought code, fixtures and comparison tools from those efforts
into the Rust port and changed the order of the work. We reproduced
the behavior first and tested each correction separately. For example,
once we had reproduced the loss of ice in the frost calculation, we
could correct both programs and check each repair against conservation
of mass (§3.5). Work on other parts of the port could proceed while
we investigated the defect.

### 7.3 Implications for research

When a research group can afford to implement only one of several
promising ideas, it has to choose among them before it can compare
their predictions. With agents we can make more of those choices
after we have results.

In the snow albedo study, tracking snow age cut the error in absorbed
sunlight by about half relative to the inherited albedo of 0.50.
Fitting a constant gave us 92% of that improvement. Against the fitted
constant the aging model performed better in spring and worse in
winter. We would have missed that distinction had we implemented
only the proposed aging model.

As the cost of implementation falls, we can afford to give competing
explanations a comparable amount of development and testing. The
availability of measurements that distinguish their predictions and
the cost of running the comparisons increasingly determine which
questions we can answer.

## 8. Conclusion

WEPP-Forest and Bun demonstrate that teams can use frontier AI agents
and parity testing to rewrite large production systems in a matter of
weeks. In WEPP-Forest we also used the port to investigate defects
that had persisted in the original model.

The same ability to implement and compare alternatives changes how
we can conduct research. We can carry several hypotheses through to
working code, compare their predictions with the same observations
and use the results to decide what to investigate next.

Through WEPPcloud's proposed Open Source Science Initiative, we aim
to make that work accessible to other researchers. The work packages
and interactive reports preserve the inputs, comparisons and decisions
behind a result, including the alternatives we tried and set aside.

## Research record and disclosures

**Software.** The [project release ledger][ledger] records WEPP-Forest-RS
1.3.3 under [version DOI 10.5281/zenodo.25460665][software]. The
[repository][repository] contains the Rust implementation, example inputs
and build instructions. The [legacy source history][lineage] is pinned
to WEPPpy revision `c5027495`. The version DOI identifies the software
release. It does not identify every development revision or the later
snow study.

**Port and deployment.** The author reports the 12-day interval to
production use on WEPPcloud. The linked WEPPpy commits establish the
integration dates. We used `git shortlog -sn 65990305` in the model
repository to count commits by author. The [archive comparison
commit][archivecommit] records the results summarized in Table 3.

**Source counts.** We counted physical lines, including comments and
blank lines, in the fixed-form source files under `src/`. The
[WEPP-Forest revision][forestsource] used for Table 3 contains 240
`.for` files. The [SWAT2012 archive][swatsource] contains 306 `.f`
files. We excluded separate include files and free-form Fortran.
These counts describe the size of the original models. Sumner's
count for Bun excludes comments. The calendar comparison in §7.1
uses three years divided by 12 days (1,095 / 12 ≈ 91).

**SWAT+ development history.** The journal [accepted the Little River
study in June 2016][swatdates]. At the [official release in July
2019][swatrelease], the project also included a QGIS interface and an
input editor. Those three years cover the interval from a documented
working application to release. The [software citation][swatauthors]
credits 16 authors. In December 2026 we counted 18 user accounts and one bot
in the [GitHub contributor list][swatcontributors]. The [repository
history][swatimport] begins with a source import in 2024, five years
after the official release. Neither count establishes the size of the
original development team.

**Historical comparisons.** The [replay index][replays] links the
comparators and their input requirements. Table 2 is recorded at Rust
`214d7575` against the dated Forest reference `b96bfced`. Table 3 uses
Rust `64c4ffd3`, Forest `a6db5c9e` and WEPP-WQ `f2a99bf7`. The
[P43][tahoe], [P580][p580] and [frost][ice] records identify their
individual parent and corrected implementations. The archived Rust
records can be inspected without running Fortran. Full paired replays
require access to the indicated Forest revisions, input files and build
tools. Access to every legacy dependency cannot be assumed.

**Observation study.** Table 4 uses WEPP-Forest-RS revision
`30a13414dc1e8dcb913354760c2551fafea4f2b3`. The French record
comes from [Morin et al. (2012)][morin] and [PANGAEA][cdpdata]
([CC BY 3.0][cc]). The Swiss record is [Weissfluhjoch version 7][swiss]
([Open Database License][odbl] and [Database Contents License][dbcl]).
The study files are pending public release. At the study revision,
`docs/work-packages/20261226_hourly_snowpack/` contains the data
preparation instructions in `n2/README.md`. The `reflectivity/`
directory contains the methods (`README.md`), parameter search
(`search.csv`), results (`comparison.csv` and `paired.csv`) and
interactive report (`radiation.html`).

**Initiative status.** The WEPPcloud *Open Source Science Initiative
Charter*, *The means of discovery* and *Who can change whose mind?*
were consulted as unpublished discussion drafts. The proposed workflow
carries no institutional endorsement.

**AI assistance and accountability.** OpenAI Codex assisted with the
port and research investigations, drafted this manuscript, searched the
literature and checked numerical summaries against project records.
The paper is a retrospective account of selected investigations. It
has no complete time log, controlled productivity comparison or estimate
of how much code each participant contributed. The procedures in §§3–4
are a synthesis of the investigations. No new model simulations were
performed for this manuscript. The author still needs to review the
sources and findings and complete funding and competing interest
declarations.

## References

- Arnold, J. G., et al. (2024). [Soil and Water Assessment Tool Plus (SWAT+)][swatauthors]. Software citation, 28 August. [Contributor accounts][swatcontributors] and [initial source import][swatimport].
- Bieger, K., et al. (2017). [Introduction to SWAT+, a completely restructured version of the Soil and Water Assessment Tool][bieger]. *Journal of the American Water Resources Association*, 53(1), 115–130. [USDA publication and acceptance dates][swatdates].
- Clark, M. P., Kavetski, D., and Fenicia, F. (2011). [Pursuing the method of multiple working hypotheses for hydrological modeling][multiple]. *Water Resources Research*, 47, W09301.
- Clark, M. P., et al. (2008). [Framework for Understanding Structural Errors (FUSE): A modular framework to diagnose differences between hydrological models][fuse]. *Water Resources Research*, 44, W00B02.
- Clark, M. P., et al. (2015). [A unified approach for process-based hydrologic modeling: 1. Modeling concept][summa]. *Water Resources Research*, 51, 2498–2514.
- Coleman, E., Shen, Y., Sosonkina, M., and Xu, P. (2026). [Validating LLM-modernized scientific software through differential fault injection][fault]. arXiv:2608.14527.
- Driscoll, T. A., and Braun, R. J. [Upwinding and stability][stability]. *Fundamentals of Numerical Computation*, online edition, §12.2.
- Dwork, C., Feldman, V., Hardt, M., Pitassi, T., Reingold, O., and Roth, A. (2015). [The reusable holdout: Preserving validity in adaptive data analysis][adaptive]. *Science*, 349, 636–638.
- Eniser, H. F., et al. (2024). [Towards translating real-world code with LLMs: A study of translating to Rust][translation]. arXiv:2405.11514.
- Flanagan, D. C., Ascough II, J. C., Nicks, A. D., Nearing, M. A., and Laflen, J. M. (1995). [Overview of the WEPP erosion prediction model][wepp]. USDA WEPP technical documentation, chapter 1.
- Hanson, M. A., Gómez Barreiro, P., Crosetto, P., and Brockington, D. (2024). [The strain on scientific publishing][publishing]. *Quantitative Science Studies*, 5, 823–843.
- Hrachowitz, M., and Clark, M. P. (2017). [HESS Opinions: The complementary merits of competing modelling philosophies in hydrology][continuum]. *Hydrology and Earth System Sciences*, 21, 3953–3973.
- Kusumegi, K., Yang, X., Ginsparg, P., de Vaan, M., Stuart, T., and Yin, Y. (2025). [Scientific production in the era of large language models][production]. *Science*, 390, 1240–1243.
- Lew, R. (2026). [WEPP-Forest (wepp-forest-rs), version 1.3.3][software]. Software. [Version and release evidence][release].
- McGehee, R. P., Flanagan, D. C., and Engel, B. A. (2023). [A WEPP-Water Quality model for simulating nonpoint source pollutants in nonuniform agricultural hillslopes: Model development and sensitivity][wq]. *International Soil and Water Conservation Research*, 11, 455–469.
- McKeeman, W. M. (1998). [Differential testing for software][diff]. *Digital Technical Journal*, 10(1), 100–107.
- Messeri, L., and Crockett, M. J. (2024). [Artificial intelligence and illusions of understanding in scientific research][illusions]. *Nature*, 627, 49–58.
- Morin, S., et al. (2012). [An 18-yr long (1993–2011) snow and meteorological dataset from a mid-altitude mountain site (Col de Porte, France, 1325 m alt.) for driving and evaluating snowpack models][morin]. *Earth System Science Data*, 4, 13–21. [PANGAEA dataset][cdpdata].
- National Academies of Sciences, Engineering, and Medicine (2024). [Foundational research gaps and future directions for digital twins][twin]. National Academies Press.
- Oberkampf, W. L., Trucano, T. G., and Hirsch, C. (2003). [Verification, validation, and predictive capability in computational engineering and physics][verification]. Sandia National Laboratories, SAND2003-3769.
- openWEPP project (2026). [Retrospective: Three approaches to modernizing WEPP][retrospective]. Draft for owner review, 24 December, revision `0f423ae0`.
- Peherstorfer, B., Willcox, K., and Gunzburger, M. (2018). [Survey of multifidelity methods in uncertainty propagation, inference, and optimization][multifidelity]. *SIAM Review*, 60, 550–591.
- Srivastava, A., et al. (2013). [Modifying WEPP to improve streamflow simulation in a Pacific Northwest watershed][baseflow]. *Transactions of the ASABE*, 56, 603–611.
- Sumner, J. (2026). [Rewriting Bun in Rust][bun]. *Bun Blog*, 8 July.
- SWAT+ project. [SWAT vs SWAT+][swatstructure]. SWAT+ documentation, version 62.0.0.
- USDA Agricultural Research Service (2019). [FY 2019 annual report][swatrelease]. National Program 211, Water Availability and Watershed Management, p. 21.
- USDA Agricultural Research Service (2024). [WEPP user summary][usersum]. National Soil Erosion Research Laboratory.
- WEPPpy project (2026). [WEPP features and forks: A research lineage][lineage]. Research draft, revision `c5027495`. [Source audit][audit] and [evidence ledger][history].
- Wever, N. (2017). [WFJ_MOD: Meteorological and snowpack measurements from Weissfluhjoch, Davos, Switzerland][swiss]. WSL Institute for Snow and Avalanche Research SLF, EnviDat, version 7.
- Wilkinson, M. D., et al. (2016). [The FAIR Guiding Principles for scientific data management and stewardship][fair]. *Scientific Data*, 3, 160018.

[adaptive]: https://doi.org/10.1126/science.aaa9375
[agriculture]: ../../docs/work-packages/20261211_agricultural_management/package.md
[archive]: ../../docs/work-packages/20261213_archive_parity/package.md
[archivecommit]: https://github.com/wepp-in-the-woods/wepp-forest-rs/commit/a4e06abf85efb1af98e6f79f4523c3d7785fa148
[audit]: https://github.com/rogerlew/wepppy/blob/c502749515358beb04e4bbe62490955c1d33662f/docs/wepp-feature-lineage/source-audit.md
[baseflow]: https://www.fs.usda.gov/rm/pubs_other/rmrs_2013_srivastava_a001.pdf
[bieger]: https://doi.org/10.1111/1752-1688.12482
[bun]: https://bun.com/blog/bun-in-rust
[catalog]: ../../docs/work-packages/README.md
[cc]: https://creativecommons.org/licenses/by/3.0/
[cdpdata]: https://doi.org/10.1594/PANGAEA.774249
[channels]: ../../docs/replays/channels.md
[continuum]: https://doi.org/10.5194/hess-21-3953-2017
[credit]: ../../docs/attribution.md
[dbcl]: https://opendatacommons.org/licenses/dbcl/1-0/
[decks]: ../../diagnostics/hillslopes/README.md
[diff]: https://www.cs.tufts.edu/comp/150FP/archive/bill-mckeeman/DifferentailTesting.pdf
[fair]: https://doi.org/10.1038/sdata.2016.18
[fault]: https://arxiv.org/abs/2608.14527
[forestsource]: https://github.com/wepp-in-the-woods/wepp-forest/tree/a6db5c9ebe281fb085a58c83e64923de2bd8f5c2/src
[fuse]: https://doi.org/10.1029/2007WR006735
[hills]: ../../docs/replays/hillslopes.md
[handoff]: ../../CONTINUATION.md
[history]: https://github.com/rogerlew/wepppy/blob/c502749515358beb04e4bbe62490955c1d33662f/docs/wepp-feature-lineage/evidence-ledger.md
[ice]: ../../docs/work-packages/20261212_first_hour_frost_ice/package.md
[illusions]: https://doi.org/10.1038/s41586-024-07146-0
[instructions]: ../../AGENTS.md
[ledger]: ../../release/DOIS.md
[legacy]: https://github.com/wepp-in-the-woods/wepp-forest/tree/48c4be0d57cc895ef43e3cc920ae623e54839455/WEPP_Lake_Tahoe_5_15_2020
[lineage]: https://github.com/rogerlew/wepppy/blob/c502749515358beb04e4bbe62490955c1d33662f/docs/wepp-feature-lineage/report.md
[localreplay]: ../../tools/replay_local.py
[management]: ../../docs/software-management.md
[metrics]: ../../docs/work-packages/20261213_archive_parity/metrics.csv
[morin]: https://doi.org/10.5194/essd-4-13-2012
[multifidelity]: https://doi.org/10.1137/16M1082469
[multiple]: https://doi.org/10.1029/2010WR009827
[notice]: ../../NOTICE
[odbl]: https://opendatacommons.org/licenses/odbl/1-0/
[p580]: ../../docs/work-packages/20261213_archive_parity/p580.md
[portstart]: https://github.com/wepp-in-the-woods/wepp-forest-rs/commit/1b60280683de16f6ed480dacc6e500ee813f4ab2
[production]: https://doi.org/10.1126/science.adw3000
[publishing]: https://doi.org/10.1162/qss_a_00327
[release]: ../../release/records/wepp_forest_rs_261222.json
[replays]: ../../docs/replays/README.md
[repository]: https://github.com/wepp-in-the-woods/wepp-forest-rs
[retrospective]: https://github.com/rogerlew/openWEPP/blob/0f423ae04854834d4d27f3ceb6fdae2915ab0acf/docs/retrospective.md
[roadmap]: https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/6a9648dcaa5e95e99347e8741da3fa09f145a955/ROADMAP.md
[software]: https://doi.org/10.5281/zenodo.25460665
[stability]: https://fncbook.com/upwind/
[status]: ../../docs/work-packages/20261213_archive_parity/status.csv
[stops]: ../../docs/work-packages/20261213_parity_hillslopes/stops.csv
[summa]: https://doi.org/10.1002/2015WR017198
[swatauthors]: https://github.com/swat-model/swatplus/blob/6dfbf9bf6cd9f840fb7b82960c83b649a96d4ff8/CITATION.cff
[swatcontributors]: https://api.github.com/repos/swat-model/swatplus/contributors?per_page=100
[swatdates]: https://www.ars.usda.gov/research/publications/publication/?seqNo115=332543
[swatimport]: https://github.com/swat-model/swatplus/commit/df07e3f572adc21834f05c6711df3566e0231c2f
[swatrelease]: https://www.ars.usda.gov/ARSUserFiles/np211/NP211%20draft%20Annual%20Report%20FY19%20Final.pdf#page=21
[swatsource]: https://github.com/swat-model/swat2012/tree/ee2edded7473aad85690ab61ff56f4a15ac29051/src
[swatstructure]: https://docs.swat.tamu.edu/62.0.0/introduction/swat-vs-swatplus/
[swiss]: https://doi.org/10.16904/1.7
[tahoe]: ../../docs/work-packages/20261213_archive_parity/p43.md
[translation]: https://arxiv.org/abs/2405.11514
[twin]: https://doi.org/10.17226/26894
[usersum]: https://www.ars.usda.gov/ARSUserFiles/50201000/WEPP/usersum2024.pdf
[verification]: https://www.osti.gov/servlets/purl/918370
[viewer]: ../../docs/work-packages/20261223_pages_viewer/package.md
[wepp133]: https://github.com/rogerlew/wepppy/commit/67faef0e782d8a23cfc7448252c663773ff87dbc
[weppintegration]: https://github.com/rogerlew/wepppy/commit/234166eb12eebb79f1ebd862be747f43ee59d705
[wepp]: https://www.ars.usda.gov/ARSUserFiles/50201000/WEPP/chap1.pdf
[wq]: https://doi.org/10.1016/j.iswcr.2023.02.002
[wqsource]: https://github.com/ryanpmcg/WEPP-WQ/blob/d9f50977140e1f66618529a193024da3014ca085/README.md
