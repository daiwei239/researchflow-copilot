import operator
from typing import Annotated, Literal, Optional, TypedDict


TaskType = Literal[
    "document_analysis",
    "github_analysis",
    "jd_analysis",
    "compare_analysis",
    "unknown",
]


class Message(TypedDict):
    role: str
    content: str


class ResearchFlowState(TypedDict):
    user_query: str
    source_text: Optional[str]
    repo_url: Optional[str]

    repo_readme: str
    repo_tree: str
    repo_dependency_text: str
    repo_config_text: str

    task_type: TaskType

    document_path: Optional[str]
    document_paths: Optional[list[str]]

    retrieved_context: str
    planning_result: str

    summary_result: str
    method_result: str
    strengths_result: str
    limitations_result: str
    conclusion_result: str
    compare_summary_result: str
    compare_dimensions_result: str
    compare_conclusion_result: str

    review_result: str
    analysis_result: str
    final_report: str
    compact_summary: str

    messages: Annotated[list[Message], operator.add]
    subagent_traces: Annotated[list[dict], operator.add]

    history_record_id: Optional[int]
    followup_mode: bool


def build_initial_state(
    user_query: str,
    document_path: Optional[str] = None,
    document_paths: Optional[list[str]] = None,
    source_text: Optional[str] = None,
    repo_url: Optional[str] = None,
) -> ResearchFlowState:
    return {
        "user_query": user_query,
        "source_text": source_text,
        "repo_url": repo_url,
        "repo_readme": "",
        "repo_tree": "",
        "repo_dependency_text": "",
        "repo_config_text": "",
        "task_type": "unknown",
        "document_path": document_path,
        "document_paths": document_paths,
        "retrieved_context": "",
        "planning_result": "",
        "summary_result": "",
        "method_result": "",
        "strengths_result": "",
        "limitations_result": "",
        "conclusion_result": "",
        "compare_summary_result": "",
        "compare_dimensions_result": "",
        "compare_conclusion_result": "",
        "review_result": "",
        "analysis_result": "",
        "final_report": "",
        "compact_summary": "",
        "messages": [],
        "subagent_traces": [],
        "history_record_id": None,
        "followup_mode": False,
    }
