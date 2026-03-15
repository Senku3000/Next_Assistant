import os
from dotenv import load_dotenv

load_dotenv()


def _require_env(name: str) -> str:
    value = os.getenv(name)
    if not value:
        raise ValueError(
            f"{name} is not set. Copy .env.example to .env and fill in your keys."
        )
    return value


GROQ_API_KEY = _require_env("GROQ_API_KEY")
TAVILY_API_KEY = _require_env("TAVILY_API_KEY")
