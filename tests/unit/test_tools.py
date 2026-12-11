import asyncio
import json

import pytest

from app.agent.core import Agent
from app.llm.base import BaseLLMProvider
from app.llm.schemas import LLMResponse, Role, ToolCall, ToolCallFunction
from app.tools.executor import ToolExecutor
from app.tools.registry import ToolRegistry
from app.tools.schemas import Tool


async def echo_handler(arguments: dict) -> dict:
    return {"received": arguments}


async def boom_handler(arguments: dict) -> dict:
    raise RuntimeError("数据库连接失败")


def make_tool(name: str = "echo", handler=echo_handler) -> Tool:
    return Tool(
        name=name,
        description="测试工具",
        parameters={
            "type": "object",
            "properties": {
                "order_id": {"type": "string"},
                "count": {"type": "integer"},
            },
            "required": ["order_id"],
        },
        handler=handler,
    )


def make_call(
    name: str = "echo",
    arguments: str = '{"order_id": "A100"}',
) -> ToolCall:
    return ToolCall(
        id="call_1",
        function=ToolCallFunction(name=name, arguments=arguments),
    )


def make_executor(*tools: Tool) -> ToolExecutor:
    registry = ToolRegistry()
    for tool in tools:
        registry.register(tool)
    return ToolExecutor(registry)


def test_register_and_list_specs() -> None:
    registry = ToolRegistry()
    registry.register(make_tool())

    assert len(registry) == 1
    assert registry.get("echo").name == "echo"

    specs = registry.list_specs()
    assert len(specs) == 1
    assert specs[0].name == "echo"
    assert specs[0].parameters["required"] == ["order_id"]


def test_duplicate_name_rejected() -> None:
    registry = ToolRegistry()
    registry.register(make_tool())

    with pytest.raises(ValueError, match="重复"):
        registry.register(make_tool())


def test_unknown_tool_lookup() -> None:
    registry = ToolRegistry()

    with pytest.raises(KeyError, match="未知工具"):
        registry.get("nope")


def test_execute_success_returns_json() -> None:
    executor = make_executor(make_tool())

    result = asyncio.run(executor.execute(make_call()))

    assert json.loads(result) == {"received": {"order_id": "A100"}}


def test_execute_string_result_passthrough() -> None:
    async def raw_handler(arguments: dict) -> str:
        return '{"status": "ok"}'

    executor = make_executor(make_tool(handler=raw_handler))

    assert asyncio.run(executor.execute(make_call())) == '{"status": "ok"}'


def test_invalid_json_returns_error() -> None:
    executor = make_executor(make_tool())

    result = asyncio.run(executor.execute(make_call(arguments="not json")))

    assert "合法 JSON" in json.loads(result)["error"]


def test_missing_required_argument() -> None:
    executor = make_executor(make_tool())

    result = asyncio.run(executor.execute(make_call(arguments="{}")))

    assert "缺少必填参数: order_id" in json.loads(result)["error"]


def test_wrong_argument_type() -> None:
    executor = make_executor(make_tool())

    result = asyncio.run(executor.execute(make_call(arguments='{"order_id": 123}')))

    assert "类型错误" in json.loads(result)["error"]


def test_unknown_argument_rejected() -> None:
    executor = make_executor(make_tool())

    result = asyncio.run(
        executor.execute(make_call(arguments='{"order_id": "A1", "extra": 1}'))
    )

    assert "未知参数: extra" in json.loads(result)["error"]


def test_unknown_tool_returns_error() -> None:
    executor = make_executor(make_tool())

    result = asyncio.run(executor.execute(make_call(name="nope")))

    assert json.loads(result)["error"] == "未知工具: nope"


def test_handler_exception_returns_error() -> None:
    executor = make_executor(make_tool(handler=boom_handler))

    result = asyncio.run(executor.execute(make_call()))

    assert "工具执行失败" in json.loads(result)["error"]


class FakeProvider(BaseLLMProvider):
    name = "fake"

    def __init__(self, responses: list[LLMResponse]) -> None:
        self._responses = list(responses)
        self.calls: list[dict] = []

    async def chat(self, messages, tools=None) -> LLMResponse:
        self.calls.append({"messages": list(messages), "tools": tools})
        return self._responses.pop(0)


def test_agent_uses_registry_and_executor() -> None:
    registry = ToolRegistry()
    registry.register(make_tool())
    executor = ToolExecutor(registry)

    provider = FakeProvider(
        [
            LLMResponse(tool_calls=[make_call()], finish_reason="tool_calls"),
            LLMResponse(content="订单 A100 已发货"),
        ]
    )
    agent = Agent(
        provider,
        tools=registry.list_specs(),
        tool_executor=executor.execute,
    )

    response = asyncio.run(agent.run("帮我查订单 A100"))

    assert response.content == "订单 A100 已发货"
    assert len(provider.calls) == 2
    assert provider.calls[0]["tools"] is not None
    assert provider.calls[1]["tools"][0].name == "echo"

    second_call_roles = [m.role for m in provider.calls[1]["messages"]]
    assert Role.TOOL in second_call_roles
    tool_message = provider.calls[1]["messages"][-1]
    assert tool_message.tool_call_id == "call_1"
    assert json.loads(tool_message.content) == {"received": {"order_id": "A100"}}
