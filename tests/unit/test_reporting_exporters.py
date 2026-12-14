"""Unit tests for simplified JSON and CSV exporters and formula-injection sanitization."""

import json
from datetime import date
from decimal import Decimal

from documind.reporting.csv_sanitizer import sanitize_csv_value
from documind.reporting.exporters import export_records_csv, export_records_json
from documind.review.models import ReviewRecord
from documind.schemas.invoice import InvoiceData, InvoiceExtractionRecord
from documind.validation.service import ValidationService


def test_csv_formula_injection_sanitization() -> None:
    assert sanitize_csv_value("=1+1") == "'=1+1"
    assert sanitize_csv_value("+CMD|' /C calc'!A0") == "'+CMD|' /C calc'!A0"
    assert sanitize_csv_value("-5.00") == "'-5.00"
    assert sanitize_csv_value("@SUM(A1:A10)") == "'@SUM(A1:A10)"
    assert sanitize_csv_value("Acme Corp") == "Acme Corp"


def test_export_records_json_and_csv() -> None:
    raw = {
        "vendor_name": "=EvilCorp",
        "invoice_number": "INV-001",
        "invoice_date": date(2024, 6, 15),
        "currency": "USD",
        "subtotal": Decimal("100.00"),
        "tax": Decimal("10.00"),
        "total": Decimal("110.00"),
    }
    rec = InvoiceExtractionRecord(
        document_id="DOC-EXP-01",
        file_name="inv.pdf",
        document_type="digital",
        invoice_data=InvoiceData.model_validate(raw),
        raw_fields=raw,
        validation_passed=True,
    )
    val = ValidationService().validate_record(rec)
    rev = ReviewRecord(
        document_id="DOC-EXP-01",
        original_record=rec,
        original_validation=val,
    )

    json_out = export_records_json([rev])
    parsed = json.loads(json_out)
    assert len(parsed) == 1
    assert parsed[0]["document_id"] == "DOC-EXP-01"
    assert parsed[0]["fields"]["total"] == "110.00"

    csv_out = export_records_csv([rev])
    assert "'=EvilCorp" in csv_out
    assert "INV-001" in csv_out
