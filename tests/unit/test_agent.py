import asyncio

import pytest

from app.agent.core import Agent, AgentError
from app.agent.state import AgentState
from app.llm.base import BaseLLMProvider, LLMError
from app.llm.schemas import (
    LLMMessage,
    LLMResponse,
    Role,
    ToolCall,
    ToolCallFunction,
)


class FakeProvider(BaseLLMProvider):
    """按顺序返回预设响应的假供应商，不联网、不花钱。"""

    name = "fake"

    def __init__(self, responses: list[LLMResponse | Exception]) -> None:
        self._responses = list(responses)
        self.calls: list[dict] = []

    async def chat(self, messages, tools=None) -> LLMResponse:
        self.calls.append({"messages": list(messages), "tools": tools})
        response = self._responses.pop(0)
        if isinstance(response, Exception):
            raise response
        return response


def run(agent: Agent, message: str) -> LLMResponse:
    return asyncio.run(agent.run(message))


def tool_call_response(call_id: str = "call_1") -> LLMResponse:
    return LLMResponse(
        content=None,
        tool_calls=[
            ToolCall(
                id=call_id,
                function=ToolCallFunction(
                    name="get_order_detail",
                    arguments='{"order_id": "A100"}',
                ),
            )
        ],
        finish_reason="tool_calls",
    )


async def fake_executor(tool_call: ToolCall) -> str:
    return '{"status": "已发货"}'


def test_state_defaults() -> None:
    state = AgentState()

    assert state.messages == []
    assert state.steps == 0

    state.add_message(LLMMessage(role=Role.USER, content="你好"))
    assert len(state.messages) == 1


def test_plain_answer_recorded_in_history() -> None:
    provider = FakeProvider([LLMResponse(content="你好，我是客服")])
    agent = Agent(provider)

    response = run(agent, "你好")

    assert response.content == "你好，我是客服"
    assert [m.role for m in agent.state.messages] == [Role.USER, Role.ASSISTANT]
    assert agent.state.messages[0].content == "你好"
    assert agent.state.messages[1].content == "你好，我是客服"


def test_multi_turn_history_is_sent_to_model() -> None:
    provider = FakeProvider(
        [LLMResponse(content="第一轮回答"), LLMResponse(content="第二轮回答")]
    )
    agent = Agent(provider)

    run(agent, "第一个问题")
    run(agent, "第二个问题")

    second_call_messages = provider.calls[1]["messages"]
    assert [m.role for m in second_call_messages] == [
        Role.USER,
        Role.ASSISTANT,
        Role.USER,
    ]
    assert second_call_messages[1].content == "第一轮回答"


def test_tool_call_loop_executes_and_answers() -> None:
    provider = FakeProvider([tool_call_response(), LLMResponse(content="您的订单已发货")])
    agent = Agent(provider, tool_executor=fake_executor)

    response = run(agent, "帮我查订单 A100")

    assert response.content == "您的订单已发货"
    assert len(provider.calls) == 2

    second_call_messages = provider.calls[1]["messages"]
    assert [m.role for m in second_call_messages] == [Role.USER, Role.ASSISTANT, Role.TOOL]
    assert second_call_messages[1].tool_calls is not None
    assert second_call_messages[1].tool_calls[0].id == "call_1"
    assert second_call_messages[2].tool_call_id == "call_1"
    assert second_call_messages[2].content == '{"status": "已发货"}'


def test_tool_call_without_executor_raises_agent_error() -> None:
    provider = FakeProvider([tool_call_response()])
    agent = Agent(provider)

    with pytest.raises(AgentError):
        run(agent, "帮我查订单")


def test_max_steps_limits_tool_loop() -> None:
    provider = FakeProvider([tool_call_response(f"call_{i}") for i in range(5)])
    agent = Agent(provider, tool_executor=fake_executor, max_steps=2)

    with pytest.raises(AgentError):
        run(agent, "帮我查订单")

    assert len(provider.calls) == 2


def test_max_steps_must_be_positive() -> None:
    with pytest.raises(ValueError):
        Agent(FakeProvider([]), max_steps=0)


def test_llm_error_propagates() -> None:
    provider = FakeProvider([LLMError("模型超时")])
    agent = Agent(provider)

    with pytest.raises(LLMError):
        run(agent, "你好")
