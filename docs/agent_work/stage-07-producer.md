# Stage 07 Producer Work Log

## Scope

Implemented the Chroma-backed long-term semantic memory store for Stage 07.

## Files Changed

- `src/memory_store.py`
- `tests/test_memory_store.py`
- `docs/agent_work/stage-07-producer.md`

## TDD Record

1. Added `tests/test_memory_store.py` before production code.
2. RED verification:
   - Command: `conda run -n paperwiki python -m pytest tests/test_memory_store.py -q`
   - Result: failed with `ModuleNotFoundError: No module named 'src.memory_store'`.
3. Implemented `src/memory_store.py`.
4. GREEN verification:
   - Command: `conda run -n paperwiki python -m pytest tests/test_memory_store.py -q`
   - Result: `5 passed in 1.57s`.

## Implemented Capabilities

- Added `MemoryRecord` and `MemorySearchResult` dataclasses.
- Added `MemoryStore` API:
  - `add_memory`
  - `add_memories`
  - `query`
  - `get`
  - `delete`
  - `reset`
- Uses `load_config().chroma_dir` when no `persist_dir` is supplied.
- Uses Chroma `PersistentClient` by default and records `client_mode`.
- Falls back to Chroma `EphemeralClient` if persistent client creation fails, avoiding false persistence claims.
- Added deterministic local embedding function for offline tests and demos.
- Stores Chroma-compatible scalar metadata:
  - `paper_id`
  - `title`
  - `domain`
  - `topics`
  - `memory_type`
  - `section`
  - `confidence`
  - `status`
  - `source_type`
  - `task_type`
  - `evidence_refs`
  - `note_path`
  - `last_used_at`
  - `created_at`
- JSON-serializes list/object metadata such as `topics` and `evidence_refs`.
- Supports filters for:
  - `status`
  - `min_confidence`
  - `source_type`
  - `task_type`
  - `paper_id`
  - `memory_type`
- Default query excludes `draft`, `rejected`, and `conflict`.
- Default query excludes memories below `min_confidence=0.7`.
- Allows inactive or low-confidence memories when `include_inactive=True` and/or `min_confidence` is explicitly lowered.

## Repair Loop #1

Reviewer decision: `CHANGES_REQUESTED`.

Issue:

- `include_inactive=True` bypassed the `min_confidence` threshold because status filtering and confidence filtering were both guarded by `if not include_inactive`.

Fix:

- Added regression test `test_include_inactive_still_applies_min_confidence`.
- Changed `_search_results_from_chroma()` so `include_inactive` controls only inactive status filtering.
- `min_confidence` now always applies independently.

Repair verification:

- RED command: `conda run -n paperwiki python -m pytest tests/test_memory_store.py -q`
  - Result: failed because `low-draft` was returned when `include_inactive=True, min_confidence=0.8`.
- GREEN command: `conda run -n paperwiki python -m pytest tests/test_memory_store.py -q`
  - Result: `6 passed in 1.59s`.

## Verification

- `conda run -n paperwiki python -m pytest tests/test_memory_store.py -q`
  - `6 passed in 1.59s`
- `conda run -n paperwiki python -m pytest tests -q`
  - `60 passed in 2.51s`

## Risks And Notes

- The default embedding function is deterministic and offline-safe. It is suitable for stable tests and basic lexical semantic matching, but later stages may replace or inject a stronger embedding function.
- On Windows paths that Chroma cannot persist to, `MemoryStore.client_mode` becomes `ephemeral`; this is explicit and avoids claiming persistence when Chroma fails to create a persistent client.
- This stage does not implement `knowledge_writer.py` and does not write SQLite, by requirement.
- No DeepSeek API calls were made.
- No API keys were written.
- No `reasoning_content` is stored in long-term memory.
