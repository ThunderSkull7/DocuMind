"""Saved Records & Export page for DocuMind."""

import streamlit as st
from app.services.state import get_app_state

from documind.reporting.exporters import export_records_csv, export_records_json

st.set_page_config(page_title="Saved Records & Export — DocuMind", page_icon="💾", layout="wide")
st.title("Saved Records & Export")
st.markdown("Inspect previously processed invoices and download structured JSON or CSV.")

state = get_app_state()
reviews = state.review_service.list_reviews()

if not reviews:
    st.info("No saved records yet. Upload an invoice on the **Upload & Extract** page.")
    st.stop()

table_rows = []
for rev in reviews:
    eff = rev.effective_fields
    val = rev.effective_validation
    table_rows.append(
        {
            "Document ID": rev.document_id,
            "File": rev.original_record.file_name,
            "Validation": val.overall_status.value,
            "Vendor": eff.get("vendor_name") or "—",
            "Invoice #": eff.get("invoice_number") or "—",
            "Date": str(eff.get("invoice_date") or "—"),
            "Total": f"{eff.get('currency') or ''} {eff.get('total') or '—'}".strip(),
            "Corrected": "Yes" if rev.has_corrections else "No",
        }
    )

st.dataframe(table_rows, use_container_width=True, hide_index=True)

st.divider()
st.subheader("Export Records")

col1, col2 = st.columns(2)
json_data = export_records_json(reviews)
csv_data = export_records_csv(reviews)

col1.download_button(
    label="Download JSON",
    data=json_data,
    file_name="documind_invoices.json",
    mime="application/json",
    type="primary",
)
col2.download_button(
    label="Download CSV",
    data=csv_data,
    file_name="documind_invoices.csv",
    mime="text/csv",
)

st.divider()
st.subheader("Manage Records")
doc_ids = [r.document_id for r in reviews]
to_delete = st.selectbox("Select record to remove", doc_ids)
if st.button("Delete Selected Record"):
    if state.delete_document(to_delete):
        st.success(f"Removed `{to_delete}`.")
        st.rerun()
