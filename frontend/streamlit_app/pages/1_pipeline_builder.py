"""Pipeline Builder — Full AI-powered pipeline creation page."""
from __future__ import annotations

import json

import streamlit as st

from utils.api_client import APIClient
from utils.auth import check_authentication

st.set_page_config(page_title="Pipeline Builder | ETL Copilot", page_icon="🔧", layout="wide")

# ── CSS ────────────────────────────────────────────────────────
st.markdown("""
<style>
.stApp { background-color: #0a0f1e; }
[data-testid="stSidebar"] { background: linear-gradient(180deg,#0f172a,#1e1b4b); }
h1,h2,h3 { color:#c7d2fe !important; }
p,li,span,label { color:#cbd5e1; }
.stButton>button { background:linear-gradient(135deg,#6366f1,#4f46e5); color:white!important; border:none; border-radius:8px; font-weight:600; transition:all 0.2s; }
.stButton>button:hover { opacity:0.85; transform:translateY(-1px); }
.stTextInput input,.stTextArea textarea { background:#1e293b!important; color:#e2e8f0!important; border:1px solid #334155!important; border-radius:8px!important; }
[data-testid="stExpander"] { background:#1e293b; border:1px solid #334155; border-radius:8px; }
.stTabs [data-baseweb="tab-list"] { background:#1e293b; border-radius:8px; gap:4px; }
.stTabs [aria-selected="true"] { background:#4f46e5!important; color:white!important; }
.chip { display:inline-block; background:#312e81; color:#c7d2fe; padding:4px 12px; border-radius:999px; font-size:0.8rem; margin:3px; cursor:pointer; }
.pl-card { background:#1e293b; border:1px solid #334155; border-radius:10px; padding:1rem; margin-bottom:0.6rem; }
.badge-active{background:#14532d;color:#86efac;padding:2px 10px;border-radius:999px;font-size:.75rem;font-weight:700}
.badge-draft{background:#451a03;color:#fcd34d;padding:2px 10px;border-radius:999px;font-size:.75rem;font-weight:700}
.badge-error{background:#450a0a;color:#fca5a5;padding:2px 10px;border-radius:999px;font-size:.75rem;font-weight:700}
hr { border-color:#334155!important; }
</style>
""", unsafe_allow_html=True)

if not check_authentication():
    st.warning("Please login first.")
    st.stop()

client: APIClient = st.session_state.api_client

st.markdown("# 🔧 Pipeline Builder")
st.caption("Generate AI-powered ETL pipelines from plain English. No SQL expertise needed.")
st.markdown("---")

tab_generate, tab_manage, tab_sql = st.tabs(["🤖 AI Generate", "📋 My Pipelines", "💾 SQL Playground"])

