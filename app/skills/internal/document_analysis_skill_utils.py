from typing import Any, Callable

from app.skills.types import SkillResult
from app.workflow.state import build_initial_state


AgentRunner = Callable[[dict[str, Any]], dict[str, Any]]


def build_document_skill_state(**kwargs) -> dict[str, Any]:
    state = build_initial_state(
        user_query=kwargs.get("user_query", ""),
        document_path=kwargs.get("document_path"),
    )

    state["task_type"] = "document_analysis"
    state["retrieved_context"] = kwargs.get("retrieved_context", "") or ""
    state["planning_result"] = kwargs.get("planning_result", "") or ""
    state["summary_result"] = kwargs.get("summary_result", "") or ""
    state["method_result"] = kwargs.get("method_result", "") or ""
    state["strengths_result"] = kwargs.get("strengths_result", "") or ""
    state["limitations_result"] = kwargs.get("limitations_result", "") or ""
    state["conclusion_result"] = kwargs.get("conclusion_result", "") or ""
    state["review_result"] = kwargs.get("review_result", "") or ""
    state["compact_summary"] = kwargs.get("compact_summary", "") or ""
    return state


def run_document_agent_skill(
    *,
    agent_runner: AgentRunner,
    result_field: str,
    skill_name: str,
    **kwargs,
) -> SkillResult:
    state = build_document_skill_state(**kwargs)

    try:
        agent_result = agent_runner(state)
        messages = agent_result.get("messages", [])
        result_text = agent_result.get(result_field, "")

        return {
            "success": True,
            "result": result_text,
            "meta": {
                "skill_name": skill_name,
                "result_field": result_field,
                "messages": messages,
            },
            "error": None,
        }
    except Exception as exc:
        return {
            "success": False,
            "result": "",
            "meta": {
                "skill_name": skill_name,
                "result_field": result_field,
                "messages": [
                    {
                        "role": "system",
                        "content": f"{skill_name}: execution failed: {exc}",
                    }
                ],
            },
            "error": str(exc),
        }
