"""AI-Powered ETL Copilot - Streamlit Frontend Application."""
from __future__ import annotations

import os
import time

import streamlit as st

from utils.api_client import APIClient
from utils.auth import check_authentication, login_page

st.set_page_config(
    page_title="AI-Powered ETL Copilot",
    page_icon="lightning",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown("""
<style>
/* ── Base ── */
.stApp { background-color: #0a0f1e; }
[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #0f172a 0%, #1e1b4b 100%);
    border-right: 1px solid #1e293b;
}
[data-testid="stSidebar"] * { color: #e2e8f0 !important; }

/* ── Typography ── */
h1 { color: #e2e8f0 !important; }
h2, h3 { color: #c7d2fe !important; }
p, li { color: #94a3b8; }
.stMarkdown { color: #94a3b8; }

/* ── Metrics ── */
[data-testid="metric-container"] {
    background: linear-gradient(135deg, #1e293b 0%, #0f172a 100%);
    border: 1px solid #334155;
    border-radius: 12px;
    padding: 1rem 1.2rem;
}
[data-testid="stMetricValue"] { color: #818cf8 !important; font-size: 1.8rem !important; }
[data-testid="stMetricLabel"] { color: #94a3b8 !important; }

/* ── Buttons ── */
.stButton > button {
    background: linear-gradient(135deg, #6366f1, #4f46e5) !important;
    color: white !important;
    border: none !important;
    border-radius: 8px !important;
    font-weight: 600 !important;
    transition: all 0.2s !important;
}
.stButton > button:hover {
    opacity: 0.85 !important;
    transform: translateY(-1px) !important;
    box-shadow: 0 4px 12px rgba(99,102,241,0.4) !important;
}
.stButton > button[kind="secondary"] {
    background: #1e293b !important;
    border: 1px solid #334155 !important;
}

/* ── Inputs ── */
.stTextInput input, .stTextArea textarea, .stSelectbox > div > div {
    background: #1e293b !important;
    color: #e2e8f0 !important;
    border: 1px solid #334155 !important;
    border-radius: 8px !important;
}

/* ── Code ── */
.stCodeBlock { border-radius: 8px; border: 1px solid #334155; }

/* ── Tabs ── */
.stTabs [data-baseweb="tab-list"] {
    background: #1e293b;
    border-radius: 8px;
    padding: 4px;
    gap: 4px;
}
.stTabs [data-baseweb="tab"] {
    background: transparent;
    color: #94a3b8 !important;
    border-radius: 6px;
}
.stTabs [aria-selected="true"] {
    background: #4f46e5 !important;
    color: white !important;
}

/* ── Expander ── */
[data-testid="stExpander"] {
    background: #1e293b;
    border: 1px solid #334155;
    border-radius: 8px;
}

/* ── Status badges ── */
.badge-active  { background:#14532d; color:#86efac; padding:3px 12px; border-radius:999px; font-size:.75rem; font-weight:700; }
.badge-draft   { background:#451a03; color:#fcd34d; padding:3px 12px; border-radius:999px; font-size:.75rem; font-weight:700; }
.badge-error   { background:#450a0a; color:#fca5a5; padding:3px 12px; border-radius:999px; font-size:.75rem; font-weight:700; }
.badge-paused  { background:#1e3a5f; color:#93c5fd; padding:3px 12px; border-radius:999px; font-size:.75rem; font-weight:700; }

/* ── Pipeline cards ── */
.pl-card {
    background: #1e293b;
    border: 1px solid #334155;
    border-radius: 10px;
    padding: 0.9rem 1.1rem;
    margin-bottom: 0.5rem;
}

/* ── Hero ── */
.hero {
    background: linear-gradient(135deg, #312e81 0%, #1e1b4b 60%, #0f172a 100%);
    border: 1px solid #4338ca;
    border-radius: 16px;
    padding: 2rem 2.5rem 1.5rem 2.5rem;
    margin-bottom: 1.5rem;
}

/* ── Alert ── */
hr { border-color: #334155 !important; }
[data-testid="stAlert"] { border-radius: 8px; }
</style>
""", unsafe_allow_html=True)


def badge(status: str) -> str:
    cls = {"active": "badge-active", "draft": "badge-draft", "error": "badge-error", "paused": "badge-paused"}.get(status, "badge-draft")
    return f'<span class="{cls}">{status.upper()}</span>'


def sidebar(client: APIClient) -> None:
    with st.sidebar:
        username = st.session_state.get("username", "User")
        role = st.session_state.get("user_role", "analyst")
        st.markdown(f"""
        <div style="text-align:center; padding:1.2rem 0 0.8rem 0;">
          <div style="font-size:2.8rem;">&#9889;</div>
          <div style="font-size:1.1rem; font-weight:700; color:#c7d2fe;">ETL Copilot</div>
          <div style="font-size:0.78rem; color:#64748b; margin-top:4px;">
            &#128100; {username} &bull; {role}
          </div>
        </div>
        <hr style="border-color:#1e293b; margin:0 0 1rem 0;">
        """, unsafe_allow_html=True)

        st.markdown("**Navigate**")
        nav = [
            ("&#127968;", "Home", "/"),
            ("&#128295;", "Pipeline Builder", "/1_pipeline_builder"),
            ("&#128193;", "Dataset Manager", "/2_dataset_manager"),
            ("&#128202;", "Execution Monitor", "/3_execution_monitor"),
            ("&#128279;", "Lineage Graph", "/4_lineage_graph"),
            ("&#9881;", "Settings", "/5_settings"),
        ]
        for icon, label, url in nav:
            st.markdown(f'<a href="{url}" style="display:block; padding:6px 10px; color:#c7d2fe; text-decoration:none; border-radius:6px; margin:2px 0;">{icon} {label}</a>', unsafe_allow_html=True)

        st.markdown("---")
        if st.button("Logout", use_container_width=True, key="logout_btn"):
            for k in ["token", "username", "user_role", "user_id", "refresh_token"]:
                st.session_state.pop(k, None)
            st.rerun()

        st.markdown("""
        <div style="font-size:0.7rem; color:#334155; text-align:center; margin-top:1.5rem;">
          ETL Copilot v1.0<br>Powered by Gemini AI
        </div>""", unsafe_allow_html=True)


def main() -> None:
    if "api_client" not in st.session_state:
        backend_url = os.getenv("BACKEND_URL", "http://localhost:8000")
        st.session_state.api_client = APIClient(base_url=backend_url)

    if not check_authentication():
        login_page()
        return

    client: APIClient = st.session_state.api_client
    sidebar(client)

    # ── Hero ──────────────────────────────────────────────────
    username = st.session_state.get("username", "")
    role = st.session_state.get("user_role", "analyst")
    st.markdown(f"""
    <div class="hero">
      <h1 style="margin:0; font-size:1.9rem;">&#9889; AI-Powered ETL Copilot</h1>
      <p style="color:#a5b4fc; margin:0.5rem 0 0 0; font-size:1rem;">
        Turn plain English into production-ready data pipelines instantly.<br>
        Signed in as <strong style="color:#818cf8">{username}</strong> ({role})
      </p>
    </div>
    """, unsafe_allow_html=True)

    # ── Metrics ───────────────────────────────────────────────
    with st.spinner("Loading metrics..."):
        pipelines_data = client.get_pipelines(limit=100) or {}
        executions_data = client.get_executions(limit=100) or {}

    pipeline_items = pipelines_data.get("items", [])
    exec_items = executions_data.get("items", [])
    total_pipelines  = pipelines_data.get("total", 0)
    active_pipelines = sum(1 for p in pipeline_items if p.get("status") == "active")
    total_executions = executions_data.get("total", 0)
    successful_execs = sum(1 for e in exec_items if e.get("status") == "success")
    success_pct = f"{successful_execs/total_executions*100:.0f}%" if total_executions else "--"

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total Pipelines",  total_pipelines)
    c2.metric("Active Pipelines", active_pipelines)
    c3.metric("Total Executions", total_executions)
    c4.metric("Success Rate",     success_pct)

    st.markdown("---")

    # ── Quick AI Generator ────────────────────────────────────
    st.markdown("### Quick Pipeline Generator")
    st.caption("Click a template or type your own description. AI will generate SQL + Airflow DAG.")

    templates = [
        "Load customer CSV, remove duplicate emails, clean null phones, run daily",
        "Incremental load from orders_staging using updated_at watermark",
        "Aggregate weekly sales by region and product, calculate YoY growth",
        "Validate customer emails, move invalid rows to dead-letter queue",
    ]
    t1, t2 = st.columns(2)
    for i, t in enumerate(templates):
        col = t1 if i % 2 == 0 else t2
        if col.button(f"  {t}", key=f"tpl_{i}", use_container_width=True):
            st.session_state["_home_prompt"] = t
            st.rerun()

    prompt = st.text_area(
        "Pipeline description",
        value=st.session_state.pop("_home_prompt", ""),
        height=100,
        placeholder="Example: Load customer CSV, remove duplicate emails, schedule daily at midnight...",
        label_visibility="collapsed",
    )

    gen_col, _ = st.columns([1, 3])
    if gen_col.button("Generate with AI", type="primary", use_container_width=True):
        if not prompt.strip():
            st.warning("Please describe your pipeline first.")
        else:
            bar = st.progress(0)
            for pct, msg in [(20, "Parsing requirements..."), (45, "Writing SQL..."), (70, "Building Airflow DAG..."), (90, "Saving pipeline...")]:
                bar.progress(pct, text=msg)
                time.sleep(0.3)
            result = client.generate_pipeline(prompt)
            bar.empty()

            if result and "id" in result:
                st.success(f"Pipeline **{result['name']}** created!")
                sql_tab, dag_tab, cfg_tab = st.tabs(["Generated SQL", "Airflow DAG", "Pipeline Config"])
                with sql_tab:
                    st.code(result.get("generated_sql") or "-- No SQL generated", language="sql")
                with dag_tab:
                    st.code(result.get("generated_dag_code") or "# No DAG generated", language="python")
                with cfg_tab:
                    st.json({k: v for k, v in result.items() if k not in ("generated_sql", "generated_dag_code")})
                st.info("Go to Pipeline Builder in the sidebar to activate and schedule this pipeline.")
            else:
                st.error("Generation failed. Check that the backend is running and GEMINI_API_KEY is set in .env")

    # ── Recent Pipelines ──────────────────────────────────────
    st.markdown("---")
    ph, pb = st.columns([4, 1])
    ph.markdown("### Recent Pipelines")
    if pb.button("Refresh", use_container_width=True, key="dash_refresh"):
        st.rerun()

    if pipeline_items:
        for p in pipeline_items[:8]:
            s = p.get("status", "draft")
            st.markdown(f"""
            <div class="pl-card">
              <div style="display:flex; align-items:center; gap:14px; flex-wrap:wrap;">
                <div style="flex:1; min-width:160px;">
                  <strong style="color:#e2e8f0; font-size:0.95rem;">{p.get('name','Unnamed')}</strong><br>
                  <span style="color:#475569; font-size:0.8rem;">{(p.get('description') or '')[:65]}</span>
                </div>
                <div style="color:#64748b; font-size:0.83rem;">Schedule: <code style="background:#0f172a; padding:1px 6px; border-radius:4px;">{p.get('schedule_interval','--')}</code></div>
                <div style="color:#64748b; font-size:0.83rem;">Type: <code style="background:#0f172a; padding:1px 6px; border-radius:4px;">{p.get('pipeline_type','--')}</code></div>
                <div>{badge(s)}</div>
              </div>
            </div>
            """, unsafe_allow_html=True)
    else:
        st.info("No pipelines yet. Use the Quick Generator above to create your first one!")

    # ── Service Links ─────────────────────────────────────────
    st.markdown("---")
    st.markdown("### Platform Services")
    l1, l2, l3, l4 = st.columns(4)
    l1.markdown("**Airflow**\n\nSchedule & monitor DAGs\n\n[Open Airflow](http://localhost:8080) | admin/airflow")
    l2.markdown("**Grafana**\n\nMetrics dashboards\n\n[Open Grafana](http://localhost:3000) | admin/admin")
    l3.markdown("**Kafka UI**\n\nStream topics\n\n[Open Kafka UI](http://localhost:8090)")
    l4.markdown("**API Docs**\n\nSwagger REST API\n\n[Open Swagger](http://localhost:8000/docs)")


if __name__ == "__main__":
    main()
