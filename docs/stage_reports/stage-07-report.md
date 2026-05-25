# Stage 07 Report - Chroma Memory Store

## Status

- Large phase: Phase B - Memory system foundation.
- Stage result: accepted by Reviewer.
- Repair loops used: 1 of 5.
- Completed stages: 7 of 16.
- Remaining stages: 9 of 16.

## Implemented

- Added the Chroma-backed memory layer in `src/memory_store.py`.
- Added `MemoryRecord` and `MemorySearchResult`.
- Added `MemoryStore` APIs:
  - `add_memory`
  - `add_memories`
  - `query`
  - `get`
  - `delete`
  - `reset`
- Uses `load_config().chroma_dir` when no persistence directory is provided.
- Attempts Chroma `PersistentClient` first and explicitly reports `client_mode`.
- Falls back to Chroma `EphemeralClient` when persistent client creation fails, avoiding false persistence claims on incompatible Windows paths.
- Stores searchable episodic, semantic, procedural, QA, and insight memory text through metadata.
- Stores Chroma-compatible scalar metadata, with list/object fields JSON-serialized.
- Supports filters for `status`, `min_confidence`, `source_type`, `task_type`, `paper_id`, and `memory_type`.
- Defaults to excluding `draft`, `rejected`, and `conflict` memories.
- Defaults to excluding memories below `min_confidence=0.7`.
- Uses deterministic local embeddings for offline tests and baseline local retrieval.

## Repair Loop

Repair Loop #1 fixed an acceptance gap found by Reviewer.

- Failure: `include_inactive=True` also bypassed `min_confidence`.
- Fix: inactive status filtering and confidence filtering are now independent.
- Added regression coverage for `include_inactive=True, min_confidence=0.8`.

## Verification

- `conda run -n paperwiki python -m pytest tests/test_memory_store.py -q` -> `6 passed`
- `conda run -n paperwiki python -m pytest tests -q` -> `61 passed`

## Reviewer Result

Reviewer decision: `APPROVED`.

The Reviewer confirmed that Stage 7 meets the Chroma memory-store acceptance criteria and does not implement out-of-scope SQLite writing, `knowledge_writer.py`, DeepSeek calls, API key storage, or long-term `reasoning_content` storage.

## User-Visible Capability

At this point the project can write paper memory text into Chroma, query historical memory by natural-language-like text, filter by metadata, and keep inactive or low-confidence memories out of ordinary retrieval by default.

## Next Stage Adjustment

Stage 8 should implement `src/knowledge_writer.py` as the single synchronization entrypoint from `paper_knowledge.json` into both SQLite and Chroma.

Adjusted acceptance requirements:

- Read and validate `paper_knowledge.json` using `src.knowledge_schema`.
- Write structured metadata, tags, topics, methods, datasets, images, semantic memories, evidence, conflicts, and procedural candidates through `src.paper_db`.
- Write summary, contribution, method, experiment, limitation, future work, and research insight text into `src.memory_store`.
- Repeated analysis of the same `paper_id` must upsert without duplicate primary records.
- Chroma metadata must include `paper_id`, `title`, `domain`, `topics`, `memory_type`, `section`, `note_path`, `confidence`, `status`, `source_type`, `task_type`, `last_used_at`, and `created_at`.
- Low-confidence or evidence-free LLM inferred memories should be written as `draft`; full conflict detection can remain Stage 9, but Stage 8 must not weaken the default retrieval filtering added in Stage 7.
- Tests must use fixture JSON and offline deterministic embeddings; no DeepSeek or network calls.
