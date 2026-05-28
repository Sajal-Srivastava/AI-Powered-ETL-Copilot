"""Execution Monitor — Real-time pipeline monitoring and log viewer."""
from __future__ import annotations

from datetime import datetime

import plotly.express as px
import plotly.graph_objects as go
import pandas as pd
import streamlit as st

from utils.api_client import APIClient
from utils.auth import check_authentication

st.set_page_config(page_title="Execution Monitor | ETL Copilot", page_icon="📊", layout="wide")

if not check_authentication():
    st.warning("Please login first.")
    st.stop()

client: APIClient = st.session_state.api_client

st.title("📊 Execution Monitor")
st.markdown("*Real-time pipeline execution monitoring and log inspection*")
st.markdown("---")

# ── Filters ────────────────────────────────────────────────────
col_filter1, col_filter2 = st.columns([3, 1])
with col_filter1:
    selected_pipeline = st.selectbox(
        "Filter by pipeline:",
        ["All pipelines"] + [
            f"{p['name']} ({p['id'][:8]}...)"
            for p in (client.get_pipelines(limit=50) or {}).get("items", [])
        ],
    )
with col_filter2:
    if st.button("🔄 Auto-refresh", use_container_width=True):
        st.rerun()

pipeline_id = None
if selected_pipeline != "All pipelines":
    # Extract ID from display string
    pipeline_id_short = selected_pipeline.split("(")[1].rstrip("...)")
    pipelines = (client.get_pipelines(limit=50) or {}).get("items", [])
    for p in pipelines:
        if p["id"].startswith(pipeline_id_short):
            pipeline_id = p["id"]
            break

# ── Execution Overview ─────────────────────────────────────────
executions_data = client.get_executions(pipeline_id=pipeline_id, limit=50)
executions = (executions_data or {}).get("items", [])

if executions:
    # Status breakdown
    status_counts = {}
    for e in executions:
        s = e.get("status", "unknown")
        status_counts[s] = status_counts.get(s, 0) + 1

    col_s, col_m, col_ch = st.columns(3)

    with col_s:
        status_df = pd.DataFrame(list(status_counts.items()), columns=["Status", "Count"])
        fig_pie = px.pie(
            status_df,
            values="Count",
            names="Status",
            title="Execution Status Distribution",
            color="Status",
            color_discrete_map={
                "success": "#22c55e",
                "failed": "#ef4444",
                "running": "#3b82f6",
                "pending": "#f59e0b",
                "cancelled": "#94a3b8",
            },
        )
        fig_pie.update_layout(
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            font_color="#e2e8f0",
        )
        st.plotly_chart(fig_pie, use_container_width=True)

    with col_m:
        total_records = sum(e.get("records_written", 0) for e in executions)
        avg_duration = (
            sum(e.get("duration_seconds") or 0 for e in executions) / len(executions)
        )
        st.metric("Total Records Processed", f"{total_records:,}")
        st.metric("Avg Duration", f"{avg_duration:.1f}s")
        success_rate = (status_counts.get("success", 0) / len(executions)) * 100
        st.metric("Success Rate", f"{success_rate:.1f}%")

    with col_ch:
        timeline_df = pd.DataFrame([
            {
                "Start": e.get("started_at") or e.get("created_at"),
                "Records Written": e.get("records_written", 0),
                "Status": e.get("status", "unknown"),
            }
            for e in executions if e.get("started_at") or e.get("created_at")
        ])
        if not timeline_df.empty:
            fig_bar = px.bar(
                timeline_df.tail(15),
                x="Start",
                y="Records Written",
                color="Status",
                title="Recent Executions (Records)",
                color_discrete_map={"success": "#22c55e", "failed": "#ef4444", "running": "#3b82f6"},
            )
            fig_bar.update_layout(
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)",
                font_color="#e2e8f0",
            )
            st.plotly_chart(fig_bar, use_container_width=True)

    st.markdown("---")

    # ── Execution Table ────────────────────────────────────────
    st.subheader("Execution History")
    for exec_item in executions[:20]:
        status = exec_item.get("status", "unknown")
        icon = {"success": "✅", "failed": "❌", "running": "🔄", "pending": "⏳"}.get(status, "⚪")
        exec_id_short = exec_item["id"][:8]

        with st.expander(
            f"{icon} Execution `{exec_id_short}...` — {status.upper()} "
            f"({exec_item.get('created_at', 'N/A')[:19] if exec_item.get('created_at') else 'N/A'})"
        ):
            c1, c2, c3, c4 = st.columns(4)
            c1.metric("Records Read", exec_item.get("records_read", 0))
            c2.metric("Records Written", exec_item.get("records_written", 0))
            c3.metric("Failed Records", exec_item.get("records_failed", 0))
            c4.metric("Duration", f"{exec_item.get('duration_seconds') or 0:.1f}s")

            if exec_item.get("error_message"):
                st.error(f"**Error:** {exec_item['error_message']}")

            if st.button("📋 View Logs", key=f"logs_{exec_item['id']}"):
                with st.spinner("Loading logs..."):
                    logs = client.get_execution_logs(exec_item["id"])
                if logs:
                    log_text = "\n".join(
                        f"[{l.get('created_at', '')[:19]}] [{l.get('level', 'INFO')}] {l.get('message', '')}"
                        for l in logs
                    )
                    st.code(log_text, language="text")
                else:
                    st.info("No logs available.")
else:
    st.info("No executions found. Trigger a pipeline execution from Pipeline Builder.")
