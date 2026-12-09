"""LLM 层数据契约。

Agent 与具体模型供应商之间只通过本文件定义的结构交互；
各供应商适配器负责把这些结构转换为对方 API 的请求/响应格式。
"""

from enum import Enum
from typing import Any, Literal

from pydantic import BaseModel, Field


class Role(str, Enum):
    SYSTEM = "system"
    USER = "user"
    ASSISTANT = "assistant"
    TOOL = "tool"


class ToolCallFunction(BaseModel):
    name: str
    arguments: str  # 模型生成的 JSON 字符串，未经校验


class ToolCall(BaseModel):
    id: str
    type: Literal["function"] = "function"
    function: ToolCallFunction


class LLMMessage(BaseModel):
    role: Role
    content: str | None = None  # assistant 请求工具时可以为空
    tool_calls: list[ToolCall] | None = None
    tool_call_id: str | None = None  # role=tool 时指向对应的调用


class ToolSpec(BaseModel):
    """暴露给模型的工具描述（由 Tool Registry 投影生成）。"""

    name: str
    description: str
    parameters: dict[str, Any]  # JSON Schema


class Usage(BaseModel):
    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0


class LLMResponse(BaseModel):
    content: str | None = None
    tool_calls: list[ToolCall] = Field(default_factory=list)
    finish_reason: str = "stop"  # stop / tool_calls / length / content_filter
    usage: Usage = Field(default_factory=Usage)
    model: str | None = None
