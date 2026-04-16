name: github_fetch_skill
description: Fetch key GitHub repository artifacts for downstream analysis, including README, tree preview, dependency files, and config files.
version: 0.1.0
skill_type: internal
supported_tasks:
  - github_analysis
  - repository_fetch
  - repo_context_build

## Input

- `repo_url`: GitHub repository URL used to fetch repository metadata and selected file contents.

## Output

- `success`: Whether the skill finished successfully.
- `result`: Repository artifact payload containing `repo_readme`, `repo_tree`, `repo_dependency_text`, and `repo_config_text`.
- `meta`: Execution metadata such as the input repository URL and skill messages.
- `error`: Error message when execution fails.

## Best Practices

- Keep this skill focused on repository context retrieval and let downstream agents decide how to analyze the fetched content.
- Return empty strings for unavailable repository sections to stay compatible with the current workflow shape.
- Preserve the field names used in workflow state so the skill can be adopted incrementally.
- Treat network and permission issues as skill errors, but keep the output schema stable for callers.
