import sys
import types

import pytest

from app.services import embeddings as emb


def test_empty_input_returns_empty_list():
    assert emb.EmbeddingService().encode([]) == []


def test_dimension_mismatch_is_reported_clearly(monkeypatch):
    class FakeModel:
        def __init__(self, name, device=None):
            self.name = name

        def get_sentence_embedding_dimension(self):
            return 12

    fake_module = types.ModuleType("sentence_transformers")
    fake_module.SentenceTransformer = FakeModel
    monkeypatch.setitem(sys.modules, "sentence_transformers", fake_module)

    service = emb.EmbeddingService()
    with pytest.raises(RuntimeError, match="dimensions"):
        service.encode(["hello"])


@pytest.mark.slow
def test_real_model_returns_unit_vectors_with_correct_dimension():
    service = emb.get_embedding_service()
    vectors = service.encode(["responses are very slow", "the app feels sluggish", "I love the logo"])
    assert len(vectors[0]) == 384
    norm = sum(x * x for x in vectors[0]) ** 0.5
    assert abs(norm - 1.0) < 1e-3

    def cosine(a, b):
        return sum(x * y for x, y in zip(a, b, strict=True))

    assert cosine(vectors[0], vectors[1]) > cosine(vectors[0], vectors[2])