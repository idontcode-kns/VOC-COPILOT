
"""One bad record must not stop an ingestion run."""

import uuid

from sqlalchemy import delete, func, select

from app.ingestion.base import RawRecord, SourceAdapter
from app.models.ingestion import IngestionRun
from app.models.product import Product
from app.models.review import Review
from app.services.ingest_pipeline import run_adapter


class FakeAdapter(SourceAdapter):
    name = "local_import"
    display_name = "Fake"
    support_level = "DEMO_ONLY"

    def __init__(self, records):
        self._records = records

    def fetch(self, limit):
        yield from self._records


def test_bad_records_do_not_stop_the_run(db):
    slug = f"ingest-test-{uuid.uuid4().hex[:8]}"
    product = Product(slug=slug, name="Ingest Test", company="Test")
    db.add(product)
    db.commit()
    run_id = None
    try:
        records = [
            RawRecord(source_id="t1", text="Great tool but slow sometimes", rating=4),
            RawRecord(source_id="t2", text="   "),  # empty text: skipped
            RawRecord(source_id="", text="record without an id"),  # invalid: counted as an error
            RawRecord(source_id="t1", text="Great tool but slow sometimes", rating=4),  # duplicate
        ]
        result = run_adapter(db, product, FakeAdapter(records), 100, {})
        run_id = result["run_id"]

        assert result["status"] == "partial"
        assert result["records_collected"] == 1
        assert result["errors"] == 1
        assert result["records_skipped"] == 2
        stored = db.scalar(select(func.count(Review.id)).where(Review.product_id == product.id))
        assert stored == 1
    finally:
        db.rollback()
        db.execute(delete(Product).where(Product.slug == slug))
        if run_id:
            db.execute(delete(IngestionRun).where(IngestionRun.id == uuid.UUID(run_id)))
        db.commit()