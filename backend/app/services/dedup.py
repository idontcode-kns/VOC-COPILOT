"""Duplicate detection.

Two passes, run in order:
  1. Exact: same normalized-text hash within a product.
  2. Semantic: cosine similarity above a threshold, compared only within
     reviews that share the same theme (keeps comparisons cheap and avoids
     flagging two unrelated complaints as duplicates just because both are short).

Nothing is ever deleted. Duplicates are linked via review_duplicates and
flagged with is_duplicate + duplicate_group so legitimate repeated complaints
(a real, separate signal) are never destroyed.
"""

from dataclasses import dataclass
from uuid import UUID

import numpy as np

SEMANTIC_SIMILARITY_THRESHOLD = 0.93


@dataclass
class DedupCandidate:
    id: UUID
    review_hash: str
    theme: str | None
    published_at: object  # datetime | None, only used for ordering
    embedding: list[float] | None


@dataclass
class DedupResult:
    canonical_id: UUID
    duplicate_id: UUID
    method: str  # "exact_hash" | "semantic"
    similarity: float


def _sort_key(c: DedupCandidate):
    # Earliest published_at wins as canonical; None sorts last.
    return (c.published_at is None, c.published_at)


def _clamp_similarity(value: float) -> float:
    """float32 dot products can land a hair above 1.0; the DB column allows only 0..1."""
    return float(min(1.0, max(0.0, value)))


def find_exact_duplicates(candidates: list[DedupCandidate]) -> list[DedupResult]:
    groups: dict[str, list[DedupCandidate]] = {}
    for c in candidates:
        groups.setdefault(c.review_hash, []).append(c)

    results: list[DedupResult] = []
    for group in groups.values():
        if len(group) < 2:
            continue
        ordered = sorted(group, key=_sort_key)
        canonical, rest = ordered[0], ordered[1:]
        for dup in rest:
            results.append(DedupResult(canonical.id, dup.id, "exact_hash", 1.0))
    return results


def find_semantic_duplicates(
    candidates: list[DedupCandidate], threshold: float = SEMANTIC_SIMILARITY_THRESHOLD
) -> list[DedupResult]:
    with_embeddings = [c for c in candidates if c.embedding is not None]
    by_theme: dict[str | None, list[DedupCandidate]] = {}
    for c in with_embeddings:
        by_theme.setdefault(c.theme, []).append(c)

    results: list[DedupResult] = []
    for group in by_theme.values():
        if len(group) < 2:
            continue
        ordered = sorted(group, key=_sort_key)
        matrix = np.array([c.embedding for c in ordered], dtype=np.float32)
        # Embeddings are already unit-normalized, so dot product == cosine similarity.
        sims = matrix @ matrix.T
        claimed: set[int] = set()
        for i in range(len(ordered)):
            if i in claimed:
                continue
            for j in range(i + 1, len(ordered)):
                if j in claimed or sims[i, j] < threshold:
                    continue
                results.append(
                    DedupResult(
                        ordered[i].id,
                        ordered[j].id,
                        "semantic",
                        _clamp_similarity(float(sims[i, j])),
                    )
                )
                claimed.add(j)
    return results