# AI Resume Matching

TalentFlow's first AI capability is a hybrid resume-to-job relevance scorer. It combines dense semantic embeddings with explicit skill coverage so candidates are not ranked only by exact keyword overlap.

## Scoring
- 65% semantic similarity from sentence-transformers/all-MiniLM-L6-v2 embeddings.
- 35% skill coverage: matched job skills divided by detected job skills.
- Component scores and matched/missing skills are returned for explainability.
- Weighting is configurable through semantic_weight (0–1).

The encoder is loaded lazily and cached once per process. The matching function does not persist candidate data.

## Install

```bash
pip install -r requirements.txt
pip install -r requirements-ai.txt
```

The first semantic match downloads the model from Hugging Face. For offline or restricted environments, inject an implementation of the TextEncoder protocol.

## Use

```python
from app.ai.resume_matching import match_resume_to_job

result = match_resume_to_job(
    resume_text="Python, FastAPI, PostgreSQL and Docker experience...",
    job_description="Python developer with FastAPI and AWS...",
)
print(result.to_dict())
```

## Test without downloading a model

```bash
pip install pytest
pytest -q tests/test_resume_matching.py
```

## Limitations and responsible use
- The initial skill taxonomy is transparent and should be expanded with reviewed job-market vocabulary and multilingual aliases.
- This score is decision support, not an automated hiring decision.
- Do not use protected characteristics or infer them from resumes.
- Evaluate on a representative, consented dataset before recruitment use; track precision@k, recall@k and subgroup error rates.
- PDF/DOCX parsing, persistent vector search, authenticated API integration and recruiter-facing workflows remain follow-up work.
