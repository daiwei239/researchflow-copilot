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
    default_task_type: str = "unknown"


def get_config()->ProjectConfig:
    return ProjectConfig(
        model_name= os.getenv("MODEL_NAME","GLM-4.5"),
        api_key= os.getenv("API_KEY",""),
        base_url=os.getenv("BASE_URL","https://open.bigmodel.cn/api/paas/v4"),
        upload_dir=os.getenv("UPLOAD_DIR","data/uploads"),
        vector_store_dir=os.getenv("VECTOR_STORE_DIR","data/vector_store"),
        history_db_path = os.getenv("HISTORY_DB_PATH","data/history.db"),
    )

def ensure_directories()->None:
    config = get_config()
    os.makedirs(config.upload_dir,exist_ok = True)
    os.makedirs(config.vector_store_dir,exist_ok = True)
    # 改动：确保 history.db 所在目录存在
    history_db_dir = os.path.dirname(config.history_db_path)
    if history_db_dir:
        os.makedirs(history_db_dir, exist_ok=True)