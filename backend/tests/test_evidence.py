from datetime import UTC, datetime, timedelta

from app.services.evidence import EvidenceInput, compute_evidence_strength, compute_growth_rate

NOW = datetime(2026, 1, 1, tzinfo=UTC)


def test_strong_evidence_scores_higher_than_weak():
    strong = compute_evidence_strength(EvidenceInput(
        review_count=40, distinct_sources=4, negative_ratio=0.9,
        most_recent=NOW - timedelta(days=2), oldest=NOW - timedelta(days=20), now=NOW,
    ))
    weak = compute_evidence_strength(EvidenceInput(
        review_count=2, distinct_sources=1, negative_ratio=0.5,
        most_recent=NOW - timedelta(days=170), oldest=NOW - timedelta(days=175), now=NOW,
    ))
    assert 0.0 <= weak < strong <= 1.0


def test_evidence_strength_is_bounded():
    result = compute_evidence_strength(EvidenceInput(
        review_count=1000, distinct_sources=10, negative_ratio=1.0,
        most_recent=NOW, oldest=NOW - timedelta(days=365), now=NOW,
    ))
    assert result <= 1.0


def test_growth_rate_smoothing_avoids_division_by_zero():
    assert compute_growth_rate(recent_count=5, prior_count=0) > 0
    assert compute_growth_rate(recent_count=0, prior_count=0) == 0.0
    assert compute_growth_rate(recent_count=5, prior_count=10) < 0