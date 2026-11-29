import pytest
from app.ai.resume_matching import extract_skills, match_resume_to_job

class FakeEncoder:
    def encode(self, texts):
        return [[1.0, 0.0], [1.0, 0.0]] if texts[0] == texts[1] else [[1.0, 0.0], [0.0, 1.0]]

def test_extract_skills_and_avoid_substrings():
    found = set(extract_skills("Python, FastAPI, machine learning and PostgreSQL"))
    assert found == {"python", "postgresql", "fastapi", "machine learning"}
    assert "sql" not in extract_skills("NoSQL database experience")

def test_hybrid_score_and_skill_gaps():
    result = match_resume_to_job("Python FastAPI PostgreSQL Docker", "Need Python, FastAPI, Docker and AWS", encoder=FakeEncoder())
    assert result.semantic_score == 0.0
    assert result.skills_score == 75.0
    assert result.matched_skills == ["python", "fastapi", "docker"]
    assert result.missing_skills == ["aws"]
    assert result.overall_score == 26.25

def test_empty_inputs_are_rejected():
    with pytest.raises(ValueError):
        match_resume_to_job(" ", "Python role", encoder=FakeEncoder())

def test_invalid_weight_is_rejected():
    with pytest.raises(ValueError):
        match_resume_to_job("Python", "Python role", encoder=FakeEncoder(), semantic_weight=1.5)
