from fastapi import FastAPI

from app.api.routes import router
from app.config import ensure_directories
from app.storage.history_store import init_history_db


def create_app() -> FastAPI:
    ensure_directories()
    init_history_db()

    app = FastAPI(
        title="ResearchFlow Copilot API",
        version="0.2.0",
        description="基于 LangGraph 的多任务研究与项目分析助理 API",
    )

    @app.get("/")
    def root():
        return {
            "message": "ResearchFlow Copilot API is running.",
            "docs": "/docs",
        }

    app.include_router(router)

    return app


app = create_app()