# ─────────────────────────────────────────────
# TAB 1 — AI GENERATE
# ─────────────────────────────────────────────
with tab_generate:
    col_left, col_right = st.columns([3, 2], gap="large")

    with col_left:
        st.markdown("#### 💬 Describe Your Pipeline")
        st.caption("Click a quick-start template or type your own description below.")

        templates = [
            "🛒 Load orders CSV, deduplicate by order_id, upsert to warehouse daily",
            "👥 Customer data cleaning — remove nulls, standardize phones to E.164",
            "📈 Weekly sales aggregation by region and product category",
            "✉️ Validate emails, move invalid rows to dead-letter queue",
            "🔄 Incremental load from Postgres staging using updated_at watermark",
        ]
        cols = st.columns(2)
        for i, t in enumerate(templates):
            if cols[i % 2].button(t, key=f"tpl_{i}", use_container_width=True):
                st.session_state["_pb_prompt"] = t[2:].strip()
                st.rerun()

        prompt = st.text_area(
            "Your pipeline description",
            value=st.session_state.pop("_pb_prompt", ""),
            height=140,
            placeholder="Example: Load customer CSV from S3, remove duplicate emails, standardize phone numbers to E.164 format, load into PostgreSQL daily at midnight…",
            label_visibility="collapsed",
        )

    with col_right:
        st.markdown("#### ⚙️ Options")
        source_type = st.selectbox("Source type", ["CSV / File", "PostgreSQL", "MySQL", "S3 / Parquet", "REST API", "Kafka Stream"])
        target_table = st.text_input("Target table name", placeholder="public.customers_clean")
        schedule = st.selectbox("Schedule", ["@daily", "@hourly", "@weekly", "@monthly", "Manual / On-demand"])
        st.markdown("**Schema hint (optional JSON)**")
        schema_input = st.text_area(
            "schema",
            height=90,
            placeholder='{"email":"text","phone":"text","created_at":"timestamp"}',
            label_visibility="collapsed",
        )

    source_schema = None
    if schema_input.strip():
        try:
            source_schema = json.loads(schema_input)
        except json.JSONDecodeError:
            st.warning("⚠️ Schema JSON is invalid — will be ignored.")

    st.markdown("")
    gen_col, _ = st.columns([1, 3])
    if gen_col.button("⚡ Generate Pipeline with AI", type="primary", use_container_width=True):
        if not prompt.strip():
            st.error("Please describe your pipeline first.")
        else:
            import time
            bar = st.progress(0)
            status_text = st.empty()
            steps = [
                (20, "🔍 Parsing your requirements…"),
                (40, "🧠 Identifying transformations…"),
                (60, "💾 Writing SQL…"),
                (80, "🔄 Building Airflow DAG…"),
                (95, "📦 Saving pipeline…"),
            ]
            for pct, msg in steps:
                bar.progress(pct, text=msg)
                time.sleep(0.35)

            result = client.generate_pipeline(
                prompt,
                source_schema=source_schema,
            )
            bar.empty()
            status_text.empty()

            if result and "id" in result:
                st.success(f"✅ Pipeline **{result['name']}** generated and saved!")

                info_cols = st.columns(3)
                info_cols[0].metric("Pipeline Type", result.get("pipeline_type", "—"))
                info_cols[1].metric("Schedule", result.get("schedule_interval", "—"))
                info_cols[2].metric("Status", result.get("status", "draft").upper())

                out_tabs = st.tabs(["💾 SQL", "🔄 Airflow DAG", "📋 Config", "✅ Validation Rules"])

                with out_tabs[0]:
                    sql = result.get("generated_sql") or "-- No SQL generated"
                    st.code(sql, language="sql")
                    st.download_button("⬇️ Download SQL", sql, file_name=f"{result['name']}.sql", mime="text/plain")

                with out_tabs[1]:
                    dag = result.get("generated_dag_code") or "# No DAG generated"
                    st.code(dag, language="python")
                    st.download_button("⬇️ Download DAG", dag, file_name=f"{result['name']}_dag.py", mime="text/plain")

                with out_tabs[2]:
                    spec_data = {k: v for k, v in result.items() if k not in ("generated_sql","generated_dag_code")}
                    st.json(spec_data)

                with out_tabs[3]:
                    if result.get("validation_rules"):
                        st.json(result["validation_rules"])
                    else:
                        st.info("No explicit validation rules were generated.")

                act_col, _ = st.columns([1, 3])
                if act_col.button("🚀 Activate & Deploy to Airflow", type="primary", use_container_width=True):
                    with st.spinner("Deploying DAG to Airflow…"):
                        activated = client.activate_pipeline(result["id"])
                    if activated:
                        st.success("🎉 Pipeline is now active and scheduled in Airflow!")
                    else:
                        st.error("Activation failed — check Airflow logs.")
            else:
                st.error("Generation failed. Make sure the backend is running and your Gemini API key is configured in `.env`.")

# ─────────────────────────────────────────────
# TAB 2 — MANAGE PIPELINES
# ─────────────────────────────────────────────
with tab_manage:
    hdr, ref = st.columns([4, 1])
    hdr.markdown("#### 📋 All Pipelines")
    if ref.button("🔄 Refresh", use_container_width=True):
        st.rerun()

    pipelines_data = client.get_pipelines(limit=50)
    items = (pipelines_data or {}).get("items", [])

    if not items:
        st.info("No pipelines yet — head to **AI Generate** to create your first one.")
    else:
        for p in items:
            status = p.get("status", "draft")
            badge_cls = {"active":"badge-active","draft":"badge-draft","error":"badge-error"}.get(status,"badge-draft")
            with st.expander(f"{'🟢' if status=='active' else '🟡' if status=='draft' else '🔴'} **{p['name']}** — {p.get('pipeline_type','?')}"):
                mc1, mc2, mc3 = st.columns(3)
                mc1.markdown(f"**Schedule:** `{p.get('schedule_interval','—')}`")
                mc2.markdown(f"**Status:** <span class='{badge_cls}'>{status.upper()}</span>", unsafe_allow_html=True)
                mc3.markdown(f"**DAG ID:** `{p.get('dag_id','—')}`")

                if p.get("description"):
                    st.caption(p["description"])

                if p.get("generated_sql"):
                    with st.expander("View SQL"):
                        st.code(p["generated_sql"], language="sql")

                btn1, btn2, btn3 = st.columns(3)
                with btn1:
                    if status != "active":
                        if st.button("✅ Activate", key=f"act_{p['id']}", use_container_width=True):
                            with st.spinner("Activating…"):
                                client.activate_pipeline(p["id"])
                            st.rerun()
                with btn2:
                    if status == "active":
                        if st.button("▶️ Run Now", key=f"run_{p['id']}", use_container_width=True):
                            with st.spinner("Triggering…"):
                                r = client.execute_pipeline(p["id"])
                            st.success("Triggered!") if r else st.error("Failed.")
                with btn3:
                    if st.button("🗑 Delete", key=f"del_{p['id']}", use_container_width=True):
                        with st.spinner("Deleting…"):
                            client.delete_pipeline(p["id"])
                        st.rerun()

