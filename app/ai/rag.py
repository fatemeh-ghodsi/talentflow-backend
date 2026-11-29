"""Retrieval-augmented question answering with traceable source chunks."""
from __future__ import annotations
import os
from typing import Protocol, Sequence

class AnswerGenerator(Protocol):
    async def generate(self, question: str, contexts: Sequence[str]) -> str: ...

class ExtractiveAnswerGenerator:
    """Safe baseline: returns relevant retrieved passages without inventing facts."""
    async def generate(self, question: str, contexts: Sequence[str]) -> str:
        if not contexts:
            return "I could not find relevant information in the indexed documents."
        return "\\n\\n".join(contexts[:3])

class OpenAIAnswerGenerator:
    """Optional hosted LLM adapter, enabled only when OPENAI_API_KEY is configured."""
    def __init__(self, api_key: str, model: str):
        try:
            from openai import AsyncOpenAI
        except ImportError as exc:
            raise RuntimeError("Install the optional OpenAI package from requirements-ai.txt") from exc
        self.client = AsyncOpenAI(api_key=api_key)
        self.model = model

    async def generate(self, question: str, contexts: Sequence[str]) -> str:
        evidence = "\\n\\n".join(f"[Source {i}] {item}" for i, item in enumerate(contexts, start=1))
        response = await self.client.chat.completions.create(
            model=self.model,
            temperature=0,
            messages=[
                {"role": "system", "content": "Answer using only the supplied evidence. If it does not contain the answer, say so. Cite evidence using [Source N]. Do not infer protected or sensitive personal attributes."},
                {"role": "user", "content": f"Question: {question}\\n\\nEvidence:\\n{evidence}"},
            ],
        )
        return response.choices[0].message.content or "No answer was generated."

async def answer_with_context(question: str, matches: Sequence[dict], generator: AnswerGenerator | None = None) -> dict:
    contexts = [item["content"] for item in matches]
    mode = "extractive"
    selected_generator = generator
    api_key = os.getenv("OPENAI_API_KEY")
    if selected_generator is None and api_key:
        selected_generator = OpenAIAnswerGenerator(api_key, os.getenv("OPENAI_MODEL", "gpt-4o-mini"))
        mode = "llm"
    answer = await (selected_generator or ExtractiveAnswerGenerator()).generate(question, contexts)
    sources = [{"document": item["document_name"], "chunk": item["chunk_index"],
                "similarity": round(float(item["similarity"]), 4)} for item in matches]
    return {"answer": answer, "sources": sources, "mode": mode}