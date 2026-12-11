from fastapi.testclient import TestClient

from app.api.v1.chat import ChatSessionStore
from app.llm.base import BaseLLMProvider, LLMError
from app.llm.schemas import LLMResponse, Role
from app.main import create_app


class EchoProvider(BaseLLMProvider):
    """把最后一条用户消息原样回显，并记录每次收到的历史。"""

    name = "echo"

    def __init__(self) -> None:
        self.calls: list[list] = []

    async def chat(self, messages, tools=None) -> LLMResponse:
        self.calls.append(list(messages))
        user_messages = [m for m in messages if m.role == Role.USER]
        return LLMResponse(content=f"echo: {user_messages[-1].content}", model="fake-model")


class BrokenProvider(BaseLLMProvider):
    name = "broken"

    async def chat(self, messages, tools=None) -> LLMResponse:
        raise LLMError("模型调用超时")


def make_client() -> tuple[TestClient, list[EchoProvider], list[str | None]]:
    created: list[EchoProvider] = []
    requested_names: list[str | None] = []

    def factory(name: str | None = None) -> EchoProvider:
        requested_names.append(name)
        provider = EchoProvider()
        created.append(provider)
        return provider

    store = ChatSessionStore(provider_factory=factory)
    return TestClient(create_app(session_store=store)), created, requested_names


def test_chat_creates_session() -> None:
    client, _, _ = make_client()

    response = client.post("/api/v1/chat", json={"message": "你好"})

    assert response.status_code == 200
    body = response.json()
    assert body["code"] == 0
    assert body["message"] == "ok"
    assert body["data"]["reply"] == "echo: 你好"
    assert body["data"]["model"] == "fake-model"
    assert body["data"]["provider"] == "echo"
    assert body["data"]["steps"] == 1
    assert body["data"]["session_id"]


def test_same_session_keeps_history() -> None:
    client, created, _ = make_client()

    first = client.post("/api/v1/chat", json={"message": "第一个问题"}).json()
    session_id = first["data"]["session_id"]

    second = client.post(
        "/api/v1/chat",
        json={"message": "第二个问题", "session_id": session_id},
    ).json()

    assert second["data"]["session_id"] == session_id
    assert second["data"]["reply"] == "echo: 第二个问题"

    second_call_messages = created[0].calls[1]
    assert [m.role for m in second_call_messages] == [
        Role.USER,
        Role.ASSISTANT,
        Role.USER,
    ]
    assert second_call_messages[0].content == "第一个问题"
    assert second_call_messages[1].content == "echo: 第一个问题"


def test_different_sessions_are_isolated() -> None:
    client, created, _ = make_client()

    first = client.post("/api/v1/chat", json={"message": "A"}).json()
    second = client.post("/api/v1/chat", json={"message": "B"}).json()

    assert first["data"]["session_id"] != second["data"]["session_id"]
    assert len(created) == 2
    assert len(created[1].calls[0]) == 1


def test_client_can_choose_session_id() -> None:
    client, _, _ = make_client()

    body = client.post(
        "/api/v1/chat",
        json={"message": "你好", "session_id": "fixed-id"},
    ).json()

    assert body["data"]["session_id"] == "fixed-id"


def test_provider_name_passed_to_factory() -> None:
    client, _, requested_names = make_client()

    client.post(
        "/api/v1/chat",
        json={"message": "你好", "provider": "opencode-go"},
    )

    assert requested_names == ["opencode-go"]


def test_provider_ignored_for_existing_session() -> None:
    client, _, requested_names = make_client()

    session_id = client.post(
        "/api/v1/chat",
        json={"message": "你好", "provider": "deepseek"},
    ).json()["data"]["session_id"]

    client.post(
        "/api/v1/chat",
        json={"message": "再见", "session_id": session_id, "provider": "opencode-go"},
    )

    assert requested_names == ["deepseek"]


def test_empty_message_rejected() -> None:
    client, _, _ = make_client()

    response = client.post("/api/v1/chat", json={"message": ""})

    assert response.status_code == 422


def test_llm_error_returns_unified_error() -> None:
    store = ChatSessionStore(provider_factory=lambda name: BrokenProvider())
    client = TestClient(create_app(session_store=store))

    response = client.post("/api/v1/chat", json={"message": "你好"})

    assert response.status_code == 502
    body = response.json()
    assert body["code"] == 1001
    assert body["data"] is None
    assert "超时" in body["message"]
