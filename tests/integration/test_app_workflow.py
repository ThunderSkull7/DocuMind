"""Integration test for the simplified end-to-end DocuMind application workflow."""

from decimal import Decimal
from pathlib import Path

from app.services.state import DocuMindAppState

from documind.config import Settings
from documind.reporting.exporters import export_records_csv, export_records_json
from documind.validation.models import OverallValidationStatus


def test_app_end_to_end_workflow(tmp_path: Path) -> None:
    """Verify Upload -> Extract -> Validate -> Correct -> Re-validate -> Export."""
    settings = Settings(storage_dir=tmp_path / "storage")
    state = DocuMindAppState(settings=settings)

    sample_pdf = Path("data/synthetic_documents/syn_invoice_001_digital.pdf")
    assert sample_pdf.is_file()

    res = state.process_uploaded_pdf(sample_pdf.name, sample_pdf.read_bytes())
    assert res["success"] is True
    doc_id = res["document_id"]
    assert res["validation"].overall_status in {
        OverallValidationStatus.VALID,
        OverallValidationStatus.NEEDS_REVIEW,
    }

    # Apply a user correction that introduces an arithmetic mismatch
    updated = state.save_corrections(doc_id, {"total": Decimal("999999.99")})
    assert updated.has_corrections
    assert updated.effective_validation.overall_status == OverallValidationStatus.NEEDS_REVIEW

    # Export to JSON and CSV
    reviews = state.review_service.list_reviews()
    json_str = export_records_json(reviews)
    csv_str = export_records_csv(reviews)
    assert doc_id in json_str
    assert "999999.99" in csv_str

    # Reset corrections restores original validation
    reset = state.reset_corrections(doc_id)
    assert not reset.has_corrections
    assert reset.effective_validation.overall_status == res["validation"].overall_status
