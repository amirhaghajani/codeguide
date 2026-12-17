"""Chat routes: ask questions about the API document."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException

from ..schemas import ChatMessageOut, ChatRequest, ChatResponse, SessionInfo
from ..services.chat_service import ChatService
from ..services.index_service import NoDocumentsError

router = APIRouter(prefix="/chat", tags=["chat"])


def get_chat_service() -> ChatService:
    return ChatService.instance()


@router.post("", response_model=ChatResponse)
def send_message(
    request: ChatRequest,
    chat_service: Annotated[ChatService, Depends(get_chat_service)],
) -> ChatResponse:
    """Ask a question; the answer is grounded in the ingested API document.

    Send the same `session_id` to keep follow-up context in one conversation.
    """
    try:
        result = chat_service.chat(request.session_id, request.message)
    except NoDocumentsError as exc:
        raise HTTPException(status_code=409, detail=str(exc))
    except Exception as exc:  # LLM endpoint or embedding problems surface as 502
        raise HTTPException(status_code=502, detail=f"Chat failed: {exc}")
    return ChatResponse(**result)


@router.get("/sessions", response_model=list[SessionInfo])
def list_sessions(
    chat_service: Annotated[ChatService, Depends(get_chat_service)],
) -> list[SessionInfo]:
    """List every in-memory chat session."""
    return chat_service.list_sessions()


@router.get("/{session_id}/history", response_model=list[ChatMessageOut])
def get_history(
    session_id: str,
    chat_service: Annotated[ChatService, Depends(get_chat_service)],
) -> list[ChatMessageOut]:
    """List the messages exchanged in a session."""
    return chat_service.get_history(session_id)


@router.delete("/{session_id}", status_code=204)
def reset_session(
    session_id: str,
    chat_service: Annotated[ChatService, Depends(get_chat_service)],
) -> None:
    """Clear a session's conversation history."""
    chat_service.reset(session_id)
