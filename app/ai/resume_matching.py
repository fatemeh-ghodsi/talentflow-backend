"""Hybrid semantic + skills-based resume/job matching."""
from __future__ import annotations
import re
from dataclasses import asdict, dataclass
from functools import lru_cache
from typing import Protocol, Sequence

SKILL_TAXONOMY = ("python", "java", "javascript", "typescript", "sql", "postgresql", "mysql", "mongodb", "fastapi", "django", "flask", "rest api", "docker", "kubernetes", "aws", "azure", "git", "linux", "machine learning", "deep learning", "natural language processing", "nlp", "large language models", "llm", "rag", "retrieval augmented generation", "pytorch", "tensorflow", "scikit-learn", "pandas", "numpy", "data analysis", "data engineering", "ci/cd", "agile")

class TextEncoder(Protocol):
    def encode(self, texts: Sequence[str]) -> Sequence[Sequence[float]]: ...

@dataclass(frozen=True)
class ResumeMatchResult:
    overall_score: float
    semantic_score: float
    skills_score: float
    matched_skills: list[str]
    missing_skills: list[str]
    def to_dict(self) -> dict[str, object]:
        return asdict(self)

def _normalise(text: str) -> str:
    return re.sub(r"\\s+", " ", text.lower()).strip()

def extract_skills(text: str, taxonomy: Sequence[str] = SKILL_TAXONOMY) -> list[str]:
    """Extract known skills using phrase boundaries to avoid substring matches."""
    normalised = _normalise(text)
    return [skill for skill in taxonomy if re.search(rf"(?<![a-z0-9+#.]){re.escape(skill.lower())}(?![a-z0-9+#.])", normalised)]

def _cosine_similarity(left: Sequence[float], right: Sequence[float]) -> float:
    if len(left) != len(right) or not left:
        raise ValueError("Embeddings must be non-empty vectors of equal length.")
    dot = sum(a * b for a, b in zip(left, right))
    ln = sum(a * a for a in left) ** 0.5
    rn = sum(b * b for b in right) ** 0.5
    if ln == 0 or rn == 0:
        return 0.0
    return max(0.0, min(1.0, dot / (ln * rn)))

@lru_cache(maxsize=1)
def _default_encoder() -> TextEncoder:
    try:
        from sentence_transformers import SentenceTransformer
    except ImportError as exc:
        raise RuntimeError("Install optional AI dependencies: pip install -r requirements-ai.txt") from exc
    class Adapter:
        def __init__(self):
            self.model = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")
        def encode(self, texts: Sequence[str]) -> Sequence[Sequence[float]]:
            return self.model.encode(list(texts), normalize_embeddings=True).tolist()
    return Adapter()

def match_resume_to_job(resume_text: str, job_description: str, *, encoder: TextEncoder | None = None, semantic_weight: float = 0.65) -> ResumeMatchResult:
    """Score resume relevance using semantic similarity and explicit skill coverage."""
    if not resume_text.strip() or not job_description.strip():
        raise ValueError("Resume text and job description must not be empty.")
    if not 0.0 <= semantic_weight <= 1.0:
        raise ValueError("semantic_weight must be between 0 and 1.")
    resume_skills = set(extract_skills(resume_text))
    job_skills = extract_skills(job_description)
    matched = [s for s in job_skills if s in resume_skills]
    missing = [s for s in job_skills if s not in resume_skills]
    skills_score = len(matched) / len(job_skills) if job_skills else 0.0
    vectors = (encoder or _default_encoder()).encode([resume_text, job_description])
    if len(vectors) != 2:
        raise ValueError("Encoder must return exactly two embeddings.")
    semantic_score = _cosine_similarity(vectors[0], vectors[1])
    overall = semantic_weight * semantic_score + (1.0 - semantic_weight) * skills_score
    return ResumeMatchResult(round(overall * 100, 2), round(semantic_score * 100, 2), round(skills_score * 100, 2), matched, missing)
