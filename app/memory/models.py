from typing import Any, Optional, TypedDict


class SessionSnapshot(TypedDict, total=False):
    task_type: str
    active_mode: Optional[str]
    document_paths: Optional[list[str]]
    document_path: Optional[str]
    retrieved_context: str
    summary_result: str
    method_result: str
    strengths_result: str
    limitations_result: str
    conclusion_result: str
    review_result: str
    repo_url: Optional[str]
    repo_readme: str
    repo_tree: str
    repo_dependency_text: str
    repo_config_text: str
    compare_summary_result: str
    compare_dimensions_result: str
    compare_conclusion_result: str
    latest_record_id: Optional[int]


class CompactSummaryState(TypedDict, total=False):
    compact_summary_text: str
    compacted_history: list[dict[str, Any]]
    updated_at: Optional[str]


class ReusableMemoryState(TypedDict, total=False):
    task_type: str
    active_mode: Optional[str]
    document_paths: Optional[list[str]]
    document_path: Optional[str]
    retrieved_context: str
    summary_result: str
    method_result: str
    strengths_result: str
    limitations_result: str
    conclusion_result: str
    review_result: str
    repo_url: Optional[str]
    repo_readme: str
    repo_tree: str
    repo_dependency_text: str
    repo_config_text: str
    compare_summary_result: str
    compare_dimensions_result: str
    compare_conclusion_result: str
    latest_record_id: Optional[int]
    compact_summary: str


class RestoreContextResult(TypedDict):
    task_type: str
    history_record: dict[str, Any] | None
    reusable_state: ReusableMemoryState
    document_paths: list[str]
