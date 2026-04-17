from typing import Any

from app.storage.context_compact_manager import ContextCompactManager
from app.storage.history_store import (
    create_or_get_session,
    get_session,
    update_session_state,
)


class SessionManager:
    def __init__(self) -> None:
        self.compact_manager = ContextCompactManager()

    def ensure_session(self, session_id: str):
        return create_or_get_session(session_id)

    def get_session(self, session_id: str):
        return get_session(session_id)

    def get_snapshot(self, session_id: str) -> dict[str, Any] | None:
        session = get_session(session_id)
        if session is None:
            return None
        return session.get("active_state")

    def update_snapshot(self, session_id: str, snapshot: dict[str, Any]) -> None:
        update_session_state(session_id=session_id, active_state=snapshot)

    def load_reusable_state(self, session_id: str) -> dict[str, Any]:
        snapshot = self.get_snapshot(session_id)
        if not snapshot:
            return {}

        reusable_fields = {
            "task_type",
            "active_mode",
            "document_paths",
            "document_path",
            "retrieved_context",
            "summary_result",
            "method_result",
            "strengths_result",
            "limitations_result",
            "conclusion_result",
            "review_result",
            "repo_url",
            "repo_readme",
            "repo_tree",
            "repo_dependency_text",
            "repo_config_text",
            "compare_summary_result",
            "compare_dimensions_result",
            "compare_conclusion_result",
            "latest_record_id",
        }
        return {
            key: value
            for key, value in snapshot.items()
            if key in reusable_fields
        }

    def maybe_compact(self, session_id: str) -> None:
        if not self.compact_manager.should_compact(session_id):
            return

        compact_payload = self.compact_manager.build_compact_summary(session_id)
        self.compact_manager.save_compact_summary(
            session_id=session_id,
            summary_text=compact_payload.get("summary_text", ""),
            compacted_history=compact_payload.get("compacted_history", []),
        )

    def get_compact_summary(self, session_id: str) -> dict[str, Any]:
        return self.compact_manager.load_compact_state(session_id)

    def _build_snapshot(
        self,
        task_type: str,
        state: dict[str, Any],
        record_id: int,
        document_paths: list[str] | None = None,
        repo_url: str | None = None,
        active_mode: str | None = None,
    ) -> dict[str, Any]:
        if task_type == "document_analysis":
            return {
                "task_type": task_type,
                "active_mode": active_mode or "single_document",
                "document_paths": document_paths,
                "document_path": state.get("document_path"),
                "retrieved_context": state.get("retrieved_context", ""),
                "summary_result": state.get("summary_result", ""),
                "method_result": state.get("method_result", ""),
                "strengths_result": state.get("strengths_result", ""),
                "limitations_result": state.get("limitations_result", ""),
                "conclusion_result": state.get("conclusion_result", ""),
                "review_result": state.get("review_result", ""),
                "latest_record_id": record_id,
            }

        if task_type == "github_analysis":
            return {
                "task_type": task_type,
                "active_mode": active_mode or "github_analysis",
                "repo_url": repo_url or state.get("repo_url"),
                "repo_readme": state.get("repo_readme", ""),
                "repo_tree": state.get("repo_tree", ""),
                "repo_dependency_text": state.get("repo_dependency_text", ""),
                "repo_config_text": state.get("repo_config_text", ""),
                "latest_record_id": record_id,
            }

        if task_type == "compare_analysis":
            return {
                "task_type": task_type,
                "active_mode": active_mode or "multi_document_compare",
                "document_paths": document_paths or state.get("document_paths"),
                "compare_summary_result": state.get("compare_summary_result", ""),
                "compare_dimensions_result": state.get("compare_dimensions_result", ""),
                "compare_conclusion_result": state.get("compare_conclusion_result", ""),
                "latest_record_id": record_id,
            }

        return {
            "task_type": task_type,
            "active_mode": active_mode,
            "latest_record_id": record_id,
        }

    def update_after_run(
        self,
        session_id: str,
        task_type: str,
        user_query: str,
        record_id: int,
        document_paths: list[str] | None = None,
        repo_url: str | None = None,
        active_mode: str | None = None,
        state: dict[str, Any] | None = None,
    ) -> None:
        snapshot = self._build_snapshot(
            task_type=task_type,
            state=state or {},
            record_id=record_id,
            document_paths=document_paths,
            repo_url=repo_url,
            active_mode=active_mode,
        )
        update_session_state(
            session_id=session_id,
            active_task_type=task_type,
            active_mode=active_mode,
            current_document_paths=document_paths,
            current_repo_url=repo_url,
            latest_record_id=record_id,
            latest_user_query=user_query,
            latest_report_id=record_id,
            active_state=snapshot,
        )
        self.maybe_compact(session_id)
