"""Review & Validate page for DocuMind."""

from datetime import date
from decimal import Decimal, InvalidOperation
from typing import Any

import streamlit as st
from app.components.pdf_viewer import render_pdf_page
from app.services.state import get_app_state

from documind.validation.models import OverallValidationStatus

st.set_page_config(page_title="Review & Validate — DocuMind", page_icon="🔍", layout="wide")
st.title("Review & Validate")
st.markdown("Inspect PDF source evidence, correct extracted fields, and re-run validation.")

state = get_app_state()
reviews = state.review_service.list_reviews()

if not reviews:
    st.info("No processed invoices yet. Upload a PDF on the **Upload & Extract** page first.")
    st.stop()

doc_options = {f"{r.original_record.file_name} ({r.document_id})": r.document_id for r in reviews}
selected_label = st.selectbox("Select Invoice", list(doc_options.keys()))
doc_id = doc_options[selected_label]
review = state.review_service.get_review(doc_id)

if review is None:
    st.error("Selected record could not be loaded.")
    st.stop()

eff_fields = review.effective_fields
eff_val = review.effective_validation
evidence_map = review.original_record.evidence

left_col, right_col = st.columns([1.1, 1.0])

with left_col:
    st.subheader("PDF Preview & Evidence")
    pdf_bytes = state.get_pdf_bytes(doc_id)
    raw_ext = state.raw_extractions.get(doc_id)
    total_pages = raw_ext.total_pages if raw_ext else 1

    ev_fields = [
        f for f, ev in evidence_map.items() if ev.bounding_box is not None and ev.page_number
    ]
    highlight_field = st.selectbox(
        "Highlight Evidence For",
        ["(None)"] + ev_fields,
    )

    default_page = 1
    highlight_box = None
    if highlight_field != "(None)":
        ev_item = evidence_map[highlight_field]
        default_page = ev_item.page_number or 1
        highlight_box = ev_item.bounding_box
        st.caption(
            f"Source: Page {default_page} | Method: `{ev_item.extraction_method.value}` | "
            f"Text: `{ev_item.raw_text}`"
        )
    elif ev_fields == []:
        st.warning("No bounding-box coordinates available for this document.")

    page_num = st.number_input(
        "Page", min_value=1, max_value=max(1, total_pages), value=default_page, step=1
    )

    if pdf_bytes:
        img, meta = render_pdf_page(
            pdf_bytes, page_number=int(page_num), highlight_box=highlight_box
        )
        if img is not None:
            st.image(img, use_container_width=True)
        else:
            st.warning(meta.get("error", "Could not render PDF page."))
    else:
        st.warning("Original PDF file is not available on disk.")

with right_col:
    st.subheader("Validation Status")
    if eff_val.overall_status == OverallValidationStatus.VALID:
        st.success(f"**VALID** — {eff_val.recommended_action}")
    elif eff_val.overall_status == OverallValidationStatus.NEEDS_REVIEW:
        st.warning(f"**NEEDS REVIEW** — {eff_val.recommended_action}")
    else:
        st.error(f"**INVALID** — {eff_val.recommended_action}")

    if eff_val.discrepancies:
        with st.expander(f"Validation Findings ({len(eff_val.discrepancies)})", expanded=True):
            for d in eff_val.discrepancies:
                st.write(f"- **{d.rule_id}** ({d.outcome.value}): {d.explanation}")

    st.subheader("Edit Extracted Fields")
    with st.form(key=f"edit_form_{doc_id}"):
        vendor_name = st.text_input("Vendor Name", value=str(eff_fields.get("vendor_name") or ""))
        invoice_number = st.text_input(
            "Invoice Number", value=str(eff_fields.get("invoice_number") or "")
        )
        invoice_date_str = st.text_input(
            "Invoice Date (YYYY-MM-DD)",
            value=str(eff_fields.get("invoice_date") or ""),
        )
        currency = st.text_input("Currency", value=str(eff_fields.get("currency") or ""))
        subtotal_str = st.text_input(
            "Subtotal",
            value=str(eff_fields.get("subtotal")) if eff_fields.get("subtotal") is not None else "",
        )
        tax_str = st.text_input(
            "Tax",
            value=str(eff_fields.get("tax")) if eff_fields.get("tax") is not None else "",
        )
        total_str = st.text_input(
            "Total",
            value=str(eff_fields.get("total")) if eff_fields.get("total") is not None else "",
        )

        col_save, col_reset = st.columns(2)
        submitted = col_save.form_submit_button("Save & Re-Validate", type="primary")
        reset_clicked = col_reset.form_submit_button("Reset to Original")

    if submitted:
        updates: dict[str, Any] = {
            "vendor_name": vendor_name.strip() or None,
            "invoice_number": invoice_number.strip() or None,
            "currency": currency.strip() or None,
        }
        parse_error = False
        if invoice_date_str.strip():
            try:
                updates["invoice_date"] = date.fromisoformat(invoice_date_str.strip())
            except ValueError:
                st.error("Invalid Invoice Date format. Use YYYY-MM-DD.")
                parse_error = True
        else:
            updates["invoice_date"] = None

        for key, raw_s in [("subtotal", subtotal_str), ("tax", tax_str), ("total", total_str)]:
            s = raw_s.strip()
            if s:
                try:
                    updates[key] = Decimal(s)
                except InvalidOperation:
                    st.error(f"Invalid decimal value for {key}: {s}")
                    parse_error = True
            else:
                updates[key] = None

        if not parse_error:
            state.save_corrections(doc_id, updates)
            st.success("Corrections saved and validation updated.")
            st.rerun()

    if reset_clicked:
        state.reset_corrections(doc_id)
        st.info("Corrections cleared; restored original extracted values.")
        st.rerun()

    if review.has_corrections:
        with st.expander("Original vs. Corrected Values"):
            rows = []
            for k, new_v in review.corrected_fields.items():
                orig_v = review.original_record.raw_fields.get(k)
                rows.append(
                    {
                        "Field": k,
                        "Original": str(orig_v) if orig_v is not None else "—",
                        "Corrected": str(new_v) if new_v is not None else "—",
                    }
                )
            st.table(rows)
