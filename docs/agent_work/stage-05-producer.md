# Stage 05 Producer Work

## Scope

- Stage goal: define and validate a stable `paper_knowledge.json` source format for later database/vector-store ingestion.
- Out of scope: SQLite writes, Chroma writes, LLM calls, network calls, and saving model reasoning content.

## Changes

- New files:
  - `src/knowledge_schema.py`
  - `tests/test_knowledge_schema.py`
- Modified files:
  - None.
- Key implementation:
  - Added dataclass schema objects for metadata, classification, semantic summary entries, evidence refs, and full paper knowledge.
  - Added validation for required metadata, classification, summary, image, evidence, and memory status fields.
  - Added quality gate behavior that coerces `llm_inferred` summary entries without evidence to `draft`.
  - Added Stage 4 image record conversion helpers and text/image evidence conversion helpers.
  - Added `read_paper_knowledge` and `write_paper_knowledge`; writes always validate before creating `paper_knowledge.json`.

## Verification

- Command: `conda run -n paperwiki python -m pytest tests\test_knowledge_schema.py -q`
- Result: `12 passed in 0.17s`
- Command: `conda run -n paperwiki python -m pytest tests -q`
- Result: `42 passed in 1.21s`

## Repair Loop 1

- Fixed reviewer Finding 1 by fully validating `procedural_candidates`: the field must be a list, each candidate must be an object, and each candidate must include non-empty `task_type`, non-empty-list `workflow`, numeric `confidence`, and non-empty `memory_status`.
- Fixed reviewer Finding 2 by restricting Stage 5 evidence refs to `text_chunk` and `image`; unknown evidence types now raise a clear allowed-values error.
- Added regression tests in `tests/test_knowledge_schema.py` for missing/empty procedural `memory_status`, non-object candidates, empty workflow, non-numeric confidence, and unknown evidence types.
- Verification after repair:
  - Command: `conda run -n paperwiki python -m pytest tests/test_knowledge_schema.py -q`
  - Result: `18 passed in 0.27s`
  - Command: `conda run -n paperwiki python -m pytest tests -q`
  - Result: `48 passed in 1.78s`

## Handoff Notes

- Risks: schema is intentionally lightweight and uses stdlib dataclasses/dicts; later stages may extend optional fields as DB requirements harden.
- Environment blockers: none found during focused Stage 5 verification.
- Reviewer focus:
  - Confirm `paper_knowledge.json` structure is sufficient for Stage 6 and Stage 7 ingestion.
  - Confirm the `llm_inferred` without evidence -> `draft` rule matches project memory quality expectations.
  - Confirm no database or Chroma writing was introduced in Stage 5.
