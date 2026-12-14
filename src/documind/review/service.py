"""Simplified review service for applying user corrections and re-validating invoices."""

from datetime import datetime, timezone
from typing import Any

from pydantic import ValidationError as PydanticValidationError

from documind.review.models import ReviewRecord
from documind.schemas.invoice import InvoiceData, InvoiceExtractionRecord
from documind.validation.models import ValidationResult
from documind.validation.service import ValidationService

UTC = timezone.utc


class ReviewService:
    """Manages extracted invoice records, user corrections, and re-validation."""

    def __init__(self, validation_service: ValidationService | None = None) -> None:
        self._validation = validation_service or ValidationService()
        self._reviews: dict[str, ReviewRecord] = {}

    def create_review(
        self,
        extraction_record: InvoiceExtractionRecord,
        validation_result: ValidationResult,
    ) -> ReviewRecord:
        """Create or replace a review record for an extracted document."""
        record = ReviewRecord(
            document_id=extraction_record.document_id,
            original_record=extraction_record,
            original_validation=validation_result,
        )
        self._reviews[extraction_record.document_id] = record
        return record

    def get_review(self, document_id: str) -> ReviewRecord | None:
        """Retrieve a review record by document ID."""
        return self._reviews.get(document_id)

    def list_reviews(self) -> list[ReviewRecord]:
        """List all review records ordered by creation time (newest first)."""
        return sorted(self._reviews.values(), key=lambda r: r.created_at, reverse=True)

    def apply_corrections(
        self,
        document_id: str,
        updates: dict[str, Any],
    ) -> ReviewRecord:
        """Apply user field corrections without mutating the original extraction, then re-validate."""
        review = self._reviews.get(document_id)
        if review is None:
            raise KeyError(f"Review record not found for document: {document_id}")

        new_corrections = dict(review.corrected_fields)
        for field_name, new_val in updates.items():
            orig_val = review.original_record.raw_fields.get(field_name)
            if new_val == orig_val:
                new_corrections.pop(field_name, None)
            else:
                new_corrections[field_name] = new_val

        merged_fields = dict(review.original_record.raw_fields)
        merged_fields.update(new_corrections)

        schema_valid = True
        schema_errors: list[str] = []
        invoice_data: InvoiceData | None = None
        try:
            invoice_data = InvoiceData.model_validate(merged_fields)
        except PydanticValidationError as exc:
            schema_valid = False
            schema_errors = [str(err["msg"]) for err in exc.errors()]

        corrected_record = review.original_record.model_copy(
            update={
                "invoice_data": invoice_data,
                "raw_fields": merged_fields,
                "validation_passed": schema_valid,
                "validation_errors": schema_errors,
            }
        )

        new_validation = self._validation.validate_record(corrected_record)

        updated = review.model_copy(
            update={
                "corrected_fields": new_corrections,
                "corrected_validation": new_validation if new_corrections else None,
                "updated_at": datetime.now(UTC),
            }
        )
        self._reviews[document_id] = updated
        return updated

    def reset_corrections(self, document_id: str) -> ReviewRecord:
        """Clear all user corrections for a document and restore original validation."""
        review = self._reviews.get(document_id)
        if review is None:
            raise KeyError(f"Review record not found for document: {document_id}")

        updated = review.model_copy(
            update={
                "corrected_fields": {},
                "corrected_validation": None,
                "updated_at": datetime.now(UTC),
            }
        )
        self._reviews[document_id] = updated
        return updated

    def delete_review(self, document_id: str) -> bool:
        """Remove a review record from memory."""
        return self._reviews.pop(document_id, None) is not None
