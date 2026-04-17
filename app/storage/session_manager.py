from app.storage.history_store import (
    create_or_get_session,
    get_session,
    update_session_state,
)


class SessionManager:
    def ensure_session(self, session_id: str):
        return create_or_get_session(session_id)

    def get_session(self, session_id: str):
        return get_session(session_id)

    def update_after_run(
        self,
        session_id: str,
        task_type: str,
        user_query: str,
        record_id: int,
        document_paths: list[str] | None = None,
        repo_url: str | None = None,
        active_mode: str | None = None,
    ) -> None:
        update_session_state(
            session_id=session_id,
            active_task_type=task_type,
            active_mode=active_mode,
            current_document_paths=document_paths,
            current_repo_url=repo_url,
            latest_record_id=record_id,
            latest_user_query=user_query,
            latest_report_id=record_id,
        )
