import json
import sqlite3
from pathlib import Path
from typing import Any

from app.config import get_config


def _get_db_path() -> str:
    config = get_config()
    db_path = Path(config.history_db_path)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    return str(db_path)


def _ensure_columns(conn: sqlite3.Connection) -> None:
    """
    兼容已有老表结构，自动补齐新增字段。
    """
    rows = conn.execute("PRAGMA table_info(analysis_history)").fetchall()
    existing_columns = {row[1] for row in rows}

    required_columns = {
        # ===== 新增：统一会话层 =====
        "session_id": "TEXT",
        "retrieved_context": "TEXT",
        # ===== document_analysis 多阶段字段 =====
        "planning_result": "TEXT",
        "summary_result": "TEXT",
        "method_result": "TEXT",
        "strengths_result": "TEXT",
        "limitations_result": "TEXT",
        "conclusion_result": "TEXT",
        "review_result": "TEXT",

        # ===== GitHub artifact 字段 =====
        "repo_readme": "TEXT",
        "repo_tree": "TEXT",
        "repo_dependency_text": "TEXT",
        "repo_config_text": "TEXT",
    }

    for col, col_type in required_columns.items():
        if col not in existing_columns:
            conn.execute(f"ALTER TABLE analysis_history ADD COLUMN {col} {col_type}")


def _deserialize_session_row(row: sqlite3.Row | None) -> dict[str, Any] | None:
    if row is None:
        return None

    session = dict(row)
    current_document_paths_json = session.pop("current_document_paths_json", None)

    if current_document_paths_json:
        try:
            session["current_document_paths"] = json.loads(current_document_paths_json)
        except json.JSONDecodeError:
            session["current_document_paths"] = []
    else:
        session["current_document_paths"] = None

    return session


def init_history_db() -> None:
    """
    初始化 SQLite 数据库和表，并做轻量字段迁移。
    """
    db_path = _get_db_path()

    conn = sqlite3.connect(db_path)
    try:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS analysis_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id TEXT,
                task_type TEXT NOT NULL,
                user_query TEXT NOT NULL,
                document_path TEXT,
                retrieved_context TEXT,
                source_text TEXT,
                repo_url TEXT,
                planning_result TEXT,
                summary_result TEXT,
                method_result TEXT,
                strengths_result TEXT,
                limitations_result TEXT,
                conclusion_result TEXT,
                review_result TEXT,
                repo_readme TEXT,
                repo_tree TEXT,
                repo_dependency_text TEXT,
                repo_config_text TEXT,
                final_report TEXT NOT NULL,
                messages_json TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
            """
        )

        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS analysis_sessions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id TEXT UNIQUE NOT NULL,
                active_task_type TEXT,
                active_mode TEXT,
                current_document_paths_json TEXT,
                current_repo_url TEXT,
                latest_record_id INTEGER,
                latest_user_query TEXT,
                latest_report_id INTEGER,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
            """
        )

        _ensure_columns(conn)
        conn.commit()
    finally:
        conn.close()


def get_session(session_id: str) -> dict[str, Any] | None:
    db_path = _get_db_path()

    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    try:
        row = conn.execute(
            """
            SELECT
                id,
                session_id,
                active_task_type,
                active_mode,
                current_document_paths_json,
                current_repo_url,
                latest_record_id,
                latest_user_query,
                latest_report_id,
                created_at,
                updated_at
            FROM analysis_sessions
            WHERE session_id = ?
            """,
            (session_id,),
        ).fetchone()

        return _deserialize_session_row(row)
    finally:
        conn.close()


def create_or_get_session(session_id: str) -> dict[str, Any]:
    existing = get_session(session_id)
    if existing is not None:
        return existing

    db_path = _get_db_path()

    conn = sqlite3.connect(db_path)
    try:
        conn.execute(
            """
            INSERT INTO analysis_sessions (
                session_id
            ) VALUES (?)
            """,
            (session_id,),
        )
        conn.commit()
    finally:
        conn.close()

    created = get_session(session_id)
    if created is None:
        raise RuntimeError(f"failed to create session: {session_id}")
    return created


def update_session_state(
    session_id: str,
    active_task_type: str | None = None,
    active_mode: str | None = None,
    current_document_paths: list[str] | None = None,
    current_repo_url: str | None = None,
    latest_record_id: int | None = None,
    latest_user_query: str | None = None,
    latest_report_id: int | None = None,
) -> None:
    create_or_get_session(session_id)

    updates: list[str] = []
    values: list[Any] = []

    if active_task_type is not None:
        updates.append("active_task_type = ?")
        values.append(active_task_type)

    if active_mode is not None:
        updates.append("active_mode = ?")
        values.append(active_mode)

    if current_document_paths is not None:
        updates.append("current_document_paths_json = ?")
        values.append(json.dumps(current_document_paths, ensure_ascii=False))

    if current_repo_url is not None:
        updates.append("current_repo_url = ?")
        values.append(current_repo_url)

    if latest_record_id is not None:
        updates.append("latest_record_id = ?")
        values.append(latest_record_id)

    if latest_user_query is not None:
        updates.append("latest_user_query = ?")
        values.append(latest_user_query)

    if latest_report_id is not None:
        updates.append("latest_report_id = ?")
        values.append(latest_report_id)

    updates.append("updated_at = CURRENT_TIMESTAMP")

    db_path = _get_db_path()

    conn = sqlite3.connect(db_path)
    try:
        conn.execute(
            f"""
            UPDATE analysis_sessions
            SET {", ".join(updates)}
            WHERE session_id = ?
            """,
            (*values, session_id),
        )
        conn.commit()
    finally:
        conn.close()


