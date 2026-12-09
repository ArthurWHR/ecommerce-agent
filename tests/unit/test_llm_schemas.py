import pytest

from app.llm.base import BaseLLMProvider
from app.llm.schemas import LLMMessage, LLMResponse, Role, ToolCall, ToolCallFunction, ToolSpec, Usage


def test_assistant_message_with_tool_calls_only() -> None:
    """assistant 请求工具时 content 可以为空。"""
    message = LLMMessage(
        role=Role.ASSISTANT,
        tool_calls=[
            ToolCall(
                id="call_1",
                function=ToolCallFunction(name="get_order_detail", arguments='{"order_id": "A100"}'),
            )
        ],
    )

    assert message.content is None
    assert message.tool_calls is not None
    assert message.tool_calls[0].function.name == "get_order_detail"


def test_tool_arguments_kept_as_raw_string() -> None:
    """模型返回的 arguments 保持原始字符串，不在 LLM 层解析。"""
    raw = '{"order_id": "A100"}'
    message = LLMMessage(
        role=Role.ASSISTANT,
        tool_calls=[ToolCall(id="call_1", function=ToolCallFunction(name="get_order_detail", arguments=raw))],
    )

    assert message.tool_calls is not None
    assert message.tool_calls[0].function.arguments == raw


def test_tool_message_carries_tool_call_id() -> None:
    message = LLMMessage(role=Role.TOOL, tool_call_id="call_1", content='{"status": "shipped"}')

    assert message.tool_call_id == "call_1"
    assert message.content == '{"status": "shipped"}'


def test_llm_response_defaults() -> None:
    response = LLMResponse()

    assert response.content is None
    assert response.tool_calls == []
    assert response.finish_reason == "stop"
    assert response.usage == Usage()


def test_tool_spec_holds_json_schema() -> None:
    spec = ToolSpec(
        name="get_order_detail",
        description="根据订单号查询订单详情",
        parameters={
            "type": "object",
            "properties": {"order_id": {"type": "string"}},
            "required": ["order_id"],
        },
    )

    assert spec.parameters["required"] == ["order_id"]


def test_base_provider_cannot_be_instantiated() -> None:
    with pytest.raises(TypeError):
        BaseLLMProvider()
