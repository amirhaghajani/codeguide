"""Vector index built with LlamaIndex over the API document(s).

Embeddings are obtained from an OpenAI-compatible endpoint (the same one the
LLM uses unless EMBED_BASE_URL/EMBED_API_TOKEN override it). The index is
persisted to disk so restarts don't re-embed the document.
"""

from datetime import datetime, timezone
from functools import lru_cache
import json
from pathlib import Path

from llama_index.core import (
    SimpleDirectoryReader,
    StorageContext,
    VectorStoreIndex,
    load_index_from_storage,
)
from llama_index.core.node_parser import TokenTextSplitter
from llama_index.embeddings.openai_like import OpenAILikeEmbedding

from ..config import settings


@lru_cache(maxsize=1)
def get_embed_model() -> OpenAILikeEmbedding:
    """Lazily create the embedding model (shared across requests)."""
    return OpenAILikeEmbedding(
        model_name=settings.embed_model,
        api_base=settings.resolved_embed_base_url,
        api_key=settings.resolved_embed_api_token,
    )


class NoDocumentsError(Exception):
    """Raised when there is nothing to index in data_dir."""


SIGNATURE_FILE = "embed_config.json"


def build_splitter() -> TokenTextSplitter:
    """Whitespace-based chunker.

    Deliberately avoids the NLTK sentence tokenizer used by SentenceSplitter:
    NLTK's file checks reject the hardlinked cache files that uv installs,
    which broke ingestion on some Windows setups. Whitespace tokens are good
    enough for doc-style text and keep ingestion dependency-free.
    """
    return TokenTextSplitter(
        chunk_size=settings.chunk_size,
        chunk_overlap=settings.chunk_overlap,
        tokenizer=lambda text: text.split(),
    )


class IndexService:
    _instance: "IndexService | None" = None

    def __init__(self) -> None:
        self._index: VectorStoreIndex | None = None

    @classmethod
    def instance(cls) -> "IndexService":
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    def _embed_signature(self) -> dict:
        """Identifies the embedding endpoint/model an index must be built with."""
        return {
            "embed_model": settings.embed_model,
            "embed_base_url": settings.resolved_embed_base_url,
        }

    def _stored_signature(self) -> dict | None:
        path = settings.storage_dir / SIGNATURE_FILE
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return None

    def has_persisted_index(self) -> bool:
        """Persisted index that was built with the currently configured embedder."""
        return (
            (settings.storage_dir / "docstore.json").exists()
            and self._stored_signature() == self._embed_signature()
        )

    def _source_files(self) -> list[Path]:
        if not settings.data_dir.exists():
            return []
        return [
            path
            for path in settings.data_dir.rglob("*")
            if path.is_file() and not path.name.startswith(".")
        ]

    def ingest_documents(self) -> list[str]:
        """Read every file in data_dir, (re)build the index, and persist it."""
        settings.data_dir.mkdir(parents=True, exist_ok=True)
        if not self._source_files():
            raise NoDocumentsError(
                f"No documents found in {settings.data_dir}; upload an API document first"
            )
        documents = SimpleDirectoryReader(settings.data_dir).load_data()
        if not documents:
            raise NoDocumentsError(
                f"No readable documents found in {settings.data_dir}; "
                "supported types are .md, .txt, .pdf, .docx and .html"
            )
        nodes = build_splitter()(documents)
        index = VectorStoreIndex(nodes, embed_model=get_embed_model())
        settings.storage_dir.mkdir(parents=True, exist_ok=True)
        index.storage_context.persist(persist_dir=str(settings.storage_dir))
        (settings.storage_dir / SIGNATURE_FILE).write_text(
            json.dumps(self._embed_signature(), indent=2), encoding="utf-8"
        )
        self._index = index
        return sorted({doc.metadata.get("file_name", "unknown") for doc in documents})

    def load_index(self) -> VectorStoreIndex:
        """Load the persisted index, or build one from data_dir on first run."""
        if self._index is not None:
            return self._index
        if self.has_persisted_index():
            storage_context = StorageContext.from_defaults(
                persist_dir=str(settings.storage_dir)
            )
            self._index = load_index_from_storage(
                storage_context, embed_model=get_embed_model()
            )
            return self._index
        self.ingest_documents()
        return self.load_index()

    def list_documents(self) -> list[dict]:
        """List files currently in data_dir."""
        settings.data_dir.mkdir(parents=True, exist_ok=True)
        indexed = self.has_persisted_index()
        files = []
        for path in sorted(self._source_files()):
            stat = path.stat()
            files.append(
                {
                    "file_name": path.name,
                    "size_bytes": stat.st_size,
                    "ingested_at": (
                        datetime.fromtimestamp(stat.st_mtime, tz=timezone.utc)
                        if indexed
                        else None
                    ),
                }
            )
        return files
