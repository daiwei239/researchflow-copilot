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
    # 用户提问
    user_query: str

    # 原始输入文本（给 JD 分析这种场景用）
    source_text: Optional[str]

    # GitHub 仓库链接（给 github_analysis 用）
    repo_url: Optional[str]


    # GitHub artifact
    repo_readme: str
    repo_tree: str
    repo_dependency_text: str
    repo_config_text: str

    # 任务类型
    task_type: TaskType

    # 文档路径（给 PDF 场景用）
    document_path: Optional[str]
    document_paths: Optional[list[str]]

    # 检索出来的上下文（给文档分析场景用）
    retrieved_context: str

    # 任务分解规划结果（给 document_analysis 的 PlannerAgent 用）
    planning_result: str

    # 各子任务结果（给 document_analysis 的 sub-agents 用）
    summary_result: str
    method_result: str
    strengths_result: str
    limitations_result: str
    conclusion_result: str
    compare_summary_result: str
    compare_dimensions_result: str
    compare_conclusion_result: str

    # Reviewer / Critic 结果
    review_result: str

    # 分析阶段输出（保留给 jd / github 等单链分支继续用）
    analysis_result: str

    # 最终报告
    final_report: str

    # 过程消息
    messages: Annotated[list[Message], operator.add]
    
    history_record_id: Optional[int]
    followup_mode: bool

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
        "messages": [],
        "history_record_id": None,
        "followup_mode": False,
        
        "history_record_id": None,
        "followup_mode": False,
    }
