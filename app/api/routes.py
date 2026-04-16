from pathlib import Path
from typing import Literal, Optional
from uuid import uuid4

from fastapi import APIRouter, File, Form, HTTPException, Query, UploadFile
from pydantic import BaseModel

from app.config import get_config
from app.storage.history_store import (
    get_analysis_record,
    list_analysis_records,
    save_analysis_record,
)
from app.workflow.graph import build_graph
from app.workflow.state import build_initial_state


router = APIRouter()


class AnalyzeRequest(BaseModel):
    task: Literal["document", "jd", "github"]
    query: Optional[str] = ""
    document_path: Optional[str] = None
    source_text: Optional[str] = None
    repo_url: Optional[str] = None
    history_record_id: Optional[int] = None


class AnalyzeResponse(BaseModel):
    record_id: int
    task_type: str
    final_report: str
    messages: list[dict]


class HistoryListItem(BaseModel):
    id: int
    task_type: str
    user_query: str
    document_path: Optional[str] = None
    source_text: Optional[str] = None
    repo_url: Optional[str] = None
    created_at: str


class HistoryDetailResponse(BaseModel):
    id: int
    task_type: str
    user_query: str
    document_path: Optional[str] = None
    source_text: Optional[str] = None
    repo_url: Optional[str] = None

    planning_result: Optional[str] = None
    summary_result: Optional[str] = None
    method_result: Optional[str] = None
    strengths_result: Optional[str] = None
    limitations_result: Optional[str] = None
    conclusion_result: Optional[str] = None
    review_result: Optional[str] = None

    # ===== 新增：GitHub artifact 详情字段 =====
    repo_readme: Optional[str] = None
    repo_tree: Optional[str] = None
    repo_dependency_text: Optional[str] = None
    repo_config_text: Optional[str] = None

    final_report: str
    messages: list[dict]
    created_at: str


def _run_workflow(state) -> AnalyzeResponse:
    app = build_graph()
    final_state = app.invoke(state)

    print("\n=== final_state keys ===")
    print(final_state.keys())

    print("\n=== github artifact in final_state ===")
    print("repo_url:", final_state.get("repo_url"))
    print("repo_readme is None:", final_state.get("repo_readme") is None)
    print("repo_tree is None:", final_state.get("repo_tree") is None)
    print("repo_dependency_text is None:", final_state.get("repo_dependency_text") is None)
    print("repo_config_text is None:", final_state.get("repo_config_text") is None)

    if final_state.get("repo_readme"):
        print("repo_readme length:", len(final_state["repo_readme"]))
    if final_state.get("repo_tree"):
        print("repo_tree length:", len(final_state["repo_tree"]))
    if final_state.get("repo_dependency_text"):
        print("repo_dependency_text length:", len(final_state["repo_dependency_text"]))
    if final_state.get("repo_config_text"):
        print("repo_config_text length:", len(final_state["repo_config_text"]))

    record_id = save_analysis_record(
        task_type=final_state["task_type"],
        user_query=final_state["user_query"],
        document_path=final_state.get("document_path"),
        source_text=final_state.get("source_text"),
        repo_url=final_state.get("repo_url"),
        planning_result=final_state.get("planning_result"),
        summary_result=final_state.get("summary_result"),
        method_result=final_state.get("method_result"),
        strengths_result=final_state.get("strengths_result"),
        limitations_result=final_state.get("limitations_result"),
        conclusion_result=final_state.get("conclusion_result"),
        review_result=final_state.get("review_result"),

        # ===== 新增：把 GitHub artifact 一起存入 SQLite =====
        repo_readme=final_state.get("repo_readme"),
        repo_tree=final_state.get("repo_tree"),
        repo_dependency_text=final_state.get("repo_dependency_text"),
        repo_config_text=final_state.get("repo_config_text"),

        final_report=final_state["final_report"],
        messages=final_state["messages"],
    )

    return AnalyzeResponse(
        record_id=record_id,
        task_type=final_state["task_type"],
        final_report=final_state["final_report"],
        messages=final_state["messages"],
    )


def _save_uploaded_pdf(file: UploadFile) -> str:
    config = get_config()
    upload_dir = Path(config.upload_dir)
    upload_dir.mkdir(parents=True, exist_ok=True)

    original_name = file.filename or "uploaded.pdf"
    suffix = Path(original_name).suffix.lower()

    if suffix != ".pdf":
        raise HTTPException(status_code=400, detail="当前仅支持上传 PDF 文件。")

    safe_name = f"{uuid4().hex}_{Path(original_name).name}"
    save_path = upload_dir / safe_name

    try:
        content = file.file.read()
        save_path.write_bytes(content)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"保存上传文件失败：{str(e)}")
    finally:
        file.file.close()

    return str(save_path)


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
        # ===== 新增：支持基于历史记录继续追问 =====
        history_record = None

        if request.history_record_id is not None:
            history_record = get_analysis_record(request.history_record_id)
            if history_record is None:
                raise HTTPException(status_code=404, detail="history_record_id 对应的历史记录不存在。")

            if history_record.get("task_type") != "github_analysis":
                raise HTTPException(status_code=400, detail="history_record_id 对应记录不是 github_analysis。")

        # repo_url 优先用本次请求，其次回退到历史记录
        repo_url = request.repo_url or (history_record.get("repo_url") if history_record else None)

        if not repo_url:
            raise HTTPException(
                status_code=400,
                detail="github 任务需要 repo_url，或者提供一个有效的 history_record_id。"
            )

        state = build_initial_state(
            user_query=request.query or "请帮我分析这个仓库的定位、技术栈、是否包含 agent 能力，以及它是否适合拿来学习和写进简历。",
            repo_url=repo_url,
        )

        # ===== 新增：如果有历史记录，就把 GitHub artifact 回填进 state =====
        if history_record:
            state["repo_readme"] = history_record.get("repo_readme") or ""
            state["repo_tree"] = history_record.get("repo_tree") or ""
            state["repo_dependency_text"] = history_record.get("repo_dependency_text") or ""
            state["repo_config_text"] = history_record.get("repo_config_text") or ""

            # 这两个字段是为了让 agent 知道这是追问模式
            state["history_record_id"] = request.history_record_id
            state["followup_mode"] = True

    else:
        raise HTTPException(status_code=400, detail="不支持的任务类型。")

    return _run_workflow(state)


@router.post("/analyze-document-upload", response_model=AnalyzeResponse)
def analyze_document_upload(
    file: UploadFile = File(...),
    query: str = Form("帮我总结一下这篇文档的核心方法和优缺点"),
) -> AnalyzeResponse:
    try:
        saved_path = _save_uploaded_pdf(file)

        state = build_initial_state(
            user_query=query,
            document_path=saved_path,
        )

        return _run_workflow(state)

    except HTTPException:
        raise
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(
            status_code=500,
            detail=f"analyze-document-upload 执行失败：{str(e)}"
        )


@router.get("/history", response_model=list[HistoryListItem])
def get_history(limit: int = Query(20, ge=1, le=100)) -> list[HistoryListItem]:
    records = list_analysis_records(limit=limit)
    return [HistoryListItem(**record) for record in records]


@router.get("/history/{record_id}", response_model=HistoryDetailResponse)
def get_history_detail(record_id: int) -> HistoryDetailResponse:
    record = get_analysis_record(record_id)
    if record is None:
        raise HTTPException(status_code=404, detail="记录不存在。")

    return HistoryDetailResponse(**record)