from pathlib import Path
from typing import Any, Literal, Optional
from uuid import uuid4

from fastapi import APIRouter, File, Form, HTTPException, Query, UploadFile
from pydantic import BaseModel

from app.config import get_config
from app.storage.history_store import (
    get_analysis_record,
    get_latest_record_by_session,
    list_analysis_records,
    save_analysis_record,
)
from app.storage.session_manager import SessionManager
from app.workflow.graph import build_graph
from app.workflow.state import build_initial_state


router = APIRouter()
session_manager = SessionManager()


def _normalize_session_id(session_id: Optional[str]) -> Optional[str]:
    if session_id is None:
        return None

    session_id = session_id.strip()
    if not session_id or session_id.lower() == "string":
        return None

    return session_id


def _normalize_document_paths(
    document_path: Optional[str],
    document_paths: Optional[list[str]],
    reusable_state: Optional[dict[str, Any]] = None,
) -> list[str]:
    normalized_paths: list[str] = []

    if document_paths:
        normalized_paths.extend(path for path in document_paths if path)
    elif document_path:
        normalized_paths.append(document_path)
    elif reusable_state:
        snapshot_paths = reusable_state.get("document_paths") or []
        normalized_paths.extend(path for path in snapshot_paths if path)

        snapshot_document_path = reusable_state.get("document_path")
        if snapshot_document_path and not normalized_paths:
            normalized_paths.append(snapshot_document_path)

    deduped_paths: list[str] = []
    for path in normalized_paths:
        if path not in deduped_paths:
            deduped_paths.append(path)

    return deduped_paths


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
    updated_at: str


class SessionSnapshotResponse(BaseModel):
    session_id: str
    active_task_type: Optional[str] = None
    active_mode: Optional[str] = None
    current_document_paths: Optional[list[str]] = None
    current_repo_url: Optional[str] = None
    active_state_json: Optional[dict[str, Any]] = None
    latest_record_id: Optional[int] = None
    updated_at: str


class SessionCompactResponse(BaseModel):
    session_id: str
    compact_summary_text: Optional[str] = None
    compacted_history_json: list[dict[str, Any]]
    updated_at: Optional[str] = None


def _task_to_state_task_type(task: str) -> str:
    mapping = {
        "jd": "jd_analysis",
        "github": "github_analysis",
    }
    return mapping[task]


def _apply_document_followup_state(
    state: dict[str, Any],
    reusable_state: dict[str, Any],
    document_paths: list[str],
) -> None:
    state["document_path"] = document_paths[0] if document_paths else state.get("document_path")
    state["document_paths"] = document_paths or None
    state["retrieved_context"] = reusable_state.get("retrieved_context") or ""
    state["summary_result"] = reusable_state.get("summary_result") or ""
    state["method_result"] = reusable_state.get("method_result") or ""
    state["strengths_result"] = reusable_state.get("strengths_result") or ""
    state["limitations_result"] = reusable_state.get("limitations_result") or ""
    state["conclusion_result"] = reusable_state.get("conclusion_result") or ""
    state["review_result"] = reusable_state.get("review_result") or ""
    state["compact_summary"] = reusable_state.get("compact_summary") or state.get("compact_summary", "")
    state["followup_mode"] = True

    latest_record_id = reusable_state.get("latest_record_id")
    if latest_record_id is not None:
        state["history_record_id"] = latest_record_id


def _apply_github_followup_state(state: dict[str, Any], reusable_state: dict[str, Any]) -> None:
    state["repo_url"] = reusable_state.get("repo_url") or state.get("repo_url")
    state["repo_readme"] = reusable_state.get("repo_readme") or ""
    state["repo_tree"] = reusable_state.get("repo_tree") or ""
    state["repo_dependency_text"] = reusable_state.get("repo_dependency_text") or ""
    state["repo_config_text"] = reusable_state.get("repo_config_text") or ""
    state["compact_summary"] = reusable_state.get("compact_summary") or state.get("compact_summary", "")
    state["followup_mode"] = True

    latest_record_id = reusable_state.get("latest_record_id")
    if latest_record_id is not None:
        state["history_record_id"] = latest_record_id


def _apply_compare_followup_state(
    state: dict[str, Any],
    reusable_state: dict[str, Any],
    document_paths: list[str],
) -> None:
    state["document_paths"] = document_paths or state.get("document_paths")
    state["compare_summary_result"] = reusable_state.get("compare_summary_result") or ""
    state["compare_dimensions_result"] = reusable_state.get("compare_dimensions_result") or ""
    state["compare_conclusion_result"] = reusable_state.get("compare_conclusion_result") or ""
    state["compact_summary"] = reusable_state.get("compact_summary") or state.get("compact_summary", "")
    state["followup_mode"] = True

    latest_record_id = reusable_state.get("latest_record_id")
    if latest_record_id is not None:
        state["history_record_id"] = latest_record_id


