"""工具注册表：按名字管理可用工具。"""

from app.llm.schemas import ToolSpec
from app.tools.schemas import Tool


class ToolRegistry:
    def __init__(self) -> None:
        self._tools: dict[str, Tool] = {}

    def register(self, tool: Tool) -> None:
        if tool.name in self._tools:
            raise ValueError(f"工具名重复: {tool.name}")
        self._tools[tool.name] = tool

    def get(self, name: str) -> Tool:
        try:
            return self._tools[name]
        except KeyError:
            raise KeyError(f"未知工具: {name}") from None

    def list_specs(self) -> list[ToolSpec]:
        """给模型看的工具菜单（不含执行函数）。"""
        return [tool.to_spec() for tool in self._tools.values()]

    def __len__(self) -> int:
        return len(self._tools)
