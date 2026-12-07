# Question-specific evidence discrimination

## Previous scoring pipeline

The audit reproduced all 46 archived selections before applying any ablation. The original adapter changed three selected contexts when disabled, while all complete-context verdicts stayed identical. Removing all pooled semantic features from the trained decision changed 21 selections and reduced complete contexts from 25 to 23. Removing the metadata and context-shape features changed 44 selections and reduced complete contexts to 14. The respective median per-case score ranges were 0.55 for pooled semantics, 2.67 for metadata and 0.14 for the difference attributable to the adapter. The older model used semantics, while the adapter made a small change to a pooled representation that had already compressed important distinctions.

[Exact preceding-model ablations](../outputs/context-selection-interaction/previous-scoring-audit.json)

## Trained interaction

The experiment uses the same quantized MiniLM graph as the original engine. On the same inference pass it retains a 32-dimensional int8 state for each wordpiece, alongside the unchanged normalized mean used by discovery. The token side index is private to the experiment and keyed by exact original text. It stores the full sequence of projected tokens across encoder spans. Runtime loads these packets for existing shortlisted originals. The unchanged constructor still produces the candidate inventory and enforces the original context budget.

The source model aligns each question wordpiece with contextualized memory wordpieces in the full question and in distinct question clauses. It learns from matched wrong-source examples and uses explicit speaker, time, reason and reply cues where present. The collective model estimates whether the proposed intact originals jointly supply the information and whether moving away from stock loses a requirement. Conversation IDs never enter those relevance features. Native reply pointers remain available to protect explicitly dependent originals.

Experiments compare pooled interaction with the same model family, pointwise token training, matched token training and a revised token set model. The final fit adds per-clause evidence changes against the incumbent and balances supervision for harmful and safe moves. This is a change to the representation and learning objective at a fixed decision rule. A same-weights token-disabled ablation replaces alignments with pooled states, and a free comparison removes only the learned loss veto while keeping native dependency safety.

