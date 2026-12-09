"""LLM 层接口契约。

所有模型供应商适配器都必须实现 BaseLLMProvider。
Agent 只依赖本接口，不依赖任何具体供应商。
"""

from abc import ABC, abstractmethod

from app.llm.schemas import LLMMessage, LLMResponse, ToolSpec


class LLMError(Exception):
    """模型调用失败的统一异常，供 Agent Loop 统一处理。"""


class BaseLLMProvider(ABC):
    """所有模型供应商的统一接口。"""

    name: str = "base"

    @abstractmethod
    async def chat(
        self,
        messages: list[LLMMessage],
        tools: list[ToolSpec] | None = None,
    ) -> LLMResponse:
        """发起一次对话。

        tools 为 None 时是普通对话；非空时模型可能返回 tool_calls，
        由上层 Agent 负责校验并执行，provider 不执行工具。
        """
        raise NotImplementedError
