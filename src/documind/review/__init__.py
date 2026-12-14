"""Simplified human review and field correction module for DocuMind."""

from documind.review.models import ReviewRecord
from documind.review.service import ReviewService

__all__ = [
    "ReviewRecord",
    "ReviewService",
]
