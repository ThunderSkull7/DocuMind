"""Validation module for DocuMind.

Provides arithmetic consistency validation, required-field and date checks,
simple duplicate screening, and structured discrepancy reporting.
"""

from documind.validation.arithmetic import ArithmeticValidator
from documind.validation.business_rules import BusinessRulesValidator
from documind.validation.duplicate_detection import DuplicateDetector
from documind.validation.models import (
    Discrepancy,
    DuplicateCheckResult,
    DuplicateMatchType,
    OverallValidationStatus,
    RuleCategory,
    Severity,
    ValidationOutcome,
    ValidationResult,
)
from documind.validation.service import ValidationService

__all__ = [
    "ArithmeticValidator",
    "BusinessRulesValidator",
    "Discrepancy",
    "DuplicateCheckResult",
    "DuplicateDetector",
    "DuplicateMatchType",
    "OverallValidationStatus",
    "RuleCategory",
    "Severity",
    "ValidationOutcome",
    "ValidationResult",
    "ValidationService",
]
