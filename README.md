# DocuMind — Invoice Data Extraction using PDF Parsing and OCR

[![Python Version](https://img.shields.io/badge/python-3.10%20%7C%203.11%20%7C%203.12-blue.svg)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

> **DocuMind** extracts structured information from invoice PDFs. It uses native PDF text extraction for digital documents and Tesseract OCR for scanned pages. The extracted fields are validated and shown for user verification before export.

---

## 1. Project Overview & Objective

DocuMind is an intermediate undergraduate AI/ML and document-processing application focused on **invoice data extraction**.

The project answers a clear, practical question:

> *Can a Python application extract basic invoice information from digital and scanned PDFs, validate the extracted fields, and let a user verify or correct the results?*

## 2. Supported Document Type

- **Invoices only** (PDF format: `.pdf`).
- **Digital PDFs:** Documents containing embedded vector text, parsed directly with **PyMuPDF**.
- **Scanned PDFs:** Image-based PDFs without usable embedded text, rasterized and processed with local **Tesseract OCR**.

## 3. Digital PDF vs. Scanned PDF Routing

For each page of an uploaded PDF:
1. DocuMind first attempts native text extraction with PyMuPDF.
2. A page-level quality check evaluates whether the extracted text is usable (character count, alphanumeric ratio, replacement characters).
3. If usable embedded text is found, native extraction is retained.
4. Otherwise, the page is rendered to an image and processed with **Tesseract OCR** (`pytesseract`).

## 4. Extraction Pipeline

```text
PDF Upload
   │
   ▼
File Validation (PDF signature, size, page count, encryption check)
   │
   ▼
Page-Level Routing (PyMuPDF Native Text vs. Tesseract OCR Fallback)
   │
   ▼
Text Normalization & Structured Field Extraction
   │
   ▼
Evidence Mapping (Page Number & PDF Bounding-Box Coordinates)
   │
   ▼
Validation (Required Fields, Date Parsing, Decimal Arithmetic, Duplicate Check)
   │
   ▼
User Review & Correction (Streamlit UI)
   │
   ▼
JSON / CSV Export
```

## 5. Extracted Fields

- **Required:** `vendor_name`, `invoice_number`, `invoice_date`, `total`
- **Optional:** `subtotal`, `tax`, `currency`, and `line_items` (when reliably detected)

All monetary values use Python's `Decimal` type to avoid binary floating-point rounding errors.

## 6. Validation Rules

DocuMind runs deterministic checks and assigns one of three outcomes:
- **VALID:** Required fields are present, dates parse cleanly, and `subtotal + tax ≈ total` (within rounding tolerance).
- **NEEDS_REVIEW:** A value is missing, ambiguous (e.g., `03/04/2024`), arithmetically inconsistent, or flagged as a potential duplicate (`vendor_name + invoice_number`).
- **INVALID:** Critical required fields are missing or the document could not be processed.

*Note: Passing arithmetic checks does not establish invoice authenticity.*

## 7. Evidence Mapping

Every extracted field records its **page number**, **raw source text**, and **PDF bounding-box coordinates** (`[x0, y0, x1, y1]`) where available. In the **Review & Validate** page, selecting a field highlights its source region on the rendered PDF page. If reliable coordinates are unavailable, a warning is shown instead of an inaccurate highlight.

## 8. Streamlit Application (4 Pages)

1. **Home / About** (`app/Home.py`): Project overview, supported fields, and pipeline summary.
2. **Upload & Extract** (`app/pages/1_Upload_Extract.py`): Upload a PDF, view Native vs. OCR routing, and inspect extracted fields.
3. **Review & Validate** (`app/pages/2_Review_Validate.py`): Side-by-side PDF preview with evidence highlights, editable fields, and live re-validation.
4. **Saved Records & Export** (`app/pages/3_Records_Export.py`): Inspect saved records and download structured **JSON** or **CSV**.

## 9. Evaluation Dataset & Results

DocuMind is evaluated on a reproducible **50-document synthetic invoice corpus** (`data/synthetic_documents/` and `data/annotations/`):
- **30 Digital PDFs** (vector text)
- **20 Scanned PDFs** (image-only with controlled skew, DPI, and compression)

| Metric | Digital (30) | Scanned (20) | Overall (50) |
|---|---|---|---|
| **Routing Accuracy (Native vs. OCR)** | 30 / 30 (100%) | 20 / 20 (100%) | 50 / 50 (100%) |
| **Evidence Bounding-Box Validity** | 100% | 100% | 580 / 580 (100%) |

*Note: Three documents (`DOC-SYN-007`, `DOC-SYN-018`, `DOC-SYN-035`) are intentional negative test cases with missing required fields. Tesseract OCR confidence scores are uncalibrated engine scores, not statistical probabilities.*

## 10. Limitations

- **Synthetic evaluation:** Accuracy metrics are measured on the project's 50-document synthetic corpus and do **not** guarantee 100% accuracy on arbitrary real-world invoices.
- **Layout sensitivity:** Unusual or unseen invoice layouts may fail extraction.
- **OCR sensitivity:** Poor scan quality or skew can introduce OCR character errors that affect downstream field extraction.
- **Language & handwriting:** Handwriting and non-English languages are not supported unless explicitly configured and tested.
- **Evidence semantics:** Bounding boxes show where text was detected on the page, not whether the extracted value is semantically correct.
- **Authenticity:** Arithmetic validation checks internal consistency only and cannot establish invoice authenticity.

## 11. Windows Setup & Installation

### Prerequisites
- **Python 3.10+** (tested on Python 3.10, 3.11, and 3.12)
- **Tesseract OCR** binary installed locally:
  - Windows installer: [UB-Mannheim Tesseract](https://github.com/UB-Mannheim/tesseract/wiki)
  - Default path: `C:\Program Files\Tesseract-OCR\tesseract.exe`
  - Set `DOCUMIND_TESSERACT_CMD` if installed elsewhere.

### Installation (Windows PowerShell)

```powershell
git clone https://github.com/ThunderSkull7/DocuMind.git
cd DocuMind

python -m venv .venv
.\.venv\Scripts\Activate.ps1

pip install -e ".[dev]"
```

### Dependencies
Core libraries: `pymupdf`, `pytesseract`, `pillow`, `pydantic`, `pydantic-settings`, `streamlit`, `pandas`, `pytest`, `ruff`.

## 12. Running the Application & Tests

```powershell
# Launch the Streamlit app
streamlit run app/Home.py

# Run the automated test suite
pytest -q

# Run the 50-document evaluation script
python scripts/evaluate_extraction.py
```

## 13. License

Licensed under the **MIT License** — see [LICENSE](LICENSE).
