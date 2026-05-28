"""Lineage Graph — Interactive data lineage visualization."""
from __future__ import annotations

import streamlit as st

from utils.api_client import APIClient
from utils.auth import check_authentication

st.set_page_config(page_title="Lineage Graph | ETL Copilot", page_icon="🔗", layout="wide")

if not check_authentication():
    st.warning("Please login first.")
    st.stop()

client: APIClient = st.session_state.api_client

st.title("🔗 Data Lineage Graph")
st.markdown("*Visualize end-to-end data flow and transformation lineage*")
st.markdown("---")

# ── Pipeline selector ──────────────────────────────────────────
pipelines_data = client.get_pipelines(limit=50)
pipelines = (pipelines_data or {}).get("items", [])

if not pipelines:
    st.info("No pipelines available. Create one in Pipeline Builder.")
    st.stop()

pipeline_options = {f"{p['name']} ({p['id'][:8]}...)": p["id"] for p in pipelines}
selected_label = st.selectbox("Select Pipeline:", list(pipeline_options.keys()))
selected_pipeline_id = pipeline_options[selected_label]

if st.button("🔍 Load Lineage Graph", type="primary"):
    with st.spinner("Loading lineage..."):
        lineage = client.get_pipeline_lineage(selected_pipeline_id)

    if lineage and lineage.get("nodes"):
        nodes = lineage["nodes"]
        edges = lineage["edges"]

        st.markdown(f"**{len(nodes)} nodes, {len(edges)} edges**")

        # Build Plotly network graph
        try:
            import networkx as nx
            import plotly.graph_objects as go

            G = nx.DiGraph()
            for node in nodes:
                G.add_node(node["id"], label=node.get("name", ""), node_type=node.get("type", ""))
            for edge in edges:
                G.add_edge(edge["source"], edge["target"], label=edge.get("label", ""))

            pos = nx.spring_layout(G, seed=42, k=3)

            # Build traces
            edge_x, edge_y = [], []
            for u, v in G.edges():
                x0, y0 = pos[u]
                x1, y1 = pos[v]
                edge_x += [x0, x1, None]
                edge_y += [y0, y1, None]

            node_x = [pos[n][0] for n in G.nodes()]
            node_y = [pos[n][1] for n in G.nodes()]
            node_labels = [G.nodes[n].get("label", n[:8]) for n in G.nodes()]
            node_colors = {
                "source": "#3b82f6",
                "transform": "#f59e0b",
                "target": "#22c55e",
            }
            node_color_list = [
                node_colors.get(G.nodes[n].get("node_type", "transform"), "#94a3b8")
                for n in G.nodes()
            ]

            fig = go.Figure()
            fig.add_trace(go.Scatter(
                x=edge_x, y=edge_y,
                mode="lines",
                line=dict(width=1.5, color="#475569"),
                hoverinfo="none",
            ))
            fig.add_trace(go.Scatter(
                x=node_x, y=node_y,
                mode="markers+text",
                marker=dict(size=20, color=node_color_list, line=dict(width=2, color="white")),
                text=node_labels,
                textposition="top center",
                hoverinfo="text",
            ))
            fig.update_layout(
                title="Data Lineage Graph",
                showlegend=False,
                paper_bgcolor="#0e1117",
                plot_bgcolor="#0e1117",
                font_color="#e2e8f0",
                height=500,
                xaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
                yaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
            )
            st.plotly_chart(fig, use_container_width=True)

            # Legend
            col_a, col_b, col_c = st.columns(3)
            col_a.markdown("🔵 **Source**")
            col_b.markdown("🟡 **Transform**")
            col_c.markdown("🟢 **Target**")

        except ImportError:
            st.warning("Install `networkx` and `plotly` for graph visualization.")
            st.json(lineage)

        # Tabular view
        st.markdown("---")
        st.subheader("Node Details")
        for node in nodes:
            st.markdown(
                f"**{node.get('name')}** (`{node.get('type', 'N/A').upper()}`) — {node.get('label', '')}"
            )
    else:
        st.info("No lineage data available for this pipeline yet. Run the pipeline to generate lineage.")
