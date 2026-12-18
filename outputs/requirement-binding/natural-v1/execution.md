# Natural requirement binding — takeover execution ledger

Agent: Claude (Opus 5.5), taking over from Codex on 2026-12-11. Context-only work throughout:
zero answering-model calls, no teacher, no external service. Protected populations
(109 confirmation, 100 final validation, 76 reserved, Set B) were not opened.

## 1. Handover verification

- `surplus-verified-relative/e01`: train.pt `a88d3263…`, model.onnx `c25f4da1…`, head.npz
  `b0a0f1f8…` match receipt.json; the saved code snapshot is byte-identical to the live
  research source. 12,728 views, 1,531 updates (4,433 on the lineage).
- Retained direct reference `same_labels-epoch-01.npz` `57afc3ee…` and its optimizer
  `47c8412c…` match `direct-scope-pilot/epoch-01.json`.

## 2. Pending development evaluation of the latest checkpoint (completed)

Fixed-route replay, native closure, both allowances. Outputs:
`surplus-verified-relative/e01/replay-{new-natural,natural,harder,retained}.json`.

| Board | Exact | Exact historical | Complete | Losses vs Compression (char / tok) |
|---|---|---|---|---|
| new-natural 31 | 9/31 | 0/21 | 18/31 (scope pass: 21) | 13 / 13 |
| natural 51 | 7/51 | 0/44 | 14 / 29 | 37 / 22 |
| harder 42 | 4/42 | 0/38 | 31/42 (scope pass: 37) | 9 / 11 |
| retained 162 (SGD) | 80/162 (scope pass: 42) | 80/162 | 126 (scope pass: 138) | 36 / 36 |

The relative surplus term bought exactness on the structured SGD board and lost recall on
every board. Natural history-dependent exact selection remains zero, as for every binding
checkpoint before it.

## 3. Diagnosis

**Behaviour.** On new-natural (histories of 4–14 messages) the model either binds nearly every
routed message or returns empty. Example: "What happened to the dog that ran for office, and
how did Hank do?" over 8 messages → 7 selected, 2 needed. Several false empties are trivial
reply dependencies ("I don't. Who was it?" → the immediately preceding question).

**Defect 1 — request-blind encoding (implementation regression).** `requirement_binding.py`
encodes the request and every original independently (query-independent cache). The adapted
backbone layers therefore never see request and message together; all request conditioning
happens in a 48-wide head (25K parameters) whose single `q/k/v/own/other` matrices are reused
for five different roles. The backbone is mxbai-edge-colbert-17m, and `WIDTH=48` is its ColBERT
projection, so evidence identification reduces to late-interaction similarity. The earlier
authorized direct lineage (`necessity_student.windows`) encoded `[CLS] request [SEP] originals
[SEP]` jointly; binding dropped that.

**Defect 2 — supervision does not penalise within-conversation surplus.** Reconstructing the
exact latest roster (12,728 views): 9,981 history-dependent views contain 105,307
same-conversation originals outside every accepted selection. Only 3,152 (3.0%) carry a negative
label; 97% are masked. 4,205 views have no same-conversation negative at all. Negatives are
almost entirely cross-conversation (scope). Exact scoring counts every within-conversation
extra as a failure, so training and evaluation disagree, and the learned behaviour is "find
the conversation, admit it". The within-scope certifier
(`requirement_within_scope_exclusions.py`) only accepts verbatim single-field replies to a
typed request, which is why it found 18.

