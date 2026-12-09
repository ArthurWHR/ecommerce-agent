"""EcommerceAgent API 入口。

第一阶段只提供健康检查接口，用于验证服务骨架可运行。
"""

from fastapi import FastAPI

app = FastAPI(
    title="EcommerceAgent",
    version="0.1.0",
    description="基于大语言模型的电商智能客服 Agent API",
)


@app.get("/api/v1/health")
async def health() -> dict:
    """健康检查接口，返回统一响应结构。"""
    return {"code": 0, "message": "ok", "data": {"status": "ok"}}
