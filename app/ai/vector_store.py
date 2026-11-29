"""PostgreSQL/pgvector storage for document chunks used by semantic retrieval."""
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

async def save_chunks(db: AsyncSession, owner_id: int, document_name: str, chunks: list[str], vectors) -> int:
    if len(chunks) != len(vectors):
        raise ValueError("Each document chunk must have exactly one embedding.")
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