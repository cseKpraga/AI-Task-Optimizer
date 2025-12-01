import pytest
from ml import rule_based_priority, mock_AI_suggestions


def test_rule_based_priority_basic():
    # Higher urgency should yield higher score
    low = rule_based_priority(urgency=1, deadline_hours=None, estimated_time_hours=2, tags="")
    high = rule_based_priority(urgency=5, deadline_hours=1, estimated_time_hours=0.5, tags="urgent,bug")
    assert 0 <= low <= 100
    assert 0 <= high <= 100
    assert high > low


def test_tfidf_recommender():
    # Skip this TF-IDF test if scikit-learn is not installed
    pytest.importorskip("sklearn", reason="sklearn not available; skipping TF-IDF tests")
    from ml import TFIDFRecommender

    docs = [
        "Write documentation for the API",
        "Send email to client",
        "Fix authentication bug in login"
    ]
    r = TFIDFRecommender()
    r.fit(docs)

    res = r.recommend("email to client", top_n=2)
    assert isinstance(res, list)
    assert any('email' in r['task'].lower() for r in res)


def test_mock_ai_suggestions_keywords():
    out = mock_AI_suggestions("Send weekly email", "Please draft and send status email", "email")
    assert 'suggestions' in out and 'subtasks' in out
    assert any('schedule' in s.lower() or 'draft' in s.lower() for s in out['suggestions'] + out['subtasks'])
