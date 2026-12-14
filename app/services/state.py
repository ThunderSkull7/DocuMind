"""Simplified local application state and JSON persistence for DocuMind."""

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import streamlit as st

from documind.config import Settings, get_settings
from documind.extraction.field_extractor import StructuredInvoiceExtractor
from documind.extraction.models import ExtractionResult
from documind.extraction.service import ExtractionService
from documind.ingestion.models import IngestionMetadata, IngestionResult
from documind.ingestion.service import IngestionService
from documind.logging import get_logger
from documind.review.models import ReviewRecord
from documind.review.service import ReviewService
from documind.schemas.invoice import InvoiceExtractionRecord
from documind.validation.models import ValidationResult
from documind.validation.service import ValidationService

logger = get_logger("app.state")


@dataclass
class DocuMindAppState:
    """Centralized local application state coordinating ingestion, extraction, validation, and review."""

    settings: Settings = field(default_factory=get_settings)
    ingestion_service: IngestionService = field(init=False)
    extraction_service: ExtractionService = field(init=False)
    field_extractor: StructuredInvoiceExtractor = field(init=False)
    validation_service: ValidationService = field(init=False)
    review_service: ReviewService = field(init=False)

    documents: dict[str, IngestionMetadata] = field(default_factory=dict)
    raw_extractions: dict[str, ExtractionResult] = field(default_factory=dict)
    structured_records: dict[str, InvoiceExtractionRecord] = field(default_factory=dict)
    validation_results: dict[str, ValidationResult] = field(default_factory=dict)

    def __post_init__(self) -> None:
        self.ingestion_service = IngestionService(settings=self.settings)
        self.extraction_service = ExtractionService(settings=self.settings)
        self.field_extractor = StructuredInvoiceExtractor()
        self.validation_service = ValidationService()
        self.review_service = ReviewService(validation_service=self.validation_service)

        self._state_dir = self.settings.storage_dir / "app_state"
        self._state_dir.mkdir(parents=True, exist_ok=True)
        self._state_file = self._state_dir / "records.json"
        self._load_state()

    def _save_state(self) -> None:
        """Persist current records to a local JSON file."""
        payload = {
            "documents": {k: v.model_dump(mode="json") for k, v in self.documents.items()},
            "raw_extractions": {
                k: v.model_dump(mode="json") for k, v in self.raw_extractions.items()
            },
            "structured_records": {
                k: v.model_dump(mode="json") for k, v in self.structured_records.items()
            },
            "validation_results": {
                k: v.model_dump(mode="json") for k, v in self.validation_results.items()
            },
            "reviews": {
                k: v.model_dump(mode="json") for k, v in self.review_service._reviews.items()
            },
        }
        self._state_file.write_text(json.dumps(payload, indent=2, default=str), encoding="utf-8")

    def _load_state(self) -> None:
        """Load saved records from local JSON if present."""
        if not self._state_file.is_file():
            return
        try:
            raw = json.loads(self._state_file.read_text(encoding="utf-8"))
            self.documents = {
                k: IngestionMetadata.model_validate(v) for k, v in raw.get("documents", {}).items()
            }
            self.raw_extractions = {
                k: ExtractionResult.model_validate(v)
                for k, v in raw.get("raw_extractions", {}).items()
            }
            self.structured_records = {
                k: InvoiceExtractionRecord.model_validate(v)
                for k, v in raw.get("structured_records", {}).items()
            }
            self.validation_results = {
                k: ValidationResult.model_validate(v)
                for k, v in raw.get("validation_results", {}).items()
            }
            self.review_service._reviews = {
                k: ReviewRecord.model_validate(v) for k, v in raw.get("reviews", {}).items()
            }
        except Exception as exc:
            logger.warning("Failed to load saved state (%s). Starting fresh.", exc)

    def process_uploaded_pdf(self, file_name: str, file_bytes: bytes) -> dict[str, Any]:
        """Run Ingestion -> Extraction -> Structured Mapping -> Validation -> Review Record."""
        ing_res: IngestionResult = self.ingestion_service.ingest(file_bytes, file_name)
        if not ing_res.success or not ing_res.metadata:
            return {
                "success": False,
                "file_name": file_name,
                "error": ing_res.error_message or "File validation failed.",
            }

        meta = ing_res.metadata
        doc_id = meta.document_id
        self.documents[doc_id] = meta

        # Duplicate check against existing documents
        for existing_rec in self.structured_records.values():
            if existing_rec.document_id != doc_id:
                self.validation_service.duplicates.add_record(existing_rec)

        raw_ext = self.extraction_service.extract_from_bytes(
            file_bytes,
            document_id=doc_id,
            source_file_hash=meta.sha256_hash,
        )
        self.raw_extractions[doc_id] = raw_ext

        struct_rec = self.field_extractor.extract(raw_ext, file_name=meta.original_filename)
        self.structured_records[doc_id] = struct_rec

        val_res = self.validation_service.validate_record(struct_rec, source_hash=meta.sha256_hash)
        self.validation_results[doc_id] = val_res

        review = self.review_service.create_review(struct_rec, val_res)
        self._save_state()

        return {
            "success": True,
            "document_id": doc_id,
            "file_name": meta.original_filename,
            "extraction": struct_rec,
            "validation": val_res,
            "review": review,
        }

    def save_corrections(self, document_id: str, updates: dict[str, Any]) -> ReviewRecord:
        """Apply user corrections, re-validate, and persist to local JSON."""
        updated = self.review_service.apply_corrections(document_id, updates)
        self._save_state()
        return updated

    def reset_corrections(self, document_id: str) -> ReviewRecord:
        """Reset user corrections for a document and persist."""
        updated = self.review_service.reset_corrections(document_id)
        self._save_state()
        return updated

    def delete_document(self, document_id: str) -> bool:
        """Delete a document and its review record from local state."""
        removed = self.review_service.delete_review(document_id)
        self.documents.pop(document_id, None)
        self.raw_extractions.pop(document_id, None)
        self.structured_records.pop(document_id, None)
        self.validation_results.pop(document_id, None)
        self._save_state()
        return removed

    def get_pdf_bytes(self, document_id: str) -> bytes | None:
        """Load stored PDF bytes for previewing."""
        meta = self.documents.get(document_id)
        if not meta:
            return None
        pdf_path = Path(meta.storage_path)
        if pdf_path.is_file():
            return pdf_path.read_bytes()
        return None


AppState = DocuMindAppState


@st.cache_resource
def get_app_state() -> DocuMindAppState:
    """Return a cached singleton DocuMindAppState for the Streamlit session."""
    return DocuMindAppState()