[Late-interaction research reference](https://arxiv.org/abs/2004.12832) · [Existing source corpus license](https://github.com/alexa/Topical-Chat/blob/master/DATALICENSE)

## Data and evaluation scope

The training program reuses source-verified earlier development proposals, with no acceptance archive cases or exposed crowded cases fitted. The new ledger adds 60 explicit natural preference questions from 30 human conversation families and 240 controlled questions from 48 different scenario families. The natural examples switch the speaker while keeping earlier original messages identical. The controlled questions switch subject, disclosed reason, historical or current state, and required complement. Twelve held-out switch families include a question without enough detail to resolve which of two valid experiences is intended. The verified context for that ambiguity must preserve both possibilities. The authored cases use repeated scenario templates and are reported separately.

The independent test uses 18 fresh human conversation topic families. Each query is source-checked against an original cited fact or dependency and may be surrounded by other original conversations on the same article. The questions, locators and donor histories were chosen before any evaluation. Author-verified direct scene labels are used only in training or evaluation. The 12 known omissions, 34 previously sufficient histories and eight previous crowded failures remain exposed regression panels.

[Population and source hashes](../outputs/context-selection-interaction/populations.json) · [Training fits and proposal totals](../outputs/context-selection-interaction/training.json) · [Frozen evaluation](../outputs/context-selection-interaction/frozen-evaluation.json)

## Learned discrimination and delivered evidence

Training used 499 questions and 9,721 actual proposed contexts, with separate matched source perturbations. The primary fit had 2,005 labeled source rows, 1,510 matched source contrasts, 9,937 scored context training examples and 17,325 matched context pairs. The 128 validation questions exposed an important difference between recognizing an isolated witness and assembling a complete context.

| Model | Required source preferred in 270 validation comparisons | Complete validation gains / losses against Compression | Known repairs out of 12 | Preserved out of 34 | Previous crowded failures preserved out of 8 | Complete gains / losses on 18 fresh conversations |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Compression | — | — | 0 | 34 | 8 | — |
| Learned pooled | 265 | 1 / 6 | 0 | 34 | 8 | 0 / 0 |
| Token pointwise | 266 | 0 / 2 | 0 | 34 | 8 | 0 / 0 |
| Token matched contexts | 269 | 1 / 6 | 0 | 34 | 8 | 0 / 0 |
| Token with relative preservation features | 269 | 2 / 5 | 0 | 34 | 8 | 0 / 0 |
| Same primary weights with alignment disabled | — | — | 0 | 34 | 8 | 0 / 0 |
| Primary with learned loss veto disabled | — | 2 / 5 | 0 | 34 | 8 | 0 / 0 |

The eight previous wrong-conversation selections disappeared because the trained policy returned the same contexts as Compression on all eight. That is restoration relative to the previous experimental selector. It gives no evidence that a learned interaction repaired those failures. The primary also kept Compression's context on all 18 fresh conversations, where the baseline delivered 14 complete contexts and complete alternatives existed for the other four.

The raw decision audit found at least one complete option that passed the learned loss veto on **all 12** known omissions. The best complete option scored below Compression on **all 12**, even without that veto. The median best complete option rank was **25**. The median rank of an omitted reviewed original was **74** in the source model. Individual source predictions can still be high while the set choice fails. For example, the source carrying Dev's hairstyle ranked second, and the source explaining the client uptime method ranked seventh. Neither was delivered. The Kyoto correction and the SFMOMA information ranked much lower. The short-question and episode identity problem persists at the source level alongside the collective judgment error.

The question-switch check compared the same two episodes under two different questions. The matched token model preferred the correct source in both directions on **3/12** held-out scenario families, versus **0/12** for the independently trained pooled model. The same token-trained weights scored **3/12** when the alignments were disabled. The learned comparison raised the short affirmative supporting turn when that support was needed on all 12, as did the pooled control. Both questions already had complete contexts from Compression on all 12. The direct checks therefore show limited question sensitivity and no independent delivery improvement attributable to token alignment. The primary changed one archive context relative to its own alignment-disabled ablation, with the same completeness verdict. It changed zero on the fresh and controlled panels relative to that ablation.

### Coverage across capabilities

| Capability | Observed primary result |
| --- | --- |
| Same subject, different experience | Preserved all eight exposed failures by retaining Compression's choices. The fresh same-topic panel kept 14/18 complete with four available repairs unused. |
| Speaker identity and switched questions | Only 3/12 strict two-way source reversals in the held-out controlled pairs, including the same outcome with token alignment disabled. No new attributable gain. |
| Complementary facts | Fresh 2/4 complete. Both missing contexts were available. |
| Necessary support | Fresh 1/3 complete. The console and film examples needed an original establishing what a short follow-up referred to. Both remained incomplete. |
| Reasons, preferences, historical recollection and direct facts | Fresh reason 3/3, preference 3/3, historical 1/1 and direct 2/2 complete, all already complete in Compression. |
| Superseding changes and repetition | Preserved existing evidence in 12/12 controlled correction cases. The natural archived yoga omission remained. Two identified distracting originals were introduced across changed controlled contexts. |
| Genuine ambiguity | Preserved both plausible experiences in 12/12 controlled ambiguous questions. Compression did so in each case. No natural ambiguity recovery was demonstrated. |
| Self-contained, insufficient and long-span originals | Ten earlier authored boundary cases stayed at Compression, including one self-contained, one insufficient and one late-span case. These exposed checks preserve the measured behavior without establishing novel recovery. |
| Source preservation and explicit reply chains | No new missing native reply ancestors on any scored panel. Selected contexts retain intact original messages. |

[Known replay](../outputs/context-selection-interaction/archive-results.json) · [Eight exposed crowded cases](../outputs/context-selection-interaction/crowded-regression-results.json) · [Independent natural contexts](../outputs/context-selection-interaction/test-results.json) · [Controlled ambiguity and switches](../outputs/context-selection-interaction/controls-results.json) · [Decision audit](../outputs/context-selection-interaction/decision-audit.json) · [Two-way switch audit](../outputs/context-selection-interaction/question-switch-audit.json) · [Previously exposed boundaries](../outputs/context-selection-interaction/boundary-results.json)

## Measured CPU, RAM and indexing

The parity check passed bit for bit for the original mean embeddings on an empty input, a short correction and a six-span original. At 25,000 messages the complete runtime peaked at **172.1 MB**. At 2,500 unique source strings it peaked at **163.1 MB** and the token index used **3.6–5.3 MB** on disk. The large profiles reused 384 distinct filler texts under separate original IDs. The two measurements therefore test query scale and unique-source indexing separately.

| Workload and runtime | Compression median | Total retrieval median | Total P95 / max | Paired median second-pass cost | Correction append |
| --- | ---: | ---: | ---: | ---: | ---: |
| 25,000 mixed, frozen runtime | 235 ms | 534 ms | 843 ms | 290 ms | 467 ms |
| 25,000 dense, frozen runtime | 331 ms | 658 ms | 864 ms | 308 ms | 391 ms |
| 25,000 mixed, transient query packets | 232 ms | 376 ms | 637 ms | 150 ms | 431 ms |
| 25,000 dense, transient query packets | 304 ms | 482 ms | 602 ms | 167 ms | 488 ms |
| 2,500 unique mixed, frozen runtime | 344 ms | 668 ms | 689 ms | 316 ms | 452 ms |
| 2,500 unique dense, frozen runtime | 82 ms | 412 ms | 842 ms | 301 ms | 399 ms |

The storage change avoids committing temporary questions to the durable token index. It keeps newly indexed original packets durable. Five fixed questions had the same Compression context, offers and all six comparison outputs. The 14 corresponding 25,000-message requests also delivered the same stock, guarded and free originals with both index implementations. The optimized profile peaked at **172.0 MB** and used about **0.44–0.57 MB** of token index disk space. Comparison times are separate sampled runs on the same workload. Each row has seven timed queries, so P95 equals the maximum here. The optimized second pass still costs **150–167 ms** median on the measured 25,000-message histories, including about **30–45 ms** median token interaction itself.

The original and correction were delivered in **42/42** probes across the base, unique and optimized profiles. Compression also delivered both in all 42. The CPU inference barrier held in each profile. The new model learned from hard alternatives offline and reused its weights on new originals without retraining.

[Encoder parity](../outputs/context-selection-interaction/encoder-parity.json) · [Frozen scale profile](../outputs/context-selection-interaction/resources-25000.json) · [Unique source profile](../outputs/context-selection-interaction/resources-2500-unique.json) · [Transient query parity](../outputs/context-selection-interaction/query-cache-parity.json) · [Optimized scale profile](../outputs/context-selection-interaction/resources-25000-transient.json)

## Acceptance verdict

| Requirement | Verdict |
| --- | --- |
| Recover all 12 known omissions | Failed. Complete alternatives were available in all 12, yet each scored below Compression. |
| Preserve all 34 previously sufficient contexts | Passed on this archive. |
| Resolve the eight prior same-topic losses | All eight contexts were restored relative to the previous experiment by retaining Compression. A learned repair was not demonstrated. |
| Independent improvement with zero dropped requirements | Zero observed losses and zero gains. The required improvement remains unmet. |
| Cover all established memory capabilities | Unmet. Controlled ambiguity, source relationships and temporal variants were exercised. Collective omission recovery, natural complex attribution and thinly supervised capabilities still lack evidence of reliable improvement. |
| CPU-only and 250 MB RAM target | Passed on the measured profiles. Unique-string scale was tested at 2,500 originals. |
| Efficient retrieval and recently stored information | Immediate update delivery passed. The packet-storage optimization reduced latency. The learned companion still adds material latency with no measured retrieval benefit. |

**Deployment gates remain unmet.** On the known and fresh panels, the constructor already supplied complete contexts. The experiments show that better source ranking on matched alternatives does not establish that the proposed context supplies each required fact and preserves its source and dependencies. Recovering those sets requires evidence tied to specific facts and experiences through the collective decision. The resulting deployment claim is limited by the observed failures in set judgment, even where a missing source received a high individual score.

The experiment made zero answering-model calls and left production and protected evaluations untouched. [Code, trained weights and reproduction](../research/context_interaction/README.md) · [Artifact verification](../outputs/context-selection-interaction/verification.json)
