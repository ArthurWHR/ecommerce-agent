"""工具执行器：校验模型给的参数并执行工具。

模型生成的 arguments 属于不可信输入：先解析 JSON，再按参数 Schema 校验，
最后才执行。工具级错误以 JSON 文本返回给模型，让模型能向用户解释，
而不是让整个请求崩溃。
"""

import json
from typing import Any

from app.llm.schemas import ToolCall
from app.tools.registry import ToolRegistry

_TYPE_CHECKS = {
    "string": lambda value: isinstance(value, str),
    "integer": lambda value: isinstance(value, int) and not isinstance(value, bool),
    "number": lambda value: isinstance(value, (int, float)) and not isinstance(value, bool),
    "boolean": lambda value: isinstance(value, bool),
    "array": lambda value: isinstance(value, list),
    "object": lambda value: isinstance(value, dict),
}


def _error(message: str) -> str:
    return json.dumps({"error": message}, ensure_ascii=False)


def _validate_arguments(
    schema: dict[str, Any],
    arguments: dict[str, Any],
) -> str | None:
    """校验最小 JSON Schema 子集，返回错误信息；通过则返回 None。

    支持：required、properties 的基础类型检查；未知参数会被拒绝。
    """
    properties = schema.get("properties") or {}
    required = schema.get("required") or []

    for key in required:
        if key not in arguments:
            return f"缺少必填参数: {key}"

    for key, value in arguments.items():
        if key not in properties:
            return f"未知参数: {key}"
        expected_type = properties[key].get("type")
        check = _TYPE_CHECKS.get(expected_type)
        if check is not None and not check(value):
            return f"参数 {key} 类型错误，应为 {expected_type}"

    return None


class ToolExecutor:
    def __init__(self, registry: ToolRegistry) -> None:
        self._registry = registry

    async def execute(self, tool_call: ToolCall) -> str:
        try:
            tool = self._registry.get(tool_call.function.name)
        except KeyError as exc:
            # KeyError 的 str() 会给消息加引号，这里取原始消息
            return _error(exc.args[0] if exc.args else "未知工具")

        try:
            arguments = json.loads(tool_call.function.arguments)
        except json.JSONDecodeError:
            return _error("参数不是合法 JSON")

        if not isinstance(arguments, dict):
            return _error("参数必须是 JSON 对象")

        validation_error = _validate_arguments(tool.parameters, arguments)
        if validation_error:
            return _error(validation_error)

        try:
            result = await tool.handler(arguments)
        except Exception:
            # 工具边界统一兜底，避免单个工具故障拖垮整个请求
            return _error(f"工具执行失败: {tool.name}")

        if isinstance(result, str):
            return result
        return json.dumps(result, ensure_ascii=False)
