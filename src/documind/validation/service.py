"""Validation orchestration service coordinating arithmetic, business rules, and discrepancies."""

from datetime import datetime, timezone

from documind.schemas.invoice import InvoiceExtractionRecord
from documind.validation.arithmetic import ArithmeticValidator
from documind.validation.business_rules import BusinessRulesValidator
from documind.validation.duplicate_detection import DuplicateDetector
from documind.validation.models import (
    Discrepancy,
    OverallValidationStatus,
    Severity,
    ValidationOutcome,
    ValidationResult,
)

UTC = timezone.utc


class ValidationService:
    """Orchestrates business rule validation, arithmetic checks, and duplicate screening."""

    def __init__(
        self,
        arithmetic_validator: ArithmeticValidator | None = None,
        business_rules_validator: BusinessRulesValidator | None = None,
        duplicate_detector: DuplicateDetector | None = None,
    ) -> None:
        self.arithmetic = arithmetic_validator or ArithmeticValidator()
        self.business_rules = business_rules_validator or BusinessRulesValidator()
        self.duplicates = duplicate_detector or DuplicateDetector()

    def validate_record(
        self,
        record: InvoiceExtractionRecord,
        source_hash: str | None = None,
    ) -> ValidationResult:
        """Execute all business validation rules against an extracted invoice record.

        Args:
            record: Structured InvoiceExtractionRecord produced in Phase 4.
            source_hash: Optional SHA-256 hash of the original document.

        Returns:
            ValidationResult with aggregated status, counts, and explainable discrepancies.
        """
        all_discrepancies: list[Discrepancy] = []

        # 1. Execute Arithmetic Validation
        arith_disc = self.arithmetic.validate(record)
        all_discrepancies.extend(arith_disc)

        # 2. Execute Business Rules Validation
        biz_disc = self.business_rules.validate(record)
        all_discrepancies.extend(biz_disc)

        # 3. Screen for Duplicate Invoices
        dup_result, dup_disc = self.duplicates.check_duplicate(record, source_hash=source_hash)
        if dup_disc:
            all_discrepancies.append(dup_disc)

        # 4. Compute Validation Counts
        failed_count = sum(1 for d in all_discrepancies if d.outcome == ValidationOutcome.FAIL)
        warning_count = sum(1 for d in all_discrepancies if d.outcome == ValidationOutcome.WARNING)
        indet_count = sum(
            1 for d in all_discrepancies if d.outcome == ValidationOutcome.INDETERMINATE
        )

        # Standard rule baseline: 6 arithmetic + 8 business + 2 duplicate = 16 rules
        total_rules_evaluated = 16
        passed_count = max(0, total_rules_evaluated - (failed_count + warning_count + indet_count))

        # 5. Aggregate Overall Validation Status (Valid / Needs review / Invalid input)
        overall_status: OverallValidationStatus
        recommended_action: str

        has_critical_failure = any(
            d.outcome == ValidationOutcome.FAIL and d.severity == Severity.CRITICAL
            for d in all_discrepancies
        )
        has_review_trigger = (
            any(
                d.outcome
                in {
                    ValidationOutcome.FAIL,
                    ValidationOutcome.WARNING,
                    ValidationOutcome.INDETERMINATE,
                }
                for d in all_discrepancies
            )
            or dup_result.is_duplicate
        )

        if has_critical_failure:
            overall_status = OverallValidationStatus.INVALID
            recommended_action = (
                "Document has critical validation errors or missing required fields."
            )
        elif has_review_trigger:
            overall_status = OverallValidationStatus.NEEDS_REVIEW
            recommended_action = "Review and verify missing, ambiguous, or inconsistent fields."
        else:
            overall_status = OverallValidationStatus.VALID
            recommended_action = "All required fields and arithmetic checks passed."

        return ValidationResult(
            document_id=record.document_id,
            overall_status=overall_status,
            rules_evaluated=total_rules_evaluated,
            rules_passed=passed_count,
            rules_failed=failed_count,
            rules_warning=warning_count,
            rules_indeterminate=indet_count,
            discrepancies=all_discrepancies,
            duplicate_check=dup_result,
            recommended_action=recommended_action,
            evaluation_timestamp=datetime.now(UTC),
        )
