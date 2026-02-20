"""Cluster similar problems using TF-IDF + cosine similarity."""

from __future__ import annotations

import logging
from collections import defaultdict

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from rootmapper.extraction.parser import Problem

logger = logging.getLogger(__name__)


def cluster_problems(
    problems: list[Problem],
    similarity_threshold: float = 0.6,
) -> list[Problem]:
    """
    Merge similar problems into clusters.
    
    Uses TF-IDF over problem descriptions + types to find duplicates,
    then merges ticket_ids and picks the best representative.
    """
    if len(problems) <= 1:
        return problems

    # Build feature text for each problem
    texts = [f"{p.problem_type} {p.description}" for p in problems]

    vectorizer = TfidfVectorizer(stop_words="english", max_features=1000)
    tfidf_matrix = vectorizer.fit_transform(texts)
    sim_matrix = cosine_similarity(tfidf_matrix)

    # Greedy clustering: merge into first-seen representative
    merged_into: dict[int, int] = {}  # problem_idx → cluster_leader_idx
    for i in range(len(problems)):
        if i in merged_into:
            continue
        for j in range(i + 1, len(problems)):
            if j in merged_into:
                continue
            # Same problem type AND high text similarity → merge
            if (problems[i].problem_type == problems[j].problem_type
                    and sim_matrix[i, j] >= similarity_threshold):
                merged_into[j] = i

    # Build merged problem list
    clusters: dict[int, list[int]] = defaultdict(list)
    for idx in range(len(problems)):
        leader = merged_into.get(idx, idx)
        clusters[leader].append(idx)

    merged: list[Problem] = []
    for leader_idx, member_idxs in clusters.items():
        leader = problems[leader_idx]
        all_ticket_ids: list[str] = []
        all_priors: list[str] = []
        max_severity = leader.severity
        earliest = leader.first_seen

        for idx in member_idxs:
            p = problems[idx]
            all_ticket_ids.extend(p.ticket_ids)
            all_priors.extend(p.prior_problems)
            max_severity = max(max_severity, p.severity)
            if p.first_seen < earliest:
                earliest = p.first_seen

        merged.append(Problem(
            problem_type=leader.problem_type,
            description=leader.description,
            severity=max_severity,
            ticket_ids=list(set(all_ticket_ids)),
            prior_problems=list(set(all_priors)),
            first_seen=earliest,
        ))

    logger.info("Clustered %d problems into %d unique problem types", len(problems), len(merged))
    return merged
