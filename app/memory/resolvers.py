from typing import Any, Optional

from fastapi import HTTPException

from app.memory.builders import history_record_to_snapshot


def normalize_document_paths(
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


def inject_compact_summary(
    reusable_state: dict[str, Any],
    compact_state: dict[str, Any],
) -> dict[str, Any]:
    result = dict(reusable_state)
    result["compact_summary"] = compact_state.get("compact_summary_text") or ""
    return result


def apply_document_followup_state(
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


def apply_github_followup_state(
    state: dict[str, Any],
    reusable_state: dict[str, Any],
) -> None:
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


def apply_compare_followup_state(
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


def resolve_followup_context(
    *,
    session_id: Optional[str],
    expected_task_type: str,
    history_record_id: Optional[int],
    get_analysis_record,
    get_latest_record_by_session,
    load_reusable_state,
) -> tuple[dict[str, Any] | None, dict[str, Any]]:
    if history_record_id is not None:
        history_record = get_analysis_record(history_record_id)
        if history_record is None:
            raise HTTPException(status_code=404, detail="history_record_id not found")
        if history_record.get("task_type") != expected_task_type:
            raise HTTPException(status_code=400, detail="history_record_id task_type mismatch")
        return history_record, history_record_to_snapshot(history_record, expected_task_type)

    if not session_id:
        return None, {}

    snapshot = load_reusable_state(session_id)
    if snapshot and snapshot.get("task_type") == expected_task_type:
        return None, snapshot

    history_record = get_latest_record_by_session(session_id=session_id, task_type=expected_task_type)
    if history_record is not None:
        return history_record, history_record_to_snapshot(history_record, expected_task_type)

    return None, {}


def resolve_document_context(
    *,
    session_id: Optional[str],
    history_record_id: Optional[int],
    requested_document_paths: list[str],
    get_analysis_record,
    get_latest_record_by_session,
    load_reusable_state,
) -> tuple[str, dict[str, Any] | None, dict[str, Any], list[str]]:
    if history_record_id is not None:
        history_record = get_analysis_record(history_record_id)
        if history_record is None:
            raise HTTPException(status_code=404, detail="history_record_id not found")

        task_type = history_record.get("task_type")
        if task_type not in {"document_analysis", "compare_analysis"}:
            raise HTTPException(status_code=400, detail="history_record_id task_type mismatch")

        reusable_state = history_record_to_snapshot(history_record, task_type)
        normalized_paths = normalize_document_paths(None, requested_document_paths, reusable_state)
        return task_type, history_record, reusable_state, normalized_paths

    if requested_document_paths:
        task_type = "compare_analysis" if len(requested_document_paths) >= 2 else "document_analysis"
        history_record, reusable_state = resolve_followup_context(
            session_id=session_id,
            expected_task_type=task_type,
            history_record_id=None,
            get_analysis_record=get_analysis_record,
            get_latest_record_by_session=get_latest_record_by_session,
            load_reusable_state=load_reusable_state,
        )
        return task_type, history_record, reusable_state, requested_document_paths

    if not session_id:
        return "document_analysis", None, {}, []

    reusable_state = load_reusable_state(session_id)
    if reusable_state.get("task_type") in {"document_analysis", "compare_analysis"}:
        normalized_paths = normalize_document_paths(None, None, reusable_state)
        return reusable_state["task_type"], None, reusable_state, normalized_paths

    latest_record = get_latest_record_by_session(session_id=session_id)
    if latest_record and latest_record.get("task_type") in {"document_analysis", "compare_analysis"}:
        task_type = latest_record["task_type"]
        reusable_state = history_record_to_snapshot(latest_record, task_type)
        normalized_paths = normalize_document_paths(None, None, reusable_state)
        return task_type, latest_record, reusable_state, normalized_paths

    return "document_analysis", None, {}, []
