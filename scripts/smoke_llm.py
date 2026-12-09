"""对真实模型发起一次调用，验证 Provider 与 .env 配置是否正确。

用法：
    uv run python -m scripts.smoke_llm deepseek
    uv run python -m scripts.smoke_llm opencode
"""

import asyncio
import os
import sys

from dotenv import load_dotenv

from app.llm.openai_compatible import OpenAICompatibleProvider
from app.llm.schemas import LLMMessage, Role

CHANNELS = {
    "deepseek": {
        "name": "deepseek",
        "key_env": "DEEPSEEK_API_KEY",
        "base_url_env": "DEEPSEEK_BASE_URL",
        "model_env": "DEEPSEEK_MODEL",
        "session_env": None,
    },
    "opencode": {
        "name": "opencode-go",
        "key_env": "OPENCODE_GO_API_KEY",
        "base_url_env": "OPENCODE_GO_BASE_URL",
        "model_env": "OPENCODE_GO_MODEL",
        "session_env": "OPENCODE_GO_SESSION",
    },
}


async def run(channel_name: str) -> None:
    config = CHANNELS[channel_name]

    api_key = os.getenv(config["key_env"], "")
    if not api_key:
        raise SystemExit(
            f"{config['key_env']} 未设置。请先复制 .env.example 为 .env 并填写真实值。"
        )

    extra_headers: dict[str, str] = {}
    if config["session_env"]:
        extra_headers["x-opencode-session"] = os.getenv(
            config["session_env"], "ses_local_dev"
        )

    provider = OpenAICompatibleProvider(
        name=config["name"],
        base_url=os.environ[config["base_url_env"]],
        api_key=api_key,
        model=os.environ[config["model_env"]],
        extra_headers=extra_headers,
    )

    response = await provider.chat(
        [LLMMessage(role=Role.USER, content="用一句话介绍你自己。")]
    )

    print("provider      :", provider.name)
    print("model         :", response.model)
    print("finish_reason :", response.finish_reason)
    print("usage         :", response.usage)
    print("content       :", response.content)


if __name__ == "__main__":
    load_dotenv()

    channel = sys.argv[1] if len(sys.argv) > 1 else "deepseek"
    if channel not in CHANNELS:
        raise SystemExit(f"未知渠道: {channel}，可选: {', '.join(CHANNELS)}")

    asyncio.run(run(channel))
