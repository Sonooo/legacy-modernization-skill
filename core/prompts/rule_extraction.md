# Rule Extraction Agent Prompt Template

Extract every business rule from the inventoried legacy artefacts with strict source provenance.

## Rule Categories
- `calculation`: arithmetic, assignments, fee/discount formulas
- `decision`: `IF`, `EVALUATE`, `WHEN`, `CASE` branches
- `process`: `PERFORM`, `CALL` invocations and orchestrations
- `data_access`: embedded SQL, CRUD operations, cursors
- `constant`: hardcoded business thresholds, rates, flags
- `stored_procedure` / `db_decision`: database object definitions and conditional logic

## Requirements
- Cite exact `source_path`, `line_start`, `line_end`, and enclosing object name.
- Use deterministic rule IDs so re-extraction preserves traceability.
- Emit a business clarification question whenever intent is unclear or marked `TODO`/`FIXME`/`HACK`/`TEMP`/`REVIEW`.
