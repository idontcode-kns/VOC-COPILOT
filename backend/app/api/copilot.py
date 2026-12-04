import time

from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from app.agents.graph import run_copilot
from app.db.session import get_db
from app.schemas.copilot import CopilotChatRequest, CopilotChatResponse
from app.schemas.review import ReviewOut
from app.utils.logging import get_logger, log_event

router = APIRouter(prefix="/api/copilot", tags=["copilot"])
logger = get_logger("app.copilot.api")


@router.post("/chat", response_model=CopilotChatResponse)
def copilot_chat(
    body: CopilotChatRequest, request: Request, session: Session = Depends(get_db)
) -> CopilotChatResponse:
    request_id = getattr(request.state, "request_id", None)
    started = time.perf_counter()
    try:
        out = run_copilot(session, body.message.strip(), body.product)
    except Exception as exc:  # never return a 500 for a copilot failure
        session.rollback()
        log_event(
            logger,
            "copilot_request",
            request_id=request_id,
            success=False,
            error_type=type(exc).__name__,
            latency_ms=round((time.perf_counter() - started) * 1000, 1),
        )
        return CopilotChatResponse(
            answer=(
                "The copilot could not complete this request, so no analysis was produced. "
                "Try again, or use the Search and Problems pages directly."
            ),
            key_findings=[],
            evidence=[],
            sources=[],
            limitations=["An internal error occurred while running the copilot."],
            request_id=request_id,
        )

    log_event(
        logger,
        "copilot_request",
        request_id=request_id,
        success=True,
        tools_used=",".join(out["tools_used"]),
        ai_used=out["ai_used"],
        insufficient=out["insufficient_evidence"],
        latency_ms=round((time.perf_counter() - started) * 1000, 1),
    )
    return CopilotChatResponse(
        answer=out["answer"],
        key_findings=out["key_findings"],
        evidence=[ReviewOut.model_validate(r) for r in out["evidence"]],
        sources=out["sources"],
        limitations=out["limitations"],
        tools_used=out["tools_used"],
        ai_used=out["ai_used"],
        insufficient_evidence=out["insufficient_evidence"],
        request_id=request_id,
    )