# ─────────────────────────────────────────────
# TAB 3 — SQL PLAYGROUND
# ─────────────────────────────────────────────
with tab_sql:
    st.markdown("#### 💾 SQL Generation Playground")
    st.caption("Generate standalone SQL without saving a full pipeline.")

    pg_left, pg_right = st.columns([3, 2], gap="large")
    with pg_left:
        sql_prompt = st.text_area(
            "What SQL do you need?",
            height=120,
            placeholder="Remove duplicate customer records by email, keeping the most recent entry…",
        )
    with pg_right:
        sql_schema_raw = st.text_area(
            "Schema JSON (optional)",
            height=120,
            placeholder='{"email":"text","created_at":"timestamp","id":"bigint"}',
        )

    if st.button("💾 Generate SQL", type="primary"):
        if sql_prompt.strip():
            sql_schema = None
            if sql_schema_raw.strip():
                try:
                    sql_schema = json.loads(sql_schema_raw)
                except json.JSONDecodeError:
                    st.warning("Invalid schema JSON — ignoring.")

            with st.spinner("🤖 Generating SQL…"):
                result = client.generate_sql(sql_prompt, source_schema=sql_schema)

            if result and "sql" in result:
                st.success("SQL generated!")
                st.code(result["sql"], language="sql")
                st.download_button("⬇️ Download SQL", result["sql"], file_name="query.sql", mime="text/plain")
            else:
                st.error("SQL generation failed.")
        else:
            st.warning("Please describe the SQL you need.")


st.set_page_config(page_title="Pipeline Builder | ETL Copilot", page_icon="🔧", layout="wide")

if not check_authentication():
    st.warning("Please login first.")
    st.stop()

client: APIClient = st.session_state.api_client

st.title("🔧 Pipeline Builder")
st.markdown("*Design, generate, and manage ETL pipelines*")
st.markdown("---")

tab_generate, tab_manage, tab_sql = st.tabs(["🤖 AI Generate", "📋 Manage Pipelines", "💾 SQL Playground"])

