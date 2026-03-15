import os
import pytest


def test_missing_groq_key_raises(monkeypatch):
    """Config should raise ValueError when GROQ_API_KEY is missing."""
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    monkeypatch.delenv("TAVILY_API_KEY", raising=False)

    # Force reimport to trigger validation
    import importlib
    with pytest.raises(ValueError, match="GROQ_API_KEY"):
        import nexa.config
        importlib.reload(nexa.config)


def test_missing_tavily_key_raises(monkeypatch):
    """Config should raise ValueError when TAVILY_API_KEY is missing."""
    monkeypatch.setenv("GROQ_API_KEY", "test-key")
    monkeypatch.delenv("TAVILY_API_KEY", raising=False)

    import importlib
    with pytest.raises(ValueError, match="TAVILY_API_KEY"):
        import nexa.config
        importlib.reload(nexa.config)


def test_config_loads_with_valid_keys(monkeypatch):
    """Config should load successfully when all keys are present."""
    monkeypatch.setenv("GROQ_API_KEY", "test-groq-key")
    monkeypatch.setenv("TAVILY_API_KEY", "test-tavily-key")

    import importlib
    import nexa.config
    importlib.reload(nexa.config)

    assert nexa.config.GROQ_API_KEY == "test-groq-key"
    assert nexa.config.TAVILY_API_KEY == "test-tavily-key"
