from datetime import UTC, datetime, timedelta

from app.services.dedup import DedupCandidate, find_exact_duplicates, find_semantic_duplicates

NOW = datetime(2026, 1, 1, tzinfo=UTC)


def test_exact_duplicates_keep_earliest_as_canonical():
    c1 = DedupCandidate(id="a", review_hash="h1", theme="ux", published_at=NOW, embedding=None)
    c2 = DedupCandidate(
        id="b", review_hash="h1", theme="ux", published_at=NOW - timedelta(days=1), embedding=None
    )
    c3 = DedupCandidate(id="c", review_hash="h2", theme="ux", published_at=NOW, embedding=None)

    results = find_exact_duplicates([c1, c2, c3])
    assert len(results) == 1
    assert results[0].canonical_id == "b"
    assert results[0].duplicate_id == "a"


def test_semantic_duplicates_only_within_same_theme():
    close = [1.0, 0.0, 0.0]
    also_close = [0.99, 0.14, 0.0]
    far = [0.0, 1.0, 0.0]

    a = DedupCandidate(id="a", review_hash="x1", theme="ux", published_at=NOW, embedding=close)
    b = DedupCandidate(id="b", review_hash="x2", theme="ux", published_at=NOW, embedding=also_close)
    c = DedupCandidate(id="c", review_hash="x3", theme="performance", published_at=NOW, embedding=close)
    d = DedupCandidate(id="d", review_hash="x4", theme="ux", published_at=NOW, embedding=far)

    results = find_semantic_duplicates([a, b, c, d], threshold=0.9)
    pairs = {(r.canonical_id, r.duplicate_id) for r in results}
    assert ("a", "b") in pairs
    assert not any("c" in p for p in pairs)  # different theme, never compared
    assert not any("d" in p for p in pairs)  # not similar enough