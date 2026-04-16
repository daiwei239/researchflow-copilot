name: report_render_skill
description: Render the final markdown report from task type and structured analysis inputs for document and GitHub workflows.
version: 0.1.0
skill_type: internal
supported_tasks:
  - document_analysis
  - github_analysis
  - final_report_render

## Input

- `task_type`: Current workflow task type, used to choose the markdown template.
- `analysis_result`: Structured JSON-like analysis output used for fallback rendering.
- `summary_result`: Document summary section from sub-agents.
- `method_result`: Document method section from sub-agents.
- `strengths_result`: Document strengths section from sub-agents.
- `limitations_result`: Document limitations section from sub-agents.
- `conclusion_result`: Document conclusion section from sub-agents.
- `review_result`: Document review or critic section from sub-agents.

## Output

- `success`: Whether the report rendering finished successfully.
- `result`: Final markdown report string.
- `meta`: Rendering metadata such as task type, render path, and skill messages.
- `error`: Error message when rendering fails.

## Best Practices

- Prefer direct field-level rendering for `document_analysis` when sub-agent outputs already exist.
- Keep markdown section titles stable so downstream storage and UI stay consistent.
- Fall back to parsing `analysis_result` only when direct structured fields are unavailable.
- Preserve list rendering behavior for GitHub analysis highlights, interview points, and improvement directions.
- Return a valid markdown report even when structured parsing fails.
