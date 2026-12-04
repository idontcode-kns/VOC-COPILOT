import uuid

from pydantic import BaseModel

from app.schemas.common import PageMeta
from app.schemas.review import ReviewOut


class SearchResultItem(ReviewOut):
    pass


class SearchResponse(BaseModel):
    product_id: uuid.UUID | None
    query: str | None
    mode: str
    meta: PageMeta
    items: list[SearchResultItem]