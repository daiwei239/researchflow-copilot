from typing import Any

from app.memory.policies import default_active_mode


def build_snapshot(
    task_type: str,
    state: dict[str, Any],
    record_id: int,
    document_paths: list[str] | None = None,
    repo_url: str | None = None,
    active_mode: str | None = None,
) -> dict[str, Any]:
    resolved_active_mode = default_active_mode(task_type, active_mode)

    if task_type == "document_analysis":
        return {
            "task_type": task_type,
            "active_mode": resolved_active_mode,
            "document_paths": document_paths,
            "document_path": state.get("document_path"),
            "retrieved_context": state.get("retrieved_context", ""),
            "summary_result": state.get("summary_result", ""),
            "method_result": state.get("method_result", ""),
            "strengths_result": state.get("strengths_result", ""),
            "limitations_result": state.get("limitations_result", ""),
            "conclusion_result": state.get("conclusion_result", ""),
            "review_result": state.get("review_result", ""),
            "subagent_trace_count": len(state.get("subagent_traces", []) or []),
            "latest_record_id": record_id,
        }

    if task_type == "github_analysis":
        return {
            "task_type": task_type,
            "active_mode": resolved_active_mode,
            "repo_url": repo_url or state.get("repo_url"),
            "repo_readme": state.get("repo_readme", ""),
            "repo_tree": state.get("repo_tree", ""),
            "repo_dependency_text": state.get("repo_dependency_text", ""),
            "repo_config_text": state.get("repo_config_text", ""),
            "subagent_trace_count": len(state.get("subagent_traces", []) or []),
            "latest_record_id": record_id,
        }

    if task_type == "compare_analysis":
        return {
            "task_type": task_type,
            "active_mode": resolved_active_mode,
            "document_paths": document_paths or state.get("document_paths"),
            "compare_summary_result": state.get("compare_summary_result", ""),
            "compare_dimensions_result": state.get("compare_dimensions_result", ""),
            "compare_conclusion_result": state.get("compare_conclusion_result", ""),
            "subagent_trace_count": len(state.get("subagent_traces", []) or []),
            "latest_record_id": record_id,
        }

    return {
        "task_type": task_type,
        "active_mode": resolved_active_mode,
        "subagent_trace_count": len(state.get("subagent_traces", []) or []),
        "latest_record_id": record_id,
    }


def history_record_to_snapshot(record: dict[str, Any], task_type: str) -> dict[str, Any]:
    if task_type == "document_analysis":
        document_path = record.get("document_path")
        return {
            "task_type": task_type,
            "active_mode": "single_document",
            "document_paths": [document_path] if document_path else None,
            "document_path": document_path,
            "retrieved_context": record.get("retrieved_context") or "",
            "summary_result": record.get("summary_result") or "",
            "method_result": record.get("method_result") or "",
            "strengths_result": record.get("strengths_result") or "",
            "limitations_result": record.get("limitations_result") or "",
            "conclusion_result": record.get("conclusion_result") or "",
            "review_result": record.get("review_result") or "",
            "latest_record_id": record.get("id"),
        }

    if task_type == "github_analysis":
        return {
            "task_type": task_type,
            "active_mode": "github_analysis",
            "repo_url": record.get("repo_url"),
            "repo_readme": record.get("repo_readme") or "",
            "repo_tree": record.get("repo_tree") or "",
            "repo_dependency_text": record.get("repo_dependency_text") or "",
            "repo_config_text": record.get("repo_config_text") or "",
            "latest_record_id": record.get("id"),
        }

    if task_type == "compare_analysis":
        return {
            "task_type": task_type,
            "active_mode": "multi_document_compare",
            "document_paths": record.get("document_paths"),
            "compare_summary_result": record.get("compare_summary_result") or "",
            "compare_dimensions_result": record.get("compare_dimensions_result") or "",
            "compare_conclusion_result": record.get("compare_conclusion_result") or "",
            "latest_record_id": record.get("id"),
        }

    return {
        "task_type": task_type,
        "latest_record_id": record.get("id"),
    }
