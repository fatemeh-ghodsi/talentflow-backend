import pytest
from app.ai.evaluation import mean_reciprocal_rank, precision_at_k, recall_at_k

def test_ranking_metrics():
    ranked = ["a", "b", "c", "d"]
    relevant = {"b", "d"}
    assert precision_at_k(ranked, relevant, 2) == 0.5
    assert recall_at_k(ranked, relevant, 2) == 0.5
    assert mean_reciprocal_rank(ranked, relevant) == 0.5

def test_empty_relevance_and_invalid_k():
    assert recall_at_k(["a"], set(), 1) == 0.0
    with pytest.raises(ValueError):
        precision_at_k(["a"], {"a"}, 0)
