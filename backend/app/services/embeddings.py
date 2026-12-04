"""Local, free embedding service using SentenceTransformers.

Runs on the configured device (auto -> CUDA if available, else CPU), so it
works on an RTX 3050 4GB and falls back cleanly on a CPU-only machine.
"""

from functools import lru_cache

from app.config import get_settings
from app.utils.logging import get_logger

logger = get_logger("app.embeddings")


def _resolve_device(requested: str) -> str:
    if requested in ("cpu", "cuda"):
        return requested
    try:
        import torch

        return "cuda" if torch.cuda.is_available() else "cpu"
    except Exception:
        return "cpu"


class EmbeddingService:
    def __init__(self) -> None:
        settings = get_settings()
        self.model_name = settings.embedding_model
        self.dimension = settings.embedding_dim
        self.batch_size = settings.embedding_batch_size
        self.device = _resolve_device(settings.embedding_device)
        self._model = None

    def _load(self):
        if self._model is None:
            from sentence_transformers import SentenceTransformer

            logger.info(
                "embedding_model_loading",
                extra={"model": self.model_name, "device": self.device},
            )
            self._model = SentenceTransformer(self.model_name, device=self.device)
            actual_dim = self._model.get_sentence_embedding_dimension()
            if actual_dim != self.dimension:
                raise RuntimeError(
                    f"EMBEDDING_MODEL '{self.model_name}' outputs {actual_dim} dimensions, "
                    f"but EMBEDDING_DIM is {self.dimension} and the database column is "
                    f"vector({self.dimension}). Update EMBEDDING_DIM and rerun the migration, "
                    f"or choose a model with matching dimensionality."
                )
        return self._model

    def encode(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []
        model = self._load()
        vectors = model.encode(
            texts,
            batch_size=self.batch_size,
            show_progress_bar=False,
            normalize_embeddings=True,
            convert_to_numpy=True,
        )
        return [v.tolist() for v in vectors]


@lru_cache
def get_embedding_service() -> EmbeddingService:
    return EmbeddingService()