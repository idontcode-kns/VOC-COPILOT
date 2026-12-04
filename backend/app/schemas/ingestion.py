from pydantic import BaseModel


class IngestionRunRequest(BaseModel):
    source: str


class IngestionRunResponse(BaseModel):
    status: str
    source: str
    records_collected: int
    message: str
    configuration_required: list[str] = []