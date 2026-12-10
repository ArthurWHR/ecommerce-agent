"""Agent 核心：模型调用、工具循环与最终回答。

Agent 只依赖 BaseLLMProvider 接口，不关心具体模型供应商。
工具的执行通过注入的 tool_executor 完成，Phase 2 再接入真正的工具系统。
"""

from collections.abc import Awaitable, Callable

from app.agent.state import AgentState
from app.llm.base import BaseLLMProvider
from app.llm.schemas import LLMMessage, LLMResponse, Role, ToolCall, ToolSpec

# 工具执行器：接收一次工具调用，返回结果文本（通常是 JSON 字符串）
ToolExecutor = Callable[[ToolCall], Awaitable[str]]


class AgentError(Exception):
    """Agent 无法完成本次请求时抛出。"""


class Agent:
    """单 Agent：调用模型，必要时执行工具，直到得到最终回答。"""

    def __init__(
        self,
        provider: BaseLLMProvider,
        *,
        tool_executor: ToolExecutor | None = None,
        tools: list[ToolSpec] | None = None,
        max_steps: int = 5,
    ) -> None:
        if max_steps < 1:
            raise ValueError("max_steps 必须大于 0")

        self.provider = provider
        self.tool_executor = tool_executor
        self.tools = tools
        self.max_steps = max_steps
        self.state = AgentState()

    async def run(self, user_message: str) -> LLMResponse:
        """处理一条用户消息，返回最终回答。

        每次用户消息最多调用 max_steps 次模型，防止模型无限请求工具。
        """
        self.state.reset_steps()
        self.state.add_message(LLMMessage(role=Role.USER, content=user_message))

        for step in range(1, self.max_steps + 1):
            self.state.steps = step
            response = await self.provider.chat(self.state.messages, tools=self.tools)

            # 先把模型的这次回复记入历史：工具调用的"对账单"必须留在历史里
            self.state.add_message(
                LLMMessage(
                    role=Role.ASSISTANT,
                    content=response.content,
                    tool_calls=response.tool_calls or None,
                )
            )

            if not response.tool_calls:
                return response

            if self.tool_executor is None:
                raise AgentError("模型请求调用工具，但 Agent 未配置 tool_executor")

            for tool_call in response.tool_calls:
                result = await self.tool_executor(tool_call)
                self.state.add_message(
                    LLMMessage(
                        role=Role.TOOL,
                        tool_call_id=tool_call.id,
                        content=result,
                    )
                )

        raise AgentError(f"超过最大轮次 {self.max_steps}，模型仍在请求工具调用")
