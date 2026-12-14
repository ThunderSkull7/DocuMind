"""Simple CSV and JSON exporters for extracted and reviewed invoice records."""

import csv
import io
import json
from typing import Any

from documind.reporting.csv_sanitizer import sanitize_csv_value
from documind.review.models import ReviewRecord


def export_records_json(reviews: list[ReviewRecord]) -> str:
    """Serialize invoice records (including original and corrected values) to JSON."""
    payload: list[dict[str, Any]] = []
    for rev in reviews:
        eff = rev.effective_fields
        val = rev.effective_validation
        payload.append(
            {
                "document_id": rev.document_id,
                "file_name": rev.original_record.file_name,
                "validation_status": val.overall_status.value,
                "has_corrections": rev.has_corrections,
                "fields": {
                    "vendor_name": eff.get("vendor_name"),
                    "invoice_number": eff.get("invoice_number"),
                    "invoice_date": str(eff.get("invoice_date"))
                    if eff.get("invoice_date")
                    else None,
                    "currency": eff.get("currency"),
                    "subtotal": str(eff.get("subtotal"))
                    if eff.get("subtotal") is not None
                    else None,
                    "tax": str(eff.get("tax")) if eff.get("tax") is not None else None,
                    "total": str(eff.get("total")) if eff.get("total") is not None else None,
                },
                "original_fields": {
                    k: str(v) if v is not None else None
                    for k, v in rev.original_record.raw_fields.items()
                    if k
                    in {
                        "vendor_name",
                        "invoice_number",
                        "invoice_date",
                        "currency",
                        "subtotal",
                        "tax",
                        "total",
                    }
                },
                "corrected_fields": {
                    k: str(v) if v is not None else None for k, v in rev.corrected_fields.items()
                },
                "discrepancies": [
                    {
                        "rule_id": d.rule_id,
                        "outcome": d.outcome.value,
                        "explanation": d.explanation,
                    }
                    for d in val.discrepancies
                ],
            }
        )
    return json.dumps(payload, indent=2, default=str)


def export_records_csv(reviews: list[ReviewRecord]) -> str:
    """Export invoice records to CSV with formula-injection sanitization."""
    output = io.StringIO()
    fieldnames = [
        "document_id",
        "file_name",
        "validation_status",
        "has_corrections",
        "vendor_name",
        "invoice_number",
        "invoice_date",
        "currency",
        "subtotal",
        "tax",
        "total",
    ]
    writer = csv.DictWriter(output, fieldnames=fieldnames)
    writer.writeheader()

    for rev in reviews:
        eff = rev.effective_fields
        val = rev.effective_validation
        row = {
            "document_id": rev.document_id,
            "file_name": rev.original_record.file_name,
            "validation_status": val.overall_status.value,
            "has_corrections": str(rev.has_corrections),
            "vendor_name": eff.get("vendor_name") or "",
            "invoice_number": eff.get("invoice_number") or "",
            "invoice_date": str(eff.get("invoice_date")) if eff.get("invoice_date") else "",
            "currency": eff.get("currency") or "",
            "subtotal": str(eff.get("subtotal")) if eff.get("subtotal") is not None else "",
            "tax": str(eff.get("tax")) if eff.get("tax") is not None else "",
            "total": str(eff.get("total")) if eff.get("total") is not None else "",
        }
        sanitized_row = {k: sanitize_csv_value(v) for k, v in row.items()}
        writer.writerow(sanitized_row)

    return output.getvalue()
