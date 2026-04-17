import os
from dataclasses import dataclass
from dotenv import load_dotenv  
load_dotenv()

@dataclass
class ProjectConfig:
    model_name: str
    api_key: str
    base_url: str
    upload_dir: str
    vector_store_dir: str
    history_db_path: str
    embedding_model: str
    rag_chunk_size: int
    rag_chunk_overlap: int
    rag_top_k: int
    compact_enabled: bool
    compact_trigger_by_message_count: int
    compact_trigger_by_turn_count: int
    compact_max_history_messages: int
    compact_summary_max_chars: int
    default_task_type: str = "unknown"


def get_config()->ProjectConfig:
    return ProjectConfig(
        model_name= os.getenv("MODEL_NAME","GLM-4.5"),
        api_key= os.getenv("API_KEY",""),
        base_url=os.getenv("BASE_URL","https://open.bigmodel.cn/api/paas/v4"),
        upload_dir=os.getenv("UPLOAD_DIR","data/uploads"),
        vector_store_dir=os.getenv("VECTOR_STORE_DIR","data/vector_store"),
        history_db_path = os.getenv("HISTORY_DB_PATH","data/history.db"),
        embedding_model=os.getenv("EMBEDDING_MODEL","embedding-3"),
        rag_chunk_size=int(os.getenv("RAG_CHUNK_SIZE","500")),
        rag_chunk_overlap=int(os.getenv("RAG_CHUNK_OVERLAP","100")),
        rag_top_k=int(os.getenv("RAG_TOP_K","5")),
        compact_enabled=os.getenv("COMPACT_ENABLED", "true").lower() in {"1", "true", "yes", "on"},
        compact_trigger_by_message_count=int(os.getenv("COMPACT_TRIGGER_BY_MESSAGE_COUNT", "20")),
        compact_trigger_by_turn_count=int(os.getenv("COMPACT_TRIGGER_BY_TURN_COUNT", "6")),
        compact_max_history_messages=int(os.getenv("COMPACT_MAX_HISTORY_MESSAGES", "6")),
        compact_summary_max_chars=int(os.getenv("COMPACT_SUMMARY_MAX_CHARS", "2000")),
    )

def ensure_directories()->None:
    config = get_config()
    os.makedirs(config.upload_dir,exist_ok = True)
    os.makedirs(config.vector_store_dir,exist_ok = True)
    # 改动：确保 history.db 所在目录存在
    history_db_dir = os.path.dirname(config.history_db_path)
    if history_db_dir:
        os.makedirs(history_db_dir, exist_ok=True)
