from typing import Literal, Optional

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.workflow.graph import build_graph
from app.workflow.state import build_initial_state


router = APIRouter()


class AnalyzeRequest(BaseModel):
    task: Literal["document", "jd", "github"]
    query: Optional[str] = ""
    document_path: Optional[str] = None
    source_text: Optional[str] = None
    repo_url: Optional[str] = None


class AnalyzeResponse(BaseModel):
    task_type: str
    final_report: str
    messages: list[dict]


@router.post("/analyze", response_model=AnalyzeResponse)
def analyze(request: AnalyzeRequest) -> AnalyzeResponse:
    if request.task == "document":
        if not request.document_path:
            raise HTTPException(status_code=400, detail="document 任务需要 document_path。")

        state = build_initial_state(
            user_query=request.query or "帮我总结一下这篇文档的核心方法和优缺点",
            document_path=request.document_path,
        )

    elif request.task == "jd":
        if not request.source_text:
            raise HTTPException(status_code=400, detail="jd 任务需要 source_text。")

        state = build_initial_state(
            user_query=request.query or "请帮我提取这个岗位的核心要求，并给我一份接下来两个月的准备重点。",
            source_text=request.source_text,
        )

    elif request.task == "github":
        if not request.repo_url:
            raise HTTPException(status_code=400, detail="github 任务需要 repo_url。")

        state = build_initial_state(
            user_query=request.query or "请帮我分析这个仓库的定位、技术栈、是否包含 agent 能力，以及它是否适合拿来学习和写进简历。",
            repo_url=request.repo_url,
        )

    else:
        raise HTTPException(status_code=400, detail="不支持的任务类型。")

    app = build_graph()
    final_state = app.invoke(state)

    return AnalyzeResponse(
        task_type=final_state["task_type"],
        final_report=final_state["final_report"],
        messages=final_state["messages"],
    )