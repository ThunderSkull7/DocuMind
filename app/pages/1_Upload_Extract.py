"""Upload & Extract page for DocuMind."""

import streamlit as st
from app.services.state import get_app_state

st.set_page_config(page_title="Upload & Extract — DocuMind", page_icon="📤", layout="wide")
st.title("Upload & Extract")
st.markdown("Upload a digital or scanned invoice PDF to extract structured fields locally.")

state = get_app_state()

uploaded_file = st.file_uploader(
    "Choose an invoice PDF",
    type=["pdf"],
    accept_multiple_files=False,
    help="Supported: single- or multi-page PDF invoices up to configured size/page limits.",
)

if uploaded_file is not None:
    if st.button("Extract Invoice Data", type="primary"):
        with st.spinner("Validating PDF, routing pages (Native/OCR), and extracting fields..."):
            result = state.process_uploaded_pdf(uploaded_file.name, uploaded_file.getvalue())

        if not result["success"]:
            st.error(f"Processing failed: {result['error']}")
        else:
            st.success(f"Processed **{result['file_name']}** (`{result['document_id']}`)")
            rec = result["extraction"]
            val = result["validation"]
            raw_ext = state.raw_extractions.get(result["document_id"])

            col1, col2, col3 = st.columns(3)
            route_label = raw_ext.overall_method.value.upper() if raw_ext else "UNKNOWN"
            col1.metric("Extraction Route", route_label)
            col2.metric("Validation Status", val.overall_status.value)
            col3.metric("Pages", raw_ext.total_pages if raw_ext else 1)

            if raw_ext:
                with st.expander("Page-Level Routing Details"):
                    for page in raw_ext.pages:
                        st.write(
                            f"- **Page {page.page_number}:** `{page.extraction_method.value}` "
                            f"({page.word_count} words, {page.character_count} chars)"
                        )

            st.subheader("Extracted Fields")
            rf = rec.raw_fields
            display_rows = [
                ("Vendor Name", rf.get("vendor_name")),
                ("Invoice Number", rf.get("invoice_number")),
                ("Invoice Date", rf.get("invoice_date")),
                ("Currency", rf.get("currency")),
                ("Subtotal", rf.get("subtotal")),
                ("Tax", rf.get("tax")),
                ("Total", rf.get("total")),
            ]
            st.table(
                [{"Field": k, "Value": str(v) if v is not None else "—"} for k, v in display_rows]
            )

            if val.discrepancies:
                st.subheader("Validation Findings")
                for d in val.discrepancies:
                    st.warning(f"**{d.rule_id}** ({d.outcome.value}): {d.explanation}")

            st.info(
                "Proceed to **Review & Validate** in the sidebar to inspect evidence and edit fields."
            )
