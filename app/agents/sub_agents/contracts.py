from typing import Any, TypedDict


class SubagentOutput(TypedDict):
    success: bool
    result_field: str
    result: str
    meta: dict[str, Any]
    error: str | None


def build_subagent_output(
    *,
    agent_name: str,
    result_field: str,
    skill_result: dict[str, Any],
    input_state: dict[str, Any],
) -> SubagentOutput:
    internal_messages = list((skill_result.get("meta") or {}).get("messages", []))
    artifacts = dict((skill_result.get("meta") or {}).get("artifacts", {}) or {})
    evidence = list((skill_result.get("meta") or {}).get("evidence", []) or [])
    status = "completed" if bool(skill_result.get("success", False)) else "failed"
    public_messages = [
        {
            "role": "system",
            "content": (
                f"{agent_name}: isolated subagent execution {status}, "
                f"result_field={result_field}."
            ),
        }
    ]

    return {
        "success": bool(skill_result.get("success", False)),
        "result_field": result_field,
        "result": str(skill_result.get("result", "") or ""),
        "meta": {
            "agent_name": agent_name,
            "input_keys": sorted(input_state.keys()),
            "used_retrieved_context": bool(input_state.get("retrieved_context", "").strip()),
            "used_compact_summary": bool(input_state.get("compact_summary", "").strip()),
            "messages": internal_messages,
            "internal_messages": internal_messages,
            "public_messages": public_messages,
            "artifacts": artifacts,
            "evidence": evidence,
        },
        "error": skill_result.get("error"),
    }
