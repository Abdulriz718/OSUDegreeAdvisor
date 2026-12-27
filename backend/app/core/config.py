from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=ROOT / ".env", extra="ignore")

    # Empty means: start the bundled Postgres in .pgdata/
    DATABASE_URL: str = ""

    # Any OpenAI-compatible chat API. Without a key and model, answers are catalog text only.
    LLM_API_KEY: str = ""
    LLM_BASE_URL: str = "https://api.openai.com/v1"
    LLM_MODEL: str = ""
    LLM_TIMEOUT_SECONDS: float = 3.5

    EMBED_MODEL: str = "BAAI/bge-small-en-v1.5"
    EMBED_DIMENSION: int = 384
    # Below this cosine similarity nothing in the catalog is considered relevant.
    # Chosen on benchmarks/dev_questions.json, never on the test questions.
    MIN_SIMILARITY: float = 0.64

    CORS_ORIGINS: list[str] = ["http://localhost:3000", "http://127.0.0.1:3000"]

    @property
    def llm_enabled(self) -> bool:
        return bool(self.LLM_API_KEY and self.LLM_MODEL)


settings = Settings()
