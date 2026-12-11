"""聊天接口与会话存储。

第一版会话保存在进程内存中：进程重启后会话丢失，
Phase 3 改为数据库持久化。
"""

from collections.abc import Callable
from uuid import uuid4

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from app.agent.core import Agent, AgentError
from app.llm.base import BaseLLMProvider, LLMError
from app.llm.factory import create_provider

CODE_OK = 0
CODE_CONFIG_ERROR = 1000
CODE_LLM_ERROR = 1001
CODE_AGENT_ERROR = 1002

ProviderFactory = Callable[[str | None], BaseLLMProvider]


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, description="用户消息")
    session_id: str | None = Field(default=None, description="会话 ID，不传则新建")
    provider: str | None = Field(default=None, description="模型供应商，仅新建会话时生效")


class ChatSessionStore:
    """保存 session_id → Agent 的映射（仅内存）。"""

    def __init__(self, provider_factory: ProviderFactory = create_provider) -> None:
        self._provider_factory = provider_factory
        self._agents: dict[str, Agent] = {}

    def get_or_create(
        self,
        session_id: str | None,
        provider_name: str | None,
    ) -> tuple[str, Agent]:
        session_key = session_id or uuid4().hex
        agent = self._agents.get(session_key)
        if agent is None:
            provider = self._provider_factory(provider_name)
            agent = Agent(provider=provider)
            self._agents[session_key] = agent
        return session_key, agent


router = APIRouter(prefix="/api/v1", tags=["chat"])


def _error(status_code: int, code: int, message: str) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content={"code": code, "message": message, "data": None},
    )


@router.post("/chat")
async def chat(payload: ChatRequest, request: Request):
    store: ChatSessionStore = request.app.state.chat_store

    try:
        session_id, agent = store.get_or_create(payload.session_id, payload.provider)
    except ValueError as exc:
        return _error(500, CODE_CONFIG_ERROR, str(exc))

    try:
        response = await agent.run(payload.message)
    except LLMError as exc:
        return _error(502, CODE_LLM_ERROR, str(exc))
    except AgentError as exc:
        return _error(500, CODE_AGENT_ERROR, str(exc))

    return {
        "code": CODE_OK,
        "message": "ok",
        "data": {
            "session_id": session_id,
            "reply": response.content,
            "model": response.model,
            "provider": agent.provider.name,
            "steps": agent.state.steps,
        },
    }
