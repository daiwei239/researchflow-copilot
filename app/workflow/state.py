import operator
from typing import Annotated, Literal, Optional, TypedDict

# 限制任务类型只有这几种，如果不进行限制的话就会造成工作混乱
TaskType = Literal[
    "document_analysis",
    "github_analysis",
    "jd_analysis",
    "compare_analysis",
    "unknown",
]
class Message(TypedDict):
    role:str
    content:str

class ResearchFlowState(TypedDict):
    user_query: str
    task_type: TaskType
    document_path:Optional[str]
    retrieved_context:str
    # 任务分解规划结果（给document_analysis的PlannerAgent用
    planning_result:str
    # 各子任务结果（给document_analysis的sub-agent用
    summary_result:str
    method_result:str
    strengths_result:str
    limitations_result:str
    conclusion_result:str

    analysis_result:str
    final_report: str
    messages:Annotated[list[Message],operator.add]
    # 原始输入文本，给jd分析这种场景用
    source_text:Optional[str] = None
    # github仓库链接（加入到github_analysis用）
    repo_url:Optional[str]
    # 抓取到的readme内容 
    repo_readme:str

def build_initial_state(
        user_query:str,
        document_path:Optional[str]=None,
        source_text:Optional[str] = None,
        repo_url:Optional[str] = None
)->ResearchFlowState:
    return{
    "user_query": user_query,
    "task_type": "unknown",
    "source_text":source_text,
    "document_path": document_path,
    "retrieved_context": "",
    "analysis_result": "",
    "planning_result": "",

    "summary_result": "",
    "method_result": "",
    "strengths_result": "",
    "limitations_result": "",
    "conclusion_result": "",

    "final_report": "",
    "repo_url":repo_url,
    "repo_readme":"",
    "messages": [],  
    }