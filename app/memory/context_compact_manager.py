from typing import Any

from app.config import get_config
from app.storage.history_store import (
    get_session,
    list_analysis_records_by_session,
    update_session_state,
)


def _bool_mark(value: Any) -> str:
    if isinstance(value, str):
        return "yes" if value.strip() else "no"
    return "yes" if value else "no"


class ContextCompactManager:
    def should_compact(self, session_id: str) -> bool:
        config = get_config()
        if not config.compact_enabled:
            return False

        records = list_analysis_records_by_session(session_id)
        if not records:
            return False

        total_messages = sum(len(record.get("messages", [])) for record in records)
        total_turns = len(records)
        return (
            total_messages >= config.compact_trigger_by_message_count
            or total_turns >= config.compact_trigger_by_turn_count
        )

    def build_compact_summary(self, session_id: str) -> dict[str, Any]:
        config = get_config()
        session = get_session(session_id) or {}
        records = list_analysis_records_by_session(session_id)

        if not records:
            return {
                "summary_text": "",
                "compacted_history": [],
            }

        keep_count = max(config.compact_max_history_messages, 0)
        compacted_history = (
            records[:-keep_count]
            if keep_count and len(records) > keep_count
            else ([] if len(records) <= keep_count else records)
        )
        recent_records = records[-keep_count:] if keep_count else []

        active_state = session.get("active_state") or {}
        active_task_type = session.get("active_task_type") or active_state.get("task_type") or ""
        active_mode = session.get("active_mode") or active_state.get("active_mode") or ""
        document_paths = session.get("current_document_paths") or active_state.get("document_paths") or []
        repo_url = session.get("current_repo_url") or active_state.get("repo_url") or ""

        recent_questions = [
            record.get("user_query", "")
            for record in records[-3:]
            if record.get("user_query")
        ]
        recent_conclusions: list[str] = []
        for record in records[-3:]:
            for key in (
                "conclusion_result",
                "compare_conclusion_result",
                "analysis_result",
                "final_report",
            ):
                text = record.get(key)
                if text:
                    recent_conclusions.append(str(text)[:240])
                    break

        summary_lines = [
            f"task_type={active_task_type}",
            f"active_mode={active_mode}",
            f"repo_url={repo_url or '-'}",
            f"document_paths={document_paths or []}",
            "reusable_state:",
            f"- document.retrieved_context_exists={_bool_mark(active_state.get('retrieved_context'))}",
            f"- document.summary_result_exists={_bool_mark(active_state.get('summary_result'))}",
            f"- document.method_result_exists={_bool_mark(active_state.get('method_result'))}",
            f"- document.conclusion_result_exists={_bool_mark(active_state.get('conclusion_result'))}",
            f"- github.repo_readme_exists={_bool_mark(active_state.get('repo_readme'))}",
            f"- github.repo_tree_exists={_bool_mark(active_state.get('repo_tree'))}",
            f"- github.repo_dependency_text_exists={_bool_mark(active_state.get('repo_dependency_text'))}",
            f"- github.repo_config_text_exists={_bool_mark(active_state.get('repo_config_text'))}",
            f"- compare.compare_summary_result_exists={_bool_mark(active_state.get('compare_summary_result'))}",
            f"- compare.compare_dimensions_result_exists={_bool_mark(active_state.get('compare_dimensions_result'))}",
            f"- compare.compare_conclusion_result_exists={_bool_mark(active_state.get('compare_conclusion_result'))}",
            f"recent_user_queries={recent_questions}",
            f"recent_key_conclusions={recent_conclusions}",
            f"recent_preserved_record_ids={[record.get('id') for record in recent_records]}",
        ]
        summary_text = "\n".join(summary_lines)[: config.compact_summary_max_chars]

        compacted_history_payload = [
            {
                "id": record.get("id"),
                "task_type": record.get("task_type"),
                "user_query": record.get("user_query"),
                "document_path": record.get("document_path"),
                "repo_url": record.get("repo_url"),
                "conclusion_result": record.get("conclusion_result"),
                "summary_result": record.get("summary_result"),
                "method_result": record.get("method_result"),
                "created_at": record.get("created_at"),
            }
            for record in compacted_history
        ]

        return {
            "summary_text": summary_text,
            "compacted_history": compacted_history_payload,
        }

    def save_compact_summary(
        self,
        session_id: str,
        summary_text: str,
        compacted_history: list[dict[str, Any]],
    ) -> None:
        update_session_state(
            session_id=session_id,
            compact_summary_text=summary_text,
            compacted_history=compacted_history,
        )

    def load_compact_state(self, session_id: str) -> dict[str, Any]:
        session = get_session(session_id)
        if session is None:
            return {}

        return {
            "compact_summary_text": session.get("compact_summary_text") or "",
            "compacted_history": session.get("compacted_history") or [],
            "updated_at": session.get("updated_at"),
        }
