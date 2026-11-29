# TalentFlow AI module: quick start

## Install optional AI packages
```bash
pip install -r requirements.txt
pip install -r requirements-ai.txt
```

The first semantic operation downloads the all-MiniLM-L6-v2 model. It creates 384-dimensional embeddings.

## Start PostgreSQL with pgvector

The Docker Compose service uses the pgvector PostgreSQL 16 image. Keep local secrets in the ignored .env.docker file; never commit credentials.

```bash
docker compose up -d
```

Run the schema migration after configuring DATABASE_URL:

```bash
alembic upgrade head
```

## Start the API

```bash
uvicorn app.main:app --reload
```

Open /docs and authenticate using an existing TalentFlow account. All /ai endpoints require a valid access token.

## Available endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| POST | /ai/parse-resume | Extract text from PDF, DOCX or TXT |
| POST | /ai/match | Compare resume text with a job description |
| POST | /ai/match-file | Parse an uploaded resume and score it against a job |
| POST | /ai/documents/index | Chunk and index text in pgvector |
| POST | /ai/documents/upload | Parse and index an uploaded PDF/DOCX/TXT |
| POST | /ai/ask | Retrieve relevant chunks and return source-grounded passages |

## RAG behavior

The first implementation uses dense vector retrieval and an extractive answer generator. The response includes source document names, chunk numbers and similarity scores. It deliberately does not pretend to generate new facts. The AnswerGenerator interface can later be connected to a hosted or local LLM after credentials, privacy requirements and evaluation criteria are agreed.

Each chunk is associated with the authenticated user's ID. Retrieval filters by that owner ID so one user's indexed documents are not returned to another user.

## Run tests

```bash
pytest -q
```

The ranking-metric tests and resume-matching tests use deterministic fixtures. Full PDF/DOCX and database integration tests should be run against a local test database before production deployment.

## Current limitations

- Scanned PDFs require OCR; this parser handles text-based PDFs.
- The skill vocabulary is a transparent starter taxonomy, not a complete multilingual ontology.
- The default RAG answer is extractive. No external LLM provider or API key is configured.
- PostgreSQL must have permission to enable the pgvector extension.
- Resume relevance scores are decision-support signals only. Human review is required; protected attributes must not be used.