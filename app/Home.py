"""Home / About page for DocuMind."""

import streamlit as st

st.set_page_config(
    page_title="DocuMind — Invoice Data Extraction",
    page_icon="📄",
    layout="wide",
)

st.title("DocuMind — Invoice Data Extraction using PDF Parsing & OCR")
st.markdown(
    "A local-first document processing application that extracts structured fields from "
    "digital and scanned invoice PDFs, validates arithmetic and completeness, and lets you "
    "verify or correct results before exporting."
)

st.divider()

col1, col2 = st.columns(2)

with col1:
    st.subheader("Supported Document Type")
    st.markdown(
        "- **PDF Invoices Only** (digital vector PDFs and scanned image-based PDFs)\n"
        "- **Native Text Extraction:** Uses PyMuPDF when usable embedded text is present.\n"
        "- **OCR Fallback:** Uses local Tesseract OCR when a page is scanned or lacks usable text."
    )

    st.subheader("Extracted Fields")
    st.markdown(
        "**Required:**\n"
        "- `vendor_name`\n"
        "- `invoice_number`\n"
        "- `invoice_date`\n"
        "- `total`\n\n"
        "**Optional:**\n"
        "- `subtotal`, `tax`, `currency`, and `line_items` (when reliably detected)"
    )

with col2:
    st.subheader("Extraction Pipeline")
    st.code(
        "PDF Upload\n"
        "  -> File Validation (PDF signature, size, page count)\n"
        "  -> Page-Level Routing (PyMuPDF Native vs. Tesseract OCR)\n"
        "  -> Text Normalization & Structured Field Extraction\n"
        "  -> Evidence Mapping (Page Number & Bounding Box)\n"
        "  -> Validation (Required Fields, Dates, Decimal Arithmetic)\n"
        "  -> Human Review & Correction\n"
        "  -> JSON / CSV Export",
        language="text",
    )

    st.subheader("How to Use")
    st.markdown(
        "1. Go to **Upload & Extract** in the sidebar to upload an invoice PDF.\n"
        "2. Inspect the extraction route (Native vs. OCR) and extracted fields.\n"
        "3. Open **Review & Validate** to view the PDF with highlighted evidence, "
        "correct any mistakes, and re-run validation.\n"
        "4. Open **Saved Records & Export** to download your results as JSON or CSV."
    )
