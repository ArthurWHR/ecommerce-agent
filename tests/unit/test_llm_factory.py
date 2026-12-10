import pytest

from app.llm.factory import create_provider
from app.llm.openai_compatible import OpenAICompatibleProvider

CONFIG = """
default: a
providers:
  a:
    type: openai_compatible
    base_url: https://a.example/v1
    api_key_env: TEST_KEY_A
    model: model-a
  b:
    type: openai_compatible
    base_url: https://b.example/v1
    api_key_env: TEST_KEY_B
    model: model-b
    extra_headers:
      x-opencode-session: ses_test
"""


@pytest.fixture(autouse=True)
def clean_env(monkeypatch):
    monkeypatch.delenv("LLM_PROVIDER", raising=False)
    monkeypatch.delenv("TEST_KEY_A", raising=False)
    monkeypatch.delenv("TEST_KEY_B", raising=False)


@pytest.fixture
def config_file(tmp_path):
    path = tmp_path / "models.yaml"
    path.write_text(CONFIG, encoding="utf-8")
    return path


def test_create_default_provider(config_file, monkeypatch) -> None:
    monkeypatch.setenv("TEST_KEY_A", "key-a")

    provider = create_provider(config_path=config_file)

    assert isinstance(provider, OpenAICompatibleProvider)
    assert provider.name == "a"
    assert provider.base_url == "https://a.example/v1"
    assert provider.model == "model-a"
    assert provider.api_key == "key-a"


def test_create_provider_by_name(config_file, monkeypatch) -> None:
    monkeypatch.setenv("TEST_KEY_B", "key-b")

    provider = create_provider("b", config_path=config_file)

    assert provider.name == "b"
    assert provider.base_url == "https://b.example/v1"
    assert provider.model == "model-b"
    assert provider.extra_headers == {"x-opencode-session": "ses_test"}


def test_env_variable_overrides_default(config_file, monkeypatch) -> None:
    monkeypatch.setenv("TEST_KEY_B", "key-b")
    monkeypatch.setenv("LLM_PROVIDER", "b")

    provider = create_provider(config_path=config_file)

    assert provider.name == "b"


def test_explicit_name_beats_env(config_file, monkeypatch) -> None:
    monkeypatch.setenv("TEST_KEY_A", "key-a")
    monkeypatch.setenv("LLM_PROVIDER", "b")

    provider = create_provider("a", config_path=config_file)

    assert provider.name == "a"


def test_unknown_provider_lists_options(config_file) -> None:
    with pytest.raises(ValueError, match="可选"):
        create_provider("nope", config_path=config_file)


def test_missing_api_key_reports_env_name(config_file) -> None:
    with pytest.raises(ValueError, match="TEST_KEY_A"):
        create_provider(config_path=config_file)


def test_missing_config_file(tmp_path) -> None:
    with pytest.raises(ValueError, match="不存在"):
        create_provider(config_path=tmp_path / "none.yaml")


def test_missing_required_field(tmp_path, monkeypatch) -> None:
    path = tmp_path / "models.yaml"
    path.write_text(
        """
default: broken
providers:
  broken:
    type: openai_compatible
    base_url: https://broken.example/v1
    api_key_env: TEST_KEY_A
""",
        encoding="utf-8",
    )
    monkeypatch.setenv("TEST_KEY_A", "key-a")

    with pytest.raises(ValueError, match="model"):
        create_provider(config_path=path)


def test_unsupported_provider_type(tmp_path, monkeypatch) -> None:
    path = tmp_path / "models.yaml"
    path.write_text(
        """
default: other
providers:
  other:
    type: anthropic
    base_url: https://other.example/v1
    api_key_env: TEST_KEY_A
    model: model-x
""",
        encoding="utf-8",
    )
    monkeypatch.setenv("TEST_KEY_A", "key-a")

    with pytest.raises(ValueError, match="不支持"):
        create_provider(config_path=path)
