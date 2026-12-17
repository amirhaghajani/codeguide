"""Chat service: RAG answers grounded in the API document.

Each question is answered from the retrieved chunks of the indexed document.
Per-session history is kept in memory and replayed to the LLM so follow-up
questions ("and its response codes?") are understood in context.
"""

from llama_index.core.llms import ChatMessage, MessageRole

from ..config import settings
from .index_service import IndexService
from .llm_service import build_llm

SYSTEM_PROMPT = """You are CodeGuide, an assistant that helps developers use an API \
described in the provided document.

Rules:
- Answer only from the context below. If the context does not contain the answer, \
say you could not find it in the document and suggest what to look up.
- Stay on topic: only answer questions about this API.
- Be concrete: mention endpoints, HTTP methods, parameters, request/response \
fields, status codes and errors when they are relevant.
- When useful, include a short request example and a cURL command.
- Answer in English unless the user writes in another language.
- Do not invent endpoints or fields that are not in the context."""


class ChatService:
    _instance: "ChatService | None" = None

    def __init__(self, index_service: IndexService) -> None:
        self.index_service = index_service
        self.llm = build_llm()
        # session_id -> chat history
        self._history: dict[str, list[ChatMessage]] = {}

    @classmethod
    def instance(cls) -> "ChatService":
        if cls._instance is None:
            cls._instance = cls(IndexService.instance())
        return cls._instance

    def _retrieve(self, message: str) -> tuple[list, str]:
        index = self.index_service.load_index()
        nodes = index.as_retriever(similarity_top_k=settings.top_k).retrieve(message)
        parts = []
        for position, node in enumerate(nodes, start=1):
            file_name = node.metadata.get("file_name", "document")
            parts.append(f"[{position}] source: {file_name}\n{node.text.strip()}")
        return nodes, "\n\n".join(parts)

    def chat(self, session_id: str, message: str) -> dict:
        """Answer one question, grounding the answer in the document."""
        nodes, context = self._retrieve(message)

        messages: list[ChatMessage] = [
            ChatMessage(role=MessageRole.SYSTEM, content=SYSTEM_PROMPT)
        ]
        history = self._history.setdefault(session_id, [])
        messages.extend(history[-settings.history_limit :])

        if context:
            user_content = (
                f"Context from the API document:\n\n{context}\n\n"
                f"Question: {message}"
            )
        else:
            user_content = (
                "Context from the API document:\n\n(no matching passages)\n\n"
                f"Question: {message}"
            )
        messages.append(ChatMessage(role=MessageRole.USER, content=user_content))

        response = self.llm.chat(messages)
        answer = (response.message.content or "").strip()

        history.append(ChatMessage(role=MessageRole.USER, content=message))
        history.append(ChatMessage(role=MessageRole.ASSISTANT, content=answer))

        sources = [
            {
                "file_name": node.metadata.get("file_name", "unknown"),
                "score": float(node.score) if node.score is not None else 0.0,
                "text": node.text[:300],
            }
            for node in nodes
        ]

        return {"session_id": session_id, "answer": answer, "sources": sources}

    def get_history(self, session_id: str) -> list[dict]:
        return [
            {
                "role": "user" if msg.role == MessageRole.USER else "assistant",
                "content": msg.content or "",
            }
            for msg in self._history.get(session_id, [])
        ]

    def list_sessions(self) -> list[dict]:
        return [
            {"session_id": sid, "message_count": len(msgs)}
            for sid, msgs in self._history.items()
        ]

    def reset(self, session_id: str) -> None:
        self._history.pop(session_id, None)
