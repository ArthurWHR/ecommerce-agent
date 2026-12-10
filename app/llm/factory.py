"""模型供应商工厂：从 config/models.yaml 创建 Provider。

调用方只需要知道供应商名字，不需要知道 Base URL、Key 环境变量名等细节。
"""

import os
from pathlib import Path
from typing import Any

import yaml

from app.llm.base import BaseLLMProvider
from app.llm.openai_compatible import OpenAICompatibleProvider

DEFAULT_CONFIG_PATH = Path(__file__).resolve().parents[2] / "config" / "models.yaml"

SUPPORTED_TYPES = {"openai_compatible"}
REQUIRED_KEYS = ("base_url", "api_key_env", "model")


def load_config(config_path: str | Path | None = None) -> dict[str, Any]:
    """读取并做基本校验。"""
    path = Path(config_path) if config_path else DEFAULT_CONFIG_PATH

    try:
        with path.open(encoding="utf-8") as file:
            config = yaml.safe_load(file) or {}
    except FileNotFoundError as exc:
        raise ValueError(f"模型配置文件不存在: {path}") from exc
    except yaml.YAMLError as exc:
        raise ValueError(f"模型配置文件不是合法 YAML: {path}") from exc

    if not isinstance(config, dict) or not config.get("providers"):
        raise ValueError(f"模型配置文件格式不正确: {path}")

    return config


def create_provider(
    name: str | None = None,
    *,
    config_path: str | Path | None = None,
) -> BaseLLMProvider:
    """按名字创建 Provider。

    优先级：显式传入的 name > 环境变量 LLM_PROVIDER > 配置里的 default。
    """
    config = load_config(config_path)
    providers = config["providers"]

    provider_name = name or os.getenv("LLM_PROVIDER") or config.get("default")
    if not provider_name:
        raise ValueError("未指定模型供应商，且配置中没有 default")
    if provider_name not in providers:
        available = ", ".join(sorted(providers))
        raise ValueError(f"未知模型供应商: {provider_name}，可选: {available}")

    settings = providers[provider_name]
    missing = [key for key in REQUIRED_KEYS if not settings.get(key)]
    if missing:
        raise ValueError(f"供应商 {provider_name} 缺少配置: {', '.join(missing)}")

    provider_type = settings.get("type", "openai_compatible")
    if provider_type not in SUPPORTED_TYPES:
        raise ValueError(f"不支持的供应商类型: {provider_type}")

    api_key = os.getenv(settings["api_key_env"], "")
    if not api_key:
        raise ValueError(f"环境变量 {settings['api_key_env']} 未设置")

    return OpenAICompatibleProvider(
        name=provider_name,
        base_url=settings["base_url"],
        api_key=api_key,
        model=settings["model"],
        extra_headers=settings.get("extra_headers"),
    )