**Defect 3 — training distribution.** By category: 7,718 SGD slot tasks (3,499 Restaurants,
1,962 Flights), 3,673 Topical-Chat *template phrase* tasks ("What did the second speaker
explicitly write after 'I love' in every distinct statement starting with that wording? Ignore
capitalization…"), 2,747 self-contained, and ~436 reviewed/verbatim/natural rows. The targets
are natural follow-ups and natural recall questions; the fitting distribution barely overlaps.

## 4. Corrections implemented

1. `research/context_development/convomem_supervision.py` — persona-separated supervision from
   ConvoMem (an authorized development source; CC BY-NC, local research). Evidence messages are
   mapped verbatim and uniquely onto intact originals (7,343 items rejected for non-unique or
   non-verbatim evidence). A non-evidence message is certified unnecessary only if it shares
   no digit token, no proper noun and fewer than two rare content words with the evidence (and
   the answer, for value-answer categories); otherwise it stays masked. Abstention items are
   `insufficient` with the related evidence retained; changing-evidence keeps both change
   states (project convention). Conversation openers of unused same-persona conversations
   provide self-contained requests. 15 personas are held out for development.
   - Training: 12,937 rows (85 personas), 171,222 certified negatives, 28,775 masked.
   - Development board `convomem-dev.json`: 282 rows, labels exhaustive (zero masked).
   - Manual audit of sampled rows per category: labels correct; one proper-noun echo
     motivated tightening the restatement test before the final build.
2. `research/context_development/requirement_binding_joint.py` — joint request+history windows
   for the unchanged backbone, adapted layers, binding head and decoder. No new parameters.
   CPU inference class `EncodedJointBinding` uses the exported graph.
3. `research/context_development/requirement_binding_joint_training.py` — rebalanced roster
   (whole families, contrast pairs kept): SGD 7,718→2,801, template phrase 3,673→704,
   authored self-contained 901 kept, all 436 reviewed/natural kept, plus ConvoMem 12,937.
   17,779 views, 2,376 contrast pairs. Standard decision-matched binding loss (no surplus term:
   precision now comes from certified negatives). Starts from the latest weights and Adam state.
   - Preflight: gradients reach 38/38 tensors; exported CPU model agrees on 8/8 decisions,
     max score difference 6.1e-6; peak 1.20 GB.
4. `research/context_development/requirement_binding_joint_evaluation.py` — replays joint
   checkpoints on the four existing boards and the ConvoMem board, with routes and genuine
   Compression captured once through the unchanged live `ticket` path.

## 5. Training runs

(see sections below as they complete)

### 4b. Reviewed natural continuation supervision (Topical-Chat)

`research/context_development/requirement_continuation_review.py`. Every first-speaker turn
after the opening of a human Topical-Chat conversation is a verbatim request; the reviewer
(this agent, reading the complete prefix) records the earlier turns it needs (answering a
question there, reacting to its content, or a reference only it resolves; antecedents only
when essential; alternatives when several turns resolve a reference) or that it needs none.
Ambiguous turns are skipped. Because the whole prefix is reviewed, every other prefix turn is a
reviewed negative; a block from a different-article conversation is added as a distractor.

Custody corrections made during this work:
- Development articles must not appear in the inherited training roster. A manifest
  `training-topical-exposure.json` (1,467 sessions, 721 articles, from the 12,728-view
  roster) is now consulted: exposed articles are always on the fitting side. Three of the first
  eight development conversations were exposed; their labels moved to fitting.
- The article families of the closed held-out-mixed panel are derived from its registration
  code (`heldouts.REVIEWED`) and excluded from both queues and distractor pools; the protected
  file is never opened. No previous overlap existed.
- Distractors come only from unblocked articles on the request's own side.

Result: development `continuation-dev.json` 224 requests / 24 conversations / 29 articles
(117 sufficient, 91 insufficient, 16 no-history), zero exposed sessions or articles; fitting
`continuation-fit.json` 404 requests / 43 conversations; development and fitting share no
article.

## 5. Training runs

### joint-e1 (ConvoMem + rebalanced roster, joint encoding), epoch 1 in progress

Snapshots every 2,048 views; character arm shown (matched-token arm is identical or close).

| Checkpoint | retained exact /162 | complete | surplus | natural complete /44 | natural surplus | harder complete /38 | harder surplus | new-natural complete /21 |
|---|---|---|---|---|---|---|---|---|
| relative e01 (reference, independent encoding) | 80 | 126 | — | 14 | 451 unannotated | 31 | — | 18 |
| step 0 (relative weights, joint input) | 14 | 106 | 531 | 4 | 62 | 27 | 337 | 15 |
| e01-002048 | 4 | 142 | 546 | 24 | 397 | 27 | 267 | 1 |
| e01-004097 | 29 | 118 | 214 | 22 | 262 | 28 | 209 | 4 |

Running loss per view: 1.34 (first 2,048), 0.94 (next 2,049). Peak training memory 1.45 GB.
Surplus falls steadily; new-natural recall collapsed early (1–4/21 complete) and is watched.
| e01-006151 | 0 | 160 | 1216 | 26 | 302 | 34 | 406 | 6 (exact 2) |

joint-e1 was stopped at 8,202 views (snapshot `e01-008202` kept, all snapshots and optimizer
states preserved). Its oscillation is explained by a supervision defect, described next.

### Diagnosis: masked within-scope originals teach conversation scoping, not necessity

At e01-006151 the retained request "For the flight request with origin city London, what
were the final departure date and destination city?" (gold: 2 originals) selected 13 of the
16 primary-conversation originals and nothing from the comparison conversation. The reason
is in the annotations, not the encoder:

| inherited category | rows | history | gold | certified negative | masked |
|---|---|---|---|---|---|
| Schema-Guided slot tasks | 7,718 | 229,827 | 10,664 | 112,234 | 106,929 |
| Topical-Chat phrase tasks | 3,673 | 83,600 | 4,731 | 2,145 | 76,724 |
| reviewed / natural | 436 | 6,787 | 748 | 742 | 5,297 |

The comparison conversation of every typed slot task is certified unnecessary (Codex's
outside-scope certificate). Every other original of the primary conversation is masked.
So the only exclusion signal says "the other conversation", and inclusion of anything
in the right conversation is free. The phrase tasks are 92% masked, which is why the
`natural` board (the same request family on independent conversations) scores 0 exact at
every snapshot. Codex's report records the same symptom ("training about topic alone tends
to admit unnecessary turns from the right episode") and a strict check that found only 18
within-scope negatives.

### Correction: certificate of within-scope unnecessary originals

`research/context_development/requirement_certified_exclusions.py` →
`certified-exclusions.json` (sha 32b9afd1…). Two mechanical rules; anything uncertain stays
masked.

- **Phrase tasks.** The generator's exhaustive scan is repeated, and it must reproduce every
  reviewed selection (52 rows of the non-scannable "exchange" mode are skipped). An original
  is certified only if it is by a speaker the request does not name, or if it contains none
  of the requested openings anywhere, questions included.
- **Slot tasks.** These use the publisher's typed frames. A primary-conversation original is
  certified only if none of its spans, actions or state changes touch a protected field, and
  no protected value occurs literally in its text. Protected fields are: the requested
  fields, every field whose value the request quotes, and every field touched by a selected
  original. A user's yes, no or choice stays masked when the preceding system turn touches a
  protected field. Rewritten originals stay masked.
- **Second conversation.** It is certified only if no quoted scope value occurs in it, either
  literally or as a publisher canonical value.

Counts: 105,208 slot negatives (4,357 rows) and 77,500 phrase negatives (3,645 rows).
Audit: 485 rows had unknown requested fields; 948 second conversations were kept masked.

**Gold-blind validation on the independent open development boards.** The certifier was run
with the selections hidden: slot rows were given an empty selection, and phrase rows were
given only the rescan output. Gold was used only to score the result.
- `retained` certified 1,234 originals, containing 0 of 413 gold originals.
- `natural` certified 885, containing 0 of 55.

Manual audit of sampled rows from both rules found no certified original that could serve
its request.

### joint-e2 (corrected supervision), started from relative e01 like joint-e1

Same start checkpoint, learning rates and encoder as joint-e1. Changes:
- certified exclusions (50,053 land in the rebalanced roster);
- template cap 1,500 and Schema-Guided cap 3,500, since those rows now carry dense negatives;
- `continuation-fit.json` (1,045 reviewed continuation requests, 113 conversations, sha
  6c3f3d0f…) at emphasis 2.

21,368 views, 3,548 pairs. Preflight: export parity 8/8 (max score difference 6e-6), 38/38
gradient tensors reached, peak 1.22 GB.

**joint-e2 learning curve** (characters arm; the 8,064-token arm differs by at most 2 per cell
and is in the logs `eval-e2-*.log`).

| board (n) | snapshot | exact | complete | missing | surplus | false empty | misleading |
|---|---|---|---|---|---|---|---|
| retained (162) | 2,053 | 31 | 130 | 37 | 232 | 0 | — |
| | 4,107 | 43 | 109 | 61 | 190 | 0 | 9 |
| | 6,157 | 30 | 140 | 27 | 237 | 0 | 14 |
| natural (44) | 2,053 | 0 | 26 | 20 | 392 | 0 | 0 |
| | 4,107 | 0 | 28 | 17 | 283 | 0 | 0 |
| | 6,157 | 0 | 29 | 17 | 287 | 0 | 0 |
| harder (38) | 4,107 | 0 | 26 | 17 | 161 | 0 | 48 |
| | 6,157 | 0 | 23 | 16 | 234 | 0 | 49 |
| new-natural (21) | 4,107 | 2 | 11 | 16 | 56 | 2 | 0 |
| | 6,157 | 2 | 16 | 9 | 69 | 0 | 0 |
| convomem-dev (222) | 2,053 | 10 | 189 | 33 | 1,081 | — | — |
| | 4,107 | 51 | 194 | 29 | 457 | 6 | 0 |
| | 6,157 | 110 | 196 | 27 | 241 | 5 | 0 |
| continuation-dev (208) | 4,107 | 26 | 127 | 88 | 470 | 15 | 0 |
| | 6,157 | 30 | 161 | 50 | 467 | 1 | 0 |

**Diagnosis.** The natural board stays at 0 exact: about 6.5 surplus originals per request.
The model points at the right topic but cannot pick the single turn that states the asked
content.
- Every inherited Topical-Chat content-pointing row uses template wording ("What did the second
  speaker explicitly write after 'I like' …").
- Nothing in the fitting roster teaches the natural wording a user writes ("Which band did
  you say you love?") on fit-side conversations.
- Self-contained natural requests are over-selected the same way.

This is a supervision gap inside the formulation, not an architecture limit.

**Correction: reviewed natural requests.**
`research/context_development/requirement_natural_requests.py` builds
`natural-requests-fit.json` (556 rows, 290 fit-side conversations, sha 05dec437…).
- **Sources.** 3,126 eligible verified phrase rows: non-synthetic, one conversation, one
  option, with certified exclusions. They were exported with their full inherited history.
- **Authoring.** Each request is hand-written in natural words (tool `natural_request_tool.py`).
  It is authored only when the verified completion itself states what is asked.
- **Gold.** The source proof's original set; for a joint request, the union over its sources.
- **Negatives.** The certified exclusions, intersected across sources, minus every masked
  original.
- **Overlap review.** The tool refuses any request until each certified original that shares
  a content word with it has been reviewed. A reviewed original that could plausibly answer
  or restate the request is masked; about 40 originals were masked this way, for example a
  second statement of a liked show, or a turn naming the same reason.
- **Self-contained transforms.** 62 rows quote text from the conversation (spelling, casing,
  translation and similar). Gold is empty and all history is unnecessary.
- **Mix.** Preference 267, experience 139, joint 57, chronology 31, self-contained 62.
- **Isolation.** No conversation or article overlaps any development board.

`continuation-fit2.json` (sha e8aea134…) rebuilds the reviewed continuations from 2,812
labels across 288 conversations. Four labels placed on second-speaker turns were removed; the
build refuses them.

### joint-e3, started from joint-e2 e01-006157

Same roster and certificate as e2, with:
- `continuation-fit2` at emphasis 1;
- `natural-requests-fit` at emphasis 3.

Preflight: 8/8 parity, 38/38 gradient tensors reached, peak 1.32 GB.

The first launch failed because the export had reduced history messages to id, role and
text. It was re-exported with the inherited messages unchanged. Every row of both files was
verified to load through `observed_row`. The failed attempt is kept in `superseded/`.

**joint-e3 final (e01, 23,758 views, 4,193 s training, peak 1.74 GB)**, characters arm; the
8,064-token arm is in `eval-e3-final.log`.

| board (n) | exact | complete | missing | surplus | false empty | misleading | vs e2-6157 exact |
|---|---|---|---|---|---|---|---|
| retained (162) | 60 | 133 | 36 | 132 | 0 | 12 | 30 |
| natural (44) | 8 | 28 | 17 | 66 | 0 | 0 | 0 |
| harder (38) | 0 | 26 | 16 | 168 | 0 | 49 | 0 |
| new-natural (21) | 11 | 13 | 12 | 23 | 0 | 0 | 2 |
| convomem-dev (222) | 160 | 209 | 15 | 84 | 3 | 0 | 110 |
| continuation-dev (208) | 110 | 187 | 21 | 138 | 0 | 0 | 30 |
| continuation-dev2 (626) | 324 | 568 | 58 | 417 | 5 | 0 | — |

Surplus fell sharply: natural board from 287 to 66. The natural board's completeness stayed
flat (29 → 28), and harder stays at 0 exact with 49 misleading. Stage 1 (≥95% exact) is not
reached. Next: per-snapshot curve over the 11 e3 snapshots, then diagnose the natural
board's remaining missing originals and harder's misleading selections.

### Decision-boundary diagnosis of joint-e3 (open development boards)

The decoder's own margins were captured with `capture_margins.py`. The margin of an
original is its best fact-or-support minus exclude over slots whose decided status binds;
the captured margins reproduce the replayed selections exactly (31/31 on new-natural).
`margin_sweep.py` reports exact counts under a global bias, and how many requests are
separable: some threshold would yield an accepted option exactly.

| board (n incl. no-memory) | exact at 0 | best global bias | separable |
|---|---|---|---|
| retained (162) | 60 | 68 | 109 |
| natural (51) | 11 | 21 | 29 |
| new-natural (31) | 11 | 11 | 22 |
| harder (42) | 3 | 8 | 14 |
| convomem-dev (282) | 214 | 231 | 259 |
| continuation-dev (224) | 110 | 140 | 196 |
| continuation-dev2 (645) | 324 | 410 | 556 |

Findings:
- The ordering is mostly right. The decision boundary is wrong per request, and no global
  bias recovers it. A global bias was deliberately not tuned on these boards.
- Most errors are a single surplus original (`error_types.py`). Reply closure adds nothing:
  raw and native unions are identical on every board.
- **Objective defect.** `known_loss` averages over originals, so the one near-boundary
  negative (or weak needed original) that breaks an exact set carries a 1/|negatives| share.
  On real fitting rows the per-original loss was 0.2 where the set-level violation was 4.2.
- **Harder board is different.** Ordering is wrong on most requests: separable 14/42. Two
  same-domain conversations, and the selection is not bound to the conversation the scope
  value identifies. Training already has 6,513 two-conversation slot rows, 97% of them with
  same-domain distractors, so this is not a supervision gap; it stays open.

**Correction: joint-e4.** `requirement_binding_joint_training.py --exactness W` adds, per
accepted option, softplus(γ − min margin over needed originals) + softplus(γ + max margin
over known negatives), with γ = 1. Alternatives combine by log-sum-exp; unannotated
originals stay masked. The margin is `binding_decision_margin`, the inference decision
itself. Default 0 reproduces e3.

joint-e4 starts from joint-e3 e01 with the same roster and W = 0.5. Preflight: 8/8 parity,
38/38 gradient tensors.

### CPU resources

- **Selection step on frozen routes** (`measure_cpu.py`, e3 e01, one thread, during training):
  new-natural median 64 ms, p95 141 ms. Routed histories median 10 originals; peak working
  set 188 MB for the whole process.
- **Deployed route at 25,000 registered originals**
  (`requirement_binding_joint_resources.py`). This is the unchanged live route with the joint
  binder in place of the indexed binder, on the same pinned snapshot and request roster as
  earlier profiles. Three-request trial, one thread, during training:
  - routed median 266 originals;
  - binding 2.70 s median, total 4.34 s median (4.81 s p95);
  - peak 373 MB; 1 of 3 requests was a capacity failure.
- **Representativeness gap.** At scale the binder receives about 25 times more routed
  originals than on any open development board. Both its latency and its accuracy in that
  regime are therefore unmeasured by the boards. A quiet 30-request profile and a
  scale-robustness accuracy check are next.

### Scale accuracy check of joint-e3 (25,000 registered originals + open boards)

`requirement_binding_joint_scale.py` stores each open board's originals inside the
registered 25,000-original snapshot. Board conversations that are themselves registered
(and byte-identical) are reused as stored. Each request then runs through the unchanged
live route with the joint binder. Characters arm:

| board | n | routing recall | in-case exact | strict exact | requests with foreign selections | foreign originals | capacity failures | routed mean |
|---|---|---|---|---|---|---|---|---|
| new-natural | 31 | 22 | 12 | 0 | 31 | 286 | 2 | 238 |
| natural | 51 | 46 | 28 | 7 | 44 | 715 | 17 | 251 |

Foreign selections are unverified, so they are not counted as misleading. Inspected
examples, however, are clearly wrong:
- "THey do?", a reply about a basketball record, selects other conversations' messages
  about sports records and misses its own antecedent.
- A question about a dog that ran for office selects messages about Google's dog policy
  and Tom Hanks.

**Diagnosis: input defect.** `JointTokens` renders each original as `[D] timestamp role
text`. Its conversation is never shown, so a request whose meaning is bound to its own
conversation (continuation turns, "what did you say ...") cannot be separated from
same-topic originals of other conversations. The open boards contain at most three
conversations per request, so they barely expose this. Measured on e3 margins:
- surplus from a conversation outside the gold's conversation is 36% (continuation-dev),
  26% (continuation-dev2), 67% (harder) and 48% (convomem-dev);
- removing only that surplus would make exact 16, 44, 9 and 16 more requests on those
  boards.

**Planned correction (after e4 is measured).** Render each original's conversation
relation to the request in its record: the request's own conversation, or the k-th other
conversation in routed order. The information is available at inference, derived from
`conversation_id` only. No parameter, head or decoder change; labels and storage are
untouched.

### joint-e4 early snapshot (e01-004106; margins, characters arm, bias 0)

| board | e3 final exact | e4 @4,106 views exact | e4 separable |
|---|---|---|---|
| new-natural (31) | 11 | 9 | 23 |
| natural (51) | 11 | 19 | 28 |
| continuation-dev (224) | 110 | 157 | 192 |

Conversation-relation rendering is implemented behind `--conversation-relation`. With it
off, the windows are byte-identical to e3 and e4 (checked). Checkpoints trained with it
carry `rendering.json`, which `EncodedJointBinding` reads.

## Conversation awareness: investigation (second takeover message)

**Why the current implementation does not preserve the inputs.**
- `requirement_binding.request_metadata` still computes same-conversation, reply-target,
  has-reply and reply-parent features, but only the head's per-original `local` states read
  them (`binding_scores`). The slot status and the request-conditioned token states that
  dominate the role scores are computed in `JointTokens` windows, which render
  `[D] timestamp role text` only.
  - Windows are encoded independently, so at 250 routed originals (about 25 windows) no
    token state can tell the request's conversation from a same-topic one.
  - The positional metadata features are normalized by routed-history length, which grows
    from about 10 originals on the open boards to about 250 at scale; they are out of
    distribution there.
- `reply_to` is absent from every source of supervision and evaluation:
  - every open board, `continuation-fit2` and `natural-requests-fit` has it unset on every
    request and every original;
  - `requirement_continuation_review.py:145` and `requirement_natural_requests.py:141`
    hard-code `reply_to: None`;
  - the registered 25,000 store holds one `reply_to` (the profile correction).
  - Production (`lifecycle.py`) stores assistant answers without `reply_to` and sets it only
    for explicit replies.
  - In the fitting roster, 242 schema-guided rows have their reply target in history.
  - The reply-target metadata weights have therefore essentially never been trained.
- **Roster coverage, including the ConvoMem default:**
  - ConvoMem: 3,395 rows whose evidence spans two earlier conversations. Every ConvoMem
    request starts a new conversation.
  - 0 rows where the request is inside one conversation and its evidence lies in another.
  - The only negatives from other conversations are the 26,125 originals of the
    continuation distractor blocks.

**Corrections (authorized).**
- `JointTokens` with `relation=True` renders `[D] this conversation | ...` or
  `[D] conversation k | ...`. It appends `, replied to` for the request's reply target.
  These are the stored `conversation_id` and `reply_to` fields; no parameter is added.
- `requirement_cross_conversation.py` builds verified episodes inside a routed fitting-side
  store. Its docstring states the scenario list and certificates.
  - The plan has 3,458 episodes over 18,781 distractor originals (864 conversations), and
    each wave appends its episodes' conversations.
  - Scenarios:

    | scenario | episodes |
    |---|---|
    | continuation | 838 |
    | inconv_unscoped | 494 |
    | current_scoped | 494 |
    | earlier_scoped (about half with a same-subject current conversation) | 494 |
    | earlier_implicit | 494 |
    | joint | 492 |
    | phrase_scope (38 matched pairs) | 76 |
    | reply (38 matched pairs) | 76 |

  - Requests are routed by the unchanged live route, and rows are the routed histories
    (about 180–260 originals).
  - Negatives come only from:
    - the unit's verified labels;
    - explicit request scope;
    - the exhaustive phrase rescan;
    - salient-content disjointness, stricter than the ConvoMem certificate.

    Any other original stays unlabeled.
- Distractor and episode conversations are disjoint from the full-scale evaluation store,
  every development board and the protected articles.

## Full-scale evaluation store (`requirement_binding_fullscale.py`)

- The base is the registered 25,000 originals minus every development-board and fitting
  conversation, refilled from the same pinned stream: 25,013 originals, 1,159
  conversations.
  - A first build kept 247 fitting conversations; it is superseded and kept under
    `superseded/`.
- Requests run in waves: each conversation appears with one fixed prefix, so no request
  sees a later turn of its own conversation.
  - The earlier `scale-e3` check leaked later turns into 11 new-natural and 316
    continuation cases. Its numbers are superseded.
- Both allowances run through the unchanged live route, with genuine standalone
  Compression on the same store.
- The breakdown covers:
  - routing misses;
  - rejected available evidence;
  - selections from other conversations, split into store distractors and the case's own
    second conversation;
  - surplus from the same conversation;
  - missing support;
  - packing loss;
  - capacity failures;
  - delivered exact and complete;
  - Compression complete and exact;
  - gains and losses.

## joint-e4 final (set-level exactness, W = 0.5; 23,758 views, 7,993 s; peak training 1.80 GB)

Small open boards, characters arm, same replay as e3 (`eval-e4-final.log`, receipt-checked):

| board (n) | e3 exact | e4 exact | e3 / e4 surplus | e3 / e4 missing | e3 / e4 losses vs Compression |
|---|---|---|---|---|---|
| continuation-dev (208) | 110 | **173** | 138 / 33 | 21 / 26 | 20 / 24 |
| continuation-dev2 (626) | 324 | **507** | 417 / 79 | 58 / 78 | 53 / 70 |
| convomem-dev (222) | 160 | **189** | 84 / 33 | 15 / 16 | 12 / 13 |
| natural (44) | 8 | 14 | 66 / 78 | 17 / 15 | 16 / 14 |
| new-natural (21) | 11 | 10 | 23 / 22 | 12 / 13 | 8 / 8 |
| **retained (162)** | **60** | **15** | **132 / 401** | 36 / 10 | 29 / 9 |
| harder (38) | 0 | 0 | 168 / 194 | 16 / 14 | 10 / 5 |

The improvement persisted through the full epoch where labels are exhaustive (continuation,
ConvoMem). These gains come from learned precision, not suppression: surplus fell 4–5x while
completeness fell only slightly (continuation-dev2 568 → 549, a real recall cost of 19
requests).

**Diagnosis of the retained regression.** The surplus is system prompt turns ("Travel
date?", "Can you find a one way flight for me?") next to the needed answers. In the
slot-dialogue fitting rows the certifier deliberately leaves such turns unlabeled.
Lifting the weakest needed original lifts these unlabeled neighbors too, and nothing
lowers them. In effect the positive side treated masked originals as if the set were
known.

**Correction.** `--exactness-known-only` applies the positive side only when the row's
labels cover every present original. The negative side, which only lowers verified
negatives, stays on everywhere. Because e4's weights already carry the over-selection and
unlabeled originals get no corrective signal, e5 starts from e3, not e4.

## Cross-conversation fitting file (`xconv-fit.json`, sha 84ee0088…)

- 2,497 routed rows and 57 audited matched pairs (one pair was rejected by the audit as an
  unverified label change).
- Rows by scenario:

  | scenario | rows |
  |---|---|
  | continuation | 400 |
  | inconv_unscoped | 423 |
  | current_scoped | 414 |
  | earlier_scoped | 421 |
  | earlier_implicit | 423 |
  | joint | 297 |
  | phrase_scope | 55 |
  | reply | 64 |

- The live route missed all accepted evidence for 961 episodes, which were dropped:
  continuation 438/838, joint 195/492, other scenarios about 14%.
  - **Continuation turns at scale lose their antecedent turns in routing more than half the
    time.** This is a routing-recall limit that selection cannot repair.
- The current conversation's own prefix is rarely routed for earlier-scoped requests: only
  160 current-conversation originals were certified out of scope. Coverage of misleading
  current-conversation content is therefore thin.
- Evidence location is balanced: about 1,200 rows in another conversation, about 1,300 in
  the current one.
- Unscoped rows leave every overlapping original from other conversations unlabeled.

## joint-e5 (started)

- Start from e3 e01, the same roster as e4 plus `xconv-fit`, with `--conversation-relation`,
  `--exactness 0.5` and `--exactness-known-only`.
- Preflight: 8/8 parity, largest score difference 3.3e-5, 38/38 gradient tensors, peak
  2.10 GB.

## Full-scale baseline: joint-e3 (`joint-e3/e01/fullscale-v1.jsonl`, 364 requests × 2 allowances)

- Columns:
  - exR: exact delivered among requests whose route holds an accepted option;
  - cmpC: Compression complete;
  - rtMiss: routing-missed gold originals;
  - rejOrig: routed gold the model rejected;
  - otherV / otherU: other-conversation selections that are verified out of scope /
    unverified;
  - sameSur: surplus from the gold conversation;
  - mSup: missing support;
  - capF: capacity failures.
- Packing lost nothing on any board.

| board, characters arm | n | exact | complete | routable | exR | cmpC | gains | losses | rtMiss | rejOrig | otherV | otherU | sameSur | mSup | capF |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| continuation-dev | 60 | 1 | 8 | 23 | 1 | 7 | 3 | 2 | 38 | 17 | 660 | 0 | 4 | 22 | 4 |
| continuation-dev2 | 60 | 0 | 15 | 29 | 0 | 9 | 8 | 2 | 32 | 12 | 656 | 0 | 10 | 15 | 8 |
| convomem-dev | 60 | 9 | 41 | 52 | 9 | 31 | 17 | 7 | 8 | 5 | 0 | 874 | 7 | 0 | 8 |
| harder | 42 | 4 | 7 | 21 | 4 | 8 | 2 | 3 | 22 | 9 | 0 | 2785 | 42 | 0 | 29 |
| natural | 51 | 7 | 18 | 46 | 7 | 28 | 2 | 12 | 5 | 19 | 0 | 1008 | 7 | 0 | 18 |
| new-natural | 31 | 0 | 12 | 21 | 0 | 12 | 0 | 0 | 11 | 19 | 0 | 300 | 3 | 16 | 3 |
| retained | 60 | 0 | 0 | 8 | 0 | 0 | 0 | 0 | 65 | 7 | 0 | 3374 | 30 | 65 | 60 |

The matched-tokens arm is similar: it differs mainly in fewer capacity failures. Full
table: `fullscale_table.py v1 <checkpoint>`.

**Findings**
1. **Routing ceiling.** The unchanged live route is pure retrieval (BM25, anchors,
   semantic; `engine.candidates`) with no current-conversation or recency term. At 25,000
   originals it holds an accepted option for only:
   - 38–48% of continuation requests;
   - 13% of retained requests;
   - 50% of harder requests;
   - 68% of new-natural requests;
   - 87–90% of ConvoMem and natural requests.

   Genuine Compression is limited by the same route: complete on 0–60% of requests and
   never exact. No selector can exceed this ceiling; changing routing semantics is outside
   the authorized scope.
2. **Selection collapse among routable requests.** e3 is exact on 0–9 of them. It selects
   hundreds to thousands of other-conversation originals per board (660 verified out of
   scope on continuation-dev alone) and capacity failures follow.

### Routing-ceiling evidence (e3 records; characters arm; the route is independent of the selector)

| board | n | routable | misses all in the request's own conversation | last 4 turns of the request's conversation would recover | the missing originals' conversation already routed |
|---|---|---|---|---|---|
| continuation-dev | 60 | 23 | 37 | 37 | 13 |
| continuation-dev2 | 60 | 29 | 31 | 31 | 13 |
| new-natural | 31 | 21 | 10 | 10 | 4 |
| natural | 51 | 46 | 5 | 1 | 4 |
| retained | 60 | 8 | 0 | 0 | 52 |
| harder | 42 | 21 | 0 | 0 | 21 |
| convomem-dev | 60 | 52 | 0 | 0 | 4 |

Every continuation and new-natural miss is a recent turn of the request's own
conversation. Every retained and harder miss sits in a slot dialogue that the route already
reached through a sibling turn ("Philadelphia." was routed, "Nairobi." was not).

Only routing semantics can close these gaps:
- a recency window over the request's own conversation;
- expansion of conversations already reached by the route.

Both would use only inference-time fields (`conversation_id`, store order), but both
change routing semantics. That is outside the authorized scope and needs the user's
authorization; it is not implemented.

## e5 correction: known-only positive side was unstable; negative-only kept

The first e5 run used known-only exactness (`joint-e5`). It was stopped after its 4,099-view
snapshot; both snapshots are kept. Its retained decision cut oscillated:

| model | views | retained exact | retained surplus | retained missing |
|---|---|---|---|---|
| e3 | — | 60 | 132 | 36 |
| e5, known-only | 2,049 | 17 | 111 | 200 |
| e5, known-only | 4,099 | 22 | 325 | 35 |
| e5b, negative-only | 2,049 | 51 | 128 | 75 |

The new surplus at 4,099 views is mostly assistant slot prompts and the opening user turn
of slot dialogues. Retained gold includes a slot prompt only when the request asks for that
slot. The positive margin push therefore swings the cut across these near-duplicate turns.

An earlier ablation of negative-only exactness was started alongside the first e5 run. On 4
CPUs neither run reached a snapshot, so the ablation's empty directory is in
`superseded/ablate-e5-negonly-oom-attempt`. It was not an out-of-memory failure; the name is
historical.

**Current run: `joint-e5b`.**
- Start from e3 with the same roster plus `xconv-fit` and `--conversation-relation`.
- `--exactness 0.5 --exactness-negative-only`: only verified negatives are pushed below the
  cut.
- Training runs alone, with 3 threads. Peak at 2,049 views: 3.68 GB.

Learning curve, exact at bias 0, from `margin_sweep.py` on the same captured boards:

| board (n) | e3 | e5b @2,049 | e5 known-only @4,099 | e4 @8,210 |
|---|---|---|---|---|
| continuation-dev (224) | 110 | 140 | 145 | 153 |
| natural (51) | 11 | 21 | 19 | 18 |
| new-natural (31) | 11 | 7 | 9 | 9 |
| convomem-dev (282) | 214 | 230 | 220 | — |
| retained (162) | 60 | 51 | 22 | — |

## Conversation bias found in e5b; data corrected (e5c)

Whole-history selection on `xconv-dev` (held-out phrasings, no routing; `xdev_selection.py`,
log `xdev-selection.log`):

| scenario | metric | e3 | e4 | e5b @2,049 | e5b @4,099 |
|---|---|---|---|---|---|
| earlier_scoped (65; 87 gold) | exact | 7 | 10 | 4 | 7 |
| | gold missed in the other conversation | 54 | 59 | 63 | 63 |
| | surplus from the current conversation | 52 | 49 | 70 | 58 |
| | surplus from other conversations | 34 | 19 | 10 | 9 |
| earlier_implicit (65) | exact | 9 | 14 | 5 | 5 |
| current_scoped (65) | exact | 19 | 22 | 21 | 25 |
| joint (32) | exact | 1 | 1 | 1 | 2 |

e5b learned the shortcut the directive forbids: the current conversation counts as
necessary and other conversations as unnecessary.
- **Cause:**
  - about 4,000 fitting rows carry current-conversation evidence (continuation-fit2 plus the
    xconv continuation, inconv and current rows);
  - in the 1,141 rows whose evidence lies elsewhere, the live route almost never includes
    the request's own conversation, so only 160 current originals were ever shown as
    unnecessary;
  - on retained, e5b also began missing user answer turns (15 for e3 against 67).
- **Correction (data only; no selection rule):** `build --augment-current`
  (`xconv-fit2`, sha d107dfa7…; `xconv-fit2-elsewhere`, sha c6583e11…, 1,141 rows):
  - for the earlier_scoped, earlier_implicit and joint episodes, the request conversation's
    own originals the route left out (10,044) are appended to the history;
  - they are labeled by the existing certificates, which raises certified out-of-scope
    current originals to 5,195;
  - salient-disjoint negatives rose by 4,562 and unlabeled originals by 447.
- **New run:** e5c trains from e3 with the elsewhere rows weighted 3x, negative-only
  exactness and relation rendering.
- **Superseded:** e5b was stopped at 4,099 views; its snapshots are kept.

## Full-scale e3 vs e4 (characters arm; e4 file `fullscale-v1-e3-e4.txt`)

| board | e3 exact | e4 exact | e3 verified other-conversation surplus | e4 verified other-conversation surplus | e3 unverified other surplus | e4 unverified other surplus | e3 same-conversation surplus | e4 same-conversation surplus |
|---|---|---|---|---|---|---|---|---|
| continuation-dev | 1 | 3 | 660 | 220 | 0 | 0 | 4 | 1 |
| continuation-dev2 | 0 | 5 | 656 | 257 | 0 | 0 | 10 | 6 |
| convomem-dev | 9 | 9 | 0 | 0 | 874 | 767 | 7 | 1 |
| natural | 7 | 7 | 0 | 0 | 1,008 | 753 | 7 | 5 |
| new-natural | 0 | 0 | 0 | 0 | 300 | 284 | 3 | 1 |
| harder | 4 | 4 | 0 | 0 | 2,785 | 2,375 | 42 | 36 |
| retained | 0 | 0 | 0 | 0 | 3,374 | 4,217 | 30 | 40 |

- Packing lost no evidence for either model.
- The matched-tokens arm is similar.
- Compression is never exact on any board.

**Diagnosis of selection failure at scale (routable requests still near 0 exact).**
1. **The surplus is small but constant.** The route hands over about 230 originals per
   request (median: natural 241, ConvoMem 233, continuation 208).
   - e4 selects 7–10 of them, of which 6–9 are surplus from the store, never missing
     gold.
   - That is a false-positive rate of about 3–4% per routed original.
2. **Much of that surplus is slot-filling dialogue turns.** Examples are "I'm flying to New
   York from London" and "What city are you going to?". The retained and harder boards'
   histories place these turns in the store, and the model selects them for unrelated
   questions, such as one about cat furniture.
   - Surplus by source board, for natural requests: harder 281, retained 133.
   - For ConvoMem requests: harder 330, retained 319.
3. **No fitting row ever contained such a mixed store.** The cross-conversation rows are
   Topical-Chat only, and every other row has a small single-source history.

**Correction (data): `requirement_scale_supervision.py`.** It re-routes 2,472 verified
fitting rows with the unchanged live route, in 42 waves.

The store has 23,283 originals, all fitting-side:

| source | originals |
|---|---|
| Topical-Chat | 9,779 |
| slot dialogues from the pinned training split | 6,500 |
| ConvoMem training conversations | 7,004 |

Each wave adds about 60 episodes' own histories.

Episodes sampled:

| kind | episodes |
|---|---|
| ConvoMem | 900 |
| continuation | 400 |
| slot-filling | 399 |
| natural | 290 |
| template | 233 |
| self-contained | 150 |
| other reviewed | 100 |

337 rows that share dialogues with development boards were skipped.

**Labels**
- Each row keeps its own verified options and exclusions.
- A store original is a certified negative only when:
  - the row is verified self-contained;
  - or the row is a continuation of its own conversation (the existing cross-conversation
    precedent);
  - or the original is salient-disjoint from the request and its evidence.
- Overlapping store originals stay unlabeled.

### e5c learning curve (bias 0 on open boards; whole-history xconv-dev)

| point | new-natural /31 | natural /51 | continuation-dev /224 | convomem-dev /282 | retained /162 | xdev current /65 | xdev implicit /65 | xdev earlier /65 | xdev joint /32 |
|---|---|---|---|---|---|---|---|---|---|
| e3 | 11 | 11 | 110 | 214 | 60 | 19 | 9 | 7 | 1 |
| e5c @2,048 | 10 | 25 | 139 | 232 | 45 | 27 | 12 | 14 | 0 |
| e5c @4,101 | 9 | 25 | 147 | 226 | 39 | 32 | 17 | 15 | 0 |
| e5c @6,152 | 10 | 24 | 159 | 230 | 41 | 31 | 10 | 14 | 0 |

Retained errors alternate between missing user answer turns (85 at 2,048 views) and surplus
turns from the gold dialogue (287 at 4,101). Every retained history is a single slot
dialogue, so this is not a conversation bias. It is the within-dialogue cut: the necessity
of near-identical slot prompts depends on what the request asks for.

Even in small histories, two thirds of other-conversation gold is still rejected (58/87 for
earlier-scoped requests; 54 for e3). The same natural development units are exact on about
47% of the natural board but only on 15–25% when the request sits in another conversation.

| e5c @10,254 | 9 | 24 | 151 | 236 | 42 | 33 | 20 | 19 | 2 |

e5c was stopped at 10,254 views, the point with the best cross-conversation selection
so far. Its snapshots are kept. e5c@10,254 is the e5 candidate for full-scale evaluation
(queued: xconv-dev, then the default boards).

## Scale supervision built (`scale-fit.json`, sha 37a61162…)

- 1,634 routed rows. Route capture: 2,472 episodes in 42 waves, about 2 h on 2 workers.

  | kind | rows kept | route missed all evidence |
  |---|---|---|
  | ConvoMem | 783 | 117 |
  | natural | 267 | 23 |
  | continuation | 213 | 187 |
  | self-contained | 150 | — |
  | slot | 132 | 267 |
  | other reviewed | 64 | 36 |
  | template | 25 | 208 |

  The slot and template misses repeat the routing ceiling seen on retained.
- Negatives:

  | source | originals |
  |---|---|
  | self-contained rows | 155,622 |
  | salient-disjoint store originals | 132,167 |
  | continuation scope | 65,855 |
  | own verified | 3,296 |

  129,691 overlapping store originals stay unlabeled.

## joint-e6 (started)

- Continues from e5c@10,254 with the full roster:
  - rehearsal plus ConvoMem;
  - continuation-fit2;
  - natural-requests-fit, weighted 3x;
  - xconv-fit2 and xconv-fit2-elsewhere, weighted 3x;
  - scale-fit, weighted 2x.
- Same objective: negative-only exactness 0.5 with relation rendering.

## Scale probe on frozen full-scale routes (`fullscale_frozen.py`)

The route is computed before selection and does not depend on the binder: e3's and e4's
728 full-scale routes are identical. Replaying e3's recorded routes reproduces e3's raw
selections exactly (364/364), so the probe measures selection on the real 25,000-original
histories in about 12 minutes per checkpoint. It covers the raw selection before reply
closure and packing; full runs remain the reported measurement.

| checkpoint | exact /364 | exact among the 200 routable | complete | selected | store surplus | surplus in the case's other conversations | surplus in the gold conversation |
|---|---|---|---|---|---|---|---|
| e3 | 21 | 21 | 140 | 9,980 | 9,567 | 90 | 103 |
| e4 | 28 | 28 | 127 | 9,172 | 8,798 | 75 | 90 |
| e5c @10,254 | 36 | 36 | 130 | 6,097 | 5,790 | 38 | 66 |

Per board for e5c: natural 10, new-natural 2, harder 5, retained 0, ConvoMem 10,
continuation-dev 2, continuation-dev2 7. Store surplus (about 16 originals per request)
dominates every board. Scale supervision (e6) targets exactly this.

## Full-scale xconv-dev (227 held-out cross-conversation requests; `fullscale-xdev1-e3-e4.txt`)

| checkpoint (characters arm) | exact | complete | routable | Compression complete | gains | losses | verified other-conversation surplus | unverified other surplus | same-conversation surplus | capacity failures |
|---|---|---|---|---|---|---|---|---|---|---|
| e3 | 0 | 53 | 161 | 68 | 17 | 32 | 856 | 2,325 | 43 | 55 |
| e4 | 3 | 62 | 161 | 68 | 19 | 25 | 370 | 1,330 | 18 | 14 |

At 25,000 originals the route misses all gold for 66/227 requests. Among the rest, both
models still lose to Compression on completeness and are almost never exact.

## Blocker requiring authorization: the live route caps full-scale exactness

- **The ceiling.** At 25,000 originals the unchanged live route holds an accepted option
  for only 200/364 default-board requests (55%) and 161/227 xconv-dev requests (71%).
  Stage 1 (≥95% exact) is therefore unreachable at full scale whatever the selector does.
  Compression shares the same route and is never exact.
- **The misses fall into two kinds.** From e3's records, characters arm:
  - **The request's own recent turns.** All 68 continuation-dev and continuation-dev2
    misses and all 10 new-natural misses are within the last 4 originals of the request's
    own conversation.
  - **Sibling turns of a conversation the route already reached.** This covers 52/52
    retained misses, 21/21 harder misses, 4/8 ConvoMem misses and 4/5 natural misses.
- **The fix needs authorization.** Two additions would use only inference-time fields
  (`conversation_id`, store order) and no labels:
  - (a) a recency window over the request's own conversation;
  - (b) bounded expansion of conversations the route already reached.

  On the measured misses they would raise routable requests from 200 to about 360 of 364.
  Both change routing semantics, which the directive reserves, so neither is implemented.
  Selection work continues under the current route.

## Full-scale e5c@10254 vs e3 vs e4 (live routing, 25k stores; files `fullscale-v1-e3-e4-e5c.txt`, `fullscale-xdev1-e3-e4-e5c.txt`)

Same 364 dev requests and same live routes for all three (routing does not depend on the checkpoint): routable 200/364.

| checkpoint | arm | exact | complete | Compression complete | gains | losses | other-conv. surplus | same-conv. surplus |
|---|---|---|---|---|---|---|---|---|
| e3 | characters | 21 | 101 | 95 | 32 | 26 | 8,341 | 103 |
| e3 | matched-tokens | 20 | 129 | 115 | 40 | 26 | 8,409 | 109 |
| e4 | characters | 28 | 95 | 95 | 30 | 30 | 8,396 | 90 |
| e4 | matched-tokens | 30 | 126 | 115 | 39 | 28 | 8,399 | 96 |
| e5c | characters | 36 | 104 | 95 | 33 | 24 | 5,353 | 66 |
| e5c | matched-tokens | 39 | 132 | 115 | 39 | 22 | 5,297 | 64 |

The live e5c characters-arm exact count (36) equals the frozen-route probe (36), which confirms that the probe is a faithful proxy.
Compression exact remains 0 everywhere.

xconv-dev at full scale (227 requests, routable 161):
- characters arm, exact: e3 0, e4 3, e5c 9; complete: 53, 62, 69 (Compression 68).
- matched-tokens arm, exact: 0, 4, 11; complete: 75, 58, 76 (Compression 94).
- Other-conversation unverified surplus: 2,325, then 1,330, then 787.

## e6 learning curve (scale-fit ×2 from e5c@10254)

| views | new-nat/31 | natural/51 | cont-dev/224 | convomem/282 | retained/162 | x-current | x-implicit | x-earlier | x-joint | frozen exact/364 | frozen store surplus |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 2048 | 9 | 26 | 154 | 239 | 45 | 31 | 17 | 16 | 2 | 42 | 4,307 |
| 4098 | 9 | 30 | 158 | 240 | 57 | 35 | 21 | 19 | 2 | 52 | 2,886 |
| 6153 | 9 | 28 | 166 | 235 | 44 | 30 | 20 | 22 | 3 | 47 | 3,383 |
| 8207 | 10 | 31 | 166 | 243 | 53 | 35 | 17 | 18 | 1 | 66 | 2,793 |
| 10257 | 9 | 31 | 163 | 212 | 32 | 31 | 23 | 20 | 3 | (pending) | |

Best so far is e6@8207, with frozen exact 66 of 364, which is 66 of 200 routable (33%).
Stage 1 is still unmet. Even a perfect selector is capped at 200/364 (55%) by the unchanged route, and the routing additions await authorization.
At 10257, convomem and retained dropped, so the snapshot-to-snapshot oscillation persists. The best snapshot is chosen on the open boards only, never on protected populations.

## Authorized routing additions (user authorization 2026-12-12; research runtime only)

e6 training was interrupted by the session break at 16,410 of 31,805 views; it had saved snapshots every ~2,048 views (002048 … 016410), each scored on the curve and frozen probes.
- frozen exact/364: 42, 52, 47, 66, 49, **84** (012311), 79 (014362), 73 (016410).
- retained/162 over the same snapshots: 45, 57, 44, 53, 32, 18, 44, 46.

Correction (recorded after the 17:30 restart check): the trainer does resume mid-epoch. Rerunning the identical command loads the latest snapshot (weights and optimizer state) and skips the views already seen (`latest_partial`, `cursor`). Resuming e6 on unchanged-route data was still not chosen: the combined-route replay (below) showed the model collapsing on expanded routes, so the next run continues from an e6 snapshot with combined-route supervision added (e7).

**Implementation** (`research/context_development/route_additions.py`; wiring in `live_continuation.apply_continuation`, `requirement_binding_live.live_binding(route_additions=…)`):
- A `recent`: the last N originals of the request's own conversation, in store order, excluding the request itself and anything timestamped after it.
- B `width`: each original that the existing retrieval routed seeds a ±W store-position window inside its own conversation. Added originals never seed further windows (non-recursive), so at most 2W join per routed original.
- Only `conversation_id`, store order and timestamps are read. There are no labels, gold conversations, evidence locations or counts.
- The additions only widen the history the trained selector sees (`selector_routed` → `direct_visible_originals` → `pick`). The legacy fitted stages, genuine Compression and the route's own Compression keep the unchanged route. Any Compression variant on expanded routes is reported separately; none is used.
- Unit checks cover: prior-only turns, no future turns even from a later-positioned seed, bounded windows, and an empty extension when unchanged.

**Defect found and corrected.** The first wiring also fed the additions to the legacy fitted semantic completion. That stage indexes routed originals in the original route frame, so the `recent` capture crashed with a KeyError on an added original. The direct shortcut also bypassed the additions.
- Fix: the legacy stages keep the unchanged routed set. When they leave the selection unchanged (the `revised is None` case) and additions exist, the packet selector still runs on the widened frame.
- The three captures with additions were restarted on the fixed code. Their partial pre-fix output was moved to `superseded/routes-precorrection/`.

**Bounds fixed on FITTING routes only** (`route_policy_sim*.py` over the 2,472 scalefit episodes; never on dev requests):
- coverage was 1,634 with the unchanged route;
- recent 8: 2,137; recent 24: 2,322, adding about 8 originals per request;
- recent 24 plus ±2 expansion in every reached conversation: 2,393 (96.8%), adding about 449;
- whole-conversation expansion of short conversations added about 1,285 originals for +17 episodes and was rejected;
- top-20-conversation caps cost 30 episodes.

Chosen: **recent = 24, width = 2**. Configurations: unchanged (0,0), recent (24,0), expand (0,2), both (24,2).

**Capture** (`requirement_binding_fullscale routes --routing … --label v1`): model-free; it records the live route for both allowances in the same waves and 25k stores. Checker: `route_coverage.py v1` measures coverage, parity of the unchanged configuration with e3's recorded live routes, lost originals, duplicates and future/request leakage.

**Second defect and correction (design 3).** Measured with design 2 (`superseded/routes-precorrection/*-design2*`):
- routable 200 (unchanged), 282 (recent), 296 (expand), 355 (both);
- unchanged parity 728/728.

But one originally routed original was lost under recent-only, in the matched-tokens arm (natural case 35bd95…, `ccpe:CCPE-2ac0f:3`). Cause: design 2 put the additions in the frame the legacy stages ran on. That changed a legacy closure decision, and with it the selector's visible set.

Design 3 (current):
- every legacy stage runs on exactly the unchanged frame;
- its selector input (`direct_visible_originals` on the unchanged view, or the routed frame when the legacy stages change nothing) is then computed exactly as the unchanged route would;
- `select_with_additions` builds an extended frame from that input plus the additions (reply ancestors fetched with them), and runs the trained selector with routed set = unchanged input ∪ additions.

By construction nothing the unchanged route made available can be lost. All three configurations with additions, and the fitting-route capture, were rerun on design 3.

A board-subset capture is not comparable to the full-set capture: waves and stores differ. The natural-only check was discarded for that reason.

### Measured route coverage, design 3 (actual executed live routes; 364 dev requests; 25k stores; `route-coverage-v1.txt`)

| configuration | arm | natural/51 | new-natural/31 | harder/42 | retained/60 | convomem/60 | cont-dev/60 | cont-dev2/60 | routable/364 | avg routed | avg route s |
|---|---|---|---|---|---|---|---|---|---|---|---|
| unchanged | characters | 46 | 21 | 21 | 8 | 52 | 23 | 29 | 200 (54.9%) | 286 | 2.1 |
| unchanged | matched-tokens | 46 | 21 | 21 | 8 | 52 | 23 | 29 | 200 | 300 | 3.0 |
| recent | characters | 50 | 31 | 21 | 8 | 52 | 60 | 60 | 282 (77.5%) | 292 | 2.4 |
| recent | matched-tokens | 50 | 31 | 21 | 8 | 52 | 60 | 60 | 282 | 307 | 3.3 |
| expand | characters | 48 | 24 | 40 | 58 | 56 | 34 | 36 | 296 (81.3%) | 1,023 | 4.2 |
| expand | matched-tokens | 48 | 24 | 40 | 58 | 56 | 34 | 36 | 296 | 1,080 | 5.1 |
| both | characters | 50 | 31 | 40 | 58 | 56 | 60 | 60 | **355 (97.5%)** | 1,028 | 4.1 |
| both | matched-tokens | 50 | 31 | 40 | 58 | 56 | 60 | 60 | **355 (97.5%)** | 1,085 | 5.0 |

Integrity checks:
- unchanged parity with e3's recorded live routes: 728/728 identical;
- originals lost relative to the unchanged route: 0 in every configuration;
- duplicate ids: 0;
- request or future originals: 0.

The measured 355/364 confirms the projected ~360. Nine requests remain unroutable (natural 1, harder 2, retained 2, convomem 4).

The combined route holds about 3.6× as many originals. That raises selection difficulty and cost: about 1,030 routed originals, against 286 before.
Genuine Compression is untouched: it is computed by `stock_request` on the same store and is independent of routing.

### Replay of e6@014362 on combined routes (`frozen-both-e6-014362.log`; raw selection, characters arm)

| board | n | routable | exact | complete | selected | store surplus |
|---|---|---|---|---|---|---|
| natural | 51 | 50 | 20 | 37 | 206 | 151 |
| new-natural | 31 | 31 | 2 | 15 | 120 | 92 |
| harder | 42 | 40 | 4 | 16 | 1,658 | 1,569 |
| retained | 60 | 58 | 0 | 24 | 4,598 | 4,468 |
| convomem-dev | 60 | 56 | 14 | 40 | 264 | 227 |
| continuation-dev | 60 | 60 | 16 | 24 | 108 | 73 |
| continuation-dev2 | 60 | 60 | 19 | 37 | 100 | 40 |
| TOTAL | 364 | 355 | 75 | 193 | 7,054 | 6,620 |

Compared with the same checkpoint on unchanged routes:
- exact 75 (was 79);
- complete 193 (was 146);
- store surplus 6,620 (was 2,345).

Diagnosis: the model was never trained on expanded routes. On slot requests (retained, harder) it selects ~76 expanded store neighbours per request. Correction: verified supervision routed under the combined configuration (scale-fit-both), then continued training.

### xconv-dev route coverage (227 held-out cross-conversation requests; `route-coverage-xdev1.txt`)

| configuration | arm | routable/227 | avg routed |
|---|---|---|---|
| unchanged | characters / matched-tokens | 161 / 161 | 325 / 343 |
| both | characters / matched-tokens | **194 / 194** (85.5%) | 1,206 / 1,275 |

Parity of the unchanged configuration:
- 454/454 identical with the e4 and e5c recorded xdev1 live routes;
- 384/454 with e3's xdev1 record.

e3's 70 mismatches are all characters-arm records within the first half of its file. The e3 xdev1 record therefore came from a differently initialised run and is the outlier; the code path is not at fault. e3's xdev1 full-scale numbers carry that caveat; e4 and e5c are unaffected.

33 xconv-dev requests stay unroutable under the combined route (characters arm, classified from the routes):
- 21: the evidence sits in conversations the retrieval never reached (14 earlier-scoped, 7 unscoped);
- 11: the evidence sits in a reached conversation, but beyond the ±2 window;
- 1: the evidence sits in the request's own conversation, older than the 24 recent turns.

The fixed bounds were chosen on fitting routes and are not re-tuned on dev.

## Verified supervision on combined routes: `scale-fit-both.json` (sha 6d85b51c…; receipt carries route-file shas)

Inputs:
- the same 2,472 scalefit fitting episodes and the same 25k mixed-source stores (Topical 9,779, SGD 6,500, ConvoMem 7,004);
- re-routed live under routing `both` (design 3, `scalefit/routes-both-{0,1}.jsonl`).

Fitting episodes never touch development conversations; the plan already excluded them.

Kept rows: 2,387 (unchanged-route scale-fit: 1,634).

| kind | rows |
|---|---|
| ConvoMem | 838 |
| continuation | 400 |
| sgd_slot | 379 |
| natural | 290 |
| template | 232 |
| self-contained | 150 |
| reviewed-other | 98 |

Dropped for route-missed evidence: ConvoMem 62, sgd 20, reviewed 2, template 1.

Average routed history: about 1,100 originals. Negatives: own-verified 23,874; salient-disjoint 1,226,970; self-contained 537,858; scope-current 438,909. 396,689 overlapping originals stay unlabeled.

Defect: the first build reused scale-fit's case ids (same episode seed), and the roster rejected them as duplicates. Combined-route rows now hash `scalefit-row-v1|both|episode`. The first build is in `superseded/scale-fit-both-dupid/`.

e7 plan:
- start from e6@014362, the most balanced e6 snapshot: frozen 79/364 on unchanged routes, 75/364 on combined routes, retained 44;
- e6's exact roster and settings;
- plus scale-fit-both ×2; scale-fit (unchanged routes) kept ×1 as rehearsal.

Watcher `watch_curve2.sh`: open-board curve, and a replay on the combined dev routes for every snapshot.


## Forced machine restart (2026-12-12, before 17:30): integrity check

- The e7 preflight was running at the time of the restart; it left no output and no `joint-e7` directory.
- No processes survived the restart.
- Every natural supervision file matches its receipt sha256, including scale-fit-both and its route-file shas.
- All route records are complete and parse: dev 728/728 for each configuration; xdev 454/454 for unchanged and both; scalefit both 2,472.
- The fullscale and scalefit base stores pass sqlite quick_check.
- All eight e6 snapshots match their receipts (state, graph and head sha256).
- The e6@014362 combined-route replay cache is complete (364 entries).
- All edited modules compile.
- The e7 preflight was rerun. Rerunning the same e7 command after any further interruption resumes from its latest snapshot.

### e7 throughput (first snapshot, e01-002051)
- 2,051 views in 6,029 s (e6 first snapshot: 2,048 in 3,343 s); peak training bytes 6.36 GB (e6: 3.36 GB).
- Cause: scale-fit-both rows carry ~1,100 routed originals each. Page file (12 GB) absorbs peaks; page-file peak 3.77 GB observed while the watcher evaluates concurrently.
- Projection: ~28 h for 34,945 views. Accepted (RAM/latency flexible for Stage 1); resumable per snapshot.

### Second forced restart (2026-12-12, boot 22:28) — integrity check, then held at checkpoint
- No process survived. e7 had written exactly one snapshot, e01-002051 (train.pt/model.onnx/head.npz match receipt); no partial or pending snapshot directory. Work lost: views after 2,051 (~1–1.5 h of training).
- All 8 e6 snapshots match their receipts. All e7 training inputs (8 files + certified-exclusions.json) match plan/log pins.
- Route captures complete and parse (fullscale v1 4×728, xdev1 2×454, scalefit 4 files). base and tokens stores pass quick_check. Edited modules compile.
- Per the user's instruction, training was NOT relaunched: held at e7 e01-002051. Resume = rerun the identical e7 command (resumes from that snapshot).

### e7@002051 first evaluation (combined dev routes, frozen replay)
- 87/364 exact (e6@14362: 75); complete 168 (193); store surplus 2,976 (6,620). Retained 0/60 exact, 2,390 selected; harder 5/42.
- Open-board retained (bias 0): 18 (e6@14362: 44) — rehearsal regression to watch.

### Finding: slot-dialogue requests are ambiguous inside the full-scale wave stores (evaluator defect)
- waves() packs many cases into one store, so a retained/harder request ("the flight request with departure date X") sits beside other cases' SGD dialogues. Its labels were verified for uniqueness only inside its own history.
- store_ambiguity.py (evaluator-side; published SGD user spans, same service, same slot, same value): 42/60 retained and 12/34 parsed harder requests have >=1 rival dialogue in their store stating the same identifying value (147 and 17 rival dialogues). Output: fullscale/routes-both-v1-ambiguity.json.
- These labels count rival-dialogue originals as surplus without establishing they are unnecessary — contrary to the directive. Fix proposed: rival-aware wave assignment (v2 board), recapture routes.
- But rival surplus is only ~10% of the slot-board surplus (e7@2051 retained: 157 rival vs 2,181 other). The dominant failure is the model selecting turns of non-matching same-service dialogues. Hypothesis under check (interrupted by restart): scale-fit SGD rows leave other same-service dialogues unlabeled (salient overlap), so the model gets no negatives for "same service, different scope". Candidate correction: a certificate from published slot state/canonical values (same service, identifying slot stated with a different canonical value and never the request's value).

### e7 resumed and held again at e01-004105 (2026-12-13 02:04, user instruction: stop at nearest checkpoint)
- Resume verified: seen 4,105 continues from 2,051 (updates 8,524 -> 8,777; training_seconds 6,015 -> 15,516, the second segment inflated by a disk-saturated reload after the reboot). Snapshot hashes match its receipt; no pending directory.
- Trainer stopped by PID right after the snapshot rename; watcher stopped. e01-004105 not yet evaluated.
- Resume command unchanged (rerun the identical e7 command).

### Machine move preparation (2026-12-13, user-authorized)
- Set B DPAPI payloads (5,406) decrypted locally and re-encrypted portably to protected/setb-sealed-v1.bin (AES-256-CBC + HMAC-SHA256; key in .env.protected, git-ignored). Round trip and per-file comparison: 0 mismatches. No content printed; no model reads it.
- Safe prune (user chose): 54.0 GB removed by scripts/prune_plan.py. All 141 traced input files present afterwards; kept checkpoints match their receipts. Remaining: outputs 18.9 GB, datasets 5.1 GB, .model-cache 0.8 GB.
- Code staged for the user's commit (19 files + MOVE.md). Data moves by drive/cloud copy (user choice). See MOVE.md.
- Lean set (user instruction "only keep what's needed"): scripts/lean_plan.py removed a further 16.3 GB; ~10 GB remain. All traced inputs present; e7@4105, e7@2051, e6@14362 match receipts. Recomputed (uncached) frozen replay of e7@2051 on routes-both-v1 after the prune: 87/364, selections identical to the pre-move cache.

## New machine (2026-12-13/14): setup, verification, e7 resumed

- Machine: Intel i7-8550U (4 cores / 8 threads, mobile), 17 GB RAM, Windows 11. Python 3.12.10 (PSF installer, sha 67b5635e…) installed per-user into outputs/setup/python312; `.venv` (locks match exactly) and `outputs/setup/torch-cpu` (torch 2.7.1+cpu) rebuilt. Test suite: 255 passed, 4 skipped.
- Verification: 9/9 checkpoint receipt hashes (e7@4105, e7@2051, e6@14362); 17/17 training-input pins (plan + log); e7 start state = e6@14362; base and tokens stores quick_check ok; e7@2051 frozen replay recomputed uncached: 87/364, all 364 selections identical to the old machine.
- Defect found and corrected before resume: the plan pins `code_sha256` of 7 trainer files; the fresh clone (core.autocrlf=true) checked 5 out as CRLF (old machine: LF), so the resume would have been rejected. Restored the 5 to the committed LF bytes (`git show HEAD:f`); no content diff. Keep them LF while any run uses this plan.
- e7 resumed 2026-12-13 ~23:00 from e01-004105 with the identical command (+ python -u), log `joint-e7-resume.log`. Watcher `watch_curve2.sh` restarted for joint-e7 (curve point + combined-route replay per snapshot, replay single-threaded).

### e7@004105 curve point (open boards, bias 0; `curve-joint-e7-004105.log`)
| snapshot | new-nat/31 | natural/51 | cont-dev/224 | convomem/282 | retained/162 | x-current | x-implicit | x-earlier | x-joint |
|---|---|---|---|---|---|---|---|---|---|
| e6@14362 | 8 | 31 | 176 | 241 | 44 | 33 | 22 | 22 | 1 |
| e7@2051 | 10 | 31 | 175 | 243 | 18 | 34 | 21 | 21 | 2 |
| e7@4105 | 9 | 30 | 163 | 235 | 39 | 34 | 23 | 22 | 3 |

## Finding 2 confirmed: identifying-value slot rows leave rival-free same-service dialogues unlabeled at scale

Measured on `scale-fit-both.json` (streamed; scratch script `f2_unlabeled.py`):
- 379 `scale_sgd_slot` rows (~1,100 routed originals each). Same-service SGD originals: 45,629 certified negatives vs 29,714 unlabeled (78/row, 39%); other-service SGD 200,192 vs 45,139 (18%).
- Only 29 of these rows are identifying-value requests ("the X request with SLOT V, what …", the retained/harder pattern). In those 29: same-service SGD 5,732 negatives vs **5,842 unlabeled (201/row, 50%)**; other-service 10,005 vs 4,440. So the binder gets no signal on exactly the rival-candidate dialogues — and only on 29 rows (×2 emphasis) out of 34,945 views.
- Most of the other 350 slot rows are in-dialogue continuations ("Yes, this is perfect" → the system's last offer) or self-contained requests.
- Roster check (`roster()` as in scale plan): sgd_slot rows = 1,429 identifying-value (all with 2 dialogues: primary + comparison) + 2,071 other, but the identifying-value rows come from only **89 families**; the scale plan takes one row per family, hence 36 idv episodes (29 survive routing).
- Mechanism: `requirement_scale_supervision.build` certifies a store original only when salient-disjoint from request+evidence; same-domain dialogues share words (flight, departure, city names), so they stay unlabeled.

Correction 1 (implemented, no pinned file touched): `requirement_scale_slot_scope.py` extends the certifier's existing second-conversation rule (`slot_exclusions`) to every routed published SGD dialogue of an identifying-value scale row: certified only if no quoted-field value of the primary dialogue occurs literally in any of its turns, no canonical value of those fields (under any of its services) equals the primary's, and every routed original reproduces the published utterance. Everything else stays unlabeled; labels only grow; assertion against positives. Output `scale-fit-both-v2.json` + receipt.

Correction 2 (planned, needs capture): more identifying-value episodes at scale (several rows per family / additional families), routed under `both`.

## Finding 1: board v2 (rival-aware waves) implemented

- Base fullscale store is Topical-only (25,011) + 2 profile fixtures, so rivals come only from other dev cases in the same wave (the earlier check was complete).
- Conservative rival rule (`requirement_binding_fullscale.rival_conflicts`): the quoted identifying value occurs literally in any turn of another case's SGD dialogue (outside the request's own gold dialogues). 94 identifying cases, 89 in ≥1 conflict, 526 pairs.
- `waves(cases, policy)`: `v1` unchanged (9 waves, identical sizes); `rival` keeps conflicting cases apart: 10 waves [214, 38, 31, 31, 19, 13, 10, 5, 2, 1], zero co-located rivals (asserted). CLI `--waves rival` on `routes` and `run`.
- Next: capture `routes --routing both --label v2 --waves rival` (CPU-heavy; scheduled in an exclusive window), then replay baselines on v2.

### e7 resource snapshot on the new machine (2026-12-14 ~01:45; analysis stopped at the user's request)
- Trainer PID 20796 started 23:58; actively computing at ~3.6 cores (216 CPU-s per 60 s). Private 10.2 GB, resident 1.4–3.7 GB; page-ins ~105/s, disk reads ~0.4 MB/s, 7.3 GB RAM free: no thrashing.
- CPU at ~82% of its 1.8 GHz base (≈1.47 GHz), "% Performance Limit" 89, AC power, 100% charge: power/thermal-limited. Watcher replay (1 thread) competes on the same 4 physical cores.
- No in-loop progress output: exact views/throughput come from snapshot receipts (seen, updates, training_seconds).

### Prepared for the next exclusive window
- `scale-fit-v2.json` (unchanged-route rehearsal, same certificate): 13 rows, +2,344 negatives (sha 4361f38b…).
- `scalefit/plan-idv.json`: 245 identifying-value episodes from 50 families (skipped: 509 touching development, 49 colliding with the store, 17 already sampled), 7 waves.
- `window_v2.sh`: capture plan-idv (both, 2 workers) + dev routes board v2 (both, rival waves), then build `scale-fit-idv` and certify to `scale-fit-idv-v2`.
- Tests added: `tests/test_fullscale_rival_waves.py` (2), `tests/test_scale_slot_scope.py` (2, torch env) — all pass.

### e7@006156 snapshot; e7 stopped at the boundary for the capture window (2026-12-14 01:52)
- Receipt: seen 6,156, updates 9,030, training_seconds 22,303.8, peak 8.99 GB; hashes verified; no pending directory.
- Segment 4105→6156 on this machine: 2,051 views in 6,787.9 s training time (3.31 s/view; 253 updates, 26.8 s/update), with the single-thread watcher replay running alongside. Old machine first segment: 2.93 s/view.
- e7 stopped by PID right after the snapshot (receipt printed after save). Rerunning the e7 command would resume from e01-006156.

### e7@004105 combined-route replay (v1 routes; `frozenboth-joint-e7-004105.log`)
- 76/364 exact (e7@2051: 87), complete 182, store surplus 4,680 (2,976): retained 3,278 and harder 1,041 surplus. Oscillation between snapshots, as in e6.

### Capture window results (exclusive; 01:55–03:22)
- plan-idv captured (both): 245 episodes; build kept 171 (74 route-missed evidence dropped). `scale-fit-idv.json` sha 7c2130cd…; certified → `scale-fit-idv-v2.json` sha a29d838a… (+47,998 negatives in all 171 rows; 7,586 same-domain and 10,884 other-domain dialogues certified; 2,487 literal and 316 canonical rivals kept unlabeled; 789 text-differs kept). Equivalence check: only verified_unnecessary grew.
- Board v2 dev routes `fullscale/routes-both-v2.jsonl` (rival waves, 10 waves, 728 records): routable 359/364 (natural 50, new-natural 31, harder 42, retained 60, convomem 56, cont 60, cont2 60); avg routed 1,028 (characters); integrity checks (duplicates, future/request originals) clean.
- Watcher stop by taskkill was refused by the permission classifier; the watcher keeps running (single-thread v1 evaluation of e01-006156).

### Snapshot weight averaging (experiment; `requirement_binding_average.py`)
- Motivation: large snapshot-to-snapshot oscillation (e6 frozen exact 42→84→73; e7 87→76; retained curve 44/18/39). Uniform average of adapted layers + head of snapshots of one run (same plan), optimizer of the latest kept so it can seed training. No architecture, data or objective change.
- `joint-e7/avg-002051-006156` = mean(e7@2051, @4105, @6156); receipt lists sources and hashes; exported with the trainer's `export()`.
- Queued: v2 replays of e7@6156, @2051, @4105, e6@14362, then the average (v2 replay + curve point). e8 start checkpoint chosen from these (open boards + board v2 full-scale replay), never from protected populations.

### 2026-12-14 board-v2 frozen replays (routes-both-v2, 359/364 routable, raw selection, characters arm)

| checkpoint | exact | complete | selected | store surplus | caseOther | goldConv surplus |
|---|---|---|---|---|---|---|
| e6@14362 | 70 | 184 | 2,808 | 2,390 | 52 | 97 |
| e7@2051 | 87 | 157 | 1,251 | 941 | 20 | 117 |
| e7@4105 | 78 | 191 | 2,558 | 2,123 | 54 | 111 |
| e7@6156 | 89 | 217 | 3,588 | 3,080 | 56 | 145 |

Per board exact (nat/new/harder/retained/convomem/cont/cont2): e6 21/2/4/1/13/13/16; e7@2051 26/6/5/0/14/12/24; e7@4105 24/3/4/1/15/17/14; e7@6156 20/5/4/0/13/23/24.
e7@6156 v1 replay: 88/364, complete 208, store surplus 6,973 (retained 5,364). Curve e7@6156: new-nat 10, natural 30, cont 173, convomem 238, retained 38; xdev 34/24/28/2.
Reading: completeness rises with training (157 -> 217) but store surplus rises with it (941 -> 3,080); retained is the surplus sink on every checkpoint (exact 0-1/60). Exact counts across e7 snapshots are within noise of each other (87/78/89). The corrected scale supervision (v2 negatives for same-service unlabeled originals) targets exactly this surplus.

### 2026-12-14 averaged checkpoint evaluated; e8 start chosen

avg-002051-006156 (uniform average of e7@2051, @4105, @6156) on board v2: 95/359 exact (best of all checkpoints), complete 214, selected 2,661, store surplus 2,190 (vs 3,080 for e7@6156), caseOther 47, goldConv 128. Per board: nat 24, new 5, harder 5, retained 0, convomem 14, cont 22, cont2 25.
Curve: new-nat 13, natural 32, cont 176, convomem 247, retained 36 (best or tied-best on the first four); xdev 34/24/25/2.
Decision: e8 starts from joint-e7/avg-002051-006156 (open boards + board-v2 replay only; no protected population consulted). e8 = e7 recipe with scale-fit/scale-fit-both replaced by their v2 corrections and scale-fit-idv-v2 added (emphasis 2), 3 threads, log joint-e8.log.
- e8 launched 2026-12-14 08:40 in terminal tab c3 (PID 23072), log `joint-e8.log`, plan `joint-e8/plan.json` (start state 60fedae9…, threads 3, answering_calls 0). Old e7 watcher stopped; new watcher `watch_curve3.sh` (curve point + board-v2 replay `frozenv2-joint-e8-NNNNNN.log`, replay single-threaded) runs for joint-e8.

### e8@2049 (snapshot 10:24; seen 2,049, updates 9,283, 6,139 s, 3.0 s/view, peak 9.09 GB, answering_calls 0)

Board-v2 replay: **103/359 exact** (avg start 95), complete 200 (214), selected 1,272 (2,661), store surplus 902 (2,190), caseOther 30 (47), goldConv 91 (128).
Per board exact: nat 25, new 3, harder 5, retained 0, convomem 14, cont 26, cont2 30. Complete: retained 12 (was 29), harder 7 (was 12); others flat or up (cont 42, cont2 45).
Curve: new-nat 12, natural 33, cont 178, convomem 242, retained 29; xdev 37/23/20/2.
Reading: the v2 negatives cut store surplus by 59% and lift exact; the cost is recall on slot boards (retained and harder complete fall). Watching whether later snapshots recover recall; if retained/harder completeness keeps falling, the next correction targets missed slot originals, not more negatives.

#### Diagnosis: e8@2049 completeness loss on slot boards (scratch `recall_drop.py`, avg start vs e8@2049, frozen board-v2 caches; evaluator labels used for diagnosis only)
- retained+harder: 23 cases lost completeness, 1 gained. The missed originals are all user turns of the gold SGD dialogue itself (no store originals).
- Most often the missed turn does not repeat the request's identifying value. Example: the request "flight with departure date 4th of this month … final destination"; the missed turn is "I'm headed to Chicago". Sometimes even the identifying turn is dropped ("Nairobi is the departure city").
- Selection sizes collapsed: e.g. 71 -> 19, 54 -> 10, 5 -> 0. The model now suppresses same-service slot turns broadly, including the right dialogue's.
- Cause (hypothesis): the v2 rows add ~280 certified same-service negatives per identifying-value row against ~2-3 positives. The model learns "same-service slot turn = unnecessary" faster than "turn of the dialogue that the identifying value picks out = necessary".
- Next: check e8@4098. If completeness on these boards does not recover, correct the balance in the data (positives for the gold dialogue's non-identifying slot turns are already labelled; the fix is in sampling or emphasis, not in new labels), and verify on the open boards.

### e8@4098 (seen 4,098, updates 9,536)
Board-v2 replay: **116/359 exact** (e8@2049 103; avg start 95), complete 179 (200; 214), selected 1,346, store surplus 1,028, caseOther 24, goldConv 62.
Per board exact: nat 30, new 10, harder 5, retained 0, convomem 16, cont 25, cont2 30. Complete: nat 39, new 19, harder 6, retained 16, convomem 26 (was 33), cont 34 (42), cont2 39 (45).
Curve: new-nat 10, natural 32, cont 168, convomem 246, retained 32; xdev 36/18/18/2 (earlier-implicit 23 -> 18, earlier-scoped 20 -> 18).
Reading: exact keeps rising, from surplus removal on natural/new-natural; completeness keeps falling on convomem and continuation, and cross-conversation earlier recall falls. Retained completeness partly recovered (12 -> 16) but retained exact stays 0. e8@6148 scoring next; the recall loss is the item to correct.

### e8@6148 (seen 6,148, updates 9,790)
Board-v2 replay: 103/359 exact (e8@4098 116), complete 202 (179), selected 2,706, store surplus 2,286 (1,028), caseOther 37, goldConv 95.
Per board exact: nat 25, new 9, harder 4, retained 1, convomem 14, cont 26, cont2 24. Retained complete 37 (16) but retained store surplus 1,646 (775).
Curve: new-nat 11, natural 33, cont 177, convomem 251, retained 45; xdev 41/22/19/2.
Reading: e8 oscillates between a precision regime (4098) and a recall regime (6148), as e7 did (2051/4105/6156). The snapshot exact count is unstable (103/116/103).
Checkpoint-instability correction (no retraining, no new data): uniform weight average `joint-e8/avg-002049-008198` of e8@2049/4098/6148/8198 (state add76923…, graph fbd4f6bf…, head 41547812…). It is queued for a board-v2 replay and a curve point after the watcher finishes e8@8198.
e8@8198 landed 19:2x (seen 8,198, updates 10,043, 31,131 s).

### e8@8198 (seen 8,198, updates 10,043)
Board-v2 replay: **134/359 exact** (best so far), complete 206, selected 1,348, store surplus 951, caseOther 46, goldConv 83.
Per board exact: nat 30, new 10, harder 5, retained 0, convomem 15, cont 33, cont2 41. Retained complete 6.
Curve: new-nat 11, natural 31, cont 178, convomem 241, retained 36; xdev 35/17/13/1. Cross-conversation earlier recall is low (earlier-scoped 13), so 8198 is strong on in-conversation boards but weak on xdev.
e8@10248 curve: new-nat 9, natural 30, cont 172, convomem 246, retained 29; xdev 38/27/21/4 (xdev recovered). Its board-v2 replay and the 4-snapshot average replay are running (single-threaded each). Training at seen 14,352 (00:46 Dec 15).

### e8 average (2049/4098/6148/8198) and e8@10248
- avg-002049-008198, board v2: 122/359 exact, complete 215, store surplus 1,457. Per board exact: nat 28, new 8, harder 4, retained 0, convomem 17, cont 32, cont2 33. Curve: new-nat 12, natural 33, cont 179, convomem 246, retained 37; xdev 38/23/21/1.
- e8@10248, board v2: 121/359 exact, complete 229 (highest), store surplus 2,016.
Reading: the average gives up 12 exact to e8@8198 (134) but keeps cross-conversation earlier recall (21-23 vs 13-17). No single checkpoint is best on both; the candidate set is e8@8198 (in-conversation precision) and the average (balance).

### e8 snapshots 12298-20510 (board v2: exact / complete / store surplus)
12298: 131/217/1,561; 14352: 136/243/2,200; 16407: 135/207/1,400; 18458: 123/267/3,388; **20510: 139/257/2,454** (best exact so far; xdev earlier-implicit 23, earlier-scoped 21).
Status 2026-12-15 15:05: training at 26,658 / 35,287 views (75%), snapshots through 26658; replays of 22558 onward pending.

### 2026-12-15 usefulness of selected context (raw frozen replay, board v2, characters-arm routes; `usefulness_frozen.py`, output `usefulness-e8-020510-022558.txt`)
Measurement: raw model selection before reply closure, assembly and capacity enforcement. Not delivered context, not a live run. Characters = the characters allowance's per-message serialized cost; tokens = the matched-tokens allowance's Qwen count-only meter.
Classes: necessary (closest accepted option); redundant (other accepted option only); supporting; misleading (verified_distractors); related (verified_unnecessary); irrelevant (other conversation under continuation scope); unverified (gold conversation / case's other conversations / store). Unverified content is reported, never counted as verified unnecessary.

| e8@20510 | requests | selected | necessary | not necessary | unneeded chars | unneeded tokens | per-request unneeded originals median / p95 | tokens median / p95 |
|---|---|---|---|---|---|---|---|---|
| complete | 257 | 1,888 | 283 (15.0%) | 1,605 (85.0%) | 81.5% | 82.5% | 0 / 42 | 0 / 3,881 |
| exact | 139 | 124 | 124 (100%) | 0 | 0% | 0% | 0 / 0 | 0 / 0 |
| complete, imperfect | 118 | 1,764 | 159 (9.0%) | 1,605 (91.0%) | 89.8% | 90.4% | 4 / 56 | 506 / 5,263 |
| all 364 | 364 | 3,003 | 359 (12.0%) | 2,644 (88.0%) | 85.9% | 86.4% | 1 / 42 | 122 / 3,844 |

Not-necessary composition, e8@20510 complete-imperfect (originals / chars): verified misleading 20 / 3,796; verified related 25 / 8,033; verified out-of-scope 8 / 2,659; redundant 0; unverified same conversation 59 / 14,748; unverified case-other 27 / 6,508; unverified store 1,466 / 303,113 (91% of originals, 89% of chars).
Concentration: harder (16 requests, 603 unneeded, median 39) and retained (31 requests, 810 unneeded, median 16) carry 88% of the imperfect surplus; continuation boards 1 per request (all verified related or out of scope).
e8@22558 (141 exact): complete 235, selected 1,326, necessary 18.8%, unneeded chars 76.5%, tokens 78.0%; imperfect 94 requests, 89.5% unneeded originals, median 2, p95 50; all 364: 87.3% unneeded originals, 84.7% chars, 85.5% tokens.
Not yet measured: genuine Compression on identical requests and both allowances, and the delivered context after assembly and capacity enforcement. Both need the live full-scale run (`requirement_binding_fullscale run --routing both --waves rival`, which records raw, delivered and Compression per request and arm); the per-request live records from earlier runs were not transferred to this machine (only summaries). It is CPU-heavy, so it runs after e8 completes and the snapshot replays finish, never alongside training.

### 2026-12-15 necessity audit of extra selections, retained + harder, e8@20510 (evaluation-side only; `audit_extras.py`, `classify_extras.py`, records `extras-e8-020510.json`, classes `extras-e8-020510.classes.json`)
The extras are originals the raw frozen selection took beyond the closest accepted option. Evidence comes from the published SGD **dev** annotations of the boards' own dialogues: frames, slot spans, actions and canonical values. The audit reads nothing else and writes no supervision.
Source of the 2,299 extras: another case's dialogue in the wave store 2,145 (same service 1,663 without the identifying value); the identified (gold) dialogue 108; the Topical base store 26; the case's own other dialogues 6; non-SGD 14.
Rules: see the classify_extras.py docstring. The request names one dialogue by an identifying value, so a dialogue that states no literal or canonical value of that field cannot be it (the certifier's established second-conversation rule). Dialogues sharing a value stay undetermined.

| group (originals) | total | dependency candidate | redundant | related unnecessary | misleading (verified) | misleading candidate | irrelevant | undetermined |
|---|---|---|---|---|---|---|---|---|
| complete-imperfect, all | 1,413 | 3 | 13 | 561 | 20 | 489 | 233 | 94 |
| harder complete-imperfect | 603 | 0 | 2 | 248 | 19 | 259 | 33 | 42 |
| retained complete-imperfect | 810 | 3 | 11 | 313 | 1 | 230 | 200 | 52 |
| incomplete, all | 886 | 2 | 8 | 306 | 10 | 257 | 190 | 113 |

Manual semantic audit: samples of 8 per class read in full. Rules held. Some undetermined items are clearly irrelevant (e.g. a flight turn "March 14th" for a restaurant "14th" request) but stay undetermined. Undetermined-other items are movie-preference turns from non-SGD cases.
Findings:
- No evidence of material necessary evidence missing from the annotations: 3 dependency candidates of 1,413 (assistant prompts before elliptical replies such as "Destination city?" -> "Nairobi."). Valid alternatives: none found.
- 35% of extras (489) are misleading candidates: user turns of *other* bookings, stating a conflicting value for exactly the asked field ("I'm headed to New York" when the asked destination is Chicago). Inside the identified dialogue, superseded or second-request values are also selected ("I want to return on March 4th" vs final March 9th).
- 40% are same-service turns of other dialogues that carry no asked value; 16% are other-domain turns (restaurant turns for a flight request).
- Conclusion: the surplus is a failure to tie the request's identifying value to one dialogue. The model selects by service and field ("turns stating a destination city in a flight dialogue") instead of by the dialogue the value identifies.

### 2026-12-15 root-cause probes for retained/harder (controlled; `binding_probe.py`, evaluation-side)
Design: a retained request identifies its SGD dialogue G by value V of field F. Rival R = another retained request's same-service dialogue that states no literal or canonical F value equal to V, but states its own value W. Conditions:
- gold_only: G alone;
- pair: R then G in one history;
- swapped: the same pair, with V replaced by W in the question, so R becomes the identified dialogue.

| checkpoint | gold-only exact / complete (60) | pair exact | pair selects R | R / G originals selected (pair) | swapped: moves wholly to R | swapped: still selects G |
|---|---|---|---|---|---|---|
| e6@14362 | 15 / 28 | 0 | 54 | 213 / 147 | 3 | 57 |
| e7 avg | 15 / 34 | 2 | 47 | 151 / 184 | 7 | 53 |
| e8@18458 | 9 / 21 | 0 | 53 | 177 / 151 | 5 | 55 |
| e8@20510 | 13 / 23 | 1 | 42 | 199 / 158 | 12 | 48 |
| e8@22558 | 13 / 27 | 2 | 41 | 154 / 166 | 8 | 52 |
| e8@30759 | 11 / 29 | 1 | 51 | 213 / 184 | 3 | 57 |
| e8@20510 on 120 **fitting** rows (train split, own dialogues) | 35 / 62 (of 120) | 19 | 63 | 118 / 227 | 24 | 96 |

Causes, established by these comparisons and the necessity audit:
1. **Inability to distinguish similar conversations / associate the identifying value with later turns: confirmed, primary.** One same-service rival drops exact from 9-15 to 0-2 of 60. Swapping the value moves the selection wholly in only 3-12 of 60. No checkpoint from e6 to e8 improves this. In the store, 72% of the extras are same-service turns of other dialogues.
2. **Not only generalization:** the same failure appears on fitting rows (16% pair exact; 20% move on swap).
3. **Inadequate supervision for this distinction: confirmed.** The verified fitting cohort holds 798 groups where two rows share one two-dialogue history and template and differ only in the identifying value. None of the 4,606 existing comparisons links them (types: changed requirement 2,057, new intent 1,547, changed history 835, changed time 136, changed speaker 31). Scale rows give the same contrast only through hundreds of certified negatives per row, which cut surplus and cost recall (e8@2049 diagnosis).
4. **Within-dialogue multi-message selection is also weak:** gold-only (no rival) completeness is only 21-34 of 60 on dev and 62 of 120 on fitting rows. The non-identifying field turns are missed ("I'm headed to Chicago").
5. **Objective instability:** exact swings by ±15 between consecutive e8 snapshots, but the probe metrics stay flat across 30k views. The oscillation is a surplus/recall trade that sits on top of a distinction the model has not learned. It is not the cause.
6. **Incorrect negatives:** none found. The v2 certifier asserts no positive overlap; spot audits are correct.
7. **Representation limits:** not established. The head can relate originals only through one pooled fact vector per requirement, plus within-window encoder attention (512-token windows). It is untested whether a targeted contrast can teach the binding. This is the next experiment; any architecture change would need the owner's approval.

### Correction 3: matched value-swap comparisons (`research/context_development/requirement_value_swap.py`, test `tests/test_value_swap.py` 2 passed)
`value-swap-fit.json` (sha 6de8c3cb…, receipt `value-swap-fit-receipt.json`): 653 comparisons, 1,306 endpoint copies (Flights_1 333, Restaurants_1 200, Movies_1 119, Events_2 1 groups x2).
- Built only from the verified train-split cohort `counterfactual-necessity-v2/fit.json` (sha pinned); no new labels.
- Each pair: identical two-dialogue history, identical template, different identifying value. became_necessary = the right endpoint's evidence; became_unnecessary = the left's.
- Kept only if, for both endpoints, the certifier's rule proves the rival dialogue states no literal or canonical identifying value (145 pairs dropped).
- No certified exclusions added (avoids the bulk-negative imbalance); existing verified distractors 2,712 carried.
- The trainer audits each comparison (same family, verified label change).
Spot check of 3 random pairs: correct.
Planned experiment: after e8 completes and its checkpoint is chosen, continue from it with the e8 recipe plus value-swap-fit (emphasis 3 on the endpoints). Probe each snapshot with `binding_probe.py`; e8's flat probe trajectory over 30k views is the control. Stop early if the probe does not move after ~8k views. Board-v2 replays and curve points as usual.

## e8 finished (2026-12-15 22:56)
- e8 final `joint-e8/e01`: 35,287 views, 13,411 updates, 137,662 s, peak 9.36 GB, answering_calls 0. Receipt hashes verified against files (state 241d7e87…, graph c37a6e93…, head 20fc6098…). Snapshots kept: 2049…34862 every ~2,050 views, plus avg-002049-008198.
- Board-v2 replays: e8@24610 exact 144 / complete 253 / store surplus 2,400 (retained 0/60, harder 4/42); e8@26658 135 / 234 / 2,464 (retained 1, harder 5).
- Thread determinism (`thread_check.py`, e8@26658, 40 board-v2 requests spread over boards): scores at 1 and 4 ONNX threads identical (max |diff| 0), 40/40 identical selections. Training is finished, so the remaining replays (28711, 30759, 32812, 34862, final) run sequentially at FROZEN_THREADS=4; the results are comparable with the earlier single-thread replays.
- watch_curve3.sh lists snapshots only as `e01-[0-9]*` and evaluates the list taken at the start of each pass, so it stopped after 26658 once e01 appeared; the remaining snapshots are run by a separate sequential loop (logs `curve-joint-e8-N.log`, `frozenv2-joint-e8-N.log`, final = `final`).

## Machine crash (2026-12-15, after 23:26) — recovery check 2026-12-16 00:20
- Interrupted: the e8@28711 board-v2 replay (empty log, no frozen json); its curve point had completed (margins, xdev complete and valid). No training was running.
- Verified after restart: all 19 e8 checkpoints and the e7 average match their receipt hashes (state, graph, head); every JSON under natural-v1 and the e8 checkpoints parses; value-swap-fit.json sha 6de8c3cb… matches; the 7 pinned code files match the e8 plan code_sha256 (5 LF, 2 CRLF as required); git status unchanged; both environments import.
- Removed the empty frozenv2-joint-e8-028711.log and resumed the sequential replay loop (28711 → final, FROZEN_THREADS=4).
- e8@28711 curve point: xdev current-scoped 33/65 exact (46 complete), earlier-implicit 23 (32), earlier-scoped 19 (33), joint 2/32 (4).

## Second crash (2026-12-16 00:48) and cause
- Windows System log: both crashes are unclean power-offs (Kernel-Power 41 + EventLog 6008 at 23:50:30 and 00:48:14; no BugCheck/WHEA record). Each came ~25 min into the e8@28711 replay at FROZEN_THREADS=4 (started 23:26 and 00:21). Training at 3 threads (+1 replay thread) ran for days without a crash, and the 17-min 4-thread determinism check completed. Likely sustained-load power/thermal instability; not proven. Replays revert to FROZEN_THREADS=1 (known stable; results identical per the determinism check).
- Removed my empty frozenv2-joint-e8-028711.log again. Still pending: board-v2 replays of e8@28711 (curve done), 30759, 32812, 34862, final (curve + replay each).
- Work handed to another agent from here; its change log is `HANDBACK.md` in this folder.


### 2026-12-16 02:01:15 +04:00 — Codex takeover after second crash
No Python jobs at takeover. Rechecking receipts and both base databases before single-thread serial replays. See HANDBACK.md for the running log.

### 2026-12-16T02:03:41+04:00 ? recovery verified
- Created D/e8_recover.py. From root ran .\.venv\Scripts\python.exe -X utf8 -B outputs/requirement-binding/natural-v1/e8_recover.py | Select-Object -Last 5. Serial read-only. Passed 60/60 state, graph and head hashes (19 e8 receipts and e7 average), 7/7 pinned source hashes, swap receipt, 364 unique IDs ? 2 arms and PRAGMA quick_check on both databases. No remaining 028711 interrupted log or cache. Its complete existing curve ends in xdev_joint 2 exact / 4 complete of 32. No deletion required.
- SHA256 value-swap-fit.json 6de8c3cbf453f014d930e22d82fc93aee1750b75b81079748baef274133d6705, fullscale/routes-both-v2.jsonl 8dbc9ade425c22c0447dc8c0a7a145d141fc2b9c749eb188ce3122f123c68c16, base.sqlite3 135ae76f7afaf53c0f30fe42a2e221d56c30230710e53ee9b31aef1c6fcefa19, base.tokens.sqlite3 ba51ea38df60d3eaf0139f77a944d2943e43fb5d42eb7278ddf8dcb5d129b8fd.
- Next: add checkpointing to the evaluation scratch script, preserving raw scoring. Git Bash path is C:\Program Files\Git\bin\bash.exe.

### 2026-12-16T02:04:42+04:00 ? Serial queue started
- .\.venv\Scripts\python.exe -X utf8 -B -u outputs/requirement-binding/natural-v1/e8_serial.py (PID 12292). FROZEN_THREADS=1 and OMP, OpenBLAS, MKL thread limits 1. Curve uses existing 3-thread ONNX settings. No inference or route changes. Replay scratch script now commits a validated per-request prefix and publishes the complete cache atomically. Prefixed input hashes include routes, model, head, base, cases and code. Successful publication removes the temporary prefix. Logs published only after validation.
- SHA256 fullscale_frozen.py 7c555e75cd82b1d3188b03496609154460e930dd3daf5b0a6fa78a8ae36b2759, e8_serial.py 2a6a63d1bd827972404c284608d3b3cbe34fe49182cfed834cf7cbc57cbfb122, e8_recover.py afe956fc7e0d4ebfc8d8c1a129a26bc60b2f79835bac307753703bab9f2dac4e

### 2026-12-16T02:04:42+04:00 ? frozenv2 e8 028711 launched
- C:\Users\madha\Desktop\Projects\InfiniteMem\.venv\Scripts\python.exe -X utf8 -B outputs\requirement-binding\natural-v1\fullscale_frozen.py outputs\requirement-binding\natural-v1\fullscale\routes-both-v2.jsonl outputs\requirement-binding\natural-v1\joint-e8\e01-028711 > outputs\requirement-binding\natural-v1\frozenv2-joint-e8-028711.log.part 2>&1. PID 13044, ONNX threads 1. On success rename to frozenv2-joint-e8-028711.log.

### 2026-12-16T02:06:14+04:00 - 028711 progress and scoring review
- Queue in shell session 86486, venv supervisor launcher 10588 -> Python 12292 -> venv replay launcher 13044 -> worker 19020. Get-Process -Id 10588,12292,13044,19020 | Select-Object Id,CPU,StartTime. 5/364 complete at check in outputs\requirement-binding\natural-v1\joint-e8\e01-028711\frozen-routes-both-v2.resume. No second CPU job.
- Read existing frozenv2-joint-e8-*.log TOTAL rows and curve-joint-e8-*.log xdev rows. Example 024610: 144 exact, 253 complete, 2400 store + 63 other case + 106 gold-conversation surplus of 2920 selected. Use denominator 364 for overall, 359 routable only. No decision before remaining results.
- Inspection found usefulness_live.py treats supporting content as verified unnecessary, counts refusals as correct empty, loses source order in sets, measures characters with an extra comma and omits paired exact. Correct evaluator only. Keep genuine Compression and all routing unchanged.

### 2026-12-16T02:07:46+04:00 - Delivered-context evaluator revised
- D/usefulness_live.py SHA256 92e62793e53764f98691ec97d59edb3547922b705bd458aaf034095791d03ca1 -> b2179b3d0cd504928fbe13e8306d8418c023475df764714d361d45f90b60087a. Static compile passed. No inference change. Allowance-specific paired exact and complete, messages/chars/tokens with median/p95, status-based empty accuracy excluding failures, separate losses for refusals vs packing, live latency and peak. Character and token contributions use fully serialized count minus empty prompt, preserve delivery order, separate marginal costs by group. Treat unresolved support and alternative extras as unverified. Explicit no_history_needed with only empty accepted and explicit continuation scope are evidence, otherwise only annotation-backed exclusions count as verified unnecessary. No prepack evidence trace for Compression, report unavailable. Added --partial for early records and --xdev for separate board.
- Next test accounting on constructed edge cases and later first live rows. No live results yet. Serial job unchanged.

### 2026-12-16T02:08:23+04:00 - Initial evaluator checks
- Used .\.venv\Scripts\python.exe -X utf8 -B - via stdin, capped BLAS/OMP at 1, constructed two equivalent accepted options and simulated deliveries from board_cases(['natural'])[0]. Count-only capacity 8064. Passed both arms, alternative, verified distractor, unknown surplus, refusal and empty checks. No inference. Saved expanded checks in D/usefulness_smoke.py SHA256 e1348791e0a3af402acbe59384b57d15822dbceaa7202707486e22360265c40a including packing loss and support. These are fixtures, not live scores.

### 2026-12-16T02:08:43+04:00 - Expanded evaluator smoke checks passed
- OMP_NUM_THREADS=MKL_NUM_THREADS=OPENBLAS_NUM_THREADS=1 .\.venv\Scripts\python.exe -X utf8 -B outputs/requirement-binding/natural-v1/usefulness_smoke.py passed including the additive cost, packing-vs-refusal loss and support checks. Test again on genuine early records with --partial. No claims from simulated deliveries. 028711 saved 16/364 from outputs\requirement-binding\natural-v1\joint-e8\e01-028711\frozen-routes-both-v2.resume.
- Decision before late results: use all 364 as the board denominator, examine retention of complete cases, surplus from all sources (not a negative label), xdev exact and completeness especially earlier and joint, and paired value-swap probe behavior together. A checkpoint gaining exact through lost evidence is not an automatic winner. Compare e7 average as training-start reference. Report routed subset separately. Do not tune routing or thresholds.
- Future f1 command (PowerShell from repo root, set $D='outputs/requirement-binding/natural-v1' and $CKPT to selected path, keep terminal and append log). Use a new directory only. Confirm pins again first. The purpose is to test matched identifying-value comparisons with no added bulk exclusions. Keep controls and failed checkpoints.
```
outputs\setup\torch-cpu\Scripts\python.exe -X utf8 -B -u $D/run_module.py research.context_development.requirement_binding_joint_training $D/joint-f1 --threads 3 --template-cap 1500 --sgd-cap 3500 --natural $D/continuation-fit2.json --natural $D/natural-requests-fit.json --natural $D/xconv-fit2.json --natural $D/xconv-fit2-elsewhere.json --natural $D/scale-fit-v2.json --natural $D/scale-fit-both-v2.json --natural $D/scale-fit-idv-v2.json --natural $D/value-swap-fit.json --emphasis natural-requests-fit=3 --emphasis xconv-fit2-elsewhere=3 --emphasis scale-fit-both-v2=2 --emphasis scale-fit-idv-v2=2 --emphasis value-swap-fit=3 --certified $D/certified-exclusions.json --start $CKPT --exactness 0.5 --exactness-negative-only --conversation-relation >> $D/joint-f1.log 2>&1
```
- Only run this after live comparison. Probe all snapshots, curve and board-v2 replay serially. If no improvement over e8 flat control near 8k, stop only owned training PID at snapshot and record. Next controlled diagnosis should isolate value change vs order, availability of non-identifying originals and multi-message dependence. No architecture change or additional teacher. No commit, checkout, reset, restore, push, protected data, production, OS or dependency changes.

### 2026-12-16T02:33:02+04:00 - 028711 passed the prior power-off interval
- Get-Process python* | Select-Object Id,CPU,StartTime,WorkingSet64 and (Get-Content -Raw outputs\requirement-binding\natural-v1\joint-e8\e01-028711\frozen-routes-both-v2.resume | ConvertFrom-Json).rows.Count. PID 19020 accrued 1666 CPU seconds in 1693 wall seconds (one thread). 120/364 saved. No diagnosis of the original shutdown cause from this check. Continue serially.

### 2026-12-16T10:43:44+04:00 - Overnight interruption, owner requests recovery
- Old session 86486 and all its PIDs ended. No Python running on return (Get-Process python*). git status --short --branch unchanged from takeover. Get-WinEvent -FilterHashtable @{LogName='System';Id=41,1074,6005,6006,6008,1001,42,107;StartTime=[datetime]'2026-12-16T02:00:00'} plus XML EventData on both 41 events and System levels 1-3. Kernel-Power 41 at 03:01:41 with BugcheckCode 30 decimal (0x1E), SleepInProgress 0. volmgr 161 at 03:01:35 reports dump creation failed. The second 41 at 10:36:24 reports BugcheckCode 0, SleepInProgress 5. No WHEA boot errors, no power button timestamps. EventLog 6008 lists 02:48:59 and 10:06:48. The first timestamp predates the last saved resume file write (03:01:05), so do not use it to infer the exact failure instant. No evidence of a second replay after the first reboot. Cause unresolved.
- Get-FileHash SHA256 matches prior e8_serial.py, e8_recover.py and fullscale_frozen.py. Prefix joint-e8/e01-028711/frozen-routes-both-v2.resume readable with 244/364 cases, SHA256 364351b95dcd1c551e3107cb235f8653affae47c0f4c29f23bec32fb2df80bde. Only interrupted log frozenv2-joint-e8-028711.log.part is 0 bytes. Recheck all hashes, both SQLite stores and route prefix, then remove empty log and resume with one thread.

### 2026-12-16T10:44:20+04:00 - Post-crash verification and cleanup passed
- .\.venv\Scripts\python.exe -X utf8 -B - via stdin using e8_recover.check() and prefix checks. All 20 receipts (60 hashes), 7 e8 code pins, swap file, 728 route keys, SQLite PRAGMA quick_check on both base stores passed. Swap, routes, base.sqlite3 and base.tokens.sqlite3 SHA256 all match the 02:03 handback values. Prefix: 244 unique ordered case IDs and matching board and routed selections without duplicates. All six 028711 curve caches parse with expected counts 31/51/224/282/162/227. No final frozen cache. Deleted only the verified zero-byte D/frozenv2-joint-e8-028711.log.part via Path.unlink(). Preserve prefix, full input key validated again in replay before inference.

### 2026-12-16T10:44:25+04:00 ? Serial queue started
- .\.venv\Scripts\python.exe -X utf8 -B -u outputs/requirement-binding/natural-v1/e8_serial.py (PID 3932). FROZEN_THREADS=1 and OMP, OpenBLAS, MKL thread limits 1. Curve uses existing 3-thread ONNX settings. No inference or route changes. Replay scratch script now commits a validated per-request prefix and publishes the complete cache atomically. Prefixed input hashes include routes, model, head, base, cases and code. Successful publication removes the temporary prefix. Logs published only after validation.
- SHA256 fullscale_frozen.py 7c555e75cd82b1d3188b03496609154460e930dd3daf5b0a6fa78a8ae36b2759, e8_serial.py 2a6a63d1bd827972404c284608d3b3cbe34fe49182cfed834cf7cbc57cbfb122, e8_recover.py afe956fc7e0d4ebfc8d8c1a129a26bc60b2f79835bac307753703bab9f2dac4e

### 2026-12-16T10:44:25+04:00 ? frozenv2 e8 028711 launched
- C:\Users\madha\Desktop\Projects\InfiniteMem\.venv\Scripts\python.exe -X utf8 -B outputs\requirement-binding\natural-v1\fullscale_frozen.py outputs\requirement-binding\natural-v1\fullscale\routes-both-v2.jsonl outputs\requirement-binding\natural-v1\joint-e8\e01-028711 > outputs\requirement-binding\natural-v1\frozenv2-joint-e8-028711.log.part 2>&1. PID 15840, ONNX threads 1. On success rename to frozenv2-joint-e8-028711.log.

### 2026-12-16T10:45:07+04:00 - Replay resumption verified
- Codex shell session 59494. Get-Process python* | Select-Object Id,CPU,StartTime,WorkingSet64: queue PID 3932, launcher 15840, active ONNX worker 20456, additional venv launcher 13456. The full input digest check inside fullscale_frozen.py passed. Read outputs\requirement-binding\natural-v1\joint-e8\e01-028711\frozen-routes-both-v2.resume with Python json.loads, SHA256 of json.dumps with rows sliced to [:244] matches the pre-restart file exactly. Progress advanced from 244 to 245/364, hence no restart from zero. Empty .log.part until completion is expected. Existing serial queue continues. No system settings changed.

### 2026-12-16T11:13:00+04:00 ? frozenv2 e8 028711 complete
- frozenv2-joint-e8-028711.log SHA256 7640d84297590d4a53fb3fe6d8de8af0c192877ad2d6ac9dfbedfb422a178c94. Raw development measurements only.
- joint-e8\e01-028711\frozen-routes-both-v2.json SHA256 fb88d5e89e1915cd1c34efbf59cb7763e8e8d36c5b3c8c45ce92e3d994c7d87e

```
outputs\requirement-binding\natural-v1\joint-e8\e01-028711
board                           n     routable        exact          exR     complete     selected     surStore surCaseOther  surGoldConv
natural                        51           50           26           26           42          182          120            0           17
new-natural                    31           31           10           10           24          167          127           11            9
harder                         42           42            4            4           27         1941         1733           98           57
retained                       60           60            1            1           50         3030         2775            0          114
convomem-dev                   60           56           17           17           41          267          222            1            7
continuation-dev               60           60           37           37           50           83           19            6            7
continuation-dev2              60           60           39           39           50           64            3            3            8
TOTAL                         364          359          134          134          284         5734         4999          119          219
```

### 2026-12-16T11:13:00+04:00 ? curve e8 030759 launched
- "C:\Program Files\Git\bin\bash.exe" -eo pipefail outputs/requirement-binding/natural-v1/curve_point.sh outputs/requirement-binding/natural-v1/joint-e8/e01-030759 > outputs\requirement-binding\natural-v1\curve-joint-e8-030759.log.part 2>&1. PID 14628, ONNX threads 3. On success rename to curve-joint-e8-030759.log.

### 2026-12-16T11:13:00+04:00 ? Queue halted
- RuntimeError('curve e8 030759 rc=3221225794, inspect outputs\\requirement-binding\\natural-v1\\curve-joint-e8-030759.log.part'). Inspect last launch and any .part log before retrying.

### 2026-12-16T11:15:51+04:00 - Windows curve launcher correction
- Earlier queue exited after 028711 was published correctly (134 exact/284 complete out of 364, 4999 store + 119 other + 219 same-dialogue surplus, frozenv2-joint-e8-028711.log). Git Bash failed before starting 030759 with Win32 error 5 creating its signal pipe. No 030759 curve files created. Removed the 134-byte failed launch log only. In e8_serial.py SHA256 25be1c404dacc9557c5713d6e8c3485c2e8c7a14520732ad2bbcdaefbaa74381, use sys.executable -X utf8 -B to call capture_margins.py CKPT new-natural natural continuation-dev convomem-dev retained, margin_sweep.py with same args selecting fields 1,2,9,penultimate exactly as in curve_point.sh, then xdev_selection.py CKPT. Existing settings retained, no new dependencies. Test against cached 028711 before continuing.

### 2026-12-16T11:15:55+04:00 - Direct curve parity passed
- C:\Users\madha\Desktop\Projects\InfiniteMem\.venv\Scripts\python.exe -X utf8 -B outputs\requirement-binding\natural-v1\e8_serial.py --curve outputs\requirement-binding\natural-v1\joint-e8\e01-028711 on the existing caches matched every line of curve-joint-e8-028711.log after newline normalization (12 lines). No new inference or change to the cached data.

### 2026-12-16T11:16:00+04:00 - Serial queue started
- .\.venv\Scripts\python.exe -X utf8 -B -u outputs/requirement-binding/natural-v1/e8_serial.py (PID 12440). FROZEN_THREADS=1 and OMP, OpenBLAS, MKL thread limits 1. Curve uses existing 3-thread ONNX settings. No inference or route changes. Replay scratch script now commits a validated per-request prefix and publishes the complete cache atomically. Prefixed input hashes include routes, model, head, base, cases and code. Successful publication removes the temporary prefix. Logs published only after validation.
- SHA256 fullscale_frozen.py 7c555e75cd82b1d3188b03496609154460e930dd3daf5b0a6fa78a8ae36b2759, e8_serial.py 25be1c404dacc9557c5713d6e8c3485c2e8c7a14520732ad2bbcdaefbaa74381, e8_recover.py afe956fc7e0d4ebfc8d8c1a129a26bc60b2f79835bac307753703bab9f2dac4e

### 2026-12-16T11:16:00+04:00 - curve e8 030759 launched
- C:\Users\madha\Desktop\Projects\InfiniteMem\.venv\Scripts\python.exe -X utf8 -B outputs\requirement-binding\natural-v1\e8_serial.py --curve outputs\requirement-binding\natural-v1\joint-e8\e01-030759 > outputs\requirement-binding\natural-v1\curve-joint-e8-030759.log.part 2>&1. PID 11568, ONNX threads 3. On success rename to curve-joint-e8-030759.log.

### 2026-12-16T11:16:24+04:00 - 030759 curve producing files
- Shell 79231, queue PID 12440 and curve launcher 11568. Get-Process python* and Get-ChildItem D/joint-e8/e01-030759 showed margins-new-natural.json and margins-natural.json by 11:16:15, capture PID 13652. Sequential three-thread curve then one-thread replay. The failed Bash launch left no artifacts.

### 2026-12-16T11:18:57+04:00 - curve e8 030759 complete
- curve-joint-e8-030759.log SHA256 e9a113038cdb6657f1cf1d215dd277244caa02fbcb5b75a1251337d6b1de9db9. Raw development measurements only.
- joint-e8\e01-030759\margins-new-natural.json SHA256 4ebd30e5215f7a29d1c0d4127c722ddec2c2774e8821dbb8f1175b5acd6bb47a
- joint-e8\e01-030759\margins-natural.json SHA256 6cc2f519f56a1fe6efb136083561db77ce8e603ef82d474f5169852d0e444864
- joint-e8\e01-030759\margins-continuation-dev.json SHA256 259fce47b285b3cdeb7ef43226a03e733a5587683d8190defcb0239fe556d82b
- joint-e8\e01-030759\margins-convomem-dev.json SHA256 2827e329405cfdac998e4f322ed25040c07b8d743f09246ca97cf85023726bbb
- joint-e8\e01-030759\margins-retained.json SHA256 80cc2b410b7c658d7eb83d700b29c31475997f004844e55b15726af1f2d3741b
- joint-e8\e01-030759\xdev-selection.json SHA256 9c6180d092743a4e600b392061b73d5fb7a1b10859418b6563181ae375d71af2

```
board n 0 separable
new-natural 31 12 11
natural 51 32 28
continuation-dev 224 179 161
convomem-dev 282 253 244
retained 162 30 0
outputs\requirement-binding\natural-v1\joint-e8\e01-030759
scenario                            n        exact     complete gold_current miss_current   gold_other   miss_other  sur_current    sur_other
xdev_current_scoped                65           35           44           87           27            0            0           39            0
xdev_earlier_implicit              65           26           31            0            0           87           45           28           14
xdev_earlier_scoped                65           27           30            0            0           87           47           30           10
xdev_joint                         32            2            3            0            0           86           57           10            6
```

### 2026-12-16T11:18:57+04:00 - frozenv2 e8 030759 launched
- C:\Users\madha\Desktop\Projects\InfiniteMem\.venv\Scripts\python.exe -X utf8 -B outputs\requirement-binding\natural-v1\fullscale_frozen.py outputs\requirement-binding\natural-v1\fullscale\routes-both-v2.jsonl outputs\requirement-binding\natural-v1\joint-e8\e01-030759 > outputs\requirement-binding\natural-v1\frozenv2-joint-e8-030759.log.part 2>&1. PID 22360, ONNX threads 1. On success rename to frozenv2-joint-e8-030759.log.

### 2026-12-16T12:41:57+04:00 - frozenv2 e8 030759 complete
- frozenv2-joint-e8-030759.log SHA256 4ef3037cfb4e64c7dc803eb9c34e8d566515a7f64871e4e933d2b47a4d615086. Raw development measurements only.
- joint-e8\e01-030759\frozen-routes-both-v2.json SHA256 d97c677588faf2511b08195220ba12ed381ccf62391ae022d41126c3fb64dadb

```
outputs\requirement-binding\natural-v1\joint-e8\e01-030759
board                           n     routable        exact          exR     complete     selected     surStore surCaseOther  surGoldConv
natural                        51           50           27           27           39          123           69            0           13
new-natural                    31           31           11           11           22           92           59            9            8
harder                         42           42            5            5           19          692          606           35           11
retained                       60           60            0            0           24         1459         1291            0           58
convomem-dev                   60           56           17           17           37          155          117            2            3
continuation-dev               60           60           42           42           51           76           18            5            1
continuation-dev2              60           60           41           41           51           70            7            4            8
TOTAL                         364          359          143          143          243         2667         2167           55          102
```

### 2026-12-16T12:41:57+04:00 - curve e8 032812 launched
- C:\Users\madha\Desktop\Projects\InfiniteMem\.venv\Scripts\python.exe -X utf8 -B outputs\requirement-binding\natural-v1\e8_serial.py --curve outputs\requirement-binding\natural-v1\joint-e8\e01-032812 > outputs\requirement-binding\natural-v1\curve-joint-e8-032812.log.part 2>&1. PID 19628, ONNX threads 3. On success rename to curve-joint-e8-032812.log.

### 2026-12-16T12:45:02+04:00 - curve e8 032812 complete
- curve-joint-e8-032812.log SHA256 463b577392f46bf197ac8358e0d082eae836fba86b2b3a3044d5bc02a4c8141c. Raw development measurements only.
- joint-e8\e01-032812\margins-new-natural.json SHA256 947ea381a8f0afaa30f7f63ca4f9d6c9c7030d1455e2bd60fb2f1a598f805323
- joint-e8\e01-032812\margins-natural.json SHA256 1791c455d6c25757d0754c1fa3e160fe5adbf2d6bf94d54a980cec5a268c4d01
- joint-e8\e01-032812\margins-continuation-dev.json SHA256 34c4a863dab8346b765b1a76711b6ee189a84a0b0d201d3efd1e863ddac3f2db
- joint-e8\e01-032812\margins-convomem-dev.json SHA256 f082c8d2eb3d5bb621c748d9a9e7d37a01afce80209ac461c66c8ae884062225
- joint-e8\e01-032812\margins-retained.json SHA256 3129a39c3b6edc941140991aba5d9daf414536b4c695ceb03f3445ccc734508e
- joint-e8\e01-032812\xdev-selection.json SHA256 cb88fca31221b14cbb3c87815652092ed149a1c0790c9c22fe643431b1620563

```
board n 0 separable
new-natural 31 11 12
natural 51 27 27
continuation-dev 224 182 173
convomem-dev 282 255 241
retained 162 47 0
outputs\requirement-binding\natural-v1\joint-e8\e01-032812
scenario                            n        exact     complete gold_current miss_current   gold_other   miss_other  sur_current    sur_other
xdev_current_scoped                65           34           40           87           31            0            0           35            0
xdev_earlier_implicit              65           25           29            0            0           87           48           33           11
xdev_earlier_scoped                65           23           25            0            0           87           53           41            6
xdev_joint                         32            3            4            0            0           86           61           19            5
```

### 2026-12-16T12:45:02+04:00 - frozenv2 e8 032812 launched
- C:\Users\madha\Desktop\Projects\InfiniteMem\.venv\Scripts\python.exe -X utf8 -B outputs\requirement-binding\natural-v1\fullscale_frozen.py outputs\requirement-binding\natural-v1\fullscale\routes-both-v2.jsonl outputs\requirement-binding\natural-v1\joint-e8\e01-032812 > outputs\requirement-binding\natural-v1\frozenv2-joint-e8-032812.log.part 2>&1. PID 17996, ONNX threads 1. On success rename to frozenv2-joint-e8-032812.log.

### 2026-12-16T14:04:04+04:00 - frozenv2 e8 032812 complete
- frozenv2-joint-e8-032812.log SHA256 8de7b7137aaa825c1bc117d7889cc7faf0989f2045f539ad00e4c1b4857b1511. Raw development measurements only.
- joint-e8\e01-032812\frozen-routes-both-v2.json SHA256 99e08324362912ca8ceac2ef6319b79a1f0b3e781a047cf611c943d3557bae12

```
outputs\requirement-binding\natural-v1\joint-e8\e01-032812
board                           n     routable        exact          exR     complete     selected     surStore surCaseOther  surGoldConv
natural                        51           50           29           29           38          127           76            0           11
new-natural                    31           31           10           10           22          100           62           12            8
harder                         42           42            4            4           23         1165         1024           68           26
retained                       60           60            0            0           42         1968         1785            0           52
convomem-dev                   60           56           18           18           39          236          196            1            5
continuation-dev               60           60           44           44           52           70            8            5            4
continuation-dev2              60           60           45           45           52           64            0            4            8
TOTAL                         364          359          150          150          268         3730         3151           90          114
```

### 2026-12-16T14:04:04+04:00 - curve e8 034862 launched
- C:\Users\madha\Desktop\Projects\InfiniteMem\.venv\Scripts\python.exe -X utf8 -B outputs\requirement-binding\natural-v1\e8_serial.py --curve outputs\requirement-binding\natural-v1\joint-e8\e01-034862 > outputs\requirement-binding\natural-v1\curve-joint-e8-034862.log.part 2>&1. PID 3952, ONNX threads 3. On success rename to curve-joint-e8-034862.log.

### 2026-12-16T14:07:29+04:00 - curve e8 034862 complete
- curve-joint-e8-034862.log SHA256 e05d919cd79d92e935c6ecd552d42a1b82f30da168c0c1ce9d81147e29703a59. Raw development measurements only.
- joint-e8\e01-034862\margins-new-natural.json SHA256 7f63c054fc50ed4b42217b7c4a916f561f48512a5de36aa5cb988360cc232b35
- joint-e8\e01-034862\margins-natural.json SHA256 cc11aca3df09f59f2696b8a7303c5387841df5c626373a5a2d2c42fe7ed1016b
- joint-e8\e01-034862\margins-continuation-dev.json SHA256 69a9a297b99b09c06b74e149b4d6b068bfabf36ae65c2fc90a5a151e794e3bd0
- joint-e8\e01-034862\margins-convomem-dev.json SHA256 63483088ae36721e458371d803d9560700b5977cb4aff7855d5acf4d77bfa456
- joint-e8\e01-034862\margins-retained.json SHA256 592593190e7d0fbeb3b08acec592e308db8b30adc8b8842cf54c3f8c33f547c7
- joint-e8\e01-034862\xdev-selection.json SHA256 7845deebc3cf4f1451aa5fb3775a7ce721cf731e14dacd14eb749da67910f984

```
board n 0 separable
new-natural 31 10 11
natural 51 30 32
continuation-dev 224 183 167
convomem-dev 282 241 246
retained 162 23 0
outputs\requirement-binding\natural-v1\joint-e8\e01-034862
scenario                            n        exact     complete gold_current miss_current   gold_other   miss_other  sur_current    sur_other
xdev_current_scoped                65           37           45           87           26            0            0           38            0
xdev_earlier_implicit              65           24           28            0            0           87           48           34           10
xdev_earlier_scoped                65           21           23            0            0           87           55           47            5
xdev_joint                         32            3            4            0            0           86           62           16            3
```

### 2026-12-16T14:07:29+04:00 - frozenv2 e8 034862 launched
- C:\Users\madha\Desktop\Projects\InfiniteMem\.venv\Scripts\python.exe -X utf8 -B outputs\requirement-binding\natural-v1\fullscale_frozen.py outputs\requirement-binding\natural-v1\fullscale\routes-both-v2.jsonl outputs\requirement-binding\natural-v1\joint-e8\e01-034862 > outputs\requirement-binding\natural-v1\frozenv2-joint-e8-034862.log.part 2>&1. PID 20844, ONNX threads 1. On success rename to frozenv2-joint-e8-034862.log.

### 2026-12-16T15:26:34+04:00 - frozenv2 e8 034862 complete
- frozenv2-joint-e8-034862.log SHA256 a24357fa23d890255c8e1afcf0c720281eb724caad67dbd51f4ed5aa7a5e7111. Raw development measurements only.
- joint-e8\e01-034862\frozen-routes-both-v2.json SHA256 e767b5a57fd86743cedc81f4a51ee902b65e220d779e4d042145fc12c6cce6a5

```
outputs\requirement-binding\natural-v1\joint-e8\e01-034862
board                           n     routable        exact          exR     complete     selected     surStore surCaseOther  surGoldConv
natural                        51           50           28           28           39          108           54            0           14
new-natural                    31           31           12           12           24           77           43           11            3
harder                         42           42            5            5           16          858          761           42           24
retained                       60           60            0            0           39         1949         1770            0           53
convomem-dev                   60           56           17           17           40          182          143            1            3
continuation-dev               60           60           43           43           51           69            8            5            4
continuation-dev2              60           60           46           46           51           59            1            3            4
TOTAL                         364          359          151          151          260         3302         2780           62          105
```

### 2026-12-16T15:26:34+04:00 - curve e8 final launched
- C:\Users\madha\Desktop\Projects\InfiniteMem\.venv\Scripts\python.exe -X utf8 -B outputs\requirement-binding\natural-v1\e8_serial.py --curve outputs\requirement-binding\natural-v1\joint-e8\e01 > outputs\requirement-binding\natural-v1\curve-joint-e8-final.log.part 2>&1. PID 16380, ONNX threads 3. On success rename to curve-joint-e8-final.log.

### 2026-12-16T15:30:01+04:00 - curve e8 final complete
- curve-joint-e8-final.log SHA256 84b3ca88477c2517d4aa4ea3ef689b969705a39f6abb4c4ca2bab2b49c8f48df. Raw development measurements only.
- joint-e8\e01\margins-new-natural.json SHA256 b7f571b1b9cba49ccd8ba3fa32a20b0a2ea33eee8b5e660d64ee9985dc689f7c
- joint-e8\e01\margins-natural.json SHA256 8932b7688a6f4b6f0ae8e615fae60679ce021b94c57d4d61a5c1291e5b60e500
- joint-e8\e01\margins-continuation-dev.json SHA256 89a72445f5dbcc063c4ca5a7963e48e790bc2d1375baea47496a0d216c88d1b5
- joint-e8\e01\margins-convomem-dev.json SHA256 adec6ec8da9fa0652ac7aabb028d3a20a2b5a48480b044439b95d2d6b55aaf63
- joint-e8\e01\margins-retained.json SHA256 a9762c000d1d09ba3500366214ebb9d0f30d8a535fde7bbb6756c8035ba268f4
- joint-e8\e01\xdev-selection.json SHA256 4c10d5ac25daafff33496942979c5f434ec6fcc4ba36cf7757bb51aeb8f5c04a

```
board n 0 separable
new-natural 31 13 12
natural 51 30 18
continuation-dev 224 184 141
convomem-dev 282 252 226
retained 162 16 0
outputs\requirement-binding\natural-v1\joint-e8\e01
scenario                            n        exact     complete gold_current miss_current   gold_other   miss_other  sur_current    sur_other
xdev_current_scoped                65           38           42           87           30            0            0           22            0
xdev_earlier_implicit              65           23           25            0            0           87           53           29            2
xdev_earlier_scoped                65           19           20            0            0           87           62           39            2
xdev_joint                         32            4            4            0            0           86           63           16            2
```

### 2026-12-16T15:30:01+04:00 - frozenv2 e8 final launched
- C:\Users\madha\Desktop\Projects\InfiniteMem\.venv\Scripts\python.exe -X utf8 -B outputs\requirement-binding\natural-v1\fullscale_frozen.py outputs\requirement-binding\natural-v1\fullscale\routes-both-v2.jsonl outputs\requirement-binding\natural-v1\joint-e8\e01 > outputs\requirement-binding\natural-v1\frozenv2-joint-e8-final.log.part 2>&1. PID 7172, ONNX threads 1. On success rename to frozenv2-joint-e8-final.log.

### 2026-12-16T16:49:28+04:00 - frozenv2 e8 final complete
- frozenv2-joint-e8-final.log SHA256 4237dd740f0c381739b70f71788a9c2631c755f1f1bf85121c37444cc888f14c. Raw development measurements only.
- joint-e8\e01\frozen-routes-both-v2.json SHA256 b4e981169103b1a0b196f46a5a2d828b4b9dc8ee0bddba864d7791fcf1cbcbfb

```
outputs\requirement-binding\natural-v1\joint-e8\e01
board                           n     routable        exact          exR     complete     selected     surStore surCaseOther  surGoldConv
natural                        51           50           25           25           35          102           58            0           12
new-natural                    31           31           11           11           23           54           20           11            5
harder                         42           42            5            5           14          576          503           30           11
retained                       60           60            0            0           16          694          586            0           20
convomem-dev                   60           56           19           19           30          101           74            1            2
continuation-dev               60           60           42           42           51           66            5            5            4
continuation-dev2              60           60           50           50           53           61            0            4            4
TOTAL                         364          359          152          152          222         1654         1246           51           58
```

### 2026-12-16T16:49:28+04:00 - Remaining e8 replay queue verified
- Complete caches and logs through final. No checkpoint selected.

### 2026-12-16T16:52:32+04:00 - Candidate shortlist and probe driver
- Final raw 152 exact but 222 complete vs 150/268 at 032812. Compare late candidates plus 020510 and 022558 as earlier controls. Include 028711 high completeness even with large surplus. Probe only retained development. No optional late average at this point, test observed recall and binding first. New D/ledger_updates.py SHA256 6a8bbbd5accf6fd2d4ba351d7a2a0284a84e0f9b366ce98288c1a2bc0445a0b5 and D/serial_probe.py SHA256 d3f0e6a76a4d942003a0079ffff8ffb5bf8325ae8779afff2425ee63bc0f74f6. Shell command from root with $D='outputs/requirement-binding/natural-v1': .\.venv\Scripts\python.exe -X utf8 -B -u $D/serial_probe.py $D/joint-e8/e01-020510 $D/joint-e8/e01-022558 $D/joint-e8/e01-024610 $D/joint-e8/e01-028711 $D/joint-e8/e01-030759 $D/joint-e8/e01-032812 $D/joint-e8/e01-034862 $D/joint-e8/e01. One at a time, one thread, skips valid 60-case results.

### 2026-12-16T16:52:37+04:00 - Probe e01-020510 launched
- PROBE_SPLIT=dev C:\Users\madha\Desktop\Projects\InfiniteMem\.venv\Scripts\python.exe -X utf8 -B -u outputs\requirement-binding\natural-v1\binding_probe.py outputs\requirement-binding\natural-v1\joint-e8\e01-020510 > outputs\requirement-binding\natural-v1\joint-e8\e01-020510\binding-probe-dev.log.part 2>&1. PID 11380, 1 thread. Checkpoint hashes in preceding ledger.

### 2026-12-16T16:53:21+04:00 - Probe e01-020510 complete
- outputs\requirement-binding\natural-v1\joint-e8\e01-020510\binding-probe-dev.log SHA256 1b3c594f4e0632c640230108b65ac243fd672ba6933112aa0ff0f98047861640
- outputs\requirement-binding\natural-v1\joint-e8\e01-020510 {"n": 60, "gold_only_exact": 13, "gold_only_complete": 23, "pair_exact": 1, "pair_complete": 28, "pair_selects_rival": 42, "pair_rival_originals": 199, "pair_gold_originals": 158, "swap_rival_originals": 274, "swap_gold_originals": 144, "swap_moves_to_rival_only": 12, "swap_still_selects_gold": 48, "swap_selection_unchanged": 5}

### 2026-12-16T16:53:21+04:00 - Probe e01-022558 launched
- PROBE_SPLIT=dev C:\Users\madha\Desktop\Projects\InfiniteMem\.venv\Scripts\python.exe -X utf8 -B -u outputs\requirement-binding\natural-v1\binding_probe.py outputs\requirement-binding\natural-v1\joint-e8\e01-022558 > outputs\requirement-binding\natural-v1\joint-e8\e01-022558\binding-probe-dev.log.part 2>&1. PID 12660, 1 thread. Checkpoint hashes in preceding ledger.

### 2026-12-16T16:53:24+04:00 - Prepare dev comparison
- Created D/compare_e8_dev.py SHA256 7cdc835ebfead9740c9000e01975f0ff6c64f0fe6bc06f1f488c6c1ef13fe7e8. Serial queue session 35341 still probing. The script checks each raw cache against all 364 cases and its log, compares all surplus sources, xdev and probe. Also checks if the raw set could fit the character allowance before reply closure using empty-shell serialized_cost plus exact object and comma lengths. This is a diagnostic only. Actual delivered performance requires the live run.

### 2026-12-16T16:54:07+04:00 - Probe e01-022558 complete
- outputs\requirement-binding\natural-v1\joint-e8\e01-022558\binding-probe-dev.log SHA256 2726c8c2ef07b0e5907f287c489ad32c32cc9b4d2ef58964196f2209dd37c8c9
- outputs\requirement-binding\natural-v1\joint-e8\e01-022558 {"n": 60, "gold_only_exact": 13, "gold_only_complete": 27, "pair_exact": 2, "pair_complete": 30, "pair_selects_rival": 41, "pair_rival_originals": 154, "pair_gold_originals": 166, "swap_rival_originals": 248, "swap_gold_originals": 153, "swap_moves_to_rival_only": 8, "swap_still_selects_gold": 52, "swap_selection_unchanged": 4}

### 2026-12-16T16:54:07+04:00 - Probe e01-024610 launched
- PROBE_SPLIT=dev C:\Users\madha\Desktop\Projects\InfiniteMem\.venv\Scripts\python.exe -X utf8 -B -u outputs\requirement-binding\natural-v1\binding_probe.py outputs\requirement-binding\natural-v1\joint-e8\e01-024610 > outputs\requirement-binding\natural-v1\joint-e8\e01-024610\binding-probe-dev.log.part 2>&1. PID 6344, 1 thread. Checkpoint hashes in preceding ledger.

### 2026-12-16T16:54:52+04:00 - Probe e01-024610 complete
- outputs\requirement-binding\natural-v1\joint-e8\e01-024610\binding-probe-dev.log SHA256 d4fc82607470ba18e589a2125ce1380745f55991f93f899b0a3fde8bf1614800
- outputs\requirement-binding\natural-v1\joint-e8\e01-024610 {"n": 60, "gold_only_exact": 8, "gold_only_complete": 19, "pair_exact": 0, "pair_complete": 26, "pair_selects_rival": 51, "pair_rival_originals": 189, "pair_gold_originals": 161, "swap_rival_originals": 307, "swap_gold_originals": 159, "swap_moves_to_rival_only": 7, "swap_still_selects_gold": 53, "swap_selection_unchanged": 4}

### 2026-12-16T16:54:52+04:00 - Probe e01-028711 launched
- PROBE_SPLIT=dev C:\Users\madha\Desktop\Projects\InfiniteMem\.venv\Scripts\python.exe -X utf8 -B -u outputs\requirement-binding\natural-v1\binding_probe.py outputs\requirement-binding\natural-v1\joint-e8\e01-028711 > outputs\requirement-binding\natural-v1\joint-e8\e01-028711\binding-probe-dev.log.part 2>&1. PID 13800, 1 thread. Checkpoint hashes in preceding ledger.

### 2026-12-16T16:55:37+04:00 - Probe e01-028711 complete
- outputs\requirement-binding\natural-v1\joint-e8\e01-028711\binding-probe-dev.log SHA256 f33d235a6a8a097444cc87cca704a5207f54e55ca45c8bd5d8a0a1dfb973e480
- outputs\requirement-binding\natural-v1\joint-e8\e01-028711 {"n": 60, "gold_only_exact": 17, "gold_only_complete": 45, "pair_exact": 0, "pair_complete": 44, "pair_selects_rival": 58, "pair_rival_originals": 202, "pair_gold_originals": 188, "swap_rival_originals": 225, "swap_gold_originals": 209, "swap_moves_to_rival_only": 0, "swap_still_selects_gold": 60, "swap_selection_unchanged": 18}

### 2026-12-16T16:55:38+04:00 - Probe e01-030759 launched
- PROBE_SPLIT=dev C:\Users\madha\Desktop\Projects\InfiniteMem\.venv\Scripts\python.exe -X utf8 -B -u outputs\requirement-binding\natural-v1\binding_probe.py outputs\requirement-binding\natural-v1\joint-e8\e01-030759 > outputs\requirement-binding\natural-v1\joint-e8\e01-030759\binding-probe-dev.log.part 2>&1. PID 10908, 1 thread. Checkpoint hashes in preceding ledger.

### 2026-12-16T16:56:27+04:00 - Probe e01-030759 complete
- outputs\requirement-binding\natural-v1\joint-e8\e01-030759\binding-probe-dev.log SHA256 0ee0438741cde3465a3d26c58512013fdc31aa6c20a98268a4af8aa8484b28c3
- outputs\requirement-binding\natural-v1\joint-e8\e01-030759 {"n": 60, "gold_only_exact": 11, "gold_only_complete": 29, "pair_exact": 1, "pair_complete": 34, "pair_selects_rival": 51, "pair_rival_originals": 213, "pair_gold_originals": 184, "swap_rival_originals": 318, "swap_gold_originals": 190, "swap_moves_to_rival_only": 3, "swap_still_selects_gold": 57, "swap_selection_unchanged": 13}

### 2026-12-16T16:56:27+04:00 - Probe e01-032812 launched
- PROBE_SPLIT=dev C:\Users\madha\Desktop\Projects\InfiniteMem\.venv\Scripts\python.exe -X utf8 -B -u outputs\requirement-binding\natural-v1\binding_probe.py outputs\requirement-binding\natural-v1\joint-e8\e01-032812 > outputs\requirement-binding\natural-v1\joint-e8\e01-032812\binding-probe-dev.log.part 2>&1. PID 20972, 1 thread. Checkpoint hashes in preceding ledger.

### 2026-12-16T16:57:16+04:00 - Probe e01-032812 complete
- outputs\requirement-binding\natural-v1\joint-e8\e01-032812\binding-probe-dev.log SHA256 586c1a2156fd37cab3e80890992dc88642f2026a17e70d75c1f1a9d8d9cf0d62
- outputs\requirement-binding\natural-v1\joint-e8\e01-032812 {"n": 60, "gold_only_exact": 20, "gold_only_complete": 31, "pair_exact": 0, "pair_complete": 28, "pair_selects_rival": 45, "pair_rival_originals": 146, "pair_gold_originals": 144, "swap_rival_originals": 265, "swap_gold_originals": 149, "swap_moves_to_rival_only": 10, "swap_still_selects_gold": 50, "swap_selection_unchanged": 8}

### 2026-12-16T16:57:17+04:00 - Probe e01-034862 launched
- PROBE_SPLIT=dev C:\Users\madha\Desktop\Projects\InfiniteMem\.venv\Scripts\python.exe -X utf8 -B -u outputs\requirement-binding\natural-v1\binding_probe.py outputs\requirement-binding\natural-v1\joint-e8\e01-034862 > outputs\requirement-binding\natural-v1\joint-e8\e01-034862\binding-probe-dev.log.part 2>&1. PID 10764, 1 thread. Checkpoint hashes in preceding ledger.

### 2026-12-16T16:58:06+04:00 - Probe e01-034862 complete
- outputs\requirement-binding\natural-v1\joint-e8\e01-034862\binding-probe-dev.log SHA256 ec35886ff27d51877e14f9b124c1b30df5d90efe96f0c01773a6f76cf77fb174
- outputs\requirement-binding\natural-v1\joint-e8\e01-034862 {"n": 60, "gold_only_exact": 10, "gold_only_complete": 19, "pair_exact": 0, "pair_complete": 20, "pair_selects_rival": 41, "pair_rival_originals": 131, "pair_gold_originals": 129, "swap_rival_originals": 257, "swap_gold_originals": 130, "swap_moves_to_rival_only": 12, "swap_still_selects_gold": 48, "swap_selection_unchanged": 3}

### 2026-12-16T16:58:06+04:00 - Probe e01 launched
- PROBE_SPLIT=dev C:\Users\madha\Desktop\Projects\InfiniteMem\.venv\Scripts\python.exe -X utf8 -B -u outputs\requirement-binding\natural-v1\binding_probe.py outputs\requirement-binding\natural-v1\joint-e8\e01 > outputs\requirement-binding\natural-v1\joint-e8\e01\binding-probe-dev.log.part 2>&1. PID 7036, 1 thread. Checkpoint hashes in preceding ledger.

### 2026-12-16T16:58:55+04:00 - Probe e01 complete
- outputs\requirement-binding\natural-v1\joint-e8\e01\binding-probe-dev.log SHA256 654eca5ccc972266bc182b80ddcc9b98dc150c13cf713a86fce534ed08e84291
- outputs\requirement-binding\natural-v1\joint-e8\e01 {"n": 60, "gold_only_exact": 4, "gold_only_complete": 8, "pair_exact": 1, "pair_complete": 16, "pair_selects_rival": 29, "pair_rival_originals": 77, "pair_gold_originals": 102, "swap_rival_originals": 213, "swap_gold_originals": 84, "swap_moves_to_rival_only": 20, "swap_still_selects_gold": 40, "swap_selection_unchanged": 4}

### 2026-12-16T16:58:55+04:00 - Probe queue verified
- All requested open dev probes complete.

### 2026-12-16T16:59:26+04:00 - e8 comparison before the single late average
- C:\Users\madha\Desktop\Projects\InfiniteMem\.venv\Scripts\python.exe -X utf8 -B outputs\requirement-binding\natural-v1\compare_e8_dev.py. Sources D/frozenv2-joint-*.log, D/curve-joint-*.log, per-checkpoint frozen-routes-both-v2.json and binding-probe-dev.log. All raw logs cross-checked against 364 unique open dev requests, 359 routable. Extras mean outside the closest accepted set, including unverified content. Over 6k and complete within 6k use actual object lengths with commas and shell before closure, not delivered results. xdev E/C exact and complete out of 227, then 65/65/65/32 subsets. Probe columns of 60 each are gold-only complete / pair exact / pair complete / pair takes rival / swap takes only rival / swapped selection unchanged. Dash means no new probe. Swap-only is a destination measure, not proof of a correct switch.

| Snapshot | Exact | Complete | Selected | All extras | Store extras | Over 6k | Complete within 6k | xdev E/C | Current, implicit, earlier, joint E/C | Probe |
|---|---|---|---|---|---|---|---|---|---|---|
| e7-avg-002051-006156 | 95 | 214 | 2661 | 2365 | 2190 | 29 | 198 | 85/107 | 34/46 24/31 25/27 2/3 | - |
| e8-002049 | 103 | 200 | 1272 | 1023 | 902 | 3 | 198 | 82/104 | 37/44 23/30 20/27 2/3 | - |
| e8-004098 | 116 | 179 | 1346 | 1114 | 1028 | 10 | 176 | 74/90 | 36/44 18/23 18/21 2/2 | - |
| e8-006148 | 103 | 202 | 2706 | 2418 | 2286 | 29 | 185 | 84/97 | 41/46 22/26 19/22 2/3 | - |
| e8-avg-002049-008198 | 122 | 215 | 1863 | 1578 | 1457 | 24 | 205 | 83/98 | 38/45 23/26 21/25 1/2 | - |
| e8-008198 | 134 | 206 | 1348 | 1080 | 951 | 4 | 205 | 66/85 | 35/45 17/20 13/18 1/2 | - |
| e8-010248 | 121 | 229 | 2510 | 2192 | 2016 | 27 | 219 | 90/112 | 38/46 27/32 21/29 4/5 | - |
| e8-012298 | 131 | 217 | 1990 | 1692 | 1561 | 16 | 211 | 82/100 | 33/43 23/27 23/26 3/4 | - |
| e8-014352 | 136 | 243 | 2679 | 2360 | 2200 | 25 | 227 | 83/102 | 36/44 23/28 21/26 3/4 | - |
| e8-016407 | 135 | 207 | 1788 | 1508 | 1400 | 21 | 196 | 75/93 | 37/43 18/24 19/24 1/2 | - |
| e8-018458 | 123 | 267 | 3997 | 3626 | 3388 | 47 | 235 | 73/102 | 30/46 20/28 20/24 3/4 | - |
| e8-020510 | 139 | 257 | 3003 | 2644 | 2454 | 39 | 234 | 83/105 | 37/48 23/27 21/26 2/4 | 23/1/28/42/12/5 |
| e8-022558 | 141 | 235 | 2612 | 2280 | 2128 | 28 | 222 | 86/95 | 39/43 23/26 22/24 2/2 | 27/2/30/41/8/4 |
| e8-024610 | 144 | 253 | 2920 | 2569 | 2400 | 37 | 229 | 80/100 | 34/44 23/29 21/25 2/2 | 19/0/26/51/7/4 |
| e8-026658 | 135 | 234 | 2977 | 2656 | 2464 | 31 | 213 | 72/87 | 32/40 19/22 18/21 3/4 | - |
| e8-028711 | 134 | 284 | 5734 | 5337 | 4999 | 66 | 231 | 77/115 | 33/46 23/32 19/33 2/4 | 45/0/44/58/0/18 |
| e8-030759 | 143 | 243 | 2667 | 2324 | 2167 | 30 | 229 | 90/108 | 35/44 26/31 27/30 2/3 | 29/1/34/51/3/13 |
| e8-032812 | 150 | 268 | 3730 | 3355 | 3151 | 45 | 235 | 85/98 | 34/40 25/29 23/25 3/4 | 31/0/28/45/10/8 |
| e8-034862 | 151 | 260 | 3302 | 2947 | 2780 | 35 | 234 | 85/100 | 37/45 24/28 21/23 3/4 | 19/0/20/41/12/3 |
| e8-final | 152 | 222 | 1654 | 1355 | 1246 | 13 | 216 | 84/91 | 38/42 23/25 19/20 4/4 | 8/1/16/29/20/4 |

- Final highest exact 152 trades 46 complete vs 32812, gold-only complete 8 vs 31, and xdev complete 91 vs 98. 28711 over-retrieves (5337 extras, rival in 58/60, 66 raw over budget). 30759 has strong xdev but takes rivals on 51/60. 34862 balances exact and feasible completeness, but xdev earlier complete and probe completeness weakened. Test one uniform mean of the last four regularly spaced saves (28711,30759,32812,34862), matching the earlier four-point smoothing design. Final is only 425 views after 34862 and would overweight one short interval. Motivation is variance in recall and surplus, no new labels or architecture. Keep all snapshots. No further averaging sweep.

### 2026-12-16T16:59:42+04:00 - Include late mean in integrity checks and queue
- Updated D/e8_serial.py 3f210d11eac3d010db4e64145baec0affe851fbf97e3a113d499b877370c3de8 to include avg-028711-034862 after existing verified logs, and D/e8_recover.py f25d6890be8ed2caa25565a271f2de4d3ba603ac4a15af5f27f652168db63810 to require its hashes if present. All original checkpoints remain required.

### 2026-12-16T16:59:57+04:00 - Build late e8 mean
- outputs\setup\torch-cpu\Scripts\python.exe -X utf8 -B outputs\requirement-binding\natural-v1\run_module.py research.context_development.requirement_binding_average outputs\requirement-binding\natural-v1\joint-e8\avg-028711-034862 outputs\requirement-binding\natural-v1\joint-e8\e01-028711 outputs\requirement-binding\natural-v1\joint-e8\e01-030759 outputs\requirement-binding\natural-v1\joint-e8\e01-032812 outputs\requirement-binding\natural-v1\joint-e8\e01-034862 --threads 1, one thread, PID 7392, via stdin driver PID 16432. Temporary sibling -pending until complete.

### 2026-12-16T17:00:12+04:00 - Late mean built and verified
- outputs\requirement-binding\natural-v1\joint-e8\avg-028711-034862 head.npz 7102f67e29011d37e3a4921805409e4453f8f1a149a9988643185590cbcad76a, model.onnx 1ab405143acdf497fbf6ae49f6d4b85b3d11345bdaf3e8b0a6d50f22a309c6ab, receipt.json 7f1e4328bea3044f4bf61448984a54066fbffe237a145af1dc54e2a79ccbcb61, rendering.json 5473956887bc187e66d06ec0f43148229a87be8d6e3c6a6c08b8acd244cb54c7, train.pt 36a673b09df965a41c0a3a501dac4c60dc7f195bfd5bf5483c8aeeded0a2ce95. Sources ['outputs\\requirement-binding\\natural-v1\\joint-e8\\e01-028711', 'outputs\\requirement-binding\\natural-v1\\joint-e8\\e01-030759', 'outputs\\requirement-binding\\natural-v1\\joint-e8\\e01-032812', 'outputs\\requirement-binding\\natural-v1\\joint-e8\\e01-034862'], ['8a0a03efe5864b5e148f3e4edaed7593855bf8296ab3c4c2ffdaa4dceb62632b', '089e567abdb008e925b9307d07da2d1be4bf6e4fbceef9c5ad8ba215daa581f0', '9d05a701229415cac862a94bf9e3aa55b53e26a8a4ed0f1d4ed7d7c1e4d921ef', 'cb51f2fe5f3dfbce6902827176bbd13047dc11b34709e79a040c3550710a082f']. All hashes match, zero answering calls.

### 2026-12-16T17:00:12+04:00 - Serial queue started
- .\.venv\Scripts\python.exe -X utf8 -B -u outputs/requirement-binding/natural-v1/e8_serial.py (PID 11632). FROZEN_THREADS=1 and OMP, OpenBLAS, MKL thread limits 1. Curve uses existing 3-thread ONNX settings. No inference or route changes. Replay scratch script now commits a validated per-request prefix and publishes the complete cache atomically. Prefixed input hashes include routes, model, head, base, cases and code. Successful publication removes the temporary prefix. Logs published only after validation.
- SHA256 fullscale_frozen.py 7c555e75cd82b1d3188b03496609154460e930dd3daf5b0a6fa78a8ae36b2759, e8_serial.py 3f210d11eac3d010db4e64145baec0affe851fbf97e3a113d499b877370c3de8, e8_recover.py f25d6890be8ed2caa25565a271f2de4d3ba603ac4a15af5f27f652168db63810

### 2026-12-16T17:00:12+04:00 - curve e8 avg-028711-034862 launched
- C:\Users\madha\Desktop\Projects\InfiniteMem\.venv\Scripts\python.exe -X utf8 -B outputs\requirement-binding\natural-v1\e8_serial.py --curve outputs\requirement-binding\natural-v1\joint-e8\avg-028711-034862 > outputs\requirement-binding\natural-v1\curve-joint-e8-avg-028711-034862.log.part 2>&1. PID 19332, ONNX threads 3. On success rename to curve-joint-e8-avg-028711-034862.log.

### 2026-12-16T17:03:17+04:00 - curve e8 avg-028711-034862 complete
- curve-joint-e8-avg-028711-034862.log SHA256 37708bc0529ee5f7f974f72edc5f3691ad735fd7a94c85af22f5586b0c00187d. Raw development measurements only.
- joint-e8\avg-028711-034862\margins-new-natural.json SHA256 07a01d454f8c53bd79a6a660d193b6628ce08f9148dffba016af4a41d8316a01
- joint-e8\avg-028711-034862\margins-natural.json SHA256 2701a3ccd0c19f21fe81c1ae19e0311af07a5254042b52c2541fe6afaa258f80
- joint-e8\avg-028711-034862\margins-continuation-dev.json SHA256 1d364f36ffaea07947b51adec59aa3391e33e6f7212efaf653778d6c8e148972
- joint-e8\avg-028711-034862\margins-convomem-dev.json SHA256 08fa3219be120ee7f37655d8fce2fb9ce3a462c6fc24933c5cfd2396c8e1e05e
- joint-e8\avg-028711-034862\margins-retained.json SHA256 dfd12ecb1a3ca4675c6f907ba2ca4ec3b8205bd11525c065b026d6c05120f85a
- joint-e8\avg-028711-034862\xdev-selection.json SHA256 07cf0fea8e482c56b09f374922a6fb5e1431719013fa7438474df5a194f314ce

```
board n 0 separable
new-natural 31 12 12
natural 51 31 31
continuation-dev 224 182 164
convomem-dev 282 250 252
retained 162 40 0
outputs\requirement-binding\natural-v1\joint-e8\avg-028711-034862
scenario                            n        exact     complete gold_current miss_current   gold_other   miss_other  sur_current    sur_other
xdev_current_scoped                65           35           45           87           25            0            0           38            0
xdev_earlier_implicit              65           25           29            0            0           87           46           36           12
xdev_earlier_scoped                65           26           28            0            0           87           47           39            7
xdev_joint                         32            3            4            0            0           86           59           14            5
```

### 2026-12-16T17:03:17+04:00 - frozenv2 e8 avg-028711-034862 launched
- C:\Users\madha\Desktop\Projects\InfiniteMem\.venv\Scripts\python.exe -X utf8 -B outputs\requirement-binding\natural-v1\fullscale_frozen.py outputs\requirement-binding\natural-v1\fullscale\routes-both-v2.jsonl outputs\requirement-binding\natural-v1\joint-e8\avg-028711-034862 > outputs\requirement-binding\natural-v1\frozenv2-joint-e8-avg-028711-034862.log.part 2>&1. PID 9476, ONNX threads 1. On success rename to frozenv2-joint-e8-avg-028711-034862.log.

### 2026-12-16T18:20:09+04:00 - frozenv2 e8 avg-028711-034862 complete
- frozenv2-joint-e8-avg-028711-034862.log SHA256 c2c7f0beed30f58ad6f8155fd18445a723b51416c093bc38c7740896fac71489. Raw development measurements only.
- joint-e8\avg-028711-034862\frozen-routes-both-v2.json SHA256 22576c408001d6fde4cb35837fc924f0228acb899372e460c7984bc7a335f15a

```
outputs\requirement-binding\natural-v1\joint-e8\avg-028711-034862
board                           n     routable        exact          exR     complete     selected     surStore surCaseOther  surGoldConv
natural                        51           50           27           27           38          130           76            0           15
new-natural                    31           31           10           10           24          106           68           11            8
harder                         42           42            4            4           24         1517         1358           81           34
retained                       60           60            0            0           40         1881         1697            0           55
convomem-dev                   60           56           18           18           39          181          143            1            3
continuation-dev               60           60           44           44           53           71            8            5            4
continuation-dev2              60           60           43           43           51           67            2            3           11
TOTAL                         364          359          146          146          269         3953         3352          101          130
```

### 2026-12-16T18:20:10+04:00 - Remaining e8 replay queue verified
- Complete caches and logs through final. No checkpoint selected.

### 2026-12-16T18:20:10+04:00 - Probe avg-028711-034862 launched
- PROBE_SPLIT=dev C:\Users\madha\Desktop\Projects\InfiniteMem\.venv\Scripts\python.exe -X utf8 -B -u outputs\requirement-binding\natural-v1\binding_probe.py outputs\requirement-binding\natural-v1\joint-e8\avg-028711-034862 > outputs\requirement-binding\natural-v1\joint-e8\avg-028711-034862\binding-probe-dev.log.part 2>&1. PID 13080, 1 thread. Checkpoint hashes in preceding ledger.

### 2026-12-16T18:21:02+04:00 - Probe avg-028711-034862 complete
- outputs\requirement-binding\natural-v1\joint-e8\avg-028711-034862\binding-probe-dev.log SHA256 6a5fe1017b5ea12bdbaa1a5aa0115982ccfc2649ff0543bfd989b66d07164534
- outputs\requirement-binding\natural-v1\joint-e8\avg-028711-034862 {"n": 60, "gold_only_exact": 18, "gold_only_complete": 27, "pair_exact": 1, "pair_complete": 28, "pair_selects_rival": 43, "pair_rival_originals": 138, "pair_gold_originals": 136, "swap_rival_originals": 248, "swap_gold_originals": 141, "swap_moves_to_rival_only": 8, "swap_still_selects_gold": 52, "swap_selection_unchanged": 6}

### 2026-12-16T18:21:02+04:00 - Probe queue verified
- All requested open dev probes complete.

### 2026-12-18T15:24:31+04:00 - Owner switched task to machine migration after unclean shutdown
- No Python active. Get-WinEvent System 41/6008 at 18:23 on Dec 16. The late mean replay and probe finished by 18:21:02, before reboot. No .part or .resume in the job tree. No live run or f1 started. Read MOVE.md, HANDOVER.md, scripts/lean_plan.py, scripts/pack_outputs.py, TRANSFER.md and Git status/eol. Original lean plan predates e8 and would discard current checkpoints. Do not run it. Verify recovery, inventory files and plan conservative pruning, preserve protected custody and every required checkpoint. No Git commit or push.

### 2026-12-18T15:28:12+04:00 - Recovery checks passed, trace transfer dependencies
- .\.venv\Scripts\python.exe -X utf8 -B D/e8_recover.py passed all 20 e8 and e7 mean receipts, pins, 728 keys and both quick checks. Route, value-swap, and two DB digests unchanged. Inventory via os.walk totals outputs 12985016270, datasets 518463904, model cache 186483624 bytes including old environments. Created scripts/verify_move.py SHA256 a42e8bdc2afe54bcf80bdc07c78f33662c814ff141815e71d2dd3bc8687ff09d to check model and open board dependencies without training, protected evaluation or answering calls.

### 2026-12-18T15:31:05+04:00 - Inputs traced and source checkout protected
- Serial one-thread verification with .\.venv\Scripts\python.exe -X utf8 -B -u scripts/verify_move.py evaluation and outputs\setup\torch-cpu\Scripts\python.exe -X utf8 -B -u scripts/verify_move.py training. Saved temporary outputs/move-evaluation.txt and outputs/move-training.txt (150 and 72 paths). Both passed, including loading live settings, pinned map, model and training ancestor, materialization of 12695 views and 8181 pairs. No training or answering. Set .gitattributes for five LF and two CRLF pins. .gitignore only exposes research scripts and ledgers plus setup/acquire.py in outputs. The new move directory and old archive names are ignored. No edits to pinned sources. No Git writes to index or history.

### 2026-12-18T15:33:36+04:00 - Reviewed migration inventory
- .venv\Scripts\python.exe -X utf8 -B .experiment-tmp/move18/plan.py, then reviewed metadata and added source dialogues, provenance, original custody records, e8 preflight and old archive entries. Final reviewed.json SHA256 87c7035120b27f5cac6f6a4b8fd7ddcbadbe9e7e0b3dd576cfbfa4470e7c9eb2. 19785 non-Git data files, 9392519682 bytes. 142092 obsolete derived files marked pending verification. Kept all traced inputs, current fits including preimages pinned by e7 and v2, all existing binding checkpoints and averages, source data, wave inputs, custody, registrations and verification receipts. Ignored path-bound runtimes stay on the laptop. Omit superseded derivations, old experimental outputs, duplicated setup and tools, expired probes and generated caches. Preserve sealed artifacts by opaque byte copy only. No migration deletions yet.

### 2026-12-18T15:34:10+04:00 - Pack portable data
- .\.venv\Scripts\python.exe -X utf8 -B -u .experiment-tmp\move18/pack.py PID 22628, one CPU thread. Inventory SHA256 87c7035120b27f5cac6f6a4b8fd7ddcbadbe9e7e0b3dd576cfbfa4470e7c9eb2. Independent gzip-compressed tar archives, all paths relative to root. No Git source or virtual environment in upload. The key is separate in Private. No decryption or uploads.

### 2026-12-18T15:34:39+04:00 - Volume packaged
- InfiniteMem-Move-20261218\OneDrive\InfiniteMem-01.tar.gz files 1, bytes 195955858, SHA256 5ae34f81e1991e8a7ceef5eb79c6bd0d87097db42bdc2b04b8df3fec228bc794.

### 2026-12-18T15:34:43+04:00 - Restore utility ready
- Added scripts/restore_move.py SHA256 38a2d10c886213f390b7f1bf486728666760a52f95677a0574175689ef676c4b. Python 3.12 standard library only. Authenticate volumes against the Git checksum list before writing. Refuse non-regular entries, redirected paths, duplicates and conflicting existing contents. --key points to the separate offline key package. No key printing or Set B decryption.

### 2026-12-18T15:35:06+04:00 - Volume packaged
- InfiniteMem-Move-20261218\OneDrive\InfiniteMem-02.tar.gz files 9, bytes 193544730, SHA256 f84325e5c14d7b0c8a313bbe0b6076e544d209d03e60788a4fa5fd370e3308cd.

### 2026-12-18T15:35:18+04:00 - Git path review
- Removed duplicate exception rules from .gitignore and preserved the prior /experiments/outputs/ exclusion. git check-attr -a confirms the five LF/two CRLF policy is scoped to the planned training files. Largest Git file is the existing sealed blob, 35,301,168 bytes. Key and migration folder excluded.

### 2026-12-18T15:35:36+04:00 - Volume packaged
- InfiniteMem-Move-20261218\OneDrive\InfiniteMem-03.tar.gz files 7, bytes 211836566, SHA256 773f101f3d6e3859eeb490de6b2ee714767ecfdbd584901d469f48f7d27cc90a.

### 2026-12-18T15:36:04+04:00 - Handover refreshed
- Replaced stale e7 resume and split-copy steps in HANDOVER.md with the verified e8 stopping point, original constraints, links and next steps. Late mean D/frozenv2-joint-e8-avg-028711-034862.log 146 exact, 269 complete, 3583 extras. Probe 1 pair exact, 28 pair complete, 43 selecting rival, 8 swap to rival only out of 60. All earlier jobs finished. No checkpoint selected.

### 2026-12-18T15:36:09+04:00 - Volume packaged
- InfiniteMem-Move-20261218\OneDrive\InfiniteMem-04.tar.gz files 9, bytes 227879096, SHA256 98aa2328fa2b06e6a82c711627acc4e5c9ec5c9dd0528427396ce8774dce0f88.

### 2026-12-18T15:36:49+04:00 - Volume packaged
- InfiniteMem-Move-20261218\OneDrive\InfiniteMem-05.tar.gz files 12, bytes 298765263, SHA256 720a64351d4149c15715d422e4e96eb8bd41eae8c4b39d83968110d3e2c106f7.

### 2026-12-18T15:37:41+04:00 - Move guide updated
- MOVE.md SHA256 9429168709800aed6bc61b87378ead474b3de47b2fdc820c228b3af36236d79e. Includes owner Git steps, exact directory layout, checksum validation, secure separate key handling, pinned setup and expected verification results. No upload or commit performed.

### 2026-12-18T15:38:03+04:00 - Volume packaged
- InfiniteMem-Move-20261218\OneDrive\InfiniteMem-06.tar.gz files 16, bytes 810185078, SHA256 9e57c8730b9037560660675bfd9ed69a1a569fa192cbc629c502307b37e77017.

### 2026-12-18T15:38:51+04:00 - Volume packaged
- InfiniteMem-Move-20261218\OneDrive\InfiniteMem-07.tar.gz files 17, bytes 763288759, SHA256 66dc64a79cd2b7471525e4d6232081b5f7e8a28a3c6c63c1b1ced4891016486d.

### 2026-12-18T15:39:14+04:00 - Prepared verification and bounded cleanup
- .experiment-tmp/move18/test_restore.py SHA256 244c25cd13f53cf270df936072c1a61db48dcf36ebfec90f143de4f03c9e1b95, cleanup.py SHA256 7feba550da233d0d3d3c1eab0805152f22353869d16a20cd1c12c63c80b91fec. Cleanup requires a successful verification marker bound to the reviewed inventory and archive checksum list. Git dry-run add attempted no writes but could not acquire .git/index.lock in the read-only sandbox. Verified visible paths via git ls-files -co --exclude-standard, git check-ignore and git diff --check. No index modifications.

### 2026-12-18T15:39:25+04:00 - Volume packaged
- InfiniteMem-Move-20261218\OneDrive\InfiniteMem-08.tar.gz files 25, bytes 568753643, SHA256 f72a082bfcd74f6ff7ee843bd3f5b473d019a00cc2e1c3391adf3b20bb7f187d.

### 2026-12-18T15:39:27+04:00 - Include removal record in Git instructions
- MOVE.md SHA256 8959c5ef3a9d2b588900821c32260eb85ceec0d65efdf6fafd4f251f9bf37c34. Git path list includes the removal inventory (relative names and byte sizes only). Archive files stay ignored. Checking Git-visible paths with read-only commands.

### 2026-12-18T15:40:03+04:00 - Volume packaged
- InfiniteMem-Move-20261218\OneDrive\InfiniteMem-09.tar.gz files 38, bytes 660886055, SHA256 89905dc26c5e9928e704f75433a70be3de076fa2967f3ad85b2543ce8bd30805.

### 2026-12-18T15:40:19+04:00 - Volume packaged
- InfiniteMem-Move-20261218\OneDrive\InfiniteMem-10.tar.gz files 354, bytes 193478844, SHA256 59c0ce38a52c6e8783531a19ea538c21894b2c6154a1b4477e40e96514272268.

### 2026-12-18T15:42:51+04:00 - Volume packaged
- InfiniteMem-Move-20261218\OneDrive\InfiniteMem-11.tar.gz files 19297, bytes 156623125, SHA256 062ca5b820c532ff46163025fef59c717932ecc7b8433f45641ffc41a0b0ba0c.

### 2026-12-18T15:42:51+04:00 - Volume packaged
- InfiniteMem-Move-20261218\Private\InfiniteMem-key.tar.gz files 1, bytes 259, SHA256 54757037592b8b55c9ee6ae575fa10fba18fabb1d3ef146e5e1b8b4a66c0f166.

### 2026-12-18T15:42:51+04:00 - Package complete
- 11 upload files plus one private volume. transfer\move-20261218.sha256 SHA256 5d7a4d1e425d0989e9d17b3883fd3a848fc0bc265f8c203d598858e369b91472. Verify before cleanup.

### 2026-12-18T15:42:56+04:00 - Restore rehearsal
- .\.venv\Scripts\python.exe -X utf8 -B -u .experiment-tmp\move18/test_restore.py, PID 15180. Copy git ls-files -co --exclude-standard (without .git) into C:\Users\madha\Desktop\Projects\InfiniteMem\.experiment-tmp\move18\trial. Simulate .gitattributes conversion of seven files. Run scripts/restore_move.py with the OneDrive folder and separate --key, byte-compare all payloads and execute readiness checks. Existing isolated Python interpreters used by absolute path. No Git index writes.

### 2026-12-18T15:43:04+04:00 - Rehearsal step
- From trial root: C:\Users\madha\Desktop\Projects\InfiniteMem\.venv\Scripts\python.exe -X utf8 -B -u scripts/restore_move.py C:\Users\madha\Desktop\Projects\InfiniteMem\InfiniteMem-Move-20261218\OneDrive --key C:\Users\madha\Desktop\Projects\InfiniteMem\InfiniteMem-Move-20261218\Private\InfiniteMem-key.tar.gz, PID 15352.

### 2026-12-18T15:46:22+04:00 - Long Windows path found during rehearsal
- Session 81948 verified all 12 archive digests and restored 10 volumes. WinError 3 on the eleventh, during rename under a nested trial path over 260 characters. No source or old results removed. Added Windows extended-length paths to scripts/restore_move.py (f55f40dfafdf158121a4785e3318d78c2a4fd0694d8d4a7e96d84b8d03f6b4ee) and the trial hash reader (670cbd60ced508e3df4c65986da49d11f73e869abd8822325009fbd017301d1e). A 288-character scratch path in the same destination passed create/read/resolve/unlink. No OS settings changed. Rerun same test with all volumes and existing identical files.

### 2026-12-18T15:46:27+04:00 - Restore rehearsal
- .\.venv\Scripts\python.exe -X utf8 -B -u .experiment-tmp\move18/test_restore.py, PID 1448. Copy git ls-files -co --exclude-standard (without .git) into C:\Users\madha\Desktop\Projects\InfiniteMem\.experiment-tmp\move18\trial. Simulate .gitattributes conversion of seven files. Run scripts/restore_move.py with the OneDrive folder and separate --key, byte-compare all payloads and execute readiness checks. Existing isolated Python interpreters used by absolute path. No Git index writes.

### 2026-12-18T15:46:28+04:00 - Rehearsal step
- From trial root: C:\Users\madha\Desktop\Projects\InfiniteMem\.venv\Scripts\python.exe -X utf8 -B -u scripts/restore_move.py C:\Users\madha\Desktop\Projects\InfiniteMem\InfiniteMem-Move-20261218\OneDrive --key C:\Users\madha\Desktop\Projects\InfiniteMem\InfiniteMem-Move-20261218\Private\InfiniteMem-key.tar.gz, PID 14676.

### 2026-12-18T15:55:58+04:00 - Extraction verified
- 19785 data files matched original lengths and SHA256. Ordered aggregate SHA256 1ea8d5b89e27fcda76a4bf916aeb3e132aed2704c9f2b0a2db9f4937795c68fb. Separate key compared byte-for-byte, trial key removed. No decryption. All seven source EOLs reproduced.

### 2026-12-18T15:55:58+04:00 - Rehearsal step
- From trial root: C:\Users\madha\Desktop\Projects\InfiniteMem\.venv\Scripts\python.exe -X utf8 -B scripts/verify_move.py evaluation, PID 12200.

### 2026-12-18T15:56:21+04:00 - Staged check passed
- OK: checkpoints, code, fitting pins, both databases, boards, live settings, map, meter and ONNX / INPUT outputs/requirement-binding/natural-v1/xconv-fit2.json.

### 2026-12-18T15:56:22+04:00 - Rehearsal step
- From trial root: C:\Users\madha\Desktop\Projects\InfiniteMem\outputs\setup\torch-cpu\Scripts\python.exe -X utf8 -B scripts/verify_move.py training, PID 15128.

### 2026-12-18T15:56:42+04:00 - Staged check passed
- OK: inherited roster and trainable backbone 12695 8181 / INPUT outputs/requirement-binding/verified-published-slot-bindings.json.

### 2026-12-18T15:56:42+04:00 - Rehearsal step
- From trial root: C:\Users\madha\Desktop\Projects\InfiniteMem\.venv\Scripts\python.exe -X utf8 -B outputs\requirement-binding\natural-v1\compare_e8_dev.py, PID 22644.

### 2026-12-18T15:56:44+04:00 - Staged check passed
- | Snapshot | Exact | Complete | Selected | All extras | Store extras | Over 6k | Complete within 6k | xdev E/C | Current, implicit, earlier, joint E/C | Probe | / | e8-final | 152 | 222 | 1654 | 1355 | 1246 | 13 | 216 | 84/91 | 38/42 23/25 19/20 4/4 | 8/1/16/29/20/4 |.

### 2026-12-18T15:56:44+04:00 - Rehearsal step
- From trial root: C:\Users\madha\Desktop\Projects\InfiniteMem\.venv\Scripts\python.exe -X utf8 -B outputs\requirement-binding\natural-v1\usefulness_smoke.py, PID 22052.

### 2026-12-18T15:56:46+04:00 - Staged check passed
- PASS: alternatives, verified distractor, unknown surplus, refusal, empty, both arms / PASS: alternatives, verified distractor, unknown surplus, refusal, empty, both arms.

### 2026-12-18T15:56:46+04:00 - Rehearsal step
- From trial root: C:\Users\madha\Desktop\Projects\InfiniteMem\outputs\setup\torch-cpu\Scripts\python.exe -X utf8 -B -m pytest -p no:cacheprovider -q tests/test_fullscale_rival_waves.py tests/test_scale_slot_scope.py tests/test_value_swap.py, PID 12860.

### 2026-12-18T15:56:53+04:00 - Trial restore verified
- Staged readiness checks and three test modules passed. Proof in verification marker .experiment-tmp/move18/verified.txt. Test used a clean source mirror with existing pinned environments, not a new Python install.

### 2026-12-18T15:57:24+04:00 - Verified cleanup started
- .\.venv\Scripts\python.exe -X utf8 -B -u C:\Users\madha\Desktop\Projects\InfiniteMem\.experiment-tmp\move18/cleanup.py --apply, PID 9784. Manifest transfer\move-20261218-removed.tsv.gz SHA256 90d8e5dc2fd24e9ae1a343c9ac12fe5150e18f208201c5c98128f981df72c437 lists only obsolete paths and sizes. Verified restored mirror, manifest hashes, Git exclusion, canonical paths, regular files, sizes and modification times. Deleting only that list. All active checkpoints and sealed material excluded. No Git checkout, reset, staging, commit or push.

### 2026-12-18T15:58:57+04:00 - Obsolete outputs removed
- Removed 142092 superseded output files (2803112092 bytes) plus four old transfer files (5764124520 bytes). Combined 8567236612 bytes. Full path/size list in transfer\move-20261218-removed.tsv.gz, SHA256 90d8e5dc2fd24e9ae1a343c9ac12fe5150e18f208201c5c98128f981df72c437. Original research assets and installed environments retained. Verified proof digests ['87c7035120b27f5cac6f6a4b8fd7ddcbadbe9e7e0b3dd576cfbfa4470e7c9eb2', '5d7a4d1e425d0989e9d17b3883fd3a848fc0bc265f8c203d598858e369b91472', '1ea8d5b89e27fcda76a4bf916aeb3e132aed2704c9f2b0a2db9f4937795c68fb'].

### 2026-12-18T15:59:32+04:00 - Final inventory verified
- Scanned output/data/cache names and sizes. All 19785 archived files still in place. No reviewed deletion remains, no new unaccounted data. Compressed removal manifest matches all 142096 paths exactly. Retiring only temporary verification files outputs/move-evaluation.txt, outputs/move-training.txt and the checked absolute .experiment-tmp/move18 directory, including trial copy.

### 2026-12-18T15:59:44+04:00 - Verification scratch retired
- Deleted only the named temporary trace files, .experiment-tmp/move18 trial and helpers after proof, plus empty temporary parent. No archival source files changed.

### 2026-12-18T16:00:48+04:00 - Transfer complete for owner
- All 54 modified or untracked Git-visible paths covered by MOVE.md path list (git ls-files -mo --exclude-standard), no staged changes. No matching key material in changed text. git diff --check passed. Repeated .\outputs\setup\torch-cpu\Scripts\python.exe -X utf8 -B D/run_module.py pytest -p no:cacheprovider -q tests/test_fullscale_rival_waves.py tests/test_scale_slot_scope.py tests/test_value_swap.py after cleanup: six passed. .\.venv\Scripts\python.exe -X utf8 -B D/compare_e8_dev.py passed after cleanup, including both means. No Git or cloud actions by agent. Owner suggested commit: Preserve e8 research, add value-swap supervision and verify portable restores. The transfer is ready, research paused for migration.

### 2026-12-18T16:46:19+04:00 - Downloads copies verified
- Owner requested a Downloads copy and plaintext key. PowerShell [IO.File]::Copy(source,destination,$false) for the 11 upload volumes, private key archive and .env.protected as InfiniteMem-key.txt. Get-FileHash -Algorithm SHA256 matched all archives to transfer/move-20261218.sha256 and the text key to its original. Get-ChildItem -Force confirmed the upload folder contains exactly 11 archives, 4,281,197,017 bytes, maximum 810,185,078. No key contents printed, no decryption, no upload or Git action. Original files retained.

### 2026-12-18T17:06:32+04:00 - New-machine instructions now start at the repository root
- Rewrote MOVE.md for the agent on the already cloned machine, with root-first archive discovery, optional standalone text key or archived key, rebuild, validation and autonomous continuation. Updated .gitignore for loose archives, private files and transfer folders. Prior Downloads copies and archive contents are unchanged.

### 2026-12-18T17:07:44+04:00 - New-machine GPU assessment requested
- Added MOVE.md section 4 and linked it from HANDOVER.md. Check GPU, drivers, memory, supported runtimes, optional synthetic backward pass, and trainer constraints. Inspected current joint trainer CUDA/HIP guard, CPU ONNX provider and CPU tensor conversions. No new-machine hardware result yet. No installations or training changes. The MOVE.md restore block passed synthetic root, missing key, text key, archive key and conflict tests with the extractor stubbed.

### 2026-12-18T17:08:09+04:00 - Standalone guide ready
- Verified all three MOVE.md PowerShell blocks parse. [IO.File]::Copy to Downloads\MOVE.md, then Get-FileHash checked against the working tree. SHA256 7654d30415a065db4066a0183b4dd7f70a08b4655adadab40c92c0934818a469. No new archive or Git push required to deliver this standalone guide.

### 2026-12-18T17:09:52+04:00 - GPU trial clarified
- MOVE.md section 4 now requires a GPU backward pass when available and a timed fitting-only training step subject to existing permissions. Use GPU training if parity, checkpoint compatibility and speed are verified. Report concrete blockers. This local version supersedes the earlier Downloads copy.
