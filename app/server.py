from fastapi import FastAPI

from app.config import ensure_directories
from app.api.routes import router


def create_app() -> FastAPI:
    ensure_directories()

    app = FastAPI(
        title="ResearchFlow Copilot API",
        version="0.1.0",
        description="基于 LangGraph 的多任务研究与项目分析助理 API",
    )

    app.include_router(router)

    return app


app = create_app()