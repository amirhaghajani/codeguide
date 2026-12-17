"""Document routes: upload and re-ingest the API document the bot answers from."""

import shutil
from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, UploadFile

from ..config import settings
from ..schemas import DocumentInfo, IngestResponse
from ..services.index_service import IndexService, NoDocumentsError

router = APIRouter(prefix="/documents", tags=["documents"])

ALLOWED_SUFFIXES = {".md", ".txt", ".pdf", ".docx", ".html"}


def get_index_service() -> IndexService:
    return IndexService.instance()


@router.post("/upload", response_model=IngestResponse)
def upload_and_ingest(
    file: UploadFile,
    index_service: Annotated[IndexService, Depends(get_index_service)],
) -> IngestResponse:
    """Upload the API document and (re)build the vector index from data_dir."""
    if not file.filename:
        raise HTTPException(status_code=400, detail="Filename is required")
    suffix = Path(file.filename).suffix.lower()
    if suffix not in ALLOWED_SUFFIXES:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type '{suffix}'; allowed: {sorted(ALLOWED_SUFFIXES)}",
        )
    settings.data_dir.mkdir(parents=True, exist_ok=True)
    # Keep only the base name so an upload cannot write outside data_dir.
    target = settings.data_dir / Path(file.filename).name
    with target.open("wb") as out:
        shutil.copyfileobj(file.file, out)
    try:
        indexed = index_service.ingest_documents()
    except NoDocumentsError as exc:
        raise HTTPException(status_code=409, detail=str(exc))
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Ingestion failed: {exc}")
    return IngestResponse(status="ingested", indexed_files=indexed)


@router.post("/ingest", response_model=IngestResponse)
def ingest(
    index_service: Annotated[IndexService, Depends(get_index_service)],
) -> IngestResponse:
    """(Re)build the vector index from the files already in data_dir."""
    try:
        indexed = index_service.ingest_documents()
    except NoDocumentsError as exc:
        raise HTTPException(status_code=409, detail=str(exc))
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Ingestion failed: {exc}")
    return IngestResponse(status="ingested", indexed_files=indexed)


@router.get("", response_model=list[DocumentInfo])
def list_documents(
    index_service: Annotated[IndexService, Depends(get_index_service)],
) -> list[DocumentInfo]:
    """List the files in data_dir (the corpus the bot answers from)."""
    return index_service.list_documents()
