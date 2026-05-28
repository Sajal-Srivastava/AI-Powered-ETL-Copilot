"""Settings page — API health, system configuration."""
from __future__ import annotations

import streamlit as st

from utils.api_client import APIClient
from utils.auth import check_authentication

st.set_page_config(page_title="Settings | ETL Copilot", page_icon="⚙️", layout="wide")

if not check_authentication():
    st.warning("Please login first.")
    st.stop()

client: APIClient = st.session_state.api_client

st.title("⚙️ Settings & System Status")
st.markdown("---")

# ── Service Health ────────────────────────────────────────────
st.subheader("🏥 Service Health")

health = client.health_check()
if health:
    status = health.get("status", "unknown")
    icon = "✅" if status == "healthy" else "⚠️"
    st.markdown(f"{icon} **API Status:** `{status.upper()}`")
    st.markdown(f"⏱️ **Uptime:** {health.get('uptime_seconds', 'N/A')} seconds")

    deps = health.get("dependencies", {})
    for dep, dep_status in deps.items():
        dep_icon = "✅" if dep_status == "ok" else "❌"
        st.markdown(f"{dep_icon} **{dep.title()}:** `{dep_status}`")
else:
    st.error("Cannot reach API backend.")

st.markdown("---")

# ── External Links ────────────────────────────────────────────
st.subheader("🔗 External Services")

col1, col2, col3, col4 = st.columns(4)
with col1:
    st.markdown("### 📊 Airflow")
    st.markdown("[Open Airflow UI](http://localhost:8080)")
with col2:
    st.markdown("### 📈 Grafana")
    st.markdown("[Open Grafana](http://localhost:3000)")
with col3:
    st.markdown("### 🔴 Kafka UI")
    st.markdown("[Open Kafka UI](http://localhost:8090)")
with col4:
    st.markdown("### 📖 API Docs")
    st.markdown("[Open API Docs](http://localhost:8000/docs)")

st.markdown("---")

# ── Prompt Analyzer ───────────────────────────────────────────
st.subheader("🔍 Prompt Analyzer")
st.markdown("Analyze a prompt to preview the extracted pipeline specification without creating a pipeline.")

test_prompt = st.text_area(
    "Test prompt:",
    height=100,
    placeholder="Load CSV file, clean null emails, schedule daily",
)
if st.button("🔍 Analyze"):
    if test_prompt.strip():
        with st.spinner("Analyzing..."):
            result = client.analyze_prompt(test_prompt)
        if result and "spec" in result:
            st.success("Prompt analyzed!")
            st.json(result["spec"])
        else:
            st.error("Analysis failed.")

st.markdown("---")

# ── User Info ─────────────────────────────────────────────────
st.subheader("👤 Current User")
st.markdown(f"**Username:** {st.session_state.get('username', 'N/A')}")
st.markdown(f"**Role:** `{st.session_state.get('user_role', 'N/A')}`")
st.markdown(f"**User ID:** `{st.session_state.get('user_id', 'N/A')}`")
