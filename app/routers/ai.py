"""Authenticated AI endpoints for resume parsing, matching and RAG search."""
from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.document_parser import MAX_FILE_SIZE, extract_text
from app.ai.resume_matching import match_resume_to_job, _default_encoder
from app.ai.rag import answer_with_context
from app.ai.vector_store import save_chunks, search_chunks
from app.auth.dependencies import get_current_active_user
from app.core.database import get_db
from app.models.users import User

router = APIRouter(prefix="/ai", tags=["AI Tools"], dependencies=[Depends(get_current_active_user)])

class MatchRequest(BaseModel):
    resume_text: str = Field(min_length=30, max_length=50000)
    job_description: str = Field(min_length=20, max_length=20000)
    semantic_weight: float = Field(default=0.65, ge=0, le=1)

class IndexRequest(BaseModel):
    document_name: str = Field(min_length=1, max_length=255)
    text: str = Field(min_length=30, max_length=100000)

class QuestionRequest(BaseModel):
    question: str = Field(min_length=3, max_length=2000)
    top_k: int = Field(default=5, ge=1, le=10)

def _chunks(text: str, size: int = 700, overlap: int = 100) -> list[str]:
    words = text.split()
    if not words:
        return []
    chunks = []
    start = 0
    while start < len(words):
        chunk = " ".join(words[start:start + size])
        if chunk:
            chunks.append(chunk)
        start += size - overlap
    return chunks

@router.post("/parse-resume")
async def parse_resume(file: UploadFile = File(...), current_user: User = Depends(get_current_active_user)):
    content = await file.read(MAX_FILE_SIZE + 1)
    try:
        parsed = extract_text(file.filename or "resume.txt", content)
    except (ValueError, RuntimeError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"filename": file.filename, "character_count": len(parsed), "text": parsed}

@router.post("/match")
async def match_resume(payload: MatchRequest, current_user: User = Depends(get_current_active_user)):
    try:
        result = match_resume_to_job(payload.resume_text, payload.job_description,
                                     semantic_weight=payload.semantic_weight)
    except (ValueError, RuntimeError) as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return result.to_dict()

@router.post("/documents/index", status_code=status.HTTP_201_CREATED)
async def index_document(payload: IndexRequest, current_user: User = Depends(get_current_active_user),
                         db: AsyncSession = Depends(get_db)):
    chunks = _chunks(payload.text)
    if not chunks:
        raise HTTPException(status_code=422, detail="Document has no indexable text.")
    vectors = _default_encoder().encode(chunks)
    try:
        count = await save_chunks(db, current_user.id, payload.document_name, chunks, vectors)
    except Exception as exc:
        await db.rollback()
        raise HTTPException(status_code=503, detail="Vector storage is unavailable. Check pgvector setup.") from exc
    return {"document_name": payload.document_name, "chunks_indexed": count}

@router.post("/ask")
async def ask_documents(payload: QuestionRequest, current_user: User = Depends(get_current_active_user),
                        db: AsyncSession = Depends(get_db)):
    try:
        vector = _default_encoder().encode([payload.question])[0]
        matches = await search_chunks(db, current_user.id, vector, payload.top_k)
    except Exception as exc:
        raise HTTPException(status_code=503, detail="Semantic retrieval is unavailable. Check model and pgvector setup.") from exc
    return await answer_with_context(payload.question, matches)


@router.post("/match-file")
async def match_resume_file(
    job_description: str = Query(..., min_length=20, max_length=20000),
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_active_user),
):
    content = await file.read(MAX_FILE_SIZE + 1)
    try:
        resume_text = extract_text(file.filename or "resume.txt", content)
        result = match_resume_to_job(resume_text, job_description)
    except (ValueError, RuntimeError) as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return {"filename": file.filename, "character_count": len(resume_text), **result.to_dict()}


@router.post("/documents/upload", status_code=status.HTTP_201_CREATED)
async def upload_and_index_document(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    content = await file.read(MAX_FILE_SIZE + 1)
    try:
        document_text = extract_text(file.filename or "document.txt", content)
    except (ValueError, RuntimeError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    chunks = _chunks(document_text)
    vectors = _default_encoder().encode(chunks)
    try:
        count = await save_chunks(db, current_user.id, file.filename or "document", chunks, vectors)
    except Exception as exc:
        await db.rollback()
        raise HTTPException(status_code=503, detail="Vector storage is unavailable. Check pgvector setup.") from exc
    return {"filename": file.filename, "character_count": len(document_text), "chunks_indexed": count}
