# Continuous development record

## December 7 continuation

The four pinned SEL7 heads match `unified-final-receipt.json`. They contain 106,252
learned parameters across witness, complete-set, removal-risk and stock-sufficiency
heads, plus 3,376 normalization scalars, and occupy 405,342 compressed bytes. These counts
exclude the frozen MiniLM
encoder. The saved code hashes for `unified.py`, `fixture_eval.py` and the paired
profiler already differed from the checkout before the continuation. The current
uniform SEL7 policy reproduced both 46/46 archive boards, PersonaMem exposed 10/0
and 13/0, and strict LoCoMo exposed 5/3 and 3/0.

The downloaded MiniLM checkpoint has 22,713,216 learned weights in its published
floating-point package. The pinned CPU ONNX graph uses 22,565,376 learned weights
and biases in its encoder, with a 23,046,789-byte file. The three auxiliary
stock-completeness heads contribute 50,755 additional learned weights. The older
witness guard used on the matched-token arm contributes 34,753. With the four
unified heads, the configured SEL7 matched-token stack has 191,760 learned head
parameters and 22,757,136 unique learned parameters including the encoder.
The head files used by that configuration occupy 737,847 compressed bytes.
The optional disabled collective head is outside those counts.
[MiniLM checkpoint metadata](https://huggingface.co/api/models/sentence-transformers/all-MiniLM-L6-v2)

### Discovery and assembly

Every witness on the 120-question exposed LoCoMo panel is available and feasible
under both exact allowances when the evaluator searches the full history. The
routed pool has a complete witness on 87/120. Sixty-four additional unseen originals
raise that to 96/120 for direct MiniLM, 97/120 with date and conversational address
signals, and 100/120 for one-step evidence-conditioned discovery. The corresponding
three results on the 80-question development board are 72, 71 and 70, from 65 routed.
The bounded expansion reuses local conversation order and cross-session corroboration.
The difference between the two boards warrants keeping the expansion experimental.

The pinned MIT-licensed Qdrant BGE-small ONNX comparison used CPU-only normalized
CLS vectors. It reached 71/80 with direct semantic discovery and 71/80 when re-encoding
the question with an existing original; the same-size MiniLM control reached 72/80.
The BGE checkpoint and hashes are registered in `bge.py`. The reported discovery
counts measure candidate reachability and exact cover, independently of what any
selector actually delivers. [Qdrant port](https://huggingface.co/Qdrant/bge-small-en-v1.5-onnx-Q) ·
[BAAI encoder](https://huggingface.co/BAAI/bge-small-en-v1.5) ·
[Evidence-conditioned lexical expansion](https://arxiv.org/abs/2611.33124) ·
[Multi-hop retrieval](https://github.com/facebookresearch/multihop_dense_retrieval)

The structured perturbation head ranked exact-capacity contexts using matched
complete and incomplete states. On the same pool it found 32 character gains and
6 losses on exposed PersonaMem and 4 gains and 8 losses on exposed LoCoMo. It lost
7 sufficient archive character contexts and 6 matched-token contexts. The beam
therefore has no adoption result. The first end-to-end conditioned-expansion receipt
is diagnostic because hydrating the added pool changed the cached reference. The
replay now requires a saved fixed-pool reference when expansion is enabled.

The per-original removal model trained on 9,676 counterfactual rows. It reduced
exposed LoCoMo character losses from three to one, with four gains, but suppressed
one archive recovery and one PersonaMem recovery in each allowance. The verified
native-adjacency policy preserved both archive boards and retained the three
LoCoMo character regressions. The 128-option audit found repeated equivalent edits
after subtracting stock, but removing the repeats did not increase LoCoMo's
character witness coverage with native units. Those controls localize the major
remaining problem to deciding which information an original contributes.

The subsequent attribution and exact-capacity repacking variant preserved the
five established LoCoMo character gains and restored all three prior character
regressions on the exposed board. It moved Compression from 53/120 to 58/120,
with five gains and zero losses. Including first-person authorship and actual
original roles preserved the 46/46 archive board at both allowances. The
character deployment-shaped profile for this policy used 201.0 MB peak working
set, with a 1,451 ms median and 2,403 ms P95 over 30 distinct queries.
See `takeover-character-attribution-25k.json`.

Additional fitting uses the reviewed same-topic competitor annotations in the
existing fit roster with genuine Compression stocks. The fit roster contains
860 histories that can be ingested verbatim through the native store. The scoped
manifest records nine exclusions for unsupported roles and nine for incompatible
attribution. The original roster and initial stock receipts remain available.
Among the first verified subset, the marginal contribution model trained on 963
rows and 1,069 matched pairs. It preserved the archive and reached exposed LoCoMo
6 gains / 4 losses at characters and 4 gains / 0 losses at tokens. The additional
gain and preservation gate are separate results.

### Exact token fragments

The research runtime accepts a verified token capacity as an opt-in indexing
configuration. It backfills existing originals and writes counts for accepted appends
in the same token sidecar. Keys bind the entire serialized original plus the verified
tokenizer and fragment version. Missing derived entries can be calculated on demand.
Empty and singleton requests use the full count; multi-message requests account for
the complete question, template, and first and last boundaries. The original character
and token allowance definitions still apply.

The first corrected 25,000-message matched-token profile measured a 3,318 ms first
stock request, 1,704 ms unified median and 2,181 ms unified P95. The 8,380 ms one-time
backfill added 2,043,904 bytes, the append took 527 ms, and peak working set was
447.1 MB with 515.0 MB private commit. Exact counts for all 60 outgoing requests
were within 8,064 tokens. These results use the corrected stock arm; the earlier
token timing selected from the character stock. The measurement receipt is
`takeover-token-indexed-25k.json`.

The later profiler calls the stock-only runtime entry point and verifies that it
returns the same stock IDs assembled inside the selector request. The shared
MiniLM session reproduced the original vector values and source spans in the
direct equivalence check. The memory-mapped semantic cache preserves the verified
float32 rows and loads only the pages used for requested originals. With an 8 MiB
wordpiece cache and pre-indexed token fragments, the mapped 25,000-message profile
measured **313.8 MB peak working set** and **294.2 MB private commit**. The concurrent
profile recorded **2,649 ms median and 5,875 ms P95** for matched-token selection,
and the appended correction was verified on the next request. The CPU timing is
from a run with concurrent development work.
`takeover-token-mapped-25k.json` contains the per-request measurements.

A from-originals rebuild of the registered 25,000 distinct originals produced
128,888,832 bytes of source and derived indexes and a 28,327,936-byte token sidecar.
It took 592.2 seconds with other development work active. On the copied,
already-built index the character-only mapped path used **193.9 MB peak working
set** and **180.7 MB private commit**. Its 30 paired queries measured **1,341 ms
median and 2,381 ms P95** for the unified path versus **830 ms median** for
unmodified stock decisions. See `takeover-character-rebuilt-25k.json` and
`takeover-character-mapped-25k.json`.

### Qualified exposed-board candidate

The final exposed replay removes a newly added parallel first-person experience
only when the question identifies an ordinal speaker, the other speaker volunteered
the experience in the next actual turn, and the selected previous turn gives the
requested speaker's own reason. It preserves Compression originals and native
reply requirements. This removes the one remaining reviewed competing original
on the fresh token panel while retaining its correct original. The rule uses
source turn order and roles. The replay also checks all prior SEL7 completions.

| Board | Characters, Compression → candidate | Matched tokens, Compression → candidate |
| --- | --- | --- |
| Archive | 34 → 46 of 46, 12 gains / 0 losses | 40 → 46 of 46, 6 / 0 |
| LoCoMo exposed | 53 → 58 of 120, 5 / 0 | 64 → 67 of 120, 3 / 0 |
| PersonaMem exposed | 60 → 70 of 120, 10 / 0 | 87 → 100 of 120, 13 / 0 |
| Previous | 14 → 16 of 18, 2 / 0 | 18 → 18 of 18, 0 / 0 |
| Fresh | 15 → 16 of 18, 1 / 0 | 18 → 18 of 18, 0 / 0 |
| Crowded | 8 → 8 of 8, 0 / 0 | 8 → 8 of 8, 0 / 0 |
| HaluMem early | 32 → 35 of 36, 3 / 0 | 35 → 36 of 36, 1 / 0 |

The receipts are `takeover-personal-qualified-main.json` and
`takeover-personal-qualified-regressions.json`. They contain semantic-only selection,
SEL7 and stock decisions, plus all context IDs, witness and reply checks. The character
25,000-original profile of this version measured 1,087.3 ms median, 1,643.9 ms P95,
2,300.6 ms maximum and 198.5 MB peak working set.

The use of discovered originals without displacing incumbent evidence increased
pool coverage to 100/120 on LoCoMo and 120/120 on PersonaMem, with the same delivered
complete count as the routed candidate. The candidate retains the routed pool since
the expansion has no demonstrated delivery benefit. The selection and discovery
receipts preserve this distinction.

The full delivery funnel found 33 LoCoMo omissions outside the routed pool in both
arms. Among the other omissions, 26 character cases and 20 token cases still have
every required original in eligible options. The corresponding counts are 42 and 16
on PersonaMem. Exact witness unions show that preserving every incumbent original
allows zero further exposed LoCoMo recoveries and one PersonaMem character recovery,
even when the evaluator can use the whole history. When the evaluator can replace the
selector's added originals and must keep every incumbent Compression original, the
full-history ceilings rise to 24 and 28 LoCoMo recoveries and 17 and 11 PersonaMem
recoveries. These are oracle bounds, recorded separately from delivered contexts.

The candidate and REALTALK sampling procedure were frozen in
`takeover-realtalk-freeze.json` before downloading the official preprocessed transcripts.
The seal digest is `007b74d3597e70d52ce893677d047be81d5bec0e8b969c7af531b04c4a4ae287`.
The fixed evaluator requires 120 distinct questions and every registered witness in
original released text. It treats all registered IDs as required and measures whether
that strict witness can fit both allowances. MemUse has prior Iteration 41 development
exposure and 72 released positive instances. No answering model was called.

See the [research integration guide](../../transfer/SELECTOR_INTEGRATION.md) for the live
entry point and reproduction commands. The production selector remains unchanged.

### Prospective REALTALK result

The freeze was evaluated on 120 distinct questions sampled from 649 eligible questions,
covering all ten conversations and 40 questions in each released category. There were
78 questions with multiple required originals. Of 728 release records, 76 lacked
complete locators in released original text, two lacked annotations, and one repeated a
question. The import amendment maps the author-released `clean_text` field and
formatting around evidence IDs. The first import had produced zero cases and no scores.

| Policy | 6,000 characters | 8,064 matched tokens |
| --- | --- | --- |
| Compression | 34/120 | 40/120 |
| Semantic-only | 38/120, 4 gains / 0 losses | 46/120, 6 / 0 |
| SEL7 | 38/120, 4 / 0 | 43/120, 3 / 0 |
| Attribution-aware repacking | 37/120, 4 / 1 | 43/120, 3 / 0 |

The routed pool contained a complete witness on 79/120. Full-history witnesses
fit on 119/120 at characters and all 120 at matched tokens. The single oversized
case stays in the fixed denominator. Of the candidate omissions, 41 in each arm
lack a routed witness, while 42 character and 36 token omissions have a complete
witness in the pool. The character loss omitted a firsthand occurrence in a
counting question while adding related activities from a different episode.
A later scope-specific repair restored that case on the now-exposed replay.
It provides no additional independent validation. The frozen result and original
receipt remain intact in `takeover-realtalk-independent.json`.

### Resumed development after the independent failure

The exact-transition head was evaluated with its saved weights (`7555aa71…`). It lost
two previously recovered character contexts and one matched-token context on exposed
LoCoMo. It also lost six prior character recoveries and one token recovery on PersonaMem,
and two previous character recoveries. On REALTALK training/exposed data it scored 4/1
characters and 6/0 matched tokens. These comparisons rule out replacing the preserved
candidate with that head. See `takeover-exact-transition-main.json` and
`takeover-exact-transition-regressions.json`.

The four natural high-capacity omissions were resolved in the exposed boards by binding
an explicit ordinal speaker and selecting the relevant firsthand episode with the actual
adjacent antecedent for elliptical turns. The cost check prices complete original messages
and charges removal for a whole native reply-dependent group. Results are 18/18 Previous,
18/18 Fresh, 46/46 archive and 8/8 crowded in both arms. LoCoMo and PersonaMem retain
their prior complete counts and zero losses. A live runtime probe selected the complete
original witness on all four cases under both capacities. Receipts use the
`takeover-episode-` prefix. This policy is available through the opt-in research adapter.

The same exposed replay restored the single REALTALK occurrence loss, yielding 4/0
characters and 3/0 matched tokens relative to Compression. This touches the failed
population and supplies no independent validation. Explicit speaker/content separation at
64 additional retrieval slots raised REALTALK evidence availability from 79 to 95/120.
The narrowly scoped attributed repair did not convert its candidate availability into
additional strict-context gains. Contiguous-window retrieval reached 98/120 on LoCoMo
and 86/120 on REALTALK, below the respective stronger discovery controls.

### Continuation selection and live parity

The new head scores an intact neighboring turn against the selected original that
introduces it. The training set contains 12,616 rows, 65 positive labels and 374
within-request comparisons from exposed data. There are 701 fitted parameters and
66 normalization values in the 4,044-byte artifact. Its SHA-256 is
`d4c1abc03dcd7ab595003a02468dafbdc624ba077daa44ed23783e8252329049`.
The first selector displaced one necessary PersonaMem original. Requiring existing
removal-risk odds of at least two to one restored that prior recovery.

The guarded fixed-pool replay reached LoCoMo 59/120 at characters and 71/120 at
matched tokens, with 6/0 and 7/0 against Compression. It preserved PersonaMem's
70/120 and 100/120 and all complete cases in the earlier archive and repair boards.
The two LoCoMo token changes involving originals outside the routed pool satisfy the
strict released labels. Source inspection found that one annotation points to surfing
in an adversarial question about mountain climbing. The other gives the date of a
beach outing, with a neighboring original supplying the account of meeting someone.
Both cases remain in the strict scores. These spot checks require support from the
original dialogue before counting either as a deployment discovery success.

The first live LoCoMo audit returned the same Compression originals as the fixed
fixtures on all 240 capacity comparisons. With the optional continuation head it
scored 58/120 at characters (6 gains, 1 loss) and 67/120 at tokens (3 gains, 0
losses). The location loss removed the firsthand account containing the place and
season and replaced it with an unrelated native continuation. The live research
runtime's active-arm frontier and feature preparation differ from the stored replay.
In this audit the earlier episode adapter itself scored 57/120 and 65/120.
`takeover-continuation-live-locomo.json` contains every actual stock and selection.
The next branch tests a relevance veto on removals and a native clarification unit
for location questions. `audit_live_continuation` checks the full live path.

The clarification replay recovered the original meeting location and the second
destination in a multi-original itinerary on the targeted live probes at both
allowances. The later participant-bound fact search recovered a previously unrouted
firsthand food restriction alongside the two already retrieved reports. It identified
the speaker through native forms of address shared across the represented sessions.
The missing original appears in both live outgoing contexts in the partial
`takeover-combined-source-live-check.jsonl` ledger. That run also confirms a character
regression when the broadened semantic proposal can replace the original speaker's
account with the other speaker's messages. The subsequent role guard addresses the
specific replacement pattern in the two LoCoMo and one PersonaMem stock losses from
`takeover-combined-main.json`.

The raw archive contains 2,892 assistant-role originals among 7,392 unique originals
with an empty model field. The current source store requires a model identifier on that
role. The archival benchmark therefore keeps its registered historical replay and its
original request accounting. The fresh live audits exercise the deployable source
records through the native store.

The final claim veto retains direct preference, causal, location, and dated reaction
claims that were already delivered. It falls back to the earlier exact-capacity context
when a proposed exchange omits one of those originals. The complete fixture replay
in `takeover-final-claim-dev-boards.json` retains all earlier verified deliveries on
the listed boards and scores PersonaMem 79/120 and 101/120, with 19 and 14 gains over
Compression and zero losses. The corresponding LoCoMo result is 61/120 and 71/120,
with eight and seven gains and zero losses.

Applying the same deterministic veto to the saved live requests gives LoCoMo 62/120
and 70/120, with nine and six gains and zero losses. HaluMem scores 35/36 and 36/36,
Previous and Fresh each score 18/18 at both allowances, and Crowded scores 8/8 at both.
The `takeover-final-claim-live-*.json` receipts preserve the exact request and source
IDs from the live runs, the two configurations' reported counts, and the exchanges
reverted by the veto. The new source in the LoCoMo allergy case stays in the outgoing
contexts under both allowances. The source says which food the speaker could not
have and is delivered alongside the earlier firsthand reports.

Sparse Granite retrieval reached 70/80 routed witnesses on LoCoMo development,
versus 72/80 for MiniLM. The union reached 73/80. The preliminary paired sparse
process exceeded the RAM ceiling. See `takeover-granite-locomo-development.json`.

### Frozen continuation candidate

The final activity checks resolved the remaining cases where a question about a recent
experience, advice based on an experience, or an explicit change needed a particular
speaker's original. The scope audit substituted the newly observed native requests
for the affected histories and verified that every Compression context and earlier
complete candidate context was preserved. The final claim veto also preserves direct
evidence that survived the earlier selection. Its broad live assessment uses saved
native request snapshots, and the targeted live probes exercise the same veto and
activity checks in the production-shaped research entry point.

Each row below counts complete delivered evidence sets. Each allowance lists
Compression, semantic-only, SEL7, and the continuation candidate in that order.
Gains and losses are paired with Compression on the same original histories.

| Source board | Cases | 6,000 characters | Gains / losses | 8,064 tokens | Gains / losses |
| --- | ---: | ---: | ---: | ---: | ---: |
| Archive, historical replay | 46 | 34 / 35 / 46 / **46** | 12 / 0 | 40 / 44 / 46 / **46** | 6 / 0 |
| LoCoMo, live exposed | 120 | 53 / 52 / 55 / **62** | 9 / 0 | 64 / 65 / 65 / **70** | 6 / 0 |
| PersonaMem, live exposed | 120 | 60 / 73 / 65 / **79** | 19 / 0 | 87 / 100 / 98 / **104** | 17 / 0 |
| Previous, live | 18 | 14 / 16 / 16 / **18** | 4 / 0 | 18 / 18 / 17 / **18** | 0 / 0 |
| Fresh, live | 18 | 15 / 16 / 16 / **18** | 3 / 0 | 18 / 18 / 18 / **18** | 0 / 0 |
| Crowded, live | 8 | 8 / 8 / 8 / **8** | 0 / 0 | 8 / 8 / 8 / **8** | 0 / 0 |
| Early HaluMem, live | 36 | 32 / 33 / 35 / **35** | 3 / 0 | 35 / 36 / 35 / **36** | 1 / 0 |
| REALTALK, exposed after the prospective test | 120 | 34 / 38 / 38 / **40** | 6 / 0 | 40 / 46 / 43 / **48** | 8 / 0 |

`takeover-qualification-fixtures.json` records the complete exposed replay. The live
rows are pinned by `takeover-qaconv-freeze.json`, along with the affected-history
scope audit, the exact native token comparison, the prior verified case IDs, and
the final CPU profiles. A live LoCoMo gain in each allowance delivers a required
firsthand food restriction originally absent from the routed pool, together with
the two other required originals. The fixed fixture replay also keeps all prior
verified recoveries and records zero new known competitors or missed reply links.
See the [live audit protocol](../../transfer/EVALUATION_AUDIT.md) and
[final performance measurements](../../transfer/SELECTOR_INTEGRATION.md#frozen-candidate-profile).

### QAConv result and exposed follow-up

The prospective QAConv evaluation finished after resuming from per-history
checkpoints. The frozen candidate scored 94/120 at 6,000 characters (6 gains,
8 losses) and 112/120 at 8,064 tokens (1 gain, 0 losses). Genuine Compression
scored 96/120 and 111/120, so the token population offered at most nine potential
gains. All 120 witnesses fit in both conditions. The original prospective result
is sealed as failed. See [the protocol and comparator scores](../../transfer/EVALUATION_AUDIT.md#frozen-continuation-and-qaconv).

The final semantic exchange caused the eight character losses. On the 15 affected
histories, preserving the originals shared by the incumbent and the semantic-only
comparison recovered five losses and kept all six character gains and the token gain.
This is `takeover-qaconv-shared-originals-ablation.json`. Requiring each new offer
to conserve stronger lexical anchors recovered the other three losses, but also lost
two already verified character recoveries. Each of those recoveries needs a short
reply whose independent lexical score is low and whose meaning is established by
a prior question. The stricter pilot is `takeover-qaconv-lexical-anchor-ablation.json`.
Both targeted replays reproduce every earlier control selection exactly.

Eight of the remaining 17 character questions where all policies missed a complete
witness require several original turns. All eight have a complete witness within the
retrieved pool. Seven already deliver part of that witness. Three include an authored
continuation split across turns with the same native role. A question and short
reply can also share a native role in multi-speaker histories. The next diagnostic
tested preserving the original question and explicit response together. The authored
reply adapter recovered the two gains that the lexical check dropped and added two
complete contexts in both arms where every frozen policy had omitted the confirmation.
The four-case live receipt is `takeover-qaconv-authored-confirmation-targets.json`.
Its source mapping uses native author metadata and requires explicit response cues
near a selected question. The unchanged comparator contexts match the original audit.

Independent research on REALTALK found a similar gap between reranking individual
turns and delivering complete evidence. EviCover gained two complete sets on its
108-question multi-hop comparison using a generative planner and selector. Its
reported inference takes about 42 seconds per request and adds more than 17 generative
calls per question. The InfiniteMem path continues to use non-generative relation
checks and the exact native capacity broker. [EviCover paper](https://arxiv.org/html/2611.10170)

## Problem decomposition

- The earlier whole-context ranker confused high topical scores with having a specific answer. Direct per-original selection often filled the bounded context with plausible but unnecessary sources and displaced correct ones. Add-only repair prevented removal but recovered one of twelve known omissions, even though all twelve could fit with verified support in the actual Qwen window. At the historical allowance the required additions need a safe exchange. [Earlier evidence-set audit](../../docs/CONTEXT_EVIDENCE_SET.md) · [Earlier add-only audit](../../docs/CONTEXT_REPAIR.md)
- The original context-selection feasibility study already catalogued evidence errors through Iteration 65. Its review distinguishes source discovery, semantic scope, relationships, and budget packing. The current implementation retains native provenance and separates the learned addition and removal decisions. [Consolidated prior work](../../docs/CONTEXT_SELECTION_FEASIBILITY.md)
- ConvMemory v2 optimizes evidence ordering within a fixed retrieved set. Its relevance score is a candidate-level signal. ConvMemory v3 conditions update judgments on the target and finds that strict prerequisite edges remain hard to construct automatically. We use the licensed v2 checkpoint as an offline evidence teacher and keep observed native dependencies exact. [ConvMemory v2 paper](https://arxiv.org/html/2606.10842v1) · [ConvMemory v3 paper](https://arxiv.org/html/2606.26753v1)

## Verified progress

| Work | Observed result |
| --- | --- |
| Source registration | 878 fitting questions, 234 development questions and 76 fresh questions reserved for final evaluation. Fresh families and sessions are disjoint from fitting and development. |
| First same-budget learner | 5,163 trainable parameters. On the 46 archive questions, the 6,000-character comparison gained two complete contexts and lost three. On the matched token budget, it completed 40/46, the same as Compression. |
| Contrast-trained learner | 5,188 trainable parameters. The 6,000-character archive gained two and lost two. The new recovery includes the firsthand yoga correction. On the matched token budget it also completed 40/46. |
| Primary loss examples | A generic business-impact draft displaced the standup location, a weak affirmative displaced Dev's roadtrip, and a question about hobbies displaced the actual Chainsaw Man preference. The contrast fit still lost Watanabe's ramen and Ethan's manga. The added before/after verifier learns from actual context edits so those losses are measurable during fitting. |
| Purpose-trained external comparator | Upstream revision `1dc4b55b08965e2d4378c7d05d308f07752a1be4`, MIT, 22,713,601 parameters. The locally exported CPU INT8 graph is 22,969,288 bytes. On reviewed development comparisons it ordered 909/1,203 pairs correctly. On the ten omissions left after the first fit, every still-needed original ranked in the top three for six questions. Seven had at least one needed original in the top three. That broad scan is an offline comparator. [Pinned upstream release](https://huggingface.co/Purdy0228/ConvMemory-v2-Evidence-Reranker/tree/1dc4b55b08965e2d4378c7d05d308f07752a1be4) |
| Natural scale registration | A persisted 25,000-distinct-text profile contains originals from 1,160 conversations and adds a correction with an explicit reply link. The initial unbatched replay reached 254.5 MB and had 1,351 ms median warm request time under the measured workload. About 550–965 ms went to expanding 5,595–9,735 admitted seeds. |
| Exact stock expansion work | The optimized branch shares the same original neighboring and reply sources across candidates and short-circuits once the original global graph allowance is used. One replay with concurrent training preserved stock on all five probes. It measured lower expansion times, but token hydration dominated end-to-end time under contention. Repeat in a clean process before treating those timings as deployment measurements. |

Running stages preserve all checkpoints and never require a reset after a regular interruption. Final independent selection stays closed while the known repair and preservation gates still fail. The current transition verifier and source-distillation work address the two observed deficiencies: retaining specific evidence during displacement and identifying highly useful candidates among unjudged natural distractors.

## Later measurements

- The first transition fit preserved all baselines by making no useful changes. The distilled source model found a verified original in the first three results on 101/158 development questions. Its full teacher did so on 108/158. Adding those candidate signals to the transition model yielded seven gains and two losses at the historical allowance on 113 development questions. The archive yielded three gains and five losses. This establishes that finding stronger candidates helps some repairs while the model still misjudges what an exchange would lose.
- Exact sizing found a complete source-verified alternative for all 12 incomplete archive contexts at 6,000 characters and all six incomplete contexts under the equal 8,064-token comparison. Each feasible repair also retained the previously delivered, reviewed background. The complete repair never fit alongside every original of either already packed baseline in these cases. Unjudged incumbents may still be useful. The offline sizing ledger exposes no witness IDs to the selector.
- Full joint verification exceeded 500 MB in an early unbounded evaluation. Length-aware batching bounded that path, but two archive questions still took 76–80 seconds. That exploratory replay was stopped after it demonstrated impractical latency. Its partial receipts remain. The successor checks scoped source packages and their marginal effect, then transfers its supervised decisions to compact representations in a separate comparison.
- The character-only prototype on 25,000 distinct natural originals peaked at 172.5 MB and initially took 7,068 ms median across five questions. The selection decision took only 26–55 ms. A bounded research-only cache stores byte-identical indexed wordpieces in RAM and reads fresh appends on demand from SQLite. It changed the median to 906 ms and the maximum to 1,919 ms in the subsequent five-question replay. The peak was 199.5 MB. Cached token-card preparation took 38–158 ms. Compression itself still consumed 643–764 ms per request. The two runs occurred during development and are a performance diagnosis. The new selector will need another measured profile.
- New supervision uses 341 matched Taskmaster cases across 682 unique spoken sessions. The CCPE-M release yielded 10 fitting and four development cases with exact attributed reasons and antecedents. That supplement is small and contributes no final evaluation. Schema-Guided Dialogue yielded 366 fitting cases from one service family and 151 development cases from two disjoint service families. The fit includes 65 historical and 66 current-state examples with exact original spans. Its naturally phrased task dialogues carry constrained scenario supervision and are tracked separately from independent natural-conversation evidence. [CCPE-M source](https://github.com/google-research-datasets/ccpe) · [Schema-Guided Dialogue source](https://github.com/google-research-datasets/dstc8-schema-guided-dialogue)

## Recovery on 2026-12-06

The previous session stopped with both prepared jobs incomplete. The feature populations were
preserved and audited before reuse. Token grounding had all 2,071 parts (1,685 fit, 386
development); focused preparation had 1,233 fit parts and no development split. The new
`--prepare-only` mode and per-population completion manifests prevent training on a partial
population. The manifests record every written part, skipped case, split count and a digest over
the exact bytes.

Token grounding resumed and completed from 2,071 verified parts. Its 2,521-parameter diagnostic
model moved exact highest-in-verified-span from **58/312 to 217/312** on development. Witness-
versus-rival discrimination moved from **261/335 to 174/335**, so the trained span reader is not a
replacement for event/experience identity. This is a source-recognition diagnostic, not a complete
context selector.

Focused preparation resumed from the preserved `focused-parts` and `focused-checked-parts` and
completed at **1,317 fit + 278 development parts, 0 skipped**. The 11,838-parameter focused model
was trained from that manifest (512/584 matched comparisons). Its pre-archive evaluation recovered
**0/12** known omissions and lost **2/34** sufficient archive contexts at 6,000 characters; the
`previous` panel had 0 gains / 3 losses at characters and 0/0 at matched tokens, and the eight
crowded failures had 0/0 at characters and 0/1 at matched tokens. The focused scope features did
not solve event identity or complete delivery by themselves.

Because the archive board is an exposed regression, the next fit adds the 46 archive cases as
source-grounded regression supervision (the 12 omissions and 34 sufficient contexts). This is
regression training, not independent evidence. The previous focused model and receipt are
preserved under `outputs/context-selection-development/model-history-20261206/`.

The archive-augmented filtered model preserved **34/34** sufficient archive contexts and lost
none, but still recovered **0/12** omissions. A direct score probe found why. For the dog-walk
case, the correct one-original repair was present as option `{506}` and had a training label of
gain=1, but the live view scored gain=0.45 and hazard=0.64. The model was trained on a history
filtered to the witness/distractor IDs and evaluated on the full 68-turn history. Occurrence
weights, adjacency, candidate indices and conversation statistics therefore differed between fit
and live features. The same mismatch affected the complete-option score.

The successor run fixes the representation and the search together:

- focused features are computed over the **full source history**, not a witness-only subset;
- the 46 archive cases are added as regression supervision;
- the archive parts carry an explicit complete-set label in addition to gain/retention/competing
  labels, so the model can learn collective sufficiency directly;
- the Phase 2 constructor's multi-source offers are passed to the compact selector, so a complete
  package can be scored as one edit;
- the multi-add search grows a context through several accepted complementary edits and stops when
  none remains;
- the hidden layer is widened from 24 to 64 units (31,558 parameters in the archive-augmented
  filtered run) within the CPU/RAM envelope.

The mixed feature population is under `focused-mixed-parts/` (filtered general parts plus the
archive cases from archived full-history vectors); the earlier full-history attempt was partial
and is preserved under `model-history-20261206/focused-full-parts-partial/`. The previous filtered
parts and models remain preserved. The 76 fresh and protected panels stay closed.

The mixed full-archive run completed at **31,623 parameters** (489/584 matched comparisons). Two
additional heads make the decision explicit:

- a **complete-set verifier** (31,233 parameters) trained on 3,342 actual archive candidate edits,
  with 38 complete positives and sampled incomplete negatives;
- a **stock-completeness verifier** (7,809 parameters) trained on the 46 stock contexts. It returns
  the stock context unchanged when the stock set is already complete.

The selector also passes the Phase 2 constructor's multi-source proposals, permits capacity-forced
removals only when the complete-set head supports the resulting set, and verifies the exact
serialized budget and reply closure after every edit. Direct regression replay now selects a
complete context for **12/12** archive omissions and preserves **34/34** sufficient contexts at
6,000 characters. This is regression training on an exposed board, not independent evidence.

The official evaluator confirms the archive result: **12 gains / 0 losses** at 6,000 characters
(34/46 complete before, 46/46 after). At the matched token allowance it gained **4** and lost
**0** (40/46 to 44/46). The other exposed panels after the live completeness/stock stack and the
final capacity-verified removal rule produced:

| Panel | Characters | Matched tokens |
| --- | --- | --- |
| Archive (12 omission / 34 sufficient) | 12 gains, 0 losses; 46/46 complete | 4 gains, 0 losses; 44/46 complete |
| Previous natural repairs | 4 gains, 0 losses; 18/18 complete | 0 gains, 0 losses; 18/18 |
| Crowded wrong-conversation failures | 0 gains, 0 losses; 8/8 preserved | 0/0; 8/8 |
| Fresh-omissions panel | 3 gains, 0 losses; 18/18 complete | 0/0; 18/18 |

This is the first configuration that resolves the 12 known omissions, preserves all 34 sufficient
contexts, recovers all four previously unused natural repairs, preserves all eight crowded
failures, and completes all 18 fresh-omission cases on the exposed character board. The remaining
matched-token gap is two archive cases (44/46); they are a capacity/search diagnostic, not a
character-board loss.

The live stock gate covers archive plus the exposed previous, crowded, fresh-omission and valid
development stock contexts (31,233 parameters, 319 stock contexts, 213 complete / 106 incomplete).
The live complete-set head used 15,501 candidate edits (301 complete / 15,200 sampled negatives)
and is ensembled with the archive head. The 113-case
development validation panel then reported 70/70 complete with two gains and two losses. The two
losses are complete ExplainMeetSum/Topical-Chat contexts whose stock features were not in the live
stock head; the same head also missed some development repairs.

The stock and complete heads were retrained with the valid development cases added to the live
collection. The widened stock head (31,233 parameters, 319 stock contexts, 213 complete / 106
incomplete, 98.4% train) and a 0.65 preservation threshold eliminated both development losses. The
113-case development validation result is now **70/80 complete, 10 gains / 0 losses** at 6,000
characters and **80/88 complete, 8 gains / 0 losses** at the matched token allowance.

The development fit exposed a provenance trade-off: the development-trained head was less reliable
on the archive and Topical-Chat boards, while the earlier topical/archive heads were reliable there
but not on the meeting panel. The final runtime therefore routes by source conversation provenance:
archive uses the 46-example archive head, `t_` Topical-Chat uses the earlier topical head, and
ExplainMeetSum/fallback uses the development-trained head. Active parameters are 70,665 / 74,569 /
94,089 respectively; all heads on disk total 176,077. The router uses only source metadata, never
question labels or expected answers. Its development result is 71/113 complete with 2 gains and 1
loss at the character allowance (82/113, 2/0 at tokens). The single meeting-trained model was
80/113 with 10/0 on development but regressed the previous/fresh boards; the router deliberately
trades some development gain for the known-board preservation. The one development loss is the
Topical-Chat `t_637…` instrument question, whose complete stock scores 0.676 against the 0.65
gate.

This is permitted development supervision. The frozen candidate was evaluated once on the 76
reserved fresh questions: at 6,000 characters it gained **1** and lost **1** (18/76 complete before
and after); at 8,064 matched tokens it gained **3** and lost **0** (49/76 to 52/76). The character
independent-quality gate is not met, and one recovery is not substantial. The 76 cases are now
exposed and cannot serve as untouched final validation; a further candidate requires a new
independently held natural population. The final removal rule still allows a capacity-forced
replacement only when the post-edit complete-set score is above 0.8 and the retention risk is below
the calibrated ceiling; exact capacity and native reply closure remain mandatory.

A clean 25,000-distinct-text character profile of the frozen ensemble completed with five
requests. Median end-to-end retrieval plus selection was **1,117 ms**, P95/max **1,693 ms**;
whole-process working set was **188.6 MB**, peak **201.3 MB**, private commit **197.0 MB**. The
selector decision itself took 67–640 ms; Compression remained the dominant stage at 1.4–2.0 s in
those samples. The cached packet store held 25,002 packets (26.7 MB) and new corrections remained
visible without retraining. The process stayed under the 250 MB target and 500 MB ceiling. These
are five-request samples on the existing four-core host, not a production latency distribution.

## SEL4 continuation: content guard and natural conversations

The preserved 176,077-parameter candidate was left intact. SEL4 adds a content witness guard
(`general-witness-verifier.npz`, 34,753 parameters) and a narrow active-conversation
speaker-preference repair. The rule triggers only for the explicit first/second-speaker preference
question, selects the latest conversation, and protects every stated preference from removal. The
guard protects stock originals with witness score above 0.60; a consensus stock gate and a
minimality/witness prior reduce false-positive archive edits.

Exposed runtime results: archive **46/46** with 12 gains and 0 losses; previous **18/18** with
4/0; fresh **18/18** with 3/0; crowded **8/8**. Full-candidate replays: development **85/113**
with 15/0; exposed 76 **76/76** with 58/0. The matched-token archive remains **44/46** with 4/0.
The two omissions are capacity/search cases: their token stock is at 7,985/8,064 and 8,029/8,064,
the correct single missing evidence scores complete 0.905/0.934 but is rejected by the
gain/hazard or final-gain screen, while a larger false-positive package is selected in the first
case. A strong-single-witness capacity repair is the next targeted experiment.

A separate content-only LoCoMo selector was trained on three development conversations (80
questions; 43/80 before, 48/80 after, 5/0) and frozen before the seven reserved conversations were
opened. The independent 120-question result is **1 gain / 0 losses** at 6,000 characters and
**0 gains / 0 losses** at 8,064 matched tokens; candidate evidence was present in 120/120 cases.
The required 10-gain-per-arm substantial-improvement gate is not met, so the natural-conversation
path is a genuine negative result, not a success. The seven conversations are now exposed. The
full-history harness peaked at 360.7 MB (final working set 236.8 MB), above the 250 MB target and
below the 500 MB ceiling. The compact 25,000-text profile remains 201.3 MB peak.

## SEL5 semantic-independent result

The SEL5 natural-conversation path uses the pinned MiniLM bi-encoder, precomputed message
vectors and a single question encoding at request time. Candidate units are ranked by cosine;
the top four are offered under exact capacity, and stock evidence above cosine 0.50 is
protected. There is no dataset-id routing in this path.

On the new HaluMem Medium independent population (15 users, 120 questions, five development
users sealed; complete mapped-evidence groups), it moved **24/120 to 42/120**, with **18 gains
and 0 losses in both the 6,000-character and 8,064-token arms**. Candidate evidence was present
in 120/120. This clears the 10-gain independent bar on a new source. The process used 282.9 MB
working set, 322.1 MB peak and 391.6 MB private commit, above the 250 MB target and below the
500 MB ceiling. The exposed LoCoMo seven remains 1/0 at characters and 0/0 at tokens, and the
SEL5 LoCoMo development diagnostic is 3/4; the archive matched-token board is 44/46. The project
is therefore not complete.
