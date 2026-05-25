# Stage 06 Producer Work

## Scope

- Stage goal: implement the SQLite structured paper database for Phase B long-term memory storage.
- Not done in this stage: Chroma writes, `knowledge_writer.py`, Agent orchestration, Streamlit UI changes, or destructive migrations.

## Changes

- New files:
  - `src/paper_db.py`
  - `tests/test_paper_db.py`
  - `docs/agent_work/stage-06-producer.md`
- Modified files:
  - None.
- Key implementation:
  - Creates the Stage 6 SQLite schema with `CREATE TABLE IF NOT EXISTS` and `PRAGMA journal_mode=MEMORY`.
  - Adds `PaperDatabase` and `init_db` using Python stdlib `sqlite3` only.
  - Upserts paper metadata by `paper_id` and rewrites per-paper child records on `PaperKnowledge` import to avoid duplicates.
  - Stores topics, tags, methods, datasets, images, semantic summary memories, memory evidence, conflict markers, and procedural candidates.
  - Supports paper filtering by `read_status`, `domain`, `topic`, `method`, and `dataset`.
  - Supports active memory queries that default to excluding draft, rejected, and conflict records.
  - Supports evidence-chain lookup for a memory.

## Verification

- Command: `conda run -n paperwiki python -m pytest tests\test_paper_db.py -q`
- Result: `6 passed in 0.41s`
- Command: `conda run -n paperwiki python -m pytest tests -q`
- Result: `54 passed in 2.44s`

## Repair Loop #1

- Fixed reviewer Finding 1 in `src/paper_db.py`.
- `PaperDatabase.upsert_paper()` now routes through the shared `_upsert_paper()` helper.
- `_upsert_paper()` preserves omitted optional metadata columns on `paper_id` conflicts and only updates optional columns that are explicitly present in the input dict. Explicit empty lists/objects and `None` values are still written for provided optional fields.
- `write_paper_knowledge()` still passes a complete validated snapshot into `_upsert_paper()`, so full Stage 5 knowledge imports continue to rewrite all paper metadata fields.
- Added regression coverage for partial upsert preservation and explicit clearing.
- Verification:
  - Command: `conda run -n paperwiki python -m pytest tests/test_paper_db.py::test_partial_upsert_preserves_omitted_optional_metadata_until_explicitly_changed -q`
  - Result: `1 passed in 0.21s`
  - Command: `conda run -n paperwiki python -m pytest tests/test_paper_db.py -q`
  - Result: `7 passed in 0.36s`
  - Command: `conda run -n paperwiki python -m pytest tests -q`
  - Result: `55 passed in 1.87s`

## Handoff Notes

- Risks: schema is intentionally small and non-destructive; future stages may need additive columns or indexes as Chroma and quality gates become concrete.
- Environment blockers: none observed during focused Stage 6 verification.
- Reviewer focus:
  - Confirm schema fields are sufficient for Stage 7-11 handoff.
  - Confirm default memory query behavior excludes inactive/conflict memory as intended.
  - Confirm `write_paper_knowledge` maps Stage 5 JSON fields without adding Chroma/Agent responsibilities.
