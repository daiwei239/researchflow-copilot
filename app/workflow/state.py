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
    analysis_result:str
    final_report: str
    messages:Annotated[list[Message],operator.add]
    # 原始输入文本，给jd分析这种场景用
    source_text:Optional[str] = None

def build_initial_state(
        user_query:str,
        document_path:Optional[str]=None,
        source_text:Optional[str] = None
)->ResearchFlowState:
    return{
    "user_query": user_query,
    "task_type": "unknown",
    "source_text":source_text,
    "document_path": document_path,
    "retrieved_context": "",
    "analysis_result": "",
    "final_report": "",
    "messages": [],  
    }