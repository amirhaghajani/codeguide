# CodeGuide Assistant

A small FastAPI service that answers questions about an API document using RAG
built with [LlamaIndex](https://docs.llamaindex.ai/). The LLM and the embedding
model are both called through an OpenAI-compatible endpoint, so it works with
OpenAI, Ollama, LM Studio, vLLM, OpenRouter, etc.

You upload a document (`.md`, `.txt`, `.pdf`, `.docx`, `.html`), it is chunked
and embedded into a local vector index, and every chat answer is grounded in
the retrieved chunks. Each `session_id` keeps its own conversation history so
follow-up questions work.

## Quick start

```powershell
cd C:\p\codeguide\assistant

# 1. Configure the endpoints
Copy-Item .env.example .env
# then edit .env: LLM_* for answers, EMBED_* for embeddings (can differ)

# 2. Install dependencies (Python 3.12 or 3.13 recommended)
uv venv --python 3.12 .venv
uv pip install --python .venv\Scripts\python.exe -r requirements.txt
# without uv:
# py -3.12 -m venv .venv
# .venv\Scripts\python -m pip install -r requirements.txt

# 3. Run the app
.venv\Scripts\python -m uvicorn app.main:app --reload
```

Open <http://127.0.0.1:8000>:
1. Click **Upload document** and pick your API document.
2. Ask questions in the input box at the bottom.

Interactive API docs are at <http://127.0.0.1:8000/docs>.

## Configuration (`.env`)

The answer model and the embedding model use independent OpenAI-compatible
endpoints, so you can embed with a local Ollama while sending answers to a
hosted provider (or the other way around).

| Variable | Required | Description |
|---|---|---|
| `LLM_BASE_URL` | yes | Answer endpoint base URL, including `/v1` (e.g. `http://localhost:11434/v1`) |
| `LLM_API_TOKEN` | yes | Token/key for the answer endpoint (any non-empty value for local servers) |
| `LLM_MODEL` | yes | Chat model name (e.g. `llama3.1:8b`, `gpt-4o-mini`) |
| `EMBED_BASE_URL` | no | Embedding endpoint base URL; defaults to `LLM_BASE_URL` |
| `EMBED_API_TOKEN` | no | Token/key for the embedding endpoint; defaults to `LLM_API_TOKEN` |
| `EMBED_MODEL` | yes | Embedding model name served by that endpoint (e.g. `nomic-embed-text`) |

Example: local embeddings, hosted answers.

```dotenv
LLM_BASE_URL=https://openrouter.ai/api/v1
LLM_API_TOKEN=sk-or-...
LLM_MODEL=z-ai/glm-4.6

EMBED_BASE_URL=http://localhost:11434/v1
EMBED_API_TOKEN=ollama
EMBED_MODEL=nomic-embed-text
```

`GET /health` reports which endpoint/model each role uses. The embedding
endpoint and model are recorded in `storage/embed_config.json`; changing
`EMBED_BASE_URL` or `EMBED_MODEL` automatically re-embeds the document on the
next chat, because an index built with different vectors cannot be reused.

Other tunables in `app/config.py`: `TOP_K` (retrieved chunks, default 4),
`CHUNK_SIZE`, `CHUNK_OVERLAP`, `HISTORY_LIMIT`.

`data/` holds the uploaded documents and `storage/` holds the persisted vector
index; both are created automatically. Uploaded files and the index are
git-ignored. Delete `storage/` to force a re-embed on the next chat, or call
`POST /documents/ingest`.

## API

| Method | Path | Description |
|---|---|---|
| `GET` | `/` | Built-in chat UI |
| `GET` | `/health` | Liveness check plus the answer and embedding endpoints in use |
| `POST` | `/documents/upload` | Upload a document (multipart `file`) and rebuild the index |
| `POST` | `/documents/ingest` | Rebuild the index from files already in `data/` |
| `GET` | `/documents` | List files in `data/` |
| `POST` | `/chat` | `{"message": "...", "session_id": "..."}` → answer + sources |
| `GET` | `/chat/{session_id}/history` | Messages of one session |
| `GET` | `/chat/sessions` | All in-memory sessions |
| `DELETE` | `/chat/{session_id}` | Clear a session's history |

Example:

```powershell
curl.exe -X POST http://127.0.0.1:8000/chat `
  -H "Content-Type: application/json" `
  -d "{\"message\": \"How do I create an order?\", \"session_id\": \"demo\"}"
```

Responses include `sources` (file name, similarity score, chunk excerpt) so you
can see which part of the document the answer came from. Errors: `409` when no
document is indexed yet, `502` when the LLM/embedding endpoint fails.

## Project layout

```
assistant/
  app/
    main.py                 FastAPI app, lifespan, static UI mount
    config.py               settings loaded from .env
    schemas.py              request/response models
    routers/
      chat.py               /chat endpoints
      documents.py          /documents endpoints
    services/
      llm_service.py        OpenAI-compatible LLM (llama_index OpenAILike)
      index_service.py      chunking, embedding, persisted VectorStoreIndex
      chat_service.py       retrieval + grounded prompt + session history
    static/index.html       minimal chat UI
  data/                     uploaded documents (uploads git-ignored)
  storage/                  persisted vector index (git-ignored)
  .env                      local config (git-ignored)
  .env.example              config template
  requirements.txt
```

Note: sessions and history are in memory and reset when the server restarts.