def save_analysis_record(
    task_type: str,
    user_query: str,
    document_path: str | None,
    retrieved_context: str | None,
    source_text: str | None,
    repo_url: str | None,
    planning_result: str | None,
    summary_result: str | None,
    method_result: str | None,
    strengths_result: str | None,
    limitations_result: str | None,
    conclusion_result: str | None,
    review_result: str | None,
    final_report: str,
    messages: list[dict[str, Any]],
    repo_readme: str | None = None,
    repo_tree: str | None = None,
    repo_dependency_text: str | None = None,
    repo_config_text: str | None = None,
    session_id: str | None = None,
) -> int:
    """
    保存一次分析记录，返回自增 record_id。

    说明：
    - GitHub artifact 参数放在后面，并提供默认值，兼容旧调用方式
    - session_id 也放在最后，兼容旧调用方式
    """
    db_path = _get_db_path()

    conn = sqlite3.connect(db_path)
    try:
        cursor = conn.execute(
    """
    INSERT INTO analysis_history (
        session_id,
        task_type,
        user_query,
        document_path,
        retrieved_context,
        source_text,
        repo_url,
        planning_result,
        summary_result,
        method_result,
        strengths_result,
        limitations_result,
        conclusion_result,
        review_result,
        repo_readme,
        repo_tree,
        repo_dependency_text,
        repo_config_text,
        final_report,
        messages_json
    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """,
    (
        session_id,
        task_type,
        user_query,
        document_path,
        retrieved_context,
        source_text,
        repo_url,
        planning_result,
        summary_result,
        method_result,
        strengths_result,
        limitations_result,
        conclusion_result,
        review_result,
        repo_readme,
        repo_tree,
        repo_dependency_text,
        repo_config_text,
        final_report,
        json.dumps(messages, ensure_ascii=False),
    ),
        )
        
        conn.commit()
        return int(cursor.lastrowid)
    finally:
        conn.close()


def list_analysis_records(limit: int = 20) -> list[dict[str, Any]]:
    """
    获取最近的分析记录列表。
    """
    db_path = _get_db_path()

    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    try:
        rows = conn.execute(
            """
            SELECT
                id,
                session_id,
                task_type,
                user_query,
                document_path,
                source_text,
                repo_url,
                created_at
            FROM analysis_history
            ORDER BY id DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()

        return [dict(row) for row in rows]
    finally:
        conn.close()


def get_analysis_record(record_id: int) -> dict[str, Any] | None:
    """
    根据 record_id 获取单条分析详情。
    """
    db_path = _get_db_path()

    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    try:
        row = conn.execute(
            """
            SELECT
                id,
                session_id,
                task_type,
                user_query,
                document_path,
                retrieved_context,
                source_text,
                repo_url,
                planning_result,
                summary_result,
                method_result,
                strengths_result,
                limitations_result,
                conclusion_result,
                review_result,
                repo_readme,
                repo_tree,
                repo_dependency_text,
                repo_config_text,
                final_report,
                messages_json,
                created_at
            FROM analysis_history
            WHERE id = ?
            """,
            (record_id,),
        ).fetchone()

        if row is None:
            return None

        record = dict(row)
        record["messages"] = json.loads(record.pop("messages_json"))
        return record
    finally:
        conn.close()


def get_latest_record_by_session(
    session_id: str,
    task_type: str | None = None,
) -> dict[str, Any] | None:
    """
    根据 session_id 获取最近一条历史记录。
    可选按 task_type 过滤，比如只取 github_analysis 或 document_analysis。
    """
    db_path = _get_db_path()

    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    try:
        if task_type:
            row = conn.execute(
                """
                SELECT
                    id,
                    session_id,
                    task_type,
                    user_query,
                    document_path,
                    retrieved_context,
                    source_text,
                    repo_url,
                    planning_result,
                    summary_result,
                    method_result,
                    strengths_result,
                    limitations_result,
                    conclusion_result,
                    review_result,
                    repo_readme,
                    repo_tree,
                    repo_dependency_text,
                    repo_config_text,
                    final_report,
                    messages_json,
                    created_at
                FROM analysis_history
                WHERE session_id = ? AND task_type = ?
                ORDER BY id DESC
                LIMIT 1
                """,
                (session_id, task_type),
            ).fetchone()
        else:
            row = conn.execute(
                """
                SELECT
                    id,
                    session_id,
                    task_type,
                    user_query,
                    document_path,
                    source_text,
                    repo_url,
                    planning_result,
                    summary_result,
                    method_result,
                    strengths_result,
                    limitations_result,
                    conclusion_result,
                    review_result,
                    repo_readme,
                    repo_tree,
                    repo_dependency_text,
                    repo_config_text,
                    final_report,
                    messages_json,
                    created_at
                FROM analysis_history
                WHERE session_id = ?
                ORDER BY id DESC
                LIMIT 1
                """,
                (session_id,),
            ).fetchone()

        if row is None:
            return None

        record = dict(row)
        record["messages"] = json.loads(record.pop("messages_json"))
        return record
    finally:
        conn.close()
