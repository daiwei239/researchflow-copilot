from pathlib import Path
from typing import Any, Literal, Optional
from uuid import uuid4

from fastapi import APIRouter, File, Form, HTTPException, Query, UploadFile
from pydantic import BaseModel

from app.config import get_config
from app.memory.resolvers import (
    apply_compare_followup_state,
    apply_document_followup_state,
    apply_github_followup_state,
    inject_compact_summary,
    normalize_document_paths,
    resolve_document_context,
    resolve_followup_context,
)
from app.memory.session_memory_manager import SessionMemoryManager
from app.storage.history_store import (
    get_analysis_record,
    get_latest_record_by_session,
    list_analysis_records,
    save_analysis_record,
)
from app.workflow.graph import build_graph
from app.workflow.state import build_initial_state


router = APIRouter()
session_manager = SessionMemoryManager()


def _normalize_session_id(session_id: Optional[str]) -> Optional[str]:
    if session_id is None:
        return None

    session_id = session_id.strip()
    if not session_id or session_id.lower() == "string":
        return None

    return session_id


class AnalyzeRequest(BaseModel):
    task: Literal["document", "jd", "github"]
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
    subagent_trace_count: int = 0
    updated_at: str


class SessionSnapshotResponse(BaseModel):
    session_id: str
    active_task_type: Optional[str] = None
    active_mode: Optional[str] = None
    current_document_paths: Optional[list[str]] = None
    current_repo_url: Optional[str] = None
    active_state_json: Optional[dict[str, Any]] = None
    latest_record_id: Optional[int] = None
    subagent_trace_count: int = 0
    updated_at: str


class SessionCompactResponse(BaseModel):
    session_id: str
    compact_summary_text: Optional[str] = None
    compacted_history_json: list[dict[str, Any]]
    updated_at: Optional[str] = None


class SessionSubagentDebugResponse(BaseModel):
    session_id: str
    subagent_compact_text: Optional[str] = None
    subagent_memory: dict[str, Any]
    subagent_traces: list[dict[str, Any]]
    updated_at: Optional[str] = None


class SessionSubagentTraceDetailResponse(BaseModel):
    session_id: str
    trace: dict[str, Any]
    updated_at: Optional[str] = None


def _task_to_state_task_type(task: str) -> str:
    mapping = {
        "jd": "jd_analysis",
        "github": "github_analysis",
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
        document_paths = final_state.get("document_paths") or ([document_path] if document_path else None)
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
        state=final_state,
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
        raise HTTPException(status_code=400, detail="Only PDF files are supported")

    safe_name = f"{uuid4().hex}_{Path(original_name).name}"
    save_path = upload_dir / safe_name

    try:
        content = file.file.read()
        save_path.write_bytes(content)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Failed to save uploaded PDF: {exc}") from exc
    finally:
        file.file.close()

    return str(save_path)


@router.post("/analyze", response_model=AnalyzeResponse)
def analyze(request: AnalyzeRequest) -> AnalyzeResponse:
    normalized_session_id = _normalize_session_id(request.session_id)
    session_id = normalized_session_id or uuid4().hex
    session_manager.ensure_session(session_id)

    if request.task == "document":
        request_document_paths = normalize_document_paths(
            document_path=request.document_path,
            document_paths=request.document_paths,
        )
        _, history_record, reusable_state, document_paths = resolve_document_context(
            session_id=normalized_session_id,
            history_record_id=request.history_record_id,
            requested_document_paths=request_document_paths,
            get_analysis_record=get_analysis_record,
            get_latest_record_by_session=get_latest_record_by_session,
            load_reusable_state=session_manager.load_reusable_state,
        )
        compact_state = session_manager.get_compact_summary(normalized_session_id) if normalized_session_id else {}
        reusable_state = inject_compact_summary(reusable_state, compact_state)

        if history_record is not None and history_record.get("session_id"):
            session_id = history_record["session_id"]
            session_manager.ensure_session(session_id)

        document_paths = normalize_document_paths(
            document_path=request.document_path,
            document_paths=document_paths,
            reusable_state=reusable_state,
        )
        if not document_paths:
            raise HTTPException(status_code=400, detail="document task requires document_path or document_paths")

        if len(document_paths) >= 2:
            state = build_initial_state(
                user_query=request.query or "请基于多篇文档给出最小对比分析。",
                document_paths=document_paths,
            )
            if reusable_state:
                apply_compare_followup_state(state, reusable_state, document_paths)
        else:
            state = build_initial_state(
                user_query=request.query or "请基于当前论文内容生成分析结果。",
                document_path=document_paths[0],
                document_paths=document_paths,
            )
            if reusable_state:
                apply_document_followup_state(state, reusable_state, document_paths)

        return _run_workflow(state, session_id=session_id)

    expected_task_type = _task_to_state_task_type(request.task)
    history_record, reusable_state = resolve_followup_context(
        session_id=normalized_session_id,
        expected_task_type=expected_task_type,
        history_record_id=request.history_record_id,
        get_analysis_record=get_analysis_record,
        get_latest_record_by_session=get_latest_record_by_session,
        load_reusable_state=session_manager.load_reusable_state,
    )
    compact_state = session_manager.get_compact_summary(normalized_session_id) if normalized_session_id else {}
    reusable_state = inject_compact_summary(reusable_state, compact_state)

    if history_record is not None and history_record.get("session_id"):
        session_id = history_record["session_id"]
        session_manager.ensure_session(session_id)

    if request.task == "jd":
        source_text = request.source_text or (history_record.get("source_text") if history_record else None)
        if not source_text:
            raise HTTPException(status_code=400, detail="jd task requires source_text")

        state = build_initial_state(
            user_query=request.query or "请基于输入内容完成 JD 分析。",
            source_text=source_text,
        )
        if history_record:
            state["history_record_id"] = history_record.get("id")
            state["followup_mode"] = True
        state["compact_summary"] = reusable_state.get("compact_summary") or ""

    elif request.task == "github":
        repo_url = request.repo_url or reusable_state.get("repo_url")
        if not repo_url:
            raise HTTPException(status_code=400, detail="github task requires repo_url")

        state = build_initial_state(
            user_query=request.query or "请基于当前仓库做分析。",
            repo_url=repo_url,
        )
        if reusable_state:
            apply_github_followup_state(state, reusable_state)

    else:
        raise HTTPException(status_code=400, detail="Unsupported task")

    return _run_workflow(state, session_id=session_id)


@router.post("/analyze-document-upload", response_model=AnalyzeResponse)
def analyze_document_upload(
    file: UploadFile = File(...),
    query: str = Form("请基于当前论文内容生成分析结果。"),
    session_id: Optional[str] = Form(None),
) -> AnalyzeResponse:
    try:
        saved_path = _save_uploaded_pdf(file)
        state = build_initial_state(
            user_query=query,
            document_path=saved_path,
            document_paths=[saved_path],
        )

        normalized_session_id = _normalize_session_id(session_id)
        real_session_id = normalized_session_id or uuid4().hex
        session_manager.ensure_session(real_session_id)

        return _run_workflow(state, session_id=real_session_id)
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"analyze-document-upload failed: {exc}") from exc


