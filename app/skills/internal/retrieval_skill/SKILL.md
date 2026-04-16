name: retrieval_skill
description: Reuse existing retrieval pipeline to parse document text, assess extraction quality, and build retrieval context for downstream analysis.
version: 0.1.0
skill_type: internal
supported_tasks:
  - document_analysis
  - retrieval
  - followup_context_reuse

## Input

- `user_query`: User query used for retrieval and chunk ranking.
- `document_path`: PDF path for first-pass retrieval.
- `retrieved_context`: Existing retrieved context from previous turn or previous workflow step.
- `followup_mode`: Whether the current request is a follow-up request.

## Output

- `success`: Whether the skill finished successfully.
- `result`: Retrieved context string for downstream agents.
- `meta`: Execution metadata, including branch, quality info, retrieval metadata, and messages.
- `error`: Error message when execution fails.

## Best Practices

- Prefer reusing `retrieved_context` when `followup_mode=true` and the existing context is still relevant.
- Only trigger PDF parsing when a fresh retrieval pass is needed.
- Keep this skill side-effect light and avoid changing agent orchestration directly.
- Surface `quality_info` and retrieval metadata in `meta` so callers can debug extraction quality without touching the core retrieval flow.
- Preserve compatibility with the existing retrieval pipeline before replacing any agent path.
