"""Simplified domain models for user review and field corrections."""

import uuid
from datetime import datetime, timezone
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from documind.schemas.invoice import InvoiceExtractionRecord
from documind.validation.models import ValidationResult

UTC = timezone.utc


class ReviewRecord(BaseModel):
    """Stores an extracted invoice, its validation result, and any user corrections."""

    model_config = ConfigDict(extra="forbid", arbitrary_types_allowed=True)

    review_id: str = Field(
        default_factory=lambda: f"REV-{uuid.uuid4().hex[:10].upper()}",
        description="Unique review identifier",
    )
    document_id: str = Field(..., description="Document identifier")
    original_record: InvoiceExtractionRecord = Field(
        ..., description="Original immutable extraction record"
    )
    original_validation: ValidationResult = Field(
        ..., description="Validation result for the original extraction"
    )
    corrected_fields: dict[str, Any] = Field(
        default_factory=dict,
        description="User-corrected field values keyed by field name",
    )
    corrected_validation: ValidationResult | None = Field(
        default=None,
        description="Validation result after applying user corrections",
    )
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(UTC),
        description="Creation timestamp",
    )
    updated_at: datetime = Field(
        default_factory=lambda: datetime.now(UTC),
        description="Last update timestamp",
    )

    @property
    def effective_fields(self) -> dict[str, Any]:
        """Return original raw fields merged with any user corrections."""
        merged = dict(self.original_record.raw_fields)
        merged.update(self.corrected_fields)
        return merged

    @property
    def effective_validation(self) -> ValidationResult:
        """Return the latest validation result (corrected if available, else original)."""
        return self.corrected_validation or self.original_validation

    @property
    def has_corrections(self) -> bool:
        """Return True if the user has modified any extracted fields."""
        return len(self.corrected_fields) > 0
