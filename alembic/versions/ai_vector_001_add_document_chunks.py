"""Add pgvector-backed document chunks for semantic retrieval."""
from alembic import op

revision = "ai_vector_001"
down_revision = "5300f97a4f67"
branch_labels = None
depends_on = None

def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS vector")
    op.execute("""
        CREATE TABLE ai_document_chunks (
            id BIGSERIAL PRIMARY KEY,
            owner_id BIGINT NOT NULL,
            document_name VARCHAR(255) NOT NULL,
            chunk_index INTEGER NOT NULL,
            content TEXT NOT NULL,
            embedding VECTOR(384) NOT NULL,
            created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
        )
    """)
    op.create_index("ix_ai_chunks_owner", "ai_document_chunks", ["owner_id"])
    op.execute("CREATE INDEX ix_ai_chunks_embedding ON ai_document_chunks USING hnsw (embedding vector_cosine_ops)")

def downgrade() -> None:
    op.drop_index("ix_ai_chunks_embedding", table_name="ai_document_chunks")
    op.drop_index("ix_ai_chunks_owner", table_name="ai_document_chunks")
    op.drop_table("ai_document_chunks")