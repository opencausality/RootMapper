"""Quantify downstream impact and rank root causes."""

from __future__ import annotations

import logging
from dataclasses import dataclass

import networkx as nx

from rootmapper.extraction.parser import Problem
from rootmapper.causal.discovery import CausalEdge

logger = logging.getLogger(__name__)


@dataclass
class RootCause:
    """A root problem with its downstream impact quantified."""

    problem: Problem
    downstream_problems: list[str]
    total_ticket_count: int
    avg_severity: float
    score: float
    recommended_fix: str = ""


def build_causal_graph(
    problems: list[Problem],
    edges: list[CausalEdge],
) -> nx.DiGraph:
    """Build a directed graph from problems and causal edges."""
    G = nx.DiGraph()

    type_to_problem: dict[str, Problem] = {}
    for p in problems:
        type_to_problem[p.problem_type] = p
        G.add_node(p.problem_type, tickets=len(p.ticket_ids), severity=p.severity)

    for edge in edges:
        if edge.cause in type_to_problem and edge.effect in type_to_problem:
            G.add_edge(edge.cause, edge.effect, confidence=edge.confidence)

    return G


def find_root_causes(
    problems: list[Problem],
    edges: list[CausalEdge],
) -> list[RootCause]:
    """
    Identify root causes: problems with high downstream impact.
    
    A root cause is a problem node with:
    - Zero or few incoming edges (it's upstream)
    - Many downstream descendants
    - High total ticket count across descendants
    """
    G = build_causal_graph(problems, edges)
    type_to_problem = {p.problem_type: p for p in problems}

    root_causes: list[RootCause] = []

    for node in G.nodes():
        in_degree = G.in_degree(node)
        # Root causes have low in-degree (few things cause them)
        if in_degree > 1:
            continue

        # Find all downstream problems
        descendants = list(nx.descendants(G, node))
        if not descendants and in_degree == 0 and len(type_to_problem[node].ticket_ids) < 3:
            continue  # Isolated node with few tickets — skip

        # Count total tickets (node + descendants), no double-counting
        all_ticket_ids: set[str] = set(type_to_problem[node].ticket_ids)
        severities = [type_to_problem[node].severity]

        for desc in descendants:
            if desc in type_to_problem:
                all_ticket_ids.update(type_to_problem[desc].ticket_ids)
                severities.append(type_to_problem[desc].severity)

        total_tickets = len(all_ticket_ids)
        avg_sev = sum(severities) / len(severities) if severities else 0.0

        # Score: weighted combination
        score = (
            total_tickets * 10 +
            avg_sev * 5 +
            len(descendants) * 3
        )

        root_causes.append(RootCause(
            problem=type_to_problem[node],
            downstream_problems=descendants,
            total_ticket_count=total_tickets,
            avg_severity=round(avg_sev, 1),
            score=round(score, 1),
        ))

    root_causes.sort(key=lambda rc: rc.score, reverse=True)
    logger.info("Found %d root causes", len(root_causes))
    return root_causes
