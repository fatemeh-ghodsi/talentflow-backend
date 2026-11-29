"""Retrieval-augmented question answering with traceable source chunks."""
from __future__ import annotations
from typing import Protocol, Sequence

class AnswerGenerator(Protocol):
    def generate(self, question: str, contexts: Sequence[str]) -> str: ...

class ExtractiveAnswerGenerator:
    """Safe baseline: returns relevant retrieved passages without inventing facts."""
    def generate(self, question: str, contexts: Sequence[str]) -> str:
        if not contexts:
            return "I could not find relevant information in the indexed documents."
        return "\\n\\n".join(contexts[:3])

def answer_with_context(question: str, matches: Sequence[dict], generator: AnswerGenerator | None = None) -> dict:
    contexts = [item["content"] for item in matches]
    answer = (generator or ExtractiveAnswerGenerator()).generate(question, contexts)
    sources = [{"document": item["document_name"], "chunk": item["chunk_index"],
                "similarity": round(float(item["similarity"]), 4)} for item in matches]
    return {"answer": answer, "sources": sources, "mode": "extractive"}
