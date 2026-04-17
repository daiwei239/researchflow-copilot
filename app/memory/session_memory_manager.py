from typing import Any

from app.memory.builders import build_snapshot
from app.memory.context_compact_manager import ContextCompactManager
from app.memory.policies import filter_reusable_state
from app.storage.history_store import (
    create_or_get_session,
    get_session,
    update_session_state,
)


class SessionMemoryManager:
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
        return filter_reusable_state(snapshot)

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

    def get_subagent_debug(self, session_id: str) -> dict[str, Any]:
        session = get_session(session_id)
        if session is None:
            return {}
        return {
            "subagent_traces": session.get("subagent_traces", []),
            "subagent_memory": session.get("subagent_memory", {}),
            "subagent_compact_text": session.get("subagent_compact_text") or "",
            "updated_at": session.get("updated_at"),
        }

    def _build_subagent_memory_payload(
        self,
        state: dict[str, Any] | None = None,
    ) -> tuple[list[dict[str, Any]], dict[str, Any], str]:
        traces = list((state or {}).get("subagent_traces", []) or [])
        grouped: dict[str, dict[str, Any]] = {}

        for trace in traces:
            agent_name = str(trace.get("agent_name") or "unknown_subagent")
            bucket = grouped.setdefault(
                agent_name,
                {
                    "count": 0,
                    "success_count": 0,
                    "latest_scope_id": None,
                    "latest_reusable_summary": "",
                    "latest_artifact_keys": [],
                },
            )
            bucket["count"] += 1
            if trace.get("success"):
                bucket["success_count"] += 1
            bucket["latest_scope_id"] = trace.get("scope_id")
            bucket["latest_reusable_summary"] = trace.get("reusable_summary", "")
            bucket["latest_artifact_keys"] = trace.get("artifact_keys", [])

        compact_parts = []
        for agent_name, bucket in grouped.items():
            compact_parts.append(
                f"{agent_name}: count={bucket['count']}, success={bucket['success_count']}, "
                f"latest_scope_id={bucket['latest_scope_id']}, summary={bucket['latest_reusable_summary']}"
            )

        return traces[-20:], grouped, "\n".join(compact_parts)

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
        snapshot = build_snapshot(
            task_type=task_type,
            state=state or {},
            record_id=record_id,
            document_paths=document_paths,
            repo_url=repo_url,
            active_mode=active_mode,
        )
        subagent_traces, subagent_memory, subagent_compact_text = (
            self._build_subagent_memory_payload(state)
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
            subagent_traces=subagent_traces,
            subagent_memory=subagent_memory,
            subagent_compact_text=subagent_compact_text,
        )
        self.maybe_compact(session_id)
