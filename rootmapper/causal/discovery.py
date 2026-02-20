"""Discover causal edges between problems using temporal precedence + co-occurrence."""

from __future__ import annotations

import logging
from collections import defaultdict
from dataclasses import dataclass

from rootmapper.extraction.parser import Problem

logger = logging.getLogger(__name__)


@dataclass
class CausalEdge:
    """A directed causal relationship between two problem types."""

    cause: str
    effect: str
    confidence: float
    evidence_ticket_ids: list[str]
    co_occurrence_count: int
    temporal_precedence_score: float
    narrative_score: float


def discover_causal_edges(
    problems: list[Problem],
    min_cooccurrence: int = 3,
    min_confidence: float = 0.3,
) -> list[CausalEdge]:
    """
    Discover causal relationships between problem types.

    Uses three signals:
    1. Temporal precedence — Problem A appears before B in the timeline
    2. Co-occurrence lift — P(B|A) / P(B) — how much A increases B likelihood
    3. Narrative signal — LLM extraction of "prior_problems" field
    """
    if len(problems) < 2:
        return []

    # Build lookup: problem_type → Problem
    type_to_problems: dict[str, list[Problem]] = defaultdict(list)
    for p in problems:
        type_to_problems[p.problem_type].append(p)

    problem_types = list(type_to_problems.keys())
    if len(problem_types) < 2:
        return []

    # 1. Narrative signal: LLM said "prior_problems" for some tickets
    narrative_pairs: dict[tuple[str, str], list[str]] = defaultdict(list)
    for p in problems:
        for prior in p.prior_problems:
            if prior in type_to_problems and prior != p.problem_type:
                for tid in p.ticket_ids:
                    narrative_pairs[(prior, p.problem_type)].append(tid)

    # 2. Temporal precedence: A first_seen < B first_seen across user timelines
    # Use ticket_ids overlap as a proxy for same-user experience
    all_ticket_ids = set()
    for p in problems:
        all_ticket_ids.update(p.ticket_ids)

    temporal_scores: dict[tuple[str, str], float] = {}
    for i, type_a in enumerate(problem_types):
        for type_b in problem_types[i + 1:]:
            probs_a = type_to_problems[type_a]
            probs_b = type_to_problems[type_b]
            earliest_a = min(p.first_seen for p in probs_a)
            earliest_b = min(p.first_seen for p in probs_b)

            if earliest_a < earliest_b:
                temporal_scores[(type_a, type_b)] = 1.0
                temporal_scores[(type_b, type_a)] = 0.0
            elif earliest_b < earliest_a:
                temporal_scores[(type_b, type_a)] = 1.0
                temporal_scores[(type_a, type_b)] = 0.0
            else:
                temporal_scores[(type_a, type_b)] = 0.5
                temporal_scores[(type_b, type_a)] = 0.5

    # 3. Co-occurrence lift: tickets mentioning both A and B
    ticket_types: dict[str, set[str]] = defaultdict(set)
    for p in problems:
        for tid in p.ticket_ids:
            ticket_types[tid].add(p.problem_type)

    n_tickets = len(all_ticket_ids) if all_ticket_ids else 1

    cooccurrence_count: dict[tuple[str, str], int] = defaultdict(int)
    cooccurrence_tids: dict[tuple[str, str], list[str]] = defaultdict(list)

    for tid, types in ticket_types.items():
        type_list = sorted(types)
        for i, ta in enumerate(type_list):
            for tb in type_list[i + 1:]:
                cooccurrence_count[(ta, tb)] += 1
                cooccurrence_count[(tb, ta)] += 1
                cooccurrence_tids[(ta, tb)].append(tid)
                cooccurrence_tids[(tb, ta)].append(tid)

    # Also count narrative-based co-occurrences
    for (cause, effect), tids in narrative_pairs.items():
        cooccurrence_count[(cause, effect)] += len(tids)
        cooccurrence_tids[(cause, effect)].extend(tids)

    # Build edges
    edges: list[CausalEdge] = []
    seen_pairs: set[tuple[str, str]] = set()

    for (type_a, type_b), count in cooccurrence_count.items():
        if count < min_cooccurrence:
            continue
        if (type_a, type_b) in seen_pairs:
            continue

        temporal = temporal_scores.get((type_a, type_b), 0.5)
        # Only consider A→B if A temporally precedes B
        if temporal < 0.5:
            continue

        # Co-occurrence lift
        p_b = len(type_to_problems.get(type_b, [])) / max(n_tickets, 1)
        p_b_given_a = count / max(len(type_to_problems.get(type_a, [])), 1)
        lift = (p_b_given_a / max(p_b, 0.01))
        lift_score = min(lift / 3.0, 1.0)  # Normalize to 0-1

        # Narrative score
        narr_count = len(narrative_pairs.get((type_a, type_b), []))
        narr_score = min(narr_count / 5.0, 1.0)  # Normalize to 0-1

        confidence = (
            0.4 * temporal +
            0.3 * lift_score +
            0.3 * narr_score
        )

        if confidence < min_confidence:
            continue

        evidence = list(set(cooccurrence_tids.get((type_a, type_b), [])))

        edges.append(CausalEdge(
            cause=type_a,
            effect=type_b,
            confidence=round(confidence, 3),
            evidence_ticket_ids=evidence,
            co_occurrence_count=count,
            temporal_precedence_score=round(temporal, 3),
            narrative_score=round(narr_score, 3),
        ))
        seen_pairs.add((type_a, type_b))

    edges.sort(key=lambda e: e.confidence, reverse=True)
    logger.info("Discovered %d causal edges from %d problem types", len(edges), len(problem_types))
    return edges
