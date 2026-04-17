from openai import OpenAI

from app.config import get_config
from app.skills.internal.github_fetch_skill.skill import GithubFetchSkill
from app.workflow.state import ResearchFlowState


def _truncate_text(
    text: str,
    max_chars: int,
    suffix: str = "\n\n[truncated]",
) -> str:
    if not text:
        return ""
    if len(text) <= max_chars:
        return text
    return text[:max_chars] + suffix


def run_github_analysis_agent(state: ResearchFlowState) -> dict:
    repo_url = state.get("repo_url", "") or ""
    user_query = state.get("user_query", "") or state.get("user_input", "") or ""
    compact_summary = (state.get("compact_summary", "") or "").strip()

    repo_readme = state.get("repo_readme", "") or ""
    repo_tree = state.get("repo_tree", "") or ""
    repo_dependency_text = state.get("repo_dependency_text", "") or ""
    repo_config_text = state.get("repo_config_text", "") or ""

    has_existing_artifacts = any(
        [
            repo_readme.strip(),
            repo_tree.strip(),
            repo_dependency_text.strip(),
            repo_config_text.strip(),
        ]
    )
    artifact_source = "history" if has_existing_artifacts else "fetcher"

    if not has_existing_artifacts:
        if not repo_url.strip():
            return {
                "repo_url": repo_url,
                "analysis_result": "GitHubAnalysisAgent: repo_url is empty and no reusable artifacts are available.",
                "messages": [
                    {
                        "role": "system",
                        "content": "GitHubAnalysisAgent: repo_url missing, cannot fetch repository artifacts.",
                    }
                ],
            }

        try:
            skill = GithubFetchSkill()
            skill_result = skill.run(repo_url=repo_url)
            repo_info = skill_result.get("result") or {}
            if not skill_result.get("success", False):
                raise RuntimeError(skill_result.get("error") or "GithubFetchSkill failed")

            repo_readme = repo_info.get("repo_readme", "")
            repo_tree = repo_info.get("repo_tree", "")
            repo_dependency_text = repo_info.get("repo_dependency_text", "")
            repo_config_text = repo_info.get("repo_config_text", "")
        except Exception as exc:
            return {
                "repo_url": repo_url,
                "analysis_result": f"GitHubAnalysisAgent failed while fetching repository artifacts: {exc}",
                "messages": [
                    {
                        "role": "system",
                        "content": f"GitHubAnalysisAgent: artifact fetch failed: {exc}",
                    }
                ],
            }

    repo_readme = _truncate_text(repo_readme, 12000, "\n\n[README truncated]")
    repo_tree = _truncate_text(repo_tree, 6000, "\n\n[repo tree truncated]")
    repo_dependency_text = _truncate_text(repo_dependency_text, 6000, "\n\n[dependency text truncated]")
    repo_config_text = _truncate_text(repo_config_text, 6000, "\n\n[config text truncated]")

    if not any(
        [
            repo_readme.strip(),
            repo_tree.strip(),
            repo_dependency_text.strip(),
            repo_config_text.strip(),
        ]
    ):
        return {
            "repo_url": repo_url,
            "repo_readme": repo_readme,
            "repo_tree": repo_tree,
            "repo_dependency_text": repo_dependency_text,
            "repo_config_text": repo_config_text,
            "analysis_result": "GitHubAnalysisAgent: repository artifacts are empty after fetch/reuse.",
            "messages": [
                {
                    "role": "system",
                    "content": "GitHubAnalysisAgent: no repository artifacts available for analysis.",
                }
            ],
        }

    config = get_config()
    client = OpenAI(
        api_key=config.api_key,
        base_url=config.base_url,
    )
    followup_mode = bool(state.get("history_record_id")) or bool(state.get("followup_mode"))

    system_prompt = """
You are a GitHub repository analysis agent.
Analyze the repository using README, tree, dependency text, and config text.
Return a JSON object with these fields:
{
  "project_summary": "...",
  "tech_stack": "...",
  "agent_features": "...",
  "learning_value": "...",
  "resume_value": "...",
  "limitations": "...",
  "highlights": ["...", "...", "..."],
  "interview_points": ["...", "...", "..."],
  "improvement_directions": ["...", "...", "..."],
  "difficulty_level": "...",
  "suitable_for": "..."
}
""".strip()

    user_prompt = f"""
User query:
{user_query or "Please analyze the repository."}

Follow-up mode:
{"true" if followup_mode else "false"}

Repository URL:
{repo_url or "-"}

README:
{repo_readme or "-"}

Repository tree:
{repo_tree or "-"}

Dependency text:
{repo_dependency_text or "-"}

Config text:
{repo_config_text or "-"}

Compact session summary:
{compact_summary or "-"}

Return JSON only.
""".strip()

    try:
        response = client.chat.completions.create(
            model=config.model_name,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            temperature=0.2,
        )
        analysis_result = (response.choices[0].message.content or "").strip()

        return {
            "repo_url": repo_url,
            "repo_readme": repo_readme,
            "repo_tree": repo_tree,
            "repo_dependency_text": repo_dependency_text,
            "repo_config_text": repo_config_text,
            "analysis_result": analysis_result,
            "messages": [
                {
                    "role": "system",
                    "content": (
                        "GitHubAnalysisAgent: generated analysis with "
                        f"artifact_source={artifact_source}, "
                        f"compact_summary_used={'yes' if compact_summary else 'no'}."
                    ),
                }
            ],
        }
    except Exception as exc:
        return {
            "repo_url": repo_url,
            "repo_readme": repo_readme,
            "repo_tree": repo_tree,
            "repo_dependency_text": repo_dependency_text,
            "repo_config_text": repo_config_text,
            "analysis_result": f"GitHubAnalysisAgent failed during analysis: {exc}",
            "messages": [
                {
                    "role": "system",
                    "content": f"GitHubAnalysisAgent: analysis failed: {exc}",
                }
            ],
        }
