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


def init_history_db() -> None:
    """
    初始化 SQLite 数据库和表。
    """
    db_path = _get_db_path()

    conn = sqlite3.connect(db_path)
    try:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS analysis_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                task_type TEXT NOT NULL,
                user_query TEXT NOT NULL,
                document_path TEXT,
                source_text TEXT,
                repo_url TEXT,
                final_report TEXT NOT NULL,
                messages_json TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        conn.commit()
    finally:
        conn.close()


def save_analysis_record(
    task_type: str,
    user_query: str,
    document_path: str | None,
    source_text: str | None,
    repo_url: str | None,
    final_report: str,
    messages: list[dict[str, Any]],
) -> int:
    """
    保存一次分析记录，返回自增 record_id。
    """
    db_path = _get_db_path()

    conn = sqlite3.connect(db_path)
    try:
        cursor = conn.execute(
            """
            INSERT INTO analysis_history (
                task_type,
                user_query,
                document_path,
                source_text,
                repo_url,
                final_report,
                messages_json
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                task_type,
                user_query,
                document_path,
                source_text,
                repo_url,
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
                task_type,
                user_query,
                document_path,
                source_text,
                repo_url,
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