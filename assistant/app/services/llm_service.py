"""Builds the OpenAI-compatible LLM and embedding model from the .env config."""

from functools import lru_cache

from llama_index.core.llms import LLM
from llama_index.llms.openai_like import OpenAILike

from ..config import settings


@lru_cache(maxsize=1)
def build_llm() -> LLM:
    """Return an LLM pointed at the OpenAI-compatible endpoint from .env.

    Works with OpenAI, Ollama (/v1), LM Studio, vLLM, OpenRouter, etc.
    """
    return OpenAILike(
        model=settings.llm_model,
        api_base=settings.llm_base_url,
        api_key=settings.llm_api_token,
        is_chat_model=True,
        temperature=settings.llm_temperature,
        timeout=120.0,
    )
