from app.skills.base import BaseSkill
from app.skills.types import SkillResult
from app.tools.github_fetcher import fetch_github_repo_info


class GithubFetchSkill(BaseSkill):
    name = "github_fetch_skill"
    description = (
        "Fetch repository README, tree preview, dependency files, and config files "
        "from a GitHub repository URL."
    )
    version = "0.1.0"
    skill_type = "internal"
    supported_tasks = ["github_analysis", "repository_fetch", "repo_context_build"]

    def run(self, **kwargs) -> SkillResult:
        repo_url = (kwargs.get("repo_url") or "").strip()
        messages = []

        try:
            if not repo_url:
                messages.append(
                    {
                        "role": "system",
                        "content": "GithubFetchSkill: missing repo_url, returning empty repository artifacts.",
                    }
                )
                return {
                    "success": True,
                    "result": {
                        "repo_readme": "",
                        "repo_tree": "",
                        "repo_dependency_text": "",
                        "repo_config_text": "",
                    },
                    "meta": {
                        "repo_url": repo_url,
                        "messages": messages,
                    },
                    "error": None,
                }

            repo_info = fetch_github_repo_info(repo_url)
            messages.append(
                {
                    "role": "system",
                    "content": "GithubFetchSkill: fetched repository artifacts from GitHub.",
                }
            )

            return {
                "success": True,
                "result": {
                    "repo_readme": repo_info.get("repo_readme", ""),
                    "repo_tree": repo_info.get("repo_tree", ""),
                    "repo_dependency_text": repo_info.get("repo_dependency_text", ""),
                    "repo_config_text": repo_info.get("repo_config_text", ""),
                },
                "meta": {
                    "repo_url": repo_url,
                    "messages": messages,
                },
                "error": None,
            }

        except Exception as exc:
            messages.append(
                {
                    "role": "system",
                    "content": f"GithubFetchSkill: execution failed: {exc}",
                }
            )
            return {
                "success": False,
                "result": {
                    "repo_readme": "",
                    "repo_tree": "",
                    "repo_dependency_text": "",
                    "repo_config_text": "",
                },
                "meta": {
                    "repo_url": repo_url,
                    "messages": messages,
                },
                "error": str(exc),
            }
