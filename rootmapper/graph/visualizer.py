"""PyVis interactive causal graph visualization."""

from __future__ import annotations

import logging
from pathlib import Path

import networkx as nx
from pyvis.network import Network

from rootmapper.extraction.parser import Problem
from rootmapper.impact.quantifier import RootCause

logger = logging.getLogger(__name__)


def render_causal_graph(
    G: nx.DiGraph,
    root_causes: list[RootCause],
    output_path: str = "rootmapper_graph.html",
) -> Path:
    """Render the causal graph as an interactive PyVis HTML file."""
    net = Network(height="700px", width="100%", directed=True, bgcolor="#1a1a2e", font_color="white")
    net.barnes_hut(gravity=-3000, central_gravity=0.3, spring_length=200)

    root_types = {rc.problem.problem_type for rc in root_causes}

    for node in G.nodes():
        data = G.nodes[node]
        tickets = data.get("tickets", 0)
        sev = data.get("severity", 1)
        size = max(15, min(50, tickets * 3))

        if node in root_types:
            color = "#e94560"  # Red for root causes
            title = f"🔴 ROOT CAUSE: {node}\nTickets: {tickets}\nSeverity: {sev}"
        else:
            color = "#0f3460"
            title = f"{node}\nTickets: {tickets}\nSeverity: {sev}"

        net.add_node(node, label=node, size=size, color=color, title=title)

    for u, v, data in G.edges(data=True):
        conf = data.get("confidence", 0)
        width = max(1, conf * 5)
        net.add_edge(u, v, width=width, title=f"confidence: {conf:.2f}", color="#16213e")

    out = Path(output_path)
    net.save_graph(str(out))
    logger.info("Causal graph saved to %s", out)
    return out
