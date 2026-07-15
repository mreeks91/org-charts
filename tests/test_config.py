import pytest

from org_charts.config import load_config


@pytest.fixture(autouse=True)
def _isolate_dotenv(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("ORG_CHARTS_LOAD_DOTENV", raising=False)
    for name in [
        "ORG_CHARTS_OUTPUT_DIR",
        "ORG_CHARTS_MAX_ATTEMPTS",
        "ORG_CHARTS_LOG_LEVEL",
        "ORG_CHARTS_LOG_FILE",
        "OPENAI_MODEL_ENDPOINT",
    ]:
        monkeypatch.delenv(name, raising=False)


def test_load_config_defaults():
    config = load_config()

    assert config.output_dir == "output"
    assert config.max_attempts == 3
    assert config.log_level == "INFO"
    assert config.log_file is None
    assert config.llm_model is None


def test_load_config_reads_env(monkeypatch):
    monkeypatch.setenv("ORG_CHARTS_OUTPUT_DIR", "results")
    monkeypatch.setenv("ORG_CHARTS_MAX_ATTEMPTS", "5")
    monkeypatch.setenv("ORG_CHARTS_LOG_LEVEL", "DEBUG")
    monkeypatch.setenv("ORG_CHARTS_LOG_FILE", "org_charts.log")
    monkeypatch.setenv("OPENAI_MODEL_ENDPOINT", "gpt-41-mini")

    config = load_config()

    assert config.output_dir == "results"
    assert config.max_attempts == 5
    assert config.log_level == "DEBUG"
    assert config.log_file == "org_charts.log"
    assert config.llm_model == "gpt-41-mini"


def test_load_config_max_attempts_clamped_to_at_least_one(monkeypatch):
    monkeypatch.setenv("ORG_CHARTS_MAX_ATTEMPTS", "0")

    config = load_config()

    assert config.max_attempts == 1


def test_load_config_reads_dotenv(monkeypatch, tmp_path):
    (tmp_path / ".env").write_text("ORG_CHARTS_OUTPUT_DIR=from_dotenv\n", encoding="utf-8")

    config = load_config()

    assert config.output_dir == "from_dotenv"


def test_load_config_env_takes_precedence_over_dotenv(monkeypatch, tmp_path):
    monkeypatch.setenv("ORG_CHARTS_OUTPUT_DIR", "from_env")
    (tmp_path / ".env").write_text("ORG_CHARTS_OUTPUT_DIR=from_dotenv\n", encoding="utf-8")

    config = load_config()

    assert config.output_dir == "from_env"


def test_load_config_can_disable_dotenv_loading(monkeypatch, tmp_path):
    monkeypatch.setenv("ORG_CHARTS_LOAD_DOTENV", "false")
    (tmp_path / ".env").write_text("ORG_CHARTS_OUTPUT_DIR=from_dotenv\n", encoding="utf-8")

    config = load_config()

    assert config.output_dir == "output"
