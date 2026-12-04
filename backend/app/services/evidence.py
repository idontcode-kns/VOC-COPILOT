"""Evidence-strength scoring.

Evidence strength and AI confidence are deliberately different numbers:
- AI confidence: how sure the classifier is about a single label.
- Evidence strength: how much a PM should trust that a *pattern* is real,
  based on independent corroboration (volume, source diversity, recency,
  agreement), regardless of how confident any one classification was.
"""

from dataclasses import dataclass
from datetime import datetime


@dataclass
class EvidenceInput:
    review_count: int
    distinct_sources: int
    negative_ratio: float  # 0-1, agreement toward the dominant sentiment
    most_recent: datetime | None
    oldest: datetime | None
    now: datetime
    avg_pairwise_similarity: float | None = None  # 0-1, from embeddings; optional


def _recency_score(most_recent: datetime | None, now: datetime) -> float:
    if most_recent is None:
        return 0.0
    age_days = max(0.0, (now - most_recent).total_seconds() / 86400)
    # Full score inside 30 days, decays to ~0 by 180 days.
    if age_days <= 30:
        return 1.0
    if age_days >= 180:
        return 0.0
    return max(0.0, 1.0 - (age_days - 30) / 150)


def _volume_score(count: int) -> float:
    if count <= 0:
        return 0.0
    # log-ish saturation: 3 reviews -> ~0.3, 10 -> ~0.6, 30+ -> ~1.0
    return min(1.0, count / 30)


def _source_diversity_score(distinct_sources: int) -> float:
    return min(1.0, distinct_sources / 4)


def _trend_consistency_score(oldest: datetime | None, most_recent: datetime | None) -> float:
    """Higher when evidence spans more than a single day, i.e. it's a pattern, not one event."""
    if not oldest or not most_recent:
        return 0.0
    span_days = max(0.0, (most_recent - oldest).total_seconds() / 86400)
    return min(1.0, span_days / 14)


def compute_evidence_strength(data: EvidenceInput) -> float:
    weights = {
        "volume": 0.25,
        "sources": 0.25,
        "recency": 0.15,
        "agreement": 0.15,
        "trend": 0.10,
        "similarity": 0.10,
    }
    scores = {
        "volume": _volume_score(data.review_count),
        "sources": _source_diversity_score(data.distinct_sources),
        "recency": _recency_score(data.most_recent, data.now),
        "agreement": max(0.0, min(1.0, data.negative_ratio)),
        "trend": _trend_consistency_score(data.oldest, data.most_recent),
        "similarity": data.avg_pairwise_similarity if data.avg_pairwise_similarity is not None else 0.5,
    }
    total = sum(scores[k] * weights[k] for k in weights)
    return round(max(0.0, min(1.0, total)), 4)


def compute_growth_rate(recent_count: int, prior_count: int) -> float:
    """Fractional change from the prior period to the recent period.

    0.5 = 50% more mentions; -0.3 = 30% fewer. Uses +1 smoothing so a jump
    from 0 to N doesn't divide by zero, while still reading as strong growth.
    """
    return round((recent_count - prior_count) / (prior_count + 1), 4)