def _history_record_to_snapshot(record: dict[str, Any], task_type: str) -> dict[str, Any]:
    if task_type == "document_analysis":
        document_path = record.get("document_path")
        return {
            "task_type": task_type,
            "active_mode": "single_document",
            "document_paths": [document_path] if document_path else None,
            "document_path": document_path,
            "retrieved_context": record.get("retrieved_context") or "",
            "summary_result": record.get("summary_result") or "",
            "method_result": record.get("method_result") or "",
            "strengths_result": record.get("strengths_result") or "",
            "limitations_result": record.get("limitations_result") or "",
            "conclusion_result": record.get("conclusion_result") or "",
            "review_result": record.get("review_result") or "",
            "latest_record_id": record.get("id"),
        }

    if task_type == "github_analysis":
        return {
            "task_type": task_type,
            "active_mode": "github_analysis",
            "repo_url": record.get("repo_url"),
            "repo_readme": record.get("repo_readme") or "",
            "repo_tree": record.get("repo_tree") or "",
            "repo_dependency_text": record.get("repo_dependency_text") or "",
            "repo_config_text": record.get("repo_config_text") or "",
            "latest_record_id": record.get("id"),
        }

    if task_type == "compare_analysis":
        return {
            "task_type": task_type,
            "active_mode": "multi_document_compare",
            "document_paths": record.get("document_paths"),
            "compare_summary_result": record.get("compare_summary_result") or "",
            "compare_dimensions_result": record.get("compare_dimensions_result") or "",
            "compare_conclusion_result": record.get("compare_conclusion_result") or "",
            "latest_record_id": record.get("id"),
        }

    return {
        "task_type": task_type,
        "latest_record_id": record.get("id"),
    }


def _resolve_followup_context(
    session_id: Optional[str],
    expected_task_type: str,
    history_record_id: Optional[int],
) -> tuple[dict[str, Any] | None, dict[str, Any]]:
    if history_record_id is not None:
        history_record = get_analysis_record(history_record_id)
        if history_record is None:
            raise HTTPException(status_code=404, detail="history_record_id not found")
        if history_record.get("task_type") != expected_task_type:
            raise HTTPException(status_code=400, detail="history_record_id task_type mismatch")
        return history_record, _history_record_to_snapshot(history_record, expected_task_type)

    if not session_id:
        return None, {}

    snapshot = session_manager.load_reusable_state(session_id)
    if snapshot and snapshot.get("task_type") == expected_task_type:
        return None, snapshot

    history_record = get_latest_record_by_session(session_id=session_id, task_type=expected_task_type)
    if history_record is not None:
        return history_record, _history_record_to_snapshot(history_record, expected_task_type)

    return None, {}


def _inject_compact_summary(
    reusable_state: dict[str, Any],
    compact_state: dict[str, Any],
) -> dict[str, Any]:
    result = dict(reusable_state)
    result["compact_summary"] = compact_state.get("compact_summary_text") or ""
    return result


def _resolve_document_context(
    session_id: Optional[str],
    history_record_id: Optional[int],
    requested_document_paths: list[str],
) -> tuple[str, dict[str, Any] | None, dict[str, Any], list[str]]:
    if history_record_id is not None:
        history_record = get_analysis_record(history_record_id)
        if history_record is None:
            raise HTTPException(status_code=404, detail="history_record_id not found")

        task_type = history_record.get("task_type")
        if task_type not in {"document_analysis", "compare_analysis"}:
            raise HTTPException(status_code=400, detail="history_record_id task_type mismatch")

        reusable_state = _history_record_to_snapshot(history_record, task_type)
        normalized_paths = _normalize_document_paths(None, requested_document_paths, reusable_state)
        return task_type, history_record, reusable_state, normalized_paths

    if requested_document_paths:
        task_type = "compare_analysis" if len(requested_document_paths) >= 2 else "document_analysis"
        history_record, reusable_state = _resolve_followup_context(
            session_id=session_id,
            expected_task_type=task_type,
            history_record_id=None,
        )
        return task_type, history_record, reusable_state, requested_document_paths

    if not session_id:
        return "document_analysis", None, {}, []

    reusable_state = session_manager.load_reusable_state(session_id)
    if reusable_state.get("task_type") in {"document_analysis", "compare_analysis"}:
        normalized_paths = _normalize_document_paths(None, None, reusable_state)
        return reusable_state["task_type"], None, reusable_state, normalized_paths

    latest_record = get_latest_record_by_session(session_id=session_id)
    if latest_record and latest_record.get("task_type") in {"document_analysis", "compare_analysis"}:
        task_type = latest_record["task_type"]
        reusable_state = _history_record_to_snapshot(latest_record, task_type)
        normalized_paths = _normalize_document_paths(None, None, reusable_state)
        return task_type, latest_record, reusable_state, normalized_paths

    return "document_analysis", None, {}, []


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
        request_document_paths = _normalize_document_paths(
            document_path=request.document_path,
            document_paths=request.document_paths,
        )
        expected_task_type, history_record, reusable_state, document_paths = _resolve_document_context(
            session_id=normalized_session_id,
            history_record_id=request.history_record_id,
            requested_document_paths=request_document_paths,
        )
        compact_state = session_manager.get_compact_summary(session_id) if normalized_session_id else {}
        reusable_state = _inject_compact_summary(reusable_state, compact_state)

        if history_record is not None and history_record.get("session_id"):
            session_id = history_record["session_id"]
            session_manager.ensure_session(session_id)

        document_paths = _normalize_document_paths(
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
                _apply_compare_followup_state(state, reusable_state, document_paths)
        else:
            state = build_initial_state(
                user_query=request.query or "请基于当前论文内容生成分析结果。",
                document_path=document_paths[0],
                document_paths=document_paths,
            )
            if reusable_state:
                _apply_document_followup_state(state, reusable_state, document_paths)

        return _run_workflow(state, session_id=session_id)

    expected_task_type = _task_to_state_task_type(request.task)
    history_record, reusable_state = _resolve_followup_context(
        session_id=normalized_session_id,
        expected_task_type=expected_task_type,
        history_record_id=request.history_record_id,
    )
    compact_state = session_manager.get_compact_summary(session_id) if normalized_session_id else {}
    reusable_state = _inject_compact_summary(reusable_state, compact_state)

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
            _apply_github_followup_state(state, reusable_state)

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
