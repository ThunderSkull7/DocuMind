"""Unit tests for simplified user review, field corrections, and re-validation."""

from datetime import date
from decimal import Decimal

from documind.review.service import ReviewService
from documind.schemas.invoice import (
    InvoiceData,
    InvoiceExtractionRecord,
)
from documind.validation.models import OverallValidationStatus
from documind.validation.service import ValidationService


def _make_record(total: Decimal = Decimal("120.00")) -> InvoiceExtractionRecord:
    raw = {
        "vendor_name": "Acme Corp",
        "invoice_number": "INV-100",
        "invoice_date": date(2024, 5, 1),
        "currency": "USD",
        "subtotal": Decimal("100.00"),
        "tax": Decimal("10.00"),
        "total": total,
    }
    return InvoiceExtractionRecord(
        document_id="DOC-REV-01",
        file_name="sample.pdf",
        document_type="digital",
        invoice_data=InvoiceData.model_validate(raw),
        raw_fields=raw,
        validation_passed=True,
    )


def test_apply_corrections_preserves_original_and_revalidates() -> None:
    val_svc = ValidationService()
    rev_svc = ReviewService(validation_service=val_svc)

    # Mismatched total (120 != 100 + 10) -> NEEDS_REVIEW
    rec = _make_record(total=Decimal("120.00"))
    initial_val = val_svc.validate_record(rec)
    assert initial_val.overall_status == OverallValidationStatus.NEEDS_REVIEW

    rev = rev_svc.create_review(rec, initial_val)
    assert not rev.has_corrections

    # Correct total to 110.00 -> VALID
    updated = rev_svc.apply_corrections("DOC-REV-01", {"total": Decimal("110.00")})
    assert updated.has_corrections
    assert updated.original_record.raw_fields["total"] == Decimal("120.00")
    assert updated.effective_fields["total"] == Decimal("110.00")
    assert updated.effective_validation.overall_status == OverallValidationStatus.VALID

    # Reset restores original validation
    reset = rev_svc.reset_corrections("DOC-REV-01")
    assert not reset.has_corrections
    assert reset.effective_validation.overall_status == OverallValidationStatus.NEEDS_REVIEW
