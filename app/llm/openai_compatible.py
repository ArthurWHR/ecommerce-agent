"""OpenAI 兼容接口的模型供应商实现。

DeepSeek 官方、OpenCode Go 等渠道都提供 OpenAI 兼容的
/chat/completions 接口，因此共用这一个 Provider，只是配置不同。

本文件只负责“翻译”：把 LLMMessage / ToolSpec 转成 API 请求格式，
再把 API 响应转回 LLMResponse。工具的执行不在这里。
"""

from typing import Any

import httpx
from pydantic import ValidationError

from app.llm.base import BaseLLMProvider, LLMError
from app.llm.schemas import (
    LLMMessage,
    LLMResponse,
    ToolCall,
    ToolCallFunction,
    ToolSpec,
    Usage,
)


class OpenAICompatibleProvider(BaseLLMProvider):
    """通过 OpenAI 兼容的 /chat/completions 接口调用模型。"""

    def __init__(
        self,
        *,
        name: str,
        base_url: str,
        api_key: str,
        model: str,
        timeout: float = 30.0,
        extra_headers: dict[str, str] | None = None,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self.name = name
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.model = model
        self.timeout = timeout
        self.extra_headers = extra_headers or {}
        # 注入 transport 仅用于测试（httpx.MockTransport），生产环境保持 None
        self._transport = transport

    async def chat(
        self,
        messages: list[LLMMessage],
        tools: list[ToolSpec] | None = None,
    ) -> LLMResponse:
        payload: dict[str, Any] = {
            "model": self.model,
            "messages": [self._to_api_message(message) for message in messages],
        }
        if tools:
            payload["tools"] = [self._to_api_tool(tool) for tool in tools]

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            **self.extra_headers,
        }

        try:
            async with httpx.AsyncClient(
                base_url=self.base_url,
                timeout=self.timeout,
                transport=self._transport,
            ) as client:
                response = await client.post(
                    "/chat/completions",
                    json=payload,
                    headers=headers,
                )
                response.raise_for_status()
                data = response.json()
        except httpx.TimeoutException as exc:
            raise LLMError(f"模型调用超时（{self.name}）") from exc
        except httpx.HTTPStatusError as exc:
            raise LLMError(
                f"模型 API 返回错误 {exc.response.status_code}（{self.name}）"
            ) from exc
        except httpx.HTTPError as exc:
            raise LLMError(f"模型调用失败（{self.name}）") from exc
        except ValueError as exc:
            raise LLMError(f"模型响应不是合法 JSON（{self.name}）") from exc

        return self._parse_response(data)

    @staticmethod
    def _to_api_message(message: LLMMessage) -> dict[str, Any]:
        """把内部的 LLMMessage 转成 OpenAI 兼容的消息格式。"""
        api_message: dict[str, Any] = {
            "role": message.role.value,
            "content": message.content,
        }
        if message.tool_calls:
            api_message["tool_calls"] = [
                {
                    "id": tool_call.id,
                    "type": tool_call.type,
                    "function": {
                        "name": tool_call.function.name,
                        "arguments": tool_call.function.arguments,
                    },
                }
                for tool_call in message.tool_calls
            ]
        if message.tool_call_id:
            api_message["tool_call_id"] = message.tool_call_id
        return api_message

    @staticmethod
    def _to_api_tool(tool: ToolSpec) -> dict[str, Any]:
        """把 ToolSpec 转成 OpenAI 兼容的工具描述格式。"""
        return {
            "type": "function",
            "function": {
                "name": tool.name,
                "description": tool.description,
                "parameters": tool.parameters,
            },
        }

    def _parse_response(self, data: Any) -> LLMResponse:
        """把 API 响应转成内部的 LLMResponse。"""
        try:
            choice = data["choices"][0]
            message = choice.get("message") or {}
            usage_data = data.get("usage") or {}

            tool_calls = [
                ToolCall(
                    id=tool_call["id"],
                    type=tool_call.get("type", "function"),
                    function=ToolCallFunction(
                        name=tool_call["function"]["name"],
                        arguments=tool_call["function"].get("arguments", "{}"),
                    ),
                )
                for tool_call in message.get("tool_calls") or []
            ]

            return LLMResponse(
                content=message.get("content"),
                tool_calls=tool_calls,
                finish_reason=choice.get("finish_reason") or "stop",
                usage=Usage(
                    prompt_tokens=usage_data.get("prompt_tokens", 0),
                    completion_tokens=usage_data.get("completion_tokens", 0),
                    total_tokens=usage_data.get("total_tokens", 0),
                ),
                model=data.get("model") or self.model,
            )
        except (KeyError, IndexError, TypeError, ValidationError) as exc:
            raise LLMError(f"模型响应格式不正确（{self.name}）") from exc
