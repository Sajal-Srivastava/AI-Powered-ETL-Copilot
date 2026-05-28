"""Dataset Manager — Upload and manage data sources."""
from __future__ import annotations

import json

import pandas as pd
import streamlit as st

from utils.api_client import APIClient
from utils.auth import check_authentication

st.set_page_config(page_title="Dataset Manager | ETL Copilot", page_icon="📂", layout="wide")

if not check_authentication():
    st.warning("Please login first.")
    st.stop()

client: APIClient = st.session_state.api_client

st.title("📂 Dataset Manager")
st.markdown("*Upload, explore, and manage your data sources*")
st.markdown("---")

tab_upload, tab_explore = st.tabs(["⬆️ Upload Dataset", "📊 Explore Datasets"])

# ── Upload Tab ────────────────────────────────────────────────
with tab_upload:
    st.subheader("Upload a Dataset")
    st.markdown("Supported formats: **CSV, JSON, Parquet, Excel (.xlsx)**")

    uploaded_file = st.file_uploader(
        "Choose a file",
        type=["csv", "json", "parquet", "xlsx", "xls"],
        help="Max file size: 100MB",
    )

    if uploaded_file:
        st.info(f"📄 **{uploaded_file.name}** ({uploaded_file.size / 1024:.1f} KB)")

        # Preview
        if uploaded_file.name.endswith(".csv"):
            try:
                df_preview = pd.read_csv(uploaded_file, nrows=5)
                st.markdown("**Preview (first 5 rows):**")
                st.dataframe(df_preview, use_container_width=True)
                uploaded_file.seek(0)
            except Exception as e:
                st.warning(f"Preview failed: {e}")

        if st.button("⬆️ Upload Dataset", type="primary"):
            with st.spinner("Uploading and analyzing schema..."):
                result = client.upload_dataset(uploaded_file.read(), uploaded_file.name)

            if result and "id" in result:
                st.success(f"✅ Dataset uploaded: **{result['name']}**")

                col1, col2, col3 = st.columns(3)
                col1.metric("Rows", result.get("row_count", "N/A"))
                col2.metric("Columns", result.get("column_count", "N/A"))
                col3.metric("Size", f"{(result.get('file_size_bytes', 0) or 0) / 1024:.1f} KB")

                if result.get("inferred_schema"):
                    with st.expander("🔍 Inferred Schema", expanded=True):
                        schema_df = pd.DataFrame(
                            [
                                {
                                    "Column": col,
                                    "Type": info.get("type", "unknown") if isinstance(info, dict) else info,
                                    "Nullable": info.get("nullable", True) if isinstance(info, dict) else True,
                                    "Sample Value": info.get("sample_value") if isinstance(info, dict) else None,
                                }
                                for col, info in result["inferred_schema"].items()
                            ]
                        )
                        st.dataframe(schema_df, use_container_width=True)
            else:
                st.error("Upload failed.")

# ── Explore Tab ───────────────────────────────────────────────
with tab_explore:
    st.subheader("Your Datasets")

    if st.button("🔄 Refresh", key="refresh_datasets"):
        st.rerun()

    datasets_data = client.get_datasets(limit=50)

    if datasets_data and datasets_data.get("items"):
        for ds in datasets_data["items"]:
            with st.expander(f"📄 {ds['name']} — `{ds.get('format', 'N/A').upper()}`"):
                c1, c2, c3, c4 = st.columns(4)
                c1.metric("Rows", ds.get("row_count", "N/A"))
                c2.metric("Columns", ds.get("column_count", "N/A"))
                c3.metric("Size", f"{(ds.get('file_size_bytes') or 0) / 1024:.1f} KB")
                c4.metric("Format", ds.get("format", "N/A").upper())

                if ds.get("inferred_schema"):
                    with st.container():
                        schema_df = pd.DataFrame(
                            [
                                {
                                    "Column": col,
                                    "SQL Type": info.get("type", "text") if isinstance(info, dict) else info,
                                }
                                for col, info in ds["inferred_schema"].items()
                            ]
                        )
                        st.dataframe(schema_df, use_container_width=True)

                if st.button("🗑️ Delete", key=f"del_ds_{ds['id']}"):
                    if client.delete_dataset(ds["id"]):
                        st.success("Dataset deleted.")
                        st.rerun()
                    else:
                        st.error("Deletion failed.")
    else:
        st.info("No datasets found. Upload one in the Upload tab.")
