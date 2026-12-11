# Evaluation-baseline audit

This audit corrects the stock-context methodology used in the late SEL5/SEL6 experiments.

## Invalid comparisons

The following results used artificially restricted stock contexts and are **not** valid
improvements over Compression:

- HaluMem strict independent **18/0** and alternative **29/1 characters / 29/0 tokens**:
  stock was the first 20 messages.
- HaluMem development **11/0** and **13/0**: first 20 messages.
- PersonaMem independent **5/0 characters / 74/0 tokens**: first 5 messages.
- PersonaMem development **6/0 characters / 46/0 tokens**: first 5 messages.
- Any statement that these results beat the production baseline.
- The isolated 25,000-message semantic-stage timings are not an end-to-end pipeline
  comparison.

These artifacts are retained; they are development evidence only, not acceptance.

## Genuine Compression comparisons

The archive, previous, fresh-omission, crowded, development and held-out synthetic
panels use the actual runtime/Compression stock. The LoCoMo development and exposed
seven use the actual runtime stock. Their existing results remain genuine, subject to
their exposure status.

## Actual Compression first-20 samples

| Population | Arm | Compression before | After | Gains | Losses |
| --- | --- | ---: | ---: | ---: | ---: |
| PersonaMem independent | characters | 10/20 | 10/20 | 0 | 0 |
| PersonaMem independent | matched tokens | 12/20 | 13/20 | 1 | 0 |
| HaluMem independent | characters | 10/20 | 11/20 | 1 | 0 |
| HaluMem independent | matched tokens | 13/20 | 14/20 | 1 | 0 |

The full 120-case PersonaMem Compression run is in progress; the full HaluMem
Compression run follows once the host memory returns below the single-evaluation
ceiling.

## PersonaMem character feasibility

For all 120 independent PersonaMem cases, the source-verified complete evidence group
fits within 6,000 characters: **120 feasible, 0 infeasible**. Of the 111 character-arm
incompletes under the first-five baseline, every one has a sufficient intact-original
combination that fits. The character failure is selection failure, not an unavoidable
capacity limit. No gate is waived.

## Training correction

All future training and development must use the actual Compression stock and the same
full candidate availability. The first-five/first-20 stock configurations may be kept
only as historical diagnostics. The next training set must be built from genuine
Compression failures: contexts where the necessary evidence is available, the capacity is
sufficient, and Compression's delivered stock still lacks a witness.

## Witness-semantics corrections (SEL6 continuation)

Two case-construction defects were found while rebuilding the genuine-Compression
training population. Historical numbers are preserved but are **not** valid acceptance
evidence.

### LoCoMo collective evidence

The LoCoMo builder intended every annotated evidence dialogue to be necessary. It stored
all evidence ids in one `groups` entry, and `witnesses()` treats each entry as an
alternative. Every prior LoCoMo evaluation therefore counted a context complete when
**any one** evidence message was present, not all of them. The builder now stores
`[[item] for item in evidence]`, so the product requires one item from each evidence
group. The 80 development cases retain the same ids and histories; the corrected board is
37/80 (characters) and 53/80 (matched tokens) at stock, with 28 and 12 feasible gains.
All earlier LoCoMo numbers, including the exposed seven and the SEL5 development
diagnostic, are marked invalid and cannot be compared to the corrected board.

### HaluMem duplicate case ids

HaluMem case ids used the first 24 characters of the question inside a session. Repeated
question prefixes produced duplicate ids: the independent 120-case file has only 114
unique ids, so six cases were counted twice in earlier totals. The builder now includes
the session index and question ordinal. The early development file was regenerated with
unique ids for the corrected training population; the exposed independent file was not
reused for acceptance.

### PersonaMem

PersonaMem stores the best one or two user turns as alternatives in one group, so the
any-of interpretation is intended and remains valid. The earlier PersonaMem acceptance
claim is still invalid for the separate reason that it used a first-five stock baseline.

## Thread-aware evidence semantics (SEL7 continuation)

An intermediate replay merged adjacent question and answer annotations. The final SEL7
implementation keeps the registered requirements intact. An adjacent question may contain
the participant, time or referent that makes its answer interpretable. Adjacency can supply
a candidate unit while the evaluator still requires every annotated group.

### LoCoMo evidence audit

Across the ten conversations there are 423 questions with more than one annotated
evidence turn. 177 have answer-token overlap in every turn; 246 contain at least one turn
with no answer-token overlap; 100 have no answer-token overlap at all (often reasoning or
boolean answers). The annotated list mixes answer-bearing turns, redundant alternatives
and conversational support. The strict all-of board is preserved, and an answer-grounded
facet board (`locomo-*-facets.json`) is retained as a diagnostic. The facet board assigns
each answer item to the evidence turn(s) that support it; turns supporting no answer item
are optional. It is not used to claim acceptance because 46/120 independent cases fall
back to an alternatives group when no item maps cleanly.

No dataset-specific routing was added to the deployed selector.

## December 7 continuation audit

- The earlier paired token profiler treated the string `"token"` as a request to assemble
  both stock arms, then gave the character stock to the selector. The corrected token-only
  path starts the selector from the actual token stock and checks both outgoing contexts
  against the complete serialized request.
- The omission diagnostic sampled the first 30 LoCoMo questions. Its missing-pool
  counts are 8 of 15 character incompletes and 8 of 11 token incompletes. On the full 120
  exposed questions, 33 character incompletes and 33 token incompletes lack a complete
  witness in the saved routed pool. With full histories, every registered witness fits
  at least one exact alternative in both conditions.
- Earlier fixture coverage required a hit in every *alternative* set or projected an
  incomplete alternative onto the available pool. A complete approved alternative
  must be available in full. The fixture oracle now filters unavailable alternatives
  before assembly and carries native reply dependencies.
- Iteration 41 used three MemUse participants for reviewed development cases. Its unused
  participants would require a separate lineage check, and the entire published positive
  release contains 72 instances. The natural-integration labels also require source
  mapping for context-only evaluation.
- The REALTALK freeze pins the selector, model artifacts and 120-question sampling method
  before acquisition. The first import scored zero cases because the author's released
  utterance field was `clean_text`. The recorded reader amendment uses that field and
  decodes formatting around original evidence IDs. It does not alter the candidate,
  number of questions, evidence obligations or acceptance thresholds. All 120 cases
  were fixed before building any Compression contexts. The source contains 728 questions,
  of which 649 distinct questions are eligible under the registered text-only evidence rule.
- The independent output is sealed as a failed test at 4 gains / 1 loss for characters
  and 3 / 0 for matched tokens. Both comparators also fail the ten-gain requirement.
  An annotation-informed oracle that chooses among the four delivered policies would
  gain only six and seven contexts, respectively. A selector needs new successful
  context proposals to cross the threshold on this population. All future REALTALK
  replays are exposed, including the scope-specific restoration of the sole loss.

