from pathlib import Path
from typing import Literal, Optional
from uuid import uuid4

from fastapi import APIRouter, File, Form, HTTPException, Query, UploadFile
from pydantic import BaseModel

from app.config import get_config
from app.storage.session_manager import SessionManager
from app.storage.history_store import (
    get_analysis_record,
    get_latest_record_by_session,
    list_analysis_records,
    save_analysis_record,
)
from app.workflow.graph import build_graph
from app.workflow.state import build_initial_state


router = APIRouter()
session_manager = SessionManager()


# ===== 新增：规范化 session_id，避免 Swagger 默认 "string" 污染会话 =====
def _normalize_session_id(session_id: Optional[str]) -> Optional[str]:
    if session_id is None:
        return None

    session_id = session_id.strip()
    if not session_id or session_id.lower() == "string":
        return None

    return session_id


class AnalyzeRequest(BaseModel):
    task: Literal["document", "jd", "github", "compare"]
    query: Optional[str] = ""
    document_path: Optional[str] = None
    document_paths: Optional[list[str]] = None
    source_text: Optional[str] = None
    repo_url: Optional[str] = None
    history_record_id: Optional[int] = None
    session_id: Optional[str] = None


class AnalyzeResponse(BaseModel):
    record_id: int
    session_id: str
    task_type: str
    final_report: str
    messages: list[dict]


class HistoryListItem(BaseModel):
    id: int
    session_id: Optional[str] = None
    task_type: str
    user_query: str
    document_path: Optional[str] = None
    source_text: Optional[str] = None
    repo_url: Optional[str] = None
    created_at: str


class HistoryDetailResponse(BaseModel):
    id: int
    session_id: Optional[str] = None
    task_type: str
    user_query: str
    document_path: Optional[str] = None
    retrieved_context: Optional[str] = None
    source_text: Optional[str] = None
    repo_url: Optional[str] = None

    planning_result: Optional[str] = None
    summary_result: Optional[str] = None
    method_result: Optional[str] = None
    strengths_result: Optional[str] = None
    limitations_result: Optional[str] = None
    conclusion_result: Optional[str] = None
    review_result: Optional[str] = None

    repo_readme: Optional[str] = None
    repo_tree: Optional[str] = None
    repo_dependency_text: Optional[str] = None
    repo_config_text: Optional[str] = None

    final_report: str
    messages: list[dict]
    created_at: str


class SessionDetailResponse(BaseModel):
    session_id: str
    active_task_type: Optional[str] = None
    active_mode: Optional[str] = None
    current_document_paths: Optional[list[str]] = None
    current_repo_url: Optional[str] = None
    latest_record_id: Optional[int] = None
    latest_user_query: Optional[str] = None
    updated_at: str


def _task_to_state_task_type(task: str) -> str:
    mapping = {
        "document": "document_analysis",
        "jd": "jd_analysis",
        "github": "github_analysis",
        "compare": "compare_analysis",
    }
    return mapping[task]


