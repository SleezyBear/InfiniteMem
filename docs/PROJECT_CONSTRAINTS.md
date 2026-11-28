# Project constraints

## Original evidence

- Preserve the original user and assistant messages verbatim. Each record has a stable ID,
  conversation identity, chronological order, timestamp, and speaker role. Each assistant
  message records the answering model's identity.
- Original messages are evidence of what was said. Preserve uncertainty, qualifications,
  and the reasons given at the time. Graph relationships and indexes are derived,
  traceable to original messages, and rebuildable.
- Keep assistant-originated ideas recallable. When the user adopts an assistant suggestion,
  preserve both the suggestion and the user's endorsement. Treat any unendorsed assistant
  assumption as attributed assistant speech.
- Supply evidence to the answering model and preserve ambiguity wherever a source supports
  multiple interpretations. An interpretation requires evidence or clarification.
- Retain original conversation history. Conversation compaction and generated summaries may
  never replace it. This project does not perform conversation compaction.

## Turn lifecycle

- Make new information and all required association updates available before starting the
  next answering inference.
- Run memory recording, indexing, association updates, and maintenance synchronously and
  serially, outside active prompt processing, reasoning, and response generation.
- Keep the model resident by default while idle. Repeated unload/reload and cache
  optimization are outside this setup.
- The answering model has no memory-writing tools or authority to rewrite source history.
  The application records completed responses as attributed assistant messages.
- A timeout, disconnect, or uncertain cancellation keeps memory mutations blocked until
  backend idleness can be established. Independent LM Studio clients can invalidate the
  harness's no-overlap assumption.

## Retrieval and measurement

- Treat missing necessary evidence as a serious failure. Select relevant evidence first and
  broaden retrieval as a controlled fallback. A fixed recent-message window and full
  history replay are outside the intended memory algorithm.
- Keep memory overhead small and measurable. Use zero additional LLM inference for memory
  processing in the initial scaffold.
- Start with Gemma 4 E2B and keep the answering backend replaceable. Measurements from this
  model have limited applicability to larger models.
- The complete memory subsystem targets less than 250 MB RAM, with a maximum acceptable
  measured peak of 500 MB. MB means 1,000,000 bytes. Record raw measurements and distinguish
  sampled working sets, OS peak working sets, and private committed memory. The budget
  includes Python, database caches, encoder models and libraries, vectors, transient
  allocations, and any memory subprocesses. It is an engineering acceptance criterion.
- Memory processing runs on CPU without additional generative inference. Semantic
  embedding and graph work share the inference guard and finish before answering begins.
