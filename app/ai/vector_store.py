"""PostgreSQL/pgvector storage for document chunks used by semantic retrieval."""
from __future__ import annotations
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

TABLE_SQL = """
CREATE TABLE IF NOT EXISTS ai_document_chunks (
    id BIGSERIAL PRIMARY KEY,
    owner_id BIGINT NOT NULL,
    document_name VARCHAR(255) NOT NULL,
    chunk_index INTEGER NOT NULL,
    content TEXT NOT NULL,
    embedding VECTOR(384) NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
)
"""

async def ensure_vector_store(db: AsyncSession) -> None:
    await db.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
    await db.execute(text(TABLE_SQL))
    await db.execute(text("CREATE INDEX IF NOT EXISTS ix_ai_chunks_owner ON ai_document_chunks (owner_id)"))\n    await db.execute(text("CREATE INDEX IF NOT EXISTS ix_ai_chunks_embedding ON ai_document_chunks USING hnsw (embedding vector_cosine_ops)"))
    await db.commit()

async def save_chunks(db: AsyncSession, owner_id: int, document_name: str, chunks: list[str], vectors) -> int:
    await ensure_vector_store(db)
    for index, (chunk, vector) in enumerate(zip(chunks, vectors)):
        literal = "[" + ",".join(str(float(value)) for value in vector) + "]"
        await db.execute(text("""
            INSERT INTO ai_document_chunks (owner_id, document_name, chunk_index, content, embedding)
            VALUES (:owner_id, :document_name, :chunk_index, :content, CAST(:embedding AS vector))
        """), {"owner_id": owner_id, "document_name": document_name[:255], "chunk_index": index,
               "content": chunk, "embedding": literal})
    await db.commit()
    return len(chunks)

async def search_chunks(db: AsyncSession, owner_id: int, query_vector, limit: int = 5):
    await ensure_vector_store(db)
    literal = "[" + ",".join(str(float(value)) for value in query_vector) + "]"
    result = await db.execute(text("""
        SELECT id, document_name, chunk_index, content,
               1 - (embedding <=> CAST(:embedding AS vector)) AS similarity
        FROM ai_document_chunks
        WHERE owner_id = :owner_id
        ORDER BY embedding <=> CAST(:embedding AS vector)
        LIMIT :limit
    """), {"embedding": literal, "owner_id": owner_id, "limit": limit})
    return [dict(row) for row in result.mappings().all()]