def _run_workflow(state, session_id: str) -> AnalyzeResponse:
    app = build_graph()
    final_state = app.invoke(state)

    record_id = save_analysis_record(
        session_id=session_id,
        task_type=final_state["task_type"],
        user_query=final_state["user_query"],
        document_path=final_state.get("document_path"),
        retrieved_context=final_state.get("retrieved_context"),
        source_text=final_state.get("source_text"),
        repo_url=final_state.get("repo_url"),
        planning_result=final_state.get("planning_result"),
        summary_result=final_state.get("summary_result"),
        method_result=final_state.get("method_result"),
        strengths_result=final_state.get("strengths_result"),
        limitations_result=final_state.get("limitations_result"),
        conclusion_result=final_state.get("conclusion_result"),
        review_result=final_state.get("review_result"),
        repo_readme=final_state.get("repo_readme"),
        repo_tree=final_state.get("repo_tree"),
        repo_dependency_text=final_state.get("repo_dependency_text"),
        repo_config_text=final_state.get("repo_config_text"),
        final_report=final_state["final_report"],
        messages=final_state["messages"],
    )

    task_type = final_state["task_type"]
    document_path = final_state.get("document_path")
    document_paths = None
    repo_url = None
    active_mode = None

    if task_type == "github_analysis":
        repo_url = final_state.get("repo_url")
        active_mode = "github_analysis"
    elif task_type == "document_analysis":
        active_mode = "single_document"
        document_paths = [document_path] if document_path else None
    elif task_type == "compare_analysis":
        active_mode = "multi_document_compare"
        document_paths = final_state.get("document_paths")

    session_manager.update_after_run(
        session_id=session_id,
        task_type=task_type,
        user_query=final_state["user_query"],
        record_id=record_id,
        document_paths=document_paths,
        repo_url=repo_url,
        active_mode=active_mode,
    )

    return AnalyzeResponse(
        record_id=record_id,
        session_id=session_id,
        task_type=task_type,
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
    normalized_session_id = _normalize_session_id(request.session_id)
    session_id = normalized_session_id or uuid4().hex
    session_manager.ensure_session(session_id)
    expected_task_type = _task_to_state_task_type(request.task)

    history_record = None

    # 1. history_record_id 优先级最高
    if request.history_record_id is not None:
        history_record = get_analysis_record(request.history_record_id)
        if history_record is None:
            raise HTTPException(status_code=404, detail="history_record_id 对应的历史记录不存在。")

        if history_record.get("task_type") != expected_task_type:
            raise HTTPException(
                status_code=400,
                detail=f"history_record_id 对应记录不是 {expected_task_type}。"
            )

        # 如果用户没显式传有效 session_id，就沿用历史记录里的 session_id
        session_id = history_record.get("session_id") or session_id

    # 2. 否则按 session_id 找同任务最近记录
    elif normalized_session_id:
        history_record = get_latest_record_by_session(
            session_id=normalized_session_id,
            task_type=expected_task_type,
        )

    if request.task == "document":
        document_path = request.document_path or (history_record.get("document_path") if history_record else None)

        if not document_path:
            raise HTTPException(
                status_code=400,
                detail="document 任务需要 document_path，或者提供一个有效的 history_record_id / session_id。"
            )

        state = build_initial_state(
            user_query=request.query or "帮我总结一下这篇文档的核心方法和优缺点",
            document_path=document_path,
        )

        # ===== document follow-up：恢复历史上下文 =====
        if history_record:
            state["history_record_id"] = history_record.get("id")
            state["followup_mode"] = True
            state["retrieved_context"] = history_record.get("retrieved_context") or ""
            state["planning_result"] = history_record.get("planning_result") or ""
            state["summary_result"] = history_record.get("summary_result") or ""
            state["method_result"] = history_record.get("method_result") or ""
            state["strengths_result"] = history_record.get("strengths_result") or ""
            state["limitations_result"] = history_record.get("limitations_result") or ""
            state["conclusion_result"] = history_record.get("conclusion_result") or ""
            state["review_result"] = history_record.get("review_result") or ""

    elif request.task == "compare":
        document_paths = request.document_paths

        if not document_paths or len(document_paths) < 2:
            raise HTTPException(
                status_code=400,
                detail="compare 任务需要 document_paths，且至少包含 2 个文档路径。",
            )

        state = build_initial_state(
            user_query=request.query or "请对这些文档进行对比分析，并给出总结结论。",
            document_paths=document_paths,
        )

    elif request.task == "jd":
        source_text = request.source_text or (history_record.get("source_text") if history_record else None)

        if not source_text:
            raise HTTPException(
                status_code=400,
                detail="jd 任务需要 source_text，或者提供一个有效的 history_record_id / session_id。"
            )

        state = build_initial_state(
            user_query=request.query or "请帮我提取这个岗位的核心要求，并给我一份接下来两个月的准备重点。",
            source_text=source_text,
        )

        if history_record:
            state["history_record_id"] = history_record.get("id")
            state["followup_mode"] = True

    elif request.task == "github":
        repo_url = request.repo_url or (history_record.get("repo_url") if history_record else None)

        if not repo_url:
            raise HTTPException(
                status_code=400,
                detail="github 任务需要 repo_url，或者提供一个有效的 history_record_id / session_id。"
            )

        state = build_initial_state(
            user_query=request.query or "请帮我分析这个仓库的定位、技术栈、是否包含 agent 能力，以及它是否适合拿来学习和写进简历。",
            repo_url=repo_url,
        )

        if history_record:
            state["repo_readme"] = history_record.get("repo_readme") or ""
            state["repo_tree"] = history_record.get("repo_tree") or ""
            state["repo_dependency_text"] = history_record.get("repo_dependency_text") or ""
            state["repo_config_text"] = history_record.get("repo_config_text") or ""
            state["history_record_id"] = history_record.get("id")
            state["followup_mode"] = True

    else:
        raise HTTPException(status_code=400, detail="不支持的任务类型。")

    return _run_workflow(state, session_id=session_id)


@router.post("/analyze-document-upload", response_model=AnalyzeResponse)
def analyze_document_upload(
    file: UploadFile = File(...),
    query: str = Form("帮我总结一下这篇文档的核心方法和优缺点"),
    session_id: Optional[str] = Form(None),
) -> AnalyzeResponse:
    try:
        saved_path = _save_uploaded_pdf(file)

        state = build_initial_state(
            user_query=query,
            document_path=saved_path,
        )

        normalized_session_id = _normalize_session_id(session_id)
        real_session_id = normalized_session_id or uuid4().hex
        session_manager.ensure_session(real_session_id)

        return _run_workflow(state, session_id=real_session_id)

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


@router.get("/sessions/{session_id}", response_model=SessionDetailResponse)
def get_session_detail(session_id: str) -> SessionDetailResponse:
    session = session_manager.get_session(session_id)
    if session is None:
        raise HTTPException(status_code=404, detail="session_id not found")

    return SessionDetailResponse(
        session_id=session["session_id"],
        active_task_type=session.get("active_task_type"),
        active_mode=session.get("active_mode"),
        current_document_paths=session.get("current_document_paths"),
        current_repo_url=session.get("current_repo_url"),
        latest_record_id=session.get("latest_record_id"),
        latest_user_query=session.get("latest_user_query"),
        updated_at=session["updated_at"],
    )