### Frozen continuation and QAConv

- The final qualification checks each previously complete original context by case ID
  across both allowances, including all exact deployment results available on the
  registered exposed boards. PersonaMem records 19 character gains and 17 matched-token
  gains with no Compression losses. LoCoMo records 9 and 6 with no losses, including
  a complete gain made possible by an original outside the initial routed pool.
- Native ingestion requires a model field on assistant turns. The authenticated archive
  has 2,892 of 7,392 unique originals lacking that field. Its 46/46 preservation gate
  uses the exact historical request replay with original metadata. The other qualification
  boards use native records. The complete final claim audit combines preserved live
  request snapshots with focused end-to-end checks of the affected paths.
- The QAConv candidate freeze precedes acquisition of the author archive and question
  evidence review. Labels and reviewed support never enter the selector. The
  `takeover-qaconv-independent.population.json` receipt fixes all 120 original histories
  and source-reviewed obligations before building any comparator or candidate selection.
  Each prospective arm compares the same originals, earlier controls and exact allowance.
  See the [QAConv population and source terms](DATA.md#qaconv-prospective-source-custody).
- The first scoring process ended before writing a result. The resumed evaluation reads
  that run's exact pinned population and calls the same frozen scoring functions. It
  saves each history after all policies finish in both arms, checks the population and
  freeze digests on restart, and assembles the result only after all 120 histories.
  See [checkpointed reproduction](SELECTOR_INTEGRATION.md#reproduction).
- The prospective QAConv gate failed. On characters, Compression, semantic-only,
  SEL7, episode repair, and continuation deliver 96, 91, 97, 97, and 94 complete
  contexts. Continuation adds 6 paired gains and 8 losses. At matched tokens the
  corresponding counts are 111, 111, 111, 111, and 112, with 1 gain and 0 losses
  for continuation. The report SHA-256 is
  `66cfa902f6379e78e6484871ae9eee8d14bc8c8164188a85564383bb03632609`.
- At least one whole source-verified witness fits for every question in each arm.
  The token arm has a mathematical ceiling of nine gains over Compression. An oracle
  taking a complete delivered context from any evaluated policy would score 103
  characters and 112 matched tokens. Exchanging among existing contexts therefore
  cannot produce ten prospective gains in either arm on this board.
- In all eight character losses, the prior episode policy preserved complete
  evidence and the final semantic exchange removed it. In five of those cases the
  standalone semantic comparator also retained complete evidence. The newly found
  pool increased whole-witness availability from 118 to 119 character cases and
  from 118 to 120 token cases. Most residual omissions need evidence assembly
  beyond a larger routed pool.

## Live input audit and component ablations

The audit follows `FastStockRuntime.request`, `request_with_continuation`, and their
active dependencies. It distinguishes runtime inputs from the fixtures, case keys,
source obligations, and selection traces that the research harness uses for scoring.

| Component | Live inputs and audit finding |
| --- | --- |
| Compression and candidate retrieval | Request text, live lexical and vector indexes, calibrated channel scores, integer ingestion order, source costs, and stored replies. The candidate frontier uses exact store rows and retains native reply ancestors. |
| SEL7 stock and removal gates | Fixed weights and derived candidate, stock, author, and relationship features. The legacy auxiliary stock score receives a null domain and evaluates the same three heads for every request. Its benchmark-prefix router is a historical path outside the audited entry point. |
| Speaker attribution feature | Stored `role` and named-speaker metadata are compared with the live question. The earlier exceptions for model labels `fixture` and `second` were evaluation-specific and have been removed. |
| Query scope feature | Lexical anchors use the live question's full word set. The earlier removal of seven task names from the Phase 2 synthetic constructor was evaluation-specific and has been removed. |
| Retention heads and restoration | The role-conditioned head choice uses inferred speaking roles. Protected original IDs come from risk predictions, earlier selections in the same request, and that request's native reply closure. The auditor supplies evidence obligations after assembly. |
| Episode and occurrence repairs | Ordinal speaking roles, actual source order, firsthand cues, and requested occurrence wording. Watching, location, and reason patterns are handcrafted proposal rules. |
| Learned continuation | The 701-parameter head scores the text and relationship of original neighboring turns from the same conversation. Its packing veto compares request relevance and learned removal risk. Earlier recent additions and their observed neighbors and reply ancestors supply protection. |
| Typed continuation repairs | Meeting and booking clarifications, diet, family visits, and activities use hand-written text patterns. Speaker bindings, source timestamps compared with the requested interval, and earlier selections constrain these proposals. |
| Semantic exchange and claim checks | The independent semantic scorer proposes originals. Explicitly stated support, overlapping original words, inferred speaker, stored dates, and already selected originals supply protection. The trained removal check and intact reply closure constrain exchanges. The parallel-account and reaction checks are handcrafted. |
| Scoped confirmation prototype | Confirmation, author, exact lexical overlap, and agreement between live policies determine the proposal. The prototype was designed after exposed failures. Its REALTALK replay displaced two earlier complete contexts, so it does not qualify for promotion. |

The QAConv freeze pinned the main continuation modules and weights. It omitted the
transitive source files for the two evaluation-specific features. The prospective
receipt remains a record of the observed run. A qualifying freeze requires the
ordinary feature implementation and verification of the executable dependency closure.

The native ablation uses the same request snapshot, routed pool, Compression context,
and serialized allowance for every component comparison. The ordinary-feature run
restores uniform speaker-name matching and retains the full query vocabulary. The
version with dedicated learned heads retains the encoder and native reply constraints.
The rules-only version retains the encoder and exact constraints and disables fitted
selector edits. Additional rows remove the learned continuation head or semantic
exchange while holding the other stages fixed. Case sampling uses a stable hash order
and takes place outside the selector.

The separate opaque-ID audit changes message, reply, question, and conversation IDs
while preserving their character lengths, text, order, speakers, and relationships.
It blocks benchmark-only helpers during normal request execution and compares
ordered Compression and candidate evidence under the same character allowance.
All six exposed requests returned identical ordered contexts after relabeling.
`takeover-live-opaque-id-audit.json` records the paired results.

A representative live trace observed 43 repository Python files during setup and
four character requests. Twenty-two paths, including the audit driver, were outside
the original QAConv freeze. The trace also gives concrete inputs on which each
benchmark-specific feature changes. See `takeover-live-transitive-code-audit.json`.

The benchmark-name exception and the synthetic task-phrase filter have been
removed from the runtime features. The changed paths are
[`role_signals`](../research/context_interaction/model.py) and
[`Frame.query_anchors`](../research/context_selection_phase2/model.py).
The earlier source bytes are archived alongside the QAConv freeze. The source-only
scope scan identified 20 potentially affected requests in Previous, Fresh, and
Crowded. It found no affected request in the audited Archive, LoCoMo, PersonaMem,
HaluMem, QAConv, or REALTALK populations. The scope depends only on literal query
text and original speaker metadata. It is an audit input.
All 20 requests preserved their complete contexts. The recheck reused four already
measured Previous requests and reran the other 16 against unchanged Compression.
`takeover-ordinary-feature-recheck.json` records both allowances.

### Initial ablation results

The ordinary-feature native pilot included 12 exposed questions each from LoCoMo,
PersonaMem, and Previous. The same full Compression and semantic-only selections
were measured on each request. Each pair below is gains / losses over Compression.

| Policy | 6,000 characters complete /36 | Gains / losses | 8,064 tokens complete /36 | Gains / losses |
| --- | ---: | ---: | ---: | ---: |
| Compression | 21 | 0 / 0 | 29 | 0 / 0 |
| Semantic-only | 24 | 5 / 2 | 31 | 2 / 0 |
| SEL7 | 21 | 1 / 1 | 28 | 0 / 1 |
| Attributed trained base | 22 | 1 / 0 | 28 | 0 / 1 |
| Handcrafted stage without fitted selection heads | 23 | 2 / 0 | 29 | 0 / 0 |
| Fitted stack with typed repairs disabled | 24 | 3 / 0 | 31 | 2 / 0 |
| Full stack | 25 | 4 / 0 | 31 | 2 / 0 |
| Full stack without the 701-parameter continuation head | 25 | 4 / 0 | 31 | 2 / 0 |
| Full stack without the final semantic exchange | 24 | 3 / 0 | 28 | 0 / 1 |

Removing the continuation head changed selected originals on 6 character and 12
token requests. It changed completeness on zero requests. The fitted stack
still includes the shared encoder and learned removal check for semantic proposals.
The branch gains overlap, so they do not add to the full stack's gain count.
The complete LoCoMo and PersonaMem ablations reuse the finished pilot cases and
measure the remaining cases. The pilot evidence is under
`outputs/context-selection-development/takeover-live-component-ablation-ordinary/`.

The continuation-target audit reproduced all 65 positive training offers. Forty-four
covered a complete original set before packing, 41 covered one after exact capacity
packing, and 34 still covered one after the learned retention check. The last count
is an upper bound because the live stage applies a similarity check as well. The
existing target credits partial witness coverage. `takeover-continuation-target-alignment.json`
records the difference between that target and complete delivered context.

### Full exposed LoCoMo ablation

The finished LoCoMo comparison uses 120 questions at each allowance. It reuses
the 12 completed pilot cases and measures the other 108 independently of the
pilot results. Every variant receives the same ordered Compression originals.
The full stack preserves every case that the earlier live receipt marked complete.

| Policy | Characters complete | Gains / losses | Tokens complete | Gains / losses |
| --- | ---: | ---: | ---: | ---: |
| Compression | 53 | 0 / 0 | 64 | 0 / 0 |
| Semantic-only | 53 | 2 / 2 | 65 | 1 / 0 |
| Attributed trained base | 58 | 5 / 0 | 65 | 1 / 0 |
| Handcrafted stage without fitted selection heads | 56 | 3 / 0 | 67 | 3 / 0 |
| Fitted stack with typed repairs disabled | 59 | 7 / 1 | 67 | 3 / 0 |
| Full stack | 62 | 9 / 0 | 70 | 6 / 0 |
| Full stack without the continuation head | 60 | 7 / 0 | 69 | 5 / 0 |
| Full stack without the final semantic exchange | 62 | 9 / 0 | 70 | 6 / 0 |

On the same requests, including the continuation head adds 2 character completions
and 1 token completion. Including the handcrafted stages adds 3 per allowance over
the fitted stack without typed repairs. These comparisons hold other stages fixed.
The result is `takeover-ordinary-complete-ablation-locomo-exposed.json`.

The same-size head fitted on delivered-context targets did not improve this board.
With typed repairs disabled on both sides, it gained zero complete contexts and
lost two character contexts and one token context relative to the prior head.
The receipt is `takeover-delivered-target-locomo-exposed.json`. A fixed-pool
diagnostic also found only 8 character and 13 token completions reachable by any
single safe continuation offer on LoCoMo, and 6 and 9 on PersonaMem. These counts
use source labels to measure a ceiling over the existing incumbent. They are kept
outside selection. See `takeover-ordinary-continuation-opportunity-ceiling.json`.

The cleaned-runtime trace exercised three exposed histories in both allowances
with benchmark-only functions blocked. Every request fit its exact allowance.
The 48 observed source paths are pinned in `takeover-ordinary-live-code-trace.json`.

### Full exposed PersonaMem ablation

This comparison covers 120 questions at each allowance. It reuses the 12 pilot
cases and continues through the other 108. Each policy receives the same ordered
Compression originals.

| Policy | Characters complete | Gains / losses | Tokens complete | Gains / losses |
| --- | ---: | ---: | ---: | ---: |
| Compression | 60 | 0 / 0 | 87 | 0 / 0 |
| Semantic-only | 73 | 16 / 3 | 100 | 13 / 0 |
| Attributed trained base | 67 | 7 / 0 | 97 | 10 / 0 |
| Handcrafted stage without fitted selection heads | 63 | 3 / 0 | 88 | 1 / 0 |
| Fitted stack with typed repairs disabled | 79 | 19 / 0 | 102 | 15 / 0 |
| Full stack | 80 | 20 / 0 | 102 | 15 / 0 |
| Full stack without the continuation head | 80 | 20 / 0 | 102 | 15 / 0 |
| Full stack without the final semantic exchange | 68 | 8 / 0 | 97 | 10 / 0 |

Removing the continuation head changes no completeness outcomes. The handcrafted
stage contributes one additional character completion. The final semantic exchange
contributes 12 character and five token completions, with zero paired losses when
held against the same stack with that stage disabled. The fitted policy with typed
repairs disabled recovers eight and loses two character contexts relative to
semantic-only. At tokens it adds two with zero losses. The receipt is
`takeover-ordinary-complete-ablation-personamem-exposed.json`.

The full-stack ablation disagrees with the earlier merged PersonaMem receipt on
five case arms. It adds two and loses one at characters and loses two at tokens.
The earlier receipt combines separately captured live outputs, a post-hoc claim
guard replay, and four scoped native reruns. Direct checks through
`request_with_continuation` with an initially empty semantic cache and unchanged
Compression reproduced both new character completions. They also reproduced one
character and one token loss from the earlier merged receipt and retained the other
token context. Those direct checks cover only the five discrepant case arms.
See `takeover-personamem-native-receipt-discrepancy.json`.

For the two discrepant token requests, issuing a character request first changed
the ordered token context in both cases while leaving completeness unchanged in
each. Encoding each same question alone and with seven original texts changed
its largest MiniLM vector coordinate by 0.0184 and 0.0253, respectively. These
checks show request-order sensitivity and batch-dependent vectors. They leave
the source of the historical completeness differences unresolved.
See `takeover-personamem-batch-order-audit.json`.

### PersonaMem preservation reconciliation

Both disputed complete outputs appear unchanged in the original native JSONL ledger,
the post-hoc claim-guard receipt, and the activity-scoped merged receipt. Neither was
inserted or replaced by a receipt merge. The source registry matches the original
run pin. The ordinary native path, the archived pre-claim path, and the archived
pre-activity path all reproduce the earlier ordered Compression context, routed pool,
and pre-continuation context in each case with the pinned weights. The current claim
guard accepts the proposals on both cases. The recorded semantic alternative is the
first divergent stage in the native comparison. See
`takeover-personamem-live-reconciliation.json`.

The three continuation and retention weight files match both the old run and the
current stack. The four SEL7 weight files, calibrated retrieval, and Phase 2
constructor also match the later QAConv freeze. The current live request uses four
frontier budgets, a top-four semantic exchange, a 0.50 cosine protection threshold,
and a disabled collective head. See `takeover-ordinary-live-effective-config.json`.

The character case originally delivered both required messages at 5,151 characters.
The native replay delivered one at 5,806 characters. The token case originally
delivered both required messages at 7,983 tokens. The comparable character-then-token
native replay delivered one at 8,061 tokens. The original two complete packets are
feasible. Both preservation discrepancies remain failures of current live delivery
against the original recorded outcomes. The archived selector source reproduces the
same failures in the current environment, so the evidence does not attribute the
difference to a selector source change. The early run did not pin its pooled vector
inputs or its complete executable and environment configuration.

The archived evaluation driver reproduces both misses with a fresh cache and with
the saved diagnostic cache. The current native path also reproduces both misses
with the profiled mapped cache format built from only the live-stored originals.
Neither existing cache configuration restores the required originals. See
`takeover-personamem-semantic-reconciliation.json`.

The strongest existing LoCoMo live result is nine character gains and six token
gains, both with zero losses against Compression. The development requirement is
ten gains in each allowance. The two PersonaMem omissions and the LoCoMo shortfall
block candidate qualification, final resource sign-off, and opening the independent
population. The existing model and runtime remain the reference for this audit.

### Routed-pool learning experiment

A source-verified packing diagnostic found room for a missing routed original to
complete 23 character and 22 token contexts on LoCoMo, and 28 character and 15 token
contexts on PersonaMem. This used the known source evidence to choose the original
offline. See `takeover-ordinary-collective-packing-ceiling.json`.

The fitted experiment scores originals from the live routed pool where the existing
continuation stage runs. It uses existing context-conditional features, the same
exact packing and reply closure, and the trained retention check. The fit used 55
complete-context additions from the registered development sources, including 37
outside the existing adjacency offers. It used 32,538 no-edit examples from
verified sufficient contexts. Altered incomplete contexts with unreviewed evidence
were excluded. The corresponding LoCoMo and PersonaMem development and exposed
splits share zero question IDs, original IDs, conversation IDs, or complete history
texts in each corpus. See `takeover-routed-completion-split-audit.json` and
`takeover-routed-completion-sufficiency-fit.json`.

On the 120-question LoCoMo exposed replay the routed head with typed repairs disabled
produced 57 character completions (five gains and one loss against Compression) and
66 token completions (two gains and zero losses). It yielded zero new completions
and lost two at characters and one at tokens against the earlier fitted stack with
the typed repairs disabled. The result is `takeover-routed-completion-locomo-exposed.json`.
The head was rejected. Its weights and evaluation remain available for analysis.

### Semantic exchange against the live incumbent

The two PersonaMem regressions came from candidate delivery. In the native traces the
earlier missing original ranked second in the character context and fifth in the
matched-token context among candidates absent from the incumbent. Both were routed.
Neither survived the semantic policy's separate exact pack of Compression. An exchange
against the actual incumbent fit both candidates and passed the established removal
risk and attribution checks. The character exchange fit at 5,151 characters.
See `takeover-live-semantic-funnel.json`.

The opt-in research entry point can now spend unused semantic exchange slots on
originals from that same routed pool. It ranks candidates against the actual outgoing
context, uses the existing exchange and conservative fitted retention requirement,
and protects earlier live additions and their original replies. The integrated native
request reproduced both PersonaMem recoveries while benchmark-only helpers were blocked.
Its receipt includes the live semantic vector artifacts. See
`takeover-native-semantic-completion-personamem-check.json`.

LoCoMo has a separate ranking bottleneck. In the fixed-pool audit, the previously
developed fitted proposal priorities and pooled semantic scores placed few missing
originals in the first four. The existing speaker attribution improved those ranks.
A targeted live attribution pilot recovered three character contexts and two token
contexts against the prior live selector. This is a targeted development result.
See `takeover-routed-ranking-locomo.json` and
`takeover-attributed-completion-locomo-exposed-pilot.json`.

The connected-window pass reuses the existing semantic and lexical window score.
It only offers already-routed originals and derives neighboring turns from the actual
session order. Previously selected turns that support a window stay in the trial. On the targeted
native LoCoMo check this pass recovered four character and three token contexts over
the prior selector. It also retained the two PersonaMem recoveries. The remaining
Tim request ranked its original first and had a feasible fit. The trained retention
head rejected the particular removal chosen by the packer. The current candidate
retries with such an original protected and applies the same relevance, speaker,
reply, capacity, and fitted-retention checks to the revised cut. That change restores
the token context in the native recheck. See
`takeover-native-connected-locomo-check.json`,
`takeover-connected-semantic-exchange-gates.json`, and
`takeover-native-connected-repack-retention.json`.

The complete LoCoMo live replay of the window policy gained 12 character contexts
and nine token contexts against Compression, with zero losses. The complete native
replay of the repacking candidate gains ten in each allowance, also with zero
losses against unchanged Compression. It retains every previously complete token
context and loses one earlier character completion. On that case the original
selector, the window policy, and the repacking candidate all return incomplete
contexts in controlled native requests. The original selector's stock and
candidate draft were both incomplete before the legacy fitted completeness check
vetoed the draft. See `takeover-native-connected-repack-locomo-exposed.json`,
`takeover-connected-live-preservation-recheck.json`, and
`takeover-native-legacy-completeness-veto-audit.json`.

The repacking candidate completes 44/46 archive character contexts and 46/46
archive token contexts. The verifier materializes the recorded legacy originals,
including their original missing author metadata, in an isolated replay store.
The ordinary live runtime builds the indexes and handles every request. Earlier
and current Compression selections agree on 45 character and 43 token requests.
Both missed character originals are routed and can pass exact exchange and
retention checks. They rank 26th and eighth in the baseline semantic ranking and
are absent from the separate semantic proposals. Neither is recovered in current
native requests with the supplemental stage disabled. See
`takeover-native-connected-repack-archive.json` and
`takeover-native-archive-semantic-funnel.json`.

Early HaluMem has a genuine character regression in the supplemental exchange.
Compression, the fitted base, and the preceding semantic exchange all deliver the
complete context. The new exchange drops a required original. Keeping all of the
earlier fitted protections restores this context in the live probe and prevents
both PersonaMem recoveries. The fitted witness and complete-set scores disagree
about which originals to retain in the PersonaMem cases. See
`takeover-semantic-preservation-stage-audit.json`,
`takeover-semantic-inherited-fitted-protection-pilot.json`, and
`takeover-fitted-witness-exchange-comparison.json`.

The complete PersonaMem live replay delivers 85/120 character contexts and 109/120
token contexts. Compression delivers 60/120 and 87/120. The candidate gains 25 and
22 with zero paired losses and retains every earlier complete context, including
both disputed recoveries. Previous, Fresh, and Crowded also retain every complete
context. The per-request selections and vector hashes are available in the seven
native replay receipts indexed by `takeover-semantic-development-gates.json`.

#### Fitted-retention follow-up

The opt-in fitted-retention policy lets the existing complete-set head resolve a
disputed removal when the initial fitted selector marks the original for protection.
It scores the proposed and removed originals against the same retained context,
then tries another exact cut if the fitted score favors keeping the earlier original.
The probe preserves the HaluMem context, both PersonaMem restorations, and all six
new LoCoMo completions from the repacking replay. See
`takeover-live-fitted-retention-probe.json`.

The integrated policy's full native HaluMem replay completes 35/36 character contexts
and 36/36 token contexts. All earlier completions and all 72 ordered Compression
contexts match the preservation reference. Direct checks retain both PersonaMem
restorations and still miss both archive character contexts and the earlier LoCoMo
character recovery. See `takeover-fitted-retention-preservation.json` for the
separate native rechecks. The exact earlier source bytes are archived in
`takeover-fitted-retention-verified-source`. A later formatting pass preserves the
parsed Python syntax.

The existing complete-head ranking recovers one archive miss and the LoCoMo miss
in separate native probes. The existing combined priority ranking recovers both
archive misses. Choosing a complete outgoing plan using the fitted scores or
interleaving the two rankings before packing displaces established LoCoMo and
PersonaMem recoveries. Trying both rankings after the connected exchange while
protecting its additions retains the probed recoveries and leaves the same three
preservation misses. See `takeover-live-fitted-proposals-probe.json`,
`takeover-live-fitted-plans-probe.json`, and
`takeover-live-fitted-supplement-probe.json`. There is no qualifying freeze.

#### Exact coexistence and local exchanges

The fitted-retention replay matched the reference selections and ordered
Compression contexts on all eleven audited requests. The evaluator checked
complete evidence groups only after the live selections returned. The three
incomplete character contexts have feasible reply-closed exchanges inside the
unchanged routed pool.

| Request | Add all required originals to the current context | Fewest current originals to remove | Resulting exact character count |
| --- | ---: | ---: | ---: |
| Archive `62a22bf9041be501379bae3f` | 5,957 | 0 | 5,957 |
| Archive `df6097c9fa16e97028e8c9c8` | 6,164 | 1 | 5,922 |
| LoCoMo `locomo:conv-42:q12` | 6,305 | 1 | 5,965 |

The current context and every individually successful full alternative exceed
6,000 characters when combined. The three minimum-cut contexts fit within
both the character and exact Qwen allowances. The IDs, replies, exact counts,
and fitted scores are recorded in
`takeover-fitted-selection-conflict-ceiling.json`.

The second archive case has a complete 5,855-character exchange whose fitted
removal logit is −0.832, below the existing −log(2) cutoff. The release's
cosine guard blocks this exchange. Once the probe removes that guard, an
incomplete exchange over the identical retained context and same outgoing
original still ranks higher. The complete exchange has witness and
complete-set margins of 0.507 and 4.282. The incomplete exchange has margins of
4.056 and 7.812, with the same −0.832 removal logit. The existing collective
head scores those respective contexts 0.285 and 0.379.

In LoCoMo, both required additions fit with the same one-original cut at
5,965 characters. With that exact retained context, the complete-set margin
favors a single incomplete addition, 6.884 versus 3.845, and the witness
margin favors a different incomplete pair, 4.891 versus 4.551. The existing
collective scorer also prefers an incomplete pair over the complete one
with the identical outgoing original, 0.280 versus 0.274. The local probe
with conservative removal and both fitted margins recovers the first archive
case and leaves the other two incomplete. The collective-score probe
leaves all three incomplete. The probes reuse existing weights and route
ordinary source data. Their evaluation artifacts are
`takeover-local-fit-blocked-cuts.json`,
`takeover-local-fitted-reconciliation-probe.json`,
`takeover-contextual-fitted-reconciliation-probe.json`, and
`takeover-collective-local-reconciliation-probe.json`.

#### Standalone matched-token reproducibility

The fitted-retention reference recovers LoCoMo `locomo:conv-47:q17` with matched
tokens after a character request. It misses when run independently from the
same indexed history. Both executions deliver the same Compression and
routed originals and the same initial continuation input. The
pre-semantic and final selections differ, and 237 of 238 shared pooled
vectors change, with a maximum component delta of 0.04104. The existing
quantized encoder batches cache misses, so earlier requests can determine
the batch in which the same text was encoded.

Using the same encoder and weights with one span per invocation yields
bitwise agreement for all 238 shared pooled vectors and identical
selection stages. The token request is complete in both execution orders.
The same representation restores the LoCoMo character context while keeping
all six other checked LoCoMo gains and the checked PersonaMem and HaluMem
recoveries with fitted retention. Both archive character cases still require
selection changes. The vectors use the existing encoder and tokenizer.
See `takeover-semantic-request-order-audit.json` and
`takeover-canonical-span-request-order-audit.json`, and
`takeover-canonical-span-fitting-probe.json`.

#### Fitted reconciliation with a common proposal context

The fitted reconciliation mode keeps the initial fitted-retention result.
Existing fitted complete and combined-priority ranks nominate routed originals.
Feasible reply-closed additions use either existing capacity or one permitted
cut. Both the witness and complete heads must prefer a cut's incoming evidence
in the same retained context, and the existing removal head and speaker
checks remain in force. The policy prioritizes additions that fit without a
cut. It ranks feasible incoming evidence with the existing fitted priority
formula, computed against one common selected context, and recomputes it if
an addition changes that context. This keeps the fitted semantic relevance
channel that the direct head comparison omitted.

With per-span vectors the probe completes all three disputed requests. An
unmodified native entry point with the new mode completes both target archive
requests under both allowances. The selection uses ordinary live inputs.
See `takeover-canonical-same-anchor-priority-probe.json` and
`takeover-native-canonical-reconciliation-archive-check.json`. Qualification
requires a complete replay of every registered development board.

#### Preservation through speaker and reply dependencies

The complete first reconciliation replays reached 46/46 Archive contexts
under both allowances and 11 paired LoCoMo gains with zero losses under
both allowances. HaluMem and Fresh preserved their earlier complete
contexts. Three other preservation checks exposed distinct loss
mechanisms:

- In Crowded, the final exchange dropped a statement by the explicitly
  requested second speaker in favor of another speaker. The exchange now
  uses the actual session order for explicit ordinal speaker attribution.
- In Previous, both the short elliptical answer and its preceding
  question were present before semantic completion. The later stage
  dropped the antecedent. Live reply units now retain that dependency
  when both originals already occupy the selected context. The relationship
  is inferred from the stored thread and the reply wording.
- In PersonaMem, fitted semantic completion recovered a required original
  absent from Compression. Reconciliation then exchanged it for an
  unrelated original with a fitted margin of 0.232. The final exchange
  now carries forward the same protection for earlier semantic additions
  that those stages already apply internally.

The speaker and reply correction cleared the complete Previous (18/18)
and Crowded (8/8) boards at both allowances. These replay results precede
the semantic-stage retention correction. The complete development
qualification uses the same final live mode for every board. Previously
generated per-span vectors may warm the real runtime cache after checking
their encoder and file identities. Each decision is recomputed from the
live request and scored separately.

#### Remaining fitted-score conflicts

Moving semantic-stage protection to the point where the exchange commits
avoids substituting a different cut when the preferred exchange conflicts
with an earlier recovery. The full HaluMem post-selection replay delivered
35/36 character contexts and 36/36 token contexts, with 3/0 and 1/0 paired
gains/losses and no earlier completions lost. Its 72 ordered Compression
contexts matched the prior native controls.

PersonaMem `10920f3b-f672-4d7f-89ad-2fe1f63d7151` remains incomplete.
The earlier complete version replayed through the actual batched
fitted-retention path. It has the same Compression input, routed pool and
pre-semantic selection as the canonical variant. Both complete originals
are routed. The previously selected original survives canonical
nomination, and the exact reply-closed, one-cut context is 5,472
characters. The witness and complete heads favor that exchange by
1.553 and 0.873 on the same retained context. The fitted removal logit
is −0.634, above the retained −0.693 cutoff. The evaluator's exhaustive
local check over the already routed pool found no complete exchange that
passes the fitted checks. Using the existing index's stored original
vectors also leaves this request incomplete. See
`takeover-personamem-paired-conflict.json` and
`takeover-indexed-personamem-vector-probe.json`.

PersonaMem `d0ac9ffe-0e45-43e2-8f5b-01f86f14862e` has the complementary
failure. The canonical fitted-retention context is complete, then the
local fitted resolver exchanges the necessary original for an unrelated
one. Both conditional heads favor the harmful exchange, with a minimum
margin of 0.933. The older cosine protection preserves this original in
the native probe and blocks one of the verified archive recoveries.
See `takeover-remaining-personamem-stage-audit.json`,
`takeover-personamem-cosine-conflicts.json`, and
`takeover-canonical-reconciliation-cosine-audit.json`.

The complete seven-board retained-reconciliation replay had identical
ordered Compression decisions to the earlier native controls on every
request. Archive completed 46/46 under both allowances. LoCoMo gained
11 and lost zero under both allowances, with every established completion
preserved. Previous, Fresh and Crowded preserved all earlier completions.
PersonaMem completed 82/120 at characters with 24 gains and two losses
against Compression and 110/120 at tokens with 23 gains and zero losses.
Four earlier PersonaMem character completions were lost. See
`takeover-retained-reconciliation-gates-failed.json` for the pinned
complete replay and its case-level preservation failures.

All four PersonaMem character failures reproduced through the current
post-selection runtime. Its native rechecks complete both archive targets
and the disputed LoCoMo target under both allowances, and its complete
HaluMem replay preserves the earlier result. The standalone LoCoMo
token check agrees after warming and with an empty cache, including all
238 shared pooled vectors. The live append probe delivers the updated
original and its antecedent immediately under both allowances. The
final resource, freeze and independent gates remain pending on
PersonaMem preservation. See
`takeover-native-postselection-reconciliation-personamem-failures.json`,
`takeover-postselection-semantic-request-order-audit.json`, and
`takeover-postselection-append-visibility.json`.

#### Fitted transition supervision audit

The native failure timeline locates four distinct decisions with the pooled
vectors, routed originals and serializer held fixed.

| PersonaMem case prefix | Actual local decision | Information the selected context lacks |
| --- | --- | --- |
| `10920f3b` | Original 67 is nominated. The live resolver exchanges original 3 for 64. | Source 67 describes activities that renewed the speaker's interest in filmmaking. Source 64 describes another ongoing content outlet. |
| `ab2ae798` | Original 21 is routed and falls outside both current shortlists. The final exchange offers original 58. | Source 21 says mixing different learning methods left the speaker scattered and unfocused. Source 58 describes finding a suitable method and omits the prior adverse experience. |
| `d0ac9ffe` | The final exchange replaces original 9 with 162. | The speaker's romantic-literature reading preference disappears. The new source describes a dating blog and personal growth. |
| `9f8abbfe` | The final exchange replaces original 5 with 172. One common retained original, 174, is outside the projection used to score the exchange. | The earlier source describes hosting a classic-thriller evening and keeping guests engaged. The replacement describes attending an unengaging literary festival. |

`RetentionView.row` takes the actual remaining originals as input. It reduces
them to lexical coverage, facet coverage and maximum similarities with the
outgoing original. The training receipt for the live unbound head derives its
labels from omissions out of sufficient contexts. It does not train a
matched comparison of two different incoming replacements at the same cut.
For `10920f3b`, removing original 3 alone scores −0.608. Adding the
verified replacement 67 lowers predicted removal risk only to −0.634.
Adding the insufficient replacement 64 lowers it further to −0.708.
The removal head recognizes some redundancy while ranking the harmful
order of alternatives first. Both alternatives share the same retained
originals and fit the exact allowance. The outgoing source describes
joining a film club and has a whole-source query cosine of 0.617.
The insufficient replacement reduces weighted uncovered query words to
0.016, compared with 0.026 for the verified replacement. Restoring just
that input to the deletion-only value raises the insufficient
replacement's risk logit by 0.100. The head is responding to repeated
query wording while the relevant evidence concerns what renewed the
speaker's interest in filmmaking.

The witness and completeness heads train on additions to delivered
Compression. Complete stocks are masked out of the completeness loss.
The previous marginal learner labels gains in partial witness coverage.
Its later learned exchange fit forbids stock removals in the transition
generator. The older collective and transition verifiers use global set
summaries, with the earlier before/after transition labels also tied to
partial progress. These objectives give limited evidence about the
exact sufficiency difference between two real substitutes, particularly
when a Compression original is the one displaced.

The paired audit includes 20 requests with both complete and incomplete
feasible proposals across the registered boards. Mean within-request
pair accuracy is 0.574 for removal, 0.580 for cosine, 0.578 for the
collective verifier, 0.526 for the older evidence state, 0.600 for
witness margin, and 0.616 for completeness margin. Referencing candidate
rank to the original proposal universe gives 0.593 and 0.607 for the
two evidence heads. This adjustment fails to explain the conflict on
its own. The evaluator receipts are
`takeover-replacement-decision-audit.json` and
`takeover-complete-failure-timeline.json`. A signed pair comparison fit
to the existing scores on other boards only reaches 0.519 mean pair
accuracy. On the held-out PersonaMem four it ranks an incomplete
proposal first for every failure with comparable projected rows
(`10920f3b`, `ab2ae798`, `d0ac9ffe`). Its input lacks the full
prepared projection for `9f8abbfe`. See
`takeover-existing-signals-board-holdout.json`.

#### Exact-outcome proposal experiment

The replacement experiment trains on the exact sufficiency of the
resulting reply-closed packet, including valid stock cuts and the
unchanged packet. It uses the existing fitting rosters for LoCoMo and
PersonaMem. Their case IDs, conversation families and original IDs are
disjoint from the corresponding exposed regression boards. The split for
the diagnostic fit holds out entire conversation families. A controlled
variant adds local passage redundancy and query coverage computed from
the existing indexed wordpiece vectors. These features include the
actual retained originals in both sides of the comparison, including
originals outside the proposal head's projection.

The two variants use the same 44,151 fitting rows and 155 held-family
matched proposal comparisons. The summary variant gains nine and loses
zero on these comparisons. The passage variant gains ten and loses zero.
The complete 22-request live diagnostic produces 18 complete contexts
for the current selector, 17 for the summary variant and 16 for the
passage variant. Both variants rank incomplete outputs ahead of
feasible complete Archive proposals on the two restored requests.
Both also miss the same three PersonaMem cases. The most favorable
summary model ranks the first sufficient PersonaMem option second at
`10920f3b` and `d0ac9ffe`, and twelfth at `ab2ae798`.
The older native contextual classifier, tested on equal retained
material, also prefers the incomplete side on its established
gain/competition score for all four PersonaMem pairs.

For the Archive `df6097c9` and PersonaMem `10920f3b` comparisons,
the contextual model's gain, retention and one-minus-competition
differences have conflicting signs. Twice the Archive difference plus
the PersonaMem difference is negative in all three coordinates.
Consequently, no nonnegative fixed linear blend of those three
scores can rank both complete proposals above their paired
incomplete alternatives. The numeric certificate is
`takeover-contextual-score-conflict-certificate.json`.

The unresolved distinction is the ordered claim expressed by the
original, including its speaker, action and outcome. The current
coverage features can recognize words and nearby topical spans without
distinguishing a prior adverse experience from a successful exploration,
or hosting guests from attending an unrelated event. The learned
before/after objective and the local passage features do not jointly
qualify on the exposed development replays. The two trial models remain
evaluation artifacts. The experiment, raw live comparisons and fixed
scope are pinned in `takeover-fitted-decision-qualification-blocker.json`.

## Pretrained semantic grounding

The fitted-reconciliation reference was pinned before the probes in
`takeover-semantic-grounding-reference.json`. Its 169 pins cover the
implementation, fitted weights, encoder, capacity tokenizer and related
evaluation inputs. A fresh replay of the four registered PersonaMem
character failures reproduced the exact selected and Compression originals
in all four requests. The two losses against Compression persisted.
`takeover-semantic-grounding-reference-live-recheck.json` holds the replay.

HANS and PAWS motivated separate high-overlap tests for role inversion,
object identity, causal substitution and event identity. The HANS release
declares MIT terms. Google's PAWS release grants broad reuse and requests
attribution. The QA-SRL Bank client repository has an MIT license.
Its language annotations and underlying source text require a separate
release and provenance check. QASem describes complementary verb,
nominalization and discourse annotations. Its parser package and
training releases were excluded from the experiment pending the applicable
asset licenses and because generation was outside the runtime constraints.
QA-Align illustrates one supervision target for preservation through
predicate–argument alignment across texts, and QED illustrates
question-to-source grounding with linked referents and supporting sentences.
[HANS paper](https://aclanthology.org/P19-1334/)
[HANS license](https://github.com/tommccoy1/hans/blob/master/LICENSE.md)
[PAWS paper](https://aclanthology.org/N19-1131/)
[PAWS license](https://github.com/google-research-datasets/paws/blob/master/LICENSE)
[QA-SRL Bank paper](https://aclanthology.org/P18-1191/)
[QA-SRL repository](https://github.com/uwnlp/qasrl-bank)
[QASem repository](https://github.com/kleinay/QASem)
[QA-Align paper](https://aclanthology.org/2021.emnlp-main.778/)
[QED paper](https://aclanthology.org/2021.tacl-1.48/)

The probes ran locally on CPU with fixed quantized ONNX graphs. The acquired
models were EttinX-NLI XS (MIT), DeBERTa V3 XSmall NLI (Apache-2.0) and Kniv
V8 Tiny English (Apache-2.0). Each release receipt records the publisher
revision and SHA-256 of every acquired file. The Kniv probe runs the learned
role and coreference graphs directly. The dependency decoder, rule-based
fact generator and answering models play no part in the experiment. No
external dataset was acquired and the ten comparison requests came from
already exposed Archive, LoCoMo, PersonaMem and HaluMem runs.
[EttinX](https://huggingface.co/onnx-community/EttinX-nli-xs-ONNX)
[DeBERTa](https://huggingface.co/cross-encoder/nli-deberta-v3-xsmall)
[Kniv](https://huggingface.co/dragonscale-ai/kniv-v8-tiny-en)

With evaluator-authored statements, DeBERTa prefers the sufficient full
packet in all four PersonaMem cases. It misses the LoCoMo meeting-location
comparison and rates complete Archive support for the pescatarian and
museum cases at 0.010 and 0.037. Those statement scores are diagnostic.
Ordinary questions do not supply the unknown fact as a declarative
hypothesis. With only the question, the sufficient packet ranks above
its alternative in eight of ten DeBERTa probes and five of ten EttinX
probes. In the eight constructed relationship controls, DeBERTa labels the
false causal claim as entailed at 0.942. EttinX reverses the preference
for the completed outcome and the separate episode, and assigns entailment
to both objects in the object substitution.

The learned role and coreference spans add original-text links. Using the
same live question over linked spans, DeBERTa still prefers the
insufficient SFMOMA, movie-night and changed clothing preference
alternatives. The movie-night pair scores 0.0070 on the sufficient side
and 0.0118 on the insufficient side. This comparison uses the actual source
text and reply dependencies. A sentence-level role frame can identify
the host of a particular event, but identifying the hosting event the
current request needs remains a separate missing ability.

The workout request tests proposal admission independently. Its required
original was available among the 42 actual routed originals and absent
from the five fitted nominations. DeBERTa ranked it third using whole
originals, while the learned role-span view with the same classifier
ranked it 38th. EttinX ranked it 35th on whole originals and 39th on
role spans. The DeBERTa admission result is useful evidence of where a
candidate can enter consideration. It does not supply a preservation
decision for the resulting packet.
`takeover-grounded-workout-route.json` includes the exact route, source
scores and fitted nominations.

The same limitation appears in the already-routed PersonaMem controls.
After restricting the source-ranked scores to the audited live routes,
EttinX with role spans ranks the romantic-literature original first.
It ranks the hosting original 39th of 42 and the 5,472-character film
replacement's original 67th of 83. The beneficial film exchange and
the harmful topical exchange have the same cut. Given the evaluator's
causal statement, DeBERTa assigns 0.990 to the beneficial inserted
original and 0.066 to the harmful inserted original. The known claim
supplies the causal relationship that the operational ranker must
identify for itself.

DeBERTa's whole-original score puts the hosting original fourth in its
42-original route. The corresponding role-span score puts it 39th. In
the book recommendation route, both verified originals rank below 40th
on whole originals and rise to 10th and 18th with role spans. Both
models' route ranks use the exact audited route membership. The raw
transition receipts also retain scores for the full preparation frame.

An untruncated EttinX comparison supplies each feasible packet and all its
originals in one input. The longest pairs were 659 to 987 tokens within
the teacher's 8,192-token limit. With the live question the model ranks
only six of ten complete packets first, and prefers the harmful film
exchange. When asked whether the entire omitted movie-night original is
entailed, it scores the insufficient replacement packet at 0.9911 and
the sufficient packet at 0.9922. Evaluating the whole packet still
produces an incorrect preservation signal.
`takeover-grounded-full-packet-ettinx.json` holds these comparisons.

The experiment receipts live in `outputs/context-selection-development`.
`takeover-grounded-relationships-{ettinx,deberta}.json` records the
evaluator-claim and ordinary-question comparisons.
`takeover-grounded-spans-ettinx.json` records source-to-source entailment
and the role spans with source offsets. `takeover-grounded-discourse-deberta.json`
records the learned links and the original text used for each comparison.
The commands below reproduce the paired probes against the pinned local
graphs. The fresh reference replay refuses to overwrite an existing
receipt.

```powershell
$env:PYTHONPATH = 'scripts;.'
$env:OPENBLAS_NUM_THREADS = '1'
$diag = 'outputs/context-selection-development'
.\.venv\Scripts\python.exe -sB "$diag/probe-grounded-relationships.py" ettinx
.\.venv\Scripts\python.exe -sB "$diag/probe-grounded-relationships.py" deberta
.\.venv\Scripts\python.exe -sB "$diag/probe-grounded-spans.py" ettinx
.\.venv\Scripts\python.exe -sB "$diag/probe-grounded-discourse.py"
.\.venv\Scripts\python.exe -sB "$diag/probe-grounded-packet-entailment.py"
.\.venv\Scripts\python.exe -sB "$diag/probe-workout-proposal-grounding.py" "$diag/workout-route-replay.json"
.\.venv\Scripts\python.exe -sB "$diag/check-postselection-preservation.py" `
    --failures "$diag/takeover-retained-reconciliation-gates-failed.json" `
    --output "$diag/takeover-semantic-grounding-reference-live-replay.json"
```

The four current PersonaMem character preservation misses still block
development qualification. The probe checkpoints remain research artifacts.
There is no accepted replacement configuration to resource-profile or
freeze, and the independent population remains sealed. The exact gate
evidence and reproducibility hashes are recorded in
`takeover-semantic-grounding-qualification-blocker.json`.

## Prospective suitability protocol

Development qualification and preservation precede freezing and resource validation.
The freeze records the executable dependency closure, model and tokenizer bytes,
effective configuration, and the exact candidate used for profiling and evaluation.
The independent source stays sealed until the freeze and resource checks pass.

Before baseline execution, lock the authorized release, source lineage and licensing,
structural eligibility, sampling seed and procedure, and the 120-question roster
digest. Select the roster by the registered procedure across eligible source histories,
with no preference based on baseline outcomes, annotations about answer difficulty,
or candidate outputs. The fixed seed is `InfiniteMem-independent-suitability-v1`.
Order histories and their author question locators by SHA-256 of the seed and stable
source locator, then take one question per history per round until reaching 120.
Use the release's locators as tie breakers. Deduplicate questions before taking the
roster. The evaluator verifies complete alternative groups of original
evidence before scoring any policy. The development workspace receives the roster
commitment and aggregate suitability result. Case text, annotations, outcomes, and
original identifiers stay inside evaluator custody during qualification.

The isolated evaluator runs unchanged live Compression on the entire fixed roster
and verifies the exact serialized 6,000-character and 8,064-Qwen-input-token allowances,
including the 128-token output reservation. It then computes, independently in each
allowance, how many incomplete Compression cases have a complete verified evidence
group whose original messages and required reply dependencies fit. This is the
witnessed ceiling on paired gains under the registered evidence. A Compression count
above 110/120 or a witnessed ceiling below ten in either allowance disqualifies the
whole roster before candidate scoring. Infeasible cases stay in the registered
denominator. The evaluator releases only the committed roster digest, both aggregate
Compression totals, both feasible-incomplete counts, and the suitability verdict.

The same 120 cases and evidence definitions carry forward if the roster passes.
The frozen candidate receives ordinary question and history inputs and produces
original IDs. The evaluator scores gains and losses per request against the unchanged
Compression contexts. Each allowance requires at least ten gains and zero losses.
No roster repair, substitution, or resampling within a failed population is allowed.
This protocol has been recorded without accessing a new population.
