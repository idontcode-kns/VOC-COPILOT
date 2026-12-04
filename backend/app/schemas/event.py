import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict


class EventOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    product_id: uuid.UUID
    title: str
    description: str | None
    event_type: str
    published_at: datetime
    source_url: str | None
    source_name: str | None
    is_demo: bool