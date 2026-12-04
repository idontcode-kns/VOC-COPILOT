from datetime import UTC, datetime

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.config import get_settings
from app.db.session import get_db
from app.models.ingestion import IngestionRun
from app.models.product import Source
from app.schemas.ingestion import IngestionRunRequest, IngestionRunResponse
from app.services.text_normalize import normalize_source_name

router = APIRouter(prefix="/api/ingestion", tags=["ingestion"])


@router.post("/run", response_model=IngestionRunResponse)
def run_ingestion(body: IngestionRunRequest, session: Session = Depends(get_db)):
    """Validates a connector and logs the attempt. Live adapters ship in Milestone 4
    (scripts/ingest.py); this endpoint never crashes on a missing or unconfigured source."""
    settings = get_settings()
    source = normalize_source_name(body.source)

    source_row = session.get(Source, source)
    if source_row is None or not source_row.enabled:
        message = f"Unknown or disabled source '{source}'."
        session.add(IngestionRun(
            source=source, status="disabled", finished_at=datetime.now(UTC), message=message
        ))
        session.commit()
        return IngestionRunResponse(
            status="disabled", source=source, records_collected=0,
            message=message, configuration_required=[],
        )

    missing: list[str] = []
    if source == "youtube" and not settings.youtube_api_key:
        missing.append("YOUTUBE_API_KEY")
    if source == "reddit" and (not settings.reddit_client_id or not settings.reddit_client_secret):
        missing += ["REDDIT_CLIENT_ID", "REDDIT_CLIENT_SECRET"]

    if missing:
        message = f"{source} API credentials not configured."
        session.add(IngestionRun(
            source=source, status="disabled", finished_at=datetime.now(UTC),
            message=message, details={"missing": missing},
        ))
        session.commit()
        return IngestionRunResponse(
            status="disabled", source=source, records_collected=0,
            message=message, configuration_required=missing,
        )

    message = (
        "Connector adapters are not yet wired to the API (planned for Milestone 4). "
        "Run 'python scripts\\ingest.py --source " + source + "' from the command line."
    )
    session.add(IngestionRun(
        source=source, status="disabled", finished_at=datetime.now(UTC), message=message
    ))
    session.commit()
    return IngestionRunResponse(
        status="disabled", source=source, records_collected=0,
        message=message, configuration_required=[],
    )