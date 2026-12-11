"""工具层数据定义。

Tool 是完整工具（含执行函数）；ToolSpec 是给模型看的"菜单"，
由 Tool.to_spec() 投影生成，不包含执行函数。
"""

from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import Any

from app.llm.schemas import ToolSpec

# 工具执行函数：接收校验后的参数字典，返回结果（字典会自动转 JSON）
ToolHandler = Callable[[dict[str, Any]], Awaitable[dict[str, Any] | str]]


@dataclass(frozen=True)
class Tool:
    name: str
    description: str
    parameters: dict[str, Any]  # JSON Schema
    handler: ToolHandler

    def to_spec(self) -> ToolSpec:
        """投影成模型可见的描述，执行函数永远不暴露给模型。"""
        return ToolSpec(
            name=self.name,
            description=self.description,
            parameters=self.parameters,
        )
