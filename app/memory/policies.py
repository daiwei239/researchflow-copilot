from typing import Any


SNAPSHOT_REUSABLE_FIELDS: set[str] = {
    "task_type",
    "active_mode",
    "document_paths",
    "document_path",
    "retrieved_context",
    "summary_result",
    "method_result",
    "strengths_result",
    "limitations_result",
    "conclusion_result",
    "review_result",
    "repo_url",
    "repo_readme",
    "repo_tree",
    "repo_dependency_text",
    "repo_config_text",
    "compare_summary_result",
    "compare_dimensions_result",
    "compare_conclusion_result",
    "latest_record_id",
}


def default_active_mode(task_type: str, active_mode: str | None = None) -> str | None:
    if active_mode is not None:
        return active_mode

    mapping = {
        "document_analysis": "single_document",
        "github_analysis": "github_analysis",
        "compare_analysis": "multi_document_compare",
    }
    return mapping.get(task_type)


def filter_reusable_state(snapshot: dict[str, Any] | None) -> dict[str, Any]:
    if not snapshot:
        return {}
    return {
        key: value
        for key, value in snapshot.items()
        if key in SNAPSHOT_REUSABLE_FIELDS
    }
