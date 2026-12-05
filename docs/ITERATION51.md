# Iteration 51 — Parser-assisted memory graph and selective traversal

All four arms completed the 243-case pilot. The frozen all-seed setting gained and lost zero required groups in every arm. The parser proposed 1,152 cross-conversation links and recovered six of 114 exact reviewed pairs, all in development. Of 20 additional stratified predictions reviewed from the original text, one connected the correct event, 16 were wrong and three were uncertain. The one correct event match had the wrong relation type. Selective development starts recovered some evidence, but every arm lost previously delivered evidence. No configuration qualified for expansion.

## Why this comparison

Iteration 17 lost more evidence than its question-type rule recovered. Iteration 18's stricter subject grammar made almost every candidate unknown. Iterations 19 and 20 showed that a correct starting turn and a correct link can both matter, and that supplying either to an evaluator does not show how often an automatic system finds it. [Iteration 17](ITERATION17.md) · [Iteration 18](ITERATION18.md) · [Iteration 19](ITERATION19.md) · [Iteration 20](ITERATION20.md)

Iteration 32 recovered both states in 28 of 32 incomplete change cases by giving the verified partner an early offer. Iteration 33 found that lexical and semantic agreement across searches connected separate events. Iteration 34 found distinguishing details on some of those prior errors. Iteration 35's conservative explicit reference matcher recovered eight of 114 exact pairs and showed no fresh delivery gain. Iteration 36 found that nearby identifying turns could be in the same bundle and still get split at packing. Iteration 37's local exchange priority gained three required originals and lost two. [Iterations 32](ITERATION32.md), [33](ITERATION33.md), [34](ITERATION34.md), [35](ITERATION35.md), [36](ITERATION36.md) and [37](ITERATION37.md)

Iteration 49 showed that starting from all Compression seeds largely exhausts what the existing graph can reach. Iteration 50 showed that an evaluator overlay of verified cross-conversation edges helps selectively seeded traversal, while early partner priority and support preservation are separate problems. This experiment tests whether spaCy supplies useful construction or selection signals autonomously, keeping the early partner policy identical across all four arms. [Iteration 49](ITERATION49.md) · [Iteration 50](ITERATION50.md)

## Experimental boundary

The pilot uses the 243 permitted cases in the Iteration 50 audit, including its 114 reviewed cross-conversation pairs and the existing family-separated folds. Full original messages, Compression discovery, the archived score channels, and the 6,000-character context allowance are fixed. Development chooses a common start and branch rule across all four configurations. Validation runs only that rule after choice. Session-level labels are reported separately from original-message evidence. Explicitly irrelevant labels do not cover all displaced text.

- **A** uses the existing explicit and provisional graph with frozen Compression scores.
- **B** retains explicit replies and substitutes parser-derived links for the provisional cue edges. It uses the same score-only traversal. There is no question or document parsing in B's retrieval calculation.
- **C** keeps the original graph and adds parser-derived query/turn continuity and node signals.
- **D** combines the parser graph and parser-derived traversal. C and D share one question parse. The node-only and path-only ablations separate the two parser uses.

The isolated `spaCy 3.8.14` distribution and `en_core_web_sm 3.8.0` pipeline live under `outputs/iteration51/parser`. The official model wheel, package installation report and their hashes are pinned by the experiment protocol. The production environment and model selection are unchanged. [spaCy English pipeline reference](https://spacy.io/models/en/) · [Official model release](https://github.com/explosion/spacy-models/releases/tag/en_core_web_sm-3.8.0)

## Update, traversal and packing

The update pass extracts lemma-based subjects, actions, objects, attributes, entities, a clause-level cue inventory, negation, and stable-identifier or compound anchors. It writes compact grammatical metadata to a SQLite sidecar keyed by exact text. Directed links point from newer to older turns. Within the currently available chronological prefix, the builder checks the latest earlier posting for a matched anchor per episode and role, or a same-thread predicate match. It requires a stable identifier or structural agreement before interpreting a cue as correction, change, contradiction, explanation, or reference. Local continuations and elaborations use the same structural gate. Competing earlier episodes trigger abstention. Existing, exact cached MiniLM vectors can break structural ties within an episode when every tied candidate has a cached vector. The experiment loads no encoder or generates new embeddings.

The unchanged scores govern A and B's node selection and stopping. C and D also allow a node when the parsed question and original contain role or predicate agreement plus a distinguishing anchor, or a matching reason cue. For continuing a path, adjacent nodes can also qualify through a shared anchor and role. Unknown frames do not veto Compression's score. Traversal retains independent branch state, checks cycles and reopens a node on a better low streak. The finite grid checks two, three, and four lows and compares all admitted seeds with the highest score tie. A prospective typed source pointer is still stronger evidence than any lexical or grammatical match.

Every arm first preserves Compression's successful whole-bundle pass. Where fallback is necessary, selected and previously omitted partners from witnessed graph paths get an early offer after the originating seed, using the same stock serialization and explicit-reply closure. The stored direction and relation type are preserved in the sidecar. Traversal may visit either endpoint direction without asserting that a cause or correction is symmetric. Intermediate visited turns do not get offered solely because they were traversed.

## Reproduction

With the pinned experiment dependencies and Set A read access, `python -X utf8 -sB scripts/iteration51.py` runs or resumes the two folds. Completed cases and historical features are reused. `python -X utf8 -sB scripts/iteration51_report.py` verifies the saved receipts and writes the [consolidated analysis](../outputs/iteration51/final-analysis.md) and [structured summary](../outputs/iteration51/summary.json) without calling the parser or retrieving new data.

Verification covered all 243 case receipts, the base and isolated dependency sets, Ruff, and 170 tests. Two existing real-embedding fixture cases were excluded.
