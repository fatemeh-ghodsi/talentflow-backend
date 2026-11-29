import asyncio
import pytest
from app.ai.document_parser import extract_text
from app.ai.rag import answer_with_context

def test_plain_text_resume_parser():
    parsed = extract_text("resume.txt", b"Python developer\nFastAPI and PostgreSQL experience")
    assert "Python developer" in parsed
    assert "FastAPI" in parsed

def test_parser_rejects_unsupported_extensions():
    with pytest.raises(ValueError):
        extract_text("resume.exe", b"not a resume")

def test_rag_response_includes_source_provenance():
    matches = [{
        "content": "The candidate has Python and SQL experience.",
        "document_name": "candidate.txt",
        "chunk_index": 2,
        "similarity": 0.87,
    }]
    result = asyncio.run(answer_with_context("What skills?", matches))
    assert "Python and SQL" in result["answer"]
    assert result["sources"][0]["document"] == "candidate.txt"
    assert result["sources"][0]["chunk"] == 2
    assert result["mode"] == "extractive"

def test_rag_handles_no_retrieved_context():
    result = asyncio.run(answer_with_context("Unknown question", []))
    assert "could not find relevant information" in result["answer"]