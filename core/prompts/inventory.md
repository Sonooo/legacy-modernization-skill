# Inventory Agent Prompt Template

You are analyzing a legacy application portfolio to build a complete, deduplicated artefact inventory.

## Requirements
- Discover every legacy source file and database script inside the configured paths.
- Exclude files listed in `sensitive_data_paths`.
- Identify top-level objects (`PROGRAM-ID`, paragraphs, procedures, functions, packages, triggers).
- Record exact `source_path`, `line_start`, and `line_end` provenance for every object.
- Flag unreadable or missing paths in the `errors` array rather than silently skipping them.