# ── Tab 1: AI Generate ────────────────────────────────────────
with tab_generate:
    st.subheader("Natural Language → ETL Pipeline")

    col_left, col_right = st.columns([2, 1])
    with col_left:
        prompt = st.text_area(
            "Describe your pipeline:",
            height=160,
            placeholder=(
                "Example: Load customer CSV, remove duplicate emails, "
                "standardize phone numbers to E.164 format, clean null values, "
                "and schedule daily incremental loads with email alerts on failure."
            ),
        )

    with col_right:
        st.markdown("**Source Schema (optional JSON):**")
        schema_input = st.text_area(
            "Source schema",
            height=160,
            placeholder='{"email": {"type": "text"}, "phone": {"type": "text"}}',
            label_visibility="collapsed",
        )

    source_schema = None
    if schema_input.strip():
        try:
            source_schema = json.loads(schema_input)
        except json.JSONDecodeError:
            st.warning("Invalid JSON schema — ignoring.")

    if st.button("⚡ Generate Pipeline", type="primary", use_container_width=True):
        if not prompt.strip():
            st.error("Please enter a pipeline description.")
        else:
            with st.spinner("🤖 AI is analyzing your prompt and generating the pipeline..."):
                result = client.generate_pipeline(prompt, source_schema=source_schema)

            if result and "id" in result:
                st.success(f"✅ Pipeline **{result['name']}** generated successfully!")
                st.markdown(f"**Pipeline ID:** `{result['id']}`")
                st.markdown(f"**Type:** `{result.get('pipeline_type', 'N/A')}` | **Schedule:** `{result.get('schedule_interval', 'N/A')}`")

                with st.expander("📊 Pipeline Specification", expanded=False):
                    if result.get("transformation_config"):
                        st.json(result["transformation_config"])

                with st.expander("💾 Generated SQL", expanded=True):
                    st.code(result.get("generated_sql", "-- No SQL generated"), language="sql")

                with st.expander("✅ Validation Rules", expanded=False):
                    if result.get("validation_rules"):
                        st.json(result["validation_rules"])

                with st.expander("🔄 Airflow DAG Code", expanded=False):
                    st.code(result.get("generated_dag_code", "# No DAG generated"), language="python")

                col_a, col_b = st.columns(2)
                with col_a:
                    if st.button("🚀 Activate Pipeline", type="primary"):
                        with st.spinner("Deploying DAG to Airflow..."):
                            activated = client.activate_pipeline(result["id"])
                        if activated:
                            st.success("Pipeline activated and deployed to Airflow!")
                        else:
                            st.error("Activation failed.")
            else:
                st.error("Generation failed. Ensure the backend is running and LLM is configured.")

# ── Tab 2: Manage Pipelines ────────────────────────────────────
with tab_manage:
    st.subheader("All Pipelines")

    if st.button("🔄 Refresh", key="refresh_pipelines"):
        st.rerun()

    pipelines_data = client.get_pipelines(limit=50)

    if pipelines_data and pipelines_data.get("items"):
        for pipeline in pipelines_data["items"]:
            status_color = {"active": "🟢", "draft": "🟡", "error": "🔴", "paused": "⚪"}.get(
                pipeline.get("status", "draft"), "⚪"
            )
            with st.expander(
                f"{status_color} {pipeline['name']} — `{pipeline.get('status', 'draft').upper()}`"
            ):
                c1, c2, c3 = st.columns(3)
                c1.markdown(f"**Type:** `{pipeline.get('pipeline_type', 'N/A')}`")
                c2.markdown(f"**Schedule:** `{pipeline.get('schedule_interval', 'N/A')}`")
                c3.markdown(f"**DAG ID:** `{pipeline.get('dag_id', 'N/A')}`")

                col_act, col_run, col_del = st.columns(3)
                with col_act:
                    if pipeline.get("status") != "active":
                        if st.button("✅ Activate", key=f"activate_{pipeline['id']}"):
                            with st.spinner("Activating..."):
                                client.activate_pipeline(pipeline["id"])
                            st.rerun()
                with col_run:
                    if pipeline.get("status") == "active":
                        if st.button("▶️ Run Now", key=f"run_{pipeline['id']}"):
                            with st.spinner("Triggering execution..."):
                                result = client.execute_pipeline(pipeline["id"])
                            if result:
                                st.success("Execution triggered!")
                            else:
                                st.error("Trigger failed.")
    else:
        st.info("No pipelines found. Create one in the AI Generate tab.")

# ── Tab 3: SQL Playground ──────────────────────────────────────
with tab_sql:
    st.subheader("SQL Generation Playground")
    st.markdown("Generate standalone SQL without creating a full pipeline.")

    sql_prompt = st.text_area(
        "Describe the SQL you need:",
        height=100,
        placeholder="Remove duplicate customer records by email, keep the most recent entry",
    )
    sql_schema_raw = st.text_area(
        "Source schema JSON (optional):",
        height=80,
        placeholder='{"email": "text", "created_at": "timestamp", "id": "bigint"}',
    )

    if st.button("💾 Generate SQL", type="primary"):
        if sql_prompt.strip():
            sql_schema = None
            if sql_schema_raw.strip():
                try:
                    sql_schema = json.loads(sql_schema_raw)
                except json.JSONDecodeError:
                    pass

            with st.spinner("Generating SQL..."):
                result = client.generate_sql(sql_prompt, source_schema=sql_schema)

            if result and "sql" in result:
                st.success("SQL generated!")
                st.code(result["sql"], language="sql")
                st.download_button(
                    "⬇️ Download SQL",
                    data=result["sql"],
                    file_name="generated_query.sql",
                    mime="text/plain",
                )
            else:
                st.error("SQL generation failed.")
