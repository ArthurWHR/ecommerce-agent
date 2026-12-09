import asyncio
import json

import httpx
import pytest

from app.llm.base import LLMError
from app.llm.openai_compatible import OpenAICompatibleProvider
from app.llm.schemas import (
    LLMMessage,
    Role,
    ToolCall,
    ToolCallFunction,
    ToolSpec,
)


def make_provider(handler, **kwargs) -> OpenAICompatibleProvider:
    settings = {
        "name": "test",
        "base_url": "https://example.com/v1",
        "api_key": "test-key",
        "model": "test-model",
        "transport": httpx.MockTransport(handler),
    }
    settings.update(kwargs)
    return OpenAICompatibleProvider(**settings)


def chat(provider: OpenAICompatibleProvider, messages, tools=None):
    return asyncio.run(provider.chat(messages, tools))


def ok_response(**overrides) -> httpx.Response:
    body = {
        "model": "test-model",
        "choices": [
            {
                "message": {"content": "你好"},
                "finish_reason": "stop",
            }
        ],
        "usage": {"prompt_tokens": 10, "completion_tokens": 2, "total_tokens": 12},
    }
    body.update(overrides)
    return httpx.Response(200, json=body)


def test_plain_chat_sends_openai_format_and_parses_response() -> None:
    captured = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured["request"] = request
        captured["body"] = json.loads(request.content)
        return ok_response()

    provider = make_provider(handler)
    response = chat(provider, [LLMMessage(role=Role.USER, content="你好")])

    assert captured["body"] == {
        "model": "test-model",
        "messages": [{"role": "user", "content": "你好"}],
    }
    assert captured["request"].headers["authorization"] == "Bearer test-key"

    assert response.content == "你好"
    assert response.tool_calls == []
    assert response.finish_reason == "stop"
    assert response.usage.total_tokens == 12
    assert response.model == "test-model"


def test_tool_call_response_parsed_with_raw_arguments() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={
                "choices": [
                    {
                        "message": {
                            "content": None,
                            "tool_calls": [
                                {
                                    "id": "call_1",
                                    "type": "function",
                                    "function": {
                                        "name": "get_order_detail",
                                        "arguments": '{"order_id": "A100"}',
                                    },
                                }
                            ],
                        },
                        "finish_reason": "tool_calls",
                    }
                ],
            },
        )

    response = chat(make_provider(handler), [LLMMessage(role=Role.USER, content="查订单")])

    assert response.content is None
    assert response.finish_reason == "tool_calls"
    assert len(response.tool_calls) == 1
    assert response.tool_calls[0].id == "call_1"
    assert response.tool_calls[0].function.name == "get_order_detail"
    # arguments 保持模型返回的原始字符串，不在这里解析
    assert response.tool_calls[0].function.arguments == '{"order_id": "A100"}'


def test_tool_specs_translated_to_openai_format() -> None:
    captured = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured["body"] = json.loads(request.content)
        return ok_response()

    tool = ToolSpec(
        name="get_order_detail",
        description="根据订单号查询订单详情",
        parameters={
            "type": "object",
            "properties": {"order_id": {"type": "string"}},
            "required": ["order_id"],
        },
    )
    chat(make_provider(handler), [LLMMessage(role=Role.USER, content="查订单")], tools=[tool])

    assert captured["body"]["tools"] == [
        {
            "type": "function",
            "function": {
                "name": "get_order_detail",
                "description": "根据订单号查询订单详情",
                "parameters": tool.parameters,
            },
        }
    ]


def test_tool_history_messages_translated() -> None:
    captured = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured["body"] = json.loads(request.content)
        return ok_response()

    messages = [
        LLMMessage(
            role=Role.ASSISTANT,
            tool_calls=[
                ToolCall(
                    id="call_1",
                    function=ToolCallFunction(
                        name="get_order_detail",
                        arguments='{"order_id": "A100"}',
                    ),
                )
            ],
        ),
        LLMMessage(
            role=Role.TOOL,
            tool_call_id="call_1",
            content='{"status": "已发货"}',
        ),
    ]
    chat(make_provider(handler), messages)

    assert captured["body"]["messages"] == [
        {
            "role": "assistant",
            "content": None,
            "tool_calls": [
                {
                    "id": "call_1",
                    "type": "function",
                    "function": {
                        "name": "get_order_detail",
                        "arguments": '{"order_id": "A100"}',
                    },
                }
            ],
        },
        {
            "role": "tool",
            "content": '{"status": "已发货"}',
            "tool_call_id": "call_1",
        },
    ]


def test_extra_headers_are_sent() -> None:
    captured = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured["session"] = request.headers.get("x-opencode-session")
        return ok_response()

    provider = make_provider(
        handler,
        extra_headers={"x-opencode-session": "ses_test_123"},
    )
    chat(provider, [LLMMessage(role=Role.USER, content="你好")])

    assert captured["session"] == "ses_test_123"


def test_http_error_wrapped_as_llm_error() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(500, json={"error": "boom"})

    with pytest.raises(LLMError):
        chat(make_provider(handler), [LLMMessage(role=Role.USER, content="你好")])


def test_timeout_wrapped_as_llm_error() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.TimeoutException("timeout")

    with pytest.raises(LLMError):
        chat(make_provider(handler), [LLMMessage(role=Role.USER, content="你好")])


def test_malformed_response_wrapped_as_llm_error() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"unexpected": True})

    with pytest.raises(LLMError):
        chat(make_provider(handler), [LLMMessage(role=Role.USER, content="你好")])
