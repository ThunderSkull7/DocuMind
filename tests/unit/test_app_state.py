"""Unit tests for simplified DocuMindAppState local JSON persistence."""

from decimal import Decimal
from pathlib import Path

from app.services.state import DocuMindAppState

from documind.config import Settings


def test_app_state_persistence_roundtrip(tmp_path: Path) -> None:
    """Verify that processed records and corrections persist across state reloads."""
    storage_dir = tmp_path / "storage"
    settings = Settings(storage_dir=storage_dir)

    state1 = DocuMindAppState(settings=settings)
    sample_pdf = Path("data/synthetic_documents/syn_invoice_001_digital.pdf")
    res = state1.process_uploaded_pdf(sample_pdf.name, sample_pdf.read_bytes())
    assert res["success"] is True
    doc_id = res["document_id"]

    state1.save_corrections(doc_id, {"total": Decimal("123.45")})

    # Reload from disk
    state2 = DocuMindAppState(settings=settings)
    loaded = state2.review_service.get_review(doc_id)
    assert loaded is not None
    assert loaded.has_corrections
    assert Decimal(str(loaded.effective_fields["total"])) == Decimal("123.45")

    assert state2.delete_document(doc_id) is True
    state3 = DocuMindAppState(settings=settings)
    assert state3.review_service.get_review(doc_id) is None
