"""Application configuration loaded from the .env file."""

from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=BASE_DIR / ".env", env_file_encoding="utf-8", extra="ignore"
    )

    # Answer LLM: OpenAI-compatible chat endpoint.
    llm_base_url: str = "http://localhost:11434/v1"
    llm_api_token: str = "sk-change-me"
    llm_model: str = "qwen2.5:7b"
    llm_temperature: float = 0.2

    # Embedding LLM: its own OpenAI-compatible endpoint, independent of the
    # answer LLM (e.g. local Ollama for embeddings, a hosted model for answers).
    # Leave EMBED_BASE_URL/EMBED_API_TOKEN unset to reuse the answer endpoint.
    embed_model: str = "nomic-embed-text"
    embed_base_url: str | None = None
    embed_api_token: str | None = None

    # Retrieval and chat behaviour
    top_k: int = 4
    chunk_size: int = 300
    chunk_overlap: int = 40
    history_limit: int = 10  # messages of a session sent back to the LLM

    # Where the API document lives and where the index is persisted
    data_dir: Path = BASE_DIR / "data"
    storage_dir: Path = BASE_DIR / "storage"

    @property
    def resolved_embed_base_url(self) -> str:
        return self.embed_base_url or self.llm_base_url

    @property
    def resolved_embed_api_token(self) -> str:
        return self.embed_api_token or self.llm_api_token


settings = Settings()