@router.get("/history", response_model=list[HistoryListItem])
def get_history(limit: int = Query(20, ge=1, le=100)) -> list[HistoryListItem]:
    records = list_analysis_records(limit=limit)
    return [HistoryListItem(**record) for record in records]


@router.get("/history/{record_id}", response_model=HistoryDetailResponse)
def get_history_detail(record_id: int) -> HistoryDetailResponse:
    record = get_analysis_record(record_id)
    if record is None:
        raise HTTPException(status_code=404, detail="record not found")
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
        subagent_trace_count=len(session.get("subagent_traces", [])),
        updated_at=session["updated_at"],
    )


@router.get("/sessions/{session_id}/snapshot", response_model=SessionSnapshotResponse)
def get_session_snapshot(session_id: str) -> SessionSnapshotResponse:
    session = session_manager.get_session(session_id)
    if session is None:
        raise HTTPException(status_code=404, detail="session_id not found")

    return SessionSnapshotResponse(
        session_id=session["session_id"],
        active_task_type=session.get("active_task_type"),
        active_mode=session.get("active_mode"),
        current_document_paths=session.get("current_document_paths"),
        current_repo_url=session.get("current_repo_url"),
        active_state_json=session.get("active_state"),
        latest_record_id=session.get("latest_record_id"),
        subagent_trace_count=len(session.get("subagent_traces", [])),
        updated_at=session["updated_at"],
    )


@router.get("/sessions/{session_id}/compact", response_model=SessionCompactResponse)
def get_session_compact(session_id: str) -> SessionCompactResponse:
    session = session_manager.get_session(session_id)
    if session is None:
        raise HTTPException(status_code=404, detail="session_id not found")

    compact_state = session_manager.get_compact_summary(session_id)
    return SessionCompactResponse(
        session_id=session_id,
        compact_summary_text=compact_state.get("compact_summary_text") or "",
        compacted_history_json=compact_state.get("compacted_history") or [],
        updated_at=compact_state.get("updated_at"),
    )


@router.get("/sessions/{session_id}/subagents", response_model=SessionSubagentDebugResponse)
def get_session_subagents(session_id: str) -> SessionSubagentDebugResponse:
    session = session_manager.get_session(session_id)
    if session is None:
        raise HTTPException(status_code=404, detail="session_id not found")

    debug_state = session_manager.get_subagent_debug(session_id)
    return SessionSubagentDebugResponse(
        session_id=session_id,
        subagent_compact_text=debug_state.get("subagent_compact_text") or "",
        subagent_memory=debug_state.get("subagent_memory") or {},
        subagent_traces=debug_state.get("subagent_traces") or [],
        updated_at=debug_state.get("updated_at"),
    )


@router.get(
    "/sessions/{session_id}/subagents/{scope_id}",
    response_model=SessionSubagentTraceDetailResponse,
)
def get_session_subagent_trace(session_id: str, scope_id: str) -> SessionSubagentTraceDetailResponse:
    session = session_manager.get_session(session_id)
    if session is None:
        raise HTTPException(status_code=404, detail="session_id not found")

    debug_state = session_manager.get_subagent_debug(session_id)
    traces = debug_state.get("subagent_traces") or []
    trace = next((item for item in traces if item.get("scope_id") == scope_id), None)
    if trace is None:
        raise HTTPException(status_code=404, detail="subagent scope_id not found")

    return SessionSubagentTraceDetailResponse(
        session_id=session_id,
        trace=trace,
        updated_at=debug_state.get("updated_at"),
    )
