import uuid

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import and_, func, select
from sqlalchemy.orm import Session

from app.api.deps import Pagination, page_meta, resolve_product
from app.db.session import get_db
from app.models.problem import Problem, ProblemReview
from app.models.review import Review
from app.schemas.common import Paginated
from app.schemas.problem import ProblemDetail, ProblemOut

router = APIRouter(prefix="/api/problems", tags=["problems"])


class ProblemFilters:
    def __init__(
        self,
        product: str | None = Query(None, description="Product slug or id"),
        theme: str | None = None,
        severity: str | None = None,
        status: str | None = None,
    ):
        self.product = product
        self.theme = theme
        self.severity = severity
        self.status = status

    def apply(self, stmt, session: Session):
        conditions = []
        if self.product:
            p = resolve_product(session, self.product)
            conditions.append(Problem.product_id == p.id)
        if self.theme:
            conditions.append(Problem.theme == self.theme)
        if self.severity:
            conditions.append(Problem.severity == self.severity)
        if self.status:
            conditions.append(Problem.status == self.status)
        if conditions:
            stmt = stmt.where(and_(*conditions))
        return stmt


@router.get("", response_model=Paginated[ProblemOut])
def list_problems(
    filters: ProblemFilters = Depends(ProblemFilters),
    pagination: Pagination = Depends(Pagination),
    session: Session = Depends(get_db),
):
    base = filters.apply(select(Problem), session)
    total = session.scalar(select(func.count()).select_from(base.subquery())) or 0
    rows = session.scalars(
        base.order_by(Problem.evidence_strength.desc())
        .offset(pagination.offset).limit(pagination.page_size)
    ).all()
    return Paginated(items=rows, meta=page_meta(pagination, total))


@router.get("/{problem_id}", response_model=ProblemDetail)
def get_problem(problem_id: uuid.UUID, session: Session = Depends(get_db)):
    problem = session.get(Problem, problem_id)
    if problem is None:
        raise HTTPException(status_code=404, detail="Problem not found")

    source_rows = session.execute(
        select(Review.source, func.count(Review.id))
        .join(ProblemReview, ProblemReview.review_id == Review.id)
        .where(ProblemReview.problem_id == problem_id)
        .group_by(Review.source)
    ).all()
    source_breakdown = {s: c for s, c in source_rows}

    sample_evidence = session.scalars(
        select(Review)
        .join(ProblemReview, ProblemReview.review_id == Review.id)
        .where(ProblemReview.problem_id == problem_id)
        .order_by(Review.published_at.desc().nullslast())
        .limit(5)
    ).all()

    return ProblemDetail(
        id=problem.id, product_id=problem.product_id, title=problem.title,
        description=problem.description, theme=problem.theme, severity=problem.severity,
        frequency=problem.frequency, growth_rate=problem.growth_rate,
        source_count=problem.source_count, recency_score=problem.recency_score,
        evidence_strength=problem.evidence_strength, ai_confidence=problem.ai_confidence,
        first_seen=problem.first_seen, last_seen=problem.last_seen, status=problem.status,
        source_breakdown=source_breakdown, sample_evidence=sample_evidence,
    )