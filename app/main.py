"""EcommerceAgent API 入口。

采用 create_app() 工厂形式，便于测试时注入假的会话存储。
"""

from dotenv import load_dotenv
from fastapi import FastAPI

from app.api.v1.chat import ChatSessionStore, router as chat_router


def create_app(session_store: ChatSessionStore | None = None) -> FastAPI:
    app = FastAPI(
        title="EcommerceAgent",
        version="0.1.0",
        description="基于大语言模型的电商智能客服 Agent API",
    )
    app.state.chat_store = session_store or ChatSessionStore()
    app.include_router(chat_router)

    @app.get("/api/v1/health")
    async def health() -> dict:
        """健康检查接口，返回统一响应结构。"""
        return {"code": 0, "message": "ok", "data": {"status": "ok"}}

    return app


# 本地开发从 .env 读取配置；生产环境直接使用系统环境变量
load_dotenv()
app = create_app()
